"""Unit tests cho Task Executor Node (Component 2.3 - TDD).

Kiểm tra:
- Thực thi thành công một task qua Schema Retriever -> SQL Generator -> Control Pipeline.
- Cơ chế Self-Correction tự động retry khi gặp lỗi cú pháp / DB.
- Ràng buộc MAX_RETRIES = 3, sau 3 lần retry thì đánh dấu task FAILED và không lặp vô tận.
- Tích hợp kết quả từ các tasks trước (prior_artifacts) vào context câu hỏi.
- Wrapper thực thi đồng bộ.
"""

import asyncio
import json
import threading
from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import duckdb
import pytest
from langgraph.checkpoint.memory import MemorySaver

from src.agents.analytics.semantic_validator import SemanticValidationResult
from src.agents.analytics.task_executor import (
    aexecute_analysis_task,
    execute_analysis_task,
)
from src.agents.control_pipeline.builder import (
    build_control_pipeline_graph,
    run_control_pipeline,
)
from src.models.artifacts import AnalysisTask, QueryArtifact
from src.models.rbac import UserContext, UserRole
from src.models.state import (
    ControlPipelineOutput,
    DiagnosticResult,
    SQLGenerationResult,
)
from src.utils.db_connector import DuckDBConnector, QueryResult


@pytest.fixture(autouse=True)
def isolate_pending_approvals(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "src.agents.control_pipeline.pending_store.get_pending_approval",
        MagicMock(return_value=None),
    )


@pytest.fixture
def sample_user_context() -> UserContext:
    return UserContext(
        user_id="test_analyst",
        session_id="test_session_task_executor",
        role=UserRole.ANALYST,
    )


@pytest.mark.asyncio
async def test_execute_task_success(sample_user_context):
    """Kiểm tra thực thi 1 task thành công ngay lượt đầu (không cần retry)."""
    task = AnalysisTask(
        task_id="task_1",
        description="Tính tổng doanh thu năm 1995",
        status="PLANNED",
    )

    mock_sql_result = SQLGenerationResult(
        sql="SELECT sum(l_extendedprice) as revenue FROM lineitem WHERE extract(year from l_shipdate) = 1995",
        dialect="duckdb",
        explanation="Tính tổng doanh thu theo năm",
        tables=["lineitem"],
        columns=["l_extendedprice", "l_shipdate"],
    )

    mock_pipeline_output: ControlPipelineOutput = {
        "is_valid": True,
        "ast_valid": True,
        "rbac_valid": True,
        "cost_valid": True,
        "hitl_required": False,
        "data": [{"revenue": 54321000.0}],
        "columns": ["revenue"],
        "row_count": 1,
        "execution_time_ms": 12.5,
        "tables_used": ["lineitem"],
        "columns_used": ["l_extendedprice", "l_shipdate"],
    }

    with (
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new_callable=AsyncMock,
            return_value=mock_sql_result,
        ),
        patch(
            "src.agents.analytics.task_executor.run_control_pipeline",
            return_value=mock_pipeline_output,
        ),
    ):
        artifact = await aexecute_analysis_task(
            task=task,
            user_context=sample_user_context,
        )

        assert artifact is not None
        assert artifact.status == "SUCCESS"
        assert artifact.task_id == "task_1"
        assert artifact.row_count == 1
        assert artifact.data == [{"revenue": 54321000.0}]
        assert task.status == "COMPLETED"
        assert task.retry_count == 0
        assert task.query_artifact == artifact


@pytest.mark.asyncio
async def test_execute_task_self_correction_retry(sample_user_context):
    """Kiểm tra cơ chế tự sửa lỗi: lượt 1 bị lỗi DB -> sửa lại ở lượt 2 và thành công."""
    task = AnalysisTask(
        task_id="task_1",
        description="Tính doanh thu theo khách hàng",
        status="PLANNED",
    )

    # Lượt 1: Sai tên cột -> DB_ERROR
    sql_fail = SQLGenerationResult(
        sql="SELECT c_name, sum(total) FROM customer GROUP BY 1",
        dialect="duckdb",
        explanation="Query sai",
    )
    fail_output: ControlPipelineOutput = {
        "is_valid": False,
        "ast_valid": True,
        "rbac_valid": True,
        "cost_valid": True,
        "hitl_required": False,
        "error_type": "DATABASE_EXECUTION_ERROR",
        "error_message": "Column 'total' does not exist",
        "actionable_feedback": "Cột 'total' không tồn tại, cần dùng c_acctbal hoặc join orders",
        "diagnostic_result": DiagnosticResult(
            error_type="DATABASE_EXECUTION_ERROR",
            error_category="DB_RUNTIME_ERROR",
            root_cause="Sai tên cột",
            explanation="Cột total không có trong customer",
            suggested_fix="Sửa thành c_acctbal",
            actionable_feedback="Sửa thành c_acctbal",
        ),
    }

    # Lượt 2: Đã sửa đúng -> SUCCESS
    sql_success = SQLGenerationResult(
        sql="SELECT c_name, c_acctbal FROM customer",
        dialect="duckdb",
        explanation="Query đúng",
    )
    success_output: ControlPipelineOutput = {
        "is_valid": True,
        "ast_valid": True,
        "rbac_valid": True,
        "cost_valid": True,
        "hitl_required": False,
        "data": [{"c_name": "Customer#001", "c_acctbal": 100.0}],
        "columns": ["c_name", "c_acctbal"],
        "row_count": 1,
        "execution_time_ms": 10.0,
    }

    with (
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new_callable=AsyncMock,
            side_effect=[sql_fail, sql_success],
        ),
        patch(
            "src.agents.analytics.task_executor.run_control_pipeline",
            side_effect=[fail_output, success_output],
        ),
    ):
        artifact = await aexecute_analysis_task(
            task=task,
            user_context=sample_user_context,
        )

        assert artifact.status == "SUCCESS"
        assert task.status == "COMPLETED"
        assert task.retry_count == 1  # Đã qua 1 lần retry thành công


@pytest.mark.asyncio
async def test_execute_task_failure_after_max_retries(sample_user_context):
    """Kiểm tra khi retry quá số lần cho phép (MAX_RETRIES), dừng lại và đánh dấu FAILED."""
    task = AnalysisTask(
        task_id="task_fail",
        description="Task cố tình gây lỗi",
        status="PLANNED",
    )

    sql_fail = SQLGenerationResult(
        sql="SELECT * FROM invalid_table",
        dialect="duckdb",
        explanation="Query invalid table",
    )
    fail_output: ControlPipelineOutput = {
        "is_valid": False,
        "actionable_feedback": "Table invalid_table does not exist",
    }

    # Giả sử max_retries = 1 (chạy tổng cộng 2 lượt: 1 ban đầu + 1 retry)
    with (
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new_callable=AsyncMock,
            return_value=sql_fail,
        ),
        patch(
            "src.agents.analytics.task_executor.run_control_pipeline",
            return_value=fail_output,
        ),
    ):
        artifact = await aexecute_analysis_task(
            task=task,
            user_context=sample_user_context,
            max_retries=1,
        )

        assert artifact.status == "DB_ERROR"
        assert task.status == "FAILED"
        assert task.retry_count == 1
        assert "invalid_table" in artifact.error_message


@pytest.mark.asyncio
async def test_execute_task_with_prior_evidences(sample_user_context):
    """Kiểm tra khi có prior_artifacts, context từ các task trước được nhúng vào prompt cho SQL generator."""
    task = AnalysisTask(
        task_id="task_2",
        description="Tìm các nhà cung cấp tại quốc gia vừa tìm được",
        status="PLANNED",
    )

    prior_art = QueryArtifact(
        task_id="task_1",
        sql="SELECT n_name FROM nation WHERE n_nationkey = 1",
        status="SUCCESS",
        data=[{"n_name": "GERMANY"}],
        columns=["n_name"],
        row_count=1,
    )

    mock_generate = AsyncMock(
        return_value=SQLGenerationResult(
            sql="SELECT s_name FROM supplier",
            dialect="duckdb",
            explanation="Query supplier",
        )
    )

    success_output: ControlPipelineOutput = {
        "is_valid": True,
        "data": [{"s_name": "Supplier#001"}],
        "columns": ["s_name"],
        "row_count": 1,
    }

    with (
        patch("src.agents.analytics.task_executor.agenerate_sql", mock_generate),
        patch(
            "src.agents.analytics.task_executor.run_control_pipeline",
            return_value=success_output,
        ),
    ):
        await aexecute_analysis_task(
            task=task,
            user_context=sample_user_context,
            prior_artifacts=[prior_art],
        )

    # Đảm bảo generate_sql được gọi với question có chứa bối cảnh task_1
    call_args = mock_generate.call_args[1]
    assert (
        "task_1" in call_args["question"]
        or "GERMANY" in call_args["question"]
        or "Nhà cung cấp" in call_args["question"]
    )


def test_sync_execute_task_wrapper(sample_user_context):
    """Kiểm tra hàm đồng bộ execute_analysis_task hoạt động chính xác."""
    task = AnalysisTask(task_id="task_sync", description="Test sync wrapper")
    mock_artifact = QueryArtifact(
        task_id="task_sync",
        sql="SELECT 1",
        status="SUCCESS",
    )

    with patch(
        "src.agents.analytics.task_executor.aexecute_analysis_task",
        new_callable=AsyncMock,
    ) as mock_async:
        mock_async.return_value = mock_artifact
        artifact = execute_analysis_task(
            task=task,
            user_context=sample_user_context,
        )

        assert artifact.status == "SUCCESS"
        mock_async.assert_called_once()


@pytest.mark.asyncio
async def test_execute_task_wires_schema_retriever(sample_user_context):
    """Kiểm tra retrieve_schema_context được gọi để lấy DDL truyền cho generate_sql."""
    from src.models.state import SchemaContextResult

    task = AnalysisTask(
        task_id="task_schema_test",
        description="Tìm các đơn hàng năm 1995",
        status="PLANNED",
    )

    mock_schema = SchemaContextResult(
        selected_tables=["orders"],
        join_conditions=[],
        categorical_filters={},
        metric_formulas=[],
        context_markdown="### Schema Context Orders",
    )

    mock_sql = SQLGenerationResult(
        sql="SELECT * FROM orders WHERE extract(year from o_orderdate) = 1995",
        dialect="duckdb",
        explanation="Query orders",
    )

    mock_pipe: ControlPipelineOutput = {
        "is_valid": True,
        "data": [{"o_orderkey": 1}],
        "columns": ["o_orderkey"],
        "row_count": 1,
    }

    with (
        patch(
            "src.agents.analytics.task_executor.retrieve_schema_context",
            return_value=mock_schema,
        ) as mock_retrieve,
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new_callable=AsyncMock,
            return_value=mock_sql,
        ) as mock_gen,
        patch(
            "src.agents.analytics.task_executor.run_control_pipeline",
            return_value=mock_pipe,
        ),
    ):
        await aexecute_analysis_task(task=task, user_context=sample_user_context)

        mock_retrieve.assert_called_once_with(task.description)
        assert mock_gen.call_args[1]["schema_context"] == "### Schema Context Orders"


@pytest.mark.asyncio
async def test_execute_task_semantic_error_exhausted_retries(sample_user_context):
    """Kiểm tra khi vi phạm Semantic Validation và hết số lần retry thì task FAILED với SEMANTIC_ERROR."""
    task = AnalysisTask(
        task_id="task_sem_err",
        description="Lấy khách hàng ngành AUTO",
        status="PLANNED",
    )

    # SQL hợp lệ về cú pháp nhưng vi phạm ngữ nghĩa (c_mktsegment = 'AUTO' trả về 0 rows)
    mock_sql = SQLGenerationResult(
        sql="SELECT * FROM customer WHERE c_mktsegment = 'AUTO'",
        dialect="duckdb",
        explanation="Query sai danh mục",
    )
    mock_pipe: ControlPipelineOutput = {
        "is_valid": True,
        "ast_valid": True,
        "rbac_valid": True,
        "cost_valid": True,
        "hitl_required": False,
        "data": [],
        "columns": ["c_custkey", "c_mktsegment"],
        "row_count": 0,
        "execution_time_ms": 5.0,
    }

    with (
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new_callable=AsyncMock,
            return_value=mock_sql,
        ),
        patch(
            "src.agents.analytics.task_executor.run_control_pipeline",
            return_value=mock_pipe,
        ),
        patch(
            "src.agents.analytics.task_executor.log_audit_event",
        ) as mock_audit,
    ):
        artifact = await aexecute_analysis_task(
            task=task,
            user_context=sample_user_context,
            max_retries=1,
        )

        assert artifact is not None
        assert artifact.status == "SEMANTIC_ERROR"
        assert task.status == "FAILED"
        assert artifact.error_message is not None
        assert "AUTOMOBILE" in artifact.error_message

        # Kiểm tra audit trail được ghi nhận với status SEMANTIC_ERROR cho cả 2 lượt thử (attempt 0 và attempt 1)
        assert mock_audit.call_count == 2
        for call_args in mock_audit.call_args_list:
            audit_event = call_args[0][0]
            assert audit_event.status == "SEMANTIC_ERROR"
            assert audit_event.session_id == sample_user_context.session_id
            assert audit_event.user_id == sample_user_context.user_id
            assert audit_event.question == task.description
            assert "AUTOMOBILE" in audit_event.error_message


@pytest.mark.asyncio
async def test_execute_task_semantic_error_audit_trail_on_successful_retry(
    sample_user_context,
):
    """Kiểm tra khi attempt 0 bị SEMANTIC_ERROR và retry attempt 1 thành công,
    audit trail vẫn ghi nhận sự kiện SEMANTIC_ERROR của attempt 0."""
    task = AnalysisTask(
        task_id="task_sem_retry_ok",
        description="Lấy khách hàng ngành AUTO",
        status="PLANNED",
    )

    sql_fail = SQLGenerationResult(
        sql="SELECT * FROM customer WHERE c_mktsegment = 'AUTO'",
        dialect="duckdb",
        explanation="Query sai danh mục",
    )
    pipe_fail: ControlPipelineOutput = {
        "is_valid": True,
        "ast_valid": True,
        "rbac_valid": True,
        "cost_valid": True,
        "hitl_required": False,
        "data": [],
        "columns": ["c_custkey", "c_mktsegment"],
        "row_count": 0,
        "execution_time_ms": 4.0,
    }

    sql_success = SQLGenerationResult(
        sql="SELECT * FROM customer WHERE c_mktsegment = 'AUTOMOBILE'",
        dialect="duckdb",
        explanation="Query đúng danh mục",
    )
    pipe_success: ControlPipelineOutput = {
        "is_valid": True,
        "ast_valid": True,
        "rbac_valid": True,
        "cost_valid": True,
        "hitl_required": False,
        "data": [{"c_custkey": 1, "c_mktsegment": "AUTOMOBILE"}],
        "columns": ["c_custkey", "c_mktsegment"],
        "row_count": 1,
        "execution_time_ms": 8.0,
    }

    with (
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new_callable=AsyncMock,
            side_effect=[sql_fail, sql_success],
        ),
        patch(
            "src.agents.analytics.task_executor.run_control_pipeline",
            side_effect=[pipe_fail, pipe_success],
        ),
        patch(
            "src.agents.analytics.task_executor.log_audit_event",
        ) as mock_audit,
    ):
        artifact = await aexecute_analysis_task(
            task=task,
            user_context=sample_user_context,
            max_retries=2,
        )

        assert artifact is not None
        assert artifact.status == "SUCCESS"
        assert task.status == "COMPLETED"
        assert artifact.row_count == 1

        # Audit event cho attempt 0 vẫn được ghi vết chính xác dù attempt 1 thành công
        assert mock_audit.call_count == 1
        audit_event = mock_audit.call_args[0][0]
        assert audit_event.status == "SEMANTIC_ERROR"
        assert "AUTOMOBILE" in audit_event.error_message


class RecordingWarehouse(DuckDBConnector):
    def __init__(self, connection: duckdb.DuckDBPyConnection) -> None:
        super().__init__(connection=connection)
        self.queries: list[str] = []
        self.thread_ids: list[int] = []

    def execute_query(self, sql: str, timeout_seconds: int = 30) -> QueryResult:
        self.queries.append(sql)
        self.thread_ids.append(threading.get_ident())
        return super().execute_query(sql, timeout_seconds)


@pytest.fixture
def recording_warehouse() -> Generator[RecordingWarehouse]:
    connection = duckdb.connect(
        ":memory:",
        config={
            "autoinstall_known_extensions": False,
            "autoload_known_extensions": False,
        },
    )
    connection.execute(
        "CREATE TABLE lineitem (l_extendedprice DECIMAL(15,2), "
        "l_discount DECIMAL(15,2), l_shipdate DATE)"
    )
    connection.execute("INSERT INTO lineitem VALUES (100, 0.05, DATE '1995-01-01')")
    yield RecordingWarehouse(connection)
    connection.close()


@pytest.mark.asyncio
async def test_semantic_fallback_validation_runs_off_event_loop(
    sample_user_context: UserContext,
) -> None:
    loop_thread = threading.get_ident()
    validation_threads: list[int] = []

    def validate(**kwargs: Any) -> SemanticValidationResult:
        validation_threads.append(threading.get_ident())
        with pytest.raises(RuntimeError):
            asyncio.get_running_loop()
        return SemanticValidationResult(is_valid=True)

    with (
        patch(
            "src.agents.analytics.task_executor.agenerate_sql_direct",
            new=AsyncMock(
                return_value=SQLGenerationResult(
                    sql="SELECT 1 AS n", explanation="Fixture"
                )
            ),
        ),
        patch(
            "src.agents.analytics.task_executor.run_control_pipeline",
            return_value={
                "is_valid": True,
                "data": [{"n": 1}],
                "columns": ["n"],
                "row_count": 1,
            },
        ),
        patch(
            "src.agents.analytics.task_executor.validate_execution_semantics",
            side_effect=validate,
        ),
    ):
        artifact = await aexecute_analysis_task(
            AnalysisTask(task_id="fallback", description="Count orders"),
            sample_user_context,
            mode="DIRECT",
        )
    assert artifact.status == "SUCCESS"
    assert len(validation_threads) == 1
    assert validation_threads[0] != loop_thread


@pytest.mark.asyncio
@pytest.mark.parametrize("matching_input", [True, False])
async def test_semantic_probe_uses_executing_warehouse_and_audits_once(
    matching_input: bool,
    recording_warehouse: RecordingWarehouse,
    sample_user_context: UserContext,
) -> None:
    loop_thread = threading.get_ident()
    if not matching_input:
        recording_warehouse._conn.execute("DELETE FROM lineitem")
    sql = (
        "SELECT SUM(NULLIF(l_extendedprice, l_extendedprice) * (1 - l_discount)) AS revenue "
        "FROM lineitem WHERE l_shipdate = DATE '1995-01-01' ORDER BY revenue"
    )
    audit = MagicMock()
    graph = build_control_pipeline_graph(
        db_connector=recording_warehouse, audit_logger=audit
    )
    with (
        patch(
            "src.utils.db_connector.get_duckdb_connector",
            side_effect=AssertionError("Configured warehouse must not be consulted"),
        ) as default_warehouse,
        patch(
            "src.agents.analytics.task_executor.get_control_pipeline_graph_singleton",
            return_value=graph,
        ),
        patch(
            "src.agents.analytics.task_executor.agenerate_sql_direct",
            new=AsyncMock(
                return_value=SQLGenerationResult(sql=sql, explanation="Fixture")
            ),
        ),
        patch("src.agents.analytics.task_executor.log_audit_event") as duplicate_audit,
        patch(
            "src.agents.control_pipeline.builder.error_diagnostic_node",
            side_effect=AssertionError(
                "Semantic errors must not call the diagnostic LLM"
            ),
        ),
    ):
        artifact = await aexecute_analysis_task(
            AnalysisTask(task_id="warehouse", description="Revenue for 1995-01-01"),
            sample_user_context,
            mode="DIRECT",
            max_retries=0,
        )
    expected_status = "SEMANTIC_ERROR" if matching_input else "SUCCESS"
    assert artifact.status == expected_status
    assert len(recording_warehouse.queries) == 2
    assert all(thread != loop_thread for thread in recording_warehouse.thread_ids)
    assert "ORDER BY" not in recording_warehouse.queries[1]
    audit.log_event.assert_called_once()
    assert audit.log_event.call_args.args[0].status == expected_status
    duplicate_audit.assert_not_called()
    default_warehouse.assert_not_called()


@pytest.mark.asyncio
async def test_pipeline_semantic_verdict_drives_bounded_retry_and_audit(
    recording_warehouse: RecordingWarehouse,
    sample_user_context: UserContext,
) -> None:
    bad_sql = (
        "SELECT SUM(NULLIF(l_extendedprice, l_extendedprice) * (1 - l_discount)) AS revenue "
        "FROM lineitem WHERE l_shipdate = DATE '1995-01-01'"
    )
    good_sql = (
        "SELECT SUM(l_extendedprice * (1 - l_discount)) AS revenue "
        "FROM lineitem WHERE l_shipdate = DATE '1995-01-01'"
    )
    audit = MagicMock()
    graph = build_control_pipeline_graph(
        db_connector=recording_warehouse, audit_logger=audit
    )
    task = AnalysisTask(task_id="corrected", description="Revenue for 1995-01-01")
    with (
        patch(
            "src.agents.analytics.task_executor.get_control_pipeline_graph_singleton",
            return_value=graph,
        ),
        patch(
            "src.agents.analytics.task_executor.agenerate_sql_direct",
            new=AsyncMock(
                return_value=SQLGenerationResult(sql=bad_sql, explanation="Fixture")
            ),
        ),
        patch(
            "src.agents.analytics.task_executor.agenerate_sql",
            new=AsyncMock(
                return_value=SQLGenerationResult(sql=good_sql, explanation="Corrected")
            ),
        ) as retry,
        patch("src.agents.analytics.task_executor.log_audit_event") as duplicate_audit,
        patch(
            "src.utils.db_connector.get_duckdb_connector",
            side_effect=AssertionError("Wrong warehouse"),
        ),
    ):
        artifact = await aexecute_analysis_task(
            task, sample_user_context, mode="DIRECT", max_retries=1
        )
    assert artifact.status == "SUCCESS"
    assert artifact.data == [{"revenue": "95.0000"}]
    assert artifact.column_types["revenue"]["type"] == "decimal"
    assert task.retry_count == 1
    assert retry.await_count == 1
    assert (
        retry.call_args.kwargs["error_context"]["error_type"]
        == "SEMANTIC_NULL_AGGREGATE"
    )
    assert [call.args[0].status for call in audit.log_event.call_args_list] == [
        "SEMANTIC_ERROR",
        "SUCCESS",
    ]
    duplicate_audit.assert_not_called()


def test_pipeline_semantic_verdict_is_checkpoint_serializable(
    recording_warehouse: RecordingWarehouse,
    sample_user_context: UserContext,
) -> None:
    graph = build_control_pipeline_graph(
        db_connector=recording_warehouse,
        audit_logger=MagicMock(),
        checkpointer=MemorySaver(),
    )
    output = run_control_pipeline(
        graph=graph,
        sql="SELECT SUM(NULLIF(l_extendedprice, l_extendedprice)) AS revenue FROM lineitem",
        user_context=sample_user_context,
        session_id=sample_user_context.session_id,
        question="Revenue in the warehouse",
    )
    assert output["status"] == "SEMANTIC_ERROR"
    assert json.loads(json.dumps(output))["semantic_validation"]["is_valid"] is False
    snapshot = graph.get_state(
        {"configurable": {"thread_id": sample_user_context.session_id}}
    )
    assert (
        snapshot.values["execution_result"]["semantic_validation"]
        == output["semantic_validation"]
    )
