"""Pydantic V2 Schemas cho Conversation Management."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ConversationCreateRequest(BaseModel):
    """Yêu cầu tạo phiên trò chuyện mới."""

    title: str | None = Field(
        default=None,
        max_length=255,
        description="Tiêu đề phiên trò chuyện (nếu để trống tự đặt mặc định)",
    )


class ConversationUpdateRequest(BaseModel):
    """Yêu cầu cập nhật tiêu đề phiên trò chuyện."""

    title: str = Field(..., min_length=1, max_length=255, description="Tiêu đề mới")


class MessageResponse(BaseModel):
    """Thông tin chi tiết một tin nhắn trong phiên hội thoại."""

    id: str
    turn_id: str | None = None
    sender: str  # "user" | "assistant"
    content: str
    status: str
    metadata_json: dict[str, Any] | None = None
    created_at: str


class ConversationResponse(BaseModel):
    """Thông tin tóm tắt phiên trò chuyện hiển thị trên danh sách Sidebar."""

    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0


class ConversationDetailResponse(BaseModel):
    """Thông tin chi tiết phiên trò chuyện kèm toàn bộ tin nhắn để hydrate UI."""

    id: str
    active_turn_id: str | None = None
    title: str
    created_at: str
    updated_at: str
    messages: list[MessageResponse] = Field(default_factory=list)
