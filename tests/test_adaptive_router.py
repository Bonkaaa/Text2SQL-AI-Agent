from unittest.mock import AsyncMock, patch

import pytest

from src.agents.analytics.graph import (
    build_analytics_graph,
    classify_analysis_mode,
)
from src.models.artifacts import QueryArtifact, ResponsePackage, TableArtifact
from src.models.rbac import UserContext, UserRole
from src.models.state import AnalyticsState


def test_classify_analysis_mode_direct():
    """Single-goal analytical questions should classify as DIRECT."""
    q1 = "Top 10 khách hàng có doanh thu cao nhất năm 1995"
    assert classify_analysis_mode(q1) == "DIRECT"

    q2 = "Tổng doanh thu theo từng quốc gia trong năm 1994"
    assert classify_analysis_mode(q2) == "DIRECT"

    q3 = "Khách hàng nào có số dư tài khoản lớn nhất?"
    assert classify_analysis_mode(q3) == "DIRECT"

    # English query
    q4 = "Show top 5 customers by revenue in 1995"
    assert classify_analysis_mode(q4) == "DIRECT"


def test_classify_analysis_mode_multistep():
    """Investigative or multi-part analytical questions should classify as MULTI_STEP."""
    q1 = "Tại sao doanh thu khu vực Asia giảm và nhà cung cấp nào đóng góp vào sự sụt giảm đó?"
    assert classify_analysis_mode(q1) == "MULTI_STEP"

    q2 = "Phân tích nguyên nhân đơn hàng bị giao trễ và tác động đến doanh thu"
    assert classify_analysis_mode(q2) == "MULTI_STEP"

    q3 = "So sánh xu hướng doanh thu qua các năm, đồng thời tìm ra 5 sản phẩm bán chậm nhất"
    assert classify_analysis_mode(q3) == "MULTI_STEP"

    # English queries (M1)
    q4 = "Why did Asia revenue decline and which suppliers contributed?"
    assert classify_analysis_mode(q4) == "MULTI_STEP"

    q5 = "Investigate shipping delays as well as customer satisfaction"
    assert classify_analysis_mode(q5) == "MULTI_STEP"


@pytest.mark.asyncio
async def test_analytics_graph_direct_bypasses_planner_and_evidence(monkeypatch):
    """When analysis_mode is DIRECT, graph should skip planner and evidence nodes."""
    graph = build_analytics_graph()

    user_context = UserContext(
        user_id="test_analyst",
        session_id="test_direct_flow",
        role=UserRole.ADMIN,
    )

    # Question classified as DIRECT
    input_state: AnalyticsState = {
        "question": "Top 5 khách hàng năm 1995",
        "user_context": user_context,
        "session_id": "test_direct_flow",
        "artifacts": [],
    }

    mock_artifact = QueryArtifact(
        task_id="task_1",
        sql="SELECT c_name FROM customer LIMIT 5",
        dialect="duckdb",
        explanation="Direct fast-path query",
        tables_used=["customer"],
        columns_used=["c_name"],
        status="SUCCESS",
        data=[{"c_name": "Customer#001"}],
        columns=["c_name"],
        row_count=1,
        execution_time_ms=5.0,
    )

    mock_response_pkg = ResponsePackage(
        session_id="test_direct_flow",
        direct_answer="Top 5 khách hàng năm 1995.",
        detailed_insight=["Nhận định trực tiếp."],
        artifacts=[
            TableArtifact(
                title="Bảng kết quả",
                columns=["c_name"],
                rows=[{"c_name": "Customer#001"}],
                total_row_count=1,
            )
        ],
    )

    with (
        patch(
            "src.agents.analytics.nodes.aexecute_analysis_task",
            new_callable=AsyncMock,
            return_value=mock_artifact,
        ),
        patch(
            "src.agents.analytics.nodes.ResponseSynthesizer.synthesize",
            new_callable=AsyncMock,
            return_value=mock_response_pkg,
        ),
    ):
        output = await graph.ainvoke(input_state)

    assert output is not None
    assert output.get("analysis_mode") == "DIRECT"
    assert output.get("plan") is not None
    assert len(output.get("plan").tasks) == 1
    # Evidence analyzer should NOT have added new tasks
    assert output.get("plan").tasks[0].task_id == "task_1"
    assert len(output.get("artifacts", [])) == 1
