"""Conversation Management API Routes (/api/v1/conversations).

Cung cấp:
- GET /: Lấy danh sách các cuộc trò chuyện của user hiện tại.
- POST /: Tạo phiên hội thoại mới.
- GET /{id}: Lấy chi tiết cuộc trò chuyện và danh sách tin nhắn để hydrate UI.
- PATCH /{id}: Đổi tên cuộc trò chuyện.
- DELETE /{id}: Xóa cuộc trò chuyện kèm toàn bộ tin nhắn.
"""

from __future__ import annotations

import asyncio
from datetime import UTC
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.conversation_turns import (
    DEFAULT_TITLE,
    active_turn,
    busy,
    lock_conversation,
)
from src.api.dependencies import get_current_user_context
from src.database.models import AccountActivity, Conversation, Message, utc_now
from src.database.session import get_async_db, get_session_factory
from src.models.api_schemas import TraceEvent
from src.models.conversation_schemas import (
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationResponse,
    ConversationUpdateRequest,
    MessageResponse,
)
from src.models.rbac import UserContext
from src.utils.response_projection import (
    RESTRICTED_PROJECTION_MESSAGE,
    check_payload_projection_access,
    project_stored_payload_for_user,
)
from src.utils.turn_trace import has_started_turn_trace, stream_turn_trace

router = APIRouter(prefix="/conversations", tags=["Conversations"])


def _trace_projection_allowed(
    metadata: dict[str, object], user_context: UserContext, status_value: str
) -> bool:
    allowed, reason = check_payload_projection_access(
        metadata, user_context, status=status_value
    )
    if allowed:
        return True
    return (
        status_value in {"RUNNING", "PROCESSING_APPROVAL"}
        and reason == "LEGACY_UNVERIFIED_PROVENANCE"
        and str(metadata.get("_created_by_role") or "").casefold()
        == user_context.role.value.casefold()
    )


@router.get(
    "",
    response_model=list[ConversationResponse],
    summary="Lấy danh sách các cuộc trò chuyện của người dùng",
)
async def list_conversations(
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ConversationResponse]:
    """Truy xuất danh sách cuộc trò chuyện theo thứ tự hoạt động gần nhất (updated_at DESC)."""
    stmt = (
        select(
            Conversation,
            func.count(Message.id).label("msg_count"),
        )
        .outerjoin(Message, Conversation.id == Message.conversation_id)
        .where(Conversation.user_id == user_context.user_id)
        .group_by(Conversation.id)
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(stmt)
    rows = result.all()
    conversation_ids = [conv.id for conv, _ in rows]
    restricted_conversations: set[str] = set()
    if conversation_ids:
        assistant_messages = await db.scalars(
            select(Message).where(
                Message.conversation_id.in_(conversation_ids),
                Message.sender == "assistant",
            )
        )
        restricted_conversations = {
            message.conversation_id
            for message in assistant_messages
            if project_stored_payload_for_user(
                message.metadata_json,
                user_context,
                status=message.status,
            )[1]
        }

    return [
        ConversationResponse(
            id=conv.id,
            title=(
                RESTRICTED_PROJECTION_MESSAGE
                if conv.id in restricted_conversations
                else conv.title
            ),
            created_at=conv.created_at.isoformat(),
            updated_at=conv.updated_at.isoformat(),
            message_count=msg_count,
        )
        for conv, msg_count in rows
    ]


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo cuộc trò chuyện mới",
)
async def create_conversation(
    request: ConversationCreateRequest,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> ConversationResponse:
    """Tạo mới một phiên làm việc gắn liền với user_id và đăng ký quyền sở hữu phiên."""
    title = request.title.strip() if request.title else ""
    new_conv = Conversation(
        user_id=user_context.user_id,
        id=f"sess_{uuid4().hex}",
        title=title or DEFAULT_TITLE,
        title_is_manual=bool(title),
    )
    db.add(new_conv)
    await db.commit()
    await db.refresh(new_conv)

    return ConversationResponse(
        id=new_conv.id,
        title=new_conv.title,
        created_at=new_conv.created_at.isoformat(),
        updated_at=new_conv.updated_at.isoformat(),
        message_count=0,
    )


@router.get(
    "/{conversation_id}",
    response_model=ConversationDetailResponse,
    summary="Lấy chi tiết cuộc trò chuyện và danh sách tin nhắn",
)
async def get_conversation(
    conversation_id: str,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> ConversationDetailResponse:
    """Truy xuất toàn bộ lịch sử tin nhắn để vẽ lại UI kết quả phân tích."""
    conv = await lock_conversation(db, conversation_id, user_context.user_id)
    active = await active_turn(db, conv)
    await db.flush()
    await db.refresh(conv, ["messages"])
    messages_data: list[MessageResponse] = []
    restricted_turn_ids: set[str] = set()
    restricted_user_message_ids: set[str] = set()
    has_restricted_message = False
    latest_user_message_id: str | None = None
    for msg in conv.messages:
        projected_meta, restricted = project_stored_payload_for_user(
            msg.metadata_json,
            user_context,
            sender=msg.sender,
            status=msg.status,
        )
        content = RESTRICTED_PROJECTION_MESSAGE if restricted else msg.content
        if msg.sender == "user":
            latest_user_message_id = msg.id
        if restricted:
            has_restricted_message = True
            if msg.turn_id:
                restricted_turn_ids.add(msg.turn_id)
            elif msg.sender == "assistant" and latest_user_message_id:
                restricted_user_message_ids.add(latest_user_message_id)
        messages_data.append(
            MessageResponse(
                id=msg.id,
                turn_id=msg.turn_id,
                sender=msg.sender,
                content=content,
                status=msg.status,
                metadata_json=projected_meta,
                created_at=msg.created_at.replace(tzinfo=UTC).isoformat(),
            )
        )
    if restricted_turn_ids or restricted_user_message_ids:
        messages_data = [
            message.model_copy(update={"content": RESTRICTED_PROJECTION_MESSAGE})
            if message.sender == "user"
            and (
                message.turn_id in restricted_turn_ids
                or message.id in restricted_user_message_ids
            )
            else message
            for message in messages_data
        ]

    return ConversationDetailResponse(
        id=conv.id,
        title=RESTRICTED_PROJECTION_MESSAGE if has_restricted_message else conv.title,
        created_at=conv.created_at.isoformat(),
        updated_at=conv.updated_at.isoformat(),
        messages=messages_data,
        active_turn_id=active.turn_id if active else None,
    )


@router.get(
    "/{conversation_id}/turns/{turn_id}/trace",
    summary="Stream tiến độ an toàn của một lượt chat",
)
async def stream_conversation_turn_trace(
    conversation_id: str,
    turn_id: str,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
    last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
    resume: Annotated[bool, Query()] = False,
) -> StreamingResponse:
    """Stream trace của đúng lượt sau khi kiểm tra chủ sở hữu hội thoại."""
    stmt = (
        select(Message.status, Message.metadata_json)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(
            Conversation.id == conversation_id,
            Conversation.user_id == user_context.user_id,
            Message.turn_id == turn_id,
            Message.sender == "assistant",
        )
    )
    row = (await db.execute(stmt)).one_or_none()
    if row is None:
        raise HTTPException(404, "Không tìm thấy lượt chat.")
    status_value, metadata = row
    allowed_trace = isinstance(metadata, dict) and bool(metadata)
    if allowed_trace:
        allowed_trace = _trace_projection_allowed(metadata, user_context, status_value)
    persisted = (
        [
            TraceEvent.model_validate(event)
            for event in (metadata or {}).get("trace_events", [])
        ]
        if allowed_trace
        else []
    )
    try:
        after_id = max(0, int(last_event_id or 0))
    except ValueError:
        after_id = 0
    if resume and status_value == "PENDING_APPROVAL" and after_id == 0:
        after_id = max((event.event_id for event in persisted), default=0)
    await db.rollback()

    should_stream = allowed_trace and (
        resume or status_value in {"RUNNING", "PROCESSING_APPROVAL"}
    )

    async def events():
        if not should_stream:
            for event in persisted:
                if event.event_id > after_id:
                    yield f"id: {event.event_id}\nevent: trace\ndata: {event.model_dump_json()}\n\n"
            return

        async def latest_snapshot() -> tuple[bool, list[TraceEvent]]:
            async with get_session_factory()() as snapshot_db:
                latest_row = (await snapshot_db.execute(stmt)).one_or_none()
            if latest_row is None:
                return True, []
            latest_status, latest_metadata = latest_row
            latest_allowed = isinstance(latest_metadata, dict) and bool(latest_metadata)
            if latest_allowed:
                latest_allowed = _trace_projection_allowed(
                    latest_metadata, user_context, latest_status
                )
            saved_events = (
                [
                    TraceEvent.model_validate(event)
                    for event in (latest_metadata or {}).get("trace_events", [])
                ]
                if latest_allowed
                else []
            )
            if not latest_allowed:
                return True, []
            newer_events = [
                event for event in saved_events if event.event_id > after_id
            ]
            if resume and latest_status == "PENDING_APPROVAL":
                return bool(newer_events and newer_events[-1].terminal), newer_events
            if latest_status in {"RUNNING", "PROCESSING_APPROVAL"}:
                if not has_started_turn_trace(conversation_id, turn_id):
                    await asyncio.sleep(0.1)
                    if not has_started_turn_trace(conversation_id, turn_id):
                        return True, newer_events
                return False, newer_events
            return True, newer_events

        async for event in stream_turn_trace(
            conversation_id,
            turn_id,
            after_event_id=after_id,
            create_if_missing=True,
            snapshot=latest_snapshot,
        ):
            if event is None:
                yield ": keep-alive\n\n"
            else:
                yield f"id: {event.event_id}\nevent: trace\ndata: {event.model_dump_json()}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.patch(
    "/{conversation_id}",
    response_model=ConversationResponse,
    summary="Đổi tên tiêu đề cuộc trò chuyện",
)
async def update_conversation(
    conversation_id: str,
    request: ConversationUpdateRequest,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> ConversationResponse:
    """Cập nhật tiêu đề hiển thị của phiên trò chuyện."""
    conv = await lock_conversation(db, conversation_id, user_context.user_id)
    if not request.title.strip():
        raise HTTPException(422, "Tiêu đề không được để trống.")
    conv.title_is_manual = True
    conv.title = request.title.strip()
    conv.updated_at = utc_now()
    count_stmt = select(func.count(Message.id)).where(
        Message.conversation_id == conv.id
    )
    msg_count = (await db.scalar(count_stmt)) or 0
    await db.commit()
    await db.refresh(conv)

    return ConversationResponse(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at.isoformat(),
        updated_at=conv.updated_at.isoformat(),
        message_count=msg_count,
    )


@router.delete(
    "/{conversation_id}",
    summary="Xóa cuộc trò chuyện",
)
async def delete_conversation(
    conversation_id: str,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> dict[str, str]:
    """Xóa bỏ phiên trò chuyện và toàn bộ tin nhắn liên quan (Cascade)."""
    conv = await lock_conversation(db, conversation_id, user_context.user_id)
    if active := await active_turn(db, conv):
        await db.commit()
        raise busy(str(active.turn_id))
    await db.delete(conv)
    await db.execute(
        update(AccountActivity)
        .where(
            AccountActivity.user_id == conv.user_id,
            AccountActivity.conversation_id == conv.id,
        )
        .values(conversation_id=None)
    )
    await db.commit()

    return {"status": "deleted", "id": conversation_id}
