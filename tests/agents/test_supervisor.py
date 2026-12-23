"""Bộ kiểm thử Deep Agent Supervisor (Component 4.3).

Tuân thủ quy trình TDD:
- Kiểm tra danh sách subagent chuẩn hóa: schema-retriever, sql-generator, control-pipeline, response-synthesizer.
- Kiểm tra hàm khởi tạo create_text2sql_supervisor với middleware (TodoListMiddleware), skills, memory.
- Kiểm tra đăng ký công cụ hoạch định 'write_todos' và ủy quyền 'task'.
- Kiểm tra luồng chạy run_supervisor / arun_supervisor tích hợp SessionTracer và Pre-flight Gatekeeper.
"""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langgraph.graph.state import CompiledStateGraph

from src.agents.supervisor import (
    arun_supervisor,
    create_text2sql_supervisor,
    get_supervisor_subagents,
    run_supervisor,
)
from src.models.rbac import UserContext, UserRole
from src.utils.session_tracer import SessionTracer


@pytest.fixture
def mock_analyst_user() -> UserContext:
    """Fixture cung cấp UserContext Analyst phục vụ kiểm thử."""
    return UserContext(
        user_id="analyst_test_01",
        session_id="test_sess_supervisor",
        role=UserRole.ANALYST,
    )


@pytest.fixture
def fake_llm() -> FakeListChatModel:
    """Fixture cung cấp FakeListChatModel với các phản hồi mẫu."""
    return FakeListChatModel(
        responses=[
            "Tôi đã nhận được yêu cầu. Đang lập kế hoạch.",
            "Kế hoạch hoàn tất. Đang chuyển giao tác vụ.",
            "Hoàn tất trả lời câu hỏi nghiệp vụ.",
        ]
    )


def test_get_supervisor_subagents(fake_llm):
    """Kiểm tra khởi tạo danh sách 2 subagent cốt lõi cho Pure Orchestrator."""
    subagents = get_supervisor_subagents(
        tier1_model=fake_llm,
        tier2_model=fake_llm,
    )
    assert len(subagents) == 2

    subagent_names = [sub["name"] for sub in subagents]
    assert "consultation-agent" in subagent_names
    assert "analytics-subagent" in subagent_names

    for sub in subagents:
        assert sub["mode"] == "isolated"
        assert "description" in sub
        assert len(sub["description"]) > 10

    # Kiểm tra cờ legacy phục vụ kiểm thử tương thích ngược
    legacy_subs = get_supervisor_subagents(
        tier1_model=fake_llm,
        tier2_model=fake_llm,
        include_legacy_subagents=True,
    )
    assert len(legacy_subs) == 6
    legacy_names = [sub["name"] for sub in legacy_subs]
    assert "schema-retriever" in legacy_names
    assert "sql-generator" in legacy_names
    assert "control-pipeline" in legacy_names
    assert "response-synthesizer" in legacy_names


def test_create_text2sql_supervisor_graph_structure(fake_llm):
    """Kiểm tra cấu trúc StateGraph của Deep Agent Supervisor sau khi compile."""
    subagents = get_supervisor_subagents(tier1_model=fake_llm, tier2_model=fake_llm)
    agent = create_text2sql_supervisor(
        model=fake_llm,
        subagents=subagents,
        skills=["skills/analytics-orchestrator", "skills/tpch-analytics"],
        memory=["AGENTS.md"],
    )

    assert isinstance(agent, CompiledStateGraph)

    # Kiểm tra sự hiện diện của các middleware thiết yếu trong StateGraph nodes
    node_keys = list(agent.nodes.keys())
    assert "model" in node_keys
    assert "tools" in node_keys
    assert "ToolCallLimitMiddleware.after_model" in node_keys
    assert "ModelCallLimitMiddleware.after_model" in node_keys
    assert "SkillsMiddleware.before_agent" in node_keys
    assert "MemoryMiddleware.before_agent" in node_keys

    # Kiểm tra các công cụ đăng ký trong tools node
    tools_node = agent.nodes["tools"]
    tool_names = list(tools_node.bound.tools_by_name.keys())
    assert "write_todos" not in tool_names
    assert "task" in tool_names
    # Pure Orchestrator: Supervisor không trực tiếp ôm metadata tools (ủy quyền cho consultation-agent)
    assert "search_tables_and_columns" not in tool_names
    assert "get_column_samples_and_values" not in tool_names
    assert "search_business_definition" not in tool_names


def test_create_text2sql_supervisor_custom_skills_and_memory(fake_llm):
    """Kiểm tra khả năng tùy biến skills và memory cho Deep Agent Supervisor."""
    subagents = get_supervisor_subagents(tier1_model=fake_llm, tier2_model=fake_llm)
    agent = create_text2sql_supervisor(
        model=fake_llm,
        subagents=subagents,
        skills=[],
        memory=[],
        name="custom-text2sql-supervisor",
    )
    assert isinstance(agent, CompiledStateGraph)
    node_keys = list(agent.nodes.keys())
    # Khi skills và memory rỗng, middleware tương ứng không được đưa vào graph
    assert "SkillsMiddleware.before_agent" not in node_keys
    assert "MemoryMiddleware.before_agent" not in node_keys
    # Limit Middleware vẫn luôn luôn hoạt động
    assert "ToolCallLimitMiddleware.after_model" in node_keys
    assert "ModelCallLimitMiddleware.after_model" in node_keys


def test_supervisor_limits_configuration():
    """Kiểm tra giá trị cấu hình mặc định của tool và model call limits từ Settings."""
    from src.config import get_settings

    settings = get_settings()
    assert settings.supervisor_tool_call_limit == 20
    assert settings.supervisor_tool_call_thread_limit == 100
    assert settings.supervisor_model_call_limit == 20
    assert settings.supervisor_model_call_thread_limit == 100


def test_run_supervisor_fast_path_clarification(mock_analyst_user, tmp_path: Path):
    """Kiểm tra Fast-Path Gatekeeper trả về câu hỏi làm rõ khi phát hiện câu hỏi mơ hồ."""
    from src.models.analysis import AnalysisIntentDraft
    from src.models.artifacts import (
        InputPreflightEvaluation,
        PreflightDecision,
        PreflightDecisionType,
        SafetyCategory,
    )

    ambiguous_question = "Cho tôi xem một vài số liệu"
    clarification_q = "Bạn muốn xem số liệu doanh thu hay số lượng đơn hàng?"
    options = ["A. Doanh thu theo năm", "B. Số lượng đơn hàng theo quý"]
    decision_mock = PreflightDecision(
        decision=PreflightDecisionType.CLARIFICATION_REQUIRED,
        is_safe=True,
        safety_category="SAFE",
        needs_clarification=True,
        clarification_question=clarification_q,
        suggested_options=options,
        tier="tier2_llm",
        evaluation=InputPreflightEvaluation(
            is_safe=True,
            safety_category=SafetyCategory.SAFE,
            needs_clarification=True,
            clarification_reason="VAGUE_METRIC",
            clarification_question=clarification_q,
            suggested_options=options,
            intent_draft=AnalysisIntentDraft(missing_user_inputs=["metrics", "period"]),
        ),
        intent_draft=AnalysisIntentDraft(missing_user_inputs=["metrics", "period"]),
    )

    tracer = SessionTracer(session_id="sess_clarify_test", base_dir=tmp_path, enabled=True)

    with patch(
        "src.agents.supervisor.evaluate_input_preflight",
        return_value=decision_mock,
    ):
        result = run_supervisor(
            question=ambiguous_question,
            user_context=mock_analyst_user,
            tracer=tracer,
        )

        assert result["status"] == "CLARIFICATION_REQUIRED"
        assert result["is_ambiguous"] is True
        assert result["clarification_question"] == clarification_q
        assert len(result["suggested_options"]) == 2
        assert result["data"] is None

        # Kiểm tra SessionTracer đã ghi nhận artifact và summary
        trace_dir = tracer.get_trace_dir()
        assert trace_dir is not None
        assert (trace_dir / "01_clarification.json").exists()
        assert (trace_dir / "metadata.json").exists()


def test_run_supervisor_execution_flow(mock_analyst_user, fake_llm, tmp_path: Path):
    """Kiểm tra luồng thực thi run_supervisor đồng bộ với câu hỏi rõ ràng."""
    from src.models.analysis import (
        AnalysisIntentDraft,
        MetricDraft,
        PeriodDraft,
        SortDraft,
    )
    from src.models.artifacts import (
        InputPreflightEvaluation,
        PreflightDecision,
        PreflightDecisionType,
        QueryArtifact,
    )

    clear_question = "Top 5 phân khúc khách hàng có doanh thu thuần cao nhất năm 1995"
    draft = AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="net_revenue")],
        period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
        dimensions=["customer_segment"],
        sort=SortDraft(by="net_revenue", direction="desc"),
        top_n=5,
    )
    decision_mock = PreflightDecision(
        decision=PreflightDecisionType.ALLOWED,
        is_safe=True,
        safety_category="SAFE",
        needs_clarification=False,
        tier="tier2_llm",
        evaluation=InputPreflightEvaluation(
            is_safe=True,
            needs_clarification=False,
            intent_draft=draft,
        ),
        intent_draft=draft,
    )

    tracer = SessionTracer(session_id="sess_exec_test", base_dir=tmp_path, enabled=True)

    art_top5 = QueryArtifact(
        task_id="task_1",
        sql=(
            "SELECT c.c_mktsegment AS segment, SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN customer c ON o.o_custkey = c.c_custkey "
            "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
            "GROUP BY c.c_mktsegment ORDER BY net_revenue DESC LIMIT 5"
        ),
        status="SUCCESS",
        columns=["segment", "net_revenue"],
        data=[
            {"segment": "AUTOMOBILE", "net_revenue": "500.0000"},
            {"segment": "BUILDING", "net_revenue": "400.0000"},
            {"segment": "FURNITURE", "net_revenue": "300.0000"},
            {"segment": "HOUSEHOLD", "net_revenue": "200.0000"},
            {"segment": "MACHINERY", "net_revenue": "100.0000"},
        ],
        row_count=5,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"segment": {"type": "string"}, "net_revenue": {"type": "decimal"}},
    )

    # Mock agent invoke trả về messages kèm artifact đã đối soát hợp lệ
    mock_agent = MagicMock()
    mock_agent.invoke.return_value = {
        "messages": [
            MagicMock(content="Đã phân tích xong câu hỏi."),
            MagicMock(content="Doanh thu thuần: AUTOMOBILE cao nhất với 500.00 USD."),
        ],
        "artifacts": [art_top5],
    }

    with (
        patch(
            "src.agents.supervisor.evaluate_input_preflight",
            return_value=decision_mock,
        ),
        patch(
            "src.agents.supervisor.create_text2sql_supervisor",
            return_value=mock_agent,
        ),
    ):
        result = run_supervisor(
            question=clear_question,
            user_context=mock_analyst_user,
            tracer=tracer,
            agent=mock_agent,
        )

        assert result["status"] == "COMPLETED"
        assert result["question"] == clear_question
        assert result["session_id"] == mock_analyst_user.session_id
        assert len(result["messages"]) == 2

        # Kiểm tra SessionTracer đã lưu trace đầy đủ
        trace_dir = tracer.get_trace_dir()
        assert trace_dir is not None
        assert (trace_dir / "metadata.json").exists()


@pytest.mark.asyncio
async def test_arun_supervisor_execution_flow(
    mock_analyst_user, fake_llm, tmp_path: Path
):
    """Kiểm tra hàm bất đồng bộ arun_supervisor tương thích FastAPI endpoint."""
    from unittest.mock import AsyncMock

    from src.models.analysis import AnalysisIntentDraft, MetricDraft, PeriodDraft
    from src.models.artifacts import (
        InputPreflightEvaluation,
        PreflightDecision,
        PreflightDecisionType,
        QueryArtifact,
    )

    clear_question = "Tổng doanh thu năm 1995 là bao nhiêu?"
    draft = AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="net_revenue")],
        period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
    )
    decision_mock = PreflightDecision(
        decision=PreflightDecisionType.ALLOWED,
        is_safe=True,
        safety_category="SAFE",
        needs_clarification=False,
        tier="tier2_llm",
        evaluation=InputPreflightEvaluation(
            is_safe=True,
            needs_clarification=False,
            intent_draft=draft,
        ),
        intent_draft=draft,
    )

    tracer = SessionTracer(session_id="sess_async_test", base_dir=tmp_path, enabled=True)

    art_1995 = QueryArtifact(
        task_id="task_1",
        sql=(
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01'"
        ),
        status="SUCCESS",
        columns=["net_revenue"],
        data=[{"net_revenue": "15200000.0000"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"net_revenue": {"type": "decimal"}},
    )

    mock_agent = MagicMock()
    mock_agent.ainvoke = AsyncMock(
        return_value={
            "messages": [
                MagicMock(content="Doanh thu thuần năm 1995 đạt 15,200,000.00 USD."),
            ],
            "artifacts": [art_1995],
        }
    )

    with (
        patch(
            "src.agents.supervisor.evaluate_input_preflight",
            return_value=decision_mock,
        ),
        patch(
            "src.agents.supervisor.create_text2sql_supervisor",
            return_value=mock_agent,
        ),
    ):
        result = await arun_supervisor(
            question=clear_question,
            user_context=mock_analyst_user,
            tracer=tracer,
            agent=mock_agent,
        )

        assert result["status"] == "COMPLETED"
        assert result["session_id"] == mock_analyst_user.session_id
        trace_dir = tracer.get_trace_dir()
        assert trace_dir is not None
        assert (trace_dir / "metadata.json").exists()


def test_supervisor_invoke_with_mock_model(mock_analyst_user):
    """Kiểm tra đồ thị create_text2sql_supervisor thực thi invoke thành công qua DeepAgents harness."""
    from langchain_core.messages import HumanMessage

    class ToolAwareFakeChatModel(FakeListChatModel):
        def bind_tools(self, tools, **kwargs):
            return self

    fake_model = ToolAwareFakeChatModel(
        responses=["Tôi là Supervisor. Đã hoàn tất xử lý câu hỏi."]
    )
    subagents = get_supervisor_subagents(tier1_model=fake_model, tier2_model=fake_model)
    agent = create_text2sql_supervisor(
        model=fake_model,
        subagents=subagents,
    )
    from uuid import uuid4

    config = {"configurable": {"thread_id": f"test_thread_invoke_{uuid4().hex}"}}
    input_state = {"messages": [HumanMessage(content="Xin chào")]}
    output = agent.invoke(input_state, config=config, context=mock_analyst_user)

    assert "messages" in output
    assert len(output["messages"]) >= 2
    assert "Supervisor" in output["messages"][-1].content


def test_format_failed_query_fallback_response():
    """Kiểm tra phản hồi mẫu chuẩn mực khi truy vấn dữ liệu thất bại."""
    from src.agents.supervisor import format_failed_query_fallback_response

    res = format_failed_query_fallback_response(
        question="Có bao nhiêu khách hàng?",
        last_error_message="Table 'custome' does not exist",
    )
    assert "Có bao nhiêu khách hàng?" in res
    assert "Zero Hallucination" in res
    assert "Table 'custome' does not exist" in res
    assert "Gợi ý" in res


def test_verify_pipeline_execution_integrity():
    """Kiểm tra logic nhận diện truy vấn thất bại toàn bộ từ message history."""
    from langchain_core.messages import AIMessage

    from src.agents.supervisor import verify_pipeline_execution_integrity

    # Case 1: Không gọi control-pipeline
    msgs_no_call = [AIMessage(content="Chào bạn")]
    is_compromised, last_error = verify_pipeline_execution_integrity(msgs_no_call)
    assert is_compromised is False
    assert last_error is None

    # Case 2: Có gọi và có lần thành công
    msgs_success = [
        AIMessage(content="[control-pipeline] Truy vấn SQL THẤT BẠI: Syntax error"),
        AIMessage(
            content="[control-pipeline] Truy vấn SQL thực thi THÀNH CÔNG (1500 records)"
        ),
    ]
    is_compromised, last_error = verify_pipeline_execution_integrity(msgs_success)
    assert is_compromised is False

    # Case 3: Có gọi nhưng tất cả các lần đều thất bại
    msgs_all_fail = [
        AIMessage(
            content="[control-pipeline] Truy vấn SQL THẤT BẠI: Syntax error at or near 'Kiem'"
        ),
        AIMessage(content="[control-pipeline] Truy vấn SQL THẤT BẠI: Table not found"),
    ]
    is_compromised, last_error = verify_pipeline_execution_integrity(msgs_all_fail)
    assert is_compromised is True
    assert "Table not found" in last_error


def test_run_supervisor_failed_query_triggers_deterministic_fallback(
    mock_analyst_user, tmp_path: Path
):
    """Kiểm tra khi control-pipeline thất bại toàn bộ, Supervisor bắt buộc trả về EXECUTION_FAILED thay vì ảo tưởng số liệu."""
    from langchain_core.messages import AIMessage

    from src.agents.supervisor import run_supervisor
    from src.models.analysis import AnalysisIntentDraft, MetricDraft
    from src.models.artifacts import (
        InputPreflightEvaluation,
        PreflightDecision,
        PreflightDecisionType,
    )

    draft = AnalysisIntentDraft(
        metrics=[MetricDraft(expression="COUNT(DISTINCT customer.c_custkey)", label="Customer count")]
    )
    decision_mock = PreflightDecision(
        decision=PreflightDecisionType.ALLOWED,
        is_safe=True,
        safety_category="SAFE",
        needs_clarification=False,
        tier="tier2_llm",
        evaluation=InputPreflightEvaluation(
            is_safe=True,
            needs_clarification=False,
            intent_draft=draft,
        ),
        intent_draft=draft,
    )
    tracer = SessionTracer(session_id="sess_fallback_test", base_dir=tmp_path, enabled=True)

    # Mock output mà trong đó control-pipeline thất bại nhưng model lại sinh câu trả lời hallucinate "150,000"
    mock_agent = MagicMock()
    mock_agent.invoke.return_value = {
        "messages": [
            AIMessage(content="[control-pipeline] Truy vấn SQL THẤT BẠI: AST_ERROR"),
            AIMessage(
                content="Theo thống kê, có khoảng 150,000 khách hàng trong hệ thống."
            ),
        ]
    }

    with (
        patch(
            "src.agents.supervisor.evaluate_input_preflight",
            return_value=decision_mock,
        ),
        patch(
            "src.agents.supervisor.create_text2sql_supervisor",
            return_value=mock_agent,
        ),
    ):
        result = run_supervisor(
            question="Có bao nhiêu khách hàng?",
            user_context=mock_analyst_user,
            tracer=tracer,
            agent=mock_agent,
        )

        # Chốt chặn phải chặn đứng kết quả ảo tưởng
        assert result["status"] == "EXECUTION_FAILED"
        assert "150,000" not in result["final_answer"]
        assert "Zero Hallucination" in result["final_answer"]
        assert "AST_ERROR" in result["final_answer"]


def test_supervisor_delegates_to_consultation_subagent(mock_analyst_user):
    """Kiểm tra Pure Orchestrator Supervisor ủy quyền cho consultation-agent qua task() để trả lời câu hỏi catalog."""
    from langchain_core.messages import AIMessage, HumanMessage

    class TaskDelegationFakeChatModel(FakeListChatModel):
        call_count: int = 0

        def bind_tools(self, tools, **kwargs):
            return self

        def invoke(self, messages, **kwargs):
            self.call_count += 1
            if self.call_count == 1:
                # Lần 1: Supervisor gọi task(subagent_name="consultation-agent")
                return AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "task",
                            "args": {
                                "subagent_name": "consultation-agent",
                                "description": "Kiểm tra xem hệ thống có bảng customer không",
                            },
                            "id": "call_task_consult_1",
                        }
                    ],
                )
            # Lần 2: Nhận kết quả từ consultation-agent và trả lời người dùng
            return AIMessage(
                content="Hệ thống có bảng customer chứa thông tin khách hàng."
            )

    fake_model = TaskDelegationFakeChatModel(responses=[""])
    subagents = get_supervisor_subagents(tier1_model=fake_model, tier2_model=fake_model)
    from langgraph.checkpoint.memory import MemorySaver

    with patch("src.agents.supervisor.get_chat_model", return_value=fake_model):
        agent = create_text2sql_supervisor(
            model=fake_model,
            subagents=subagents,
            checkpointer=MemorySaver(),
        )

    config = {"configurable": {"thread_id": "test_thread_delegation_consult"}}
    input_state = {
        "messages": [HumanMessage(content="Hệ thống có bảng customer không?")]
    }
    output = agent.invoke(input_state, config=config, context=mock_analyst_user)

    assert "messages" in output
    final_content = output["messages"][-1].content
    assert "customer" in final_content


def test_build_supervisor_message_content_includes_canonical_scope_for_analytics() -> None:
    """Short follow-up mutations carry canonical scope to Supervisor without altering standalone/greetings."""
    from src.agents.supervisor import _build_supervisor_message_content

    ctx_dict = {
        "schema_version": 1,
        "context_id": "ctx_1234",
        "context_hash": "a" * 64,
        "reference_turn_id": "turn-prev-1",
        "original_question": "Đổi sang tháng 3/1995.",
        "metrics": [{"metric_id": "order_count", "definition_source": "catalog"}],
        "period": {
            "kind": "range",
            "start": "1995-03-01",
            "end_exclusive": "1995-04-01",
            "grain": "month",
        },
        "date_role": "order_date",
        "dimensions": ["customer.c_mktsegment"],
        "filters": [
            {"column": "customer.c_mktsegment", "operator": "eq", "value": "BUILDING"}
        ],
    }
    req_dicts = [
        {
            "requirement_id": "req_1",
            "objective_kind": "metric_value",
            "description": "Tính tổng số đơn hàng trong tháng 3/1995",
        }
    ]

    analytics_msg = _build_supervisor_message_content(
        "Đổi sang tháng 3/1995.",
        ctx_dict,
        req_dicts,
        "data_analysis",
        original_question="Đổi sang tháng 3/1995.",
    )
    assert "CANONICAL BACKEND ANALYSIS SCOPE" in analytics_msg
    assert "order_count" in analytics_msg
    assert "1995-03-01" in analytics_msg

    standalone_ctx = {**ctx_dict, "reference_turn_id": None}
    standalone_msg = _build_supervisor_message_content(
        "Doanh thu năm 1995",
        standalone_ctx,
        req_dicts,
        "data_analysis",
        original_question="Doanh thu năm 1995",
    )
    assert standalone_msg == "Doanh thu năm 1995"

    greeting_msg = _build_supervisor_message_content(
        "Xin chào",
        None,
        [],
        "greeting",
        original_question="Xin chào",
    )
    assert greeting_msg == "Xin chào"
