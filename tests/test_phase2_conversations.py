"""TDD Test Suite cho Giai đoạn 2: LangGraph Memory & Conversation Management.

Bao gồm:
1. Kiểm tra tính bền vững của SqliteSaver (Checkpoint tồn tại qua các instance khác nhau).
2. Kiểm tra API CRUD Conversations (/api/v1/conversations).
3. Kiểm tra bảo vệ quyền sở hữu cuộc trò chuyện giữa các User (Isolation).
4. Kiểm tra Hook tự động lưu câu hỏi và câu trả lời vào bảng Messages sau khi gọi /api/v1/query/ask.
"""

import sqlite3
import uuid
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient
from langgraph.checkpoint.sqlite import SqliteSaver

from src.api.main import app
from src.database import init_db
from src.services.auth_service import create_access_token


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
async def test_conversations_crud_api():
    """Kiểm tra đầy đủ vòng đời CRUD của API /api/v1/conversations."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token = create_access_token(
            user_id="analyst_alex",
            email="analyst@enterprise.ai",
            role="Analyst",
        )
        headers = {"Authorization": f"Bearer {token}"}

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
async def test_conversation_ownership_isolation():
    """Kiểm tra User B không thể truy cập hoặc thao tác trên cuộc trò chuyện của User A."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        token_a = create_access_token(
            user_id="user_a_id",
            email="usera@enterprise.ai",
            role="Analyst",
        )
        token_b = create_access_token(
            user_id="user_b_id",
            email="userb@enterprise.ai",
            role="Analyst",
        )

        # User A tạo cuộc trò chuyện
        res_create = await client.post(
            "/api/v1/conversations",
            json={"title": "Bí mật kinh doanh của User A"},
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert res_create.status_code == 201
        conv_id = res_create.json()["id"]

        # User B cố gắng đọc cuộc trò chuyện của User A -> Phải trả về 404
        res_read_b = await client.get(
            f"/api/v1/conversations/{conv_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert res_read_b.status_code == 404

        # User B cố gắng đổi tên cuộc trò chuyện của User A -> Phải trả về 404
        res_patch_b = await client.patch(
            f"/api/v1/conversations/{conv_id}",
            json={"title": "Hacked title"},
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert res_patch_b.status_code == 404

        # User B cố gắng xóa cuộc trò chuyện của User A -> Phải trả về 404
        res_del_b = await client.delete(
            f"/api/v1/conversations/{conv_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert res_del_b.status_code == 404


@pytest.mark.asyncio
async def test_auto_record_query_to_conversation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Kiểm tra luồng gọi /api/v1/query/ask tự động lưu Conversation và Messages vào database."""
    monkeypatch.setattr(
        "src.api.routes.query.arun_supervisor",
        AsyncMock(return_value={"status": "COMPLETED", "final_answer": "Kết quả thử."}),
    )
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        user_id = f"analyst_{uuid.uuid4().hex[:6]}"
        token = create_access_token(
            user_id=user_id,
            email=f"{user_id}@enterprise.ai",
            role="Analyst",
        )
        headers = {"Authorization": f"Bearer {token}"}
        session_id = f"sess_test_{uuid.uuid4().hex[:8]}"

        # Gửi câu hỏi qua /ask
        question_text = "Câu hỏi test tự động lưu lịch sử hội thoại"
        res_ask = await client.post(
            "/api/v1/query/ask",
            json={
                "question": question_text,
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
