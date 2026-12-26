"""Internal records produced by deterministic per-artifact verification."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from itertools import pairwise
from types import SimpleNamespace
from typing import Any, Literal

import sqlglot
from sqlglot import exp

from src.agents.analytics.query_budget import sha256_sql
from src.models.analysis import (
    AnalysisContext,
    ArtifactCoverageLineage,
    ProofLevel,
    VerificationFinding,
    VerifiedFact,
)
from src.models.artifacts import AnalysisPlan, QueryArtifact
from src.utils.numeric_values import format_canonical_decimal, parse_typed_number
from src.utils.schema_context import (
    TPCH_CATALOG_VERSION,
    TPCH_DATE_ROLES,
    get_semantic_metrics,
)

from .common import (
    _FOUR_DEC,
    _coerce_decimal_strict,
    _fmt_money_display,
    _fmt_rate_display,
    _scale_of_decimal,
)
from .metric_proofs import (
    _ast_has_any_grouping_sets,
    _expr_resolves_to_rounded_div,
    _extract_column_unit_overrides,
    _is_metric_alias,
)
from .period_mapping import (
    _detect_period_columns,
    _format_period_range_label,
    _is_period_label_projection_candidate,
    _period_delta_projection_relation,
    _period_expression_casts_supported,
    _period_label_role_map,
    _period_projection_is_exact,
    _period_projection_is_rounded,
    _period_projection_precision_supported,
    _period_projection_round_scale,
    _period_projection_rounding_error,
)
from .pre_execution import verify_sql_pre_execution
from .sql_expression import (
    _build_cte_and_alias_maps,
    _collect_cte_info,
    _expand_cte_expr,
    _extract_numeric_literal,
    _is_approx_equal_double,
    _source_alias_to_relation,
)
from .sql_scope import (
    _active_where_date_predicates_match_extracted_scope,
    _collect_active_where_nodes,
    _collect_effective_date_coverage,
    _collect_join_safety_violations,
)


def _single_comparison_period_label(sql: str, ctx: AnalysisContext | None) -> str | None:
    """Bind a complete artifact to one proven comparison window."""
    if (
        not ctx or not ctx.period or not ctx.baseline
        or ctx.date_role not in TPCH_DATE_ROLES
    ):
        return None
    notes = {r.notes for r in ctx.requirements}
    grouped = "late_line_contribution" in notes and ctx.dimensions == ["lineitem.l_shipmode"]
    if not grouped and (ctx.dimensions or "order_value_decomposition" not in notes):
        return None
    try:
        tree = sqlglot.parse_one(sql, read="duckdb")
    except sqlglot.errors.ParseError:
        return None
    if (
        not isinstance(tree, exp.Select) or len(list(tree.find_all(exp.Select))) != 1
        or tree.args.get("having") or tree.args.get("limit") or tree.args.get("offset")
        or tree.args.get("distinct") or any(tree.find_all((exp.Window, exp.Qualify)))
    ):
        return None
    group = tree.args.get("group")
    if grouped:
        if (
            group is None or len(group.expressions) != 1 or len(group.args) != 1
            or not isinstance(group.expressions[0], exp.Column)
            or group.expressions[0].name.lower() != "l_shipmode"
        ):
            return None
    elif group is not None:
        return None
    ctes = _collect_cte_info(tree)
    date_cols, intervals, tautology, _unparsed, negated = _collect_effective_date_coverage(
        tree, ctes,
    )
    expected_column = TPCH_DATE_ROLES[ctx.date_role].column.lower()
    if tautology or negated or date_cols != {expected_column} or len(intervals) != 1:
        return None
    if _active_where_date_predicates_match_extracted_scope(
        _collect_active_where_nodes(tree, ctes), expected_column,
        cte_info=ctes, fallback_select=tree,
    ) is not True:
        return None
    column, start, end = intervals[0]
    if column != expected_column:
        return None
    periods = [
        period for period in (ctx.baseline, ctx.period)
        if (period.start, period.end_exclusive) == (start, end)
    ]
    return _format_period_range_label(periods[0]) if len(periods) == 1 else None


def _series_bucket_label(value: Any, grain: str | None) -> str | None:
    from datetime import date, datetime

    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, str):
        try:
            value = date.fromisoformat(value[:10])
        except ValueError:
            return None
    if not isinstance(value, date):
        return None
    from .period_mapping import _format_period_label

    return _format_period_label(value, grain)


@dataclass(frozen=True, slots=True)
class _DirectPeriodTotal:
    value: Decimal
    fact_id: str
    artifact_key: str


@dataclass(frozen=True, slots=True)
class _PeriodTotal:
    value: Decimal
    fact_id: str


@dataclass(frozen=True, slots=True)
class _RollupCandidate:
    artifact: QueryArtifact
    lineage: ArtifactCoverageLineage
    baseline_sum: Decimal
    focal_sum: Decimal
    delta_sum: Decimal
    baseline_column: str
    focal_column: str
    dimension_column: str
    base_verdict: ProofLevel


@dataclass(frozen=True, slots=True)
class _BreakdownSummary:
    artifact_key: str
    baseline_sum: Decimal
    focal_sum: Decimal
    delta_sum: Decimal
    can_rollup: bool
    block_reason: str | None
    row_delta_unverifiable: bool
    row_delta_mismatch: bool
    period_totals_unverifiable: bool


@dataclass(frozen=True, slots=True)
class _RateSortKey:
    row_index: int
    exact_ratio: Decimal | None
    entity_name: str
    entity_id: str


@dataclass(frozen=True, slots=True)
class _RankValue:
    value: Decimal
    scale: int | None
    rounded: bool


@dataclass(frozen=True, slots=True)
class _RowDelta:
    value: Decimal | None
    scale: int | None
    rounded: bool


@dataclass(frozen=True, slots=True)
class _RowDeltaCandidate:
    row: dict[str, Any]
    delta: _RowDelta


@dataclass(frozen=True, slots=True)
class _ContributionRow:
    dimension_value: Any
    baseline_value: Decimal
    focal_value: Decimal
    delta: Decimal


@dataclass(frozen=True, slots=True)
class _RowContribution:
    dimension_value: Any
    value: Decimal
    rounding_error: Decimal | None


@dataclass(frozen=True, slots=True)
class _ReconciliationSource:
    artifact: QueryArtifact
    artifact_key: str
    baseline_column: str
    focal_column: str
    delta_column: str
    dimension_column: str


@dataclass(slots=True)
class _FactIdAllocator:
    value: int = 0

    def next(self) -> str:
        self.value += 1
        return f"fact_{self.value}"


@dataclass(frozen=True, slots=True)
class _ArtifactProcessingContext:
    artifacts: Sequence[QueryArtifact]
    analysis_context: AnalysisContext | None
    requirements: Sequence[Any]
    semantic_metrics: Mapping[str, Any]
    source_snapshot: str | None
    attempts_by_id: Mapping[str, Any]
    source_mismatch: bool
    plan: AnalysisPlan | None
    preview_row_cap: int
    default_row_limit: int
    require_attempt_lineage: bool
    fact_ids: _FactIdAllocator


@dataclass(slots=True)
class _ArtifactProcessingResult:
    findings: list[VerificationFinding] = field(default_factory=list)
    lineage_records: list[ArtifactCoverageLineage] = field(default_factory=list)
    facts: list[VerifiedFact] = field(default_factory=list)
    rollup_candidates: list[_RollupCandidate] = field(default_factory=list)
    direct_period_totals: dict[str, _DirectPeriodTotal] = field(default_factory=dict)
    breakdown_summaries: list[_BreakdownSummary] = field(default_factory=list)
    no_data_valid: bool = False


def _metric_fact_presentation(
    val: Decimal,
    metric_id: str | None,
    semantic: Mapping[str, Any],
) -> tuple[
    str,
    str,
    Literal["integer", "decimal", "ratio_percent", "float_approx", "undefined"],
    int,
    int,
    Literal["currency", "count", "percent", "ratio", "quantity", "unknown"],
]:
    """Return canonical/display formatting and unit metadata matching metric definition."""
    metric_spec = semantic.get(metric_id or "") if metric_id else None
    spec_unit = getattr(metric_spec, "unit", None) or ""
    spec_agg = getattr(metric_spec, "aggregation", None) or ""
    if spec_unit.startswith("count") or spec_agg == "count_distinct":
        scale = _scale_of_decimal(val)
        if scale == 0:
            ival = int(val)
            return str(ival), f"{ival:,}", "integer", 0, 0, "count"
        return (
            format_canonical_decimal(val),
            format_canonical_decimal(val),
            "decimal",
            scale,
            scale,
            "count",
        )
    if spec_unit == "quantity":
        scale = _scale_of_decimal(val)
        if scale == 0:
            ival = int(val)
            return str(ival), f"{ival:,}", "integer", 0, 0, "quantity"
        return format_canonical_decimal(val), _fmt_money_display(val, 2), "decimal", scale, 2, "quantity"
    return (
        format_canonical_decimal(val),
        _fmt_money_display(val, 2),
        "decimal",
        _scale_of_decimal(val),
        2,
        "currency",
    )

def _match_column_case_insensitive(
    columns: Sequence[str],
    candidates: Sequence[str],
    *,
    exclude: set[str] | None = None,
) -> str | None:
    exclude_l = {c.lower() for c in (exclude or set())}
    col_map = {c.lower(): c for c in columns if c.lower() not in exclude_l}
    for cand in candidates:
        hit = col_map.get(cand.lower())
        if hit is not None:
            return hit
    for cand in candidates:
        cl = cand.lower()
        for c_l, c_orig in col_map.items():
            if cl in c_l or c_l in cl:
                return c_orig
    return None

def _rank_order_is_stable(
    ordered_values: Sequence[_RankValue],
    *,
    use_magnitude: bool,
    descending: bool,
) -> bool:
    def _bounds(value: Decimal, scale: int | None, rounded: bool) -> tuple[Decimal, Decimal] | None:
        if not rounded:
            return value, value
        if scale is None:
            return None
        error = Decimal("0.5").scaleb(-scale)
        return value - error, value + error

    intervals: list[tuple[Decimal, Decimal]] = []
    for item in ordered_values:
        bounds = _bounds(item.value, item.scale, item.rounded)
        if bounds is None:
            return False
        low, high = bounds
        if use_magnitude:
            min_magnitude = Decimal(0) if low <= 0 <= high else min(abs(low), abs(high))
            max_magnitude = max(abs(low), abs(high))
            bounds = (min_magnitude, max_magnitude)
        intervals.append(bounds)

    for (left_low, left_high), (right_low, right_high) in pairwise(intervals):
        if descending and left_low <= right_high:
            return False
        if not descending and left_high >= right_low:
            return False
    return True

def _ratio_percent_at_report_precision(
    numerator: Decimal,
    denominator: Decimal,
    *,
    numerator_round_scale: int | None,
    denominator_round_scale: int | None,
    has_numerator_rounding: bool,
    has_denominator_rounding: bool,
    output_scale: int,
    numerator_rounding_error: Decimal | None = None,
    denominator_rounding_error: Decimal | None = None,
) -> Decimal | None:
    if denominator == 0:
        return None
    if not has_numerator_rounding and not has_denominator_rounding:
        return ((numerator * Decimal(100)) / denominator).quantize(
            Decimal(1).scaleb(-output_scale), rounding=ROUND_HALF_UP
        )
    if (
        has_numerator_rounding
        and numerator_round_scale is None
        and numerator_rounding_error is None
    ) or (
        has_denominator_rounding
        and denominator_round_scale is None
        and denominator_rounding_error is None
    ):
        return None
    numerator_error = numerator_rounding_error
    if numerator_error is None:
        numerator_error = (
            Decimal("0.5").scaleb(-numerator_round_scale)
            if has_numerator_rounding and numerator_round_scale is not None
            else Decimal(0)
        )
    denominator_error = denominator_rounding_error
    if denominator_error is None:
        denominator_error = (
            Decimal("0.5").scaleb(-denominator_round_scale)
            if has_denominator_rounding and denominator_round_scale is not None
            else Decimal(0)
        )
    numerator_bounds = (numerator - numerator_error, numerator + numerator_error)
    denominator_bounds = (denominator - denominator_error, denominator + denominator_error)
    if denominator_bounds[0] <= 0 <= denominator_bounds[1]:
        return None
    quantum = Decimal(1).scaleb(-output_scale)
    rounded_ratios = {
        ((n * Decimal(100)) / d).quantize(quantum, rounding=ROUND_HALF_UP)
        for n in numerator_bounds
        for d in denominator_bounds
    }
    return next(iter(rounded_ratios)) if len(rounded_ratios) == 1 else None

def _check_rollup_sql_conditions(
    sql: str,
    lineage: ArtifactCoverageLineage,
    ctx: AnalysisContext,
    *,
    default_row_limit: int = 1000,
    pre_proof: ProofLevel | None = None,
    non_measure_cols: Sequence[str] | None = None,
    allow_rounded_projections: bool = False,
) -> tuple[bool, str | None]:
    """Verify the strict Additive Partition Rollup conditions on a breakdown SQL query."""
    if pre_proof == "unverifiable":
        return False, "pre_execution_unverifiable"
    semantic = get_semantic_metrics()
    if len(ctx.metrics) != 1:
        return False, "multi_metric_artifact"
    m_spec = semantic.get(ctx.metrics[0].metric_id)
    if m_spec is None or m_spec.additivity != "additive":
        return False, "non_additive_metric"
    if lineage.is_legacy_untyped:
        return False, "legacy_untyped_float"
    if lineage.is_truncated_at_cap or (
        lineage.is_sql_limited
        and (
            ctx.top_n is not None
            or lineage.sql_limit_value is None
            or lineage.sql_limit_value < default_row_limit
        )
    ):
        return False, "sql_limited_or_truncated"

    try:
        parsed = sqlglot.parse_one(sql, read="duckdb")
    except sqlglot.errors.ParseError:
        return False, "sql_unparseable"

    if isinstance(parsed, exp.Union) or any(True for _ in parsed.find_all(exp.Union)):
        return False, "has_union_partitions"
    if any(True for _ in parsed.find_all((exp.Window, exp.Qualify))):
        return False, "has_window_or_qualify"

    outer = parsed if isinstance(parsed, exp.Select) else parsed.find(exp.Select)
    if not isinstance(outer, exp.Select):
        return False, "not_select_ast"
    for sel in parsed.find_all(exp.Select):
        if sel.args.get("distinct"):
            return False, "distinct_projection"
        if sel.args.get("having") is not None:
            return False, "has_having_filter"
        if sel is not outer and sel.args.get("limit") is not None:
            return False, "sql_limited_or_truncated"
    if _ast_has_any_grouping_sets(parsed):
        return False, "overlapping_grouping_sets"

    cte_names = [
        (cte.alias_or_name or "").casefold()
        for cte in parsed.find_all(exp.CTE)
        if cte.alias_or_name
    ]
    if len(cte_names) != len(set(cte_names)):
        return False, "ambiguous_cte_projection"
    cte_info = _collect_cte_info(parsed)
    outer_sources = _source_alias_to_relation(outer)
    has_derived_source = bool(cte_info) or any(
        relation_name == "__subquery__" for relation_name, _ in outer_sources.values()
    )

    # Condition 2: ensure effective outer projections remain exact through CTE/subquery aliases.
    for proj in outer.expressions:
        expr = proj.this if isinstance(proj, exp.Alias) else proj
        if any(isinstance(node, exp.Star) for node in expr.walk()):
            return False, "unverifiable_projection_precision"
        if has_derived_source:
            expr = _expand_cte_expr(expr, outer, cte_info)
            if expr is None:
                return False, "unverifiable_projection_precision"
        if not _period_expression_casts_supported(expr):
            return False, "unsupported_numeric_precision"
        for fn in expr.find_all((exp.Round, exp.Anonymous)):
            fname = "round" if isinstance(fn, exp.Round) else (fn.name or "").lower()
            if fname == "round" and not allow_rounded_projections:
                return False, "rounded_sql_projection"

    # Condition 4: verify non-overlapping GROUP BY partition + non-duplicating FK->PK joins
    group_node = outer.args.get("group")
    if group_node is None or not group_node.expressions:
        return False, "not_grouped"
    if non_measure_cols is not None and len(group_node.expressions) > len(non_measure_cols):
        return False, "unprojected_group_by_columns"
    cte_info = _collect_cte_info(parsed)
    where_nodes = _collect_active_where_nodes(outer, cte_info)
    if _collect_join_safety_violations(parsed, where_nodes):
        return False, "unsafe_join_condition"
    tables = {(t.name or "").lower() for t in parsed.find_all(exp.Table) if t.name}
    if "partsupp" in tables and "lineitem" in tables:
        return False, "partsupp_lineitem_join"

    return True, None


def _normalize_artifact(
    art: QueryArtifact,
    art_idx: int,
    context: _ArtifactProcessingContext,
) -> _NormalizedArtifact:
    ctx = context.analysis_context
    reqs = context.requirements
    plan = context.plan
    artifacts = context.artifacts
    default_row_limit = context.default_row_limit
    art_key = f"{art.task_id}:{art.attempt_id or art_idx}"
    sql_hash = sha256_sql(art.sql or "")
    rows = art.data or []
    cols = art.columns or (list(rows[0].keys()) if rows else [])

    # Parse limit/AST metadata
    is_limited = False
    limit_val: int | None = None
    has_sql_group_by = False
    column_unit_overrides: dict[str, str] = {}
    select_alias_map_art: dict[str, exp.Expression] = {}
    pre_ok = True
    pre_proof: ProofLevel = "unverifiable"
    col_metric_bindings: dict[str, str] = {}
    pre_findings: list[VerificationFinding] = []
    if art.sql:
        try:
            parsed = sqlglot.parse_one(art.sql, read="duckdb")
            column_unit_overrides = _extract_column_unit_overrides(parsed)
            _, _, select_alias_map_art = _build_cte_and_alias_maps(parsed)
            outer = parsed if isinstance(parsed, exp.Select) else parsed.find(exp.Select)
            has_sql_group_by = isinstance(outer, exp.Select) and outer.args.get("group") is not None
            if isinstance(outer, exp.Select) and outer.args.get("limit") is not None:
                lim_node = outer.args["limit"]
                is_limited = True
                if lim_node.expression is not None:
                    lit = _extract_numeric_literal(lim_node.expression)
                    if lit is not None:
                        limit_val = int(lit)
        except sqlglot.errors.ParseError:
            pass
        if art.status == "SUCCESS" and ctx is not None:
            is_multi = len(artifacts) > 1 or (plan is not None and len(plan.tasks) > 1) or art.task_id == "verify_totals"
            task_obj = next((t for t in plan.tasks if t.task_id == art.task_id), None) if plan else None
            if task_obj is None and art.task_id == "verify_totals":
                task_obj = SimpleNamespace(task_id="verify_totals", description="Tổng hai kỳ kiểm chứng")
            pre_res = verify_sql_pre_execution(
                art.sql,
                ctx,
                task=task_obj,
                requirements=reqs,
                default_row_limit=default_row_limit,
                is_multi_step=is_multi,
                allow_authorized_pii=True,
            )
            pre_proof = pre_res.proof_level
            col_metric_bindings = dict(pre_res.column_metric_bindings)
            if not pre_res.is_accepted:
                pre_ok = False
                pre_findings = list(pre_res.findings)

    is_truncated_cap = bool(
        is_limited and limit_val == default_row_limit and len(rows) >= default_row_limit
    )
    # Legacy float detection
    is_legacy_untyped = False
    if art.status == "SUCCESS" and rows and ctx is not None:
        for r in rows:
            for k, v in r.items():
                col_meta = art.column_types.get(k) if art.column_types else None
                c_type = str((col_meta or {}).get("type") or "").upper()
                if isinstance(v, float) and c_type not in {"DOUBLE", "FLOAT", "FLOAT4", "FLOAT8", "REAL", "DOUBLE PRECISION"}:
                    is_legacy_untyped = True
                    break
            if is_legacy_untyped:
                break
        if (
            not is_legacy_untyped
            and art.data_encoding != "typed-v1"
            and art.column_types == {}
            and any(isinstance(v, float) for r in rows for v in r.values())
        ):
            is_legacy_untyped = True

    complete_ranking = (
        not is_truncated_cap
        and (
            ctx is None
            or ctx.top_n is not None
            or not is_limited
            or (limit_val is not None and limit_val >= len(rows))
        )
    )

    is_pre_unverifiable = bool(ctx is not None and art.status == "SUCCESS" and pre_ok and pre_proof == "unverifiable")
    base_verdict: Literal["verified", "unverifiable", "contradicted"] = (
        "unverifiable"
        if (
            is_legacy_untyped
            or is_pre_unverifiable
            or any(m.definition_source != "catalog" for m in (ctx.metrics if ctx else []))
        )
        else "verified"
    )
    return _NormalizedArtifact(
        artifact_key=art_key,
        sql_hash=sql_hash,
        rows=rows,
        columns=cols,
        is_limited=is_limited,
        limit_value=limit_val,
        has_sql_group_by=has_sql_group_by,
        column_unit_overrides=column_unit_overrides,
        select_alias_map=select_alias_map_art,
        pre_accepted=pre_ok,
        pre_proof=pre_proof,
        column_metric_bindings=col_metric_bindings,
        pre_findings=pre_findings,
        is_truncated_at_cap=is_truncated_cap,
        is_legacy_untyped=is_legacy_untyped,
        complete_ranking=complete_ranking,
        is_pre_unverifiable=is_pre_unverifiable,
        base_verdict=base_verdict,
    )



@dataclass(slots=True)
class _NormalizedArtifact:
    artifact_key: str
    sql_hash: str
    rows: list[dict[str, Any]]
    columns: list[str]
    is_limited: bool
    limit_value: int | None
    has_sql_group_by: bool
    column_unit_overrides: dict[str, str]
    select_alias_map: dict[str, exp.Expression]
    pre_accepted: bool
    pre_proof: ProofLevel
    column_metric_bindings: dict[str, str]
    pre_findings: list[VerificationFinding]
    is_truncated_at_cap: bool
    is_legacy_untyped: bool
    complete_ranking: bool
    is_pre_unverifiable: bool
    base_verdict: Literal["verified", "unverifiable", "contradicted"]


def _build_artifact_lineage(
    art: QueryArtifact,
    normalized: _NormalizedArtifact,
    context: _ArtifactProcessingContext,
) -> ArtifactCoverageLineage:
    lineage_valid = True
    lineage_reason: str | None = None
    if art.status != "SUCCESS":
        lineage_valid = False
        lineage_reason = f"non_success_status:{art.status}"
    elif getattr(art, "invalidation_reason", None):
        lineage_valid = False
        lineage_reason = f"invalidated:{art.invalidation_reason}"
    elif context.source_mismatch:
        lineage_valid = False
        lineage_reason = "source_snapshot_mismatch"
    elif context.require_attempt_lineage or (
        art.attempt_id is not None and bool(context.attempts_by_id)
    ):
        if not art.attempt_id or not context.attempts_by_id:
            lineage_valid = False
            lineage_reason = "missing_attempt_lineage"
        else:
            attempt = context.attempts_by_id.get(art.attempt_id)
            if attempt is None:
                lineage_valid = False
                lineage_reason = "unknown_attempt_id"
            elif attempt.status != "completed":
                lineage_valid = False
                lineage_reason = f"attempt_status_{attempt.status}"
            elif attempt.sql_hash and normalized.sql_hash and attempt.sql_hash != normalized.sql_hash:
                lineage_valid = False
                lineage_reason = "attempt_sql_hash_mismatch"

    rollup_blocked_reason = lineage_reason if not lineage_valid else None
    if lineage_valid and not normalized.pre_accepted:
        rollup_blocked_reason = (
            normalized.pre_findings[0].code
            if normalized.pre_findings
            else "pre_exec_contradiction"
        )

    return ArtifactCoverageLineage(
        artifact_key=normalized.artifact_key,
        task_id=art.task_id,
        attempt_id=art.attempt_id,
        sql_hash=normalized.sql_hash,
        status=art.status,
        lineage_valid=lineage_valid,
        lineage_reason=lineage_reason,
        is_legacy_untyped=normalized.is_legacy_untyped,
        returned_row_count=len(normalized.rows),
        model_preview_row_count=min(len(normalized.rows), context.preview_row_cap),
        ui_projected_row_count=len(normalized.rows),
        is_sql_limited=normalized.is_limited,
        sql_limit_value=normalized.limit_value,
        is_truncated_at_cap=normalized.is_truncated_at_cap,
        can_derive_total=False,
        rollup_blocked_reason=rollup_blocked_reason,
        complete_ranking_coverage=False,
    )


def _process_single_artifact(
    art: QueryArtifact,
    art_idx: int,
    context: _ArtifactProcessingContext,
    *,
    no_data_valid_before: bool,
    prior_facts: Sequence[VerifiedFact],
) -> _ArtifactProcessingResult:
    ctx = context.analysis_context
    semantic = context.semantic_metrics
    snap_fp = context.source_snapshot
    default_row_limit = context.default_row_limit
    _next_fact_id = context.fact_ids.next
    result = _ArtifactProcessingResult(no_data_valid=no_data_valid_before)
    findings = result.findings
    facts = list(prior_facts)
    prior_fact_count = len(prior_facts)
    rollup_candidates = result.rollup_candidates
    direct_period_totals = result.direct_period_totals
    breakdown_sums = result.breakdown_summaries

    def _finish() -> _ArtifactProcessingResult:
        result.facts = facts[prior_fact_count:]
        return result
    normalized = _normalize_artifact(art, art_idx, context)
    lin = _build_artifact_lineage(art, normalized, context)
    result.lineage_records.append(lin)
    art_key = normalized.artifact_key
    sql_hash = normalized.sql_hash
    rows = normalized.rows
    cols = normalized.columns
    is_limited = normalized.is_limited
    limit_val = normalized.limit_value
    has_sql_group_by = normalized.has_sql_group_by
    column_unit_overrides = normalized.column_unit_overrides
    select_alias_map_art = normalized.select_alias_map
    pre_ok = normalized.pre_accepted
    pre_proof = normalized.pre_proof
    col_metric_bindings = normalized.column_metric_bindings
    lineage_valid = lin.lineage_valid
    is_truncated_cap = normalized.is_truncated_at_cap
    is_legacy_untyped = normalized.is_legacy_untyped
    complete_ranking = normalized.complete_ranking
    is_pre_unverifiable = normalized.is_pre_unverifiable
    base_verdict = normalized.base_verdict

    if lineage_valid and not pre_ok:
        findings.extend(
            finding.model_copy(update={"stage": "post_execution", "attempt_id": art.attempt_id})
            for finding in normalized.pre_findings
        )
    if is_pre_unverifiable:
        findings.append(
            VerificationFinding(
                code="SQL_SEMANTICS_UNVERIFIABLE",
                stage="post_execution",
                severity="warning",
                proof_level="unverifiable",
                message="Truy vấn sử dụng cấu trúc phức tạp (Window/Qualify/Union hoặc chỉ số chưa chuẩn hóa catalog); không cấp trạng thái verified.",
                task_id=art.task_id,
                attempt_id=art.attempt_id,
            )
        )
    if lineage_valid and pre_ok and not rows and not is_pre_unverifiable and not is_legacy_untyped:
        result.no_data_valid = True
    if lineage_valid and pre_ok and rows and is_legacy_untyped:
        findings.append(
            VerificationFinding(
                code="LEGACY_UNTYPED_FLOAT_PAYLOAD",
                stage="post_execution",
                severity="warning",
                proof_level="unverifiable",
                message="Artifact dùng payload float không có schema typed-v1; giữ unverifiable và không tự backfill thành verified.",
                task_id=art.task_id,
                attempt_id=art.attempt_id,
            )
        )

    if not lineage_valid or not pre_ok or not rows:
        return _finish()

    # Rate / numerator / denominator / sample floor / ranking verification
    series_column = None
    if ctx and any(req.objective_kind == "time_series" for req in ctx.requirements):
        from .period_mapping import calendar_group_column

        candidate = calendar_group_column(art.sql, ctx)
        if candidate in cols:
            series_column = candidate

    comparison_label = _single_comparison_period_label(art.sql, ctx)

    def _extract_rate_facts() -> bool:
        if ctx is not None and (
            any(m.metric_id in {"late_delivery_rate", "returned_line_rate"} for m in ctx.metrics)
            or len(ctx.metrics) == 1 and ctx.metrics[0].metric_id == "on_time_line_rate"
        ):
            num_col = _match_column_case_insensitive(
                cols,
                ("late_lines", "late_shipments", "returned_lines", "returned_items", "late_count", "on_time_lines", "numerator"),
            )
            den_col = _match_column_case_insensitive(
                cols,
                ("total_lines", "total_shipments", "total_items", "line_count", "denominator"),
                exclude={num_col} if num_col else set(),
            )
            rate_col = _match_column_case_insensitive(
                cols,
                ("late_rate_pct", "late_delivery_rate", "late_rate", "return_rate_pct", "returned_line_rate", "return_rate", "rate_pct", "on_time_line_rate"),
                exclude={c for c in (num_col, den_col) if c},
            )
            entity_id_col = _match_column_case_insensitive(cols, ("supplier_id", "s_suppkey", "customer_id", "c_custkey"))
            entity_name_col = _match_column_case_insensitive(
                cols,
                ("supplier_name", "s_name", "l_shipmode", "ship_mode", "c_mktsegment", "r_name", "n_name", "p_brand", "o_orderpriority", "name"),
                exclude={entity_id_col} if entity_id_col else set(),
            )
            excluded_rate_cols = {c for c in (num_col, den_col, rate_col, entity_id_col) if c} | set(col_metric_bindings)
            if entity_name_col is None:
                entity_name_col = next(
                    (
                        c
                        for c in cols
                        if c not in excluded_rate_cols
                        and parse_typed_number(rows[0].get(c), art.column_types.get(c) if art.column_types else None) is None
                    ),
                    None,
                )
            extra_rate_dim_cols = [
                c
                for c in cols
                if c not in (excluded_rate_cols | ({entity_name_col} if entity_name_col else set()))
                and parse_typed_number(rows[0].get(c), art.column_types.get(c) if art.column_types else None) is None
            ]

            row_sort_keys: list[_RateSortKey] = []
            rate_fact_by_row_idx: dict[int, VerifiedFact] = {}
            exact_rate_mismatch = False
            sample_floor_violated = False
            rate_rounded_prec = (
                _expr_resolves_to_rounded_div(
                    select_alias_map_art.get(rate_col.lower()),
                    select_alias_map_art,
                )
                if rate_col and select_alias_map_art.get(rate_col.lower()) is not None
                else None
            )

            # Check ranking coverage
            complete_ranking = (
                not is_truncated_cap
                and (
                    ctx.top_n is not None
                    or not is_limited
                    or (limit_val is not None and limit_val >= len(rows))
                )
            )
            lin.complete_ranking_coverage = complete_ranking

            for r_idx, row in enumerate(rows):
                num_dec = None
                den_dec = None
                if num_col:
                    num_dec, _ = _coerce_decimal_strict(row.get(num_col), art.column_types.get(num_col), allow_double=False)
                if den_col:
                    den_dec, _ = _coerce_decimal_strict(row.get(den_col), art.column_types.get(den_col), allow_double=False)
                sql_rate_raw = row.get(rate_col) if rate_col else None
                rate_meta = art.column_types.get(rate_col, {}) if rate_col and art.column_types else {}
                rate_unit = column_unit_overrides.get(rate_col or "") or rate_meta.get("unit")
                if rate_unit is None and rate_col:
                    rate_unit = "percent" if "pct" in rate_col.lower() else "ratio"
                sql_rate_dec, _ = _coerce_decimal_strict(sql_rate_raw, rate_meta, allow_double=True)

                if ctx.sample_floor is not None and den_dec is not None:
                    min_c = Decimal(ctx.sample_floor.min_count)
                    if ctx.sample_floor.operator == "gte" and den_dec < min_c or ctx.sample_floor.operator == "gt" and den_dec <= min_c:
                        sample_floor_violated = True

                ent_key: dict[str, Any] = {}
                if entity_id_col and row.get(entity_id_col) is not None:
                    ent_key["id"] = row.get(entity_id_col)
                if entity_name_col and entity_name_col != series_column and row.get(entity_name_col) is not None:
                    ent_key["name"] = row.get(entity_name_col)
                for edc in extra_rate_dim_cols:
                    if edc != series_column and row.get(edc) is not None:
                        ent_key[edc] = row.get(edc)

                if den_dec is not None and den_dec == Decimal(0):
                    # Undefined ratio: must NOT emit 0%
                    if sql_rate_dec is not None and sql_rate_dec == Decimal(0):
                        exact_rate_mismatch = True
                    facts.append(
                        VerifiedFact(
                            fact_id=_next_fact_id(),
                            metric_or_measure="late_delivery_rate" if "late_delivery_rate" in {m.metric_id for m in ctx.metrics} else ctx.metrics[0].metric_id,
                            metric_version=TPCH_CATALOG_VERSION,
                            canonical_value=None,
                            display_value="không xác định (mẫu số = 0)",
                            numeric_type="undefined",
                            unit="percent",
                            is_undefined=True,
                            undefined_reason="zero_denominator",
                            entity_key=ent_key,
                            period_label=_series_bucket_label(row.get(series_column), ctx.time_grain or ctx.period.grain)
                            if series_column and ctx.period else comparison_label,
                            numerator=str(int(num_dec)) if num_dec is not None else None,
                            denominator="0",
                            task_id=art.task_id,
                            attempt_id=art.attempt_id,
                            artifact_key=art_key,
                            sql_hash=sql_hash,
                            context_hash=ctx.context_hash,
                            source_fingerprint=snap_fp,
                            verdict="contradicted" if exact_rate_mismatch else base_verdict,
                            proof_method="numerator_denominator_ratio",
                        )
                    )
                    row_sort_keys.append(
                        _RateSortKey(
                            row_index=r_idx,
                            exact_ratio=None,
                            entity_name=str(ent_key.get("name") or ""),
                            entity_id=str(ent_key.get("id") or ""),
                        )
                    )
                    continue

                canonical_pct: Decimal | None = None
                exact_ratio_for_sort: Decimal | None = None
                if num_dec is not None and den_dec is not None and den_dec > 0:
                    exact_ratio_for_sort = num_dec / den_dec
                    canonical_pct = (exact_ratio_for_sort * Decimal(100)).quantize(_FOUR_DEC, rounding=ROUND_HALF_UP)
                    if sql_rate_dec is not None:
                        expected_in_sql_unit = (
                            exact_ratio_for_sort * Decimal(100)
                            if rate_unit == "percent"
                            else exact_ratio_for_sort
                        )
                        if rate_rounded_prec is not None:
                            tol = Decimal("0.51") * (Decimal(10) ** (-rate_rounded_prec))
                            if abs(sql_rate_dec - expected_in_sql_unit) > tol:
                                exact_rate_mismatch = True
                        elif not _is_approx_equal_double(sql_rate_dec, expected_in_sql_unit):
                            exact_rate_mismatch = True
                elif sql_rate_dec is not None:
                    exact_ratio_for_sort = (
                        sql_rate_dec / Decimal(100) if rate_unit == "percent" else sql_rate_dec
                    )
                    canonical_pct = (exact_ratio_for_sort * Decimal(100)).quantize(_FOUR_DEC, rounding=ROUND_HALF_UP)

                row_sort_keys.append(
                    _RateSortKey(
                        row_index=r_idx,
                        exact_ratio=exact_ratio_for_sort,
                        entity_name=str(ent_key.get("name") or ""),
                        entity_id=str(ent_key.get("id") or ""),
                    )
                )
                if canonical_pct is not None and (series_column or comparison_label or r_idx < 10 or len(rows) <= 25):
                    rate_f = VerifiedFact(
                        fact_id=_next_fact_id(),
                        metric_or_measure=ctx.metrics[0].metric_id,
                        metric_version=TPCH_CATALOG_VERSION,
                        canonical_value=f"{canonical_pct:.4f}",
                        display_value=_fmt_rate_display(canonical_pct, 2),
                        numeric_type="ratio_percent",
                        scale=4,
                        display_scale=2,
                        unit="percent",
                        entity_key=ent_key,
                        period_label=_series_bucket_label(row.get(series_column), ctx.time_grain or ctx.period.grain)
                        if series_column and ctx.period else comparison_label,
                        numerator=str(int(num_dec)) if num_dec is not None else None,
                        denominator=str(int(den_dec)) if den_dec is not None else None,
                        task_id=art.task_id,
                        attempt_id=art.attempt_id,
                        artifact_key=art_key,
                        sql_hash=sql_hash,
                        context_hash=ctx.context_hash,
                        source_fingerprint=snap_fp,
                        verdict="contradicted" if exact_rate_mismatch else base_verdict,
                        proof_method="numerator_denominator_ratio" if num_dec is not None and den_dec is not None else "direct_artifact",
                    )
                    facts.append(rate_f)
                    rate_fact_by_row_idx[r_idx] = rate_f
                if num_col and num_dec is not None and r_idx < 5:
                    facts.append(
                        VerifiedFact(
                            fact_id=_next_fact_id(),
                            metric_or_measure=num_col,
                            metric_version=TPCH_CATALOG_VERSION,
                            canonical_value=str(int(num_dec)),
                            display_value=f"{int(num_dec):,}",
                            numeric_type="integer",
                            scale=0,
                            display_scale=0,
                            unit="count",
                            entity_key=ent_key,
                            task_id=art.task_id,
                            attempt_id=art.attempt_id,
                            artifact_key=art_key,
                            sql_hash=sql_hash,
                            context_hash=ctx.context_hash,
                            source_fingerprint=snap_fp,
                            verdict=base_verdict,
                        )
                    )
                if den_col and den_dec is not None and r_idx < 5:
                    facts.append(
                        VerifiedFact(
                            fact_id=_next_fact_id(),
                            metric_or_measure=den_col,
                            metric_version=TPCH_CATALOG_VERSION,
                            canonical_value=str(int(den_dec)),
                            display_value=f"{int(den_dec):,}",
                            numeric_type="integer",
                            scale=0,
                            display_scale=0,
                            unit="count",
                            entity_key=ent_key,
                            task_id=art.task_id,
                            attempt_id=art.attempt_id,
                            artifact_key=art_key,
                            sql_hash=sql_hash,
                            context_hash=ctx.context_hash,
                            source_fingerprint=snap_fp,
                            verdict=base_verdict,
                        )
                    )

            if sample_floor_violated:
                findings.append(
                    VerificationFinding(
                        code="SAMPLE_FLOOR_VIOLATED",
                        stage="post_execution",
                        severity="error",
                        proof_level="proven_contradiction",
                        message="Dữ liệu trả về có dòng không đạt ngưỡng mẫu tối thiểu (sample floor).",
                        task_id=art.task_id,
                        attempt_id=art.attempt_id,
                    )
                )
            if exact_rate_mismatch:
                findings.append(
                    VerificationFinding(
                        code="RATE_ARITHMETIC_MISMATCH",
                        stage="post_execution",
                        severity="error",
                        proof_level="proven_contradiction",
                        message="Giá trị tỷ lệ trong SQL không khớp phép chia tử số/mẫu số (hoặc tự biến mẫu số 0 thành 0%).",
                        task_id=art.task_id,
                        attempt_id=art.attempt_id,
                    )
                )

            # Check exact unrounded ranking order & detect ties
            if ctx.sort is not None and len(row_sort_keys) > 1:
                non_null_keys = [item for item in row_sort_keys if item.exact_ratio is not None]
                is_asc = ctx.sort.direction == "asc"
                sorted_keys = sorted(
                    non_null_keys,
                    key=lambda item: item.exact_ratio if item.exact_ratio is not None else Decimal(0),
                    reverse=not is_asc,
                )
                actual_seq = [item.exact_ratio for item in non_null_keys]
                expected_seq = [item.exact_ratio for item in sorted_keys]
                if actual_seq != expected_seq:
                    findings.append(
                        VerificationFinding(
                            code="RANKING_ORDER_MISMATCH",
                            stage="post_execution",
                            severity="error",
                            proof_level="proven_contradiction",
                            message="Thứ tự các dòng kết quả không khớp xếp hạng chính xác theo tỷ số chưa làm tròn.",
                            task_id=art.task_id,
                            attempt_id=art.attempt_id,
                        )
                    )
                else:
                    # Stamp exact ranks & ties on emitted rate facts
                    val_counts: dict[Decimal, int] = {}
                    for item in non_null_keys:
                        rk = item.exact_ratio
                        if rk is not None:
                            val_counts[rk] = val_counts.get(rk, 0) + 1
                    rate_facts = [
                        f for f in facts
                        if f.artifact_key == art_key and f.numeric_type == "ratio_percent"
                    ]
                    rank_val = 1
                    prev_exact: Decimal | None = None
                    for idx_r, item in enumerate(non_null_keys[: len(rate_facts)]):
                        rk = item.exact_ratio
                        if rk is None:
                            continue
                        if prev_exact is not None and rk != prev_exact:
                            rank_val = idx_r + 1
                        prev_exact = rk
                        is_tie = val_counts.get(rk, 0) > 1
                        rf = rate_fact_by_row_idx.get(item.row_index)
                        if rf is not None:
                            rf.rank = rank_val
                            rf.is_tied_rank = is_tie
            return True
        return False

    if _extract_rate_facts():
        return _finish()


    # Period-totals table artifact (2 rows with period_col + single metric) OR 1-row baseline/focal KPIs
    lin.complete_ranking_coverage = complete_ranking

    def _extract_period_facts() -> bool:
        if ctx is not None and ctx.baseline is not None and len(ctx.metrics) == 1:
            m_id = ctx.metrics[0].metric_id
            b_col, f_col, d_col, _p_col = _detect_period_columns(cols, ctx, sql=art.sql)
            named_period_dim = _match_column_case_insensitive(
                cols, ("quarter", "month_name", "year", "period")
            )
            metric_val_col = _match_column_case_insensitive(cols, (m_id, "net_revenue", "order_count", "revenue"))
            if metric_val_col is None:
                metric_val_col = next(
                    (column for column, metric_id in col_metric_bindings.items() if metric_id == m_id),
                    None,
                )
            period_dim_candidates = [
                column
                for column in cols
                if column != metric_val_col
                and _is_period_label_projection_candidate(art.sql, column, rows, ctx)
            ]
            period_dim_col = named_period_dim or (
                period_dim_candidates[0] if len(period_dim_candidates) == 1 else None
            )
            if len(period_dim_candidates) > 1 and named_period_dim is None:
                lin.rollup_blocked_reason = lin.rollup_blocked_reason or "ambiguous_period_mapping"
                return True

            # A period-labelled long result may only create comparison facts when its
            # SQL expression proves which date window each label represents.
            if period_dim_col and b_col is None and f_col is None:
                if metric_val_col is None:
                    lin.rollup_blocked_reason = lin.rollup_blocked_reason or "unmapped_period_metric"
                    return True
                label_roles = _period_label_role_map(art.sql, period_dim_col, ctx)
                row_roles = [
                    label_roles.get(str(row.get(period_dim_col) or "").strip().casefold())
                    for row in rows
                ]
                is_period_totals_shape = (
                    len(cols) == 2
                    and len(rows) == 2
                    and set(row_roles) == {"baseline", "focal"}
                )
                if not is_period_totals_shape:
                    label_roles = {}
                period_totals: dict[str, _PeriodTotal] = {}
                for r in rows:
                    p_txt = str(r.get(period_dim_col) or "").strip().casefold()
                    val_d, _ = _coerce_decimal_strict(r.get(metric_val_col), art.column_types.get(metric_val_col), allow_double=False)
                    if val_d is None:
                        continue
                    fid = _next_fact_id()
                    role_tag = None
                    p_label = str(r.get(period_dim_col) or "")
                    if label_roles.get(p_txt) == "baseline":
                        role_tag = "baseline_total"
                        direct_period_totals["baseline"] = _DirectPeriodTotal(val_d, fid, art_key)
                        period_totals[role_tag] = _PeriodTotal(val_d, fid)
                    elif label_roles.get(p_txt) == "focal":
                        role_tag = "focal_total"
                        direct_period_totals["focal"] = _DirectPeriodTotal(val_d, fid, art_key)
                        period_totals[role_tag] = _PeriodTotal(val_d, fid)
                    c_val, d_val, n_type, n_scale, d_scale, u_kind = _metric_fact_presentation(
                        val_d, m_id, semantic
                    )
                    facts.append(
                        VerifiedFact(
                            fact_id=fid,
                            metric_or_measure=role_tag or m_id,
                            metric_version=TPCH_CATALOG_VERSION,
                            canonical_value=c_val,
                            display_value=d_val,
                            numeric_type=n_type,
                            scale=n_scale,
                            display_scale=d_scale,
                            unit=u_kind,
                            period_label=p_label,
                            task_id=art.task_id,
                            attempt_id=art.attempt_id,
                            artifact_key=art_key,
                            sql_hash=sql_hash,
                            context_hash=ctx.context_hash,
                            source_fingerprint=snap_fp,
                            verdict=base_verdict if role_tag is not None else "unverifiable",
                        )
                    )
                if "baseline_total" in period_totals and "focal_total" in period_totals:
                    baseline_period_total = period_totals["baseline_total"]
                    focal_period_total = period_totals["focal_total"]
                    b_v = baseline_period_total.value
                    b_fid = baseline_period_total.fact_id
                    f_v = focal_period_total.value
                    f_fid = focal_period_total.fact_id
                    projection_exact = _period_projection_is_exact(art.sql, metric_val_col)
                    tot_d = f_v - b_v if projection_exact else None
                    if tot_d is not None:
                        c_td, d_td, n_td, s_td, ds_td, u_td = _metric_fact_presentation(
                            tot_d, m_id, semantic
                        )
                    else:
                        c_td, d_td, n_td, s_td, ds_td, u_td = (
                            None,
                            "chưa xác minh",
                            "decimal",
                            None,
                            None,
                            next(
                                (fact.unit for fact in facts if fact.fact_id == b_fid),
                                "currency",
                            ),
                        )
                    delta_verdict: Literal["verified", "unverifiable", "contradicted"] = (
                        base_verdict
                        if projection_exact
                        else ("contradicted" if base_verdict == "contradicted" else "unverifiable")
                    )
                    facts.append(
                        VerifiedFact(
                            fact_id=_next_fact_id(),
                            metric_or_measure="total_delta",
                            metric_version=TPCH_CATALOG_VERSION,
                            canonical_value=c_td,
                            display_value=d_td,
                            numeric_type=n_td,
                            scale=s_td,
                            display_scale=ds_td,
                            unit=u_td,
                            task_id=art.task_id,
                            attempt_id=art.attempt_id,
                            artifact_key=art_key,
                            sql_hash=sql_hash,
                            context_hash=ctx.context_hash,
                            source_fingerprint=snap_fp,
                            verdict=delta_verdict,
                            proof_method="direct_artifact",
                            derivation_inputs=[b_fid, f_fid],
                        )
                    )
                    if b_v == Decimal(0) and projection_exact:
                        facts.append(
                            VerifiedFact(
                                fact_id=_next_fact_id(),
                                metric_or_measure="pct_change",
                                metric_version=TPCH_CATALOG_VERSION,
                                canonical_value=None,
                                display_value="không xác định (kỳ gốc = 0)",
                                numeric_type="undefined",
                                unit="percent",
                                is_undefined=True,
                                undefined_reason="zero_baseline",
                                task_id=art.task_id,
                                attempt_id=art.attempt_id,
                                artifact_key=art_key,
                                sql_hash=sql_hash,
                                context_hash=ctx.context_hash,
                                source_fingerprint=snap_fp,
                                verdict=base_verdict,
                                derivation_inputs=[b_fid, f_fid],
                            )
                        )
                    elif b_v == Decimal(0):
                        facts.append(
                            VerifiedFact(
                                fact_id=_next_fact_id(),
                                metric_or_measure="pct_change",
                                metric_version=TPCH_CATALOG_VERSION,
                                canonical_value=None,
                                display_value="chưa xác minh",
                                numeric_type="ratio_percent",
                                unit="percent",
                                task_id=art.task_id,
                                attempt_id=art.attempt_id,
                                artifact_key=art_key,
                                sql_hash=sql_hash,
                                context_hash=ctx.context_hash,
                                source_fingerprint=snap_fp,
                                verdict="unverifiable",
                                derivation_inputs=[b_fid, f_fid],
                            )
                        )
                    else:
                        baseline_error = _period_projection_rounding_error(art.sql, metric_val_col)
                        focal_error = _period_projection_rounding_error(art.sql, metric_val_col)
                        delta_error = (
                            baseline_error + focal_error
                            if baseline_error is not None and focal_error is not None
                            else None
                        )
                        pct = (
                            _ratio_percent_at_report_precision(
                                f_v - b_v,
                                b_v,
                                numerator_round_scale=_period_projection_round_scale(art.sql, metric_val_col),
                                denominator_round_scale=_period_projection_round_scale(art.sql, metric_val_col),
                                has_numerator_rounding=bool(delta_error),
                                has_denominator_rounding=bool(baseline_error),
                                output_scale=4,
                                numerator_rounding_error=delta_error,
                                denominator_rounding_error=baseline_error,
                            )
                            if delta_error is not None and baseline_error is not None
                            else None
                        )
                        facts.append(
                            VerifiedFact(
                                fact_id=_next_fact_id(),
                                metric_or_measure="pct_change",
                                metric_version=TPCH_CATALOG_VERSION,
                                canonical_value=f"{pct:.4f}" if pct is not None else None,
                                display_value=_fmt_rate_display(pct, 2) if pct is not None else "chưa xác minh",
                                numeric_type="ratio_percent",
                                scale=4,
                                display_scale=2,
                                unit="percent",
                                task_id=art.task_id,
                                attempt_id=art.attempt_id,
                                artifact_key=art_key,
                                sql_hash=sql_hash,
                                context_hash=ctx.context_hash,
                                source_fingerprint=snap_fp,
                                verdict=base_verdict if pct is not None else "unverifiable",
                                derivation_inputs=[b_fid, f_fid],
                            )
                        )
                return True

            # Case B: Wide single-row or multi-row comparison (baseline_col + focal_col [+ delta_col])
            if b_col and f_col:
                non_measure_cols = [c for c in cols if c not in {b_col, f_col, d_col, _p_col}]
                delta_projection_relation = _period_delta_projection_relation(art.sql, b_col, f_col, d_col)
                exact_delta_projection = (
                    delta_projection_relation == "forward"
                    and _period_projection_precision_supported(art.sql, d_col)
                )
                reversed_delta_projection = delta_projection_relation == "reverse"
                rounded_baseline = (
                    _period_projection_is_rounded(art.sql, b_col)
                    or not _period_projection_precision_supported(art.sql, b_col)
                )
                rounded_focal = (
                    _period_projection_is_rounded(art.sql, f_col)
                    or not _period_projection_precision_supported(art.sql, f_col)
                )
                if len(rows) == 1 and not non_measure_cols:
                    if not has_sql_group_by and rows[0].get(b_col) is None and rows[0].get(f_col) is None:
                        result.no_data_valid = True
                        return True
                    b_v, _ = _coerce_decimal_strict(rows[0].get(b_col), art.column_types.get(b_col), allow_double=False)
                    f_v, _ = _coerce_decimal_strict(rows[0].get(f_col), art.column_types.get(f_col), allow_double=False)
                    if b_v is not None and f_v is not None:
                        if reversed_delta_projection:
                            findings.append(
                                VerificationFinding(
                                    code="ROW_DELTA_MISMATCH",
                                    stage="reconciliation",
                                    severity="error",
                                    proof_level="proven_contradiction",
                                    message="Cột delta trừ kỳ gốc khỏi kỳ hiện tại theo sai chiều.",
                                    task_id=art.task_id,
                                    attempt_id=art.attempt_id,
                                )
                            )
                        b_fid = _next_fact_id()
                        f_fid = _next_fact_id()
                        direct_period_totals["baseline"] = _DirectPeriodTotal(b_v, b_fid, art_key)
                        direct_period_totals["focal"] = _DirectPeriodTotal(f_v, f_fid, art_key)
                        c_b, d_b, n_b, s_b, ds_b, u_b = _metric_fact_presentation(b_v, m_id, semantic)
                        c_f, d_f, n_f, s_f, ds_f, u_f = _metric_fact_presentation(f_v, m_id, semantic)
                        projected_delta: Decimal | None = None
                        if exact_delta_projection and d_col and (rounded_baseline or rounded_focal):
                            projected_delta, _ = _coerce_decimal_strict(
                                rows[0].get(d_col), art.column_types.get(d_col), allow_double=False
                            )
                        if projected_delta is not None:
                            tot_d = projected_delta
                            delta_verdict: Literal["verified", "unverifiable", "contradicted"] = base_verdict
                            delta_derivation_inputs: list[str] = []
                        elif (
                            _period_projection_is_exact(art.sql, b_col)
                            and _period_projection_is_exact(art.sql, f_col)
                            and not reversed_delta_projection
                        ):
                            tot_d = f_v - b_v
                            delta_verdict = base_verdict
                            delta_derivation_inputs = [b_fid, f_fid]
                        else:
                            tot_d = None
                            delta_verdict = "contradicted" if reversed_delta_projection else "unverifiable"
                            delta_derivation_inputs = [b_fid, f_fid]
                        if tot_d is not None:
                            c_td, d_td, n_td, s_td, ds_td, u_td = _metric_fact_presentation(
                                tot_d, m_id, semantic
                            )
                        else:
                            c_td, d_td, n_td, s_td, ds_td, u_td = (
                                None,
                                "chưa xác minh",
                                "decimal",
                                None,
                                None,
                                u_b,
                            )
                        facts.extend(
                            [
                                VerifiedFact(
                                    fact_id=b_fid,
                                    metric_or_measure="baseline_total",
                                    metric_version=TPCH_CATALOG_VERSION,
                                    canonical_value=c_b,
                                    display_value=d_b,
                                    numeric_type=n_b,
                                    scale=s_b,
                                    display_scale=ds_b,
                                    unit=u_b,
                                    period_label=_format_period_range_label(ctx.baseline),
                                    task_id=art.task_id,
                                    attempt_id=art.attempt_id,
                                    artifact_key=art_key,
                                    sql_hash=sql_hash,
                                    context_hash=ctx.context_hash,
                                    source_fingerprint=snap_fp,
                                    verdict=base_verdict,
                                ),
                                VerifiedFact(
                                    fact_id=f_fid,
                                    metric_or_measure="focal_total",
                                    metric_version=TPCH_CATALOG_VERSION,
                                    canonical_value=c_f,
                                    display_value=d_f,
                                    numeric_type=n_f,
                                    scale=s_f,
                                    display_scale=ds_f,
                                    unit=u_f,
                                    period_label=_format_period_range_label(ctx.period),
                                    task_id=art.task_id,
                                    attempt_id=art.attempt_id,
                                    artifact_key=art_key,
                                    sql_hash=sql_hash,
                                    context_hash=ctx.context_hash,
                                    source_fingerprint=snap_fp,
                                    verdict=base_verdict,
                                ),
                            ]
                        )
                        delta_fact_id = _next_fact_id()
                        facts.append(
                            VerifiedFact(
                                fact_id=delta_fact_id,
                                metric_or_measure="total_delta",
                                metric_version=TPCH_CATALOG_VERSION,
                                canonical_value=c_td,
                                display_value=d_td,
                                numeric_type=n_td,
                                scale=s_td,
                                display_scale=ds_td,
                                unit=u_td,
                                task_id=art.task_id,
                                attempt_id=art.attempt_id,
                                artifact_key=art_key,
                                sql_hash=sql_hash,
                                context_hash=ctx.context_hash,
                                source_fingerprint=snap_fp,
                                verdict=delta_verdict,
                                derivation_inputs=delta_derivation_inputs,
                            )
                        )
                        if b_v == Decimal(0) and not rounded_baseline:
                            facts.append(
                                VerifiedFact(
                                    fact_id=_next_fact_id(),
                                    metric_or_measure="pct_change",
                                    metric_version=TPCH_CATALOG_VERSION,
                                    canonical_value=None,
                                    display_value="không xác định (kỳ gốc = 0)",
                                    numeric_type="undefined",
                                    unit="percent",
                                    is_undefined=True,
                                    undefined_reason="zero_baseline",
                                    task_id=art.task_id,
                                    attempt_id=art.attempt_id,
                                    artifact_key=art_key,
                                    sql_hash=sql_hash,
                                    context_hash=ctx.context_hash,
                                    source_fingerprint=snap_fp,
                                    verdict=base_verdict,
                                    derivation_inputs=[b_fid, f_fid],
                                )
                            )
                        elif b_v == Decimal(0):
                            facts.append(
                                VerifiedFact(
                                    fact_id=_next_fact_id(),
                                    metric_or_measure="pct_change",
                                    metric_version=TPCH_CATALOG_VERSION,
                                    canonical_value=None,
                                    display_value="chưa xác minh",
                                    numeric_type="ratio_percent",
                                    unit="percent",
                                    task_id=art.task_id,
                                    attempt_id=art.attempt_id,
                                    artifact_key=art_key,
                                    sql_hash=sql_hash,
                                    context_hash=ctx.context_hash,
                                    source_fingerprint=snap_fp,
                                    verdict="unverifiable",
                                    derivation_inputs=[delta_fact_id, b_fid],
                                )
                            )
                        else:
                            pct = (
                                _ratio_percent_at_report_precision(
                                    tot_d,
                                    b_v,
                                    numerator_round_scale=(
                                        _period_projection_round_scale(art.sql, d_col)
                                        if projected_delta is not None
                                        else None
                                    ),
                                    denominator_round_scale=_period_projection_round_scale(art.sql, b_col),
                                    has_numerator_rounding=(
                                        projected_delta is not None
                                        and _period_projection_is_rounded(art.sql, d_col)
                                    ),
                                    has_denominator_rounding=rounded_baseline,
                                    output_scale=4,
                                )
                                if tot_d is not None
                                else None
                            )
                            pct_verdict: Literal["verified", "unverifiable", "contradicted"] = (
                                base_verdict
                                if pct is not None
                                else ("contradicted" if delta_verdict == "contradicted" else "unverifiable")
                            )
                            facts.append(
                                VerifiedFact(
                                    fact_id=_next_fact_id(),
                                    metric_or_measure="pct_change",
                                    metric_version=TPCH_CATALOG_VERSION,
                                    canonical_value=f"{pct:.4f}" if pct is not None else None,
                                    display_value=_fmt_rate_display(pct, 2) if pct is not None else "chưa xác minh",
                                    numeric_type="ratio_percent",
                                    scale=4,
                                    display_scale=2,
                                    unit="percent",
                                    task_id=art.task_id,
                                    attempt_id=art.attempt_id,
                                    artifact_key=art_key,
                                    sql_hash=sql_hash,
                                    context_hash=ctx.context_hash,
                                    source_fingerprint=snap_fp,
                                    verdict=pct_verdict,
                                    derivation_inputs=[delta_fact_id, b_fid],
                                )
                            )
                        return True

                # Multi-row breakdown with baseline_col & focal_col
                dim_col = non_measure_cols[0] if non_measure_cols else None
                sum_b = Decimal(0)
                sum_f = Decimal(0)
                sum_d = Decimal(0)
                sum_b_has_value = False
                sum_f_has_value = False
                row_delta_mismatch = reversed_delta_projection
                row_delta_unverifiable = (rounded_baseline or rounded_focal) and not exact_delta_projection
                seen_partition_keys: set[tuple[tuple[str, str], ...]] = set()
                duplicate_partition_keys = False
                for r in rows:
                    if non_measure_cols:
                        pk = tuple(
                            (dc, "__NULL__" if r.get(dc) is None else str(r.get(dc)))
                            for dc in non_measure_cols
                        )
                        if pk in seen_partition_keys:
                            duplicate_partition_keys = True
                        seen_partition_keys.add(pk)
                    bv, _ = _coerce_decimal_strict(r.get(b_col), art.column_types.get(b_col), allow_double=False)
                    fv, _ = _coerce_decimal_strict(r.get(f_col), art.column_types.get(f_col), allow_double=False)
                    if bv is not None:
                        sum_b += bv
                        sum_b_has_value = True
                    if fv is not None:
                        sum_f += fv
                        sum_f_has_value = True
                    if bv is None or fv is None:
                        row_delta_unverifiable = True
                        continue
                    computed_d = fv - bv
                    if d_col and r.get(d_col) is not None:
                        dv, _ = _coerce_decimal_strict(r.get(d_col), art.column_types.get(d_col), allow_double=False)
                        if exact_delta_projection and dv is not None and (rounded_baseline or rounded_focal):
                            sum_d += dv
                        elif not rounded_baseline and not rounded_focal:
                            if (
                                delta_projection_relation == "other"
                                and dv is not None
                                and _period_projection_is_exact(art.sql, d_col)
                                and dv != computed_d
                            ):
                                row_delta_mismatch = True
                            sum_d += computed_d
                        else:
                            row_delta_unverifiable = True
                            sum_d += computed_d
                    else:
                        if rounded_baseline or rounded_focal:
                            row_delta_unverifiable = True
                        sum_d += computed_d

                period_totals_unverifiable = not sum_b_has_value or not sum_f_has_value

                if row_delta_mismatch:
                    findings.append(
                        VerificationFinding(
                            code="ROW_DELTA_MISMATCH",
                            stage="reconciliation",
                            severity="error",
                            proof_level="proven_contradiction",
                            message="Cột delta của một hoặc nhiều nhóm không bằng (focal - baseline).",
                            task_id=art.task_id,
                            attempt_id=art.attempt_id,
                        )
                    )

                can_rollup, block_reason = _check_rollup_sql_conditions(
                    art.sql or "",
                    lin,
                    ctx,
                    default_row_limit=default_row_limit,
                    pre_proof=pre_proof,
                    non_measure_cols=non_measure_cols,
                )
                has_overlapping_partition = (
                    duplicate_partition_keys
                    or block_reason in {"overlapping_grouping_sets", "unprojected_group_by_columns", "has_union_partitions"}
                )
                if has_overlapping_partition:
                    can_rollup = False
                    block_reason = "overlapping_partition_groups"
                    findings.append(
                        VerificationFinding(
                            code="OVERLAPPING_PARTITION_GROUPS",
                            stage="reconciliation",
                            severity="error",
                            proof_level="proven_contradiction",
                            message="Phát hiện ROLLUP/CUBE/GROUPING SETS hoặc khóa phân nhóm trùng lặp khiến phân rã chồng lắp, cấm cộng dồn tổng.",
                            task_id=art.task_id,
                            attempt_id=art.attempt_id,
                        )
                    )
                lin.can_derive_total = can_rollup
                lin.rollup_blocked_reason = block_reason or lin.rollup_blocked_reason
                breakdown_sums.append(
                    _BreakdownSummary(
                        artifact_key=art_key,
                        baseline_sum=sum_b,
                        focal_sum=sum_f,
                        delta_sum=sum_d,
                        can_rollup=can_rollup,
                        block_reason=block_reason,
                        row_delta_unverifiable=row_delta_unverifiable,
                        row_delta_mismatch=row_delta_mismatch,
                        period_totals_unverifiable=period_totals_unverifiable,
                    )
                )
                if (
                    can_rollup
                    and not row_delta_unverifiable
                    and not row_delta_mismatch
                    and not has_overlapping_partition
                ):
                    rollup_candidates.append(
                        _RollupCandidate(
                            artifact=art,
                            lineage=lin,
                            baseline_sum=sum_b,
                            focal_sum=sum_f,
                            delta_sum=sum_d,
                            baseline_column=b_col,
                            focal_column=f_col,
                            dimension_column=dim_col or "group",
                            base_verdict=base_verdict,
                        )
                    )
                elif dim_col:
                    def _row_delta_value(
                        row: dict[str, Any],
                    ) -> _RowDelta:
                        row_b, _ = _coerce_decimal_strict(
                            row.get(b_col), art.column_types.get(b_col), allow_double=False
                        )
                        row_f, _ = _coerce_decimal_strict(
                            row.get(f_col), art.column_types.get(f_col), allow_double=False
                        )
                        if row_b is None or row_f is None:
                            return _RowDelta(None, None, False)
                        if (
                            _period_projection_is_exact(art.sql, b_col)
                            and _period_projection_is_exact(art.sql, f_col)
                        ):
                            return _RowDelta(row_f - row_b, None, False)
                        if exact_delta_projection and d_col:
                            row_delta, _ = _coerce_decimal_strict(
                                row.get(d_col), art.column_types.get(d_col), allow_double=False
                            )
                            if row_delta is not None:
                                rounded_delta = _period_projection_is_rounded(art.sql, d_col)
                                return _RowDelta(
                                    value=row_delta,
                                    scale=(
                                        _period_projection_round_scale(art.sql, d_col)
                                        if rounded_delta
                                        else None
                                    ),
                                    rounded=rounded_delta,
                                )
                        return _RowDelta(row_f - row_b, None, False)

                    rows_with_delta = [
                        _RowDeltaCandidate(row=row, delta=_row_delta_value(row))
                        for row in rows
                    ]
                    rows_with_delta = [item for item in rows_with_delta if item.delta.value is not None]
                    sorted_contrib = sorted(
                        rows_with_delta,
                        key=lambda item: abs(item.delta.value or Decimal(0)),
                        reverse=True,
                    )
                    rank_is_stable = _rank_order_is_stable(
                        [
                            _RankValue(
                                value=item.delta.value,
                                scale=item.delta.scale,
                                rounded=item.delta.rounded,
                            )
                            for item in sorted_contrib
                            if item.delta.value is not None
                        ],
                        use_magnitude=True,
                        descending=True,
                    )
                    for c_rank, candidate in enumerate(sorted_contrib[:5], start=1):
                        rr = candidate.row
                        cd = candidate.delta.value
                        assert cd is not None
                        c_cd, d_cd, n_cd, s_cd, ds_cd, u_cd = _metric_fact_presentation(cd, m_id, semantic)
                        facts.append(
                            VerifiedFact(
                                fact_id=_next_fact_id(),
                                metric_or_measure="group_delta",
                                metric_version=TPCH_CATALOG_VERSION,
                                canonical_value=c_cd,
                                display_value=d_cd,
                                numeric_type=n_cd,
                                scale=s_cd,
                                display_scale=ds_cd,
                                unit=u_cd,
                                entity_key={"dimension": dim_col, "value": rr.get(dim_col)},
                                rank=(
                                    c_rank
                                    if not row_delta_unverifiable and not row_delta_mismatch and rank_is_stable
                                    else None
                                ),
                                task_id=art.task_id,
                                attempt_id=art.attempt_id,
                                artifact_key=art_key,
                                sql_hash=sql_hash,
                                context_hash=ctx.context_hash,
                                source_fingerprint=snap_fp,
                                verdict=(
                                    "contradicted"
                                    if (row_delta_mismatch or has_overlapping_partition)
                                    else ("unverifiable" if row_delta_unverifiable else base_verdict)
                                ),
                            )
                        )
                return True
        return False

    if _extract_period_facts():
        return _finish()

    def _extract_standard_facts() -> None:

        # Standard single-period scalar or grouped table facts
        scalar_comparison_label = comparison_label if len(rows) == 1 else None
        lin.complete_ranking_coverage = complete_ranking and not is_pre_unverifiable

        measure_cols: list[str] = []
        col_to_metric: dict[str, str] = {}
        if ctx is not None:
            for c in cols:
                if c in col_metric_bindings:
                    measure_cols.append(c)
                    col_to_metric[c] = col_metric_bindings[c]
            for m in ctx.metrics:
                if m.metric_id in col_to_metric.values():
                    continue
                matched = next(
                    (
                        c
                        for c in cols
                        if c not in col_to_metric
                        and (c.lower() == m.metric_id or _is_metric_alias(c.lower(), m.metric_id))
                    ),
                    None,
                )
                if matched:
                    measure_cols.append(matched)
                    col_to_metric[matched] = m.metric_id
        if not measure_cols:
            for c in cols:
                sample_v = rows[0].get(c)
                c_meta = art.column_types.get(c) if art.column_types else None
                c_decl = str((c_meta or {}).get("type") or "").lower()
                is_declared_num = c_decl in {"decimal", "integer", "double", "bigint", "int", "hugeint"}
                if (
                    parse_typed_number(sample_v, c_meta) is not None or is_declared_num
                ) and c.lower() not in {"supplier_id", "customer_id", "part_id", "year"}:
                    measure_cols.append(c)

        dim_cols = sorted([c for c in cols if c not in measure_cols])
        if (
            not has_sql_group_by
            and not dim_cols
            and len(rows) == 1
            and (measure_cols or cols)
            and all(rows[0].get(c) is None for c in (measure_cols or cols))
        ):
            if not is_pre_unverifiable and not is_legacy_untyped:
                result.no_data_valid = True
            return
        scalar_ambiguous = bool(ctx is not None and not ctx.dimensions and ctx.baseline is None and len(rows) > 1 and series_column is None)
        duplicate_group_detected = False
        if dim_cols and len(rows) > 1:
            seen_ent_keys: set[tuple[tuple[str, str], ...]] = set()
            for r in rows:
                ek_tup = tuple((dc, "__NULL__" if r.get(dc) is None else str(r.get(dc))) for dc in dim_cols)
                if ek_tup in seen_ent_keys:
                    duplicate_group_detected = True
                    break
                seen_ent_keys.add(ek_tup)

        if scalar_ambiguous or duplicate_group_detected:
            findings.append(
                VerificationFinding(
                    code="SELECTOR_AMBIGUOUS_DUPLICATE",
                    stage="post_execution",
                    severity="error",
                    proof_level="proven_contradiction",
                    message=(
                        f"Phát hiện {len(rows)} dòng cho truy vấn đơn trị hoặc khóa phân nhóm bị trùng lặp (cấm tự lấy dòng đầu)."
                    ),
                    task_id=art.task_id,
                    attempt_id=art.attempt_id,
                )
            )

        # Standard grouped ranking order + tie verification when ctx.sort is present
        ranking_ok = True
        exact_sort_keys: list[Decimal] = []
        if ctx is not None and ctx.sort is not None and len(rows) > 1 and measure_cols:
            sort_col = next(
                (
                    c
                    for c in measure_cols
                    if col_to_metric.get(c) == ctx.sort.by
                    or _is_metric_alias(c.lower(), ctx.sort.by.lower())
                    or c.lower() == ctx.sort.by.lower()
                ),
                measure_cols[0],
            )
            sort_meta = art.column_types.get(sort_col) if art.column_types else None
            sort_vals: list[Decimal] = []
            for r in rows:
                sv, _ = _coerce_decimal_strict(r.get(sort_col), sort_meta, allow_double=True)
                if sv is not None:
                    sort_vals.append(sv)
            if len(sort_vals) == len(rows):
                expected_vals = sorted(sort_vals, reverse=(ctx.sort.direction == "desc"))
                if sort_vals != expected_vals:
                    ranking_ok = False
                    findings.append(
                        VerificationFinding(
                            code="RANKING_ORDER_MISMATCH",
                            stage="post_execution",
                            severity="error",
                            proof_level="proven_contradiction",
                            message="Thứ tự các dòng không khớp xếp hạng chính xác theo chỉ số sắp xếp.",
                            task_id=art.task_id,
                            attempt_id=art.attempt_id,
                        )
                    )
                exact_sort_keys = sort_vals

        fact_verdict_row = (
            "contradicted"
            if (scalar_ambiguous or duplicate_group_detected or not ranking_ok)
            else base_verdict
        )
        sort_val_counts: dict[Decimal, int] = {}
        for sv in exact_sort_keys:
            sort_val_counts[sv] = sort_val_counts.get(sv, 0) + 1

        if ctx is not None and ctx.sort is not None:
            ordered_indices_and_rows = list(enumerate(rows[:10] if len(rows) > 10 else rows))
        else:
            sorted_rows = sorted(
                rows,
                key=lambda rr: tuple((dc, str(rr.get(dc))) for dc in dim_cols),
            )
            ordered_indices_and_rows = list(enumerate(sorted_rows[:10] if len(sorted_rows) > 10 else sorted_rows))

        grouped_rank_val = 1
        prev_grouped_sort_key: Decimal | None = None
        if series_column is not None:
            ordered_indices_and_rows = list(enumerate(rows))

        for r_idx, row in ordered_indices_and_rows:
            ent_key = {dc: row.get(dc) for dc in dim_cols
                       if dc != series_column and row.get(dc) is not None}
            cur_sort_key = exact_sort_keys[r_idx] if (exact_sort_keys and r_idx < len(exact_sort_keys)) else None
            if cur_sort_key is not None and prev_grouped_sort_key is not None and cur_sort_key != prev_grouped_sort_key:
                grouped_rank_val = r_idx + 1
            if cur_sort_key is not None:
                prev_grouped_sort_key = cur_sort_key
            row_tied = (
                cur_sort_key is not None
                and sort_val_counts.get(cur_sort_key, 0) > 1
            )
            for mc in measure_cols:
                meta = art.column_types.get(mc) if art.column_types else None
                dec_v, _ = _coerce_decimal_strict(row.get(mc), meta, allow_double=True)
                if dec_v is None:
                    continue
                bound_mid = col_to_metric.get(mc) or (
                    ctx.metrics[0].metric_id if (ctx and len(ctx.metrics) == 1) else mc
                )
                c_val, d_val, n_type, scl, d_scl, unit = _metric_fact_presentation(dec_v, bound_mid, semantic)
                if is_legacy_untyped and n_type == "decimal":
                    n_type = "float_approx"
                facts.append(
                    VerifiedFact(
                        fact_id=_next_fact_id(),
                        metric_or_measure=bound_mid,
                        metric_version=TPCH_CATALOG_VERSION,
                        canonical_value=c_val,
                        display_value=d_val,
                        numeric_type=n_type,
                        scale=scl,
                        display_scale=d_scl,
                        unit=unit,
                        entity_key=ent_key,
                        period_label=_series_bucket_label(row.get(series_column), ctx.time_grain or ctx.period.grain)
                        if series_column and ctx and ctx.period else scalar_comparison_label,
                        rank=(grouped_rank_val if cur_sort_key is not None else (r_idx + 1)) if (ctx and ctx.sort is not None and complete_ranking and len(rows) > 1) else None,
                        is_tied_rank=row_tied,
                        task_id=art.task_id,
                        attempt_id=art.attempt_id,
                        artifact_key=art_key,
                        sql_hash=sql_hash,
                        context_hash=ctx.context_hash if ctx else None,
                        source_fingerprint=snap_fp,
                        verdict=fact_verdict_row,
                    )
                )
        return

    _extract_standard_facts()
    return _finish()
