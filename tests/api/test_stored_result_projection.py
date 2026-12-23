from __future__ import annotations

import asyncio
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from src.api.main import app
from src.models.rbac import UserContext, UserRole
from src.utils.response_projection import (
    RESTRICTED_PROJECTION_MESSAGE,
    project_approval_response_for_user,
    project_query_response_for_user,
    project_stored_payload_for_user,
)


@pytest.mark.parametrize(
    ("status", "reason"),
    [("ERROR", "source_snapshot_mismatch"), ("EXPIRED", None)],
)
def test_terminal_no_result_projection_preserves_safe_context(
    status: str, reason: str | None
) -> None:
    analyst = UserContext(user_id="analyst", session_id="test", role=UserRole.ANALYST)
    payload = {
        "status": status,
        "question": "Doanh thu năm 1995?",
        "final_answer": "PRIVATE-NARRATIVE",
        "trace_events": [{"message": "PRIVATE-TRACE"}],
        "metadata": {"invalidation_reason": reason, "private": "PRIVATE-METADATA"},
    }
    projected, restricted = project_stored_payload_for_user(payload, analyst)
    assert not restricted and projected is not None
    assert projected["question"] == payload["question"]
    assert projected["status"] == status
    if reason:
        assert projected["metadata"]["invalidation_reason"] == reason
    assert "PRIVATE-" not in str(projected)
    assert payload["final_answer"] == "PRIVATE-NARRATIVE"


@pytest.mark.parametrize(
    "extra",
    [
        {"sql": "SELECT c_phone FROM customer"},
        {"data": [{"c_phone": "PRIVATE"}]},
        {"output_artifacts": [{"type": "table", "rows": [{"x": "PRIVATE"}]}]},
        {"verification": {"facts": [{"metric_or_measure": "c_phone"}]}},
    ],
)
def test_terminal_projection_does_not_bypass_result_protection(extra: dict) -> None:
    analyst = UserContext(user_id="analyst", session_id="test", role=UserRole.ANALYST)
    payload = {
        "status": "ERROR",
        "question": "PRIVATE-QUESTION",
        "metadata": {"invalidation_reason": "source_snapshot_mismatch"},
        **extra,
    }
    projected, restricted = project_stored_payload_for_user(payload, analyst)
    assert restricted and "PRIVATE" not in str(projected)


def test_stored_projection_preserves_canonical_values_and_does_not_mutate_source() -> (
    None
):
    payload = {
        "status": "COMPLETED",
        "response_type": "answer",
        "question": "Revenue by region",
        "sql": "SELECT 1 AS revenue",
        "data": [{"revenue": "123456789012345.678900"}],
        "output_artifacts": [
            {
                "type": "table",
                "task_id": "task_1",
                "rows": [{"revenue": "123456789012345.678900"}],
            },
            {
                "type": "table",
                "task_id": "task_1",
                "rows": [{"revenue": "0.000000000004"}],
            },
        ],
        "response_package": {
            "executed_queries": [{"task_id": "task_1", "sql": "SELECT 1 AS revenue"}]
        },
        "verification": {"overall_verdict": "verified"},
    }
    original = {
        **payload,
        "data": [dict(row) for row in payload["data"]],
        "output_artifacts": [
            {**artifact, "rows": [dict(row) for row in artifact["rows"]]}
            for artifact in payload["output_artifacts"]
        ],
    }
    analyst = UserContext(
        user_id="analyst_projection",
        session_id="projection-test",
        role=UserRole.ANALYST,
    )

    projected, restricted = project_stored_payload_for_user(payload, analyst)

    assert restricted is False
    assert projected == original
    assert payload == original
    assert projected is not payload


def test_stored_projection_fails_closed_for_legacy_and_failed_pii_sql() -> None:
    analyst = UserContext(
        user_id="analyst_projection",
        session_id="projection-test",
        role=UserRole.ANALYST,
    )
    legacy = {
        "status": "COMPLETED",
        "question": "DO-NOT-LEAK-LEGACY-QUESTION",
        "data": [{"secret": "DO-NOT-LEAK-LEGACY-ROW"}],
    }
    failed_pii_sql = {
        "session_id": "projection-test",
        "status": "ERROR",
        "question": "DO-NOT-LEAK-FAILED-QUESTION",
        "sql": "SELECT c_phone FROM customer",
        "final_answer": "DO-NOT-LEAK-FAILED-NARRATIVE",
        "metadata": {"private": "DO-NOT-LEAK-UNKNOWN-METADATA"},
    }

    legacy_projected, legacy_restricted = project_stored_payload_for_user(
        legacy, analyst
    )
    failed_projected, failed_restricted = project_stored_payload_for_user(
        failed_pii_sql, analyst, status="ERROR"
    )

    assert legacy_restricted is True
    assert legacy_projected is not None
    assert "DO-NOT-LEAK-LEGACY" not in str(legacy_projected)
    assert failed_restricted is True
    assert failed_projected is not None
    assert failed_projected["question"] == RESTRICTED_PROJECTION_MESSAGE
    assert failed_projected["response_type"] == "blocked"
    assert failed_projected["metadata"]["projection_restricted"] is True
    assert "DO-NOT-LEAK" not in str(failed_projected)
    assert "DO-NOT-LEAK" in str(failed_pii_sql)


def test_restricted_failure_keeps_only_safe_error_and_invalidation_code() -> None:
    analyst = UserContext(
        user_id="analyst_projection",
        session_id="projection-test",
        role=UserRole.ANALYST,
    )
    from src.models.api_schemas import ApprovalResponse, QueryResponse

    turn = QueryResponse(
        session_id="projection-test",
        status="ERROR",
        question="DO-NOT-LEAK-QUESTION",
        sql="SELECT c_phone FROM customer",
        error="DO-NOT-LEAK-ERROR",
        final_answer="DO-NOT-LEAK-NARRATIVE",
        metadata={
            "invalidation_reason": "source_snapshot_mismatch",
            "internal_detail": "DO-NOT-LEAK-DETAIL",
        },
    )
    response = ApprovalResponse(
        session_id="projection-test",
        approved=False,
        status="FAILED",
        message="DO-NOT-LEAK-OUTER-MESSAGE",
        turn=turn,
    )

    projected = project_approval_response_for_user(response, analyst)

    assert projected.message == "Lỗi khi thực thi truy vấn sau xác nhận."
    assert projected.turn is not None
    assert projected.turn.error == "Lỗi khi thực thi truy vấn sau xác nhận."
    assert projected.turn.metadata == {
        "projection_restricted": True,
        "projection_reason": "UNAUTHORIZED_COLUMN",
        "invalidation_reason": "source_snapshot_mismatch",
    }
    assert "DO-NOT-LEAK" not in str(projected.model_dump(mode="json"))


def test_restricted_failure_drops_unrecognized_invalidation_code() -> None:
    analyst = UserContext(
        user_id="analyst_projection",
        session_id="projection-test",
        role=UserRole.ANALYST,
    )
    payload = {
        "status": "ERROR",
        "sql": "SELECT c_phone FROM customer",
        "error": "DO-NOT-LEAK-ERROR",
        "metadata": {"invalidation_reason": "DO-NOT-LEAK-CODE"},
    }

    projected, restricted = project_stored_payload_for_user(payload, analyst)

    assert restricted is True
    assert projected is not None
    assert projected["error"] == "Lỗi khi thực thi truy vấn sau xác nhận."
    assert "invalidation_reason" not in projected["metadata"]
    assert "DO-NOT-LEAK" not in str(projected)


def test_stored_projection_rejects_narrative_only_trace_only_and_missing_metadata() -> (
    None
):
    analyst = UserContext(
        user_id="analyst_projection",
        session_id="projection-test",
        role=UserRole.ANALYST,
    )
    candidates = (
        {
            "status": "COMPLETED",
            "final_answer": "DO-NOT-LEAK-NARRATIVE-ONLY",
        },
        {
            "status": "RUNNING",
            "trace_events": [
                {"message": "DO-NOT-LEAK-TRACE-ONLY"},
            ],
        },
    )

    for payload in candidates:
        projected, restricted = project_stored_payload_for_user(payload, analyst)
        assert restricted is True
        assert projected is not None
        assert "DO-NOT-LEAK" not in str(projected)

    for status in (
        "COMPLETED",
        "SECURITY_BLOCKED",
        "CLARIFICATION_REQUIRED",
        "RUNNING",
    ):
        projected, restricted = project_stored_payload_for_user(
            None, analyst, status=status
        )
        assert restricted is True
        assert projected is not None
        assert projected["response_type"] == "blocked"


def test_stored_projection_keeps_clarification_and_drops_its_trace() -> None:
    analyst = UserContext(
        user_id="analyst_projection",
        session_id="projection-test",
        role=UserRole.ANALYST,
    )
    payload = {
        "session_id": "projection-test",
        "status": "CLARIFICATION_REQUIRED",
        "response_type": "clarify",
        "question": "Revenue by which period?",
        "is_ambiguous": True,
        "clarification_question": "Choose a year or a region.",
        "suggested_options": ["Year", "Region"],
        "trace_events": [{"event_id": 1, "message": "DO-NOT-LEAK-TRACE"}],
    }

    projected, restricted = project_stored_payload_for_user(payload, analyst)

    assert restricted is False
    assert projected is not None
    assert projected["response_type"] == "clarify"
    assert projected["clarification_question"] == "Choose a year or a region."
    assert projected["suggested_options"] == ["Year", "Region"]
    assert projected["trace_events"] == []
    assert "DO-NOT-LEAK-TRACE" not in str(projected)


def test_query_projection_uses_filtered_clarification_for_replay_and_approval() -> None:
    from src.models.api_schemas import ApprovalResponse, QueryResponse, TraceEvent

    analyst = UserContext(user_id="analyst_projection", session_id="projection-test", role=UserRole.ANALYST)
    response = QueryResponse(
        session_id="projection-test",
        status="CLARIFICATION_REQUIRED",
        response_type="clarify",
        question="Revenue by which period?",
        is_ambiguous=True,
        clarification_question="Choose a year.",
        suggested_options=["1995"],
        trace_events=[TraceEvent(event_id=1, stage="test", status="completed",
                                 message="DO-NOT-LEAK-TRACE", created_at="2026-12-15T00:00:00Z")],
        metadata={"trace_events": [{"message": "DO-NOT-LEAK-NESTED"}]},
    )
    projected = project_query_response_for_user(response, analyst)
    assert projected.response_type == "clarify"
    assert projected.clarification_question == "Choose a year."
    assert projected.trace_events == []
    assert projected.metadata.get("trace_events") == []
    assert "DO-NOT-LEAK" not in projected.model_dump_json()
    assert len(response.trace_events) == 1
    approval = ApprovalResponse(session_id="projection-test", status="REJECTED", approved=False,
                                message="Cancelled", turn=response)
    result = project_approval_response_for_user(approval, analyst)
    assert result.turn is not None
    assert "DO-NOT-LEAK" not in result.turn.model_dump_json()


@pytest.mark.parametrize("location", ["top", "metadata", "package"])
@pytest.mark.parametrize("status", ["PARTIAL", "COMPLETED"])
def test_projection_rejects_unbound_facts_in_every_location(location: str, status: str) -> None:
    analyst = UserContext(user_id="analyst_projection", session_id="projection-test", role=UserRole.ANALYST)
    fact = {
        "fact_id": "f", "metric_or_measure": "unknown", "canonical_value": "DO-NOT-LEAK",
        "display_value": "DO-NOT-LEAK", "numeric_type": "text", "task_id": "task-x",
        "attempt_id": "attempt-x", "artifact_key": "task-x:attempt-x", "sql_hash": "missing",
    }
    payload = {"status": status, "response_type": "insufficient_data" if status == "PARTIAL" else "answer"}
    if status == "COMPLETED":
        payload["sql"] = "SELECT 1"
    verification = {"facts": [fact]}
    if location == "top":
        payload["verification"] = verification
    else:
        payload["metadata" if location == "metadata" else "response_package"] = {"verification": verification}
    projected, restricted = project_stored_payload_for_user(payload, analyst)
    assert restricted is True
    assert "DO-NOT-LEAK" not in str(projected)


def test_projection_requires_matching_successful_attempt_and_valid_lineage() -> None:
    from src.agents.analytics.query_budget import sha256_sql

    analyst = UserContext(user_id="analyst_projection", session_id="projection-test", role=UserRole.ANALYST)
    sql = "SELECT 1 AS revenue"
    fact = {
        "fact_id": "f", "metric_or_measure": "net_revenue", "canonical_value": "1.000",
        "display_value": "1.000", "numeric_type": "decimal", "task_id": "task-1",
        "attempt_id": "attempt-1", "artifact_key": "task-1:attempt-1",
        "sql_hash": sha256_sql(sql), "proof_method": "reconciled_breakdown",
    }
    artifact = {"task_id": "task-1", "attempt_id": "attempt-1", "status": "SUCCESS", "sql": sql}
    lineage = {key: fact[key] for key in ("task_id", "attempt_id", "artifact_key", "sql_hash")}
    payload = {"status": "COMPLETED", "response_type": "answer", "artifacts": [artifact],
               "verification": {"facts": [fact], "artifact_lineage": [{**lineage, "lineage_valid": True, "status": "SUCCESS"}]}}
    assert project_stored_payload_for_user(payload, analyst)[1] is False
    for invalid in (
        {**lineage, "lineage_valid": False},
        lineage,
        {**lineage, "lineage_valid": True, "status": "SUCCESS", "sql_hash": "different"},
        {**lineage, "lineage_valid": True, "status": "SUCCESS", "attempt_id": "different"},
    ):
        changed = {**payload, "verification": {"facts": [fact], "artifact_lineage": [invalid]}}
        assert project_stored_payload_for_user(changed, analyst)[1] is True
    assert project_stored_payload_for_user({**payload, "artifacts": [{**artifact, "status": "ERROR"}]}, analyst)[1] is True


def test_projection_rejects_mismatched_artifact_identity_and_lineage_status() -> None:
    from src.agents.analytics.query_budget import sha256_sql

    analyst = UserContext(user_id="analyst_projection", session_id="projection-test", role=UserRole.ANALYST)
    sql = "SELECT 1 AS revenue"
    fact = {
        "fact_id": "f", "metric_or_measure": "net_revenue", "canonical_value": "1",
        "display_value": "1", "numeric_type": "integer", "task_id": "task-1",
        "attempt_id": "attempt-1", "artifact_key": "task-1:attempt-1", "sql_hash": sha256_sql(sql),
    }
    artifact = {"artifact_id": "query-1", "task_id": "task-1", "attempt_id": "attempt-1",
                "status": "SUCCESS", "sql": sql, "sql_hash": sha256_sql(sql)}
    lineage = {**{key: fact[key] for key in ("task_id", "attempt_id", "artifact_key", "sql_hash")},
               "lineage_valid": True, "status": "SUCCESS"}
    payload = {"status": "COMPLETED", "artifacts": [artifact],
               "verification": {"facts": [fact], "artifact_lineage": [lineage]}}
    assert project_stored_payload_for_user(payload, analyst)[1] is False
    for status in (None, "ERROR"):
        changed = {**payload, "verification": {"facts": [fact], "artifact_lineage": [{**lineage, "status": status}]}}
        assert project_stored_payload_for_user(changed, analyst)[1] is True
    wrong_key = "other-query"
    changed = {**payload, "verification": {"facts": [{**fact, "artifact_key": wrong_key}],
                "artifact_lineage": [{**lineage, "artifact_key": wrong_key}]}}
    assert project_stored_payload_for_user(changed, analyst)[1] is True
    assert project_stored_payload_for_user({**payload, "artifacts": [{**artifact, "sql_hash": "wrong"}]}, analyst)[1] is True
    by_id = {**payload, "verification": {"facts": [{**fact, "artifact_key": "query-1"}],
             "artifact_lineage": [{**lineage, "artifact_key": "query-1"}]}}
    assert project_stored_payload_for_user(by_id, analyst)[1] is False


def test_projection_checks_nested_task_query_artifacts() -> None:
    analyst = UserContext(user_id="analyst_projection", session_id="projection-test", role=UserRole.ANALYST)
    safe = {"artifact_id": "query-1", "task_id": "task-1", "attempt_id": "attempt-1",
            "status": "SUCCESS", "sql": "SELECT 1 AS revenue", "data": [{"revenue": 1}]}
    payload = {"status": "COMPLETED", "sql": safe["sql"], "artifacts": [safe],
               "tasks": [{"task_id": "task-1", "query_artifact": safe}]}
    assert project_stored_payload_for_user(payload, analyst)[1] is False
    for nested in (
        {**safe, "sql": "SELECT c_phone FROM customer", "data": [{"c_phone": "DO-NOT-LEAK"}]},
        {"data": [{"secret": "DO-NOT-LEAK"}]},
        {**safe, "attempt_id": "other", "data": [{"secret": "DO-NOT-LEAK"}]},
        {**safe, "data": [{"secret": "DO-NOT-LEAK"}]},
    ):
        changed = {**payload, "tasks": [{"task_id": "task-1", "query_artifact": nested}]}
        projected, restricted = project_stored_payload_for_user(changed, analyst)
        assert restricted is True
        assert "DO-NOT-LEAK" not in str(projected)
    assert project_stored_payload_for_user({**payload, "tasks": [{"task_id": "other", "query_artifact": safe}]}, analyst)[1] is True


def test_stored_projection_requires_bound_sql_for_each_result_artifact(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import src.utils.response_projection as projection

    analyst = UserContext(
        user_id="analyst_projection",
        session_id="projection-test",
        role=UserRole.ANALYST,
    )
    monkeypatch.setattr(
        projection,
        "_validate_analysis_context_rbac",
        lambda *_args: (True, None),
    )
    payloads = (
        {
            "status": "COMPLETED",
            "analysis_context": {"scope": "already validated"},
            "data": [{"secret": "DO-NOT-LEAK-CONTEXT-ONLY"}],
        },
        {
            "status": "COMPLETED",
            "intent": "CONVERSATION",
            "sql": "SELECT 1 AS safe_value",
            "artifact_bundle": {
                "executed_artifacts": [
                    {
                        "task_id": "task_1",
                        "status": "SUCCESS",
                        "sql": "SELECT 1 AS safe_value",
                    }
                ],
                "tables": [{"rows": [{"secret": "DO-NOT-LEAK-STALE-BUNDLE"}]}],
            },
        },
        {
            "status": "COMPLETED",
            "response_package": {
                "executed_queries": [
                    {"task_id": "task_1", "sql": "SELECT 1 AS safe_value"}
                ],
                "artifacts": [
                    {
                        "type": "table",
                        "task_id": "stale_task",
                        "rows": [{"secret": "DO-NOT-LEAK-UNBOUND-ARTIFACT"}],
                    }
                ],
            },
        },
        {
            "status": "COMPLETED",
            "response_package": {
                "executed_queries": [
                    {"task_id": "task_1", "sql": "SELECT 1 AS safe_value"}
                ],
                "artifacts": [{"type": "kpi", "value": 1}],
            },
        },
    )

    for payload in payloads:
        projected, restricted = project_stored_payload_for_user(payload, analyst)
        assert restricted is True
        assert projected is not None
        assert "DO-NOT-LEAK" not in str(projected)

    bound_payload = {
        "status": "COMPLETED",
        "response_package": {
            "executed_queries": [
                {"task_id": "task_1", "sql": "SELECT 1 AS safe_value"}
            ],
            "artifacts": [
                {
                    "type": "table",
                    "task_id": "task_1",
                    "rows": [{"safe_value": 1}],
                }
            ],
        },
    }
    projected, restricted = project_stored_payload_for_user(bound_payload, analyst)
    assert restricted is False
    assert projected == bound_payload

    dashboard_payload = {
        "status": "COMPLETED",
        "response_package": {
            "executed_queries": [
                {"task_id": "task_1", "sql": "SELECT 1 AS value"},
                {"task_id": "task_2", "sql": "SELECT 2 AS value"},
            ],
            "artifacts": [
                {"type": "kpi", "task_id": "task_2", "value": 2},
                {"type": "kpi", "task_id": "task_2", "value": 20},
                {
                    "type": "chart",
                    "task_id": "task_1",
                    "data": [{"value": 1}],
                },
                {
                    "type": "table",
                    "task_id": "task_1",
                    "rows": [{"value": 1}],
                },
            ],
        },
    }
    dashboard_projected, dashboard_restricted = project_stored_payload_for_user(
        dashboard_payload, analyst
    )
    assert dashboard_restricted is False
    assert dashboard_projected == dashboard_payload


def test_projection_allows_empty_blocked_hitl_placeholder_with_bound_results() -> None:
    analyst = UserContext(
        user_id="analyst_projection",
        session_id="projection-test",
        role=UserRole.ANALYST,
    )
    sql_by_task = {
        "task_1": "SELECT 1 AS total",
        "task_2": "SELECT 'EUROPE' AS region",
    }
    payload = {
        "session_id": "projection-test",
        "status": "PENDING_APPROVAL",
        "artifacts": [
            {
                "task_id": "task_1",
                "status": "SUCCESS",
                "sql": sql_by_task["task_1"],
                "data": [{"total": 1}],
            },
            {
                "task_id": "task_2",
                "status": "BLOCKED_HITL",
                "sql": sql_by_task["task_2"],
                "data": [],
            },
            {
                "task_id": "task_2",
                "status": "SUCCESS",
                "sql": sql_by_task["task_2"],
                "data": [{"region": "EUROPE"}],
            },
        ],
        "response_package": {
            "executed_queries": [
                {"task_id": task_id, "sql": sql}
                for task_id, sql in sql_by_task.items()
            ],
            "artifacts": [
                {"type": "table", "task_id": task_id}
                for task_id in sql_by_task
            ],
        },
    }

    projected, restricted = project_stored_payload_for_user(payload, analyst)

    assert restricted is False
    assert projected == payload


@pytest.mark.asyncio
async def test_partial_insufficient_data_turn_appears_in_query_history(
    api_db: None,
    api_headers,
) -> None:
    from src.database.models import Conversation, Message
    from src.database.session import get_session_factory

    headers = await api_headers()
    admin_headers = await api_headers("Admin")
    from src.services.auth_service import decode_access_token

    token = headers["Authorization"].split(" ", maxsplit=1)[1]
    token_payload = decode_access_token(token)
    assert token_payload is not None
    conversation_id = f"conversation-{uuid4().hex}"
    turn_id = str(uuid4())
    async with get_session_factory()() as db:
        db.add(
            Conversation(
                id=conversation_id,
                user_id=str(token_payload["sub"]),
                title="Insufficient data",
            )
        )
        db.add_all(
            [
                Message(
                    id=f"user-{uuid4().hex}",
                    conversation_id=conversation_id,
                    sender="user",
                    turn_id=turn_id,
                    content="Compare the latest period",
                ),
                Message(
                    id=f"assistant-{uuid4().hex}",
                    conversation_id=conversation_id,
                    sender="assistant",
                    turn_id=turn_id,
                    content="Please provide a period.",
                    status="PARTIAL",
                    metadata_json={
                        "status": "PARTIAL",
                        "response_type": "insufficient_data",
                        "question": "Compare the latest period",
                        "final_answer": "Please provide a period.",
                    },
                ),
            ]
        )
        await db.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(
            "/api/v1/query-history", headers=headers, params={"status": "PARTIAL"}
        )
        admin_response = await client.get(
            "/api/v1/admin/query-history",
            headers=admin_headers,
            params={"status": "PARTIAL"},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["counts"]["PARTIAL"] == 1
    assert payload["items"][0]["status"] == "PARTIAL"
    assert payload["items"][0]["operation_status"] == "PARTIAL"
    assert payload["items"][0]["response_type"] == "insufficient_data"
    assert admin_response.status_code == 200
    assert admin_response.json()["total"] == 1
    assert admin_response.json()["items"][0]["operation_status"] == "PARTIAL"
    assert admin_response.json()["items"][0]["response_type"] == "insufficient_data"


@pytest.mark.asyncio
async def test_conversation_hides_legacy_assistant_content_without_metadata(
    api_db: None,
    api_headers,
) -> None:
    from src.database.models import Conversation, Message
    from src.database.session import get_session_factory

    headers = await api_headers()
    token = headers["Authorization"].split(" ", maxsplit=1)[1]
    from src.services.auth_service import decode_access_token

    token_payload = decode_access_token(token)
    assert token_payload is not None
    conversation_id = f"conversation-{uuid4().hex}"
    turn_id = str(uuid4())
    async with get_session_factory()() as db:
        db.add(
            Conversation(
                id=conversation_id,
                user_id=str(token_payload["sub"]),
                title="Legacy protected analysis",
            )
        )
        db.add_all(
            [
                Message(
                    id=f"user-{uuid4().hex}",
                    conversation_id=conversation_id,
                    sender="user",
                    turn_id=turn_id,
                    content="Legacy question",
                ),
                Message(
                    id=f"assistant-{uuid4().hex}",
                    conversation_id=conversation_id,
                    sender="assistant",
                    turn_id=turn_id,
                    content="DO-NOT-LEAK-LEGACY-ASSISTANT-CONTENT",
                    status="COMPLETED",
                    metadata_json=None,
                ),
            ]
        )
        await db.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(
            f"/api/v1/conversations/{conversation_id}", headers=headers
        )

    assert response.status_code == 200
    assert "DO-NOT-LEAK-LEGACY-ASSISTANT-CONTENT" not in response.text
    assert response.json()["messages"][1]["content"] == RESTRICTED_PROJECTION_MESSAGE


@pytest.mark.asyncio
async def test_running_turn_without_metadata_does_not_stream_live_trace(
    api_db: None,
    api_headers,
) -> None:
    from src.database.models import Conversation, Message
    from src.database.session import get_session_factory
    from src.services.auth_service import decode_access_token

    headers = await api_headers()
    token = headers["Authorization"].split(" ", maxsplit=1)[1]
    token_payload = decode_access_token(token)
    assert token_payload is not None
    conversation_id = f"conversation-{uuid4().hex}"
    turn_id = str(uuid4())
    async with get_session_factory()() as db:
        db.add(
            Conversation(
                id=conversation_id,
                user_id=str(token_payload["sub"]),
                title="Legacy running turn",
            )
        )
        db.add(
            Message(
                id=f"assistant-{uuid4().hex}",
                conversation_id=conversation_id,
                sender="assistant",
                turn_id=turn_id,
                content="DO-NOT-LEAK-LIVE-TRACE-CONTENT",
                status="RUNNING",
                metadata_json=None,
            )
        )
        await db.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        conversation = await client.get(
            f"/api/v1/conversations/{conversation_id}", headers=headers
        )
        trace = await client.get(
            f"/api/v1/conversations/{conversation_id}/turns/{turn_id}/trace",
            headers=headers,
        )

    assert conversation.status_code == 200
    assert "DO-NOT-LEAK-LIVE-TRACE-CONTENT" not in conversation.text
    assert trace.status_code == 200
    assert trace.text == ""


@pytest.mark.asyncio
async def test_owned_running_turn_streams_trace_events_as_they_arrive(
    api_db: None,
    api_headers,
) -> None:
    from src.api.routes.conversations import stream_conversation_turn_trace
    from src.database.models import Conversation, Message
    from src.database.session import get_session_factory
    from src.services.auth_service import decode_access_token
    from src.utils.turn_trace import (
        begin_turn_trace,
        discard_turn_trace,
        emit_trace_event,
    )

    headers = await api_headers()
    token = headers["Authorization"].split(" ", maxsplit=1)[1]
    token_payload = decode_access_token(token)
    assert token_payload is not None
    conversation_id = f"conversation-{uuid4().hex}"
    turn_id = str(uuid4())
    user_context = UserContext(
        user_id=str(token_payload["sub"]),
        session_id=conversation_id,
        role=UserRole.ANALYST,
    )
    async with get_session_factory()() as db:
        db.add(
            Conversation(
                id=conversation_id,
                user_id=user_context.user_id,
                title="Live trace",
            )
        )
        db.add(
            Message(
                id=f"assistant-{uuid4().hex}",
                conversation_id=conversation_id,
                sender="assistant",
                turn_id=turn_id,
                content="",
                status="RUNNING",
                metadata_json={
                    "question": "Count customers",
                    "_created_by_role": UserRole.ANALYST.value,
                },
            )
        )
        await db.commit()

    begin_turn_trace(conversation_id, turn_id)
    try:
        async with get_session_factory()() as db:
            response = await stream_conversation_turn_trace(
                conversation_id,
                turn_id,
                user_context,
                db,
            )
            events = response.body_iterator
            first = await anext(events)
            assert "Đã tiếp nhận câu hỏi" in first

            waiting = asyncio.create_task(anext(events))
            await asyncio.sleep(0)
            emit_trace_event(
                conversation_id,
                turn_id,
                stage="planner",
                status="running",
                message="Đang lập kế hoạch phân tích.",
            )
            live_event = await asyncio.wait_for(waiting, timeout=1)
            assert "Đang lập kế hoạch phân tích" in live_event

            emit_trace_event(
                conversation_id,
                turn_id,
                stage="turn",
                status="completed",
                message="Đã hoàn tất.",
                terminal=True,
            )
            terminal_event = await asyncio.wait_for(anext(events), timeout=1)
            assert "Đã hoàn tất" in terminal_event
            with pytest.raises(StopAsyncIteration):
                await anext(events)
    finally:
        discard_turn_trace(conversation_id, turn_id)


@pytest.mark.asyncio
async def test_running_turn_with_different_role_provenance_does_not_stream(
    api_db: None,
    api_headers,
) -> None:
    from src.api.routes.conversations import stream_conversation_turn_trace
    from src.database.models import Conversation, Message
    from src.database.session import get_session_factory
    from src.services.auth_service import decode_access_token
    from src.utils.turn_trace import begin_turn_trace, discard_turn_trace

    headers = await api_headers()
    token = headers["Authorization"].split(" ", maxsplit=1)[1]
    token_payload = decode_access_token(token)
    assert token_payload is not None
    conversation_id = f"conversation-{uuid4().hex}"
    turn_id = str(uuid4())
    user_context = UserContext(
        user_id=str(token_payload["sub"]),
        session_id=conversation_id,
        role=UserRole.ANALYST,
    )
    async with get_session_factory()() as db:
        db.add(
            Conversation(
                id=conversation_id,
                user_id=user_context.user_id,
                title="Role-restricted trace",
            )
        )
        db.add(
            Message(
                id=f"assistant-{uuid4().hex}",
                conversation_id=conversation_id,
                sender="assistant",
                turn_id=turn_id,
                content="",
                status="RUNNING",
                metadata_json={"question": "Question", "_created_by_role": "Admin"},
            )
        )
        await db.commit()

    begin_turn_trace(conversation_id, turn_id)
    try:
        async with get_session_factory()() as db:
            response = await stream_conversation_turn_trace(
                conversation_id,
                turn_id,
                user_context,
                db,
            )
            assert "".join([chunk async for chunk in response.body_iterator]) == ""
    finally:
        discard_turn_trace(conversation_id, turn_id)


@pytest.mark.asyncio
async def test_sqlrun_and_trace_are_projected_after_current_role_downgrade(
    api_db: None,
    api_headers,
) -> None:
    from src.database.models import Conversation, Message, SQLRun, User
    from src.database.session import get_session_factory
    from src.services.auth_service import decode_access_token

    admin_headers = await api_headers("Admin")
    token = admin_headers["Authorization"].split(" ", maxsplit=1)[1]
    token_payload = decode_access_token(token)
    assert token_payload is not None
    user_id = str(token_payload["sub"])
    conversation_id = f"conversation-{uuid4().hex}"
    turn_id = str(uuid4())
    run_id = f"sql-{uuid4().hex}"
    protected_value = "DO-NOT-LEAK-SQLRUN-RESULT"
    async with get_session_factory()() as db:
        db.add(
            Conversation(
                id=conversation_id,
                user_id=user_id,
                title="Protected SQL and trace",
            )
        )
        db.add(
            Message(
                id=f"assistant-{uuid4().hex}",
                conversation_id=conversation_id,
                sender="assistant",
                turn_id=turn_id,
                content="DO-NOT-LEAK-TRACE-NARRATIVE",
                status="COMPLETED",
                metadata_json={
                    "status": "COMPLETED",
                    "response_type": "answer",
                    "question": "Protected phone lookup",
                    "sql": "SELECT c_phone FROM customer",
                    "data": [{"c_phone": protected_value}],
                    "final_answer": "DO-NOT-LEAK-TRACE-NARRATIVE",
                    "trace_events": [
                        {
                            "event_id": 1,
                            "stage": "sql_execution",
                            "status": "completed",
                            "message": "DO-NOT-LEAK-TRACE-EVENT",
                            "created_at": "2026-12-11T00:00:00Z",
                            "terminal": True,
                        }
                    ],
                },
            )
        )
        db.add(
            SQLRun(
                id=run_id,
                user_id=user_id,
                request_id=str(uuid4()),
                submitted_sql="SELECT c_phone FROM customer",
                sql="SELECT c_phone FROM customer",
                status="SUCCESS",
                result_json=[{"c_phone": protected_value}],
                columns_json=["c_phone"],
                row_count=1,
                execution_time_ms=5.0,
                estimated_bytes=128,
                tables_used_json=["customer"],
                columns_used_json=["c_phone"],
            )
        )
        user = await db.get(User, user_id)
        assert user is not None
        user.role = "Analyst"
        await db.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        run_response = await client.get(
            f"/api/v1/sql/runs/{run_id}", headers=admin_headers
        )
        history_response = await client.get(
            "/api/v1/query-history", headers=admin_headers
        )
        trace_response = await client.get(
            f"/api/v1/conversations/{conversation_id}/turns/{turn_id}/trace",
            headers=admin_headers,
        )

    assert run_response.status_code == 403
    assert protected_value not in run_response.text
    assert history_response.status_code == 200
    assert history_response.json()["counts"]["BLOCKED"] == 2
    assert all(
        item["status"] == "BLOCKED" and item["sql"] is None
        for item in history_response.json()["items"]
    )
    assert trace_response.status_code == 200
    assert "DO-NOT-LEAK" not in trace_response.text
