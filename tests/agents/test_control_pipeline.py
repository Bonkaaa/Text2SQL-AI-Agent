from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from src.agents.control_pipeline import (
    build_control_pipeline_graph,
    run_control_pipeline,
)
from src.models.rbac import UserContext, UserRole
from src.models.state import ControlPipelineInput, ControlState
from src.utils.audit_logger import AuditLogger
from src.utils.db_connector import DuckDBConnector
from src.utils.tpch_seeder import seed_tpch_data


@pytest.fixture(scope="module")
def shared_tpch_connector():
    """Fixture cung cấp kết nối DuckDB in-memory với 8 bảng TPC-H."""
    conn = seed_tpch_data(db_path=":memory:", scale_factor=0.01)
    connector = DuckDBConnector(connection=conn)
    yield connector
    conn.close()


@pytest.fixture
def temp_audit_logger(tmp_path: Path):
    """Fixture cung cấp AuditLogger ghi ra thư mục tạm thời."""
    log_file = tmp_path / "test_control_audit.jsonl"
    return AuditLogger(log_file_path=str(log_file))


def test_pipeline_valid_query_success(
    shared_tpch_connector: DuckDBConnector, temp_audit_logger: AuditLogger
):
    """Kiểm tra câu query hợp lệ: chạy thông suốt qua AST -> RBAC -> Cost -> Execute -> Audit."""
    user_context = UserContext(
        user_id="analyst_1",
        session_id="session_success",
        role=UserRole.ANALYST,
    )
    input_data: ControlPipelineInput = {
        "sql": "SELECT c_custkey, c_name, c_mktsegment FROM customer LIMIT 5",
        "user_context": user_context,
        "session_id": "session_success",
    }

    graph = build_control_pipeline_graph(
        db_connector=shared_tpch_connector, audit_logger=temp_audit_logger
    )
    output = run_control_pipeline(graph, input_data)

    assert output["is_valid"] is True
    assert output["status"] == "SUCCESS"
    assert output["data"] is not None
    assert len(output["data"]) == 5
    assert output["columns"] == ["c_custkey", "c_name", "c_mktsegment"]
    assert output["error_message"] is None
    assert output["execution_time_ms"] > 0

    # Kiểm tra Audit Log đã ghi nhận sự kiện SUCCESS
    logs = temp_audit_logger.get_logs(session_id="session_success")
    assert len(logs) == 1
    assert logs[0].status == "SUCCESS"
    assert logs[0].user_id == "analyst_1"


def test_pipeline_blocked_by_ast_sanitizer(
    shared_tpch_connector: DuckDBConnector, temp_audit_logger: AuditLogger
):
    """Kiểm tra chặn câu lệnh DDL/DML cấm (DROP TABLE) ngay tại AST_CHECK."""
    user_context = UserContext(
        user_id="analyst_bad",
        session_id="session_ast_block",
        role=UserRole.ANALYST,
    )
    input_data: ControlPipelineInput = {
        "sql": "DROP TABLE customer;",
        "user_context": user_context,
        "session_id": "session_ast_block",
    }

    graph = build_control_pipeline_graph(
        db_connector=shared_tpch_connector, audit_logger=temp_audit_logger
    )
    output = run_control_pipeline(graph, input_data)

    assert output["is_valid"] is False
    assert output["status"] == "BLOCKED_AST"
    assert output["error_type"] == "FORBIDDEN_STATEMENT"
    assert output["data"] is None
    # Actionable Feedback từ Diagnostic Agent phải được tạo ra
    assert output["actionable_feedback"] is not None
    assert len(output["actionable_feedback"]) > 0

    # Kiểm tra Audit Log
    logs = temp_audit_logger.get_logs(session_id="session_ast_block")
    assert len(logs) == 1
    assert logs[0].status == "BLOCKED_AST"


def test_pipeline_blocked_by_rbac_forbidden_column(
    shared_tpch_connector: DuckDBConnector, temp_audit_logger: AuditLogger
):
    """Kiểm tra chặn role Analyst khi truy vấn cột cấm (c_phone, c_acctbal)."""
    user_context = UserContext(
        user_id="analyst_rbac",
        session_id="session_rbac_block",
        role=UserRole.ANALYST,
    )
    input_data: ControlPipelineInput = {
        "sql": "SELECT c_name, c_phone FROM customer LIMIT 5",
        "user_context": user_context,
        "session_id": "session_rbac_block",
    }

    graph = build_control_pipeline_graph(
        db_connector=shared_tpch_connector, audit_logger=temp_audit_logger
    )
    output = run_control_pipeline(graph, input_data)

    assert output["is_valid"] is False
    assert output["status"] == "BLOCKED_RBAC"
    assert output["error_type"] == "UNAUTHORIZED_COLUMN"
    assert "c_phone" in output["error_message"]
    # Diagnostic feedback nhắc nhở cột thay thế
    assert output["actionable_feedback"] is not None
    assert "c_phone" in output["actionable_feedback"]

    logs = temp_audit_logger.get_logs(session_id="session_rbac_block")
    assert len(logs) == 1
    assert logs[0].status == "BLOCKED_RBAC"


def test_pipeline_blocked_by_cost_guard(
    shared_tpch_connector: DuckDBConnector, temp_audit_logger: AuditLogger
):
    """Kiểm tra chặn câu lệnh có chi phí quét dữ liệu vượt quá ngân sách."""
    user_context = UserContext(
        user_id="analyst_cost",
        session_id="session_cost_block",
        role=UserRole.ANALYST,
        max_cost_bytes=50,  # Ngân sách cực nhỏ để kích hoạt vi phạm
    )
    input_data: ControlPipelineInput = {
        "sql": "SELECT * FROM lineitem",
        "user_context": user_context,
        "session_id": "session_cost_block",
    }

    graph = build_control_pipeline_graph(
        db_connector=shared_tpch_connector, audit_logger=temp_audit_logger
    )
    output = run_control_pipeline(graph, input_data)

    assert output["is_valid"] is False
    assert output["status"] == "BLOCKED_COST"
    assert output["error_type"] == "EXCEEDED_COST_LIMIT"
    assert output["actionable_feedback"] is not None


def test_pipeline_runtime_database_error(
    shared_tpch_connector: DuckDBConnector, temp_audit_logger: AuditLogger
):
    """Kiểm tra xử lý lỗi runtime database (cột không tồn tại) và chẩn đoán."""
    user_context = UserContext(
        user_id="analyst_db_err",
        session_id="session_db_error",
        role=UserRole.ANALYST,
    )
    input_data: ControlPipelineInput = {
        "sql": "SELECT column_does_not_exist FROM customer",
        "user_context": user_context,
        "session_id": "session_db_error",
    }

    graph = build_control_pipeline_graph(
        db_connector=shared_tpch_connector, audit_logger=temp_audit_logger
    )
    output = run_control_pipeline(graph, input_data)

    assert output["is_valid"] is False
    assert output["status"] == "DB_ERROR"
    assert output["error_type"] == "RUNTIME_ERROR"
    assert output["error_message"] is not None
    assert output["actionable_feedback"] is not None

    logs = temp_audit_logger.get_logs(session_id="session_db_error")
    assert len(logs) == 1
    assert logs[0].status == "DB_ERROR"


def test_pipeline_query_timeout(
    shared_tpch_connector: DuckDBConnector, temp_audit_logger: AuditLogger
):
    """Kiểm tra xử lý timeout khi truy vấn chạy quá lâu."""
    user_context = UserContext(
        user_id="analyst_timeout",
        session_id="session_timeout",
        role=UserRole.ANALYST,
    )
    input_data: ControlPipelineInput = {
        "sql": "SELECT * FROM lineitem",
        "user_context": user_context,
        "session_id": "session_timeout",
    }

    # Mock execute_query để giả lập timeout
    import concurrent.futures

    with patch(
        "concurrent.futures.Future.result",
        side_effect=concurrent.futures.TimeoutError(),
    ):
        graph = build_control_pipeline_graph(
            db_connector=shared_tpch_connector, audit_logger=temp_audit_logger
        )
        output = run_control_pipeline(graph, input_data)

    assert output["is_valid"] is False
    assert output["status"] == "TIMEOUT"
    assert output["error_type"] == "TIMEOUT"
    assert output["actionable_feedback"] is not None

    logs = temp_audit_logger.get_logs(session_id="session_timeout")
    assert len(logs) == 1
    assert logs[0].status == "TIMEOUT"


def test_pipeline_hitl_approval_flow(
    tmp_path: Path,
    temp_audit_logger: AuditLogger,
    monkeypatch: pytest.MonkeyPatch,
):
    """Kiểm tra cơ chế Human-in-the-loop (HITL) qua LangGraph interrupt()."""
    from src.config import get_settings

    monkeypatch.setattr(get_settings(), "hitl_rows_threshold", 1)
    db_file = tmp_path / "hitl_tpch.duckdb"
    seed_conn = seed_tpch_data(db_path=str(db_file), scale_factor=0.01)
    seed_conn.close()
    connector = DuckDBConnector(db_path=str(db_file), read_only=True)
    execute_spy = MagicMock(wraps=connector.execute_query)
    monkeypatch.setattr(connector, "execute_query", execute_spy)
    try:
        checkpointer = MemorySaver()
        graph = build_control_pipeline_graph(
            db_connector=connector,
            audit_logger=temp_audit_logger,
            checkpointer=checkpointer,
        )

        user_context = UserContext(
            user_id="analyst_hitl",
            session_id="session_hitl_test",
            role=UserRole.ANALYST,
        )
        # Khởi tạo state với yêu cầu HITL
        initial_state: ControlState = {
            "sql": "SELECT c_name FROM customer LIMIT 3",
            "user_context": user_context,
            "session_id": "session_hitl_test",
            "hitl_required": True,
        }

        thread_config = {"configurable": {"thread_id": "session_hitl_test"}}

        # Chạy lần đầu -> graph sẽ tạm dừng tại hitl_gate do interrupt
        graph.invoke(initial_state, config=thread_config)

        # Lấy snapshot hiện tại của graph
        snapshot = graph.get_state(thread_config)
        assert len(snapshot.tasks) > 0
        # Kiểm tra payload interrupt
        interrupt_payload = snapshot.tasks[0].interrupts[0].value
        assert "sql" in interrupt_payload

        # Kịch bản 1: Người dùng Phê duyệt (approved = True) trên nguồn không đổi
        resume_command = {"hitl_approved": True}
        resumed_state = graph.invoke(
            Command(resume=resume_command), config=thread_config
        )

        output = resumed_state.get("execution_result")
        assert output is not None
        assert output["is_valid"] is True
        assert output["status"] == "SUCCESS"
        assert execute_spy.call_count == 1
    finally:
        connector.close()


def test_pipeline_native_hitl_resume_fails_closed_on_drift_or_bad_provenance(
    shared_tpch_connector: DuckDBConnector,
    tmp_path: Path,
    temp_audit_logger: AuditLogger,
    monkeypatch: pytest.MonkeyPatch,
):
    """Native LangGraph resume must fail closed on WAL/source/metric drift or missing/corrupt provenance."""
    from dataclasses import replace

    from src.config import get_settings
    from src.utils import schema_context as sc

    monkeypatch.setattr(get_settings(), "hitl_rows_threshold", 1)

    def _build_file_connector(name: str) -> tuple[Path, DuckDBConnector]:
        db_file = tmp_path / name
        seed_conn = seed_tpch_data(db_path=str(db_file), scale_factor=0.01)
        seed_conn.close()
        return db_file, DuckDBConnector(db_path=str(db_file), read_only=True)

    # 1. Source WAL drift between interrupt() and Command(resume=...)
    db_file_a, conn_a = _build_file_connector("hitl_wal_drift.duckdb")
    exec_spy_a = MagicMock(wraps=conn_a.execute_query)
    monkeypatch.setattr(conn_a, "execute_query", exec_spy_a)
    try:
        graph_a = build_control_pipeline_graph(
            db_connector=conn_a,
            audit_logger=temp_audit_logger,
            checkpointer=MemorySaver(),
        )
        cfg_a = {"configurable": {"thread_id": "native-wal-drift"}}
        user_a = UserContext(
            user_id="analyst_1", session_id="native-wal-drift", role=UserRole.ANALYST
        )
        graph_a.invoke(
            {
                "sql": "SELECT c_name FROM customer LIMIT 3",
                "user_context": user_a,
                "session_id": "native-wal-drift",
                "hitl_required": True,
            },
            config=cfg_a,
        )
        Path(f"{db_file_a}.wal").write_bytes(b"mutated-wal-after-interrupt")
        resumed_a = graph_a.invoke(Command(resume={"hitl_approved": True}), config=cfg_a)
        out_a = resumed_a["execution_result"]
        assert out_a["is_valid"] is False
        assert out_a["status"] == "DB_ERROR"
        assert out_a["invalidation_reason"] == "source_snapshot_mismatch"
        assert exec_spy_a.call_count == 0
    finally:
        conn_a.close()

    # 2. Metric catalog version change between interrupt() and Command(resume=...)
    _, conn_b = _build_file_connector("hitl_metric_drift.duckdb")
    exec_spy_b = MagicMock(wraps=conn_b.execute_query)
    monkeypatch.setattr(conn_b, "execute_query", exec_spy_b)
    try:
        graph_b = build_control_pipeline_graph(
            db_connector=conn_b,
            audit_logger=temp_audit_logger,
            checkpointer=MemorySaver(),
        )
        cfg_b = {"configurable": {"thread_id": "native-metric-drift"}}
        user_b = UserContext(
            user_id="analyst_2", session_id="native-metric-drift", role=UserRole.ANALYST
        )
        graph_b.invoke(
            {
                "sql": "SELECT SUM(l_extendedprice * (1 - l_discount)) AS rev FROM lineitem LIMIT 3",
                "user_context": user_b,
                "session_id": "native-metric-drift",
                "hitl_required": True,
            },
            config=cfg_b,
        )
        patched_metrics = dict(sc.TPCH_SEMANTIC_METRICS)
        patched_metrics["net_revenue"] = replace(
            patched_metrics["net_revenue"], version="2.0.0"
        )
        monkeypatch.setattr(sc, "TPCH_SEMANTIC_METRICS", patched_metrics)
        resumed_b = graph_b.invoke(Command(resume={"hitl_approved": True}), config=cfg_b)
        out_b = resumed_b["execution_result"]
        assert out_b["is_valid"] is False
        assert out_b["status"] == "DB_ERROR"
        assert out_b["invalidation_reason"] == "metric_version_mismatch"
        assert exec_spy_b.call_count == 0
    finally:
        conn_b.close()

    # 3. Source switch (source_id + connector_generation changed at resume time)
    _, conn_c1 = _build_file_connector("hitl_src_c1.duckdb")
    _, conn_c2 = _build_file_connector("hitl_src_c2.duckdb")
    exec_spy_c2 = MagicMock(wraps=conn_c2.execute_query)
    monkeypatch.setattr(conn_c2, "execute_query", exec_spy_c2)
    try:
        active_conn = {"current": conn_c1}

        class SwitchingConnector:
            def estimate_query_cost(self, *args, **kwargs):
                return active_conn["current"].estimate_query_cost(*args, **kwargs)

            def get_source_identity(self, *args, **kwargs):
                return active_conn["current"].get_source_identity(*args, **kwargs)

            def execute_query(self, *args, **kwargs):
                return active_conn["current"].execute_query(*args, **kwargs)

        graph_c = build_control_pipeline_graph(
            db_connector=SwitchingConnector(),  # type: ignore[arg-type]
            audit_logger=temp_audit_logger,
            checkpointer=MemorySaver(),
        )
        cfg_c = {"configurable": {"thread_id": "native-src-switch"}}
        user_c = UserContext(
            user_id="analyst_3", session_id="native-src-switch", role=UserRole.ANALYST
        )
        graph_c.invoke(
            {
                "sql": "SELECT c_name FROM customer LIMIT 3",
                "user_context": user_c,
                "session_id": "native-src-switch",
                "hitl_required": True,
            },
            config=cfg_c,
        )
        active_conn["current"] = conn_c2
        resumed_c = graph_c.invoke(Command(resume={"hitl_approved": True}), config=cfg_c)
        out_c = resumed_c["execution_result"]
        assert out_c["is_valid"] is False
        assert out_c["status"] == "DB_ERROR"
        assert out_c["invalidation_reason"] == "source_id_mismatch"
        assert exec_spy_c2.call_count == 0
    finally:
        conn_c1.close()
        conn_c2.close()

    # 4. Missing or corrupted checkpoint provenance fails closed on native resume
    for idx, corrupt_value, expected_reason in (
        (1, None, "approval_source_provenance_missing"),
        (2, {"corrupted": True}, "approval_source_provenance_invalid"),
    ):
        _, conn_bad = _build_file_connector(f"hitl_bad_prov_{idx}.duckdb")
        exec_spy_bad = MagicMock(wraps=conn_bad.execute_query)
        monkeypatch.setattr(conn_bad, "execute_query", exec_spy_bad)
        try:
            graph_bad = build_control_pipeline_graph(
                db_connector=conn_bad,
                audit_logger=temp_audit_logger,
                checkpointer=MemorySaver(),
            )
            tid = f"native-bad-prov-{idx}"
            cfg_bad = {"configurable": {"thread_id": tid}}
            user_bad = UserContext(
                user_id="analyst_4", session_id=tid, role=UserRole.ANALYST
            )
            graph_bad.invoke(
                {
                    "sql": "SELECT c_name FROM customer LIMIT 3",
                    "user_context": user_bad,
                    "session_id": tid,
                    "hitl_required": True,
                },
                config=cfg_bad,
            )
            graph_bad.update_state(cfg_bad, {"captured_source_identity": corrupt_value})
            resumed_bad = graph_bad.invoke(
                Command(resume={"hitl_approved": True}), config=cfg_bad
            )
            out_bad = resumed_bad["execution_result"]
            assert out_bad["is_valid"] is False
            assert out_bad["status"] == "DB_ERROR"
            assert out_bad["invalidation_reason"] == expected_reason
            assert exec_spy_bad.call_count == 0
        finally:
            conn_bad.close()

    # 5. Untrusted :memory: / borrowed connector cannot bypass native HITL resume
    exec_spy_mem = MagicMock(wraps=shared_tpch_connector.execute_query)
    monkeypatch.setattr(shared_tpch_connector, "execute_query", exec_spy_mem)
    graph_mem = build_control_pipeline_graph(
        db_connector=shared_tpch_connector,
        audit_logger=temp_audit_logger,
        checkpointer=MemorySaver(),
    )
    cfg_mem = {"configurable": {"thread_id": "native-mem-untrusted"}}
    user_mem = UserContext(
        user_id="analyst_mem", session_id="native-mem-untrusted", role=UserRole.ANALYST
    )
    graph_mem.invoke(
        {
            "sql": "SELECT c_name FROM customer LIMIT 3",
            "user_context": user_mem,
            "session_id": "native-mem-untrusted",
            "hitl_required": True,
        },
        config=cfg_mem,
    )
    resumed_mem = graph_mem.invoke(
        Command(resume={"hitl_approved": True}), config=cfg_mem
    )
    out_mem = resumed_mem["execution_result"]
    assert out_mem["is_valid"] is False
    assert out_mem["status"] == "DB_ERROR"
    assert out_mem["invalidation_reason"] == "previous_source_untrusted"
    assert exec_spy_mem.call_count == 0

    # 6. Corrupted expected_snapshot without expected_source_identity fails closed
    _, conn_corrupt = _build_file_connector("hitl_corrupt_snap.duckdb")
    exec_spy_corrupt = MagicMock(wraps=conn_corrupt.execute_query)
    monkeypatch.setattr(conn_corrupt, "execute_query", exec_spy_corrupt)
    try:
        graph_corrupt = build_control_pipeline_graph(
            db_connector=conn_corrupt,
            audit_logger=temp_audit_logger,
        )
        out_corrupt = run_control_pipeline(
            graph=graph_corrupt,
            sql="SELECT c_name FROM customer LIMIT 3",
            user_context=UserContext(
                user_id="analyst_corrupt",
                session_id="corrupt-snap-only",
                role=UserRole.ANALYST,
            ),
            session_id="corrupt-snap-only",
            expected_source_identity=None,
            expected_snapshot={"__corrupted_snapshot__": True},
        )
        assert out_corrupt["is_valid"] is False
        assert out_corrupt["status"] == "DB_ERROR"
        assert out_corrupt["invalidation_reason"] == "approval_snapshot_invalid"
        assert exec_spy_corrupt.call_count == 0
    finally:
        conn_corrupt.close()


def test_pipeline_hitl_rejection_flow(
    shared_tpch_connector: DuckDBConnector,
    temp_audit_logger: AuditLogger,
    monkeypatch: pytest.MonkeyPatch,
):
    """Kiểm tra kịch bản người dùng từ chối (hitl_approved = False) -> BLOCKED_HITL."""
    from src.config import get_settings

    monkeypatch.setattr(get_settings(), "hitl_rows_threshold", 1)
    checkpointer = MemorySaver()
    graph = build_control_pipeline_graph(
        db_connector=shared_tpch_connector,
        audit_logger=temp_audit_logger,
        checkpointer=checkpointer,
    )

    user_context = UserContext(
        user_id="analyst_hitl_reject",
        session_id="session_hitl_reject_test",
        role=UserRole.ANALYST,
    )
    initial_state: ControlState = {
        "sql": "SELECT c_name FROM customer LIMIT 5",
        "user_context": user_context,
        "session_id": "session_hitl_reject_test",
        "hitl_required": True,
    }

    thread_config = {"configurable": {"thread_id": "session_hitl_reject_test"}}
    graph.invoke(initial_state, config=thread_config)

    # Người dùng Từ chối (approved = False)
    reject_command = {"hitl_approved": False}
    resumed_state = graph.invoke(Command(resume=reject_command), config=thread_config)

    output = resumed_state.get("execution_result")
    assert output is not None
    assert output["is_valid"] is False
    assert output["status"] == "BLOCKED_HITL"
    assert output["error_type"] == "HITL_REJECTED"
    assert output["actionable_feedback"] is not None


def test_error_diagnostic_agent_with_mock_llm():
    """Kiểm tra node ERROR_DIAGNOSTIC_AGENT khi có LLM trả về phân tích dạng text."""
    from src.agents.control_pipeline.diagnostic import error_diagnostic_node
    from src.models.state import DiagnosticResult

    mock_llm = MagicMock(spec=["invoke"])
    mock_llm.invoke.return_value = AIMessage(
        content="Cột 'c_phone' là cột nhạy cảm bị cấm đối với Analyst. Hãy dùng 'c_name' hoặc 'c_custkey'."
    )

    state: ControlState = {
        "sql": "SELECT c_phone FROM customer",
        "session_id": "sess_diag",
        "schema_context": "Bảng customer có c_custkey, c_name, c_phone (PII cấm)",
        "execution_result": {
            "is_valid": False,
            "status": "BLOCKED_RBAC",
            "error_type": "UNAUTHORIZED_COLUMN",
            "error_message": "Cấm truy cập cột c_phone",
            "actionable_feedback": None,
            "diagnostic_result": None,
            "data": None,
            "columns": None,
            "bytes_scanned": 0,
            "execution_time_ms": 0.0,
        },
    }

    update = error_diagnostic_node(state, llm=mock_llm)
    assert "actionable_feedback" in update
    assert "diagnostic_result" in update
    assert isinstance(update["diagnostic_result"], DiagnosticResult)
    assert update["diagnostic_result"].error_category == "RBAC_VIOLATION"
    assert "c_phone" in update["actionable_feedback"]
    assert "c_name" in update["actionable_feedback"]


def test_error_diagnostic_agent_with_structured_output():
    """Kiểm tra node ERROR_DIAGNOSTIC_AGENT khi LLM hỗ trợ with_structured_output."""
    from src.agents.control_pipeline.diagnostic import error_diagnostic_node
    from src.models.state import DiagnosticResult

    mock_llm = MagicMock()
    mock_structured = MagicMock()
    expected_result = DiagnosticResult(
        error_category="RBAC_VIOLATION",
        root_cause="Cột c_phone bị cấm truy cập theo chính sách RBAC.",
        offending_entity="c_phone",
        suggested_fix="Dùng c_name hoặc c_custkey thay thế.",
        actionable_feedback="Truy vấn vi phạm RBAC do cột c_phone. Hãy thay bằng c_name.",
    )
    mock_structured.invoke.return_value = expected_result
    mock_llm.with_structured_output.return_value = mock_structured

    state: ControlState = {
        "sql": "SELECT c_phone FROM customer",
        "session_id": "sess_diag_struct",
        "schema_context": "Bảng customer",
        "execution_result": {
            "is_valid": False,
            "status": "BLOCKED_RBAC",
            "error_type": "UNAUTHORIZED_COLUMN",
            "error_message": "Cấm truy cập cột c_phone",
            "actionable_feedback": None,
            "diagnostic_result": None,
            "data": None,
            "columns": None,
            "bytes_scanned": 0,
            "execution_time_ms": 0.0,
        },
    }

    update = error_diagnostic_node(state, llm=mock_llm)
    assert update["diagnostic_result"] == expected_result
    assert update["actionable_feedback"] == expected_result.actionable_feedback
    assert update["execution_result"]["diagnostic_result"] == expected_result


def test_error_diagnostic_agent_fallback_no_llm():
    """Kiểm tra cơ chế Fail-Safe của ERROR_DIAGNOSTIC_AGENT khi không có LLM."""
    from src.agents.control_pipeline.diagnostic import error_diagnostic_node

    state: ControlState = {
        "sql": "SELECT * FROM lineitem",
        "session_id": "sess_fallback",
        "execution_result": {
            "is_valid": False,
            "status": "BLOCKED_COST",
            "error_type": "EXCEEDED_COST_LIMIT",
            "error_message": "Ước lượng quét vượt quá ngân sách",
            "actionable_feedback": None,
            "diagnostic_result": None,
            "data": None,
            "columns": None,
            "bytes_scanned": 100000,
            "execution_time_ms": 0.0,
        },
    }

    update = error_diagnostic_node(state, llm=None)
    assert "actionable_feedback" in update
    assert "diagnostic_result" in update
    diag = update["diagnostic_result"]
    assert update["actionable_feedback"] == diag.actionable_feedback


def test_get_control_pipeline_subagent_spec():
    """Kiểm tra cấu hình CompiledSubAgent của Control Pipeline theo chuẩn deepagents."""
    from langchain_core.runnables import Runnable

    from src.agents.control_pipeline import (
        control_pipeline_subagent,
        get_control_pipeline_subagent,
    )

    spec = get_control_pipeline_subagent()
    assert spec["name"] == "control-pipeline"
    assert spec["mode"] == "isolated"
    assert isinstance(spec["runnable"], Runnable)
    assert "Hàng rào kiểm soát" in spec["description"]

    # Kiểm tra singleton instance
    assert control_pipeline_subagent["name"] == "control-pipeline"


def test_control_pipeline_runnable_execution_success(
    shared_tpch_connector, default_user_context
):
    """Kiểm tra thực thi Runnable bọc Control Pipeline với câu lệnh SELECT hợp lệ."""
    from langchain_core.messages import AIMessage

    from src.agents.control_pipeline.builder import (
        build_control_pipeline_graph,
        create_control_pipeline_runnable,
    )

    graph = build_control_pipeline_graph(db_connector=shared_tpch_connector)
    runnable = create_control_pipeline_runnable(graph=graph)

    state = {
        "sql": "SELECT c_custkey, c_name FROM customer LIMIT 2",
        "user_context": default_user_context,
        "session_id": "test_compiled_subagent_sess",
    }

    result = runnable.invoke(state)

    # deepagents bắt buộc kết quả phải có 'messages' chứa AIMessage
    assert "messages" in result
    assert len(result["messages"]) == 1
    assert isinstance(result["messages"][0], AIMessage)
    assert "THÀNH CÔNG" in result["messages"][0].content

    # Kiểm tra dữ liệu trả về trong state
    assert result["is_valid"] is True
    assert len(result["data"]) == 2
    assert "c_name" in result["columns"]


def test_control_pipeline_runnable_execution_failure_ast(
    shared_tpch_connector, default_user_context
):
    """Kiểm tra thực thi Runnable khi có lỗi vi phạm AST (DROP TABLE)."""
    from langchain_core.messages import AIMessage

    from src.agents.control_pipeline.builder import (
        build_control_pipeline_graph,
        create_control_pipeline_runnable,
    )

    graph = build_control_pipeline_graph(db_connector=shared_tpch_connector)
    runnable = create_control_pipeline_runnable(graph=graph)

    state = {
        "sql": "DROP TABLE customer",
        "user_context": default_user_context,
        "session_id": "test_compiled_subagent_fail",
    }

    result = runnable.invoke(state)

    assert "messages" in result
    assert isinstance(result["messages"][0], AIMessage)
    assert "THẤT BẠI" in result["messages"][0].content
    assert result["is_valid"] is False
    assert result["data"] is None


def test_extract_sql_from_text_various_formats():
    """Kiểm tra trích xuất SQL sạch từ nhiều định dạng prompt/LLM output."""
    from src.agents.control_pipeline.builder import extract_sql_from_text

    # 1. Câu SQL thuần túy
    pure_sql = "SELECT COUNT(*) FROM customer"
    assert extract_sql_from_text(pure_sql) == "SELECT COUNT(*) FROM customer"

    # 2. Markdown code block
    md_sql = (
        "```sql\nSELECT c_custkey, c_name FROM customer WHERE c_acctbal > 1000;\n```"
    )
    assert "SELECT c_custkey" in extract_sql_from_text(md_sql)
    assert "```" not in extract_sql_from_text(md_sql)

    # 3. Chứa tiền tố tiếng Việt (lỗi trước đây làm sqlglot bị crash)
    prefix_sql = (
        "Kiểm duyệt cú pháp và thực thi câu lệnh SQL sau trên cơ sở dữ liệu DuckDB:\n"
        "SELECT COUNT(*) AS total_customers FROM customer;"
    )
    extracted = extract_sql_from_text(prefix_sql)
    assert extracted.startswith("SELECT COUNT(*)")
    assert "Kiểm duyệt" not in extracted

    # 4. Dạng JSON
    json_sql = '{"sql": "SELECT c_custkey FROM customer LIMIT 10"}'
    assert extract_sql_from_text(json_sql) == "SELECT c_custkey FROM customer LIMIT 10"

    # 5. CTE WITH query có tiền tố
    cte_sql = (
        "Hãy chạy câu query sau:\n"
        "WITH cust_orders AS (\n"
        "    SELECT o_custkey, COUNT(*) as cnt FROM orders GROUP BY o_custkey\n"
        ")\n"
        "SELECT * FROM cust_orders LIMIT 5;"
    )
    extracted_cte = extract_sql_from_text(cte_sql)
    assert extracted_cte.startswith("WITH cust_orders AS")
    assert "Hãy chạy" not in extracted_cte


def test_pipeline_audit_records_natural_question(
    shared_tpch_connector: DuckDBConnector, temp_audit_logger: AuditLogger
):
    """Kiểm tra AuditEvent ghi nhận đúng câu hỏi tự nhiên thay vì ghi đè bằng câu SQL."""
    user_context = UserContext(
        user_id="analyst_1",
        session_id="session_audit_q",
        role=UserRole.ANALYST,
    )
    input_data: ControlPipelineInput = {
        "sql": "SELECT count(*) FROM customer",
        "question": "Có bao nhiêu khách hàng trong cơ sở dữ liệu?",
        "user_context": user_context,
        "session_id": "session_audit_q",
    }
    graph = build_control_pipeline_graph(
        db_connector=shared_tpch_connector, audit_logger=temp_audit_logger
    )
    output = run_control_pipeline(graph, input_data)
    assert output["is_valid"] is True

    logs = temp_audit_logger.get_logs(session_id="session_audit_q")
    assert len(logs) == 1
    assert logs[0].question == "Có bao nhiêu khách hàng trong cơ sở dữ liệu?"
    assert "COUNT(*)" in logs[0].sql.upper()
