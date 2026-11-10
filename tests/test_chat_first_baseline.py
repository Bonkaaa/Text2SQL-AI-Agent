"""Characterize the current chat-first behavior in the isolated baseline."""

import secrets
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, Mock

import duckdb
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
from src.models.artifacts import AnalysisTask
from src.models.rbac import UserContext, UserRole
from src.models.state import SQLGenerationResult
from src.services.auth_service import decode_access_token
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
    monkeypatch.setattr(settings, "admin_api_key", secrets.token_urlsafe(32))
    monkeypatch.setattr(settings, "app_env", "production")


async def register(
    client: AsyncClient, name: str, role: str = "Analyst"
) -> dict[str, Any]:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": f"{name}@example.com",
            "password": secrets.token_urlsafe(24),
            "full_name": name,
            "role": role,
        },
    )
    assert response.status_code == 201
    return response.json()


def bearer(account: dict[str, Any]) -> dict[str, str]:
    return {"Authorization": f"Bearer {account['access_token']}"}


@pytest.mark.asyncio
async def test_auth_01_public_registration_can_request_admin(
    client: AsyncClient, production_settings: None
) -> None:
    account = await register(client, "phase0-admin", "Admin")
    claims = decode_access_token(account["access_token"])
    assert claims is not None
    assert claims["role"] == "Admin"
    response = await client.get("/api/v1/audit/logs", headers=bearer(account))
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_auth_03_spoofed_header_can_read_conversation(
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
    assert spoofed.status_code == 200
    assert spoofed.json()["id"] == created.json()["id"]


@pytest.mark.asyncio
async def test_chat_01_new_and_reopened_conversations_need_session_token(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    agent = AsyncMock(
        return_value={"status": "COMPLETED", "final_answer": "Kết quả thử."}
    )
    monkeypatch.setattr(query, "arun_supervisor", agent)
    headers = bearer(await register(client, "phase0-chat"))
    created = await client.post(
        "/api/v1/conversations", headers=headers, json={"title": "Chat thử"}
    )
    assert created.status_code == 201
    ask = "/api/v1/query/ask"
    payload = {"question": "Doanh thu năm 1995?", "role": "Analyst"}
    first = await client.post(
        ask, headers=headers, json={**payload, "session_id": created.json()["id"]}
    )
    assert first.status_code == 403
    assert "Session Token" in first.json()["detail"]
    agent.assert_not_awaited()

    implicit = await client.post(ask, headers=headers, json=payload)
    assert implicit.status_code == 200
    session_id = implicit.json()["session_id"]
    loaded = await client.get(f"/api/v1/conversations/{session_id}", headers=headers)
    assert loaded.status_code == 200
    assert [message["sender"] for message in loaded.json()["messages"]] == [
        "user",
        "assistant",
    ]
    reopened = await client.post(
        ask, headers=headers, json={**payload, "session_id": session_id}
    )
    assert reopened.status_code == 403
    assert "Session Token" in reopened.json()["detail"]
    agent.assert_awaited_once()


@pytest.mark.asyncio
async def test_hitl_pending_approval_executes_once_and_task_consumes_result(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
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
    assert (pending.task_id, pending.plan_id) == (task.task_id, task.plan_id)

    with duckdb.connect(get_settings().duckdb_path, read_only=True) as conn:
        connector = db_connector.DuckDBConnector(connection=conn)
        execute = Mock(wraps=connector.execute_query)
        monkeypatch.setattr(connector, "execute_query", execute)
        monkeypatch.setattr(db_connector, "get_duckdb_connector", lambda: connector)
        payload = {
            "session_id": user.session_id,
            "approval_id": pending.approval_id,
            "approved": True,
        }
        headers = {"X-User-Role": "Admin"}
        for expected in ("SUCCESS", "ALREADY_APPROVED"):
            response = await client.post(
                "/api/v1/query/approve", json=payload, headers=headers
            )
            assert response.status_code == 200
            assert response.json()["status"] == expected
            assert response.json()["data"] == [{"total": 5}]
        hydrated = await task_executor.aexecute_analysis_task(task, user)
        assert hydrated.data == [{"total": 5}]
        execute.assert_called_once()
    generate.assert_awaited_once()
    pipeline.assert_called_once()
    resume.assert_not_called()
    stored = get_pending_approval(approval_id=pending.approval_id)
    assert stored is not None and stored.status == "APPROVED" and stored.consumed
    assert len(get_audit_logger().get_logs(session_id=user.session_id)) == 1


@pytest.mark.asyncio
async def test_hitl_checkpoint_resume_and_acknowledgement_without_checkpoint(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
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
    headers = {"X-User-Role": "Admin"}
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
            json={"session_id": "phase0-missing", "approved": True},
        )
        assert missing.status_code == 200 and missing.json()["status"] == "SUCCESS"
        execute.assert_not_called()

        session_id = "phase0-checkpoint"
        state = await graph.ainvoke(
            {"messages": []}, config={"configurable": {"thread_id": session_id}}
        )
        assert state["__interrupt__"]
        execute.assert_not_called()
        resumed = await client.post(
            url, headers=headers, json={"session_id": session_id, "approved": True}
        )
        assert resumed.status_code == 200 and resumed.json()["status"] == "SUCCESS"
        assert resumed.json()["message"] == "Đã resume graph thử."
        execute.assert_called_once()


def test_local_trace_uses_isolated_directory() -> None:
    assert SessionTracer(session_id="phase0").get_trace_dir() is None
    tracer = SessionTracer(session_id="phase0", enabled=True)
    artifact = tracer.log_artifact("probe.json", {"source": "baseline"})
    assert artifact is not None and artifact.is_file()
    assert artifact.resolve().is_relative_to(Path.cwd() / "trace")
