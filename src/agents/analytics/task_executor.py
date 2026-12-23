"""Task Executor Node (Component 2.3).

Thực thi một AnalysisTask đơn lẻ qua toàn bộ chu trình Text-to-SQL:
Schema Retriever -> SQL Generator -> Control Pipeline -> QueryArtifact.
Hỗ trợ cơ chế Self-Correction tối đa 3 lần retry theo kiến trúc v4.0.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
from dataclasses import dataclass
from typing import Any

from src.agents.analytics.intent import validate_approval_resume_source
from src.agents.analytics.query_budget import (
    BudgetExhaustedError,
    arun_with_budget_deadline,
    begin_sql_generation,
    canonical_budget_task_key,
    create_query_budget,
    get_active_query_budget,
    is_execution_cancelled,
    is_non_retryable_policy_violation,
    mark_attempt_waiting_approval,
    record_pre_dispatch_rejection,
    release_sql_attempt,
    remaining_active_seconds,
    reserve_sql_attempt,
    reserve_task,
    summarize_query_budget,
)
from src.agents.analytics.semantic_validator import (
    SemanticValidationResult,
    validate_execution_semantics,
)
from src.agents.control_pipeline import (
    get_control_pipeline_graph_singleton,
    run_control_pipeline,
)
from src.agents.schema_retriever import retrieve_schema_context
from src.agents.sql_generator import agenerate_sql, agenerate_sql_direct
from src.models.artifacts import AnalysisTask, QueryArtifact
from src.models.rbac import UserContext
from src.models.state import ControlPipelineOutput, SQLGenerationResult
from src.utils.audit_logger import AuditEvent, log_audit_event

logger = logging.getLogger(__name__)

MAX_TASK_RETRIES = 3


def _trace_task(
    user_context: UserContext,
    task: AnalysisTask,
    stage: str,
    status: str,
    message: str,
    *,
    attempt: int | None = None,
    attempt_id: str | None = None,
    attempt_kind: str | None = None,
    max_attempts: int | None = None,
    duration_ms: float | None = None,
    budget: Any = None,
) -> None:
    if user_context.turn_id:
        from src.utils.turn_trace import emit_trace_event

        summary = summarize_query_budget(budget) if budget is not None else None
        emit_trace_event(
            user_context.session_id,
            user_context.turn_id,
            stage=stage,
            status=status,
            message=message,
            task_id=task.task_id,
            task_description=task.description,
            attempt=attempt,
            max_attempts=max_attempts,
            duration_ms=duration_ms,
            attempt_id=attempt_id,
            attempt_kind=attempt_kind,
            sql_dispatched_count=summary["counters"]["sql_dispatched_count"]
            if summary
            else None,
            active_elapsed_ms=summary["timing"]["elapsed_active_ms"]
            if summary
            else None,
            waiting_approval_ms=summary["timing"]["waiting_approval_ms"]
            if summary
            else None,
            terminal_reason=(
                summary.get("terminal_reason") or summary.get("stopped_reason")
            )
            if summary
            else None,
        )


def _build_task_prompt(
    task: AnalysisTask,
    prior_artifacts: list[QueryArtifact] | None = None,
) -> str:
    """Tạo câu hỏi phân tích có nhúng ngữ cảnh từ các tasks đã chạy trước đó."""
    prompt = f"Mục tiêu phân tích: {task.description}"
    if prior_artifacts:
        summaries = []
        for a in prior_artifacts:
            sample_preview = str(a.data[:2]) if a.data else "[]"
            summaries.append(
                f"- Task {a.task_id} [{a.status}]: SQL: {a.sql} | Rows: {a.row_count} | Dữ liệu mẫu: {sample_preview}"
            )
        prompt += "\n\nNgữ cảnh số liệu từ các bước trước:\n" + "\n".join(summaries)
    return prompt


def _map_pipeline_status(output: ControlPipelineOutput) -> str:
    """Ánh xạ trạng thái từ ControlPipelineOutput sang trạng thái của QueryArtifact."""
    if output.get("is_valid"):
        return "SUCCESS"
    if output.get("status") == "SEMANTIC_ERROR":
        return "SEMANTIC_ERROR"

    if output.get("hitl_required") and output.get("hitl_approved") is False:
        return "BLOCKED_HITL"

    if output.get("connector_quarantined") or output.get("error_type") in {
        "CLEANUP_INCOMPLETE_QUARANTINED",
        "CONNECTOR_QUARANTINED",
    }:
        return "DB_ERROR"

    actionable = str(output.get("actionable_feedback") or "")
    if "AST" in actionable or "không an toàn" in actionable:
        return "BLOCKED_AST"
    if "RBAC" in actionable or "quyền" in actionable:
        return "BLOCKED_RBAC"
    if "chi phí" in actionable.lower() or "cost" in actionable.lower():
        return "BLOCKED_COST"
    if "timeout" in actionable.lower():
        return "TIMEOUT"

    return "DB_ERROR"


def _resolve_hitl_baseline_identity(
    pipeline_output: ControlPipelineOutput,
    *,
    has_continuation_expectation: bool,
    expected_source_identity: dict[str, Any] | None,
    expected_snapshot: dict[str, Any] | None,
) -> tuple[dict[str, Any] | None, str | None, str | None]:
    """Bind pre-HITL source identity and fail closed if source drifted before save."""
    from src.models.analysis import SourceIdentity
    from src.utils.db_connector import get_current_source_identity

    try:
        post_identity = get_current_source_identity()
    except Exception:  # noqa: BLE001
        post_identity = None
    if post_identity is None:
        return (
            None,
            "source_identity_unavailable",
            "Current source identity is unavailable before PendingApproval save.",
        )

    baseline_snapshot = (
        expected_snapshot
        if has_continuation_expectation and isinstance(expected_snapshot, dict)
        else None
    )
    if "captured_source_identity" in pipeline_output:
        raw_captured = pipeline_output.get("captured_source_identity")
        if raw_captured is None:
            return (
                None,
                "approval_source_provenance_missing",
                "Control pipeline returned empty captured_source_identity before HITL save.",
            )
        try:
            captured_model = (
                raw_captured
                if isinstance(raw_captured, SourceIdentity)
                else SourceIdentity.model_validate(raw_captured)
            )
        except Exception as exc:  # noqa: BLE001
            return (
                None,
                "approval_source_provenance_invalid",
                f"Captured source_identity before HITL save is invalid: {exc}",
            )
        if captured_model.is_trusted is not True:
            return (
                None,
                "previous_source_untrusted",
                "Captured source_identity before HITL save is untrusted.",
            )
        if has_continuation_expectation:
            cap_check = validate_approval_resume_source(
                expected_source_identity,
                snapshot=baseline_snapshot,
                current_identity=captured_model,
            )
            if not cap_check.is_compatible:
                reason = cap_check.reason or "source_invalidated"
                return (
                    None,
                    reason,
                    cap_check.detail
                    or "Nguồn dữ liệu đã thay đổi trước khi tạo yêu cầu phê duyệt.",
                )
            baseline_identity: dict[str, Any] | None = expected_source_identity
        else:
            baseline_identity = captured_model.model_dump(mode="json")
    elif has_continuation_expectation:
        baseline_identity = expected_source_identity
    else:
        baseline_identity = post_identity.model_dump(mode="json")

    drift_check = validate_approval_resume_source(
        baseline_identity,
        snapshot=baseline_snapshot,
        current_identity=post_identity,
    )
    if not drift_check.is_compatible:
        reason = drift_check.reason or "source_invalidated"
        return (
            None,
            reason,
            drift_check.detail
            or "Nguồn dữ liệu hoặc phiên bản chỉ số đã thay đổi trước khi tạo yêu cầu phê duyệt.",
        )

    snap_identity = (
        baseline_snapshot.get("source_identity")
        if isinstance(baseline_snapshot, dict)
        else None
    )
    if isinstance(baseline_identity, dict):
        stamped = SourceIdentity.model_validate(baseline_identity).model_dump(
            mode="json"
        )
    elif isinstance(snap_identity, dict):
        stamped = SourceIdentity.model_validate(snap_identity).model_dump(mode="json")
    else:
        return (
            None,
            "approval_source_provenance_missing",
            "Missing baseline source_identity for PendingApproval.",
        )
    return stamped, None, None


def _hydrate_approved_pending_result(
    task: AnalysisTask, user_context: UserContext
) -> QueryArtifact | None:
    """Resume a previously approved non-turn task after provenance validation."""
    # 0. Kiểm tra nếu task này đã được phê duyệt HITL trước đó (Resume từ Persistent Store)
    from src.agents.control_pipeline.pending_store import (
        consume_pending_approval,
        get_pending_approval,
        get_pending_store,
    )

    q_hash = hashlib.sha256(task.description.encode()).hexdigest()[:16]
    approved_pending = get_pending_approval(
        session_id=user_context.session_id,
        task_id=task.task_id,
        plan_id=task.plan_id,
        question_hash=q_hash,
        status="APPROVED",
        consumed=False,
    )
    # Fallback kiểm tra nếu approval không có plan_id (từ request đơn lẻ hoặc test)
    if not approved_pending and not task.plan_id:
        approved_pending = get_pending_approval(
            session_id=user_context.session_id,
            task_id=task.task_id,
            status="APPROVED",
            consumed=False,
        )

    if (
        approved_pending
        and not approved_pending.turn_id
        and not user_context.turn_id
        and approved_pending.execution_result
    ):
        hydrate_check = validate_approval_resume_source(
            approved_pending.source_identity,
            snapshot=approved_pending.snapshot,
        )
        if not hydrate_check.is_compatible:
            get_pending_store().invalidate_stale_approved(
                approved_pending.approval_id,
                f"{hydrate_check.reason}: {hydrate_check.detail or 'stale non-turn approval'}",
            )
        elif consume_pending_approval(approved_pending.approval_id):
            logger.info(
                "Task %s (plan %s) đã được phê duyệt HITL trước đó. Nạp lại kết quả thực thi bền vững và đánh dấu consumed.",
                task.task_id,
                task.plan_id,
            )
            exec_res = approved_pending.execution_result
            task.status = "SUCCESS" if exec_res.get("success", True) else "FAILED"
            return QueryArtifact(
                task_id=task.task_id,
                sql=approved_pending.sql,
                dialect="duckdb",
                explanation="Kết quả thực thi từ phê duyệt Quản trị viên (HITL Approved).",
                tables_used=approved_pending.tables_used,
                columns_used=[],
                status=task.status,
                data=exec_res.get("data", []),
                columns=exec_res.get("columns", []),
                row_count=exec_res.get("row_count", len(exec_res.get("data", []))),
                execution_time_ms=exec_res.get("execution_time_ms", 0.0),
                error_message=exec_res.get("error_message"),
                data_schema_version=exec_res.get("data_schema_version"),
                data_encoding=exec_res.get("data_encoding"),
                column_types=exec_res.get("column_types") or {},
            )


def _build_retry_exhausted_artifact(
    task_id: str,
    last_sql: str,
    last_pipeline_output: ControlPipelineOutput | None,
) -> QueryArtifact:
    """Map the final failed pipeline result to the task's terminal artifact."""
    status_str = _map_pipeline_status(last_pipeline_output or {})
    error_msg = (
        last_pipeline_output.get("actionable_feedback")
        if last_pipeline_output
        else "Vượt quá số lần thử tự sửa lỗi (Max retries exceeded)."
    )
    return QueryArtifact(
        task_id=task_id,
        sql=last_sql,
        status=status_str,
        data=[],
        columns=[],
        row_count=0,
        execution_time_ms=(
            last_pipeline_output.get("execution_time_ms", 0.0)
            if last_pipeline_output
            else 0.0
        ),
        error_message=error_msg,
    )


@dataclass(frozen=True)
class _TaskAttemptResult:
    artifact: QueryArtifact | None
    error_context: dict[str, Any] | None
    last_sql: str
    last_pipeline_output: ControlPipelineOutput | None


async def _execute_task_attempt(
    *,
    task: AnalysisTask,
    user_context: UserContext,
    active_budget: Any,
    attempt: int,
    effective_max_retries: int,
    max_attempts: int,
    mode: str | None,
    question: str,
    schema_context: str,
    expected_source_identity: dict[str, Any] | None,
    expected_snapshot: dict[str, Any] | None,
    processing_approval_id: str | None,
    processing_owner: str | None,
    effective_ctx: Any,
    effective_reqs: Any,
    error_context: dict[str, Any] | None,
    last_sql: str,
    last_pipeline_output: ControlPipelineOutput | None,
) -> _TaskAttemptResult:
    """Execute one bounded SQL attempt; the caller owns the outer retry loop."""
    is_retry = attempt > 0
    gen_ok, gen_deny = begin_sql_generation(
        active_budget, task.task_id, is_retry=is_retry, plan_id=task.plan_id
    )
    if not gen_ok:
        _trace_task(
            user_context,
            task,
            "sql_attempt",
            "blocked",
            f"Không thể tiếp tục sinh SQL do ngân sách ({gen_deny}).",
            attempt=attempt + 1,
            max_attempts=max_attempts,
            budget=active_budget,
        )
        task.status = "FAILED"
        artifact = QueryArtifact(
            task_id=task.task_id,
            sql=last_sql,
            status="TIMEOUT" if gen_deny == "active_time_exhausted" else "BLOCKED_COST",
            error_message=f"Dừng thực thi nhiệm vụ do giới hạn ngân sách ({gen_deny}).",
        )
        task.query_artifact = artifact
        return _TaskAttemptResult(
            artifact, error_context, last_sql, last_pipeline_output
        )
    task.retry_count = active_budget.task_retry_counts.get(
        canonical_budget_task_key(task.task_id, task.plan_id), attempt
    )
    logger.info(
        "Thực thi task %s (Attempt %d/%d, retry=%d): %s",
        task.task_id,
        attempt + 1,
        max_attempts,
        task.retry_count,
        task.description,
    )

    # 2. Sinh câu lệnh SQL bất đồng bộ dưới deadline ngân sách
    generation_started = time.perf_counter()
    _trace_task(
        user_context,
        task,
        "sql_generation",
        "running",
        "Đang sinh câu lệnh SQL.",
        attempt=attempt + 1,
        max_attempts=max_attempts,
        budget=active_budget,
    )
    try:
        if mode == "DIRECT" and attempt == 0 and not error_context:
            sql_result: SQLGenerationResult = await arun_with_budget_deadline(
                active_budget,
                stage="sql_generation_direct",
                coro_factory=lambda ec=error_context: agenerate_sql_direct(
                    question=question,
                    schema_context=schema_context,
                    error_context=ec,
                ),
                is_remote_provider=True,
            )
        else:
            sql_result = await arun_with_budget_deadline(
                active_budget,
                stage="sql_generation",
                coro_factory=lambda ec=error_context: agenerate_sql(
                    question=question,
                    schema_context=schema_context,
                    error_context=ec,
                ),
                is_remote_provider=True,
            )
    except BudgetExhaustedError as exc:
        _trace_task(
            user_context,
            task,
            "sql_generation",
            "failed",
            f"Hết ngân sách thời gian khi sinh SQL ({exc.reason}).",
            attempt=attempt + 1,
            max_attempts=max_attempts,
            duration_ms=(time.perf_counter() - generation_started) * 1000,
            budget=active_budget,
        )
        task.status = "FAILED"
        artifact = QueryArtifact(
            task_id=task.task_id,
            sql=last_sql,
            status="TIMEOUT",
            error_message=exc.detail,
        )
        task.query_artifact = artifact
        return _TaskAttemptResult(
            artifact, error_context, last_sql, last_pipeline_output
        )
    except Exception as gen_exc:  # noqa: BLE001
        err_msg = (
            f"Lỗi sinh/parse SQL trước kiểm duyệt: {type(gen_exc).__name__}: {gen_exc}"
        )
        record_pre_dispatch_rejection(
            active_budget,
            plan_id=task.plan_id,
            task_id=task.task_id,
            kind="retry" if is_retry else "primary",
            sql=last_sql,
            reason=f"SQL_GENERATION_FAILED:{type(gen_exc).__name__}",
        )
        log_audit_event(
            AuditEvent(
                session_id=user_context.session_id,
                turn_id=user_context.turn_id,
                task_id=task.task_id,
                user_id=user_context.user_id,
                role=user_context.role.value
                if hasattr(user_context.role, "value")
                else str(user_context.role),
                question=task.description,
                sql=last_sql,
                status="BLOCKED_AST",
                error_message=err_msg,
            )
        )
        _trace_task(
            user_context,
            task,
            "sql_generation",
            "failed",
            err_msg,
            attempt=attempt + 1,
            max_attempts=max_attempts,
            duration_ms=(time.perf_counter() - generation_started) * 1000,
            budget=active_budget,
        )
        if attempt < effective_max_retries and not is_execution_cancelled(
            active_budget
        ):
            error_context = {
                "failed_sql": last_sql,
                "error_type": "SQL_GENERATION_ERROR",
                "error_message": err_msg,
                "actionable_feedback": "Hãy xuất ra đúng 1 câu lệnh SELECT hợp lệ theo DuckDB.",
            }
            return _TaskAttemptResult(
                None, error_context, last_sql, last_pipeline_output
            )
        active_budget.stopped_reason = (
            active_budget.stopped_reason or "retry_budget_exhausted"
        )
        task.status = "FAILED"
        artifact = QueryArtifact(
            task_id=task.task_id,
            sql=last_sql,
            status="BLOCKED_AST",
            error_message=err_msg,
        )
        task.query_artifact = artifact
        return _TaskAttemptResult(
            artifact, error_context, last_sql, last_pipeline_output
        )
    last_sql = sql_result.sql
    attempt_kind = "retry" if is_retry else "primary"
    if not last_sql or not last_sql.strip():
        err_msg = "SQL Generator trả về câu lệnh rỗng trước dispatch."
        record_pre_dispatch_rejection(
            active_budget,
            plan_id=task.plan_id,
            task_id=task.task_id,
            kind=attempt_kind,
            sql="",
            reason="EMPTY_SQL_PRECHECK",
        )
        log_audit_event(
            AuditEvent(
                session_id=user_context.session_id,
                turn_id=user_context.turn_id,
                task_id=task.task_id,
                user_id=user_context.user_id,
                role=user_context.role.value
                if hasattr(user_context.role, "value")
                else str(user_context.role),
                question=task.description,
                sql="",
                status="BLOCKED_AST",
                error_message=err_msg,
            )
        )
        if attempt < effective_max_retries and not is_execution_cancelled(
            active_budget
        ):
            error_context = {
                "failed_sql": "",
                "error_type": "EMPTY_SQL_PRECHECK",
                "error_message": err_msg,
                "actionable_feedback": "Câu SQL không được để trống; hãy sinh một câu SELECT hợp lệ.",
            }
            return _TaskAttemptResult(
                None, error_context, last_sql, last_pipeline_output
            )
        active_budget.stopped_reason = (
            active_budget.stopped_reason or "retry_budget_exhausted"
        )
        task.status = "FAILED"
        artifact = QueryArtifact(
            task_id=task.task_id,
            sql="",
            status="BLOCKED_AST",
            error_message=err_msg,
        )
        task.query_artifact = artifact
        return _TaskAttemptResult(
            artifact, error_context, last_sql, last_pipeline_output
        )
    _trace_task(
        user_context,
        task,
        "sql_generation",
        "completed",
        "Đã tạo câu lệnh SQL.",
        attempt=attempt + 1,
        max_attempts=max_attempts,
        duration_ms=(time.perf_counter() - generation_started) * 1000,
        budget=active_budget,
    )

    # 2b. G4 Pre-execution deterministic AST verification (before warehouse dispatch)
    from src.agents.analytics.verification import verify_sql_pre_execution

    pre_ver = verify_sql_pre_execution(
        last_sql,
        effective_ctx,
        task=task,
        requirements=effective_reqs,
        is_multi_step=(mode == "MULTI_STEP"),
    )
    if not pre_ver.is_accepted:
        first_code = (
            pre_ver.findings[0].code if pre_ver.findings else "PRE_EXEC_VERIFICATION"
        )
        pre_feedback = (
            pre_ver.feedback_message
            or "Câu lệnh SQL mâu thuẫn với phạm vi/định nghĩa phân tích."
        )
        record_pre_dispatch_rejection(
            active_budget,
            plan_id=task.plan_id,
            task_id=task.task_id,
            kind=attempt_kind,
            sql=last_sql,
            reason=f"PRE_EXEC:{first_code}",
        )
        log_audit_event(
            AuditEvent(
                session_id=user_context.session_id,
                turn_id=user_context.turn_id,
                task_id=task.task_id,
                user_id=user_context.user_id,
                role=user_context.role.value
                if hasattr(user_context.role, "value")
                else str(user_context.role),
                question=task.description,
                sql=last_sql,
                status="SEMANTIC_ERROR",
                error_message=pre_feedback,
            )
        )
        _trace_task(
            user_context,
            task,
            "pre_execution_verification",
            "retrying" if attempt < effective_max_retries else "failed",
            f"Kiểm duyệt tiền thực thi phát hiện mâu thuẫn ({first_code}).",
            attempt=attempt + 1,
            max_attempts=max_attempts,
            budget=active_budget,
        )
        if attempt < effective_max_retries and not is_execution_cancelled(
            active_budget
        ):
            error_context = {
                "failed_sql": last_sql,
                "error_type": first_code,
                "error_message": pre_feedback,
                "actionable_feedback": pre_feedback,
            }
            return _TaskAttemptResult(
                None, error_context, last_sql, last_pipeline_output
            )
        active_budget.stopped_reason = (
            active_budget.stopped_reason or "retry_budget_exhausted"
        )
        task.status = "FAILED"
        artifact = QueryArtifact(
            task_id=task.task_id,
            sql=last_sql,
            status="SEMANTIC_ERROR",
            error_message=pre_feedback,
        )
        task.query_artifact = artifact
        return _TaskAttemptResult(
            artifact, error_context, last_sql, last_pipeline_output
        )
    # 3. Reserve slot trước dispatch và chạy qua Control Pipeline
    reserved_attempt, reserve_deny = reserve_sql_attempt(
        active_budget,
        plan_id=task.plan_id,
        task_id=task.task_id,
        kind=attempt_kind,
        sql=last_sql,
    )
    if reserved_attempt is None:
        _trace_task(
            user_context,
            task,
            "sql_attempt",
            "blocked",
            f"Chặn trước dispatch do ngân sách ({reserve_deny}).",
            attempt=attempt + 1,
            max_attempts=max_attempts,
            budget=active_budget,
        )
        task.status = "FAILED"
        artifact = QueryArtifact(
            task_id=task.task_id,
            sql=last_sql,
            status="TIMEOUT"
            if reserve_deny == "active_time_exhausted"
            else "BLOCKED_COST",
            error_message=f"Đã đạt giới hạn ngân sách SQL ({reserve_deny}).",
        )
        task.query_artifact = artifact
        return _TaskAttemptResult(
            artifact, error_context, last_sql, last_pipeline_output
        )
    control_started = time.perf_counter()
    _trace_task(
        user_context,
        task,
        "sql_control_execution",
        "running",
        "Đang kiểm tra chính sách và thực thi truy vấn.",
        attempt=attempt + 1,
        attempt_id=reserved_attempt.attempt_id,
        attempt_kind=attempt_kind,
        max_attempts=max_attempts,
        budget=active_budget,
    )
    has_continuation_expectation = expected_source_identity is not None or (
        isinstance(expected_snapshot, dict)
        and expected_snapshot.get("source_identity") is not None
    )

    pipeline_kwargs: dict[str, Any] = {
        "graph": get_control_pipeline_graph_singleton(),
        "sql": sql_result.sql,
        "user_context": user_context,
        "session_id": user_context.session_id,
        "question": task.description,
        "query_budget": active_budget,
        "attempt_id": reserved_attempt.attempt_id,
        "analysis_plan_id": task.plan_id,
        "analysis_task_id": task.task_id,
    }
    if processing_approval_id is not None:
        pipeline_kwargs["processing_approval_id"] = processing_approval_id
    if processing_owner is not None:
        pipeline_kwargs["processing_owner"] = processing_owner
    if expected_source_identity is not None:
        pipeline_kwargs["expected_source_identity"] = expected_source_identity
    if expected_snapshot is not None:
        pipeline_kwargs["expected_snapshot"] = expected_snapshot

    try:
        pipeline_output: ControlPipelineOutput = await arun_with_budget_deadline(
            active_budget,
            stage="sql_control_execution",
            sync_fn=lambda pk=pipeline_kwargs: run_control_pipeline(**pk),
        )
    except BudgetExhaustedError as exc:
        release_sql_attempt(
            active_budget,
            reserved_attempt.attempt_id,
            reason=exc.reason,
            rejected_before_dispatch=True,
        )
        _trace_task(
            user_context,
            task,
            "sql_control_execution",
            "failed",
            f"Hết ngân sách thời gian khi kiểm duyệt/thực thi ({exc.reason}).",
            attempt=attempt + 1,
            attempt_id=reserved_attempt.attempt_id,
            attempt_kind=attempt_kind,
            max_attempts=max_attempts,
            duration_ms=(time.perf_counter() - control_started) * 1000,
            budget=active_budget,
        )
        task.status = "FAILED"
        artifact = QueryArtifact(
            task_id=task.task_id,
            attempt_id=reserved_attempt.attempt_id,
            sql=last_sql,
            status="TIMEOUT",
            error_message=exc.detail,
        )
        task.query_artifact = artifact
        return _TaskAttemptResult(
            artifact, error_context, last_sql, last_pipeline_output
        )
    last_pipeline_output = pipeline_output
    output_status = pipeline_output.get("status")
    if output_status != "BLOCKED_HITL" and reserved_attempt.status == "reserved":
        release_sql_attempt(
            active_budget,
            reserved_attempt.attempt_id,
            reason=str(
                pipeline_output.get("error_type")
                or output_status
                or "rejected_before_dispatch"
            ),
            rejected_before_dispatch=True,
        )
    if inv_reason := pipeline_output.get("invalidation_reason"):
        inv_msg = (
            pipeline_output.get("error_message")
            or f"Nguồn dữ liệu hoặc phiên bản chỉ số đã thay đổi ({inv_reason})."
        )
        _trace_task(
            user_context,
            task,
            "sql_control_execution",
            "blocked",
            "Truy vấn bị hủy do nguồn dữ liệu hoặc phiên bản chỉ số đã thay đổi.",
            attempt=attempt + 1,
            attempt_id=reserved_attempt.attempt_id,
            attempt_kind=attempt_kind,
            max_attempts=max_attempts,
            duration_ms=(time.perf_counter() - control_started) * 1000,
            budget=active_budget,
        )
        _trace_task(
            user_context,
            task,
            "sql_attempt",
            "failed",
            f"Hủy thử SQL do nguồn dữ liệu hoặc chỉ số đã thay đổi ({inv_reason}).",
            attempt=attempt + 1,
            attempt_id=reserved_attempt.attempt_id,
            attempt_kind=attempt_kind,
            max_attempts=max_attempts,
            duration_ms=pipeline_output.get("execution_time_ms", 0.0),
            budget=active_budget,
        )
        task.status = "FAILED"
        artifact = QueryArtifact(
            task_id=task.task_id,
            attempt_id=reserved_attempt.attempt_id,
            sql=pipeline_output.get("sanitized_sql") or last_sql,
            dialect=sql_result.dialect,
            explanation=sql_result.explanation,
            tables_used=pipeline_output.get("tables_used", []),
            columns_used=pipeline_output.get("columns_used", []),
            status="DB_ERROR",
            data=[],
            columns=[],
            row_count=0,
            execution_time_ms=pipeline_output.get("execution_time_ms", 0.0),
            error_message=inv_msg,
            invalidation_reason=str(inv_reason),
        )
        task.query_artifact = artifact
        return _TaskAttemptResult(
            artifact, error_context, last_sql, last_pipeline_output
        )
    if pipeline_output.get("is_valid"):
        control_status, control_message = (
            "completed",
            "Truy vấn đã qua kiểm tra và chạy thành công.",
        )
    elif output_status == "BLOCKED_HITL":
        control_status, control_message = (
            "waiting",
            "Truy vấn đang chờ người dùng xác nhận tài nguyên.",
        )
    elif output_status in {"BLOCKED_AST", "BLOCKED_RBAC", "BLOCKED_COST"}:
        control_status, control_message = (
            "blocked",
            "Truy vấn bị chặn bởi chính sách an toàn.",
        )
    else:
        control_status, control_message = (
            "completed",
            "Đã hoàn tất bước kiểm tra và thực thi truy vấn.",
        )
    _trace_task(
        user_context,
        task,
        "sql_control_execution",
        control_status,
        control_message,
        attempt=attempt + 1,
        attempt_id=reserved_attempt.attempt_id,
        attempt_kind=attempt_kind,
        max_attempts=max_attempts,
        duration_ms=(time.perf_counter() - control_started) * 1000,
        budget=active_budget,
    )

    # 4. Kiểm tra thành công
    if (
        pipeline_output.get("is_valid")
        or pipeline_output.get("status") == "SEMANTIC_ERROR"
    ):
        # 4a. Xác minh ngữ nghĩa thực thi (Layer 3 - Semantic Result Validation)
        semantic_payload = pipeline_output.get("semantic_validation")
        if semantic_payload is not None:
            semantic_val = SemanticValidationResult(**semantic_payload)
        else:
            semantic_started = time.perf_counter()
            _trace_task(
                user_context,
                task,
                "semantic_validation",
                "running",
                "Đang kiểm tra kết quả có phù hợp với câu hỏi không.",
                attempt=attempt + 1,
                max_attempts=max_attempts,
            )
            semantic_val = await asyncio.to_thread(
                validate_execution_semantics,
                sql=last_sql,
                data=pipeline_output.get("data"),
                columns=pipeline_output.get("columns"),
                row_count=pipeline_output.get("row_count", 0),
                question=task.description,
                column_types=pipeline_output.get("column_types"),
            )
            _trace_task(
                user_context,
                task,
                "semantic_validation",
                "completed" if semantic_val.is_valid else "failed",
                "Kết quả phù hợp với câu hỏi."
                if semantic_val.is_valid
                else "Kết quả chưa phù hợp; cần thử câu SQL khác.",
                attempt=attempt + 1,
                max_attempts=max_attempts,
                duration_ms=(time.perf_counter() - semantic_started) * 1000,
            )
        if not semantic_val.is_valid:
            # Đồng bộ phán quyết lỗi ngữ nghĩa (SEMANTIC_ERROR) vào audit trail ngay lập tức
            # Bảo đảm audit trail ghi vết đầy đủ mọi lần lặp vi phạm semantic check (kể cả trước khi retry)
            if semantic_payload is None:
                log_audit_event(
                    AuditEvent(
                        session_id=user_context.session_id,
                        user_id=user_context.user_id,
                        role=user_context.role.value
                        if hasattr(user_context.role, "value")
                        else str(user_context.role),
                        question=task.description,
                        sql=last_sql,
                        status="SEMANTIC_ERROR",
                        bytes_scanned=pipeline_output.get("bytes_scanned", 0),
                        execution_time_ms=pipeline_output.get("execution_time_ms", 0.0),
                        error_message=semantic_val.actionable_feedback,
                    )
                )

            if attempt < effective_max_retries and not is_execution_cancelled(
                active_budget
            ):
                _trace_task(
                    user_context,
                    task,
                    "sql_attempt",
                    "retrying",
                    "Lần thử chưa đạt; agent đang chuẩn bị một câu SQL khác.",
                    attempt=attempt + 1,
                    max_attempts=max_attempts,
                )
                logger.warning(
                    "Task %s vi phạm Semantic Validation (%s): %s. Kích hoạt tự sửa lỗi.",
                    task.task_id,
                    semantic_val.error_type,
                    semantic_val.actionable_feedback,
                )
                error_context = {
                    "failed_sql": last_sql,
                    "error_type": semantic_val.error_type,
                    "error_message": semantic_val.actionable_feedback,
                    "actionable_feedback": semantic_val.actionable_feedback,
                    "tables_used": pipeline_output.get("tables_used", []),
                    "columns_used": pipeline_output.get("columns_used", []),
                }
                return _TaskAttemptResult(
                    None, error_context, last_sql, last_pipeline_output
                )
            else:
                _trace_task(
                    user_context,
                    task,
                    "sql_attempt",
                    "failed",
                    "Lần thử cuối chưa đạt yêu cầu kiểm tra kết quả.",
                    attempt=attempt + 1,
                    max_attempts=max_attempts,
                )
                logger.error(
                    "Task %s đã hết số lần tự sửa (%d) sau lỗi ngữ nghĩa (%s): %s",
                    task.task_id,
                    effective_max_retries,
                    semantic_val.error_type,
                    semantic_val.actionable_feedback,
                )
                task.status = "FAILED"
                active_budget.stopped_reason = (
                    active_budget.stopped_reason or "retry_budget_exhausted"
                )
                artifact = QueryArtifact(
                    task_id=task.task_id,
                    attempt_id=reserved_attempt.attempt_id,
                    sql=last_sql,
                    dialect=sql_result.dialect,
                    explanation=sql_result.explanation,
                    tables_used=pipeline_output.get("tables_used", []),
                    columns_used=pipeline_output.get("columns_used", []),
                    status="SEMANTIC_ERROR",
                    data=pipeline_output.get("data", []) or [],
                    columns=pipeline_output.get("columns", []) or [],
                    row_count=pipeline_output.get("row_count", 0),
                    execution_time_ms=pipeline_output.get("execution_time_ms", 0.0),
                    error_message=semantic_val.actionable_feedback,
                    data_schema_version=pipeline_output.get("data_schema_version"),
                    data_encoding=pipeline_output.get("data_encoding"),
                    column_types=pipeline_output.get("column_types") or {},
                )
                task.query_artifact = artifact
                return _TaskAttemptResult(
                    artifact, error_context, last_sql, last_pipeline_output
                )
        logger.info("Task %s thực thi THÀNH CÔNG tại attempt %d", task.task_id, attempt)
        _trace_task(
            user_context,
            task,
            "sql_attempt",
            "completed",
            "Câu SQL đã chạy thành công.",
            attempt=attempt + 1,
            max_attempts=max_attempts,
            duration_ms=pipeline_output.get("execution_time_ms", 0.0),
        )
        col_types_out = {
            str(k): dict(v)
            for k, v in (pipeline_output.get("column_types") or {}).items()
        }
        for unit_col, unit_val in (pre_ver.column_unit_overrides or {}).items():
            existing_meta = dict(col_types_out.get(unit_col) or {})
            existing_meta.setdefault("unit", unit_val)
            col_types_out[unit_col] = existing_meta
        task.status = "COMPLETED"
        artifact = QueryArtifact(
            task_id=task.task_id,
            attempt_id=reserved_attempt.attempt_id,
            sql=pipeline_output.get("sanitized_sql") or last_sql,
            dialect=sql_result.dialect,
            explanation=sql_result.explanation,
            tables_used=pipeline_output.get("tables_used", []),
            columns_used=pipeline_output.get("columns_used", []),
            status="SUCCESS",
            data=pipeline_output.get("data", []) or [],
            columns=pipeline_output.get("columns", []) or [],
            row_count=pipeline_output.get("row_count", 0),
            execution_time_ms=pipeline_output.get("execution_time_ms", 0.0),
            error_message=None,
            data_schema_version=pipeline_output.get("data_schema_version"),
            data_encoding=pipeline_output.get("data_encoding"),
            column_types=col_types_out,
        )
        task.query_artifact = artifact
        return _TaskAttemptResult(
            artifact, error_context, last_sql, last_pipeline_output
        )
    # 4b. Kiểm tra nếu câu lệnh bị tạm dừng chờ duyệt HITL (ISSUE-03)
    if pipeline_output.get("status") == "BLOCKED_HITL":
        logger.info(
            "Task %s tạm dừng chờ phê duyệt HITL: %s",
            task.task_id,
            pipeline_output.get("hitl_reason"),
        )
        from src.agents.control_pipeline.pending_store import (
            PendingApproval,
            get_pending_store,
        )

        stamped_identity, inv_reason, inv_detail = _resolve_hitl_baseline_identity(
            pipeline_output,
            has_continuation_expectation=has_continuation_expectation,
            expected_source_identity=expected_source_identity,
            expected_snapshot=expected_snapshot,
        )
        if inv_reason is not None or stamped_identity is None:
            release_sql_attempt(
                active_budget,
                reserved_attempt.attempt_id,
                reason=str(inv_reason or "approval_source_provenance_missing"),
                rejected_before_dispatch=True,
            )
            _trace_task(
                user_context,
                task,
                "sql_attempt",
                "failed",
                f"Hủy tạo phê duyệt HITL do nguồn dữ liệu hoặc chỉ số đã thay đổi ({inv_reason}).",
                attempt=attempt + 1,
                attempt_id=reserved_attempt.attempt_id,
                attempt_kind=attempt_kind,
                max_attempts=max_attempts,
                budget=active_budget,
            )
            task.status = "FAILED"
            artifact = QueryArtifact(
                task_id=task.task_id,
                attempt_id=reserved_attempt.attempt_id,
                sql=pipeline_output.get("sanitized_sql") or last_sql,
                dialect=sql_result.dialect,
                explanation=sql_result.explanation,
                tables_used=pipeline_output.get("tables_used", []),
                columns_used=pipeline_output.get("columns_used", []),
                status="DB_ERROR",
                data=[],
                columns=[],
                row_count=0,
                execution_time_ms=pipeline_output.get("execution_time_ms", 0.0),
                error_message=inv_detail
                or "Nguồn dữ liệu hoặc phiên bản chỉ số đã thay đổi trước khi tạo yêu cầu phê duyệt.",
                invalidation_reason=inv_reason,
            )
            task.query_artifact = artifact
            return _TaskAttemptResult(
                artifact, error_context, last_sql, last_pipeline_output
            )
        q_hash = hashlib.sha256(task.description.encode()).hexdigest()[:16]
        pending = PendingApproval(
            session_id=user_context.session_id,
            turn_id=user_context.turn_id,
            source_approval_id=user_context.approval_id,
            sql=pipeline_output.get("sanitized_sql") or last_sql,
            reason=pipeline_output.get("hitl_reason"),
            estimated_bytes=pipeline_output.get("bytes_scanned", 0),
            estimated_rows=pipeline_output.get("estimated_rows"),
            tables_used=pipeline_output.get("tables_used", []),
            task_id=task.task_id,
            plan_id=task.plan_id,
            question_hash=q_hash,
            user_context=user_context,
            source_identity=stamped_identity,
        )
        get_pending_store().save(pending)
        mark_attempt_waiting_approval(
            active_budget,
            reserved_attempt.attempt_id,
            approval_id=pending.approval_id,
            sanitized_sql=pending.sql,
        )
        _trace_task(
            user_context,
            task,
            "sql_attempt",
            "waiting",
            "Lần thử đang chờ xác nhận tài nguyên.",
            attempt=attempt + 1,
            attempt_id=reserved_attempt.attempt_id,
            attempt_kind=attempt_kind,
            max_attempts=max_attempts,
            budget=active_budget,
        )
        task.status = "BLOCKED_HITL"
        artifact = QueryArtifact(
            task_id=task.task_id,
            attempt_id=reserved_attempt.attempt_id,
            approval_id=pending.approval_id,
            sql=pending.sql,
            dialect=sql_result.dialect,
            explanation=sql_result.explanation,
            tables_used=pipeline_output.get("tables_used", []),
            columns_used=pipeline_output.get("columns_used", []),
            status="BLOCKED_HITL",
            data=[],
            columns=[],
            row_count=0,
            execution_time_ms=pipeline_output.get("execution_time_ms", 0.0),
            error_message=pipeline_output.get("error_message")
            or "Truy vấn chờ phê duyệt HITL.",
        )
        task.query_artifact = artifact
        return _TaskAttemptResult(
            artifact, error_context, last_sql, last_pipeline_output
        )
    # 5. Truy vấn không hợp lệ -> Chuẩn bị error_context có cấu trúc cho lần thử tiếp theo
    actionable_feedback = (
        pipeline_output.get("actionable_feedback") or "Truy vấn không hợp lệ."
    )
    error_type = pipeline_output.get("error_type") or "VALIDATION_OR_EXECUTION_ERROR"
    safe_error_type = str(error_type).upper()
    if not safe_error_type.replace("_", "").isalnum():
        safe_error_type = "VALIDATION_OR_EXECUTION_ERROR"
    safe_error_type = safe_error_type[:48]
    diagnostic = pipeline_output.get("diagnostic_result")
    diag_msg = diagnostic.suggested_fix if diagnostic else ""
    error_context = {
        "failed_sql": last_sql,
        "error_type": pipeline_output.get("error_type")
        or "VALIDATION_OR_EXECUTION_ERROR",
        "error_message": pipeline_output.get("error_message") or actionable_feedback,
        "actionable_feedback": f"{actionable_feedback} {diag_msg}".strip(),
    }
    logger.warning(
        "Task %s thất bại tại attempt %d: %s",
        task.task_id,
        attempt,
        actionable_feedback,
    )

    # Kiểm tra có được retry hay phải dừng ngay (policy/quarantine/budget)
    policy_blocked = is_non_retryable_policy_violation(
        output_status, pipeline_output.get("error_type")
    )
    quarantined_stop = bool(pipeline_output.get("connector_quarantined"))
    budget_stopped = (
        is_execution_cancelled(active_budget)
        or remaining_active_seconds(active_budget) <= 0.02
    )
    if policy_blocked:
        active_budget.stopped_reason = (
            active_budget.stopped_reason or "safety_policy_blocked"
        )
    if policy_blocked or quarantined_stop or budget_stopped:
        _trace_task(
            user_context,
            task,
            "sql_attempt",
            "blocked" if policy_blocked else "failed",
            (
                f"Dừng ngay do vi phạm chính sách {safe_error_type}; không retry."
                if policy_blocked
                else f"Dừng thực thi do trạng thái ngân sách/connector ({pipeline_output.get('error_type')})."
            ),
            attempt=attempt + 1,
            attempt_id=reserved_attempt.attempt_id,
            attempt_kind=attempt_kind,
            max_attempts=max_attempts,
            duration_ms=pipeline_output.get("execution_time_ms", 0.0),
            budget=active_budget,
        )
        task.status = "FAILED"
        final_status = _map_pipeline_status(pipeline_output)
        artifact = QueryArtifact(
            task_id=task.task_id,
            attempt_id=reserved_attempt.attempt_id,
            sql=pipeline_output.get("sanitized_sql") or last_sql,
            dialect=sql_result.dialect,
            explanation=sql_result.explanation,
            tables_used=pipeline_output.get("tables_used", []),
            columns_used=pipeline_output.get("columns_used", []),
            status=final_status,
            data=[],
            columns=[],
            row_count=0,
            execution_time_ms=pipeline_output.get("execution_time_ms", 0.0),
            error_message=pipeline_output.get("error_message") or actionable_feedback,
        )
        task.query_artifact = artifact
        return _TaskAttemptResult(
            artifact, error_context, last_sql, last_pipeline_output
        )
    _trace_task(
        user_context,
        task,
        "sql_attempt",
        "retrying" if attempt < effective_max_retries else "failed",
        (
            f"Lần thử gặp lỗi {safe_error_type}; agent đang chuẩn bị câu SQL khác."
            if attempt < effective_max_retries
            else f"Lần thử cuối gặp lỗi {safe_error_type}; đã hết số lần thử SQL."
        ),
        attempt=attempt + 1,
        attempt_id=reserved_attempt.attempt_id,
        attempt_kind=attempt_kind,
        max_attempts=max_attempts,
        duration_ms=pipeline_output.get("execution_time_ms", 0.0),
        budget=active_budget,
    )

    return _TaskAttemptResult(None, error_context, last_sql, last_pipeline_output)


async def aexecute_analysis_task(
    task: AnalysisTask,
    user_context: UserContext,
    prior_artifacts: list[QueryArtifact] | None = None,
    max_retries: int = MAX_TASK_RETRIES,
    mode: str | None = None,
    expected_source_identity: dict[str, Any] | None = None,
    expected_snapshot: dict[str, Any] | None = None,
    analysis_context: dict[str, Any] | None = None,
    requirements: list[dict[str, Any]] | None = None,
    query_budget: Any = None,
    processing_approval_id: str | None = None,
    processing_owner: str | None = None,
) -> QueryArtifact:
    """Thực thi một AnalysisTask bất đồng bộ với vòng lặp Self-Correction tối đa max_retries.

    Args:
        task: Đối tượng AnalysisTask cần thực thi.
        user_context: Ngữ cảnh phân quyền người dùng (UserContext).
        prior_artifacts: Danh sách kết quả từ các task trước để tạo bối cảnh chuỗi.
        max_retries: Số lần tự sửa lỗi tối đa (mặc định 3).

    Returns:
        QueryArtifact chứa kết quả dữ liệu hoặc thông tin lỗi.
    """
    active_budget = query_budget or get_active_query_budget(
        session_id=user_context.session_id,
        turn_id=user_context.turn_id,
        owner_user_id=user_context.user_id,
    )
    if active_budget is None:
        active_budget = create_query_budget(
            session_id=user_context.session_id,
            turn_id=user_context.turn_id,
            owner_user_id=user_context.user_id,
            execution_scope="standalone",
            role=user_context.role.value
            if hasattr(user_context.role, "value")
            else str(user_context.role),
            policy_max_bytes=user_context.max_cost_bytes,
        )

    task_ok, task_deny = reserve_task(active_budget, task.task_id, plan_id=task.plan_id)
    if not task_ok:
        _trace_task(
            user_context,
            task,
            "analysis_task",
            "blocked",
            f"Nhiệm vụ bị chặn do giới hạn ngân sách ({task_deny}).",
            budget=active_budget,
        )
        task.status = "SKIPPED"
        task.skip_reason = f"Ngân sách phân tích đã hết ({task_deny})."
        artifact = QueryArtifact(
            task_id=task.task_id,
            sql="",
            status="TIMEOUT"
            if task_deny == "active_time_exhausted"
            else "BLOCKED_COST",
            error_message=task.skip_reason,
        )
        task.query_artifact = artifact
        return artifact

    task.status = "EXECUTING"
    _trace_task(
        user_context,
        task,
        "analysis_task",
        "running",
        "Đang thực hiện nhiệm vụ phân tích này.",
        budget=active_budget,
    )

    hydrated_artifact = _hydrate_approved_pending_result(task, user_context)
    if hydrated_artifact is not None:
        return hydrated_artifact

    question = _build_task_prompt(task, prior_artifacts)
    from src.agents.analytics.intent import format_canonical_scope_prompt_block
    from src.utils.session_context import get_bound_turn_scope

    effective_ctx = analysis_context
    effective_reqs = requirements
    if effective_ctx is None:
        bound = get_bound_turn_scope(
            session_id=user_context.session_id,
            turn_id=user_context.turn_id,
        )
        if bound is not None:
            effective_ctx = bound.analysis_context
            effective_reqs = bound.requirements
    scope_block = format_canonical_scope_prompt_block(effective_ctx, effective_reqs)
    if scope_block and "CANONICAL BACKEND ANALYSIS SCOPE" not in question:
        question = f"{question}\n\n{scope_block}"

    # 1. Trích xuất ngữ cảnh lược đồ TPC-H và Entity/Categorical Linking cho riêng task này
    schema_started = time.perf_counter()
    _trace_task(
        user_context,
        task,
        "schema_retrieval",
        "running",
        "Đang lấy schema và ngữ cảnh liên quan.",
    )
    schema_query = (
        f"{task.description}\n{scope_block}" if scope_block else task.description
    )
    schema_res = retrieve_schema_context(schema_query)
    schema_context = schema_res.context_markdown
    _trace_task(
        user_context,
        task,
        "schema_retrieval",
        "completed",
        "Đã lấy schema và ngữ cảnh liên quan.",
        duration_ms=(time.perf_counter() - schema_started) * 1000,
    )

    error_context: dict[str, Any] | None = None
    last_sql = ""
    last_pipeline_output: ControlPipelineOutput | None = None

    # Guardrail MAX_RETRIES = 3 (ISSUE-07): Clamp chặt chẽ trong khoảng [0, MAX_TASK_RETRIES, budget.max_retries_per_task]
    effective_max_retries = min(
        max(0, max_retries), MAX_TASK_RETRIES, active_budget.max_retries_per_task
    )
    max_attempts = effective_max_retries + 1

    for attempt in range(max_attempts):
        attempt_result = await _execute_task_attempt(
            task=task,
            user_context=user_context,
            active_budget=active_budget,
            attempt=attempt,
            effective_max_retries=effective_max_retries,
            max_attempts=max_attempts,
            mode=mode,
            question=question,
            schema_context=schema_context,
            expected_source_identity=expected_source_identity,
            expected_snapshot=expected_snapshot,
            processing_approval_id=processing_approval_id,
            processing_owner=processing_owner,
            effective_ctx=effective_ctx,
            effective_reqs=effective_reqs,
            error_context=error_context,
            last_sql=last_sql,
            last_pipeline_output=last_pipeline_output,
        )
        error_context = attempt_result.error_context
        last_sql = attempt_result.last_sql
        last_pipeline_output = attempt_result.last_pipeline_output
        if attempt_result.artifact is not None:
            return attempt_result.artifact

    # 5. If retries are exhausted, finalize the terminal artifact.
    active_budget.stopped_reason = (
        active_budget.stopped_reason or "retry_budget_exhausted"
    )
    logger.error(
        "Task %s THẤT BẠI sau %d lần thử", task.task_id, effective_max_retries + 1
    )
    task.status = "FAILED"
    artifact = _build_retry_exhausted_artifact(
        task.task_id, last_sql, last_pipeline_output
    )
    task.query_artifact = artifact
    return artifact


def execute_analysis_task(
    task: AnalysisTask,
    user_context: UserContext,
    prior_artifacts: list[QueryArtifact] | None = None,
    max_retries: int = MAX_TASK_RETRIES,
    mode: str | None = None,
) -> QueryArtifact:
    """Wrapper đồng bộ cho aexecute_analysis_task."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop and loop.is_running():
        # Nếu đang trong event loop, tạo task
        import nest_asyncio

        nest_asyncio.apply()
        return loop.run_until_complete(
            aexecute_analysis_task(
                task, user_context, prior_artifacts, max_retries, mode
            )
        )
    return asyncio.run(
        aexecute_analysis_task(task, user_context, prior_artifacts, max_retries, mode)
    )
