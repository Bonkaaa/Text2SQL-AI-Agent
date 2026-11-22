"""Persistent notification inbox for the authenticated account."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user_context
from src.database.models import AccountActivity
from src.database.session import get_async_db
from src.models.rbac import UserContext

router = APIRouter(prefix="/notifications", tags=["Notifications"])


class NotificationItem(BaseModel):
    id: int
    kind: str
    conversation_id: str | None
    read: bool
    created_at: datetime


class NotificationInbox(BaseModel):
    items: list[NotificationItem]
    unread: int


class MarkNotificationsRead(BaseModel):
    through_id: int = Field(gt=0)


@router.get("", response_model=NotificationInbox)
async def get_notifications(
    user: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> NotificationInbox:
    owned = AccountActivity.user_id == user.user_id
    rows = await db.scalars(
        select(AccountActivity).where(owned).order_by(AccountActivity.id.desc()).limit(20)
    )
    unread = await db.scalar(
        select(func.count()).select_from(AccountActivity).where(owned, AccountActivity.read.is_(False))
    )
    return NotificationInbox(
        items=[NotificationItem(id=row.id, kind=row.kind, conversation_id=row.conversation_id,
                                read=row.read, created_at=row.created_at.replace(tzinfo=UTC)) for row in rows],
        unread=unread or 0,
    )


@router.patch("/read", status_code=204)
async def mark_notifications_read(
    request: MarkNotificationsRead,
    user: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> Response:
    await db.execute(
        update(AccountActivity)
        .where(AccountActivity.user_id == user.user_id, AccountActivity.id <= request.through_id,
               AccountActivity.read.is_(False))
        .values(read=True)
    )
    await db.commit()
    return Response(status_code=204)
