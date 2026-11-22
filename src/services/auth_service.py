"""Authentication & JWT Token Management Service.

Cung cấp:
- Tạo Access Token JWT có hạn định (exp).
- Giải mã và xác thực tính toàn vẹn của Access Token.
- Trích xuất thông tin người dùng từ Token payload.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from src.config import get_settings

logger = logging.getLogger(__name__)


def create_access_token(
    user_id: str,
    email: str,
    role: str,
    expires_delta: timedelta | None = None,
    *,
    password_version: int = 0,
) -> str:
    """Tạo JWT access token chứa định danh user, email và vai trò RBAC."""
    settings = get_settings()

    if expires_delta is not None:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(
            minutes=settings.jwt_access_token_expire_minutes
        )

    to_encode: dict[str, Any] = {
        "sub": user_id,
        "email": email,
        "role": role,
        "pv": password_version,
        "exp": expire,
        "iat": datetime.now(UTC),
    }

    encoded_jwt = jwt.encode(
        to_encode,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    return encoded_jwt


def decode_access_token(token: str) -> dict[str, Any] | None:
    """Giải mã và kiểm tra tính hợp lệ của JWT token.

    Returns:
        dict[str, Any]: Payload của token nếu hợp lệ.
        None: Nếu token hết hạn hoặc không hợp lệ.
    """
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp"]},
        )
        subject = payload["sub"]
        return payload if isinstance(subject, str) and subject.strip() else None
    except jwt.ExpiredSignatureError:
        logger.warning("JWT Token đã hết hạn.")
        return None
    except jwt.InvalidTokenError as exc:
        logger.warning("JWT Token không hợp lệ: %s", exc)
        return None
