"""Build a small, validated scope record for one conversation turn."""

from __future__ import annotations

from datetime import date
from typing import Any

from src.agents.analytics.comparison_period import previous_calendar_period
from src.models.artifacts import InputPreflightEvaluation


class ComparisonResolutionError(ValueError):
    """The selected comparison period cannot be derived safely."""


class ContextResolutionClarificationError(ValueError):
    """A referenced conversation turn is absent or incomplete."""


def _calendar_comparison(
    start_text: str | None, end_text: str | None, grain: str | None
) -> tuple[dict[str, Any], str]:
    try:
        if not (start_text and end_text and grain):
            raise ValueError("Missing focal period")
        start = date.fromisoformat(start_text)
        end = date.fromisoformat(end_text)
        previous_start, previous_end = previous_calendar_period(start, end, grain)
    except ValueError as exc:
        raise ComparisonResolutionError from exc
    assumption = (
        "Kỳ đối chiếu giả định: "
        f"{previous_start.isoformat()} đến trước {previous_end.isoformat()}."
    )
    return (
        {
            "kind": "previous_period",
            "source": "derived",
            "focal_start": start.isoformat(),
            "focal_end_exclusive": end.isoformat(),
            "grain": grain,
            "comparison_start": previous_start.isoformat(),
            "comparison_end_exclusive": previous_end.isoformat(),
        },
        assumption,
    )


def build_turn_resolution(
    question: str,
    evaluation: InputPreflightEvaluation | None,
    conversation_history: list[dict[str, Any]] | None = None,
    clarification_context: tuple[str, str] | None = None,
    clarification_turn_id: str | None = None,
) -> tuple[str, dict[str, Any]]:
    """Resolve only backend-approved source turns and calendar comparison ranges."""
    history = conversation_history or []
    if len(question) > 12_000:
        raise ValueError("The current question exceeds the resolution size limit")
    history_by_id = {item["turn_id"]: item for item in history}
    cited_ids = list(dict.fromkeys(evaluation.source_turn_ids if evaluation else []))
    allowed_ids = set(history_by_id)
    if clarification_context and clarification_turn_id:
        allowed_ids.add(clarification_turn_id)
    if not set(cited_ids).issubset(allowed_ids):
        raise ContextResolutionClarificationError(
            "Referenced conversation turn is unavailable"
        )
    if any(
        history_by_id[item].get("incomplete")
        for item in cited_ids
        if item in history_by_id
    ):
        raise ContextResolutionClarificationError(
            "Referenced conversation turn is incomplete"
        )

    source_ids = [item for item in cited_ids if item in history_by_id]
    uses_pending_clarification = bool(
        clarification_turn_id and clarification_turn_id in cited_ids
    )
    uses_context = bool(source_ids or uses_pending_clarification)
    resolved = (
        evaluation.resolved_question.strip()
        if uses_context and evaluation and evaluation.resolved_question
        else question
    )
    if uses_context and (
        not evaluation or not evaluation.resolved_question or not resolved
    ):
        raise ContextResolutionClarificationError("Conversation resolution is missing")
    if len(resolved) > 12_000 or len(source_ids) > 12:
        raise ValueError("Conversation resolution exceeds the supported size")

    origins = [history_by_id[item].get("resolution_origin") for item in source_ids]
    inherited_modes = {
        history_by_id[item].get("analysis_mode")
        for item in source_ids
        if history_by_id[item].get("analysis_mode") in {"DIRECT", "MULTI_STEP"}
    }
    if evaluation and evaluation.analysis_mode:
        analysis_mode = evaluation.analysis_mode
    elif len(inherited_modes) == 1:
        analysis_mode = inherited_modes.pop()
    elif len(inherited_modes) > 1:
        raise ContextResolutionClarificationError(
            "Referenced turns have different analysis modes"
        )
    else:
        analysis_mode = None

    inherited_comparisons = [
        history_by_id[item].get("comparison")
        for item in source_ids
        if isinstance(history_by_id[item].get("comparison"), dict)
        and history_by_id[item]["comparison"].get("kind") == "previous_period"
    ]

    assumptions: list[str] = []
    comparison: dict[str, Any] | None = None
    if evaluation and evaluation.comparison_kind == "explicit":
        comparison = {"kind": "explicit", "source": "user"}
    elif evaluation and evaluation.comparison_kind == "previous_period":
        prior_comparisons = list(
            {str(item): item for item in inherited_comparisons}.values()
        )
        comparison, assumption = _calendar_comparison(
            evaluation.focal_start,
            evaluation.focal_end_exclusive,
            evaluation.focal_grain,
        )
        changed_focal = any(
            (
                item.get("focal_start"),
                item.get("focal_end_exclusive"),
                item.get("grain"),
            )
            != (
                comparison["focal_start"],
                comparison["focal_end_exclusive"],
                comparison["grain"],
            )
            for item in prior_comparisons
        )
        if changed_focal:
            for turn_id in source_ids:
                item = history_by_id[turn_id]
                if item.get("comparison") in prior_comparisons:
                    for old_assumption in item.get("assumptions", []):
                        if old_assumption in resolved:
                            resolved = resolved.replace(old_assumption, "").strip()
        if assumption not in resolved:
            resolved = f"{resolved}\n{assumption}"
        if changed_focal:
            resolved = (
                f"{resolved}\nKỳ đối chiếu trước đã được thay thế; chỉ dùng "
                "cặp kỳ đã chuẩn hóa mới nêu trên."
            )
        assumptions.append(assumption)

    origin = (
        "inferred_legacy"
        if "inferred_legacy" in origins
        else "persisted"
        if uses_context
        else "standalone"
    )
    resolution = {
        "schema_version": 1,
        "original_question": question,
        "resolved_question": resolved,
        "source_turn_ids": source_ids,
        "resolution_origin": origin,
        "analysis_mode": analysis_mode,
        "assumptions": assumptions,
        "comparison": comparison,
    }
    if uses_pending_clarification:
        resolution["clarification_turn_id"] = clarification_turn_id
    return resolved, resolution
