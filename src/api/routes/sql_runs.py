"""Authenticated SQL editor endpoints backed by the deterministic control pipeline."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from src.agents.control_pipeline import run_control_pipeline
from src.api.dependencies import get_current_user_context
from src.config import get_settings
from src.database.models import SQLRun, utc_now
from src.database.session import get_session_factory
from src.models.rbac import UserContext
from src.models.sql_schemas import SQLRunDecisionRequest, SQLRunRequest, SQLRunResponse
from src.utils.audit_logger import AuditEvent, log_audit_event
from src.utils.rbac_enforcer import enforce_rbac_policy

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/sql/runs", tags=["Manual SQL"])

FINAL_STATUSES = {
    "SUCCESS",
    "BLOCKED_AST",
    "BLOCKED_RBAC",
    "BLOCKED_COST",
    "DB_ERROR",
    "TIMEOUT",
    "CANCELLED",
    "EXPIRED",
}


def _aware(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _response(run: SQLRun) -> SQLRunResponse:
    status = run.status if run.status in FINAL_STATUSES | {"RUNNING", "PENDING_APPROVAL"} else "DB_ERROR"
    return SQLRunResponse(
        id=run.id,
        request_id=run.request_id,
        sql=run.sql,
        status=status,
        data=run.result_json or [],
        columns=run.columns_json or [],
        row_count=run.row_count,
        execution_time_ms=run.execution_time_ms,
        estimated_bytes=run.estimated_bytes,
        estimated_rows=run.estimated_rows,
        tables_used=run.tables_used_json or [],
        columns_used=run.columns_used_json or [],
        error_code=run.error_code,
        error_message=run.error_message,
        expires_at=run.expires_at,
        created_at=run.created_at,
        updated_at=run.updated_at,
    )


def _response_for_user(run: SQLRun, user_context: UserContext) -> SQLRunResponse:
    if run.status == "SUCCESS":
        access = enforce_rbac_policy(
            run.tables_used_json or [],
            run.columns_used_json or [],
            user_context,
        )
        if not access.is_allowed:
            raise HTTPException(status_code=403, detail="Quyền truy cập kết quả đã thay đổi.")
    return _response(run)


async def _run_for_owner(
    run_id: str, user_id: str
) -> SQLRun:
    async with get_session_factory()() as db:
        run = await db.scalar(
            select(SQLRun).where(SQLRun.id == run_id, SQLRun.user_id == user_id)
        )
        if run is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy lượt chạy SQL.")

        now = utc_now()
        changed = False
        audit_status: Literal["EXPIRED", "DB_ERROR"] | None = None
        if run.status == "PENDING_APPROVAL" and run.expires_at and _aware(run.expires_at) <= _aware(now):
            run.status = "EXPIRED"
            run.error_code = "APPROVAL_EXPIRED"
            run.error_message = "Thời hạn xác nhận đã hết. Hãy chạy lại truy vấn để tạo lượt mới."
            run.updated_at = now
            changed = True
            audit_status = "EXPIRED"
        elif run.status == "RUNNING":
            stale_after = get_settings().query_timeout_seconds + 30
            if (_aware(now) - _aware(run.updated_at)).total_seconds() > stale_after:
                run.status = "DB_ERROR"
                run.error_code = "RUN_INTERRUPTED"
                run.error_message = "Quá trình thực thi bị gián đoạn. Hãy chủ động chạy lại truy vấn."
                run.updated_at = now
                changed = True
                audit_status = "DB_ERROR"
        if changed:
            await db.commit()
            log_audit_event(
                AuditEvent(
                    session_id=run.id,
                    turn_id=run.id,
                    user_id=run.user_id,
                    role="unknown",
                    question=run.sql,
                    sql=run.sql,
                    status=audit_status or "DB_ERROR",
                    error_message=run.error_message,
                )
            )
        else:
            await db.refresh(run)
        return run


async def _execute_run(run_id: str, user_context: UserContext, approved: bool) -> SQLRunResponse:
    run = await _run_for_owner(run_id, user_context.user_id)
    if run.status != "RUNNING":
        return _response_for_user(run, user_context)

    context = user_context.model_copy(
        update={"session_id": run.id, "turn_id": run.id}
    )
    try:
        result = await asyncio.to_thread(
            run_control_pipeline,
            sql=run.sql,
            user_context=context,
            session_id=run.id,
            hitl_approved=True if approved else None,
            approved_sql=run.sql if approved else None,
            defer_hitl=not approved,
            skip_diagnostics=True,
            manual_sql=True,
        )
    except Exception:
        logger.exception("Manual SQL pipeline failed for run_id=%s", run_id)
        result = {
            "status": "DB_ERROR",
            "error_type": "PIPELINE_ERROR",
            "error_message": "Không thể hoàn tất truy vấn SQL. Hãy thử lại sau.",
            "data": None,
            "columns": None,
            "tables_used": [],
            "columns_used": [],
            "row_count": 0,
            "execution_time_ms": 0.0,
            "bytes_scanned": 0,
        }
        log_audit_event(
            AuditEvent(
                session_id=run.id,
                turn_id=run.id,
                user_id=context.user_id,
                role=context.role.value,
                question=run.sql,
                sql=run.sql,
                status="DB_ERROR",
                error_message=result["error_message"],
            )
        )

    now = utc_now()
    async with get_session_factory()() as db:
        current = await db.scalar(
            select(SQLRun).where(SQLRun.id == run.id, SQLRun.user_id == context.user_id)
        )
        if current is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy lượt chạy SQL.")
        current.sql = result.get("sanitized_sql") or current.sql
        current.tables_used_json = result.get("tables_used") or []
        current.columns_used_json = result.get("columns_used") or []
        current.estimated_bytes = int(result.get("bytes_scanned") or 0)
        current.estimated_rows = result.get("estimated_rows")
        current.execution_time_ms = float(result.get("execution_time_ms") or 0)
        if result.get("status") == "BLOCKED_HITL" and not approved:
            current.status = "PENDING_APPROVAL"
            current.expires_at = now + timedelta(
                seconds=get_settings().sql_run_approval_ttl_seconds
            )
            current.error_code = "HITL_REQUIRED"
            current.error_message = result.get("error_message")
        else:
            pipeline_status = result.get("status")
            current.status = (
                pipeline_status
                if pipeline_status in FINAL_STATUSES
                else "DB_ERROR"
            )
            data = result.get("data") or []
            preview_limit = get_settings().default_row_limit
            current.result_json = json.loads(
                json.dumps(data[:preview_limit], default=str)
            )
            current.columns_json = result.get("columns") or []
            current.row_count = int(result.get("row_count") or len(data))
            current.error_code = result.get("error_type")
            current.error_message = result.get("error_message")
            current.expires_at = None
        current.updated_at = now
        await db.commit()
        await db.refresh(current)
        return _response_for_user(current, user_context)


@router.post("", response_model=SQLRunResponse)
async def create_sql_run(
    request: SQLRunRequest,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
) -> SQLRunResponse:
    request_id = str(request.request_id)
    async with get_session_factory()() as db:
        existing = await db.scalar(
            select(SQLRun).where(
                SQLRun.user_id == user_context.user_id,
                SQLRun.request_id == request_id,
            )
        )
        if existing:
            if existing.submitted_sql != request.sql:
                raise HTTPException(409, "Mã yêu cầu đã được dùng cho câu SQL khác.")
            await db.commit()
            return _response_for_user(
                await _run_for_owner(existing.id, user_context.user_id), user_context
            )
        run = SQLRun(
            id=f"sql_{UUID(request_id).hex}",
            user_id=user_context.user_id,
            request_id=request_id,
            submitted_sql=request.sql,
            sql=request.sql,
            status="RUNNING",
        )
        db.add(run)
        try:
            await db.commit()
            await db.refresh(run)
        except IntegrityError:
            await db.rollback()
            existing = await db.scalar(
                select(SQLRun).where(
                    SQLRun.user_id == user_context.user_id,
                    SQLRun.request_id == request_id,
                )
            )
            if existing is None:
                raise
            if existing.submitted_sql != request.sql:
                raise HTTPException(409, "Mã yêu cầu đã được dùng cho câu SQL khác.")
            return _response_for_user(
                await _run_for_owner(existing.id, user_context.user_id), user_context
            )

    return await _execute_run(run.id, user_context, approved=False)


@router.get("/{run_id}", response_model=SQLRunResponse)
async def get_sql_run(
    run_id: str,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
) -> SQLRunResponse:
    run = await _run_for_owner(run_id, user_context.user_id)
    return _response_for_user(run, user_context)


@router.post("/{run_id}/decision", response_model=SQLRunResponse)
async def decide_sql_run(
    run_id: str,
    request: SQLRunDecisionRequest,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
) -> SQLRunResponse:
    run = await _run_for_owner(run_id, user_context.user_id)
    if run.status != "PENDING_APPROVAL":
        return _response_for_user(run, user_context)

    if not request.approved:
        now = utc_now()
        async with get_session_factory()() as db:
            changed = await db.execute(
                update(SQLRun)
                .where(
                    SQLRun.id == run.id,
                    SQLRun.user_id == user_context.user_id,
                    SQLRun.status == "PENDING_APPROVAL",
                )
                .values(
                    status="CANCELLED",
                    error_code="USER_CANCELLED",
                    error_message="Người dùng đã hủy truy vấn.",
                    updated_at=now,
                )
            )
            await db.commit()
        if changed.rowcount:
            log_audit_event(
                AuditEvent(
                    session_id=run.id,
                    turn_id=run.id,
                    user_id=user_context.user_id,
                    role=user_context.role.value,
                    question=run.sql,
                    sql=run.sql,
                    status="REJECTED",
                    error_message="Người dùng đã hủy truy vấn đang chờ xác nhận.",
                )
            )
        return _response_for_user(
            await _run_for_owner(run.id, user_context.user_id), user_context
        )

    now = utc_now()
    async with get_session_factory()() as db:
        changed = await db.execute(
            update(SQLRun)
            .where(
                SQLRun.id == run.id,
                SQLRun.user_id == user_context.user_id,
                SQLRun.status == "PENDING_APPROVAL",
            )
            .values(status="RUNNING", approved_at=now, updated_at=now)
        )
        await db.commit()
    if not changed.rowcount:
        return _response_for_user(
            await _run_for_owner(run.id, user_context.user_id), user_context
        )
    return await _execute_run(run.id, user_context, approved=True)
