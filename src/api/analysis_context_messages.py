"""Decode persisted conversation messages into scope state and turn metadata."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any
from uuid import UUID

from pydantic import ValidationError

from src.database.models import Message
from src.models.analysis import AnalysisContext, AnalysisIntentDraft

REUSABLE_SCOPE_STATUSES = frozenset({"COMPLETED", "SUCCESS", "PARTIAL"})

TERMINAL_NON_REUSABLE_STATUSES = frozenset(
    {"ERROR", "FAILED", "SECURITY_BLOCKED", "CANCELLED", "EXPIRED"}
)


def normalize_requested_reference(ref: UUID | str | None) -> str | None:
    """Normalize omitted or null `reference_turn_id` values to `None`."""
    if ref is None:
        return None
    text = str(ref).strip().lower()
    return text or None


def build_turn_request_fingerprint(
    question: str,
    requested_reference_turn_id: UUID | str | None,
    requested_reference_analysis_id: str | None = None,
) -> dict[str, Any]:
    """Canonical idempotency fingerprint for `(session_id, turn_id)`."""
    return {
        "schema_version": 1,
        "question": question,
        "requested_reference_turn_id": normalize_requested_reference(
            requested_reference_turn_id
        ),
        "requested_reference_analysis_id": normalize_requested_reference(
            requested_reference_analysis_id
        ),
    }


def extract_stored_requested_reference(
    user_meta: dict[str, Any] | None,
    assistant_meta: dict[str, Any] | None,
) -> str | None:
    """Extract persisted `requested_reference_turn_id`, normalizing legacy turns to `None`."""
    for container in (assistant_meta, user_meta):
        if not isinstance(container, dict):
            continue
        fp = container.get("_request_fingerprint")
        if isinstance(fp, dict) and "requested_reference_turn_id" in fp:
            return normalize_requested_reference(fp.get("requested_reference_turn_id"))
        if "requested_reference_turn_id" in container:
            return normalize_requested_reference(
                container.get("requested_reference_turn_id")
            )
        nested = container.get("metadata")
        if isinstance(nested, dict) and "requested_reference_turn_id" in nested:
            return normalize_requested_reference(
                nested.get("requested_reference_turn_id")
            )
    return None


def matches_turn_request_fingerprint(
    user_msg: Message | None,
    assistant_msg: Message | None,
    *,
    question: str,
    requested_reference_turn_id: UUID | str | None,
    requested_reference_analysis_id: str | None = None,
) -> bool:
    """Verify `(question, requested_reference_turn_id)` against stored turn rows."""
    if user_msg is None or user_msg.content != question:
        return False
    stored_ref = extract_stored_requested_reference(
        user_msg.metadata_json,
        assistant_msg.metadata_json if assistant_msg is not None else None,
    )
    stored_analysis_ref = None
    for container in (
        assistant_msg.metadata_json if assistant_msg is not None else None,
        user_msg.metadata_json,
    ):
        if not isinstance(container, dict):
            continue
        fingerprint = container.get("_request_fingerprint")
        if isinstance(fingerprint, dict) and "requested_reference_analysis_id" in fingerprint:
            stored_analysis_ref = normalize_requested_reference(
                fingerprint.get("requested_reference_analysis_id")
            )
            break
        if "requested_reference_analysis_id" in container:
            stored_analysis_ref = normalize_requested_reference(
                container.get("requested_reference_analysis_id")
            )
            break
    return (
        stored_ref == normalize_requested_reference(requested_reference_turn_id)
        and stored_analysis_ref
        == normalize_requested_reference(requested_reference_analysis_id)
    )


def _extract_raw_analysis_context(
    metadata: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not isinstance(metadata, dict):
        return None
    top = metadata.get("analysis_context")
    if isinstance(top, dict):
        return top
    nested = metadata.get("metadata")
    if isinstance(nested, dict) and isinstance(nested.get("analysis_context"), dict):
        return nested["analysis_context"]
    return None


def _extract_resolved_reference_id(
    metadata: dict[str, Any] | None,
    ctx: AnalysisContext,
) -> str | None:
    if isinstance(metadata, dict):
        for container in (metadata, metadata.get("metadata")):
            if isinstance(container, dict):
                raw = container.get("resolved_reference_turn_id")
                if isinstance(raw, str) and raw.strip():
                    return raw.strip().lower()
    if ctx.reference_turn_id and ctx.reference_turn_id.strip():
        return ctx.reference_turn_id.strip().lower()
    return None


def summarize_context_for_llm(
    turn_id: str,
    question: str,
    ctx: AnalysisContext,
) -> dict[str, Any]:
    """Create a compact, untrusted-data summary of a verified scope for Tier 2 drafting."""
    period_summary: str | None = None
    if ctx.period is not None:
        if ctx.period.kind == "all_available":
            period_summary = "all_available"
        elif ctx.period.start and ctx.period.end_exclusive:
            period_summary = f"{ctx.period.start.isoformat()}..{ctx.period.end_exclusive.isoformat()}"
    baseline_summary: str | None = None
    if ctx.baseline is not None:
        baseline_summary = f"{ctx.baseline.kind}:{ctx.baseline.start.isoformat()}..{ctx.baseline.end_exclusive.isoformat()}"
    return {
        "turn_id": turn_id,
        "question": question[:300],
        "metrics": [m.metric_id for m in ctx.metrics],
        "period": period_summary,
        "baseline": baseline_summary,
        "date_role": ctx.date_role,
        "dimensions": list(ctx.dimensions),
        "filters": [
            {
                "column": flt.column,
                "operator": flt.operator,
                "value": flt.value,
                "values": list(flt.values),
            }
            for flt in ctx.filters
        ],
        "sort": (
            {
                "by": ctx.sort.by,
                "direction": ctx.sort.direction,
                "tie_breaker": ctx.sort.tie_breaker,
            }
            if ctx.sort is not None
            else None
        ),
        "top_n": ctx.top_n,
    }


@dataclass(frozen=True)
class ScopeHeadCandidate:
    turn_id: str
    question: str
    status: str
    resolved_reference_turn_id: str | None
    analysis_context: AnalysisContext
    summary_for_llm: dict[str, Any]


@dataclass(frozen=True)
class PendingClarificationState:
    turn_id: str
    original_question: str
    clarification_question: str
    draft: AnalysisIntentDraft | None
    missing_fields: list[str] = field(default_factory=list)
    base_reference_turn_id: str | None = None
    business_reference_date: date | None = None
    analytics_timezone: str = "UTC"


@dataclass
class ConversationScopeState:
    eligible_heads: list[ScopeHeadCandidate] = field(default_factory=list)
    all_reusable_turns: dict[str, ScopeHeadCandidate] = field(default_factory=dict)
    legacy_unverified_turn_ids: set[str] = field(default_factory=set)
    pending_clarification: PendingClarificationState | None = None
    has_any_prior_turns: bool = False
    implicit_scope_blocked: bool = False
    reference_analysis_id: str | None = None
    reference_analysis_context: AnalysisContext | None = None


def extract_scope_state_from_messages(
    messages: list[Message],
) -> ConversationScopeState:
    """Build pure chain-head and pending-clarification state from ordered conversation messages."""
    by_turn: dict[str, dict[str, Message]] = {}
    turn_order: list[str] = []
    for msg in messages:
        if not msg.turn_id:
            continue
        tid = str(msg.turn_id).lower()
        if tid not in by_turn:
            by_turn[tid] = {}
            turn_order.append(tid)
        by_turn[tid][msg.sender] = msg

    all_reusable: dict[str, ScopeHeadCandidate] = {}
    legacy_ids: set[str] = set()
    superseded: set[str] = set()
    latest_terminal_assistant: tuple[str, Message, Message | None] | None = None
    implicit_scope_blocked = False

    for tid in turn_order:
        pair = by_turn[tid]
        asst = pair.get("assistant")
        user_msg = pair.get("user")
        if asst is None:
            continue
        if asst.status not in {"RUNNING", "PROCESSING_APPROVAL"}:
            latest_terminal_assistant = (tid, asst, user_msg)
        if asst.status in TERMINAL_NON_REUSABLE_STATUSES:
            implicit_scope_blocked = True
        if asst.status not in REUSABLE_SCOPE_STATUSES:
            continue

        meta = asst.metadata_json or {}
        raw_ctx = _extract_raw_analysis_context(meta)
        if raw_ctx is None:
            legacy_ids.add(tid)
            continue
        try:
            ctx = AnalysisContext.model_validate(raw_ctx)
        except ValidationError:
            legacy_ids.add(tid)
            continue

        resolved_ref = _extract_resolved_reference_id(meta, ctx)
        q_text = user_msg.content if user_msg is not None else ctx.original_question
        candidate = ScopeHeadCandidate(
            turn_id=tid,
            question=q_text,
            status=asst.status,
            resolved_reference_turn_id=resolved_ref,
            analysis_context=ctx,
            summary_for_llm=summarize_context_for_llm(tid, q_text, ctx),
        )
        all_reusable[tid] = candidate
        implicit_scope_blocked = False
        if resolved_ref is not None and resolved_ref in all_reusable:
            superseded.add(resolved_ref)

    eligible_heads = [
        cand for tid, cand in all_reusable.items() if tid not in superseded
    ]

    pending_clarification: PendingClarificationState | None = None
    if latest_terminal_assistant is not None:
        p_tid, p_asst, p_user = latest_terminal_assistant
        p_meta = p_asst.metadata_json or {}
        if p_asst.status == "CLARIFICATION_REQUIRED" and not p_meta.get(
            "_clarification_questions_truncated"
        ):
            raw_pc = p_meta.get("_pending_clarification")
            parsed_draft: AnalysisIntentDraft | None = None
            missing_fields: list[str] = []
            base_ref: str | None = None
            biz_date: date | None = None
            biz_tz = "UTC"
            orig_q = (
                p_user.content
                if p_user is not None
                else str(p_meta.get("question") or "")
            )
            clarify_q = str(
                p_meta.get("clarification_question") or p_asst.content or ""
            )
            if isinstance(raw_pc, dict):
                if isinstance(raw_pc.get("draft"), dict):
                    try:
                        parsed_draft = AnalysisIntentDraft.model_validate(
                            raw_pc["draft"]
                        )
                    except ValidationError:
                        parsed_draft = None
                missing_fields = [
                    str(item)
                    for item in (raw_pc.get("missing_fields") or [])
                    if isinstance(item, str)
                ]
                raw_base_ref = raw_pc.get("base_reference_turn_id")
                base_ref = (
                    str(raw_base_ref).lower()
                    if isinstance(raw_base_ref, str) and raw_base_ref.strip()
                    else None
                )
                raw_date = raw_pc.get("business_reference_date")
                if isinstance(raw_date, str) and raw_date.strip():
                    try:
                        biz_date = date.fromisoformat(raw_date.strip())
                    except ValueError:
                        biz_date = None
                if isinstance(raw_pc.get("analytics_timezone"), str):
                    biz_tz = raw_pc["analytics_timezone"]
                if (
                    isinstance(raw_pc.get("original_question"), str)
                    and raw_pc["original_question"]
                ):
                    orig_q = raw_pc["original_question"]
                if (
                    isinstance(raw_pc.get("clarification_question"), str)
                    and raw_pc["clarification_question"]
                ):
                    clarify_q = raw_pc["clarification_question"]
            pending_clarification = PendingClarificationState(
                turn_id=p_tid,
                original_question=orig_q,
                clarification_question=clarify_q,
                draft=parsed_draft,
                missing_fields=missing_fields,
                base_reference_turn_id=base_ref,
                business_reference_date=biz_date,
                analytics_timezone=biz_tz,
            )

    return ConversationScopeState(
        eligible_heads=eligible_heads,
        all_reusable_turns=all_reusable,
        legacy_unverified_turn_ids=legacy_ids,
        pending_clarification=pending_clarification,
        has_any_prior_turns=bool(by_turn),
        implicit_scope_blocked=implicit_scope_blocked,
    )
