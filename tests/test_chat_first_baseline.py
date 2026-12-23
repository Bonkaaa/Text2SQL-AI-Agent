"""Characterize the current chat-first behavior in the isolated baseline."""

import asyncio
import secrets
import uuid
from collections.abc import AsyncIterator
from datetime import timedelta
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, Mock

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from langchain_core.messages import AIMessage
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.types import interrupt
from sqlalchemy.engine import make_url

from src.agents import supervisor
from src.agents.analytics import task_executor
from src.agents.control_pipeline.pending_store import get_pending_approval
from src.api.main import app
from src.api.routes import query
from src.config import get_settings
from src.database import init_db
from src.database.models import User
from src.database.session import get_session_factory
from src.models.artifacts import AnalysisTask
from src.models.rbac import UserContext, UserRole
from src.models.state import SQLGenerationResult
from src.services.auth_service import create_access_token, decode_access_token
from src.utils import db_connector
from src.utils.audit_logger import get_audit_logger
from src.utils.session_tracer import SessionTracer

pytestmark = pytest.mark.skipif(
    get_settings().app_env != "testing"
    or make_url(get_settings().database_url).database
    != (Path.cwd() / "app.db").as_posix()
    or not Path.cwd().parent.name.startswith("querypilot-phase0-"),
    reason="Run via scripts/run_chat_first_backend.py",
)


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    await init_db()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as session:
        yield session


@pytest.fixture
def production_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "app_env", "production")
    # These baseline cases explicitly exercise the opt-in public registration flow.
    monkeypatch.setattr(settings, "public_registration_enabled", True)


async def register(client: AsyncClient, name: str) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": f"{name}@example.com",
            "password": secrets.token_urlsafe(24),
            "full_name": name,
        },
    )
    assert response.status_code == 201
    return response.json()


def bearer(account: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {account['access_token']}"}


@pytest.mark.asyncio
async def test_auth_01_public_registration_assigns_analyst(
    client: AsyncClient, production_settings: None
) -> None:
    payload = {
        "email": "phase1-registration@example.com",
        "password": secrets.token_urlsafe(24),
        "full_name": "Phase 1",
    }
    rejected = await client.post(
        "/api/v1/auth/register", json={**payload, "role": "Admin"}
    )
    assert rejected.status_code == 422
    for invalid in ({"full_name": "   "}, {"password": "ắ" * 25}):
        rejected = await client.post(
            "/api/v1/auth/register", json={**payload, **invalid}
        )
        assert rejected.status_code == 422
        assert payload["password"] not in rejected.text
        assert "input" not in rejected.json()["detail"][0]

    responses = await asyncio.gather(
        client.post("/api/v1/auth/register", json=payload),
        client.post("/api/v1/auth/register", json=payload),
    )
    assert sorted(response.status_code for response in responses) == [201, 400]
    account = next(
        response.json() for response in responses if response.status_code == 201
    )
    claims = decode_access_token(account["access_token"])
    assert claims is not None and claims["role"] == "Analyst"
    profile = await client.get("/api/v1/auth/me", headers=bearer(account))
    assert profile.json() == account["user"]
    assert (
        await client.get("/api/v1/audit/logs", headers=bearer(account))
    ).status_code == 403


@pytest.mark.asyncio
async def test_jwt_uses_current_account_state(client: AsyncClient) -> None:
    account = await register(client, "phase1-current-role")
    user_id = account["user"]["id"]
    email = account["user"]["email"]
    async with get_session_factory()() as db:
        user = await db.get(User, user_id)
        assert user is not None
        user.role = "Admin"
        await db.commit()
        token = create_access_token(user_id, email, "Admin")
        headers = {"Authorization": f"Bearer {token}"}
        assert (
            await client.get("/api/v1/audit/logs", headers=headers)
        ).status_code == 200
        user.role = "Business_User"
        await db.commit()
        profile = await client.get("/api/v1/auth/me", headers=headers)
        assert profile.json()["role"] == "BusinessUser"
        assert (
            await client.get("/api/v1/audit/logs", headers=headers)
        ).status_code == 403
        settings = get_settings()
        for claims in ({"sub": user_id}, {"exp": 2_000_000_000}):
            incomplete = jwt.encode(
                claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
            )
            missing = await client.get(
                "/api/v1/auth/me", headers={"Authorization": f"Bearer {incomplete}"}
            )
            assert missing.status_code == 401
        expired = create_access_token(user_id, email, "Admin", timedelta(seconds=-1))
        assert (
            await client.get(
                "/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"}
            )
        ).status_code == 401
        user.is_active = False
        await db.commit()
    assert (await client.get("/api/v1/auth/me", headers=headers)).status_code == 401


@pytest.mark.asyncio
async def test_auth_03_spoofed_header_cannot_read_conversation(
    client: AsyncClient, production_settings: None
) -> None:
    account_a = await register(client, "phase0-owner-a")
    account_b = await register(client, "phase0-owner-b")
    created = await client.post(
        "/api/v1/conversations", headers=bearer(account_a), json={"title": "A"}
    )
    assert created.status_code == 201
    url = f"/api/v1/conversations/{created.json()['id']}"
    assert (await client.get(url, headers=bearer(account_a))).status_code == 200
    assert (await client.get(url, headers=bearer(account_b))).status_code == 404
    spoofed = await client.get(url, headers={"X-User-Id": account_a["user"]["id"]})
    assert spoofed.status_code == 401


@pytest.mark.asyncio
async def test_chat_01_owner_can_reopen_without_session_token(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    tracer = Mock()
    agent = AsyncMock(
        return_value={
            "status": "COMPLETED",
            "final_answer": "Kết quả thử.",
            "tracer": tracer,
        }
    )
    monkeypatch.setattr(query, "arun_supervisor", agent)
    headers = bearer(await register(client, "phase2-chat"))
    created = await client.post("/api/v1/conversations", headers=headers, json={})
    assert created.status_code == 201
    session_id = created.json()["id"]
    payload = {
        "question": "Doanh thu năm 1995?",
        "session_id": session_id,
        "turn_id": str(uuid.uuid4()),
    }
    ask = "/api/v1/query/ask"
    first = await client.post(ask, headers=headers, json=payload)
    assert first.status_code == 200
    assert "session_token" not in first.json()
    other = await register(client, "phase2-other-owner")
    for role in ("Analyst", "Admin"):
        async with get_session_factory()() as db:
            other_user = await db.get(User, other["user"]["id"])
            assert other_user is not None
            other_user.role = role
            await db.commit()
        blocked = await client.post(
            ask, headers=bearer(other), json={**payload, "session_token": "old"}
        )
        assert blocked.status_code == 404
    loaded = await client.get(f"/api/v1/conversations/{session_id}", headers=headers)
    assert loaded.status_code == 200
    assert [message["sender"] for message in loaded.json()["messages"]] == [
        "user",
        "assistant",
    ]
    assert "session_token" not in loaded.json()["messages"][-1]["metadata_json"]
    replay = await client.post(ask, headers=headers, json=payload)
    assert replay.json() == first.json()
    follow_up = await client.post(
        ask,
        headers=headers,
        json={**payload, "turn_id": str(uuid.uuid4()), "question": "Còn năm 1996?"},
    )
    assert follow_up.status_code == 200
    assert agent.await_count == 2
    assert "session_token" not in tracer.log_artifact.call_args.args[1]


@pytest.mark.asyncio
async def test_hitl_pending_approval_executes_once_and_task_consumes_result(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch, api_headers, bind_pending_turn
) -> None:
    task = AnalysisTask(
        task_id="phase0-task", plan_id="phase0-plan", description="Đếm vùng"
    )
    user = UserContext(
        user_id="phase0-analyst", session_id="phase0-pending", role=UserRole.ANALYST
    )
    sql = "SELECT COUNT(*) AS total FROM region"
    generate = AsyncMock(
        return_value=SQLGenerationResult(
            sql=sql, dialect="duckdb", explanation="Đếm vùng"
        )
    )
    pipeline = Mock(return_value={"status": "BLOCKED_HITL", "hitl_reason": "test"})
    monkeypatch.setattr(task_executor, "agenerate_sql", generate)
    monkeypatch.setattr(task_executor, "run_control_pipeline", pipeline)
    resume = Mock()
    monkeypatch.setattr(supervisor, "get_shared_async_checkpointer", resume)

    artifact = await task_executor.aexecute_analysis_task(task, user)
    assert artifact.status == "BLOCKED_HITL"
    pending = get_pending_approval(session_id=user.session_id, status="PENDING")
    assert pending is not None
    headers = await bind_pending_turn(pending)
    assert (pending.task_id, pending.plan_id) == (task.task_id, task.plan_id)

    connector = db_connector.get_duckdb_connector()
    execute = Mock(wraps=connector.execute_query)

    def execute_on_shared_connector(_self, *args, **kwargs):
        return execute(*args, **kwargs)

    monkeypatch.setattr(type(connector), "execute_query", execute_on_shared_connector)
    monkeypatch.setattr(
        "src.agents.control_pipeline.nodes.get_duckdb_connector", lambda: connector
    )
    payload = {
        "session_id": user.session_id,
        "approval_id": pending.approval_id,
        "turn_id": pending.turn_id,
        "approved": True,
    }
    for expected in ("SUCCESS", "SUCCESS"):
        response = await client.post(
            "/api/v1/query/approve", json=payload, headers=headers
        )
        assert response.status_code == 200
        assert response.json()["status"] == expected
        assert response.json()["data"] == [{"total": 5}]
    execute.assert_called_once()
    generate.assert_awaited_once()
    pipeline.assert_called_once()
    resume.assert_not_called()
    stored = get_pending_approval(approval_id=pending.approval_id)
    assert stored is not None and stored.status == "APPROVED"
    assert len(get_audit_logger().get_logs(session_id=user.session_id)) == 1


@pytest.mark.asyncio
async def test_hitl_checkpoint_resume_and_reject_missing_checkpoint(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch, api_headers
) -> None:
    execute = Mock()

    def gate(_: MessagesState) -> MessagesState:
        if interrupt({"status": "waiting"})["hitl_approved"]:
            execute()
        return {"messages": [AIMessage(content="Đã resume graph thử.")]}

    builder = StateGraph(MessagesState)
    builder.add_node("gate", gate)
    builder.add_edge(START, "gate")
    builder.add_edge("gate", END)
    headers = await api_headers("Admin")
    url = "/api/v1/query/approve"
    async with AsyncSqliteSaver.from_conn_string(
        get_settings().checkpoints_db_path
    ) as saver:
        graph = builder.compile(checkpointer=saver)
        monkeypatch.setattr(supervisor, "get_shared_async_checkpointer", lambda: saver)
        monkeypatch.setattr(supervisor, "get_supervisor_agent_singleton", lambda: graph)
        missing = await client.post(
            url,
            headers=headers,
            json={
                "session_id": "phase0-missing",
                "turn_id": str(uuid.uuid4()),
                "approval_id": "missing",
                "approved": True,
            },
        )
        assert missing.status_code == 404
        execute.assert_not_called()

        created = await client.post("/api/v1/conversations", headers=headers, json={})
        session_id = created.json()["id"]
        turn_id = str(uuid.uuid4())

        async def pause(**_: object) -> dict:
            state = await graph.ainvoke(
                {"messages": []}, config={"configurable": {"thread_id": session_id}}
            )
            assert state["__interrupt__"]
            return {"status": "PENDING_APPROVAL"}

        monkeypatch.setattr(query, "arun_supervisor", pause)
        asked = await client.post(
            "/api/v1/query/ask",
            headers=headers,
            json={
                "session_id": session_id,
                "turn_id": turn_id,
                "question": "Đếm số vùng",
            },
        )
        assert asked.json()["status"] == "ERROR"
        execute.assert_not_called()
        resumed = await client.post(
            url,
            headers=headers,
            json={
                "session_id": session_id,
                "turn_id": turn_id,
                "approval_id": "checkpoint-only",
                "approved": True,
            },
        )
        assert resumed.status_code == 404
        execute.assert_not_called()


@pytest.mark.asyncio
async def test_resource_approval_stops_and_resumes_one_task_at_a_time(
    client,
    monkeypatch,
    api_headers,
):
    from src.agents.analytics.graph import build_analytics_graph
    from src.models.artifacts import AnalysisPlan

    connector = db_connector.get_duckdb_connector()
    execute = Mock(wraps=connector.execute_query)

    def execute_on_shared_connector(_self, *args, **kwargs):
        return execute(*args, **kwargs)

    monkeypatch.setattr(type(connector), "execute_query", execute_on_shared_connector)
    monkeypatch.setattr(
        "src.agents.control_pipeline.nodes.get_duckdb_connector", lambda: connector
    )
    monkeypatch.setattr(get_settings(), "hitl_rows_threshold", 1)
    generate = AsyncMock(
        side_effect=[
            SQLGenerationResult(sql=sql, dialect="duckdb", explanation="test")
            for sql in [
                "SELECT 1 AS total",
                "SELECT r_name FROM region",
                "SELECT n_name FROM nation",
            ]
        ]
    )
    monkeypatch.setattr(task_executor, "agenerate_sql", generate)
    monkeypatch.setattr(task_executor, "agenerate_sql_direct", generate)

    async def ask(**kwargs):
        context = kwargs["user_context"]
        plan = AnalysisPlan(
            goal="Test",
            tasks=[
                AnalysisTask(task_id=f"task_{index}", description="Danh sách dữ liệu")
                for index in range(1, 4)
            ],
        )
        return await build_analytics_graph().ainvoke(
            {
                "question": kwargs["question"],
                "analysis_mode": "DIRECT",
                "plan": plan,
                "user_context": context,
                "session_id": context.session_id,
            }
        )

    monkeypatch.setattr(query, "arun_supervisor", ask)
    headers = await api_headers("Analyst")
    session = (
        await client.post("/api/v1/conversations", headers=headers, json={})
    ).json()["id"]
    turn_id = str(uuid.uuid4())
    response = await client.post(
        "/api/v1/query/ask",
        headers=headers,
        json={
            "session_id": session,
            "turn_id": turn_id,
            "question": "Test",
        },
    )
    first = response.json()["approval"]
    assert first["task_id"] == "task_2"
    assert execute.call_count == 1
    assert generate.await_count == 2
    payload = {
        "session_id": session,
        "turn_id": turn_id,
        "approval_id": first["approval_id"],
    }
    response = await client.post(
        "/api/v1/query/approve", headers=headers, json={**payload, "approved": True}
    )
    second = response.json()["turn"]["approval"]
    assert second["task_id"] == "task_3"
    assert second["approval_id"] != first["approval_id"]
    assert execute.call_count == 2
    replay = await client.post(
        "/api/v1/query/approve", headers=headers, json={**payload, "approved": False}
    )
    assert replay.json()["approved"] is True
    assert replay.json()["turn"]["approval"] == second
    response = await client.post(
        "/api/v1/query/approve",
        headers=headers,
        json={
            **payload,
            "approval_id": second["approval_id"],
            "approved": False,
        },
    )
    turn = response.json()["turn"]
    assert turn["status"] == "CANCELLED" and turn["is_partial"]
    assert [
        item["task_id"] for item in turn["response_package"]["executed_queries"]
    ] == ["task_1", "task_2"]
    assert execute.call_count == 2


def test_local_trace_uses_isolated_directory() -> None:
    assert SessionTracer(session_id="phase0").get_trace_dir() is None
    tracer = SessionTracer(session_id="phase0", enabled=True)
    artifact = tracer.log_artifact("probe.json", {"source": "baseline"})
    assert artifact is not None and artifact.is_file()
    assert artifact.resolve().is_relative_to(Path.cwd() / "trace")
