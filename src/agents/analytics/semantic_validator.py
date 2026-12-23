"""Deterministic Semantic Result Validator (Layer 3 - Phase 3 & Post-Review Overhaul).

Kiểm tra tính đúng đắn ngữ nghĩa của kết quả truy vấn SQL sau khi thực thi trên DuckDB:
1. Kiểm tra NULL trên các cột hàm tổng hợp (SUM, AVG, MIN, MAX) dựa trên AST sqlglot,
   không đoán mò qua alias chuỗi.
2. Phân tích nguyên nhân khi row_count == 0:
   - Điều kiện thời gian nằm ngoài khoảng dữ liệu TPC-H (1992 - 1998):
     * Nếu người dùng chủ ý hỏi năm đó (năm xuất hiện trong câu hỏi): coi là kết quả rỗng hợp lệ (no_data).
     * Nếu model tự sinh năm ngoài biên không do người dùng yêu cầu: báo lỗi ngữ nghĩa để tự sửa.
   - Giá trị danh mục bị sai chính tả (typo như 'AUTOMOBLIE') hoặc dùng alias (như 'AUTO'):
     * Chỉ kiểm tra trên đúng cột thuộc CATEGORICAL_REGISTRY trong mệnh đề so sánh (WHERE / HAVING).
     * Bỏ qua các string literal nằm trong SELECT, CASE WHEN hoặc cột không liên quan.
3. Hoạt động bằng quy tắc Python và AST, không gọi LLM. Probe chỉ sử dụng
   connector thực thi được caller cung cấp, không mở kho dữ liệu cấu hình mặc định.
"""

from __future__ import annotations

import difflib
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Final

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from src.utils.categorical_search import CATEGORICAL_REGISTRY
from src.utils.numeric_values import parse_typed_number

logger = logging.getLogger(__name__)

# Phạm vi thời gian chuẩn của TPC-H benchmark (Orders & Lineitem)
TPCH_MIN_YEAR: Final[int] = 1992
TPCH_MAX_YEAR: Final[int] = 1998


@dataclass
class SemanticValidationResult:
    """Kết quả xác minh ngữ nghĩa sau thực thi."""

    is_valid: bool
    error_type: str | None = None
    actionable_feedback: str | None = None


def _probe_aggregate_input(
    select: exp.Select,
    connector: Any,
    aggregate: exp.AggFunc | None = None,
    output_select: exp.Select | None = None,
    probe_executor: Callable[[str], bool | None] | None = None,
) -> bool | None:
    """Return whether the aggregate's effective input exists, or None on failure."""
    probe = select.copy()
    aliases = [
        projection.copy()
        for projection in select.selects
        if projection.alias
        and not any(
            agg.find_ancestor(exp.Select) is select
            for agg in projection.find_all(exp.AggFunc)
        )
    ]
    probe.set("expressions", [exp.Literal.number(1), *aliases])
    for clause in (
        "group",
        "having",
        "order",
        "qualify",
        "distinct",
        "limit",
        "offset",
        "windows",
    ):
        probe.set(clause, None)
    if aggregate is not None:
        filtered = aggregate.find_ancestor(exp.Filter)
        if filtered is not None and filtered.find_ancestor(exp.Select) is select:
            condition = filtered.expression
            predicate = (
                condition.this if isinstance(condition, exp.Where) else condition
            )
            probe.where(predicate.copy(), append=True, copy=False)
    probe.set("limit", exp.Limit(expression=exp.Literal.number(1)))

    if output_select is not None and output_select is not select:
        # Keep the outer query's predicates, aliases and visible-row limit while
        # evaluating the inner input in its original correlated environment.
        outer = output_select.copy()
        flag = "__semantic_input_exists"
        while flag in outer.named_selects:
            flag += "_"
        outer.select(exp.alias_(exp.Exists(this=probe), flag), append=True, copy=False)
        probe = (
            exp.select("1")
            .from_(outer.subquery("__semantic_rows"))
            .where(exp.column(flag))
            .limit(1)
        )
    else:
        ancestor = select.parent
        while ancestor:
            if isinstance(ancestor, exp.Query) and ancestor.args.get("with_"):
                wrapper = (
                    exp.select("1").from_(probe.subquery("__semantic_rows")).limit(1)
                )
                wrapper.set("with_", ancestor.args["with_"].copy())
                probe = wrapper
            ancestor = ancestor.parent

    try:
        if probe_executor is not None:
            return probe_executor(probe.sql("duckdb"))
        result = connector.execute_query(probe.sql("duckdb"), timeout_seconds=3)
        if result.success and isinstance(result.data, list):
            return bool(result.data)
    except Exception as exc:  # noqa: BLE001
        logger.debug("Semantic input verification failed: %s", exc)
    return None


def validate_execution_semantics(
    sql: str,
    data: list[dict[str, Any]] | None,
    columns: list[str] | None,
    row_count: int,
    question: str = "",
    db_connector: Any | None = None,
    column_types: dict[str, dict[str, Any]] | None = None,
    probe_executor: Callable[[str], bool | None] | None = None,
) -> SemanticValidationResult:
    """Xác minh ngữ nghĩa kết quả thực thi SQL bằng các quy tắc tất định kết hợp AST.

    Args:
        sql: Câu lệnh SQL đã thực thi.
        data: Dữ liệu kết quả từ database.
        columns: Danh sách tên cột kết quả.
        row_count: Số lượng dòng trả về.
        question: Câu hỏi ban đầu của người dùng (tùy chọn).
        db_connector: Connector của truy vấn đã thực thi, dùng để xác minh tập đầu vào khi cần.

    Returns:
        SemanticValidationResult với is_valid=True nếu hợp lệ, False kèm feedback nếu có lỗi ngữ nghĩa.
    """
    clean_sql = sql.strip() if sql else ""
    if not clean_sql:
        return SemanticValidationResult(is_valid=True)

    # Phân tích AST của câu lệnh SQL bằng sqlglot dialect duckdb
    parsed_ast: exp.Expression | None = None
    is_scalar_agg = False
    filtering_nodes: list[exp.Expression] = []
    result_selects: list[exp.Select] = []
    output_columns = columns or (list(data[0]) if data else [])
    result_columns: list[list[str] | None] = []
    result_names: list[dict[str, str]] = []

    try:
        parsed_ast = sqlglot.parse_one(clean_sql, read="duckdb")
        if parsed_ast:
            for select in parsed_ast.find_all(exp.Select):
                # Projection subqueries and aggregate FILTER clauses do not filter output rows.
                ancestor: exp.Expression = select
                presentation_only = False
                while ancestor.parent:
                    if (
                        isinstance(ancestor.parent, exp.Select)
                        and ancestor.arg_key == "expressions"
                    ):
                        presentation_only = True
                        break
                    ancestor = ancestor.parent
                if not presentation_only:
                    for clause in ("where", "having"):
                        if node := select.args.get(clause):
                            filtering_nodes.append(node)

            pending_queries: list[
                tuple[exp.Expression, list[str] | None, dict[str, str]]
            ] = [(parsed_ast, output_columns, {})]
            while pending_queries:
                query, mapped_columns, named_columns = pending_queries.pop()
                if isinstance(query, exp.Select):
                    result_selects.append(query)
                    result_columns.append(mapped_columns)
                    result_names.append(named_columns)
                elif isinstance(query, exp.Subquery):
                    pending_queries.append((query.this, mapped_columns, named_columns))
                elif isinstance(query, exp.SetOperation):
                    if query.args.get("by_name"):
                        names = query.named_selects
                        if mapped_columns is not None and len(names) == len(
                            mapped_columns
                        ):
                            lookup = dict(
                                zip(
                                    (n.casefold() for n in names),
                                    mapped_columns,
                                    strict=True,
                                )
                            )
                        else:
                            lookup = named_columns or {
                                c.casefold(): c
                                for c in (mapped_columns or output_columns)
                            }
                        for child in (query.expression, query.this):
                            child_names = child.named_selects
                            child_columns = (
                                [lookup[n.casefold()] for n in child_names]
                                if "*" not in child_names
                                and all(n.casefold() in lookup for n in child_names)
                                and (
                                    not isinstance(child, exp.Select)
                                    or len(child_names) == len(child.selects)
                                )
                                else None
                            )
                            pending_queries.append((child, child_columns, lookup))
                    else:
                        pending_queries.extend(
                            (
                                (query.expression, mapped_columns, named_columns),
                                (query.this, mapped_columns, named_columns),
                            )
                        )

            scalar_scopes = []
            for select in result_selects:
                has_select_aggs = any(
                    agg.find_ancestor(exp.Select) is select
                    and not projection.find(exp.Window)
                    for projection in select.selects
                    for agg in projection.find_all(exp.AggFunc)
                )
                scalar_scopes.append(has_select_aggs and not select.args.get("group"))
            is_scalar_agg = bool(scalar_scopes) and all(scalar_scopes)
    except ParseError as exc:
        logger.debug("Không thể parse AST trong semantic_validator: %s", exc)

    # =========================================================================
    # Quy tắc 1: Kiểm tra NULL trên các cột hàm tổng hợp (SUM, AVG, MIN, MAX)
    # =========================================================================
    all_aggs_null = False
    all_metrics_null = False
    has_zero_count = False
    input_empty: bool | None = None
    agg_columns: set[str] = set()
    count_columns: set[str] = set()
    input_count_columns: set[str] = set()
    scope_input_counts: list[set[str]] = []
    metric_inputs: dict[str, list[tuple[exp.Select, exp.AggFunc, exp.Select]]] = {}

    if data and row_count > 0:
        for select, mapped_columns, named_columns in zip(
            result_selects, result_columns, result_names, strict=True
        ):
            input_counts_for_scope: set[str] = set()
            projections = select.selects
            star_positions = [
                index
                for index, projection in enumerate(projections)
                if projection.is_star
            ]
            for index, projection in enumerate(projections):
                if projection.find(exp.Window):
                    # Source-row counts cannot establish a window frame's cardinality.
                    continue
                aggregates = [
                    agg
                    for agg in projection.find_all(exp.AggFunc)
                    if agg.find_ancestor(exp.Select) is select
                ]
                owner = select
                if not aggregates:
                    subqueries = [
                        subquery
                        for subquery in projection.find_all(exp.Subquery)
                        if subquery.find_ancestor(exp.Select) is select
                    ]
                    if len(subqueries) == 1 and isinstance(
                        subqueries[0].this, exp.Select
                    ):
                        owner = subqueries[0].this
                        aggregates = [
                            agg
                            for expression in owner.selects
                            for agg in expression.find_all(exp.AggFunc)
                            if agg.find_ancestor(exp.Select) is owner
                            and not agg.find_ancestor(exp.Window)
                        ]
                if not aggregates:
                    continue

                # Stars expand to several columns. Anchor projections before/after them;
                # use names only when multiple stars make an intermediate position ambiguous.
                position: int | None = None
                if mapped_columns is not None and (
                    not star_positions or index < star_positions[0]
                ):
                    position = index
                elif mapped_columns is not None and index > star_positions[-1]:
                    position = len(mapped_columns) - (len(projections) - index)

                column = None
                if (
                    position is not None
                    and mapped_columns is not None
                    and 0 <= position < len(mapped_columns)
                ):
                    column = mapped_columns[position]
                else:
                    names = {
                        projection.alias_or_name.casefold(),
                        projection.sql().casefold(),
                    }
                    matches = list(
                        {named_columns[n] for n in names if n in named_columns}
                    )
                    if not matches:
                        matches = [c for c in output_columns if c.casefold() in names]
                    if len(matches) == 1:
                        column = matches[0]
                if column is None:
                    return SemanticValidationResult(
                        is_valid=False,
                        error_type="SEMANTIC_VERIFICATION_FAILED",
                        actionable_feedback="Unable to identify the aggregate output column reliably.",
                    )
                agg_columns.add(column)
                if all(isinstance(agg, exp.Count) for agg in aggregates):
                    count_columns.add(column)
                else:
                    metric_inputs.setdefault(column, []).extend(
                        (owner, agg, select)
                        for agg in aggregates
                        if not isinstance(agg, exp.Count)
                    )

                expression = (
                    projection.this if isinstance(projection, exp.Alias) else projection
                )
                if (
                    owner is select
                    and isinstance(expression, exp.Count)
                    and isinstance(expression.this, (exp.Star, exp.Literal))
                ):
                    input_counts_for_scope.add(column)
            scope_input_counts.append(input_counts_for_scope)

        if scope_input_counts and (len(result_selects) == 1 or is_scalar_agg):
            input_count_columns = set.intersection(*scope_input_counts)

        if parsed_ast is None:
            # Fallback nếu AST parse không được
            agg_fallback_kw = (
                "sum",
                "avg",
                "total",
                "revenue",
                "min",
                "max",
                "count",
            )
            agg_columns = {
                c
                for c in output_columns
                if any(kw in c.lower() for kw in agg_fallback_kw)
            }
            count_columns = {c for c in agg_columns if "count" in c.lower()}

        all_aggs_null = bool(agg_columns) and all(
            row.get(column) is None for column in agg_columns for row in data
        )
        metric_columns = agg_columns - count_columns
        all_metrics_null = bool(metric_columns) and all(
            row.get(column) is None for column in metric_columns for row in data
        )
        has_zero_count = any(
            parse_typed_number(
                row.get(column),
                column_types.get(column) if column_types else None,
            )
            == 0
            for column in count_columns
            for row in data
        )
        raw_input_counts = [
            (
                row.get(column),
                parse_typed_number(
                    row.get(column),
                    column_types.get(column) if column_types else None,
                ),
            )
            for column in input_count_columns
            for row in data
        ]
        if raw_input_counts and all(
            parsed is not None for _, parsed in raw_input_counts
        ):
            parsed_counts = [
                parsed for _, parsed in raw_input_counts if parsed is not None
            ]
            if any(value > 0 for value in parsed_counts):
                input_empty = False
            elif all(value == 0 for value in parsed_counts):
                input_empty = True

        null_columns = (
            metric_columns
            if all_metrics_null
            else agg_columns
            if all_aggs_null
            else set()
        )
        if null_columns and input_empty is not True:
            for column in null_columns:
                for owner, aggregate, output_select in metric_inputs.get(column, []):
                    filtered = aggregate.find_ancestor(exp.Filter)
                    if owner is not output_select or filtered is not None:
                        if probe_executor is None and db_connector is None:
                            return SemanticValidationResult(
                                False,
                                "SEMANTIC_VERIFICATION_FAILED",
                                "Unable to verify the aggregate's effective input.",
                            )
                        has_input = _probe_aggregate_input(
                            owner,
                            db_connector,
                            aggregate,
                            output_select,
                            probe_executor=probe_executor,
                        )
                        if has_input is None:
                            return SemanticValidationResult(
                                False,
                                "SEMANTIC_VERIFICATION_FAILED",
                                "Unable to verify the aggregate's effective input.",
                            )
                        if has_input:
                            return SemanticValidationResult(
                                False,
                                "SEMANTIC_NULL_AGGREGATE",
                                f"Cột tổng hợp '{column}' trả về NULL dù có dữ liệu đầu vào phù hợp.",
                            )
                        # This input is empty even if an unrelated outer COUNT is positive.
                        null_columns = null_columns - {column}
            all_metrics_null = bool(null_columns) and all_metrics_null
            all_aggs_null = bool(null_columns) and all_aggs_null

        if null_columns and not is_scalar_agg and input_empty is not True:
            col_err = next(c for c in output_columns if c in null_columns)
            return SemanticValidationResult(
                is_valid=False,
                error_type="SEMANTIC_NULL_AGGREGATE",
                actionable_feedback=(
                    f"Cột tổng hợp '{col_err}' bị giá trị NULL trên toàn bộ các dòng kết quả. "
                    "Hãy kiểm tra lại phép toán tổng hợp hoặc thêm hàm COALESCE/NULLIF xử lý giá trị rỗng."
                ),
            )

    if (
        is_scalar_agg
        and row_count > 0
        and input_empty is None
        and (all_aggs_null or all_metrics_null or has_zero_count)
    ):
        verification_failed = SemanticValidationResult(
            is_valid=False,
            error_type="SEMANTIC_VERIFICATION_FAILED",
            actionable_feedback="Unable to verify aggregate input emptiness. Retry the query or check the warehouse connection.",
        )
        if (probe_executor is None and db_connector is None) or len(result_selects) != 1:
            return verification_failed
        has_input = _probe_aggregate_input(
            result_selects[0], db_connector, probe_executor=probe_executor
        )
        if has_input is None:
            return verification_failed
        input_empty = not has_input

    if is_scalar_agg and (all_aggs_null or all_metrics_null) and input_empty is False:
        return SemanticValidationResult(
            is_valid=False,
            error_type="SEMANTIC_NULL_AGGREGATE",
            actionable_feedback=(
                "Có dữ liệu phù hợp với điều kiện lọc nhưng công thức tổng hợp trả về NULL. "
                "Hãy kiểm tra lại biểu thức tính toán hoặc tránh triệt tiêu giá trị qua hàm NULLIF."
            ),
        )

    # =========================================================================
    # Quy tắc 2: Phân tích nguyên nhân khi kết quả rỗng (row_count == 0 hoặc scalar aggregate rỗng)
    # =========================================================================
    is_empty_result = row_count == 0 or input_empty is True
    if is_empty_result:
        # 2A. Kiểm tra năm vượt ngoài biên dữ liệu TPC-H (1992 - 1998)
        years_found: set[int] = set()

        if filtering_nodes:
            # Ưu tiên trích xuất từ các predicate trong WHERE / HAVING thông qua AST
            for fnode in filtering_nodes:
                for lit in fnode.find_all(exp.Literal):
                    val = str(lit.this)
                    m = re.search(r"\b(19\d\d|20\d\d)\b", val)
                    if m:
                        y = int(m.group(1))
                        # Kiểm tra xem literal này có thuộc biểu thức ngày tháng không
                        ancestor = lit.parent
                        while (
                            ancestor
                            and ancestor != fnode
                            and not isinstance(
                                ancestor,
                                (exp.Predicate, exp.Binary, exp.Between, exp.In),
                            )
                        ):
                            ancestor = ancestor.parent
                        if ancestor:
                            expr_sql = ancestor.sql().lower()
                            if any(
                                k in expr_sql
                                for k in [
                                    "date",
                                    "year",
                                    "shipdate",
                                    "orderdate",
                                    "commitdate",
                                    "receiptdate",
                                ]
                            ):
                                years_found.add(y)
        elif parsed_ast is None:
            # Fallback regex nếu AST parse không thành công
            for y_str in re.findall(r"['\"](19\d\d|20\d\d)-\d{2}-\d{2}", clean_sql):
                years_found.add(int(y_str))

            for y_str in re.findall(
                r"(?:extract\s*\(\s*year\s+from\s+[^)]+\)|year\s*\([^)]+\))\s*(?:=|<|>|<=|>=|!=|\bin\b|\bbetween\b)\s*['\"]?(19\d\d|20\d\d)\b",
                clean_sql,
                re.IGNORECASE,
            ):
                years_found.add(int(y_str))

            for y_str in re.findall(
                r"(?:\w*date\b)\s*(?:=|<|>|<=|>=|!=|\bbetween\b|\bin\b)\s*['\"]?(?:date\s*)?['\"]?(19\d\d|20\d\d)\b",
                clean_sql,
                re.IGNORECASE,
            ):
                years_found.add(int(y_str))

        authorized_years: set[int] = set()
        try:
            from src.utils.session_context import (
                get_bound_turn_scope,
                get_current_session_id,
            )

            bound_scope = get_bound_turn_scope(session_id=get_current_session_id() or None)
            ctx_dict = bound_scope.analysis_context if bound_scope else None
            if isinstance(ctx_dict, dict):
                for key in ("period", "baseline"):
                    block = ctx_dict.get(key)
                    if isinstance(block, dict):
                        bound_years: list[int] = []
                        for bound_key in ("start", "end_exclusive"):
                            raw_d = block.get(bound_key)
                            if isinstance(raw_d, str) and len(raw_d) >= 4 and raw_d[:4].isdigit():
                                yr = int(raw_d[:4])
                                authorized_years.add(yr)
                                bound_years.append(yr)
                        if len(bound_years) == 2 and 0 <= bound_years[1] - bound_years[0] <= 100:
                            authorized_years.update(range(bound_years[0], bound_years[1] + 1))
        except Exception:  # noqa: BLE001
            authorized_years = set()

        for year_val in sorted(years_found):
            if year_val < TPCH_MIN_YEAR or year_val > TPCH_MAX_YEAR:
                # Nếu người dùng chủ ý hỏi năm đó (năm xuất hiện trong câu hỏi gốc hoặc period/baseline đã chuẩn hóa bởi backend):
                # Đây là câu hỏi hợp lệ không có dữ liệu -> không báo lỗi ngữ nghĩa và không ánh xạ về 1992-1998!
                if year_val in authorized_years or (question and str(year_val) in question):
                    logger.info(
                        "Năm '%d' nằm ngoài phạm vi TPC-H nhưng nằm trong yêu cầu/ngữ cảnh hợp lệ. Coi là hợp lệ (no_data).",
                        year_val,
                    )
                    continue

                # Ngược lại, nếu câu hỏi không nhắc đến năm này, model đã tự ý hallucinate năm ngoài biên
                return SemanticValidationResult(
                    is_valid=False,
                    error_type="SEMANTIC_OUT_OF_BOUNDS_DATE",
                    actionable_feedback=(
                        f"Truy vấn trả về 0 dòng do điều kiện năm '{year_val}' nằm ngoài phạm vi dữ liệu TPC-H "
                        f"({TPCH_MIN_YEAR} đến {TPCH_MAX_YEAR}). "
                        f"Vui lòng điều chỉnh điều kiện lọc thời gian trong khoảng {TPCH_MIN_YEAR} - {TPCH_MAX_YEAR}."
                    ),
                )

        # 2B. Kiểm tra giá trị danh mục (Categorical) sai chính tả hoặc dùng alias trên mệnh đề lọc (WHERE / HAVING)
        def _extract_col_name(expr: exp.Expression) -> str | None:
            if isinstance(expr, exp.Column):
                return expr.name
            inner = expr.find(exp.Column)
            return inner.name if inner else None

        predicates: list[tuple[str, str]] = []  # (column_name, literal_value)
        if filtering_nodes:
            # Duyệt các điều kiện lọc trong WHERE / HAVING, bỏ qua hoàn toàn SELECT / CASE WHEN
            for fnode in filtering_nodes:
                for eq in fnode.find_all(exp.EQ):
                    col_name, lit_val = None, None
                    if isinstance(eq.right, exp.Literal):
                        col_name = _extract_col_name(eq.left)
                        lit_val = eq.right.this
                    elif isinstance(eq.left, exp.Literal):
                        col_name = _extract_col_name(eq.right)
                        lit_val = eq.left.this
                    if col_name and lit_val and isinstance(lit_val, str):
                        predicates.append((col_name.lower(), lit_val))

                for in_expr in fnode.find_all(exp.In):
                    col_name = _extract_col_name(in_expr.this)
                    if col_name:
                        c_lower = col_name.lower()
                        for exp_arg in in_expr.expressions:
                            if isinstance(exp_arg, exp.Literal) and isinstance(
                                exp_arg.this, str
                            ):
                                predicates.append((c_lower, exp_arg.this))
        elif not parsed_ast:
            # Fallback regex nếu AST parse không thành công: chỉ quét các mệnh đề WHERE col = 'val'
            for m in re.finditer(r"(\w+)\s*=\s*'([^']+)'", clean_sql, re.IGNORECASE):
                predicates.append((m.group(1).lower(), m.group(2)))

        # Nhóm registry theo column name để tra cứu O(1)
        registry_by_col: dict[str, list[Any]] = {}
        for entry in CATEGORICAL_REGISTRY:
            c_key = entry.column.lower()
            registry_by_col.setdefault(c_key, []).append(entry)

        for col_name, lit in predicates:
            entries = registry_by_col.get(col_name)
            if not entries:
                continue

            upper_lit = lit.strip().upper()
            all_canonicals = [e.value.upper() for e in entries]

            # Nếu đã trùng khớp hoàn toàn với một giá trị chuẩn thì hợp lệ
            if upper_lit in all_canonicals:
                continue

            # Kiểm tra 1: Literal trùng với alias hoặc prefix của một entry
            matched_entry = None
            for entry in entries:
                canonical = entry.value.upper()
                aliases_upper = [a.upper() for a in entry.aliases]
                if upper_lit in aliases_upper or (
                    len(upper_lit) >= 3 and canonical.startswith(upper_lit)
                ):
                    matched_entry = entry
                    break

            # Kiểm tra 2: Lỗi chính tả (typo như 'AUTOMOBLIE') dùng difflib
            if not matched_entry:
                close_matches = difflib.get_close_matches(
                    upper_lit, all_canonicals, n=1, cutoff=0.7
                )
                if close_matches:
                    for entry in entries:
                        if entry.value.upper() == close_matches[0]:
                            matched_entry = entry
                            break

            if matched_entry:
                return SemanticValidationResult(
                    is_valid=False,
                    error_type="SEMANTIC_INVALID_CATEGORICAL",
                    actionable_feedback=(
                        f"Điều kiện lọc '{lit}' trên bảng '{matched_entry.table}.{matched_entry.column}' trả về 0 dòng "
                        f"do sai giá trị phân loại chuẩn. "
                        f"Trong TPC-H, giá trị chính xác là '{matched_entry.value}' (thay vì '{lit}'). "
                        f"Hãy sửa lại: {matched_entry.column} = '{matched_entry.value}'."
                    ),
                )

        if is_scalar_agg and input_empty is True:
            return SemanticValidationResult(
                is_valid=True,
                error_type=None,
                actionable_feedback="Không có bản ghi phù hợp thỏa mãn điều kiện lọc.",
            )

    # Kết quả hợp lệ
    return SemanticValidationResult(is_valid=True)
