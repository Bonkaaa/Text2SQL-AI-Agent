"""Dependency Injection Providers cho FastAPI Gateway (Component 5.1).

Quản lý:
- Phân quyền người dùng RBAC (UserContext) dựa trên JWT Bearer Token.
- Kiểm tra vai trò quản trị viên (Admin Guard) bảo vệ các endpoints nhạy cảm.
- Cung cấp singleton DuckDBConnector, AuditLogger và Checkpointer dùng chung.
"""

import logging
from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from langgraph.checkpoint.base import BaseCheckpointSaver

from src.agents.supervisor import get_default_checkpointer
from src.config import get_settings
from src.database.models import User
from src.database.session import get_session_factory, is_demo_user
from src.models.rbac import UserContext, UserRole, normalize_user_role
from src.services.auth_service import decode_access_token
from src.utils.audit_logger import get_audit_logger
from src.utils.db_connector import DuckDBConnector
from src.utils.tpch_seeder import seed_tpch_data

logger = logging.getLogger(__name__)

_shared_duckdb_connector: DuckDBConnector | None = None


def get_shared_checkpointer() -> BaseCheckpointSaver:
    """Singleton getter cung cấp Checkpointer chung cho toàn bộ ứng dụng."""
    return get_default_checkpointer()


def get_shared_async_checkpointer_dep() -> BaseCheckpointSaver | None:
    """Dependency cung cấp async checkpointer dùng chung cho FastAPI (quản lý trong lifespan)."""
    from src.agents.supervisor import get_shared_async_checkpointer

    return get_shared_async_checkpointer()


def get_duckdb_connector() -> Generator[DuckDBConnector]:
    """Cung cấp DuckDBConnector kết nối với database TPC-H (8 bảng).

    Nếu database chưa tồn tại dữ liệu, tự động khởi tạo dữ liệu mẫu TPC-H.
    """
    global _shared_duckdb_connector
    if _shared_duckdb_connector is None:
        settings = get_settings()
        # Khởi tạo kết nối DuckDB
        conn = seed_tpch_data(db_path=settings.duckdb_path, scale_factor=0.1)
        _shared_duckdb_connector = DuckDBConnector(connection=conn)

    yield _shared_duckdb_connector


async def get_authenticated_user(
    authorization: Annotated[str | None, Header()] = None,
) -> tuple[User, UserRole]:
    """Kiểm tra JWT và tải quyền hiện tại của tài khoản."""
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() == "bearer" and token.strip():
        payload = decode_access_token(token.strip())
        if payload is not None:
            async with get_session_factory()() as db:
                user = await db.get(User, payload["sub"])
            if user and user.is_active and user.password_version == payload.get("pv", 0):
                role = normalize_user_role(user.role)
                if role is not None and (
                    get_settings().demo_auth_enabled or not is_demo_user(user.id)
                ):
                    return user, role

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Phiên đăng nhập không hợp lệ hoặc đã hết hạn.",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user_context(
    account: Annotated[tuple[User, UserRole], Depends(get_authenticated_user)],
    x_session_id: Annotated[str | None, Header(alias="X-Session-Id")] = None,
    x_session_token: Annotated[str | None, Header(alias="X-Session-Token")] = None,
) -> UserContext:
    user, role = account
    return UserContext(
        user_id=user.id,
        session_id=x_session_id or "default_session",
        role=role,
        session_token=x_session_token,
    )


def require_admin_role(
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
) -> UserContext:
    """Security Guard: Bắt buộc người dùng phải có vai trò ADMIN đã xác thực.

    Nếu người dùng không phải ADMIN, ném ngoại lệ HTTP 403 Forbidden.
    """
    if user_context.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Quyền truy cập bị từ chối. Endpoint này chỉ dành cho vai trò ADMIN đã được xác thực.",
        )

    return user_context


__all__ = [
    "get_audit_logger",
    "get_current_user_context",
    "get_duckdb_connector",
    "get_shared_checkpointer",
    "require_admin_role",
]
