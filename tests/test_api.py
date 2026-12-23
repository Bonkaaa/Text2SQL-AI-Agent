"""Integration Test Suite cho FastAPI Gateway Endpoints (Component 5.1).

Tuân thủ quy trình TDD:
- Kiểm tra Endpoint /health và /api/v1/health.
- Kiểm tra Endpoint /api/v1/query/ask (luồng thành công, luồng làm rõ, luồng lỗi).
- Kiểm tra Endpoint /api/v1/query/approve (Human-in-the-loop approval/rejection).
- Kiểm tra Endpoint /api/v1/query/history (Lịch sử artifacts của phiên).
- Kiểm tra Endpoint /api/v1/audit/logs (RBAC: Admin được phép 200, Analyst bị cấm 403).
"""

import asyncio
import hashlib
import sqlite3
import uuid
from collections.abc import Generator
from contextlib import nullcontext
from typing import Any
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.api.main import app
from src.models.rbac import UserRole


@pytest.fixture
def anyio_backend():
    """Chỉ định backend asyncio cho anyio / httpx."""
    return "asyncio"


@pytest.mark.asyncio
async def test_health_check():
    """Liveness không khẳng định database đã sẵn sàng."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        for path in ("/health", "/api/v1/health"):
            response = await client.get(path)
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "healthy"
            assert data["database"] == "not_checked"
            assert "version" in data


@pytest.mark.asyncio
async def test_readiness_returns_ok_when_all_dependencies_are_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import src.api.main as api

    monkeypatch.setattr(api, "_application_database_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_warehouse_ready", lambda: True)
    monkeypatch.setattr(api, "_checkpointer_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_pending_store_ready", lambda: True)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        for path in ("/ready", "/api/v1/ready"):
            response = await client.get(path)
            assert response.status_code == 200
            assert response.json() == {
                "status": "ready",
                "checks": {
                    "application_database": "ready",
                    "warehouse": "ready",
                    "checkpointer": "ready",
                    "pending_store": "ready",
                },
            }


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "failed_check",
    ("application_database", "warehouse", "checkpointer", "pending_store"),
)
async def test_readiness_returns_503_when_any_dependency_is_unavailable(
    monkeypatch: pytest.MonkeyPatch, failed_check: str
) -> None:
    import src.api.main as api

    for name in ("application_database", "checkpointer"):
        monkeypatch.setattr(
            api,
            f"_{name}_ready",
            AsyncMock(return_value=name != failed_check),
        )
    for name in ("warehouse", "pending_store"):
        monkeypatch.setattr(
            api,
            f"_{name}_ready",
            lambda name=name: name != failed_check,
        )

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/ready")
        assert response.status_code == 503
        body = response.json()
        assert body["status"] == "not_ready"
        assert body["checks"][failed_check] == "unavailable"


@pytest.mark.asyncio
async def test_health_stays_live_when_readiness_checks_fail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import src.api.main as api

    monkeypatch.setattr(api, "_application_database_ready", AsyncMock(return_value=False))
    monkeypatch.setattr(api, "_warehouse_ready", lambda: False)
    monkeypatch.setattr(api, "_checkpointer_ready", AsyncMock(return_value=False))
    monkeypatch.setattr(api, "_pending_store_ready", lambda: False)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        assert (await client.get("/health")).status_code == 200
        assert (await client.get("/ready")).status_code == 503


@pytest.mark.asyncio
async def test_readiness_runs_blocking_probes_off_the_event_loop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import threading

    import src.api.main as api

    event_loop_thread = threading.get_ident()

    def is_worker_thread() -> bool:
        return threading.get_ident() != event_loop_thread

    monkeypatch.setattr(api, "_application_database_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_warehouse_ready", is_worker_thread)
    monkeypatch.setattr(api, "_checkpointer_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_pending_store_ready", is_worker_thread)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/ready")
    assert response.status_code == 200
    assert response.json()["checks"]["warehouse"] == "ready"
    assert response.json()["checks"]["pending_store"] == "ready"


@pytest.mark.asyncio
async def test_application_database_probe_checks_schema(api_db: None) -> None:
    from src.api.main import _application_database_ready

    assert await _application_database_ready()


@pytest.mark.asyncio
async def test_application_database_probe_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import src.api.main as api

    monkeypatch.setattr(api, "get_engine", Mock(side_effect=OSError("unavailable")))
    assert not await api._application_database_ready()


@pytest.mark.asyncio
async def test_readiness_recovers_after_application_database_schema_is_restored(
    api_db: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    import src.api.main as api
    from src.database import Base, session

    monkeypatch.setattr(api.app.state, "application_database_initialized", None, raising=False)
    monkeypatch.setattr(api, "_warehouse_ready", lambda: True)
    monkeypatch.setattr(api, "_checkpointer_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_pending_store_ready", lambda: True)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        async with session.get_engine().begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)

        unavailable = await client.get("/ready")
        assert unavailable.status_code == 503
        assert unavailable.json()["checks"]["application_database"] == "unavailable"

        await session.init_db()
        ready = await client.get("/ready")
        assert ready.status_code == 200
        assert ready.json()["checks"]["application_database"] == "ready"


def test_warehouse_probe_checks_tpch_tables_and_data(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.api.main import _warehouse_ready
    from src.config import get_settings
    from src.utils.tpch_seeder import seed_tpch_data

    db_path = tmp_path / "tpch.duckdb"
    connection = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    connection.close()
    monkeypatch.setattr(get_settings(), "duckdb_path", str(db_path))
    assert _warehouse_ready()


def test_warehouse_probe_rejects_a_partially_empty_tpch_database(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.api.main import _warehouse_ready
    from src.config import get_settings
    from src.utils.tpch_seeder import seed_tpch_data

    db_path = tmp_path / "partial-tpch.duckdb"
    connection = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    connection.execute("DELETE FROM orders")
    connection.close()
    monkeypatch.setattr(get_settings(), "duckdb_path", str(db_path))

    assert not _warehouse_ready()


@pytest.mark.asyncio
async def test_readiness_supports_an_active_read_only_warehouse_connection(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import duckdb

    import src.api.main as api
    from src.config import get_settings
    from src.utils.tpch_seeder import seed_tpch_data

    db_path = tmp_path / "tpch.duckdb"
    seeded_connection = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    seeded_connection.close()
    production_connection = duckdb.connect(
        str(db_path),
        read_only=True,
        config={"enable_external_access": "false"},
    )
    monkeypatch.setattr(get_settings(), "duckdb_path", str(db_path))
    monkeypatch.setattr(api, "_application_database_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_checkpointer_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_pending_store_ready", lambda: True)

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/ready")
        assert response.status_code == 200
        assert response.json()["checks"]["warehouse"] == "ready"
    finally:
        production_connection.close()


@pytest.mark.asyncio
async def test_readiness_fails_closed_for_incompatible_warehouse_configuration(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import duckdb

    from src.api.main import _warehouse_ready
    from src.config import get_settings
    from src.utils.tpch_seeder import seed_tpch_data

    db_path = tmp_path / "tpch.duckdb"
    seeded_connection = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    seeded_connection.close()
    incompatible_connection = duckdb.connect(str(db_path), read_only=True)
    monkeypatch.setattr(get_settings(), "duckdb_path", str(db_path))
    try:
        assert not _warehouse_ready()
    finally:
        incompatible_connection.close()


@pytest.mark.asyncio
async def test_readiness_recovers_after_warehouse_is_restored(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import src.api.main as api
    from src.config import get_settings
    from src.utils.tpch_seeder import seed_tpch_data

    db_path = tmp_path / "tpch.duckdb"
    monkeypatch.setattr(get_settings(), "duckdb_path", str(db_path))
    monkeypatch.setattr(api, "_application_database_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_checkpointer_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_pending_store_ready", lambda: True)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        unavailable = await client.get("/ready")
        assert unavailable.status_code == 503
        assert unavailable.json()["checks"]["warehouse"] == "unavailable"

        connection = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
        connection.close()

        ready = await client.get("/ready")
        assert ready.status_code == 200
        assert ready.json()["checks"]["warehouse"] == "ready"


def test_warehouse_probe_does_not_create_a_missing_database(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.api.main import _warehouse_ready
    from src.config import get_settings

    db_path = tmp_path / "missing.duckdb"
    monkeypatch.setattr(get_settings(), "duckdb_path", str(db_path))
    assert not _warehouse_ready()
    assert not db_path.exists()


def test_existing_warehouse_is_reused_without_read_write_seed(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import src.api.main as api
    from src.config import get_settings
    from src.utils.tpch_seeder import seed_tpch_data

    db_path = tmp_path / "read-only-tpch.duckdb"
    connection = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    connection.close()
    before = hashlib.sha256(db_path.read_bytes()).hexdigest()
    monkeypatch.setattr(get_settings(), "duckdb_path", str(db_path))
    seed = Mock(side_effect=AssertionError("existing warehouse must not be opened for write"))
    monkeypatch.setattr(api, "seed_tpch_data", seed)

    api._initialize_warehouse(str(db_path))

    seed.assert_not_called()
    assert hashlib.sha256(db_path.read_bytes()).hexdigest() == before


def test_production_warehouse_requires_checksum_and_never_seeds(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import src.api.main as api
    from src.config import get_settings

    db_path = tmp_path / "missing-production-tpch.duckdb"
    settings = get_settings()
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "duckdb_path", str(db_path))
    monkeypatch.setattr(settings, "duckdb_expected_sha256", None)
    seed = Mock(side_effect=AssertionError("production must never seed TPC-H data"))
    monkeypatch.setattr(api, "seed_tpch_data", seed)

    with pytest.raises(RuntimeError, match="does not match its configured SHA-256"):
        api._initialize_warehouse(str(db_path))

    seed.assert_not_called()
    assert not db_path.exists()


def test_production_warehouse_rejects_a_mismatched_checksum_without_seeding(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import src.api.main as api
    from src.config import get_settings
    from src.utils.tpch_seeder import seed_tpch_data

    db_path = tmp_path / "mismatched-production-tpch.duckdb"
    connection = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    connection.close()
    before = hashlib.sha256(db_path.read_bytes()).hexdigest()
    settings = get_settings()
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "duckdb_path", str(db_path))
    monkeypatch.setattr(settings, "duckdb_expected_sha256", "0" * 64)
    seed = Mock(side_effect=AssertionError("production must never seed TPC-H data"))
    monkeypatch.setattr(api, "seed_tpch_data", seed)

    with pytest.raises(RuntimeError, match="does not match its configured SHA-256"):
        api._initialize_warehouse(str(db_path))

    seed.assert_not_called()
    assert hashlib.sha256(db_path.read_bytes()).hexdigest() == before


def test_production_warehouse_accepts_matching_checksum_without_seeding(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import src.api.main as api
    from src.config import get_settings
    from src.utils.tpch_seeder import seed_tpch_data

    db_path = tmp_path / "verified-production-tpch.duckdb"
    connection = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    connection.close()
    expected_sha256 = hashlib.sha256(db_path.read_bytes()).hexdigest()
    settings = get_settings()
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "duckdb_path", str(db_path))
    monkeypatch.setattr(settings, "duckdb_expected_sha256", expected_sha256.upper())
    seed = Mock(side_effect=AssertionError("production must never seed TPC-H data"))
    monkeypatch.setattr(api, "seed_tpch_data", seed)

    api._initialize_warehouse(str(db_path))

    seed.assert_not_called()
    assert hashlib.sha256(db_path.read_bytes()).hexdigest() == expected_sha256


@pytest.mark.asyncio
async def test_checkpointer_probe_checks_required_tables_and_write_access(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

    import src.api.main as api

    async with AsyncSqliteSaver.from_conn_string(":memory:") as checkpointer:
        await checkpointer.setup()
        monkeypatch.setattr(
            api, "get_shared_async_checkpointer", lambda: checkpointer
        )
        assert await api._checkpointer_ready()

        await checkpointer.conn.execute("PRAGMA query_only = ON")
        assert not await api._checkpointer_ready()
        await checkpointer.conn.execute("PRAGMA query_only = OFF")

        await checkpointer.conn.execute("DROP TABLE writes")
        await checkpointer.conn.commit()
        assert not await api._checkpointer_ready()


@pytest.mark.asyncio
async def test_checkpointer_readiness_rejects_a_read_only_database(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import aiosqlite
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

    import src.api.main as api

    db_path = tmp_path / "checkpoints.sqlite"
    async with AsyncSqliteSaver.from_conn_string(str(db_path)) as writable:
        await writable.setup()

    uri = f"{db_path.as_uri()}?mode=ro&immutable=1"
    async with aiosqlite.connect(uri, uri=True) as connection:
        checkpointer = AsyncSqliteSaver(connection)
        checkpointer.is_setup = True
        monkeypatch.setattr(
            api, "get_shared_async_checkpointer", lambda: checkpointer
        )

        assert await checkpointer.aget_tuple(
            {"configurable": {"thread_id": "__readiness_probe__"}}
        ) is None
        assert not await api._checkpointer_ready()


def test_pending_store_health_probe_reads_its_table(tmp_path: Any) -> None:
    from src.agents.control_pipeline.pending_store import SQLitePendingApprovalStore

    store = SQLitePendingApprovalStore(tmp_path / "pending.sqlite")
    assert store.check_health()


def test_pending_store_readiness_requires_session_ownership_table(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import src.api.main as api
    from src.agents.control_pipeline.pending_store import SQLitePendingApprovalStore

    db_path = tmp_path / "pending.sqlite"
    store = SQLitePendingApprovalStore(db_path)
    with sqlite3.connect(db_path) as connection:
        connection.execute("DROP TABLE session_ownership")
    monkeypatch.setattr(api, "get_pending_store", lambda: store)

    assert not api._pending_store_ready()


def test_pending_store_probe_rejects_a_read_only_database(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from contextlib import contextmanager

    import src.api.main as api
    from src.agents.control_pipeline.pending_store import SQLitePendingApprovalStore

    db_path = tmp_path / "pending.sqlite"
    store = SQLitePendingApprovalStore(db_path)
    uri = f"{db_path.as_uri()}?mode=ro&immutable=1"

    @contextmanager
    def read_only_connection():
        connection = sqlite3.connect(uri, uri=True)
        try:
            yield connection
        finally:
            connection.close()

    monkeypatch.setattr(store, "_connection", read_only_connection)
    monkeypatch.setattr(api, "get_pending_store", lambda: store)

    assert not api._pending_store_ready()
@pytest.mark.asyncio
async def test_ask_query_clear_question_success(api_headers):
    """Kiểm tra Endpoint /api/v1/query/ask xử lý câu hỏi rõ ràng trả về COMPLETED."""
    mock_supervisor_result = {
        "status": "COMPLETED",
        "question": "Top 5 khách hàng chi tiêu lớn nhất",
        "session_id": "sess_test_clear",
        "is_ambiguous": False,
        "final_answer": "Top 5 khách hàng gồm Customer#001, Customer#002...",
        "sql": "SELECT c.c_name, SUM(l.l_extendedprice) AS total_spent FROM customer c JOIN orders o ON c.c_custkey = o.o_custkey JOIN lineitem l ON o.o_orderkey = l.l_orderkey GROUP BY c.c_name ORDER BY total_spent DESC LIMIT 5",
        "data": [
            {"c_name": "Customer#001", "total_spent": 150000.0},
            {"c_name": "Customer#002", "total_spent": 140000.0},
        ],
        "columns": ["c_name", "total_spent"],
        "recharts_config": {"chart_type": "bar", "x_key": "c_name"},
        "execution_time_ms": 120.5,
    }

    with patch(
        "src.api.routes.query.arun_supervisor",
        new_callable=AsyncMock,
        return_value=mock_supervisor_result,
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            headers = await api_headers("Analyst")
            created = await client.post(
                "/api/v1/conversations", headers=headers, json={}
            )
            session_id = created.json()["id"]
            payload = {
                "turn_id": str(uuid.uuid4()),
                "question": "Top 5 khách hàng chi tiêu lớn nhất",
                "session_id": session_id,
                "role": UserRole.ANALYST.value,
            }
            response = await client.post(
                "/api/v1/query/ask", json=payload, headers=headers
            )
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "COMPLETED"
            assert data["session_id"] == session_id
            assert data["is_ambiguous"] is False
            assert "Customer#001" in data["final_answer"]
            assert len(data["data"]) == 2
            assert data["columns"] == ["c_name", "total_spent"]


@pytest.mark.asyncio
async def test_ask_query_ambiguous_question_clarification(api_headers):
    """Kiểm tra Endpoint /api/v1/query/ask xử lý câu hỏi mơ hồ trả về CLARIFICATION_REQUIRED."""
    mock_supervisor_result = {
        "status": "CLARIFICATION_REQUIRED",
        "question": "Doanh thu thế nào?",
        "session_id": "sess_test_clarify",
        "is_ambiguous": True,
        "clarification_question": "Bạn muốn xem doanh thu theo năm hay theo phân khúc?",
        "suggested_options": ["A. Doanh thu theo năm", "B. Doanh thu theo phân khúc"],
        "data": None,
        "columns": None,
        "sql": None,
        "recharts_config": None,
        "execution_time_ms": 45.0,
    }

    with patch(
        "src.api.routes.query.arun_supervisor",
        new_callable=AsyncMock,
        return_value=mock_supervisor_result,
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            headers = await api_headers("Analyst")
            created = await client.post(
                "/api/v1/conversations", headers=headers, json={}
            )
            session_id = created.json()["id"]
            payload = {
                "turn_id": str(uuid.uuid4()),
                "question": "Doanh thu thế nào?",
                "session_id": session_id,
            }
            response = await client.post(
                "/api/v1/query/ask", json=payload, headers=headers
            )
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "CLARIFICATION_REQUIRED"
            assert data["is_ambiguous"] is True
            assert (
                data["clarification_question"]
                == mock_supervisor_result["clarification_question"]
            )
            assert len(data["suggested_options"]) == 2
            assert data["data"] is None


@pytest.mark.asyncio
async def test_ask_query_validation_error_empty_question(api_headers):
    """Kiểm tra validation lỗi 422 Unprocessable Entity khi question rỗng."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        payload = {"question": ""}
        response = await client.post(
            "/api/v1/query/ask", json=payload, headers=await api_headers("Analyst")
        )
        assert response.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("account_role", "payload_role"), [("Analyst", "Admin"), ("Admin", "Analyst")]
)
async def test_ask_query_uses_account_role(api_headers, account_role, payload_role):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        with patch(
            "src.api.routes.query.arun_supervisor",
            new_callable=AsyncMock,
            return_value={"status": "COMPLETED"},
        ) as agent:
            headers = await api_headers(account_role)
            created = await client.post(
                "/api/v1/conversations", headers=headers, json={}
            )
            response = await client.post(
                "/api/v1/query/ask",
                headers=headers,
                json={
                    "question": "Doanh thu?",
                    "session_id": created.json()["id"],
                    "turn_id": str(uuid.uuid4()),
                    "role": payload_role,
                    "user_id": "ignored",
                },
            )
    assert response.status_code == 200
    context = agent.await_args.kwargs["user_context"]
    assert context.role.value == account_role
    assert context.user_id != "ignored"


@pytest.mark.asyncio
async def test_approve_query_requires_turn_and_approval_ids(api_headers):
    """Kiểm tra Endpoint /api/v1/query/approve chặn người dùng không có quyền ADMIN."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        payload = {
            "session_id": "sess_hitl_001",
            "approved": True,
        }
        # Gọi không có header Admin (mặc định Analyst)
        response = await client.post(
            "/api/v1/query/approve", json=payload, headers=await api_headers("Analyst")
        )
        assert response.status_code == 422


@pytest.mark.asyncio
async def test_approve_missing_conversation_success(api_headers):
    """Kiểm tra Endpoint /api/v1/query/approve tiếp nhận quyết định duyệt HITL từ Admin."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        payload = {
            "session_id": "sess_hitl_001",
            "turn_id": "00000000-0000-0000-0000-000000000001",
            "approval_id": "missing",
            "approved": True,
        }
        response = await client.post(
            "/api/v1/query/approve",
            json=payload,
            headers=await api_headers("Admin"),
        )
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_approve_missing_conversation_rejection(api_headers):
    """Kiểm tra Endpoint /api/v1/query/approve tiếp nhận quyết định từ chối HITL từ Admin."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        payload = {
            "session_id": "sess_hitl_002",
            "turn_id": "00000000-0000-0000-0000-000000000001",
            "approval_id": "missing",
            "approved": False,
            "rejection_reason": "Chi phí quét vượt ngân sách dự toán",
        }
        response = await client.post(
            "/api/v1/query/approve",
            json=payload,
            headers=await api_headers("Admin"),
        )
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_approve_query_success_with_pending_execution(
    api_headers, bind_pending_turn
):
    """Kiểm tra Endpoint /api/v1/query/approve thực thi câu SQL từ PendingApprovalStore khi Admin duyệt."""
    from src.agents.control_pipeline.pending_store import (
        get_pending_approval,
        save_pending_approval,
    )
    from src.models.rbac import UserContext

    user_context = UserContext(
        user_id="user_test",
        session_id="sess_hitl_exec",
        role=UserRole.ANALYST,
    )
    saved = save_pending_approval(
        session_id="sess_hitl_exec",
        sql="SELECT c_custkey FROM customer LIMIT 2",
        estimated_bytes=50000,
        user_context=user_context,
    )

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        owner_headers = await bind_pending_turn(saved)
        payload = {
            "session_id": "sess_hitl_exec",
            "approval_id": saved.approval_id,
            "turn_id": saved.turn_id,
            "approved": True,
        }
        other = await client.post(
            "/api/v1/query/approve",
            json=payload,
            headers=await api_headers("Admin"),
        )
        assert other.status_code == 404
        response = await client.post(
            "/api/v1/query/approve",
            json=payload,
            headers=owner_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["approved"] is True
        assert data["session_id"] == "sess_hitl_exec"
        assert data["status"] == "SUCCESS"
        assert len(data["data"]) == 2

        # Kiểm tra trạng thái pending đã chuyển thành APPROVED
        saved = get_pending_approval("sess_hitl_exec")
        assert saved is not None
        assert saved.status == "APPROVED"


@pytest.mark.asyncio
@pytest.mark.parametrize("session_id", ["!!!", "sess_hist_001", "sess_hist_002"])
async def test_query_history_endpoint(session_id):
    """Kiểm tra Endpoint /api/v1/query/history đọc lịch sử phiên truy vấn."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(
            "/api/v1/query/history", params={"session_id": session_id}
        )
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_audit_logs_admin_authorized(api_headers):
    """Kiểm tra Endpoint /api/v1/audit/logs cho phép người dùng vai trò ADMIN."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Admin")
        response = await client.get("/api/v1/audit/logs", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "total" in data
        assert "logs" in data
        assert isinstance(data["logs"], list)


@pytest.mark.asyncio
async def test_audit_logs_analyst_forbidden(api_headers):
    """Kiểm tra Endpoint /api/v1/audit/logs chặn người dùng vai trò ANALYST với mã 403."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        response = await client.get("/api/v1/audit/logs", headers=headers)
        assert response.status_code == 403
        data = response.json()
        assert "quyền truy cập bị từ chối" in data["detail"].lower()


@pytest.mark.asyncio
async def test_admin_header_cannot_authenticate():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(
            "/api/v1/audit/logs",
            headers={"X-User-Role": "Admin", "X-Admin-Token": "legacy"},
        )
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.asyncio
async def test_session_ownership_cross_user_access_blocked(api_headers):
    """Kiểm tra chặn truy cập chéo phiên (session hijacking) giữa 2 người dùng khác nhau."""
    mock_result = {
        "status": "COMPLETED",
        "question": "Câu hỏi test",
        "session_id": "sess_alice_secret",
        "is_ambiguous": False,
        "final_answer": "Trả lời",
        "execution_time_ms": 10.0,
    }

    with patch(
        "src.api.routes.query.arun_supervisor",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            owner_headers = await api_headers("Analyst")
            created = await client.post(
                "/api/v1/conversations", headers=owner_headers, json={}
            )
            session_id = created.json()["id"]
            resp_alice = await client.post(
                "/api/v1/query/ask",
                json={
                    "question": "Doanh thu",
                    "session_id": session_id,
                    "turn_id": str(uuid.uuid4()),
                },
                headers=owner_headers,
            )
            assert resp_alice.status_code == 200

            # Bob cố tình can thiệp vào phiên của Alice
            resp_bob = await client.post(
                "/api/v1/query/ask",
                json={
                    "question": "Doanh thu",
                    "session_id": session_id,
                    "turn_id": str(uuid.uuid4()),
                },
                headers=await api_headers("Analyst"),
            )
            assert resp_bob.status_code == 404


def test_production_startup_validation_fail_closed():
    from pydantic import ValidationError

    from src.config import Settings

    for key in (
        "",
        "short",
        "querypilot_jwt_secret_key_production_2026_min_32_characters",
    ):
        with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
            Settings(app_env="production", jwt_secret_key=key)

    with pytest.raises(ValidationError, match="ENABLE_DEMO_AUTH"):
        Settings(app_env="production", enable_demo_auth=True)


@pytest.mark.asyncio
async def test_approve_idempotent_duplicate_request(api_headers, bind_pending_turn):
    """Kiểm tra tính Idempotent của /approve: gọi lần 2 không chạy lại query, trả ALREADY_APPROVED."""
    from src.agents.control_pipeline.pending_store import (
        clear_all_pending_approvals,
        save_pending_approval,
    )
    from src.models.rbac import UserContext

    clear_all_pending_approvals()
    user_context = UserContext(
        user_id="user_idem",
        session_id="sess_idempotent_test",
        role=UserRole.ANALYST,
    )
    saved = save_pending_approval(
        session_id="sess_idempotent_test",
        sql="SELECT c_custkey FROM customer LIMIT 1",
        estimated_bytes=1000,
        user_context=user_context,
    )

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        owner_headers = await bind_pending_turn(saved)
        payload = {
            "session_id": "sess_idempotent_test",
            "approval_id": saved.approval_id,
            "turn_id": saved.turn_id,
            "approved": True,
        }

        # Lần 1: Thực thi thành công
        resp_1 = await client.post(
            "/api/v1/query/approve",
            json=payload,
            headers=owner_headers,
        )
        assert resp_1.status_code == 200
        data_1 = resp_1.json()
        assert data_1["status"] == "SUCCESS"
        assert len(data_1["data"]) == 1

        # Lần 2: Gọi lại cùng approval_id -> ALREADY_APPROVED không chạy lại SQL
        resp_2 = await client.post(
            "/api/v1/query/approve",
            json=payload,
            headers=owner_headers,
        )
        assert resp_2.status_code == 200
        data_2 = resp_2.json()
        assert data_2["status"] == "SUCCESS"
        assert data_2["data"] == data_1["data"]
        assert data_2["turn"] == data_1["turn"]


@pytest.mark.asyncio
async def test_resource_approval_expiry_and_cancel(monkeypatch, bind_pending_turn, api_db):
    from src.agents.control_pipeline.pending_store import (
        PendingApproval,
        get_pending_store,
    )

    store = get_pending_store()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        for offset, expected in [(899.999, "REJECTED"), (900, "EXPIRED")]:
            pending = PendingApproval(
                session_id=f"expiry-{offset}",
                sql="SELECT 1",
                created_at=1000,
            )
            headers = await bind_pending_turn(pending)
            payload = {
                "session_id": pending.session_id,
                "turn_id": pending.turn_id,
                "approval_id": pending.approval_id,
                "approved": False,
            }
            with monkeypatch.context() as clock_patch:
                clock_patch.setattr("time.time", lambda offset=offset: 1000 + offset)
                for decision in [False, True]:
                    response = await client.post(
                        "/api/v1/query/approve",
                        headers=headers,
                        json={**payload, "approved": decision},
                    )
                    assert response.status_code == 200
                    assert response.json()["status"] == expected
                    assert response.json()["approved"] is False
                detail = await client.get(
                    f"/api/v1/conversations/{pending.session_id}",
                    headers=headers,
                )
                assert detail.json()["active_turn_id"] is None
                assert store.get(approval_id=pending.approval_id).status == expected


@pytest.mark.asyncio
async def test_resource_approval_concurrent_cancel_observes_claim(
    monkeypatch,
    bind_pending_turn,
):
    from src.agents.control_pipeline.pending_store import (
        PendingApproval,
        get_pending_store,
    )

    pending = PendingApproval(session_id="concurrent-approval", sql="SELECT 1")
    headers = await bind_pending_turn(pending)
    started = asyncio.Event()
    release = asyncio.Event()

    async def execute_once(claim, _context):
        started.set()
        await release.wait()
        assert get_pending_store().transition_chat(
            claim, "FAILED", result={"status": "DB_ERROR", "approved": True}
        )

    monkeypatch.setattr("src.api.routes.query.continue_approval", execute_once)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        payload = {
            "session_id": pending.session_id,
            "turn_id": pending.turn_id,
            "approval_id": pending.approval_id,
        }
        approved = asyncio.create_task(
            client.post(
                "/api/v1/query/approve",
                headers=headers,
                json={**payload, "approved": True},
            )
        )
        try:
            await asyncio.wait_for(started.wait(), timeout=5)
            cancelled = await client.post(
                "/api/v1/query/approve",
                headers=headers,
                json={**payload, "approved": False},
            )
            assert cancelled.json()["status"] == "PROCESSING"
            assert cancelled.json()["approved"] is True
        finally:
            release.set()
            response = await approved
        assert response.json()["status"] == "DB_ERROR"


@pytest.mark.asyncio
async def test_approve_mismatched_session_and_approval_id(api_headers):
    """Kiểm tra từ chối yêu cầu /approve khi approval_id không thuộc session_id chỉ định."""
    from src.agents.control_pipeline.pending_store import save_pending_approval

    saved = save_pending_approval(
        session_id="sess_legit_alpha",
        sql="SELECT 1",
        estimated_bytes=100,
    )

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        # Gửi approval_id của Alpha nhưng khai session_id là Beta
        payload = {
            "session_id": "sess_spoofed_beta",
            "approval_id": saved.approval_id,
            "turn_id": "00000000-0000-0000-0000-000000000001",
            "approved": True,
        }
        response = await client.post(
            "/api/v1/query/approve",
            json=payload,
            headers=await api_headers("Admin"),
        )
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_session_ownership_anonymous_cannot_hijack_registered_session(
    api_headers,
):
    """Kiểm tra anonymous không thể chiếm hoặc truy cập phiên đã được sở hữu bởi user có định danh."""
    mock_result = {
        "status": "COMPLETED",
        "question": "Câu hỏi test",
        "session_id": "sess_alice_owned",
        "is_ambiguous": False,
        "final_answer": "Trả lời",
        "execution_time_ms": 10.0,
    }

    with patch(
        "src.api.routes.query.arun_supervisor",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            owner_headers = await api_headers("Analyst")
            created = await client.post(
                "/api/v1/conversations", headers=owner_headers, json={}
            )
            session_id = created.json()["id"]
            resp_alice = await client.post(
                "/api/v1/query/ask",
                json={
                    "question": "Doanh thu",
                    "session_id": session_id,
                    "turn_id": str(uuid.uuid4()),
                },
                headers=owner_headers,
            )
            assert resp_alice.status_code == 200

            # Anonymous cố gắng truy cập phiên của Alice
            resp_anon = await client.post(
                "/api/v1/query/ask",
                json={
                    "question": "Doanh thu",
                    "session_id": session_id,
                    "turn_id": str(uuid.uuid4()),
                },
                headers={"X-User-Id": "anonymous_user"},
            )
            assert resp_anon.status_code == 401


@pytest.mark.asyncio
async def test_session_token_is_ignored_and_not_returned(api_headers):
    with patch(
        "src.api.routes.query.arun_supervisor",
        new_callable=AsyncMock,
        return_value={"status": "COMPLETED"},
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            headers = await api_headers("Analyst")
            created = await client.post(
                "/api/v1/conversations", headers=headers, json={}
            )
            for legacy_token in (None, "obsolete"):
                response = await client.post(
                    "/api/v1/query/ask",
                    headers=headers,
                    json={
                        "session_id": created.json()["id"],
                        "turn_id": str(uuid.uuid4()),
                        "question": "Doanh thu",
                        "session_token": legacy_token,
                    },
                )
                assert response.status_code == 200
                assert "session_token" not in response.json()
                assert "X-Session-Token" not in response.headers


@pytest.mark.asyncio
async def test_approve_query_unexpected_db_crash_marks_failed(
    api_headers, bind_pending_turn
):
    """Kiểm tra khi DB gặp crash/exception trong lúc execute phê duyệt, status chuyển sang FAILED tránh zombie PROCESSING lock."""
    from src.agents.control_pipeline.pending_store import (
        get_pending_approval,
        save_pending_approval,
    )
    from src.models.rbac import UserContext
    from src.utils.db_connector import get_duckdb_connector

    assert "execute_query" not in vars(get_duckdb_connector())

    user_context = UserContext(
        user_id="user_test",
        session_id="sess_crash_test",
        role=UserRole.ANALYST,
    )
    appr = save_pending_approval(
        session_id="sess_crash_test",
        sql="SELECT c_custkey FROM customer LIMIT 1",
        estimated_bytes=50000,
        user_context=user_context,
    )

    with patch(
        "src.utils.db_connector.DuckDBConnector.execute_query",
        side_effect=RuntimeError("DuckDB out of memory error!"),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            owner_headers = await bind_pending_turn(appr)
            payload = {
                "session_id": "sess_crash_test",
                "approval_id": appr.approval_id,
                "turn_id": appr.turn_id,
                "approved": True,
            }
            response = await client.post(
                "/api/v1/query/approve",
                json=payload,
                headers=owner_headers,
            )
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "FAILED"
            assert "Lỗi khi thực thi truy vấn" in data["message"]

            # Kiểm tra trạng thái pending trong DB đã được cập nhật FAILED, không kẹt PROCESSING
            saved = get_pending_approval("sess_crash_test")
            assert saved is not None
            assert saved.status == "FAILED"
            assert saved.execution_result["status"] == "FAILED"


@pytest.fixture
def isolated_lifespan(monkeypatch: pytest.MonkeyPatch) -> Generator[None, None, None]:
    """Use a live memory saver without warehouse, application, or model I/O."""
    import src.api.main as api
    from src.agents import supervisor
    from src.config import Settings
    from src.services import llm_service

    settings = Settings(
        _env_file=None,
        app_env="testing",
        llm_provider="openai",
        tier1_model="gpt-4o",
        tier2_model="gpt-4o-mini",
        openai_api_key=None,
        checkpoints_db_path=":memory:",
        duckdb_path=":memory:",
        database_url="sqlite+aiosqlite:///:memory:",
        enable_context_summarization=False,
        enable_trace_logging=False,
    )
    for module in (api, supervisor, llm_service):
        monkeypatch.setattr(module, "get_settings", lambda: settings)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_ADMIN_KEY", raising=False)

    # Lifespan normally resolves file paths; keep its saver on SQLite's memory URI.
    memory_path = MagicMock()
    memory_path.resolve.return_value = memory_path
    memory_path.__str__.return_value = ":memory:"
    monkeypatch.setattr(api, "Path", Mock(return_value=memory_path))
    seed = Mock(return_value=Mock())
    init_db = AsyncMock()
    monkeypatch.setattr(api, "seed_tpch_data", seed)
    monkeypatch.setattr(api, "init_db", init_db)

    forbidden_io = Mock(
        side_effect=AssertionError("Configured resources are forbidden")
    )
    for target in (
        "src.agents.supervisor.get_default_checkpointer",
        "src.database.session.get_engine",
        "src.utils.tpch_seeder.seed_tpch_data",
        "duckdb.connect",
        "src.services.llm_service.init_chat_model",
        "langchain_core.language_models.chat_models.BaseChatModel.invoke",
        "langchain_core.language_models.chat_models.BaseChatModel.ainvoke",
    ):
        monkeypatch.setattr(target, forbidden_io)
    sqlite_connect = sqlite3.connect

    def connect_memory_only(
        database: str, *args: Any, **kwargs: Any
    ) -> sqlite3.Connection:
        assert database == ":memory:", "Lifespan must not open a checkpoint file"
        return sqlite_connect(database, *args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", connect_memory_only)
    supervisor.reset_supervisor_agent_singleton()
    try:
        yield
    finally:
        supervisor.reset_supervisor_agent_singleton()
        seed.assert_called_once_with(db_path=":memory:", scale_factor=0.1)
        seed.return_value.close.assert_called_once_with()
        init_db.assert_awaited_once_with()
        forbidden_io.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("shutdown_error", [None, RuntimeError, asyncio.CancelledError])
async def test_lifespan_resilient_to_missing_llm_credentials(
    isolated_lifespan: None,
    caplog: pytest.LogCaptureFixture,
    shutdown_error: type[BaseException] | None,
) -> None:
    """Missing credentials must not abort startup or leak a saver on shutdown."""
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

    from src.agents import supervisor
    from src.api.main import lifespan

    config = {"configurable": {"thread_id": "lifespan-probe"}}
    expected_exit = (
        pytest.raises(shutdown_error, match="lifespan aborted")
        if shutdown_error
        else nullcontext()
    )
    with expected_exit:
        async with lifespan(app):
            cp = supervisor.get_shared_async_checkpointer()
            assert isinstance(cp, AsyncSqliteSaver)
            assert await cp.aget_tuple(config) is None
            assert supervisor._shared_supervisor_agent is None
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                assert (await client.get("/health")).status_code == 200
            if shutdown_error:
                raise shutdown_error("lifespan aborted")

    assert "Missing credentials" in caplog.text
    assert supervisor.get_shared_async_checkpointer() is None
    assert supervisor._shared_supervisor_agent is None
    with pytest.raises(ValueError, match="no active connection"):
        await cp.aget_tuple(config)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "init_error",
    [RuntimeError("database unavailable"), ValueError("invalid database URL")],
)
async def test_lifespan_keeps_liveness_when_application_db_init_fails(
    isolated_lifespan: None,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    init_error: Exception,
) -> None:
    import src.api.main as api
    from src.api.main import lifespan

    api.init_db.side_effect = init_error
    monkeypatch.setattr(api, "_warehouse_ready", lambda: True)
    monkeypatch.setattr(api, "_checkpointer_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_pending_store_ready", lambda: True)

    async with lifespan(app), AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        assert (await client.get("/health")).status_code == 200
        response = await client.get("/ready")
        assert response.status_code == 503
        assert response.json()["checks"]["application_database"] == "unavailable"

    assert "backend sẽ sống nhưng chưa sẵn sàng" in caplog.text


@pytest.mark.asyncio
async def test_lifespan_keeps_liveness_when_checkpointer_init_fails(
    isolated_lifespan: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import src.api.main as api
    from src.api.main import lifespan

    monkeypatch.setattr(
        api.AsyncSqliteSaver,
        "from_conn_string",
        Mock(side_effect=sqlite3.OperationalError("checkpoint unavailable")),
    )
    monkeypatch.setattr(api, "_application_database_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_warehouse_ready", lambda: True)
    monkeypatch.setattr(api, "_pending_store_ready", lambda: True)

    async with lifespan(app), AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        assert (await client.get("/health")).status_code == 200
        response = await client.get("/ready")
        assert response.status_code == 503
        assert response.json()["checks"]["checkpointer"] == "unavailable"


@pytest.mark.asyncio
async def test_lifespan_keeps_liveness_when_checkpoint_directory_is_unavailable(
    isolated_lifespan: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import src.api.main as api
    from src.api.main import lifespan

    api.init_db.side_effect = RuntimeError("database unavailable")
    monkeypatch.setattr(api, "_application_database_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_warehouse_ready", lambda: True)
    monkeypatch.setattr(api, "_pending_store_ready", lambda: True)
    api.Path.return_value.parent.mkdir.side_effect = PermissionError(
        "checkpoint path unavailable"
    )

    async with lifespan(app), AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        assert (await client.get("/health")).status_code == 200
        response = await client.get("/ready")
        assert response.status_code == 503
        assert response.json()["checks"]["checkpointer"] == "unavailable"


def test_supervisor_singleton_checkpointer_override_isolation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A private saver must not replace the offline application graph."""
    from langchain_core.language_models.fake_chat_models import FakeListChatModel
    from langgraph.checkpoint.memory import MemorySaver

    from src.agents.supervisor import (
        get_supervisor_agent_singleton,
        reset_supervisor_agent_singleton,
        set_shared_async_checkpointer,
    )

    forbidden_io = Mock(
        side_effect=AssertionError("Configured resources are forbidden")
    )
    for target in (
        "sqlite3.connect",
        "duckdb.connect",
        "src.agents.supervisor.get_default_checkpointer",
        "src.database.session.get_engine",
        "src.services.llm_service.init_chat_model",
    ):
        monkeypatch.setattr(target, forbidden_io)
    monkeypatch.setattr(
        "src.agents.supervisor.get_chat_model",
        Mock(return_value=FakeListChatModel(responses=["offline"])),
    )
    reset_supervisor_agent_singleton()
    shared_saver = MemorySaver()
    override_saver = MemorySaver()

    try:
        set_shared_async_checkpointer(shared_saver)
        default_graph = get_supervisor_agent_singleton()
        assert default_graph.checkpointer is shared_saver

        override_graph = get_supervisor_agent_singleton(checkpointer=override_saver)
        assert override_graph.checkpointer is override_saver
        assert override_graph is not default_graph

        later_default_graph = get_supervisor_agent_singleton()
        assert later_default_graph.checkpointer is shared_saver
        assert later_default_graph is default_graph
    finally:
        reset_supervisor_agent_singleton()
        forbidden_io.assert_not_called()
