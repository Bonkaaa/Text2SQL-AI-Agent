"""Authenticated SQL editor endpoints backed by the deterministic control pipeline."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from src.agents.analytics.intent import validate_approval_resume_source
from src.agents.analytics.query_budget import (
    approval_binding_matches,
    bind_query_budget,
    close_query_budget,
    create_query_budget,
    is_non_retryable_policy_violation,
    mark_attempt_waiting_approval,
    pause_for_approval,
    release_sql_attempt,
    reserve_sql_attempt,
    reset_query_budget,
    resume_from_approval,
    sha256_sql,
)
from src.agents.control_pipeline import run_control_pipeline
from src.api.dependencies import get_current_user_context
from src.config import get_settings
from src.database.models import SQLRun, utc_now
from src.database.session import get_session_factory
from src.models.analysis import AnalysisQueryBudget, BudgetTerminalReason
from src.models.rbac import UserContext
from src.models.sql_schemas import SQLRunDecisionRequest, SQLRunRequest, SQLRunResponse
from src.utils.ast_sanitizer import sanitize_and_validate_sql
from src.utils.audit_logger import AuditEvent, log_audit_event
from src.utils.numeric_values import serialize_canonical_json
from src.utils.rbac_enforcer import enforce_rbac_policy
from src.utils.response_projection import project_stored_payload_for_user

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
    status = (
        run.status
        if run.status in FINAL_STATUSES | {"RUNNING", "PENDING_APPROVAL"}
        else "DB_ERROR"
    )
    return SQLRunResponse(
        id=run.id,
        request_id=run.request_id,
        sql=run.sql,
        status=status,
        data=run.result_json or [],
        columns=run.columns_json or [],
        data_schema_version=run.data_schema_version,
        data_encoding=run.data_encoding,
        column_types=run.column_types_json,
        row_count=run.row_count,
        execution_time_ms=run.execution_time_ms,
        estimated_bytes=run.estimated_bytes,
        estimated_rows=run.estimated_rows,
        tables_used=run.tables_used_json or [],
        columns_used=run.columns_used_json or [],
        error_code=run.error_code,
        error_message=run.error_message,
        expires_at=_aware(run.expires_at) if run.expires_at else None,
        created_at=_aware(run.created_at),
        updated_at=_aware(run.updated_at),
    )


def _response_for_user(run: SQLRun, user_context: UserContext) -> SQLRunResponse:
    payload, restricted = project_stored_payload_for_user(
        _response(run).model_dump(mode="json"),
        user_context,
        status=run.status,
    )
    if restricted or payload is None:
        raise HTTPException(
            status_code=403, detail="Quyền truy cập kết quả đã thay đổi."
        )
    return SQLRunResponse.model_validate(payload)


def _close_sqlrun_budget(
    budget: AnalysisQueryBudget,
    *,
    terminal_reason: BudgetTerminalReason | None,
    detail: str | None = None,
    attempt_id: str | None = None,
    release_reason: str | None = None,
) -> dict[str, Any]:
    for item in budget.attempts:
        if item.status in {"reserved", "waiting_approval"}:
            release_sql_attempt(
                budget, item.attempt_id,
                reason=release_reason or detail or "not_dispatched",
                rejected_before_dispatch=True,
            )
    close_query_budget(budget, terminal_reason=terminal_reason, detail=detail)
    return budget.model_dump(mode="json")


async def _run_for_owner(run_id: str, user_id: str) -> SQLRun:
    async with get_session_factory()() as db:
        run = await db.scalar(
            select(SQLRun).where(SQLRun.id == run_id, SQLRun.user_id == user_id)
        )
        if run is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy lượt chạy SQL.")

        now = utc_now()
        status = None
        reason = None
        message = None
        if run.status == "PENDING_APPROVAL" and (
            run.expires_at is None or _aware(run.expires_at) <= _aware(now)
        ):
            status = "EXPIRED"
            reason = "APPROVAL_EXPIRED"
            message = "Thời hạn xác nhận đã hết. Hãy chạy lại truy vấn để tạo lượt mới."
            guards = [SQLRun.status == "PENDING_APPROVAL", SQLRun.dispatch_record_json.is_(None), SQLRun.updated_at == run.updated_at, SQLRun.expires_at == run.expires_at]
        elif run.status == "RUNNING" and (
            _aware(now) - _aware(run.updated_at)
        ).total_seconds() > get_settings().query_timeout_seconds + 30:
            status = "DB_ERROR"
            reason = "RUN_INTERRUPTED"
            message = "Quá trình thực thi bị gián đoạn. Hãy chủ động chạy lại truy vấn."
            guards = [SQLRun.status == "RUNNING", SQLRun.updated_at == run.updated_at]
        if status is not None:
            values: dict[str, Any] = {
                "status": status, "error_code": reason, "error_message": message, "updated_at": now
            }
            if isinstance(run.budget_json, dict):
                try:
                    budget = AnalysisQueryBudget.model_validate(run.budget_json)
                    attempt = budget.attempts[-1].attempt_id if budget.attempts else None
                    values["budget_json"] = _close_sqlrun_budget(
                        budget,
                        terminal_reason="cancelled" if status == "EXPIRED" else "recovery_budget_unavailable",
                        detail=reason,
                        attempt_id=attempt,
                    )
                except ValueError:
                    logger.debug("Invalid SQLRun budget on recovery run_id=%s", run.id)
            changed = await db.execute(
                update(SQLRun).where(SQLRun.id == run.id, *guards)
                .values(**values).execution_options(synchronize_session=False)
            )
            await db.commit()
            if changed.rowcount:
                log_audit_event(AuditEvent(
                    session_id=run.id, turn_id=run.id, user_id=run.user_id,
                    role="unknown", question=run.sql, sql=run.sql,
                    status=status, error_message=message,
                ))
        await db.refresh(run)
        return run


async def _execute_run(
    run_id: str,
    user_context: UserContext,
    approved: bool,
    expected_source_identity: dict[str, Any] | None = None,
    resumed_budget: AnalysisQueryBudget | None = None,
    attempt_id: str | None = None,
) -> SQLRunResponse:
    run = await _run_for_owner(run_id, user_context.user_id)
    if run.status != "RUNNING":
        return _response_for_user(run, user_context)

    context = user_context.model_copy(
        update={
            "session_id": run.id,
            "turn_id": run.id,
            "approval_id": run.id if approved else None,
        }
    )
    budget = resumed_budget
    active_attempt_id = attempt_id
    if budget is None:
        budget = create_query_budget(
            session_id=run.id,
            turn_id=run.id,
            owner_user_id=user_context.user_id,
            execution_scope="sql_run",
            sql_run_id=run.id,
            role=user_context.role.value,
            policy_max_bytes=user_context.max_cost_bytes,
        )
        reserved, deny_reason = reserve_sql_attempt(
            budget,
            plan_id=run.id,
            task_id="manual_sql",
            kind="manual",
            sql=run.sql,
        )
        if reserved is None:
            close_query_budget(
                budget,
                terminal_reason=deny_reason or "sql_budget_exhausted",
            )
            async with get_session_factory()() as db:
                current = await db.scalar(
                    select(SQLRun).where(
                        SQLRun.id == run.id, SQLRun.user_id == context.user_id
                    )
                )
                if current is not None:
                    current.status = "BLOCKED_COST"
                    current.error_code = (deny_reason or "sql_budget_exhausted").upper()
                    current.error_message = "Không thể cấp phát ngân sách thực thi SQL."
                    current.budget_json = budget.model_dump(mode="json")
                    current.updated_at = utc_now()
                    await db.commit()
                    await db.refresh(current)
                    return _response_for_user(current, user_context)
        active_attempt_id = reserved.attempt_id

    budget_token = bind_query_budget(budget)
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
            expected_source_identity=expected_source_identity,
            query_budget=budget,
            attempt_id=active_attempt_id,
            analysis_plan_id=run.id,
            analysis_task_id="manual_sql",
            skip_semantic_validation=True,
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
    finally:
        reset_query_budget(budget_token)

    if result.get("status") == "BLOCKED_HITL" and not approved:
        captured = result.get("captured_source_identity")
        if not isinstance(captured, dict) or captured.get("is_trusted") is not True:
            result = {
                "status": "DB_ERROR", "error_type": "SOURCE_PROVENANCE_MISSING",
                "error_message": "Không thể xác minh nguồn dữ liệu khi tạo yêu cầu xác nhận.",
            }

    now = utc_now()
    async with get_session_factory()() as db:
        current = await db.scalar(
            select(SQLRun).where(SQLRun.id == run.id, SQLRun.user_id == context.user_id)
        )
        if current is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy lượt chạy SQL.")
        final_sql = result.get("sanitized_sql") or current.sql
        current.sql = final_sql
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
            current.source_identity_json = result["captured_source_identity"]
            if active_attempt_id is not None:
                mark_attempt_waiting_approval(
                    budget,
                    active_attempt_id,
                    approval_id=run.id,
                    sanitized_sql=final_sql,
                )
            pause_for_approval(
                budget,
                approval_id=run.id,
                approved_sql=final_sql,
                source_identity=current.source_identity_json,
            )
            current.budget_json = budget.model_dump(mode="json")
        else:
            pipeline_status = result.get("status")
            current.status = (
                pipeline_status if pipeline_status in FINAL_STATUSES else "DB_ERROR"
            )
            data = result.get("data") or []
            preview_limit = get_settings().default_row_limit
            current.result_json = serialize_canonical_json(data[:preview_limit])
            current.columns_json = result.get("columns") or []
            current.data_schema_version = result.get("data_schema_version")
            current.data_encoding = result.get("data_encoding")
            raw_col_types = result.get("column_types")
            current.column_types_json = (
                dict(raw_col_types)
                if isinstance(raw_col_types, dict)
                and (raw_col_types or result.get("data_schema_version") is not None)
                else None
            )
            current.row_count = int(result.get("row_count") or len(data))
            current.error_code = result.get("invalidation_reason") or result.get(
                "error_type"
            )
            current.error_message = result.get("error_message")
            current.expires_at = None
            if active_attempt_id is not None:
                for item in budget.attempts:
                    if item.attempt_id == active_attempt_id and item.status in {
                        "reserved",
                        "waiting_approval",
                    }:
                        release_sql_attempt(
                            budget,
                            active_attempt_id,
                            reason=str(current.error_code or current.status),
                            rejected_before_dispatch=True,
                        )
                        break
            term_reason: BudgetTerminalReason | None = None
            if current.status != "SUCCESS":
                if budget.terminal_reason or budget.stopped_reason:
                    term_reason = budget.terminal_reason or budget.stopped_reason
                elif is_non_retryable_policy_violation(
                    current.status, current.error_code
                ):
                    term_reason = "safety_policy_blocked"
                elif current.status == "TIMEOUT":
                    term_reason = "active_time_exhausted"
                else:
                    term_reason = "technical_failure"
            close_query_budget(budget, terminal_reason=term_reason)
            current.budget_json = budget.model_dump(mode="json")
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
        updated_budget_json = run.budget_json
        if isinstance(run.budget_json, dict):
            try:
                rej_b = AnalysisQueryBudget.model_validate(run.budget_json)
                att = rej_b.attempts[-1].attempt_id if rej_b.attempts else None
                updated_budget_json = _close_sqlrun_budget(
                    rej_b,
                    terminal_reason="cancelled",
                    detail="USER_CANCELLED",
                    attempt_id=att,
                    release_reason="USER_CANCELLED",
                )
            except Exception:
                logger.debug(
                    "Could not close SQLRun budget on decision reject run_id=%s",
                    run.id,
                    exc_info=True,
                )
        async with get_session_factory()() as db:
            changed = await db.execute(
                update(SQLRun)
                .where(
                    SQLRun.id == run.id,
                    SQLRun.user_id == user_context.user_id,
                    SQLRun.status == "PENDING_APPROVAL",
                    SQLRun.dispatch_record_json.is_(None),
                )
                .values(
                    status="CANCELLED",
                    error_code="USER_CANCELLED",
                    error_message="Người dùng đã hủy truy vấn.",
                    budget_json=updated_budget_json,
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

    async def _fail_decision(
        target_status: str,
        error_code: str,
        message: str,
        *,
        audit_detail: str | None = None,
        budget_payload: dict[str, Any] | None = None,
    ) -> SQLRunResponse:
        now_err = utc_now()
        async with get_session_factory()() as db:
            changed = await db.execute(
                update(SQLRun)
                .where(
                    SQLRun.id == run.id,
                    SQLRun.user_id == user_context.user_id,
                    SQLRun.status == "PENDING_APPROVAL",
                    SQLRun.dispatch_record_json.is_(None),
                )
                .values(
                    status=target_status,
                    error_code=error_code,
                    error_message=message,
                    expires_at=None,
                    **(
                        {"budget_json": budget_payload}
                        if budget_payload is not None
                        else {}
                    ),
                    updated_at=now_err,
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
                    status="FAILED",
                    error_message=audit_detail or f"{error_code}: {message}",
                )
            )
        return _response_for_user(
            await _run_for_owner(run.id, user_context.user_id), user_context
        )

    if not isinstance(run.budget_json, dict):
        return await _fail_decision(
            "DB_ERROR",
            "LEGACY_BUDGET_UNVERIFIED",
            "Yêu cầu phê duyệt SQL cũ thiếu thông tin ngân sách thực thi và không thể tiếp tục.",
        )
    try:
        budget = AnalysisQueryBudget.model_validate(run.budget_json)
    except Exception:  # noqa: BLE001
        return await _fail_decision(
            "DB_ERROR",
            "LEGACY_BUDGET_UNVERIFIED",
            "Ngân sách thực thi SQL đã lưu không hợp lệ.",
        )

    sql_digest = sha256_sql(run.sql)
    if budget.binding.approved_sql_hash and budget.binding.approved_sql_hash != sql_digest:
        closed_b = _close_sqlrun_budget(
            budget, terminal_reason="binding_invalidated", detail="APPROVED_SQL_CHANGED"
        )
        return await _fail_decision(
            "DB_ERROR", "APPROVED_SQL_CHANGED",
            "Câu lệnh SQL đã thay đổi so với bản nháp được phê duyệt.",
            budget_payload=closed_b,
        )
    if not isinstance(run.source_identity_json, dict) or not run.source_identity_json:
        source_check = validate_approval_resume_source(run.source_identity_json)
        closed_b = _close_sqlrun_budget(
            budget, terminal_reason="binding_invalidated", detail=source_check.reason
        )
        return await _fail_decision(
            "DB_ERROR", source_check.reason or "SOURCE_INVALIDATED",
            "Nguồn dữ liệu đã hết hiệu lực. Hãy chạy lại truy vấn.",
            budget_payload=closed_b,
        )
    matched_attempt = next(
        (
            item
            for item in budget.attempts
            if item.status == "waiting_approval" and item.sql_hash == sql_digest
        ),
        None,
    )
    if matched_attempt is None or not approval_binding_matches(
        budget,
        scope="sql_run",
        owner=user_context.user_id,
        session=run.id,
        turn=run.id,
        sql_run=run.id,
        plan=run.id,
        task="manual_sql",
        attempt=matched_attempt.attempt_id if matched_attempt else None,
        approval=run.id,
        sql=run.sql,
        source=run.source_identity_json,
    ):
        closed_b = _close_sqlrun_budget(
            budget,
            terminal_reason="binding_invalidated",
            detail="LEGACY_BUDGET_UNVERIFIED",
            attempt_id=matched_attempt.attempt_id if matched_attempt else None,
        )
        return await _fail_decision(
            "DB_ERROR",
            "LEGACY_BUDGET_UNVERIFIED",
            "Slot thực thi hoặc ràng buộc ngân sách SQL không khớp.",
            budget_payload=closed_b,
        )

    ast_check = sanitize_and_validate_sql(
        run.sql,
        default_limit=get_settings().default_row_limit,
        restrict_external_functions=True,
        reject_row_references=True,
    )
    if not ast_check.is_valid:
        closed_b = _close_sqlrun_budget(
            budget,
            terminal_reason="safety_policy_blocked",
            detail=ast_check.error_type or "AST_VALIDATION_ERROR",
            attempt_id=matched_attempt.attempt_id,
        )
        return await _fail_decision(
            "BLOCKED_AST",
            ast_check.error_type or "AST_VALIDATION_ERROR",
            ast_check.error_message or "SQL không còn vượt qua kiểm duyệt AST.",
            budget_payload=closed_b,
        )
    if (ast_check.sanitized_sql or run.sql) != run.sql:
        closed_b = _close_sqlrun_budget(
            budget,
            terminal_reason="binding_invalidated",
            detail="APPROVED_SQL_CHANGED",
            attempt_id=matched_attempt.attempt_id,
        )
        return await _fail_decision(
            "DB_ERROR",
            "APPROVED_SQL_CHANGED",
            "Câu lệnh SQL đã thay đổi so với bản nháp được phê duyệt.",
            budget_payload=closed_b,
        )
    rbac_check = enforce_rbac_policy(
        tables_used=ast_check.tables_used,
        columns_used=ast_check.columns_used,
        user_context=user_context,
        has_star=ast_check.has_star,
    )
    if not rbac_check.is_allowed:
        closed_b = _close_sqlrun_budget(
            budget,
            terminal_reason="safety_policy_blocked",
            detail=rbac_check.error_type or "ROLE_RBAC_CHANGED",
            attempt_id=matched_attempt.attempt_id,
        )
        return await _fail_decision(
            "BLOCKED_RBAC",
            rbac_check.error_type or "ROLE_RBAC_CHANGED",
            rbac_check.error_message
            or "Quyền truy cập hiện tại không còn cho phép truy vấn SQL này.",
            budget_payload=closed_b,
        )

    if (
        budget.binding.role != user_context.role.value
        or budget.binding.policy_max_bytes != user_context.max_cost_bytes
    ):
        closed_b = _close_sqlrun_budget(
            budget,
            terminal_reason="binding_invalidated",
            detail="ROLE_BINDING_CHANGED",
            attempt_id=matched_attempt.attempt_id,
        )
        return await _fail_decision(
            "BLOCKED_RBAC",
            "ROLE_BINDING_CHANGED",
            "Quyền truy cập đã thay đổi. Hãy chạy lại truy vấn.",
            budget_payload=closed_b,
        )

    source_check = validate_approval_resume_source(run.source_identity_json)
    if not source_check.is_compatible:
        inv_msg = (
            "Yêu cầu phê duyệt đã hết hiệu lực do nguồn dữ liệu hoặc phiên bản chỉ số "
            f"không còn hợp lệ ({source_check.reason}). Hãy chạy lại truy vấn để tạo lượt mới."
        )
        closed_b = _close_sqlrun_budget(
            budget,
            terminal_reason="binding_invalidated",
            detail=source_check.reason or "SOURCE_INVALIDATED",
            attempt_id=matched_attempt.attempt_id,
        )
        return await _fail_decision(
            "DB_ERROR",
            source_check.reason or "SOURCE_INVALIDATED",
            inv_msg,
            audit_detail=f"{source_check.reason}: {source_check.detail or inv_msg}",
            budget_payload=closed_b,
        )

    resume_ok, resume_reason, resume_detail = resume_from_approval(budget)
    if not resume_ok:
        release_sql_attempt(
            budget,
            matched_attempt.attempt_id,
            reason=str(resume_reason or "recovery_budget_unavailable"),
            rejected_before_dispatch=False,
        )
        return await _fail_decision(
            "TIMEOUT" if resume_reason == "active_time_exhausted" else "DB_ERROR",
            (resume_reason or "RECOVERY_BUDGET_UNAVAILABLE").upper(),
            resume_detail
            or "Không thể tiếp tục truy vấn do ngân sách thực thi không thể xác minh.",
            budget_payload=budget.model_dump(mode="json"),
        )

    now = utc_now()
    dispatch_marker = {
        "dispatch_id": uuid4().hex,
        "attempt_id": matched_attempt.attempt_id,
        "sql_hash": sql_digest,
        "claimed_at": now.isoformat(),
    }
    async with get_session_factory()() as db:
        changed = await db.execute(
            update(SQLRun)
            .where(
                SQLRun.id == run.id,
                SQLRun.user_id == user_context.user_id,
                SQLRun.status == "PENDING_APPROVAL",
                SQLRun.dispatch_record_json.is_(None),
                SQLRun.updated_at == run.updated_at,
                SQLRun.expires_at.is_not(None),
                SQLRun.expires_at > now,
            )
            .values(
                status="RUNNING",
                approved_at=now,
                dispatch_record_json=dispatch_marker,
                budget_json=budget.model_dump(mode="json"),
                updated_at=now,
            )
        )
        await db.commit()
    if not changed.rowcount:
        return _response_for_user(
            await _run_for_owner(run.id, user_context.user_id), user_context
        )
    return await _execute_run(
        run.id,
        user_context,
        approved=True,
        expected_source_identity=run.source_identity_json,
        resumed_budget=budget,
        attempt_id=matched_attempt.attempt_id,
    )
