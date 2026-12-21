"""Isolated end-to-end API and task hydration tests for G1-T4 approval-resume invalidation."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import duckdb
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import update

from src.agents.analytics import task_executor
from src.agents.analytics.response_synthesizer import ResponseSynthesizer
from src.agents.control_pipeline import pending_store as pending_store_mod
from src.agents.control_pipeline.pending_store import (
    PendingApproval,
    SQLitePendingApprovalStore,
)
from src.api.main import app
from src.config import get_settings
from src.database.models import SQLRun
from src.database.session import get_session_factory
from src.models.artifacts import (
    AnalysisTask,
    ArtifactSpec,
    SynthesisDecision,
)
from src.models.rbac import UserContext, UserRole
from src.models.state import SQLGenerationResult
from src.utils import audit_logger as audit_logger_mod
from src.utils import db_connector, schema_context
from src.utils.ast_sanitizer import sanitize_and_validate_sql
from src.utils.audit_logger import AuditLogger
from src.utils.db_connector import DuckDBConnector
from src.utils.numeric_values import DATA_ENCODING_TYPED_V1, DATA_SCHEMA_VERSION
from src.utils.tpch_seeder import seed_tpch_data

EXACT_DECIMAL_TEXT = "12345678901234567890.1234"
EXACT_DECIMAL_TYPE = {"type": "decimal", "precision": 38, "scale": 4}
_DEFAULT_LIMIT = get_settings().default_row_limit
EXACT_SQL_NONEMPTY = (
    sanitize_and_validate_sql(
        f"SELECT CAST('{EXACT_DECIMAL_TEXT}' AS DECIMAL(38,4)) AS exact_val FROM region LIMIT 1",
        default_limit=_DEFAULT_LIMIT,
    ).sanitized_sql
    or f"SELECT CAST('{EXACT_DECIMAL_TEXT}' AS DECIMAL(38, 4)) AS exact_val FROM region LIMIT 1"
)
EXACT_SQL_EMPTY = (
    sanitize_and_validate_sql(
        f"SELECT CAST('{EXACT_DECIMAL_TEXT}' AS DECIMAL(38,4)) AS exact_val "
        "FROM region WHERE LENGTH(r_comment) < 0",
        default_limit=_DEFAULT_LIMIT,
    ).sanitized_sql
    or f"SELECT CAST('{EXACT_DECIMAL_TEXT}' AS DECIMAL(38, 4)) AS exact_val "
    "FROM region WHERE LENGTH(r_comment) < 0"
)


class _WarehouseCallCounter:
    def __init__(self) -> None:
        self.estimate_calls = 0
        self.execute_calls = 0

    def reset(self) -> None:
        self.estimate_calls = 0
        self.execute_calls = 0


def _fake_synthesizer_model(monkeypatch: pytest.MonkeyPatch, target_task_id: str = "task_1") -> None:
    class _StructuredRunner:
        async def ainvoke(self, *_args, **_kwargs) -> SynthesisDecision:
            return SynthesisDecision(
                direct_answer="Kết quả kiểm thử",
                detailed_insight=[],
                selected_artifacts=[
                    ArtifactSpec(
                        artifact_type="table",
                        target_task_id=target_task_id,
                        table_title="Bảng kiểm thử",
                    )
                ],
            )

    class _FakeModel:
        def with_structured_output(self, _schema):
            return _StructuredRunner()

    monkeypatch.setattr(ResponseSynthesizer, "_get_model", lambda self: _FakeModel())


@pytest.fixture
def isolated_t4_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, api_db: None
) -> Iterator[SimpleNamespace]:
    """Isolate file-backed DuckDB, pending SQLite store, audit log, and call counters."""
    db_path = tmp_path / "warehouse.duckdb"
    seeded = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    seeded.close()

    opened_connectors: list[DuckDBConnector] = []
    initial_connector = DuckDBConnector(db_path=str(db_path), read_only=True)
    opened_connectors.append(initial_connector)

    store = SQLitePendingApprovalStore(db_path=tmp_path / "pending.sqlite")
    audit = AuditLogger(log_file_path=str(tmp_path / "audit.jsonl"))
    settings = get_settings()

    monkeypatch.setattr(settings, "duckdb_path", str(db_path))
    monkeypatch.setattr(
        settings, "pending_approvals_db_path", str(tmp_path / "pending.sqlite")
    )
    monkeypatch.setattr(settings, "checkpoints_db_path", str(tmp_path / "checkpoints.sqlite"))
    monkeypatch.setattr(settings, "hitl_rows_threshold", 0)

    monkeypatch.setattr(pending_store_mod, "_DEFAULT_STORE", store)
    monkeypatch.setattr(audit_logger_mod, "_default_audit_logger", audit)
    monkeypatch.setattr(db_connector, "_default_duckdb_connector", initial_connector)
    monkeypatch.setattr(db_connector, "_last_reconnect_at", 0.0)
    monkeypatch.setattr(db_connector, "_last_reconnect_result", None)
    monkeypatch.setattr(
        "src.agents.control_pipeline.nodes.get_duckdb_connector",
        lambda: db_connector.get_duckdb_connector(),
    )

    counter = _WarehouseCallCounter()
    orig_estimate = DuckDBConnector.estimate_query_cost
    orig_execute = DuckDBConnector.execute_query

    def counted_estimate(self: DuckDBConnector, sql: str, max_budget_bytes: int | None = None):
        counter.estimate_calls += 1
        return orig_estimate(self, sql, max_budget_bytes=max_budget_bytes)

    def counted_execute(self: DuckDBConnector, sql: str, timeout_seconds: int = 30):
        counter.execute_calls += 1
        return orig_execute(self, sql, timeout_seconds=timeout_seconds)

    monkeypatch.setattr(DuckDBConnector, "estimate_query_cost", counted_estimate)
    monkeypatch.setattr(DuckDBConnector, "execute_query", counted_execute)

    try:
        yield SimpleNamespace(
            tmp_path=tmp_path,
            db_path=db_path,
            wal_path=Path(f"{db_path}.wal"),
            connector=initial_connector,
            opened_connectors=opened_connectors,
            store=store,
            audit=audit,
            counter=counter,
        )
    finally:
        current = db_connector._default_duckdb_connector
        if current is not None and current not in opened_connectors:
            opened_connectors.append(current)
        for conn in opened_connectors:
            conn.close()
        db_connector._default_duckdb_connector = None


def _bump_net_revenue_version(monkeypatch: pytest.MonkeyPatch, new_version: str = "9.9.9") -> None:
    orig_get_metrics = schema_context.get_semantic_metrics

    def bumped_metrics():
        metrics = orig_get_metrics()
        first_key = min(metrics)
        metrics[first_key] = replace(metrics[first_key], version=new_version)
        return metrics

    monkeypatch.setattr(schema_context, "get_semantic_metrics", bumped_metrics)


def _apply_mutation(
    scenario: str,
    env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[str, duckdb.DuckDBPyConnection | None]:
    extra_mem_conn: duckdb.DuckDBPyConnection | None = None
    if scenario == "db_file_mutated":
        active = db_connector._default_duckdb_connector
        if active is not None:
            active.close()
        other_db = env.tmp_path / "mutated.duckdb"
        conn = seed_tpch_data(db_path=str(other_db), scale_factor=0.01)
        conn.execute("INSERT INTO region VALUES (99, 'MUTATED', 'changed')")
        conn.close()
        other_db.replace(env.db_path)
        reopened = DuckDBConnector(db_path=str(env.db_path), read_only=True)
        env.opened_connectors.append(reopened)
        monkeypatch.setattr(db_connector, "_default_duckdb_connector", reopened)
        expected = "source_snapshot_mismatch"
    elif scenario == "wal_added":
        env.wal_path.write_bytes(b"wal-frame-1")
        expected = "source_snapshot_mismatch"
    elif scenario == "wal_modified":
        env.wal_path.write_bytes(b"wal-frame-2-updated")
        expected = "source_snapshot_mismatch"
    elif scenario == "connector_reconnected":
        monkeypatch.setattr(db_connector, "_last_reconnect_at", 0.0)
        monkeypatch.setattr(db_connector, "_last_reconnect_result", None)
        assert db_connector.reconnect_duckdb_connector() is True
        expected = "source_generation_mismatch"
    elif scenario == "source_id_swapped":
        alt_db = env.tmp_path / "alternate.duckdb"
        seeded = seed_tpch_data(db_path=str(alt_db), scale_factor=0.01)
        seeded.close()
        swapped = DuckDBConnector(db_path=str(alt_db), read_only=True)
        env.opened_connectors.append(swapped)
        monkeypatch.setattr(db_connector, "_default_duckdb_connector", swapped)
        expected = "source_id_mismatch"
    elif scenario == "untrusted_current_connector":
        extra_mem_conn = seed_tpch_data(db_path=":memory:", scale_factor=0.01)
        untrusted = DuckDBConnector(connection=extra_mem_conn)
        env.opened_connectors.append(untrusted)
        monkeypatch.setattr(db_connector, "_default_duckdb_connector", untrusted)
        expected = "source_untrusted"
    elif scenario == "metric_version_bumped":
        _bump_net_revenue_version(monkeypatch)
        expected = "metric_version_mismatch"
    else:
        raise AssertionError(f"Unsupported scenario: {scenario}")
    return expected, extra_mem_conn


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("sql", "expected_rows"),
    [
        (EXACT_SQL_NONEMPTY, [{"exact_val": EXACT_DECIMAL_TEXT}]),
        (EXACT_SQL_EMPTY, []),
    ],
)
async def test_chat_approval_unchanged_source_preserves_decimal_and_empty_typed_v1(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    bind_pending_turn,
    sql: str,
    expected_rows: list[dict[str, str]],
) -> None:
    _fake_synthesizer_model(monkeypatch, target_task_id="task_1")
    pending = PendingApproval(session_id=f"chat-ok-{uuid.uuid4().hex}", sql=sql)
    headers = await bind_pending_turn(pending)
    isolated_t4_env.counter.reset()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        payload = {
            "session_id": pending.session_id,
            "turn_id": pending.turn_id,
            "approval_id": pending.approval_id,
            "approved": True,
        }
        first = await client.post("/api/v1/query/approve", headers=headers, json=payload)
        assert first.status_code == 200
        body_1 = first.json()
        assert body_1["approved"] is True
        assert body_1["status"] == "SUCCESS"
        turn_1 = body_1["turn"]
        assert turn_1["status"] == "COMPLETED"
        assert turn_1["data"] == expected_rows
        assert turn_1["data_schema_version"] == DATA_SCHEMA_VERSION
        assert turn_1["data_encoding"] == DATA_ENCODING_TYPED_V1
        assert turn_1["column_types"]["exact_val"] == EXACT_DECIMAL_TYPE
        if expected_rows:
            assert Decimal(turn_1["data"][0]["exact_val"]) == Decimal(EXACT_DECIMAL_TEXT)

        assert isolated_t4_env.counter.execute_calls == 1

        replay = await client.post("/api/v1/query/approve", headers=headers, json=payload)
        assert replay.status_code == 200
        assert replay.json()["turn"] == turn_1
        assert isolated_t4_env.counter.execute_calls == 1

        conv = await client.get(
            f"/api/v1/conversations/{pending.session_id}", headers=headers
        )
        assert conv.status_code == 200
        conv_json = conv.json()
        assert conv_json["active_turn_id"] is None
        assistant_meta = next(
            msg["metadata_json"]
            for msg in conv_json["messages"]
            if msg["sender"] == "assistant"
        )
        assert assistant_meta["data"] == expected_rows
        assert assistant_meta["data_schema_version"] == DATA_SCHEMA_VERSION
        assert assistant_meta["data_encoding"] == DATA_ENCODING_TYPED_V1
        assert assistant_meta["column_types"]["exact_val"] == EXACT_DECIMAL_TYPE


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "scenario",
    [
        "db_file_mutated",
        "wal_added",
        "wal_modified",
        "connector_reconnected",
        "source_id_swapped",
        "untrusted_current_connector",
        "metric_version_bumped",
        "provenance_missing",
        "corrupted_sqlite_provenance",
        "provenance_conflict",
    ],
)
async def test_chat_approval_invalidation_fail_closed_matrix(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    bind_pending_turn,
    scenario: str,
) -> None:
    if scenario == "wal_modified":
        isolated_t4_env.wal_path.write_bytes(b"wal-frame-1")

    pending = PendingApproval(
        session_id=f"chat-inv-{scenario}-{uuid.uuid4().hex}",
        sql=EXACT_SQL_NONEMPTY,
    )
    headers = await bind_pending_turn(pending)

    extra_mem_conn: duckdb.DuckDBPyConnection | None = None
    try:
        if scenario == "provenance_missing":
            pending.source_identity = None
            pending.snapshot["source_identity"] = None
            isolated_t4_env.store.save(pending)
            expected_reason = "approval_source_provenance_missing"
        elif scenario == "corrupted_sqlite_provenance":
            with isolated_t4_env.store._connection() as conn:
                conn.execute(
                    "UPDATE pending_approvals SET source_identity = ? WHERE approval_id = ?",
                    ("{corrupt-json", pending.approval_id),
                )
                conn.commit()
            expected_reason = "approval_source_provenance_invalid"
        elif scenario == "provenance_conflict":
            pending.snapshot["source_identity"] = {
                **pending.source_identity,
                "snapshot_fingerprint": "sha256:conflicting",
            }
            isolated_t4_env.store.save(pending)
            expected_reason = "approval_source_provenance_conflict"
        else:
            expected_reason, extra_mem_conn = _apply_mutation(
                scenario, isolated_t4_env, monkeypatch
            )

        pipeline_spy = Mock(side_effect=AssertionError("run_control_pipeline must not run"))
        monkeypatch.setattr(
            "src.agents.control_pipeline.run_control_pipeline", pipeline_spy
        )
        isolated_t4_env.counter.reset()

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            payload = {
                "session_id": pending.session_id,
                "turn_id": pending.turn_id,
                "approval_id": pending.approval_id,
                "approved": True,
            }
            first = await client.post(
                "/api/v1/query/approve", headers=headers, json=payload
            )
            assert first.status_code == 200
            data_1 = first.json()
            assert data_1["approved"] is False
            assert data_1["status"] == "FAILED"
            assert data_1["turn"]["status"] == "ERROR"
            assert data_1["turn"]["error"]
            assert data_1["turn"]["metadata"]["invalidation_reason"] == expected_reason

            assert pipeline_spy.call_count == 0
            assert isolated_t4_env.counter.estimate_calls == 0
            assert isolated_t4_env.counter.execute_calls == 0

            logs = isolated_t4_env.audit.get_logs(session_id=pending.session_id)
            assert len(logs) == 1
            assert logs[0].status == "FAILED"
            assert expected_reason in (logs[0].error_message or "")

            conv = await client.get(
                f"/api/v1/conversations/{pending.session_id}", headers=headers
            )
            assert conv.status_code == 200
            assert conv.json()["active_turn_id"] is None

            replay = await client.post(
                "/api/v1/query/approve", headers=headers, json=payload
            )
            assert replay.status_code == 200
            assert replay.json()["status"] == "FAILED"
            assert replay.json()["turn"]["metadata"]["invalidation_reason"] == expected_reason
            assert pipeline_spy.call_count == 0
            assert isolated_t4_env.counter.estimate_calls == 0
            assert isolated_t4_env.counter.execute_calls == 0
            assert len(isolated_t4_env.audit.get_logs(session_id=pending.session_id)) == 1
    finally:
        if extra_mem_conn is not None:
            extra_mem_conn.close()


@pytest.mark.asyncio
async def test_chat_approval_reject_succeeds_after_mutation_and_non_owner_gets_404(
    isolated_t4_env: SimpleNamespace,
    bind_pending_turn,
    api_headers,
) -> None:
    pending = PendingApproval(
        session_id=f"chat-reject-{uuid.uuid4().hex}",
        sql=EXACT_SQL_NONEMPTY,
    )
    owner_headers = await bind_pending_turn(pending)
    other_headers = await api_headers("Analyst")

    isolated_t4_env.wal_path.write_bytes(b"wal-mutated-before-reject")
    isolated_t4_env.counter.reset()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        payload = {
            "session_id": pending.session_id,
            "turn_id": pending.turn_id,
            "approval_id": pending.approval_id,
            "approved": False,
            "rejection_reason": "Hủy bởi người dùng",
        }
        forbidden = await client.post(
            "/api/v1/query/approve", headers=other_headers, json=payload
        )
        assert forbidden.status_code == 404

        rejected = await client.post(
            "/api/v1/query/approve", headers=owner_headers, json=payload
        )
        assert rejected.status_code == 200
        body = rejected.json()
        assert body["approved"] is False
        assert body["status"] == "REJECTED"
        assert body["turn"]["status"] == "CANCELLED"
        assert isolated_t4_env.counter.estimate_calls == 0
        assert isolated_t4_env.counter.execute_calls == 0


@pytest.mark.asyncio
async def test_chat_multitask_mid_continuation_invalidation_skips_planned_and_preserves_partial(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    bind_pending_turn,
) -> None:
    from src.agents import control_pipeline as cp_pkg
    from src.models.artifacts import AnalysisPlan

    pending = PendingApproval(
        session_id=f"chat-partial-{uuid.uuid4().hex}",
        sql=EXACT_SQL_NONEMPTY,
    )
    headers = await bind_pending_turn(pending)
    pending.snapshot["plan"] = AnalysisPlan(
        plan_id=pending.plan_id,
        goal="Đa bước kiểm thử",
        tasks=[
            AnalysisTask(
                task_id="task_1", plan_id=pending.plan_id, description="Bước 1", status="BLOCKED_HITL"
            ),
            AnalysisTask(task_id="task_2", plan_id=pending.plan_id, description="Bước 2", status="PLANNED"),
        ],
    ).model_dump(mode="json")
    isolated_t4_env.store.save(pending)

    orig_run_pipeline = cp_pkg.run_control_pipeline

    def run_then_mutate_wal(*args, **kwargs):
        res = orig_run_pipeline(*args, **kwargs)
        isolated_t4_env.wal_path.write_bytes(b"mid-continuation-wal")
        return res

    monkeypatch.setattr(cp_pkg, "run_control_pipeline", run_then_mutate_wal)
    graph_spy = Mock(side_effect=AssertionError("build_analytics_graph must not run"))
    monkeypatch.setattr("src.agents.analytics.graph.build_analytics_graph", graph_spy)
    isolated_t4_env.counter.reset()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/api/v1/query/approve",
            headers=headers,
            json={
                "session_id": pending.session_id,
                "turn_id": pending.turn_id,
                "approval_id": pending.approval_id,
                "approved": True,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["approved"] is True
        assert body["status"] == "SUCCESS"
        turn = body["turn"]
        assert turn["status"] == "PARTIAL"
        assert turn["is_partial"] is True
        assert turn["metadata"]["invalidation_reason"] == "source_snapshot_mismatch"
        assert turn["data"] == [{"exact_val": EXACT_DECIMAL_TEXT}]
        assert turn["data_schema_version"] == DATA_SCHEMA_VERSION
        assert turn["data_encoding"] == DATA_ENCODING_TYPED_V1
        assert turn["column_types"]["exact_val"] == EXACT_DECIMAL_TYPE

        task_statuses = {item["task_id"]: item["status"] for item in turn["tasks"]}
        assert task_statuses == {"task_1": "COMPLETED", "task_2": "SKIPPED"}
        assert graph_spy.call_count == 0
        assert isolated_t4_env.counter.execute_calls == 1

        logs = isolated_t4_env.audit.get_logs(session_id=pending.session_id)
        assert any(
            log.status == "FAILED"
            and "mid_continuation_source_snapshot_mismatch" in (log.error_message or "")
            for log in logs
        )

        conv = await client.get(
            f"/api/v1/conversations/{pending.session_id}", headers=headers
        )
        assert conv.status_code == 200
        assert conv.json()["active_turn_id"] is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("sql", "expected_rows"),
    [
        (EXACT_SQL_NONEMPTY, [{"exact_val": EXACT_DECIMAL_TEXT}]),
        (EXACT_SQL_EMPTY, []),
    ],
)
async def test_manual_sql_run_unchanged_source_preserves_decimal_and_empty_typed_v1(
    isolated_t4_env: SimpleNamespace,
    api_headers,
    sql: str,
    expected_rows: list[dict[str, str]],
) -> None:
    headers = await api_headers("Analyst")
    isolated_t4_env.counter.reset()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        created = await client.post(
            "/api/v1/sql/runs",
            headers=headers,
            json={"sql": sql, "request_id": str(uuid.uuid4())},
        )
        assert created.status_code == 200
        run_created = created.json()
        assert run_created["status"] == "PENDING_APPROVAL"
        assert isolated_t4_env.counter.execute_calls == 0

        decided = await client.post(
            f"/api/v1/sql/runs/{run_created['id']}/decision",
            headers=headers,
            json={"approved": True},
        )
        assert decided.status_code == 200
        run_done = decided.json()
        assert run_done["status"] == "SUCCESS"
        assert run_done["data"] == expected_rows
        assert run_done["data_schema_version"] == DATA_SCHEMA_VERSION
        assert run_done["data_encoding"] == DATA_ENCODING_TYPED_V1
        assert run_done["column_types"]["exact_val"] == EXACT_DECIMAL_TYPE
        assert isolated_t4_env.counter.execute_calls == 1

        replay = await client.post(
            f"/api/v1/sql/runs/{run_created['id']}/decision",
            headers=headers,
            json={"approved": True},
        )
        assert replay.status_code == 200
        assert replay.json()["status"] == "SUCCESS"
        assert replay.json()["data"] == expected_rows
        assert isolated_t4_env.counter.execute_calls == 1

        fetched = await client.get(
            f"/api/v1/sql/runs/{run_created['id']}", headers=headers
        )
        assert fetched.status_code == 200
        fetched_json = fetched.json()
        assert fetched_json["data"] == expected_rows
        assert fetched_json["data_schema_version"] == DATA_SCHEMA_VERSION
        assert fetched_json["data_encoding"] == DATA_ENCODING_TYPED_V1
        assert fetched_json["column_types"]["exact_val"] == EXACT_DECIMAL_TYPE


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "scenario",
    [
        "db_file_mutated",
        "wal_added",
        "connector_reconnected",
        "metric_version_bumped",
        "legacy_missing_source_identity_json",
    ],
)
async def test_manual_sql_run_invalidation_fail_closed_matrix(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    api_headers,
    scenario: str,
) -> None:
    headers = await api_headers("Analyst")

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        created = await client.post(
            "/api/v1/sql/runs",
            headers=headers,
            json={"sql": EXACT_SQL_NONEMPTY, "request_id": str(uuid.uuid4())},
        )
        assert created.status_code == 200
        run_id = created.json()["id"]
        assert created.json()["status"] == "PENDING_APPROVAL"

        extra_mem_conn: duckdb.DuckDBPyConnection | None = None
        try:
            if scenario == "legacy_missing_source_identity_json":
                async with get_session_factory()() as db:
                    await db.execute(
                        update(SQLRun)
                        .where(SQLRun.id == run_id)
                        .values(source_identity_json=None)
                    )
                    await db.commit()
                expected_reason = "approval_source_provenance_missing"
            else:
                expected_reason, extra_mem_conn = _apply_mutation(
                    scenario, isolated_t4_env, monkeypatch
                )

            exec_spy = AsyncMock(
                side_effect=AssertionError("_execute_run must not run after invalidation")
            )
            monkeypatch.setattr("src.api.routes.sql_runs._execute_run", exec_spy)
            isolated_t4_env.counter.reset()

            decided = await client.post(
                f"/api/v1/sql/runs/{run_id}/decision",
                headers=headers,
                json={"approved": True},
            )
            assert decided.status_code == 200
            body = decided.json()
            assert body["status"] == "DB_ERROR"
            assert body["error_code"] == expected_reason
            assert exec_spy.await_count == 0
            assert isolated_t4_env.counter.estimate_calls == 0
            assert isolated_t4_env.counter.execute_calls == 0

            logs = isolated_t4_env.audit.get_logs(session_id=run_id)
            assert any(
                log.status == "FAILED" and expected_reason in (log.error_message or "")
                for log in logs
            )

            replay = await client.post(
                f"/api/v1/sql/runs/{run_id}/decision",
                headers=headers,
                json={"approved": True},
            )
            assert replay.status_code == 200
            assert replay.json()["status"] == "DB_ERROR"
            assert replay.json()["error_code"] == expected_reason
            assert exec_spy.await_count == 0
            assert isolated_t4_env.counter.estimate_calls == 0
            assert isolated_t4_env.counter.execute_calls == 0
        finally:
            if extra_mem_conn is not None:
                extra_mem_conn.close()


@pytest.mark.asyncio
async def test_manual_sql_run_reject_after_mutation_and_non_owner_gets_404(
    isolated_t4_env: SimpleNamespace,
    api_headers,
) -> None:
    owner_headers = await api_headers("Analyst")
    other_headers = await api_headers("Analyst")

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        created = await client.post(
            "/api/v1/sql/runs",
            headers=owner_headers,
            json={"sql": EXACT_SQL_NONEMPTY, "request_id": str(uuid.uuid4())},
        )
        assert created.status_code == 200
        run_id = created.json()["id"]

        isolated_t4_env.wal_path.write_bytes(b"wal-before-cancel")
        isolated_t4_env.counter.reset()

        forbidden_get = await client.get(
            f"/api/v1/sql/runs/{run_id}", headers=other_headers
        )
        assert forbidden_get.status_code == 404
        forbidden_post = await client.post(
            f"/api/v1/sql/runs/{run_id}/decision",
            headers=other_headers,
            json={"approved": False},
        )
        assert forbidden_post.status_code == 404

        cancelled = await client.post(
            f"/api/v1/sql/runs/{run_id}/decision",
            headers=owner_headers,
            json={"approved": False},
        )
        assert cancelled.status_code == 200
        assert cancelled.json()["status"] == "CANCELLED"
        assert cancelled.json()["error_code"] == "USER_CANCELLED"
        assert isolated_t4_env.counter.estimate_calls == 0
        assert isolated_t4_env.counter.execute_calls == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("case_kind", ["missing_provenance", "wal_mutated", "valid_source"])
async def test_non_turn_task_hydration_only_consumes_when_provenance_valid(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    case_kind: str,
) -> None:
    import hashlib

    description = "Kiểm tra nạp kết quả bền vững"
    q_hash = hashlib.sha256(description.encode()).hexdigest()[:16]
    user = UserContext(
        user_id="task-user",
        session_id=f"task-sess-{case_kind}",
        role=UserRole.ANALYST,
    )
    task = AnalysisTask(
        task_id="task_hydrate",
        plan_id="plan_hydrate",
        description=description,
    )
    stored_identity = (
        None
        if case_kind == "missing_provenance"
        else db_connector.get_current_source_identity().model_dump(mode="json")
    )
    pending = PendingApproval(
        session_id=user.session_id,
        turn_id=None,
        task_id=task.task_id,
        plan_id=task.plan_id,
        question_hash=q_hash,
        sql="SELECT 999 AS cached_col",
        status="APPROVED",
        source_identity=stored_identity,
        execution_result={
            "success": True,
            "data": [{"cached_col": 999}],
            "columns": ["cached_col"],
            "row_count": 1,
        },
        user_context=user,
    )
    isolated_t4_env.store.save(pending)

    if case_kind == "wal_mutated":
        isolated_t4_env.wal_path.write_bytes(b"wal-invalidates-task-hydration")

    fresh_sql = "SELECT COUNT(*) AS fresh_count FROM region"
    gen_spy = AsyncMock(
        return_value=SQLGenerationResult(
            sql=fresh_sql, dialect="duckdb", explanation="fresh"
        )
    )
    monkeypatch.setattr(task_executor, "agenerate_sql", gen_spy)
    monkeypatch.setattr(get_settings(), "hitl_rows_threshold", 1000)

    artifact = await task_executor.aexecute_analysis_task(task, user)
    stored_after = isolated_t4_env.store.get(approval_id=pending.approval_id)
    assert stored_after is not None

    if case_kind == "valid_source":
        assert stored_after.consumed is True
        assert gen_spy.await_count == 0
        assert artifact.data == [{"cached_col": 999}]
    else:
        assert stored_after.consumed is False
        assert stored_after.status == "FAILED"
        assert gen_spy.await_count == 1
        assert artifact.status == "SUCCESS"
        assert artifact.data == [{"fresh_count": 5}]


@pytest.mark.asyncio
async def test_chat_chained_hitl_replacement_fails_closed_when_source_mutates_mid_pipeline(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    bind_pending_turn,
) -> None:
    from src.agents import control_pipeline as cp_pkg

    pending = PendingApproval(
        session_id=f"chat-chain-{uuid.uuid4().hex}",
        sql=EXACT_SQL_NONEMPTY,
    )
    headers = await bind_pending_turn(pending)

    def return_chained_hitl_after_wal(*_args, **_kwargs):
        isolated_t4_env.wal_path.write_bytes(b"wal-during-chained-hitl")
        return {
            "is_valid": False,
            "status": "BLOCKED_HITL",
            "error_type": "HITL_REQUIRED",
            "error_message": "Chained HITL",
            "bytes_scanned": 4096,
            "estimated_rows": 500,
            "sanitized_sql": EXACT_SQL_NONEMPTY,
            "hitl_reason": "chained confirmation",
        }

    monkeypatch.setattr(cp_pkg, "run_control_pipeline", return_chained_hitl_after_wal)
    isolated_t4_env.counter.reset()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/api/v1/query/approve",
            headers=headers,
            json={
                "session_id": pending.session_id,
                "turn_id": pending.turn_id,
                "approval_id": pending.approval_id,
                "approved": True,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["approved"] is False
        assert body["status"] == "FAILED"
        assert body["turn"]["status"] == "ERROR"
        assert body["turn"]["metadata"]["invalidation_reason"] == "source_snapshot_mismatch"
        assert isolated_t4_env.store.chat_pending(pending.session_id, pending.turn_id) is None
        logs = isolated_t4_env.audit.get_logs(session_id=pending.session_id)
        assert any(log.status == "FAILED" and "source_snapshot_mismatch" in (log.error_message or "") for log in logs)


@pytest.mark.asyncio
async def test_chat_and_manual_sql_toctou_between_cost_guard_and_execute_aborts_before_warehouse(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    bind_pending_turn,
    api_headers,
) -> None:
    orig_estimate = DuckDBConnector.estimate_query_cost

    # 1. Chat approval TOCTOU after cost_guard before execute_query
    pending = PendingApproval(
        session_id=f"chat-toctou-{uuid.uuid4().hex}",
        sql=EXACT_SQL_NONEMPTY,
    )
    isolated_t4_env.wal_path.write_bytes(b"initial")
    chat_headers = await bind_pending_turn(pending)
    isolated_t4_env.counter.reset()
    with monkeypatch.context() as mp:

        def mutate_on_approve(self: DuckDBConnector, sql: str, max_budget_bytes: int | None = None):
            res = orig_estimate(self, sql, max_budget_bytes=max_budget_bytes)
            isolated_t4_env.wal_path.write_bytes(b"wal-toctou-chat")
            return res

        mp.setattr(DuckDBConnector, "estimate_query_cost", mutate_on_approve)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/v1/query/approve",
                headers=chat_headers,
                json={
                    "session_id": pending.session_id,
                    "turn_id": pending.turn_id,
                    "approval_id": pending.approval_id,
                    "approved": True,
                },
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["approved"] is False
            assert body["status"] == "DB_ERROR"
            assert body["turn"]["status"] == "ERROR"
            assert body["turn"]["metadata"]["invalidation_reason"] == "source_snapshot_mismatch"
            assert isolated_t4_env.counter.execute_calls == 0

    if isolated_t4_env.wal_path.exists():
        isolated_t4_env.wal_path.unlink()

    # 2. Manual SQLRun TOCTOU after cost_guard before execute_query
    sql_headers = await api_headers("Analyst")
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        created = await client.post(
            "/api/v1/sql/runs",
            headers=sql_headers,
            json={"sql": EXACT_SQL_NONEMPTY, "request_id": str(uuid.uuid4())},
        )
        assert created.status_code == 200
        run_id = created.json()["id"]
        assert created.json()["status"] == "PENDING_APPROVAL"

        def mutate_on_sql_decision(
            self: DuckDBConnector, sql: str, max_budget_bytes: int | None = None
        ):
            res = orig_estimate(self, sql, max_budget_bytes=max_budget_bytes)
            isolated_t4_env.wal_path.write_bytes(b"wal-toctou-sqlrun")
            return res

        monkeypatch.setattr(DuckDBConnector, "estimate_query_cost", mutate_on_sql_decision)
        isolated_t4_env.counter.reset()
        decided = await client.post(
            f"/api/v1/sql/runs/{run_id}/decision",
            headers=sql_headers,
            json={"approved": True},
        )
        assert decided.status_code == 200
        decided_json = decided.json()
        assert decided_json["status"] == "DB_ERROR"
        assert decided_json["error_code"] == "source_snapshot_mismatch"
        assert isolated_t4_env.counter.execute_calls == 0


@pytest.mark.asyncio
async def test_chat_corrupted_sqlite_snapshot_fails_closed_without_500(
    isolated_t4_env: SimpleNamespace,
    bind_pending_turn,
) -> None:
    pending = PendingApproval(
        session_id=f"chat-bad-snap-{uuid.uuid4().hex}",
        sql=EXACT_SQL_NONEMPTY,
    )
    headers = await bind_pending_turn(pending)
    with isolated_t4_env.store._connection() as conn:
        conn.execute(
            "UPDATE pending_approvals SET snapshot = ? WHERE approval_id = ?",
            ("{corrupt-snapshot", pending.approval_id),
        )
        conn.commit()
    isolated_t4_env.counter.reset()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/api/v1/query/approve",
            headers=headers,
            json={
                "session_id": pending.session_id,
                "turn_id": pending.turn_id,
                "approval_id": pending.approval_id,
                "approved": True,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["approved"] is False
        assert body["status"] == "FAILED"
        assert body["turn"]["status"] == "ERROR"
        assert body["turn"]["metadata"]["invalidation_reason"] == "approval_snapshot_invalid"
        assert isolated_t4_env.counter.estimate_calls == 0
        assert isolated_t4_env.counter.execute_calls == 0


@pytest.mark.asyncio
async def test_chat_continuation_exception_after_task1_recovers_partial_typed_v1_and_audits(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    bind_pending_turn,
) -> None:
    from src.models.artifacts import AnalysisPlan

    pending = PendingApproval(
        session_id=f"chat-cont-err-{uuid.uuid4().hex}",
        sql=EXACT_SQL_NONEMPTY,
    )
    headers = await bind_pending_turn(pending)
    pending.snapshot["plan"] = AnalysisPlan(
        plan_id=pending.plan_id,
        goal="Phục hồi một phần",
        tasks=[
            AnalysisTask(task_id="task_1", plan_id=pending.plan_id, description="Bước 1", status="BLOCKED_HITL"),
            AnalysisTask(task_id="task_2", plan_id=pending.plan_id, description="Bước 2", status="PLANNED"),
        ],
    ).model_dump(mode="json")
    isolated_t4_env.store.save(pending)

    class _ExplodingGraph:
        async def ainvoke(self, *_args, **_kwargs):
            raise RuntimeError("boom in analytics graph")

    monkeypatch.setattr(
        "src.agents.analytics.graph.build_analytics_graph",
        lambda: _ExplodingGraph(),
    )
    isolated_t4_env.counter.reset()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/api/v1/query/approve",
            headers=headers,
            json={
                "session_id": pending.session_id,
                "turn_id": pending.turn_id,
                "approval_id": pending.approval_id,
                "approved": True,
            },
        )
        assert resp.status_code == 200
        turn = resp.json()["turn"]
        assert turn["status"] == "PARTIAL"
        assert turn["is_partial"] is True
        assert turn["data"] == [{"exact_val": EXACT_DECIMAL_TEXT}]
        assert turn["data_schema_version"] == DATA_SCHEMA_VERSION
        assert turn["data_encoding"] == DATA_ENCODING_TYPED_V1
        assert turn["column_types"]["exact_val"] == EXACT_DECIMAL_TYPE
        assert {t["task_id"]: t["status"] for t in turn["tasks"]} == {
            "task_1": "COMPLETED",
            "task_2": "SKIPPED",
        }
        conv = await client.get(
            f"/api/v1/conversations/{pending.session_id}", headers=headers
        )
        assert conv.status_code == 200
        assert conv.json()["active_turn_id"] is None
        logs = isolated_t4_env.audit.get_logs(session_id=pending.session_id)
        assert any(
            log.status == "FAILED" and "Analytics continuation failed" in (log.error_message or "")
            for log in logs
        )


@pytest.mark.asyncio
async def test_new_pending_approval_rejects_drift_between_pipeline_capture_and_save(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = UserContext(
        user_id="r02-initial-user",
        session_id=f"r02-init-{uuid.uuid4().hex}",
        role=UserRole.ANALYST,
    )
    gen_mock = AsyncMock(
        return_value=SQLGenerationResult(
            sql=EXACT_SQL_NONEMPTY, dialect="duckdb", explanation="R02 initial test"
        )
    )
    monkeypatch.setattr(task_executor, "agenerate_sql", gen_mock)
    monkeypatch.setattr(task_executor, "agenerate_sql_direct", gen_mock)
    monkeypatch.setattr(
        task_executor,
        "retrieve_schema_context",
        lambda *_a, **_k: SimpleNamespace(context_markdown="customer/lineitem"),
    )

    # 0. Positive case: unchanged source stamps PendingApproval with captured_a (initial + continuation)
    captured_a = db_connector.get_current_source_identity().model_dump(mode="json")

    def pipeline_unchanged(*_args, **_kwargs):
        return {
            "is_valid": False,
            "status": "BLOCKED_HITL",
            "error_type": "HITL_REQUIRED",
            "error_message": "Needs approval",
            "bytes_scanned": 2048,
            "estimated_rows": 400,
            "tables_used": ["customer"],
            "columns_used": ["c_name"],
            "sanitized_sql": EXACT_SQL_NONEMPTY,
            "hitl_reason": "threshold",
            "captured_source_identity": captured_a,
        }

    monkeypatch.setattr(task_executor, "run_control_pipeline", pipeline_unchanged)
    task_ok_init = AnalysisTask(task_id="t_ok_init", plan_id="p_ok", description="Initial unchanged")
    art_ok_init = await task_executor.aexecute_analysis_task(task_ok_init, user)
    assert art_ok_init.status == "BLOCKED_HITL"
    saved_ok_init = isolated_t4_env.store.get(session_id=user.session_id, task_id="t_ok_init")
    assert saved_ok_init is not None and saved_ok_init.source_identity == captured_a

    task_ok_cont = AnalysisTask(task_id="t_ok_cont", plan_id="p_ok", description="Continuation unchanged")
    art_ok_cont = await task_executor.aexecute_analysis_task(
        task_ok_cont, user, expected_source_identity=captured_a
    )
    assert art_ok_cont.status == "BLOCKED_HITL"
    saved_ok_cont = isolated_t4_env.store.get(session_id=user.session_id, task_id="t_ok_cont")
    assert saved_ok_cont is not None and saved_ok_cont.source_identity == captured_a

    # 1. WAL drift between pipeline return (captured A) and PendingApproval save (now B)

    def pipeline_then_wal_drift(*_args, **_kwargs):
        isolated_t4_env.wal_path.write_bytes(b"wal-drift-before-save")
        return {
            "is_valid": False,
            "status": "BLOCKED_HITL",
            "error_type": "HITL_REQUIRED",
            "error_message": "Needs approval",
            "bytes_scanned": 2048,
            "estimated_rows": 400,
            "tables_used": ["customer"],
            "columns_used": ["c_name"],
            "sanitized_sql": EXACT_SQL_NONEMPTY,
            "hitl_reason": "threshold",
            "captured_source_identity": captured_a,
        }

    monkeypatch.setattr(task_executor, "run_control_pipeline", pipeline_then_wal_drift)
    task_wal = AnalysisTask(task_id="t_wal", plan_id="p_wal", description="Check wal drift")
    art_wal = await task_executor.aexecute_analysis_task(task_wal, user)
    assert art_wal.status == "DB_ERROR"
    assert art_wal.invalidation_reason == "source_snapshot_mismatch"
    assert (
        isolated_t4_env.store.get(session_id=user.session_id, task_id="t_wal")
        is None
    )

    if isolated_t4_env.wal_path.exists():
        isolated_t4_env.wal_path.unlink()

    # 2. Metric catalog version drift between pipeline return (captured A) and PendingApproval save
    captured_m1 = db_connector.get_current_source_identity().model_dump(mode="json")

    def pipeline_then_metric_drift(*_args, **_kwargs):
        patched = dict(schema_context.TPCH_SEMANTIC_METRICS)
        patched["net_revenue"] = replace(patched["net_revenue"], version="9.9.9")
        monkeypatch.setattr(schema_context, "TPCH_SEMANTIC_METRICS", patched)
        return {
            "is_valid": False,
            "status": "BLOCKED_HITL",
            "error_type": "HITL_REQUIRED",
            "error_message": "Needs approval",
            "bytes_scanned": 2048,
            "estimated_rows": 400,
            "tables_used": ["lineitem"],
            "columns_used": ["l_extendedprice"],
            "sanitized_sql": EXACT_SQL_NONEMPTY,
            "hitl_reason": "threshold",
            "captured_source_identity": captured_m1,
        }

    monkeypatch.setattr(task_executor, "run_control_pipeline", pipeline_then_metric_drift)
    task_met = AnalysisTask(task_id="t_met", plan_id="p_met", description="Check metric drift")
    art_met = await task_executor.aexecute_analysis_task(task_met, user)
    assert art_met.status == "DB_ERROR"
    assert art_met.invalidation_reason == "metric_version_mismatch"
    assert (
        isolated_t4_env.store.get(session_id=user.session_id, task_id="t_met")
        is None
    )


@pytest.mark.asyncio
async def test_multitask_continuation_hitl_drift_between_capture_and_pending_save_fails_closed(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    bind_pending_turn,
) -> None:
    from src.models.artifacts import AnalysisPlan

    pending = PendingApproval(
        session_id=f"chat-r02-cont-{uuid.uuid4().hex}",
        sql=EXACT_SQL_NONEMPTY,
    )
    headers = await bind_pending_turn(pending)
    pending.snapshot["plan"] = AnalysisPlan(
        plan_id=pending.plan_id,
        goal="Đa bước kiểm thử R02",
        tasks=[
            AnalysisTask(task_id="task_1", plan_id=pending.plan_id, description="Bước 1", status="BLOCKED_HITL"),
            AnalysisTask(task_id="task_2", plan_id=pending.plan_id, description="Bước 2", status="PLANNED"),
        ],
    ).model_dump(mode="json")
    isolated_t4_env.store.save(pending)
    snapshot_a = dict(pending.source_identity)

    gen_mock = AsyncMock(
        return_value=SQLGenerationResult(
            sql=EXACT_SQL_NONEMPTY, dialect="duckdb", explanation="Task 2 SQL"
        )
    )
    monkeypatch.setattr(task_executor, "agenerate_sql", gen_mock)
    monkeypatch.setattr(task_executor, "agenerate_sql_direct", gen_mock)
    monkeypatch.setattr(
        task_executor,
        "retrieve_schema_context",
        lambda *_a, **_k: SimpleNamespace(context_markdown="customer/lineitem"),
    )

    from src.agents import control_pipeline as cp_pkg

    orig_run_pipeline = cp_pkg.run_control_pipeline
    monkeypatch.setattr(task_executor, "run_control_pipeline", orig_run_pipeline)

    # First call (task_1 approval execute) runs cleanly on A; second call (task_2) returns BLOCKED_HITL
    # with captured A, then shifts WAL to B right before PendingApproval save.
    call_idx = {"n": 0}

    def task2_capture_then_drift(*args, **kwargs):
        call_idx["n"] += 1
        isolated_t4_env.wal_path.write_bytes(b"wal-shifted-during-task2-hitl")
        return {
            "is_valid": False,
            "status": "BLOCKED_HITL",
            "error_type": "HITL_REQUIRED",
            "error_message": "Task 2 requires HITL",
            "bytes_scanned": 8192,
            "estimated_rows": 1000,
            "tables_used": ["customer"],
            "columns_used": ["c_name"],
            "sanitized_sql": EXACT_SQL_NONEMPTY,
            "hitl_reason": "task 2 hitl",
            "captured_source_identity": snapshot_a,
        }

    monkeypatch.setattr(task_executor, "run_control_pipeline", task2_capture_then_drift)
    isolated_t4_env.counter.reset()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/api/v1/query/approve",
            headers=headers,
            json={
                "session_id": pending.session_id,
                "turn_id": pending.turn_id,
                "approval_id": pending.approval_id,
                "approved": True,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["approved"] is True
        assert body.get("next_id") is None
        assert (
            isolated_t4_env.store.chat_pending(
                pending.session_id, pending.turn_id, pending.approval_id
            )
            is None
        )
        turn = body["turn"]
        assert turn["status"] == "PARTIAL"
        assert turn["is_partial"] is True
        assert turn["metadata"]["invalidation_reason"] == "source_snapshot_mismatch"
        assert turn["data"] == [{"exact_val": EXACT_DECIMAL_TEXT}]
        assert turn["data_schema_version"] == DATA_SCHEMA_VERSION
        assert turn["data_encoding"] == DATA_ENCODING_TYPED_V1
        assert isolated_t4_env.counter.execute_calls == 1
        logs = isolated_t4_env.audit.get_logs(session_id=pending.session_id)
        assert any(
            log.status == "FAILED"
            and "mid_continuation_source_snapshot_mismatch" in (log.error_message or "")
            for log in logs
        )


@pytest.mark.asyncio
async def test_executor_node_rejects_late_drift_before_snapshot_save(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.agents.analytics import nodes as analytics_nodes
    from src.models.artifacts import AnalysisPlan

    sess = f"r02-node-{uuid.uuid4().hex}"
    turn_id = str(uuid.uuid4())
    user = UserContext(
        user_id="r02-node-user",
        session_id=sess,
        turn_id=turn_id,
        role=UserRole.ANALYST,
    )
    snap_a = db_connector.get_current_source_identity().model_dump(mode="json")

    # Return an explicit BLOCKED_HITL QueryArtifact directly after saving PendingApproval + drifting WAL
    from src.models.artifacts import QueryArtifact

    async def save_pending_then_drift(task, *_args, **_kwargs):
        pending = PendingApproval(
            session_id=sess,
            turn_id=turn_id,
            task_id=task.task_id,
            plan_id=task.plan_id,
            sql=EXACT_SQL_NONEMPTY,
            source_identity=snap_a,
        )
        isolated_t4_env.store.save(pending)
        isolated_t4_env.wal_path.write_bytes(b"late-wal-drift-before-node-snapshot")
        return QueryArtifact(
            task_id=task.task_id,
            approval_id=pending.approval_id,
            sql=EXACT_SQL_NONEMPTY,
            status="BLOCKED_HITL",
            data=[],
            columns=[],
            row_count=0,
        )

    monkeypatch.setattr(analytics_nodes, "aexecute_analysis_task", save_pending_then_drift)
    plan = AnalysisPlan(
        goal="Node late drift check",
        tasks=[
            AnalysisTask(task_id="t1", plan_id="p1", description="Step 1", status="PLANNED"),
            AnalysisTask(task_id="t2", plan_id="p1", description="Step 2", status="PLANNED"),
        ],
    )
    out = await analytics_nodes.executor_node(
        {
            "question": "Node late drift",
            "plan": plan,
            "artifacts": [],
            "user_context": user,
            "session_id": sess,
            "analysis_mode": "MULTI_STEP",
        }
    )
    assert out["invalidation_reason"] == "source_snapshot_mismatch"
    assert isolated_t4_env.store.chat_pending(sess, turn_id) is None
    assert {t.task_id: t.status for t in plan.tasks} == {"t1": "FAILED", "t2": "SKIPPED"}
    assert out["artifacts"][-1].status == "DB_ERROR"


@pytest.mark.asyncio
async def test_multistask_graph_short_circuits_evidence_on_invalidation_reason(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    bind_pending_turn,
) -> None:
    from src.agents.analytics import graph as analytics_graph
    from src.models.artifacts import AnalysisPlan, QueryArtifact

    assert (
        analytics_graph.route_after_executor(
            {
                "analysis_mode": "MULTI_STEP",
                "artifacts": [],
                "invalidation_reason": "source_snapshot_mismatch",
            }
        )
        == "presentation"
    )
    assert (
        analytics_graph.should_continue(
            {
                "invalidation_reason": "source_snapshot_mismatch",
            }
        )
        == "presentation"
    )

    pending = PendingApproval(
        session_id=f"chat-multistep-shortcircuit-{uuid.uuid4().hex}",
        sql=EXACT_SQL_NONEMPTY,
    )
    headers = await bind_pending_turn(pending)
    pending.snapshot["analysis_mode"] = "MULTI_STEP"
    pending.snapshot["plan"] = AnalysisPlan(
        plan_id=pending.plan_id,
        goal="Multi-step short circuit test",
        tasks=[
            AnalysisTask(task_id="task_1", plan_id=pending.plan_id, description="Bước 1", status="BLOCKED_HITL"),
            AnalysisTask(task_id="task_2", plan_id=pending.plan_id, description="Bước 2", status="PLANNED"),
            AnalysisTask(task_id="task_3", plan_id=pending.plan_id, description="Bước 3", status="PLANNED"),
        ],
    ).model_dump(mode="json")
    isolated_t4_env.store.save(pending)
    snapshot_a = dict(pending.source_identity)

    evidence_spy = Mock(side_effect=AssertionError("evidence_node must be skipped on invalidation"))
    monkeypatch.setattr(analytics_graph, "evidence_node", evidence_spy)
    gen_mock = AsyncMock(
        return_value=SQLGenerationResult(
            sql=EXACT_SQL_NONEMPTY, dialect="duckdb", explanation="Task 2 SQL"
        )
    )
    monkeypatch.setattr(task_executor, "agenerate_sql", gen_mock)
    monkeypatch.setattr(task_executor, "agenerate_sql_direct", gen_mock)
    monkeypatch.setattr(
        task_executor,
        "retrieve_schema_context",
        lambda *_a, **_k: SimpleNamespace(context_markdown="customer/lineitem"),
    )

    def task2_hitl_then_drift(*_args, **_kwargs):
        isolated_t4_env.wal_path.write_bytes(b"wal-drift-multistep-shortcircuit")
        return {
            "is_valid": False,
            "status": "BLOCKED_HITL",
            "error_type": "HITL_REQUIRED",
            "error_message": "Task 2 needs HITL",
            "bytes_scanned": 4096,
            "estimated_rows": 500,
            "tables_used": ["customer"],
            "columns_used": ["c_name"],
            "sanitized_sql": EXACT_SQL_NONEMPTY,
            "hitl_reason": "threshold",
            "captured_source_identity": snapshot_a,
        }

    monkeypatch.setattr(task_executor, "run_control_pipeline", task2_hitl_then_drift)
    isolated_t4_env.counter.reset()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.post(
            "/api/v1/query/approve",
            headers=headers,
            json={
                "session_id": pending.session_id,
                "turn_id": pending.turn_id,
                "approval_id": pending.approval_id,
                "approved": True,
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        turn = body["turn"]
        assert turn["status"] == "PARTIAL"
        assert turn["metadata"]["invalidation_reason"] == "source_snapshot_mismatch"
        assert evidence_spy.call_count == 0
        assert {item["task_id"]: item["status"] for item in turn["tasks"]} == {
            "task_1": "COMPLETED",
            "task_2": "FAILED",
            "task_3": "SKIPPED",
        }
        assert isolated_t4_env.counter.execute_calls == 1
        assert gen_mock.await_count == 1
        _ = QueryArtifact  # keeps import clean if needed


@pytest.mark.asyncio
async def test_g2_r01_approve_replay_projects_outer_envelope_after_role_downgrade(
    isolated_t4_env: SimpleNamespace,
) -> None:
    """G2-R01: Downgrading owner Admin -> Analyst must redact outer ApprovalResponse.data/columns/message and nested turn."""
    from src.database.models import Conversation, Message, User
    from src.models.api_schemas import QueryResponse
    from src.services.auth_service import create_access_token
    from src.utils.response_projection import RESTRICTED_PROJECTION_MESSAGE

    owner = f"r01_owner_{uuid.uuid4().hex}"
    other = f"r01_other_{uuid.uuid4().hex}"
    async with get_session_factory()() as db:
        db.add_all(
            [
                User(
                    id=uid,
                    email=f"{uid}@example.invalid",
                    hashed_password="unused",
                    full_name=uid,
                    role="Admin",
                )
                for uid in (owner, other)
            ]
        )
        await db.commit()

    approvals: dict[str, PendingApproval] = {}
    for col, marker in (("c_phone", "PII-CANARY-R01"), ("c_name", "SAFE-CANARY-R01")):
        sid = f"sess_r01_{uuid.uuid4().hex[:10]}"
        tid = str(uuid.uuid4())
        question = f"Stored {col}"
        stored_resp = QueryResponse(
            session_id=sid,
            turn_id=uuid.UUID(tid),
            question=question,
            status="COMPLETED",
            sql=f"SELECT {col} FROM customer",
            data=[{col: marker}],
            columns=[col],
            final_answer=f"Result {marker}",
        )
        pending = PendingApproval(
            session_id=sid,
            turn_id=tid,
            task_id="t1",
            sql=stored_resp.sql or "",
            user_context=UserContext(
                user_id=owner, role=UserRole.ADMIN, session_id=sid
            ),
            snapshot={"question": question},
            status="APPROVED",
            execution_result={
                "approved": True,
                "status": "SUCCESS",
                "message": "Truy vấn đã thực thi.",
                "data": stored_resp.data,
                "columns": stored_resp.columns,
                "turn": stored_resp.model_dump(mode="json"),
            },
        )
        isolated_t4_env.store.save(pending)
        async with get_session_factory()() as db:
            db.add(Conversation(id=sid, user_id=owner))
            db.add_all(
                [
                    Message(
                        conversation_id=sid,
                        turn_id=tid,
                        sender="user",
                        content=question,
                    ),
                    Message(
                        conversation_id=sid,
                        turn_id=tid,
                        sender="assistant",
                        content=stored_resp.final_answer or "",
                        status="COMPLETED",
                        metadata_json=stored_resp.model_dump(mode="json"),
                    ),
                ]
            )
            await db.commit()
        approvals[col] = pending

    owner_headers = {
        "Authorization": "Bearer "
        + create_access_token(owner, f"{owner}@example.invalid", "Admin")
    }
    other_headers = {
        "Authorization": "Bearer "
        + create_access_token(other, f"{other}@example.invalid", "Admin")
    }

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        def _req(p: PendingApproval) -> dict[str, object]:
            return {
                "session_id": p.session_id,
                "turn_id": p.turn_id,
                "approval_id": p.approval_id,
                "approved": True,
            }

        admin_res = await client.post(
            "/api/v1/query/approve", headers=owner_headers, json=_req(approvals["c_phone"])
        )
        assert admin_res.status_code == 200
        assert admin_res.json()["data"] == [{"c_phone": "PII-CANARY-R01"}]

        async with get_session_factory()() as db:
            await db.execute(
                update(User).where(User.id == owner).values(role="Analyst")
            )
            await db.commit()

        analyst_pii = await client.post(
            "/api/v1/query/approve", headers=owner_headers, json=_req(approvals["c_phone"])
        )
        assert analyst_pii.status_code == 200
        pii_body = analyst_pii.json()
        assert pii_body["data"] is None
        assert pii_body["columns"] is None
        assert pii_body["message"] == RESTRICTED_PROJECTION_MESSAGE
        assert pii_body["turn"]["data"] is None
        assert pii_body["turn"]["metadata"]["projection_restricted"] is True

        analyst_safe = await client.post(
            "/api/v1/query/approve", headers=owner_headers, json=_req(approvals["c_name"])
        )
        assert analyst_safe.status_code == 200
        safe_body = analyst_safe.json()
        assert safe_body["data"] == [{"c_name": "SAFE-CANARY-R01"}]
        assert safe_body["columns"] == ["c_name"]

        ask_replay = await client.post(
            "/api/v1/query/ask",
            headers=owner_headers,
            json={
                "question": approvals["c_phone"].snapshot["question"],
                "session_id": approvals["c_phone"].session_id,
                "turn_id": approvals["c_phone"].turn_id,
            },
        )
        assert ask_replay.status_code == 200
        assert ask_replay.json()["data"] is None

        cross = await client.post(
            "/api/v1/query/approve", headers=other_headers, json=_req(approvals["c_phone"])
        )
        assert cross.status_code == 404


@pytest.mark.asyncio
async def test_g2_r02_continue_approval_revalidates_prior_artifacts_and_plan_tasks_rbac(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """G2-R02: Restored snapshot artifacts and task.query_artifact must pass current-role RBAC & provenance before SQL/graph."""
    from src.agents import control_pipeline as control_pipeline_mod
    from src.agents.analytics import graph as analytics_graph_mod
    from src.agents.analytics.intent import (
        build_default_resolver_catalog,
        resolve_analysis_intent,
    )
    from src.api import resource_approval as resource_approval_mod
    from src.models.analysis import (
        AnalysisIntentDraft,
        MetricDraft,
        PeriodDraft,
        SourceIdentity,
    )
    from src.models.artifacts import AnalysisPlan, QueryArtifact

    catalog = build_default_resolver_catalog()
    identity = SourceIdentity(
        source_id="r02_source",
        source_kind="duckdb",
        connector_generation=1,
        snapshot_fingerprint="sha256:r02_stable",
        is_trusted=True,
        metric_catalog_versions={k: v.version for k, v in catalog.metrics.items()},
    )
    ctx = resolve_analysis_intent(
        "Count all orders",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=PeriodDraft(kind="all_available"),
        ),
        catalog=catalog,
        source_identity=identity,
    ).context
    assert ctx is not None

    async def _run_case(
        *,
        prior_col: str,
        pending_col: str,
        role: UserRole,
        omit_prior_sql: bool = False,
        only_in_plan_task: bool = False,
    ) -> tuple[int, bool, str | None]:
        sid = f"sess_r02_{uuid.uuid4().hex[:10]}"
        tid = str(uuid.uuid4())
        owner = "r02_owner"
        prior = QueryArtifact(
            task_id="done",
            sql="" if omit_prior_sql else f"SELECT {prior_col} FROM customer",
            status="SUCCESS",
            data=[{prior_col: "SENSITIVE-PRIOR-ARTIFACT"}],
            columns=[prior_col],
            row_count=1,
        )
        plan = AnalysisPlan(
            goal="Count orders and supporting context",
            tasks=[
                AnalysisTask(
                    task_id="done",
                    description="Supporting context",
                    status="COMPLETED",
                    query_artifact=prior,
                ),
                AnalysisTask(
                    task_id="waiting", description="Pending query", status="BLOCKED_HITL"
                ),
                AnalysisTask(
                    task_id="next", description="Synthesize", status="PLANNED"
                ),
            ],
        )
        for task in plan.tasks:
            task.plan_id = plan.plan_id
        pending_table = "customer" if pending_col.startswith("c_") else "nation"
        pending_sql = f"SELECT {pending_col} FROM {pending_table}"
        from src.agents.analytics.query_budget import (
            create_query_budget,
            mark_attempt_waiting_approval,
            pause_for_approval,
            reserve_sql_attempt,
            sha256_sql,
        )

        r02_budget = create_query_budget(
            session_id=sid,
            turn_id=tid,
            owner_user_id=owner,
            execution_scope="chat_turn",
            role=UserRole.ADMIN.value,
            policy_max_bytes=UserContext(user_id=owner, session_id=sid).max_cost_bytes,
        )
        r02_budget.binding.context_hash = ctx.context_hash
        r02_att, _ = reserve_sql_attempt(
            r02_budget,
            plan_id=plan.plan_id,
            task_id="waiting",
            kind="primary",
            sql=pending_sql,
        )
        assert r02_att is not None
        r02_approval_id = str(uuid.uuid4())
        mark_attempt_waiting_approval(
            r02_budget,
            r02_att.attempt_id,
            approval_id=r02_approval_id,
            sanitized_sql=pending_sql,
        )
        pause_for_approval(
            r02_budget,
            approval_id=r02_approval_id,
            approved_sql=pending_sql,
            source_identity=identity.model_dump(mode="json"),
            context_hash=ctx.context_hash,
        )
        pending = PendingApproval(
            approval_id=r02_approval_id,
            session_id=sid,
            turn_id=tid,
            task_id="waiting",
            plan_id=plan.plan_id,
            sql=pending_sql,
            status="PROCESSING",
            user_context=UserContext(
                user_id=owner, session_id=sid, turn_id=tid, role=UserRole.ADMIN
            ),
            source_identity=identity.model_dump(mode="json"),
            snapshot={
                "snapshot_version": 1,
                "question": "Count all orders",
                "original_question": "Count all orders",
                "analysis_mode": "MULTI_STEP",
                "plan": plan.model_dump(mode="json"),
                "artifacts": [] if only_in_plan_task else [prior.model_dump(mode="json")],
                "analysis_context": ctx.model_dump(mode="json"),
                "context_hash": ctx.context_hash,
                "source_identity": identity.model_dump(mode="json"),
                "reserved_attempt_id": r02_att.attempt_id,
                "approved_sql_hash": sha256_sql(pending_sql),
                "query_budget": r02_budget.model_dump(mode="json"),
            },
        )
        isolated_t4_env.store.save(pending)
        exec_calls = 0
        graph_called = False

        class _FakeGraph:
            async def ainvoke(self, state: dict[str, object]) -> dict[str, object]:
                nonlocal graph_called
                graph_called = True
                return {**state, "status": "COMPLETED", "final_answer": "Done"}

        def _fake_exec(**kw: object) -> dict[str, object]:
            nonlocal exec_calls
            exec_calls += 1
            return {
                "status": "SUCCESS",
                "sanitized_sql": kw["sql"],
                "data": [{pending_col: "OK"}],
                "columns": [pending_col],
                "row_count": 1,
            }

        monkeypatch.setattr(
            resource_approval_mod, "get_pending_store", lambda: isolated_t4_env.store
        )
        monkeypatch.setattr(
            db_connector, "get_current_source_identity", lambda: identity
        )
        monkeypatch.setattr(control_pipeline_mod, "run_control_pipeline", _fake_exec)
        monkeypatch.setattr(
            analytics_graph_mod, "build_analytics_graph", lambda: _FakeGraph()
        )
        await resource_approval_mod.continue_approval(
            pending,
            UserContext(user_id=owner, session_id=sid, turn_id=tid, role=role),
        )
        saved = isolated_t4_env.store.get(approval_id=pending.approval_id)
        inv = (saved.execution_result or {}).get("invalidation_reason") if saved else None
        return exec_calls, graph_called, inv

    assert await _run_case(prior_col="c_phone", pending_col="n_name", role=UserRole.ADMIN) == (
        1,
        True,
        None,
    )
    assert await _run_case(prior_col="c_name", pending_col="n_name", role=UserRole.ANALYST) == (
        1,
        True,
        None,
    )
    assert await _run_case(prior_col="c_name", pending_col="c_phone", role=UserRole.ANALYST) == (
        0,
        False,
        "UNAUTHORIZED_COLUMN",
    )
    assert await _run_case(prior_col="c_phone", pending_col="n_name", role=UserRole.ANALYST) == (
        0,
        False,
        "UNAUTHORIZED_COLUMN",
    )
    assert await _run_case(
        prior_col="c_phone",
        pending_col="n_name",
        role=UserRole.ANALYST,
        only_in_plan_task=True,
    ) == (0, False, "UNAUTHORIZED_COLUMN")
    assert await _run_case(
        prior_col="c_name",
        pending_col="n_name",
        role=UserRole.ANALYST,
        omit_prior_sql=True,
    ) == (0, False, "PRIOR_ARTIFACT_PROVENANCE_MISSING")

@pytest.mark.asyncio
async def test_chat_replacement_approval_rebinds_reserved_attempt(
    isolated_t4_env: SimpleNamespace,
    monkeypatch: pytest.MonkeyPatch,
    bind_pending_turn,
) -> None:
    from src.agents import control_pipeline as cp_pkg

    _fake_synthesizer_model(monkeypatch, target_task_id="task_1")
    pending = PendingApproval(session_id=f"chat-chain-ok-{uuid.uuid4().hex}", sql=EXACT_SQL_NONEMPTY)
    headers = await bind_pending_turn(pending)
    isolated_t4_env.counter.reset()

    def request_new_approval(*_args, **_kwargs):
        return {
            "status": "BLOCKED_HITL", "sanitized_sql": EXACT_SQL_NONEMPTY,
            "bytes_scanned": 4096, "hitl_reason": "Additional approval",
        }

    with monkeypatch.context() as patch:
        patch.setattr(cp_pkg, "run_control_pipeline", request_new_approval)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            first = await client.post("/api/v1/query/approve", headers=headers, json={
                "session_id": pending.session_id, "turn_id": pending.turn_id,
                "approval_id": pending.approval_id, "approved": True,
            })
            assert first.status_code == 200
    successor = isolated_t4_env.store.chat_pending(pending.session_id, pending.turn_id, pending.approval_id)
    assert successor is not None
    assert isolated_t4_env.counter.execute_calls == 0
    binding = successor.snapshot["query_budget"]["binding"]
    assert binding["approval_id"] == successor.approval_id
    assert binding["reserved_attempt_id"] == successor.snapshot["reserved_attempt_id"]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        second = await client.post("/api/v1/query/approve", headers=headers, json={
            "session_id": pending.session_id, "turn_id": pending.turn_id,
            "approval_id": successor.approval_id, "approved": True,
        })
        assert second.status_code == 200
        assert second.json()["status"] == "SUCCESS"
    assert isolated_t4_env.counter.execute_calls == 1
