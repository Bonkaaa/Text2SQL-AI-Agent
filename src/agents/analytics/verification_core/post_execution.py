"""Synchronous adapter for post-execution verification."""

from __future__ import annotations

import logging
from collections.abc import (
    Mapping,
    Sequence,
)
from typing import (
    Any,
)

from src.models.analysis import (
    AnalysisContext,
    AnalysisVerification,
    ArtifactCoverageLineage,
    SourceIdentity,
    VerificationFinding,
    VerifiedFact,
)
from src.models.artifacts import (
    AnalysisPlan,
    QueryArtifact,
    TableArtifact,
)
from src.utils.schema_context import (
    TPCH_DATE_ROLES,
    get_semantic_metrics,
)

from .artifact_processing import (
    _ArtifactProcessingContext,
    _BreakdownSummary,
    _DirectPeriodTotal,
    _FactIdAllocator,
    _process_single_artifact,
    _RollupCandidate,
)
from .artifact_processing import (
    _check_rollup_sql_conditions as _check_rollup_sql_conditions,  # noqa: PLC0414
)
from .common import (
    _coerce_context,
    _coerce_requirements,
)
from .reconciliation import (
    assemble_analysis_verification,
    check_user_premise,
    reconcile_cross_artifact_totals,
    reconcile_late_line_contributions,
    reconcile_order_value_effects,
    reconcile_rollup_candidates,
)
from .verification_transport import (
    _build_verification_query_request,
    _verification_artifact_from_response,
)

logger = logging.getLogger(__name__)

def verify_post_execution_sync(
    artifacts: Sequence[QueryArtifact],
    analysis_context: AnalysisContext | dict[str, Any] | None = None,
    requirements: Sequence[Any] | None = None,
    *,
    plan: AnalysisPlan | None = None,
    query_budget: Any | None = None,
    user_context: Any | None = None,
    source_identity: SourceIdentity | dict[str, Any] | None = None,
    preview_row_cap: int = 15,
    default_row_limit: int = 1000,
    require_attempt_lineage: bool = False,
    allow_verification_query: bool = False,
) -> tuple[AnalysisVerification, list[TableArtifact], list[QueryArtifact]]:
    """Synchronous deterministic post-execution verification, fact extraction, and rollup/reconciliation."""
    ctx = _coerce_context(analysis_context)
    reqs = _coerce_requirements(requirements, ctx)
    semantic = get_semantic_metrics()

    findings: list[VerificationFinding] = []
    lineage_records: list[ArtifactCoverageLineage] = []
    facts: list[VerifiedFact] = []
    derived_tables: list[TableArtifact] = []
    extra_artifacts: list[QueryArtifact] = list(artifacts)
    limitations: list[str] = []

    src_id_obj: SourceIdentity | None = None
    if isinstance(source_identity, SourceIdentity):
        src_id_obj = source_identity
    elif isinstance(source_identity, dict):
        try:
            src_id_obj = SourceIdentity.model_validate(source_identity)
        except Exception:  # noqa: BLE001
            src_id_obj = None

    snap_fp = (
        (ctx.source_snapshot if ctx else None)
        or (src_id_obj.snapshot_fingerprint if src_id_obj else None)
    )
    attempts_by_id: dict[str, Any] = {}
    if query_budget is not None and getattr(query_budget, "attempts", None):
        attempts_by_id = {att.attempt_id: att for att in query_budget.attempts}

    # Check source freshness
    source_mismatch = False
    if (
        ctx is not None
        and src_id_obj is not None
        and (
            not src_id_obj.is_trusted
            or (
                ctx.source_snapshot
                and src_id_obj.snapshot_fingerprint
                and ctx.source_snapshot != src_id_obj.snapshot_fingerprint
            )
        )
    ):
        source_mismatch = True
        findings.append(
            VerificationFinding(
                code="STALE_SOURCE_SNAPSHOT",
                stage="post_execution",
                severity="error",
                proof_level="proven_contradiction",
                message="Nguồn dữ liệu hiện tại không khớp snapshot khi khóa ngữ cảnh.",
            )
        )

    fact_ids = _FactIdAllocator()
    _next_fact_id = fact_ids.next


    rollup_candidates: list[_RollupCandidate] = []
    direct_period_totals: dict[str, _DirectPeriodTotal] = {}
    breakdown_sums: list[_BreakdownSummary] = []
    no_data_valid = False


    artifact_processing_context = _ArtifactProcessingContext(
        artifacts=artifacts,
        analysis_context=ctx,
        requirements=reqs,
        semantic_metrics=semantic,
        source_snapshot=snap_fp,
        attempts_by_id=attempts_by_id,
        source_mismatch=source_mismatch,
        plan=plan,
        preview_row_cap=preview_row_cap,
        default_row_limit=default_row_limit,
        require_attempt_lineage=require_attempt_lineage,
        fact_ids=fact_ids,
    )

    def _process_and_merge_artifact(art: QueryArtifact, art_idx: int) -> None:
        nonlocal no_data_valid
        artifact_result = _process_single_artifact(
            art,
            art_idx,
            artifact_processing_context,
            no_data_valid_before=no_data_valid,
            prior_facts=facts,
        )
        findings.extend(artifact_result.findings)
        lineage_records.extend(artifact_result.lineage_records)
        facts.extend(artifact_result.facts)
        rollup_candidates.extend(artifact_result.rollup_candidates)
        direct_period_totals.update(artifact_result.direct_period_totals)
        breakdown_sums.extend(artifact_result.breakdown_summaries)
        no_data_valid = artifact_result.no_data_valid

    for idx, artifact in enumerate(artifacts):
        _process_and_merge_artifact(artifact, idx)

    totals_reconciled, contributions_reconciled = reconcile_rollup_candidates(
        rollup_candidates=rollup_candidates,
        direct_period_totals=direct_period_totals,
        ctx=ctx,
        semantic=semantic,
        snap_fp=snap_fp,
        facts=facts,
        derived_tables=derived_tables,
        next_fact_id=_next_fact_id,
    )

    # Sync budgeted verification query fallback if period totals are still missing & cannot be rolled up
    if (
        allow_verification_query
        and ctx is not None
        and ctx.baseline is not None
        and not direct_period_totals
        and query_budget is not None
        and user_context is not None
        and any(a.status == "SUCCESS" for a in artifacts)
    ):
        ver_sql = _build_totals_verification_sql(ctx)
        request = _build_verification_query_request(ver_sql, plan)
        if request is not None:
            try:
                from src.agents.analytics.query_budget import (
                    execute_budgeted_verification_query,
                    is_execution_cancelled,
                    occupied_sql_slots,
                    remaining_active_seconds,
                )

                if (
                    not getattr(query_budget, "is_terminal", False)
                    and not is_execution_cancelled(query_budget)
                    and occupied_sql_slots(query_budget) < query_budget.max_sql_dispatches
                    and remaining_active_seconds(query_budget) > 2.0
                ):
                    ver_out = execute_budgeted_verification_query(
                        query_budget,
                        sql=request.sql,
                        user_context=user_context,
                        task_id=request.task_id,
                        plan_id=request.plan_id,
                        question=request.question,
                        kind=request.kind,
                    )
                    ver_art = _verification_artifact_from_response(ver_out, request)
                    if ver_art is not None:
                        extra_artifacts.append(ver_art)
                        _process_and_merge_artifact(ver_art, len(extra_artifacts) - 1)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Sync budgeted verification query fallback failed cleanly: %s", exc)

    totals_reconciled, contributions_reconciled = reconcile_cross_artifact_totals(
        artifacts=artifacts,
        extra_artifacts=extra_artifacts,
        direct_period_totals=direct_period_totals,
        breakdown_sums=breakdown_sums,
        lineage_records=lineage_records,
        facts=facts,
        findings=findings,
        ctx=ctx,
        semantic=semantic,
        snap_fp=snap_fp,
        default_row_limit=default_row_limit,
        next_fact_id=_next_fact_id,
        totals_reconciled=totals_reconciled,
        contributions_reconciled=contributions_reconciled,
    )
    if not any(f.proof_level == "proven_contradiction" for f in findings):
        order_effects = reconcile_order_value_effects(ctx, facts, semantic, _next_fact_id)
        late_effects = reconcile_late_line_contributions(ctx, facts, lineage_records, _next_fact_id)
        if (order_effects is True or late_effects is True) and contributions_reconciled is not False:
            contributions_reconciled = True
            if totals_reconciled is None:
                totals_reconciled = True

    premise_res, premise_findings = check_user_premise(
        ctx=ctx,
        direct_period_totals=direct_period_totals,
        facts=facts,
        artifacts=artifacts,
        extra_artifacts=extra_artifacts,
    )
    findings.extend(premise_findings)

    missing_sources = list(ctx.missing_sources) if ctx and ctx.missing_sources else []
    for req in reqs:
        if req.notes and req.notes.startswith("missing_source:"):
            cid = req.notes.split(":", 1)[1]
            if cid:
                if cid not in missing_sources:
                    missing_sources.append(cid)
                if req.description not in limitations:
                    limitations.append(req.description)

    if ctx and any(m.metric_id == "late_delivery_rate" for m in ctx.metrics):
        limitations.append(
            "Kho TPC-H tính trễ hạn ở mức dòng hàng (`l_receiptdate > l_commitdate`) và không chứa ngưỡng SLA chuẩn hay lịch sử biến động mục tiêu để kết luận 'bất thường'."
        )
    if ctx and ctx.baseline is not None:
        limitations.append(
            "Phân rã đóng góp theo phân khúc/khu vực chỉ chứng minh phần đóng góp số học vào biến động tổng, không tự chứng minh nguyên nhân vận hành."
        )

    verification = assemble_analysis_verification(
        ctx=ctx,
        snap_fp=snap_fp,
        plan=plan,
        findings=findings,
        lineage_records=lineage_records,
        facts=facts,
        premise_res=premise_res,
        totals_reconciled=totals_reconciled,
        contributions_reconciled=contributions_reconciled,
        missing_sources=missing_sources,
        limitations=limitations,
        no_data_valid=no_data_valid,
    )
    return verification, derived_tables, extra_artifacts

async def verify_post_execution(
    artifacts: Sequence[QueryArtifact],
    analysis_context: AnalysisContext | dict[str, Any] | None = None,
    requirements: Sequence[Any] | None = None,
    *,
    plan: AnalysisPlan | None = None,
    query_budget: Any | None = None,
    user_context: Any | None = None,
    source_identity: SourceIdentity | dict[str, Any] | None = None,
    preview_row_cap: int = 15,
    default_row_limit: int = 1000,
    require_attempt_lineage: bool = False,
    allow_verification_query: bool = True,
) -> tuple[AnalysisVerification, list[TableArtifact], list[QueryArtifact]]:
    """Async post-execution verifier supporting budgeted verification queries when rollups cannot apply."""
    verification, derived_tables, extra_artifacts = verify_post_execution_sync(
        artifacts,
        analysis_context=analysis_context,
        requirements=requirements,
        plan=plan,
        query_budget=query_budget,
        user_context=user_context,
        source_identity=source_identity,
        preview_row_cap=preview_row_cap,
        default_row_limit=default_row_limit,
        require_attempt_lineage=require_attempt_lineage,
        allow_verification_query=False,
    )
    ctx = _coerce_context(analysis_context)
    has_baseline_fact = any(f.metric_or_measure == "baseline_total" for f in verification.facts)
    if (
        allow_verification_query
        and ctx is not None
        and ctx.baseline is not None
        and not has_baseline_fact
        and query_budget is not None
        and user_context is not None
        and any(a.status == "SUCCESS" for a in artifacts)
    ):
        ver_sql = _build_totals_verification_sql(ctx)
        request = _build_verification_query_request(ver_sql, plan)
        if request is not None:
            try:
                from src.agents.analytics.query_budget import (
                    aexecute_budgeted_verification_query,
                    is_execution_cancelled,
                    occupied_sql_slots,
                    remaining_active_seconds,
                )

                if (
                    not getattr(query_budget, "is_terminal", False)
                    and not is_execution_cancelled(query_budget)
                    and occupied_sql_slots(query_budget) < query_budget.max_sql_dispatches
                    and remaining_active_seconds(query_budget) > 2.0
                ):
                    ver_out = await aexecute_budgeted_verification_query(
                        query_budget,
                        sql=request.sql,
                        user_context=user_context,
                        task_id=request.task_id,
                        plan_id=request.plan_id,
                        question=request.question,
                        kind=request.kind,
                    )
                    ver_art = _verification_artifact_from_response(ver_out, request)
                    if ver_art is not None:
                        combined = [*extra_artifacts, ver_art]
                        ver_out_obj, dt_out, ex_out = verify_post_execution_sync(
                            combined,
                            analysis_context=analysis_context,
                            requirements=requirements,
                            plan=plan,
                            query_budget=query_budget,
                            user_context=user_context,
                            source_identity=source_identity,
                            preview_row_cap=preview_row_cap,
                            default_row_limit=default_row_limit,
                            require_attempt_lineage=require_attempt_lineage,
                            allow_verification_query=False,
                        )
                        return ver_out_obj, dt_out, ex_out
            except Exception as exc:  # noqa: BLE001
                logger.warning("Async budgeted verification query fallback failed cleanly: %s", exc)
    return verification, derived_tables, extra_artifacts








def _build_totals_verification_sql(ctx: AnalysisContext) -> str | None:
    if (
        len(ctx.metrics) != 1
        or ctx.period is None
        or ctx.period.start is None
        or ctx.period.end_exclusive is None
        or ctx.baseline is None
    ):
        return None
    m_id = ctx.metrics[0].metric_id
    semantic = get_semantic_metrics()
    mspec = semantic.get(m_id)
    if mspec is None or mspec.metric_id != "net_revenue":
        return None
    role_spec = TPCH_DATE_ROLES.get(ctx.date_role or "order_date")
    if role_spec is None:
        return None
    date_expr = f"{role_spec.table[0]}.{role_spec.column}"
    grain = (ctx.period.grain or ctx.baseline.grain or "").lower()
    if grain not in {"quarter", "month", "year"}:
        return None
    period_expr = (
        f"CASE WHEN {date_expr} >= DATE '{ctx.baseline.start.isoformat()}' "
        f"AND {date_expr} < DATE '{ctx.baseline.end_exclusive.isoformat()}' THEN 'baseline' "
        f"WHEN {date_expr} >= DATE '{ctx.period.start.isoformat()}' "
        f"AND {date_expr} < DATE '{ctx.period.end_exclusive.isoformat()}' THEN 'focal' "
        "ELSE 'other' END AS period"
    )
    col_alias = "period"

    extra_tables: list[str] = []
    where_clauses = [
        (
            f"(({date_expr} >= DATE '{ctx.baseline.start.isoformat()}' AND {date_expr} < DATE '{ctx.baseline.end_exclusive.isoformat()}') "
            f"OR ({date_expr} >= DATE '{ctx.period.start.isoformat()}' AND {date_expr} < DATE '{ctx.period.end_exclusive.isoformat()}'))"
        )
    ]
    for flt in ctx.filters:
        col_short = flt.column.split(".")[-1].lower()
        if col_short.startswith("c_") and "JOIN customer c" not in extra_tables:
            extra_tables.append("JOIN customer c ON o.o_custkey = c.c_custkey")
        elif col_short.startswith("n_"):
            if "JOIN customer c" not in extra_tables:
                extra_tables.append("JOIN customer c ON o.o_custkey = c.c_custkey")
            if "JOIN nation cn" not in extra_tables:
                extra_tables.append("JOIN nation cn ON c.c_nationkey = cn.n_nationkey")
        elif col_short.startswith("r_"):
            if "JOIN customer c" not in extra_tables:
                extra_tables.append("JOIN customer c ON o.o_custkey = c.c_custkey")
            if "JOIN nation cn" not in extra_tables:
                extra_tables.append("JOIN nation cn ON c.c_nationkey = cn.n_nationkey")
            if "JOIN region r" not in extra_tables:
                extra_tables.append("JOIN region r ON cn.n_regionkey = r.r_regionkey")
        elif col_short.startswith("s_") and "JOIN supplier s" not in extra_tables:
            extra_tables.append("JOIN supplier s ON l.l_suppkey = s.s_suppkey")
        elif not col_short.startswith(("l_", "o_")):
            return None

        op_low = (flt.operator or "eq").strip().lower()
        raw_vals = flt.values if flt.values else ([flt.value] if flt.value is not None else [])
        vals = [str(v) for v in raw_vals if v is not None and str(v) != ""]
        if not vals:
            return None
        if op_low == "eq":
            safe_val = vals[0].replace("'", "''")
            where_clauses.append(f"{col_short} = '{safe_val}'")
        elif op_low in {"neq", "not_eq", "!=", "<>"}:
            safe_val = vals[0].replace("'", "''")
            where_clauses.append(f"{col_short} <> '{safe_val}'")
        elif op_low == "in":
            q_vals = ", ".join("'" + v.replace("'", "''") + "'" for v in vals)
            where_clauses.append(f"{col_short} IN ({q_vals})")
        elif op_low in {"not_in", "notin"}:
            q_vals = ", ".join("'" + v.replace("'", "''") + "'" for v in vals)
            where_clauses.append(f"{col_short} NOT IN ({q_vals})")
        else:
            return None

    join_sql = "\n".join(extra_tables)
    where_sql = " AND ".join(where_clauses)
    return (
        f"SELECT {period_expr}, SUM(l.l_extendedprice * (1 - l.l_discount)) AS {m_id} "
        f"FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        f"{join_sql} WHERE {where_sql} GROUP BY {col_alias} ORDER BY {col_alias}"
    )


def select_verified_fact(
    facts: Sequence[VerifiedFact],
    *,
    metric_or_measure: str | None = None,
    selector: Mapping[str, Any] | None = None,
) -> tuple[VerifiedFact | None, str | None]:
    """Select an unambiguous VerifiedFact; reject empty or duplicate matches cleanly."""
    candidates = [
        f
        for f in facts
        if (metric_or_measure is None or f.metric_or_measure == metric_or_measure)
        and (
            not selector
            or all(f.entity_key.get(k) == v for k, v in selector.items())
        )
    ]
    if not candidates:
        return None, "selector_no_match"
    if len(candidates) > 1:
        return None, "selector_ambiguous_duplicate"
    return candidates[0], None
