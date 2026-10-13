"""SQLAlchemy 2.0 Async Session & Database Lifecycle Management.

Cung cấp:
- Async Engine và AsyncSessionMaker hỗ trợ Dual-engine (SQLite / PostgreSQL).
- FastAPI Dependency `get_async_db`.
- Hàm `init_db()` tự động tạo bảng và nạp 3 tài khoản Persona mẫu khi server khởi động.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

import bcrypt
from sqlalchemy import select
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
        "password": "Admin@2026!",
        "full_name": "Sarah Data Lead",
        "role": "Admin",
    },
    {
        "id": "analyst_alex",
        "email": "analyst@enterprise.ai",
        "password": "Analyst@2026!",
        "full_name": "Alex Chen",
        "role": "Analyst",
    },
    {
        "id": "business_marcus",
        "email": "business@enterprise.ai",
        "password": "Business@2026!",
        "full_name": "Marcus Brody",
        "role": "Business_User",
    },
]


async def seed_default_personas(session: AsyncSession) -> None:
    """Nạp 3 tài khoản Persona mẫu nếu bảng users chưa có dữ liệu."""
    result = await session.execute(select(User).limit(1))
    existing_user = result.scalars().first()

    if existing_user is not None:
        logger.debug("Database đã có người dùng, bỏ qua bước seed tài khoản mẫu.")
        return

    logger.info("Đang nạp 3 tài khoản Persona mẫu cho hệ thống...")
    for persona in DEFAULT_PERSONAS:
        user = User(
            id=persona["id"],
            email=persona["email"],
            hashed_password=hash_password(persona["password"]),
            full_name=persona["full_name"],
            role=persona["role"],
            is_active=True,
        )
        session.add(user)

    await session.commit()
    logger.info(
        "Đã nạp thành công 3 tài khoản Persona (Admin, Analyst, Business User)."
    )


async def init_db() -> None:
    """Tự động tạo bảng và nạp dữ liệu mẫu khi ứng dụng khởi động."""
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Đã đồng bộ hóa bảng Application Database thành công.")

    session_factory = get_session_factory()
    async with session_factory() as session:
        await seed_default_personas(session)
