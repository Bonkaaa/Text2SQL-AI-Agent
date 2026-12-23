"""Unit & Integration tests cho Router /saved-queries và /dashboard/stats (Phase 3)."""

import pytest
from httpx import ASGITransport, AsyncClient

from src.api.dependencies import get_audit_logger
from src.api.main import app
from src.utils.audit_logger import AuditEvent


@pytest.mark.asyncio
async def test_saved_queries_crud(api_headers):
    """Kiểm tra toàn bộ luồng CRUD cho /saved-queries."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = await api_headers("Analyst")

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
async def test_dashboard_stats(api_headers, temp_audit_logger, monkeypatch):
    """Only Admin can inspect site-wide metrics from the audit trail."""
    headers = await api_headers("Admin")
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        conversation = await client.post(
            "/api/v1/conversations", headers=headers, json={"title": "Dashboard"}
        )
        assert conversation.status_code == 201
        session_id = conversation.json()["id"]

    temp_audit_logger.log_event(
        AuditEvent(
            session_id=session_id,
            user_id="admin",
            role="Admin",
            question="Doanh thu test",
            sql="SELECT 1",
            status="SUCCESS",
            bytes_scanned=1024 * 1024,
            execution_time_ms=120.5,
        )
    )

    from src.api.routes import dashboard

    class PendingApprovals:
        @staticmethod
        def count_pending() -> int:
            return 1

    monkeypatch.setattr(dashboard, "get_pending_store", lambda: PendingApprovals())
    app.dependency_overrides[get_audit_logger] = lambda: temp_audit_logger
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            res = await client.get("/api/v1/dashboard/stats", headers=headers)
            assert res.status_code == 200
            data = res.json()
            assert data["total_queries"] == 1
            assert data["success_rate"] == 100.0
            assert data["bytes_scanned"] == 1024 * 1024
            assert data["avg_execution_time_ms"] == 120.5
            assert data["pending_approvals"] == 1
            assert data["statuses"] == {"SUCCESS": 1}
            assert data["activity"][-1]["count"] == 1
            metrics = await client.get("/api/v1/query/metrics", headers=headers)
            assert metrics.status_code == 200
            other = await client.get(
                "/api/v1/dashboard/stats", headers=await api_headers("Analyst")
            )
            assert other.status_code == 403
            other_metrics = await client.get(
                "/api/v1/query/metrics", headers=await api_headers("Analyst")
            )
            assert other_metrics.status_code == 403
    finally:
        app.dependency_overrides.pop(get_audit_logger, None)
