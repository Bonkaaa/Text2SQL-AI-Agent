"""Account, notification and DuckDB dictionary endpoints."""

import uuid
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import inspect

from src.api.conversation_turns import save_response
from src.api.main import app
from src.api.routes import auth as auth_routes
from src.database import session
from src.database.models import Conversation, Message, User
from src.database.session import get_session_factory, hash_password
from src.models.api_schemas import QueryResponse, TraceEvent
from src.services.auth_service import create_access_token
from src.utils.db_connector import DuckDBConnector
from src.utils.tpch_seeder import TPCH_TABLES, seed_tpch_data


@pytest.mark.asyncio
async def test_profile_and_password_changes(api_db, monkeypatch):
    email = f"{uuid.uuid4().hex}@example.com"
    async with get_session_factory()() as db:
        user = User(
            email=email,
            full_name="Before",
            role="Analyst",
            hashed_password=hash_password("current-pass"),
        )
        db.add(user)
        await db.commit()
        token = create_access_token(user.id, email, user.role)
    headers = {"Authorization": f"Bearer {token}"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        updated = await client.patch(
            "/api/v1/auth/me", headers=headers, json={"full_name": "  New Name  "}
        )
        assert updated.status_code == 200
        assert updated.json()["full_name"] == "New Name"
        assert updated.json()["theme"] == "light"
        changed_theme = await client.patch(
            "/api/v1/auth/me", headers=headers, json={"theme": "dark"}
        )
        assert changed_theme.status_code == 200
        assert changed_theme.json()["theme"] == "dark"
        assert (await client.get("/api/v1/auth/me", headers=headers)).json()["theme"] == "dark"

        wrong_password = await client.post(
            "/api/v1/auth/me/password",
            headers=headers,
            json={"current_password": "wrong-pass", "new_password": "updated-pass"},
        )
        assert wrong_password.status_code == 400

        changed = await client.post(
            "/api/v1/auth/me/password",
            headers=headers,
            json={"current_password": "current-pass", "new_password": "updated-pass"},
        )
        assert changed.status_code == 204
        assert (await client.get("/api/v1/auth/me", headers=headers)).status_code == 401
        assert (
            await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": "current-pass"},
            )
        ).status_code == 401

        login = await client.post(
            "/api/v1/auth/login", json={"email": email, "password": "updated-pass"}
        )
        assert login.status_code == 200
        new_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        assert (await client.get("/api/v1/auth/me", headers=new_headers)).json()["full_name"] == "New Name"
        monkeypatch.setattr(auth_routes, "is_demo_user", lambda user_id: user_id == user.id)
        demo_theme = await client.patch(
            "/api/v1/auth/me", headers=new_headers, json={"theme": "system"}
        )
        assert demo_theme.status_code == 200
        assert demo_theme.json()["theme"] == "system"
        assert (
            await client.patch(
                "/api/v1/auth/me", headers=new_headers, json={"full_name": "Blocked"}
            )
        ).status_code == 403
        assert (
            await client.post(
                "/api/v1/auth/me/password",
                headers=new_headers,
                json={"current_password": "updated-pass", "new_password": "another-pass"},
            )
        ).status_code == 403
        kinds = (await client.get("/api/v1/notifications", headers=new_headers)).json()
        assert {item["kind"] for item in kinds["items"]} == {
            "PROFILE_UPDATED",
            "PASSWORD_CHANGED",
        }


@pytest.mark.asyncio
async def test_warehouse_status_and_reconnect_are_available_to_signed_in_users(api_headers, monkeypatch):
    from src.api.routes import warehouse as warehouse_routes

    monkeypatch.setattr(warehouse_routes, "check_duckdb_connection", lambda: True)
    monkeypatch.setattr(warehouse_routes, "reconnect_duckdb_connector", lambda: False)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for role in ("Analyst", "BusinessUser", "Admin"):
            headers = await api_headers(role)
            status_response = await client.get("/api/v1/warehouse/status", headers=headers)
            assert status_response.status_code == 200
            assert status_response.json()["status"] == "connected"
            reconnect_response = await client.post("/api/v1/warehouse/reconnect", headers=headers)
            assert reconnect_response.status_code == 200
            assert reconnect_response.json()["status"] == "disconnected"


@pytest.mark.asyncio
async def test_turn_trace_is_scoped_to_conversation_owner(api_headers, api_db):
    owner_headers = await api_headers("Analyst")
    other_headers = await api_headers("Analyst")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        conversation = await client.post(
            "/api/v1/conversations", headers=owner_headers, json={"title": "Trace"}
        )
        conversation_id = conversation.json()["id"]
        turn_id = uuid4()
        event = TraceEvent(
            event_id=1,
            stage="analysis_task",
            status="completed",
            message="Task đã hoàn tất.",
            task_id="task_1",
            task_description="Tính doanh thu",
            created_at="2026-11-18T00:00:00+00:00",
            terminal=True,
        )
        async with get_session_factory()() as db:
            conversation_row = await db.get(Conversation, conversation_id)
            assistant = Message(
                conversation_id=conversation_id,
                turn_id=str(turn_id),
                sender="assistant",
                content="Hoàn tất",
                status="COMPLETED",
            )
            db.add(assistant)
            await db.flush()
            save_response(
                db,
                conversation_row,
                assistant,
                QueryResponse(
                    session_id=conversation_id,
                    turn_id=turn_id,
                    question="Tính doanh thu",
                    status="COMPLETED",
                    sql="SELECT 1 AS revenue",
                    trace_events=[event],
                ),
            )
            await db.commit()

        path = f"/api/v1/conversations/{conversation_id}/turns/{turn_id}/trace"
        own_trace = await client.get(path, headers=owner_headers)
        assert own_trace.status_code == 200
        assert own_trace.headers["content-type"].startswith("text/event-stream")
        assert '"task_description":"Tính doanh thu"' in own_trace.text
        assert (await client.get(path, headers=other_headers)).status_code == 404


@pytest.mark.asyncio
async def test_notifications_are_private_and_mark_read(api_headers):
    owner_headers = await api_headers("Analyst")
    other_headers = await api_headers("Analyst")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        conversation = await client.post(
            "/api/v1/conversations", headers=owner_headers, json={"title": "Inbox"}
        )
        conversation_id = conversation.json()["id"]
        assert (await client.get("/api/v1/notifications", headers=owner_headers)).json()["items"] == []

        async with get_session_factory()() as db:
            conversation_row = await db.get(Conversation, conversation_id)
            turn_id = uuid4()
            message = Message(
                conversation_id=conversation_id,
                sender="assistant",
                turn_id=str(turn_id),
                content="",
                status="RUNNING",
            )
            db.add(message)
            await db.flush()
            response = QueryResponse(
                session_id=conversation_id,
                turn_id=turn_id,
                status="SUCCESS",
                question="Test query",
                final_answer="Ready",
            )
            save_response(db, conversation_row, message, response)
            save_response(db, conversation_row, message, response)
            await db.commit()

        inbox = await client.get("/api/v1/notifications", headers=owner_headers)
        assert inbox.status_code == 200
        assert inbox.json()["unread"] == 1
        item = inbox.json()["items"][0]
        assert item["conversation_id"] == conversation_id
        assert (await client.get("/api/v1/notifications", headers=other_headers)).json() == {
            "items": [],
            "unread": 0,
        }

        marked = await client.patch(
            "/api/v1/notifications/read",
            headers=owner_headers,
            json={"through_id": item["id"]},
        )
        assert marked.status_code == 204
        assert (await client.get("/api/v1/notifications", headers=owner_headers)).json()["unread"] == 0


@pytest.mark.asyncio
async def test_data_dictionary_uses_live_duckdb_schema(api_headers, monkeypatch):
    from src.api.routes import data_dictionary

    connection = seed_tpch_data(db_path=":memory:", scale_factor=0.01)
    monkeypatch.setattr(
        data_dictionary,
        "get_duckdb_connector",
        lambda: DuckDBConnector(connection=connection),
    )
    analyst = await api_headers("Analyst")
    admin = await api_headers("Admin")
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/v1/data-dictionary", headers=analyst)
            assert response.status_code == 200
            schema = response.json()
            assert set(schema) == set(TPCH_TABLES)
            assert next(col for col in schema["orders"] if col["name"] == "o_orderdate")["type"] == "DATE"
            assert next(col for col in schema["customer"] if col["name"] == "c_phone")["restricted"]

            admin_schema = (await client.get("/api/v1/data-dictionary", headers=admin)).json()
            assert not next(col for col in admin_schema["customer"] if col["name"] == "c_phone")["restricted"]
    finally:
        connection.close()


@pytest.mark.asyncio
async def test_existing_user_table_is_upgraded_idempotently(tmp_path, monkeypatch):
    from src.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(
        settings,
        "database_url",
        f"sqlite+aiosqlite:///{(tmp_path / 'legacy.db').as_posix()}",
    )
    monkeypatch.setattr(settings, "enable_demo_auth", False)
    monkeypatch.setattr(session, "_async_engine", None)
    monkeypatch.setattr(session, "_async_session_factory", None)
    engine = session.get_engine()
    async with engine.begin() as conn:
        await conn.exec_driver_sql(
            "CREATE TABLE users (id VARCHAR(64) PRIMARY KEY, email VARCHAR(255) NOT NULL UNIQUE, "
            "hashed_password VARCHAR(255) NOT NULL, full_name VARCHAR(255) NOT NULL, "
            "role VARCHAR(50) NOT NULL DEFAULT 'Analyst', is_active BOOLEAN NOT NULL DEFAULT 1, "
            "created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL)"
        )

    await session.init_db()
    await session.init_db()
    async with engine.connect() as conn:
        columns = await conn.run_sync(lambda sync_conn: inspect(sync_conn).get_columns("users"))
    password_version = next(column for column in columns if column["name"] == "password_version")
    assert password_version["nullable"] is False
    await engine.dispose()
    monkeypatch.setattr(session, "_async_engine", None)
    monkeypatch.setattr(session, "_async_session_factory", None)
