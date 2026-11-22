"""Analytics LangGraph Subgraph Builder (Component 2.5).

Xây dựng và biên dịch đồ thị LangGraph điều phối quy trình phân tích dữ liệu đa nhiệm:
START -> planner -> executor -> evidence -> [should_continue?] -> presentation -> END
                                   ^                |
                                   └──── [MORE] ────┘
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import logging
import time
from typing import Any, Literal

from deepagents import CompiledSubAgent
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from src.agents.analytics.nodes import (
    evidence_node,
    executor_node,
    planner_node,
    presentation_node,
)
from src.models.rbac import UserContext, UserRole
from src.models.state import AnalyticsState
from src.utils.session_context import (
    current_chat_user,
    get_current_session_id,
    save_session_analytics,
)

logger = logging.getLogger(__name__)
_active_chat_analytics: set[tuple[str, str]] = set()


def should_continue(state: AnalyticsState) -> Literal["executor", "presentation"]:
    """Quyết định điều hướng sau khi hoàn tất bước đánh giá bằng chứng (Evidence Evaluation).

    Returns:
        - "executor": Nếu phát hiện cần thêm dữ liệu và còn task PLANNED trong ngân sách.
        - "presentation": Nếu đã đủ bằng chứng, đã hết ngân sách hoặc truy vấn thất bại.
    """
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


def classify_analysis_mode(question: str) -> Literal["DIRECT", "MULTI_STEP"]:
    """Phân loại chế độ phân tích cho câu hỏi người dùng:
    - MULTI_STEP: Câu hỏi điều tra nguyên nhân ("vì sao", "tại sao", "nguyên nhân"),
      hoặc câu hỏi có 2 vế/liên từ phân tích ("đồng thời", "và yếu tố nào", "và nhà cung cấp nào").
    - DIRECT: Câu hỏi đơn mục tiêu lấy top-k, tính tổng, đếm, lọc dữ liệu (Fast-Path).
    """
    if not question:
        return "DIRECT"

    q_lower = question.lower()

    # Dấu hiệu câu hỏi điều tra nguyên nhân (Investigative)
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

    # Dấu hiệu câu hỏi đa bước với liên từ nối nhiệm vụ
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

    # Dấu hiệu câu hỏi có 2 vế hỏi độc lập cách nhau bằng liên từ nối ("và" / "and")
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
    """Router Node (Fast-Path Entry): Phân loại câu hỏi thành DIRECT hoặc MULTI_STEP."""
    from src.models.artifacts import AnalysisPlan, AnalysisTask

    started = time.perf_counter()
    question = state.get("question", "")
    mode = state.get("analysis_mode") or classify_analysis_mode(question)
    context = state.get("user_context")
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
    updates: dict[str, Any] = {"analysis_mode": mode}

    # Nếu là DIRECT và chưa có plan: tạo sẵn 1-task AnalysisPlan sạch sẽ mà không tốn LLM call
    if mode == "DIRECT" and state.get("plan") is None:
        plan = AnalysisPlan(
            goal=question,
            hypotheses=[],
            tasks=[
                AnalysisTask(
                    task_id="task_1",
                    description=question,
                    status="PLANNED",
                )
            ],
            max_tasks=1,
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
    if state.get("analysis_mode") == "DIRECT":
        return "presentation"
    return "evidence"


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
    workflow.add_node("presentation", presentation_node)

    # 2. Khai báo các cạnh chuyển trạng thái có điều kiện (Fast-Path DIRECT vs MULTI_STEP)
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
            "presentation": "presentation",
            "evidence": "evidence",
            "pending": END,
        },
    )

    # 3. Cạnh điều kiện từ evidence_node (chỉ dùng cho MULTI_STEP)
    workflow.add_conditional_edges(
        "evidence",
        should_continue,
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
        # 1. Trích xuất câu hỏi từ state hoặc từ messages
        question = state.get("question")
        if not question:
            messages = state.get("messages", [])
            for msg in reversed(messages):
                content = getattr(msg, "content", "")
                if content:
                    question = str(content)
                    break
        if not question:
            question = state.get("description", "")

        user_context = current_chat_user.get() or state.get("user_context")
        session_id = (
            state.get("session_id") or get_current_session_id() or "default_session"
        )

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

        input_data = {
            "question": question or "",
            "user_context": user_context,
            "session_id": session_id,
            "artifacts": [],
        }

        try:
            output = await active_graph.ainvoke(input_data)
        finally:
            if chat_key:
                _active_chat_analytics.discard(chat_key)

        # 2. Trích xuất primary SQL và data cho backward compatibility & ground truth
        artifacts = output.get("artifacts", []) or []
        primary_sql = None
        primary_data = None
        primary_columns = None
        for a in artifacts:
            if getattr(a, "status", "") == "SUCCESS":
                primary_sql = getattr(a, "sql", None)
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

        analytics_payload = {
            "response_package": pkg_dump,
            "output_artifacts": output_artifacts_dump,
            "artifacts": artifacts,
            "plan": output.get("plan"),
            "insight": summary,
            "visualization": output.get("visualization"),
            "sql": primary_sql,
            "data": primary_data,
            "columns": primary_columns,
            "status": output.get("status", "COMPLETED"),
        }
        save_session_analytics(session_id, analytics_payload)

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
                return pool.submit(lambda: asyncio.run(_async_runner(state))).result()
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
