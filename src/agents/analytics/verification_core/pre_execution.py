"""Pre-execution SQL verification coordinator."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from decimal import (
    Decimal,
)
from typing import (
    Any,
    Literal,
)

import sqlglot
from sqlglot import (
    exp,
)

from src.models.analysis import (
    AnalysisContext,
    ProofLevel,
    ResolvedSampleFloor,
    VerificationFinding,
)
from src.utils.schema_context import (
    TPCH_DATE_ROLES,
    get_dimensions,
    get_semantic_metrics,
)

from .common import (
    PreExecutionVerificationResult,
    _coerce_context,
    _coerce_requirements,
)
from .metric_proofs import (
    _ast_has_any_grouping_sets,
    _detect_ratio_scale_from_expr,
    _expr_resolves_to_rounded_div,
    _extract_column_unit_overrides,
    _verify_and_bind_projected_metrics,
)
from .period_mapping import _detect_period_columns, calendar_group_column
from .sql_expression import (
    _DATE_COLUMN_TO_ROLE,
    _TPCH_RELATION_NAMES,
    _build_cte_and_alias_maps,
    _collect_cte_info,
    _expand_cte_expr,
    _extract_numeric_literal,
    _is_lossless_total_cast,
    _is_safe_presentation_agg_cast,
    _is_safe_rate_count_cast,
    _is_zero_or_null_ast,
    _outer_columns_of_expr,
    _split_effective_conjuncts,
    _unwrap_expr,
    _unwrap_lossless_expr,
)
from .sql_scope import (
    _TPCH_REQUIRED_NONNULL_COLS,
    _active_scope_predicate_status,
    _active_where_date_predicates_match_extracted_scope,
    _bind_geographic_filter_columns,
    _classify_col_filter_conjunct,
    _collect_active_where_nodes,
    _collect_all_where_nodes_raw,
    _collect_date_intervals_and_roles,
    _collect_effective_date_coverage,
    _collect_join_safety_violations,
    _effective_value_filters_by_col,
    _extract_interval_from_predicate,
    _extract_non_date_eq_filters,
    _has_measure_fanout,
    _strict_total_nonnull_domain,
    _verify_conjunctive_scope_filter,
)


def _matches_sample_floor(
    select: exp.Select,
    ctes: Mapping[str, Any],
    floor: ResolvedSampleFloor,
) -> bool:
    """Prove the count and comparison on the grouped population."""
    forward, reverse = (
        (exp.GTE, exp.LTE) if floor.operator == "gte" else (exp.GT, exp.LT)
    )

    def count_matches(node: exp.Expression | None, grouped: exp.Select) -> bool:
        if not isinstance(node, exp.Count) or node.args.get("filter") or node.expressions:
            return False
        metric = floor.metric_or_column.lower()
        if metric in {"line_count", "lineitem", "row_count", "record_count"}:
            tables = [grouped.args.get("from_"), *(grouped.args.get("joins") or [])]
            return (
                isinstance(node.this, exp.Star)
                and not any(node.this.args.values())
                and any(
                    isinstance(src.this, exp.Table)
                    and src.this.name.lower() == "lineitem"
                    and not src.this.db and not src.this.catalog
                    for src in tables if src is not None
                )
            )
        keys = {
            "order_count": {"o_orderkey", "l_orderkey"},
            "customer_count": {"c_custkey"},
            "supplier_count": {"s_suppkey"},
        }
        target = node.this
        return bool(
            metric in keys and isinstance(target, exp.Distinct)
            and len(target.expressions) == 1
            and isinstance(target.expressions[0], exp.Column)
            and target.expressions[0].name.lower() in keys[metric]
        )

    def comparison_matches(condition: exp.Expression | None, grouped: exp.Select,
                           source_name: str | None = None) -> bool:
        condition = _unwrap_lossless_expr(condition)
        if isinstance(condition, forward):
            count, literal = condition.left, condition.right
        elif isinstance(condition, reverse):
            count, literal = condition.right, condition.left
        else:
            return False
        count = _unwrap_lossless_expr(count)
        if source_name and isinstance(count, exp.Column):
            if count.table and count.table.lower() != source_name:
                return False
            count = ctes[grouped_source].col_map.get(count.name.lower())
        return (
            _extract_numeric_literal(literal) == Decimal(floor.min_count)
            and count_matches(count, grouped)
        )

    having = select.args.get("having")
    if select.args.get("group") and having is not None:
        return comparison_matches(having.this, select)

    # A grouped CTE may apply the same floor in the consuming WHERE.
    source = select.args.get("from_")
    table = source.this if source is not None else None
    if not isinstance(table, exp.Table) or select.args.get("joins"):
        return False
    grouped_source = table.name.lower()
    meta = ctes.get(grouped_source)
    if (
        meta is None or meta.select_node is None or not meta.has_group_by
        or meta.has_having or meta.has_grouping_sets or meta.is_distinct
        or meta.has_limit or meta.has_window_or_qualify
        or meta.select_node.args.get("offset")
    ):
        return False
    where = select.args.get("where")
    if where is None:
        return False
    return comparison_matches(where.this, meta.select_node, table.alias_or_name.lower())


def verify_sql_pre_execution(
    sql: str,
    analysis_context: AnalysisContext | dict[str, Any] | None,
    *,
    task: Any | None = None,
    requirements: Sequence[Any] | None = None,
    default_row_limit: int = 1000,
    is_multi_step: bool = False,
    allow_authorized_pii: bool = False,
) -> PreExecutionVerificationResult:
    """Deterministically verify draft SQL via sqlglot AST against bound scope and semantic rules."""
    stripped = (sql or "").strip()
    if not stripped:
        return PreExecutionVerificationResult(is_accepted=True, proof_level="unverifiable")

    try:
        parsed = sqlglot.parse_one(stripped, read="duckdb")
    except sqlglot.errors.ParseError:
        # Leave syntax/AST blocking at 0 retries to run_control_pipeline's AST sanitizer
        return PreExecutionVerificationResult(is_accepted=True, proof_level="unverifiable")

    # Never swallow non-retryable security policy violations (DDL/DML/PII) into semantic retry loops
    if not isinstance(parsed, (exp.Select, exp.Union, exp.Subquery)) and not parsed.find(exp.Select):
        return PreExecutionVerificationResult(is_accepted=True, proof_level="unverifiable")
    if isinstance(parsed, (exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter, exp.Command)):
        return PreExecutionVerificationResult(is_accepted=True, proof_level="unverifiable")
    if not allow_authorized_pii and _has_pii_column_reference(parsed):
        return PreExecutionVerificationResult(is_accepted=True, proof_level="unverifiable")

    column_unit_overrides = _extract_column_unit_overrides(parsed)
    ctx = _coerce_context(analysis_context)
    if ctx is None or not ctx.metrics:
        return PreExecutionVerificationResult(
            is_accepted=True,
            proof_level="unverifiable",
            column_unit_overrides=column_unit_overrides,
        )

    bound_ctx, geographic_lineage_valid = _bind_geographic_filter_columns(parsed, ctx)
    geographic_scope = bound_ctx is not ctx
    ctx = bound_ctx
    if geographic_lineage_valid and any(
        (alias := table.args.get("alias")) is not None and alias.args.get("columns")
        for table in parsed.find_all(exp.Table)
    ):
        # Unlike CTE/VALUES bindings, positional table-column renames are unresolved.
        return PreExecutionVerificationResult(
            is_accepted=True, proof_level="unverifiable",
            column_unit_overrides=column_unit_overrides,
        )

    cte_map, _table_alias_map, select_alias_map = _build_cte_and_alias_maps(parsed)
    cte_info = _collect_cte_info(parsed)
    outer_select_root = parsed if isinstance(parsed, exp.Select) else parsed.find(exp.Select)
    is_equivalent = bool(cte_map) or any(
        isinstance(n, (exp.Filter, exp.If, exp.Nullif, exp.Case)) for n in parsed.walk()
    )
    findings: list[VerificationFinding] = []
    unproven_reasons: set[str] = set()
    task_id = getattr(task, "task_id", None) if task is not None else None
    req_refs = list(getattr(task, "requirement_refs", []) or []) if task is not None else []

    def _contradict(code: str, msg: str, hint: str) -> None:
        findings.append(
            VerificationFinding(
                code=code,
                stage="pre_execution",
                severity="error",
                proof_level="proven_contradiction",
                message=msg,
                task_id=task_id,
                requirement_refs=req_refs,
                repair_hint=hint,
            )
        )

    if not geographic_lineage_valid:
        _contradict(
            "UNPROVEN_GEOGRAPHY_LINEAGE",
            "Không chứng minh được đường JOIN địa lý theo vai trò đã yêu cầu.",
            "Dùng đường JOIN khóa chuẩn của đúng vai trò, không nối thêm đường địa lý giao nhau.",
        )
        return PreExecutionVerificationResult(
            is_accepted=False,
            proof_level="proven_contradiction",
            findings=findings,
            column_unit_overrides=column_unit_overrides,
        )

    metric_ids = {m.metric_id for m in ctx.metrics}
    reqs_coerced = _coerce_requirements(requirements, ctx)
    column_metric_bindings: dict[str, str] = {}
    all_cols_lower = {(c.name or "").lower() for c in parsed.find_all(exp.Column)}
    all_tables_lower = {
        (t.name or "").lower()
        for t in parsed.find_all(exp.Table)
        if (t.name or "").lower()
        and (
            (t.name or "").lower() not in cte_map
            or ((t.name or "").lower() in cte_info and cte_info[(t.name or "").lower()].is_values and (t.name or "").lower() in _TPCH_RELATION_NAMES)
        )
    }

    active_where_nodes = _collect_active_where_nodes(
        outer_select_root if isinstance(outer_select_root, exp.Select) else None,
        cte_info,
        unproven_outer_joins_out=unproven_reasons,
    )

    # 1. Metric formula checks (AST + CTE expansion + 2-point Decimal algebraic verification)
    bound_metric_exprs: list[tuple[exp.Expression, exp.Expression | None]] = []
    if isinstance(outer_select_root, exp.Select):
        m_contras, m_unproven, column_metric_bindings = _verify_and_bind_projected_metrics(
            outer_select_root,
            cte_info,
            ctx,
            task,
            reqs_coerced,
            is_multi_step,
            bound_exprs_out=bound_metric_exprs,
            active_where_nodes=active_where_nodes,
        )
        unproven_reasons.update(m_unproven)
        for msg, hint in m_contras:
            err_code = "WRONG_METRIC_FORMULA"
            if "order_count" in msg and "lineitem" in all_tables_lower:
                err_code = "GRAIN_FANOUT_ORDER_COUNT"
            _contradict(err_code, msg, hint)
    else:
        unproven_reasons.add("unproven_metric_formula")

    from .precision import lossy_precision_operations

    precision_expressions = []
    if isinstance(outer_select_root, exp.Select):
        for projection in outer_select_root.expressions:
            raw = projection.this if isinstance(projection, exp.Alias) else projection
            expanded = _expand_cte_expr(raw, outer_select_root, cte_info)
            precision_expressions.append(expanded if expanded is not None else raw)
    for expression in precision_expressions:
        for operation in lossy_precision_operations(expression):
            _contradict(
                "LOSSY_METRIC_PRECISION",
                f"Phép tính làm mất độ chính xác từ kiểu dữ liệu nguồn: {operation}",
                "Giữ độ chính xác đầy đủ trong kết quả SQL, bỏ làm tròn hoặc ép kiểu hẹp và định dạng sau khi truy vấn.",
            )

    # 2. Grain & JOIN checks (within each SELECT scope + TPC-H FK=PK join integrity + grouping sets)
    for jcode, jmsg, jhint in _collect_join_safety_violations(parsed, _collect_all_where_nodes_raw(parsed)):
        _contradict(jcode, jmsg, jhint)
    if _ast_has_any_grouping_sets(parsed):
        _contradict(
            "OVERLAPPING_PARTITION_GROUPS",
            "Truy vấn sử dụng `ROLLUP`/`CUBE`/`GROUPING SETS` tạo các dòng tổng hợp chồng lắp.",
            "Loại bỏ `ROLLUP`/`CUBE`/`GROUPING SETS` và dùng `GROUP BY` phân hoạch không chồng lắp.",
        )
    for sel in parsed.find_all(exp.Select):
        catalog = get_semantic_metrics()
        measure_tables = {
            catalog[mid].required_tables[0]
            for mid in metric_ids
            if mid in catalog and catalog[mid].aggregation in {"sum", "ratio", "count"}
            and catalog[mid].required_tables
        }
        if any(_has_measure_fanout(sel, table) for table in measure_tables):
            _contradict(
                "GRAIN_FANOUT_JOIN",
                "JOIN có thể nhân bản dòng của chỉ số do đi từ khóa duy nhất sang nhiều dòng.",
                "Giữ cấp dữ liệu của chỉ số, dùng đủ khóa JOIN hoặc tổng hợp trước khi nối.",
            )
        scope_tables: set[str] = set()
        for src in [sel.args.get("from_"), *(sel.args.get("joins") or [])]:
            if src is None:
                continue
            tbl_node = src.this if isinstance(src, (exp.From, exp.Join)) else None
            if isinstance(tbl_node, exp.Table) and tbl_node.name:
                tlow = tbl_node.name.lower()
                if tlow not in cte_map or (tlow in cte_info and cte_info[tlow].is_values and tlow in _TPCH_RELATION_NAMES):
                    scope_tables.add(tlow)
        if "lineitem" in scope_tables and "partsupp" in scope_tables:
            sel_sql_l = sel.sql(dialect="duckdb").lower()
            has_part = ("l_partkey" in sel_sql_l and "ps_partkey" in sel_sql_l)
            has_supp = ("l_suppkey" in sel_sql_l and "ps_suppkey" in sel_sql_l)
            if not (has_part and has_supp):
                _contradict(
                    "PARTSUPP_MISSING_COMPOSITE_JOIN",
                    "JOIN giữa `lineitem` và `partsupp` bắt buộc dùng đủ khóa kép `l_partkey = ps_partkey AND l_suppkey = ps_suppkey`.",
                    "Bổ sung đủ cả 2 điều kiện `l_partkey = ps_partkey AND l_suppkey = ps_suppkey`.",
                )
        if "inventory_value" in metric_ids and "partsupp" in scope_tables and (
            "lineitem" in scope_tables or "orders" in scope_tables
        ):
            _contradict(
                "INVENTORY_FANOUT_JOIN",
                "Không nối trực tiếp bảng snapshot `partsupp` với `lineitem`/`orders` khi tính `inventory_value` vì gây nhân bản tồn kho.",
                "Chỉ truy vấn `partsupp` (+ `part`/`supplier`/`nation`/`region` nếu cần), không JOIN `lineitem` hoặc `orders`.",
            )

    # 3. Customer vs supplier geography check
    dim_tokens = {d.lower() for d in ctx.dimensions} | {
        f.column.lower() for f in ctx.filters
    }
    if task is not None and isinstance(getattr(task, "description", None), str):
        td = task.description.lower()
        if "customer_region" in td or "khu vực khách hàng" in td or "r_name" in td and "customer" in td:
            dim_tokens.add("customer_region")
        if "supplier_region" in td or "khu vực nhà cung cấp" in td:
            dim_tokens.add("supplier_region")
    wants_cust_geo = any(t in dim_tokens for t in ("customer_region", "customer_nation"))
    wants_supp_geo = any(t in dim_tokens for t in ("supplier_region", "supplier_nation"))
    if wants_cust_geo and "s_nationkey" in all_cols_lower and "c_nationkey" not in all_cols_lower:
        _contradict(
            "WRONG_GEOGRAPHY_LINEAGE",
            "Yêu cầu địa lý khách hàng nhưng SQL đang JOIN qua `supplier.s_nationkey` thay vì `customer.c_nationkey`.",
            "Nối địa lý khách hàng qua `orders.o_custkey = customer.c_custkey JOIN nation ON c_nationkey = n_nationkey`.",
        )
    if wants_supp_geo and "c_nationkey" in all_cols_lower and "s_nationkey" not in all_cols_lower:
        _contradict(
            "WRONG_GEOGRAPHY_LINEAGE",
            "Yêu cầu địa lý nhà cung cấp nhưng SQL đang JOIN qua `customer.c_nationkey` thay vì `supplier.s_nationkey`.",
            "Nối địa lý nhà cung cấp qua `lineitem.l_suppkey = supplier.s_suppkey JOIN nation ON s_nationkey = n_nationkey`.",
        )

    # 4. Date role, mixed-date OR, tautology, conjunctive period bounds, baseline cohort parity
    _raw_date_cols, _raw_intervals, mixed_date_or = _collect_date_intervals_and_roles(parsed)
    eff_date_cols, extracted_intervals, has_tautology, has_unparsed_date_pred, has_negated_date_pred = _collect_effective_date_coverage(
        outer_select_root if isinstance(outer_select_root, exp.Select) else None,
        cte_info,
        bound_metric_exprs=bound_metric_exprs,
        active_where_nodes=active_where_nodes,
    )
    if (
        has_tautology
        and ctx.date_role != "snapshot"
        and ctx.period is not None
        and ctx.period.kind != "all_available"
        and ctx.period.start is not None
        and ctx.period.end_exclusive is not None
    ):
        _contradict(
            "TAUTOLOGICAL_PREDICATE",
            "Phát hiện điều kiện hằng đúng (`OR TRUE` / `OR 1=1`) làm vô hiệu hóa bộ lọc phạm vi trong WHERE.",
            "Loại bỏ nhánh `OR TRUE` / `OR 1=1` để giữ điều kiện lọc giao nhau (`AND`).",
        )
    if mixed_date_or:
        _contradict(
            "MIXED_DATE_ROLE_OR",
            "Không trộn nhiều cột ngày khác nhau trong cùng điều kiện OR (ví dụ `o_orderdate ... OR l_shipdate ...`).",
            f"Chỉ lọc trên một vai trò ngày thống nhất (`{ctx.date_role or 'order_date'}`).",
        )
    expected_date_col = (
        TPCH_DATE_ROLES[ctx.date_role].column.lower()
        if ctx.date_role and ctx.date_role in TPCH_DATE_ROLES
        else None
    )
    literal_date_cols = eff_date_cols
    if ctx.date_role == "snapshot":
        if _raw_date_cols:
            _contradict(
                "WRONG_DATE_ROLE",
                "Chỉ số snapshot (`inventory_value`) không có cột ngày lịch sử để lọc kỳ.",
                "Loại bỏ điều kiện lọc ngày khỏi truy vấn snapshot.",
            )
    elif expected_date_col and literal_date_cols and expected_date_col not in literal_date_cols:
        used_roles = sorted(
            _DATE_COLUMN_TO_ROLE.get(c, c) for c in literal_date_cols
        )
        _contradict(
            "WRONG_DATE_ROLE",
            f"Phạm vi yêu cầu vai trò ngày `{ctx.date_role}` (`{expected_date_col}`), nhưng SQL đang lọc theo {used_roles}.",
            f"Đổi điều kiện lọc ngày sang `{expected_date_col}`.",
        )

    # Check period / baseline interval alignment + missing period detection
    if ctx.period is not None and ctx.period.kind == "all_available":
        if literal_date_cols or _raw_date_cols:
            if has_unparsed_date_pred and not extracted_intervals:
                unproven_reasons.add("unproven_period")
            else:
                _contradict(
                    "WRONG_PERIOD_BOUNDS",
                    "Phạm vi yêu cầu toàn bộ lịch sử (`all_available`), không thêm điều kiện giới hạn ngày.",
                    "Xóa bộ lọc ngày khỏi mệnh đề WHERE.",
                )
    elif ctx.date_role != "snapshot" and ctx.period is not None and ctx.period.start and ctx.period.end_exclusive:
        if has_negated_date_pred and not extracted_intervals:
            _contradict(
                "WRONG_PERIOD_BOUNDS",
                "Điều kiện lọc ngày bị phủ định bằng `NOT (...)`, chọn phần bù ngoài phạm vi kỳ yêu cầu.",
                f"Dùng điều kiện dương `{expected_date_col or 'o_orderdate'} >= DATE '{ctx.period.start.isoformat()}' AND < DATE '{ctx.period.end_exclusive.isoformat()}'`.",
            )
        elif not extracted_intervals:
            if has_unparsed_date_pred:
                unproven_reasons.add("unproven_period")
            else:
                _contradict(
                    "MISSING_PERIOD_FILTER",
                    f"Phạm vi yêu cầu kỳ [{ctx.period.start.isoformat()}, {ctx.period.end_exclusive.isoformat()}) theo `{expected_date_col or ctx.date_role}`, nhưng truy vấn thiếu điều kiện lọc ngày có hiệu lực.",
                    f"Bổ sung điều kiện lọc `{expected_date_col or 'o_orderdate'} >= DATE '{ctx.period.start.isoformat()}' AND < DATE '{ctx.period.end_exclusive.isoformat()}'`.",
                )
        else:
            allowed_windows = {(ctx.period.start, ctx.period.end_exclusive)}
            if ctx.baseline is not None:
                allowed_windows.add((ctx.baseline.start, ctx.baseline.end_exclusive))
                allowed_windows.add(
                    (
                        min(ctx.baseline.start, ctx.period.start),
                        max(ctx.baseline.end_exclusive, ctx.period.end_exclusive),
                    )
                )
            mismatched_windows = [
                (lo.isoformat(), hi.isoformat())
                for (_col, lo, hi) in extracted_intervals
                if (lo, hi) not in allowed_windows
            ]
            where_scope_proven = _active_where_date_predicates_match_extracted_scope(
                active_where_nodes,
                expected_date_col,
                cte_info=cte_info,
                fallback_select=(
                    outer_select_root if isinstance(outer_select_root, exp.Select) else None
                ),
            )
            if where_scope_proven is False or (
                where_scope_proven is None and has_unparsed_date_pred
            ):
                unproven_reasons.add("unproven_period")
            if mismatched_windows:
                exp_strs = [f"[{s.isoformat()}, {e.isoformat()})" for s, e in sorted(allowed_windows)]
                _contradict(
                    "WRONG_PERIOD_BOUNDS",
                    f"Khoảng ngày trong SQL {mismatched_windows} không khớp phạm vi đã chuẩn hóa {exp_strs}.",
                    f"Dùng đúng khoảng loại trừ biên trên `[start, end_exclusive)`: {' hoặc '.join(exp_strs)}.",
                )
            elif ctx.baseline is not None and not is_multi_step:
                covered_spans = {(lo, hi) for (_c, lo, hi) in extracted_intervals}
                baseline_span = (ctx.baseline.start, ctx.baseline.end_exclusive)
                union_span = (
                    min(ctx.baseline.start, ctx.period.start),
                    max(ctx.baseline.end_exclusive, ctx.period.end_exclusive),
                )
                if baseline_span not in covered_spans and union_span not in covered_spans:
                    _contradict(
                        "WRONG_PERIOD_BOUNDS",
                        f"Truy vấn so sánh thiếu khoảng kỳ đối chiếu [{ctx.baseline.start.isoformat()}, {ctx.baseline.end_exclusive.isoformat()}).",
                        f"Bổ sung nhánh hoặc bộ lọc bao gồm cả kỳ đối chiếu [{ctx.baseline.start.isoformat()}, {ctx.baseline.end_exclusive.isoformat()}).",
                    )

    # Check baseline vs focal cohort filter parity in IF/CASE/FILTER branches
    if ctx.baseline is not None:
        branch_filters: list[set[tuple[str, str]]] = []
        for cond_node in parsed.find_all((exp.If, exp.Filter)):
            _dcol, lo, hi = _extract_interval_from_predicate(cond_node)
            if lo is not None and hi is not None:
                branch_filters.append(_extract_non_date_eq_filters(cond_node))
        if len(branch_filters) >= 2 and any(b != branch_filters[0] for b in branch_filters[1:]):
            _contradict(
                "BASELINE_COHORT_MISMATCH",
                "Các nhánh kỳ đối chiếu và kỳ trọng tâm đang áp dụng bộ lọc tập nền khác nhau.",
                "Đặt mọi bộ lọc phân khúc/khu vực/trạng thái dùng chung ở WHERE bên ngoài để 2 kỳ so sánh trên cùng tập nền.",
            )

    # 5. Conjunctive scope filters verification
    def _agg_branches_scope_status(
        col_short: str,
        eop: str,
        evals: list[str],
    ) -> Literal["matched", "contradicted_wrong", "contradicted_disjunct", "missing", "unverifiable"]:
        if (
            not isinstance(outer_select_root, exp.Select)
            or outer_select_root.args.get("group") is not None
            or outer_select_root.args.get("having") is not None
        ):
            return "missing"

        # Find outermost aggregates inside each projection without descending past an exp.Filter into its inner COUNT/SUM
        agg_nodes: list[exp.Expression] = []
        for proj in outer_select_root.expressions:
            if isinstance(proj, exp.Star):
                return "missing"
            raw_e = proj.this if isinstance(proj, exp.Alias) else proj
            exp_e = _expand_cte_expr(raw_e, outer_select_root, cte_info) if cte_info else raw_e
            root_e = exp_e if exp_e is not None else raw_e
            stack_e: list[exp.Expression] = [root_e]
            while stack_e:
                cur_n = stack_e.pop()
                if isinstance(cur_n, (exp.Filter, exp.Sum, exp.Count, exp.Avg, exp.Min, exp.Max)):
                    agg_nodes.append(cur_n)
                    continue
                for av in cur_n.args.values():
                    if isinstance(av, exp.Expression):
                        stack_e.append(av)
                    elif isinstance(av, list):
                        stack_e.extend(it for it in av if isinstance(it, exp.Expression))
        if not agg_nodes:
            return "missing"

        branch_statuses: list[str] = []
        for an in agg_nodes:
            cond_roots: list[exp.Expression] = []
            cur_a = _unwrap_lossless_expr(an)
            if isinstance(cur_a, exp.Filter):
                w_n = cur_a.args.get("expression")
                if isinstance(w_n, exp.Where):
                    w_n = w_n.this
                if w_n is None:
                    return "missing"
                cond_roots.append(w_n)
            elif isinstance(cur_a, (exp.Count, exp.Sum)):
                inner_a = _unwrap_lossless_expr(cur_a.this)
                if isinstance(inner_a, exp.If) and inner_a.this is not None:
                    f_raw = _unwrap_lossless_expr(inner_a.args.get("false"))
                    if f_raw is not None and not (isinstance(cur_a, exp.Count) and isinstance(f_raw, exp.Null)) and not (
                        isinstance(cur_a, exp.Sum) and _is_zero_or_null_ast(f_raw)
                    ):
                        return "missing"
                    cond_roots.append(inner_a.this)
                elif isinstance(inner_a, exp.Case):
                    ifs = inner_a.args.get("ifs") or []
                    d_raw = _unwrap_lossless_expr(inner_a.args.get("default"))
                    if not ifs or (d_raw is not None and not (isinstance(cur_a, exp.Count) and isinstance(d_raw, exp.Null)) and not (isinstance(cur_a, exp.Sum) and _is_zero_or_null_ast(d_raw))):
                        return "missing"
                    for if_n in ifs:
                        if if_n.this is None:
                            return "missing"
                        t_raw = _unwrap_lossless_expr(if_n.args.get("true"))
                        is_inactive_t = (isinstance(cur_a, exp.Count) and (t_raw is None or isinstance(t_raw, exp.Null))) or (
                            isinstance(cur_a, exp.Sum) and _is_zero_or_null_ast(t_raw)
                        )
                        if not is_inactive_t:
                            cond_roots.append(if_n.this)
                else:
                    return "missing"
            else:
                return "missing"
            if not cond_roots:
                return "missing"
            for cr in cond_roots:
                st_b, _ = _verify_conjunctive_scope_filter(col_short, eop, evals, [cr])
                branch_statuses.append(st_b)

        if "contradicted_disjunct" in branch_statuses:
            return "contradicted_disjunct"
        if "contradicted_wrong" in branch_statuses:
            return "contradicted_wrong"
        if "missing" in branch_statuses:
            return "missing"
        if all(st == "matched" for st in branch_statuses):
            return "matched"
        return "unverifiable"

    def _scope_hint_for_op(raw_col: str, eop: str, evals: list[str]) -> str:
        quoted = ", ".join(f"'{v}'" for v in evals)
        if eop in {"neq", "not_eq", "!=", "<>"}:
            return f"Giữ điều kiện `AND {raw_col} <> '{evals[0]}'` (hoặc `NOT IN ({quoted})`)."
        if eop in {"not_in", "notin"}:
            return f"Giữ điều kiện `AND {raw_col} NOT IN ({quoted})`."
        if eop == "in":
            return f"Giữ điều kiện `AND {raw_col} IN ({quoted})`."
        return f"Giữ điều kiện giao `AND {raw_col} = '{evals[0]}'` (hoặc `IN ({quoted})`)."

    for col_short, raw_col, eff_op, expected_vals in _effective_value_filters_by_col(ctx):
        if not expected_vals:
            _contradict(
                "CONTRADICTORY_SCOPE_FILTER",
                f"Phạm vi yêu cầu trên cột `{raw_col}` chứa các bộ lọc xung đột rỗng.",
                f"Thống nhất điều kiện lọc hợp lệ cho `{raw_col}`.",
            )
            continue
        f_status, f_msg = _verify_conjunctive_scope_filter(
            col_short, eff_op, expected_vals, active_where_nodes
        )
        if f_status == "missing":
            f_status = _agg_branches_scope_status(col_short, eff_op, expected_vals)
        hint_txt = _scope_hint_for_op(raw_col, eff_op, expected_vals)
        if f_status == "contradicted_disjunct":
            _contradict(
                "CONTRADICTORY_SCOPE_FILTER",
                f_msg or f"Điều kiện lọc `{col_short}` bị mở rộng bằng `OR` ngoài phạm vi {expected_vals}.",
                hint_txt,
            )
        elif f_status == "contradicted_wrong":
            _contradict(
                "WRONG_SCOPE_FILTER",
                f_msg or f"Điều kiện lọc `{col_short}` sai giá trị hoặc đảo dấu so với `{expected_vals}`.",
                hint_txt,
            )
        elif f_status == "missing":
            _contradict(
                "MISSING_SCOPE_FILTER",
                f"Phạm vi yêu cầu lọc `{raw_col} {eff_op} {expected_vals}`, nhưng truy vấn thiếu điều kiện lọc có hiệu lực.",
                hint_txt,
            )
        elif f_status == "unverifiable":
            unproven_reasons.add(f"unproven_filter:{col_short}")

    for flt in ctx.filters:
        op_low = (flt.operator or "eq").strip().lower()
        if op_low in {"eq", "in", "neq", "not_eq", "!=", "<>", "not_in", "notin"}:
            continue
        col_short = flt.column.split(".")[-1].lower()
        expected_vals = [
            str(v)
            for v in (flt.values if flt.values else ([flt.value] if flt.value is not None else []))
            if v is not None and str(v) != ""
        ]
        if not expected_vals:
            continue
        f_status, f_msg = _verify_conjunctive_scope_filter(
            col_short, flt.operator, expected_vals, active_where_nodes
        )
        if f_status == "contradicted_disjunct":
            _contradict(
                "CONTRADICTORY_SCOPE_FILTER",
                f_msg or f"Điều kiện lọc `{col_short}` bị mở rộng bằng `OR` ngoài phạm vi {expected_vals}.",
                f"Giữ điều kiện lọc `{flt.column} {flt.operator} {expected_vals[0]}'`.",
            )
        elif f_status == "missing":
            _contradict(
                "MISSING_SCOPE_FILTER",
                f"Phạm vi yêu cầu lọc `{flt.column} {flt.operator} {expected_vals}`, nhưng truy vấn thiếu điều kiện lọc có hiệu lực.",
                f"Bổ sung điều kiện cho `{flt.column}`.",
            )
        elif f_status == "unverifiable":
            unproven_reasons.add(f"unproven_filter:{col_short}")

    scope_predicate_status = _active_scope_predicate_status(
        active_where_nodes,
        parsed,
        {(flt.column or "").split(".")[-1].casefold() for flt in ctx.filters},
    )
    if scope_predicate_status == "proven_contradiction":
        _contradict(
            "CONTRADICTORY_SCOPE_FILTER",
            "Một điều kiện WHERE/JOIN hiệu lực luôn FALSE hoặc UNKNOWN, nên loại toàn bộ phạm vi đang yêu cầu.",
            "Loại bỏ điều kiện hằng sai hoặc NULL khỏi phạm vi truy vấn.",
        )
    elif scope_predicate_status == "unverifiable":
        unproven_reasons.add("unproven_scope_filter")

    # 5b. Unproven / contradictory WHERE-level NULL predicates (e.g. IS NULL on required keys or IS NOT NULL / tautology_nonnull dropping NULLs)
    has_outer_join = isinstance(outer_select_root, exp.Select) and any(
        (j.side or "").upper() in {"LEFT", "RIGHT", "FULL"}
        for j in outer_select_root.find_all(exp.Join)
    )
    base_required_nonnull: set[str] = (
        {c for c in _TPCH_REQUIRED_NONNULL_COLS if c.startswith("l_")}
        if has_outer_join
        else set(_TPCH_REQUIRED_NONNULL_COLS)
    )
    constrained_nonnull_cols: set[str] = set(eff_date_cols if extracted_intervals else set())
    for wroot in active_where_nodes:
        for clause in _split_effective_conjuncts(wroot):
            ocols = _outer_columns_of_expr(clause)
            if len(ocols) == 1:
                cname = next(iter(ocols))
                ev_nn = _classify_col_filter_conjunct(clause, cname)
                if ev_nn.kind in {"pos_set", "neg_set"}:
                    constrained_nonnull_cols.add(cname)
    for wroot in active_where_nodes:
        for clause in _split_effective_conjuncts(wroot):
            cu = _unwrap_expr(clause)
            if isinstance(cu, exp.Is) and isinstance(_unwrap_expr(cu.expression), exp.Null) and cu.this is not None:
                exp_tgt = (
                    _expand_cte_expr(cu.this, outer_select_root, cte_info)
                    if isinstance(outer_select_root, exp.Select) and cte_info
                    else cu.this
                ) or cu.this
                raw_cols = {(c.name or "").lower() for c in exp_tgt.find_all(exp.Column)}
                t_total, t_cols_q = _strict_total_nonnull_domain(exp_tgt)
                tcols = {c for _t, c in t_cols_q}
                if t_total and (tcols & (base_required_nonnull | constrained_nonnull_cols)):
                    _contradict(
                        "CONTRADICTORY_SCOPE_FILTER",
                        f"Điều kiện `IS NULL` trên cột bắt buộc `{sorted(tcols)}` loại bỏ toàn bộ bản ghi hợp lệ.",
                        "Xóa điều kiện `IS NULL` trên cột khóa/định lượng bắt buộc.",
                    )
                elif raw_cols:
                    unproven_reasons.add("unproven_null_filter")
            elif isinstance(cu, exp.Not) and isinstance(_unwrap_expr(cu.this), exp.Is):
                is_n = _unwrap_expr(cu.this)
                if isinstance(is_n, exp.Is) and isinstance(_unwrap_expr(is_n.expression), exp.Null) and is_n.this is not None:
                    exp_tgt = (
                        _expand_cte_expr(is_n.this, outer_select_root, cte_info)
                        if isinstance(outer_select_root, exp.Select) and cte_info
                        else is_n.this
                    ) or is_n.this
                    t_total, t_cols_q = _strict_total_nonnull_domain(exp_tgt)
                    tcols = {c for _t, c in t_cols_q}
                    raw_cols = {(c.name or "").lower() for c in exp_tgt.find_all(exp.Column)}
                    if raw_cols and (not t_total or not (tcols and tcols <= (base_required_nonnull | constrained_nonnull_cols))):
                        unproven_reasons.add("unproven_null_filter")
            else:
                ocols = _outer_columns_of_expr(cu)
                if len(ocols) == 1:
                    cname = next(iter(ocols))
                    if (
                        cname not in (base_required_nonnull | constrained_nonnull_cols)
                        and _classify_col_filter_conjunct(cu, cname).kind == "tautology_nonnull"
                    ):
                        unproven_reasons.add("unproven_null_filter")

    # 5c. Global Cast/TryCast audit: non-lossless/partial conversions degrade verification to unverifiable
    for cast_n in parsed.find_all(exp.Cast):
        enc_sel = cast_n.find_ancestor(exp.Select) or outer_select_root
        exp_cast = (
            _expand_cte_expr(cast_n, enc_sel, cte_info)
            if isinstance(enc_sel, exp.Select) and cte_info
            else cast_n
        ) or cast_n
        if not isinstance(exp_cast, exp.Cast):
            continue
        is_safe_cast = _is_lossless_total_cast(exp_cast) or (
            not isinstance(cast_n, exp.TryCast)
            and (_is_safe_rate_count_cast(exp_cast) or _is_safe_presentation_agg_cast(exp_cast))
        )
        if not is_safe_cast:
            unproven_reasons.add("unproven_cast_semantics")

    # 6. Zero denominator protection & COALESCE(..., 0) ban
    for coal in parsed.find_all(exp.Coalesce):
        if coal.this is not None and any(isinstance(n, exp.Div) for n in coal.this.walk()):
            fb_vals = [_extract_numeric_literal(e) for e in (coal.expressions or [])]
            if any(v == Decimal(0) for v in fb_vals):
                _contradict(
                    "COALESCED_ZERO_RATIO",
                    "Không bọc phép chia trong `COALESCE(..., 0)` vì biến tỷ lệ mẫu số 0 (undefined) thành `0%`.",
                    "Bỏ `COALESCE(..., 0)` bên ngoài phép chia; chỉ dùng `NULLIF(denominator, 0)` để mẫu số 0 trả `NULL`.",
                )
    for div_node in parsed.find_all(exp.Div):
        denom = _unwrap_lossless_expr(div_node.expression)
        denom_lit = _extract_numeric_literal(denom)
        if denom_lit is not None and denom_lit != Decimal(0):
            continue
        has_nullif = isinstance(denom, exp.Nullif) or (
            denom is not None and any(isinstance(n, exp.Nullif) for n in denom.walk())
        )
        # Check enclosing CASE WHEN denom > 0 / != 0
        has_case_guard = False
        parent = div_node.parent
        while parent is not None:
            if isinstance(parent, exp.If):
                cond_sql = parent.this.sql(dialect="duckdb").lower() if parent.this else ""
                if "> 0" in cond_sql or "!= 0" in cond_sql or "<> 0" in cond_sql:
                    has_case_guard = True
                    break
            parent = parent.parent
        if not has_nullif and not has_case_guard:
            # Allow division inside outer CTE if denominator was already HAVING > 0 or safe
            _contradict(
                "UNSAFE_ZERO_DENOMINATOR",
                "Phép chia chưa được bảo vệ trước mẫu số 0 bằng `NULLIF(..., 0)`.",
                "Bọc mẫu số trong `NULLIF(..., 0)`.",
            )

    # 7. Sample floor HAVING / outer filter check
    if geographic_scope and (
        parsed.find(exp.TableSample)
        or parsed.args.get("offset")
        or parsed.args.get("distinct")
        or parsed.args.get("qualify")
    ):
        _contradict(
            "UNREQUESTED_SCOPE_REDUCTION",
            "Truy vấn địa lý có lấy mẫu, bỏ dòng hoặc biến đổi tập nhóm ngoài phạm vi đã chứng minh.",
            "Bỏ TABLESAMPLE, OFFSET, DISTINCT hoặc QUALIFY khỏi truy vấn địa lý.",
        )

    if ctx.sample_floor is not None:
        if not isinstance(outer_select_root, exp.Select) or not _matches_sample_floor(
            outer_select_root, cte_info, ctx.sample_floor
        ):
            _contradict(
                "WRONG_SAMPLE_FLOOR",
                "Không chứng minh được ngưỡng mẫu trên đúng số dòng của từng nhóm.",
                f"Áp dụng COUNT(*) với ngưỡng {ctx.sample_floor.operator} "
                f"{ctx.sample_floor.min_count} trước khi xếp hạng.",
            )
    elif geographic_scope and parsed.args.get("having") is not None:
        _contradict(
            "UNREQUESTED_HAVING",
            "HAVING lọc nhóm ngoài phạm vi đã yêu cầu.",
            "Bỏ điều kiện HAVING không được yêu cầu.",
        )

    # 8. Grouping, Sort direction, Rounded Ratio Sort, and Limits
    outer_select = parsed if isinstance(parsed, exp.Select) else parsed.find(exp.Select)
    is_totals_subtask = _is_totals_only_subtask(ctx, task, is_multi_step)
    outer_group = outer_select.args.get("group") if isinstance(outer_select, exp.Select) else None
    has_outer_group_by = bool(outer_group and outer_group.expressions)
    has_any_group_by = has_outer_group_by or any(
        bool(s.args.get("group")) for s in parsed.find_all(exp.Select)
    )
    if not is_totals_subtask:
        if (
            not is_multi_step
            and any(r.objective_kind == "time_series" for r in ctx.requirements)
            and isinstance(parsed, exp.Select)
            and not parsed.find(exp.Union)
            and calendar_group_column(sql, ctx) is None
        ):
            if not has_any_group_by and not parsed.args.get("with_"):
                _contradict(
                    "MISSING_TIME_SERIES_PROJECTION",
                    "SQL tổng hợp chưa phân nhóm theo thời gian.",
                    "Dùng DATE_TRUNC theo grain trên cột ngày của phạm vi, chiếu và GROUP BY biểu thức đó.",
                )
            else:
                unproven_reasons.add("unproven_time_series_projection")
        part_key_ranking = (
            "part_retail_price" in metric_ids
            and {d.lower() for d in ctx.dimensions} <= {"part.p_partkey", "p_partkey"}
            and bool(ctx.dimensions)
            and isinstance(outer_select, exp.Select)
            and not has_any_group_by
        )
        if part_key_ranking:
            projected_keys = {
                node.name.lower()
                for projection in outer_select.expressions
                if isinstance((node := projection.this if isinstance(projection, exp.Alias) else projection), exp.Column)
            }
            if "p_partkey" not in projected_keys:
                _contradict(
                    "MISSING_ENTITY_KEY",
                    "Xếp hạng linh kiện cần trả khóa p_partkey để phân biệt các tên trùng.",
                    "Chiếu p_partkey cùng giá bán lẻ của từng linh kiện.",
                )
        if ctx.dimensions and not has_any_group_by and not part_key_ranking:
            _contradict(
                "MISSING_GROUP_DIMENSION",
                f"Phạm vi yêu cầu phân nhóm theo {ctx.dimensions}, nhưng SQL không có GROUP BY.",
                f"Thêm `GROUP BY` cho chiều {', '.join(ctx.dimensions)}.",
            )
        elif (
            not ctx.dimensions and ctx.baseline is None and not is_multi_step and has_outer_group_by
            and not any(r.objective_kind == "time_series" for r in ctx.requirements)
        ):
            _contradict(
                "UNEXPECTED_GROUP_DIMENSION",
                "Phạm vi chỉ yêu cầu tổng toàn tập (dimensions = []), không tự thêm GROUP BY.",
                "Bỏ GROUP BY để trả 1 dòng tổng hợp duy nhất.",
            )

    if isinstance(outer_select, exp.Select):
        order_node = outer_select.args.get("order")
        question = ctx.original_question.casefold()
        contribution_ranking = (
            ctx.baseline is not None
            and bool(ctx.dimensions)
            and not is_totals_subtask
            and not (is_multi_step and any(r.notes == "late_line_contribution" for r in ctx.requirements))
            and ("đóng góp" in question or "contribution" in question)
            and any(word in question for word in ("nhiều nhất", "lớn nhất", "ít nhất", "thấp nhất", "xếp", "top", "highest", "largest", "least", "rank"))
        )
        if contribution_ranking:
            delta_expr = None
            if order_node and order_node.expressions:
                _, delta_expr = _resolve_order_by_expression(
                    order_node.expressions[0].this, outer_select, select_alias_map, cte_map
                )
            proven_delta = False
            if delta_expr is not None and ctx.baseline and ctx.period:
                expr = _unwrap_lossless_expr(delta_expr)
                if isinstance(expr, exp.Sub):
                    base_col, focal_col, _, _ = _detect_period_columns(
                        list(select_alias_map), ctx, sql=sql
                    )
                    def expanded_operand(node: exp.Expression) -> exp.Expression:
                        node = _unwrap_lossless_expr(node)
                        if isinstance(node, exp.Column) and not node.table:
                            node = select_alias_map.get(node.name.casefold(), node)
                        return _unwrap_lossless_expr(node)

                    if base_col and focal_col:
                        left, right = expanded_operand(expr.left), expanded_operand(expr.right)
                        focal = _unwrap_lossless_expr(select_alias_map[focal_col.casefold()])
                        base = _unwrap_lossless_expr(select_alias_map[base_col.casefold()])
                        proven_delta = left == focal and right == base
            if order_node and order_node.expressions:
                ascending = not bool(order_node.expressions[0].args.get("desc"))
                wants_ascending = any(word in question for word in ("ít nhất", "thấp nhất", "least", "lowest", "smallest"))
                proven_delta = proven_delta and ascending == wants_ascending
                dimensions = get_dimensions()
                dimension_columns = [
                    (dimensions[d].column if d in dimensions else d.split(".")[-1]).casefold()
                    for d in ctx.dimensions
                ]
                tie_breakers = order_node.expressions[1:]
                proven_tie = len(tie_breakers) >= len(dimension_columns)
                for expected_column, tie in zip(dimension_columns, tie_breakers, strict=False):
                    _, tie_expr = _resolve_order_by_expression(
                        tie.this, outer_select, select_alias_map, cte_map
                    )
                    tie_expr = _unwrap_lossless_expr(tie_expr)
                    if (
                        not isinstance(tie_expr, exp.Column)
                        or tie_expr.name.casefold() != expected_column
                        or tie.args.get("desc")
                    ):
                        proven_tie = False
                        break
                proven_delta = proven_delta and proven_tie
            if not proven_delta:
                _contradict(
                    "CONTRIBUTION_SORT_UNPROVEN",
                    "Thứ tự đóng góp cần dựa trên chênh lệch giữa hai kỳ.",
                    "Sắp xếp theo biểu thức kỳ trọng tâm trừ kỳ gốc, dùng các giá trị chưa làm tròn.",
                )
        if (
            ctx.sort is not None
            and not is_totals_subtask
            and (order_node is None or not order_node.expressions)
            and ctx.top_n is not None
            and not parsed.find(exp.Window)
        ):
            _contradict(
                "MISSING_SORT_ORDER",
                f"Truy vấn xếp hạng `top_n = {ctx.top_n}` thiếu mệnh đề `ORDER BY` theo `{ctx.sort.by}`.",
                f"Thêm `ORDER BY` theo chỉ số `{ctx.sort.by} {ctx.sort.direction.upper()}`.",
            )
        if order_node is not None and order_node.expressions:
            first_ordered = order_node.expressions[0]
            if ctx.sort is not None and not is_totals_subtask:
                actual_dir = "desc" if first_ordered.args.get("desc") else "asc"
                if actual_dir != ctx.sort.direction:
                    _contradict(
                        "WRONG_SORT_DIRECTION",
                        f"Hướng sắp xếp SQL ({actual_dir.upper()}) ngược với yêu cầu ({ctx.sort.direction.upper()}).",
                        f"Đổi hướng ORDER BY cột chính thành `{ctx.sort.direction.upper()}`.",
                    )
                semantic_metrics = get_semantic_metrics()

                ord_alias, ord_expr = _resolve_order_by_expression(
                    first_ordered.this,
                    outer_select,
                    select_alias_map,
                    cte_map,
                )
                is_wrong_sort_metric, actual_sort_label = _is_sort_expr_mismatch(
                    ctx.sort.by,
                    ord_alias,
                    ord_expr,
                    ctx,
                    set(semantic_metrics.keys()),
                )
                if is_wrong_sort_metric:
                    _contradict(
                        "WRONG_SORT_METRIC",
                        f"ORDER BY đang sắp xếp theo `{actual_sort_label}` thay vì chỉ số yêu cầu `{ctx.sort.by}`.",
                        f"Sắp xếp cột chính trong ORDER BY theo `{ctx.sort.by}` ({ctx.sort.direction.upper()}).",
                    )
            for ord_expr in order_node.expressions:
                rounded_prec = _expr_resolves_to_rounded_div(ord_expr.this, select_alias_map)
                if rounded_prec is not None:
                    _contradict(
                        "RANKING_ROUNDED_EXPRESSION",
                        f"ORDER BY đang sắp xếp theo tỷ số đã `ROUND(..., {rounded_prec})`, dễ làm hòa giả và đảo thứ hạng chính xác.",
                        "Sắp xếp theo tỷ số nguyên bản chưa làm tròn `CAST(numerator AS DOUBLE) / NULLIF(denominator, 0)` + tie-breaker.",
                    )
                    break

        limit_node = outer_select.args.get("limit")
        limit_val: int | None = None
        if limit_node is not None and limit_node.expression is not None:
            lit = _extract_numeric_literal(limit_node.expression)
            if lit is not None:
                limit_val = int(lit)
        if not is_totals_subtask:
            if ctx.top_n is not None:
                if limit_val is not None and limit_val != ctx.top_n:
                    _contradict(
                        "WRONG_TOP_N_LIMIT",
                        f"Truy vấn dùng `LIMIT {limit_val}` không khớp `top_n = {ctx.top_n}`.",
                        f"Sửa thành `LIMIT {ctx.top_n}` (hoặc lọc rank <= {ctx.top_n}).",
                    )
                elif limit_val is None and not parsed.find(exp.Window):
                    _contradict(
                        "WRONG_TOP_N_LIMIT",
                        f"Truy vấn thiếu `LIMIT {ctx.top_n}` theo yêu cầu `top_n = {ctx.top_n}`.",
                        f"Thêm `LIMIT {ctx.top_n}`.",
                    )
            elif (
                (ctx.dimensions or is_multi_step)
                and has_any_group_by
                and limit_val is not None
                and limit_val < default_row_limit
            ):
                _contradict(
                    "UNREQUESTED_SQL_LIMIT",
                    f"Không tự thêm `LIMIT {limit_val}` khi người dùng không yêu cầu top-N (làm mất phân phối/xếp hạng đầy đủ).",
                    "Xóa mệnh đề `LIMIT` để trả về đầy đủ toàn bộ các nhóm hợp lệ.",
                )

    if findings:
        feedback = "\n".join(
            f"- [{f.code}] {f.message} Hướng sửa: {f.repair_hint or ''}".strip()
            for f in findings
        )
        return PreExecutionVerificationResult(
            is_accepted=False,
            proof_level="proven_contradiction",
            findings=findings,
            feedback_message=feedback,
            column_unit_overrides=column_unit_overrides,
            is_equivalent_form=is_equivalent,
            column_metric_bindings=column_metric_bindings,
        )

    # Complex constructs where AST equivalence isn't exhaustively proven -> accepted as unverifiable (not rejected!)
    has_complex_sql = (
        any(m.definition_source != "catalog" for m in ctx.metrics)
        or bool(unproven_reasons)
        or bool(list(parsed.find_all(exp.Window)))
        or bool(parsed.find(exp.Qualify))
        or isinstance(parsed, exp.Union)
    )
    proof: ProofLevel = (
        "unverifiable"
        if has_complex_sql
        else ("equivalent_match" if is_equivalent else "proven_match")
    )
    return PreExecutionVerificationResult(
        is_accepted=True,
        proof_level=proof,
        findings=[],
        feedback_message=None,
        column_unit_overrides=column_unit_overrides,
        is_equivalent_form=is_equivalent,
        column_metric_bindings=column_metric_bindings,
    )

_PII_RESTRICTED_COLUMNS: frozenset[str] = frozenset(
    {"c_phone", "c_address", "c_acctbal", "s_phone", "s_address", "s_acctbal"}
)


def _has_pii_column_reference(tree: exp.Expression) -> bool:
    for col in tree.find_all(exp.Column):
        if (col.name or "").lower() in _PII_RESTRICTED_COLUMNS:
            return True
    return False


def _resolve_order_by_expression(
    ordered_expr: exp.Expression,
    outer_select: exp.Select,
    select_alias_map: Mapping[str, exp.Expression],
    cte_map: Mapping[str, exp.Expression],
) -> tuple[str, exp.Expression]:
    """Unwrap positional ORDER BY / SELECT alias / one-hop CTE alias to the underlying AST expression."""
    cur = _unwrap_lossless_expr(ordered_expr)
    alias_name = (ordered_expr.alias_or_name or "").lower()
    if cur is not None:
        lit_pos = _extract_numeric_literal(cur)
        if lit_pos is not None and lit_pos == int(lit_pos):
            pos = int(lit_pos)
            if 1 <= pos <= len(outer_select.expressions):
                proj = outer_select.expressions[pos - 1]
                alias_name = (proj.alias_or_name or "").lower()
                resolved = proj.this if isinstance(proj, exp.Alias) else proj
                return alias_name, resolved

    if isinstance(cur, exp.Column):
        cname = (cur.name or "").lower()
        alias_name = alias_name or cname
        if cname in select_alias_map:
            resolved = select_alias_map[cname]
            inner = _unwrap_lossless_expr(resolved)
            if isinstance(inner, exp.Column) and (inner.name or "").lower() == cname:
                # Try one-hop CTE alias lookup when outer SELECT selects CTE column directly
                for cte_node in cte_map.values():
                    cte_sel = cte_node if isinstance(cte_node, exp.Select) else cte_node.find(exp.Select)
                    if isinstance(cte_sel, exp.Select):
                        for proj in cte_sel.expressions:
                            if (proj.alias_or_name or "").lower() == cname:
                                return cname, (proj.this if isinstance(proj, exp.Alias) else proj)
            return cname, resolved
        for cte_node in cte_map.values():
            cte_sel = cte_node if isinstance(cte_node, exp.Select) else cte_node.find(exp.Select)
            if isinstance(cte_sel, exp.Select):
                for proj in cte_sel.expressions:
                    if (proj.alias_or_name or "").lower() == cname:
                        return cname, (proj.this if isinstance(proj, exp.Alias) else proj)
    return alias_name, (cur if cur is not None else ordered_expr)


def _is_sort_expr_mismatch(
    sort_target: str,
    ord_alias: str,
    ord_expr: exp.Expression,
    ctx: AnalysisContext,
    semantic_metric_ids: set[str],
) -> tuple[bool, str]:
    """Return `(is_mismatch, actual_label)` when `ORDER BY` primary expression contradicts `ctx.sort.by`."""
    target = sort_target.strip().lower().split(".")[-1]
    expr_sql = ord_expr.sql(dialect="duckdb").lower()
    ord_cols = {(c.name or "").lower() for c in ord_expr.find_all(exp.Column)}
    tokens = " ".join(sorted({ord_alias, *ord_cols, expr_sql}))
    has_div = isinstance(ord_expr, exp.Div) or any(isinstance(n, exp.Div) for n in ord_expr.walk())
    has_ratio = _detect_ratio_scale_from_expr(ord_expr) is not None or has_div
    has_count = isinstance(ord_expr, exp.Count) or any(isinstance(n, exp.Count) for n in ord_expr.walk())
    has_sum = isinstance(ord_expr, exp.Sum) or any(isinstance(n, exp.Sum) for n in ord_expr.walk())
    has_avg = isinstance(ord_expr, exp.Avg) or any(isinstance(n, exp.Avg) for n in ord_expr.walk())
    label = ord_alias or expr_sql

    if ctx.baseline is not None and target in semantic_metric_ids:
        pure_dim_cols = {"c_mktsegment", "r_name", "n_name", "s_name", "c_name", "p_name", "o_orderpriority"}
        if not (has_div or has_count or has_sum or has_avg) and ord_cols and ord_cols <= pure_dim_cols and not any(
            k in tokens for k in ("delta", "diff", "change", "focal", "baseline", "rev", "count", "rate", "qty", "val")
        ):
            return True, label
        return False, label

    if target in {"late_delivery_rate", "return_flag_rate"}:
        if has_ratio:
            return False, label
        if (has_count or has_sum) and not has_div:
            return True, label
        if any(k in tokens for k in ("rate", "pct", "percent", "ratio", "ty_le", "tile")):
            return False, label
        return True, label

    if target in {"net_revenue", "gross_revenue", "revenue_with_tax", "discount_amount"}:
        has_rev_signal = any(
            k in tokens
            for k in (
                "l_extendedprice",
                "o_totalprice",
                "l_discount",
                "rev",
                "sales",
                "spend",
                "amount",
                "discount",
                "val",
                "chi_tieu",
                "doanh_thu",
                "gross",
                "net",
            )
        )
        if has_rev_signal and not (has_ratio and _detect_ratio_scale_from_expr(ord_expr) is not None):
            return False, label
        if has_count or has_ratio or ord_cols or expr_sql:
            return True, label

    if target == "order_count":
        if any(k in tokens for k in ("count", "order", "cnt", "don_hang")) and "l_extendedprice" not in ord_cols:
            return False, label
        return True, label

    if target == "line_quantity":
        if any(k in tokens for k in ("l_quantity", "qty", "quantity", "so_luong")):
            return False, label
        return True, label

    if target == "inventory_value":
        if ("ps_supplycost" in ord_cols or any(k in tokens for k in ("inventory", "value", "ton_kho", "gia_tri"))) and not has_count:
            return False, label
        return True, label

    if target == "average_order_value":
        if has_div or has_avg or any(k in tokens for k in ("aov", "avg", "average", "trung_binh")):
            return False, label
        return True, label

    if target not in semantic_metric_ids and (has_sum or has_count or has_avg or has_div) and target not in tokens:
        return True, label
    return False, label


def _is_totals_only_subtask(ctx: AnalysisContext, task: Any | None, is_multi_step: bool) -> bool:
    if task is None:
        return False
    if getattr(task, "task_id", None) == "verify_totals":
        return True
    if not is_multi_step:
        return False
    desc = (getattr(task, "description", "") or "").lower()
    return bool(
        ctx.baseline is not None
        and any(tok in desc for tok in ("tổng", "total", "overall", "tiền đề", "premise", "kiểm chứng"))
        and not any(tok in desc for tok in ("phân rã", "breakdown", "theo chiều", "theo phân khúc", "theo khu vực"))
    )
