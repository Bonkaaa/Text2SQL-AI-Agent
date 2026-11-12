"""Cấu hình và fixtures dùng chung cho toàn bộ test suites."""

import uuid
from collections.abc import AsyncIterator, Awaitable, Callable, Generator
from pathlib import Path

import pytest

from src.models.rbac import UserContext, UserRole
from src.utils.audit_logger import AuditLogger
from src.utils.db_connector import DuckDBConnector
from src.utils.tpch_seeder import seed_tpch_data


@pytest.fixture(scope="session")
def shared_tpcds_connector() -> Generator[DuckDBConnector]:
    """Fixture DuckDB in-memory tương thích ngược trỏ về 8 bảng TPC-H."""
    conn = seed_tpch_data(db_path=":memory:", scale_factor=0.01)
    connector = DuckDBConnector(connection=conn)
    yield connector
    conn.close()


@pytest.fixture(scope="session")
def shared_tpch_connector() -> Generator[DuckDBConnector]:
    """Fixture DuckDB in-memory với 8 bảng TPC-H dùng chung (cho các test chưa chuyển đổi)."""
    conn = seed_tpch_data(db_path=":memory:", scale_factor=0.01)
    connector = DuckDBConnector(connection=conn)
    yield connector
    conn.close()


@pytest.fixture
def default_user_context() -> UserContext:
    """Fixture cung cấp UserContext chuẩn cho vai trò Analyst."""
    return UserContext(
        user_id="analyst_test",
        session_id="session_test_default",
        role=UserRole.ANALYST,
    )


@pytest.fixture
def admin_user_context() -> UserContext:
    """Fixture cung cấp UserContext chuẩn cho vai trò Admin."""
    return UserContext(
        user_id="admin_test",
        session_id="session_admin_default",
        role=UserRole.ADMIN,
    )


@pytest.fixture
def temp_audit_logger(tmp_path: Path) -> AuditLogger:
    """Fixture cung cấp AuditLogger ghi ra file JSONL tạm thời."""
    log_file = tmp_path / "test_audit.jsonl"
    return AuditLogger(log_file_path=str(log_file))


@pytest.fixture
async def api_db(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[None]:
    """Cô lập Application DB của test API, kể cả khi checkout có .env."""
    from src.config import get_settings
    from src.database import session

    monkeypatch.setattr(
        get_settings(),
        "database_url",
        f"sqlite+aiosqlite:///{(tmp_path / 'app.db').as_posix()}",
    )
    monkeypatch.setattr(session, "_async_engine", None)
    monkeypatch.setattr(session, "_async_session_factory", None)
    await session.init_db()
    try:
        yield
    finally:
        await session.get_engine().dispose()


@pytest.fixture
def api_headers(api_db: None) -> Callable[[str], Awaitable[dict[str, str]]]:
    """Tạo tài khoản trong DB thử và phát JWT bằng dịch vụ của ứng dụng."""
    from src.database.models import User
    from src.database.session import get_session_factory
    from src.services.auth_service import create_access_token

    async def create(role: str = "Analyst") -> dict[str, str]:
        async with get_session_factory()() as db:
            email = f"test-{uuid.uuid4().hex}@example.com"
            user = User(
                email=email, full_name="API Test", role=role, hashed_password="unused"
            )
            db.add(user)
            await db.commit()
            token = create_access_token(user.id, email, role)
        return {"Authorization": f"Bearer {token}"}

    return create
