from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from typing import Any

from src.models.analysis import (
    AnalysisContext,
    AnalysisVerification,
    RequirementVerdictRecord,
    ResponseType,
    VerifiedFact,
)
from src.models.artifacts import AnalysisPlan, EvidenceEvaluation, QueryArtifact

from .common import (
    _coerce_context,
    _coerce_requirements,
    _question_requests_next_checks,
)
from .metric_proofs import (
    _is_metric_alias,
)
from .narrative import _find_narrative_violations


def evaluate_completion(
    *,
    analysis_context: AnalysisContext | dict[str, Any] | None = None,
    requirements: Sequence[Any] | None = None,
    verification: AnalysisVerification | dict[str, Any] | None = None,
    plan: AnalysisPlan | None = None,
    artifacts: Sequence[QueryArtifact] = (),
    evaluation: EvidenceEvaluation | None = None,
    terminal_error_status: str | None = None,
    budget_stopped_reason: str | None = None,
    finalize_next_checks: bool = False,
) -> tuple[str, ResponseType, AnalysisVerification]:
    """Single deterministic completion gate mapping requirements + verification to (status, response_type)."""
    ctx = _coerce_context(analysis_context)
    reqs = _coerce_requirements(requirements, ctx)
    if isinstance(verification, AnalysisVerification):
        ver = verification.model_copy(deep=True)
    elif isinstance(verification, dict):
        ver = AnalysisVerification.model_validate(verification)
    else:
        ver = AnalysisVerification(
            context_hash=ctx.context_hash if ctx else None,
            planner_status=getattr(plan, "planner_status", None) if plan else None,
            planner_error=getattr(plan, "planner_error", None) if plan else None,
        )

    # Preserve safety / clarification / pending operational overrides
    if terminal_error_status == "SECURITY_BLOCKED":
        ver.overall_verdict = "blocked"
        ver.response_type = "blocked"
        return "SECURITY_BLOCKED", "blocked", ver
    if terminal_error_status == "CLARIFICATION_REQUIRED":
        ver.overall_verdict = "clarify"
        ver.response_type = "clarify"
        return "CLARIFICATION_REQUIRED", "clarify", ver

    valid_artifacts = [
        art
        for art in artifacts
        if art.status == "SUCCESS"
        and any(
            lin.task_id == art.task_id and lin.lineage_valid
            for lin in ver.artifact_lineage
        )
    ]
    if not valid_artifacts and not ver.artifact_lineage:
        valid_artifacts = [art for art in artifacts if art.status == "SUCCESS"]

    contradicted_codes = {
        f.code
        for f in ver.findings
        if f.proof_level == "proven_contradiction"
        and (f.stage != "narrative" or f.code == "UNRESOLVED_NARRATIVE_MISMATCH")
    }
    verified_facts = [f for f in ver.facts if f.verdict == "verified"]
    unverifiable_facts = [f for f in ver.facts if f.verdict == "unverifiable"]
    has_unverifiable_sql = (
        any(f.code == "SQL_SEMANTICS_UNVERIFIABLE" for f in ver.findings)
        or any(lin.is_legacy_untyped for lin in ver.artifact_lineage)
    )
    has_no_data = ver.no_data_valid or (
        bool(valid_artifacts)
        and all(len(a.data or []) == 0 for a in valid_artifacts)
        and not contradicted_codes
        and not has_unverifiable_sql
        and not unverifiable_facts
    )
    ver.no_data_valid = has_no_data

    # Operational failure with 0 valid evidence
    if (
        not valid_artifacts
        and not verified_facts
        and not ver.missing_sources
        and (terminal_error_status in {"ERROR", "FAILED", "EXECUTION_FAILED", "TIMEOUT"} or artifacts)
    ):
        ver.overall_verdict = "error"
        ver.response_type = "error"
        return (terminal_error_status or "FAILED"), "error", ver

    # All-missing-source turns (0 SQL, e.g., sales_target / promotion / return timestamp)
    missing_source_reqs = [
        r for r in reqs
        if (r.notes and r.notes.startswith("missing_source:")) or r.objective_kind == "missing_source"
    ]
    if (
        (ver.missing_sources or missing_source_reqs)
        and not valid_artifacts
        and not verified_facts
    ):
        verdicts: list[RequirementVerdictRecord] = []
        if reqs:
            for r in reqs:
                verdicts.append(
                    RequirementVerdictRecord(
                        requirement_id=r.requirement_id,
                        kind=r.objective_kind,
                        summary=r.description,
                        required=True,
                        verdict="unverifiable",
                        reason=r.description,
                        evidence_refs=[],
                        fact_refs=[],
                    )
                )
        else:
            for idx_ms, ms in enumerate(ver.missing_sources, start=1):
                verdicts.append(
                    RequirementVerdictRecord(
                        requirement_id=f"req_missing_{idx_ms}",
                        kind="missing_source",
                        summary=f"Nguồn dữ liệu {ms} không có trong TPC-H.",
                        required=True,
                        verdict="unverifiable",
                        reason=f"Kho TPC-H thiếu nguồn dữ liệu '{ms}'.",
                    )
                )
        ver.requirement_verdicts = verdicts
        ver.overall_verdict = "insufficient_data"
        ver.response_type = "insufficient_data"
        return "PARTIAL", "insufficient_data", ver

    # Build requirement verdict obligations from explicit reqs + implicit scope rules
    obligations: list[tuple[str, str, str]] = [
        (r.requirement_id, r.objective_kind, r.description) for r in reqs
    ]
    present_kinds = {k.lower() for _rid, k, _desc in obligations}
    if ctx is not None:
        if ctx.baseline is not None and not ({"baseline", "comparison"} & present_kinds):
            obligations.append(
                ("req_scope_baseline", "baseline", "Đối chiếu đầy đủ tổng kỳ gốc, kỳ trọng tâm, delta và % biến động.")
            )
        if ctx.baseline is not None and not ({"contribution", "breakdown"} & present_kinds):
            obligations.append(
                ("req_scope_contribution", "contribution", "Phân rã và đối soát đóng góp theo chiều nhóm.")
            )
        if ctx.dimensions and "breakdown" not in present_kinds and ctx.baseline is None:
            obligations.append(
                ("req_scope_breakdown", "breakdown", f"Phân nhóm theo {', '.join(ctx.dimensions)}.")
            )
        if (ctx.sort is not None or ctx.top_n is not None) and "ranking" not in present_kinds:
            obligations.append(
                ("req_scope_ranking", "ranking", "Xếp hạng chính xác theo thứ tự và top-N yêu cầu.")
            )
        if ctx.sample_floor is not None and "sample_floor" not in present_kinds:
            obligations.append(
                (
                    "req_scope_sample_floor",
                    "sample_floor",
                    f"Áp dụng đúng ngưỡng mẫu tối thiểu ({ctx.sample_floor.metric_or_column} >= {ctx.sample_floor.min_count}).",
                )
            )
        if (
            _question_requests_next_checks(ctx.original_question)
            and "next_checks" not in present_kinds
        ):
            obligations.append(
                ("req_scope_next_checks", "next_checks", "Nêu hướng kiểm tra tiếp theo gắn với kho dữ liệu và giới hạn.")
            )

    all_evidence_refs = [lin.artifact_key for lin in ver.artifact_lineage if lin.lineage_valid]
    verdicts_out: list[RequirementVerdictRecord] = []

    for req_id, kind, summary in obligations:
        kl = kind.lower()
        req_obj = next((r for r in reqs if r.requirement_id == req_id), None)
        if (req_obj and req_obj.notes and req_obj.notes.startswith("missing_source:")) or kl == "missing_source":
            verdicts_out.append(
                RequirementVerdictRecord(
                    requirement_id=req_id,
                    kind=kind,
                    summary=summary,
                    verdict="unverifiable",
                    reason=summary,
                )
            )
            continue

        if kl == "time_series":
            period = ctx.period if ctx else None
            grain = (ctx.time_grain or (period.grain if period else None)) if ctx else None
            metric_ids = list(req_obj.metric_refs) if req_obj else []
            expected: set[str] = set()
            if period and period.start and period.end_exclusive and grain:
                step = {"month": 1, "quarter": 3, "year": 12}[grain]
                cursor = date(period.start.year, ((period.start.month - 1) // step) * step + 1, 1)
                while cursor < period.end_exclusive and len(expected) < 1200:
                    if grain == "month":
                        expected.add(f"T{cursor.month}/{cursor.year}")
                    elif grain == "quarter":
                        expected.add(f"Q{(cursor.month - 1) // 3 + 1}/{cursor.year}")
                    else:
                        expected.add(str(cursor.year))
                    index = cursor.year * 12 + cursor.month - 1 + step
                    if index // 12 > 9999:
                        break
                    cursor = date(index // 12, index % 12 + 1, 1)
            unbounded = bool(period and period.kind == "all_available" and grain)
            complete = bool((expected or unbounded) and metric_ids)
            full_artifacts = {
                lin.artifact_key for lin in ver.artifact_lineage
                if lin.lineage_valid and not lin.is_sql_limited and not lin.is_truncated_at_cap
            }
            for mid in metric_ids:
                groups: dict[str, set[str | None]] = {}
                for fact in verified_facts:
                    if fact.metric_or_measure != mid and not _is_metric_alias(fact.metric_or_measure.lower(), mid):
                        continue
                    if unbounded and fact.artifact_key not in full_artifacts:
                        complete = False
                        continue
                    group = repr(sorted(fact.entity_key.items()))
                    groups.setdefault(group, set()).add(fact.period_label)
                if not groups or any(
                    (None in labels if unbounded else not expected <= labels)
                    for labels in groups.values()
                ):
                    complete = False
            verdicts_out.append(RequirementVerdictRecord(
                requirement_id=req_id, kind=kind, summary=summary,
                verdict="satisfied" if complete else "missing",
                reason="Đã xác minh đủ các kỳ yêu cầu." if complete else
                       "Thiếu bằng chứng cho một hoặc nhiều kỳ của chuỗi thời gian.",
                evidence_refs=all_evidence_refs,
                fact_refs=[f.fact_id for f in verified_facts if f.period_label in expected][:8],
            ))
            continue

        if kl in {"metric_value", "metric"}:
            req_metrics = (
                list(req_obj.metric_refs)
                if (req_obj is not None and req_obj.metric_refs)
                else ([m.metric_id for m in ctx.metrics] if ctx is not None else [])
            )
            single_ctx_metric = len(ctx.metrics) == 1 if ctx is not None else False
            metric_contra_codes = {
                "WRONG_METRIC_FORMULA",
                "MISSING_PERIOD_FILTER",
                "TAUTOLOGICAL_PREDICATE",
                "WRONG_DATE_ROLE",
                "WRONG_PERIOD_BOUNDS",
                "MISSING_SCOPE_FILTER",
                "CONTRADICTORY_SCOPE_FILTER",
                "WRONG_SCOPE_FILTER",
                "GRAIN_FANOUT_ORDER_COUNT",
                "INVALID_JOIN_KEY",
                "UNBOUNDED_CROSS_JOIN",
                "PARTSUPP_MISSING_COMPOSITE_JOIN",
                "INVENTORY_FANOUT_JOIN",
                "SELECTOR_AMBIGUOUS_DUPLICATE",
                "OVERLAPPING_PARTITION_GROUPS",
            }
            if has_no_data and not (contradicted_codes & metric_contra_codes):
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="satisfied",
                        reason="Truy vấn lọc hợp lệ không có dòng dữ liệu.",
                        evidence_refs=all_evidence_refs,
                        fact_refs=[],
                    )
                )
            elif contradicted_codes & metric_contra_codes or any(
                f.verdict == "contradicted"
                and (not req_metrics or any(f.metric_or_measure == m or (single_ctx_metric and f.metric_or_measure in {"baseline_total", "focal_total"}) for m in req_metrics))
                for f in ver.facts
            ):
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="contradicted",
                        reason="Truy vấn vi phạm công thức hoặc phạm vi chỉ số.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            elif req_metrics:
                def _facts_for_mid(
                    mid: str,
                    pool: Sequence[VerifiedFact],
                    single_ctx: bool = single_ctx_metric,
                ) -> list[VerifiedFact]:
                    return [
                        f
                        for f in pool
                        if f.metric_or_measure not in {"group_contribution", "pct_change"}
                        and (
                            f.metric_or_measure == mid
                            or _is_metric_alias(f.metric_or_measure.lower(), mid)
                            or (single_ctx and ctx is not None and ctx.metrics[0].metric_id == mid and f.metric_or_measure in {"baseline_total", "focal_total"})
                        )
                    ]

                verified_ids_all: list[str] = []
                unverif_mids: list[str] = []
                missing_mids: list[str] = []
                for mid in req_metrics:
                    vf_m = _facts_for_mid(mid, verified_facts)
                    uf_m = _facts_for_mid(mid, unverifiable_facts)
                    if vf_m:
                        verified_ids_all.extend(f.fact_id for f in vf_m)
                    elif uf_m or (has_unverifiable_sql and valid_artifacts):
                        unverif_mids.append(mid)
                    else:
                        missing_mids.append(mid)

                if not missing_mids and not unverif_mids and verified_ids_all:
                    verdicts_out.append(
                        RequirementVerdictRecord(
                            requirement_id=req_id,
                            kind=kind,
                            summary=summary,
                            verdict="satisfied",
                            reason=f"Đã xác minh đủ chỉ số ({', '.join(req_metrics)}) từ kết quả thực thi.",
                            evidence_refs=all_evidence_refs,
                            fact_refs=list(dict.fromkeys(verified_ids_all))[:8],
                        )
                    )
                elif unverif_mids and not missing_mids:
                    verdicts_out.append(
                        RequirementVerdictRecord(
                            requirement_id=req_id,
                            kind=kind,
                            summary=summary,
                            verdict="unverifiable",
                            reason=f"Không thể xác minh đầy đủ chỉ số {', '.join(unverif_mids)} (cấu trúc SQL phức tạp hoặc payload float legacy).",
                            evidence_refs=all_evidence_refs,
                        )
                    )
                elif missing_mids:
                    verdicts_out.append(
                        RequirementVerdictRecord(
                            requirement_id=req_id,
                            kind=kind,
                            summary=summary,
                            verdict="missing",
                            reason=f"Thiếu bằng chứng đã xác minh cho chỉ số: {', '.join(missing_mids)}.",
                            evidence_refs=all_evidence_refs,
                            fact_refs=list(dict.fromkeys(verified_ids_all))[:5],
                        )
                    )
                else:
                    verdicts_out.append(
                        RequirementVerdictRecord(
                            requirement_id=req_id,
                            kind=kind,
                            summary=summary,
                            verdict="unverifiable" if has_unverifiable_sql else "missing",
                            reason="Chưa có bằng chứng hợp lệ cho chỉ số yêu cầu.",
                        )
                    )
            else:
                metric_facts = [
                    f.fact_id
                    for f in verified_facts
                    if f.metric_or_measure not in {"group_contribution", "pct_change"}
                ]
                if metric_facts:
                    verdicts_out.append(
                        RequirementVerdictRecord(
                            requirement_id=req_id,
                            kind=kind,
                            summary=summary,
                            verdict="satisfied",
                            reason="Đã xác minh giá trị chỉ số từ kết quả thực thi.",
                            evidence_refs=all_evidence_refs,
                            fact_refs=metric_facts[:5],
                        )
                    )
                elif unverifiable_facts or has_unverifiable_sql:
                    verdicts_out.append(
                        RequirementVerdictRecord(
                            requirement_id=req_id,
                            kind=kind,
                            summary=summary,
                            verdict="unverifiable",
                            reason="Chỉ số không thể xác minh đầy đủ.",
                            evidence_refs=all_evidence_refs,
                        )
                    )
                else:
                    verdicts_out.append(
                        RequirementVerdictRecord(
                            requirement_id=req_id,
                            kind=kind,
                            summary=summary,
                            verdict="missing",
                            reason="Chưa có bằng chứng hợp lệ cho chỉ số yêu cầu.",
                        )
                    )

        elif kl in {"baseline", "comparison"}:
            has_base = any(f.metric_or_measure == "baseline_total" and f.verdict == "verified" for f in ver.facts)
            has_focal = any(f.metric_or_measure == "focal_total" and f.verdict == "verified" for f in ver.facts)
            has_delta = any(f.metric_or_measure == "total_delta" and f.verdict == "verified" for f in ver.facts)
            has_pct = any(f.metric_or_measure == "pct_change" and (f.verdict == "verified" or f.is_undefined) for f in ver.facts)
            if "TOTALS_CONTRIBUTION_MISMATCH" in contradicted_codes or "BASELINE_COHORT_MISMATCH" in contradicted_codes or "OVERLAPPING_PARTITION_GROUPS" in contradicted_codes:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="contradicted",
                        reason="Tổng hai kỳ không khớp đối chiếu, phân nhóm chồng lắp hoặc hai kỳ khác tập nền.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            elif has_base and has_focal and has_delta and has_pct and (ver.totals_reconciled is not False):
                bf_ids = [
                    f.fact_id
                    for f in ver.facts
                    if f.metric_or_measure in {"baseline_total", "focal_total", "total_delta", "pct_change"}
                ]
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="satisfied",
                        reason="Đã đối soát đầy đủ tổng kỳ gốc, kỳ trọng tâm, delta và % biến động.",
                        evidence_refs=all_evidence_refs,
                        fact_refs=bf_ids,
                    )
                )
            elif any(f.metric_or_measure in {"baseline_total", "focal_total"} and f.verdict == "unverifiable" for f in ver.facts) or (
                ver.artifact_lineage and any(not lin.can_derive_total and lin.rollup_blocked_reason in {"legacy_untyped_float", "pre_execution_unverifiable"} for lin in ver.artifact_lineage)
            ):
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="unverifiable",
                        reason="Không thể xác minh tổng hai kỳ từ payload float legacy.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            else:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="missing",
                        reason="Thiếu bảng tổng hai kỳ đã xác minh hoặc không chứng minh được rollup.",
                        evidence_refs=all_evidence_refs,
                    )
                )

        elif kl in {"contribution", "breakdown", "diagnostic", "root_cause"}:
            contrib_facts = [
                f.fact_id
                for f in verified_facts
                if f.metric_or_measure in {"group_contribution", "group_delta"} or bool(f.entity_key)
            ]
            bd_contra_codes = {
                "TOTALS_CONTRIBUTION_MISMATCH",
                "ROW_DELTA_MISMATCH",
                "OVERLAPPING_PARTITION_GROUPS",
                "WRONG_METRIC_FORMULA",
                "MISSING_PERIOD_FILTER",
                "TAUTOLOGICAL_PREDICATE",
                "WRONG_DATE_ROLE",
                "WRONG_PERIOD_BOUNDS",
                "MISSING_SCOPE_FILTER",
                "CONTRADICTORY_SCOPE_FILTER",
                "WRONG_SCOPE_FILTER",
                "INVALID_JOIN_KEY",
                "UNBOUNDED_CROSS_JOIN",
                "PARTSUPP_MISSING_COMPOSITE_JOIN",
                "INVENTORY_FANOUT_JOIN",
                "UNRESOLVED_NARRATIVE_MISMATCH",
            }
            required_proof = {
                "order_value_decomposition": "verified_order_value_decomposition",
                "late_line_contribution": "verified_late_line_contribution",
            }.get(req_obj.notes if req_obj else None)
            if (
                required_proof and not contradicted_codes & bd_contra_codes
                and not any(f.proof_method == required_proof for f in verified_facts)
            ):
                verdicts_out.append(RequirementVerdictRecord(
                    requirement_id=req_id, kind=kind, summary=summary, verdict="missing",
                    reason="Thiếu bằng chứng đối soát đầy đủ cho các thành phần của hai kỳ.",
                    evidence_refs=all_evidence_refs,
                ))
                continue
            if contradicted_codes & bd_contra_codes:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="contradicted",
                        reason="Tổng đóng góp các nhóm không khớp hoặc truy vấn phân rã vi phạm công thức/phạm vi.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            elif has_no_data:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="satisfied",
                        reason="Không có bản ghi thỏa phạm vi lọc để phân rã.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            elif (
                (ctx and ctx.baseline is not None and ver.contributions_reconciled and contrib_facts)
                or ((ctx is None or ctx.baseline is None) and (contrib_facts or verified_facts))
            ):
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="satisfied",
                        reason="Đã xác minh bảng phân rã và đóng góp của từng nhóm.",
                        evidence_refs=all_evidence_refs,
                        fact_refs=contrib_facts[:5],
                    )
                )
            elif any(f.metric_or_measure in {"group_contribution", "group_delta"} and f.verdict == "unverifiable" for f in ver.facts):
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="unverifiable",
                        reason="Có dữ liệu phân rã nhưng không đủ căn cứ định kiểu/lineage để xác minh đóng góp.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            else:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="missing",
                        reason="Chưa có bằng chứng phân rã hoặc chưa đối soát tổng đóng góp.",
                        evidence_refs=all_evidence_refs,
                    )
                )

        elif kl == "ranking":
            has_complete_cov = any(lin.lineage_valid and lin.complete_ranking_coverage for lin in ver.artifact_lineage)
            if (
                "RANKING_ORDER_MISMATCH" in contradicted_codes
                or "RANKING_ROUNDED_EXPRESSION" in contradicted_codes
                or "WRONG_SORT_DIRECTION" in contradicted_codes
                or "WRONG_SORT_METRIC" in contradicted_codes
                or "MISSING_SORT_ORDER" in contradicted_codes
                or "WRONG_TOP_N_LIMIT" in contradicted_codes
                or "UNREQUESTED_SQL_LIMIT" in contradicted_codes
            ):
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="contradicted",
                        reason="Thứ hạng hoặc phạm vi cắt top không khớp dữ liệu chưa làm tròn.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            elif has_no_data or (has_complete_cov and bool(verified_facts)):
                rank_fids = [f.fact_id for f in verified_facts if f.rank is not None][:5]
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="satisfied",
                        reason="Đã xác minh thứ hạng trên tập đầy đủ không bị cắt xén.",
                        evidence_refs=all_evidence_refs,
                        fact_refs=rank_fids,
                    )
                )
            else:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="missing" if (not valid_artifacts and not has_unverifiable_sql) else "unverifiable",
                        reason="Không xác minh được xếp hạng đầy đủ (cấu trúc SQL phức tạp, thiếu coverage hoặc bị giới hạn dòng).",
                        evidence_refs=all_evidence_refs,
                    )
                )

        elif kl == "numerator_denominator":
            has_nd = any(f.numerator is not None and f.denominator is not None and (f.verdict == "verified" or f.is_undefined) for f in ver.facts)
            if "RATE_ARITHMETIC_MISMATCH" in contradicted_codes or "COALESCED_ZERO_RATIO" in contradicted_codes:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="contradicted",
                        reason="Tỷ lệ không khớp tử số/mẫu số hoặc biến mẫu số 0 thành 0%.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            elif has_nd or has_no_data:
                nd_fids = [f.fact_id for f in ver.facts if f.numerator is not None and f.denominator is not None][:5]
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="satisfied",
                        reason="Đã xác minh tử số, mẫu số và tỷ lệ.",
                        evidence_refs=all_evidence_refs,
                        fact_refs=nd_fids,
                    )
                )
            else:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="missing",
                        reason="Thiếu cột tử số và mẫu số tường minh.",
                        evidence_refs=all_evidence_refs,
                    )
                )

        elif kl == "sample_floor":
            if "SAMPLE_FLOOR_VIOLATED" in contradicted_codes or "MISSING_SAMPLE_FLOOR" in contradicted_codes or "WRONG_SAMPLE_FLOOR" in contradicted_codes:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="contradicted",
                        reason="Dữ liệu hoặc SQL vi phạm điều kiện ngưỡng mẫu tối thiểu.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            elif (has_unverifiable_sql or unverifiable_facts) and not verified_facts:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="unverifiable",
                        reason="Không đủ căn cứ xác minh ngưỡng mẫu trên truy vấn phức tạp/unverifiable.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            elif valid_artifacts and (verified_facts or has_no_data):
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="satisfied",
                        reason="Mọi nhóm trả về đều đạt ngưỡng mẫu tối thiểu.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            else:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="missing",
                        reason="Chưa có dữ liệu kiểm tra ngưỡng mẫu.",
                    )
                )

        elif kl == "limitation":
            verdicts_out.append(RequirementVerdictRecord(
                requirement_id=req_id, kind=kind, summary=summary,
                verdict="satisfied" if ver.limitations else "missing",
                reason="Đã ghi nhận giới hạn phân tích." if ver.limitations else
                       "Chưa ghi nhận giới hạn phân tích.",
            ))

        elif kl == "next_checks":
            if finalize_next_checks:
                nc_num_bad, nc_rank_bad = _find_narrative_violations(
                    [("next_check", idx, nc) for idx, nc in enumerate(ver.next_checks or [])],
                    ver,
                    ctx,
                )
                if nc_num_bad or nc_rank_bad or "UNRESOLVED_NARRATIVE_MISMATCH" in contradicted_codes:
                    verdicts_out.append(
                        RequirementVerdictRecord(
                            requirement_id=req_id,
                            kind=kind,
                            summary=summary,
                            verdict="contradicted",
                            reason="Hướng kiểm tra tiếp theo chứa khuyến nghị định lượng hoặc thứ hạng thiếu bằng chứng.",
                        )
                    )
                elif len(ver.next_checks) >= 2 or (len(ver.next_checks) >= 1 and ver.limitations):
                    verdicts_out.append(
                        RequirementVerdictRecord(
                            requirement_id=req_id,
                            kind=kind,
                            summary=summary,
                            verdict="satisfied",
                            reason="Đã tổng hợp các hướng kiểm tra tiếp theo gắn với dữ liệu và giới hạn.",
                        )
                    )
                else:
                    verdicts_out.append(
                        RequirementVerdictRecord(
                            requirement_id=req_id,
                            kind=kind,
                            summary=summary,
                            verdict="missing",
                            reason="Thiếu mục hướng kiểm tra tiếp theo cụ thể theo yêu cầu.",
                        )
                    )
            else:
                # Pre-synthesis pass: do not trigger SQL replan for prose next_checks; presentation will synthesize
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="satisfied" if len(ver.next_checks) >= 1 else "missing",
                        reason="Đợi bước tổng hợp hoàn thiện hướng kiểm tra tiếp theo.",
                    )
                )

        else:
            # Generic / limitation objectives: satisfied when valid verified facts exist (unless contradicted)
            if contradicted_codes:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="contradicted",
                        reason="Tồn tại mâu thuẫn kiểm chứng trên bằng chứng thu thập được.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            elif verified_facts or has_no_data or (ctx is None and valid_artifacts):
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="satisfied",
                        reason="Đã có bằng chứng hợp lệ và ghi nhận giới hạn phạm vi.",
                        evidence_refs=all_evidence_refs,
                        fact_refs=[f.fact_id for f in verified_facts[:3]],
                    )
                )
            elif unverifiable_facts or has_unverifiable_sql:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="unverifiable",
                        reason="Bằng chứng chưa thể xác minh tự động.",
                        evidence_refs=all_evidence_refs,
                    )
                )
            else:
                verdicts_out.append(
                    RequirementVerdictRecord(
                        requirement_id=req_id,
                        kind=kind,
                        summary=summary,
                        verdict="missing",
                        reason="Chưa có bằng chứng cho yêu cầu này.",
                    )
                )

    ver.requirement_verdicts = verdicts_out

    # Determine final operational status & response_type
    has_incomplete_plan_tasks = bool(
        plan and any(t.status in {"SKIPPED", "FAILED", "PLANNED"} for t in plan.tasks)
    )
    eval_incomplete = evaluation is not None and not evaluation.has_enough_evidence
    unmet = [
        rv
        for rv in verdicts_out
        if rv.required and rv.verdict != "satisfied" and (finalize_next_checks or rv.kind != "next_checks")
    ]

    if ver.missing_sources and not verified_facts and not valid_artifacts:
        ver.overall_verdict = "insufficient_data"
        ver.response_type = "insufficient_data"
        return "PARTIAL", "insufficient_data", ver

    if (
        not obligations
        and not contradicted_codes
        and not budget_stopped_reason
        and not has_incomplete_plan_tasks
        and not eval_incomplete
        and valid_artifacts
    ):
        # Legacy graph unit tests without AnalysisContext/requirements
        ver.overall_verdict = "no_data" if has_no_data else "verified"
        ver.response_type = "answer"
        return "COMPLETED", "answer", ver

    if (
        not unmet
        and not contradicted_codes
        and not budget_stopped_reason
        and not has_incomplete_plan_tasks
        and not eval_incomplete
        and (verified_facts or has_no_data or (ctx is None and valid_artifacts))
    ):
        ver.overall_verdict = "no_data" if has_no_data else "verified"
        ver.response_type = "answer"
        return "COMPLETED", "answer", ver

    # Anything else with valid execution or partial results -> PARTIAL (never COMPLETED merely because SQL succeeded!)
    if any(rv.verdict == "contradicted" for rv in verdicts_out) or contradicted_codes:
        ver.overall_verdict = "contradicted" if not verified_facts else "partial"
    elif (unverifiable_facts or has_unverifiable_sql) and not verified_facts:
        ver.overall_verdict = "unverifiable"
    elif verified_facts or valid_artifacts:
        ver.overall_verdict = "partial"
    else:
        ver.overall_verdict = "partial"
    ver.response_type = "partial"
    return "PARTIAL", "partial", ver
