"""Request and response contracts for manual SQL runs and query history."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class SQLRunRequest(BaseModel):
    sql: str = Field(min_length=1, max_length=20_000)
    request_id: UUID

    @field_validator("sql")
    @classmethod
    def non_empty_sql(cls, sql: str) -> str:
        value = sql.strip()
        if not value:
            raise ValueError("SQL không được để trống.")
        return value


class SQLRunDecisionRequest(BaseModel):
    approved: bool


class SQLRunResponse(BaseModel):
    id: str
    request_id: str
    sql: str
    status: Literal[
        "RUNNING",
        "PENDING_APPROVAL",
        "SUCCESS",
        "BLOCKED_AST",
        "BLOCKED_RBAC",
        "BLOCKED_COST",
        "DB_ERROR",
        "TIMEOUT",
        "CANCELLED",
        "EXPIRED",
    ]
    data: list[dict[str, Any]] = Field(default_factory=list)
    columns: list[str] = Field(default_factory=list)
    data_schema_version: int | None = None
    data_encoding: str | None = None
    column_types: dict[str, dict[str, Any]] | None = None
    row_count: int = 0
    execution_time_ms: float = 0
    estimated_bytes: int = 0
    estimated_rows: int | None = None
    tables_used: list[str] = Field(default_factory=list)
    columns_used: list[str] = Field(default_factory=list)
    error_code: str | None = None
    error_message: str | None = None
    expires_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class QueryHistoryItem(BaseModel):
    id: str
    source: Literal["chat", "sql"]
    conversation_id: str | None = None
    turn_id: str | None = None
    sql_run_id: str | None = None
    question: str
    sql: str | None = None
    status: Literal["SUCCESS", "PARTIAL", "BLOCKED", "ERROR", "PENDING"]
    operation_status: str | None = None
    response_type: (
        Literal["answer", "partial", "insufficient_data", "clarify", "blocked", "error"]
        | None
    ) = None
    verification: dict[str, Any] | None = None
    row_count: int | None = None
    execution_time_ms: float | None = None
    timestamp: datetime


class QueryHistoryResponse(BaseModel):
    items: list[QueryHistoryItem]
    total: int
    offset: int
    limit: int
    counts: dict[str, int]


class AdminQueryHistoryItem(QueryHistoryItem):
    actor_id: str | None = None
    actor_name: str | None = None
    actor_email: str | None = None


class AdminQueryHistoryResponse(QueryHistoryResponse):
    items: list[AdminQueryHistoryItem]
