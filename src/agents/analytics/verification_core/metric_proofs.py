"""Metric formula, aggregate, and rate proof helpers."""

from __future__ import annotations

from collections.abc import (
    Mapping,
    Sequence,
)
from datetime import (
    date,
)
from decimal import (
    Decimal,
)
from typing import (
    Any,
    Literal,
)

from sqlglot import (
    exp,
)

from src.models.analysis import (
    AnalysisContext,
    AnalysisRequirement,
)
from src.utils.schema_context import (
    TPCH_DATE_ROLES,
    get_semantic_metrics,
)

from .sql_expression import (
    _DATE_COLUMN_TO_ROLE,
    _allowed_windows_from_ctx,
    _CteMeta,
    _date_col_from_expr,
    _eval_decimal_ast,
    _eval_in_list_operands,
    _eval_proven_scalar_const,
    _expand_cte_expr,
    _extract_numeric_literal,
    _is_lossless_total_cast,
    _is_safe_presentation_agg_cast,
    _is_safe_rate_count_cast,
    _is_zero_or_null_ast,
    _outer_columns_of_expr,
    _parse_target_numeric_bounds,
    _resolve_col_from_select,
    _source_alias_to_relation,
    _split_effective_conjuncts,
    _unwrap_expr,
    _unwrap_lossless_expr,
)
from .sql_scope import (
    _TPCH_REQUIRED_NONNULL_COLS,
    _active_cohort_nonnull_cols,
    _check_cohort_nonnull_expr,
    _collect_effective_date_coverage,
    _column_source_identity,
    _effective_value_filters_by_col,
    _extract_interval_from_predicate,
    _in_list_has_cross_source_reference,
    _is_tautology_always_expr,
    _is_tautology_expr,
    _match_ctx_filter_signature,
    _negate_predicate_ast,
    _period_predicate_matches_window,
    _predicate_conjunct_evidence,
    _PredicateConjunctEvidence,
    _single_period_windows_from_ctx,
    _strict_total_nonnull_domain,
    _verify_cohort_only_predicate,
    _verify_conjunctive_scope_filter,
)

_TWO_DEC = Decimal("0.01")


def _strict_null_propagating_cols_qualified(expr: exp.Expression | None) -> set[tuple[str, str]]:
    """Collect `(table_lower, col_lower)` columns whose NULL strictly forces `expr` to NULL."""
    cur = _unwrap_expr(expr)
    if cur is None:
        return set()
    if isinstance(cur, exp.Column):
        cname = (cur.name or "").lower()
        tname = (cur.table or "").lower()
        return {(tname, cname)} if cname else set()
    if isinstance(cur, exp.Literal):
        return set()
    if isinstance(cur, (exp.Paren, exp.Neg, exp.Cast, exp.TryCast)):
        return _strict_null_propagating_cols_qualified(cur.this)
    if isinstance(cur, (exp.Add, exp.Sub, exp.Mul, exp.Div)):
        return _strict_null_propagating_cols_qualified(cur.left) | _strict_null_propagating_cols_qualified(cur.right)
    if isinstance(cur, exp.Nullif):
        return _strict_null_propagating_cols_qualified(cur.this)
    # Coalesce / Case / If / Unknown functions do NOT strictly propagate NULL across branches
    return set()


def _strict_null_propagating_payload_cols(payload_expr: exp.Expression | None) -> set[str]:
    """Collect base column names that strictly propagate SQL NULLs through arithmetic payload operators."""
    return {cname for _tname, cname in _strict_null_propagating_cols_qualified(payload_expr) if cname}


def _is_payload_preserving_not_null_guard(
    target: exp.Expression | None,
    payload_expr: exp.Expression | None,
) -> bool:
    """Return True iff structural NULL-domain analysis proves `(target IS NOT NULL)` preserves `payload_expr`."""
    tu = _unwrap_lossless_expr(target)
    pu = _unwrap_lossless_expr(payload_expr)
    if tu is None or pu is None:
        return False
    t_total, t_cols = _strict_total_nonnull_domain(tu)
    if not t_total or not t_cols:
        return False
    p_cols = _strict_null_propagating_cols_qualified(pu)
    if not p_cols:
        return False
    for t_tbl, t_col in t_cols:
        matched = False
        for p_tbl, p_col in p_cols:
            if t_col != p_col:
                continue
            if (
                t_tbl == p_tbl
                or (not t_tbl and sum(1 for _pt, pc in p_cols if pc == t_col) == 1)
                or (not p_tbl and sum(1 for _tt, tc in t_cols if tc == t_col) == 1)
            ):
                matched = True
                break
        if not matched:
            return False
    return True


def _classify_agg_null_predicate(
    pred_u: exp.Expression,
    payload_expr: exp.Expression | None,
) -> Literal["ok", "contradiction", "unverifiable"]:
    """Classify `IS [NOT] NULL` / `IS BOOL` inside aggregate branches without accepting arbitrary guards."""
    if isinstance(pred_u, exp.Not) and isinstance(_unwrap_expr(pred_u.this), exp.Is):
        is_n = _unwrap_expr(pred_u.this)
        assert isinstance(is_n, exp.Is)
        rhs = _unwrap_expr(is_n.expression)
        if isinstance(rhs, exp.Null):
            return "ok" if _is_payload_preserving_not_null_guard(is_n.this, payload_expr) else "unverifiable"
        return "unverifiable"
    if isinstance(pred_u, exp.Is):
        rhs = _unwrap_expr(pred_u.expression)
        if isinstance(rhs, exp.Null):
            t_total, t_cols_q = _strict_total_nonnull_domain(pred_u.this)
            tcols = {c for _t, c in t_cols_q}
            payload_cols = _strict_null_propagating_payload_cols(payload_expr)
            if t_total and (tcols & (_TPCH_REQUIRED_NONNULL_COLS | payload_cols)):
                return "contradiction"
            return "unverifiable"
        if isinstance(rhs, exp.Boolean):
            if _is_tautology_expr(pred_u.this) and bool(rhs.this):
                return "ok"
            return "unverifiable"
    return "unverifiable"


def _validate_conditional_predicate_in_agg(
    cond: exp.Expression | None,
    ctx: AnalysisContext | None,
    expected_date_col: str | None,
    *,
    payload_expr: exp.Expression | None = None,
    nonnull_cols: set[str] | None = None,
    active_where_nodes: Sequence[exp.Expression] = (),
) -> Literal["ok", "contradiction", "unverifiable"]:
    """Ensure `CASE WHEN` / `IF` / `FILTER` conditions inside metric SUM match scope/period (not arbitrary subset)."""
    cu = _unwrap_expr(cond)
    if cu is None:
        return "contradiction"
    if _is_tautology_always_expr(cu):
        return "ok"

    nn_cols = nonnull_cols if nonnull_cols is not None else set()
    allowed_windows, _ = _allowed_windows_from_ctx(ctx)
    has_valid_cond = False
    saw_unverifiable = False
    date_clauses: list[exp.Expression] = []
    other_clauses: list[_PredicateConjunctEvidence] = []

    for clause_evidence in _predicate_conjunct_evidence(cu):
        sub_u = clause_evidence.expression
        if sub_u is None or clause_evidence.tautology_always:
            has_valid_cond = True
            continue
        if clause_evidence.has_cross_source_column_reference:
            saw_unverifiable = True
            continue
        if isinstance(sub_u, exp.Is) or (
            isinstance(sub_u, exp.Not) and isinstance(_unwrap_expr(sub_u.this), exp.Is)
        ):
            null_res = _classify_agg_null_predicate(sub_u, payload_expr)
            if (
                null_res == "unverifiable"
                and isinstance(sub_u, exp.Not)
                and isinstance((isn_u := _unwrap_expr(sub_u.this)), exp.Is)
                and isinstance(_unwrap_expr(isn_u.expression), exp.Null)
                and _check_cohort_nonnull_expr(isn_u.this, nn_cols) == "nonnull"
            ):
                null_res = "ok"
            elif (
                null_res == "unverifiable"
                and isinstance(sub_u, exp.Is)
                and isinstance(_unwrap_expr(sub_u.expression), exp.Null)
                and _check_cohort_nonnull_expr(sub_u.this, nn_cols) == "nonnull"
            ):
                null_res = "contradiction"
            if null_res == "contradiction":
                return "contradiction"
            if null_res == "unverifiable":
                saw_unverifiable = True
            else:
                has_valid_cond = True
            continue
        clause_cols = clause_evidence.outer_columns
        if len(clause_cols) == 1:
            cname = next(iter(clause_cols))
            if cname in _DATE_COLUMN_TO_ROLE:
                ev = clause_evidence.single_column_filter
                refs = clause_evidence.referenced_tables
                if ev is not None and ev.kind == "tautology_nonnull" and len(refs) != 1:
                    saw_unverifiable = True
                    continue
                if ev is not None and ev.kind == "tautology_nonnull" and len(refs) == 1:
                    if cname in nn_cols:
                        has_valid_cond = True
                    else:
                        saw_unverifiable = True
                    continue
        if (
            clause_cols
            and clause_cols <= set(_DATE_COLUMN_TO_ROLE)
            and not isinstance(sub_u, exp.Or)
            and not any(isinstance(n, (exp.Subquery, exp.Exists)) for n in sub_u.walk())
        ):
            date_clauses.append(sub_u)
        else:
            other_clauses.append(clause_evidence)

    if date_clauses:
        all_dcols = {
            dc
            for dc_cl in date_clauses
            for cname in _outer_columns_of_expr(dc_cl)
            for dc in (_DATE_COLUMN_TO_ROLE.get(cname),)
            if dc is not None
        }
        if len(all_dcols) > 1:
            return "contradiction"
        d_comb: exp.Expression = date_clauses[0]
        for nxt in date_clauses[1:]:
            d_comb = exp.And(this=d_comb, expression=nxt)
        if any(isinstance(n, exp.Cast) and not _is_lossless_total_cast(n) for n in d_comb.walk()):
            saw_unverifiable = True
        else:
            dcol, lo, hi = _extract_interval_from_predicate(d_comb)
            if lo is None or hi is None or lo >= hi:
                if any(isinstance(n, (exp.Anonymous, exp.Subquery, exp.Exists)) for n in d_comb.walk()):
                    saw_unverifiable = True
                else:
                    return "contradiction"
            elif (
                (expected_date_col and dcol and dcol != expected_date_col)
                or (allowed_windows and (lo, hi) not in allowed_windows)
                or (not allowed_windows and ctx is not None and ctx.period is not None and ctx.period.kind == "all_available")
            ):
                return "contradiction"
            else:
                scope_match = _period_predicate_matches_window(
                    d_comb,
                    (lo, hi),
                    expected_date_column=expected_date_col,
                )
                if scope_match is False:
                    return "contradiction"
                if scope_match is None:
                    saw_unverifiable = True
                else:
                    has_valid_cond = True

    val_flt_map = {
        cs: (eop, evals)
        for cs, _rc, eop, evals in _effective_value_filters_by_col(ctx)
        if evals
    }
    range_flt_cols = {
        (f.column or "").split(".")[-1].lower()
        for f in (ctx.filters if ctx is not None else ())
        if (f.operator or "").strip().lower() in {"gt", "gte", "lt", "lte"}
    }
    clauses_by_col: dict[str, list[exp.Expression]] = {}
    for clause_evidence in other_clauses:
        sub_u = clause_evidence.expression
        ocols = clause_evidence.outer_columns
        has_opaque = clause_evidence.has_opaque_operand
        if len(ocols) == 1:
            cname = next(iter(ocols))
            if cname in val_flt_map:
                clauses_by_col.setdefault(cname, []).append(sub_u)
                continue
            ev_single = clause_evidence.single_column_filter
            if ev_single is None:
                saw_unverifiable = True
                continue
            if ev_single.kind == "tautology_always":
                has_valid_cond = True
                continue
            if ev_single.kind == "tautology_nonnull":
                if cname in nn_cols or _is_payload_preserving_not_null_guard(exp.column(cname), payload_expr):
                    has_valid_cond = True
                else:
                    saw_unverifiable = True
                continue
            if cname in range_flt_cols or has_opaque:
                saw_unverifiable = True
                continue
            return "contradiction"
        if clause_evidence.tautology_always:
            has_valid_cond = True
            continue
        if has_opaque:
            saw_unverifiable = True
            continue
        return "contradiction"

    for cname, c_list in clauses_by_col.items():
        eop, evals = val_flt_map[cname]
        comb_col = c_list[0]
        for nxt in c_list[1:]:
            comb_col = exp.And(this=comb_col, expression=nxt)
        f_st, _ = _verify_conjunctive_scope_filter(cname, eop, evals, [comb_col])
        if f_st == "matched":
            has_valid_cond = True
            continue
        if active_where_nodes:
            outer_st, _ = _verify_conjunctive_scope_filter(cname, eop, evals, active_where_nodes)
            if outer_st in {"matched", "unverifiable"}:
                eff_st, _ = _verify_conjunctive_scope_filter(
                    cname, eop, evals, [*active_where_nodes, comb_col]
                )
                if eff_st == "matched":
                    has_valid_cond = True
                    continue
                if eff_st == "unverifiable":
                    saw_unverifiable = True
                    continue
                return "contradiction"
        if f_st == "unverifiable":
            saw_unverifiable = True
        else:
            return "contradiction"

    if saw_unverifiable:
        return "unverifiable"
    return "ok" if has_valid_cond else "contradiction"


_SUM_METRIC_ROW_TARGETS: dict[str, tuple[Decimal, Decimal]] = {
    "net_revenue": (
        Decimal(101) * (Decimal(1) - Decimal("0.13")),
        Decimal(211) * (Decimal(1) - Decimal("0.29")),
    ),
    "gross_revenue": (Decimal(101), Decimal(211)),
    "total_discount": (
        Decimal(101) * Decimal("0.13"),
        Decimal(211) * Decimal("0.29"),
    ),
    "total_tax": (
        Decimal(101) * (Decimal(1) - Decimal("0.13")) * Decimal("0.07"),
        Decimal(211) * (Decimal(1) - Decimal("0.29")) * Decimal("0.11"),
    ),
    "inventory_value": (
        Decimal(23) * Decimal("19.5"),
        Decimal(43) * Decimal("37.25"),
    ),
    "gross_profit": (
        Decimal(101) * (Decimal(1) - Decimal("0.13")) - Decimal("19.5") * Decimal(17),
        Decimal(211) * (Decimal(1) - Decimal("0.29")) - Decimal("37.25") * Decimal(31),
    ),
    "revenue_with_tax": (
        Decimal(101) * (Decimal(1) - Decimal("0.13")) * (Decimal(1) + Decimal("0.07")),
        Decimal(211) * (Decimal(1) - Decimal("0.29")) * (Decimal(1) + Decimal("0.11")),
    ),
}


def _extract_conditional_branches(
    node: exp.Expression,
    ctx: AnalysisContext | None = None,
    expected_date_col: str | None = None,
    *,
    cond_violations: list[Literal["contradiction", "unverifiable"]] | None = None,
    nonnull_cols: set[str] | None = None,
    active_where_nodes: Sequence[exp.Expression] = (),
) -> list[exp.Expression]:
    """Unwrap CASE / IF conditional wrappers inside aggregates into non-zero active branch expressions."""
    cur = _unwrap_lossless_expr(node)
    if isinstance(cur, exp.If):
        out: list[exp.Expression] = []
        cond = cur.this
        t_br = cur.args.get("true")
        f_br = cur.args.get("false")
        if t_br is not None and not _is_zero_or_null_ast(t_br):
            if cond_violations is not None:
                c_res = _validate_conditional_predicate_in_agg(
                    cond,
                    ctx,
                    expected_date_col,
                    payload_expr=t_br,
                    nonnull_cols=nonnull_cols,
                    active_where_nodes=active_where_nodes,
                )
                if c_res != "ok":
                    cond_violations.append(c_res)
            out.extend(
                _extract_conditional_branches(
                    t_br,
                    ctx,
                    expected_date_col,
                    cond_violations=cond_violations,
                    nonnull_cols=nonnull_cols,
                    active_where_nodes=active_where_nodes,
                )
            )
        if f_br is not None and not _is_zero_or_null_ast(f_br):
            if cond_violations is not None and (t_br is None or _is_zero_or_null_ast(t_br)):
                neg_cond = _negate_predicate_ast(cond)
                c_res = (
                    _validate_conditional_predicate_in_agg(
                        neg_cond,
                        ctx,
                        expected_date_col,
                        payload_expr=f_br,
                        nonnull_cols=nonnull_cols,
                        active_where_nodes=active_where_nodes,
                    )
                    if neg_cond is not None
                    else "contradiction"
                )
                if c_res != "ok":
                    cond_violations.append(c_res)
            out.extend(
                _extract_conditional_branches(
                    f_br,
                    ctx,
                    expected_date_col,
                    cond_violations=cond_violations,
                    nonnull_cols=nonnull_cols,
                    active_where_nodes=active_where_nodes,
                )
            )
        return out
    if isinstance(cur, exp.Case):
        out = []
        ifs = cur.args.get("ifs") or []
        has_nonzero_when = False
        for if_n in ifs:
            cond = if_n.this
            t_br = if_n.args.get("true")
            if t_br is not None and not _is_zero_or_null_ast(t_br):
                has_nonzero_when = True
                if cond_violations is not None:
                    c_res = _validate_conditional_predicate_in_agg(
                        cond,
                        ctx,
                        expected_date_col,
                        payload_expr=t_br,
                        nonnull_cols=nonnull_cols,
                        active_where_nodes=active_where_nodes,
                    )
                    if c_res != "ok":
                        cond_violations.append(c_res)
                out.extend(
                    _extract_conditional_branches(
                        t_br,
                        ctx,
                        expected_date_col,
                        cond_violations=cond_violations,
                        nonnull_cols=nonnull_cols,
                        active_where_nodes=active_where_nodes,
                    )
                )
        default_br = cur.args.get("default")
        if default_br is not None and not _is_zero_or_null_ast(default_br):
            if cond_violations is not None and not has_nonzero_when:
                if not ifs:
                    cond_violations.append("contradiction")
                else:
                    for if_n in ifs:
                        neg_cond = _negate_predicate_ast(if_n.this)
                        c_res = (
                            _validate_conditional_predicate_in_agg(
                                neg_cond,
                                ctx,
                                expected_date_col,
                                payload_expr=default_br,
                                nonnull_cols=nonnull_cols,
                                active_where_nodes=active_where_nodes,
                            )
                            if neg_cond is not None
                            else "contradiction"
                        )
                        if c_res != "ok":
                            cond_violations.append(c_res)
            out.extend(
                _extract_conditional_branches(
                    default_br,
                    ctx,
                    expected_date_col,
                    cond_violations=cond_violations,
                    nonnull_cols=nonnull_cols,
                    active_where_nodes=active_where_nodes,
                )
            )
        return out
    return [cur] if cur is not None else []


def _unwrap_metric_projection_shell(expr: exp.Expression | None) -> exp.Expression | None:
    """Strip outer presentation wrappers (`COALESCE`, `ROUND`, lossless/safe-agg `CAST`, `PAREN`) around an aggregate."""
    cur = _unwrap_lossless_expr(expr)
    while cur is not None:
        if isinstance(cur, exp.Round) and cur.this is not None:
            cur = _unwrap_lossless_expr(cur.this)
        elif isinstance(cur, exp.Anonymous) and (cur.name or "").lower() == "round" and cur.expressions:
            cur = _unwrap_lossless_expr(cur.expressions[0])
        elif (isinstance(cur, exp.Coalesce) and cur.this is not None) or (
            isinstance(cur, exp.Cast) and _is_safe_presentation_agg_cast(cur)
        ):
            cur = _unwrap_lossless_expr(cur.this)
        else:
            break
    return cur


def _extract_sum_payload_nodes(
    agg_node: exp.Expression,
    ctx: AnalysisContext | None = None,
    expected_date_col: str | None = None,
    *,
    cond_violations: list[Literal["contradiction", "unverifiable"]] | None = None,
    nonnull_cols: set[str] | None = None,
    active_where_nodes: Sequence[exp.Expression] = (),
) -> tuple[list[exp.Expression], bool]:
    """Collect underlying `exp.Sum` payload row expressions; returns `(payloads, is_contradictory_sum)`."""
    if isinstance(agg_node, exp.Filter) and agg_node.this is not None:
        inner_for_payload = _unwrap_metric_projection_shell(agg_node.this)
        payload_hint = inner_for_payload.this if isinstance(inner_for_payload, exp.Sum) else inner_for_payload
        if cond_violations is not None:
            flt_cond = agg_node.args.get("expression")
            if isinstance(flt_cond, exp.Where):
                flt_cond = flt_cond.this
            c_res = _validate_conditional_predicate_in_agg(
                flt_cond,
                ctx,
                expected_date_col,
                payload_expr=payload_hint,
                nonnull_cols=nonnull_cols,
                active_where_nodes=active_where_nodes,
            )
            if c_res != "ok":
                cond_violations.append(c_res)
        return _extract_sum_payload_nodes(
            agg_node.this,
            ctx,
            expected_date_col,
            cond_violations=cond_violations,
            nonnull_cols=nonnull_cols,
            active_where_nodes=active_where_nodes,
        )
    if isinstance(agg_node, exp.Sum):
        if agg_node.args.get("distinct"):
            return [], True
        inner = _unwrap_lossless_expr(agg_node.this)
        if inner is None:
            return [], False
        # Collapse two-stage CTE SUM(SUM(x)) -> SUM(x) safely when CTE metadata is verified
        if isinstance(inner, exp.Sum) and not inner.args.get("distinct"):
            return _extract_sum_payload_nodes(
                inner,
                ctx,
                expected_date_col,
                cond_violations=cond_violations,
                nonnull_cols=nonnull_cols,
                active_where_nodes=active_where_nodes,
            )
        if isinstance(inner, exp.Coalesce) and isinstance(_unwrap_lossless_expr(inner.this), exp.Sum):
            return _extract_sum_payload_nodes(
                inner.this,
                ctx,
                expected_date_col,
                cond_violations=cond_violations,
                nonnull_cols=nonnull_cols,
                active_where_nodes=active_where_nodes,
            )
        branches = _extract_conditional_branches(
            inner,
            ctx,
            expected_date_col,
            cond_violations=cond_violations,
            nonnull_cols=nonnull_cols,
            active_where_nodes=active_where_nodes,
        )
        return branches, False
    return [], False


def _eval_linear_sum_at_points(
    node: exp.Expression | None,
    ctx: AnalysisContext | None = None,
    expected_date_col: str | None = None,
    *,
    nonnull_cols: set[str] | None = None,
    active_where_nodes: Sequence[exp.Expression] = (),
) -> tuple[Literal["ok", "contradiction", "unverifiable"], tuple[Decimal, Decimal] | None]:
    """Evaluate exact linear combinations of SUM(...) projections at two Decimal test points."""
    cur = _unwrap_metric_projection_shell(node)
    if cur is None:
        return "unverifiable", None

    if isinstance(cur, exp.Paren):
        return _eval_linear_sum_at_points(
            cur.this, ctx, expected_date_col, nonnull_cols=nonnull_cols, active_where_nodes=active_where_nodes
        )
    if isinstance(cur, exp.Neg):
        st, vals = _eval_linear_sum_at_points(
            cur.this, ctx, expected_date_col, nonnull_cols=nonnull_cols, active_where_nodes=active_where_nodes
        )
        if st != "ok" or vals is None:
            return st, None
        return "ok", (-vals[0], -vals[1])
    if isinstance(cur, exp.Add):
        sl, vl = _eval_linear_sum_at_points(
            cur.left, ctx, expected_date_col, nonnull_cols=nonnull_cols, active_where_nodes=active_where_nodes
        )
        sr, vr = _eval_linear_sum_at_points(
            cur.right, ctx, expected_date_col, nonnull_cols=nonnull_cols, active_where_nodes=active_where_nodes
        )
        if "contradiction" in (sl, sr):
            return "contradiction", None
        if sl == "ok" and sr == "ok" and vl is not None and vr is not None:
            return "ok", (vl[0] + vr[0], vl[1] + vr[1])
        return "unverifiable", None
    if isinstance(cur, exp.Sub):
        sl, vl = _eval_linear_sum_at_points(
            cur.left, ctx, expected_date_col, nonnull_cols=nonnull_cols, active_where_nodes=active_where_nodes
        )
        sr, vr = _eval_linear_sum_at_points(
            cur.right, ctx, expected_date_col, nonnull_cols=nonnull_cols, active_where_nodes=active_where_nodes
        )
        if "contradiction" in (sl, sr):
            return "contradiction", None
        if sl == "ok" and sr == "ok" and vl is not None and vr is not None:
            return "ok", (vl[0] - vr[0], vl[1] - vr[1])
        return "unverifiable", None
    if isinstance(cur, exp.Mul):
        llit = _extract_numeric_literal(cur.left)
        rlit = _extract_numeric_literal(cur.right)
        if llit is not None:
            st, vals = _eval_linear_sum_at_points(
                cur.right, ctx, expected_date_col, nonnull_cols=nonnull_cols, active_where_nodes=active_where_nodes
            )
            if st == "ok" and vals is not None:
                return "ok", (llit * vals[0], llit * vals[1])
            return st, None
        if rlit is not None:
            st, vals = _eval_linear_sum_at_points(
                cur.left, ctx, expected_date_col, nonnull_cols=nonnull_cols, active_where_nodes=active_where_nodes
            )
            if st == "ok" and vals is not None:
                return "ok", (vals[0] * rlit, vals[1] * rlit)
            return st, None
        return "unverifiable", None

    num_lit = _extract_numeric_literal(cur)
    if num_lit is not None:
        return "ok", (num_lit, num_lit)

    violations: list[Literal["contradiction", "unverifiable"]] = []
    payloads, is_distinct_sum = _extract_sum_payload_nodes(
        cur,
        ctx,
        expected_date_col,
        cond_violations=violations,
        nonnull_cols=nonnull_cols,
        active_where_nodes=active_where_nodes,
    )
    if is_distinct_sum or "contradiction" in violations:
        return "contradiction", None
    if "unverifiable" in violations:
        return "unverifiable", None
    if not payloads:
        if isinstance(cur, (exp.Count, exp.Avg, exp.Min, exp.Max)):
            return "contradiction", None
        if isinstance(cur, exp.Column):
            v1 = _eval_decimal_ast(cur, 1)
            v2 = _eval_decimal_ast(cur, 2)
            if v1 is not None and v2 is not None:
                return "contradiction", None
        return "unverifiable", None

    pair_val: tuple[Decimal, Decimal] | None = None
    for p in payloads:
        v1 = _eval_decimal_ast(p, 1)
        v2 = _eval_decimal_ast(p, 2)
        if v1 is None or v2 is None:
            return "unverifiable", None
        if pair_val is None:
            pair_val = (v1, v2)
        elif pair_val != (v1, v2):
            return "contradiction", None
    return ("ok", pair_val) if pair_val is not None else ("unverifiable", None)


def _matches_sum_target(
    agg_node: exp.Expression,
    metric_id: str,
    ctx: AnalysisContext | None = None,
    expected_date_col: str | None = None,
    *,
    nonnull_cols: set[str] | None = None,
    active_where_nodes: Sequence[exp.Expression] = (),
) -> Literal["match", "contradiction", "unverifiable"]:
    target_pair = _SUM_METRIC_ROW_TARGETS.get(metric_id)
    if target_pair is None:
        return "unverifiable"
    status, eval_pair = _eval_linear_sum_at_points(
        agg_node, ctx, expected_date_col, nonnull_cols=nonnull_cols, active_where_nodes=active_where_nodes
    )
    if status == "contradiction":
        return "contradiction"
    if status == "unverifiable" or eval_pair is None:
        return "unverifiable"
    return "match" if eval_pair == target_pair else "contradiction"


def _is_count_distinct_orderkey(
    node: exp.Expression | None,
    *,
    ctx: AnalysisContext | None = None,
    expected_date_col: str | None = None,
    nonnull_cols: set[str] | None = None,
    active_where_nodes: Sequence[exp.Expression] = (),
) -> Literal["match", "contradiction", "unverifiable"]:
    cur = _unwrap_metric_projection_shell(node)
    if isinstance(cur, exp.Filter) and cur.this is not None:
        where_n = cur.args.get("expression")
        if isinstance(where_n, exp.Where):
            where_n = where_n.this
        f_status = _validate_conditional_predicate_in_agg(
            where_n, ctx, expected_date_col, nonnull_cols=nonnull_cols, active_where_nodes=active_where_nodes
        )
        if f_status == "contradiction":
            return "contradiction"
        if f_status == "unverifiable":
            return "unverifiable"
        cur = _unwrap_lossless_expr(cur.this)
    if not isinstance(cur, exp.Count):
        return "contradiction" if isinstance(cur, (exp.Sum, exp.Avg)) else "unverifiable"
    inner = _unwrap_lossless_expr(cur.this)
    if isinstance(inner, exp.Distinct):
        exprs = inner.expressions or ([inner.this] if inner.this is not None else [])
        if len(exprs) != 1 or exprs[0] is None:
            return "contradiction"
        arg0 = exprs[0]
        if any(isinstance(n, exp.Cast) and not _is_lossless_total_cast(n) for n in arg0.walk()):
            return "unverifiable"
        arg_u = _unwrap_lossless_expr(arg0)
        if isinstance(arg_u, exp.Column):
            return "match" if (arg_u.name or "").lower() in {"o_orderkey", "l_orderkey"} else "contradiction"
        if isinstance(arg_u, (exp.Case, exp.If)):
            if isinstance(arg_u, exp.Case):
                def_br = _unwrap_lossless_expr(arg_u.args.get("default"))
                if def_br is not None and not isinstance(def_br, exp.Null):
                    return "contradiction"
            else:
                f_br = _unwrap_lossless_expr(arg_u.args.get("false"))
                if f_br is not None and not isinstance(f_br, exp.Null):
                    return "contradiction"
            cond_v: list[Literal["contradiction", "unverifiable"]] = []
            branches = _extract_conditional_branches(
                arg_u,
                ctx,
                expected_date_col,
                cond_violations=cond_v,
                nonnull_cols=nonnull_cols,
                active_where_nodes=active_where_nodes,
            )
            if "contradiction" in cond_v:
                return "contradiction"
            if cond_v:
                return "unverifiable"
            if not branches:
                return "contradiction"
            if all(
                isinstance((bu := _unwrap_lossless_expr(b)), exp.Column)
                and (bu.name or "").lower() in {"o_orderkey", "l_orderkey"}
                for b in branches
            ):
                return "match"
            return "contradiction"
        return "unverifiable" if any(isinstance(n, exp.Anonymous) for n in arg0.walk()) else "contradiction"
    # Non-distinct COUNT(*) or COUNT(o_orderkey) on lineitem/orders without DISTINCT
    return "contradiction"


def _verify_rate_numerator(
    agg_node: exp.Expression,
    expected_kind: Literal["late", "returned"],
    ctx: AnalysisContext | None = None,
    expected_date_col: str | None = None,
    nonnull_cols: set[str] | None = None,
    *,
    active_where_nodes: Sequence[exp.Expression] = (),
) -> tuple[
    Literal["match", "contradiction", "unverifiable"],
    tuple[str | None, date, date] | None,
    set[tuple[str, frozenset[str]]],
]:
    """Positively prove rate numerator computes unit row count over the metric event and locked cohort only."""
    nn_cols = nonnull_cols if nonnull_cols is not None else _active_cohort_nonnull_cols(None, {}, ctx, ())

    def _has_unproven_cast(expr_n: exp.Expression | None) -> bool:
        return expr_n is not None and any(
            isinstance(n, exp.Cast) and not _is_lossless_total_cast(n)
            for n in expr_n.walk()
        )

    def _unwrap_num_outer(node: exp.Expression | None) -> tuple[Literal["ok", "contradiction", "unverifiable"], exp.Expression | None]:
        cur_n = _unwrap_lossless_expr(node)
        while cur_n is not None:
            if isinstance(cur_n, exp.Round) and cur_n.this is not None:
                cur_n = _unwrap_lossless_expr(cur_n.this)
            elif isinstance(cur_n, exp.Anonymous) and (cur_n.name or "").lower() == "round" and cur_n.expressions:
                cur_n = _unwrap_lossless_expr(cur_n.expressions[0])
            elif isinstance(cur_n, exp.Coalesce) and cur_n.this is not None:
                fb_vals = [_extract_numeric_literal(e) for e in (cur_n.expressions or [])]
                if any(v is None or v != Decimal(0) for v in fb_vals):
                    return "contradiction", None
                cur_n = _unwrap_lossless_expr(cur_n.this)
            elif isinstance(cur_n, exp.Mul):
                rlit = _extract_numeric_literal(cur_n.right)
                llit = _extract_numeric_literal(cur_n.left)
                if rlit in {Decimal(100), Decimal("100.0"), Decimal(1), Decimal("1.0")}:
                    cur_n = _unwrap_lossless_expr(cur_n.left)
                elif llit in {Decimal(100), Decimal("100.0"), Decimal(1), Decimal("1.0")}:
                    cur_n = _unwrap_lossless_expr(cur_n.right)
                else:
                    break
            elif isinstance(cur_n, exp.Cast):
                if _is_lossless_total_cast(cur_n) or _is_safe_rate_count_cast(cur_n):
                    cur_n = _unwrap_lossless_expr(cur_n.this)
                else:
                    return "unverifiable", None
            else:
                break
        return "ok", cur_n

    def _combine_and(left_c: exp.Expression, right_c: exp.Expression) -> exp.Expression:
        return exp.And(this=left_c.copy(), expression=right_c.copy())

    def _extract_unit_conds_from_case_or_if(
        inner: exp.Expression | None,
        *,
        mode: Literal["count", "sum"],
    ) -> tuple[Literal["ok", "contradiction", "unverifiable"], list[exp.Expression], bool]:
        iu = _unwrap_lossless_expr(inner)
        if iu is None:
            return "unverifiable", [], False

        def _is_zero_only(br: exp.Expression | None) -> bool:
            lit = _extract_numeric_literal(br)
            return lit == Decimal(0)

        def _check_positive_branch_payload(br: exp.Expression | None) -> Literal["ok", "contradiction", "unverifiable"]:
            if mode == "count":
                st = _check_cohort_nonnull_expr(br, nn_cols)
                if st == "nonnull":
                    return "ok"
                if st == "always_null":
                    return "contradiction"
                return "unverifiable"
            if _has_unproven_cast(br):
                return "unverifiable"
            lit = _extract_numeric_literal(br)
            if lit == Decimal(1):
                return "ok"
            if lit is not None or (br is not None and any(isinstance(n, exp.Column) for n in br.walk())):
                return "contradiction"
            return "unverifiable"

        def _branch_is_inactive(br: exp.Expression | None) -> Literal["inactive", "active", "unverifiable"]:
            bu = _unwrap_lossless_expr(br)
            if bu is None or isinstance(bu, exp.Null):
                return "inactive"
            if mode == "sum":
                lit = _extract_numeric_literal(br)
                if lit == Decimal(0):
                    return "inactive"
                if _has_unproven_cast(br):
                    return "unverifiable"
            return "active"

        if isinstance(iu, exp.Case):
            ifs = iu.args.get("ifs") or []
            def_br = iu.args.get("default")
            if not ifs:
                return "contradiction", [], False
            def_state = _branch_is_inactive(def_br)
            if def_state == "unverifiable":
                return "unverifiable", [], False
            # Support inverted single WHEN (not_event THEN NULL/0 ELSE 1); downgrade to unverifiable ONLY if result doesn't contradict
            if def_state == "active":
                if len(ifs) == 1 and _branch_is_inactive(ifs[0].args.get("true")) == "inactive":
                    if _check_positive_branch_payload(def_br) != "ok":
                        return _check_positive_branch_payload(def_br), [], False
                    neg_nullable = any(
                        isinstance(n, exp.Column) and (n.name or "").lower() not in nn_cols
                        for n in (ifs[0].this.walk() if ifs[0].this else ())
                    )
                    neg_c = _negate_predicate_ast(ifs[0].this)
                    return ("ok", [neg_c], neg_nullable) if neg_c is not None else ("contradiction", [], False)
                return "contradiction", [], False

            # Default branch is inactive (NULL / 0 / omitted)
            if len(ifs) == 1:
                br_st = _check_positive_branch_payload(ifs[0].args.get("true"))
                if br_st != "ok":
                    return br_st, [], False
                return ("ok", [ifs[0].this], False) if ifs[0].this is not None else ("contradiction", [], False)

            # Sequential short-circuit (e.g. WHEN Q THEN NULL/0 WHEN P THEN 1 END) -> ((NOT Q) AND P)
            out_conds: list[exp.Expression] = []
            prior_negations: list[exp.Expression] = []
            used_nullable_neg = False
            for if_n in ifs:
                if if_n.this is None:
                    return "contradiction", [], False
                t_raw = if_n.args.get("true")
                inact = _branch_is_inactive(t_raw)
                if inact == "unverifiable":
                    return "unverifiable", [], False
                if inact == "inactive":
                    if any(isinstance(n, exp.Column) and (n.name or "").lower() not in nn_cols for n in if_n.this.walk()):
                        used_nullable_neg = True
                    neg_q = _negate_predicate_ast(if_n.this)
                    if neg_q is None:
                        return "contradiction", [], False
                    prior_negations.append(neg_q)
                    continue
                br_st = _check_positive_branch_payload(t_raw)
                if br_st != "ok":
                    return br_st, [], False
                comb = if_n.this
                for pn in prior_negations:
                    comb = _combine_and(pn, comb)
                out_conds.append(comb)
                if any(isinstance(n, exp.Column) and (n.name or "").lower() not in nn_cols for n in if_n.this.walk()):
                    used_nullable_neg = True
                neg_this = _negate_predicate_ast(if_n.this)
                if neg_this is None:
                    return "contradiction", [], False
                prior_negations.append(neg_this)
            return ("ok", out_conds, used_nullable_neg) if out_conds else ("contradiction", [], False)

        if isinstance(iu, exp.If):
            if iu.this is None:
                return "contradiction", [], False
            t_raw = iu.args.get("true")
            f_raw = iu.args.get("false")
            t_inact = _branch_is_inactive(t_raw)
            f_inact = _branch_is_inactive(f_raw)
            if "unverifiable" in (t_inact, f_inact):
                return "unverifiable", [], False
            if t_inact == "active" and f_inact == "inactive":
                st = _check_positive_branch_payload(t_raw)
                return ("ok", [iu.this], False) if st == "ok" else (st, [], False)
            if t_inact == "inactive" and f_inact == "active":
                st = _check_positive_branch_payload(f_raw)
                if st != "ok":
                    return st, [], False
                neg_nullable = any(
                    isinstance(n, exp.Column) and (n.name or "").lower() not in nn_cols
                    for n in iu.this.walk()
                )
                neg_c = _negate_predicate_ast(iu.this)
                return ("ok", [neg_c], neg_nullable) if neg_c is not None else ("contradiction", [], False)
            return "contradiction", [], False

        _ = _is_zero_only
        return "contradiction", [], False

    u_status, cur = _unwrap_num_outer(agg_node)
    if u_status != "ok" or cur is None:
        return u_status, None, set()

    conds: list[exp.Expression] = []
    used_nullable_neg = False
    if isinstance(cur, exp.Filter):
        where_n = cur.args.get("expression")
        if isinstance(where_n, exp.Where):
            where_n = where_n.this
        if where_n is None:
            return "contradiction", None, set()
        base_agg = _unwrap_lossless_expr(cur.this)
        if isinstance(base_agg, exp.Count):
            if base_agg.args.get("distinct") or isinstance(_unwrap_lossless_expr(base_agg.this), exp.Distinct):
                return "contradiction", None, set()
            inner_c = _unwrap_lossless_expr(base_agg.this)
            if isinstance(inner_c, (exp.Case, exp.If)):
                st_c, inner_conds, used_nullable_neg = _extract_unit_conds_from_case_or_if(inner_c, mode="count")
                if st_c != "ok":
                    return st_c, None, set()
                conds = [_combine_and(ic, where_n) for ic in inner_conds]
            else:
                st_nn = _check_cohort_nonnull_expr(base_agg.this, nn_cols)
                if st_nn == "always_null":
                    return "contradiction", None, set()
                if st_nn == "nullable_or_unknown":
                    return "unverifiable", None, set()
                conds = [where_n]
        elif isinstance(base_agg, exp.Sum):
            if base_agg.args.get("distinct"):
                return "contradiction", None, set()
            inner_s = _unwrap_lossless_expr(base_agg.this)
            if isinstance(inner_s, (exp.Case, exp.If)):
                st_s, inner_conds, used_nullable_neg = _extract_unit_conds_from_case_or_if(inner_s, mode="sum")
                if st_s != "ok":
                    return st_s, None, set()
                conds = [_combine_and(ic, where_n) for ic in inner_conds]
            elif _has_unproven_cast(base_agg.this):
                return "unverifiable", None, set()
            elif _extract_numeric_literal(base_agg.this) == Decimal(1):
                conds = [where_n]
            elif bool(_outer_columns_of_expr(base_agg.this)) or _extract_numeric_literal(base_agg.this) is not None:
                return "contradiction", None, set()
            else:
                return "unverifiable", None, set()
        elif isinstance(base_agg, (exp.Avg, exp.Min, exp.Max)):
            return "contradiction", None, set()
        else:
            return "unverifiable", None, set()
    elif isinstance(cur, exp.Count):
        if cur.args.get("distinct") or isinstance(_unwrap_lossless_expr(cur.this), exp.Distinct):
            return "contradiction", None, set()
        inner = _unwrap_lossless_expr(cur.this)
        if not isinstance(inner, (exp.Case, exp.If)):
            return (
                "unverifiable" if any(isinstance(n, exp.Anonymous) for n in cur.walk()) else "contradiction",
                None,
                set(),
            )
        st_c, conds, used_nullable_neg = _extract_unit_conds_from_case_or_if(inner, mode="count")
        if st_c != "ok":
            return st_c, None, set()
    elif isinstance(cur, exp.Sum):
        if cur.args.get("distinct"):
            return "contradiction", None, set()
        inner = _unwrap_lossless_expr(cur.this)
        if not isinstance(inner, (exp.Case, exp.If)):
            if _has_unproven_cast(cur.this):
                return "unverifiable", None, set()
            if isinstance(inner, (exp.Subquery, exp.Exists)):
                return "unverifiable", None, set()
            return (
                "unverifiable" if any(isinstance(n, (exp.Anonymous, exp.Subquery, exp.Exists)) for n in cur.walk()) else "contradiction",
                None,
                set(),
            )
        st_s, conds, used_nullable_neg = _extract_unit_conds_from_case_or_if(inner, mode="sum")
        if st_s != "ok":
            return st_s, None, set()
    elif isinstance(cur, (exp.Avg, exp.Min, exp.Max)):
        return "contradiction", None, set()
    else:
        return "unverifiable", None, set()

    if not conds:
        return "contradiction", None, set()

    _EVENT_NONNULL_IMPLICIT_COLS = (
        {"l_receiptdate", "l_commitdate"} if expected_kind == "late" else {"l_returnflag"}
    )

    def _classify_event_atom(
        atom: exp.Expression,
    ) -> Literal["event_match", "contradiction", "unverifiable", "not_event"]:
        au = _unwrap_lossless_expr(atom)
        if au is None:
            return "contradiction"
        if isinstance(au, exp.Not):
            inner_a = _unwrap_lossless_expr(au.this)
            if isinstance(inner_a, exp.Not) and inner_a.this is not None:
                return _classify_event_atom(inner_a.this)
            if (
                expected_kind == "returned"
                and isinstance(inner_a, exp.NEQ)
                and not _has_unproven_cast(inner_a)
                and inner_a.left is not None
                and inner_a.right is not None
            ):
                return _classify_event_atom(
                    exp.EQ(this=inner_a.left.copy(), expression=inner_a.right.copy())
                )
            if isinstance(inner_a, (exp.LTE, exp.GTE)) and expected_kind == "late":
                lu = _unwrap_lossless_expr(inner_a.left)
                ru = _unwrap_lossless_expr(inner_a.right)
                if isinstance(lu, exp.Column) and isinstance(ru, exp.Column):
                    lcol = (lu.name or "").lower()
                    rcol = (ru.name or "").lower()
                    if (isinstance(inner_a, exp.LTE) and lcol == "l_receiptdate" and rcol == "l_commitdate") or (
                        isinstance(inner_a, exp.GTE) and lcol == "l_commitdate" and rcol == "l_receiptdate"
                    ):
                        return "event_match"
                    return "contradiction"
                if _has_unproven_cast(inner_a):
                    return "unverifiable"
            return "not_event"
        if expected_kind == "late":
            if isinstance(au, (exp.GT, exp.LT)):
                lu = _unwrap_lossless_expr(au.left)
                ru = _unwrap_lossless_expr(au.right)
                if isinstance(lu, exp.Column) and isinstance(ru, exp.Column):
                    lcol = (lu.name or "").lower()
                    rcol = (ru.name or "").lower()
                    left_identity = _column_source_identity(au.left)
                    right_identity = _column_source_identity(au.right)
                    if left_identity is None or right_identity is None or left_identity[:3] != right_identity[:3]:
                        return "unverifiable"
                    if isinstance(au, exp.GT):
                        return "event_match" if (lcol == "l_receiptdate" and rcol == "l_commitdate") else "contradiction"
                    return "event_match" if (lcol == "l_commitdate" and rcol == "l_receiptdate") else "contradiction"
                if _has_unproven_cast(au.left) or _has_unproven_cast(au.right):
                    return "unverifiable"
                l_d = _date_col_from_expr(au.left)
                r_d = _date_col_from_expr(au.right)
                if l_d is not None and r_d is not None:
                    return "unverifiable"
                if l_d in {"l_receiptdate", "l_commitdate"} and isinstance(ru, exp.Literal):
                    return "not_event"
                return "not_event"
            if isinstance(au, (exp.GTE, exp.LTE, exp.EQ, exp.NEQ)):
                lu = _unwrap_lossless_expr(au.left)
                ru = _unwrap_lossless_expr(au.right)
                l_d = _date_col_from_expr(au.left)
                r_d = _date_col_from_expr(au.right)
                if isinstance(lu, exp.Column) and isinstance(ru, exp.Column) and ({l_d, r_d} & {"l_receiptdate", "l_commitdate"}):
                    left_identity = _column_source_identity(au.left)
                    right_identity = _column_source_identity(au.right)
                    if left_identity is None or right_identity is None or left_identity[:3] != right_identity[:3]:
                        return "unverifiable"
                    if isinstance(au, exp.EQ) and l_d and l_d == r_d:
                        return "not_event"
                    return "contradiction"
                if _has_unproven_cast(au) and ({l_d, r_d} & {"l_receiptdate", "l_commitdate"}):
                    return "unverifiable"
                return "not_event"
        elif expected_kind == "returned":
            if isinstance(au, exp.EQ):
                kl, vl = _eval_proven_scalar_const(au.left)
                kr, vr = _eval_proven_scalar_const(au.right)
                other_pair: tuple[str, str | None] | None = None
                if (kl, vl) == ("column", "l_returnflag"):
                    other_pair = (kr, vr)
                elif (kr, vr) == ("column", "l_returnflag"):
                    other_pair = (kl, vl)
                if other_pair is not None:
                    ko, vo = other_pair
                    if ko == "str_const":
                        return "event_match" if vo == "R" else "contradiction"
                    if (ko, vo) == ("column", "l_returnflag"):
                        return (
                            "not_event"
                            if _column_source_identity(au.left) == _column_source_identity(au.right)
                            else "unverifiable"
                        )
                    if ko == "null":
                        return "contradiction"
                    return "unverifiable"
                if _has_unproven_cast(au) and any((c.name or "").lower() == "l_returnflag" for c in au.find_all(exp.Column)):
                    return "unverifiable"
                return "not_event"
            if isinstance(au, exp.In):
                lhs_u = _unwrap_lossless_expr(au.this)
                if isinstance(lhs_u, exp.Column) and (lhs_u.name or "").lower() == "l_returnflag":
                    if _in_list_has_cross_source_reference(au, "l_returnflag"):
                        return "unverifiable"
                    ev = _eval_in_list_operands(au, "l_returnflag")
                    if ev.has_same_col and not ev.str_vals and not ev.num_vals and not ev.has_null and not ev.has_unverifiable:
                        return "not_event"
                    if ev.has_same_col:
                        return "not_event" if not ev.has_unverifiable and not ev.num_vals else "unverifiable"
                    if bool(ev.str_vals - {"R"}):
                        return "contradiction"
                    if not ev.str_vals and not ev.num_vals and ev.has_null and not ev.has_unverifiable:
                        return "contradiction"
                    if ev.is_pure_str_consts and ev.str_vals == frozenset({"R"}):
                        return "event_match"
                    return "unverifiable"
                if _has_unproven_cast(au) and any((c.name or "").lower() == "l_returnflag" for c in au.find_all(exp.Column)):
                    return "unverifiable"
                if any((c.name or "").lower() == "l_returnflag" for c in au.find_all(exp.Column)):
                    return "unverifiable"
                return "not_event"
            if isinstance(au, exp.NEQ) and _match_ctx_filter_signature(au, ctx) is not None:
                return "not_event"
            if isinstance(au, (exp.NEQ, exp.GT, exp.GTE, exp.LT, exp.LTE)) and any(
                (c.name or "").lower() == "l_returnflag" for c in au.find_all(exp.Column)
            ):
                return "unverifiable" if _has_unproven_cast(au) else "contradiction"
        return "not_event"

    def _single_rate_branch_verdict(
        cond_n: exp.Expression,
    ) -> tuple[
        Literal["match", "contradiction", "unverifiable"],
        tuple[str | None, date, date] | None,
        set[tuple[str, frozenset[str]]],
    ]:
        cu = _unwrap_lossless_expr(cond_n)
        if isinstance(cu, exp.Is) and isinstance(_unwrap_expr(cu.expression), exp.Boolean) and bool(_unwrap_expr(cu.expression).this):
            cu = _unwrap_lossless_expr(cu.this)
        if cu is None or isinstance(cu, exp.Or):
            return "contradiction", None, set()
        if isinstance(cu, (exp.Subquery, exp.Exists)):
            return "unverifiable", None, set()
        if isinstance(cu, exp.Not):
            # Allow NOT(receipt <= commit) or double/inequality negations normalized cleanly
            norm_parts = _split_effective_conjuncts(cu)
            if len(norm_parts) == 1 and isinstance(norm_parts[0], exp.Not):
                ev_not = _classify_event_atom(norm_parts[0])
                if ev_not == "event_match":
                    return "match", None, set()
                if ev_not == "unverifiable":
                    return "unverifiable", None, set()
                return "contradiction", None, set()
        if _has_unproven_cast(cu):
            return "unverifiable", None, set()

        saw_event = False
        saw_unverifiable = False
        cohort_extra: list[exp.Expression] = []
        for sub_c in _split_effective_conjuncts(cu):
            su = _unwrap_lossless_expr(sub_c)
            if isinstance(su, exp.Is) and isinstance(_unwrap_expr(su.expression), exp.Boolean) and bool(_unwrap_expr(su.expression).this):
                su = _unwrap_lossless_expr(su.this)
            if su is None:
                return "contradiction", None, set()
            ev_st = _classify_event_atom(su)
            if ev_st == "event_match":
                saw_event = True
                continue
            if ev_st == "contradiction":
                return "contradiction", None, set()
            if ev_st == "unverifiable":
                saw_unverifiable = True
                continue
            # Also permit explicit `l_receiptdate IS NOT NULL` / `l_commitdate IS NOT NULL` / `l_returnflag IS NOT NULL` alongside event
            if isinstance(su, exp.Not) and isinstance(_unwrap_expr(su.this), exp.Is):
                isn = _unwrap_expr(su.this)
                if (
                    isinstance(isn, exp.Is)
                    and isinstance(_unwrap_expr(isn.expression), exp.Null)
                    and isinstance((tu := _unwrap_lossless_expr(isn.this)), exp.Column)
                    and (tu.name or "").lower() in _EVENT_NONNULL_IMPLICIT_COLS
                ):
                    continue
            cohort_extra.append(su)

        if saw_unverifiable:
            return "unverifiable", None, set()
        if not saw_event:
            return (
                ("unverifiable", None, set())
                if any(isinstance(n, (exp.Anonymous, exp.Subquery, exp.Exists)) for n in cu.walk())
                else ("contradiction", None, set())
            )
        if not cohort_extra:
            return "match", None, set()

        comb_extra: exp.Expression = cohort_extra[0]
        for nxt in cohort_extra[1:]:
            comb_extra = exp.And(this=comb_extra, expression=nxt)
        return _verify_cohort_only_predicate(
            comb_extra,
            ctx,
            expected_date_col,
            nn_cols | _EVENT_NONNULL_IMPLICIT_COLS,
            active_where_nodes=active_where_nodes,
        )

    branch_results = [_single_rate_branch_verdict(c) for c in conds]
    if any(r[0] == "contradiction" for r in branch_results):
        return "contradiction", None, set()
    if any(r[0] == "unverifiable" for r in branch_results) or used_nullable_neg:
        return "unverifiable", None, set()
    ref_win = branch_results[0][1]
    ref_filters = branch_results[0][2]
    if any(r[1] != ref_win or r[2] != ref_filters for r in branch_results[1:]):
        return "contradiction", None, set()
    return "match", ref_win, ref_filters


def _verify_rate_denominator(
    denom_node: exp.Expression,
    ctx: AnalysisContext | None,
    expected_date_col: str | None,
    nonnull_cols: set[str],
    *,
    active_where_nodes: Sequence[exp.Expression] = (),
) -> tuple[
    Literal["match", "contradiction", "unverifiable"],
    tuple[str | None, date, date] | None,
    set[tuple[str, frozenset[str]]],
]:
    """Positively prove rate denominator computes unit count over the full locked cohort (rejecting subsetting/weights)."""
    def _has_unproven_cast(expr_n: exp.Expression | None) -> bool:
        return expr_n is not None and any(
            isinstance(n, exp.Cast) and not _is_lossless_total_cast(n)
            for n in expr_n.walk()
        )

    cur = _unwrap_lossless_expr(denom_node)
    while cur is not None:
        if isinstance(cur, (exp.Paren, exp.Alias)):
            cur = _unwrap_lossless_expr(cur.this)
        elif isinstance(cur, exp.Nullif):
            if _extract_numeric_literal(cur.expression) != Decimal(0):
                return "unverifiable", None, set()
            cur = _unwrap_lossless_expr(cur.this)
        elif isinstance(cur, exp.Round) and cur.this is not None:
            cur = _unwrap_lossless_expr(cur.this)
        elif isinstance(cur, exp.Anonymous) and (cur.name or "").lower() == "round" and cur.expressions:
            cur = _unwrap_lossless_expr(cur.expressions[0])
        elif isinstance(cur, exp.Cast):
            if _is_lossless_total_cast(cur) or _is_safe_rate_count_cast(cur):
                cur = _unwrap_lossless_expr(cur.this)
            else:
                return "unverifiable", None, set()
        else:
            break

    if cur is None:
        return "unverifiable", None, set()

    if isinstance(cur, exp.Filter):
        where_n = cur.args.get("expression")
        if isinstance(where_n, exp.Where):
            where_n = where_n.this
        base_agg = _unwrap_lossless_expr(cur.this)
        unit_status: Literal["match", "contradiction", "unverifiable"] = "unverifiable"
        if isinstance(base_agg, exp.Count):
            if base_agg.args.get("distinct") or isinstance(_unwrap_lossless_expr(base_agg.this), exp.Distinct):
                return "contradiction", None, set()
            inner_c = _unwrap_lossless_expr(base_agg.this)
            if isinstance(inner_c, (exp.Case, exp.If)):
                return "contradiction", None, set()
            nn_st = _check_cohort_nonnull_expr(base_agg.this, nonnull_cols)
            if nn_st == "always_null":
                return "contradiction", None, set()
            if nn_st == "nullable_or_unknown":
                unit_status = "unverifiable"
            else:
                unit_status = "match"
        elif isinstance(base_agg, exp.Sum):
            if base_agg.args.get("distinct"):
                return "contradiction", None, set()
            if _has_unproven_cast(base_agg.this):
                unit_status = "unverifiable"
            elif _extract_numeric_literal(base_agg.this) == Decimal(1):
                unit_status = "match"
            elif bool(_outer_columns_of_expr(base_agg.this)) or _extract_numeric_literal(base_agg.this) is not None:
                return "contradiction", None, set()
        elif isinstance(base_agg, (exp.Avg, exp.Min, exp.Max)):
            return "contradiction", None, set()
        if where_n is None:
            return "contradiction", None, set()
        w_res, d_win, d_filters = _verify_cohort_only_predicate(
            where_n, ctx, expected_date_col, nonnull_cols, active_where_nodes=active_where_nodes
        )
        if w_res == "contradiction":
            return "contradiction", None, set()
        if w_res == "unverifiable" or unit_status == "unverifiable":
            return "unverifiable", None, set()
        return "match", d_win, d_filters

    if isinstance(cur, exp.Count):
        if cur.args.get("distinct") or isinstance(_unwrap_lossless_expr(cur.this), exp.Distinct):
            return "contradiction", None, set()
        inner = _unwrap_lossless_expr(cur.this)
        if isinstance(inner, exp.Case):
            ifs = inner.args.get("ifs") or []
            def_br = _unwrap_lossless_expr(inner.args.get("default"))
            if len(ifs) != 1 or ifs[0].this is None:
                return "contradiction", None, set()
            t_st = _check_cohort_nonnull_expr(ifs[0].args.get("true"), nonnull_cols)
            if t_st == "always_null":
                return "contradiction", None, set()
            if t_st == "nullable_or_unknown":
                return "unverifiable", None, set()
            if def_br is not None and not isinstance(def_br, exp.Null):
                d_st = _check_cohort_nonnull_expr(def_br, nonnull_cols)
                if d_st == "nonnull":
                    return "match", None, set()
                return "contradiction" if d_st == "always_null" else "unverifiable", None, set()
            return _verify_cohort_only_predicate(
                ifs[0].this, ctx, expected_date_col, nonnull_cols, active_where_nodes=active_where_nodes
            )
        if isinstance(inner, exp.If):
            if inner.this is None:
                return "contradiction", None, set()
            t_st = _check_cohort_nonnull_expr(inner.args.get("true"), nonnull_cols)
            f_br = _unwrap_lossless_expr(inner.args.get("false"))
            if t_st == "always_null":
                return "contradiction", None, set()
            if t_st == "nullable_or_unknown":
                return "unverifiable", None, set()
            if f_br is not None and not isinstance(f_br, exp.Null):
                f_st = _check_cohort_nonnull_expr(f_br, nonnull_cols)
                if f_st == "nonnull":
                    return "match", None, set()
                return "contradiction" if f_st == "always_null" else "unverifiable", None, set()
            return _verify_cohort_only_predicate(
                inner.this, ctx, expected_date_col, nonnull_cols, active_where_nodes=active_where_nodes
            )
        nn_st = _check_cohort_nonnull_expr(cur.this, nonnull_cols)
        if nn_st == "nonnull":
            return "match", None, set()
        if nn_st == "always_null":
            return "contradiction", None, set()
        return "unverifiable", None, set()

    if isinstance(cur, exp.Sum):
        if cur.args.get("distinct"):
            return "contradiction", None, set()
        inner = _unwrap_lossless_expr(cur.this)
        if isinstance(inner, exp.Case):
            ifs = inner.args.get("ifs") or []
            def_br = _unwrap_lossless_expr(inner.args.get("default"))
            if len(ifs) != 1 or ifs[0].this is None:
                return "contradiction", None, set()
            t_lit = _extract_numeric_literal(ifs[0].args.get("true"))
            if _has_unproven_cast(ifs[0].args.get("true")):
                return "unverifiable", None, set()
            if t_lit != Decimal(1):
                return "contradiction", None, set()
            if def_br is not None and not _is_zero_or_null_ast(def_br):
                d_lit = _extract_numeric_literal(def_br)
                if d_lit == Decimal(1):
                    return "match", None, set()
                return "contradiction", None, set()
            return _verify_cohort_only_predicate(
                ifs[0].this, ctx, expected_date_col, nonnull_cols, active_where_nodes=active_where_nodes
            )
        if isinstance(inner, exp.If):
            if inner.this is None:
                return "contradiction", None, set()
            if _has_unproven_cast(inner.args.get("true")):
                return "unverifiable", None, set()
            if _extract_numeric_literal(inner.args.get("true")) != Decimal(1):
                return "contradiction", None, set()
            f_br = _unwrap_lossless_expr(inner.args.get("false"))
            if f_br is not None and not _is_zero_or_null_ast(f_br):
                if _extract_numeric_literal(f_br) == Decimal(1):
                    return "match", None, set()
                return "contradiction", None, set()
            return _verify_cohort_only_predicate(
                inner.this, ctx, expected_date_col, nonnull_cols, active_where_nodes=active_where_nodes
            )
        if _has_unproven_cast(cur.this):
            return "unverifiable", None, set()
        if _extract_numeric_literal(cur.this) == Decimal(1):
            return "match", None, set()
        if bool(_outer_columns_of_expr(cur.this)) or _extract_numeric_literal(cur.this) is not None:
            return "contradiction", None, set()
        if any(isinstance(n, (exp.Subquery, exp.Exists, exp.Anonymous)) for n in cur.walk()):
            return "unverifiable", None, set()
        return "unverifiable", None, set()

    if isinstance(cur, (exp.Avg, exp.Min, exp.Max, exp.Literal, exp.Column)):
        return "contradiction", None, set()
    return "unverifiable", None, set()


def _check_predicate_condition_for_rate(
    agg_node: exp.Expression,
    expected_kind: Literal["late", "returned"],
    *,
    ctx: AnalysisContext | None = None,
    expected_date_col: str | None = None,
    nonnull_cols: set[str] | None = None,
) -> Literal["match", "contradiction", "unverifiable"]:
    """Check rate numerator expression (`COUNT(CASE... ELSE NULL)`, `COUNT(*) FILTER`, `SUM(CASE... 1/0)`)."""
    verdict, _win, _flts = _verify_rate_numerator(
        agg_node,
        expected_kind,
        ctx=ctx,
        expected_date_col=expected_date_col,
        nonnull_cols=nonnull_cols,
    )
    return verdict


def _strip_pct_scale_factors(expr: exp.Expression | None) -> exp.Expression | None:
    """Unwrap `* 100.0` / `* 1.0` scaling multipliers around a Div ratio expression."""
    cur = _unwrap_metric_projection_shell(expr)
    while isinstance(cur, exp.Mul):
        rlit = _extract_numeric_literal(cur.right)
        llit = _extract_numeric_literal(cur.left)
        if rlit in {Decimal(100), Decimal("100.0"), Decimal(1), Decimal("1.0")}:
            cur = _unwrap_metric_projection_shell(cur.left)
        elif llit in {Decimal(100), Decimal("100.0"), Decimal(1), Decimal("1.0")}:
            cur = _unwrap_metric_projection_shell(cur.right)
        else:
            break
    if isinstance(cur, exp.Div):
        left_u = cur.left
        if (
            isinstance(left_u, exp.Cast)
            and not isinstance(left_u, exp.TryCast)
            and isinstance(left_u.to, exp.DataType)
        ):
            tname = left_u.to.this.name.upper() if hasattr(left_u.to.this, "name") else str(left_u.to.this).upper()
            tb = _parse_target_numeric_bounds(left_u.to)
            if tname in {"DOUBLE", "FLOAT", "REAL", "DOUBLE PRECISION"} or (tb is not None and tb[1] >= 10):
                inner_mul = _unwrap_lossless_expr(left_u.this)
                if isinstance(inner_mul, exp.Mul):
                    rlit = _extract_numeric_literal(inner_mul.right)
                    llit = _extract_numeric_literal(inner_mul.left)
                    if rlit in {Decimal(100), Decimal("100.0"), Decimal(1), Decimal("1.0")}:
                        rebuilt = cur.copy()
                        rebuilt_cast = left_u.copy()
                        rebuilt_cast.set("this", inner_mul.left)
                        rebuilt.set("this", rebuilt_cast)
                        return rebuilt
                    if llit in {Decimal(100), Decimal("100.0"), Decimal(1), Decimal("1.0")}:
                        rebuilt = cur.copy()
                        rebuilt_cast = left_u.copy()
                        rebuilt_cast.set("this", inner_mul.right)
                        rebuilt.set("this", rebuilt_cast)
                        return rebuilt
        if isinstance(cur.left, exp.Mul):
            rlit = _extract_numeric_literal(cur.left.right)
            llit = _extract_numeric_literal(cur.left.left)
            if rlit in {Decimal(100), Decimal("100.0"), Decimal(1), Decimal("1.0")}:
                rebuilt = cur.copy()
                rebuilt.set("this", cur.left.left)
                return rebuilt
            if llit in {Decimal(100), Decimal("100.0"), Decimal(1), Decimal("1.0")}:
                rebuilt = cur.copy()
                rebuilt.set("this", cur.left.right)
                return rebuilt
    return cur


def _inspect_select_partition_safety(sel: exp.Select) -> tuple[bool, bool, bool]:
    """Return `(has_grouping_sets, has_unsafe_step, has_joins)` for a SELECT block."""
    grp = sel.args.get("group")
    has_gsets = bool(
        grp is not None
        and (
            grp.args.get("rollup")
            or grp.args.get("cube")
            or grp.args.get("grouping_sets")
            or any(True for _ in grp.find_all((exp.Rollup, exp.Cube, exp.GroupingSets)))
            or any(
                isinstance(ge, (exp.Rollup, exp.Cube, exp.GroupingSets))
                for ge in (grp.expressions or [])
            )
        )
    )
    has_unsafe_step = bool(
        sel.args.get("having") is not None
        or bool(sel.args.get("distinct"))
        or sel.args.get("limit") is not None
        or sel.args.get("qualify") is not None
        or any(True for _ in sel.find_all((exp.Window, exp.Qualify)))
    )
    return has_gsets, has_unsafe_step, bool(sel.args.get("joins"))


def _check_recursive_agg_lineage(
    expr: exp.Expression | None,
    cur_select: exp.Select | None,
    cte_info: Mapping[str, _CteMeta],
    *,
    inside_outer_agg: bool = False,
    post_agg_joined: bool = False,
    depth: int = 0,
) -> Literal["ok", "contradiction", "unverifiable"]:
    """Recursively verify aggregate lineage across multi-hop CTEs, subqueries, SELECT *, and arithmetic wrappers."""
    if expr is None:
        return "ok"
    if depth > 10:
        return "unverifiable"

    if isinstance(expr, exp.Column) and cur_select is not None:
        cname = (expr.name or "").lower()
        talias = (expr.table or "").lower()
        target_sel, target_expr, _is_base = _resolve_col_from_select(
            cname, talias, cur_select, cte_info
        )
        if target_sel is not None and target_expr is not None:
            t_gsets, t_unsafe, _t_joins = _inspect_select_partition_safety(target_sel)
            if t_gsets and inside_outer_agg:
                return "contradiction"
            next_joined = post_agg_joined or (inside_outer_agg and bool(cur_select.args.get("joins")))
            sub_res = _check_recursive_agg_lineage(
                target_expr,
                target_sel,
                cte_info,
                inside_outer_agg=inside_outer_agg,
                post_agg_joined=next_joined,
                depth=depth + 1,
            )
            if sub_res == "contradiction":
                return "contradiction"
            if sub_res == "unverifiable":
                return "unverifiable"
            if inside_outer_agg and t_unsafe and any(
                isinstance(n, (exp.Sum, exp.Count, exp.Avg, exp.Min, exp.Max))
                for n in target_expr.walk()
            ):
                return "unverifiable"
        return "ok"

    is_agg = isinstance(expr, (exp.Sum, exp.Count, exp.Avg, exp.Min, exp.Max))
    if is_agg and inside_outer_agg and cur_select is not None:
        s_gsets, s_unsafe, _s_joins = _inspect_select_partition_safety(cur_select)
        if s_gsets:
            return "contradiction"
        if s_unsafe or post_agg_joined:
            return "unverifiable"

    next_inside = inside_outer_agg or is_agg
    next_joined = False if is_agg else post_agg_joined
    verdict: Literal["ok", "contradiction", "unverifiable"] = "ok"
    for arg_val in expr.args.values():
        children = arg_val if isinstance(arg_val, list) else [arg_val]
        for ch in children:
            if isinstance(ch, exp.Expression):
                cv = _check_recursive_agg_lineage(
                    ch,
                    cur_select,
                    cte_info,
                    inside_outer_agg=next_inside,
                    post_agg_joined=next_joined,
                    depth=depth,
                )
                if cv == "contradiction":
                    return "contradiction"
                if cv == "unverifiable":
                    verdict = "unverifiable"
    return verdict


def _raw_agg_references_unsafe_cte(
    raw_expr: exp.Expression,
    outer_select: exp.Select,
    cte_info: Mapping[str, _CteMeta],
) -> Literal["ok", "contradiction", "unverifiable"]:
    """Detect unsafe multi-hop CTE/derived-table aggregate collapses (ROLLUP/CUBE/GROUPING SETS/HAVING/DISTINCT)."""
    return _check_recursive_agg_lineage(raw_expr, outer_select, cte_info)


def _count_key_proof(
    expr: exp.Expression,
    *,
    key: str,
    table_alias: str,
) -> Literal["match", "contradiction", "unverifiable"]:
    if not isinstance(expr, exp.Count) or expr.args.get("filter") is not None:
        return "unverifiable"
    target = expr.this
    if isinstance(target, exp.Star) and not expr.expressions:
        return "match"
    args = target.expressions if isinstance(target, exp.Distinct) else [target]
    if len(args) != 1 or not isinstance(args[0], exp.Column):
        return "unverifiable"
    column = args[0]
    if column.name.lower() != key or (
        column.table and column.table.lower() != table_alias
    ):
        return "contradiction"
    return "match"


def _direct_column_of_table(
    node: exp.Expression | None, select: exp.Select, table_name: str, column_name: str,
) -> bool:
    node = _unwrap_lossless_expr(node)
    if not isinstance(node, exp.Column) or node.name.lower() != column_name:
        return False
    relations = _source_alias_to_relation(select)
    if node.table:
        return node.table.lower() in relations and relations[node.table.lower()][0] == table_name
    return any(relation == table_name for relation, _ in relations.values())


def _is_late_line_predicate(node: exp.Expression | None, select: exp.Select) -> bool:
    node = _unwrap_lossless_expr(node)
    if isinstance(node, exp.GT):
        receipt, commit = node.left, node.right
    elif isinstance(node, exp.LT):
        commit, receipt = node.left, node.right
    else:
        return False
    return (
        _direct_column_of_table(receipt, select, "lineitem", "l_receiptdate")
        and _direct_column_of_table(commit, select, "lineitem", "l_commitdate")
        and (not getattr(receipt, "table", "") or not getattr(commit, "table", "")
             or receipt.table.lower() == commit.table.lower())
    )


def _is_on_time_line_predicate(node: exp.Expression | None, select: exp.Select) -> bool:
    node = _unwrap_lossless_expr(node)
    if isinstance(node, exp.LTE):
        receipt, commit = node.left, node.right
    elif isinstance(node, exp.GTE):
        commit, receipt = node.left, node.right
    else:
        return False
    return (
        _direct_column_of_table(receipt, select, "lineitem", "l_receiptdate")
        and _direct_column_of_table(commit, select, "lineitem", "l_commitdate")
        and (not getattr(receipt, "table", "") or not getattr(commit, "table", "")
             or receipt.table.lower() == commit.table.lower())
    )


def _on_time_ratio_proof(node: exp.Expression, select: exp.Select) -> Literal["match", "contradiction", "unverifiable"]:
    ratio = _strip_pct_scale_factors(node)
    if not isinstance(ratio, exp.Div):
        return "contradiction" if isinstance(ratio, (exp.Sum, exp.Count, exp.Avg)) else "unverifiable"
    numerator = _unwrap_lossless_expr(ratio.left)
    denominator = _unwrap_lossless_expr(ratio.right)
    if isinstance(denominator, exp.Nullif):
        if _extract_numeric_literal(denominator.expression) != Decimal(0):
            return "contradiction"
        denominator = _unwrap_lossless_expr(denominator.this)
    if not (
        isinstance(denominator, exp.Count) and isinstance(denominator.this, exp.Star)
        and not denominator.args.get("filter")
    ):
        return "contradiction"
    if isinstance(numerator, exp.Filter):
        predicate = numerator.args.get("expression")
        if isinstance(predicate, exp.Where):
            predicate = predicate.this
        count = numerator.this
        valid = isinstance(count, exp.Count) and isinstance(count.this, exp.Star)
    elif isinstance(numerator, exp.Count):
        case = _unwrap_lossless_expr(numerator.this)
        if not isinstance(case, exp.Case):
            return "contradiction"
        branches = case.args.get("ifs") or []
        default = case.args.get("default")
        if len(branches) != 1 or not (default is None or isinstance(default, exp.Null)):
            return "contradiction"
        predicate = branches[0].this
        valid = _extract_numeric_literal(branches[0].args.get("true")) == Decimal(1)
    else:
        return "unverifiable"
    return "match" if valid and _is_on_time_line_predicate(predicate, select) else "contradiction"


def _verify_single_metric_expr(
    raw_expr: exp.Expression,
    expanded_expr: exp.Expression | None,
    metric_id: str,
    outer_select: exp.Select,
    cte_info: Mapping[str, _CteMeta],
    *,
    ctx: AnalysisContext | None = None,
    expected_date_col: str | None = None,
    active_where_nodes: Sequence[exp.Expression] = (),
) -> Literal["match", "contradiction", "unverifiable"]:
    """Verify whether one SQL projection semantically matches catalog formula for `metric_id`."""
    unsafe_cte = _raw_agg_references_unsafe_cte(raw_expr, outer_select, cte_info)
    if unsafe_cte != "ok":
        return unsafe_cte

    raw = _unwrap_metric_projection_shell(raw_expr)
    if metric_id == "part_retail_price":
        if (
            _direct_column_of_table(raw, outer_select, "part", "p_retailprice")
            and not any(outer_select.args.get(k) for k in ("joins", "group", "distinct"))
        ):
            return "match"
        return "contradiction" if isinstance(raw, exp.AggFunc) else "unverifiable"
    if metric_id == "order_total_amount":
        if isinstance(raw, exp.Sum):
            if raw.args.get("distinct") or isinstance(raw.this, exp.Distinct):
                return "contradiction"
            return (
                "match" if _direct_column_of_table(raw.this, outer_select, "orders", "o_totalprice")
                else "unverifiable"
            )
        return "contradiction" if isinstance(raw, (exp.Count, exp.Avg)) else "unverifiable"
    if metric_id == "line_count":
        if not isinstance(raw, exp.Count) or raw.args.get("filter"):
            return "contradiction" if isinstance(raw, (exp.Sum, exp.Avg)) else "unverifiable"
        target = raw.this
        if isinstance(target, exp.Distinct):
            return "contradiction"
        if isinstance(target, exp.Star):
            relations = _source_alias_to_relation(outer_select)
            return "match" if any(r == "lineitem" for r, _ in relations.values()) else "unverifiable"
        return "match" if _direct_column_of_table(target, outer_select, "lineitem", "l_linenumber") else "unverifiable"
    if metric_id == "late_order_count":
        filtered = raw if isinstance(raw, exp.Filter) else None
        count = filtered.this if filtered is not None else raw
        if not isinstance(count, exp.Count) or not isinstance(count.this, exp.Distinct):
            return "contradiction" if isinstance(count, (exp.Count, exp.Sum, exp.Avg)) else "unverifiable"
        args = count.this.expressions
        if len(args) != 1:
            return "contradiction"
        key = _unwrap_lossless_expr(args[0])
        predicate = filtered.args.get("expression") if filtered is not None else None
        if isinstance(predicate, exp.Where):
            predicate = predicate.this
        if isinstance(key, exp.Case):
            branches = key.args.get("ifs") or []
            default = key.args.get("default")
            if filtered is not None or len(branches) != 1 or not (default is None or isinstance(default, exp.Null)):
                return "contradiction"
            predicate, key = branches[0].this, branches[0].args.get("true")
        elif predicate is None:
            where = outer_select.args.get("where")
            predicate = where.this if where is not None else None
        key_matches = (
            _direct_column_of_table(key, outer_select, "lineitem", "l_orderkey")
            or _direct_column_of_table(key, outer_select, "orders", "o_orderkey")
        )
        return "match" if key_matches and _is_late_line_predicate(predicate, outer_select) else "contradiction"

    # Check two-stage AOV CTE equivalence BEFORE generic expansion when outer is AVG(order_rev)
    if metric_id == "average_order_value":
        raw_u = _unwrap_metric_projection_shell(raw_expr)
        if isinstance(raw_u, exp.Avg):
            inner_col = _unwrap_lossless_expr(raw_u.this)
            if (
                isinstance(inner_col, exp.Column)
                and not outer_select.args.get("joins")
                and not any(outer_select.args.get(k) for k in
                            ("where", "having", "qualify", "distinct", "offset"))
            ):
                cname = (inner_col.name or "").lower()
                source = outer_select.args.get("from_")
                table = source.this if source is not None else None
                if (
                    isinstance(table, exp.Table)
                    and not table.db and not table.catalog
                    and (not inner_col.table or inner_col.table.lower() == table.alias_or_name.lower())
                    and table.name.lower() in cte_info
                ):
                    cmeta = cte_info[table.name.lower()]
                    group = cmeta.select_node.args.get("group") if cmeta.select_node else None
                    # AVG of per-order sums is equivalent to AOV only when
                    # each input row represents exactly one order.
                    group_keys = list(group.expressions) if group is not None else []
                    order_grain = (
                        len(group_keys) == 1
                        and isinstance(group_keys[0], exp.Column)
                        and group_keys[0].name.lower() in {"o_orderkey", "l_orderkey"}
                    )
                    if (
                        cmeta.select_node is not None
                        and not cmeta.has_having
                        and not cmeta.has_grouping_sets
                        and not cmeta.is_distinct
                        and not cmeta.has_limit
                        and not cmeta.has_window_or_qualify
                        and not cmeta.select_node.args.get("offset")
                        and order_grain
                        and cname in cmeta.col_map
                    ):
                        inner_exp = _expand_cte_expr(cmeta.col_map[cname], cmeta.select_node, cte_info)
                        if (
                            inner_exp is not None
                            and _matches_sum_target(inner_exp, "net_revenue", ctx, expected_date_col) == "match"
                        ):
                            return "match"
                # Expanding AVG of a grouped SUM loses the intermediate
                # grain. Do not use that expansion as a proof.
                return "unverifiable"

    if expanded_expr is None:
        return "unverifiable"
    if metric_id == "on_time_line_rate":
        return _on_time_ratio_proof(expanded_expr, outer_select)
    if metric_id in {"late_delivery_rate", "returned_line_rate"}:
        if any(isinstance(n, exp.Window) for n in expanded_expr.walk()):
            return "unverifiable"
    elif any(isinstance(n, (exp.Window, exp.Subquery)) for n in expanded_expr.walk()):
        return "unverifiable"

    if metric_id in _SUM_METRIC_ROW_TARGETS:
        sum_nn = _active_cohort_nonnull_cols(outer_select, cte_info, ctx, active_where_nodes)
        return _matches_sum_target(
            expanded_expr,
            metric_id,
            ctx,
            expected_date_col,
            nonnull_cols=sum_nn,
            active_where_nodes=active_where_nodes,
        )

    if metric_id in {"customer_count", "supplier_count"}:
        table, key = {
            "customer_count": ("customer", "c_custkey"),
            "supplier_count": ("supplier", "s_suppkey"),
        }[metric_id]
        # Restrict this proof to a single physical table. Joins and subqueries
        # need separate population proofs.
        if (outer_select.args.get("joins") or outer_select.args.get("with")
                or len(list(outer_select.find_all(exp.Select))) != 1):
            return "unverifiable"
        tables = list(outer_select.find_all(exp.Table))
        if len(tables) != 1 or tables[0].name.lower() != table:
            return "unverifiable"
        if (tables[0].db or tables[0].catalog or len(outer_select.expressions) != 1
                or outer_select.args.get("sample")
                or tables[0].args.get("sample") or tables[0].args.get("version")
                or ((tables[0].args.get("alias") or exp.TableAlias()).args.get("columns"))
                or any(outer_select.args.get(k) for k in ("where", "group", "having", "qualify", "distinct", "offset"))):
            return "unverifiable"
        # Exact counts cannot pass through rounding, casts or other functions.
        raw_count = raw_expr
        node = expanded_expr
        while isinstance(raw_count, (exp.Alias, exp.Paren)):
            raw_count = raw_count.this
        while isinstance(node, (exp.Alias, exp.Paren)):
            node = node.this
        table_alias = tables[0].alias_or_name.lower()
        raw_proof = _count_key_proof(raw_count, key=key, table_alias=table_alias)
        expanded_proof = _count_key_proof(node, key=key, table_alias=table_alias)
        if "contradiction" in {raw_proof, expanded_proof}:
            return "contradiction"
        if raw_proof == expanded_proof == "match":
            return "match"
        return "unverifiable"

    if metric_id == "order_count":
        # Check CTE dedup on orderkey + COUNT(*)
        raw_u = _unwrap_metric_projection_shell(raw_expr)
        if isinstance(raw_u, exp.Count) and isinstance(raw_u.this, exp.Star):
            rels = _source_alias_to_relation(outer_select)
            for rname, _ss in rels.values():
                if rname in cte_info:
                    cmeta = cte_info[rname]
                    finer_line_cols = {"l_linenumber", "l_partkey", "l_suppkey"}
                    if (
                        cmeta.select_node is not None
                        and not cmeta.has_having
                        and not cmeta.has_grouping_sets
                        and not cmeta.has_limit
                        and (
                            (
                                any(g in {"o_orderkey", "l_orderkey"} for g in cmeta.group_cols)
                                and not (set(cmeta.group_cols) & finer_line_cols)
                            )
                            or cmeta.is_distinct
                        )
                    ):
                        return "match"
        ord_nn = _active_cohort_nonnull_cols(outer_select, cte_info, ctx, active_where_nodes)
        return _is_count_distinct_orderkey(
            expanded_expr,
            ctx=ctx,
            expected_date_col=expected_date_col,
            nonnull_cols=ord_nn,
            active_where_nodes=active_where_nodes,
        )

    if metric_id == "average_order_value":
        cur = _unwrap_metric_projection_shell(expanded_expr)
        if not isinstance(cur, exp.Div):
            return "contradiction" if isinstance(cur, (exp.Sum, exp.Count)) else "unverifiable"
        aov_nn = _active_cohort_nonnull_cols(outer_select, cte_info, ctx, active_where_nodes)
        num_res = _matches_sum_target(
            cur.left,
            "net_revenue",
            ctx,
            expected_date_col,
            nonnull_cols=aov_nn,
            active_where_nodes=active_where_nodes,
        )
        denom_inner = cur.right
        denom_unw = _unwrap_lossless_expr(denom_inner)
        if isinstance(denom_unw, exp.Nullif):
            if _extract_numeric_literal(denom_unw.expression) != Decimal(0):
                return "unverifiable"
            denom_inner = denom_unw.this
        den_res = _is_count_distinct_orderkey(
            denom_inner,
            ctx=ctx,
            expected_date_col=expected_date_col,
            nonnull_cols=aov_nn,
            active_where_nodes=active_where_nodes,
        )
        if num_res == "match" and den_res == "match":
            return "match"
        if "contradiction" in (num_res, den_res):
            return "contradiction"
        return "unverifiable"

    if metric_id in {"late_delivery_rate", "returned_line_rate"}:
        cur = _strip_pct_scale_factors(expanded_expr)
        if not isinstance(cur, exp.Div):
            return "contradiction" if isinstance(cur, (exp.Sum, exp.Count, exp.Avg)) else "unverifiable"
        kind: Literal["late", "returned"] = "late" if metric_id == "late_delivery_rate" else "returned"
        nonnull_cols = _active_cohort_nonnull_cols(outer_select, cte_info, ctx, active_where_nodes)
        num_res, num_win, num_filters = _verify_rate_numerator(
            cur.left,
            kind,
            ctx=ctx,
            expected_date_col=expected_date_col,
            nonnull_cols=nonnull_cols,
            active_where_nodes=active_where_nodes,
        )
        den_res, den_win, den_filters = _verify_rate_denominator(
            cur.right,
            ctx=ctx,
            expected_date_col=expected_date_col,
            nonnull_cols=nonnull_cols,
            active_where_nodes=active_where_nodes,
        )
        if "contradiction" in (num_res, den_res):
            return "contradiction"
        if "unverifiable" in (num_res, den_res):
            return "unverifiable"
        # Check numerator/denominator cohort & filter parity
        if num_win != den_win or num_filters != den_filters:
            eff_wcols, eff_ivs, _ht, _hu, _hn = _collect_effective_date_coverage(
                outer_select,
                cte_info,
                active_where_nodes=active_where_nodes,
            )
            _single_w, _ = _single_period_windows_from_ctx(ctx)
            where_single_win: tuple[str | None, date, date] | None = None
            if len(eff_ivs) == 1:
                w_dcol, w_lo, w_hi = eff_ivs[0]
                if not _single_w or (w_lo, w_hi) in _single_w:
                    where_single_win = (w_dcol or expected_date_col, w_lo, w_hi)
            elif len(eff_ivs) == 0 and not eff_wcols and ctx and ctx.period and ctx.period.kind == "all_available":
                where_single_win = None

            if num_win != den_win and not (
                where_single_win is not None
                and ((num_win == where_single_win and den_win is None) or (den_win == where_single_win and num_win is None))
            ):
                return "contradiction"
            if num_filters != den_filters:
                where_matched_cols: set[str] = set()
                for cs, _rc, eop, evs in _effective_value_filters_by_col(ctx):
                    if evs:
                        f_st, _ = _verify_conjunctive_scope_filter(cs, eop, evs, active_where_nodes)
                        if f_st == "matched":
                            tag = f"not:{cs}" if eop in {"neq", "not_in"} else cs
                            where_matched_cols.add(tag)
                for diff_col, _diff_vals in (num_filters ^ den_filters):
                    if diff_col not in where_matched_cols:
                        return "contradiction"
        return "match"

    return "unverifiable"


def _verify_and_bind_projected_metrics(
    outer_select: exp.Select,
    cte_info: Mapping[str, _CteMeta],
    ctx: AnalysisContext,
    task: Any | None,
    requirements: Sequence[AnalysisRequirement],
    is_multi_step: bool,
    *,
    bound_exprs_out: list[tuple[exp.Expression, exp.Expression | None]] | None = None,
    active_where_nodes: Sequence[exp.Expression] = (),
) -> tuple[list[tuple[str, str]], set[str], dict[str, str]]:
    """Verify projected SQL metric formulas against catalog definitions and bind output columns.

    Returns `(contradictions[(msg, hint)], unproven_reasons, column_metric_bindings)`.
    """
    contradictions: list[tuple[str, str]] = []
    unproven: set[str] = set()
    bindings: dict[str, str] = {}

    semantic = get_semantic_metrics()
    # Determine which metrics this task is actually accountable for
    target_metric_ids = [m.metric_id for m in ctx.metrics]
    if is_multi_step and task is not None and requirements:
        t_refs = set(getattr(task, "requirement_refs", []) or [])
        scoped_ids = [
            m_id
            for req in requirements
            if req.requirement_id in t_refs
            for m_id in req.metric_refs
            if m_id in target_metric_ids
        ]
        if scoped_ids:
            target_metric_ids = list(dict.fromkeys(scoped_ids))

    target_specs = {m.metric_id: m for m in ctx.metrics if m.metric_id in target_metric_ids}

    # Extract candidate outer projections
    projections: list[tuple[str, exp.Expression, exp.Expression | None]] = []
    for proj in outer_select.expressions:
        if isinstance(proj, exp.Star):
            unproven.add("unproven_metric_formula")
            continue
        alias = proj.alias_or_name or ""
        raw_expr = proj.this if isinstance(proj, exp.Alias) else proj
        expanded = _expand_cte_expr(raw_expr, outer_select, cte_info)
        projections.append((alias, raw_expr, expanded))

    # Skip pure non-aggregate dimension/identifier columns when matching
    def _is_metric_candidate(raw_e: exp.Expression, exp_e: exp.Expression | None, alias: str) -> bool:
        al = alias.lower()
        if any(tok in al for tok in ("pct_change", "delta", "diff", "change", "share", "rank")):
            return False
        node = exp_e if exp_e is not None else raw_e
        if any(
            isinstance(n, (exp.Sum, exp.Count, exp.Avg, exp.Div))
            for n in node.walk()
        ):
            return True
        return bool(al in semantic or any(_is_metric_alias(al, mid) for mid in target_metric_ids))

    metric_projs = [
        (al, rexp, eexp) for al, rexp, eexp in projections if _is_metric_candidate(rexp, eexp, al)
    ]

    # Step A: Verify projections explicitly aliased to a metric ID/alias
    expected_date_col = (
        TPCH_DATE_ROLES[ctx.date_role].column.lower()
        if ctx.date_role and ctx.date_role in TPCH_DATE_ROLES
        else None
    )
    proj_by_alias: dict[str, tuple[exp.Expression, exp.Expression | None]] = {
        al: (rexp, eexp) for al, rexp, eexp in metric_projs if al
    }
    verified_metrics: set[str] = set()
    used_aliases: set[str] = set()
    for al, rexp, eexp in metric_projs:
        al_low = al.lower()
        explicit_mids = [
            mid
            for mid in target_metric_ids
            if al_low == mid or _is_metric_alias(al_low, mid)
        ]
        if not explicit_mids:
            continue
        # Handle ambiguous/exact preference (e.g. gross_revenue vs net_revenue vs revenue_with_tax)
        chosen_mid = next((mid for mid in explicit_mids if mid in al_low), explicit_mids[0])
        spec = target_specs.get(chosen_mid)
        if spec is not None and spec.definition_source != "catalog":
            unproven.add("unproven_metric_formula")
            bindings[al] = chosen_mid
            verified_metrics.add(chosen_mid)
            used_aliases.add(al)
            continue
        res = _verify_single_metric_expr(
            rexp,
            eexp,
            chosen_mid,
            outer_select,
            cte_info,
            ctx=ctx,
            expected_date_col=expected_date_col,
            active_where_nodes=active_where_nodes,
        )
        if res == "match":
            bindings[al] = chosen_mid
            verified_metrics.add(chosen_mid)
            used_aliases.add(al)
        elif res == "contradiction":
            cat_spec = semantic.get(chosen_mid)
            formula_hint = cat_spec.formula if cat_spec else chosen_mid
            contradictions.append(
                (
                    f"Biểu thức cho chỉ số `{chosen_mid}` (cột `{al}`) không khớp công thức chuẩn catalog `{formula_hint}`.",
                    f"Sửa biểu thức cột `{al}` thành `{formula_hint}`.",
                )
            )
            used_aliases.add(al)
        else:
            unproven.add("unproven_metric_formula")
            bindings[al] = chosen_mid
            verified_metrics.add(chosen_mid)
            used_aliases.add(al)

    aux_num_names = frozenset(
        {"late_lines", "late_shipments", "late_count", "returned_lines", "returned_items", "numerator"}
    )
    aux_den_names = frozenset(
        {"total_lines", "total_shipments", "total_items", "line_count", "denominator"}
    )
    aux_count_skip_names = frozenset(
        {"line_cnt", "line_count", "total_lines", "sample_cnt", "cnt"}
    )

    # Step B: Match remaining target metrics against remaining aggregate/ratio projections
    remaining_projs = [(al, rexp, eexp) for al, rexp, eexp in metric_projs if al not in used_aliases]
    for mid in target_metric_ids:
        if mid in verified_metrics:
            continue
        spec = target_specs.get(mid)
        if spec is not None and spec.definition_source != "catalog":
            unproven.add("unproven_metric_formula")
            continue
        matched_al: list[str] = []
        contradicted_al: list[str] = []
        unverif_al: list[str] = []
        for al, rexp, eexp in remaining_projs:
            al_low = al.lower()
            # Skip auxiliary sample_floor count columns (and auxiliary rate num/den counts audited in Step C)
            if mid != "order_count" and al_low in aux_count_skip_names:
                continue
            if mid in {"late_delivery_rate", "returned_line_rate"} and al_low in (aux_num_names | aux_den_names):
                continue
            r = _verify_single_metric_expr(
                rexp,
                eexp,
                mid,
                outer_select,
                cte_info,
                ctx=ctx,
                expected_date_col=expected_date_col,
                active_where_nodes=active_where_nodes,
            )
            if r == "match":
                matched_al.append(al)
            elif r == "contradiction":
                contradicted_al.append(al)
            else:
                unverif_al.append(al)
        if matched_al:
            for mal in matched_al:
                bindings[mal] = mid
                used_aliases.add(mal)
            verified_metrics.add(mid)
        elif contradicted_al and not is_multi_step:
            cat_spec = semantic.get(mid)
            formula_hint = cat_spec.formula if cat_spec else mid
            contradictions.append(
                (
                    f"Chỉ số `{mid}` yêu cầu công thức chuẩn `{formula_hint}` nhưng cột `{contradicted_al[0]}` trong SQL tính theo công thức khác.",
                    f"Dùng đúng công thức catalog `{formula_hint}` cho `{mid}`.",
                )
            )
        elif unverif_al:
            unproven.add("unproven_metric_formula")
            bindings[unverif_al[0]] = mid
            verified_metrics.add(mid)
        elif not is_multi_step and remaining_projs:
            # Also handle edge case when auxiliary count isn't excluded and only non-matching cols exist
            cat_spec = semantic.get(mid)
            formula_hint = cat_spec.formula if cat_spec else mid
            contradictions.append(
                (
                    f"Truy vấn thiếu phép tính đúng cho chỉ số `{mid}` (`{formula_hint}`).",
                    f"Bổ sung biểu thức chuẩn `{formula_hint}`.",
                )
            )

    # Step C: Also audit explicit auxiliary rate numerator/denominator projections when a rate metric is requested
    rate_target_ids = [mid for mid in target_metric_ids if mid in {"late_delivery_rate", "returned_line_rate"}]
    if rate_target_ids and not contradictions:
        aux_kind: Literal["late", "returned"] = "late" if "late_delivery_rate" in rate_target_ids else "returned"
        aux_nonnull = _active_cohort_nonnull_cols(outer_select, cte_info, ctx, active_where_nodes)
        for al, rexp, eexp in projections:
            al_low = al.lower()
            if al in bindings or al_low not in (aux_num_names | aux_den_names):
                continue
            target_e = eexp if eexp is not None else rexp
            if any(isinstance(n, exp.Window) for n in target_e.walk()):
                unproven.add("unproven_metric_formula")
                continue
            if al_low in aux_num_names:
                a_res, _aw, _af = _verify_rate_numerator(
                    target_e,
                    aux_kind,
                    ctx=ctx,
                    expected_date_col=expected_date_col,
                    nonnull_cols=aux_nonnull,
                    active_where_nodes=active_where_nodes,
                )
                if a_res == "contradiction":
                    contradictions.append(
                        (
                            f"Cột tử số phụ trợ `{al}` không khớp định nghĩa đếm dòng đúng phạm vi của `{rate_target_ids[0]}`.",
                            f"Dùng đúng bộ đếm dòng hợp lệ cho `{al}` trên toàn cohort.",
                        )
                    )
                elif a_res == "unverifiable":
                    unproven.add("unproven_metric_formula")
            elif al_low in aux_den_names:
                d_res, _dw, _df = _verify_rate_denominator(
                    target_e,
                    ctx=ctx,
                    expected_date_col=expected_date_col,
                    nonnull_cols=aux_nonnull,
                    active_where_nodes=active_where_nodes,
                )
                if d_res == "contradiction":
                    contradictions.append(
                        (
                            f"Cột mẫu số phụ trợ `{al}` không đếm đúng toàn bộ cohort của `{rate_target_ids[0]}`.",
                            f"Dùng `COUNT(*)` (hoặc tương đương toàn cohort) cho `{al}`.",
                        )
                    )
                elif d_res == "unverifiable":
                    unproven.add("unproven_metric_formula")

    if bound_exprs_out is not None:
        for b_al in bindings:
            if b_al in proj_by_alias:
                bound_exprs_out.append(proj_by_alias[b_al])

    return contradictions, unproven, bindings


def _is_metric_alias(col_lower: str, metric_id: str) -> bool:
    if col_lower == metric_id:
        return True
    if col_lower in get_semantic_metrics():
        return False
    distinct_catalog_revenues = {"net_revenue", "gross_revenue", "revenue_with_tax"}
    if col_lower in distinct_catalog_revenues and metric_id in distinct_catalog_revenues:
        return False
    alias_sets: dict[str, tuple[str, ...]] = {
        "net_revenue": ("net_revenue", "revenue", "doanh_thu", "total_net_revenue", "total_revenue"),
        "gross_revenue": ("gross_revenue", "gross_rev", "list_value"),
        "revenue_with_tax": ("revenue_with_tax", "gross_tax_revenue"),
        "total_discount": ("total_discount", "discount_amount", "discount"),
        "total_tax": ("total_tax", "tax_amount"),
        "gross_profit": ("gross_profit", "profit"),
        "order_count": ("order_count", "total_orders", "orders_count", "order_cnt", "num_orders", "count"),
        "inventory_value": ("inventory_value", "stock_value", "total_inventory_value"),
        "average_order_value": ("average_order_value", "aov", "avg_order_value"),
        "late_delivery_rate": ("late_delivery_rate", "late_rate", "late_rate_pct", "late_pct"),
        "returned_line_rate": ("returned_line_rate", "return_rate", "return_rate_pct"),
    }
    return any(tok in col_lower for tok in alias_sets.get(metric_id, (metric_id,)))

def _ast_has_any_grouping_sets(parsed: exp.Expression) -> bool:
    """Return True if ANY SELECT block (outer, CTE, or inline subquery) uses ROLLUP/CUBE/GROUPING SETS."""
    return any(_inspect_select_partition_safety(sel)[0] for sel in parsed.find_all(exp.Select))


def _detect_ratio_scale_from_expr(expr: exp.Expression) -> str | None:
    """Detect whether an AST projection expression computes a 0-100 percentage or 0-1 ratio."""
    inner = _unwrap_metric_projection_shell(expr)
    if inner is None:
        return None
    if isinstance(inner, exp.Anonymous) and (inner.name or "").lower() == "round":
        inner = _unwrap_lossless_expr(inner.expressions[0]) if inner.expressions else None
    elif isinstance(inner, exp.Round):
        inner = _unwrap_lossless_expr(inner.this)
    if inner is None:
        return None
    # Unwrap COALESCE(ratio, ...) when checking scale (COALESCE itself is flagged separately if = 0)
    if isinstance(inner, exp.Coalesce) and inner.this is not None:
        inner = _unwrap_lossless_expr(inner.this)
    if inner is None:
        return None

    has_div = isinstance(inner, exp.Div) or any(isinstance(n, exp.Div) for n in inner.walk())
    if not has_div:
        return None
    # Check if division is a rate (divisor references COUNT or DISTINCT orderkey) and excludes pure money subtraction
    if isinstance(inner, exp.Sub):
        return None
    has_count_denom = False
    for div_node in [inner] if isinstance(inner, exp.Div) else list(inner.find_all(exp.Div)):
        denom_sql = div_node.expression.sql(dialect="duckdb").lower() if div_node.expression else ""
        if "count(" in denom_sql or "line" in denom_sql or "order" in denom_sql or "total" in denom_sql:
            has_count_denom = True
    if not has_count_denom:
        # Also allow CTE-projected denominator columns if name contains line/total
        all_cols = {c.name.lower() for c in inner.find_all(exp.Column)}
        if not (all_cols & {"late_lines", "total_lines", "late_shipments", "total_shipments", "total_items", "returned_items", "cnt"}):
            return None

    for mul in inner.find_all(exp.Mul):
        left_lit = _extract_numeric_literal(mul.left)
        right_lit = _extract_numeric_literal(mul.right)
        if left_lit == Decimal(100) or right_lit == Decimal(100):
            return "percent"
    return "ratio"


def _extract_column_unit_overrides(tree: exp.Expression) -> dict[str, str]:
    outer_select = tree if isinstance(tree, exp.Select) else tree.find(exp.Select)
    if not isinstance(outer_select, exp.Select):
        return {}
    overrides: dict[str, str] = {}
    for proj in outer_select.expressions:
        alias = proj.alias_or_name
        if not alias:
            continue
        expr = proj.this if isinstance(proj, exp.Alias) else proj
        unit = _detect_ratio_scale_from_expr(expr)
        if unit is not None:
            overrides[alias] = unit
    return overrides


def _expr_resolves_to_rounded_div(
    node: exp.Expression,
    select_alias_map: Mapping[str, exp.Expression],
    seen: set[str] | None = None,
) -> int | None:
    """Return rounding precision k<=4 if `node` resolves to `ROUND(<ratio/div>, k)`, else None."""
    seen = seen or set()
    cur = _unwrap_lossless_expr(node)
    if cur is None:
        return None
    if isinstance(cur, exp.Column) and not cur.table:
        cname = (cur.name or "").lower()
        if cname in select_alias_map and cname not in seen:
            seen.add(cname)
            return _expr_resolves_to_rounded_div(select_alias_map[cname], select_alias_map, seen)
        return None
    prec: Decimal | None = None
    inner_arg: exp.Expression | None = None
    if isinstance(cur, exp.Round):
        inner_arg = cur.this
        prec = _extract_numeric_literal(cur.args.get("decimals"))
        if prec is None:
            prec = Decimal(0)
    elif isinstance(cur, exp.Anonymous) and (cur.name or "").lower() == "round" and cur.expressions:
        inner_arg = cur.expressions[0]
        prec = _extract_numeric_literal(cur.expressions[1]) if len(cur.expressions) > 1 else Decimal(0)
    if (
        inner_arg is not None
        and prec is not None
        and prec <= Decimal(4)
        and (
            _detect_ratio_scale_from_expr(inner_arg) is not None
            or any(isinstance(n, exp.Div) for n in inner_arg.walk())
        )
    ):
        return int(prec)
    return None
