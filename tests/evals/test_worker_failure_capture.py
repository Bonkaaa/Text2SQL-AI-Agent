from __future__ import annotations

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Self

import dotenv
import httpx
import pytest

from evals import self_service_worker as worker
from src.api.main import app
from src.utils.db_connector import DuckDBConnector


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("failure", "invalid_body"),
    [
        ("identity", None),
        ("schema", None),
        ("content", None),
        ("reload_timeout", None),
        ("ask_nonobject", ["capture-test-secret"]),
        ("ask_nonobject", "capture-test-secret"),
        ("ask_nonobject", None),
        ("approval_nonobject", ["capture-test-secret"]),
        ("approval_nonobject", "capture-test-secret"),
        ("approval_nonobject", None),
        ("approval_turn_nonobject", ["capture-test-secret"]),
        ("approval_turn_nonobject", "capture-test-secret"),
    ],
)
async def test_worker_preserves_sanitized_payloads_when_reload_validation_fails(
    failure: str,
    invalid_body: object,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    case = SimpleNamespace(
        id="case",
        question="Question",
        chain_id="chain",
        depends_on=[],
        reference_turn_case_id=None,
        clarification_response_to_case_id=None,
    )
    monkeypatch.setattr(worker, "load_dataset", lambda _: object())
    monkeypatch.setattr(worker, "selected_cases", lambda *_: [case])
    monkeypatch.setattr(worker, "_validate_worker_storage", lambda *_: None)
    # The real worker installs these hooks for its isolated process.
    monkeypatch.setattr(DuckDBConnector, "execute_query", DuckDBConnector.execute_query)
    monkeypatch.setattr(
        DuckDBConnector, "estimate_query_cost", DuckDBConnector.estimate_query_cost
    )
    monkeypatch.setattr(dotenv, "load_dotenv", dotenv.load_dotenv)

    @asynccontextmanager
    async def lifespan(_: object) -> AsyncIterator[None]:
        yield

    monkeypatch.setattr(app.router, "lifespan_context", lifespan)

    class Client:
        def __init__(self, **_: object) -> None:
            self.payload: dict = {}

        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *_: object) -> None:
            return None

        async def post(self, url: str, **kwargs: object) -> httpx.Response:
            if url.endswith("/auth/register"):
                return httpx.Response(201, json={"access_token": "capture-test-secret"})
            if url.endswith("/conversations"):
                return httpx.Response(201, json={"id": "session"})
            if url.endswith("/query/approve"):
                if failure == "approval_turn_nonobject":
                    return httpx.Response(
                        200, json={"status": "SUCCESS", "turn": invalid_body}
                    )
                return httpx.Response(200, content=json.dumps(invalid_body))
            request = kwargs["json"]
            assert isinstance(request, dict)
            self.payload = {
                "session_id": "session",
                "turn_id": request["turn_id"],
                "status": "COMPLETED",
                "question": "Question",
                "final_answer": "capture-test-secret",
                "session_token": "private-token",
                "metadata": {"projection_reason": "UNVERIFIED_ARTIFACT_PROVENANCE"},
            }
            if failure == "ask_nonobject":
                return httpx.Response(200, content=json.dumps(invalid_body))
            if failure in {"approval_nonobject", "approval_turn_nonobject"}:
                self.payload.update(
                    status="PENDING_APPROVAL",
                    approval_id="approval",
                    sql="SELECT 1 AS value",
                )
            return httpx.Response(200, json=self.payload)

        async def get(self, url: str, **_: object) -> httpx.Response:
            if url == "/ready":
                return httpx.Response(200, json={})
            if failure == "reload_timeout":
                raise TimeoutError("reload timeout")
            stored = {**self.payload}
            if failure == "identity":
                stored.pop("turn_id")
            elif failure == "schema":
                stored["turn_id"] = "invalid-uuid"
            else:
                stored["data"] = [{"value": "capture-test-secret"}]
            return httpx.Response(
                200,
                json={
                    "messages": [
                        {
                            "sender": "assistant",
                            "turn_id": self.payload["turn_id"],
                            "metadata_json": stored,
                        }
                    ]
                },
            )

    monkeypatch.setattr(httpx, "AsyncClient", Client)
    events = tmp_path / "events.jsonl"
    assert (
        await worker._worker_run(
            dataset_path=tmp_path / "unused.json",
            case_ids=[case.id],
            work=tmp_path,
            events=events,
            startup_timeout=10,
            case_timeout=10,
            shutdown_timeout=10,
            mask_values=["capture-test-secret"],
        )
        == 0
    )
    raw = events.read_text(encoding="utf-8")
    assert "capture-test-secret" not in raw and "private-token" not in raw
    result = next(
        event["observation"]
        for event in map(json.loads, raw.splitlines())
        if event["event"] == "case_result"
    )
    assert result["capture_status"] == (
        "timeout" if failure == "reload_timeout" else "worker_error"
    )
    if failure in {"ask_nonobject", "approval_nonobject", "approval_turn_nonobject"}:
        stage = "ask" if failure == "ask_nonobject" else "approval"
        if failure == "approval_turn_nonobject":
            assert result["error"] == "approval_turn_not_object"
            assert result["approval_response"]["turn"] == worker.sanitize(
                invalid_body, ["capture-test-secret"]
            )
        else:
            assert result["error"] == f"{stage}_response_not_object"
            assert result[f"{stage}_response"] == worker.sanitize(
                invalid_body, ["capture-test-secret"]
            )
        assert (
            result["http_status" if stage == "ask" else "approval_http_status"] == 200
        )
        if stage == "ask":
            assert "response" not in result
        else:
            assert result["response"]["status"] == "PENDING_APPROVAL"
        return
    assert result["response"]["turn_id"]
    assert result["response"]["session_token"] == "[REDACTED]"
    assert (
        result["response"]["metadata"]["projection_reason"]
        == "UNVERIFIED_ARTIFACT_PROVENANCE"
    )
    if failure != "reload_timeout":
        assert (
            result["error"]
            == {
                "identity": "persisted_turn_mismatch:persisted_turn_id",
                "schema": "response_schema_invalid",
                "content": "persisted_content_mismatch:data",
            }[failure]
        )
        assert result["reload"]["metadata_json"]
        assert result["reload_http_status"] == 200
    else:
        assert result["error_class"] == "TimeoutError"
