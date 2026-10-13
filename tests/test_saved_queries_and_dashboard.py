"""Unit & Integration tests cho Router /saved-queries và /dashboard/stats (Phase 3)."""

import pytest
from httpx import ASGITransport, AsyncClient

from src.api.main import app
from src.database.models import AuditLog, PendingApprovalRecord
from src.database.session import get_session_factory
from src.services.auth_service import create_access_token


@pytest.fixture
def analyst_token() -> str:
    """Tạo JWT token cho Analyst Alex."""
    return create_access_token(
        user_id="analyst_alex",
        email="analyst@enterprise.ai",
        role="Analyst",
    )


@pytest.fixture
def admin_token() -> str:
    """Tạo JWT token cho Admin Sarah."""
    return create_access_token(
        user_id="admin_lead",
        email="admin@enterprise.ai",
        role="Admin",
    )


@pytest.mark.asyncio
async def test_saved_queries_crud(analyst_token: str):
    """Kiểm tra toàn bộ luồng CRUD cho /saved-queries."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": f"Bearer {analyst_token}"}

        # 1. Danh sách ban đầu (có thể rỗng hoặc chứa dữ liệu cũ của user)
        res_list = await client.get("/api/v1/saved-queries", headers=headers)
        assert res_list.status_code == 200
        initial_queries = res_list.json()
        assert isinstance(initial_queries, list)

        # 2. Tạo câu truy vấn đã lưu mới
        payload = {
            "title": "Doanh thu năm 2003 theo danh mục",
            "question": "Tính tổng doanh thu theo danh mục trong năm 2003",
            "sql": "SELECT i_category, SUM(ss_net_paid) FROM store_sales JOIN item ON ss_item_sk = i_item_sk GROUP BY 1",
            "tag": "Doanh thu",
        }
        res_create = await client.post(
            "/api/v1/saved-queries", json=payload, headers=headers
        )
        assert res_create.status_code == 201
        created = res_create.json()
        assert created["title"] == payload["title"]
        assert created["tag"] == "Doanh thu"
        query_id = created["id"]

        # 3. Lấy lại danh sách, kiểm tra xuất hiện câu mới
        res_list2 = await client.get("/api/v1/saved-queries", headers=headers)
        assert res_list2.status_code == 200
        items = res_list2.json()
        assert any(item["id"] == query_id for item in items)

        # 4. Xóa câu truy vấn
        res_del = await client.delete(
            f"/api/v1/saved-queries/{query_id}", headers=headers
        )
        assert res_del.status_code == 200
        assert res_del.json()["status"] == "deleted"

        # 5. Xác nhận đã xóa
        res_list3 = await client.get("/api/v1/saved-queries", headers=headers)
        items3 = res_list3.json()
        assert not any(item["id"] == query_id for item in items3)


@pytest.mark.asyncio
async def test_dashboard_stats(analyst_token: str):
    """Kiểm tra API /dashboard/stats tổng hợp số liệu thực từ database."""
    session_factory = get_session_factory()
    async with session_factory() as db:
        # Seed test audit log & pending approval
        audit = AuditLog(
            user_id="analyst_alex",
            session_id="dash_sess_1",
            question="Doanh thu test",
            sql="SELECT 1",
            status="SUCCESS",
            bytes_scanned=1024 * 1024,
            execution_time_ms=120.5,
        )
        db.add(audit)
        import uuid

        appr_id = f"appr_test_{uuid.uuid4().hex[:8]}"
        pending = PendingApprovalRecord(
            approval_id=appr_id,
            session_id="dash_sess_1",
            sql="DROP TABLE test",
            reason="High cost query",
            estimated_bytes=100000000,
            status="PENDING",
        )
        db.add(pending)
        await db.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"Authorization": f"Bearer {analyst_token}"}
        res = await client.get("/api/v1/dashboard/stats", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert "total_queries" in data
        assert "success_rate" in data
        assert "bytes_scanned" in data
        assert "pending_approvals" in data
        assert data["total_queries"] >= 1
        assert data["pending_approvals"] >= 1
