"""SQLAlchemy 2.0 Database Models cho Application Database (Component OLTP).

Bao gồm:
- User: Tài khoản người dùng, phân quyền RBAC và mật khẩu băm.
- Conversation: Quản lý phiên hội thoại (Thread) của người dùng.
- Message: Lưu trữ tin nhắn cùng toàn bộ metadata QueryResponse và artifacts Recharts.
- SavedQuery: Lưu trữ các câu truy vấn ưa thích của người dùng.
- SavedAnalysis: Lưu snapshot bất biến của một kết quả phân tích.
- AuditLog: Nhật ký kiểm toán an ninh và chi phí truy vấn.
- PendingApprovalRecord: Bảng quản lý các yêu cầu phê duyệt HITL.
"""

from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    """Trả về thời gian UTC có múi giờ."""
    return datetime.now(UTC)


class Base(DeclarativeBase):
    """Lớp cơ sở cho toàn bộ SQLAlchemy models trong hệ thống."""


class User(Base):
    """Bảng quản lý tài khoản người dùng và vai trò phân quyền RBAC."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(64), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    password_version: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0"
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    theme: Mapped[str] = mapped_column(
        String(10), default="light", server_default="light", nullable=False
    )
    role: Mapped[str] = mapped_column(
        String(50), default="Analyst", nullable=False, index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    # Relationships
    conversations: Mapped[list[Conversation]] = relationship(
        "Conversation", back_populates="user", cascade="all, delete-orphan"
    )
    saved_queries: Mapped[list[SavedQuery]] = relationship(
        "SavedQuery", back_populates="user", cascade="all, delete-orphan"
    )
    saved_analyses: Mapped[list[SavedAnalysis]] = relationship(
        "SavedAnalysis", back_populates="user", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict[str, Any]:
        """Chuyển đổi thành dictionary an toàn không chứa hashed_password."""
        return {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "theme": self.theme,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Conversation(Base):
    """Bảng quản lý các phiên hội thoại (Thread) của người dùng."""

    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(
        String(64), primary_key=True, default=lambda: f"sess_{uuid.uuid4().hex[:12]}"
    )
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(
        String(255), default="Cuộc trò chuyện mới", nullable=False
    )
    title_is_manual: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    # Relationships
    user: Mapped[User] = relationship("User", back_populates="conversations")
    messages: Mapped[list[Message]] = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="(Message.created_at, Message.sender.desc(), Message.id)",
    )


class Message(Base):
    """Bảng lưu trữ từng tin nhắn trong cuộc trò chuyện kèm siêu dữ liệu QueryResponse."""

    __tablename__ = "messages"

    id: Mapped[str] = mapped_column(
        String(64), primary_key=True, default=lambda: f"msg_{uuid.uuid4().hex[:12]}"
    )
    conversation_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sender: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # "user" | "assistant"
    turn_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="COMPLETED", nullable=False)
    # Lưu toàn bộ QueryResponse payload (SQL, recharts_config, tables, kpis...)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    # Relationship
    conversation: Mapped[Conversation] = relationship(
        "Conversation", back_populates="messages"
    )


class SavedQuery(Base):
    """Bảng lưu trữ các câu truy vấn SQL mẫu người dùng đánh dấu lưu lại."""

    __tablename__ = "saved_queries"

    id: Mapped[str] = mapped_column(
        String(64), primary_key=True, default=lambda: f"sq_{uuid.uuid4().hex[:10]}"
    )
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    sql: Mapped[str] = mapped_column(Text, nullable=False)
    tag: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    # Relationship
    user: Mapped[User] = relationship("User", back_populates="saved_queries")


class SavedAnalysis(Base):
    """An immutable, user-owned snapshot of a completed analytical turn."""

    __tablename__ = "saved_analyses"

    id: Mapped[str] = mapped_column(
        String(64), primary_key=True, default=lambda: f"sa_{uuid.uuid4().hex[:16]}"
    )
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_conversation_id: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )
    source_turn_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    schema_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_pinned: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    user: Mapped[User] = relationship("User", back_populates="saved_analyses")


class AuditLog(Base):
    """Bảng nhật ký kiểm toán (Audit Trail) phục vụ giám sát bảo mật và chi phí."""

    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(
        String(64), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    session_id: Mapped[str | None] = mapped_column(
        String(64), nullable=True, index=True
    )
    question: Mapped[str | None] = mapped_column(Text, nullable=True)
    sql: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # SUCCESS, BLOCKED_AST, BLOCKED_RBAC, BLOCKED_COST, DB_ERROR
    bytes_scanned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    execution_time_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    error_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )


class AccountActivity(Base):
    """User-visible activity saved alongside the application action."""

    __tablename__ = "account_activity"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(50), nullable=False)
    conversation_id: Mapped[str | None] = mapped_column(String(64))
    read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class PendingApprovalRecord(Base):
    """Bảng lưu trữ các yêu cầu truy vấn vượt ngưỡng chờ Admin duyệt (HITL)."""

    __tablename__ = "pending_approvals"

    approval_id: Mapped[str] = mapped_column(
        String(64), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    session_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    sql: Mapped[str] = mapped_column(Text, nullable=False)
    task_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    plan_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    question_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    estimated_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tables_used: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )  # JSON serialized list
    user_context_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(50), default="PENDING", nullable=False, index=True
    )  # PENDING | PROCESSING | APPROVED | REJECTED | FAILED
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    execution_result_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[float] = mapped_column(Float, default=time.time, nullable=False)
    consumed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consumed_at: Mapped[float | None] = mapped_column(Float, nullable=True)
    processing_started_at: Mapped[float | None] = mapped_column(Float, nullable=True)
    processing_owner: Mapped[str | None] = mapped_column(String(100), nullable=True)


class SQLRun(Base):
    """A user-owned manual SQL run and its bounded result preview."""

    __tablename__ = "sql_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    request_id: Mapped[str] = mapped_column(String(36), nullable=False)
    submitted_sql: Mapped[str] = mapped_column(Text, nullable=False)
    sql: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    result_json: Mapped[list[dict[str, Any]] | None] = mapped_column(
        JSON, nullable=True
    )
    columns_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    data_schema_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    data_encoding: Mapped[str | None] = mapped_column(String(32), nullable=True)
    column_types_json: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True
    )
    source_identity_json: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True
    )
    budget_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    dispatch_record_json: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True
    )
    tables_used_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    columns_used_json: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    execution_time_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    estimated_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_rows: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


# Indexing tối ưu cho hiệu năng truy vấn
Index(
    "idx_conversation_user_time", Conversation.user_id, Conversation.created_at.desc()
)
Index("idx_message_conv_time", Message.conversation_id, Message.created_at.asc())
Index(
    "uq_messages_conversation_turn_sender",
    Message.conversation_id,
    Message.turn_id,
    Message.sender,
    unique=True,
)
Index("idx_audit_status_time", AuditLog.status, AuditLog.created_at.desc())
Index(
    "idx_account_activity_user_id", AccountActivity.user_id, AccountActivity.id.desc()
)
Index(
    "uq_saved_analyses_user_source",
    SavedAnalysis.user_id,
    SavedAnalysis.source_conversation_id,
    SavedAnalysis.source_turn_id,
    unique=True,
)
Index(
    "idx_saved_analyses_user_time",
    SavedAnalysis.user_id,
    SavedAnalysis.created_at.desc(),
)
Index(
    "idx_saved_analyses_user_pinned",
    SavedAnalysis.user_id,
    SavedAnalysis.is_pinned,
    SavedAnalysis.updated_at.desc(),
)
Index("uq_sql_runs_user_request", SQLRun.user_id, SQLRun.request_id, unique=True)
Index("idx_sql_runs_user_time", SQLRun.user_id, SQLRun.created_at.desc())
Index(
    "idx_pending_approval_status",
    PendingApprovalRecord.session_id,
    PendingApprovalRecord.status,
)
