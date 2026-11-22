"""Operational dashboard based on the warehouse audit trail."""

import asyncio
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.control_pipeline.pending_store import get_pending_store
from src.api.dependencies import get_audit_logger, require_admin_role
from src.database.models import Conversation, User
from src.database.session import get_async_db
from src.utils.audit_logger import AuditLogger

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


class DailyActivity(BaseModel):
    date: date
    count: int
    success: int


class DashboardStatsResponse(BaseModel):
    total_queries: int
    success_rate: float | None
    bytes_scanned: int
    avg_execution_time_ms: float | None
    pending_approvals: int
    total_conversations: int
    total_accounts: int
    activity: list[DailyActivity]
    statuses: dict[str, int]


def summarize_audit(audit_logger: AuditLogger) -> DashboardStatsResponse:
    today = datetime.now(UTC).date()
    days = {
        day: DailyActivity(date=day, count=0, success=0)
        for day in (today - timedelta(days=offset) for offset in range(6, -1, -1))
    }
    statuses: Counter[str] = Counter()
    bytes_scanned = 0
    execution_time = 0.0
    for event in audit_logger.iter_logs():
        statuses[event.status] += 1
        bytes_scanned += event.bytes_scanned
        success = event.status == "SUCCESS"
        if success:
            execution_time += event.execution_time_ms
        day = event.created_at.replace(tzinfo=event.created_at.tzinfo or UTC).astimezone(UTC).date()
        if day in days:
            days[day].count += 1
            days[day].success += int(success)

    total_queries = statuses.total()
    successes = statuses["SUCCESS"]
    return DashboardStatsResponse(
        total_queries=total_queries,
        success_rate=round(successes / total_queries * 100, 1) if total_queries else None,
        bytes_scanned=bytes_scanned,
        avg_execution_time_ms=round(execution_time / successes, 2) if successes else None,
        pending_approvals=get_pending_store().count_pending(),
        total_conversations=0,
        total_accounts=0,
        activity=list(days.values()),
        statuses=dict(statuses),
    )


@router.get("/stats", dependencies=[Depends(require_admin_role)])
async def get_dashboard_stats(
    db: Annotated[AsyncSession, Depends(get_async_db)],
    audit_logger: Annotated[AuditLogger, Depends(get_audit_logger)],
) -> DashboardStatsResponse:
    stats = await asyncio.to_thread(summarize_audit, audit_logger)
    stats.total_conversations = await db.scalar(select(func.count(Conversation.id))) or 0
    stats.total_accounts = await db.scalar(select(func.count(User.id))) or 0
    return stats
