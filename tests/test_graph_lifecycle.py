from src.agents.control_pipeline.builder import (
    build_control_pipeline_graph,
    get_control_pipeline_graph_singleton,
    run_control_pipeline,
)
from src.agents.sql_generator import (
    get_sql_generator_agent_singleton,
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
