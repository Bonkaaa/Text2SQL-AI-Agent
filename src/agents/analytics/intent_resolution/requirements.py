"""Analysis requirement construction from normalized scope."""

from __future__ import annotations

from src.agents.analytics.intent_resolution._common import _ResolutionError
from src.agents.analytics.intent_resolution.metrics import (
    _match_scope_metric_id,
    _resolve_metric_draft,
)
from src.models.analysis import (
    AnalysisIntentDraft,
    AnalysisRequirement,
    MetricDraft,
    ResolvedBaseline,
    ResolvedMetricRef,
    ResolvedPeriod,
    ResolverCatalog,
)


def _build_requirements(
    draft: AnalysisIntentDraft,
    metrics: list[ResolvedMetricRef],
    dimensions: list[str],
    period: ResolvedPeriod | None,
    baseline: ResolvedBaseline | None,
    catalog: ResolverCatalog,
    *,
    time_grain: str | None = None,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> list[AnalysisRequirement]:
    scope_refs: list[str] = []
    if period is not None:
        scope_refs.append("period")
    if baseline is not None:
        scope_refs.append("baseline")
    if dimensions:
        scope_refs.append("dimensions")
    if time_grain:
        scope_refs.append("time_grain")
    metric_ids = [m.metric_id for m in metrics]
    active_metric_ids = set(metric_ids)

    if not draft.objectives and not time_grain:
        if not metrics:
            return []
        return [
            AnalysisRequirement(
                requirement_id="req_1",
                objective_kind="metric_value",
                description=f"Compute {', '.join(metric_ids)} for normalized scope",
                metric_refs=metric_ids,
                scope_refs=scope_refs,
                evidence_status="missing",
            )
        ]

    requirements: list[AnalysisRequirement] = []
    objectives = list(draft.objectives)
    if time_grain and not any(obj.kind == "time_series" for obj in objectives):
        from src.models.analysis import ObjectiveDraft

        objectives.append(ObjectiveDraft(
            kind="time_series", description=f"Tính chỉ số theo từng {time_grain} của vai trò ngày đã xác định."
        ))
    for index, obj in enumerate(objectives, start=1):
        if not obj.metric_refs:
            canonical_refs = list(metric_ids)
        else:
            canonical_refs = []
            for raw_ref in obj.metric_refs:
                token = raw_ref.strip() if isinstance(raw_ref, str) else ""
                if not token:
                    raise _ResolutionError(
                        "invalid_draft",
                        "Objective metric_refs entries must not be blank",
                    )
                matched = _match_scope_metric_id(
                    token,
                    metrics,
                    catalog,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                )
                if matched is None:
                    resolved_cat, _ = _resolve_metric_draft(
                        MetricDraft(metric_ref=token),
                        catalog,
                        allowed_tables=allowed_tables,
                        denied_columns=denied_columns,
                    )
                    if resolved_cat.metric_id not in active_metric_ids:
                        raise _ResolutionError(
                            "invalid_draft",
                            f"Objective metric_ref '{raw_ref}' ('{resolved_cat.metric_id}') is not in resolved scope metrics",
                        )
                    matched = resolved_cat.metric_id
                canonical_refs.append(matched)
            canonical_refs = list(dict.fromkeys(canonical_refs))
        requirements.append(
            AnalysisRequirement(
                requirement_id=f"req_{index}",
                objective_kind=obj.kind,
                description=obj.description,
                metric_refs=canonical_refs,
                scope_refs=list(scope_refs),
                evidence_status="missing",
            )
        )
    return requirements
