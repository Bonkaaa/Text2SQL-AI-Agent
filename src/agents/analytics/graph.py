"""Analytics LangGraph Subgraph Builder (Component 2.5).

Xây dựng và biên dịch đồ thị LangGraph điều phối quy trình phân tích dữ liệu đa nhiệm:
START -> planner -> executor -> evidence -> [should_continue?] -> presentation -> END
                                   ^                |
                                   └──── [MORE] ────┘
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import contextvars
import logging
import time
from typing import Any, Literal

from deepagents import CompiledSubAgent
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from src.agents.analytics.intent import format_canonical_scope_prompt_block
from src.agents.analytics.nodes import (
    completion_node,
    evidence_node,
    executor_node,
    planner_node,
    presentation_node,
    verification_node,
)
from src.models.rbac import UserContext, UserRole
from src.models.state import AnalyticsState
from src.utils.session_context import (
    activate_session_execution,
    checkpoint_session_analytics_progress,
    current_analysis_mode,
    current_chat_user,
    current_original_question,
    current_resolution,
    current_resolved_question,
    get_bound_turn_scope,
    get_current_session_id,
)

logger = logging.getLogger(__name__)
_active_chat_analytics: set[tuple[str, str]] = set()


def should_continue(state: AnalyticsState) -> Literal["executor", "presentation"]:
    """Quyết định điều hướng sau khi hoàn tất bước đánh giá bằng chứng (Evidence Evaluation).

    Returns:
        - "executor": Nếu phát hiện cần thêm dữ liệu và còn task PLANNED trong ngân sách.
        - "presentation": Nếu đã đủ bằng chứng, đã hết ngân sách hoặc truy vấn thất bại.
    """
    if state.get("invalidation_reason"):
        logger.info("Hủy tiếp tục vòng lặp analytics do %s.", state["invalidation_reason"])
        return "presentation"

    budget = state.get("query_budget")
    if budget is not None:
        from src.agents.analytics.query_budget import (
            is_execution_cancelled,
            occupied_sql_slots,
            remaining_active_seconds,
        )

        if (
            is_execution_cancelled(budget)
            or budget.stopped_reason is not None
            or remaining_active_seconds(budget) <= 0.5
            or occupied_sql_slots(budget) >= budget.max_sql_dispatches
        ):
            return "presentation"

    evaluation = state.get("current_evaluation")
    plan = state.get("plan")

    if evaluation is None or plan is None:
        logger.info("Chưa có evaluation hoặc plan -> Chuyển sang presentation.")
        return "presentation"

    # Nếu đánh giá xác định đã đủ bằng chứng
    if evaluation.has_enough_evidence:
        logger.info(
            "Evidence Analyzer xác nhận đã đủ dữ liệu -> Chuyển sang presentation."
        )
        return "presentation"

    # Nếu đánh giá xác định cần thêm bằng chứng
    pending_tasks = [t for t in plan.tasks if t.status == "PLANNED"]
    if (
        pending_tasks
        and len(plan.tasks) <= plan.max_tasks
        and evaluation.stop_reason in (None, "CONTINUE")
    ):
        logger.info(
            "Phát hiện %d nhiệm vụ bổ sung cần thực thi -> Quay lại executor node.",
            len(pending_tasks),
        )
        return "executor"

    logger.info("Không còn nhiệm vụ nào có thể thực thi -> Chuyển sang presentation.")
    return "presentation"


def classify_analysis_mode(
    question: str,
    analysis_context: dict[str, Any] | Any | None = None,
    requirements: list[Any] | None = None,
) -> Literal["DIRECT", "MULTI_STEP"]:
    """Route primarily by normalized requirements & scope complexity; keywords act only as fallback signal."""
    if analysis_context is not None:
        from src.models.analysis import AnalysisContext

        ctx = (
            analysis_context
            if isinstance(analysis_context, AnalysisContext)
            else AnalysisContext.model_validate(analysis_context)
        )
        # Open comparative investigation (baseline present, no user-chosen breakdown dimension) -> MULTI_STEP
        if ctx.baseline is not None and not ctx.dimensions:
            return "MULTI_STEP"
        # Multi-metric queries across incompatible grains -> MULTI_STEP
        if len(ctx.metrics) > 1:
            from src.utils.schema_context import get_semantic_metrics

            semantic = get_semantic_metrics()
            anchors = {
                tuple(semantic[m.metric_id].required_tables)
                for m in ctx.metrics
                if m.metric_id in semantic
            }
            if len(anchors) > 1:
                return "MULTI_STEP"
        req_list = requirements if requirements is not None else ctx.requirements
        req_kinds = {
            (r.get("objective_kind") if isinstance(r, dict) else getattr(r, "objective_kind", ""))
            for r in (req_list or [])
        }
        if "diagnostic" in req_kinds or "root_cause" in req_kinds:
            return "MULTI_STEP"
        if ctx.baseline is not None and ctx.dimensions:
            # Known-dimension period comparison (e.g. Q1 vs Q2 by segment) runs cleanly in 1 SQL task + rollup proof
            return "DIRECT"
        return "DIRECT"

    if not question:
        return "DIRECT"

    q_lower = question.lower()

    # Fallback keyword signal when caller invoked classify_analysis_mode without AnalysisContext
    investigative_patterns = [
        "tại sao",
        "tai sao",
        "vì sao",
        "vi sao",
        "nguyên nhân",
        "nguyen nhan",
        "lý do",
        "ly do",
        "giải thích",
        "giai thich",
        "drill-down",
        "drilldown",
        "yếu tố nào",
        "yeu to nao",
        "ảnh hưởng như thế nào",
        "sụt giảm do đâu",
        "why",
        "what caused",
        "explain",
        "investigate",
        "how did",
        "root cause",
    ]
    if any(p in q_lower for p in investigative_patterns):
        return "MULTI_STEP"

    multi_step_patterns = [
        "đồng thời",
        "dong thoi",
        "sau đó",
        "sau do",
        "kèm theo",
        "kem theo",
        "kết hợp với",
        "ket hop voi",
        "song song",
        "as well as",
        "additionally",
        "then",
        "compare and",
    ]
    if any(p in q_lower for p in multi_step_patterns):
        return "MULTI_STEP"

    for conj in [" và ", " and "]:
        if conj in q_lower:
            after_conj = q_lower.split(conj, 1)[1]
            if any(
                w in after_conj
                for w in [
                    "ai",
                    "gì",
                    "nào",
                    "mấy",
                    "bao nhiêu",
                    "đâu",
                    "nhà cung cấp",
                    "sản phẩm",
                    "which",
                    "what",
                    "who",
                    "how many",
                    "supplier",
                    "customer",
                    "product",
                ]
            ):
                return "MULTI_STEP"

    return "DIRECT"


def router_node(state: AnalyticsState) -> dict[str, Any]:
    """Router Node (Fast-Path Entry): Phân loại câu hỏi thành DIRECT hoặc MULTI_STEP theo requirements & scope."""
    import uuid as _uuid

    from src.agents.analytics.query_budget import (
        HARD_MAX_TASKS,
        create_query_budget,
        extract_user_budget_binding,
        get_active_query_budget,
        remaining_active_seconds,
    )
    from src.models.artifacts import AnalysisPlan, AnalysisTask

    started = time.perf_counter()
    question = state.get("question", "")
    raw_ctx = state.get("analysis_context")
    raw_reqs = state.get("requirements")
    mode = state.get("analysis_mode") or classify_analysis_mode(
        question,
        analysis_context=raw_ctx,
        requirements=raw_reqs,
    )
    context = state.get("user_context")
    budget = state.get("query_budget") or get_active_query_budget(
        session_id=state.get("session_id"),
        turn_id=context.turn_id if context else None,
        owner_user_id=context.user_id if context else None,
    )
    if budget is None and context is not None:
        from src.config import get_settings

        role_val, max_bytes_val = extract_user_budget_binding(
            context, get_settings()
        )
        budget = create_query_budget(
            session_id=state.get("session_id") or context.session_id,
            turn_id=context.turn_id,
            owner_user_id=context.user_id,
            execution_scope="standalone",
            role=role_val,
            policy_max_bytes=max_bytes_val,
        )
    if context and context.turn_id:
        from src.utils.turn_trace import emit_trace_event

        emit_trace_event(
            context.session_id,
            context.turn_id,
            stage="intent_classification",
            status="completed",
            message="Đã phân loại câu hỏi và chọn luồng phân tích.",
            duration_ms=(time.perf_counter() - started) * 1000,
        )
    updates: dict[str, Any] = {"analysis_mode": mode, "query_budget": budget}
    if budget is not None and remaining_active_seconds(budget) <= 0.05:
        updates["budget_terminal_reason"] = budget.terminal_reason or "active_time_exhausted"

    # Nếu là DIRECT và chưa có plan: tạo sẵn 1-task AnalysisPlan có UUID plan_id + requirement_refs
    if mode == "DIRECT" and state.get("plan") is None:
        req_source = raw_reqs or (
            raw_ctx.get("requirements", []) if isinstance(raw_ctx, dict) else []
        )
        req_refs = [
            str(r.get("requirement_id") if isinstance(r, dict) else getattr(r, "requirement_id", ""))
            for r in (req_source or [])
            if not (
                isinstance(r, dict)
                and str(r.get("notes") or "").startswith("missing_source:")
            )
            and (r.get("requirement_id") if isinstance(r, dict) else getattr(r, "requirement_id", ""))
        ]
        direct_plan_id = f"plan_{_uuid.uuid4().hex[:12]}"
        plan = AnalysisPlan(
            plan_id=direct_plan_id,
            goal=question,
            hypotheses=[],
            tasks=[
                AnalysisTask(
                    task_id="task_1",
                    plan_id=direct_plan_id,
                    description=question,
                    expected_output="Bảng dữ liệu chuẩn khớp toàn bộ phạm vi, công thức và thứ tự yêu cầu.",
                    requirement_refs=req_refs,
                    status="PLANNED",
                )
            ],
            max_tasks=min(1, budget.max_tasks if budget is not None else HARD_MAX_TASKS),
            planner_status="direct_default",
        )
        updates["plan"] = plan

    return updates


def route_after_router(state: AnalyticsState) -> Literal["executor", "planner"]:
    """Điều hướng sau Router Node: DIRECT đi thẳng executor; MULTI_STEP qua planner."""
    if state.get("analysis_mode") == "DIRECT":
        return "executor"
    return "planner"


def route_after_executor(
    state: AnalyticsState,
) -> Literal["evidence", "presentation", "pending"]:
    """Điều hướng sau Executor Node: DIRECT nhảy thẳng presentation; MULTI_STEP qua evidence."""
    if (
        any(
            artifact.status == "BLOCKED_HITL" and artifact.approval_id
            for artifact in state.get("artifacts", [])
        )
        and (context := state.get("user_context"))
        and context.turn_id
    ):
        return "pending"
    if state.get("invalidation_reason"):
        return "presentation"
    if state.get("analysis_mode") == "DIRECT":
        return "presentation"
    return "evidence"


def route_after_completion(state: AnalyticsState) -> Literal["executor", "presentation"]:
    """Route back to executor only if bounded replan added a new PLANNED task."""
    plan = state.get("plan")
    if plan is not None and any(t.status == "PLANNED" for t in plan.tasks):
        return "executor"
    return "presentation"


def build_analytics_graph(
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:
    """Xây dựng và biên dịch StateGraph cho Analytics Subagent.

    Args:
        checkpointer: Đối tượng lưu trữ trạng thái phiên (MemorySaver, PostgresSaver...).

    Returns:
        Instance CompiledStateGraph sẵn sàng thực thi (ainvoke / invoke).
    """
    workflow = StateGraph(AnalyticsState)

    # 1. Khai báo các nodes
    workflow.add_node("router", router_node)
    workflow.add_node("planner", planner_node)
    workflow.add_node("executor", executor_node)
    workflow.add_node("evidence", evidence_node)
    workflow.add_node("verification", verification_node)
    workflow.add_node("completion", completion_node)
    workflow.add_node("presentation", presentation_node)

    # 2. Khai báo các cạnh chuyển trạng thái (DIRECT & MULTI_STEP đều đi qua verification + completion)
    workflow.add_conditional_edges(
        START,
        lambda state: "executor" if state.get("plan") else "router",
        {"executor": "executor", "router": "router"},
    )
    workflow.add_conditional_edges(
        "router",
        route_after_router,
        {
            "executor": "executor",
            "planner": "planner",
        },
    )
    workflow.add_edge("planner", "executor")
    workflow.add_conditional_edges(
        "executor",
        route_after_executor,
        {
            "presentation": "verification",
            "evidence": "evidence",
            "pending": END,
        },
    )

    # 3. Cạnh điều kiện từ evidence_node (chỉ dùng cho MULTI_STEP; kết thúc luôn qua verification)
    workflow.add_conditional_edges(
        "evidence",
        should_continue,
        {
            "executor": "executor",
            "presentation": "verification",
        },
    )

    workflow.add_edge("verification", "completion")
    workflow.add_conditional_edges(
        "completion",
        route_after_completion,
        {
            "executor": "executor",
            "presentation": "presentation",
        },
    )
    workflow.add_edge("presentation", END)

    # 4. Biên dịch đồ thị (checkpointer=False để cách ly hoàn toàn khỏi sync SqliteSaver của parent agent)
    return workflow.compile(
        checkpointer=checkpointer if checkpointer is not None else False
    )


def create_analytics_subagent_runnable(
    graph: CompiledStateGraph | None = None,
) -> RunnableLambda:
    """Tạo RunnableLambda bọc LangGraph Analytics Subgraph.

    deepagents yêu cầu SubAgent trả về state có chứa trường 'messages' để trích xuất nội dung
    gửi ngược lại cho parent agent dưới dạng ToolMessage.
    """
    active_graph = graph or build_analytics_graph()

    async def _async_runner(state: dict[str, Any]) -> dict[str, Any]:
        user_context = current_chat_user.get() or state.get("user_context")
        session_id = (
            state.get("session_id") or get_current_session_id() or "default_session"
        )
        turn_id = user_context.turn_id if user_context else None
        bound = get_bound_turn_scope(session_id=session_id, turn_id=turn_id)

        # Prefer backend-bound original_question and analysis_context over scraping messages
        original_question = (
            (bound.original_question if bound else None)
            or state.get("original_question")
            or current_original_question.get()
        )
        question = state.get("question")
        if not question:
            messages = state.get("messages", [])
            for msg in reversed(messages):
                content = getattr(msg, "content", "")
                if content:
                    question = str(content)
                    break
        if not question:
            question = state.get("description") or original_question or ""
        if not original_question:
            original_question = question

        analysis_context = (
            bound.analysis_context if bound else None
        ) or state.get("analysis_context")
        requirements = (
            list(bound.requirements)
            if bound and bound.requirements
            else list(state.get("requirements") or [])
        )

        resolved_question = current_resolved_question.get()
        if resolved_question and resolved_question not in question:
            question = f"{resolved_question}\n\nNhiệm vụ phân tích: {question}"
        scope_block = format_canonical_scope_prompt_block(analysis_context, requirements)
        if scope_block:
            question = f"{original_question}\n\n{scope_block}\n\nNhiệm vụ phân tích: {question}"
        else:
            turn_resolution = current_resolution.get()
            comparison = (turn_resolution or {}).get("comparison")
            if isinstance(comparison, dict) and comparison.get("kind") == "previous_period":
                question = (
                    f"{question}\n\nPhạm vi kỳ đối chiếu đã chuẩn hóa và có thẩm quyền: "
                    f"kỳ trọng tâm {comparison['focal_start']} đến trước "
                    f"{comparison['focal_end_exclusive']}; kỳ đối chiếu "
                    f"{comparison['comparison_start']} đến trước "
                    f"{comparison['comparison_end_exclusive']} "
                    f"({comparison['grain']}). Dùng duy nhất cặp kỳ đã chuẩn hóa này; "
                    "nếu câu chữ kế thừa nêu kỳ khác thì cặp này có hiệu lực."
                )
        turn_resolution = current_resolution.get()

        if not user_context:
            user_context = UserContext(
                user_id="default_analyst",
                session_id=session_id,
                role=UserRole.ANALYST,
            )

        chat_key = None
        if user_context.turn_id:
            from src.agents.control_pipeline.pending_store import get_pending_store

            chat_key = (session_id, user_context.turn_id)
            if chat_key in _active_chat_analytics or get_pending_store().chat_pending(
                *chat_key
            ):
                return {
                    **state,
                    "messages": [
                        AIMessage(content="Truy vấn đang chờ xác nhận tài nguyên.")
                    ],
                }
            _active_chat_analytics.add(chat_key)

        from src.agents.analytics.query_budget import (
            bind_query_budget,
            get_active_query_budget,
            reset_query_budget,
        )
        active_budget = state.get("query_budget") or get_active_query_budget(
            session_id=session_id,
            turn_id=turn_id,
            owner_user_id=user_context.user_id,
        )
        input_data = {
            "question": question or "",
            "original_question": original_question or question or "",
            "analysis_context": analysis_context,
            "requirements": requirements,
            "business_reference_date": (
                bound.business_reference_date if bound else state.get("business_reference_date")
            ),
            "analytics_timezone": (
                bound.analytics_timezone if bound else state.get("analytics_timezone")
            ),
            "turn_resolution": turn_resolution,
            "analysis_mode": current_analysis_mode.get(),
            "user_context": user_context,
            "session_id": session_id,
            "artifacts": [],
            "query_budget": active_budget,
        }

        if active_budget is not None and not active_budget.is_terminal:
            activate_session_execution(session_id, active_budget.execution_id)
        budget_tok = bind_query_budget(active_budget) if active_budget is not None else None
        try:
            output = await active_graph.ainvoke(input_data)
        finally:
            if budget_tok is not None:
                reset_query_budget(budget_tok)
            if chat_key:
                _active_chat_analytics.discard(chat_key)

        # 2. Trích xuất primary SQL và data cho backward compatibility & ground truth
        artifacts = output.get("artifacts", []) or []
        primary_data = None
        primary_columns = None
        for a in artifacts:
            if getattr(a, "status", "") == "SUCCESS":
                primary_data = getattr(a, "data", None)
                primary_columns = getattr(a, "columns", None)
                break

        # 3. Định dạng ToolMessage giàu Ground Truth gửi về cho Supervisor
        response_package = output.get("response_package")
        insight = output.get("insight")

        summary_parts: list[str] = []
        if response_package and getattr(response_package, "direct_answer", None):
            summary_parts.append(response_package.direct_answer)
        elif insight:
            summary_parts.append(str(insight))
        else:
            summary_parts.append("Hoàn tất phân tích dữ liệu chuyên sâu.")

        detailed = getattr(response_package, "detailed_insight", None)
        if detailed and isinstance(detailed, list):
            summary_parts.append(
                "Chi tiết phân tích:\n" + "\n".join(f"- {item}" for item in detailed)
            )

        # ponytail: nạp bảng Markdown dữ liệu thật (tối đa 10 dòng) để triệt tiêu ảo giác Supervisor
        if primary_data and isinstance(primary_data, list) and primary_columns:
            cols = [str(c) for c in primary_columns]
            table_lines = [
                "\nDữ liệu thực tế từ database:",
                "| " + " | ".join(cols) + " |",
                "| " + " | ".join(["---"] * len(cols)) + " |",
            ]
            for row in primary_data[:10]:
                formatted_cells: list[str] = []
                for c in cols:
                    raw_val = (
                        row.get(c, "") if isinstance(row, dict) else getattr(row, c, "")
                    )
                    if raw_val is None:
                        formatted_cells.append("-")
                    else:
                        val_str = str(raw_val).strip()
                        formatted_cells.append(
                            val_str.replace("|", "/") if "|" in val_str else val_str
                        )
                table_lines.append("| " + " | ".join(formatted_cells) + " |")
            if len(primary_data) > 10:
                table_lines.append(f"... (và còn {len(primary_data) - 10} dòng nữa)")
            summary_parts.append("\n".join(table_lines))

        summary = "\n\n".join(summary_parts)

        output_artifacts_dump: list[dict[str, Any]] = []
        if response_package and hasattr(response_package, "artifacts"):
            for item in response_package.artifacts:
                if hasattr(item, "model_dump"):
                    output_artifacts_dump.append(item.model_dump())
                elif isinstance(item, dict):
                    output_artifacts_dump.append(item)

        pkg_dump = (
            response_package.model_dump()
            if response_package and hasattr(response_package, "model_dump")
            else response_package
        )

        analytics_payload = checkpoint_session_analytics_progress(
            session_id,
            execution_id=active_budget.execution_id if active_budget else None,
            turn_id=turn_id,
            plan=output.get("plan"),
            artifacts=artifacts,
            analysis_context=analysis_context,
            requirements=requirements,
            query_budget=output.get("query_budget") or active_budget,
            budget_terminal_reason=output.get("budget_terminal_reason"),
            status=output.get("status", "COMPLETED"),
            response_type=output.get("response_type"),
            verification=output.get("verification"),
            response_package=pkg_dump,
            output_artifacts=output_artifacts_dump,
            insight=summary,
            visualization=output.get("visualization"),
        )

        return {
            **state,
            "messages": [AIMessage(content=summary)],
            **analytics_payload,
        }

    def _sync_runner(state: dict[str, Any]) -> dict[str, Any]:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                context = contextvars.copy_context()
                return pool.submit(
                    context.run, lambda: asyncio.run(_async_runner(state))
                ).result()
        else:
            return asyncio.run(_async_runner(state))

    return RunnableLambda(func=_sync_runner, afunc=_async_runner)


def get_analytics_subagent(
    graph: CompiledStateGraph | None = None,
) -> CompiledSubAgent:
    """Tạo cấu hình CompiledSubAgent cho Analytics Subgraph theo chuẩn deepagents.

    Đóng gói StateGraph phân tích v4 (Phase 2 & 3) thành một CompiledSubAgent mà
    Deep Agent Master Supervisor có thể gọi qua công cụ task('analytics-subagent', ...).
    """
    runnable = create_analytics_subagent_runnable(graph=graph)
    return {
        "name": "analytics-subagent",
        "description": (
            "Subagent phân tích dữ liệu thông minh toàn trình (CompiledSubAgent bọc LangGraph Analytics Subgraph), "
            "tự động lập kế hoạch phân tích (AnalysisPlan), điều phối các truy vấn SQL qua chốt chặn an toàn, "
            "đánh giá tính đầy đủ của dữ liệu (Evidence Analyzer) và tổng hợp trực quan hóa đa chiều (ResponsePackage)."
        ),
        "runnable": runnable,
        "mode": "isolated",
    }
