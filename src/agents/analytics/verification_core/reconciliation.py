"""Rollup, cross-artifact reconciliation, premise checks and final assembly."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation, localcontext
from typing import Any, Literal

from src.agents.analytics.query_budget import sha256_sql
from src.models.analysis import (
    AnalysisContext,
    AnalysisVerification,
    ArtifactCoverageLineage,
    PremiseCheckResult,
    ProofLevel,
    VerificationFinding,
    VerifiedFact,
)
from src.models.artifacts import AnalysisPlan, QueryArtifact, TableArtifact
from src.utils.numeric_values import format_canonical_decimal
from src.utils.schema_context import TPCH_CATALOG_VERSION

from .artifact_processing import (
    _BreakdownSummary,
    _check_rollup_sql_conditions,
    _ContributionRow,
    _DirectPeriodTotal,
    _match_column_case_insensitive,
    _metric_fact_presentation,
    _rank_order_is_stable,
    _RankValue,
    _ratio_percent_at_report_precision,
    _ReconciliationSource,
    _RollupCandidate,
    _RowContribution,
)
from .common import (
    _FOUR_DEC,
    _coerce_decimal_strict,
    _fmt_money_display,
    _fmt_rate_display,
    _scale_of_decimal,
)
from .period_mapping import (
    _MONTH_NAMES,
    _detect_period_columns,
    _format_period_range_label,
    _period_delta_projection_relation,
    _period_projection_is_exact,
    _period_projection_precision_supported,
    _period_projection_round_scale,
    _period_projection_rounding_error,
)


def reconcile_order_value_effects(
    ctx: AnalysisContext | None,
    facts: list[VerifiedFact],
    semantic: Mapping[str, Any],
    next_fact_id: Any,
) -> bool | None:
    """Derive symmetric effects only from matching, verified period inputs."""
    if (
        not ctx or not ctx.period or not ctx.baseline or ctx.dimensions
        or not any(r.notes == "order_value_decomposition" for r in ctx.requirements)
    ):
        return None
    labels = [_format_period_range_label(p) for p in (ctx.baseline, ctx.period)]
    if not all(labels) or labels[0] == labels[1]:
        return None
    metrics = ("net_revenue", "order_count", "average_order_value")
    inputs: list[list[VerifiedFact]] = []
    sources: set[str] = set()
    for label in labels:
        period_facts = []
        for metric in metrics:
            matching = [
                f for f in facts if f.metric_or_measure == metric and f.period_label == label
                and f.verdict == "verified" and f.proof_method == "direct_artifact"
                and not f.entity_key and f.context_hash == ctx.context_hash and f.source_fingerprint
            ]
            if len(matching) != 1:
                return None
            period_facts.append(matching[0])
            sources.add(matching[0].source_fingerprint or "")
        if len({f.artifact_key for f in period_facts}) != 1:
            return None
        inputs.append(period_facts)
    if len(sources) != 1:
        return None
    try:
        with localcontext() as precision:
            precision.prec = 40
            values = [[Decimal(f.canonical_value or "") for f in group] for group in inputs]
            if any(not v.is_finite() for group in values for v in group):
                return None
            for revenue, count, average in values:
                if count <= 0 or count != count.to_integral_value():
                    return None
                tolerance = max(Decimal("0.00000001"), abs(revenue) * Decimal("1e-12"))
                if abs(revenue - count * average) > tolerance:
                    return None
            r0, n0, _ = values[0]
            r1, n1, _ = values[1]
            a0, a1 = r0 / n0, r1 / n1
            effects = ((n1 - n0) * (a0 + a1) / 2, (a1 - a0) * (n0 + n1) / 2)
            if abs(sum(effects) - (r1 - r0)) > max(Decimal("1e-20"), abs(r1 - r0) * Decimal("1e-30")):
                return None
    except (InvalidOperation, ArithmeticError):
        return None

    source = inputs[1][0]
    all_ids = [f.fact_id for group in inputs for f in group]
    provenance = {
        "task_id": source.task_id, "attempt_id": source.attempt_id,
        "artifact_key": source.artifact_key, "sql_hash": source.sql_hash,
        "context_hash": ctx.context_hash, "source_fingerprint": source.source_fingerprint,
    }
    for component, value in zip(("order_count", "average_order_value"), effects, strict=True):
        canonical, display, number_type, scale, display_scale, unit = _metric_fact_presentation(
            value, "net_revenue", semantic,
        )
        facts.append(VerifiedFact(
            fact_id=next_fact_id(), metric_or_measure="group_contribution",
            metric_version=TPCH_CATALOG_VERSION, canonical_value=canonical, display_value=display,
            numeric_type=number_type, scale=scale, display_scale=display_scale, unit=unit,
            entity_key={"component": component}, proof_method="verified_order_value_decomposition",
            derivation_inputs=all_ids, **provenance,
        ))
    for role, value, label in (
        ("baseline_total", r0, labels[0]), ("focal_total", r1, labels[1]),
        ("total_delta", r1 - r0, None),
    ):
        canonical, display, number_type, scale, display_scale, unit = _metric_fact_presentation(
            value, "net_revenue", semantic,
        )
        facts.append(VerifiedFact(
            fact_id=next_fact_id(), metric_or_measure=role, metric_version=TPCH_CATALOG_VERSION,
            canonical_value=canonical, display_value=display, numeric_type=number_type,
            scale=scale, display_scale=display_scale, unit=unit, period_label=label,
            proof_method="verified_period_comparison", derivation_inputs=all_ids, **provenance,
        ))
    pct = (r1 - r0) * 100 / r0 if r0 else None
    facts.append(VerifiedFact(
        fact_id=next_fact_id(), metric_or_measure="pct_change", metric_version=TPCH_CATALOG_VERSION,
        canonical_value=format_canonical_decimal(pct) if pct is not None else None,
        display_value=_fmt_rate_display(pct) if pct is not None else "không xác định (kỳ gốc = 0)",
        numeric_type="ratio_percent" if pct is not None else "undefined", unit="percent",
        is_undefined=pct is None, undefined_reason="zero_baseline" if pct is None else None,
        proof_method="verified_period_comparison", derivation_inputs=all_ids, **provenance,
    ))
    return True


def reconcile_late_line_contributions(
    ctx: AnalysisContext | None,
    facts: list[VerifiedFact],
    lineage: Sequence[ArtifactCoverageLineage],
    next_fact_id: Any,
) -> bool | None:
    """Compare complete shipping-mode partitions using line counts and weighted rates."""
    if (
        not ctx or not ctx.period or not ctx.baseline
        or ctx.dimensions != ["lineitem.l_shipmode"] or ctx.sample_floor is not None
        or not any(r.notes == "late_line_contribution" for r in ctx.requirements)
    ):
        return None
    labels = [_format_period_range_label(p) for p in (ctx.baseline, ctx.period)]
    if not all(labels) or labels[0] == labels[1]:
        return None
    valid_lineage = {
        item.artifact_key: item for item in lineage
        if item.lineage_valid and not item.is_sql_limited and not item.is_truncated_at_cap
    }
    partitions: list[dict[str, tuple[int, int, VerifiedFact]]] = []
    sources: set[str] = set()
    for label in labels:
        rows = [
            f for f in facts if f.metric_or_measure == "late_delivery_rate"
            and f.period_label == label and f.verdict == "verified"
            and f.proof_method == "numerator_denominator_ratio"
            and f.context_hash == ctx.context_hash and f.source_fingerprint
        ]
        if not rows or len({f.artifact_key for f in rows}) != 1:
            return None
        record = valid_lineage.get(rows[0].artifact_key)
        if record is None or record.returned_row_count != len(rows):
            return None
        partition: dict[str, tuple[int, int, VerifiedFact]] = {}
        try:
            for fact in rows:
                name = fact.entity_key.get("name")
                if set(fact.entity_key) != {"name"} or not isinstance(name, str) or name in partition:
                    return None
                num, den = int(fact.numerator or ""), int(fact.denominator or "")
                if not 0 <= num <= den or den <= 0:
                    return None
                partition[name] = (num, den, fact)
                sources.add(fact.source_fingerprint or "")
        except ValueError:
            return None
        partitions.append(partition)
    if len(sources) != 1:
        return None
    totals = [(sum(v[0] for v in part.values()), sum(v[1] for v in part.values())) for part in partitions]
    changes = {
        name: partitions[1].get(name, (0, 0, None))[0] - partitions[0].get(name, (0, 0, None))[0]
        for name in partitions[0].keys() | partitions[1].keys()
    }
    net = totals[1][0] - totals[0][0]
    if sum(changes.values()) != net:
        return None
    source = next(iter(partitions[1].values()))[2]
    all_ids = [value[2].fact_id for part in partitions for value in part.values()]
    provenance = {
        "task_id": source.task_id, "attempt_id": source.attempt_id,
        "artifact_key": source.artifact_key, "sql_hash": source.sql_hash,
        "context_hash": ctx.context_hash, "source_fingerprint": source.source_fingerprint,
    }
    same_direction = sorted((abs(v) for v in changes.values() if v * net > 0), reverse=True)
    for name, change in sorted(changes.items()):
        ids = [part[name][2].fact_id for part in partitions if name in part]
        rank = same_direction.index(abs(change)) + 1 if change * net > 0 else None
        facts.append(VerifiedFact(
            fact_id=next_fact_id(), metric_or_measure="group_contribution",
            canonical_value=str(change), display_value=f"{change:,}", numeric_type="integer",
            unit="count", entity_key={"name": name}, rank=rank,
            is_tied_rank=rank is not None and same_direction.count(abs(change)) > 1,
            proof_method="verified_late_line_contribution", derivation_inputs=ids, **provenance,
        ))
    rates = [Decimal(n) * 100 / d for n, d in totals]
    for role, value, label in (
        ("baseline_total", rates[0], labels[0]), ("focal_total", rates[1], labels[1]),
        ("total_delta", rates[1] - rates[0], None),
    ):
        facts.append(VerifiedFact(
            fact_id=next_fact_id(), metric_or_measure=role,
            canonical_value=format_canonical_decimal(value),
            display_value=f"{value:.2f} điểm phần trăm" if role == "total_delta" else _fmt_rate_display(value),
            numeric_type="ratio_percent", unit="percent", period_label=label,
            proof_method="verified_period_comparison", derivation_inputs=all_ids, **provenance,
        ))
    pct = (rates[1] - rates[0]) * 100 / rates[0] if rates[0] else None
    facts.append(VerifiedFact(
        fact_id=next_fact_id(), metric_or_measure="pct_change",
        canonical_value=format_canonical_decimal(pct) if pct is not None else None,
        display_value=_fmt_rate_display(pct) if pct is not None else "không xác định (kỳ gốc = 0)",
        numeric_type="ratio_percent" if pct is not None else "undefined", unit="percent",
        is_undefined=pct is None, undefined_reason="zero_baseline" if pct is None else None,
        proof_method="verified_period_comparison", derivation_inputs=all_ids, **provenance,
    ))
    facts.append(VerifiedFact(
        fact_id=next_fact_id(), metric_or_measure="late_line_delta", canonical_value=str(net),
        display_value=f"{net:,}", numeric_type="integer", unit="count",
        proof_method="verified_period_comparison", derivation_inputs=all_ids, **provenance,
    ))
    return True


def _artifact_index(
    artifacts: Sequence[QueryArtifact],
    extra_artifacts: Sequence[QueryArtifact],
) -> dict[str, QueryArtifact]:
    return {
        f"{artifact.task_id}:{artifact.attempt_id or artifact_index}": artifact
        for source_artifacts in (artifacts, extra_artifacts)
        for artifact_index, artifact in enumerate(source_artifacts)
    }


def _matching_verified_delta_fact(
    facts: Sequence[VerifiedFact],
    direct_period_totals: Mapping[str, _DirectPeriodTotal],
) -> VerifiedFact | None:
    if "baseline" not in direct_period_totals or "focal" not in direct_period_totals:
        return None
    baseline_total = direct_period_totals["baseline"]
    focal_total = direct_period_totals["focal"]
    baseline_id = baseline_total.fact_id
    baseline_key = baseline_total.artifact_key
    focal_id = focal_total.fact_id
    focal_key = focal_total.artifact_key
    baseline_fact = next((fact for fact in facts if fact.fact_id == baseline_id), None)
    focal_fact = next((fact for fact in facts if fact.fact_id == focal_id), None)
    if (
        baseline_fact is None
        or focal_fact is None
        or baseline_fact.verdict != "verified"
        or focal_fact.verdict != "verified"
    ):
        return None
    for fact in reversed(facts):
        if (
            fact.metric_or_measure != "total_delta"
            or fact.verdict != "verified"
            or fact.canonical_value is None
        ):
            continue
        same_artifact = fact.artifact_key == baseline_key == focal_key
        exact_inputs = {baseline_id, focal_id}.issubset(set(fact.derivation_inputs))
        same_context = (
            fact.context_hash == baseline_fact.context_hash == focal_fact.context_hash
            and fact.source_fingerprint
            == baseline_fact.source_fingerprint
            == focal_fact.source_fingerprint
        )
        if same_context and (same_artifact or exact_inputs):
            return fact
    return None


def _source_rounding_error(
    fact: VerifiedFact,
    role: Literal["baseline", "focal", "delta"],
    artifact_by_key: Mapping[str, QueryArtifact],
    ctx: AnalysisContext | None,
) -> Decimal | None:
    if fact.proof_method == "additive_partition_rollup":
        return Decimal(0)
    source_artifact = artifact_by_key.get(fact.artifact_key)
    if source_artifact is None or ctx is None:
        return None
    source_columns = source_artifact.columns or (
        list(source_artifact.data[0].keys()) if source_artifact.data else []
    )
    baseline_column, focal_column, delta_column, _period_column = _detect_period_columns(
        source_columns, ctx, sql=source_artifact.sql
    )
    if baseline_column and focal_column:
        if role == "baseline":
            return _period_projection_rounding_error(source_artifact.sql, baseline_column)
        if role == "focal":
            return _period_projection_rounding_error(source_artifact.sql, focal_column)
        if (
            delta_column
            and _period_delta_projection_relation(
                source_artifact.sql, baseline_column, focal_column, delta_column
            )
            == "forward"
            and _period_projection_precision_supported(source_artifact.sql, delta_column)
        ):
            return _period_projection_rounding_error(source_artifact.sql, delta_column)
        if _period_projection_is_exact(source_artifact.sql, baseline_column) and _period_projection_is_exact(
            source_artifact.sql, focal_column
        ):
            return Decimal(0)
        return None
    metric_column = _match_column_case_insensitive(
        source_columns,
        (ctx.metrics[0].metric_id, "net_revenue", "order_count", "revenue"),
    )
    if metric_column is not None:
        value_error = _period_projection_rounding_error(source_artifact.sql, metric_column)
        if value_error is not None:
            return value_error if role in {"baseline", "focal"} else value_error * 2
    return None


def _reconciliation_provenance(
    *,
    verdict: ProofLevel,
    proof_method: str,
    scale: int | None,
    display_scale: int | None,
    derivation_inputs: Sequence[str],
    task_id: str,
    attempt_id: str | None,
    artifact_key: str,
    sql_hash: str,
    context_hash: str | None,
    source_fingerprint: str | None,
) -> dict[str, Any]:
    return {
        "verdict": verdict,
        "proof_method": proof_method,
        "scale": scale,
        "display_scale": display_scale,
        "derivation_inputs": list(derivation_inputs),
        "task_id": task_id,
        "attempt_id": attempt_id,
        "artifact_key": artifact_key,
        "sql_hash": sql_hash,
        "context_hash": context_hash,
        "source_fingerprint": source_fingerprint,
    }


def _build_derived_period_totals_table(
    ctx: AnalysisContext,
    metric_id: str,
    baseline_total: Decimal,
    focal_total: Decimal,
    *,
    source_task_id: str,
    source_attempt_id: str | None,
    source_sql_hash: str,
    source_fact_ids: tuple[str, str],
) -> TableArtifact | None:
    if ctx.baseline is None or ctx.period is None or ctx.period.start is None:
        return None
    grain = (ctx.period.grain or ctx.baseline.grain or "").lower()
    b_start = ctx.baseline.start
    f_start = ctx.period.start
    if grain == "quarter":
        period_col = "quarter"
        same_year = b_start.year == f_start.year
        b_label: Any = (
            f"Q{((b_start.month - 1) // 3) + 1}"
            if same_year
            else f"{b_start.year}-Q{((b_start.month - 1) // 3) + 1}"
        )
        f_label: Any = (
            f"Q{((f_start.month - 1) // 3) + 1}"
            if same_year
            else f"{f_start.year}-Q{((f_start.month - 1) // 3) + 1}"
        )
        period_meta = {"type": "VARCHAR"}
    elif grain == "month":
        period_col = "month_name"
        b_label = _MONTH_NAMES[b_start.month - 1]
        f_label = _MONTH_NAMES[f_start.month - 1]
        period_meta = {"type": "VARCHAR"}
    elif grain == "year":
        period_col = "year"
        b_label = b_start.year
        f_label = f_start.year
        period_meta = {"type": "INTEGER"}
    else:
        return None

    rows = [
        {period_col: b_label, metric_id: format_canonical_decimal(baseline_total)},
        {period_col: f_label, metric_id: format_canonical_decimal(focal_total)},
    ]
    rows.sort(key=lambda r: r[period_col])
    return TableArtifact(
        task_id=f"{source_task_id}_rollup",
        title=f"Tổng hợp {metric_id} theo kỳ (suy diễn đã kiểm chứng)",
        columns=[period_col, metric_id],
        rows=rows,
        total_row_count=len(rows),
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={
            period_col: period_meta,
            metric_id: {"type": "DECIMAL", "scale": 4, "display_scale": 2},
        },
        derivation_proof={
            "method": "additive_partition_rollup",
            "source_task_id": source_task_id,
            "source_attempt_id": source_attempt_id,
            "source_sql_hash": source_sql_hash,
            "metric_id": metric_id,
            "period_grain": grain,
            "source_fact_ids": list(source_fact_ids),
            "conditions_verified": [
                "additive_metric",
                "unrounded_decimal",
                "complete_coverage",
                "many_to_one_fk_pk",
            ],
        },
    )

def _detect_user_premise(question: str) -> tuple[bool, Literal["up", "down", "flat"] | None, str | None]:
    q_low = f" {question.strip().lower()} "
    down_tokens = (" giảm", " sụt", " tụt", " đi xuống", " drop", " declin", " decreas")
    up_tokens = (" tăng", " vọt", " bùng nổ", " đi lên", " increas", " surge", " grew")
    has_down = any(tok in q_low for tok in down_tokens)
    has_up = any(tok in q_low for tok in up_tokens)
    if has_down and not has_up:
        return True, "down", "Câu hỏi giả định chỉ số đang giảm so với kỳ đối chiếu."
    if has_up and not has_down:
        return True, "up", "Câu hỏi giả định chỉ số đang tăng so với kỳ đối chiếu."
    return False, None, None

def reconcile_rollup_candidates(
    rollup_candidates: Sequence[_RollupCandidate],
    direct_period_totals: dict[str, _DirectPeriodTotal],
    ctx: AnalysisContext | None,
    semantic: Mapping[str, Any],
    snap_fp: str | None,
    facts: list[VerifiedFact],
    derived_tables: list[TableArtifact],
    next_fact_id: Any,
) -> tuple[bool | None, bool | None]:
    _next_fact_id = next_fact_id
    # Apply proven Additive Partition Rollup OR cross-artifact totals reconciliation
    totals_reconciled: bool | None = None
    contributions_reconciled: bool | None = None

    if rollup_candidates and not direct_period_totals and ctx is not None and len(ctx.metrics) == 1:
        # Use first completely-verified unrounded rollup candidate as authoritative period totals
        candidate = rollup_candidates[0]
        art = candidate.artifact
        lin = candidate.lineage
        sum_b = candidate.baseline_sum
        sum_f = candidate.focal_sum
        sum_d = candidate.delta_sum
        b_col = candidate.baseline_column
        f_col = candidate.focal_column
        dim_col = candidate.dimension_column
        cand_base_verdict = candidate.base_verdict
        art_key = lin.artifact_key
        m_id = ctx.metrics[0].metric_id
        tot_d = sum_f - sum_b
        b_fid = _next_fact_id()
        f_fid = _next_fact_id()
        d_fid = _next_fact_id()
        p_fid = _next_fact_id()
        direct_period_totals["baseline"] = _DirectPeriodTotal(sum_b, b_fid, art_key)
        direct_period_totals["focal"] = _DirectPeriodTotal(sum_f, f_fid, art_key)
        is_int_metric = semantic.get(m_id) and semantic[m_id].aggregation == "count_distinct"
        rollup_verdict: Literal["verified", "unverifiable", "contradicted"] = (
            "unverifiable"
            if (lin.is_legacy_untyped or cand_base_verdict == "unverifiable")
            else "verified"
        )
        facts.extend(
            [
                VerifiedFact(
                    fact_id=b_fid,
                    metric_or_measure="baseline_total",
                    metric_version=TPCH_CATALOG_VERSION,
                    canonical_value=format_canonical_decimal(sum_b),
                    display_value=f"{int(sum_b):,}" if is_int_metric else _fmt_money_display(sum_b, 2),
                    numeric_type="integer" if is_int_metric else "decimal",
                    unit="count" if is_int_metric else "currency",
                    period_label=_format_period_range_label(ctx.baseline) if ctx.baseline else None,
                    normalized_scope={"metric_id": m_id},
                    **_reconciliation_provenance(
                        verdict=rollup_verdict,
                        proof_method="additive_partition_rollup",
                        scale=_scale_of_decimal(sum_b),
                        display_scale=0 if is_int_metric else 2,
                        derivation_inputs=[],
                        task_id=art.task_id,
                        attempt_id=art.attempt_id,
                        artifact_key=art_key,
                        sql_hash=lin.sql_hash,
                        context_hash=ctx.context_hash,
                        source_fingerprint=snap_fp,
                    ),
                ),
                VerifiedFact(
                    fact_id=f_fid,
                    metric_or_measure="focal_total",
                    metric_version=TPCH_CATALOG_VERSION,
                    canonical_value=format_canonical_decimal(sum_f),
                    display_value=f"{int(sum_f):,}" if is_int_metric else _fmt_money_display(sum_f, 2),
                    numeric_type="integer" if is_int_metric else "decimal",
                    unit="count" if is_int_metric else "currency",
                    period_label=_format_period_range_label(ctx.period) if (ctx.period and ctx.period.start) else None,
                    normalized_scope={"metric_id": m_id},
                    **_reconciliation_provenance(
                        verdict=rollup_verdict,
                        proof_method="additive_partition_rollup",
                        scale=_scale_of_decimal(sum_f),
                        display_scale=0 if is_int_metric else 2,
                        derivation_inputs=[],
                        task_id=art.task_id,
                        attempt_id=art.attempt_id,
                        artifact_key=art_key,
                        sql_hash=lin.sql_hash,
                        context_hash=ctx.context_hash,
                        source_fingerprint=snap_fp,
                    ),
                ),
                VerifiedFact(
                    fact_id=d_fid,
                    metric_or_measure="total_delta",
                    metric_version=TPCH_CATALOG_VERSION,
                    canonical_value=format_canonical_decimal(tot_d),
                    display_value=f"{int(tot_d):,}" if is_int_metric else _fmt_money_display(tot_d, 2),
                    numeric_type="integer" if is_int_metric else "decimal",
                    unit="count" if is_int_metric else "currency",
                    **_reconciliation_provenance(
                        verdict=rollup_verdict,
                        proof_method="additive_partition_rollup",
                        scale=_scale_of_decimal(tot_d),
                        display_scale=0 if is_int_metric else 2,
                        derivation_inputs=[b_fid, f_fid],
                        task_id=art.task_id,
                        attempt_id=art.attempt_id,
                        artifact_key=art_key,
                        sql_hash=lin.sql_hash,
                        context_hash=ctx.context_hash,
                        source_fingerprint=snap_fp,
                    ),
                ),
            ]
        )
        if sum_b == Decimal(0):
            facts.append(
                VerifiedFact(
                    fact_id=p_fid,
                    metric_or_measure="pct_change",
                    metric_version=TPCH_CATALOG_VERSION,
                    canonical_value=None,
                    display_value="không xác định (kỳ gốc = 0)",
                    numeric_type="undefined",
                    unit="percent",
                    is_undefined=True,
                    undefined_reason="zero_baseline",
                    **_reconciliation_provenance(
                        verdict=rollup_verdict,
                        proof_method="additive_partition_rollup",
                        scale=None,
                        display_scale=None,
                        derivation_inputs=[b_fid, f_fid],
                        task_id=art.task_id,
                        attempt_id=art.attempt_id,
                        artifact_key=art_key,
                        sql_hash=lin.sql_hash,
                        context_hash=ctx.context_hash,
                        source_fingerprint=snap_fp,
                    ),
                )
            )
        else:
            pct = ((tot_d * Decimal(100)) / sum_b).quantize(_FOUR_DEC, rounding=ROUND_HALF_UP)
            facts.append(
                VerifiedFact(
                    fact_id=p_fid,
                    metric_or_measure="pct_change",
                    metric_version=TPCH_CATALOG_VERSION,
                    canonical_value=f"{pct:.4f}",
                    display_value=_fmt_rate_display(pct, 2),
                    numeric_type="ratio_percent",
                    unit="percent",
                    **_reconciliation_provenance(
                        verdict=rollup_verdict,
                        proof_method="additive_partition_rollup",
                        scale=4,
                        display_scale=2,
                        derivation_inputs=[b_fid, f_fid],
                        task_id=art.task_id,
                        attempt_id=art.attempt_id,
                        artifact_key=art_key,
                        sql_hash=lin.sql_hash,
                        context_hash=ctx.context_hash,
                        source_fingerprint=snap_fp,
                    ),
                )
            )
        derived_tbl = _build_derived_period_totals_table(
            ctx,
            m_id,
            sum_b,
            sum_f,
            source_task_id=art.task_id,
            source_attempt_id=art.attempt_id,
            source_sql_hash=lin.sql_hash,
            source_fact_ids=(b_fid, f_fid),
        )
        if derived_tbl is not None:
            derived_tables.append(derived_tbl)
        totals_reconciled = True
        contributions_reconciled = sum_d == tot_d

        # Emit per-group contribution facts ranked by directional impact / magnitude
        rows = art.data or []
        prefer_asc = tot_d < Decimal(0)
        contrib_rows: list[_ContributionRow] = []
        for r in rows:
            bv, _ = _coerce_decimal_strict(r.get(b_col), art.column_types.get(b_col), allow_double=False)
            fv, _ = _coerce_decimal_strict(r.get(f_col), art.column_types.get(f_col), allow_double=False)
            if bv is not None and fv is not None:
                contrib_rows.append(
                    _ContributionRow(
                        dimension_value=r.get(dim_col),
                        baseline_value=bv,
                        focal_value=fv,
                        delta=fv - bv,
                    )
                )
        contrib_rows.sort(key=lambda item: str(item.dimension_value).casefold())
        contrib_rows.sort(key=lambda item: item.delta, reverse=not prefer_asc)
        for c_rank, contribution in enumerate(contrib_rows, start=1):
            dval = contribution.dimension_value
            bv = contribution.baseline_value
            fv = contribution.focal_value
            cd = contribution.delta
            share_pct = (
                ((cd * Decimal(100)) / tot_d).quantize(_FOUR_DEC, rounding=ROUND_HALF_UP)
                if tot_d != Decimal(0)
                else None
            )
            c_cd, d_cd, n_cd, s_cd, ds_cd, u_cd = _metric_fact_presentation(cd, m_id, semantic)
            facts.append(
                VerifiedFact(
                    fact_id=_next_fact_id(),
                    metric_or_measure="group_contribution",
                    metric_version=TPCH_CATALOG_VERSION,
                    canonical_value=c_cd,
                    display_value=(
                        f"{d_cd} ({_fmt_rate_display(share_pct, 2)})"
                        if share_pct is not None
                        else d_cd
                    ),
                    numeric_type=n_cd,
                    unit=u_cd,
                    entity_key={"dimension": dim_col, "value": dval, "share_pct": f"{share_pct:.2f}%" if share_pct is not None else None},
                    rank=c_rank,
                    **_reconciliation_provenance(
                        verdict=rollup_verdict,
                        proof_method="additive_partition_rollup",
                        scale=s_cd,
                        display_scale=ds_cd,
                        derivation_inputs=[d_fid],
                        task_id=art.task_id,
                        attempt_id=art.attempt_id,
                        artifact_key=art_key,
                        sql_hash=lin.sql_hash,
                        context_hash=ctx.context_hash,
                        source_fingerprint=snap_fp,
                    ),
                )
            )
    return totals_reconciled, contributions_reconciled


def reconcile_cross_artifact_totals(
    artifacts: Sequence[QueryArtifact],
    extra_artifacts: Sequence[QueryArtifact],
    direct_period_totals: Mapping[str, _DirectPeriodTotal],
    breakdown_sums: Sequence[_BreakdownSummary],
    lineage_records: Sequence[ArtifactCoverageLineage],
    facts: list[VerifiedFact],
    findings: list[VerificationFinding],
    ctx: AnalysisContext | None,
    semantic: Mapping[str, Any],
    snap_fp: str | None,
    default_row_limit: int,
    next_fact_id: Any,
    totals_reconciled: bool | None,
    contributions_reconciled: bool | None,
) -> tuple[bool | None, bool | None]:
    _next_fact_id = next_fact_id
    artifact_by_key = {
        f"{artifact.task_id}:{artifact.attempt_id or artifact_index}": artifact
        for source_artifacts in (artifacts, extra_artifacts)
        for artifact_index, artifact in enumerate(source_artifacts)
    }

    # Cross-artifact reconciliation uses only a delta tied to these exact period facts.
    if "baseline" in direct_period_totals and "focal" in direct_period_totals and breakdown_sums:
        direct_delta_fact = _matching_verified_delta_fact(facts, direct_period_totals)
        if direct_delta_fact is not None and ctx is not None and len(ctx.metrics) == 1:
            baseline_total = direct_period_totals["baseline"]
            focal_total = direct_period_totals["focal"]
            dir_b = baseline_total.value
            dir_f = focal_total.value
            dir_d = Decimal(direct_delta_fact.canonical_value)
            direct_baseline_fact = next(fact for fact in facts if fact.fact_id == baseline_total.fact_id)
            direct_focal_fact = next(fact for fact in facts if fact.fact_id == focal_total.fact_id)
            direct_b_error = _source_rounding_error(direct_baseline_fact, "baseline", artifact_by_key, ctx)
            direct_f_error = _source_rounding_error(direct_focal_fact, "focal", artifact_by_key, ctx)
            direct_d_error = _source_rounding_error(direct_delta_fact, "delta", artifact_by_key, ctx)
            totals_known = direct_b_error is not None and direct_f_error is not None
            contributions_known = direct_d_error is not None
            totals_mismatch = False
            contributions_mismatch = False
            reconciliation_sources: list[_ReconciliationSource] = []
            lineage_by_key = {record.artifact_key: record for record in lineage_records}

            for breakdown in breakdown_sums:
                breakdown_key = breakdown.artifact_key
                sum_b = breakdown.baseline_sum
                sum_f = breakdown.focal_sum
                sum_d = breakdown.delta_sum
                block_reason = breakdown.block_reason
                row_delta_unverifiable = breakdown.row_delta_unverifiable
                row_delta_mismatch = breakdown.row_delta_mismatch
                period_totals_unverifiable = breakdown.period_totals_unverifiable
                if block_reason not in {None, "rounded_sql_projection"}:
                    totals_known = False
                    contributions_known = False
                    continue
                if period_totals_unverifiable:
                    totals_known = False
                    contributions_known = False
                    continue
                breakdown_artifact = artifact_by_key.get(breakdown_key)
                breakdown_lineage = lineage_by_key.get(breakdown_key)
                if breakdown_artifact is None or breakdown_lineage is None or not breakdown_lineage.lineage_valid:
                    totals_known = False
                    contributions_known = False
                    continue
                breakdown_columns = breakdown_artifact.columns or (
                    list(breakdown_artifact.data[0].keys()) if breakdown_artifact.data else []
                )
                b_col, f_col, d_col, p_col = _detect_period_columns(
                    breakdown_columns, ctx, sql=breakdown_artifact.sql
                )
                if not b_col or not f_col:
                    totals_known = False
                    contributions_known = False
                    continue
                dim_columns = [column for column in breakdown_columns if column not in {b_col, f_col, d_col, p_col}]
                complete_partition, _ = _check_rollup_sql_conditions(
                    breakdown_artifact.sql or "",
                    breakdown_lineage,
                    ctx,
                    default_row_limit=default_row_limit,
                    non_measure_cols=dim_columns,
                    allow_rounded_projections=True,
                )
                if not complete_partition:
                    totals_known = False
                    contributions_known = False
                    continue
                if row_delta_mismatch:
                    contributions_mismatch = True
                elif row_delta_unverifiable:
                    contributions_known = False

                projected_group_count = len(breakdown_artifact.data or [])
                group_b_error = _period_projection_rounding_error(
                    breakdown_artifact.sql, b_col, projected_rows=projected_group_count
                )
                group_f_error = _period_projection_rounding_error(
                    breakdown_artifact.sql, f_col, projected_rows=projected_group_count
                )
                if (
                    group_b_error is None
                    or group_f_error is None
                    or direct_b_error is None
                    or direct_f_error is None
                ):
                    totals_known = False
                else:
                    if abs(sum_b - dir_b) > group_b_error + direct_b_error:
                        totals_mismatch = True
                    if abs(sum_f - dir_f) > group_f_error + direct_f_error:
                        totals_mismatch = True

                if row_delta_unverifiable or row_delta_mismatch:
                    continue
                if _period_projection_is_exact(breakdown_artifact.sql, b_col) and _period_projection_is_exact(
                    breakdown_artifact.sql, f_col
                ):
                    group_d_error = Decimal(0)
                elif (
                    d_col
                    and _period_delta_projection_relation(
                        breakdown_artifact.sql, b_col, f_col, d_col
                    )
                    == "forward"
                    and _period_projection_precision_supported(breakdown_artifact.sql, d_col)
                ):
                    one_row_error = _period_projection_rounding_error(breakdown_artifact.sql, d_col)
                    group_d_error = (
                        None if one_row_error is None else one_row_error * projected_group_count
                    )
                else:
                    group_d_error = None
                if group_d_error is None or direct_d_error is None:
                    contributions_known = False
                elif abs(sum_d - dir_d) > group_d_error + direct_d_error:
                    contributions_mismatch = True
                reconciliation_sources.append(
                    _ReconciliationSource(
                        artifact=breakdown_artifact,
                        artifact_key=breakdown_key,
                        baseline_column=b_col,
                        focal_column=f_col,
                        delta_column=d_col or "",
                        dimension_column=dim_columns[0] if dim_columns else "",
                    )
                )

            totals_reconciled = (
                False if totals_mismatch else (True if totals_known else None)
            )
            contributions_reconciled = (
                False if contributions_mismatch else (True if contributions_known and totals_reconciled is True else None)
            )
            if totals_mismatch or contributions_mismatch:
                findings.append(
                    VerificationFinding(
                        code="TOTALS_CONTRIBUTION_MISMATCH",
                        stage="reconciliation",
                        severity="error",
                        proof_level="proven_contradiction",
                        message="Tổng phân rã không khớp với tổng hai kỳ ngoài sai số do rounding đã chứng minh.",
                    )
                )

            if totals_reconciled is True and contributions_reconciled is True:
                primary_metric_id = ctx.metrics[0].metric_id
                for source in reconciliation_sources:
                    breakdown_artifact = source.artifact
                    breakdown_key = source.artifact_key
                    b_col = source.baseline_column
                    f_col = source.focal_column
                    d_col = source.delta_column
                    dim_col = source.dimension_column
                    if not dim_col:
                        continue
                    if any(
                        fact.artifact_key == breakdown_key and fact.metric_or_measure == "group_contribution"
                        for fact in facts
                    ):
                        continue
                    row_contributions: list[_RowContribution] = []
                    delta_relation = _period_delta_projection_relation(
                        breakdown_artifact.sql, b_col, f_col, d_col or None
                    )
                    b_is_exact = _period_projection_is_exact(breakdown_artifact.sql, b_col)
                    f_is_exact = _period_projection_is_exact(breakdown_artifact.sql, f_col)
                    for row in breakdown_artifact.data or []:
                        b_value, _ = _coerce_decimal_strict(
                            row.get(b_col), breakdown_artifact.column_types.get(b_col), allow_double=False
                        )
                        f_value, _ = _coerce_decimal_strict(
                            row.get(f_col), breakdown_artifact.column_types.get(f_col), allow_double=False
                        )
                        if b_value is None or f_value is None:
                            continue
                        if b_is_exact and f_is_exact:
                            row_delta = f_value - b_value
                            row_delta_error = Decimal(0)
                        elif (
                            d_col
                            and delta_relation == "forward"
                            and _period_projection_precision_supported(breakdown_artifact.sql, d_col)
                        ):
                            row_delta, _ = _coerce_decimal_strict(
                                row.get(d_col), breakdown_artifact.column_types.get(d_col), allow_double=False
                            )
                            row_delta_error = _period_projection_rounding_error(breakdown_artifact.sql, d_col)
                        else:
                            row_delta = None
                            row_delta_error = None
                        if row_delta is not None:
                            row_contributions.append(
                                _RowContribution(
                                    dimension_value=row.get(dim_col),
                                    value=row_delta,
                                    rounding_error=row_delta_error,
                                )
                            )

                    prefer_ascending = dir_d < 0
                    row_contributions.sort(
                        key=lambda item: item.value, reverse=not prefer_ascending
                    )
                    rank_is_stable = _rank_order_is_stable(
                        [
                            _RankValue(
                                value=item.value,
                                scale=(
                                    _period_projection_round_scale(breakdown_artifact.sql, d_col)
                                    if item.rounding_error
                                    else None
                                ),
                                rounded=bool(item.rounding_error),
                            )
                            for item in row_contributions
                        ],
                        use_magnitude=False,
                        descending=not prefer_ascending,
                    )
                    for rank, row_contribution in enumerate(row_contributions, start=1):
                        dimension_value = row_contribution.dimension_value
                        contribution = row_contribution.value
                        contribution_error = row_contribution.rounding_error
                        share_pct = (
                            _ratio_percent_at_report_precision(
                                contribution,
                                dir_d,
                                numerator_round_scale=(
                                    _period_projection_round_scale(breakdown_artifact.sql, d_col)
                                    if contribution_error
                                    else None
                                ),
                                denominator_round_scale=None,
                                has_numerator_rounding=bool(contribution_error),
                                has_denominator_rounding=bool(direct_d_error),
                                output_scale=2,
                                numerator_rounding_error=contribution_error or Decimal(0),
                                denominator_rounding_error=direct_d_error,
                            )
                            if dir_d != 0 and contribution_error is not None and direct_d_error is not None
                            else None
                        )
                        canonical_value, display_value, numeric_type, scale, display_scale, unit = (
                            _metric_fact_presentation(contribution, primary_metric_id, semantic)
                        )
                        facts.append(
                            VerifiedFact(
                                fact_id=_next_fact_id(),
                                metric_or_measure="group_contribution",
                                metric_version=TPCH_CATALOG_VERSION,
                                canonical_value=canonical_value,
                                display_value=(
                                    f"{display_value} ({_fmt_rate_display(share_pct, 2)})"
                                    if share_pct is not None
                                    else display_value
                                ),
                                numeric_type=numeric_type,
                                unit=unit,
                                entity_key={
                                    "dimension": dim_col,
                                    "value": dimension_value,
                                    "share_pct": f"{share_pct:.2f}%" if share_pct is not None else None,
                                },
                                rank=rank if rank_is_stable else None,
                                **_reconciliation_provenance(
                                    verdict=(
                                        "verified"
                                        if share_pct is not None or dir_d == 0
                                        else "unverifiable"
                                    ),
                                    proof_method="reconciled_breakdown",
                                    scale=scale,
                                    display_scale=display_scale,
                                    derivation_inputs=[],
                                    task_id=breakdown_artifact.task_id,
                                    attempt_id=breakdown_artifact.attempt_id,
                                    artifact_key=f"{breakdown_artifact.task_id}:{breakdown_artifact.attempt_id or 0}",
                                    sql_hash=sha256_sql(breakdown_artifact.sql or ""),
                                    context_hash=ctx.context_hash,
                                    source_fingerprint=snap_fp,
                                ),
                            )
                        )
    elif (
        "baseline" in direct_period_totals
        and "focal" in direct_period_totals
        and totals_reconciled is None
        and _matching_verified_delta_fact(facts, direct_period_totals) is not None
    ):
        totals_reconciled = True
    return totals_reconciled, contributions_reconciled


def check_user_premise(
    ctx: AnalysisContext | None,
    direct_period_totals: Mapping[str, _DirectPeriodTotal],
    facts: Sequence[VerifiedFact],
    artifacts: Sequence[QueryArtifact],
    extra_artifacts: Sequence[QueryArtifact],
) -> tuple[PremiseCheckResult | None, list[VerificationFinding]]:
    findings: list[VerificationFinding] = []
    artifact_by_key = _artifact_index(artifacts, extra_artifacts)
    # Premise check for directional claims
    premise_res: PremiseCheckResult | None = None
    if ctx is not None:
        has_prem, exp_dir, prem_claim = _detect_user_premise(ctx.original_question)
        if has_prem and "baseline" in direct_period_totals and "focal" in direct_period_totals:
            baseline_total = direct_period_totals["baseline"]
            focal_total = direct_period_totals["focal"]
            bv = baseline_total.value
            b_fid = baseline_total.fact_id
            fv = focal_total.value
            f_fid = focal_total.fact_id
            delta_fact = _matching_verified_delta_fact(facts, direct_period_totals)
            if delta_fact is not None:
                delta_v = Decimal(delta_fact.canonical_value)
                delta_error = _source_rounding_error(delta_fact, "delta", artifact_by_key, ctx)
                if delta_error is None:
                    obs_dir: Literal["up", "down", "flat", "unknown"] = "unknown"
                elif delta_v - delta_error > 0:
                    obs_dir = "up"
                elif delta_v + delta_error < 0:
                    obs_dir = "down"
                elif delta_error == 0 and delta_v == 0:
                    obs_dir = "flat"
                else:
                    obs_dir = "unknown"
                confirmed = exp_dir == obs_dir if obs_dir != "unknown" else None
                if confirmed is False:
                    expl = (
                        f"Dữ liệu thực tế KHÔNG xác nhận giả định ban đầu: chỉ số không {('giảm' if exp_dir == 'down' else 'tăng')} "
                        f"mà thực tế biến động từ {_fmt_money_display(bv, 2)} sang {_fmt_money_display(fv, 2)} "
                        f"(chênh lệch {_fmt_money_display(delta_v, 2)})."
                    )
                    findings.append(
                        VerificationFinding(
                            code="PREMISE_CONTRADICTED_BY_DATA",
                            stage="reconciliation",
                            severity="warning",
                            proof_level="proven_match",
                            message=expl,
                        )
                    )
                elif confirmed is True:
                    expl = (
                        f"Dữ liệu xác nhận chỉ số {('giảm' if obs_dir == 'down' else 'tăng')} "
                        f"từ {_fmt_money_display(bv, 2)} sang {_fmt_money_display(fv, 2)} "
                        f"(chênh lệch {_fmt_money_display(delta_v, 2)})."
                    )
                else:
                    expl = (
                        f"Chưa xác định được chiều biến động từ {_fmt_money_display(bv, 2)} sang "
                        f"{_fmt_money_display(fv, 2)} vì precision của delta không loại trừ được giá trị 0."
                    )
                premise_res = PremiseCheckResult(
                    has_user_premise=True,
                    premise_claim=prem_claim,
                    expected_direction=exp_dir,
                    observed_direction=obs_dir,
                    premise_confirmed=confirmed,
                    explanation=expl,
                    baseline_fact_id=b_fid,
                    focal_fact_id=f_fid,
                    delta_fact_id=delta_fact.fact_id,
                )
    return premise_res, findings


def assemble_analysis_verification(
    *,
    ctx: AnalysisContext | None,
    snap_fp: str | None,
    plan: AnalysisPlan | None,
    findings: list[VerificationFinding],
    lineage_records: list[ArtifactCoverageLineage],
    facts: list[VerifiedFact],
    premise_res: PremiseCheckResult | None,
    totals_reconciled: bool | None,
    contributions_reconciled: bool | None,
    missing_sources: list[str],
    limitations: list[str],
    no_data_valid: bool,
) -> AnalysisVerification:
    return AnalysisVerification(
        schema_version=1,
        context_hash=ctx.context_hash if ctx else None,
        source_fingerprint=snap_fp,
        planner_status=getattr(plan, "planner_status", None) if plan else None,
        planner_error=getattr(plan, "planner_error", None) if plan else None,
        findings=findings,
        artifact_lineage=lineage_records,
        facts=facts,
        premise_check=premise_res,
        totals_reconciled=totals_reconciled,
        contributions_reconciled=contributions_reconciled,
        missing_sources=missing_sources,
        limitations=list(dict.fromkeys(limitations)),
        no_data_valid=no_data_valid,
    )


