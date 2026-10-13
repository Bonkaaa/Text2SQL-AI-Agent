"""Router quản lý các câu truy vấn đã lưu (/api/v1/saved-queries).

Cung cấp:
- GET /: Lấy danh sách câu truy vấn đã lưu của người dùng hiện tại.
- POST /: Lưu một câu truy vấn SQL mẫu mới.
- DELETE /{id}: Xóa câu truy vấn đã lưu.
"""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user_context
from src.database.models import SavedQuery
from src.database.session import get_async_db
from src.models.rbac import UserContext

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/saved-queries", tags=["Saved Queries"])


class SavedQueryCreateRequest(BaseModel):
    """Schema tạo mới câu truy vấn đã lưu."""

    title: str = Field(..., min_length=1, max_length=255)
    question: str = Field(..., min_length=1)
    sql: str = Field(..., min_length=1)
    tag: str | None = Field(default=None, max_length=100)


class SavedQueryResponse(BaseModel):
    """Schema phản hồi câu truy vấn đã lưu."""

    id: str
    title: str
    question: str
    sql: str
    tag: str | None = None
    created_at: str


@router.get("", response_model=list[SavedQueryResponse])
async def list_saved_queries(
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> list[SavedQueryResponse]:
    """Truy xuất toàn bộ câu truy vấn đã lưu của người dùng hiện tại."""
    stmt = (
        select(SavedQuery)
        .where(SavedQuery.user_id == user_context.user_id)
        .order_by(SavedQuery.created_at.desc())
    )
    result = await db.execute(stmt)
    items = result.scalars().all()
    return [
        SavedQueryResponse(
            id=item.id,
            title=item.title,
            question=item.question,
            sql=item.sql,
            tag=item.tag,
            created_at=item.created_at.isoformat(),
        )
        for item in items
    ]


@router.post("", response_model=SavedQueryResponse, status_code=status.HTTP_201_CREATED)
async def create_saved_query(
    request: SavedQueryCreateRequest,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> SavedQueryResponse:
    """Lưu một câu truy vấn SQL mẫu mới."""
    new_item = SavedQuery(
        user_id=user_context.user_id,
        title=request.title.strip(),
        question=request.question.strip(),
        sql=request.sql.strip(),
        tag=request.tag.strip() if request.tag else None,
    )
    db.add(new_item)
    await db.commit()
    await db.refresh(new_item)

    return SavedQueryResponse(
        id=new_item.id,
        title=new_item.title,
        question=new_item.question,
        sql=new_item.sql,
        tag=new_item.tag,
        created_at=new_item.created_at.isoformat(),
    )


@router.delete("/{query_id}")
async def delete_saved_query(
    query_id: str,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> dict[str, str]:
    """Xóa câu truy vấn đã lưu của người dùng."""
    stmt = select(SavedQuery).where(
        SavedQuery.id == query_id,
        SavedQuery.user_id == user_context.user_id,
    )
    result = await db.execute(stmt)
    item = result.scalars().first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy câu truy vấn '{query_id}'.",
        )

    await db.delete(item)
    await db.commit()
    return {"status": "deleted", "id": query_id}
