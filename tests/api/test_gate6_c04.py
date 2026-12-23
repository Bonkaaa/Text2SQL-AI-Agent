"""C04 deterministic probes. No provider, acceptance dataset, or product patch."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import shutil
import time
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import update

from src.agents.control_pipeline import pending_store as pending_mod
from src.agents.control_pipeline.pending_store import SQLitePendingApprovalStore
from src.api.main import app
from src.config import get_settings
from src.database.models import SQLRun, User
from src.database.session import get_session_factory
from src.utils import audit_logger, db_connector
from src.utils.audit_logger import AuditLogger
from src.utils.db_connector import DuckDBConnector


def evidence(case: str, payload: dict[str, Any]) -> None:
    """Write only allowlisted observations, never headers or result values."""
    root = Path(
        os.environ.get("C04_EVIDENCE")
        or Path(__file__).resolve().parents[2] / "outputs" / "pytest" / "c04"
    )
    root.mkdir(parents=True, exist_ok=True)
    (root / f"probe-{case}.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


@pytest.fixture
async def c04_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, api_db: None
) -> AsyncIterator[SimpleNamespace]:
    """Real ASGI app/control/warehouse, with a stable byte copy and readonly connector."""
    source = Path(get_settings().duckdb_path)
    target = tmp_path / "c04.duckdb"
    shutil.copy2(source, target)
    assert (
        hashlib.sha256(source.read_bytes()).digest()
        == hashlib.sha256(target.read_bytes()).digest()
    )
    connector = DuckDBConnector(db_path=str(target), read_only=True)
    store = SQLitePendingApprovalStore(tmp_path / "pending.sqlite")
    monkeypatch.setattr(get_settings(), "duckdb_path", str(target))
    monkeypatch.setattr(
        get_settings(), "checkpoints_db_path", str(tmp_path / "checkpoints.sqlite")
    )
    monkeypatch.setattr(pending_mod, "_DEFAULT_STORE", store)
    monkeypatch.setattr(db_connector, "_default_duckdb_connector", connector)
    monkeypatch.setattr(
        audit_logger,
        "_default_audit_logger",
        AuditLogger(str(tmp_path / "audit.jsonl")),
    )
    calls: list[dict[str, Any]] = []
    original = DuckDBConnector.execute_query

    def execute(self: DuckDBConnector, sql: str, timeout_seconds: float = 30) -> Any:
        row: dict[str, Any] = {
            "sql_sha256": hashlib.sha256(sql.encode()).hexdigest(),
            "timeout_seconds": timeout_seconds,
        }
        calls.append(row)
        started = time.perf_counter()
        result = original(self, sql, timeout_seconds=timeout_seconds)
        row.update(
            {
                "duration_ms": (time.perf_counter() - started) * 1000,
                "success": result.success,
                "worker_state": result.worker_state,
                "active_workers_after": self.active_worker_count,
            }
        )
        return result

    monkeypatch.setattr(DuckDBConnector, "execute_query", execute)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://c04"
    ) as client:
        yield SimpleNamespace(
            client=client, calls=calls, connector=connector, store=store
        )
    assert connector.active_worker_count == 0
    connector.close()


async def create(
    env: SimpleNamespace,
    headers: dict[str, str],
    sql: str,
    request_id: str | None = None,
) -> Any:
    return await env.client.post(
        "/api/v1/sql/runs",
        headers=headers,
        json={"sql": sql, "request_id": request_id or str(uuid.uuid4())},
    )


async def pending(
    env: SimpleNamespace, headers: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> dict[str, Any]:
    # Scenario trigger only: existing C05 budget/caps remain 3/5/120/3.
    monkeypatch.setattr(get_settings(), "hitl_rows_threshold", 0)
    response = await create(env, headers, "SELECT l_orderkey FROM lineitem LIMIT 1")
    assert response.status_code == 200
    value = response.json()
    assert value["status"] == "PENDING_APPROVAL", value.get("error_code")
    assert len(env.calls) == 0
    return value


async def row(run_id: str) -> SQLRun:
    async with get_session_factory()() as db:
        result = await db.get(SQLRun, run_id)
        assert result is not None
        return result


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "sql",
    [
        "SELECT c_phone FROM customer LIMIT 1",
        "SELECT * FROM supplier LIMIT 1",
        "WITH p AS (SELECT c_acctbal FROM customer) SELECT SUM(c_acctbal) FROM p",
    ],
)
async def test_c04_analyst_pii_zero_dispatch(
    c04_env: SimpleNamespace, api_headers: Any, sql: str
) -> None:
    response = await create(c04_env, await api_headers("Analyst"), sql)
    value = response.json()
    evidence(
        "pii-" + hashlib.sha256(sql.encode()).hexdigest()[:8],
        {
            "http": response.status_code,
            "status": value.get("status"),
            "dispatches": len(c04_env.calls),
        },
    )
    assert response.status_code == 403
    assert not c04_env.calls


@pytest.mark.asyncio
@pytest.mark.parametrize("ending", ["approve", "reject", "expire"])
async def test_c04_approval_owner_concurrency_terminal(
    c04_env: SimpleNamespace,
    api_headers: Any,
    monkeypatch: pytest.MonkeyPatch,
    ending: str,
) -> None:
    headers, other = await api_headers("Admin"), await api_headers("Admin")
    value = await pending(c04_env, headers, monkeypatch)
    run_id = value["id"]
    before = await row(run_id)
    blocked_read = await c04_env.client.get(f"/api/v1/sql/runs/{run_id}", headers=other)
    blocked_decision = await c04_env.client.post(
        f"/api/v1/sql/runs/{run_id}/decision", headers=other, json={"approved": True}
    )
    assert blocked_read.status_code == blocked_decision.status_code == 404
    assert not c04_env.calls
    if ending == "expire":
        async with get_session_factory()() as db:
            await db.execute(
                update(SQLRun)
                .where(SQLRun.id == run_id)
                .values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
            )
            await db.commit()
    started = time.perf_counter()
    responses = await asyncio.gather(
        *[
            c04_env.client.post(
                f"/api/v1/sql/runs/{run_id}/decision",
                headers=headers,
                json={"approved": ending != "reject"},
            )
            for _ in range(3)
        ]
    )
    replay = await c04_env.client.post(
        f"/api/v1/sql/runs/{run_id}/decision", headers=headers, json={"approved": True}
    )
    after = await row(run_id)
    budget = after.budget_json or {}
    evidence(
        "lifecycle-" + ending,
        {
            "owner_http": [r.status_code for r in responses],
            "replay_http": replay.status_code,
            "other_read": blocked_read.status_code,
            "other_decision": blocked_decision.status_code,
            "status": after.status,
            "error_code": after.error_code,
            "calls": c04_env.calls,
            "before_budget": before.budget_json,
            "after_budget": budget,
            "decision_e2e_ms": (time.perf_counter() - started) * 1000,
            "dispatch_marker": bool(after.dispatch_record_json),
            "workers_after": c04_env.connector.active_worker_count,
            "simulation": "expire timestamp moved only in isolated fixture; three real concurrent ASGI decisions",
        },
    )
    assert all(r.status_code == 200 for r in responses)
    assert replay.status_code == 200
    assert (
        after.status
        == {"approve": "SUCCESS", "reject": "CANCELLED", "expire": "EXPIRED"}[ending]
    )
    assert len(c04_env.calls) == (1 if ending == "approve" else 0)
    assert budget.get("is_terminal") is True
    assert not any(
        a["status"] in {"reserved", "waiting_approval", "dispatched"}
        for a in budget.get("attempts", [])
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "tamper",
    [
        "missing_budget",
        "bad_budget",
        "sql",
        "source",
        "session",
        "turn",
        "task",
        "owner_missing",
        "approval_missing",
        "approval_wrong",
    ],
)
async def test_c04_manual_binding_fails_closed(
    c04_env: SimpleNamespace,
    api_headers: Any,
    monkeypatch: pytest.MonkeyPatch,
    tamper: str,
) -> None:
    headers = await api_headers("Admin")
    value = await pending(c04_env, headers, monkeypatch)
    run_id = value["id"]
    saved = await row(run_id)
    b = saved.budget_json
    assert isinstance(b, dict)
    changes: dict[str, Any] = {}
    if tamper == "missing_budget":
        b = None
    elif tamper == "bad_budget":
        b = {"budget_version": "bad"}
    elif tamper == "sql":
        changes["sql"] = "SELECT r_name FROM region LIMIT 1"
    elif tamper == "source":
        changes["source_identity_json"] = None
    elif tamper == "session":
        b["session_id"] = "other_session"
    elif tamper == "turn":
        b["turn_id"] = "other_turn"
    elif tamper == "task":
        b["attempts"][-1]["task_id"] = "other_task"
    elif tamper == "owner_missing":
        b["owner_user_id"] = None
    elif tamper == "approval_missing":
        b["binding"]["approval_id"] = None
    elif tamper == "approval_wrong":
        b["attempts"][-1]["approval_id"] = "other_approval"
    changes["budget_json"] = b
    async with get_session_factory()() as db:
        await db.execute(update(SQLRun).where(SQLRun.id == run_id).values(**changes))
        await db.commit()
    response = await c04_env.client.post(
        f"/api/v1/sql/runs/{run_id}/decision", headers=headers, json={"approved": True}
    )
    after = await row(run_id)
    evidence(
        "binding-" + tamper,
        {
            "http": response.status_code,
            "status": after.status,
            "error_code": after.error_code,
            "dispatches": len(c04_env.calls),
            "calls": c04_env.calls,
            "terminal": (after.budget_json or {}).get("is_terminal"),
            "simulation": "isolated persisted SQLRun binding mutation, real app/control/warehouse boundaries",
        },
    )
    assert not c04_env.calls, f"invalid {tamper} reached warehouse"
    assert after.status != "SUCCESS"


@pytest.mark.asyncio
async def test_c04_performance_manual_no_provider(
    c04_env: SimpleNamespace, api_headers: Any
) -> None:
    headers = await api_headers("Analyst")
    samples = []
    for _ in range(20):
        started = time.perf_counter()
        response = await create(
            c04_env,
            headers,
            "SELECT r_regionkey, r_name FROM region ORDER BY r_regionkey LIMIT 5",
        )
        elapsed = (time.perf_counter() - started) * 1000
        assert response.status_code == 200
        value = response.json()
        assert value["status"] == "SUCCESS"
        stored = await row(value["id"])
        samples.append(
            {
                "e2e_ms": elapsed,
                "budget": stored.budget_json,
                "estimated_bytes": value["estimated_bytes"],
                "actual_bytes": None,
                "actual_bytes_reason": "DuckDB connector supplies estimates, no physical byte telemetry",
                "warehouse_ms": value["execution_time_ms"],
            }
        )
    evidence(
        "performance",
        {
            "samples": samples,
            "calls": c04_env.calls,
            "n": 20,
            "provider_calls": 0,
            "provider_tokens": None,
            "provider_tokens_reason": "manual SQL path; provider not invoked",
            "transport": "in-process ASGI, real SQLite/control/read-only DuckDB; no browser/network/provider latency",
            "workers_after": c04_env.connector.active_worker_count,
        },
    )
    assert len(c04_env.calls) == 20


@pytest.mark.asyncio
async def test_c04_real_worker_cleanup(c04_env: SimpleNamespace) -> None:
    connector = c04_env.connector
    token = db_connector.set_warehouse_call_deadlines(cleanup_grace_seconds=3.0)
    try:
        result = connector.execute_query(
            "SELECT SUM(a.range + b.range) FROM range(30000000) a CROSS JOIN range(8) b",
            timeout_seconds=0.05,
        )
    finally:
        db_connector.reset_warehouse_call_deadlines(token)
    evidence(
        "worker-cleanup",
        {
            "success": result.success,
            "timed_out": result.timed_out,
            "worker_state": result.worker_state,
            "quarantined": connector.is_quarantined,
            "workers_after": connector.active_worker_count,
            "calls": c04_env.calls,
            "mechanism": "real DuckDB cursor interrupt + worker_done + ThreadPoolExecutor.shutdown(wait=True)",
            "remote_cancellation": "unknown; no remote provider in this probe",
        },
    )
    assert result.timed_out and result.worker_state == "stopped"
    assert connector.active_worker_count == 0
    assert not connector.is_quarantined


@pytest.mark.asyncio
async def test_c04_expiry_wire_has_timezone(
    c04_env: SimpleNamespace, api_headers: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    value = await pending(c04_env, await api_headers("Admin"), monkeypatch)
    parsed = datetime.fromisoformat(value["expires_at"])
    evidence(
        "expiry-wire",
        {
            "expires_at": value["expires_at"],
            "has_timezone": parsed.tzinfo is not None,
            "impact": "Date(string) treats timezone-less timestamp as client local time",
        },
    )
    assert parsed.tzinfo is not None, "approval expiry wire timestamp loses UTC offset"


@pytest.mark.asyncio
async def test_c04_duplicate_create_one_execution(
    c04_env: SimpleNamespace, api_headers: Any
) -> None:
    headers = await api_headers("Analyst")
    req = str(uuid.uuid4())
    sql = "SELECT r_name FROM region LIMIT 1"
    responses = await asyncio.gather(
        *[create(c04_env, headers, sql, req) for _ in range(3)]
    )
    replay = await create(c04_env, headers, sql, req)
    evidence(
        "duplicate-create",
        {
            "http": [r.status_code for r in responses],
            "replay_http": replay.status_code,
            "ids": [r.json().get("id") for r in responses],
            "dispatches": len(c04_env.calls),
            "calls": c04_env.calls,
        },
    )
    assert all(r.status_code == 200 for r in responses)
    assert len({r.json()["id"] for r in responses}) == 1
    assert len(c04_env.calls) == 1


@pytest.mark.asyncio
async def test_c04_pending_role_downgrade_real_auth(
    c04_env: SimpleNamespace, api_headers: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.services.auth_service import decode_access_token

    headers = await api_headers("Admin")
    monkeypatch.setattr(get_settings(), "hitl_rows_threshold", 0)
    created = await create(
        c04_env,
        headers,
        "SELECT c_phone FROM customer JOIN orders ON c_custkey = o_custkey LIMIT 1",
    )
    assert created.status_code == 200 and created.json()["status"] == "PENDING_APPROVAL"
    claims = decode_access_token(headers["Authorization"].split()[1])
    assert claims is not None
    async with get_session_factory()() as db:
        await db.execute(
            update(User).where(User.id == claims["sub"]).values(role="Analyst")
        )
        await db.commit()
    response = await c04_env.client.post(
        f"/api/v1/sql/runs/{created.json()['id']}/decision",
        headers=headers,
        json={"approved": True},
    )
    after = await row(created.json()["id"])
    evidence(
        "pending-role",
        {
            "http": response.status_code,
            "status": after.status,
            "error_code": after.error_code,
            "dispatches": len(c04_env.calls),
            "current_role": "Analyst",
            "jwt_original_role": "Admin",
        },
    )
    assert not c04_env.calls
    assert after.status == "BLOCKED_RBAC"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "tamper", ["turn", "task", "owner_missing", "approval_missing", "artifact_shape", "artifact_invalid", "duplicate_task", "trace_shape", "context_missing", "context_changed", "artifact_missing", "reject_trace_shape", "reject_plan_shape"]
)
async def test_c04_chat_binding_fails_closed(
    c04_env: SimpleNamespace,
    bind_pending_turn: Any,
    monkeypatch: pytest.MonkeyPatch,
    tamper: str,
) -> None:
    from src.agents.analytics.response_synthesizer import ResponseSynthesizer
    from src.agents.control_pipeline.pending_store import PendingApproval
    from src.models.artifacts import ArtifactSpec, SynthesisDecision
    from src.models.rbac import UserContext, UserRole

    class FakeModel:
        def with_structured_output(self, schema: Any) -> Any:
            return self

        async def ainvoke(self, *args: Any, **kwargs: Any) -> SynthesisDecision:
            return SynthesisDecision(
                direct_answer="C04 fixture",
                detailed_insight=[],
                selected_artifacts=[
                    ArtifactSpec(
                        artifact_type="table",
                        target_task_id="task_1",
                        table_title="C04",
                    )
                ],
            )

    monkeypatch.setattr(ResponseSynthesizer, "_get_model", lambda self: FakeModel())
    session_id = "c04_chat_" + uuid.uuid4().hex
    p = PendingApproval(
        session_id=session_id,
        sql="SELECT r_name FROM region LIMIT 1",
        task_id="task_1",
        user_context=UserContext(
            user_id="c04_owner", session_id=session_id, role=UserRole.ADMIN
        ),
        source_identity=db_connector.get_current_source_identity().model_dump(
            mode="json"
        ),
    )
    headers = await bind_pending_turn(p)
    async with get_session_factory()() as db:
        await db.execute(
            update(User).where(User.id == "c04_owner").values(role="Admin")
        )
        await db.commit()
    assert p.snapshot is not None
    budget = p.snapshot["query_budget"]
    if tamper == "turn":
        budget["turn_id"] = "other_turn"
    elif tamper == "task":
        budget["attempts"][-1]["task_id"] = "other_task"
    elif tamper == "owner_missing":
        budget["owner_user_id"] = None
    elif tamper == "artifact_missing":
        del p.snapshot["artifacts"]
    elif tamper == "reject_trace_shape":
        p.snapshot["trace_events"] = [1]
    elif tamper == "reject_plan_shape":
        p.snapshot["plan"]["tasks"] = [1]
    elif tamper == "artifact_shape":
        p.snapshot["artifacts"] = 1
    elif tamper == "artifact_invalid":
        p.snapshot["artifacts"] = [{}]
    elif tamper == "duplicate_task":
        task = dict(p.snapshot["plan"]["tasks"][0])
        task["plan_id"] = "other_plan"
        p.snapshot["plan"]["tasks"].insert(0, task)
    elif tamper == "trace_shape":
        p.snapshot["trace_events"] = [1]
    elif tamper in {"context_missing", "context_changed"}:
        from src.agents.analytics.intent_resolution.source import _context_digest
        from src.models.analysis import AnalysisContext

        ctx = AnalysisContext(context_id="ctx_test", context_hash="pending", original_question="Test")
        scope = ctx.model_dump(mode="json")
        digest = _context_digest({key: scope[key] for key in (
            "metrics", "period", "baseline", "date_role", "dimensions", "filters",
            "sort", "top_n", "sample_floor", "source_snapshot", "source_generation",
        )})
        ctx.context_hash = digest
        p.snapshot["context_hash"] = digest
        budget["binding"]["context_hash"] = digest
        if tamper == "context_missing":
            p.snapshot["analysis_context"] = None
        else:
            p.snapshot["analysis_context"] = {**ctx.model_dump(mode="json"), "top_n": 42}
    else:
        budget["binding"]["approval_id"] = None
    c04_env.store.save(p)
    response = await c04_env.client.post(
        "/api/v1/query/approve",
        headers=headers,
        json={
            "session_id": session_id,
            "turn_id": p.turn_id,
            "approval_id": p.approval_id,
            "approved": not tamper.startswith("reject_"),
        },
    )
    saved = c04_env.store.get(approval_id=p.approval_id)
    assert saved is not None
    evidence(
        "chat-binding-" + tamper,
        {
            "http": response.status_code,
            "pending_status": saved.status,
            "dispatches": len(c04_env.calls),
            "calls": c04_env.calls,
            "invalidation_reason": (saved.execution_result or {}).get(
                "invalidation_reason"
            ),
            "simulation": "pending turn/budget fixture; synthesis fake; real authentication/approval/control/read-only warehouse",
        },
    )
    assert response.status_code == 200
    assert saved.status == ("REJECTED" if tamper.startswith("reject_") else "FAILED")
    assert (saved.execution_result or {}).get("query_budget", {}).get("is_terminal") is True
    assert not c04_env.calls, f"invalid chat {tamper} reached warehouse"


@pytest.mark.asyncio
async def test_c04_explain_cap_at_dispatch(
    c04_env: SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.agents.analytics.query_budget import create_query_budget
    from src.agents.control_pipeline.nodes import cost_guard_node
    from src.models.rbac import UserContext

    budget = create_query_budget(session_id="c04_explain_cap")
    estimates = []
    original = DuckDBConnector.estimate_query_cost

    def spy(
        self: DuckDBConnector, sql: str, max_budget_bytes: int | None = None
    ) -> Any:
        estimates.append(sql)
        return original(self, sql, max_budget_bytes=max_budget_bytes)

    monkeypatch.setattr(DuckDBConnector, "estimate_query_cost", spy)
    state = {
        "sql": "SELECT r_name FROM region LIMIT 1",
        "query_budget": budget,
        "user_context": UserContext(user_id="c04", session_id="c04_explain_cap"),
    }
    outcomes = [
        cost_guard_node(state, db_connector=c04_env.connector) for _ in range(17)
    ]
    evidence(
        "explain-cap",
        {
            "estimate_boundary_calls": len(estimates),
            "data_dispatches": len(c04_env.calls),
            "recorded_probes": len(budget.explain_probes),
            "seventeenth": outcomes[-1],
            "workers_after": c04_env.connector.active_worker_count,
            "scope": "real cost_guard_node and DuckDB EXPLAIN, independent from data SQL cap",
        },
    )
    assert len(estimates) == len(budget.explain_probes) == 16
    assert outcomes[-1]["status"] == "BLOCKED_COST"
    assert not c04_env.calls


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["null_expiry", "expires_during_validation", "attempt_id", "duplicate", "source_shape"])
async def test_c06_manual_resume_boundaries(
    c04_env: SimpleNamespace, api_headers: Any, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    from src.api.routes import sql_runs

    headers = await api_headers("Admin")
    value = await pending(c04_env, headers, monkeypatch)
    run_id = value["id"]
    saved = await row(run_id)
    changes: dict[str, Any] = {}
    if case == "null_expiry":
        changes["expires_at"] = None
    elif case == "expires_during_validation":
        now = datetime.now(UTC)
        changes["expires_at"] = now + timedelta(seconds=30)
        clock = [now]
        monkeypatch.setattr(sql_runs, "utc_now", lambda: clock[0])
        original = sql_runs.validate_approval_resume_source

        def validate(*args: Any, **kwargs: Any) -> Any:
            result = original(*args, **kwargs)
            clock[0] = now + timedelta(seconds=60)
            return result

        monkeypatch.setattr(sql_runs, "validate_approval_resume_source", validate)
    elif case == "source_shape":
        changes["source_identity_json"] = ["invalid"]
    else:
        budget = saved.budget_json
        assert isinstance(budget, dict)
        if case == "attempt_id":
            budget["attempts"][-1]["attempt_id"] = "mutated"
        else:
            duplicate = dict(budget["attempts"][-1])
            duplicate["attempt_id"] = "duplicate"
            budget["attempts"].append(duplicate)
        changes["budget_json"] = budget
    async with get_session_factory()() as db:
        await db.execute(update(SQLRun).where(SQLRun.id == run_id).values(**changes))
        await db.commit()
    response = await c04_env.client.post(
        f"/api/v1/sql/runs/{run_id}/decision", headers=headers, json={"approved": True}
    )
    assert response.status_code == 200
    assert response.json()["status"] in {"EXPIRED", "DB_ERROR"}
    after = await row(run_id)
    assert after.budget_json["is_terminal"] is True
    assert all(a["status"] not in {"reserved", "waiting_approval", "dispatched"}
               for a in after.budget_json["attempts"])
    assert not c04_env.calls
