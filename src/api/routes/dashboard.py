"""Router cung cấp số liệu phân tích Dashboard (/api/v1/dashboard).

Tổng hợp số liệu thực tế từ:
- Bảng audit_logs: Tổng số truy vấn, tỷ lệ thành công, dung lượng quét bytes, thời gian chạy.
- Bảng pending_approvals: Số lượng yêu cầu đang chờ phê duyệt HITL.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Annotated, Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.control_pipeline.pending_store import get_pending_store
from src.api.dependencies import get_current_user_context
from src.database.models import AuditLog, Conversation
from src.database.session import get_async_db
from src.models.rbac import UserContext

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


class DashboardStatsResponse(BaseModel):
    """Schema thống kê KPI Dashboard."""

    total_queries: int
    success_rate: float
    bytes_scanned: int
    avg_execution_time_ms: float
    pending_approvals: int
    recent_activity: list[dict[str, Any]] = []


@router.get("/stats", response_model=DashboardStatsResponse)
async def get_dashboard_stats(
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> DashboardStatsResponse:
    """Tổng hợp chỉ số KPI thống kê vận hành hệ thống."""
    from src.models.rbac import UserRole

    is_admin = user_context.role == UserRole.ADMIN
    base_filter = [AuditLog.user_id == user_context.user_id] if not is_admin else []

    # 1. Thống kê từ bảng audit_logs
    total_q_stmt = select(func.count(AuditLog.id))
    if base_filter:
        total_q_stmt = total_q_stmt.where(*base_filter)
    total_queries = (await db.scalar(total_q_stmt)) or 0

    success_q_stmt = select(func.count(AuditLog.id)).where(AuditLog.status == "SUCCESS")
    if base_filter:
        success_q_stmt = success_q_stmt.where(*base_filter)
    success_queries = (await db.scalar(success_q_stmt)) or 0

    bytes_stmt = select(func.sum(AuditLog.bytes_scanned))
    if base_filter:
        bytes_stmt = bytes_stmt.where(*base_filter)
    bytes_scanned = (await db.scalar(bytes_stmt)) or 0

    avg_time_stmt = select(func.avg(AuditLog.execution_time_ms))
    if base_filter:
        avg_time_stmt = avg_time_stmt.where(*base_filter)
    avg_time = (await db.scalar(avg_time_stmt)) or 0.0

    owned_sessions = None
    if not is_admin:
        session_ids = await db.scalars(
            select(Conversation.id).where(Conversation.user_id == user_context.user_id)
        )
        owned_sessions = set(session_ids)
    pending_count = await asyncio.to_thread(
        lambda: get_pending_store().count_pending(owned_sessions)
    )

    # 3. Hoạt động gần đây (5 bản ghi mới nhất)
    recent_stmt = select(AuditLog)
    if base_filter:
        recent_stmt = recent_stmt.where(*base_filter)
    recent_stmt = recent_stmt.order_by(AuditLog.created_at.desc()).limit(5)
    recent_res = await db.execute(recent_stmt)
    recent_items = [
        {
            "id": log.id,
            "question": log.question,
            "status": log.status,
            "execution_time_ms": log.execution_time_ms,
            "created_at": log.created_at.isoformat(),
        }
        for log in recent_res.scalars().all()
    ]

    success_rate = (
        round((success_queries / total_queries) * 100, 1)
        if total_queries > 0
        else 100.0
    )

    return DashboardStatsResponse(
        total_queries=total_queries,
        success_rate=success_rate,
        bytes_scanned=int(bytes_scanned),
        avg_execution_time_ms=round(float(avg_time), 2),
        pending_approvals=pending_count,
        recent_activity=recent_items,
    )
