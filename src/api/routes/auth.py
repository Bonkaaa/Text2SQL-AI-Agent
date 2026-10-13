"""Authentication API Routes (/api/v1/auth).

Cung cấp:
- POST /register: Đăng ký tài khoản người dùng mới.
- POST /login: Đăng nhập bằng email và mật khẩu, cấp JWT token.
- POST /quick-login: Đăng nhập nhanh 1-Click bằng Persona mẫu cho Demo/Hội đồng.
- GET /me: Lấy thông tin hồ sơ của tài khoản đang đăng nhập.
"""

from __future__ import annotations

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_user_context
from src.config import get_settings
from src.database.models import User
from src.database.session import (
    DEFAULT_PERSONAS,
    get_async_db,
    hash_password,
    verify_password,
)
from src.models.auth_schemas import (
    QuickLoginRequest,
    TokenResponse,
    UserLoginRequest,
    UserProfileResponse,
    UserRegisterRequest,
)
from src.models.rbac import UserContext
from src.services.auth_service import create_access_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Đăng ký tài khoản người dùng mới",
)
async def register_user(
    request: UserRegisterRequest,
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> TokenResponse:
    """Tiếp nhận thông tin đăng ký, băm mật khẩu và cấp JWT Access Token."""
    settings = get_settings()

    # Kiểm tra email đã tồn tại hay chưa
    stmt = select(User).where(User.email == request.email.lower().strip())
    result = await db.execute(stmt)
    existing_user = result.scalars().first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email '{request.email}' đã được đăng ký trong hệ thống.",
        )

    # Tạo người dùng mới
    new_user = User(
        email=request.email.lower().strip(),
        hashed_password=hash_password(request.password),
        full_name=request.full_name.strip(),
        role=request.role.value,
        is_active=True,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    logger.info(
        "Đăng ký thành công tài khoản mới: %s (role: %s)", new_user.email, new_user.role
    )

    # Sinh JWT Access Token
    access_token = create_access_token(
        user_id=new_user.id,
        email=new_user.email,
        role=new_user.role,
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in_minutes=settings.jwt_access_token_expire_minutes,
        user=UserProfileResponse(**new_user.to_dict()),
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Đăng nhập tài khoản bằng email & mật khẩu",
)
async def login_user(
    request: UserLoginRequest,
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> TokenResponse:
    """Xác thực mật khẩu và cấp phát JWT token cho người dùng."""
    settings = get_settings()

    stmt = select(User).where(User.email == request.email.lower().strip())
    result = await db.execute(stmt)
    user = result.scalars().first()

    if not user or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không chính xác.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản này đã bị tạm khóa.",
        )

    access_token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role,
    )

    logger.info("Đăng nhập thành công user: %s (role: %s)", user.email, user.role)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in_minutes=settings.jwt_access_token_expire_minutes,
        user=UserProfileResponse(**user.to_dict()),
    )


@router.post(
    "/quick-login",
    response_model=TokenResponse,
    summary="Đăng nhập nhanh 1-Click bằng Persona mẫu",
)
async def quick_login_persona(
    request: QuickLoginRequest,
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> TokenResponse:
    """Tiện ích 1-Click Login phục vụ demo và đánh giá hội đồng mà không cần gõ mật khẩu."""
    settings = get_settings()

    # Tìm persona trong database
    stmt = select(User).where(User.id == request.persona_id)
    result = await db.execute(stmt)
    user = result.scalars().first()

    if not user:
        # Nếu chưa có (ví dụ test môi trường mới), tự động tìm trong DEFAULT_PERSONAS
        persona_info = next(
            (p for p in DEFAULT_PERSONAS if p["id"] == request.persona_id), None
        )
        if not persona_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Không tìm thấy thông tin Persona '{request.persona_id}'.",
            )
        user = User(
            id=persona_info["id"],
            email=persona_info["email"],
            hashed_password=hash_password(persona_info["password"]),
            full_name=persona_info["full_name"],
            role=persona_info["role"],
            is_active=True,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

    access_token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role,
    )

    logger.info("1-Click Login thành công Persona: %s (%s)", user.id, user.role)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in_minutes=settings.jwt_access_token_expire_minutes,
        user=UserProfileResponse(**user.to_dict()),
    )


@router.get(
    "/me",
    response_model=UserProfileResponse,
    summary="Lấy thông tin tài khoản đang đăng nhập",
)
async def get_current_user_profile(
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> UserProfileResponse:
    """Trả về chi tiết hồ sơ người dùng từ UserContext và Database."""
    stmt = select(User).where(User.id == user_context.user_id)
    result = await db.execute(stmt)
    user = result.scalars().first()

    if user:
        return UserProfileResponse(**user.to_dict())

    # Fallback cho trường hợp anonymous/header test
    return UserProfileResponse(
        id=user_context.user_id,
        email=f"{user_context.user_id}@enterprise.ai",
        full_name=user_context.user_id,
        role=user_context.role.value,
        is_active=True,
    )
