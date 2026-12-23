"""Transactions and recovery for the conversation API's single active turn."""

import logging
import time
from datetime import date
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from src.agents.analytics.comparison_period import previous_calendar_period
from src.agents.analytics.query_budget import (
    close_query_budget,
    release_sql_attempt,
)
from src.agents.control_pipeline.pending_store import (
    APPROVAL_TTL_SECONDS,
    get_pending_store,
)
from src.api.resource_approval import audit_decision, turn_response
from src.config import get_settings
from src.database.models import AccountActivity, Conversation, Message
from src.models.analysis import AnalysisQueryBudget, BudgetTerminalReason
from src.models.api_schemas import QueryResponse
from src.models.rbac import UserContext
from src.utils.numeric_values import assert_canonical_rows_not_downgraded
from src.utils.response_projection import check_payload_projection_access

logger = logging.getLogger(__name__)
ACTIVE = ("RUNNING", "PENDING_APPROVAL", "PROCESSING_APPROVAL")
DEFAULT_TITLE = "Cuộc trò chuyện mới"

# A live invocation is registered before committing its active state. SQLite is
# shared by requests, while this recovery check assumes one FastAPI process.
live: set[tuple[str, str, str | None]] = set()


def turn_error(status: int, code: str, message: str, turn_id: str) -> HTTPException:
    return HTTPException(
        status, detail={"code": code, "message": message, "turn_id": turn_id}
    )


def busy(turn_id: str) -> HTTPException:
    return turn_error(
        409, "TURN_ACTIVE", "Hội thoại đang xử lý hoặc chờ phê duyệt.", turn_id
    )


async def interrupted_checkpoint(session_id: str) -> str | None:
    from src.agents.supervisor import get_shared_async_checkpointer
    from src.api.dependencies import get_shared_checkpointer

    config = {"configurable": {"thread_id": session_id}}
    saver = get_shared_async_checkpointer()
    item = (
        await saver.aget_tuple(config)
        if saver
        else get_shared_checkpointer().get_tuple(config)
    )
    if item and any(
        channel == "__interrupt__" for _, channel, _ in item.pending_writes or []
    ):
        return str(item.checkpoint["id"])
    return None


async def lock_conversation(
    db: AsyncSession, conversation_id: str, owner: str | None
) -> Conversation:
    conditions = [Conversation.id == conversation_id]
    if owner is not None:
        conditions.append(Conversation.user_id == owner)
    result = await db.execute(
        update(Conversation)
        .where(*conditions)
        .values(updated_at=Conversation.updated_at)
        .returning(Conversation)
    )
    conv = result.scalar_one_or_none()
    if conv is None:
        raise HTTPException(404, "Không tìm thấy cuộc trò chuyện.")
    return conv


async def messages_for_turn(
    db: AsyncSession, session_id: str, turn_id: str
) -> dict[str, Message]:
    rows = await db.scalars(
        select(Message).where(
            Message.conversation_id == session_id, Message.turn_id == turn_id
        )
    )
    return {row.sender: row for row in rows}


async def eligible_history(
    db: AsyncSession,
    conversation_id: str,
    limit: int = 12,
    *,
    user_context: UserContext | None = None,
) -> tuple[list[dict[str, object]], bool]:
    """Return only user text belonging to completed turns in this conversation.

    Ownership must already have been checked by the caller. Assistant content,
    artifacts, SQL and pending/failed turns are deliberately excluded.
    """
    assistant = aliased(Message)
    rows = await db.execute(
        select(
            Message.turn_id,
            Message.content,
            assistant.metadata_json,
            assistant.status,
        )
        .join(
            assistant,
            (assistant.conversation_id == Message.conversation_id)
            & (assistant.turn_id == Message.turn_id)
            & (assistant.sender == "assistant"),
        )
        .where(
            Message.conversation_id == conversation_id,
            Message.sender == "user",
            Message.turn_id.is_not(None),
            assistant.status.in_(("COMPLETED", "SUCCESS", "PARTIAL")),
        )
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(limit + 1)
    )
    recent = rows.all()
    truncated = len(recent) > limit
    history = []
    turns = recent[:limit]
    available_ids: set[str] = set()
    allowed_turns: list[tuple[str | None, str, dict[str, object] | None]] = []
    for turn_id, question, metadata, asst_status in turns:
        if user_context is not None:
            allowed, _ = check_payload_projection_access(
                metadata if isinstance(metadata, dict) else {},
                user_context,
                status=asst_status,
            )
            if not allowed:
                truncated = True
                continue
        if turn_id is not None:
            available_ids.add(str(turn_id))
        allowed_turns.append((turn_id, question, metadata))
    for turn_id, question, metadata in reversed(allowed_turns):
        resolution = (metadata or {}).get("_resolution")
        valid = (
            isinstance(resolution, dict)
            and resolution.get("schema_version") == 1
            and resolution.get("original_question") == question
            and isinstance(resolution.get("resolved_question"), str)
            and bool(resolution["resolved_question"].strip())
            and resolution.get("resolution_origin")
            in {"standalone", "persisted", "inferred_legacy"}
            and isinstance(resolution.get("source_turn_ids", []), list)
            and all(
                isinstance(item, str) for item in resolution.get("source_turn_ids", [])
            )
            and set(resolution.get("source_turn_ids", [])).issubset(available_ids)
            and isinstance(resolution.get("assumptions", []), list)
            and all(isinstance(item, str) for item in resolution.get("assumptions", []))
        )
        assumptions = resolution.get("assumptions", []) if valid else []
        raw_question = str(question)
        raw_resolved = resolution.get("resolved_question", "") if valid else ""
        raw_assumptions = assumptions
        incomplete = (
            len(raw_question) > 4000
            or len(raw_resolved) > 4000
            or len(raw_assumptions) > 10
            or any(len(item) > 500 for item in raw_assumptions)
        )
        truncated = truncated or incomplete
        comparison = resolution.get("comparison") if valid else None
        if isinstance(comparison, dict) and comparison.get("kind") == "previous_period":
            try:
                start = date.fromisoformat(comparison["focal_start"])
                end = date.fromisoformat(comparison["focal_end_exclusive"])
                prior = previous_calendar_period(start, end, comparison["grain"])
                valid_comparison = (
                    prior
                    == (
                        date.fromisoformat(comparison["comparison_start"]),
                        date.fromisoformat(comparison["comparison_end_exclusive"]),
                    )
                    and comparison.get("source") == "derived"
                )
            except (KeyError, TypeError, ValueError):
                valid_comparison = False
            comparison = comparison if valid_comparison else None
            if not valid_comparison:
                incomplete = True
                truncated = True
        else:
            comparison = None
        history.append(
            {
                "turn_id": str(turn_id),
                "question": raw_question[:4000],
                "resolved_question": raw_resolved if valid and not incomplete else None,
                "resolution_origin": resolution["resolution_origin"]
                if valid
                else "inferred_legacy",
                "analysis_mode": resolution.get("analysis_mode")
                if valid and resolution.get("analysis_mode") in {"DIRECT", "MULTI_STEP"}
                else None,
                "assumptions": assumptions if valid and not incomplete else [],
                "comparison": comparison if not incomplete else None,
                "incomplete": incomplete,
            }
        )
    return history, truncated


def save_response(
    db: AsyncSession, conv: Conversation, message: Message, response: QueryResponse
) -> None:
    assert_canonical_rows_not_downgraded(
        response.data,
        response.data_schema_version,
        response.data_encoding,
        response.column_types,
    )
    for artifact in response.artifacts or []:
        if isinstance(artifact, dict):
            assert_canonical_rows_not_downgraded(
                artifact.get("data"),
                artifact.get("data_schema_version"),
                artifact.get("data_encoding"),
                artifact.get("column_types"),
            )
        else:
            assert_canonical_rows_not_downgraded(
                artifact.data,
                artifact.data_schema_version,
                artifact.data_encoding,
                artifact.column_types,
            )
    pkg_artifacts = (
        response.response_package.get("artifacts")
        if isinstance(response.response_package, dict)
        else None
    )
    for item in [*(pkg_artifacts or []), *(response.output_artifacts or [])]:
        item_type = (
            item.get("type") if isinstance(item, dict) else getattr(item, "type", None)
        )
        if item_type != "table":
            continue
        if isinstance(item, dict):
            assert_canonical_rows_not_downgraded(
                item.get("rows"),
                item.get("data_schema_version"),
                item.get("data_encoding"),
                item.get("column_types"),
            )
        else:
            assert_canonical_rows_not_downgraded(
                item.rows,
                item.data_schema_version,
                item.data_encoding,
                item.column_types,
            )
    previous = message.metadata_json or {}
    if response.status != "PROCESSING_APPROVAL" and (
        message.status != response.status
        or (
            response.status == "PENDING_APPROVAL"
            and previous.get("approval_id") != response.approval_id
        )
    ):
        db.add(
            AccountActivity(
                user_id=conv.user_id,
                kind=response.status,
                conversation_id=conv.id,
            )
        )
    message.status = response.status
    message.content = (
        response.final_answer
        or response.clarification_question
        or response.error
        or response.status
    )
    message.metadata_json = {
        **response.model_dump(mode="json", exclude={"session_token"}),
        **{key: value for key, value in previous.items() if key.startswith("_")},
    }


def _expire_or_fail_pending_budget(
    pending: Any,
    reason_code: str,
    terminal_reason: BudgetTerminalReason,
    base_result: dict[str, Any] | None = None,
) -> dict[str, Any]:
    out = dict(base_result or pending.execution_result or {})
    raw_budget = (pending.snapshot or {}).get("query_budget")
    if isinstance(raw_budget, dict):
        try:
            budget = AnalysisQueryBudget.model_validate(raw_budget)
            att_id = (pending.snapshot or {}).get("reserved_attempt_id")
            if att_id:
                release_sql_attempt(
                    budget,
                    str(att_id),
                    reason=reason_code,
                    rejected_before_dispatch=False,
                )
            close_query_budget(
                budget,
                terminal_reason=terminal_reason,
                detail=reason_code,
            )
            out["query_budget"] = budget.model_dump(mode="json")
            out["budget_terminal_reason"] = terminal_reason
        except Exception:
            logger.debug("Could not close pending budget during recovery", exc_info=True)
    return out


async def active_turn(db: AsyncSession, conv: Conversation) -> Message | None:
    """Resolve abandoned activity and adopt a verifiable legacy pending turn."""
    rows = await db.scalars(
        select(Message)
        .where(
            Message.conversation_id == conv.id,
            Message.sender == "assistant",
            Message.status.in_(ACTIVE),
        )
        .order_by(Message.created_at.desc(), Message.id.desc())
    )
    store = get_pending_store()
    for row in rows:
        metadata = row.metadata_json or {}
        approval_id = metadata.get("_approval_id")
        if row.status == "RUNNING" and (conv.id, row.turn_id, None) in live:
            return row
        if row.turn_id and not approval_id:
            found = store.chat_pending(conv.id, row.turn_id)
            if (
                found
                and found.user_context
                and found.user_context.user_id == conv.user_id
            ):
                approval_id = found.approval_id
                metadata = {**metadata, "_approval_id": approval_id}
                row.metadata_json = metadata
        if row.turn_id and approval_id:
            pending = store.get(approval_id=approval_id, session_id=conv.id)
            if (
                pending
                and pending.turn_id == row.turn_id
                and pending.snapshot
                and pending.user_context
                and pending.user_context.user_id == conv.user_id
            ):
                if (conv.id, row.turn_id, approval_id) in live:
                    return row
                now = time.time()
                if (
                    pending.status == "PENDING"
                    and now >= pending.created_at + APPROVAL_TTL_SECONDS
                ):
                    expired_result = _expire_or_fail_pending_budget(
                        pending, "APPROVAL_EXPIRED", "cancelled"
                    )
                    if store.transition_chat(
                        pending, "EXPIRED", result=expired_result or None
                    ):
                        audit_decision(pending, "EXPIRED")
                    pending = store.get(approval_id=approval_id)
                if pending.status == "PROCESSING":
                    if (
                        now
                        < (pending.processing_started_at or 0)
                        + get_settings().hitl_lease_timeout_seconds
                    ):
                        save_response(
                            db,
                            conv,
                            row,
                            turn_response(
                                pending, "PROCESSING_APPROVAL", "Đang xử lý truy vấn."
                            ),
                        )
                        return row
                    successor = store.chat_pending(conv.id, row.turn_id, approval_id)
                    if successor:
                        store.transition_chat(
                            pending,
                            "FAILED",
                            result={
                                "approved": True,
                                "status": "BLOCKED_HITL",
                                "next_id": successor.approval_id,
                            },
                        )
                    elif store.transition_chat(
                        pending,
                        "FAILED",
                        result=_expire_or_fail_pending_budget(
                            pending,
                            "RECOVERY_BUDGET_UNAVAILABLE",
                            "recovery_budget_unavailable",
                            {
                                "approved": True,
                                "status": "FAILED",
                                "invalidation_reason": "recovery_budget_unavailable",
                                "message": "Chưa xác định được kết quả thực thi hoặc thời gian ngân sách còn lại. Hãy gửi câu hỏi mới.",
                            },
                        ),
                    ):
                        audit_decision(pending, "FAILED")
                    pending = store.get(approval_id=approval_id)
                result = pending.execution_result or {}
                next_id = result.get("next_id")
                if not next_id and pending.status in {"APPROVED", "FAILED"}:
                    successor = store.chat_pending(conv.id, row.turn_id, approval_id)
                    if successor:
                        next_id = successor.approval_id
                if next_id:
                    next_pending = store.get(approval_id=next_id, session_id=conv.id)
                    if next_pending and next_pending.turn_id == row.turn_id:
                        pending = next_pending
                        row.metadata_json = {**metadata, "_approval_id": next_id}
                        if (
                            pending.status == "PENDING"
                            and now >= pending.created_at + APPROVAL_TTL_SECONDS
                        ):
                            expired_next = _expire_or_fail_pending_budget(
                                pending, "APPROVAL_EXPIRED", "cancelled"
                            )
                            if store.transition_chat(
                                pending, "EXPIRED", result=expired_next or None
                            ):
                                audit_decision(pending, "EXPIRED")
                            pending = store.get(approval_id=next_id)
                if pending.status == "PENDING":
                    save_response(
                        db,
                        conv,
                        row,
                        turn_response(
                            pending,
                            "PENDING_APPROVAL",
                            "Truy vấn cần xác nhận tài nguyên.",
                        ),
                    )
                    return row
                result = pending.execution_result or {}
                if saved := result.get("turn"):
                    save_response(db, conv, row, QueryResponse.model_validate(saved))
                else:
                    status, message = {
                        "REJECTED": ("CANCELLED", "Người gửi đã hủy truy vấn."),
                        "EXPIRED": ("EXPIRED", "Cảnh báo đã hết hạn."),
                    }.get(
                        pending.status,
                        ("ERROR", "Lượt phân tích chưa hoàn tất. Hãy gửi câu hỏi mới."),
                    )
                    if status == "CANCELLED" or (
                        status == "ERROR" and result.get("status") != "SUCCESS"
                    ):
                        message = result.get("message") or message
                    save_response(
                        db, conv, row, turn_response(pending, status, message)
                    )
                continue
        logger.warning(
            "Recovering unfinished turn session_id=%s turn_id=%s", conv.id, row.turn_id
        )
        save_response(
            db,
            conv,
            row,
            QueryResponse(
                session_id=conv.id,
                turn_id=row.turn_id,
                question=metadata.get("question", ""),
                status="ERROR",
                error="Lượt trước chưa có kết quả xác định. Hãy gửi câu hỏi mới nếu cần.",
            ),
        )
    return None
