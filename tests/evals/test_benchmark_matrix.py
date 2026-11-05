"""Unit & Matrix tests for Benchmark Runner, Role Matrix (Admin vs Analyst), and Multi-step Scenarios.

Kiểm tra:
1. Ma trận phân quyền Role: Admin vs Analyst đối với các cột PII nhạy cảm (c_phone, c_address, c_acctbal).
2. Kịch bản phân tích đa bước (Multi-step Scenario) với xâu chuỗi bằng chứng (prior_artifacts) và tổng hợp phát hiện.
3. Tính toàn vẹn của báo cáo benchmark: smoke report (3 câu) và full baseline report (50 câu).
"""

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agents.analytics.response_synthesizer import ResponseSynthesizer
from src.agents.analytics.task_executor import aexecute_analysis_task
from src.agents.control_pipeline import (
    get_control_pipeline_graph_singleton,
    run_control_pipeline,
)
from src.models.artifacts import (
    AnalysisTask,
    ArtifactSpec,
    SynthesisDecision,
)
from src.models.rbac import UserContext, UserRole
from src.models.state import ControlPipelineOutput, SQLGenerationResult


def test_benchmark_reports_integrity():
    """Kiểm tra báo cáo benchmark smoke (3 câu) và full baseline (50 câu) tồn tại và đúng cấu trúc."""
    smoke_path = Path("evals/reports/benchmark_smoke_report.json")
    full_path = Path("evals/reports/benchmark_report.json")

    assert smoke_path.exists(), (
        "Smoke report evals/reports/benchmark_smoke_report.json phải tồn tại"
    )
    assert full_path.exists(), (
        "Full baseline report evals/reports/benchmark_report.json phải tồn tại"
    )

    with open(smoke_path, "r", encoding="utf-8") as f:
        smoke_data = json.load(f)
    assert smoke_data["total_queries"] == 3
    assert "vsr" in smoke_data
    assert "ex" in smoke_data
    assert len(smoke_data["details"]) == 3

    with open(full_path, "r", encoding="utf-8") as f:
        full_data = json.load(f)
    assert full_data["total_queries"] == 50
    assert "vsr" in full_data
    assert "ex" in full_data
    assert len(full_data["details"]) == 50


def test_role_matrix_admin_vs_analyst_pii_access():
    """Ma trận phân quyền: Admin có quyền truy vấn PII, Analyst bị chặn bởi Control Pipeline (BLOCKED_RBAC)."""
    admin_ctx = UserContext(
        user_id="admin_user",
        session_id="matrix_session_admin",
        role=UserRole.ADMIN,
    )
    analyst_ctx = UserContext(
        user_id="analyst_user",
        session_id="matrix_session_analyst",
        role=UserRole.ANALYST,
    )

    pii_sql = "SELECT c_name, c_phone, c_address FROM customer LIMIT 5;"
    non_pii_sql = "SELECT c_name, c_mktsegment FROM customer LIMIT 5;"

    graph = get_control_pipeline_graph_singleton()

    # 1. Truy vấn chứa PII với vai trò Analyst -> BỊ CHẶN (BLOCKED_RBAC)
    analyst_output: ControlPipelineOutput = run_control_pipeline(
        graph=graph,
        sql=pii_sql,
        user_context=analyst_ctx,
        session_id=analyst_ctx.session_id,
        question="Lấy số điện thoại và địa chỉ khách hàng",
    )
    assert analyst_output.get("is_valid") is False
    assert analyst_output.get("status") == "BLOCKED_RBAC"
    err_msg = analyst_output.get("error_message", "").lower()
    assert "c_phone" in err_msg or "c_address" in err_msg

    # 2. Truy vấn không chứa PII với vai trò Analyst -> ĐƯỢC PHÉP
    analyst_allowed_output: ControlPipelineOutput = run_control_pipeline(
        graph=graph,
        sql=non_pii_sql,
        user_context=analyst_ctx,
        session_id=analyst_ctx.session_id,
        question="Lấy phân khúc khách hàng",
    )
    assert analyst_allowed_output.get("is_valid") is True
    assert analyst_allowed_output.get("status") == "SUCCESS"

    # 3. Truy vấn chứa PII với vai trò Admin -> ĐƯỢC PHÉP
    admin_output: ControlPipelineOutput = run_control_pipeline(
        graph=graph,
        sql=pii_sql,
        user_context=admin_ctx,
        session_id=admin_ctx.session_id,
        question="Admin kiểm tra hồ sơ khách hàng",
    )
    assert admin_output.get("is_valid") is True
    assert admin_output.get("status") == "SUCCESS"


@pytest.mark.asyncio
async def test_benchmark_multi_step_scenario():
    """Kiểm tra kịch bản phân tích đa bước (multi-step): thực thi task 1, truyền context sang task 2 và tổng hợp."""
    admin_ctx = UserContext(
        user_id="lead_analyst",
        session_id="multi_step_session",
        role=UserRole.ADMIN,
    )

    task_1 = AnalysisTask(
        task_id="step_1_quarterly_rev",
        description="Tính tổng doanh thu theo quý năm 1995",
        status="PLANNED",
    )

    sql_1 = SQLGenerationResult(
        sql="SELECT 'Q1' AS quarter, 3800.0 AS total_rev;",
        dialect="duckdb",
        explanation="Doanh thu Q1 1995",
    )
    pipeline_output_1: ControlPipelineOutput = {
        "is_valid": True,
        "ast_valid": True,
        "rbac_valid": True,
        "cost_valid": True,
        "hitl_required": False,
        "data": [{"quarter": "Q1", "total_rev": 3800.0}],
        "columns": ["quarter", "total_rev"],
        "row_count": 1,
        "execution_time_ms": 10.0,
    }

    # Thực thi Task 1
    with (
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new_callable=AsyncMock,
            return_value=sql_1,
        ),
        patch(
            "src.agents.analytics.task_executor.run_control_pipeline",
            return_value=pipeline_output_1,
        ),
    ):
        artifact_1 = await aexecute_analysis_task(task=task_1, user_context=admin_ctx)
        assert artifact_1.status == "SUCCESS"
        assert artifact_1.row_count == 1

    task_2 = AnalysisTask(
        task_id="step_2_top_customer",
        description="Phân tích khách hàng đóng góp lớn nhất trong quý 1 năm 1995",
        status="PLANNED",
    )

    sql_2 = SQLGenerationResult(
        sql="SELECT c.c_name, 3800.0 AS customer_rev FROM customer c WHERE c.c_custkey = 1;",
        dialect="duckdb",
        explanation="Khách hàng số 1 trong Q1",
    )
    pipeline_output_2: ControlPipelineOutput = {
        "is_valid": True,
        "ast_valid": True,
        "rbac_valid": True,
        "cost_valid": True,
        "hitl_required": False,
        "data": [{"c_name": "Customer#000000001", "customer_rev": 3800.0}],
        "columns": ["c_name", "customer_rev"],
        "row_count": 1,
        "execution_time_ms": 12.0,
    }

    # Thực thi Task 2 có nhận prior_artifacts từ Task 1
    with (
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new_callable=AsyncMock,
            return_value=sql_2,
        ) as mock_gen_2,
        patch(
            "src.agents.analytics.task_executor.run_control_pipeline",
            return_value=pipeline_output_2,
        ),
    ):
        artifact_2 = await aexecute_analysis_task(
            task=task_2,
            user_context=admin_ctx,
            prior_artifacts=[artifact_1],
        )
        assert artifact_2.status == "SUCCESS"
        assert artifact_2.row_count == 1

        # Xác minh prompt task 2 nhận được thông tin ngữ cảnh từ task 1
        call_question = mock_gen_2.call_args[1]["question"]
        assert "step_1_quarterly_rev" in call_question
        assert "3800.0" in call_question

    # Tổng hợp bằng chứng từ cả 2 tasks thông qua ResponseSynthesizer với Mock Model
    mock_model = MagicMock()
    mock_structured = MagicMock()
    mock_decision = SynthesisDecision(
        direct_answer="Doanh thu Q1 năm 1995 đạt 3,800.0 USD với khách hàng số 1 là Customer#000000001.",
        detailed_insight=[
            "Q1 năm 1995 có tổng doanh thu 3,800.0 USD.",
            "Customer#000000001 đóng góp 100% doanh thu trong quý.",
        ],
        selected_artifacts=[
            ArtifactSpec(
                artifact_type="kpi",
                target_task_id="step_1_quarterly_rev",
                kpi_metric_column="total_rev",
                kpi_title="Tổng doanh thu Q1",
            )
        ],
    )
    mock_structured.ainvoke = AsyncMock(return_value=mock_decision)
    mock_model.with_structured_output.return_value = mock_structured

    synthesizer = ResponseSynthesizer(model=mock_model)
    response_pkg = await synthesizer.asynthesize(
        question="Phân tích doanh thu và khách hàng tiêu biểu Q1 năm 1995",
        artifacts=[artifact_1, artifact_2],
    )

    assert response_pkg.direct_answer.startswith("Doanh thu Q1")
    assert len(response_pkg.detailed_insight) == 2
    assert len(response_pkg.artifacts) >= 1
    # Kiểm tra kpi artifact được hydrate giá trị thực
    kpi_art = response_pkg.artifacts[0]
    assert kpi_art.value == 3800.0
