"""Unit & Matrix tests for Benchmark Runner, Role Matrix (Admin vs Analyst), and Multi-step Scenarios.

Kiểm tra:
1. Ma trận phân quyền Role: Admin vs Analyst đối với các cột PII nhạy cảm (c_phone, c_address, c_acctbal).
2. Kịch bản phân tích đa bước (Multi-step Scenario) với xâu chuỗi bằng chứng (prior_artifacts) và tổng hợp phát hiện.
3. Tính toàn vẹn của báo cáo benchmark: smoke report (3 câu) và full baseline report (50 câu).
"""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from importlib import import_module
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agents.analytics.response_synthesizer import ResponseSynthesizer
from src.agents.analytics.task_executor import aexecute_analysis_task
from src.agents.control_pipeline import (
    build_control_pipeline_graph,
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
    assert smoke_data.get("benchmark_mode") == "baseline_ground_truth_verification"
    assert smoke_data.get("execution_engine") == "duckdb_in_process"
    assert "TPC-H" in smoke_data.get("database", "")
    assert len(smoke_data["details"]) == 3

    with open(full_path, "r", encoding="utf-8") as f:
        full_data = json.load(f)
    assert full_data["total_queries"] == 50
    assert "vsr" in full_data
    assert "ex" in full_data
    assert full_data.get("benchmark_mode") == "baseline_ground_truth_verification"
    assert full_data.get("execution_engine") == "duckdb_in_process"
    assert "TPC-H" in full_data.get("database", "")
    assert len(full_data["details"]) == 50


def test_role_matrix_admin_vs_analyst_pii_access(
    shared_tpch_connector, temp_audit_logger
):
    """Ma trận phân quyền: Admin có quyền truy vấn PII, Analyst bị chặn bởi Control Pipeline (BLOCKED_RBAC).

    Sử dụng in-memory TPC-H connector và cô lập audit logger + diagnostic LLM để không gọi dịch vụ bên ngoài.
    """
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

    with patch(
        "src.agents.control_pipeline.diagnostic.get_diagnostic_llm",
        return_value=None,
    ) as mock_get_llm:
        graph = build_control_pipeline_graph(
            db_connector=shared_tpch_connector,
            audit_logger=temp_audit_logger,
            diagnostic_llm=None,
        )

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
        assert len(analyst_allowed_output.get("data") or []) > 0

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
        assert len(admin_output.get("data") or []) > 0

    # Xác nhận diagnostic LLM bị mock chặn (trả về None) và audit log được ghi vào temp_audit_logger
    mock_get_llm.assert_not_called()
    logged_events = temp_audit_logger.get_logs(limit=10)
    assert len(logged_events) == 3
    assert any(e.status == "BLOCKED_RBAC" for e in logged_events)
    assert any(e.status == "SUCCESS" and e.role == "Admin" for e in logged_events)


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


@pytest.mark.asyncio
async def test_role_matrix_api_endpoint_ask_admin_vs_analyst(api_headers):
    """Kiểm tra Endpoint /api/v1/query/ask: Analyst truy vấn PII bị chặn (BLOCKED_RBAC / FAILED), Admin thành công."""
    import uuid

    from httpx import ASGITransport, AsyncClient

    from src.api.main import app

    analyst_session_id = f"sess_analyst_pii_{uuid.uuid4().hex[:8]}"
    admin_session_id = f"sess_admin_pii_{uuid.uuid4().hex[:8]}"

    analyst_result = {
        "status": "FAILED",
        "question": "Lấy số điện thoại và địa chỉ khách hàng",
        "session_id": analyst_session_id,
        "is_ambiguous": False,
        "final_answer": "Truy vấn bị từ chối do vi phạm chính sách bảo mật RBAC: Cột PII 'c_phone', 'c_address' không thể truy cập bởi vai trò Analyst.",
        "sql": "SELECT c_name, c_phone, c_address FROM customer LIMIT 5",
        "data": None,
        "columns": None,
        "recharts_config": None,
        "execution_time_ms": 25.0,
    }

    admin_result = {
        "status": "COMPLETED",
        "question": "Lấy số điện thoại và địa chỉ khách hàng",
        "session_id": admin_session_id,
        "is_ambiguous": False,
        "final_answer": "Dưới đây là danh sách khách hàng kèm số điện thoại và địa chỉ.",
        "sql": "SELECT c_name, c_phone, c_address FROM customer LIMIT 5",
        "data": [
            {
                "c_name": "Customer#000000001",
                "c_phone": "25-989-741-2988",
                "c_address": "IVhzIAADy DIFa",
            }
        ],
        "columns": ["c_name", "c_phone", "c_address"],
        "recharts_config": None,
        "execution_time_ms": 30.0,
    }

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        with patch(
            "src.api.routes.query.arun_supervisor", new_callable=AsyncMock
        ) as mock_supervisor:
            # 1. Analyst gửi yêu cầu truy vấn PII
            mock_supervisor.return_value = analyst_result
            headers = await api_headers("Analyst")
            created = await client.post(
                "/api/v1/conversations", headers=headers, json={}
            )
            analyst_res = await client.post(
                "/api/v1/query/ask",
                json={
                    "question": "Lấy số điện thoại và địa chỉ khách hàng",
                    "session_id": created.json()["id"],
                    "turn_id": str(uuid.uuid4()),
                },
                headers=headers,
            )
            assert analyst_res.status_code == 200
            analyst_data = analyst_res.json()
            assert analyst_data["status"] == "ERROR"
            from src.utils.response_projection import RESTRICTED_PROJECTION_MESSAGE

            assert analyst_data["final_answer"] == RESTRICTED_PROJECTION_MESSAGE
            assert analyst_data["sql"] is None
            assert analyst_data["data"] is None
            assert analyst_data["metadata"]["projection_restricted"] is True

            # 2. Admin gửi yêu cầu truy vấn PII
            mock_supervisor.return_value = admin_result
            headers = await api_headers("Admin")
            created = await client.post(
                "/api/v1/conversations", headers=headers, json={}
            )
            admin_res = await client.post(
                "/api/v1/query/ask",
                json={
                    "question": "Lấy số điện thoại và địa chỉ khách hàng",
                    "session_id": created.json()["id"],
                    "turn_id": str(uuid.uuid4()),
                    "role": "Admin",
                },
                headers=headers,
            )
            assert admin_res.status_code == 200
            admin_data = admin_res.json()
            assert admin_data["status"] == "COMPLETED"
            assert admin_data["data"] is not None
            assert len(admin_data["data"]) == 1
            assert "c_phone" in admin_data["columns"]


@pytest.mark.asyncio
async def test_benchmark_multi_step_e2e_pipeline(shared_tpch_connector):
    """Đánh giá End-to-End multi-step pipeline không mock data:

    Thực thi 2 tasks phân tích thực tế trên DuckDB TPC-H SF=0.01 (8 bảng in-memory),
    xâu chuỗi bằng chứng (prior_artifacts) và tổng hợp kết quả chính xác theo dữ liệu thật.
    """
    admin_ctx = UserContext(
        user_id="e2e_analyst",
        session_id="multi_step_e2e_session",
        role=UserRole.ADMIN,
    )

    # Task 1: Phân tích số lượng quốc gia theo từng Region trong TPC-H
    task_1 = AnalysisTask(
        task_id="step_1_region_nations",
        description="Đếm số lượng quốc gia theo từng khu vực",
        status="PLANNED",
    )
    sql_1 = SQLGenerationResult(
        sql="SELECT r.r_name, count(n.n_nationkey) AS nation_count FROM region r JOIN nation n ON r.r_regionkey = n.n_regionkey GROUP BY r.r_name ORDER BY r.r_name;",
        dialect="duckdb",
        explanation="Thống kê số lượng quốc gia theo khu vực",
    )

    # Chạy Task 1 qua Task Executor thật trên DuckDB fixture (chỉ mock bước LLM sinh SQL)
    with (
        patch(
            "src.agents.control_pipeline.nodes.get_duckdb_connector",
            return_value=shared_tpch_connector,
        ),
        patch(
            "src.utils.db_connector.get_duckdb_connector",
            return_value=shared_tpch_connector,
        ),
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new_callable=AsyncMock,
            return_value=sql_1,
        ),
    ):
        artifact_1 = await aexecute_analysis_task(task=task_1, user_context=admin_ctx)

    assert artifact_1.status == "SUCCESS"
    assert artifact_1.row_count == 5
    # Kiểm tra dữ liệu thực từ DuckDB TPC-H: 5 khu vực, mỗi khu vực có đúng 5 quốc gia
    region_counts = {row["r_name"]: row["nation_count"] for row in artifact_1.data}
    assert region_counts["ASIA"] == 5
    assert region_counts["EUROPE"] == 5
    assert region_counts["AMERICA"] == 5

    # Task 2: Dựa trên kết quả Task 1, đào sâu vào các quốc gia thuộc khu vực ASIA
    task_2 = AnalysisTask(
        task_id="step_2_asia_nations",
        description="Lấy danh sách chi tiết các quốc gia thuộc khu vực ASIA",
        status="PLANNED",
    )
    sql_2 = SQLGenerationResult(
        sql="SELECT n.n_name FROM nation n JOIN region r ON n.n_regionkey = r.r_regionkey WHERE r.r_name = 'ASIA' ORDER BY n.n_name;",
        dialect="duckdb",
        explanation="Danh sách quốc gia thuộc ASIA",
    )

    with (
        patch(
            "src.agents.control_pipeline.nodes.get_duckdb_connector",
            return_value=shared_tpch_connector,
        ),
        patch(
            "src.utils.db_connector.get_duckdb_connector",
            return_value=shared_tpch_connector,
        ),
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new_callable=AsyncMock,
            return_value=sql_2,
        ) as mock_gen_2,
    ):
        artifact_2 = await aexecute_analysis_task(
            task=task_2,
            user_context=admin_ctx,
            prior_artifacts=[artifact_1],
        )

    assert artifact_2.status == "SUCCESS"
    assert artifact_2.row_count == 5
    asia_nation_names = [row["n_name"] for row in artifact_2.data]
    assert "VIETNAM" in asia_nation_names
    assert "CHINA" in asia_nation_names
    assert "JAPAN" in asia_nation_names

    # Xác minh prompt sinh SQL của task 2 chứa ngữ cảnh từ artifact của task 1
    call_q = mock_gen_2.call_args[1]["question"]
    assert "step_1_region_nations" in call_q

    # Tổng hợp bằng chứng: ResponseSynthesizer với structured output
    mock_model = MagicMock()
    mock_structured = MagicMock()
    mock_decision = SynthesisDecision(
        direct_answer="Khu vực ASIA có 5 quốc gia bao gồm: CHINA, INDIA, INDONESIA, JAPAN, VIETNAM.",
        detailed_insight=[
            "Mỗi khu vực trong TPC-H có 5 quốc gia trực thuộc.",
            "Các quốc gia châu Á là trọng điểm mở rộng kinh doanh.",
        ],
        selected_artifacts=[
            ArtifactSpec(
                artifact_type="table",
                target_task_id="step_2_asia_nations",
                chart_title="Danh sách quốc gia ASIA",
            )
        ],
    )
    mock_structured.ainvoke = AsyncMock(return_value=mock_decision)
    mock_model.with_structured_output.return_value = mock_structured

    synthesizer = ResponseSynthesizer(model=mock_model)
    response_pkg = await synthesizer.asynthesize(
        question="Tổng hợp cơ cấu quốc gia theo khu vực và chi tiết khu vực ASIA",
        artifacts=[artifact_1, artifact_2],
    )

    assert "ASIA có 5 quốc gia" in response_pkg.direct_answer
    assert len(response_pkg.artifacts) >= 1
    table_art = response_pkg.artifacts[0]
    assert len(table_art.rows) == 5
    assert any(row["n_name"] == "VIETNAM" for row in table_art.rows)


@pytest.mark.asyncio
async def test_benchmark_runner_mock_mode_and_provenance(tmp_path: Path):
    """Kiểm tra benchmark_runner ở mock mode sinh ra đúng benchmark_mode và database provenance động (ISSUE-10 & ISSUE-11)."""
    import duckdb

    from evals.benchmark_runner import run_benchmark
    from src.utils.tpch_seeder import seed_tpch_data

    # 1. Chạy với TPC-H SF=0.01
    db_file = tmp_path / "tpch_temp.duckdb"
    conn = seed_tpch_data(db_path=str(db_file), scale_factor=0.01)
    conn.close()

    output_file = tmp_path / "mock_report.json"
    summary = await run_benchmark(
        dataset_path="evals/datasets/benchmark_vi.json",
        limit=2,
        output_path=str(output_file),
        db_path=str(db_file),
        mock=True,
    )

    assert summary.benchmark_mode == "baseline_ground_truth_verification"
    assert "TPC-H SF=0.01" in summary.database
    assert "8 tables" in summary.database
    assert str(db_file) in summary.database

    data = json.loads(output_file.read_text(encoding="utf-8"))
    assert data["benchmark_mode"] == "baseline_ground_truth_verification"
    assert "TPC-H SF=0.01" in data["database"]

    # 2. Chạy với custom schema (non-TPC-H)
    custom_db = tmp_path / "custom.duckdb"
    con_custom = duckdb.connect(str(custom_db))
    con_custom.execute("CREATE TABLE custom_products (id INT, name VARCHAR);")
    con_custom.close()

    summary_custom = await run_benchmark(
        dataset_path="evals/datasets/benchmark_vi.json",
        limit=1,
        output_path=str(tmp_path / "custom_report.json"),
        db_path=str(custom_db),
        mock=True,
    )
    assert "TPC-H" not in summary_custom.database
    assert "custom_products" in summary_custom.database


@pytest.mark.parametrize("failure", ["none", "interrupt", "request", "shutdown"])
def test_component8_fallback_suite_lifecycle(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    failure: str,
) -> None:
    import httpx
    from fastapi import FastAPI
    from starlette.testclient import TestClient

    from src.api import main as api_main

    cli = import_module("scripts.test_components.01_test_api_endpoints")
    events: list[str] = []

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        events.append("startup")
        try:
            yield
        finally:
            events.append("shutdown")
            if failure == "shutdown":
                raise RuntimeError("offline shutdown failure")

    app = FastAPI(lifespan=lifespan)
    client = TestClient(app)
    monkeypatch.setenv("QUERYPILOT_TEST_BEARER", "offline-test-token")

    def post(url: str, *, json: dict[str, str]) -> httpx.Response:
        if url == "/api/v1/conversations":
            return httpx.Response(201, json={"id": "offline-chat"}, request=httpx.Request("POST", "http://test" + url))
        if failure == "interrupt":
            raise KeyboardInterrupt("offline interrupt")
        if failure == "request":
            raise RuntimeError("offline request failure")
        if json["question"] == "DROP TABLE customer":
            return httpx.Response(
                200, json={"status": "SECURITY_BLOCKED", "is_safe": False}, request=httpx.Request("POST", "http://test" + url)
            )
        return httpx.Response(200, json={"status": "COMPLETED", "data": [{"n": 1}]}, request=httpx.Request("POST", "http://test" + url))

    monkeypatch.setattr(api_main, "app", app)
    monkeypatch.setattr(cli, "check_server_alive", lambda _: False)
    monkeypatch.setattr("starlette.testclient.TestClient", lambda _, **kwargs: client)
    monkeypatch.setattr(
        client,
        "get",
        MagicMock(
            return_value=httpx.Response(
                200, json={"status": "healthy", "total_queries": 0},
                request=httpx.Request("GET", "http://test/health"),
            )
        ),
    )
    monkeypatch.setattr(client, "post", post)

    try:
        if failure == "interrupt":
            with pytest.raises(KeyboardInterrupt, match="offline interrupt"):
                cli.run_automated_suite()
        elif failure == "shutdown":
            with pytest.raises(RuntimeError, match="offline shutdown failure"):
                cli.run_automated_suite()
            assert "5/5" not in capsys.readouterr().out
        else:
            assert cli.run_automated_suite() == (3 if failure == "request" else 0)
        assert events == ["startup", "shutdown"]
        assert client.portal is None
        assert client.task.done()
    finally:
        # Also clean up when a regression leaves the manually entered client open.
        if client.portal is not None:
            client.__exit__(None, None, None)
        client.close()


@pytest.mark.parametrize("failure", ["none", "interrupt", "request", "close"])
def test_component8_live_suite_closes_client(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    failure: str,
) -> None:
    import httpx

    cli = import_module("scripts.test_components.01_test_api_endpoints")
    monkeypatch.setenv("QUERYPILOT_TEST_BEARER", "offline-test-token")

    def respond(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/health":
            return httpx.Response(200, json={"status": "healthy"})
        if request.url.path.endswith("/metrics"):
            return httpx.Response(200, json={"total_queries": 0})
        if failure == "interrupt":
            raise KeyboardInterrupt("offline interrupt")
        if failure == "request":
            raise httpx.ConnectError("offline request failure", request=request)
        if request.url.path == "/api/v1/conversations":
            return httpx.Response(201, json={"id": "offline-chat"})
        if json.loads(request.content)["question"] == "DROP TABLE customer":
            return httpx.Response(
                200, json={"status": "SECURITY_BLOCKED", "is_safe": False}
            )
        return httpx.Response(200, json={"status": "COMPLETED", "data": [{"n": 1}]})

    transport = httpx.MockTransport(respond)
    client = httpx.Client(
        base_url="http://offline", transport=transport, trust_env=False
    )
    monkeypatch.setattr(cli, "check_server_alive", lambda _: True)
    monkeypatch.setattr(cli.httpx, "Client", lambda **kwargs: client)
    if failure == "close":
        monkeypatch.setattr(
            transport,
            "close",
            MagicMock(side_effect=RuntimeError("offline close failure")),
        )

    try:
        if failure == "interrupt":
            with pytest.raises(KeyboardInterrupt, match="offline interrupt"):
                cli.run_automated_suite()
        elif failure == "close":
            with pytest.raises(RuntimeError, match="offline close failure"):
                cli.run_automated_suite()
            assert "5/5" not in capsys.readouterr().out
        elif failure == "request":
            with pytest.raises(httpx.ConnectError, match="offline request failure"):
                cli.run_automated_suite()
        else:
            assert cli.run_automated_suite() == 0
        assert client.is_closed
    finally:
        if not client.is_closed:
            client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("customer_count", [1, 15, 150, 750])
async def test_benchmark_small_sf_provenance(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    customer_count: int,
) -> None:
    import duckdb

    from evals import benchmark_runner

    db_file = tmp_path / "small.duckdb"
    with duckdb.connect(
        str(db_file),
        config={
            "autoinstall_known_extensions": False,
            "autoload_known_extensions": False,
        },
    ) as con:
        for table in (
            "customer",
            "lineitem",
            "orders",
            "part",
            "partsupp",
            "supplier",
            "nation",
            "region",
        ):
            rows = customer_count if table == "customer" else 0
            con.execute(f"CREATE VIEW {table} AS SELECT * FROM range({rows})")

    dataset = tmp_path / "scalar.json"
    dataset.write_text(
        json.dumps(
            [
                {
                    "id": "small",
                    "question": "Count test customers",
                    "ground_truth_sql": "SELECT count(*) FROM customer",
                }
            ]
        ),
        encoding="utf-8",
    )
    agent = AsyncMock(
        side_effect=AssertionError("mock benchmark must not call a model")
    )
    monkeypatch.setattr(benchmark_runner, "arun_supervisor", agent)
    output = tmp_path / "report.json"
    summary = await benchmark_runner.run_benchmark(
        dataset_path=str(dataset),
        output_path=str(output),
        db_path=str(db_file),
        mock=True,
    )

    inferred_sf = float(summary.database.split("SF~", 1)[1].split(" ", 1)[0])
    assert inferred_sf > 0
    assert inferred_sf == pytest.approx(customer_count / 150_000, rel=1e-5, abs=0)
    assert summary.valid_sql_count == summary.execution_match_count == 1
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["database"] == summary.database
    assert report["benchmark_mode"] == "baseline_ground_truth_verification"
    agent.assert_not_awaited()
