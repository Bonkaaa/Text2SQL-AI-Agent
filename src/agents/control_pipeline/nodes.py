import hashlib
import logging
import time
import uuid
from dataclasses import asdict
from typing import Any

from langgraph.types import interrupt

from src.agents.analytics.query_budget import (
    can_run_explain_probe,
    cancel_execution,
    commit_sql_dispatch,
    complete_sql_attempt,
    compute_warehouse_query_timeout,
    record_cancellation_event,
    record_explain_probe,
    release_sql_attempt,
    reserve_sql_attempt,
)
from src.agents.control_pipeline.hitl_evaluator import has_cartesian_join_risk
from src.config import get_settings
from src.models.artifacts import QueryArtifact
from src.models.state import ControlPipelineOutput, ControlState
from src.utils.ast_sanitizer import sanitize_and_validate_sql
from src.utils.audit_logger import AuditEvent, AuditLogger, log_audit_event
from src.utils.db_connector import (
    BaseWarehouseConnector,
    get_duckdb_connector,
    reset_warehouse_call_deadlines,
    set_warehouse_call_deadlines,
)
from src.utils.rbac_enforcer import enforce_rbac_policy

logger = logging.getLogger(__name__)


def _same_canonical_sql(sql_a: str, sql_b: str, state: ControlState) -> bool:
    """Compare two SQL strings after identical AST canonicalization."""
    if sql_a == sql_b:
        return True
    settings = get_settings()
    parsed_a = sanitize_and_validate_sql(
        sql=sql_a,
        default_limit=settings.default_row_limit,
        restrict_external_functions=state.get("manual_sql", False),
        reject_row_references=state.get("manual_sql", False),
    )
    parsed_b = sanitize_and_validate_sql(
        sql=sql_b,
        default_limit=settings.default_row_limit,
        restrict_external_functions=state.get("manual_sql", False),
        reject_row_references=state.get("manual_sql", False),
    )
    return (
        parsed_a.is_valid
        and parsed_b.is_valid
        and parsed_a.sanitized_sql == parsed_b.sanitized_sql
    )


def ast_check_node(state: ControlState) -> dict[str, Any]:
    """Kiểm tra cú pháp và an toàn SQL bằng AST Parser (sqlglot)."""
    sql = state.get("sql", "")
    settings = get_settings()

    result = sanitize_and_validate_sql(
        sql=sql,
        default_limit=settings.default_row_limit,
        restrict_external_functions=state.get("manual_sql", False),
        reject_row_references=state.get("manual_sql", False),
    )

    if not result.is_valid:
        return {
            "ast_valid": False,
            "status": "BLOCKED_AST",
            "error_type": result.error_type or "AST_VALIDATION_ERROR",
            "error_message": result.error_message,
        }

    approved_sql = state.get("approved_sql")
    if approved_sql is not None and not _same_canonical_sql(
        approved_sql, result.sanitized_sql or "", state
    ):
        return {
            "ast_valid": False,
            "status": "BLOCKED_AST",
            "error_type": "APPROVED_SQL_CHANGED",
            "error_message": "Câu SQL sau kiểm duyệt khác với câu đã được phê duyệt.",
            "skip_diagnostics": True,
        }

    return {
        "ast_valid": True,
        "sql": result.sanitized_sql,
        "tables_used": result.tables_used,
        "columns_used": result.columns_used,
        "has_star": result.has_star,
    }


def rbac_check_node(state: ControlState) -> dict[str, Any]:
    """Kiểm tra quyền hạn truy cập bảng và cột (RBAC) theo UserContext."""
    tables_used = state.get("tables_used", [])
    columns_used = state.get("columns_used", [])
    user_context = state.get("user_context")
    has_star = state.get("has_star", False)

    if not user_context:
        return {
            "rbac_valid": False,
            "status": "BLOCKED_RBAC",
            "error_type": "MISSING_USER_CONTEXT",
            "error_message": "Thiếu thông tin ngữ cảnh người dùng (UserContext).",
        }

    result = enforce_rbac_policy(
        tables_used=tables_used,
        columns_used=columns_used,
        user_context=user_context,
        has_star=has_star,
    )

    if not result.is_allowed:
        return {
            "rbac_valid": False,
            "status": "BLOCKED_RBAC",
            "error_type": result.error_type or "UNAUTHORIZED_ACCESS",
            "error_message": result.error_message,
        }

    return {"rbac_valid": True}


def _check_control_source_provenance(
    state: ControlState,
    connector: BaseWarehouseConnector,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Capture current source identity and enforce expected provenance when provided."""
    from src.agents.analytics.intent import validate_approval_resume_source
    from src.models.analysis import SourceIdentity
    from src.utils.db_connector import get_current_source_identity

    hitl_resumed = bool(state.get("hitl_resumed", False))
    expected_identity = state.get("expected_source_identity")
    expected_snapshot = state.get("expected_snapshot")
    if expected_identity is None and hitl_resumed:
        expected_identity = state.get("captured_source_identity")
    requires_verification = (
        hitl_resumed
        or expected_identity is not None
        or expected_snapshot is not None
    )

    current_identity: SourceIdentity | None = None
    if hasattr(connector, "get_source_identity"):
        try:
            candidate = get_current_source_identity(connector=connector)
        except Exception:  # noqa: BLE001
            candidate = None
        if isinstance(candidate, SourceIdentity):
            current_identity = candidate

    if current_identity is None:
        if not requires_verification:
            return None, None
        return None, {
            "status": "DB_ERROR",
            "error_type": "source_identity_unavailable",
            "invalidation_reason": "source_identity_unavailable",
            "error_message": "Connector không hỗ trợ xác thực danh tính nguồn dữ liệu.",
            "skip_diagnostics": True,
        }

    captured = current_identity.model_dump(mode="json")
    if not requires_verification:
        return captured, None

    check = validate_approval_resume_source(
        expected_identity,
        snapshot=expected_snapshot if isinstance(expected_snapshot, dict) else None,
        current_identity=current_identity,
    )
    if check.is_compatible:
        return captured, None

    reason = check.reason or "SOURCE_INVALIDATED"
    return captured, {
        "status": "DB_ERROR",
        "error_type": reason,
        "invalidation_reason": reason,
        "error_message": check.detail
        or "Nguồn dữ liệu hoặc phiên bản chỉ số đã thay đổi trước khi thực thi.",
        "skip_diagnostics": True,
    }


def cost_guard_node(
    state: ControlState,
    db_connector: BaseWarehouseConnector | None = None,
) -> dict[str, Any]:
    """Ước lượng chi phí quét dữ liệu (EXPLAIN / dry-run) và so với budget."""
    sql = state.get("sql", "")
    user_context = state.get("user_context")
    connector = db_connector or get_duckdb_connector()

    if getattr(connector, "is_quarantined", False):
        return {
            "cost_valid": False,
            "status": "DB_ERROR",
            "error_type": "CONNECTOR_QUARANTINED",
            "error_message": "Warehouse connector đang bị cô lập do cleanup không hoàn tất ở truy vấn trước.",
            "skip_diagnostics": True,
            "connector_quarantined": True,
        }

    captured, provenance_error = _check_control_source_provenance(state, connector)
    if provenance_error is not None:
        return {
            "cost_valid": False,
            **({"captured_source_identity": captured} if captured is not None else {}),
            **provenance_error,
        }

    budget = state.get("query_budget")
    settings = get_settings()

    if budget is not None:
        can_probe, probe_deny = can_run_explain_probe(budget)
        if not can_probe:
            return {
                "cost_valid": False,
                "status": "TIMEOUT" if probe_deny == "active_time_exhausted" else "BLOCKED_COST",
                "error_type": (probe_deny or "ACTIVE_TIME_EXHAUSTED").upper(),
                "error_message": f"Không thể chạy EXPLAIN Cost Guard do ngân sách ({probe_deny}).",
                "budget_terminal_reason": probe_deny,
                "skip_diagnostics": True,
                **({"captured_source_identity": captured} if captured is not None else {}),
            }

    engine_kind = (
        str(captured.get("source_kind"))
        if isinstance(captured, dict) and captured.get("source_kind")
        else ("bigquery" if "bigquery" in type(connector).__name__.lower() else "duckdb")
    )
    max_budget = settings.effective_max_bytes(engine_kind)
    if user_context:
        max_budget = min(max_budget, user_context.max_cost_bytes)

    explain_timeout = float(getattr(settings, "warehouse_explain_timeout_seconds", 5.0))
    grace = float(getattr(settings, "warehouse_cleanup_grace_seconds", 2.0))

    if budget is not None:
        q_rem, g_rem = compute_warehouse_query_timeout(
            budget, max_query_timeout=explain_timeout, cleanup_grace_seconds=grace
        )
        if q_rem <= 0:
            return {
                "cost_valid": False,
                "status": "TIMEOUT",
                "error_type": "ACTIVE_TIME_EXHAUSTED",
                "error_message": "Hết thời gian ngân sách trước bước EXPLAIN Cost Guard.",
                "budget_terminal_reason": "active_time_exhausted",
                "skip_diagnostics": True,
                **({"captured_source_identity": captured} if captured is not None else {}),
            }
        explain_timeout, grace = q_rem, g_rem

    deadline_tokens = set_warehouse_call_deadlines(
        cleanup_grace_seconds=grace,
        explain_timeout_seconds=explain_timeout,
    )
    try:
        estimate = connector.estimate_query_cost(sql=sql, max_budget_bytes=max_budget)
    finally:
        reset_warehouse_call_deadlines(deadline_tokens)

    if getattr(connector, "is_quarantined", False):
        if budget is not None:
            cancel_execution(budget, "cleanup_incomplete", "Connector quarantined during EXPLAIN.")
            record_cancellation_event(
                budget,
                stage="cost_guard_explain",
                target="warehouse",
                local_worker_state="cleanup_incomplete",
                connector_quarantined=True,
                detail="EXPLAIN cleanup exceeded grace window.",
            )
        return {
            "cost_valid": False,
            "status": "DB_ERROR",
            "error_type": "CLEANUP_INCOMPLETE_QUARANTINED",
            "error_message": "EXPLAIN timeout và cleanup chưa hoàn tất; connector đã bị cô lập.",
            "budget_terminal_reason": "cleanup_incomplete",
            "connector_quarantined": True,
            "skip_diagnostics": True,
            **({"captured_source_identity": captured} if captured is not None else {}),
        }

    if getattr(estimate, "timed_out", False):
        if budget is not None:
            record_explain_probe(
                budget,
                task_id=state.get("analysis_task_id"),
                attempt_id=state.get("attempt_id"),
                sql=sql,
                status="timed_out",
                estimate_source=getattr(
                    estimate, "estimate_source", "duckdb_explain_timeout"
                ),
                duration_ms=getattr(estimate, "explain_latency_ms", 0.0),
                error_reason=estimate.explanation,
            )
        return {
            "cost_valid": False,
            "status": "TIMEOUT",
            "error_type": "TIMEOUT",
            "error_message": estimate.explanation
            or "Bước ước lượng chi phí EXPLAIN vượt quá thời gian tối đa cho phép.",
            **({"captured_source_identity": captured} if captured is not None else {}),
        }

    if budget is not None:
        record_explain_probe(
            budget,
            task_id=state.get("analysis_task_id"),
            attempt_id=state.get("attempt_id"),
            sql=sql,
            status="failed" if estimate.syntax_or_schema_error else "completed",
            estimated_bytes=estimate.estimated_bytes,
            estimated_rows=estimate.estimated_rows,
            estimate_source=getattr(estimate, "estimate_source", "explain"),
            duration_ms=getattr(estimate, "explain_latency_ms", 0.0),
            error_reason=estimate.syntax_or_schema_error,
        )

    # Nếu phát hiện lỗi cú pháp hoặc schema (binder/catalog error) khi DB chuẩn bị kế hoạch
    if estimate.syntax_or_schema_error:
        return {
            "cost_valid": False,
            "status": "DB_ERROR",
            "error_type": "RUNTIME_ERROR",
            "error_message": estimate.syntax_or_schema_error,
            **({"captured_source_identity": captured} if captured is not None else {}),
        }

    if not estimate.is_within_budget or not 0 <= estimate.estimated_bytes <= max_budget:
        return {
            "cost_valid": False,
            "status": "BLOCKED_COST",
            "error_type": "EXCEEDED_COST_LIMIT",
            "error_message": estimate.explanation
            or "Chi phí quét dữ liệu của truy vấn vượt quá ngân sách cho phép.",
            **({"captured_source_identity": captured} if captured is not None else {}),
        }

    rows_threshold = settings.effective_hitl_rows_threshold(engine_kind)
    est_rows = estimate.estimated_rows or 0
    ratio_hitl = estimate.estimated_bytes >= max_budget * settings.hitl_budget_ratio_threshold
    rows_hitl = est_rows >= rows_threshold
    cartesian_hitl = has_cartesian_join_risk(sql)
    is_hitl = settings.hitl_enabled and (ratio_hitl or rows_hitl or cartesian_hitl)
    hitl_reason: str | None = None
    if is_hitl:
        reasons: list[str] = []
        if ratio_hitl:
            reasons.append(
                f"estimated_bytes={estimate.estimated_bytes:,} bytes (>= {settings.hitl_budget_ratio_threshold:.0%} của {max_budget:,} bytes)"
            )
        if rows_hitl:
            reasons.append(
                f"estimated_rows={est_rows:,} rows (>= ngưỡng {rows_threshold:,} rows)"
            )
        if cartesian_hitl:
            reasons.append("phát hiện Cartesian/Cross Join")
        est_src = getattr(estimate, "estimate_source", "explain")
        est_ms = getattr(estimate, "explain_latency_ms", 0.0)
        hitl_reason = (
            f"Ước tính tài nguyên chạm ngưỡng cảnh báo [{est_src}, explain={est_ms:.2f}ms]: "
            + "; ".join(reasons)
            + "."
        )

    return {
        "cost_valid": True,
        "estimated_bytes": estimate.estimated_bytes,
        "estimated_rows": estimate.estimated_rows,
        "hitl_required": is_hitl,
        "hitl_reason": hitl_reason,
        **({"captured_source_identity": captured} if captured is not None else {}),
    }


def hitl_gate_node(state: ControlState) -> dict[str, Any]:
    """Chốt chặn Human-in-the-loop tạm dừng graph qua interrupt() chờ duyệt."""
    # Nếu không yêu cầu HITL hoặc đã được phê duyệt từ trước
    if not state.get("hitl_required", False):
        return {"hitl_approved": True}

    if state.get("defer_hitl", False):
        return {
            "hitl_approved": False,
            "status": "BLOCKED_HITL",
            "error_type": "HITL_REQUIRED",
            "error_message": state.get("hitl_reason")
            or "Truy vấn cần người dùng xác nhận trước khi thực thi.",
        }

    if (
        state.get("approved_sql") is not None
        and _same_canonical_sql(
            str(state["approved_sql"]), str(state.get("sql") or ""), state
        )
    ) or state.get("hitl_approved") is True:
        return {"hitl_approved": True}

    # Kích hoạt tạm dừng phiên chờ người dùng phản hồi
    interrupt_payload = {
        "sql": state.get("sql", ""),
        "estimated_bytes": state.get("estimated_bytes", 0),
        "tables_used": state.get("tables_used", []),
        "session_id": state.get("session_id", ""),
        "hitl_reason": state.get("hitl_reason"),
    }

    decision = interrupt(interrupt_payload)

    # Phân tích phản hồi sau khi resume
    is_approved = False
    if isinstance(decision, dict):
        is_approved = bool(decision.get("hitl_approved", False))
    elif isinstance(decision, bool):
        is_approved = decision

    if not is_approved:
        return {
            "hitl_approved": False,
            "status": "BLOCKED_HITL",
            "error_type": "HITL_REJECTED",
            "error_message": "Truy vấn bị từ chối bởi người dùng qua phê duyệt HITL.",
        }

    resume_update: dict[str, Any] = {"hitl_approved": True, "hitl_resumed": True}
    if (
        state.get("expected_source_identity") is None
        and "captured_source_identity" in state
    ):
        resume_update["expected_source_identity"] = state["captured_source_identity"]
    return resume_update


def execute_node(
    state: ControlState,
    db_connector: BaseWarehouseConnector | None = None,
) -> dict[str, Any]:
    """Thực thi câu truy vấn an toàn trên database với timeout, dispatch guard và quarantine."""
    sql = state.get("sql", "")
    connector = db_connector or get_duckdb_connector()
    if getattr(connector, "is_quarantined", False):
        return {
            "status": "DB_ERROR",
            "error_type": "CONNECTOR_QUARANTINED",
            "error_message": "Warehouse connector đang bị cô lập; không cho phép thực thi truy vấn mới.",
            "execution_time_ms": 0.0,
            "worker_state": "quarantined_rejected",
            "connector_quarantined": True,
            "skip_diagnostics": True,
        }

    captured, provenance_error = _check_control_source_provenance(state, connector)
    if provenance_error is not None:
        return {
            **provenance_error,
            "execution_time_ms": 0.0,
            **({"captured_source_identity": captured} if captured is not None else {}),
        }

    settings = get_settings()
    budget = state.get("query_budget")
    attempt_id = state.get("attempt_id")
    approval_id = state.get("processing_approval_id")
    processing_owner = state.get("processing_owner")
    lease_remaining: float | None = None
    lease = None

    if approval_id:
        from src.agents.control_pipeline.pending_store import get_pending_store

        store = get_pending_store()
        lease = store.get(approval_id=approval_id)
        if (
            lease is None
            or lease.status != "PROCESSING"
            or lease.processing_owner != processing_owner
        ):
            return {
                "status": "DB_ERROR",
                "error_type": "APPROVAL_LEASE_LOST",
                "error_message": "Phiên xử lý phê duyệt đã mất quyền sở hữu hoặc không còn ở trạng thái PROCESSING.",
                "execution_time_ms": 0.0,
                "skip_diagnostics": True,
            }
        lease_window = float(getattr(settings, "hitl_lease_timeout_seconds", 60))
        elapsed_lease = max(0.0, time.time() - float(lease.processing_started_at or 0.0))
        lease_remaining = lease_window - elapsed_lease
        if lease_remaining <= 1.0:
            return {
                "status": "TIMEOUT",
                "error_type": "APPROVAL_LEASE_EXPIRED",
                "error_message": "Thời hạn lease xử lý phê duyệt đã hết trước khi thực thi.",
                "execution_time_ms": 0.0,
                "skip_diagnostics": True,
            }

    dispatch_id = uuid.uuid4().hex
    timeout: float = float(settings.query_timeout_seconds)
    cleanup_grace: float = float(getattr(settings, "warehouse_cleanup_grace_seconds", 2.0))

    if budget is not None:
        if attempt_id is None:
            reserved_attempt, reserve_err = reserve_sql_attempt(
                budget,
                plan_id=state.get("analysis_plan_id"),
                task_id=state.get("analysis_task_id") or "direct",
                kind="manual" if state.get("manual_sql") else "primary",
                sql=sql,
            )
            if reserved_attempt is None:
                return {
                    "status": "TIMEOUT" if reserve_err == "active_time_exhausted" else "BLOCKED_COST",
                    "error_type": (reserve_err or "sql_budget_exhausted").upper(),
                    "error_message": f"Không thể cấp phát lượt SQL tại warehouse ({reserve_err}).",
                    "execution_time_ms": 0.0,
                    "budget_terminal_reason": reserve_err,
                    "skip_diagnostics": True,
                }
            attempt_id = reserved_attempt.attempt_id

        timeout, cleanup_grace = compute_warehouse_query_timeout(
            budget,
            max_query_timeout=float(settings.query_timeout_seconds),
            cleanup_grace_seconds=cleanup_grace,
            lease_remaining_seconds=lease_remaining,
        )
        if timeout <= 0:
            release_sql_attempt(budget, attempt_id, reason="active_time_exhausted")
            return {
                "status": "TIMEOUT",
                "error_type": "ACTIVE_TIME_EXHAUSTED",
                "error_message": "Không còn đủ thời gian ngân sách hoạt động để thực thi SQL kèm cleanup grace.",
                "execution_time_ms": 0.0,
                "budget_terminal_reason": "active_time_exhausted",
                "skip_diagnostics": True,
            }

    if approval_id and lease is not None:
        from src.agents.control_pipeline.pending_store import get_pending_store

        store = get_pending_store()
        if not store.begin_query_dispatch(
            approval_id=approval_id,
            session_id=state.get("session_id", lease.session_id),
            turn_id=lease.turn_id,
            processing_owner=str(processing_owner or ""),
            marker={
                "dispatch_id": dispatch_id,
                "attempt_id": attempt_id,
                "task_id": state.get("analysis_task_id") or lease.task_id,
                "sql_hash": hashlib.sha256(sql.encode("utf-8")).hexdigest(),
                "dispatched_at": time.time(),
            },
        ):
            return {
                "status": "DB_ERROR",
                "error_type": "APPROVAL_DISPATCH_CONFLICT",
                "error_message": "Truy vấn phê duyệt đã được dispatch trước đó hoặc lease đã thay đổi.",
                "execution_time_ms": 0.0,
                "skip_diagnostics": True,
            }

    if budget is not None and attempt_id is not None:
        ok_dispatch, dispatch_err = commit_sql_dispatch(
            budget,
            attempt_id,
            sanitized_sql=sql,
            dispatch_id=dispatch_id,
            approval_id=approval_id or getattr(state.get("user_context"), "approval_id", None),
        )
        if not ok_dispatch:
            if dispatch_err == "sql_budget_exhausted":
                release_sql_attempt(budget, attempt_id, reason="sql_budget_exhausted")
            return {
                "status": "TIMEOUT" if dispatch_err == "active_time_exhausted" else "BLOCKED_COST",
                "error_type": (dispatch_err or "DISPATCH_BLOCKED").upper(),
                "error_message": f"Chặn dispatch SQL tại warehouse ({dispatch_err}).",
                "execution_time_ms": 0.0,
                "budget_terminal_reason": dispatch_err,
                "skip_diagnostics": True,
            }

    deadline_tokens = set_warehouse_call_deadlines(cleanup_grace_seconds=cleanup_grace)
    try:
        result = connector.execute_query(sql=sql, timeout_seconds=timeout)
    finally:
        reset_warehouse_call_deadlines(deadline_tokens)

    worker_state = getattr(result, "worker_state", "completed")
    connector_quarantined = bool(getattr(result, "connector_quarantined", False))

    if budget is not None and attempt_id is not None:
        if result.success:
            complete_sql_attempt(
                budget,
                attempt_id,
                status="completed",
                duration_ms=result.execution_time_ms,
                worker_state="stopped",
            )
        else:
            is_to = bool(getattr(result, "timed_out", False)) or (
                "thời gian tối đa" in (result.error_message or "").lower()
                or "timeout" in (result.error_message or "").lower()
            )
            complete_sql_attempt(
                budget,
                attempt_id,
                status="timed_out" if is_to else "failed",
                duration_ms=result.execution_time_ms,
                worker_state=(
                    "cleanup_incomplete"
                    if connector_quarantined
                    else ("stopped" if worker_state != "running" else "unknown")
                ),
                error_reason=result.error_message,
            )
            if connector_quarantined:
                cancel_execution(
                    budget,
                    "cleanup_incomplete",
                    "Warehouse cleanup exceeded grace; connector quarantined.",
                )
                record_cancellation_event(
                    budget,
                    stage="warehouse_execute",
                    target="warehouse",
                    local_worker_state="cleanup_incomplete",
                    connector_quarantined=True,
                    detail=result.error_message,
                )
            elif is_to:
                record_cancellation_event(
                    budget,
                    stage="warehouse_execute",
                    target="warehouse",
                    local_worker_state="stopped"
                    if worker_state == "stopped"
                    else "cleanup_incomplete",
                    connector_quarantined=connector_quarantined,
                    detail=result.error_message,
                )

    if not result.success:
        err_msg = result.error_message or "Lỗi không xác định khi thực thi trên DB."
        is_timeout = bool(getattr(result, "timed_out", False)) or (
            "thời gian tối đa" in err_msg or "timeout" in err_msg.lower()
        )

        status = "TIMEOUT" if is_timeout and not connector_quarantined else (
            "DB_ERROR" if connector_quarantined else ("TIMEOUT" if is_timeout else "DB_ERROR")
        )
        error_type = (
            getattr(result, "error_code", None)
            or ("TIMEOUT" if is_timeout else "RUNTIME_ERROR")
        )

        return {
            "status": status,
            "error_type": error_type,
            "error_message": err_msg,
            "execution_time_ms": result.execution_time_ms,
            "worker_state": worker_state,
            "connector_quarantined": connector_quarantined,
            **({"budget_terminal_reason": "cleanup_incomplete"} if connector_quarantined else {}),
            **({"skip_diagnostics": True} if connector_quarantined else {}),
        }

    output: ControlPipelineOutput = {
        "is_valid": True,
        "status": "SUCCESS",
        "error_type": None,
        "error_message": None,
        "actionable_feedback": None,
        "diagnostic_result": None,
        "data": result.data,
        "columns": result.columns,
        "row_count": len(result.data or []),
        "tables_used": state.get("tables_used", []),
        "columns_used": state.get("columns_used", []),
        "bytes_scanned": state.get("estimated_bytes", 0),
        "execution_time_ms": result.execution_time_ms,
        "hitl_required": state.get("hitl_required", False),
        "hitl_reason": state.get("hitl_reason"),
        "data_schema_version": result.data_schema_version,
        "data_encoding": result.data_encoding,
        "column_types": dict(result.column_types),
        "worker_state": worker_state,
        "connector_quarantined": False,
    }

    question = state.get("question")
    if (
        question is not None
        and state.get("approved_sql") is None
        and not state.get("skip_semantic_validation", False)
    ):
        from src.agents.analytics.semantic_validator import validate_execution_semantics

        def _budgeted_probe_executor(probe_sql: str) -> bool | None:
            if getattr(connector, "is_quarantined", False):
                return None
            probe_ast = sanitize_and_validate_sql(
                probe_sql, default_limit=settings.default_row_limit
            )
            if not probe_ast.is_valid:
                return None
            u_ctx = state.get("user_context")
            if u_ctx is not None:
                probe_rbac = enforce_rbac_policy(
                    tables_used=probe_ast.tables_used,
                    columns_used=probe_ast.columns_used,
                    user_context=u_ctx,
                    has_star=probe_ast.has_star,
                )
                if not probe_rbac.is_allowed:
                    return None
            clean_probe = probe_ast.sanitized_sql or probe_sql

            if budget is None:
                res = connector.execute_query(clean_probe, timeout_seconds=3)
                return bool(res.data) if res.success and isinstance(res.data, list) else None

            probe_attempt, _ = reserve_sql_attempt(
                budget,
                plan_id=state.get("analysis_plan_id"),
                task_id=state.get("analysis_task_id") or "semantic_probe",
                kind="probe",
                sql=clean_probe,
            )
            if probe_attempt is None:
                return None

            probe_timeout, probe_grace = compute_warehouse_query_timeout(
                budget, max_query_timeout=3.0, cleanup_grace_seconds=cleanup_grace
            )
            if probe_timeout <= 0:
                release_sql_attempt(
                    budget,
                    probe_attempt.attempt_id,
                    reason="active_time_exhausted",
                    rejected_before_dispatch=True,
                )
                return None

            ok_p, _ = commit_sql_dispatch(
                budget, probe_attempt.attempt_id, sanitized_sql=clean_probe
            )
            if not ok_p:
                release_sql_attempt(
                    budget,
                    probe_attempt.attempt_id,
                    reason="probe_dispatch_blocked",
                    rejected_before_dispatch=True,
                )
                return None

            p_tokens = set_warehouse_call_deadlines(cleanup_grace_seconds=probe_grace)
            try:
                p_res = connector.execute_query(clean_probe, timeout_seconds=probe_timeout)
            finally:
                reset_warehouse_call_deadlines(p_tokens)
            p_quar = bool(getattr(p_res, "connector_quarantined", False))
            complete_sql_attempt(
                budget,
                probe_attempt.attempt_id,
                status="completed" if p_res.success else ("timed_out" if getattr(p_res, "timed_out", False) else "failed"),
                duration_ms=p_res.execution_time_ms,
                worker_state="cleanup_incomplete" if p_quar else "stopped",
                error_reason=p_res.error_message,
            )
            if p_quar:
                cancel_execution(budget, "cleanup_incomplete", "Connector quarantined during semantic probe.")
                return None
            if p_res.success and isinstance(p_res.data, list):
                return bool(p_res.data)
            return None

        # Keep verification in the warehouse worker and on the executing connector.
        semantic = validate_execution_semantics(
            sql=sql,
            data=result.data,
            columns=result.columns,
            row_count=output["row_count"],
            question=question,
            db_connector=connector,
            column_types=result.column_types,
            probe_executor=_budgeted_probe_executor,
        )
        if getattr(connector, "is_quarantined", False):
            return {
                "is_valid": False,
                "status": "DB_ERROR",
                "error_type": "CLEANUP_INCOMPLETE_QUARANTINED",
                "error_message": "Connector đã bị cô lập trong lúc kiểm tra ngữ nghĩa.",
                "actionable_feedback": "Kết nối kho dữ liệu đang bị cô lập để bảo toàn trạng thái phiên.",
                "data": None,
                "columns": None,
                "row_count": 0,
                "bytes_scanned": state.get("estimated_bytes", 0),
                "estimated_rows": state.get("estimated_rows"),
                "execution_time_ms": result.execution_time_ms,
                "worker_state": "cleanup_incomplete",
                "connector_quarantined": True,
                "budget_terminal_reason": "cleanup_incomplete",
                "skip_diagnostics": True,
            }
        output["semantic_validation"] = asdict(semantic)
        if not semantic.is_valid:
            output.update(
                is_valid=False,
                status="SEMANTIC_ERROR",
                error_type=semantic.error_type,
                error_message=semantic.actionable_feedback,
                actionable_feedback=semantic.actionable_feedback,
            )

    artifact = QueryArtifact(
        sql=sql,
        status=output["status"],
        data=result.data or [],
        columns=result.columns or [],
        row_count=len(result.data) if result.data else 0,
        execution_time_ms=result.execution_time_ms,
        tables_used=state.get("tables_used", []),
        columns_used=state.get("columns_used", []),
        error_message=output["error_message"],
        data_schema_version=result.data_schema_version,
        data_encoding=result.data_encoding,
        column_types=dict(result.column_types),
    )

    return {
        "execution_result": output,
        "is_valid": output["is_valid"],
        "status": output["status"],
        "error_type": output["error_type"],
        "error_message": output["error_message"],
        "data": result.data,
        "columns": result.columns,
        "query_artifact": artifact,
    }


def err_node(state: ControlState) -> dict[str, Any]:
    """Đóng gói trạng thái lỗi chuẩn hóa ControlPipelineOutput."""
    output: ControlPipelineOutput = {
        "is_valid": False,
        "status": state.get("status", "DB_ERROR"),
        "error_type": state.get("error_type", "UNKNOWN_ERROR"),
        "error_message": state.get("error_message", "Đã xảy ra lỗi kiểm duyệt."),
        "actionable_feedback": state.get("actionable_feedback"),
        "diagnostic_result": state.get("diagnostic_result"),
        "data": None,
        "columns": None,
        "row_count": 0,
        "tables_used": state.get("tables_used", []),
        "columns_used": state.get("columns_used", []),
        "bytes_scanned": state.get("estimated_bytes", 0),
        "execution_time_ms": state.get("execution_time_ms", 0.0),
        "hitl_required": state.get("hitl_required", False),
        "hitl_reason": state.get("hitl_reason"),
    }
    if inv_reason := state.get("invalidation_reason"):
        output["invalidation_reason"] = inv_reason
    if b_reason := state.get("budget_terminal_reason"):
        output["budget_terminal_reason"] = b_reason
    if w_state := state.get("worker_state"):
        output["worker_state"] = w_state
    if state.get("connector_quarantined"):
        output["connector_quarantined"] = True

    status_val = state.get("status")
    error_type = state.get("error_type", "")
    if status_val in (
        "BLOCKED_AST",
        "BLOCKED_RBAC",
        "BLOCKED_COST",
        "BLOCKED_HITL",
        "TIMEOUT",
    ):
        art_status = status_val
    elif "AST" in error_type:
        art_status = "BLOCKED_AST"
    elif "RBAC" in error_type:
        art_status = "BLOCKED_RBAC"
    elif "COST" in error_type:
        art_status = "BLOCKED_COST"
    elif "HITL" in error_type:
        art_status = "BLOCKED_HITL"
    elif "TIMEOUT" in error_type:
        art_status = "TIMEOUT"
    else:
        art_status = "DB_ERROR"

    artifact = QueryArtifact(
        sql=state.get("sql", ""),
        status=art_status,
        data=[],
        columns=[],
        row_count=0,
        execution_time_ms=state.get("execution_time_ms", 0.0),
        error_message=state.get("error_message", "Đã xảy ra lỗi kiểm duyệt."),
    )

    return {
        "execution_result": output,
        "is_valid": False,
        "query_artifact": artifact,
    }


def audit_node(
    state: ControlState,
    audit_logger: AuditLogger | None = None,
) -> dict[str, Any]:
    """Ghi nhận vết kiểm toán mọi truy vấn (thành công hoặc thất bại) - Fail-Safe."""
    result = state.get("execution_result")
    user_context = state.get("user_context")

    status = (
        result.get("status", "DB_ERROR") if result else state.get("status", "DB_ERROR")
    )
    error_msg = result.get("error_message") if result else state.get("error_message")

    event = AuditEvent(
        session_id=state.get("session_id", "anonymous"),
        turn_id=user_context.turn_id if user_context else None,
        task_id=user_context.task_id if user_context else None,
        approval_id=user_context.approval_id if user_context else None,
        user_id=user_context.user_id if user_context else "unknown",
        role=user_context.role.value if user_context else "Analyst",
        question=state.get("question") or state.get("sql", ""),
        sql=state.get("sql", ""),
        status=status,
        bytes_scanned=result.get("bytes_scanned", 0) if result else 0,
        execution_time_ms=result.get("execution_time_ms", 0.0) if result else 0.0,
        error_message=error_msg,
    )

    if audit_logger:
        audit_logger.log_event(event)
    else:
        log_audit_event(event)

    return {}
