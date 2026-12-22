from collections.abc import Generator
from unittest.mock import AsyncMock, Mock, patch

import duckdb
import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langgraph.checkpoint.memory import MemorySaver

from src.agents.control_pipeline.builder import (
    build_control_pipeline_graph,
    get_control_pipeline_graph_singleton,
    run_control_pipeline,
)
from src.agents.sql_generator import (
    get_sql_generator_agent_singleton,
    reset_sql_generator_agent_singleton,
)
from src.agents.supervisor import (
    arun_supervisor,
    get_shared_async_checkpointer,
    get_supervisor_agent_singleton,
    reset_supervisor_agent_singleton,
    set_shared_async_checkpointer,
)
from src.models.rbac import UserContext, UserRole
from src.utils.db_connector import DuckDBConnector


@pytest.fixture(autouse=True)
def offline_graph_resources(
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[None, None, None]:
    """Exercise real graphs with only memory storage and an offline chat model."""
    model = FakeListChatModel(responses=["offline"])
    for target in (
        "src.agents.supervisor.get_chat_model",
        "src.agents.sql_generator.get_chat_model",
    ):
        monkeypatch.setattr(target, Mock(return_value=model))

    conn = duckdb.connect(":memory:")
    monkeypatch.setattr(
        "src.agents.control_pipeline.nodes.get_duckdb_connector",
        Mock(return_value=DuckDBConnector(connection=conn)),
    )
    monkeypatch.setattr("src.agents.control_pipeline.nodes.log_audit_event", Mock())
    monkeypatch.setattr("src.agents.supervisor._safe_current_source_identity", lambda: None)
    forbidden_io = Mock(side_effect=AssertionError("Configured resources are forbidden"))
    for target in (
        "sqlite3.connect",
        "duckdb.connect",
        "src.agents.supervisor.get_default_checkpointer",
        "src.utils.db_connector.get_duckdb_connector",
        "src.utils.tpch_seeder.seed_tpch_data",
        "src.database.session.get_engine",
        "src.services.llm_service.init_chat_model",
    ):
        monkeypatch.setattr(target, forbidden_io)
    reset_sql_generator_agent_singleton()
    reset_supervisor_agent_singleton()
    set_shared_async_checkpointer(MemorySaver())
    try:
        yield
    finally:
        reset_supervisor_agent_singleton()
        reset_sql_generator_agent_singleton()
        conn.close()
        forbidden_io.assert_not_called()


def test_control_pipeline_singleton_reuse():
    """Test Phase 2: get_control_pipeline_graph_singleton must return the same instance."""
    g1 = get_control_pipeline_graph_singleton()
    g2 = get_control_pipeline_graph_singleton()
    assert g1 is g2, "Singleton must return the exact same compiled graph instance"


def test_sql_generator_agent_singleton_reuse():
    """Test Phase 2: get_sql_generator_agent_singleton must return the same instance."""
    a1 = get_sql_generator_agent_singleton()
    a2 = get_sql_generator_agent_singleton()
    assert a1 is a2, "Singleton must return the exact same compiled agent instance"


def test_supervisor_agent_singleton_reuse():
    """Test Phase 3: get_supervisor_agent_singleton must return the same compiled graph instance."""
    s1 = get_supervisor_agent_singleton()
    s2 = get_supervisor_agent_singleton()
    assert s1 is s2, (
        "Supervisor singleton must return the exact same compiled graph instance"
    )
    assert s1.checkpointer is get_shared_async_checkpointer()


@pytest.mark.asyncio
async def test_supervisor_requests_use_shared_async_checkpointer():
    """Per-request graphs use the same checkpoint store without sharing turn state."""
    from types import SimpleNamespace

    from src.models.analysis import AnalysisIntentDraft, MetricDraft, PeriodDraft
    from src.models.artifacts import PreflightDecision, PreflightDecisionType

    cp = MemorySaver()
    set_shared_async_checkpointer(cp)
    user = UserContext(
        user_id="analyst_test",
        session_id="session_lifecycle_1",
        role=UserRole.ANALYST,
    )
    graphs = [
        SimpleNamespace(ainvoke=AsyncMock(return_value={"messages": []}))
        for _ in range(2)
    ]
    with (
        patch("src.agents.supervisor.evaluate_input_preflight") as preflight,
        patch("src.agents.supervisor.create_text2sql_supervisor", side_effect=graphs) as create,
    ):
        preflight.return_value = PreflightDecision(
            decision=PreflightDecisionType.ALLOWED,
            is_safe=True,
            needs_clarification=False,
            intent_draft=AnalysisIntentDraft(
                scope_action="reset",
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=PeriodDraft(kind="all_available"),
            ),
        )
        for session_id in ("session_lifecycle_1", "session_lifecycle_2"):
            result = await arun_supervisor(
                question="Lấy doanh thu",
                user_context=user,
                session_id=session_id,
                tracer=Mock(),
            )
            assert result["status"] == "PARTIAL"
        assert create.call_count == 2
        assert all(call.kwargs["checkpointer"] is cp for call in create.call_args_list)
        for graph in graphs:
            graph.ainvoke.assert_awaited_once()


def test_run_control_pipeline_default_uses_singleton(monkeypatch):
    """Test Phase 2: run_control_pipeline should reuse singleton, not call build_control_pipeline_graph."""
    build_call_count = 0
    orig_build = build_control_pipeline_graph

    def counting_build(*args, **kwargs):
        nonlocal build_call_count
        build_call_count += 1
        return orig_build(*args, **kwargs)

    monkeypatch.setattr(
        "src.agents.control_pipeline.builder.build_control_pipeline_graph",
        counting_build,
    )

    user_context = UserContext(
        user_id="test_user",
        session_id="test_session",
        role=UserRole.ADMIN,
    )
    sql = "SELECT 1"

    # Ensure singleton is initialized first
    get_control_pipeline_graph_singleton()
    initial_build_count = build_call_count

    # Execute pipeline twice without passing graph
    result1 = run_control_pipeline(sql=sql, user_context=user_context)
    result2 = run_control_pipeline(sql=sql, user_context=user_context)
    assert result1["status"] == result2["status"] == "SUCCESS"

    # build_control_pipeline_graph should NOT be called again
    assert build_call_count == initial_build_count, (
        f"build_control_pipeline_graph was called {build_call_count - initial_build_count} times, expected 0"
    )
