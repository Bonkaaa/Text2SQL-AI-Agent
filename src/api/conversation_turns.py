"""Transactions and recovery for the conversation API's single active turn."""

import logging
import time

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.control_pipeline.pending_store import (
    APPROVAL_TTL_SECONDS,
    get_pending_store,
)
from src.api.resource_approval import audit_decision, turn_response
from src.config import get_settings
from src.database.models import AccountActivity, Conversation, Message
from src.models.api_schemas import QueryResponse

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


def save_response(
    db: AsyncSession, conv: Conversation, message: Message, response: QueryResponse
) -> None:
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
                    if store.transition_chat(pending, "EXPIRED"):
                        audit_decision(pending, "EXPIRED")
                    pending = store.get(approval_id=approval_id)
                if pending.status == "PROCESSING":
                    if (
                        now
                        < (pending.processing_started_at or 0)
                        + get_settings().hitl_lease_timeout_seconds
                    ):
                        save_response(
                            db, conv,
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
                        result={
                            "approved": True,
                            "status": "FAILED",
                            "message": "Chưa xác định được kết quả thực thi. Hãy gửi câu hỏi mới.",
                        },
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
                            if store.transition_chat(pending, "EXPIRED"):
                                audit_decision(pending, "EXPIRED")
                            pending = store.get(approval_id=next_id)
                if pending.status == "PENDING":
                    save_response(
                        db, conv,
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
                    save_response(db, conv, row, turn_response(pending, status, message))
                continue
        logger.warning(
            "Recovering unfinished turn session_id=%s turn_id=%s", conv.id, row.turn_id
        )
        save_response(
            db, conv,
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
