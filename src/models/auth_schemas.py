"""Pydantic V2 Schemas cho Authentication và User Management."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
)


def strip_name(value: object) -> object:
    return value.strip() if isinstance(value, str) else value


def validate_password_bytes(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Mật khẩu được phép dài tối đa 72 byte UTF-8.")
    return value


DisplayName = Annotated[
    str, Field(min_length=2, max_length=255), BeforeValidator(strip_name)
]
NewPassword = Annotated[str, Field(min_length=6), AfterValidator(validate_password_bytes)]


class UserRegisterRequest(BaseModel):
    """Schema yêu cầu đăng ký tài khoản mới."""

    email: EmailStr = Field(..., description="Địa chỉ email hợp lệ")
    password: NewPassword
    full_name: DisplayName
    model_config = ConfigDict(extra="forbid")


class ProfileUpdateRequest(BaseModel):
    full_name: DisplayName | None = None
    theme: Literal["light", "dark", "system"] | None = None
    model_config = ConfigDict(extra="forbid")


class PasswordChangeRequest(BaseModel):
    current_password: Annotated[
        str, Field(min_length=1), AfterValidator(validate_password_bytes)
    ]
    new_password: NewPassword
    model_config = ConfigDict(extra="forbid")


class UserLoginRequest(BaseModel):
    """Schema yêu cầu đăng nhập bằng email và mật khẩu."""

    email: EmailStr = Field(..., description="Email tài khoản")
    password: str = Field(..., description="Mật khẩu tài khoản")


class QuickLoginRequest(BaseModel):
    """Schema yêu cầu đăng nhập nhanh bằng Persona mẫu (1-Click Login)."""

    persona_id: Literal["admin_lead", "analyst_alex", "business_marcus"] = Field(
        ...,
        description="Định danh Persona mẫu: admin_lead, analyst_alex, business_marcus",
    )


class UserProfileResponse(BaseModel):
    """Schema thông tin hồ sơ tài khoản trả về cho client."""

    id: str
    email: str
    full_name: str
    theme: Literal["light", "dark", "system"] = "light"
    role: str
    is_active: bool
    is_demo: bool = False
    created_at: str | None = None


class TokenResponse(BaseModel):
    """Schema phản hồi token xác thực JWT sau khi đăng nhập thành công."""

    access_token: str = Field(description="JWT Access Token")
    token_type: str = Field(default="bearer", description="Loại token (bearer)")
    expires_in_minutes: int = Field(
        description="Thời hạn sống của token tính bằng phút"
    )
    user: UserProfileResponse = Field(description="Thông tin tài khoản đã xác thực")
