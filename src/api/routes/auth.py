"""Authentication API Routes (/api/v1/auth).

Cung cấp:
- POST /register: Đăng ký tài khoản người dùng mới.
- POST /login: Đăng nhập bằng email và mật khẩu, cấp JWT token.
- POST /quick-login: Đăng nhập nhanh 1-Click bằng Persona mẫu cho Demo/Hội đồng.
- GET /me: Lấy thông tin hồ sơ của tài khoản đang đăng nhập.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_authenticated_user
from src.api.usage_limits import limit_auth
from src.config import get_settings
from src.database.models import AccountActivity, User
from src.database.session import (
    DEFAULT_PERSONAS,
    create_demo_user,
    get_async_db,
    hash_password,
    is_demo_user,
    verify_password,
)
from src.models.auth_schemas import (
    PasswordChangeRequest,
    ProfileUpdateRequest,
    QuickLoginRequest,
    TokenResponse,
    UserLoginRequest,
    UserProfileResponse,
    UserRegisterRequest,
)
from src.models.rbac import UserRole, normalize_user_role
from src.services.auth_service import create_access_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/options")
async def auth_options() -> dict[str, bool]:
    return {"registration_enabled": get_settings().registration_enabled}


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Đăng ký tài khoản người dùng mới",
)
async def register_user(
    request: UserRegisterRequest,
    http_request: Request,
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> TokenResponse:
    """Tiếp nhận thông tin đăng ký, băm mật khẩu và cấp JWT Access Token."""
    settings = get_settings()
    if not settings.registration_enabled:
        raise HTTPException(403, "Đăng ký công khai hiện không khả dụng.")
    limit_auth(http_request)

    email = request.email.lower().strip()
    lookup = select(User.id).where(User.email == email)
    duplicate = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Email này đã được đăng ký trong hệ thống.",
    )
    if await db.scalar(lookup) is not None:
        raise duplicate

    # Tạo người dùng mới
    new_user = User(
        email=email,
        hashed_password=await asyncio.to_thread(hash_password, request.password),
        full_name=request.full_name,
        role=UserRole.ANALYST.value,
        is_active=True,
    )
    db.add(new_user)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        if await db.scalar(lookup) is not None:
            raise duplicate from exc
        raise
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
    http_request: Request,
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> TokenResponse:
    """Xác thực mật khẩu và cấp phát JWT token cho người dùng."""
    settings = get_settings()
    limit_auth(http_request, request.email)

    stmt = select(User).where(User.email == request.email.lower().strip())
    result = await db.execute(stmt)
    user = result.scalars().first()

    if (
        not user
        or (is_demo_user(user.id) and not settings.demo_auth_enabled)
        or not await asyncio.to_thread(verify_password, request.password, user.hashed_password)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không chính xác.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    role = normalize_user_role(user.role)
    if not user.is_active or role is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản này đã bị tạm khóa.",
        )

    access_token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=role.value,
        password_version=user.password_version,
    )

    logger.info("Đăng nhập thành công user: %s (role: %s)", user.email, user.role)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in_minutes=settings.jwt_access_token_expire_minutes,
        user=account_profile(user, role),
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

    if not settings.demo_auth_enabled:
        raise HTTPException(status_code=404, detail="Đăng nhập demo không khả dụng.")

    user = await db.get(User, request.persona_id)
    if user is None:
        persona = next(p for p in DEFAULT_PERSONAS if p["id"] == request.persona_id)
        user = create_demo_user(persona)
        db.add(user)
        await db.commit()
        await db.refresh(user)

    role = normalize_user_role(user.role)
    if not user.is_active or role is None:
        raise HTTPException(status_code=403, detail="Tài khoản demo không khả dụng.")

    access_token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=role.value,
        password_version=user.password_version,
    )

    logger.info("1-Click Login thành công Persona: %s (%s)", user.id, user.role)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in_minutes=settings.jwt_access_token_expire_minutes,
        user=account_profile(user, role),
    )


def account_profile(user: User, role: UserRole) -> UserProfileResponse:
    return UserProfileResponse.model_validate(
        {**user.to_dict(), "role": role.value, "is_demo": is_demo_user(user.id)}
    )


@router.get(
    "/me",
    response_model=UserProfileResponse,
    summary="Lấy thông tin tài khoản đang đăng nhập",
)
async def get_current_user_profile(
    account: Annotated[tuple[User, UserRole], Depends(get_authenticated_user)],
) -> UserProfileResponse:
    """Trả về hồ sơ và quyền hiện tại của tài khoản đã xác thực."""
    user, role = account
    return account_profile(user, role)


@router.patch("/me", response_model=UserProfileResponse)
async def update_current_user_profile(
    request: ProfileUpdateRequest,
    account: Annotated[tuple[User, UserRole], Depends(get_authenticated_user)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> UserProfileResponse:
    user, role = account
    if request.full_name is None and request.theme is None:
        raise HTTPException(422, "Cần cung cấp ít nhất một thay đổi hồ sơ.")
    if is_demo_user(user.id) and request.full_name is not None:
        raise HTTPException(
            403,
            detail={"code": "DEMO_ACCOUNT", "message": "Tên tài khoản demo được cố định."},
        )
    changes: dict[str, str] = {}
    if request.full_name is not None:
        changes["full_name"] = request.full_name
    if request.theme is not None:
        changes["theme"] = request.theme
    updated = await db.scalar(
        update(User)
        .where(User.id == user.id)
        .values(**changes)
        .returning(User)
    )
    if updated is not None and request.full_name is not None:
        db.add(AccountActivity(user_id=user.id, kind="PROFILE_UPDATED"))
    await db.commit()
    if updated is not None:
        user = updated
    return account_profile(updated or user, role)


@router.post("/me/password", status_code=204)
async def change_current_user_password(
    request: PasswordChangeRequest,
    account: Annotated[tuple[User, UserRole], Depends(get_authenticated_user)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> Response:
    user, _ = account
    if is_demo_user(user.id):
        raise HTTPException(
            403,
            detail={
                "code": "DEMO_ACCOUNT",
                "message": "Tài khoản demo dùng đăng nhập nhanh.",
            },
        )
    if not await asyncio.to_thread(
        verify_password, request.current_password, user.hashed_password
    ):
        raise HTTPException(
            400,
            detail={
                "code": "INCORRECT_PASSWORD",
                "message": "Mật khẩu hiện tại không đúng.",
            },
        )

    updated = await db.scalar(
        update(User)
        .where(User.id == user.id, User.password_version == user.password_version)
        .values(
            hashed_password=await asyncio.to_thread(hash_password, request.new_password),
            password_version=User.password_version + 1,
        )
        .returning(User.id)
    )
    if updated is None:
        raise HTTPException(409, detail="Mật khẩu đã thay đổi. Vui lòng đăng nhập lại.")
    db.add(AccountActivity(user_id=user.id, kind="PASSWORD_CHANGED"))
    await db.commit()
    return Response(status_code=204)
