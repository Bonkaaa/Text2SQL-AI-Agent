from unittest.mock import AsyncMock, patch

import pytest
from langgraph.checkpoint.memory import MemorySaver

from src.agents.control_pipeline.builder import (
    build_control_pipeline_graph,
    get_control_pipeline_graph_singleton,
    run_control_pipeline,
)
from src.agents.sql_generator import (
    get_sql_generator_agent_singleton,
)
from src.agents.supervisor import (
    arun_supervisor,
    get_supervisor_agent_singleton,
    reset_supervisor_agent_singleton,
    set_shared_async_checkpointer,
)
from src.models.rbac import UserContext, UserRole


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
    reset_supervisor_agent_singleton()
    cp = MemorySaver()
    s1 = get_supervisor_agent_singleton(checkpointer=cp)
    s2 = get_supervisor_agent_singleton()
    assert s1 is s2, (
        "Supervisor singleton must return the exact same compiled graph instance"
    )
    reset_supervisor_agent_singleton()


@pytest.mark.asyncio
async def test_supervisor_shared_async_checkpointer_reuses_graph():
    """Test Phase 3: When shared async checkpointer is set, arun_supervisor reuses singleton graph."""
    reset_supervisor_agent_singleton()
    cp = MemorySaver()
    set_shared_async_checkpointer(cp)

    mock_analyst = UserContext(
        user_id="analyst_test",
        session_id="session_lifecycle_1",
        role=UserRole.ANALYST,
    )

    # Lần 1: Khởi tạo và invoke
    with patch("src.agents.supervisor.evaluate_input_preflight") as mock_preflight:
        from src.models.artifacts import PreflightDecision, PreflightDecisionType

        mock_preflight.return_value = PreflightDecision(
            decision=PreflightDecisionType.ALLOWED,
            is_safe=True,
            needs_clarification=False,
        )

        agent_instance = get_supervisor_agent_singleton()
        with patch.object(
            agent_instance, "ainvoke", new_callable=AsyncMock
        ) as mock_ainvoke:
            mock_ainvoke.return_value = {"messages": []}

            res1 = await arun_supervisor(
                question="Lấy doanh thu",
                user_context=mock_analyst,
                session_id="session_lifecycle_1",
            )
            assert res1 is not None

            # Lần 2: Invoke với session khác
            res2 = await arun_supervisor(
                question="Lấy khách hàng",
                user_context=mock_analyst,
                session_id="session_lifecycle_2",
            )
            assert res2 is not None

            # Đảm bảo graph instance vẫn là 1 và ainvoke được gọi 2 lần trên cùng 1 instance
            assert mock_ainvoke.await_count == 2
            assert get_supervisor_agent_singleton() is agent_instance

    reset_supervisor_agent_singleton()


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
    run_control_pipeline(sql=sql, user_context=user_context)
    run_control_pipeline(sql=sql, user_context=user_context)

    # build_control_pipeline_graph should NOT be called again
    assert build_call_count == initial_build_count, (
        f"build_control_pipeline_graph was called {build_call_count - initial_build_count} times, expected 0"
    )
