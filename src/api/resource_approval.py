"""Translate durable resource decisions into the chat turn contract."""

import asyncio
import logging
from datetime import UTC, datetime
from uuid import UUID

from src.agents.control_pipeline.pending_store import (
    APPROVAL_TTL_SECONDS,
    PendingApproval,
    get_pending_store,
)
from src.models.api_schemas import ApprovalPreview, ApprovalResponse, QueryResponse
from src.models.artifacts import AnalysisPlan, QueryArtifact, TableArtifact
from src.models.rbac import UserContext
from src.utils.audit_logger import AuditEvent, AuditStatus, log_audit_event

logger = logging.getLogger(__name__)


def _trace_approval(
    pending: PendingApproval,
    status: str,
    message: str,
    *,
    duration_ms: float | None = None,
) -> None:
    if not pending.turn_id:
        return
    from src.utils.turn_trace import emit_trace_event

    snapshot = pending.snapshot or {}
    prior_attempts = [
        event
        for event in snapshot.get("trace_events", [])
        if event.get("task_id") == pending.task_id
        and event.get("stage") == "sql_attempt"
    ]
    prior_attempt = prior_attempts[-1] if prior_attempts else {}
    attempt = prior_attempt.get("attempt")
    max_attempts = prior_attempt.get("max_attempts")
    task_description: str | None = None
    if plan := snapshot.get("plan"):
        task_data = next(
            (
                item
                for item in plan.get("tasks", [])
                if item.get("task_id") == pending.task_id
            ),
            {},
        )
        task_description = task_data.get("description")
        if attempt is None:
            attempt = int(task_data.get("retry_count", 0)) + 1
    if max_attempts is None:
        from src.agents.analytics.task_executor import MAX_TASK_RETRIES
        from src.config import get_settings

        max_attempts = min(max(0, get_settings().max_retries), MAX_TASK_RETRIES) + 1

    emit_trace_event(
        pending.session_id,
        pending.turn_id,
        stage="approval_execution",
        status=status,
        message=message,
        task_id=pending.task_id,
        task_description=task_description,
        attempt=attempt,
        max_attempts=max_attempts,
        duration_ms=duration_ms,
    )


def audit_decision(
    pending: PendingApproval, status: AuditStatus, message: str | None = None
) -> None:
    context = pending.user_context
    log_audit_event(
        AuditEvent(
            session_id=pending.session_id,
            turn_id=pending.turn_id,
            task_id=pending.task_id,
            approval_id=pending.approval_id,
            user_id=context.user_id,
            role=context.role.value,
            question=(pending.snapshot or {}).get("question", ""),
            sql=pending.sql,
            status=status,
            error_message=message,
        )
    )


def turn_response(
    approval: PendingApproval, status: str, message: str
) -> QueryResponse:
    snapshot = approval.snapshot or {}
    result = approval.execution_result or {}
    plan = AnalysisPlan.model_validate(snapshot["plan"])
    artifacts = [QueryArtifact.model_validate(item) for item in snapshot["artifacts"]]
    if task_result := result.get("artifact"):
        artifact = QueryArtifact.model_validate(task_result)
        artifacts = [item for item in artifacts if item.task_id != artifact.task_id]
        artifacts.append(artifact)
        for task in plan.tasks:
            if task.task_id == artifact.task_id:
                task.query_artifact = artifact
                task.status = "COMPLETED" if artifact.status == "SUCCESS" else "FAILED"
                if task.status == "FAILED":
                    task.skip_reason = artifact.error_message or message
    pending = status in {"PENDING_APPROVAL", "PROCESSING_APPROVAL"}
    if not pending:
        for task in plan.tasks:
            if task.status in {"PLANNED", "BLOCKED_HITL"}:
                task.status = "SKIPPED"
                task.skip_reason = message
    executed = [item for item in artifacts if item.status == "SUCCESS"]
    preview = None
    if pending and approval.status == "PENDING":
        preview = ApprovalPreview(
            approval_id=approval.approval_id,
            session_id=approval.session_id,
            turn_id=approval.turn_id,
            task_id=approval.task_id,
            reason=approval.reason,
            sql_preview=approval.sql,
            estimated_bytes=approval.estimated_bytes,
            estimated_rows=approval.estimated_rows,
            expires_at=datetime.fromtimestamp(
                approval.created_at + APPROVAL_TTL_SECONDS, UTC
            ).isoformat(),
        )
    primary = executed[0] if executed else None
    return QueryResponse(
        session_id=approval.session_id,
        turn_id=approval.turn_id,
        question=snapshot["question"],
        status=status,
        final_answer=message,
        approval=preview,
        approval_id=approval.approval_id if pending else None,
        requires_hitl=preview is not None,
        estimated_cost_bytes=preview.estimated_bytes if preview else None,
        sql=primary.sql if primary else (preview.sql_preview if preview else None),
        data=primary.data if primary else None,
        columns=primary.columns if primary else None,
        tasks=[
            {
                **task.model_dump(mode="json", exclude={"query_artifact"}),
                "execution_status": task.query_artifact.status if task.query_artifact else None,
            }
            for task in plan.tasks
        ],
        artifacts=executed,
        trace_events=snapshot.get("trace_events", []),
        response_package={
            "artifacts": [
                {
                    **TableArtifact(
                        title=f"Kết quả {item.task_id}",
                        columns=item.columns,
                        rows=item.data,
                        total_row_count=item.row_count,
                    ).model_dump(mode="json"),
                    "task_id": item.task_id,
                }
                for item in executed
            ],
            "executed_queries": [
                {"task_id": item.task_id, "sql": item.sql} for item in executed
            ],
        },
        is_partial=bool(executed) and status not in {"SUCCESS", "COMPLETED"},
    )


def decision_response(
    approval: PendingApproval, turn: QueryResponse
) -> ApprovalResponse:
    result = approval.execution_result or {}
    processing = (
        turn.status == "PROCESSING_APPROVAL"
        and turn.approval_id == approval.approval_id
    )
    return ApprovalResponse(
        session_id=approval.session_id,
        turn_id=approval.turn_id,
        task_id=approval.task_id,
        approval_id=approval.approval_id,
        approved=bool(result.get("approved", approval.status == "PROCESSING")),
        status="PROCESSING" if processing else result.get("status", approval.status),
        message=result.get("message", turn.final_answer or turn.status),
        data=result.get("data"),
        columns=result.get("columns"),
        turn=turn,
    )


async def continue_approval(pending: PendingApproval, context: UserContext) -> None:
    from src.agents.analytics.graph import build_analytics_graph
    from src.agents.control_pipeline import run_control_pipeline
    from src.utils.response_assembler import assemble_query_response

    store = get_pending_store()
    snapshot = pending.snapshot
    plan = AnalysisPlan.model_validate(snapshot["plan"])
    task = next(item for item in plan.tasks if item.task_id == pending.task_id)
    execution_started = asyncio.get_running_loop().time()
    _trace_approval(pending, "running", "Đang thực thi truy vấn đã được xác nhận.")
    try:
        output = await asyncio.to_thread(
            run_control_pipeline,
            sql=pending.sql,
            approved_sql=pending.sql,
            user_context=context.model_copy(
                update={
                    "task_id": task.task_id,
                    "approval_id": pending.approval_id,
                }
            ),
            session_id=context.session_id,
            question=task.description,
        )
    except Exception:
        logger.exception("Control pipeline failed for approval %s", pending.approval_id)
        message = "Lỗi khi thực thi truy vấn sau xác nhận."
        _trace_approval(
            pending,
            "failed",
            "Không thể thực thi truy vấn sau khi xác nhận.",
            duration_ms=(asyncio.get_running_loop().time() - execution_started) * 1000,
        )
        if store.transition_chat(
            pending,
            "FAILED",
            result={
                "approved": True,
                "status": "FAILED",
                "message": message,
            },
        ):
            audit_decision(pending, "FAILED", message)
        return
    status = output["status"]
    _trace_approval(
        pending,
        "completed" if status == "SUCCESS" else ("waiting" if status == "BLOCKED_HITL" else "failed"),
        "Truy vấn đã thực thi thành công." if status == "SUCCESS" else (
            "Truy vấn cần xác nhận tài nguyên mới." if status == "BLOCKED_HITL" else "Truy vấn chưa thể hoàn tất."
        ),
        duration_ms=(asyncio.get_running_loop().time() - execution_started) * 1000,
    )
    result = {
        "approved": True,
        "status": status,
        "message": output.get("error_message") or "Truy vấn đã thực thi.",
    }
    if status == "BLOCKED_HITL" and output.get("sanitized_sql"):
        replacement = PendingApproval(
            session_id=pending.session_id,
            turn_id=pending.turn_id,
            task_id=pending.task_id,
            plan_id=pending.plan_id,
            user_context=context,
            snapshot=snapshot,
            source_approval_id=pending.approval_id,
            sql=output["sanitized_sql"],
            reason=output.get("hitl_reason"),
            estimated_bytes=output["bytes_scanned"],
            estimated_rows=output.get("estimated_rows"),
        )
        result["next_id"] = replacement.approval_id
        store.save(replacement)
        store.transition_chat(pending, "FAILED", result=result)
        return
    else:
        task.status = "COMPLETED" if status == "SUCCESS" else "FAILED"
        artifact = QueryArtifact(
            task_id=task.task_id,
            sql=output.get("sanitized_sql") or pending.sql,
            status=status
            if status
            in {
                "SUCCESS",
                "BLOCKED_AST",
                "BLOCKED_RBAC",
                "BLOCKED_COST",
                "DB_ERROR",
                "TIMEOUT",
                "SEMANTIC_ERROR",
            }
            else "DB_ERROR",
            data=output.get("data") or [],
            columns=output.get("columns") or [],
            row_count=output.get("row_count", 0),
            execution_time_ms=output.get("execution_time_ms", 0),
            tables_used=output.get("tables_used") or [],
            columns_used=output.get("columns_used") or [],
            error_message=output.get("error_message"),
        )
        task.query_artifact = artifact
        result["artifact"] = artifact.model_dump(mode="json")
        if status == "SUCCESS":
            result["data"] = result["artifact"]["data"]
            result["columns"] = artifact.columns
    terminal = "APPROVED" if status == "SUCCESS" else "FAILED"
    if not store.transition_chat(pending, terminal, result=result):
        return
    if status != "SUCCESS":
        return
    saved = store.get(approval_id=pending.approval_id)
    artifacts = [
        QueryArtifact.model_validate(item)
        for item in snapshot["artifacts"]
        if item["task_id"] != task.task_id
    ]
    artifacts.append(artifact)
    try:
        state = await build_analytics_graph().ainvoke(
            {
                "question": snapshot["question"],
                "analysis_mode": snapshot["analysis_mode"],
                "plan": plan,
                "artifacts": artifacts,
                "user_context": context.model_copy(
                    update={"approval_id": pending.approval_id}
                ),
                "session_id": pending.session_id,
            }
        )
        next_pending = store.chat_pending(
            pending.session_id, pending.turn_id, pending.approval_id
        )
        if next_pending:
            result["next_id"] = next_pending.approval_id
        else:
            response = assemble_query_response(
                result=state,
                question=snapshot["question"],
                session_id=pending.session_id,
                elapsed_ms=0,
                user_context=context,
                pending_since=pending.created_at,
            )
            response.turn_id = UUID(pending.turn_id)
            executed = [
                item for item in state.get("artifacts", []) if item.status == "SUCCESS"
            ]
            response.artifacts = executed
            response.is_partial = bool(executed) and (
                response.status == "PARTIAL"
                or any(item.status != "COMPLETED" for item in state["plan"].tasks)
            )
            if response.is_partial:
                response.status = "PARTIAL"
            if response.response_package is not None:
                if response.is_partial:
                    response.response_package["status"] = "PARTIAL"
                response.response_package["executed_queries"] = [
                    {"task_id": item.task_id, "sql": item.sql}
                    for item in executed
                ]
            result["turn"] = response.model_dump(mode="json")
        store.transition_chat(saved, terminal, result=result)
    except Exception:
        logger.exception(
            "Analytics continuation failed for approval %s", pending.approval_id
        )
