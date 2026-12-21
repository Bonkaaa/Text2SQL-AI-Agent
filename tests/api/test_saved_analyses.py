from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterator
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.api.main import app


@pytest.mark.asyncio
async def test_saved_analysis_timestamps_round_trip_as_utc(api_db: None, api_headers) -> None:
    from src.database.models import Message, SavedAnalysis
    from src.database.session import get_session_factory

    headers = await api_headers()
    conversation_id, turn_id = await _seed_turn(_user_id(headers))
    source_time = datetime(2026, 12, 15, 8, 50, tzinfo=UTC).replace(tzinfo=None)
    saved_time = source_time + timedelta(minutes=1)
    async with get_session_factory()() as db:
        message = await db.scalar(select(Message).where(
            Message.conversation_id == conversation_id, Message.sender == "assistant"
        ))
        assert message is not None
        message.created_at = source_time
        await db.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        created = await client.post("/api/v1/analyses", headers=headers, json={
            "conversation_id": conversation_id, "turn_id": turn_id, "title": "Timestamp test",
        })
        assert created.status_code == 201
        analysis_id = created.json()["id"]
        async with get_session_factory()() as db:
            record = await db.get(SavedAnalysis, analysis_id)
            assert record is not None
            record.created_at = saved_time
            record.updated_at = saved_time
            await db.commit()
        detail = await client.get(f"/api/v1/analyses/{analysis_id}", headers=headers)
        listing = await client.get("/api/v1/analyses", headers=headers)
        updated = await client.patch(
            f"/api/v1/analyses/{analysis_id}", headers=headers, json={"pinned": True}
        )
        detail.raise_for_status()
        listing.raise_for_status()
        updated.raise_for_status()
        for payload in (detail.json(), listing.json()["items"][0]):
            assert datetime.fromisoformat(payload["created_at"]) == saved_time.replace(tzinfo=UTC)
            assert datetime.fromisoformat(payload["updated_at"]) == saved_time.replace(tzinfo=UTC)
        assert datetime.fromisoformat(detail.json()["snapshot"]["source_created_at"]) == source_time.replace(tzinfo=UTC)
        assert datetime.fromisoformat(updated.json()["updated_at"]).utcoffset() == timedelta(0)
        assert updated.json()["snapshot"]["source_created_at"] == detail.json()["snapshot"]["source_created_at"]


def test_saved_analysis_response_preserves_offset_instant() -> None:
    from src.models.saved_analysis_schemas import SavedAnalysisResponse

    local = datetime(2026, 12, 15, 15, 50, tzinfo=timezone(timedelta(hours=7)))
    response = SavedAnalysisResponse(
        id="analysis", title="Timestamp", schema_version=1, pinned=False,
        created_at=local, updated_at=local,
    )
    assert response.created_at == datetime(2026, 12, 15, 8, 50, tzinfo=UTC)
    assert response.created_at.utcoffset() == timedelta(0)
    assert response.updated_at.utcoffset() == timedelta(0)


@pytest.fixture(autouse=True)
def isolated_analysis_stores(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    from src.agents import supervisor
    from src.agents.control_pipeline import pending_store
    from src.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "pending_approvals_db_path", str(tmp_path / "pending.sqlite"))
    monkeypatch.setattr(settings, "checkpoints_db_path", str(tmp_path / "checkpoints.sqlite"))
    monkeypatch.setattr(pending_store, "_DEFAULT_STORE", None)
    monkeypatch.setattr(supervisor, "_shared_supervisor_checkpointer", None)
    monkeypatch.setattr(supervisor, "_shared_async_checkpointer", None)
    yield
    saver = supervisor._shared_supervisor_checkpointer
    if saver is not None:
        saver.conn.close()


def _user_id(headers: dict[str, str]) -> str:
    from src.services.auth_service import decode_access_token

    token = headers["Authorization"].split(" ", maxsplit=1)[1]
    payload = decode_access_token(token)
    assert payload is not None
    return str(payload["sub"])


async def _seed_turn(
    user_id: str,
    *,
    status: str = "COMPLETED",
    payload: dict[str, Any] | None = None,
    title: str = "Source conversation",
) -> tuple[str, str]:
    from src.database.models import Conversation, Message
    from src.database.session import get_session_factory

    conversation_id = f"conversation-{uuid4().hex}"
    turn_id = str(uuid4())
    response = payload or {
        "status": status,
        "response_type": "answer",
        "question": "Revenue by region",
        "sql": "SELECT 1 AS revenue",
        "data": [{"revenue": "123456789012345.678900"}],
    }
    async with get_session_factory()() as db:
        db.add(Conversation(id=conversation_id, user_id=user_id, title=title))
        db.add_all(
            [
                Message(
                    id=f"user-{uuid4().hex}",
                    conversation_id=conversation_id,
                    sender="user",
                    turn_id=turn_id,
                    content=str(response.get("question") or "Revenue by region"),
                    status="COMPLETED",
                ),
                Message(
                    id=f"assistant-{uuid4().hex}",
                    conversation_id=conversation_id,
                    sender="assistant",
                    turn_id=turn_id,
                    content=str(response.get("final_answer") or "Completed"),
                    status=status,
                    metadata_json=response,
                ),
            ]
        )
        await db.commit()
    return conversation_id, turn_id


@pytest.mark.asyncio
async def test_saved_analysis_is_idempotent_immutable_and_survives_source_deletion(
    api_db: None,
    api_headers,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.database.models import SavedAnalysis
    from src.database.session import get_session_factory, init_db
    from src.utils.db_connector import DuckDBConnector

    await init_db()
    await init_db()
    headers = await api_headers()
    other_user = await api_headers()
    admin = await api_headers("Admin")
    dispatches: list[object] = []

    def no_dispatch(*args: Any, **kwargs: Any) -> None:
        dispatches.append((args, kwargs))
        raise AssertionError("Saved analysis operations must not dispatch SQL")

    monkeypatch.setattr(DuckDBConnector, "execute_query", no_dispatch)
    conversation_id, turn_id = await _seed_turn(
        _user_id(headers),
        status="PARTIAL",
        payload={
            "status": "PARTIAL",
            "response_type": "partial",
            "question": "Revenue by region",
            "sql": "SELECT 1 AS revenue",
            "output_artifacts": [
                {
                    "type": "table",
                    "task_id": "task_1",
                    "rows": [{"revenue": "123456789012345.678900"}],
                }
            ],
            "response_package": {
                "executed_queries": [
                    {"task_id": "task_1", "sql": "SELECT 1 AS revenue"}
                ]
            },
            "verification": {"overall_verdict": "partial"},
        },
    )
    request = {
        "conversation_id": conversation_id,
        "turn_id": turn_id,
        "title": "Revenue analysis",
    }

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        created = await client.post("/api/v1/analyses", headers=headers, json=request)
        duplicate = await client.post(
            "/api/v1/analyses",
            headers=headers,
            json={**request, "title": "A duplicate title"},
        )
        analysis_id = created.json()["id"]
        foreign_owner = await client.get(
            f"/api/v1/analyses/{analysis_id}", headers=other_user
        )
        updated = await client.patch(
            f"/api/v1/analyses/{analysis_id}",
            headers=headers,
            json={"title": "Pinned revenue", "pinned": True},
        )
        unpinned = await client.patch(
            f"/api/v1/analyses/{analysis_id}", headers=headers, json={"pinned": False}
        )
        admin_read = await client.get(f"/api/v1/analyses/{analysis_id}", headers=admin)
        admin_update = await client.patch(
            f"/api/v1/analyses/{analysis_id}", headers=admin, json={"pinned": True}
        )
        admin_delete = await client.delete(f"/api/v1/analyses/{analysis_id}", headers=admin)
        invalid_update = await client.patch(
            f"/api/v1/analyses/{analysis_id}",
            headers=headers,
            json={"snapshot": {"response": {"data": [{"revenue": "fake"}]}}},
        )
        deleted_source = await client.delete(
            f"/api/v1/conversations/{conversation_id}", headers=headers
        )
        fetched = await client.get(f"/api/v1/analyses/{analysis_id}", headers=headers)
        deleted_analysis = await client.delete(
            f"/api/v1/analyses/{analysis_id}", headers=headers
        )
        empty_list = await client.get("/api/v1/analyses", headers=headers)

    assert created.status_code == 201
    assert duplicate.status_code == 201
    assert duplicate.json()["id"] == created.json()["id"]
    assert duplicate.json()["title"] == "Revenue analysis"
    assert foreign_owner.status_code == 404
    assert created.json()["snapshot"]["response"]["output_artifacts"][0]["rows"] == [
        {"revenue": "123456789012345.678900"}
    ]
    assert updated.status_code == 200
    assert updated.json()["pinned"] is True
    assert updated.json()["snapshot"] == created.json()["snapshot"]
    assert unpinned.status_code == 200
    assert unpinned.json()["pinned"] is False
    assert unpinned.json()["snapshot"] == created.json()["snapshot"]
    assert admin_read.status_code == admin_update.status_code == admin_delete.status_code == 404
    assert invalid_update.status_code == 422
    assert deleted_source.status_code == 200
    assert fetched.status_code == 200
    assert fetched.json()["snapshot"]["source_conversation_id"] == conversation_id
    assert (
        fetched.json()["snapshot"]["response"]["output_artifacts"][0]["rows"][0][
            "revenue"
        ]
        == "123456789012345.678900"
    )
    assert deleted_analysis.status_code == 204
    assert empty_list.json()["total"] == 0
    assert dispatches == []
    async with get_session_factory()() as db:
        assert await db.scalar(select(func.count()).select_from(SavedAnalysis)) == 0


@pytest.mark.asyncio
async def test_saved_analysis_enforces_owner_terminal_turn_and_server_rows(
    api_db: None,
    api_headers,
) -> None:
    owner = await api_headers()
    other_user = await api_headers()
    conversation_id, turn_id = await _seed_turn(
        _user_id(owner),
        payload={
            "status": "PENDING_APPROVAL",
            "response_type": "answer",
            "question": "Pending result",
            "sql": "SELECT 1 AS value",
            "data": [{"value": 1}],
        },
        status="PENDING_APPROVAL",
    )
    error_conversation_id, error_turn_id = await _seed_turn(
        _user_id(owner),
        payload={
            "status": "ERROR",
            "response_type": "error",
            "question": "Failed query",
            "sql": "SELECT 1 AS value",
            "data": [],
        },
        status="ERROR",
    )
    request = {
        "conversation_id": conversation_id,
        "turn_id": turn_id,
        "title": "Cannot save pending result",
    }

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        pending = await client.post("/api/v1/analyses", headers=owner, json=request)
        failed = await client.post(
            "/api/v1/analyses",
            headers=owner,
            json={
                "conversation_id": error_conversation_id,
                "turn_id": error_turn_id,
                "title": "Cannot save failed result",
            },
        )
        fake_rows = await client.post(
            "/api/v1/analyses",
            headers=owner,
            json={**request, "rows": [{"value": 99}]},
        )
        foreign_owner = await client.get(
            "/api/v1/analyses/sa_nonexistent", headers=other_user
        )

    assert pending.status_code == 409
    assert failed.status_code == 409
    assert fake_rows.status_code == 422
    assert foreign_owner.status_code == 404


@pytest.mark.asyncio
async def test_saved_analysis_response_contract_allows_nullable_legacy_fields(
    api_db: None,
    api_headers,
) -> None:
    headers = await api_headers()
    conversation_id, turn_id = await _seed_turn(
        _user_id(headers),
        payload={
            "sql": "SELECT 1 AS revenue",
            "data": [{"revenue": "123.4500"}],
        },
    )

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/v1/analyses",
            headers=headers,
            json={
                "conversation_id": conversation_id,
                "turn_id": turn_id,
                "title": "Legacy response",
            },
        )

    assert response.status_code == 201
    stored_response = response.json()["snapshot"]["response"]
    assert stored_response["session_id"] is None
    assert stored_response["status"] is None
    assert stored_response["question"] is None
    assert stored_response["data"] == [{"revenue": "123.4500"}]


@pytest.mark.asyncio
async def test_saved_analysis_reprojects_snapshot_and_titles_using_current_role(
    api_db: None,
    api_headers,
) -> None:
    from src.database.models import User
    from src.database.session import get_session_factory
    from src.utils.response_projection import RESTRICTED_PROJECTION_MESSAGE

    admin_headers = await api_headers("Admin")
    user_id = _user_id(admin_headers)
    conversation_id, turn_id = await _seed_turn(
        user_id,
        title="DO-NOT-LEAK-SOURCE-TITLE",
        payload={
            "status": "COMPLETED",
            "response_type": "answer",
            "question": "DO-NOT-LEAK-QUESTION",
            "sql": "SELECT c_phone FROM customer",
            "data": [{"c_phone": "DO-NOT-LEAK-RESULT"}],
            "final_answer": "DO-NOT-LEAK-NARRATIVE",
        },
    )
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        created = await client.post(
            "/api/v1/analyses",
            headers=admin_headers,
            json={
                "conversation_id": conversation_id,
                "turn_id": turn_id,
                "title": "DO-NOT-LEAK-TITLE",
            },
        )

    assert created.status_code == 201
    async with get_session_factory()() as db:
        user = await db.get(User, user_id)
        assert user is not None
        user.role = "Analyst"
        await db.commit()

    analysis_id = created.json()["id"]
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        detail = await client.get(
            f"/api/v1/analyses/{analysis_id}", headers=admin_headers
        )
        export = await client.get(
            f"/api/v1/analyses/{analysis_id}/export",
            headers=admin_headers,
            params={"format": "html"},
        )
        saved_list = await client.get("/api/v1/analyses", headers=admin_headers)
        conversation = await client.get(
            f"/api/v1/conversations/{conversation_id}", headers=admin_headers
        )
        conversations = await client.get("/api/v1/conversations", headers=admin_headers)
        history = await client.get("/api/v1/query-history", headers=admin_headers)
        success_history = await client.get(
            "/api/v1/query-history",
            headers=admin_headers,
            params={"status": "SUCCESS"},
        )
        blocked_history = await client.get(
            "/api/v1/query-history",
            headers=admin_headers,
            params={"status": "BLOCKED"},
        )
        private_search = await client.get(
            "/api/v1/query-history",
            headers=admin_headers,
            params={"q": "DO-NOT-LEAK-QUESTION"},
        )

    assert detail.status_code == 200
    detail_payload = detail.json()
    assert detail_payload["restricted"] is True
    assert detail_payload["title"] == "Kết quả bị giới hạn theo quyền hiện tại"
    assert detail_payload["snapshot"]["source_title"] is None
    assert detail_payload["snapshot"]["response"]["response_type"] == "blocked"
    assert detail_payload["snapshot"]["response"]["data"] is None
    assert saved_list.json()["items"][0]["restricted"] is True
    assert saved_list.json()["items"][0]["title"] == detail_payload["title"]
    assert conversation.json()["title"] == RESTRICTED_PROJECTION_MESSAGE
    assert all(
        message["content"] == RESTRICTED_PROJECTION_MESSAGE
        for message in conversation.json()["messages"]
    )
    assert conversations.json()[0]["title"] == RESTRICTED_PROJECTION_MESSAGE
    assert history.json()["items"][0]["status"] == "BLOCKED"
    assert history.json()["items"][0]["sql"] is None
    assert history.json()["counts"]["SUCCESS"] == 0
    assert history.json()["counts"]["BLOCKED"] == 1
    assert success_history.json()["total"] == 0
    assert blocked_history.json()["total"] == 1
    assert private_search.json()["total"] == 0
    for response in (
        detail,
        saved_list,
        conversation,
        conversations,
        history,
        success_history,
        blocked_history,
        private_search,
        export,
    ):
        assert "DO-NOT-LEAK" not in response.text
    assert export.status_code == 403


@pytest.mark.asyncio
async def test_saved_analysis_server_exports_are_artifact_bound_and_safe(
    api_db: None,
    api_headers,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.agents.analytics.intent import build_default_resolver_catalog
    from src.agents.analytics.query_budget import sha256_sql
    from src.models.analysis import (
        AnalysisContext,
        ResolvedBaseline,
        ResolvedFilter,
        ResolvedMetricRef,
        ResolvedPeriod,
    )
    from src.utils.db_connector import DuckDBConnector, get_current_source_identity

    headers = await api_headers()
    other_headers = await api_headers()
    html_title = "Finance <script>alert(2)</script>"
    source_title = "Source <img src=x onerror=alert(3)>"
    first_sql = "SELECT 1 AS value"
    second_sql = "SELECT -123456789012345.678900 AS revenue"
    source_identity = get_current_source_identity()
    metric_version = build_default_resolver_catalog().metrics["net_revenue"].version
    analysis_context = AnalysisContext(
        context_id="ctx_export_test",
        context_hash="export-test-hash",
        original_question="Revenue in Europe in 1995",
        metrics=[ResolvedMetricRef(
            metric_id="net_revenue",
            version=metric_version,
            definition_source="catalog",
            label="Net revenue",
        )],
        period=ResolvedPeriod(
            kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"
        ),
        baseline=ResolvedBaseline(
            kind="explicit", source="explicit", start="1994-01-01", end_exclusive="1995-01-01"
        ),
        dimensions=["supplier_region"],
        filters=[
            ResolvedFilter(
                column="supplier_region", operator="eq", value="EUROPE"
            )
        ],
        source_id=source_identity.source_id,
        source_snapshot=source_identity.snapshot_fingerprint,
        source_generation=source_identity.connector_generation,
        source_trusted=source_identity.is_trusted,
        metric_catalog_versions={"net_revenue": metric_version},
    )
    payload = {
        "status": "COMPLETED",
        "response_type": "answer",
        "question": "Revenue in EUROPE <script>alert(1)</script>",
        "final_answer": "<img src=x onerror=alert(4)>",
        "analysis_context": analysis_context.model_dump(mode="json"),
        "verification": {
            "limitations": ["Limited to the selected source snapshot."],
            "artifact_lineage": [
                {
                    "artifact_key": "task_1:att_1",
                    "task_id": "task_1",
                    "attempt_id": "att_1",
                    "sql_hash": sha256_sql(first_sql),
                    "lineage_valid": True,
                    "status": "SUCCESS",
                    "is_truncated_at_cap": False,
                },
                {
                    "artifact_key": "task_2:att_2",
                    "task_id": "task_2",
                    "attempt_id": "att_2",
                    "sql_hash": sha256_sql(second_sql),
                    "lineage_valid": True,
                    "status": "SUCCESS",
                    "is_truncated_at_cap": True,
                },
            ],
        },
        "artifacts": [
            {
                "artifact_id": "query-a1",
                "task_id": "task_1",
                "attempt_id": "att_1",
                "sql": first_sql,
                "dialect": "duckdb",
                "status": "SUCCESS",
                "columns": ["value"],
                "data": [{"value": "first table only"}],
                "column_types": {"value": {"type": "VARCHAR"}},
            },
            {
                "artifact_id": "query-a2",
                "task_id": "task_2",
                "attempt_id": "att_2",
                "sql": second_sql,
                "dialect": "duckdb",
                "status": "SUCCESS",
                "columns": ["revenue", "note"],
                "data": [
                    {
                        "revenue": "-123456789012345.678900",
                        "note": '=HYPERLINK("https://attacker.invalid","open")',
                    },
                    {"revenue": "1.2500", "note": "line one\n\"line two\""},
                ],
                "column_types": {
                    "revenue": {"type": "DECIMAL", "precision": 38, "scale": 6},
                    "note": {"type": "VARCHAR"},
                },
            },
        ],
        "response_package": {
            "direct_answer": "Net revenue by region.",
            "verification": {
                "limitations": ["Limited to the selected source snapshot."],
            },
            "artifacts": [
                {
                    "type": "table",
                    "task_id": "task_1",
                    "title": "First table",
                    "columns": ["value"],
                    "rows": [{"value": "first table only"}],
                    "total_row_count": 1,
                },
                {
                    "type": "table",
                    "task_id": "task_2",
                    "title": "Revenue table",
                    "columns": ["revenue", "note"],
                    "rows": [
                        {
                            "revenue": "-123456789012345.678900",
                            "note": '=HYPERLINK("https://attacker.invalid","open")',
                        },
                        {"revenue": "1.2500", "note": "line one\n\"line two\""},
                    ],
                    "total_row_count": 5,
                    "data_encoding": "typed-v1",
                    "column_types": {
                        "revenue": {"type": "DECIMAL", "precision": 38, "scale": 6},
                        "note": {"type": "VARCHAR"},
                    },
                },
            ],
            "executed_queries": [
                {"task_id": "task_1", "sql": first_sql},
                {"task_id": "task_2", "sql": second_sql},
            ],
        },
        # Legacy presentation mirrors package artifacts; export must not duplicate tables.
        "output_artifacts": [
            {
                "type": "table",
                "task_id": "task_1",
                "title": "First table",
                "columns": ["value"],
                "rows": [{"value": "first table only"}],
            },
            {
                "type": "table",
                "task_id": "task_2",
                "title": "Revenue table",
                "columns": ["revenue", "note"],
                "rows": [
                    {
                        "revenue": "-123456789012345.678900",
                        "note": '=HYPERLINK("https://attacker.invalid","open")',
                    },
                    {"revenue": "1.2500", "note": "line one\n\"line two\""},
                ],
            },
        ],
    }
    conversation_id, turn_id = await _seed_turn(
        _user_id(headers), payload=payload, title=source_title
    )

    def warehouse_must_not_run(*_args, **_kwargs):
        raise AssertionError("Viewing or exporting a saved analysis dispatched SQL")

    monkeypatch.setattr(DuckDBConnector, "execute_query", warehouse_must_not_run)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        created = await client.post(
            "/api/v1/analyses",
            headers=headers,
            json={
                "conversation_id": conversation_id,
                "turn_id": turn_id,
                "title": html_title,
            },
        )
        assert created.status_code == 201, created.text
        analysis_id = created.json()["id"]
        deleted_source = await client.delete(
            f"/api/v1/conversations/{conversation_id}", headers=headers
        )
        detail = await client.get(f"/api/v1/analyses/{analysis_id}", headers=headers)
        foreign_export = await client.get(
            f"/api/v1/analyses/{analysis_id}/export",
            headers=other_headers,
            params={"format": "html"},
        )
        exports = detail.json().get("export_artifacts", [])
        csv_export = await client.get(
            f"/api/v1/analyses/{analysis_id}/export",
            headers=headers,
            params={"format": "csv", "artifact_key": exports[1]["artifact_key"]},
        )
        html_export = await client.get(
            f"/api/v1/analyses/{analysis_id}/export",
            headers=headers,
            params={"format": "html"},
        )
        missing_artifact = await client.get(
            f"/api/v1/analyses/{analysis_id}/export",
            headers=headers,
            params={"format": "csv", "artifact_key": exports[0]["artifact_key"] + "-other"},
        )

    assert created.status_code == 201
    assert deleted_source.status_code == 200
    assert detail.status_code == 200
    assert foreign_export.status_code == 404
    assert len(exports) == 2
    assert exports[1]["task_id"] == "task_2"
    assert exports[1]["row_count"] == 2
    assert exports[1]["total_row_count"] == 5
    assert exports[1]["truncated"] is True
    assert csv_export.status_code == 200
    assert "text/csv" in csv_export.headers["content-type"]
    assert csv_export.content.startswith(b"\xef\xbb\xbf")
    csv_text = csv_export.content.decode("utf-8-sig")
    assert "-123456789012345.678900" in csv_text
    assert "'=HYPERLINK" in csv_text
    assert "Source timestamp" in csv_text
    assert "Limitations" in csv_text
    assert "Rows exported" in csv_text
    assert "Filters: supplier_region eq EUROPE" in csv_text
    assert "Baseline: 1994-01-01 to 1995-01-01" in csv_text
    assert f"Source: {source_identity.source_id}" in csv_text
    assert "first table only" not in csv_text
    assert '"line one\n""line two"""' in csv_text
    assert html_export.status_code == 200
    html_text = html_export.text
    assert "text/html" in html_export.headers["content-type"]
    assert "<script>" not in html_text
    assert "<img src=x" not in html_text
    assert "&lt;script&gt;" in html_text
    assert "&lt;img src=x" in html_text
    assert "1995-01-01" in html_text
    assert "EUROPE" in html_text
    assert "Filters: supplier_region eq EUROPE" in html_text
    assert "Baseline: 1994-01-01 to 1995-01-01" in html_text
    assert f"Snapshot: {source_identity.snapshot_fingerprint}" in html_text
    assert "Limited to the selected source snapshot." in html_text
    assert missing_artifact.status_code == 404


@pytest.mark.asyncio
async def test_saved_analysis_rejects_malformed_persisted_rows_and_facts(
    api_db: None, api_headers: Callable[[str], Awaitable[dict[str, str]]]
) -> None:
    headers = await api_headers("Admin")
    invalid_results = [
        {"data": [{"revenue": {"nested": 1}}]},
        {"data": [{"revenue": float("nan")}]},
        {"output_artifacts": [{"type": "kpi", "value": {"nested": 1}}]},
        {"verification": {"facts": [{"verdict": "verified", "display_value": "100"}]}},
    ]
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for result in invalid_results:
            conversation_id, turn_id = await _seed_turn(
                _user_id(headers),
                payload={"status": "COMPLETED", "response_type": "answer", "sql": "SELECT 1", **result},
            )
            response = await client.post(
                "/api/v1/analyses", headers=headers,
                json={"conversation_id": conversation_id, "turn_id": turn_id, "title": "Invalid"},
            )
            assert response.status_code == 409
        assert (await client.get("/api/v1/analyses", headers=headers)).json()["total"] == 0


def test_saved_analysis_usable_data_requires_a_complete_numeric_fact() -> None:
    from src.agents.analytics.query_budget import sha256_sql
    from src.api.routes.analyses import _has_usable_data

    sql = "SELECT 1 AS revenue"
    sql_hash = sha256_sql(sql)
    fact = {
        "fact_id": "fact-1", "metric_or_measure": "net_revenue",
        "canonical_value": "123456789012345.678900", "display_value": "123,456,789,012,345.68",
        "numeric_type": "decimal", "task_id": "task-1", "attempt_id": "attempt-1",
        "artifact_key": "task-1:attempt-1", "sql_hash": sql_hash, "verdict": "verified",
    }
    lineage = {**{key: fact[key] for key in ("task_id", "attempt_id", "artifact_key", "sql_hash")},
               "lineage_valid": True, "status": "SUCCESS"}
    artifact = {"status": "SUCCESS", "task_id": "task-1", "attempt_id": "attempt-1", "sql": sql}
    payload = {"artifacts": [artifact], "verification": {"facts": [fact], "artifact_lineage": [lineage]}}
    assert _has_usable_data(payload)
    assert not _has_usable_data({"verification": {"facts": [fact]}})
    assert not _has_usable_data({**payload, "artifacts": [{**artifact, "sql": "SELECT 2"}]})
    assert not _has_usable_data({**payload, "verification": {
        "facts": [{**fact, "canonical_value": "NaN"}], "artifact_lineage": [lineage]
    }})
    assert not _has_usable_data({**payload, "verification": {
        "facts": [{**fact, "is_undefined": True}], "artifact_lineage": [lineage]
    }})
    assert not _has_usable_data({"data": [{"value": 1}, {"value": {"nested": 1}}]})
    assert _has_usable_data({"data": [{"value": "123456789012345.678900"}]})


def test_saved_analysis_requires_explicit_valid_lineage() -> None:
    from src.agents.analytics.query_budget import sha256_sql
    from src.api.routes.analyses import _has_usable_data

    sql = "SELECT 1 AS revenue"
    fact = {
        "fact_id": "fact-1", "metric_or_measure": "net_revenue",
        "canonical_value": "1.000", "display_value": "1.000", "numeric_type": "decimal",
        "task_id": "task-1", "attempt_id": "attempt-1", "artifact_key": "task-1:attempt-1",
        "sql_hash": sha256_sql(sql),
    }
    artifact = {"status": "SUCCESS", "task_id": "task-1", "attempt_id": "attempt-1", "sql": sql}
    lineage = {**{key: fact[key] for key in ("task_id", "attempt_id", "artifact_key", "sql_hash")},
               "status": "SUCCESS"}
    for valid in (None, False):
        payload = {"artifacts": [artifact], "verification": {
            "facts": [fact], "artifact_lineage": [{**lineage, "lineage_valid": valid}]
        }}
        assert not _has_usable_data(payload)
    assert _has_usable_data({"artifacts": [artifact], "verification": {
        "facts": [fact], "artifact_lineage": [{**lineage, "lineage_valid": True}]
    }})


def test_export_requires_successful_matching_lineage_identity() -> None:
    from src.agents.analytics.query_budget import sha256_sql
    from src.api.routes.analyses import _verified_export_entries

    sql = "SELECT 1 AS revenue"
    artifact = {"artifact_id": "query-1", "task_id": "task-1", "attempt_id": "attempt-1",
                "status": "SUCCESS", "sql": sql, "sql_hash": sha256_sql(sql),
                "columns": ["revenue"], "data": [{"revenue": "1.000"}]}
    lineage = {"artifact_key": "task-1:attempt-1", "task_id": "task-1", "attempt_id": "attempt-1",
               "sql_hash": sha256_sql(sql), "lineage_valid": True, "status": "SUCCESS"}
    payload = {"artifacts": [artifact], "output_artifacts": [{"type": "table", "task_id": "task-1", "rows": [{}]}],
               "verification": {"artifact_lineage": [lineage]}}
    assert len(_verified_export_entries(payload)) == 1
    for invalid in ({**lineage, "status": None}, {**lineage, "status": "ERROR"},
                    {**lineage, "artifact_key": "other-query"}):
        assert _verified_export_entries({**payload, "verification": {"artifact_lineage": [invalid]}}) == []
    assert _verified_export_entries({**payload, "artifacts": [{**artifact, "sql_hash": "wrong"}]}) == []
    by_id = {**payload, "verification": {"artifact_lineage": [{**lineage, "artifact_key": "query-1"}]}}
    assert len(_verified_export_entries(by_id)) == 1


@pytest.mark.asyncio
async def test_downgrade_blocks_nested_task_data_on_all_read_paths(api_db: None, api_headers) -> None:
    from src.database.models import User
    from src.database.session import get_session_factory

    headers = await api_headers("Admin")
    owner = _user_id(headers)
    artifact = {"artifact_id": "query-1", "task_id": "task-1", "attempt_id": "attempt-1",
                "status": "SUCCESS", "sql": "SELECT 1 AS revenue", "data": [{"revenue": 1}]}
    conversation_id, turn_id = await _seed_turn(owner, payload={
        "session_id": "projection-test", "status": "COMPLETED", "response_type": "answer",
        "question": "Revenue", "sql": artifact["sql"], "data": artifact["data"], "artifacts": [artifact],
        "tasks": [{"task_id": "task-1", "query_artifact": {
            **artifact, "sql": "SELECT c_phone FROM customer", "data": [{"c_phone": "DO-NOT-LEAK"}],
        }}],
    })
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        saved = await client.post("/api/v1/analyses", headers=headers, json={
            "conversation_id": conversation_id, "turn_id": turn_id, "title": "Revenue",
        })
        assert saved.status_code == 201
        async with get_session_factory()() as db:
            user = await db.get(User, owner)
            assert user is not None
            user.role = "Analyst"
            await db.commit()
        analysis_id = saved.json()["id"]
        responses = [
            await client.get(f"/api/v1/conversations/{conversation_id}", headers=headers),
            await client.get("/api/v1/query-history", headers=headers),
            await client.get(f"/api/v1/analyses/{analysis_id}", headers=headers),
            await client.get(f"/api/v1/analyses/{analysis_id}/export", headers=headers, params={"format": "csv"}),
            await client.post("/api/v1/query/ask", headers=headers, json={
                "session_id": conversation_id, "turn_id": turn_id, "question": "Revenue",
            }),
        ]
    assert [response.status_code for response in responses] == [200, 200, 200, 403, 200]
    assert responses[2].json()["restricted"] is True
    assert responses[4].json()["response_type"] == "blocked"
    assert all("DO-NOT-LEAK" not in response.text for response in responses)


@pytest.mark.asyncio
async def test_concurrent_save_recovers_after_unique_conflict(api_db: None, api_headers) -> None:
    from src.api.routes.analyses import create_saved_analysis
    from src.database.session import get_session_factory
    from src.models.rbac import UserContext, UserRole
    from src.models.saved_analysis_schemas import SavedAnalysisCreateRequest

    headers = await api_headers()
    conversation_id, turn_id = await _seed_turn(_user_id(headers))
    request = SavedAnalysisCreateRequest(
        conversation_id=conversation_id, turn_id=turn_id, title="Revenue analysis"
    )
    user = UserContext(user_id=_user_id(headers), session_id="race", role=UserRole.ANALYST)
    async with get_session_factory()() as db:
        winner = await create_saved_analysis(request, user, db)
    async with get_session_factory()() as db:
        scalar = db.scalar
        calls = 0

        async def miss_existing_once(*args: Any, **kwargs: Any) -> Any:
            nonlocal calls
            calls += 1
            return None if calls == 3 else await scalar(*args, **kwargs)

        db.scalar = miss_existing_once  # Simulate a precheck racing the winning commit.
        recovered = await create_saved_analysis(request, user, db)
    assert recovered.id == winner.id
    assert recovered.snapshot == winner.snapshot


@pytest.mark.asyncio
async def test_saved_source_title_never_exposes_a_different_turn(api_db: None, api_headers) -> None:
    from src.agents.analytics.query_budget import sha256_sql
    from src.database.models import SavedAnalysis, User
    from src.database.session import get_session_factory

    headers = await api_headers("Admin")
    owner = _user_id(headers)
    conversation_id, turn_id = await _seed_turn(
        owner, title="DO-NOT-LEAK-OTHER-TURN", payload={
            "status": "COMPLETED", "response_type": "answer", "question": "Revenue",
            "sql": "SELECT 1 AS revenue", "data": [{"revenue": 1}],
            "artifacts": [{"task_id": "task-1", "attempt_id": "attempt-1", "status": "SUCCESS",
                           "sql": "SELECT 1 AS revenue", "columns": ["revenue"], "data": [{"revenue": 1}]}],
            "response_package": {"artifacts": [{"type": "table", "task_id": "task-1",
                "columns": ["revenue"], "rows": [{"revenue": 1}]}]},
            "verification": {"artifact_lineage": [{"task_id": "task-1", "attempt_id": "attempt-1",
                "artifact_key": "task-1:attempt-1", "lineage_valid": True, "status": "SUCCESS",
                "sql_hash": sha256_sql("SELECT 1 AS revenue")}]},
        },
    )
    request = {"conversation_id": conversation_id, "turn_id": turn_id, "title": "Safe report"}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        created = await client.post("/api/v1/analyses", headers=headers, json=request)
        assert created.status_code == 201
        analysis_id = created.json()["id"]
        async with get_session_factory()() as db:
            user = await db.get(User, owner)
            assert user is not None
            user.role = "Analyst"
            record = await db.get(SavedAnalysis, analysis_id)
            assert record is not None
            record.snapshot_json = {**record.snapshot_json, "source_title": "DO-NOT-LEAK-OTHER-TURN"}
            await db.commit()
        detail = await client.get(f"/api/v1/analyses/{analysis_id}", headers=headers)
        patched = await client.patch(f"/api/v1/analyses/{analysis_id}", headers=headers, json={"pinned": True})
        assert detail.json()["restricted"] is False
        assert detail.json()["export_artifacts"]
        export = await client.get(f"/api/v1/analyses/{analysis_id}/export", headers=headers, params={
            "format": "csv", "artifact_key": "task-1:attempt-1"
        })
        assert export.status_code == 200
        assert "DO-NOT-LEAK" not in detail.text + patched.text + export.text
        assert "Safe report" in export.text
        await client.delete(f"/api/v1/analyses/{analysis_id}", headers=headers)
        recreated = await client.post("/api/v1/analyses", headers=headers, json=request)
        assert recreated.status_code == 201
        assert "DO-NOT-LEAK" not in recreated.text
        await client.delete(f"/api/v1/conversations/{conversation_id}", headers=headers)
        after_delete = await client.get(f"/api/v1/analyses/{recreated.json()['id']}", headers=headers)
        assert "DO-NOT-LEAK" not in after_delete.text


def test_saved_analysis_scope_summary_keeps_comparison_and_source() -> None:
    from src.api.routes.analyses import _scope_summary

    summary = _scope_summary({
        "metrics": [{"metric_id": "net_revenue"}],
        "period": {"start": "1996-01-01", "end_exclusive": "1997-01-01"},
        "baseline": {"start": "1995-01-01", "end_exclusive": "1996-01-01"},
        "date_role": "order_date",
        "dimensions": ["customer_region"],
        "sample_floor": {"metric_or_column": "order_count", "operator": "gte", "min_count": 10},
        "source_id": "duckdb:source",
        "source_snapshot": "sha256:snapshot",
    })
    assert "Period: 1996-01-01 to 1997-01-01 (end exclusive)" in summary
    assert "Baseline: 1995-01-01 to 1996-01-01 (end exclusive)" in summary
    assert "Date role: order_date" in summary
    assert "Sample floor: order_count gte 10" in summary
    assert "Source: duckdb:source" in summary
    assert "Snapshot: sha256:snapshot" in summary
    for label in ("Baseline:", "Date role:", "Sample floor:", "Source:", "Snapshot:"):
        assert summary.count(label) == 1


@pytest.mark.asyncio
async def test_analysis_rerun_reference_is_owned_current_and_idempotent(
    api_db: None,
    api_headers,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.agents.analytics.intent import build_default_resolver_catalog
    from src.api.routes import query as query_route
    from src.database.models import Conversation
    from src.database.session import get_session_factory
    from src.models.analysis import AnalysisContext, ResolvedMetricRef, ResolvedPeriod
    from src.utils.db_connector import get_current_source_identity

    owner_headers = await api_headers()
    other_headers = await api_headers()
    owner_id = _user_id(owner_headers)
    source_identity = get_current_source_identity()
    catalog = build_default_resolver_catalog()
    metric_version = catalog.metrics["net_revenue"].version
    context = AnalysisContext(
        context_id="ctx_saved_revenue",
        context_hash="saved-revenue-hash",
        original_question="Net revenue by region in 1995",
        metrics=[
            ResolvedMetricRef(
                metric_id="net_revenue",
                version=metric_version,
                definition_source="catalog",
                label="Net revenue",
                unit_kind="currency",
                display_unit="USD",
            )
        ],
        period=ResolvedPeriod(
            kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"
        ),
        date_role="order_date",
        source_id=source_identity.source_id,
        source_snapshot=source_identity.snapshot_fingerprint,
        source_generation=source_identity.connector_generation,
        source_trusted=source_identity.is_trusted,
        metric_catalog_versions={"net_revenue": metric_version},
    )
    payload = {
        "status": "COMPLETED",
        "response_type": "answer",
        "question": "Net revenue by region in 1995",
        "sql": "SELECT 1 AS net_revenue",
        "data": [{"net_revenue": "123.4500"}],
        "columns": ["net_revenue"],
        "analysis_context": context.model_dump(mode="json"),
    }
    source_conversation_id, source_turn_id = await _seed_turn(
        owner_id, payload=payload
    )
    new_conversation_id = f"conversation-{uuid4().hex}"
    async with get_session_factory()() as db:
        db.add(Conversation(id=new_conversation_id, user_id=owner_id, title="Rerun"))
        await db.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        saved = await client.post(
            "/api/v1/analyses",
            headers=owner_headers,
            json={
                "conversation_id": source_conversation_id,
                "turn_id": source_turn_id,
                "title": "Saved revenue",
            },
        )

    captured: list[dict[str, Any]] = []

    async def fake_supervisor(**kwargs):
        state = kwargs["scope_state"]
        captured.append(
            {
                "reference_analysis_id": state.reference_analysis_id,
                "context_hash": state.reference_analysis_context.context_hash,
                "requested_reference_turn_id": kwargs["requested_reference_turn_id"],
            }
        )
        return {
            "status": "ERROR",
            "question": kwargs["question"],
            "session_id": kwargs["session_id"],
            "error": "test stopped before analytics dispatch",
        }

    monkeypatch.setattr(query_route, "arun_supervisor", fake_supervisor)
    turn_id = str(uuid4())
    request = {
        "question": "Change the period to 1996",
        "session_id": new_conversation_id,
        "turn_id": turn_id,
        "reference_analysis_id": saved.json()["id"],
    }
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/api/v1/query/ask", headers=owner_headers, json=request)
        replay = await client.post("/api/v1/query/ask", headers=owner_headers, json=request)
        conflicting = await client.post(
            "/api/v1/query/ask",
            headers=owner_headers,
            json={**request, "reference_analysis_id": "sa_other_analysis"},
        )
        foreign_owner = await client.post(
            "/api/v1/query/ask",
            headers=other_headers,
            json={**request, "session_id": f"other-{uuid4().hex}"},
        )

    assert saved.status_code == 201
    assert response.status_code == 200
    assert response.json()["status"] == "ERROR"
    assert response.json()["turn_id"] == turn_id
    assert replay.status_code == 200
    assert replay.json()["turn_id"] == turn_id
    assert conflicting.status_code == 409
    assert conflicting.json()["detail"]["code"] == "TURN_ID_CONFLICT"
    assert foreign_owner.status_code in {403, 404}
    assert captured == [
        {
            "reference_analysis_id": saved.json()["id"],
            "context_hash": context.context_hash,
            "requested_reference_turn_id": None,
        }
    ]


@pytest.mark.asyncio
async def test_analysis_rerun_rejects_mixed_references_and_stale_source_before_dispatch(
    api_db: None,
    api_headers,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.agents.analytics.intent import build_default_resolver_catalog
    from src.api.routes import query as query_route
    from src.database.models import Conversation
    from src.database.session import get_session_factory
    from src.models.analysis import AnalysisContext, ResolvedMetricRef, ResolvedPeriod
    from src.utils.db_connector import get_current_source_identity

    headers = await api_headers()
    owner_id = _user_id(headers)
    source_identity = get_current_source_identity()
    metric_version = build_default_resolver_catalog().metrics["net_revenue"].version
    context = AnalysisContext(
        context_id="ctx_stale_source",
        context_hash="stale-source-hash",
        original_question="Net revenue in 1995",
        metrics=[
            ResolvedMetricRef(
                metric_id="net_revenue",
                version=metric_version,
                definition_source="catalog",
                label="Net revenue",
            )
        ],
        period=ResolvedPeriod(kind="range", start="1995-01-01", end_exclusive="1996-01-01"),
        source_id=source_identity.source_id,
        source_snapshot=source_identity.snapshot_fingerprint,
        source_generation=source_identity.connector_generation,
        metric_catalog_versions={"net_revenue": metric_version},
    )
    payload = {
        "status": "COMPLETED",
        "response_type": "answer",
        "question": "Net revenue in 1995",
        "sql": "SELECT 1 AS net_revenue",
        "data": [{"net_revenue": "123.45"}],
        "analysis_context": context.model_dump(mode="json"),
    }
    source_conversation_id, source_turn_id = await _seed_turn(owner_id, payload=payload)
    new_conversation_id = f"conversation-{uuid4().hex}"
    async with get_session_factory()() as db:
        db.add(Conversation(id=new_conversation_id, user_id=owner_id, title="Rerun"))
        await db.commit()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        saved = await client.post(
            "/api/v1/analyses",
            headers=headers,
            json={
                "conversation_id": source_conversation_id,
                "turn_id": source_turn_id,
                "title": "Saved revenue",
            },
        )

    calls = 0

    async def should_not_run(**_kwargs):
        nonlocal calls
        calls += 1
        raise AssertionError("Stale analysis reference reached the supervisor")

    monkeypatch.setattr(query_route, "arun_supervisor", should_not_run)
    request = {
        "question": "Change the period to 1996",
        "session_id": new_conversation_id,
        "turn_id": str(uuid4()),
        "reference_analysis_id": saved.json()["id"],
    }
    stale_identity = source_identity.model_copy(
        update={"snapshot_fingerprint": "different-snapshot"}
    )
    monkeypatch.setattr(query_route, "get_current_source_identity", lambda: stale_identity)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        mixed = await client.post(
            "/api/v1/query/ask",
            headers=headers,
            json={**request, "reference_turn_id": str(uuid4())},
        )
        stale = await client.post("/api/v1/query/ask", headers=headers, json=request)
        catalog_stale_identity = source_identity.model_copy(
            update={
                "metric_catalog_versions": {
                    "net_revenue": f"{metric_version}-changed"
                }
            }
        )
        monkeypatch.setattr(
            query_route,
            "get_current_source_identity",
            lambda: catalog_stale_identity,
        )
        catalog_stale = await client.post(
            "/api/v1/query/ask",
            headers=headers,
            json={**request, "turn_id": str(uuid4())},
        )

    assert saved.status_code == 201
    assert mixed.status_code == 422
    assert stale.status_code == 409
    assert stale.json()["detail"]["code"] == "ANALYSIS_SOURCE_STALE"
    assert catalog_stale.status_code == 409
    assert catalog_stale.json()["detail"]["code"] == "ANALYSIS_SOURCE_STALE"
    assert calls == 0
