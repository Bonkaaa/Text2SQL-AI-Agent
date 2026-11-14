"""TDD Test Suite cho Giai đoạn 2: LangGraph Memory & Conversation Management.

Bao gồm:
1. Kiểm tra tính bền vững của SqliteSaver (Checkpoint tồn tại qua các instance khác nhau).
2. Kiểm tra API CRUD Conversations (/api/v1/conversations).
3. Kiểm tra bảo vệ quyền sở hữu cuộc trò chuyện giữa các User (Isolation).
4. Kiểm tra Hook tự động lưu câu hỏi và câu trả lời vào bảng Messages sau khi gọi /api/v1/query/ask.
"""

import asyncio
import json
import sqlite3
import subprocess
import sys
import uuid
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient
from langgraph.checkpoint.sqlite import SqliteSaver

from src.api.main import app
from src.database import init_db


@pytest.fixture(autouse=True)
async def setup_test_db():
    """Khởi tạo database trước mỗi test."""
    await init_db()


def test_sqlite_checkpointer_persistence(tmp_path):
    """Kiểm tra SqliteSaver lưu và nạp lại trạng thái bền vững từ file đĩa."""
    db_file = str(tmp_path / "test_checkpoints.sqlite")

    # Instance 1: Ghi checkpoint
    conn1 = sqlite3.connect(db_file, check_same_thread=False)
    saver1 = SqliteSaver(conn1)
    saver1.setup()

    config = {"configurable": {"thread_id": "thread_demo_1", "checkpoint_ns": ""}}
    checkpoint = {
        "v": 1,
        "ts": "2026-10-10T00:00:00Z",
        "id": "chk_001",
        "channel_values": {"messages": ["Xin chào", "Tôi là trợ lý AI"]},
        "channel_versions": {"messages": 1},
        "versions_seen": {},
        "pending_sends": [],
    }
    metadata = {"source": "input", "step": 1, "writes": {}, "parents": {}}

    saver1.put(config, checkpoint, metadata, {})
    conn1.close()

    # Instance 2: Kết nối file mới và đọc lại checkpoint
    conn2 = sqlite3.connect(db_file, check_same_thread=False)
    saver2 = SqliteSaver(conn2)
    recovered_tuple = saver2.get_tuple(config)

    assert recovered_tuple is not None
    assert recovered_tuple.checkpoint["channel_values"]["messages"] == [
        "Xin chào",
        "Tôi là trợ lý AI",
    ]
    conn2.close()


@pytest.mark.asyncio
async def test_conversations_crud_api(api_headers):
    """Kiểm tra đầy đủ vòng đời CRUD của API /api/v1/conversations."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = await api_headers("Analyst")

        # 1. Tạo cuộc trò chuyện mới
        conv_title = "Phân tích doanh số quý 3"
        res_create = await client.post(
            "/api/v1/conversations",
            json={"title": conv_title},
            headers=headers,
        )
        assert res_create.status_code == 201
        created_data = res_create.json()
        conv_id = created_data["id"]
        assert created_data["title"] == conv_title
        assert "created_at" in created_data

        # 2. Lấy danh sách cuộc trò chuyện
        res_list = await client.get("/api/v1/conversations", headers=headers)
        assert res_list.status_code == 200
        items = res_list.json()
        assert any(item["id"] == conv_id for item in items)

        # 3. Lấy chi tiết cuộc trò chuyện kèm messages
        res_detail = await client.get(
            f"/api/v1/conversations/{conv_id}",
            headers=headers,
        )
        assert res_detail.status_code == 200
        detail_data = res_detail.json()
        assert detail_data["id"] == conv_id
        assert detail_data["title"] == conv_title
        assert isinstance(detail_data["messages"], list)

        # 4. Đổi tên cuộc trò chuyện
        new_title = "Phân tích doanh số quý 3 (Đã cập nhật)"
        res_patch = await client.patch(
            f"/api/v1/conversations/{conv_id}",
            json={"title": new_title},
            headers=headers,
        )
        assert res_patch.status_code == 200
        assert res_patch.json()["title"] == new_title

        # 5. Xóa cuộc trò chuyện
        res_del = await client.delete(
            f"/api/v1/conversations/{conv_id}",
            headers=headers,
        )
        assert res_del.status_code == 200

        # 6. Kiểm tra không còn tồn tại
        res_get_deleted = await client.get(
            f"/api/v1/conversations/{conv_id}",
            headers=headers,
        )
        assert res_get_deleted.status_code == 404


@pytest.mark.asyncio
async def test_conversation_ownership_isolation(api_headers):
    """Kiểm tra User B không thể truy cập hoặc thao tác trên cuộc trò chuyện của User A."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers_a = await api_headers("Analyst")
        headers_b = await api_headers("Analyst")

        # User A tạo cuộc trò chuyện
        res_create = await client.post(
            "/api/v1/conversations",
            json={"title": "Bí mật kinh doanh của User A"},
            headers=headers_a,
        )
        assert res_create.status_code == 201
        conv_id = res_create.json()["id"]

        # User B cố gắng đọc cuộc trò chuyện của User A -> Phải trả về 404
        res_read_b = await client.get(
            f"/api/v1/conversations/{conv_id}",
            headers=headers_b,
        )
        assert res_read_b.status_code == 404

        # User B cố gắng đổi tên cuộc trò chuyện của User A -> Phải trả về 404
        res_patch_b = await client.patch(
            f"/api/v1/conversations/{conv_id}",
            json={"title": "Hacked title"},
            headers=headers_b,
        )
        assert res_patch_b.status_code == 404

        # User B cố gắng xóa cuộc trò chuyện của User A -> Phải trả về 404
        res_del_b = await client.delete(
            f"/api/v1/conversations/{conv_id}",
            headers=headers_b,
        )
        assert res_del_b.status_code == 404


@pytest.mark.asyncio
async def test_auto_record_query_to_conversation(
    monkeypatch: pytest.MonkeyPatch,
    api_headers,
) -> None:
    """Kiểm tra luồng gọi /api/v1/query/ask tự động lưu Conversation và Messages vào database."""
    monkeypatch.setattr(
        "src.api.routes.query.arun_supervisor",
        AsyncMock(return_value={"status": "COMPLETED", "final_answer": "Kết quả thử."}),
    )
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = await api_headers("Analyst")
        session_id = (
            await client.post("/api/v1/conversations", headers=headers, json={})
        ).json()["id"]

        # Gửi câu hỏi qua /ask
        question_text = "Câu hỏi test tự động lưu lịch sử hội thoại"
        res_ask = await client.post(
            "/api/v1/query/ask",
            json={
                "question": question_text,
                "turn_id": str(uuid.uuid4()),
                "session_id": session_id,
            },
            headers=headers,
        )
        assert res_ask.status_code == 200

        # Kiểm tra API /conversations/{session_id} đã có cuộc trò chuyện và 2 messages
        res_conv = await client.get(
            f"/api/v1/conversations/{session_id}",
            headers=headers,
        )
        assert res_conv.status_code == 200
        conv_data = res_conv.json()
        assert conv_data["id"] == session_id
        assert len(conv_data["messages"]) >= 2

        # Tin nhắn người dùng
        user_msg = conv_data["messages"][0]
        assert user_msg["sender"] == "user"
        assert user_msg["content"] == question_text

        # Tin nhắn phản hồi của Assistant
        asst_msg = conv_data["messages"][1]
        assert asst_msg["sender"] == "assistant"
        assert asst_msg["metadata_json"] is not None
        assert "status" in asst_msg["metadata_json"]


@pytest.mark.asyncio
async def test_turn_admission_delete_and_retry(
    api_headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    entered = asyncio.Event()
    release = asyncio.Event()

    async def supervisor(question: str, **_: object) -> dict:
        if question == "Đợi A":
            entered.set()
            await release.wait()
        return {"status": "COMPLETED", "final_answer": question}

    agent = AsyncMock(side_effect=supervisor)
    monkeypatch.setattr("src.api.routes.query.arun_supervisor", agent)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        create = "/api/v1/conversations"
        session_a = (await client.post(create, headers=headers, json={})).json()["id"]
        session_b = (await client.post(create, headers=headers, json={})).json()["id"]
        payload_a = {
            "session_id": session_a,
            "turn_id": str(uuid.uuid4()),
            "question": "Đợi A",
        }
        payload_b = {
            "session_id": session_b,
            "turn_id": str(uuid.uuid4()),
            "question": "Trả B",
        }
        path_a = f"{create}/{session_a}"
        ask = "/api/v1/query/ask"
        task = asyncio.create_task(client.post(ask, headers=headers, json=payload_a))
        try:
            await asyncio.wait_for(entered.wait(), 5)
            detail = await client.get(path_a, headers=headers)
            assert detail.json()["active_turn_id"] == payload_a["turn_id"]
            assert detail.json()["messages"][-1]["status"] == "RUNNING"
            for turn_id in (payload_a["turn_id"], str(uuid.uuid4())):
                busy = await client.post(
                    ask, headers=headers, json={**payload_a, "turn_id": turn_id}
                )
                assert busy.status_code == 409
            assert (await client.delete(path_a, headers=headers)).status_code == 409
            answer_b = await client.post(ask, headers=headers, json=payload_b)
            assert answer_b.json()["final_answer"] == "Trả B"
        finally:
            release.set()
            answer_a = await task
        assert answer_a.json()["final_answer"] == "Đợi A"
        assert (
            await client.post(ask, headers=headers, json=payload_a)
        ).json() == answer_a.json()
        conflict = await client.post(
            ask, headers=headers, json={**payload_a, "question": "Câu khác"}
        )
        assert conflict.json()["detail"]["code"] == "TURN_ID_CONFLICT"
        assert (await client.delete(path_a, headers=headers)).status_code == 200
        assert (
            await client.post(ask, headers=headers, json=payload_a)
        ).status_code == 404
        assert agent.await_count == 2


@pytest.mark.asyncio
async def test_recover_running_turn_and_continue_clarification(
    api_headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.config import get_settings
    from src.database.models import Message
    from src.database.session import get_session_factory

    agent = AsyncMock(
        side_effect=[
            {"status": "CLARIFICATION_REQUIRED", "clarification_question": "Năm nào?"},
            {"status": "COMPLETED", "final_answer": "Doanh thu 1995"},
        ]
    )
    monkeypatch.setattr("src.api.routes.query.arun_supervisor", agent)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        created = await client.post("/api/v1/conversations", headers=headers, json={})
        session_id = created.json()["id"]
        stale = str(uuid.uuid4())
        async with get_session_factory()() as db:
            db.add_all(
                [
                    Message(
                        conversation_id=session_id,
                        sender="user",
                        turn_id=stale,
                        content="Câu cũ",
                    ),
                    Message(
                        conversation_id=session_id,
                        sender="assistant",
                        turn_id=stale,
                        content="",
                        status="RUNNING",
                        metadata_json={"question": "Câu cũ"},
                    ),
                ]
            )
            await db.commit()
        path = f"/api/v1/conversations/{session_id}"
        restarted = await asyncio.to_thread(
            subprocess.run,
            [
                sys.executable,
                "-B",
                "-c",
                """
import asyncio
import json
import sys
from httpx import ASGITransport, AsyncClient
from src.api.main import app
from src.config import get_settings

async def recover():
    db_url, path, headers = json.load(sys.stdin)
    get_settings().database_url = db_url
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(path, headers=headers)
        response.raise_for_status()
        print(response.json()["messages"][-1]["status"])

asyncio.run(recover())
""",
            ],
            input=json.dumps([get_settings().database_url, path, headers]),
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        )
        assert restarted.stdout.strip() == "ERROR"
        detail = (await client.get(path, headers=headers)).json()
        assert detail["active_turn_id"] is None
        assert detail["messages"][-1]["status"] == "ERROR"
        ask = "/api/v1/query/ask"
        for question, expected in [
            ("Doanh thu?", "CLARIFICATION_REQUIRED"),
            ("1995", "COMPLETED"),
        ]:
            response = await client.post(
                ask,
                headers=headers,
                json={
                    "session_id": session_id,
                    "turn_id": str(uuid.uuid4()),
                    "question": question,
                },
            )
            assert response.json()["status"] == expected
        assert agent.await_args.kwargs["clarification_context"] == (
            "Doanh thu?",
            "Năm nào?",
        )


def test_conversation_schema_upgrade_is_repeatable() -> None:
    from sqlalchemy import create_engine, inspect

    from src.database.session import upgrade_conversation_schema

    with create_engine("sqlite://").begin() as conn:
        conn.exec_driver_sql(
            "CREATE TABLE conversations (id TEXT PRIMARY KEY, title TEXT)"
        )
        conn.exec_driver_sql(
            "CREATE TABLE messages (id TEXT PRIMARY KEY, conversation_id TEXT, sender TEXT)"
        )
        conn.exec_driver_sql("INSERT INTO conversations VALUES ('old', 'Tên cũ')")
        conn.exec_driver_sql(
            "INSERT INTO messages VALUES ('old_message', 'old', 'user')"
        )
        for _ in range(2):
            upgrade_conversation_schema(conn)
        assert conn.exec_driver_sql(
            "SELECT title, title_is_manual FROM conversations"
        ).one() == ("Tên cũ", None)
        assert conn.exec_driver_sql("SELECT id, turn_id FROM messages").one() == (
            "old_message",
            None,
        )
        assert inspect(conn).get_indexes("messages")[0]["unique"]


@pytest.mark.asyncio
async def test_failed_result_commit_is_visible_and_never_reexecutes(
    api_headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.ext.asyncio import AsyncSession

    from src.database.models import Message

    agent = AsyncMock(return_value={"status": "COMPLETED", "final_answer": "Đã chạy"})
    monkeypatch.setattr("src.api.routes.query.arun_supervisor", agent)
    commit = AsyncSession.commit

    async def fail_result(db: AsyncSession) -> None:
        if any(
            isinstance(row, Message) and row.status == "COMPLETED" for row in db.dirty
        ):
            raise OperationalError(
                "commit", {}, RuntimeError("simulated database outage")
            )
        await commit(db)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        created = await client.post("/api/v1/conversations", headers=headers, json={})
        payload = {
            "session_id": created.json()["id"],
            "turn_id": str(uuid.uuid4()),
            "question": "Đếm số vùng",
        }
        monkeypatch.setattr(AsyncSession, "commit", fail_result)
        url = "/api/v1/query/ask"
        result = await client.post(url, headers=headers, json=payload)
        assert result.status_code == 503
        assert result.json()["detail"]["turn_id"] == payload["turn_id"]
        monkeypatch.setattr(AsyncSession, "commit", commit)
        retry = await client.post(url, headers=headers, json=payload)
        assert retry.json()["status"] == "ERROR"
        agent.assert_awaited_once()


@pytest.mark.asyncio
async def test_conversation_pagination_stays_scoped(api_headers) -> None:
    from src.database.models import Conversation
    from src.database.session import get_session_factory

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        other = await api_headers("Analyst")
        url = "/api/v1/conversations"
        created = await client.post(
            url, headers=headers, json={"title": "Tên thủ công"}
        )
        private = await client.post(url, headers=other, json={})
        async with get_session_factory()() as db:
            first = await db.get(Conversation, created.json()["id"])
            db.add_all(
                [
                    Conversation(user_id=first.user_id, title=f"Hội thoại {i}")
                    for i in range(50)
                ]
            )
            await db.commit()
        page_one = (await client.get(url, headers=headers)).json()
        page_two = (
            await client.get(url, params={"offset": 50}, headers=headers)
        ).json()
        ids = {item["id"] for item in page_one + page_two}
        assert (len(page_one), len(page_two), len(ids)) == (50, 1, 51)
        assert private.json()["id"] not in ids
        assert (
            await client.get(url, params={"limit": 101}, headers=headers)
        ).status_code == 422
