"""Gate 3 API and durable HITL approval CAS / restart / SQLRun isolation tests."""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path
from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import update

from src.agents.analytics import nodes as analytics_nodes
from src.agents.analytics.query_budget import sha256_sql
from src.agents.analytics.response_synthesizer import ResponseSynthesizer
from src.agents.control_pipeline import pending_store as pending_store_mod
from src.agents.control_pipeline.pending_store import (
    PendingApproval,
    SQLitePendingApprovalStore,
)
from src.api.conversation_turns import active_turn
from src.api.dependencies import get_current_user_context
from src.api.main import app
from src.config import get_settings
from src.database.models import Conversation, SQLRun, User
from src.database.session import get_session_factory
from src.models.artifacts import ArtifactSpec, SynthesisDecision
from src.models.rbac import UserContext, UserRole
from src.services.auth_service import create_access_token
from src.utils import audit_logger as audit_logger_mod
from src.utils import db_connector
from src.utils.audit_logger import AuditLogger
from src.utils.db_connector import DuckDBConnector
from src.utils.tpch_seeder import seed_tpch_data


def _fake_synth(monkeypatch: pytest.MonkeyPatch) -> None:
    class _Runner:
        async def ainvoke(self, *_a, **_kw) -> SynthesisDecision:
            return SynthesisDecision(
                direct_answer="Kết quả phê duyệt",
                detailed_insight=[],
                selected_artifacts=[
                    ArtifactSpec(
                        artifact_type="table",
                        target_task_id="task_1",
                        table_title="Bảng",
                    )
                ],
            )

    class _Model:
        def with_structured_output(self, _schema):
            return _Runner()

    monkeypatch.setattr(ResponseSynthesizer, "_get_model", lambda self: _Model())


@pytest.fixture
def isolated_g3_api(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, api_db: None
) -> SimpleNamespace:
    db_path = tmp_path / "tpch_api_g3.duckdb"
    seeded = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    seeded.close()
    conn = DuckDBConnector(db_path=str(db_path), read_only=True)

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
    monkeypatch.setattr(db_connector, "_default_duckdb_connector", conn)
    monkeypatch.setattr(
        "src.agents.control_pipeline.nodes.get_duckdb_connector",
        lambda: db_connector.get_duckdb_connector(),
    )
    monkeypatch.setattr(db_connector, "_last_reconnect_at", 0.0)
    monkeypatch.setattr(db_connector, "_last_reconnect_result", None)

    exec_calls: list[str] = []
    orig_exec = DuckDBConnector.execute_query

    def spy_execute(self: DuckDBConnector, sql: str, timeout_seconds: int = 30):
        exec_calls.append(sql)
        return orig_exec(self, sql, timeout_seconds=timeout_seconds)

    monkeypatch.setattr(DuckDBConnector, "execute_query", spy_execute)
    _fake_synth(monkeypatch)
    monkeypatch.setattr(
        analytics_nodes,
        "aexecute_analysis_task",
        lambda **_kw: pytest.fail("No additional tasks should spawn in single-task resume"),
    )

    yield SimpleNamespace(store=store, conn=conn, exec_calls=exec_calls, db_path=db_path)
    conn.close()


@pytest.mark.asyncio
async def test_concurrent_double_approve_and_replay_execute_warehouse_once(
    isolated_g3_api: SimpleNamespace, bind_pending_turn
):
    sess_id = f"sess_cas_{uuid.uuid4().hex[:8]}"
    user_ctx = UserContext(
        user_id="owner_1", session_id=sess_id, role=UserRole.ADMIN
    )
    isolated_g3_api.store.register_or_verify_session(sess_id, "owner_1", authenticated_owner=True)
    pending = PendingApproval(
        session_id=sess_id,
        sql="SELECT r_regionkey, r_name FROM region ORDER BY r_regionkey LIMIT 5",
        reason="hitl check",
        estimated_bytes=64,
        estimated_rows=5,
        tables_used=["region"],
        user_context=user_ctx,
        source_identity=db_connector.get_current_source_identity().model_dump(mode="json"),
    )
    headers = await bind_pending_turn(pending)
    isolated_g3_api.store.save(pending)

    try:
        app.dependency_overrides[get_current_user_context] = lambda: user_ctx
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            r1, r2 = await asyncio.gather(
                client.post(
                    "/api/v1/query/approve",
                    headers=headers,
                    json={
                        "session_id": sess_id,
                        "turn_id": pending.turn_id,
                        "approval_id": pending.approval_id,
                        "approved": True,
                    },
                ),
                client.post(
                    "/api/v1/query/approve",
                    headers=headers,
                    json={
                        "session_id": sess_id,
                        "turn_id": pending.turn_id,
                        "approval_id": pending.approval_id,
                        "approved": True,
                    },
                ),
            )
            assert r1.status_code == 200 and r2.status_code == 200
            # Replay after completion must not execute again.
            r3 = await client.post(
                "/api/v1/query/approve",
                headers=headers,
                json={
                    "session_id": sess_id,
                    "turn_id": pending.turn_id,
                    "approval_id": pending.approval_id,
                    "approved": True,
                },
            )
            assert r3.status_code == 200
    finally:
        app.dependency_overrides.clear()

    assert len(isolated_g3_api.exec_calls) == 1
    saved = isolated_g3_api.store.get(approval_id=pending.approval_id)
    assert saved is not None and saved.dispatch_record is not None
    turn_payload = (saved.execution_result or {}).get("turn") or {}
    qb_meta = (turn_payload.get("metadata") or {}).get("query_budget") or {}
    assert qb_meta["counters"]["sql_dispatched_count"] == 1


@pytest.mark.asyncio
async def test_crashed_dispatch_record_blocks_reclaim_and_fails_recovery(
    isolated_g3_api: SimpleNamespace, bind_pending_turn
):
    sess_id = f"sess_crash_{uuid.uuid4().hex[:8]}"
    user_ctx = UserContext(user_id="owner_2", session_id=sess_id, role=UserRole.ADMIN)
    pending = PendingApproval(
        session_id=sess_id,
        sql="SELECT COUNT(*) AS cnt FROM region",
        reason="hitl",
        estimated_bytes=64,
        estimated_rows=5,
        tables_used=["region"],
        user_context=user_ctx,
        source_identity=db_connector.get_current_source_identity().model_dump(mode="json"),
    )
    await bind_pending_turn(pending)
    pending.status = "PROCESSING"
    pending.processing_started_at = 1.0  # stale lease
    pending.processing_owner = "crashed_worker"
    pending.dispatch_record = {"dispatch_id": "d_old", "sql_hash": sha256_sql(pending.sql)}
    isolated_g3_api.store.save(pending)

    # Legacy claim_for_processing must not reclaim a record that already dispatched once.
    claimed, _, _claim_status = isolated_g3_api.store.claim_for_processing(
        pending.approval_id, session_id=sess_id, lease_timeout=0.0
    )
    assert claimed is False

    # Simulated conversation recovery after crash fails closed with recovery_budget_unavailable.
    async with get_session_factory()() as db:
        conv = await db.get(Conversation, sess_id)
        assert conv is not None
        await active_turn(db, conv)
        await db.commit()

    after = isolated_g3_api.store.get(approval_id=pending.approval_id)
    assert after is not None and after.status == "FAILED"
    assert (after.execution_result or {}).get("invalidation_reason") == "recovery_budget_unavailable"
    assert (after.execution_result or {}).get("budget_terminal_reason") == "recovery_budget_unavailable"
    assert len(isolated_g3_api.exec_calls) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("tamper_kind", "expected_reason"),
    [
        ("legacy_no_budget", "LEGACY_BUDGET_UNVERIFIED"),
        ("sql_changed", "APPROVED_SQL_CHANGED"),
        ("role_downgraded", "UNAUTHORIZED_COLUMN"),
        ("source_drifted", "SOURCE_VERSION_CHANGED"),
    ],
)
async def test_resume_invalidation_on_legacy_sql_role_and_source_change(
    isolated_g3_api: SimpleNamespace,
    bind_pending_turn,
    tamper_kind: str,
    expected_reason: str,
):
    sess_id = f"sess_inv_{tamper_kind}_{uuid.uuid4().hex[:6]}"
    sql = (
        "SELECT c_phone FROM customer LIMIT 5"
        if tamper_kind == "role_downgraded"
        else "SELECT r_name FROM region LIMIT 5"
    )
    creator_role = UserRole.ADMIN
    pending = PendingApproval(
        session_id=sess_id,
        sql=sql,
        reason="hitl",
        estimated_bytes=64,
        estimated_rows=5,
        tables_used=["customer"] if tamper_kind == "role_downgraded" else ["region"],
        user_context=UserContext(user_id="owner_inv", session_id=sess_id, role=creator_role),
        source_identity=db_connector.get_current_source_identity().model_dump(mode="json"),
    )
    isolated_g3_api.store.register_or_verify_session(sess_id, "owner_inv", authenticated_owner=True)
    headers = await bind_pending_turn(pending)
    if tamper_kind == "legacy_no_budget":
        assert pending.snapshot is not None
        pending.snapshot.pop("query_budget", None)
        pending.snapshot.pop("snapshot_version", None)
    elif tamper_kind == "sql_changed":
        pending.sql = "SELECT r_regionkey FROM region LIMIT 1"
    elif tamper_kind == "source_drifted":
        pending.source_identity = {
            **pending.source_identity,
            "snapshot_fingerprint": "drifted_snapshot_fingerprint_value",
        }
    isolated_g3_api.store.save(pending)

    decision_user = UserContext(
        user_id="owner_inv",
        session_id=sess_id,
        role=UserRole.ANALYST if tamper_kind == "role_downgraded" else UserRole.ADMIN,
    )
    try:
        app.dependency_overrides[get_current_user_context] = lambda: decision_user
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/v1/query/approve",
                headers=headers,
                json={
                    "session_id": sess_id,
                    "turn_id": pending.turn_id,
                    "approval_id": pending.approval_id,
                    "approved": True,
                },
            )
            assert resp.status_code == 200
    finally:
        app.dependency_overrides.clear()

    assert len(isolated_g3_api.exec_calls) == 0
    saved = isolated_g3_api.store.get(approval_id=pending.approval_id)
    assert saved is not None and saved.status == "FAILED"
    inv = ((saved.execution_result or {}).get("invalidation_reason") or "").lower()
    assert inv == expected_reason.lower() or (
        tamper_kind == "source_drifted" and "source" in inv
    )


@pytest.mark.asyncio
async def test_manual_sql_run_isolated_budget_cas_and_legacy_rejection(
    isolated_g3_api: SimpleNamespace,
):
    admin_id = f"admin_{uuid.uuid4().hex[:8]}"
    user_ctx = UserContext(user_id=admin_id, session_id="sql_ui", role=UserRole.ADMIN)
    async with get_session_factory()() as db:
        db.add(
            User(
                id=admin_id,
                email=f"{admin_id}@example.com",
                hashed_password="x",
                full_name="Admin User",
                role=UserRole.ADMIN.value,
            )
        )
        await db.commit()
    token = create_access_token(
        user_id=admin_id,
        email=f"{admin_id}@example.com",
        role=UserRole.ADMIN.value,
    )
    headers = {"Authorization": f"Bearer {token}"}

    try:
        app.dependency_overrides[get_current_user_context] = lambda: user_ctx
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            create_resp = await client.post(
                "/api/v1/sql/runs",
                headers=headers,
                json={
                    "sql": "SELECT r_name FROM region LIMIT 3",
                    "request_id": str(uuid.uuid4()),
                },
            )
            assert create_resp.status_code == 200
            run_data = create_resp.json()
            assert run_data["status"] == "PENDING_APPROVAL"
            run_id = run_data["id"]

            # Inspect persisted independent sql_run budget before approval.
            async with get_session_factory()() as db:
                row = await db.get(SQLRun, run_id)
                assert row is not None and isinstance(row.budget_json, dict)
                assert row.budget_json["execution_scope"] == "sql_run"
                assert row.budget_json["sql_dispatched_count"] == 0

            # Concurrent double approve executes warehouse ONCE via dispatch_record_json CAS.
            d1, d2 = await asyncio.gather(
                client.post(
                    f"/api/v1/sql/runs/{run_id}/decision",
                    headers=headers,
                    json={"approved": True},
                ),
                client.post(
                    f"/api/v1/sql/runs/{run_id}/decision",
                    headers=headers,
                    json={"approved": True},
                ),
            )
            assert d1.status_code == 200 and d2.status_code == 200
            assert len(isolated_g3_api.exec_calls) == 1

            # Seed legacy SQLRun row lacking budget_json -> approval decision refuses fail-closed.
            legacy_resp = await client.post(
                "/api/v1/sql/runs",
                headers=headers,
                json={
                    "sql": "SELECT n_name FROM nation LIMIT 2",
                    "request_id": str(uuid.uuid4()),
                },
            )
            legacy_id = legacy_resp.json()["id"]
            async with get_session_factory()() as db:
                await db.execute(
                    update(SQLRun).where(SQLRun.id == legacy_id).values(budget_json=None)
                )
                await db.commit()
            legacy_dec = await client.post(
                f"/api/v1/sql/runs/{legacy_id}/decision",
                headers=headers,
                json={"approved": True},
            )
            assert legacy_dec.status_code == 200
            assert legacy_dec.json()["status"] == "DB_ERROR"
            assert legacy_dec.json()["error_code"] == "LEGACY_BUDGET_UNVERIFIED"
            assert len(isolated_g3_api.exec_calls) == 1
    finally:
        app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_g3_cr04_approval_timeout_after_prior_task_success_persists_partial_turn_and_context_head(
    isolated_g3_api: SimpleNamespace,
    bind_pending_turn,
    monkeypatch: pytest.MonkeyPatch,
):
    from datetime import date

    from src.agents.analytics.query_budget import cancel_execution
    from src.api.analysis_context import load_conversation_scope_state
    from src.models.analysis import (
        AnalysisContext,
        AnalysisQueryBudget,
        ResolvedMetricRef,
        ResolvedPeriod,
    )
    from src.models.artifacts import AnalysisPlan, AnalysisTask, QueryArtifact

    sess_id = f"sess_cr04_{uuid.uuid4().hex[:8]}"
    turn_id = str(uuid.uuid4())
    user_ctx = UserContext(
        user_id="owner_cr04",
        session_id=sess_id,
        turn_id=turn_id,
        role=UserRole.ADMIN,
    )
    isolated_g3_api.store.register_or_verify_session(
        sess_id, "owner_cr04", authenticated_owner=True
    )

    source_identity = db_connector.get_current_source_identity()
    net_rev_version = source_identity.metric_catalog_versions["net_revenue"]
    ctx_obj = AnalysisContext(
        context_id="ctx_cr04_1",
        context_hash="hash_cr04_ctx",
        original_question="Doanh thu năm 1995 theo vùng và chi tiết bổ sung",
        metrics=[
            ResolvedMetricRef(
                metric_id="net_revenue",
                version=net_rev_version,
                definition_source="catalog",
                expression="SUM(l_extendedprice * (1 - l_discount))",
            )
        ],
        period=ResolvedPeriod(
            kind="range",
            start=date(1995, 1, 1),
            end_exclusive=date(1996, 1, 1),
            grain="year",
        ),
        date_role="order_date",
        source_id=source_identity.source_id,
        source_snapshot=source_identity.snapshot_fingerprint,
        source_generation=source_identity.connector_generation,
        source_trusted=source_identity.is_trusted,
        metric_catalog_versions=dict(source_identity.metric_catalog_versions),
        business_reference_date=date(1996, 1, 1),
    )

    from src.agents.analytics.intent_resolution.source import _context_digest

    scope = ctx_obj.model_dump(mode="json")
    ctx_obj.context_hash = _context_digest({key: scope[key] for key in (
        "metrics", "period", "baseline", "date_role", "dimensions", "filters",
        "sort", "top_n", "sample_floor", "source_snapshot", "source_generation",
    )})

    task1_art = QueryArtifact(
        task_id="task_1",
        sql="SELECT r_name, 100.0 AS val FROM region LIMIT 1",
        status="SUCCESS",
        columns=["r_name", "val"],
        data=[{"r_name": "AFRICA", "val": "100.0"}],
        row_count=1,
        tables_used=["region"],
        columns_used=["r_name"],
        execution_time_ms=5.0,
    )
    pending_sql = "SELECT r_regionkey, r_name FROM region LIMIT 5"
    pending = PendingApproval(
        session_id=sess_id,
        turn_id=turn_id,
        plan_id="plan_cr04_1",
        task_id="task_2",
        sql=pending_sql,
        reason="hitl check task 2",
        estimated_bytes=64,
        estimated_rows=5,
        tables_used=["region"],
        user_context=user_ctx,
        source_identity=source_identity.model_dump(mode="json"),
    )
    headers = await bind_pending_turn(pending)
    turn_id = pending.turn_id
    plan_obj = AnalysisPlan(
        plan_id=pending.plan_id,
        goal="Phân tích đa bước CR04",
        tasks=[
            AnalysisTask(
                task_id="task_1",
                plan_id=pending.plan_id,
                description="Bước 1",
                status="COMPLETED",
                query_artifact=task1_art,
            ),
            AnalysisTask(
                task_id="task_2",
                plan_id=pending.plan_id,
                description="Bước 2",
                status="BLOCKED_HITL",
            ),
        ],
    )
    assert pending.snapshot is not None
    pending.snapshot["plan"] = plan_obj.model_dump(mode="json")
    pending.snapshot["artifacts"] = [task1_art.model_dump(mode="json")]
    pending.snapshot["analysis_context"] = ctx_obj.model_dump(mode="json")
    pending.snapshot["context_hash"] = ctx_obj.context_hash
    raw_budget = AnalysisQueryBudget.model_validate(pending.snapshot["query_budget"])
    raw_budget.binding.context_hash = ctx_obj.context_hash
    pending.snapshot["query_budget"] = raw_budget.model_dump(mode="json")
    isolated_g3_api.store.save(pending)

    def _timeout_pipeline(**kwargs):
        qb = kwargs.get("query_budget")
        if qb is not None:
            cancel_execution(qb, "active_time_exhausted", "Simulated task 2 timeout.")
        return {
            "is_valid": False,
            "status": "TIMEOUT",
            "error_type": "ACTIVE_TIME_EXHAUSTED",
            "error_message": "Truy vấn bước 2 vượt quá thời gian ngân sách.",
            "actionable_feedback": "Giảm phạm vi truy vấn.",
            "execution_time_ms": 42.0,
            "budget_terminal_reason": "active_time_exhausted",
            "sanitized_sql": pending_sql,
            "tables_used": ["region"],
            "columns_used": ["r_regionkey", "r_name"],
        }

    monkeypatch.setattr(
        "src.agents.control_pipeline.run_control_pipeline", _timeout_pipeline
    )
    monkeypatch.setattr(
        "src.agents.control_pipeline.builder.run_control_pipeline", _timeout_pipeline
    )

    try:
        app.dependency_overrides[get_current_user_context] = lambda: user_ctx
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.post(
                "/api/v1/query/approve",
                headers=headers,
                json={
                    "session_id": sess_id,
                    "turn_id": turn_id,
                    "approval_id": pending.approval_id,
                    "approved": True,
                },
            )
            assert resp.status_code == 200
            body = resp.json()
            assert body["status"] == "TIMEOUT"
            assert body["turn"]["status"] == "PARTIAL"
            assert body["turn"]["is_partial"] is True
            assert len(body["turn"]["artifacts"]) == 1
            assert body["turn"]["artifacts"][0]["status"] == "SUCCESS"
            assert body["turn"]["data"] == [{"r_name": "AFRICA", "val": "100.0"}]
            assert body["turn"]["metadata"]["budget_terminal_reason"] == "active_time_exhausted"

            conv_resp = await client.get(f"/api/v1/conversations/{sess_id}", headers=headers)
            assert conv_resp.status_code == 200
            msgs = conv_resp.json()["messages"]
            assistant_msgs = [m for m in msgs if m["sender"] == "assistant"]
            assert assistant_msgs[-1]["status"] == "PARTIAL"
    finally:
        app.dependency_overrides.clear()

    saved = isolated_g3_api.store.get(approval_id=pending.approval_id)
    assert saved is not None and saved.status == "FAILED"
    async with get_session_factory()() as db:
        scope_state = await load_conversation_scope_state(db, sess_id)
    tid_key = str(turn_id).lower()
    assert tid_key in scope_state.all_reusable_turns
    assert any(
        h.turn_id == tid_key and h.status == "PARTIAL"
        for h in scope_state.eligible_heads
    )
