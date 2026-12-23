"""SQLAlchemy 2.0 Async Session & Database Lifecycle Management.

Cung cấp:
- Async Engine và AsyncSessionMaker hỗ trợ Dual-engine (SQLite / PostgreSQL).
- FastAPI Dependency `get_async_db`.
- Hàm `init_db()` tạo bảng và tùy chọn nạp tài khoản Persona mẫu.
"""

from __future__ import annotations

import logging
import secrets
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

import bcrypt
from sqlalchemy import Connection, inspect, select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.config import get_settings
from src.database.models import Base, User

logger = logging.getLogger(__name__)


def hash_password(password: str) -> str:
    """Băm mật khẩu sử dụng thuật toán bcrypt an toàn."""
    pwd_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Xác thực mật khẩu người dùng đối chiếu với mã băm bcrypt."""
    try:
        pwd_bytes = plain_password.encode("utf-8")[:72]
        return bcrypt.checkpw(pwd_bytes, hashed_password.encode("utf-8"))
    except (ValueError, TypeError):
        return False


_async_engine: AsyncEngine | None = None
_async_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    """Khởi tạo hoặc trả về singleton AsyncEngine."""
    global _async_engine
    if _async_engine is None:
        settings = get_settings()
        db_url = settings.database_url

        # Đảm bảo thư mục lưu trữ tồn tại nếu sử dụng SQLite
        if db_url.startswith("sqlite"):
            # Ví dụ sqlite+aiosqlite:///./data/app.db
            db_path_str = db_url.split("///")[-1]
            db_path = Path(db_path_str).resolve()
            db_path.parent.mkdir(parents=True, exist_ok=True)

        connect_args: dict[str, Any] = {}
        if db_url.startswith("sqlite"):
            connect_args["check_same_thread"] = False

        _async_engine = create_async_engine(
            db_url,
            echo=False,
            future=True,
            connect_args=connect_args,
        )
        logger.info(
            "Khởi tạo AsyncEngine thành công cho database: %s", db_url.split("@")[-1]
        )

    return _async_engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Trả về singleton session factory."""
    global _async_session_factory
    if _async_session_factory is None:
        engine = get_engine()
        _async_session_factory = async_sessionmaker(
            bind=engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
    return _async_session_factory


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI Dependency cung cấp AsyncSession cho từng HTTP request."""
    session_factory = get_session_factory()
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# Danh sách 3 Persona mẫu cố định phục vụ demo và 1-click login
DEFAULT_PERSONAS = [
    {
        "id": "admin_lead",
        "email": "admin@enterprise.ai",
        "full_name": "Sarah Data Lead",
        "role": "Admin",
    },
    {
        "id": "analyst_alex",
        "email": "analyst@enterprise.ai",
        "full_name": "Alex Chen",
        "role": "Analyst",
    },
    {
        "id": "business_marcus",
        "email": "business@enterprise.ai",
        "full_name": "Marcus Brody",
        "role": "BusinessUser",
    },
]


def is_demo_user(user_id: str) -> bool:
    return any(persona["id"] == user_id for persona in DEFAULT_PERSONAS)


def create_demo_user(persona: dict[str, str]) -> User:
    return User(**persona, hashed_password=hash_password(secrets.token_urlsafe(32)))


async def seed_default_personas(session: AsyncSession) -> None:
    """Nạp 3 tài khoản Persona mẫu nếu bảng users chưa có dữ liệu."""
    result = await session.execute(select(User).limit(1))
    existing_user = result.scalars().first()

    if existing_user is not None:
        logger.debug("Database đã có người dùng, bỏ qua bước seed tài khoản mẫu.")
        return

    logger.info("Đang nạp 3 tài khoản Persona mẫu cho hệ thống...")
    for persona in DEFAULT_PERSONAS:
        session.add(create_demo_user(persona))

    await session.commit()
    logger.info(
        "Đã nạp thành công 3 tài khoản Persona (Admin, Analyst, Business User)."
    )


def upgrade_conversation_schema(conn: Connection) -> None:
    """Add the Phase 2 columns to databases created before this release."""
    for table, column, data_type in (
        ("messages", "turn_id", "VARCHAR(36)"),
        ("conversations", "title_is_manual", "BOOLEAN"),
    ):
        if column not in {entry["name"] for entry in inspect(conn).get_columns(table)}:
            conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {column} {data_type}")
    conn.exec_driver_sql(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_messages_conversation_turn_sender "
        "ON messages (conversation_id, turn_id, sender)"
    )


def upgrade_sql_run_schema(conn: Connection) -> None:
    """Add fields required by manual SQL runs to existing application databases."""
    columns = {column["name"] for column in inspect(conn).get_columns("sql_runs")}
    if "submitted_sql" not in columns:
        conn.exec_driver_sql(
            "ALTER TABLE sql_runs ADD COLUMN submitted_sql TEXT NOT NULL DEFAULT ''"
        )
        conn.exec_driver_sql("UPDATE sql_runs SET submitted_sql = sql")
    for col_name, col_type in (
        ("data_schema_version", "INTEGER"),
        ("data_encoding", "VARCHAR(32)"),
        ("column_types_json", "JSON"),
        ("source_identity_json", "JSON"),
        ("budget_json", "JSON"),
        ("dispatch_record_json", "JSON"),
    ):
        if col_name not in columns:
            conn.exec_driver_sql(
                f"ALTER TABLE sql_runs ADD COLUMN {col_name} {col_type}"
            )


def upgrade_saved_analysis_schema(conn: Connection) -> None:
    """Ensure one saved snapshot per owner and source turn on existing databases."""
    if "saved_analyses" not in set(inspect(conn).get_table_names()):
        return
    indexes = {index["name"] for index in inspect(conn).get_indexes("saved_analyses")}
    if "uq_saved_analyses_user_source" not in indexes:
        conn.exec_driver_sql(
            "CREATE UNIQUE INDEX uq_saved_analyses_user_source "
            "ON saved_analyses (user_id, source_conversation_id, source_turn_id)"
        )


async def init_db() -> None:
    """Tự động tạo bảng và nạp dữ liệu mẫu khi ứng dụng khởi động."""
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(upgrade_conversation_schema)
        await conn.run_sync(upgrade_sql_run_schema)
        await conn.run_sync(upgrade_saved_analysis_schema)
        columns = await conn.run_sync(
            lambda sync_conn: inspect(sync_conn).get_columns("users")
        )
        if "password_version" not in {column["name"] for column in columns}:
            await conn.exec_driver_sql(
                "ALTER TABLE users ADD COLUMN password_version INTEGER DEFAULT 0 NOT NULL"
            )
        if "theme" not in {column["name"] for column in columns}:
            await conn.exec_driver_sql(
                "ALTER TABLE users ADD COLUMN theme VARCHAR(10) DEFAULT 'light' NOT NULL"
            )
    logger.info("Đã đồng bộ hóa bảng Application Database thành công.")

    if get_settings().demo_auth_enabled:
        async with get_session_factory()() as session:
            await seed_default_personas(session)


async def dispose_database() -> None:
    """Dispose the app-owned engine and clear its factory during shutdown."""
    global _async_engine, _async_session_factory
    engine = _async_engine
    _async_engine = None
    _async_session_factory = None
    if engine is not None:
        await engine.dispose()
