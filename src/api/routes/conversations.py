"""Conversation Management API Routes (/api/v1/conversations).

Cung cấp:
- GET /: Lấy danh sách các cuộc trò chuyện của user hiện tại.
- POST /: Tạo phiên hội thoại mới.
- GET /{id}: Lấy chi tiết cuộc trò chuyện và danh sách tin nhắn để hydrate UI.
- PATCH /{id}: Đổi tên cuộc trò chuyện.
- DELETE /{id}: Xóa cuộc trò chuyện kèm toàn bộ tin nhắn.
"""

from __future__ import annotations

from datetime import UTC
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.conversation_turns import (
    DEFAULT_TITLE,
    active_turn,
    busy,
    lock_conversation,
)
from src.api.dependencies import get_current_user_context
from src.database.models import Conversation, Message, utc_now
from src.database.session import get_async_db
from src.models.conversation_schemas import (
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationResponse,
    ConversationUpdateRequest,
    MessageResponse,
)
from src.models.rbac import UserContext

router = APIRouter(prefix="/conversations", tags=["Conversations"])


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

    return [
        ConversationResponse(
            id=conv.id,
            title=conv.title,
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
    messages_data = [
        MessageResponse(
            id=msg.id,
            turn_id=msg.turn_id,
            sender=msg.sender,
            content=msg.content,
            status=msg.status,
            metadata_json=(
                {
                    key: value
                    for key, value in msg.metadata_json.items()
                    if key != "session_token" and not key.startswith("_")
                }
                if msg.metadata_json is not None
                else None
            ),
            created_at=msg.created_at.replace(tzinfo=UTC).isoformat(),
        )
        for msg in conv.messages
    ]

    return ConversationDetailResponse(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at.isoformat(),
        updated_at=conv.updated_at.isoformat(),
        messages=messages_data,
        active_turn_id=active.turn_id if active else None,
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
    await db.commit()

    return {"status": "deleted", "id": conversation_id}
