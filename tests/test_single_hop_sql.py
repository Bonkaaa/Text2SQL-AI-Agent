from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agents.analytics.task_executor import aexecute_analysis_task
from src.agents.sql_generator import agenerate_sql_direct
from src.models.artifacts import AnalysisTask
from src.models.rbac import UserContext, UserRole
from src.models.state import ControlPipelineOutput, SQLGenerationResult


@pytest.fixture
def sample_user_context() -> UserContext:
    return UserContext(
        user_id="test_analyst",
        session_id="test_session_single_hop",
        role=UserRole.ANALYST,
    )


@pytest.mark.asyncio
async def test_agenerate_sql_direct_structured_output():
    """Verify agenerate_sql_direct uses with_structured_output without calling tools."""
    mock_llm = MagicMock()
    mock_structured = AsyncMock()
    expected_result = SQLGenerationResult(
        sql="SELECT c_name FROM customer LIMIT 5",
        dialect="duckdb",
        explanation="Direct fast-path query",
        tables=["customer"],
        columns=["c_name"],
    )
    mock_structured.ainvoke.return_value = expected_result
    mock_llm.with_structured_output.return_value = mock_structured

    result = await agenerate_sql_direct(
        question="Lấy 5 khách hàng",
        schema_context="Bảng customer",
        llm=mock_llm,
    )

    assert result.sql == "SELECT c_name FROM customer LIMIT 5"
    assert result.dialect == "duckdb"
    assert mock_llm.with_structured_output.called
    assert mock_structured.ainvoke.called

    call_messages = mock_structured.ainvoke.call_args[0][0]
    assert any(
        "Direct SQL Generator Subagent" in getattr(m, "content", "")
        for m in call_messages
    )
    assert any(
        "Tuyệt đối KHÔNG gọi tool" in getattr(m, "content", "") for m in call_messages
    )


@pytest.mark.asyncio
async def test_task_executor_calls_agenerate_sql_direct_on_first_attempt(
    sample_user_context,
):
    """Verify task executor uses fast-path agenerate_sql_direct on attempt 0."""
    task = AnalysisTask(
        task_id="task_direct",
        description="Top 5 khách hàng năm 1995",
        status="PLANNED",
    )

    mock_direct_result = SQLGenerationResult(
        sql="SELECT c_name FROM customer LIMIT 5",
        dialect="duckdb",
        explanation="Direct query",
    )

    mock_pipeline_output: ControlPipelineOutput = {
        "is_valid": True,
        "ast_valid": True,
        "rbac_valid": True,
        "cost_valid": True,
        "hitl_required": False,
        "data": [{"c_name": "Cust#1"}],
        "columns": ["c_name"],
        "row_count": 1,
        "execution_time_ms": 5.0,
        "tables_used": ["customer"],
        "columns_used": ["c_name"],
    }

    with (
        patch(
            "src.agents.analytics.task_executor.agenerate_sql_direct",
            new_callable=AsyncMock,
            return_value=mock_direct_result,
        ) as mock_direct,
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new_callable=AsyncMock,
        ) as mock_deep,
        patch(
            "src.agents.analytics.task_executor.run_control_pipeline",
            return_value=mock_pipeline_output,
        ),
    ):
        artifact = await aexecute_analysis_task(
            task=task,
            user_context=sample_user_context,
            mode="DIRECT",
        )

        assert artifact.status == "SUCCESS"
        assert mock_direct.await_count == 1
        assert mock_deep.await_count == 0


@pytest.mark.asyncio
async def test_task_executor_falls_back_to_deepagent_on_retry(sample_user_context):
    """Verify that if direct path fails DB execution, self-correction uses agenerate_sql (DeepAgent)."""
    task = AnalysisTask(
        task_id="task_retry",
        description="Tính doanh thu theo khách hàng",
        status="PLANNED",
    )

    # Attempt 0: direct result fails at control pipeline
    sql_fail = SQLGenerationResult(
        sql="SELECT c_name, invalid_col FROM customer",
        dialect="duckdb",
        explanation="Query direct lỗi",
    )
    fail_pipe: ControlPipelineOutput = {
        "is_valid": False,
        "ast_valid": True,
        "rbac_valid": True,
        "cost_valid": True,
        "hitl_required": False,
        "error_type": "DATABASE_EXECUTION_ERROR",
        "error_message": "Column invalid_col does not exist",
        "actionable_feedback": "Sửa invalid_col thành c_acctbal",
    }

    # Attempt 1: DeepAgent fixes query
    sql_success = SQLGenerationResult(
        sql="SELECT c_name, c_acctbal FROM customer",
        dialect="duckdb",
        explanation="Query sửa đúng qua DeepAgent",
    )
    success_pipe: ControlPipelineOutput = {
        "is_valid": True,
        "ast_valid": True,
        "rbac_valid": True,
        "cost_valid": True,
        "hitl_required": False,
        "data": [{"c_name": "Cust#1", "c_acctbal": 100.0}],
        "columns": ["c_name", "c_acctbal"],
        "row_count": 1,
        "execution_time_ms": 10.0,
        "tables_used": ["customer"],
        "columns_used": ["c_name", "c_acctbal"],
    }

    with (
        patch(
            "src.agents.analytics.task_executor.agenerate_sql_direct",
            new_callable=AsyncMock,
            return_value=sql_fail,
        ) as mock_direct,
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new_callable=AsyncMock,
            return_value=sql_success,
        ) as mock_deep,
        patch(
            "src.agents.analytics.task_executor.run_control_pipeline",
            side_effect=[fail_pipe, success_pipe],
        ),
    ):
        artifact = await aexecute_analysis_task(
            task=task,
            user_context=sample_user_context,
            mode="DIRECT",
        )

        assert artifact.status == "SUCCESS"
        assert mock_direct.await_count == 1
        assert mock_deep.await_count == 1
