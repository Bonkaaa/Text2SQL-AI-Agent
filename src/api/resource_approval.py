"""Translate durable resource decisions into the chat turn contract."""

import asyncio
import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from pydantic import ValidationError

from src.agents.analytics.intent import (
    format_canonical_scope_prompt_block,
    validate_approval_resume_source,
)
from src.agents.control_pipeline.pending_store import (
    APPROVAL_TTL_SECONDS,
    PendingApproval,
    get_pending_store,
)
from src.models.analysis import AnalysisContext
from src.models.api_schemas import (
    ApprovalPreview,
    ApprovalResponse,
    QueryResponse,
    TraceEvent,
)
from src.models.artifacts import (
    AnalysisPlan,
    AnalysisTask,
    QueryArtifact,
    TableArtifact,
)
from src.models.rbac import UserContext
from src.utils.ast_sanitizer import sanitize_and_validate_sql
from src.utils.audit_logger import AuditEvent, AuditStatus, log_audit_event
from src.utils.db_connector import get_current_source_identity
from src.utils.rbac_enforcer import enforce_rbac_policy
from src.utils.response_projection import (
    RESTRICTED_PROJECTION_MESSAGE,
    _effective_user_context,
    _validate_analysis_context_rbac,
    project_approval_response_for_user,
)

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
    raw_events = snapshot.get("trace_events")
    prior_attempts = []
    for event in raw_events if isinstance(raw_events, list) else []:
        try:
            parsed = TraceEvent.model_validate(event)
        except ValidationError:
            continue
        if parsed.task_id == pending.task_id and parsed.stage == "sql_attempt":
            prior_attempts.append(parsed)
    prior_attempt = prior_attempts[-1] if prior_attempts else None
    attempt = prior_attempt.attempt if prior_attempt else None
    max_attempts = prior_attempt.max_attempts if prior_attempt else None
    task_description: str | None = None
    plan = snapshot.get("plan")
    tasks = plan.get("tasks") if isinstance(plan, dict) else None
    for item in tasks if isinstance(tasks, list) else []:
        if isinstance(item, dict) and item.get("task_id") == pending.task_id:
            description = item.get("description")
            task_description = description if isinstance(description, str) else None
            retry = item.get("retry_count", 0)
            if attempt is None:
                attempt = (retry if type(retry) is int and retry >= 0 else 0) + 1
            break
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
    raw_plan = snapshot.get("plan")
    try:
        plan = (
            AnalysisPlan.model_validate(raw_plan)
            if isinstance(raw_plan, dict)
            else AnalysisPlan(goal=str(snapshot.get("question") or ""), tasks=[])
        )
        raw_artifacts = snapshot.get("artifacts") or []
        artifacts = [QueryArtifact.model_validate(item) for item in raw_artifacts]
    except (ValidationError, TypeError):
        # Recovery may inspect a corrupt snapshot before approval preflight.
        plan = AnalysisPlan(goal=str(snapshot.get("question") or ""), tasks=[])
        artifacts = []
    try:
        raw_trace = snapshot.get("trace_events", [])
        trace_events = [TraceEvent.model_validate(event) for event in raw_trace] if isinstance(raw_trace, list) else []
    except ValidationError:
        trace_events = []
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
    resolution = snapshot.get("turn_resolution")
    ctx_snap = snapshot.get("analysis_context")
    reqs_snap = snapshot.get("requirements")
    assumptions: list[str] = []
    if isinstance(ctx_snap, dict) and isinstance(ctx_snap.get("assumptions"), list):
        assumptions = [
            item.get("message", "").strip()
            for item in ctx_snap["assumptions"]
            if isinstance(item, dict)
            and isinstance(item.get("message"), str)
            and item.get("message").strip()
        ]
        if (
            isinstance(ctx_snap.get("dropped_reference_notice"), str)
            and ctx_snap["dropped_reference_notice"].strip()
        ):
            assumptions.append(ctx_snap["dropped_reference_notice"].strip())
    elif isinstance(resolution, dict):
        assumptions = [
            item.strip()
            for item in (resolution.get("assumptions") or [])
            if isinstance(item, str) and item.strip()
        ]
    if (pending or status == "PARTIAL") and assumptions:
        disclosure = "Giả định: " + " ".join(assumptions)
        if disclosure != "Giả định: " and disclosure not in message:
            message = f"{disclosure}\n\n{message}"
    metadata: dict[str, Any] = {}
    if resolution:
        metadata["turn_resolution"] = resolution
    if isinstance(ctx_snap, dict):
        metadata["analysis_context"] = ctx_snap
        if ctx_snap.get("context_hash"):
            metadata["context_hash"] = ctx_snap["context_hash"]
    if isinstance(reqs_snap, list):
        metadata["requirements"] = reqs_snap
    for key in (
        "requested_reference_turn_id",
        "resolved_reference_turn_id",
        "business_reference_date",
        "analytics_timezone",
    ):
        if snapshot.get(key) is not None:
            metadata[key] = snapshot[key]
    if result.get("invalidation_reason"):
        metadata["invalidation_reason"] = result["invalidation_reason"]
    raw_budget = result.get("query_budget") or snapshot.get("query_budget")
    budget_obj = None
    if isinstance(raw_budget, dict):
        if "budget_version" in raw_budget and "limits" not in raw_budget:
            try:
                from src.agents.analytics.query_budget import summarize_query_budget
                from src.models.analysis import AnalysisQueryBudget

                budget_obj = AnalysisQueryBudget.model_validate(raw_budget)
                metadata["query_budget"] = summarize_query_budget(budget_obj)
                if budget_obj.terminal_reason or budget_obj.stopped_reason:
                    metadata["budget_terminal_reason"] = (
                        budget_obj.terminal_reason or budget_obj.stopped_reason
                    )
            except Exception:  # noqa: BLE001
                metadata["query_budget"] = raw_budget
        else:
            metadata["query_budget"] = raw_budget
            if raw_budget.get("terminal_reason") or raw_budget.get("stopped_reason"):
                metadata["budget_terminal_reason"] = raw_budget.get(
                    "terminal_reason"
                ) or raw_budget.get("stopped_reason")
    if result.get("budget_terminal_reason"):
        metadata["budget_terminal_reason"] = result["budget_terminal_reason"]

    # G4 shared verification & completion on resume/partial/terminal paths
    table_items: list[dict[str, Any]] = [
        {
            **TableArtifact(
                title=f"Kết quả {item.task_id}",
                columns=item.columns,
                rows=[dict(row) for row in item.data],
                total_row_count=item.row_count,
                data_schema_version=item.data_schema_version,
                data_encoding=item.data_encoding,
                column_types=dict(item.column_types),
            ).model_dump(mode="json"),
            "task_id": item.task_id,
        }
        for item in executed
    ]
    ver_dump: dict[str, Any] | None = None
    response_type_val: str | None = None
    if not pending and (executed or isinstance(ctx_snap, dict)):
        from src.agents.analytics.verification import verify_post_execution_sync
        from src.agents.analytics.verification_core.finalization import (
            reconcile_response_package,
        )
        from src.models.artifacts import ResponsePackage

        req_lineage = bool(
            budget_obj is not None
            and getattr(budget_obj, "attempts", None)
            and all(getattr(item, "attempt_id", None) for item in executed)
        )
        ver_obj, derived_tbls, _ = verify_post_execution_sync(
            artifacts,
            analysis_context=ctx_snap if isinstance(ctx_snap, dict) else None,
            requirements=reqs_snap if isinstance(reqs_snap, list) else None,
            plan=plan,
            query_budget=budget_obj,
            source_identity=snapshot.get("source_identity"),
            require_attempt_lineage=req_lineage,
            allow_verification_query=False,
        )
        term_err = status if status in {"ERROR", "FAILED"} else None
        is_terminal_status = status in {"CANCELLED", "EXPIRED", "ERROR", "FAILED"}
        pkg_obj = ResponsePackage(
            session_id=approval.session_id,
            status=status
            if status in {"COMPLETED", "PARTIAL", "FAILED"}
            else "PARTIAL",
            direct_answer=message or "",
        )
        finalization = reconcile_response_package(
            package=pkg_obj,
            verification=ver_obj,
            analysis_context=ctx_snap if isinstance(ctx_snap, dict) else None,
            requirements=reqs_snap if isinstance(reqs_snap, list) else None,
            plan=plan,
            artifacts=artifacts,
            evaluation=None,
            selected_fact_refs=None,
            llm_next_checks=None,
            terminal_error_status=term_err,
            budget_stopped_reason=metadata.get("budget_terminal_reason"),
            finalize_next_checks=True,
            validate_narrative=not is_terminal_status,
        )
        pkg_obj = finalization.package
        ver_obj = finalization.verification
        comp_status = finalization.completion_status
        resp_type_enum = finalization.response_type
        if message:
            message = pkg_obj.direct_answer or message
        if comp_status in {"COMPLETED", "PARTIAL"} and status not in {
            "CANCELLED",
            "EXPIRED",
            "ERROR",
            "FAILED",
        }:
            status = comp_status
        response_type_val = resp_type_enum
        ver_dump = ver_obj.model_dump(mode="json")
        metadata["verification"] = ver_dump
        metadata["response_type"] = response_type_val
        for dt in derived_tbls:
            table_items.append(dt.model_dump(mode="json"))

    return QueryResponse(
        session_id=approval.session_id,
        turn_id=approval.turn_id,
        question=snapshot.get("original_question")
        or snapshot.get("question")
        or approval.sql,
        status=status,
        final_answer=message,
        error=message if status == "ERROR" else None,
        metadata=metadata,
        analysis_context=ctx_snap if isinstance(ctx_snap, dict) else None,
        response_type=response_type_val,
        verification=ver_dump,
        approval=preview,
        approval_id=approval.approval_id if pending else None,
        requires_hitl=preview is not None,
        estimated_cost_bytes=preview.estimated_bytes if preview else None,
        sql=primary.sql if primary else (preview.sql_preview if preview else None),
        data=[dict(row) for row in primary.data] if primary else None,
        columns=primary.columns if primary else None,
        data_schema_version=primary.data_schema_version if primary else None,
        data_encoding=primary.data_encoding if primary else None,
        column_types=dict(primary.column_types)
        if primary and primary.column_types
        else None,
        tasks=[
            {
                **task.model_dump(mode="json", exclude={"query_artifact"}),
                "execution_status": task.query_artifact.status
                if task.query_artifact
                else None,
            }
            for task in plan.tasks
        ],
        artifacts=executed,
        trace_events=trace_events,
        response_package={
            "status": "PARTIAL"
            if status == "PARTIAL"
            else ("FAILED" if status in {"ERROR", "FAILED"} else "COMPLETED"),
            "response_type": response_type_val,
            "direct_answer": message,
            "verification": ver_dump,
            "artifacts": table_items,
            "executed_queries": [
                {"task_id": item.task_id, "sql": item.sql} for item in executed
            ],
        },
        is_partial=bool(executed) and status not in {"SUCCESS", "COMPLETED"},
    )


def decision_response(
    approval: PendingApproval,
    turn: QueryResponse,
    user_context: UserContext | None = None,
) -> ApprovalResponse:
    result = approval.execution_result or {}
    processing = (
        turn.status == "PROCESSING_APPROVAL"
        and turn.approval_id == approval.approval_id
    )
    projected_flag = bool(
        isinstance(turn.metadata, dict) and turn.metadata.get("projection_restricted")
    )
    raw_resp = ApprovalResponse(
        session_id=approval.session_id,
        turn_id=approval.turn_id,
        task_id=approval.task_id,
        approval_id=approval.approval_id,
        approved=bool(result.get("approved", approval.status == "PROCESSING")),
        status="PROCESSING" if processing else result.get("status", approval.status),
        message=(
            RESTRICTED_PROJECTION_MESSAGE
            if projected_flag
            else result.get("message", turn.final_answer or turn.status)
        ),
        data=None if projected_flag else result.get("data"),
        columns=None if projected_flag else result.get("columns"),
        turn=turn,
    )
    if user_context is not None:
        return project_approval_response_for_user(
            raw_resp, user_context, approval=approval
        )
    return raw_resp


def _validate_restored_artifacts_rbac(
    snapshot: dict[str, Any],
    effective_ctx: UserContext,
) -> tuple[bool, str | None, str | None]:
    """Fail closed if any prior artifact in snapshot/plan violates current-role RBAC or lacks SQL provenance."""
    raw_items: list[dict[str, Any]] = []
    for item in snapshot.get("artifacts") or []:
        if isinstance(item, dict):
            raw_items.append(item)
        elif hasattr(item, "model_dump"):
            raw_items.append(item.model_dump(mode="json"))

    raw_plan = snapshot.get("plan")
    if isinstance(raw_plan, dict):
        for t in raw_plan.get("tasks") or []:
            if isinstance(t, dict) and t.get("query_artifact") is not None:
                qa = t["query_artifact"]
                raw_items.append(
                    qa.model_dump(mode="json") if hasattr(qa, "model_dump") else qa
                )

    for art in raw_items:
        if not isinstance(art, dict):
            continue
        art_sql = str(art.get("sql") or "").strip()
        has_material = bool(
            art.get("data")
            or art.get("columns")
            or str(art.get("status") or "").upper() == "SUCCESS"
        )
        if has_material and not art_sql:
            return (
                False,
                "PRIOR_ARTIFACT_PROVENANCE_MISSING",
                "Restored snapshot artifact lacks SQL provenance.",
            )
        if art_sql:
            art_ast = sanitize_and_validate_sql(art_sql)
            if not art_ast.is_valid:
                return (
                    False,
                    art_ast.error_type or "AST_VALIDATION_ERROR",
                    art_ast.error_message
                    or "Restored artifact SQL failed AST validation.",
                )
            art_rbac = enforce_rbac_policy(
                tables_used=art_ast.tables_used,
                columns_used=art_ast.columns_used,
                user_context=effective_ctx,
                has_star=art_ast.has_star,
            )
            if not art_rbac.is_allowed:
                return (
                    False,
                    art_rbac.error_type or "ROLE_RBAC_CHANGED",
                    art_rbac.error_message
                    or "Current user role no longer permits restored artifact data.",
                )
        decl_tables = [
            str(t).strip()
            for t in (art.get("tables_used") or [])
            if isinstance(t, str) and t.strip()
        ]
        decl_cols = [
            str(c).strip()
            for c in (art.get("columns_used") or [])
            if isinstance(c, str) and c.strip()
        ]
        if decl_tables or decl_cols:
            decl_rbac = enforce_rbac_policy(
                tables_used=decl_tables,
                columns_used=decl_cols,
                user_context=effective_ctx,
                has_star=False,
            )
            if not decl_rbac.is_allowed:
                return (
                    False,
                    decl_rbac.error_type or "ROLE_RBAC_CHANGED",
                    decl_rbac.error_message
                    or "Current user role no longer permits restored artifact columns.",
                )
    return True, None, None


def _record_partial_continuation(
    store: Any,
    pending: PendingApproval,
    saved: PendingApproval,
    terminal: str,
    plan: AnalysisPlan,
    artifacts: list[QueryArtifact],
    snapshot: dict[str, Any] | None,
    result: dict[str, Any],
    message: str,
    audit_reason: str,
    *,
    invalidation_reason: str | None = None,
) -> None:
    for item in plan.tasks:
        if item.status in {"PLANNED", "BLOCKED_HITL"}:
            item.status = "SKIPPED"
            item.skip_reason = message
    partial_snapshot = {
        **(snapshot or {}),
        "plan": plan.model_dump(mode="json"),
        "artifacts": [item.model_dump(mode="json") for item in artifacts],
    }
    partial_result = (
        {**result, "invalidation_reason": invalidation_reason}
        if invalidation_reason
        else dict(result)
    )
    partial_saved = saved.model_copy(
        update={
            "snapshot": partial_snapshot,
            "execution_result": partial_result,
        }
    )
    partial_turn = turn_response(partial_saved, "PARTIAL", message)
    partial_turn.is_partial = True
    if invalidation_reason:
        result["invalidation_reason"] = invalidation_reason
    if isinstance(partial_snapshot.get("query_budget"), dict):
        result["query_budget"] = partial_snapshot["query_budget"]
    result["turn"] = partial_turn.model_dump(mode="json")
    if store.transition_chat(saved, terminal, result=result):
        audit_decision(pending, "FAILED", audit_reason)


@dataclass(frozen=True)
class _ApprovalResumeFailure:
    reason: str
    detail: str
    user_message: str


@dataclass
class _ApprovalResumeValidation:
    effective_context: UserContext | None = None
    budget: Any = None
    reserved_attempt_id: str | None = None
    prior_artifacts: list[QueryArtifact] = field(default_factory=list)
    prior_success: list[QueryArtifact] = field(default_factory=list)
    failure: _ApprovalResumeFailure | None = None


def _validate_approval_resume_snapshot(
    pending: PendingApproval,
    context: UserContext,
    snapshot: dict[str, Any],
) -> _ApprovalResumeValidation:
    """Validate persisted approval state while returning any recoverable budget context."""
    from src.agents.analytics.query_budget import approval_binding_matches, sha256_sql
    from src.models.analysis import AnalysisQueryBudget

    validation = _ApprovalResumeValidation()

    def reject(
        reason: str, detail: str, user_message: str
    ) -> _ApprovalResumeValidation:
        validation.failure = _ApprovalResumeFailure(reason, detail, user_message)
        return validation

    if snapshot.get("__corrupted_snapshot__"):
        return reject(
            "approval_snapshot_invalid",
            "Persisted approval snapshot JSON is corrupted.",
            "Yêu cầu phê duyệt có dữ liệu trạng thái bị hỏng và không thể tiếp tục.",
        )

    if pending.user_context is None or pending.user_context.user_id != context.user_id:
        return reject(
            "APPROVAL_OWNER_MISMATCH",
            "Approval owner does not match current authenticated user.",
            "Yêu cầu phê duyệt đã hết hiệu lực do không khớp chủ sở hữu.",
        )

    effective_ctx = _effective_user_context(context)
    validation.effective_context = effective_ctx
    ast_check = sanitize_and_validate_sql(pending.sql)
    if not ast_check.is_valid:
        return reject(
            ast_check.error_type or "AST_VALIDATION_ERROR",
            ast_check.error_message or "SQL failed AST check at approval resume.",
            "Yêu cầu phê duyệt đã hết hiệu lực do câu lệnh SQL không vượt qua kiểm duyệt AST.",
        )
    rbac_check = enforce_rbac_policy(
        tables_used=ast_check.tables_used,
        columns_used=ast_check.columns_used,
        user_context=effective_ctx,
        has_star=ast_check.has_star,
    )
    if not rbac_check.is_allowed:
        return reject(
            rbac_check.error_type or "ROLE_RBAC_CHANGED",
            rbac_check.error_message
            or "Current user role no longer permits pending SQL.",
            "Yêu cầu phê duyệt đã hết hiệu lực do quyền truy cập hiện tại không còn cho phép truy vấn này.",
        )

    snap_ctx = snapshot.get("analysis_context")
    if snap_ctx is None and snapshot.get("context_hash") is not None:
        return reject("CONTEXT_SNAPSHOT_INVALID", "Analysis context is missing.",
                      "Ngữ cảnh phân tích đã hết hiệu lực.")
    if snap_ctx is not None and not isinstance(snap_ctx, dict):
        return reject("CONTEXT_SNAPSHOT_INVALID", "Analysis context is invalid.",
                      "Ngữ cảnh phân tích đã hết hiệu lực.")
    if isinstance(snap_ctx, dict):
        expected_hash = snapshot.get("context_hash")
        try:
            validated_ctx = AnalysisContext.model_validate(snap_ctx)
        except Exception:  # noqa: BLE001
            return reject(
                "CONTEXT_SNAPSHOT_INVALID",
                "Snapshot analysis_context failed schema validation.",
                "Yêu cầu phê duyệt đã hết hiệu lực do ngữ cảnh phân tích đã lưu không hợp lệ.",
            )
        if not expected_hash or validated_ctx.context_hash != expected_hash:
            return reject(
                "CONTEXT_HASH_MISMATCH",
                "Snapshot context_hash does not match analysis_context.",
                "Yêu cầu phê duyệt đã hết hiệu lực do mã băm ngữ cảnh không khớp.",
            )
        from src.agents.analytics.intent_resolution.source import _context_digest

        scope = {
            key: validated_ctx.model_dump(mode="json")[key]
            for key in ("metrics", "period", "baseline", "date_role", "dimensions",
                        "filters", "sort", "top_n", "sample_floor", "source_snapshot",
                        "source_generation")
        }
        # New scopes bind the grouping grain. Older snapshots did not include it.
        # Accept the legacy digest only when no grain is present.
        with_grain = {**scope, "time_grain": validated_ctx.time_grain}
        valid_digest = _context_digest(with_grain) == expected_hash or (
            validated_ctx.time_grain is None and _context_digest(scope) == expected_hash
        )
        if not valid_digest:
            return reject("CONTEXT_HASH_MISMATCH", "Analysis scope digest does not match.",
                          "Ngữ cảnh phân tích đã thay đổi.")
        ctx_ok, ctx_reason = _validate_analysis_context_rbac(snap_ctx, effective_ctx)
        if not ctx_ok:
            return reject(
                ctx_reason or "CONTEXT_RBAC_DENIED",
                "Current user role does not permit snapshot AnalysisContext.",
                "Yêu cầu phê duyệt đã hết hiệu lực do quyền truy cập hiện tại không còn phù hợp với phạm vi phân tích.",
            )

    trace_events = snapshot.get("trace_events", [])
    if not isinstance(trace_events, list) or any(not isinstance(e, dict) for e in trace_events):
        return reject("APPROVAL_TRACE_INVALID", "Persisted trace is invalid.",
                      "Dữ liệu theo dõi phê duyệt không hợp lệ.")
    raw_artifacts = snapshot.get("artifacts")
    if not isinstance(raw_artifacts, list):
        return reject("APPROVAL_ARTIFACT_INVALID", "Artifacts must be a list.",
                      "Dữ liệu kết quả đã lưu không hợp lệ.")
    try:
        for item in raw_artifacts:
            QueryArtifact.model_validate(item)
    except ValidationError:
        return reject("APPROVAL_ARTIFACT_INVALID", "Persisted artifact is invalid.",
                      "Dữ liệu kết quả đã lưu không hợp lệ.")
    raw_plan = snapshot.get("plan")
    if isinstance(raw_plan, dict) and not isinstance(raw_plan.get("tasks"), list):
        return reject("APPROVAL_PLAN_INVALID", "Persisted plan tasks are invalid.",
                      "Kế hoạch phê duyệt đã hết hiệu lực.")
    art_ok, art_reason, art_detail = _validate_restored_artifacts_rbac(
        snapshot, effective_ctx
    )
    if not art_ok:
        return reject(
            art_reason or "ROLE_RBAC_CHANGED",
            art_detail
            or "Current user role no longer permits restored prior artifacts.",
            "Yêu cầu phê duyệt đã hết hiệu lực do dữ liệu bước trước không còn được phép truy cập theo quyền hiện tại.",
        )

    source_check = validate_approval_resume_source(
        pending.source_identity, snapshot=snapshot
    )
    if not source_check.is_compatible:
        message = (
            "Yêu cầu phê duyệt đã hết hiệu lực do nguồn dữ liệu hoặc phiên bản chỉ số "
            f"không còn hợp lệ ({source_check.reason}). Vui lòng gửi câu hỏi mới."
        )
        return reject(
            source_check.reason or "SOURCE_INVALIDATED",
            source_check.detail or message,
            message,
        )

    raw_budget = snapshot.get("query_budget")
    if snapshot.get("snapshot_version") != 1 or not isinstance(raw_budget, dict):
        return reject(
            "LEGACY_BUDGET_UNVERIFIED",
            "Pending approval lacks snapshot_version=1 or durable query_budget.",
            "Yêu cầu phê duyệt cũ thiếu thông tin ngân sách thực thi hợp lệ và không thể tự động tiếp tục.",
        )
    try:
        validation.budget = AnalysisQueryBudget.model_validate(raw_budget)
    except Exception:  # noqa: BLE001
        return reject(
            "LEGACY_BUDGET_UNVERIFIED",
            "Persisted query_budget failed schema validation.",
            "Yêu cầu phê duyệt có cấu trúc ngân sách không hợp lệ và đã bị vô hiệu hóa.",
        )

    budget = validation.budget
    validation.reserved_attempt_id = (
        str(snapshot.get("reserved_attempt_id") or "").strip() or None
    )
    approved_sql_hash = str(snapshot.get("approved_sql_hash") or "").strip() or None
    if approved_sql_hash != sha256_sql(pending.sql):
        return reject(
            "APPROVED_SQL_CHANGED",
            "Pending SQL hash does not match approved snapshot hash.",
            "Câu lệnh SQL đã thay đổi so với bản nháp được đóng băng và cần phê duyệt mới.",
        )
    try:
        plan = AnalysisPlan.model_validate(snapshot.get("plan"))
    except ValueError:
        return reject(
            "APPROVAL_PLAN_INVALID",
            "Persisted approval plan is missing or invalid.",
            "Kế hoạch phê duyệt đã hết hiệu lực.",
        )
    matching_tasks = [
        task for task in plan.tasks
        if task.task_id == pending.task_id and task.plan_id == pending.plan_id
    ]
    source = snapshot.get("source_identity")
    if (
        len(matching_tasks) != 1
        or sum(task.task_id == pending.task_id for task in plan.tasks) != 1
        or matching_tasks[0].status != "BLOCKED_HITL"
        or plan.plan_id != pending.plan_id
        or source != pending.source_identity
        or pending.user_context.session_id != pending.session_id
        or pending.user_context.turn_id != pending.turn_id
        or budget.binding.role != pending.user_context.role.value
        or budget.binding.policy_max_bytes != pending.user_context.max_cost_bytes
        or budget.binding.policy_max_bytes is None
        or budget.binding.policy_max_bytes > effective_ctx.max_cost_bytes
        or not approval_binding_matches(
            budget,
            scope="chat_turn",
            owner=context.user_id,
            session=pending.session_id,
            turn=pending.turn_id,
            sql_run=None,
            plan=pending.plan_id,
            task=pending.task_id,
            attempt=validation.reserved_attempt_id,
            approval=pending.approval_id,
            sql=pending.sql,
            source=source if isinstance(source, dict) else None,
            context_hash=snapshot.get("context_hash"),
        )
    ):
        return reject(
            "APPROVAL_BINDING_INVALID",
            "Persisted approval identity, plan, task, attempt or source does not match.",
            "Yêu cầu phê duyệt đã hết hiệu lực do thông tin thực thi không khớp.",
        )
    if approved_sql_hash is None or approved_sql_hash != sha256_sql(pending.sql):
        return reject(
            "APPROVED_SQL_CHANGED",
            "Pending SQL hash does not match approved snapshot hash.",
            "Câu lệnh SQL đã thay đổi so với bản nháp được đóng băng và cần phê duyệt mới.",
        )
    matched_attempt = next(
        (
            item
            for item in budget.attempts
            if item.attempt_id == validation.reserved_attempt_id
            and item.status == "waiting_approval"
            and item.approval_id == pending.approval_id
            and item.sql_hash == sha256_sql(pending.sql)
        ),
        None,
    )
    if matched_attempt is None:
        return reject(
            "ATTEMPT_RESERVATION_INVALID",
            "No matching waiting_approval SQL slot exists in persisted budget.",
            "Slot thực thi SQL đã hết hiệu lực hoặc đã được xử lý trước đó.",
        )
    if budget.session_id != pending.session_id or (
        budget.owner_user_id is not None and budget.owner_user_id != context.user_id
    ):
        return reject(
            "APPROVAL_OWNER_MISMATCH",
            "Persisted budget owner/session does not match current approval session.",
            "Yêu cầu phê duyệt đã hết hiệu lực do không khớp chủ sở hữu ngân sách.",
        )
    if (
        budget.binding.context_hash is not None
        and snapshot.get("context_hash") is not None
        and budget.binding.context_hash != snapshot.get("context_hash")
    ):
        return reject(
            "CONTEXT_HASH_MISMATCH",
            "Persisted budget context_hash does not match snapshot context_hash.",
            "Yêu cầu phê duyệt đã hết hiệu lực do ngữ cảnh phân tích thay đổi.",
        )

    validation.prior_artifacts = [QueryArtifact.model_validate(item) for item in raw_artifacts]
    validation.prior_success = [
        item for item in validation.prior_artifacts if item.status == "SUCCESS"
    ]
    return validation


async def _dispatch_approved_query(
    pending: PendingApproval,
    context: UserContext,
    task: AnalysisTask,
    snapshot: dict[str, Any],
    budget: Any,
    reserved_attempt_id: str | None,
    run_control_pipeline: Callable[..., dict[str, Any]],
) -> dict[str, Any]:
    """Dispatch approved SQL under the orchestration's existing budget binding."""
    return await asyncio.to_thread(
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
        expected_source_identity=pending.source_identity,
        expected_snapshot=snapshot,
        query_budget=budget,
        attempt_id=reserved_attempt_id,
        analysis_plan_id=pending.plan_id,
        analysis_task_id=task.task_id,
        processing_approval_id=pending.approval_id,
        processing_owner=pending.processing_owner,
    )


def _assemble_resumed_query_response(
    state: dict[str, Any],
    snapshot: dict[str, Any],
    pending: PendingApproval,
    context: UserContext,
    assemble_query_response: Callable[..., QueryResponse],
) -> QueryResponse:
    """Project a resumed analytics graph result into its approval-turn response."""
    response = assemble_query_response(
        result=state,
        question=snapshot.get("original_question")
        or snapshot.get("question")
        or pending.sql,
        session_id=pending.session_id,
        elapsed_ms=0,
        user_context=context,
        pending_since=pending.created_at,
    )
    response.turn_id = UUID(pending.turn_id)
    executed = [item for item in state.get("artifacts", []) if item.status == "SUCCESS"]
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
            {"task_id": item.task_id, "sql": item.sql} for item in executed
        ]
    return response


async def continue_approval(pending: PendingApproval, context: UserContext) -> None:
    from src.agents.analytics.graph import build_analytics_graph
    from src.agents.analytics.query_budget import (
        bind_query_budget,
        cancel_execution,
        close_query_budget,
        is_non_retryable_policy_violation,
        pause_for_approval,
        release_sql_attempt,
        reset_query_budget,
        resume_from_approval,
        sha256_sql,
    )
    from src.agents.control_pipeline import run_control_pipeline
    from src.models.analysis import AnalysisQueryBudget
    from src.utils.response_assembler import assemble_query_response
    from src.utils.session_context import (
        TurnScopeBinding,
        bind_turn_scope,
        reset_current_session_id,
        reset_turn_scope,
        set_current_session_id,
    )

    store = get_pending_store()
    snapshot = dict(pending.snapshot or {})
    execution_started = asyncio.get_running_loop().time()
    budget: AnalysisQueryBudget | None = None
    reserved_attempt_id: str | None = None

    def _fail_invalidation(reason: str, detail: str, user_message: str) -> None:
        if budget is not None:
            if reserved_attempt_id is not None:
                release_sql_attempt(
                    budget,
                    reserved_attempt_id,
                    reason=reason,
                    rejected_before_dispatch=False,
                )
            if not budget.is_terminal:
                cancel_execution(
                    budget,
                    "recovery_budget_unavailable"
                    if reason == "LEGACY_BUDGET_UNVERIFIED"
                    else "binding_invalidated",
                    detail or reason,
                )
        _trace_approval(
            pending,
            "blocked",
            user_message,
            duration_ms=(asyncio.get_running_loop().time() - execution_started) * 1000,
        )
        fail_payload: dict[str, Any] = {
            "approved": False,
            "status": "FAILED",
            "invalidation_reason": reason,
            "detail": detail,
            "message": user_message,
        }
        if budget is not None:
            fail_payload["query_budget"] = budget.model_dump(mode="json")
            fail_payload["budget_terminal_reason"] = (
                budget.terminal_reason or budget.stopped_reason
            )
        if store.transition_chat(
            pending,
            "FAILED",
            result=fail_payload,
        ):
            audit_decision(pending, "FAILED", f"{reason}: {detail or user_message}")

    validation = _validate_approval_resume_snapshot(pending, context, snapshot)
    effective_ctx = validation.effective_context
    budget = validation.budget
    reserved_attempt_id = validation.reserved_attempt_id
    prior_artifacts = validation.prior_artifacts
    prior_success = validation.prior_success
    if validation.failure is not None:
        _fail_invalidation(
            validation.failure.reason,
            validation.failure.detail,
            validation.failure.user_message,
        )
        return
    assert effective_ctx is not None
    assert budget is not None

    # 2.5 Resume active budget timer (wait duration excluded; active clock not reset)
    resume_ok, resume_reason, resume_detail = resume_from_approval(budget)
    if not resume_ok:
        if prior_success:
            plan_obj = AnalysisPlan.model_validate(snapshot["plan"])
            resume_fail_msg = (
                "Không thể tiếp tục bước chờ duyệt do ngân sách thực thi đã cạn hoặc không thể phục hồi "
                f"({resume_reason}). Hệ thống giữ lại {len(prior_success)} kết quả hợp lệ trước đó."
            )
            _record_partial_continuation(
                store,
                pending,
                pending,
                "FAILED",
                plan_obj,
                prior_artifacts,
                {**snapshot, "query_budget": budget.model_dump(mode="json")},
                {
                    "approved": False,
                    "status": "FAILED",
                    "invalidation_reason": resume_reason,
                    "budget_terminal_reason": resume_reason,
                    "message": resume_fail_msg,
                },
                resume_fail_msg,
                f"resume_budget_blocked_{resume_reason}: {resume_detail or resume_fail_msg}",
                invalidation_reason=resume_reason,
            )
            return
        _fail_invalidation(
            resume_reason or "recovery_budget_unavailable",
            resume_detail or "Budget cannot resume safely.",
            f"Không thể tiếp tục truy vấn do ngân sách thực thi đã hết hoặc không xác minh được ({resume_reason}).",
        )
        return

    plan = AnalysisPlan.model_validate(snapshot["plan"])
    task = next(item for item in plan.tasks
                if item.task_id == pending.task_id and item.plan_id == pending.plan_id)

    _trace_approval(pending, "running", "Đang thực thi truy vấn đã được xác nhận.")
    budget_token = bind_query_budget(budget)
    try:
        try:
            output = await _dispatch_approved_query(
                pending,
                context,
                task,
                snapshot,
                budget,
                reserved_attempt_id,
                run_control_pipeline,
            )
        except Exception:
            logger.exception(
                "Control pipeline failed for approval %s", pending.approval_id
            )
            message = "Lỗi khi thực thi truy vấn sau xác nhận."
            close_query_budget(
                budget, terminal_reason=budget.stopped_reason or "technical_failure"
            )
            _trace_approval(
                pending,
                "failed",
                "Không thể thực thi truy vấn sau khi xác nhận.",
                duration_ms=(asyncio.get_running_loop().time() - execution_started)
                * 1000,
            )
            fail_res = {
                "approved": True,
                "status": "FAILED",
                "message": message,
                "query_budget": budget.model_dump(mode="json"),
                "budget_terminal_reason": budget.terminal_reason
                or budget.stopped_reason,
            }
            if prior_success:
                task.status = "FAILED"
                task.skip_reason = message
                partial_msg = f"{message} Hệ thống giữ lại {len(prior_success)} kết quả hợp lệ trước đó."
                _record_partial_continuation(
                    store,
                    pending,
                    pending,
                    "FAILED",
                    plan,
                    prior_artifacts,
                    {**snapshot, "query_budget": budget.model_dump(mode="json")},
                    fail_res,
                    partial_msg,
                    message,
                )
                return
            if store.transition_chat(
                pending,
                "FAILED",
                result=fail_res,
            ):
                audit_decision(pending, "FAILED", message)
            return
        status = output["status"]
        _trace_approval(
            pending,
            "completed"
            if status == "SUCCESS"
            else ("waiting" if status == "BLOCKED_HITL" else "failed"),
            "Truy vấn đã thực thi thành công."
            if status == "SUCCESS"
            else (
                "Truy vấn cần xác nhận tài nguyên mới."
                if status == "BLOCKED_HITL"
                else "Truy vấn chưa thể hoàn tất."
            ),
            duration_ms=(asyncio.get_running_loop().time() - execution_started) * 1000,
        )
        inv_reason = output.get("invalidation_reason")
        result = {
            "approved": inv_reason is None,
            "status": status,
            "message": output.get("error_message") or "Truy vấn đã thực thi.",
        }
        if inv_reason is not None:
            result["invalidation_reason"] = inv_reason
        if status == "BLOCKED_HITL" and output.get("sanitized_sql"):
            current_identity = get_current_source_identity()
            chain_check = validate_approval_resume_source(
                pending.source_identity,
                snapshot=snapshot,
                current_identity=current_identity,
            )
            if not chain_check.is_compatible:
                inv_msg = (
                    "Yêu cầu phê duyệt đã hết hiệu lực do nguồn dữ liệu hoặc phiên bản chỉ số "
                    f"không còn hợp lệ ({chain_check.reason}). Vui lòng gửi câu hỏi mới."
                )
                if prior_success:
                    task.status = "FAILED"
                    task.skip_reason = inv_msg
                    close_query_budget(
                        budget,
                        terminal_reason=budget.stopped_reason or "binding_invalidated",
                    )
                    chain_res = {
                        "approved": False,
                        "status": "FAILED",
                        "invalidation_reason": chain_check.reason,
                        "detail": chain_check.detail,
                        "message": inv_msg,
                        "query_budget": budget.model_dump(mode="json"),
                        "budget_terminal_reason": (
                            budget.terminal_reason or budget.stopped_reason
                        ),
                    }
                    _record_partial_continuation(
                        store,
                        pending,
                        pending,
                        "FAILED",
                        plan,
                        prior_artifacts,
                        {**snapshot, "query_budget": budget.model_dump(mode="json")},
                        chain_res,
                        f"{inv_msg} Hệ thống giữ lại {len(prior_success)} kết quả hợp lệ trước đó.",
                        f"{chain_check.reason}: {chain_check.detail or inv_msg}",
                        invalidation_reason=chain_check.reason,
                    )
                    return
                if store.transition_chat(
                    pending,
                    "FAILED",
                    result={
                        "approved": False,
                        "status": "FAILED",
                        "invalidation_reason": chain_check.reason,
                        "detail": chain_check.detail,
                        "message": inv_msg,
                    },
                ):
                    audit_decision(
                        pending,
                        "FAILED",
                        f"{chain_check.reason}: {chain_check.detail or inv_msg}",
                    )
                return
            preserved_identity = pending.source_identity or current_identity.model_dump(
                mode="json"
            )
            replacement_id = str(uuid.uuid4())
            matches = [a for a in budget.attempts if a.attempt_id == reserved_attempt_id
                       and a.status == "waiting_approval" and a.approval_id == pending.approval_id]
            if len(matches) != 1:
                close_query_budget(budget, terminal_reason="binding_invalidated")
                store.transition_chat(pending, "FAILED", result={
                    "status": "FAILED", "approved": False,
                    "invalidation_reason": "ATTEMPT_RESERVATION_INVALID",
                    "query_budget": budget.model_dump(mode="json"),
                })
                return
            matches[0].approval_id = replacement_id
            matches[0].sql_hash = sha256_sql(output["sanitized_sql"])
            pause_for_approval(
                budget,
                approval_id=replacement_id,
                approved_sql=output["sanitized_sql"],
                source_identity=preserved_identity,
                context_hash=snapshot.get("context_hash"),
            )
            replacement_snapshot = {
                **(snapshot or {}),
                "snapshot_version": 1,
                "source_identity": preserved_identity,
                "approved_sql_hash": sha256_sql(output["sanitized_sql"]),
                "reserved_attempt_id": reserved_attempt_id,
                "query_budget": budget.model_dump(mode="json"),
            }
            replacement = PendingApproval(
                approval_id=replacement_id,
                session_id=pending.session_id,
                turn_id=pending.turn_id,
                task_id=pending.task_id,
                plan_id=pending.plan_id,
                user_context=context,
                snapshot=replacement_snapshot,
                source_identity=preserved_identity,
                source_approval_id=pending.approval_id,
                sql=output["sanitized_sql"],
                reason=output.get("hitl_reason"),
                estimated_bytes=output["bytes_scanned"],
                estimated_rows=output.get("estimated_rows"),
            )
            result["next_id"] = replacement.approval_id
            result["query_budget"] = budget.model_dump(mode="json")
            store.save(replacement)
            store.transition_chat(pending, "FAILED", result=result)
            return
        else:
            task.status = "COMPLETED" if status == "SUCCESS" else "FAILED"
            artifact = QueryArtifact(
                task_id=task.task_id,
                attempt_id=reserved_attempt_id,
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
                data_schema_version=output.get("data_schema_version"),
                data_encoding=output.get("data_encoding"),
                column_types=output.get("column_types") or {},
            )
            task.query_artifact = artifact
            result["artifact"] = artifact.model_dump(mode="json")
            if status == "SUCCESS":
                result["data"] = result["artifact"]["data"]
                result["columns"] = artifact.columns
                if artifact.data_schema_version is not None:
                    result["data_schema_version"] = artifact.data_schema_version
                if artifact.data_encoding is not None:
                    result["data_encoding"] = artifact.data_encoding
                if artifact.column_types:
                    result["column_types"] = dict(artifact.column_types)
        if status != "SUCCESS":
            close_query_budget(
                budget,
                terminal_reason=budget.stopped_reason
                or (
                    "safety_policy_blocked"
                    if is_non_retryable_policy_violation(
                        status, output.get("error_type")
                    )
                    else "technical_failure"
                ),
            )
            result["query_budget"] = budget.model_dump(mode="json")
            result["budget_terminal_reason"] = (
                budget.terminal_reason or budget.stopped_reason
            )
        else:
            result["query_budget"] = budget.model_dump(mode="json")
        terminal = "APPROVED" if status == "SUCCESS" else "FAILED"
        if status != "SUCCESS" and prior_success:
            merged_artifacts = [
                item for item in prior_artifacts if item.task_id != task.task_id
            ] + [artifact]
            reason_label = (
                budget.terminal_reason or budget.stopped_reason or inv_reason or status
            )
            partial_msg = (
                f"Không thể hoàn tất bước chờ duyệt ({reason_label}). "
                f"Hệ thống giữ lại {len(prior_success)} kết quả hợp lệ trước đó."
            )
            _record_partial_continuation(
                store,
                pending,
                pending,
                terminal,
                plan,
                merged_artifacts,
                {**snapshot, "query_budget": budget.model_dump(mode="json")},
                result,
                partial_msg,
                f"{inv_reason or status}: {result['message']}",
                invalidation_reason=inv_reason,
            )
            return
        if not store.transition_chat(pending, terminal, result=result):
            return
        if status != "SUCCESS":
            if inv_reason is not None:
                audit_decision(pending, "FAILED", f"{inv_reason}: {result['message']}")
            return
        saved = store.get(approval_id=pending.approval_id)
        artifacts = [item for item in prior_artifacts if item.task_id != task.task_id]
        artifacts.append(artifact)
        if any(item.status == "PLANNED" for item in plan.tasks):
            post_check = validate_approval_resume_source(
                pending.source_identity, snapshot=snapshot
            )
            if not post_check.is_compatible:
                inv_msg = (
                    "Đã hoàn tất truy vấn đã phê duyệt, nhưng các bước kế tiếp bị dừng do "
                    f"nguồn dữ liệu hoặc phiên bản chỉ số đã thay đổi ({post_check.reason})."
                )
                close_query_budget(
                    budget,
                    terminal_reason=budget.stopped_reason or "binding_invalidated",
                )
                snapshot["query_budget"] = budget.model_dump(mode="json")
                _record_partial_continuation(
                    store,
                    pending,
                    saved,
                    terminal,
                    plan,
                    artifacts,
                    snapshot,
                    result,
                    inv_msg,
                    f"mid_continuation_{post_check.reason}: {post_check.detail or inv_msg}",
                    invalidation_reason=post_check.reason,
                )
                return
        try:
            resume_question = snapshot["question"]
            scope_block = format_canonical_scope_prompt_block(
                snapshot.get("analysis_context"),
                snapshot.get("requirements"),
            )
            if scope_block and "CANONICAL BACKEND ANALYSIS SCOPE" not in str(
                resume_question
            ):
                resume_question = f"{resume_question}\n\n{scope_block}"
            ctx_snap = snapshot.get("analysis_context")
            ctx_snap_dict = ctx_snap if isinstance(ctx_snap, dict) else None
            reqs_snap = snapshot.get("requirements")
            reqs_snap_list = reqs_snap if isinstance(reqs_snap, list) else []
            session_token = set_current_session_id(pending.session_id)
            scope_token = bind_turn_scope(
                TurnScopeBinding(
                    user_id=effective_ctx.user_id,
                    session_id=pending.session_id,
                    turn_id=pending.turn_id,
                    original_question=str(
                        snapshot.get("original_question") or snapshot["question"]
                    ),
                    analysis_context=ctx_snap_dict,
                    requirements=reqs_snap_list,
                    business_reference_date=snapshot.get("business_reference_date"),
                    analytics_timezone=str(snapshot.get("analytics_timezone") or "UTC"),
                    requested_reference_turn_id=snapshot.get(
                        "requested_reference_turn_id"
                    ),
                    resolved_reference_turn_id=snapshot.get(
                        "resolved_reference_turn_id"
                    )
                    or (
                        ctx_snap_dict.get("reference_turn_id")
                        if ctx_snap_dict is not None
                        else None
                    ),
                )
            )
            try:
                state = await build_analytics_graph().ainvoke(
                    {
                        "question": resume_question,
                        "original_question": snapshot.get("original_question")
                        or snapshot["question"],
                        "analysis_context": snapshot.get("analysis_context"),
                        "requirements": snapshot.get("requirements") or [],
                        "business_reference_date": snapshot.get(
                            "business_reference_date"
                        ),
                        "analytics_timezone": snapshot.get("analytics_timezone"),
                        "turn_resolution": snapshot.get("turn_resolution"),
                        "analysis_mode": snapshot["analysis_mode"],
                        "plan": plan,
                        "artifacts": artifacts,
                        "expected_source_identity": pending.source_identity,
                        "expected_snapshot": snapshot,
                        "user_context": effective_ctx.model_copy(
                            update={"approval_id": pending.approval_id}
                        ),
                        "session_id": pending.session_id,
                        "query_budget": budget,
                    }
                )
            finally:
                reset_turn_scope(scope_token)
                reset_current_session_id(session_token)
            next_pending = store.chat_pending(
                pending.session_id, pending.turn_id, pending.approval_id
            )
            if next_pending:
                result["next_id"] = next_pending.approval_id
                result["query_budget"] = budget.model_dump(mode="json")
            else:
                final_budget = state.get("query_budget") or budget
                if (
                    not final_budget.is_terminal
                    and not final_budget.is_paused_waiting_approval
                ):
                    close_query_budget(
                        final_budget,
                        terminal_reason=final_budget.stopped_reason,
                    )
                state["query_budget"] = final_budget
                if state.get("verification") is None:
                    from src.agents.analytics.verification import (
                        verify_post_execution_sync,
                    )
                    from src.agents.analytics.verification_core.finalization import (
                        reconcile_response_package,
                    )
                    from src.models.artifacts import ResponsePackage

                    ver_res, _derived_tbls, _ = verify_post_execution_sync(
                        state.get("artifacts", []),
                        analysis_context=snapshot.get("analysis_context"),
                        requirements=snapshot.get("requirements"),
                        plan=state.get("plan") or plan,
                        query_budget=final_budget,
                        source_identity=pending.source_identity,
                        require_attempt_lineage=False,
                        allow_verification_query=False,
                    )
                    raw_pkg = state.get("response_package")
                    raw_status = str(state.get("status") or "COMPLETED")
                    pkg_status = (
                        raw_status
                        if raw_status in {"COMPLETED", "PARTIAL", "FAILED"}
                        else (
                            "FAILED"
                            if raw_status in {"ERROR", "TIMEOUT", "CANCELLED"}
                            else "PARTIAL"
                        )
                    )
                    pkg_obj = (
                        ResponsePackage.model_validate(
                            {
                                "session_id": pending.session_id,
                                **raw_pkg,
                                "status": pkg_status,
                            }
                        )
                        if isinstance(raw_pkg, dict)
                        else ResponsePackage(
                            session_id=pending.session_id,
                            status=pkg_status,
                            direct_answer=str(state.get("final_answer") or ""),
                        )
                    )
                    finalization = reconcile_response_package(
                        package=pkg_obj,
                        verification=ver_res,
                        analysis_context=snapshot.get("analysis_context"),
                        requirements=snapshot.get("requirements"),
                        plan=state.get("plan") or plan,
                        artifacts=state.get("artifacts", []),
                        evaluation=None,
                        selected_fact_refs=None,
                        llm_next_checks=None,
                        terminal_error_status=None,
                        budget_stopped_reason=(
                            final_budget.terminal_reason or final_budget.stopped_reason
                        ),
                        finalize_next_checks=True,
                        validate_narrative=raw_status
                        not in {"CANCELLED", "EXPIRED", "ERROR", "FAILED"},
                    )
                    pkg_obj = finalization.package
                    ver_res = finalization.verification
                    if isinstance(raw_pkg, dict):
                        state["response_package"] = {
                            **raw_pkg,
                            **pkg_obj.model_dump(mode="json"),
                        }
                    if pkg_obj.direct_answer:
                        state["final_answer"] = pkg_obj.direct_answer
                    comp_st = finalization.completion_status
                    r_type = finalization.response_type
                    state["verification"] = ver_res.model_dump(mode="json")
                    state["response_type"] = r_type
                    if comp_st in {"COMPLETED", "PARTIAL"} and state.get(
                        "status"
                    ) not in {"FAILED", "ERROR"}:
                        state["status"] = comp_st
                response = _assemble_resumed_query_response(
                    state, snapshot, pending, context, assemble_query_response
                )
                if state_inv_reason := state.get("invalidation_reason"):
                    result["invalidation_reason"] = state_inv_reason
                    response.metadata["invalidation_reason"] = state_inv_reason
                    audit_decision(
                        pending,
                        "FAILED",
                        f"mid_continuation_{state_inv_reason}: {result.get('message', '')}",
                    )
                result["query_budget"] = final_budget.model_dump(mode="json")
                if final_budget.terminal_reason or final_budget.stopped_reason:
                    result["budget_terminal_reason"] = (
                        final_budget.terminal_reason or final_budget.stopped_reason
                    )
                result["turn"] = response.model_dump(mode="json")
            store.transition_chat(saved, terminal, result=result)
        except Exception:
            logger.exception(
                "Analytics continuation failed for approval %s", pending.approval_id
            )
            close_query_budget(
                budget,
                terminal_reason=budget.stopped_reason or "technical_failure",
            )
            snapshot["query_budget"] = budget.model_dump(mode="json")
            _record_partial_continuation(
                store,
                pending,
                saved,
                terminal,
                plan,
                artifacts,
                snapshot,
                result,
                "Đã hoàn tất truy vấn đã phê duyệt, nhưng các bước phân tích tiếp theo gặp sự cố thực thi.",
                "Analytics continuation failed after approved task execution.",
            )
    finally:
        reset_query_budget(budget_token)
