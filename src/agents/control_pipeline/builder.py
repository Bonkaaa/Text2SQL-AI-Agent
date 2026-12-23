import json
import re
from typing import Any

from deepagents.middleware.subagents import CompiledSubAgent
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import Runnable, RunnableLambda
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from src.agents.analytics.query_budget import (
    bind_query_budget,
    close_query_budget,
    create_query_budget,
    extract_user_budget_binding,
    get_active_query_budget,
    reset_query_budget,
)
from src.agents.control_pipeline.diagnostic import error_diagnostic_node
from src.agents.control_pipeline.nodes import (
    ast_check_node,
    audit_node,
    cost_guard_node,
    err_node,
    execute_node,
    hitl_gate_node,
    rbac_check_node,
)
from src.agents.control_pipeline.routers import (
    route_after_ast,
    route_after_cost,
    route_after_error,
    route_after_execute,
    route_after_hitl,
    route_after_rbac,
)
from src.models.rbac import UserContext, UserRole
from src.models.state import ControlPipelineInput, ControlPipelineOutput, ControlState
from src.utils.audit_logger import AuditLogger
from src.utils.db_connector import BaseWarehouseConnector


def build_control_pipeline_graph(
    db_connector: BaseWarehouseConnector | None = None,
    audit_logger: AuditLogger | None = None,
    diagnostic_llm: BaseChatModel | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:
    """Xây dựng và compile đồ thị con LangGraph Control & Diagnostic Pipeline (v3.0)."""
    builder = StateGraph(ControlState)

    # 1. Đăng ký các Nodes
    builder.add_node("ast_check", ast_check_node)
    builder.add_node("rbac_check", rbac_check_node)
    builder.add_node(
        "cost_guard",
        lambda state: cost_guard_node(state, db_connector=db_connector),
    )
    builder.add_node("hitl_gate", hitl_gate_node)
    builder.add_node(
        "execute",
        lambda state: execute_node(state, db_connector=db_connector),
    )
    builder.add_node("err_node", err_node)
    builder.add_node(
        "diagnostic",
        lambda state: error_diagnostic_node(state, llm=diagnostic_llm),
    )
    builder.add_node(
        "audit",
        lambda state: audit_node(state, audit_logger=audit_logger),
    )

    # 2. Thiết lập các Cạnh (Edges) và Rẽ nhánh có điều kiện (Conditional Edges)
    builder.add_edge(START, "ast_check")
    builder.add_conditional_edges("ast_check", route_after_ast)
    builder.add_conditional_edges("rbac_check", route_after_rbac)
    builder.add_conditional_edges("cost_guard", route_after_cost)
    builder.add_conditional_edges("hitl_gate", route_after_hitl)
    builder.add_conditional_edges("execute", route_after_execute)

    # User-authored SQL skips optional LLM diagnostics but still reaches audit.
    builder.add_conditional_edges(
        "err_node", route_after_error, {"diagnostic": "diagnostic", "audit": "audit"}
    )
    builder.add_edge("diagnostic", "audit")

    # Nhánh kết thúc: Sau khi ghi log Audit -> END
    builder.add_edge("audit", END)

    # 3. Compile thành Runnable Graph (checkpointer=False để cách ly khỏi parent sync SqliteSaver)
    return builder.compile(
        checkpointer=checkpointer if checkpointer is not None else False
    )


_shared_control_pipeline_graph: CompiledStateGraph | None = None


def get_control_pipeline_graph_singleton() -> CompiledStateGraph:
    """Lấy instance CompiledStateGraph Control Pipeline dùng chung (Singleton)."""
    global _shared_control_pipeline_graph
    if _shared_control_pipeline_graph is None:
        _shared_control_pipeline_graph = build_control_pipeline_graph()
    return _shared_control_pipeline_graph


def reset_control_pipeline_graph_singleton() -> None:
    """Reset instance singleton phục vụ testing."""
    global _shared_control_pipeline_graph
    _shared_control_pipeline_graph = None


def run_control_pipeline(
    graph: CompiledStateGraph | ControlPipelineInput | None = None,
    input_data: ControlPipelineInput | None = None,
    thread_id: str | None = None,
    *,
    sql: str | None = None,
    user_context: UserContext | None = None,
    session_id: str | None = None,
    question: str | None = None,
    hitl_required: bool = False,
    hitl_approved: bool | None = None,
    approved_sql: str | None = None,
    defer_hitl: bool = False,
    skip_diagnostics: bool = False,
    manual_sql: bool = False,
    expected_source_identity: dict[str, Any] | None = None,
    expected_snapshot: dict[str, Any] | None = None,
    query_budget: Any = None,
    attempt_id: str | None = None,
    analysis_plan_id: str | None = None,
    analysis_task_id: str | None = None,
    processing_approval_id: str | None = None,
    processing_owner: str | None = None,
    skip_semantic_validation: bool = False,
) -> ControlPipelineOutput:
    """Hàm tiện ích chạy toàn bộ pipeline kiểm duyệt và trả về ControlPipelineOutput.

    Hỗ trợ hai cách gọi:
    1. Truyền graph và input_data: run_control_pipeline(graph, input_data)
    2. Truyền trực tiếp qua keyword args: run_control_pipeline(sql=..., user_context=..., session_id=...)
    """
    # Xử lý trường hợp tham số đầu tiên là input_data (dict)
    if isinstance(graph, dict):
        input_data = graph
        graph = None

    if input_data is None:
        session = session_id or (
            user_context.session_id if user_context else "default_session"
        )
        u_ctx = user_context or UserContext(
            user_id="default_user",
            session_id=session,
            role=UserRole.ANALYST,
        )
        resolved_input: ControlPipelineInput = {
            "sql": sql or "",
            "user_context": u_ctx,
            "session_id": session,
            "question": question,
            "hitl_required": hitl_required,
            "hitl_approved": hitl_approved,
            "approved_sql": approved_sql,
            "defer_hitl": defer_hitl,
            "skip_diagnostics": skip_diagnostics,
            "manual_sql": manual_sql,
            "expected_source_identity": expected_source_identity,
            "expected_snapshot": expected_snapshot,
            "query_budget": query_budget,
            "attempt_id": attempt_id,
            "analysis_plan_id": analysis_plan_id,
            "analysis_task_id": analysis_task_id,
            "processing_approval_id": processing_approval_id,
            "processing_owner": processing_owner,
            "skip_semantic_validation": skip_semantic_validation,
        }
    else:
        resolved_input = input_data
        if question and "question" not in resolved_input:
            resolved_input["question"] = question

    active_graph = (
        graph
        if isinstance(graph, CompiledStateGraph)
        else get_control_pipeline_graph_singleton()
    )

    sess_id = resolved_input.get("session_id", "default_session")
    thread = thread_id or sess_id
    config = {"configurable": {"thread_id": thread}}
    user_ctx = resolved_input["user_context"]
    resolved_owner_id = getattr(user_ctx, "user_id", None)
    bound_budget = resolved_input.get("query_budget", query_budget)
    if bound_budget is None:
        bound_budget = get_active_query_budget(
            session_id=sess_id, owner_user_id=resolved_owner_id
        )
    owns_budget = False
    if bound_budget is None:
        from src.config import get_settings

        role_val, max_bytes_val = extract_user_budget_binding(user_ctx, get_settings())
        bound_budget = create_query_budget(
            execution_scope="standalone",
            session_id=sess_id,
            owner_user_id=resolved_owner_id,
            role=role_val,
            policy_max_bytes=max_bytes_val,
        )
        owns_budget = True

    initial_state: dict[str, Any] = {
        "sql": resolved_input["sql"],
        "question": resolved_input.get("question"),
        "user_context": user_ctx,
        "session_id": sess_id,
        "hitl_required": resolved_input.get("hitl_required", False),
        "hitl_approved": resolved_input.get("hitl_approved"),
        "hitl_resumed": False,
        "approved_sql": resolved_input.get("approved_sql", approved_sql),
        "defer_hitl": resolved_input.get("defer_hitl", defer_hitl),
        "skip_diagnostics": resolved_input.get("skip_diagnostics", skip_diagnostics),
        "manual_sql": resolved_input.get("manual_sql", manual_sql),
        "expected_source_identity": resolved_input.get(
            "expected_source_identity", expected_source_identity
        ),
        "expected_snapshot": resolved_input.get("expected_snapshot", expected_snapshot),
        "query_budget": bound_budget,
        "attempt_id": resolved_input.get("attempt_id", attempt_id),
        "analysis_plan_id": resolved_input.get("analysis_plan_id", analysis_plan_id),
        "analysis_task_id": resolved_input.get("analysis_task_id", analysis_task_id),
        "processing_approval_id": resolved_input.get(
            "processing_approval_id", processing_approval_id
        ),
        "processing_owner": resolved_input.get("processing_owner", processing_owner),
        "skip_semantic_validation": resolved_input.get(
            "skip_semantic_validation", skip_semantic_validation
        ),
    }

    budget_token = None
    if (
        owns_budget
        or get_active_query_budget(session_id=sess_id, owner_user_id=resolved_owner_id)
        is not bound_budget
    ):
        budget_token = bind_query_budget(bound_budget)
    try:
        final_state = active_graph.invoke(initial_state, config=config)
    finally:
        if owns_budget and not bound_budget.is_terminal:
            close_query_budget(bound_budget)
        if budget_token is not None:
            reset_query_budget(budget_token)
    execution_result = final_state.get("execution_result")
    captured_identity = final_state.get("captured_source_identity")

    if execution_result:
        out = {**execution_result, "sanitized_sql": final_state.get("sql", "")}
        if captured_identity is not None:
            out["captured_source_identity"] = captured_identity
        if final_state.get("budget_terminal_reason"):
            out["budget_terminal_reason"] = final_state["budget_terminal_reason"]
        if final_state.get("worker_state"):
            out["worker_state"] = final_state["worker_state"]
        if final_state.get("connector_quarantined"):
            out["connector_quarantined"] = True
        return out

    # Trường hợp đồ thị bị tạm dừng bởi HITL Gatekeeper qua interrupt()
    if final_state.get("__interrupt__") or (
        final_state.get("hitl_required")
        and final_state.get("hitl_approved") is not True
    ):
        return {
            "is_valid": False,
            "status": "BLOCKED_HITL",
            "error_type": "HITL_REQUIRED",
            "error_message": final_state.get("hitl_reason")
            or "Truy vấn cần phê duyệt từ quản trị viên.",
            "actionable_feedback": "Vui lòng xác nhận phê duyệt truy vấn hoặc bổ sung điều kiện lọc.",
            "diagnostic_result": None,
            "data": None,
            "columns": None,
            "row_count": 0,
            "tables_used": final_state.get("tables_used", []),
            "columns_used": final_state.get("columns_used", []),
            "bytes_scanned": final_state.get("estimated_bytes", 0),
            "estimated_rows": final_state.get("estimated_rows"),
            "sanitized_sql": final_state.get("sql"),
            "captured_source_identity": captured_identity,
            "execution_time_ms": 0.0,
            "hitl_required": True,
            "hitl_reason": final_state.get("hitl_reason"),
        }

    # Trường hợp dự phòng nếu graph kết thúc bất thường
    return {
        "is_valid": False,
        "status": "DB_ERROR",
        "error_type": "UNKNOWN_ERROR",
        "error_message": "Không thể lấy kết quả thực thi từ Control Pipeline.",
        "actionable_feedback": None,
        "diagnostic_result": None,
        "data": None,
        "columns": None,
        "row_count": 0,
        "tables_used": [],
        "columns_used": [],
        "bytes_scanned": 0,
        "execution_time_ms": 0.0,
    }


def extract_sql_from_text(raw_text: str) -> str:
    """Trích xuất câu lệnh SQL thuần túy từ văn bản tự nhiên, Markdown hoặc JSON.

    Xử lý các tình huống:
    1. JSON object chứa key 'sql' hoặc 'query' (ví dụ tool output: {"sql": "SELECT ..."})
    2. Markdown codeblock: ```sql ... ``` hoặc ``` ... ```
    3. Văn bản tự nhiên có kèm SQL (ví dụ: 'Kiểm duyệt cú pháp AST: SELECT COUNT(*) FROM customer')
    4. Câu SQL thuần túy: SELECT ... hoặc WITH ...
    """
    if not raw_text or not isinstance(raw_text, str):
        return ""

    text = raw_text.strip()

    # 1. Thử parse JSON nếu chuỗi bắt đầu bằng '{'
    if text.startswith("{") and text.endswith("}"):
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                for key in ("sql", "query", "sql_query"):
                    if key in data and isinstance(data[key], str):
                        return data[key].strip()
        except (json.JSONDecodeError, ValueError):
            pass

    # 2. Trích xuất từ Markdown Code Block ```sql ... ```
    code_block_match = re.search(r"```(?:sql)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if code_block_match:
        extracted = code_block_match.group(1).strip()
        if extracted:
            return extracted

    # 3. Dùng Regex tìm mệnh đề SQL hợp lệ bắt đầu bằng SELECT hoặc WITH
    sql_pattern = re.compile(
        r"\b(SELECT\s+[\s\S]+?|WITH\s+[\s\S]+?)(?:;|\Z)",
        re.IGNORECASE,
    )
    match = sql_pattern.search(text)
    if match:
        extracted = match.group(1).strip()
        if (extracted.startswith('"') and extracted.endswith('"')) or (
            extracted.startswith("'") and extracted.endswith("'")
        ):
            extracted = extracted[1:-1].strip()
        return extracted

    return text


def create_control_pipeline_runnable(
    graph: CompiledStateGraph | None = None,
) -> Runnable:
    """Tạo Runnable bọc Control Pipeline tương thích với deepagents CompiledSubAgent.

    deepagents yêu cầu SubAgent trả về state có chứa trường 'messages' để trích xuất nội dung
    gửi ngược lại cho parent agent dưới dạng ToolMessage.
    """
    active_graph = graph or build_control_pipeline_graph()

    def _sync_runner(state: dict[str, Any]) -> dict[str, Any]:
        # 1. Trích xuất câu lệnh SQL từ state hoặc từ messages
        raw_sql = state.get("sql")
        if not raw_sql:
            messages = state.get("messages", [])
            for msg in reversed(messages):
                content = getattr(msg, "content", "")
                if content:
                    raw_sql = str(content)
                    break

        sql = extract_sql_from_text(raw_sql or "")

        user_context = state.get("user_context")
        session_id = state.get("session_id", "default_session")

        # Phòng thủ chiều sâu (Defense-in-Depth):
        # Nếu state chưa có user_context, tự động gán vai trò quyền hạn tối thiểu (Analyst)
        if not user_context:
            user_context = UserContext(
                user_id="default_analyst",
                session_id=session_id,
                role=UserRole.ANALYST,
            )

        active_budget = get_active_query_budget(
            session_id=session_id,
            owner_user_id=getattr(user_context, "user_id", None),
        )
        owns_runnable_budget = active_budget is None
        runnable_budget_token = None
        if active_budget is None:
            from src.config import get_settings

            role_val, max_bytes_val = extract_user_budget_binding(
                user_context, get_settings()
            )
            active_budget = create_query_budget(
                execution_scope="standalone",
                session_id=session_id,
                owner_user_id=getattr(user_context, "user_id", None),
                role=role_val,
                policy_max_bytes=max_bytes_val,
            )
            runnable_budget_token = bind_query_budget(active_budget)

        input_data: ControlPipelineInput = {
            "sql": sql or "",
            "user_context": user_context,
            "session_id": session_id,
            "query_budget": active_budget,
        }

        try:
            output = run_control_pipeline(active_graph, input_data)
        finally:
            if owns_runnable_budget:
                if not active_budget.is_terminal:
                    close_query_budget(active_budget)
                if runnable_budget_token is not None:
                    reset_query_budget(runnable_budget_token)

        # 2. Định dạng thông điệp tóm tắt gửi về cho Supervisor
        if output.get("is_valid", False):
            data = output.get("data") or []
            data_sample = data[:10]
            summary = (
                f"Truy vấn SQL thực thi THÀNH CÔNG trên database ({output.get('execution_time_ms', 0):.2f}ms).\n"
                f"- Câu lệnh đã chạy: {sql}\n"
                f"- Số lượng bản ghi: {len(data)}\n"
                f"- Dữ liệu mẫu thực tế: {json.dumps(data_sample, ensure_ascii=False, default=str)}"
            )
        elif output.get("status") == "BLOCKED_HITL":
            summary = (
                f"Truy vấn SQL TẠM DỪNG CHỜ PHÊ DUYỆT (HITL Required) [BLOCKED_HITL].\n"
                f"- Câu lệnh: {sql}\n"
                f"- Dung lượng quét ước tính: {output.get('bytes_scanned', 0)} bytes\n"
                f"- Lý do rủi ro: {output.get('hitl_reason') or output.get('error_message')}"
            )
        else:
            summary = (
                f"Truy vấn SQL THẤT BẠI [{output.get('error_type', 'ERROR')}]: {output.get('error_message')}.\n"
                f"- Câu lệnh bị lỗi: {sql}\n"
                f"- Actionable Feedback: {output.get('actionable_feedback')}"
            )

        return {
            **state,
            "messages": [AIMessage(content=summary)],
            "execution_result": output,
            "is_valid": output.get("is_valid", False),
            "data": output.get("data"),
            "columns": output.get("columns"),
            "status": output.get("status"),
            "executed_sql": sql,
            "hitl_required": output.get("hitl_required", False),
            "hitl_reason": output.get("hitl_reason"),
            "estimated_bytes": output.get("bytes_scanned", 0),
        }

    return RunnableLambda(_sync_runner)


def get_control_pipeline_subagent(
    graph: CompiledStateGraph | None = None,
) -> CompiledSubAgent:
    """Tạo cấu hình CompiledSubAgent cho Control Pipeline theo chuẩn deepagents.

    Đóng gói StateGraph tất định Phase 1 thành một CompiledSubAgent mà Deep Agent
    có thể gọi qua công cụ task('control-pipeline', ...).
    """
    runnable = create_control_pipeline_runnable(graph=graph)
    return {
        "name": "control-pipeline",
        "description": (
            "Hàng rào kiểm soát tất định (CompiledSubAgent) thực thi kiểm tra cú pháp AST (sqlglot), "
            "chính sách phân quyền RBAC, dự toán chi phí Cost guard, Human-in-the-loop (HITL) "
            "và thực thi truy vấn an toàn trên Data Warehouse."
        ),
        "runnable": runnable,
        "mode": "isolated",
    }


control_pipeline_subagent: CompiledSubAgent = get_control_pipeline_subagent()
