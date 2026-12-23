from __future__ import annotations

from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.api.main import app
from src.database.models import Message
from src.database.session import get_session_factory
from src.models.api_schemas import ApprovalResponse, QueryResponse
from src.models.rbac import UserContext, UserRole
from src.utils.response_projection import (
    project_approval_response_for_user,
    project_query_response_for_user,
    project_stored_payload_for_user,
)


@pytest.mark.parametrize(
    ("result", "reason"),
    [
        ({"sql": "SELECT c_phone FROM customer"}, "UNAUTHORIZED_COLUMN"),
        (
            {
                "sql": "SELECT 1 AS value",
                "data": [{"value": 1}],
                "output_artifacts": [{"type": "table", "rows": [{"value": 1}]}],
            },
            "UNVERIFIED_ARTIFACT_PROVENANCE",
        ),
    ],
)
def test_restricted_projection_keeps_identity_across_response_and_approval(
    result: dict, reason: str
) -> None:
    turn_id = uuid4()
    analyst = UserContext(user_id="owner", session_id="owned", role=UserRole.ANALYST)
    response = QueryResponse(
        session_id="owned",
        turn_id=turn_id,
        status="COMPLETED",
        question="PRIVATE-QUESTION",
        final_answer="PRIVATE-ANSWER",
        **result,
    )
    original = response.model_dump(mode="json")
    stored, restricted = project_stored_payload_for_user(original, analyst)
    immediate = project_query_response_for_user(response, analyst)
    approval = project_approval_response_for_user(
        ApprovalResponse(
            session_id="owned",
            approved=True,
            status="SUCCESS",
            message="PRIVATE-MESSAGE",
            turn=response,
        ),
        analyst,
    )

    assert restricted and stored is not None
    assert stored["turn_id"] == str(turn_id)
    assert immediate.turn_id == turn_id
    assert approval.turn is not None and approval.turn.turn_id == turn_id
    assert stored["session_id"] == "owned"
    assert stored["metadata"]["projection_reason"] == reason
    assert stored["data"] is None and stored["sql"] is None
    assert stored["output_artifacts"] == []
    assert "PRIVATE-" not in str(stored)
    assert response.model_dump(mode="json") == original


@pytest.mark.parametrize(
    "untrusted_id", [None, "PRIVATE-INVALID-ID", {"private": "PRIVATE-ID"}]
)
def test_restricted_projection_does_not_copy_invalid_turn_identity(
    untrusted_id: object,
) -> None:
    analyst = UserContext(user_id="owner", session_id="owned", role=UserRole.ANALYST)
    projected, restricted = project_stored_payload_for_user(
        {
            "status": "COMPLETED",
            "turn_id": untrusted_id,
            "sql": "SELECT c_phone FROM customer",
        },
        analyst,
    )
    assert restricted and projected is not None
    assert projected.get("turn_id") is None
    assert "PRIVATE-" not in str(projected)


@pytest.mark.asyncio
@pytest.mark.parametrize("projection", ["allowed", "rbac", "unbound"])
async def test_ask_replay_database_and_reload_keep_same_turn_identity(
    projection: str,
    api_headers,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    result = {
        "status": "COMPLETED",
        "final_answer": "PRIVATE-ANSWER",
        "sql": "SELECT 1 AS value",
        "data": [{"value": 1}],
    }
    if projection == "rbac":
        result["sql"] = "SELECT c_phone FROM customer"
    elif projection == "unbound":
        result["output_artifacts"] = [{"type": "table", "rows": [{"value": 1}]}]
    supervisor = AsyncMock(return_value=result)
    monkeypatch.setattr("src.api.routes.query.arun_supervisor", supervisor)
    headers = await api_headers("Analyst")
    other_headers = await api_headers("Analyst")
    turn_id = str(uuid4())
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        conversation = await client.post(
            "/api/v1/conversations", headers=headers, json={}
        )
        assert conversation.status_code == 201
        session_id = conversation.json()["id"]
        request = {
            "question": "PRIVATE-QUESTION",
            "session_id": session_id,
            "turn_id": turn_id,
        }
        ask = await client.post("/api/v1/query/ask", headers=headers, json=request)
        replay = await client.post("/api/v1/query/ask", headers=headers, json=request)
        reload = await client.get(
            f"/api/v1/conversations/{session_id}", headers=headers
        )
        foreign = await client.get(
            f"/api/v1/conversations/{session_id}", headers=other_headers
        )

    assert ask.status_code == replay.status_code == reload.status_code == 200
    assert foreign.status_code == 404
    assistant = next(
        message
        for message in reload.json()["messages"]
        if message["sender"] == "assistant"
    )
    assert assistant["turn_id"] == turn_id
    for payload in (ask.json(), replay.json(), assistant["metadata_json"]):
        response = QueryResponse.model_validate(payload)
        assert response.turn_id == UUID(turn_id)
        assert response.session_id == session_id
        if projection != "allowed":
            assert response.metadata["projection_restricted"] is True
            assert response.data is None and response.sql is None
            assert "PRIVATE-" not in str(payload)
        else:
            assert response.data == [{"value": 1}]
    async with get_session_factory()() as db:
        stored = await db.scalar(
            select(Message).where(
                Message.conversation_id == session_id,
                Message.turn_id == turn_id,
                Message.sender == "assistant",
            )
        )
        assert stored is not None
        assert stored.metadata_json["turn_id"] == turn_id
        assert stored.metadata_json["sql"] == result["sql"]
    assert supervisor.await_count == 1
