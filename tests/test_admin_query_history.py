import uuid
from datetime import UTC, datetime

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.main import app
from src.database.models import User


async def _create_account(
    db: AsyncSession, name: str, role: str = "Analyst"
) -> tuple[User, dict[str, str]]:
    from src.services.auth_service import create_access_token

    user = User(
        email=f"{name.lower().replace(' ', '.')}@example.com",
        full_name=name,
        role=role,
        hashed_password="unused-test-password",
    )
    db.add(user)
    await db.flush()
    return user, {
        "Authorization": f"Bearer {create_access_token(user.id, user.email, role)}"
    }


async def _add_chat_run(
    db: AsyncSession, user_id: str, question: str, timestamp: datetime, run_id: str
) -> tuple[str, str]:
    from src.database.models import Conversation, Message

    conversation_id = f"conversation-{run_id}"
    turn_id = str(uuid.uuid4())
    db.add(Conversation(id=conversation_id, user_id=user_id, title="Test"))
    db.add_all(
        [
            Message(
                id=f"question-{run_id}",
                conversation_id=conversation_id,
                sender="user",
                turn_id=turn_id,
                content=question,
                created_at=timestamp,
            ),
            Message(
                id=f"answer-{run_id}",
                conversation_id=conversation_id,
                sender="assistant",
                turn_id=turn_id,
                content="Completed",
                status="COMPLETED",
                metadata_json={
                    "question": question,
                    "sql": f"SELECT '{run_id}'",
                    "status": "SUCCESS",
                    "row_count": 4,
                    "execution_time_ms": 12.5,
                    "token_usage": {"private": "must not be serialized"},
                },
                created_at=timestamp,
            ),
        ]
    )
    return conversation_id, turn_id


async def _add_sql_run(
    db: AsyncSession,
    user_id: str,
    timestamp: datetime,
    run_id: str,
    status: str = "SUCCESS",
) -> None:
    from src.database.models import SQLRun

    db.add(
        SQLRun(
            id=run_id,
            user_id=user_id,
            request_id=str(uuid.uuid4()),
            submitted_sql="SELECT 1",
            sql="SELECT 1",
            status=status,
            result_json=[{"secret_result": "must not be serialized"}],
            row_count=2,
            execution_time_ms=5.0,
            created_at=timestamp,
        )
    )


@pytest.mark.asyncio
async def test_admin_query_history_requires_admin_and_authentication(
    api_db: None,
) -> None:
    from src.database.session import get_session_factory

    async with get_session_factory()() as db:
        _, analyst_headers = await _create_account(db, "Analyst", "Analyst")
        _, admin_headers = await _create_account(db, "Admin", "Admin")
        await db.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        assert (await client.get("/api/v1/admin/query-history")).status_code == 401
        analyst_response = await client.get(
            "/api/v1/admin/query-history", headers=analyst_headers
        )
        assert analyst_response.status_code == 403
        admin_response = await client.get(
            "/api/v1/admin/query-history", headers=admin_headers
        )
        assert admin_response.status_code == 200
        assert admin_response.json()["items"] == []


@pytest.mark.asyncio
async def test_admin_query_history_combines_users_sources_and_excludes_result_data(
    api_db: None,
) -> None:
    from src.database.session import get_session_factory

    executed_at = datetime(2025, 2, 3, 10, 30, tzinfo=UTC)
    async with get_session_factory()() as db:
        admin, admin_headers = await _create_account(db, "Taylor Admin", "Admin")
        analyst, _ = await _create_account(db, "Morgan Analyst")
        await _add_chat_run(
            db, admin.id, "Revenue by region", executed_at, "admin-chat"
        )
        await _add_sql_run(db, analyst.id, executed_at, "analyst-sql")
        await db.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(
            "/api/v1/admin/query-history", headers=admin_headers
        )
        first_page = await client.get(
            "/api/v1/admin/query-history",
            headers=admin_headers,
            params={"limit": 1, "offset": 0},
        )
        second_page = await client.get(
            "/api/v1/admin/query-history",
            headers=admin_headers,
            params={"limit": 1, "offset": 1},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 2
    assert {item["source"] for item in payload["items"]} == {"chat", "sql"}
    assert {item["actor_email"] for item in payload["items"]} == {
        "taylor.admin@example.com",
        "morgan.analyst@example.com",
    }
    assert [item["id"] for item in payload["items"]] == sorted(
        (item["id"] for item in payload["items"]), reverse=True
    )
    first = first_page.json()
    second = second_page.json()
    assert first["total"] == second["total"] == 2
    assert first["counts"] == second["counts"]
    assert first["items"][0]["id"] != second["items"][0]["id"]
    assert [first["items"][0]["id"], second["items"][0]["id"]] == [
        item["id"] for item in payload["items"]
    ]
    assert all(
        "result_json" not in item and "token_usage" not in item
        for item in payload["items"]
    )
    assert "secret_result" not in str(payload)
    assert "must not be serialized" not in str(payload)


@pytest.mark.asyncio
async def test_admin_query_history_filters_before_pagination_and_uses_exclusive_end(
    api_db: None,
) -> None:
    from src.database.session import get_session_factory

    day_start = datetime(2025, 4, 2, tzinfo=UTC)
    day_end = datetime(2025, 4, 3, tzinfo=UTC)
    async with get_session_factory()() as db:
        _, admin_headers = await _create_account(db, "History Admin", "Admin")
        analyst, _ = await _create_account(db, "Filtered Analyst")
        await _add_chat_run(db, analyst.id, "April revenue", day_start, "chat-at-start")
        await _add_sql_run(
            db, analyst.id, day_start, "sql-at-start", status="BLOCKED_RBAC"
        )
        await _add_chat_run(db, analyst.id, "May revenue", day_end, "chat-at-end")
        await db.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(
            "/api/v1/admin/query-history",
            headers=admin_headers,
            params={
                "actor": "filtered analyst",
                "q": "April revenue",
                "source": "chat",
                "status": "SUCCESS",
                "from_ts": day_start.isoformat(),
                "to_ts": day_end.isoformat(),
                "limit": 1,
            },
        )
        date_only = await client.get(
            "/api/v1/admin/query-history",
            headers=admin_headers,
            params={
                "actor": "filtered analyst",
                "from_ts": day_start.isoformat(),
                "to_ts": day_end.isoformat(),
                "limit": 1,
            },
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert len(payload["items"]) == 1
    assert payload["items"][0]["question"] == "April revenue"
    assert payload["counts"] == {
        "SUCCESS": 1,
        "PARTIAL": 0,
        "BLOCKED": 0,
        "ERROR": 0,
        "PENDING": 0,
    }
    assert date_only.status_code == 200
    assert date_only.json()["total"] == 2
    assert len(date_only.json()["items"]) == 1
    assert date_only.json()["counts"]["BLOCKED"] == 1
    assert date_only.json()["counts"]["SUCCESS"] == 1


@pytest.mark.asyncio
async def test_admin_query_history_deduplicates_legacy_messages_in_same_turn(
    api_db: None,
) -> None:
    from sqlalchemy import text

    from src.database.models import Message
    from src.database.session import get_session_factory

    timestamp = datetime(2025, 5, 2, 12, tzinfo=UTC)
    async with get_session_factory()() as db:
        admin, admin_headers = await _create_account(db, "Turn Admin", "Admin")
        conversation_id, turn_id = await _add_chat_run(
            db, admin.id, "one query turn", timestamp, "duplicate-turn"
        )
        await db.execute(
            text("DROP INDEX IF EXISTS uq_messages_conversation_turn_sender")
        )
        db.add(
            Message(
                id="assistant-duplicate",
                conversation_id=conversation_id,
                sender="assistant",
                turn_id=turn_id,
                content="Updated answer",
                status="COMPLETED",
                metadata_json={
                    "question": "one query turn",
                    "sql": "SELECT 2",
                    "status": "SUCCESS",
                },
                created_at=timestamp.replace(minute=timestamp.minute + 1),
            )
        )
        await db.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(
            "/api/v1/admin/query-history", headers=admin_headers
        )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["sql"] == "SELECT 2"


@pytest.mark.asyncio
async def test_personal_query_history_stays_user_scoped_for_admin(
    api_db: None,
) -> None:
    from src.database.session import get_session_factory

    now = datetime(2025, 6, 1, 12, tzinfo=UTC)
    async with get_session_factory()() as db:
        admin, admin_headers = await _create_account(db, "Personal Admin", "Admin")
        analyst, analyst_headers = await _create_account(db, "Other Analyst")
        await _add_chat_run(db, admin.id, "Admin only question", now, "admin-own")
        await _add_chat_run(
            db, analyst.id, "Other account question", now, "analyst-own"
        )
        await db.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/api/v1/query-history", headers=admin_headers)
        analyst_response = await client.get(
            "/api/v1/query-history", headers=analyst_headers
        )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["question"] == "Admin only question"
    assert analyst_response.status_code == 200
    assert analyst_response.json()["total"] == 1
    assert analyst_response.json()["items"][0]["question"] == "Other account question"
