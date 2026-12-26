"""Các Node thực thi cho Analytics LangGraph Subgraph (Component 2.5).

Tách biệt các node chức năng:
- planner_node: Lập kế hoạch phân tích AnalysisPlan từ câu hỏi người dùng.
- executor_node: Thực thi tuần tự các AnalysisTask chưa chạy qua Control Pipeline.
- evidence_node: Đánh giá tính đầy đủ của dữ liệu thu thập qua Evidence Analyzer.
- presentation_node: Tổng hợp insight kinh doanh và đóng gói kết quả đầu ra.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from src.agents.analytics.evidence_analyzer import analyze_collected_evidence
from src.agents.analytics.planner import generate_analysis_plan
from src.agents.analytics.query_budget import (
    HARD_MAX_TASKS,
    BudgetExhaustedError,
    arun_with_budget_deadline,
    canonical_budget_task_key,
    create_query_budget,
    extract_user_budget_binding,
    get_active_query_budget,
    is_execution_cancelled,
    occupied_sql_slots,
    pause_for_approval,
    release_sql_attempt,
    remaining_active_seconds,
    sha256_sql,
    summarize_query_budget,
)
from src.agents.analytics.response_synthesizer import (
    ResponseSynthesizer,
    _restrict_verification,
    _valid_artifacts,
    _valid_derived_table,
)
from src.agents.analytics.task_executor import aexecute_analysis_task
from src.config import get_settings
from src.models.artifacts import (
    AnalysisPlan,
    ChartArtifact,
    QueryArtifact,
)
from src.models.state import AnalyticsState
from src.utils.session_context import (
    activate_session_execution,
    checkpoint_session_analytics_progress,
)
from src.utils.turn_trace import emit_trace_event, get_trace_events

logger = logging.getLogger(__name__)


def _trace(
    state: AnalyticsState,
    stage: str,
    status: str,
    message: str,
    *,
    duration_ms: float | None = None,
    task_id: str | None = None,
    task_description: str | None = None,
) -> None:
    context = state.get("user_context")
    if context and context.turn_id:
        budget = state.get("query_budget") or get_active_query_budget(
            session_id=state.get("session_id") or context.session_id,
            turn_id=context.turn_id,
            owner_user_id=context.user_id,
        )
        summary = summarize_query_budget(budget) if budget is not None else None
        emit_trace_event(
            context.session_id,
            context.turn_id,
            stage=stage,
            status=status,
            message=message,
            duration_ms=duration_ms,
            task_id=task_id,
            task_description=task_description,
            sql_dispatched_count=summary["counters"]["sql_dispatched_count"]
            if summary
            else None,
            active_elapsed_ms=summary["timing"]["elapsed_active_ms"]
            if summary
            else None,
            waiting_approval_ms=summary["timing"]["waiting_approval_ms"]
            if summary
            else None,
            terminal_reason=(summary.get("terminal_reason") or summary.get("stopped_reason"))
            if summary
            else None,
        )


async def planner_node(state: AnalyticsState) -> dict[str, Any]:
    """Node lập kế hoạch phân tích ban đầu (Component 2.2)."""
    question = state.get("question", "")
    existing_plan = state.get("plan")
    user_context = state.get("user_context")
    budget = state.get("query_budget") or get_active_query_budget(
        session_id=state.get("session_id"),
        turn_id=user_context.turn_id if user_context else None,
        owner_user_id=user_context.user_id if user_context else None,
    )
    if budget is None and user_context is not None:
        role_val, max_bytes_val = extract_user_budget_binding(
            user_context, get_settings()
        )
        budget = create_query_budget(
            session_id=state.get("session_id") or user_context.session_id,
            turn_id=user_context.turn_id,
            owner_user_id=user_context.user_id,
            execution_scope="standalone",
            role=role_val,
            policy_max_bytes=max_bytes_val,
        )

    if existing_plan is not None:
        existing_plan.max_tasks = min(
            existing_plan.max_tasks,
            budget.max_tasks if budget is not None else HARD_MAX_TASKS,
            HARD_MAX_TASKS,
        )
        return {"query_budget": budget}

    if budget is not None and (
        is_execution_cancelled(budget) or remaining_active_seconds(budget) <= 0.05
    ):
        return {
            "plan": AnalysisPlan(goal=question, hypotheses=[], tasks=[], max_tasks=budget.max_tasks),
            "artifacts": state.get("artifacts", []) or [],
            "query_budget": budget,
            "budget_terminal_reason": budget.terminal_reason or "active_time_exhausted",
        }

    started = time.perf_counter()
    _trace(state, "task_planning", "running", "Đang chia câu hỏi thành các nhiệm vụ con.")
    logger.info("Khởi chạy Planner Node cho câu hỏi: %s", question)
    from src.agents.schema_retriever import retrieve_schema_context

    schema_started = time.perf_counter()
    schema_res = retrieve_schema_context(question)
    _trace(
        state,
        "planning_context",
        "completed",
        "Đã lấy schema cần thiết để lập kế hoạch.",
        duration_ms=(time.perf_counter() - schema_started) * 1000,
    )
    import inspect

    max_t = min(
        get_settings().max_analysis_tasks,
        budget.max_tasks if budget is not None else HARD_MAX_TASKS,
        HARD_MAX_TASKS,
    )
    planner_kwargs: dict[str, Any] = {
        "question": question,
        "schema_context": schema_res.context_markdown,
        "max_tasks": max_t,
    }
    try:
        sig_params = inspect.signature(generate_analysis_plan).parameters
        if "analysis_context" in sig_params:
            planner_kwargs["analysis_context"] = state.get("analysis_context")
        if "requirements" in sig_params:
            planner_kwargs["requirements"] = state.get("requirements")
    except (TypeError, ValueError):
        pass
    try:
        plan = await arun_with_budget_deadline(
            budget,
            stage="planner",
            coro_factory=lambda: generate_analysis_plan(**planner_kwargs),
            is_remote_provider=True,
        )
    except BudgetExhaustedError as exc:
        _trace(
            state,
            "task_planning",
            "failed",
            f"Hết ngân sách thời gian khi lập kế hoạch ({exc.reason}).",
            duration_ms=(time.perf_counter() - started) * 1000,
        )
        return {
            "plan": AnalysisPlan(goal=question, hypotheses=[], tasks=[], max_tasks=max_t),
            "artifacts": state.get("artifacts", []) or [],
            "query_budget": budget,
            "budget_terminal_reason": exc.reason,
        }
    if len(plan.tasks) > max_t:
        plan.tasks = plan.tasks[:max_t]
    plan.max_tasks = max_t
    if getattr(plan, "planner_status", "ok") != "ok":
        _trace(
            state,
            "task_planning",
            "completed",
            f"Dùng kế hoạch dự phòng ({plan.planner_status}) với {len(plan.tasks)} nhiệm vụ: {plan.planner_error or ''}",
            duration_ms=(time.perf_counter() - started) * 1000,
        )
    else:
        _trace(
            state,
            "task_planning",
            "completed",
            f"Đã tạo {len(plan.tasks)} nhiệm vụ con.",
            duration_ms=(time.perf_counter() - started) * 1000,
        )
    return {
        "plan": plan,
        "artifacts": state.get("artifacts", []) or [],
        "query_budget": budget,
    }


async def executor_node(state: AnalyticsState) -> dict[str, Any]:
    """Node thực thi tuần tự các AnalysisTask đang ở trạng thái PLANNED (Component 2.3)."""
    plan: AnalysisPlan | None = state.get("plan")
    user_context = state.get("user_context")
    current_artifacts: list[QueryArtifact] = list(state.get("artifacts", []) or [])
    budget = state.get("query_budget") or (
        get_active_query_budget(
            session_id=state.get("session_id") or user_context.session_id,
            turn_id=user_context.turn_id,
            owner_user_id=user_context.user_id,
        )
        if user_context is not None
        else None
    )

    if plan is None or user_context is None:
        logger.error("Thiếu plan hoặc user_context trong AnalyticsState")
        return {"artifacts": current_artifacts, "query_budget": budget}

    if budget is None:
        role_val, max_bytes_val = extract_user_budget_binding(
            user_context, get_settings()
        )
        budget = create_query_budget(
            session_id=state.get("session_id") or user_context.session_id,
            turn_id=user_context.turn_id,
            owner_user_id=user_context.user_id,
            execution_scope="standalone",
            role=role_val,
            policy_max_bytes=max_bytes_val,
        )

    # Tìm các tasks cần thực thi
    pending_tasks = [t for t in plan.tasks if t.status == "PLANNED"]
    logger.info(
        "Executor Node: Tìm thấy %d nhiệm vụ đang chờ thực thi.", len(pending_tasks)
    )

    session_key = state.get("session_id") or user_context.session_id
    if not budget.is_terminal:
        activate_session_execution(session_key, budget.execution_id)
    analysis_mode = state.get("analysis_mode", "DIRECT")
    for task in pending_tasks:
        stop_reason: str | None = None
        if not task.plan_id:
            task.plan_id = plan.plan_id
        task_key = canonical_budget_task_key(task.task_id, task.plan_id)
        if is_execution_cancelled(budget) or remaining_active_seconds(budget) <= 0.02:
            stop_reason = budget.terminal_reason or "active_time_exhausted"
        elif (
            task_key not in budget.task_ids
            and len(budget.task_ids) >= min(budget.max_tasks, HARD_MAX_TASKS)
        ):
            stop_reason = "task_budget_exhausted"
            budget.stopped_reason = budget.stopped_reason or "task_budget_exhausted"
        elif occupied_sql_slots(budget) >= budget.max_sql_dispatches:
            stop_reason = "sql_budget_exhausted"
            budget.stopped_reason = budget.stopped_reason or "sql_budget_exhausted"

        if stop_reason is not None:
            for remaining in pending_tasks:
                if remaining.status == "PLANNED":
                    remaining.status = "SKIPPED"
                    remaining.skip_reason = f"Dừng do giới hạn ngân sách ({stop_reason})."
            break

        logger.info(
            "Bắt đầu thực thi nhiệm vụ: %s (%s) [Mode: %s]",
            task.task_id,
            task.description,
            analysis_mode,
        )
        artifact = await aexecute_analysis_task(
            task=task,
            user_context=user_context,
            prior_artifacts=current_artifacts,
            max_retries=min(get_settings().max_retries, budget.max_retries_per_task),
            mode=analysis_mode,
            expected_source_identity=state.get("expected_source_identity"),
            expected_snapshot=state.get("expected_snapshot"),
            analysis_context=state.get("analysis_context"),
            requirements=state.get("requirements"),
            query_budget=budget,
        )
        _trace(
            state,
            "analysis_task",
            "waiting" if artifact.status == "BLOCKED_HITL" else (
                "completed" if artifact.status == "SUCCESS" else "failed"
            ),
            "Task đang chờ xác nhận." if artifact.status == "BLOCKED_HITL" else (
                "Task đã hoàn tất." if artifact.status == "SUCCESS" else "Task không thể hoàn tất."
            ),
            task_id=task.task_id,
            task_description=task.description,
        )
        current_artifacts.append(artifact)
        task.query_artifact = artifact
        if artifact.invalidation_reason:
            task.status = "FAILED"
            for remaining in pending_tasks:
                if remaining.status == "PLANNED":
                    remaining.status = "SKIPPED"
                    remaining.skip_reason = artifact.error_message
            checkpoint_session_analytics_progress(
                session_key,
                execution_id=budget.execution_id,
                turn_id=user_context.turn_id,
                plan=plan,
                artifacts=[a for a in current_artifacts if not getattr(a, "invalidation_reason", None)],
                analysis_context=state.get("analysis_context"),
                requirements=state.get("requirements"),
                query_budget=budget,
                budget_terminal_reason=budget.terminal_reason or budget.stopped_reason,
                status="PARTIAL",
            )
            return {
                "plan": plan,
                "artifacts": current_artifacts,
                "invalidation_reason": artifact.invalidation_reason,
            }
        if artifact.status == "SUCCESS":
            task.status = "COMPLETED"
            checkpoint_session_analytics_progress(
                session_key,
                execution_id=budget.execution_id,
                turn_id=user_context.turn_id,
                plan=plan,
                artifacts=current_artifacts,
                analysis_context=state.get("analysis_context"),
                requirements=state.get("requirements"),
                query_budget=budget,
                budget_terminal_reason=budget.terminal_reason or budget.stopped_reason,
                status="PARTIAL",
            )
        if artifact.status == "BLOCKED_HITL" and user_context.turn_id:
            from src.agents.analytics.intent import validate_approval_resume_source
            from src.agents.control_pipeline.pending_store import get_pending_store
            from src.utils.db_connector import get_current_source_identity

            store = get_pending_store()
            pending = store.get(approval_id=artifact.approval_id)
            if pending is None:
                raise RuntimeError("Missing pending approval for analytics task")

            expected_snapshot = (
                state.get("expected_snapshot")
                if isinstance(state.get("expected_snapshot"), dict)
                else None
            )
            expected_identity = state.get("expected_source_identity")
            try:
                current_identity = get_current_source_identity()
            except Exception:  # noqa: BLE001
                current_identity = None

            inv_reason: str | None = None
            inv_detail: str | None = None
            if current_identity is None:
                inv_reason = "source_identity_unavailable"
                inv_detail = (
                    "Current source identity is unavailable before PendingApproval snapshot save."
                )
            elif pending.source_identity is None:
                inv_reason = "approval_source_provenance_missing"
                inv_detail = "Pending approval lacks source provenance metadata."
            else:
                node_check = validate_approval_resume_source(
                    pending.source_identity,
                    snapshot=expected_snapshot,
                    current_identity=current_identity,
                )
                if node_check.is_compatible and expected_identity is not None:
                    node_check = validate_approval_resume_source(
                        expected_identity,
                        snapshot={"source_identity": pending.source_identity},
                        current_identity=current_identity,
                    )
                if not node_check.is_compatible:
                    inv_reason = node_check.reason or "source_invalidated"
                    inv_detail = (
                        node_check.detail
                        or "Nguồn dữ liệu hoặc phiên bản chỉ số đã thay đổi trước khi lưu snapshot."
                    )

            if inv_reason is not None:
                if artifact.attempt_id:
                    release_sql_attempt(
                        budget,
                        artifact.attempt_id,
                        reason=inv_reason,
                        rejected_before_dispatch=True,
                    )
                store.remove(
                    session_id=pending.session_id, approval_id=pending.approval_id
                )
                failed_artifact = QueryArtifact(
                    task_id=task.task_id,
                    sql=artifact.sql,
                    dialect=artifact.dialect,
                    explanation=artifact.explanation,
                    tables_used=artifact.tables_used,
                    columns_used=artifact.columns_used,
                    status="DB_ERROR",
                    data=[],
                    columns=[],
                    row_count=0,
                    execution_time_ms=artifact.execution_time_ms,
                    error_message=inv_detail,
                    invalidation_reason=inv_reason,
                )
                current_artifacts[-1] = failed_artifact
                task.query_artifact = failed_artifact
                task.status = "FAILED"
                for remaining in pending_tasks:
                    if remaining.status == "PLANNED":
                        remaining.status = "SKIPPED"
                        remaining.skip_reason = inv_detail
                return {
                    "plan": plan,
                    "artifacts": current_artifacts,
                    "invalidation_reason": inv_reason,
                }

            task.status = "BLOCKED_HITL"
            ctx_snap = state.get("analysis_context")
            pause_for_approval(
                budget,
                approval_id=pending.approval_id,
                approved_sql=pending.sql,
                source_identity=pending.source_identity,
                context_hash=ctx_snap.get("context_hash") if isinstance(ctx_snap, dict) else None,
            )
            turn_res = state.get("turn_resolution") or {}
            pending.snapshot = {
                "snapshot_version": 1,
                "question": state.get("question", ""),
                "original_question": state.get("original_question") or state.get("question", ""),
                "analysis_context": ctx_snap,
                "requirements": state.get("requirements") or [],
                "context_hash": (
                    ctx_snap.get("context_hash") if isinstance(ctx_snap, dict) else None
                ),
                "business_reference_date": state.get("business_reference_date")
                or turn_res.get("business_reference_date"),
                "analytics_timezone": state.get("analytics_timezone")
                or turn_res.get("analytics_timezone")
                or "UTC",
                "requested_reference_turn_id": turn_res.get("requested_reference_turn_id"),
                "resolved_reference_turn_id": turn_res.get("resolved_reference_turn_id"),
                "turn_resolution": turn_res or None,
                "analysis_mode": analysis_mode,
                "source_identity": pending.source_identity,
                "reserved_attempt_id": artifact.attempt_id,
                "approved_sql_hash": sha256_sql(pending.sql),
                "query_budget": budget.model_dump(mode="json"),
                "plan": plan.model_dump(mode="json"),
                "artifacts": [
                    item.model_dump(mode="json") for item in current_artifacts
                ],
                "trace_events": [
                    item.model_dump(mode="json")
                    for item in get_trace_events(
                        user_context.session_id, user_context.turn_id
                    )
                ],
            }
            store.save(pending)
            break
        task.status = "COMPLETED" if artifact.status == "SUCCESS" else "FAILED"

    checkpoint_session_analytics_progress(
        session_key,
        execution_id=budget.execution_id,
        turn_id=user_context.turn_id,
        plan=plan,
        artifacts=current_artifacts,
        analysis_context=state.get("analysis_context"),
        requirements=state.get("requirements"),
        query_budget=budget,
        budget_terminal_reason=budget.terminal_reason or budget.stopped_reason,
        status="PARTIAL"
        if any(a.status == "SUCCESS" for a in current_artifacts)
        else "FAILED",
    )
    return {
        "plan": plan,
        "artifacts": current_artifacts,
        "query_budget": budget,
        "budget_terminal_reason": budget.terminal_reason or budget.stopped_reason,
    }


async def evidence_node(state: AnalyticsState) -> dict[str, Any]:
    """Node đánh giá mức độ đầy đủ của dữ liệu thu thập (Component 2.4)."""
    from src.models.artifacts import EvidenceEvaluation

    question = state.get("question", "")
    plan = state.get("plan")
    artifacts = state.get("artifacts", []) or []
    user_context = state.get("user_context")
    budget = state.get("query_budget") or get_active_query_budget(
        session_id=state.get("session_id"),
        turn_id=user_context.turn_id if user_context else None,
        owner_user_id=user_context.user_id if user_context else None,
    )

    if plan is None:
        logger.warning("Không tìm thấy AnalysisPlan trong state")
        return {}

    if budget is not None:
        slots_left = budget.max_sql_dispatches - occupied_sql_slots(budget)
        if (
            is_execution_cancelled(budget)
            or budget.stopped_reason is not None
            or remaining_active_seconds(budget) <= 0.5
            or slots_left <= 0
        ):
            reason = (
                budget.terminal_reason
                or budget.stopped_reason
                or (
                    "sql_budget_exhausted"
                    if slots_left <= 0
                    else "active_time_exhausted"
                )
            )
            budget.stopped_reason = budget.stopped_reason or reason  # type: ignore[assignment]
            has_success = any(a.status == "SUCCESS" for a in artifacts)
            eval_stop = EvidenceEvaluation(
                has_enough_evidence=False,
                stop_reason="BUDGET_EXHAUSTED" if has_success else "NO_SUCCESSFUL_QUERIES",
                findings_summary=f"Dừng thu thập thêm dữ liệu do giới hạn ngân sách ({reason}).",
                missing_information=[
                    f"Ngân sách thực thi đã đạt giới hạn ({reason}); chưa chạy thêm nhiệm vụ bổ sung."
                ],
                next_task=None,
            )
            return {
                "current_evaluation": eval_stop,
                "plan": plan,
                "query_budget": budget,
                "budget_terminal_reason": reason,
            }

    started = time.perf_counter()
    _trace(state, "evidence_evaluation", "running", "Đang kiểm tra các task đã thu thập đủ bằng chứng chưa.")
    logger.info(
        "Evidence Node: Đang đánh giá %d artifacts thu thập được cho kế hoạch '%s'",
        len(artifacts),
        plan.goal,
    )

    try:
        evaluation = await arun_with_budget_deadline(
            budget,
            stage="evidence_evaluation",
            coro_factory=lambda: analyze_collected_evidence(
                question=question,
                plan=plan,
                artifacts=artifacts,
            ),
            is_remote_provider=True,
        )
    except BudgetExhaustedError as exc:
        _trace(
            state,
            "evidence_evaluation",
            "failed",
            f"Hết ngân sách thời gian khi đánh giá bằng chứng ({exc.reason}).",
            duration_ms=(time.perf_counter() - started) * 1000,
        )
        eval_stop = EvidenceEvaluation(
            has_enough_evidence=False,
            stop_reason="BUDGET_EXHAUSTED",
            findings_summary="Hết thời gian ngân sách hoạt động ở bước đánh giá bằng chứng.",
            missing_information=[exc.detail],
            next_task=None,
        )
        return {
            "current_evaluation": eval_stop,
            "plan": plan,
            "query_budget": budget,
            "budget_terminal_reason": exc.reason,
        }

    _trace(
        state,
        "evidence_evaluation",
        "completed",
        "Đã đánh giá xong các bằng chứng.",
        duration_ms=(time.perf_counter() - started) * 1000,
    )

    # Nếu đánh giá cần thêm nhiệm vụ và còn ngân sách, cập nhật vào plan
    if not evaluation.has_enough_evidence and evaluation.next_task is not None:
        max_t = min(
            plan.max_tasks,
            budget.max_tasks if budget is not None else HARD_MAX_TASKS,
            HARD_MAX_TASKS,
        )
        has_sql_slot = (
            True
            if budget is None
            else occupied_sql_slots(budget) < budget.max_sql_dispatches
        )
        if len(plan.tasks) < max_t and has_sql_slot and (
            budget is None or len(budget.task_ids) < max_t
        ):
            used_ids = {t.task_id for t in plan.tasks}
            next_task = evaluation.next_task.model_copy(deep=True)
            cand_id = str(next_task.task_id or "").strip()
            if not (cand_id.startswith("task_") and len(cand_id) > 5) or cand_id in used_ids:
                idx = len(plan.tasks) + 1
                while f"task_{idx}" in used_ids:
                    idx += 1
                cand_id = f"task_{idx}"
            next_task.task_id = cand_id
            next_task.plan_id = plan.plan_id
            next_task.status = "PLANNED"
            next_task.depends_on = [d for d in (next_task.depends_on or []) if d in used_ids]
            next_task.query_artifact = None
            next_task.retry_count = 0
            evaluation.next_task = next_task
            logger.info(
                "Đề xuất thêm nhiệm vụ mới: %s - %s",
                next_task.task_id,
                next_task.description,
            )
            plan.tasks.append(next_task)
        else:
            logger.info(
                "Đã chạm trần ngân sách max_tasks/max_sql. Buộc dừng thu thập."
            )
            if budget is not None and not has_sql_slot:
                budget.stopped_reason = budget.stopped_reason or "sql_budget_exhausted"
            elif budget is not None:
                budget.stopped_reason = budget.stopped_reason or "task_budget_exhausted"
            evaluation.stop_reason = "BUDGET_EXHAUSTED"
            evaluation.next_task = None

    return {
        "current_evaluation": evaluation,
        "plan": plan,
        "query_budget": budget,
        "budget_terminal_reason": (
            (budget.terminal_reason or budget.stopped_reason) if budget is not None else None
        ),
    }


async def verification_node(state: AnalyticsState) -> dict[str, Any]:
    """Post-execution deterministic verification node shared by DIRECT and MULTI_STEP flows."""
    from src.agents.analytics.verification import verify_post_execution

    started = time.perf_counter()
    artifacts = list(state.get("artifacts", []) or [])
    plan = state.get("plan")
    user_context = state.get("user_context")
    budget = state.get("query_budget") or (
        get_active_query_budget(
            session_id=state.get("session_id") or user_context.session_id,
            turn_id=user_context.turn_id,
            owner_user_id=user_context.user_id,
        )
        if user_context is not None
        else None
    )
    analysis_ctx = state.get("analysis_context")
    requirements = state.get("requirements")
    require_attempt_lineage = bool(
        analysis_ctx is not None
        and budget is not None
        and getattr(budget, "attempts", None)
    )
    _trace(state, "post_execution_verification", "running", "Đang đối soát công thức, độ chính xác số học và lineage kết quả.")
    verification, derived_tables, updated_artifacts = await verify_post_execution(
        artifacts,
        analysis_context=analysis_ctx,
        requirements=requirements,
        plan=plan,
        query_budget=budget,
        user_context=user_context,
        source_identity=state.get("expected_source_identity"),
        require_attempt_lineage=require_attempt_lineage,
        allow_verification_query=(not state.get("invalidation_reason")),
    )
    _trace(
        state,
        "post_execution_verification",
        "completed",
        f"Đã đối soát {len(verification.facts)} fact định lượng (findings={len(verification.findings)}).",
        duration_ms=(time.perf_counter() - started) * 1000,
    )
    return {
        "artifacts": updated_artifacts,
        "verification": verification.model_dump(mode="json"),
        "derived_tables": [t.model_dump(mode="json") for t in derived_tables],
        "query_budget": budget,
    }


async def completion_node(state: AnalyticsState) -> dict[str, Any]:
    """Shared completion gate + bounded replan when quantitative requirements remain unmet."""
    from src.agents.analytics.planner import build_bounded_replan
    from src.agents.analytics.verification import (
        evaluate_completion,
        verify_post_execution,
    )
    from src.models.analysis import AnalysisRequirement

    artifacts = list(state.get("artifacts", []) or [])
    plan: AnalysisPlan | None = state.get("plan")
    user_context = state.get("user_context")
    budget = state.get("query_budget") or (
        get_active_query_budget(
            session_id=state.get("session_id") or user_context.session_id,
            turn_id=user_context.turn_id,
            owner_user_id=user_context.user_id,
        )
        if user_context is not None
        else None
    )
    budget_reason = state.get("budget_terminal_reason") or (
        (budget.terminal_reason or budget.stopped_reason) if budget is not None else None
    )
    raw_ver = state.get("verification")
    if raw_ver is None and artifacts and state.get("analysis_context") is not None:
        raw_ver, _dt, _ex = await verify_post_execution(
            artifacts,
            analysis_context=state.get("analysis_context"),
            requirements=state.get("requirements"),
            plan=plan,
            query_budget=budget,
            user_context=user_context,
            allow_verification_query=False,
        )
    terminal_err = None
    if artifacts and not any(a.status == "SUCCESS" for a in artifacts):
        terminal_err = "FAILED"
    comp_status, resp_type, ver = evaluate_completion(
        analysis_context=state.get("analysis_context"),
        requirements=state.get("requirements"),
        verification=raw_ver,
        plan=plan,
        artifacts=artifacts,
        evaluation=state.get("current_evaluation"),
        terminal_error_status=terminal_err,
        budget_stopped_reason=budget_reason,
        finalize_next_checks=False,
    )

    # Check bounded replan ONLY for genuinely missing quantitative SQL requirements within G3 caps
    quantitative_kinds = {
        "metric_value",
        "time_series",
        "metric",
        "baseline",
        "comparison",
        "contribution",
        "breakdown",
        "ranking",
        "numerator_denominator",
    }
    missing_quant_ids = [
        rv.requirement_id
        for rv in ver.requirement_verdicts
        if rv.verdict == "missing" and rv.kind.lower() in quantitative_kinds
    ]
    can_replan = (
        comp_status == "PARTIAL"
        and bool(missing_quant_ids)
        and plan is not None
        and plan.replan_count < 1
        and not state.get("invalidation_reason")
        and budget is not None
        and not getattr(budget, "is_terminal", False)
        and not is_execution_cancelled(budget)
        and budget.stopped_reason is None
        and len(plan.tasks) < min(budget.max_tasks, HARD_MAX_TASKS)
        and occupied_sql_slots(budget) < budget.max_sql_dispatches
        and remaining_active_seconds(budget) > 3.0
    )
    if can_replan and plan is not None:
        raw_ctx = state.get("analysis_context")
        raw_reqs = state.get("requirements") or (
            raw_ctx.get("requirements", []) if isinstance(raw_ctx, dict) else []
        )
        missing_objs: list[AnalysisRequirement] = []
        for rv in ver.requirement_verdicts:
            if rv.requirement_id not in missing_quant_ids:
                continue
            matched = next(
                (
                    r
                    for r in (raw_reqs or [])
                    if isinstance(r, dict) and r.get("requirement_id") == rv.requirement_id
                ),
                None,
            )
            if matched:
                missing_objs.append(AnalysisRequirement.model_validate(matched))
            else:
                missing_objs.append(
                    AnalysisRequirement(
                        requirement_id=rv.requirement_id,
                        objective_kind=rv.kind,
                        description=rv.summary,
                    )
                )
        replanned = build_bounded_replan(
            existing_plan=plan,
            missing_requirements=missing_objs,
            analysis_context=raw_ctx,
            max_total_tasks=min(budget.max_tasks, HARD_MAX_TASKS),
        )
        if replanned is not None:
            _trace(
                state,
                "completion_replan",
                "running",
                f"Phát hiện yêu cầu định lượng còn thiếu ({', '.join(missing_quant_ids)}); bổ sung 1 nhiệm vụ trong ngân sách.",
            )
            return {
                "plan": replanned,
                "verification": ver.model_dump(mode="json"),
                "response_type": resp_type,
            }

    return {
        "status": comp_status,
        "response_type": resp_type,
        "verification": ver.model_dump(mode="json"),
        "budget_terminal_reason": budget_reason,
    }


async def presentation_node(state: AnalyticsState) -> dict[str, Any]:
    """Node tổng hợp phản hồi phân tích kinh doanh cuối cùng (Response Synthesizer + Narrative Validation)."""
    import inspect

    from src.agents.analytics.intent import format_canonical_scope_prompt_block
    from src.agents.analytics.verification import verify_post_execution
    from src.agents.analytics.verification_core.finalization import (
        reconcile_response_package,
    )
    from src.models.analysis import AnalysisVerification
    from src.models.artifacts import CalloutArtifact, TableArtifact

    artifacts = state.get("artifacts", []) or []
    original_question = state.get("original_question") or state.get("question", "")
    question = original_question or state.get("question", "")
    session_id = state.get("session_id", "default")
    plan = state.get("plan")
    user_context = state.get("user_context")
    budget = state.get("query_budget") or get_active_query_budget(
        session_id=session_id,
        turn_id=user_context.turn_id if user_context else None,
        owner_user_id=user_context.user_id if user_context else None,
    )
    raw_ver = state.get("verification")
    ver_obj = (
        AnalysisVerification.model_validate(raw_ver)
        if isinstance(raw_ver, dict)
        else (raw_ver if isinstance(raw_ver, AnalysisVerification) else None)
    )
    derived_tables = [
        t if isinstance(t, TableArtifact) else TableArtifact.model_validate(t)
        for t in (state.get("derived_tables") or [])
    ]
    if ver_obj is None and (state.get("analysis_context") is not None or artifacts):
        ver_obj, extra_dt, _ = await verify_post_execution(
            artifacts,
            analysis_context=state.get("analysis_context"),
            requirements=state.get("requirements"),
            plan=plan,
            query_budget=budget,
            user_context=user_context,
            allow_verification_query=False,
        )
        for edt in extra_dt:
            if not any(t.columns == edt.columns and t.rows == edt.rows for t in derived_tables):
                derived_tables.append(edt)
    if ver_obj is not None:
        ver_obj = AnalysisVerification.model_validate(_restrict_verification(ver_obj, artifacts))
    valid_artifacts = _valid_artifacts(artifacts, ver_obj)

    scope_block = format_canonical_scope_prompt_block(
        state.get("analysis_context"),
        state.get("requirements"),
    )
    analysis_goal = plan.goal if plan else question
    if scope_block:
        analysis_goal = f"{analysis_goal}\n\n{scope_block}"

    started = time.perf_counter()
    _trace(state, "answer_synthesis", "running", "Đang tổng hợp câu trả lời và phần hiển thị.")
    logger.info("Khởi chạy Presentation Node (ResponseSynthesizer) cho: %s", question)
    synthesizer = ResponseSynthesizer()
    budget_reason = state.get("budget_terminal_reason") or (
        (budget.terminal_reason or budget.stopped_reason) if budget is not None else None
    )
    skip_llm_synth = budget is not None and (
        is_execution_cancelled(budget) or remaining_active_seconds(budget) <= 0.5
    )
    if skip_llm_synth:
        response_package = synthesizer._create_fallback_package(
            question,
            artifacts,
            session_id,
            error_reason=f"Dừng tổng hợp bằng mô hình do giới hạn ngân sách ({budget_reason or 'active_time_exhausted'}).",
            verification=ver_obj,
        )
        if not valid_artifacts:
            response_package.status = "FAILED"
        else:
            response_package.status = "PARTIAL"
    else:
        synth_kwargs: dict[str, Any] = {
            "question": question,
            "artifacts": artifacts,
            "analysis_goal": analysis_goal,
            "session_id": session_id,
            "evaluation": state.get("current_evaluation"),
        }
        try:
            sig_params = inspect.signature(synthesizer.synthesize).parameters
            if "verification" in sig_params:
                synth_kwargs["verification"] = ver_obj
            if "derived_tables" in sig_params:
                synth_kwargs["derived_tables"] = derived_tables
            if "analysis_context" in sig_params:
                synth_kwargs["analysis_context"] = state.get("analysis_context")
        except (TypeError, ValueError):
            pass

        try:
            response_package = await arun_with_budget_deadline(
                budget,
                stage="answer_synthesis",
                coro_factory=lambda: synthesizer.synthesize(**synth_kwargs),
                is_remote_provider=True,
            )
        except BudgetExhaustedError as exc:
            budget_reason = budget_reason or exc.reason
            response_package = synthesizer._create_fallback_package(
                question,
                artifacts,
                session_id,
                error_reason=exc.detail,
                verification=ver_obj,
            )
            response_package.status = (
                "PARTIAL" if valid_artifacts else "FAILED"
            )

    # Ensure derived verified rollup tables are attached even if synthesizer was mocked
    for dt in derived_tables:
        if not _valid_derived_table(dt, valid_artifacts, ver_obj):
            continue
        if not any(
            isinstance(item, TableArtifact) and item.columns == dt.columns and item.rows == dt.rows
            for item in response_package.artifacts
        ):
            response_package.artifacts.append(dt)

    if ver_obj is not None:
        term_err = (
            "FAILED"
            if response_package.status == "FAILED" and not valid_artifacts
            else None
        )
        finalization = reconcile_response_package(
            package=response_package,
            verification=ver_obj,
            analysis_context=state.get("analysis_context"),
            requirements=state.get("requirements"),
            plan=plan,
            artifacts=artifacts,
            evaluation=state.get("current_evaluation"),
            selected_fact_refs=getattr(synthesizer, "_last_fact_refs", None),
            llm_next_checks=getattr(synthesizer, "_last_next_checks", None),
            terminal_error_status=term_err,
            budget_stopped_reason=budget_reason,
            finalize_next_checks=True,
            validate_narrative=True,
        )
        response_package = finalization.package
        ver_obj = finalization.verification
        comp_status = finalization.completion_status
        resp_type = finalization.response_type
        if comp_status in {"COMPLETED", "PARTIAL", "FAILED"}:
            response_package.status = comp_status  # type: ignore[assignment]
        response_package.response_type = resp_type
        response_package.verification = ver_obj.model_dump(mode="json")

    has_skipped_or_failed = bool(
        plan
        and any(t.status in {"SKIPPED", "FAILED", "PLANNED"} for t in plan.tasks)
    )
    if budget_reason or has_skipped_or_failed or response_package.status == "PARTIAL":
        has_valid = any(a.status == "SUCCESS" for a in artifacts)
        if not has_valid:
            response_package.status = "FAILED"
        elif response_package.status == "COMPLETED":
            response_package.status = "PARTIAL"
        if response_package.status == "PARTIAL":
            reason_code = budget_reason or (
                "incomplete_tasks" if has_skipped_or_failed else "partial_requirements"
            )
            unmet_msgs = (
                [rv.reason for rv in ver_obj.requirement_verdicts if rv.verdict != "satisfied"]
                if ver_obj is not None
                else []
            )
            notice = (
                f"Kết quả một phần (lý do: {reason_code}). "
                + (
                    "Chi tiết chưa xác minh đủ: " + "; ".join(unmet_msgs[:2])
                    if unmet_msgs
                    else "Các số liệu hợp lệ đã thu thập được giữ nguyên; các phần chưa thực hiện chưa có đối soát."
                )
            )
            existing_warning = next(
                (
                    art
                    for art in response_package.artifacts
                    if isinstance(art, CalloutArtifact) and art.variant == "warning"
                ),
                None,
            )
            if existing_warning is not None:
                if reason_code not in existing_warning.message and "Kết quả một phần" not in existing_warning.message:
                    existing_warning.message = f"{notice} {existing_warning.message}".strip()
            else:
                response_package.artifacts.insert(
                    0, CalloutArtifact(variant="warning", message=notice)
                )
            if "Kết quả một phần" not in response_package.direct_answer:
                response_package.direct_answer = (
                    f"{notice}\n\n{response_package.direct_answer}".strip()
                )

    if response_package.status == "COMPLETED":
        stale_partial_notices = [
            artifact
            for artifact in response_package.artifacts
            if isinstance(artifact, CalloutArtifact)
            and artifact.variant == "warning"
            and artifact.message.startswith("Kết quả một phần")
        ]
        for notice in stale_partial_notices:
            if response_package.direct_answer.startswith(notice.message):
                response_package.direct_answer = response_package.direct_answer[
                    len(notice.message) :
                ].lstrip()
        if stale_partial_notices:
            response_package.artifacts = [
                artifact
                for artifact in response_package.artifacts
                if artifact not in stale_partial_notices
            ]

    final_resp_type = (
        response_package.response_type
        or state.get("response_type")
        or (
            "answer"
            if response_package.status == "COMPLETED"
            else ("partial" if response_package.status == "PARTIAL" else "error")
        )
    )
    response_package.response_type = final_resp_type

    _trace(
        state,
        "answer_synthesis",
        "completed" if response_package.status != "FAILED" else "failed",
        "Đã tổng hợp câu trả lời." if response_package.status != "FAILED" else "Không thể tổng hợp câu trả lời.",
        duration_ms=(time.perf_counter() - started) * 1000,
    )

    primary_viz = None
    for art in response_package.artifacts:
        if isinstance(art, ChartArtifact):
            primary_viz = {
                "chart_type": art.chart_type,
                "title": art.title,
                "x_key": art.x_key,
                "y_keys": art.y_keys,
                "series_labels": art.series_labels,
                "data": art.data,
            }
            break

    return {
        "status": response_package.status,
        "response_type": final_resp_type,
        "verification": ver_obj.model_dump(mode="json") if ver_obj is not None else state.get("verification"),
        "insight": response_package.direct_answer,
        "visualization": primary_viz or state.get("visualization"),
        "response_package": response_package,
        "query_budget": budget,
        "budget_terminal_reason": budget_reason,
        "error_message": response_package.direct_answer
        if response_package.status == "FAILED"
        else None,
    }
