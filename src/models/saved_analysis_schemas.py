"""API contracts for immutable, user-owned analysis snapshots."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator


def _utc_datetime(value: datetime) -> datetime:
    """SQLite returns naive UTC timestamps even for timezone-aware columns."""
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


UTCDateTime = Annotated[datetime, AfterValidator(_utc_datetime)]


class SavedAnalysisCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: str = Field(min_length=1, max_length=64)
    turn_id: str = Field(min_length=1, max_length=36)
    title: str = Field(min_length=1, max_length=255)


class SavedAnalysisUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=255)
    pinned: bool | None = None

    @model_validator(mode="after")
    def require_mutable_fields(self) -> SavedAnalysisUpdateRequest:
        if (
            not self.model_fields_set
            or ("title" in self.model_fields_set and self.title is None)
            or ("pinned" in self.model_fields_set and self.pinned is None)
        ):
            raise ValueError("Cần cung cấp title hoặc pinned hợp lệ.")
        return self


class SavedAnalysisTurnResponse(BaseModel):
    """Persisted turn response with optional legacy-compatible core fields."""

    model_config = ConfigDict(extra="allow")

    session_id: str | None = None
    turn_id: str | None = None
    status: (
        Literal[
            "COMPLETED",
            "PARTIAL",
            "SUCCESS",
            "CLARIFICATION_REQUIRED",
            "SECURITY_BLOCKED",
            "PENDING_APPROVAL",
            "PROCESSING_APPROVAL",
            "CANCELLED",
            "EXPIRED",
            "ERROR",
        ]
        | None
    ) = None
    question: str | None = None
    response_type: (
        Literal["answer", "partial", "insufficient_data", "clarify", "blocked", "error"]
        | None
    ) = None
    final_answer: str | None = None
    sql: str | None = None
    data: list[dict[str, Any]] | None = None
    columns: list[str] | None = None
    data_schema_version: int | None = None
    data_encoding: str | None = None
    column_types: dict[str, dict[str, Any]] | None = None
    response_package: dict[str, Any] | None = None
    output_artifacts: list[dict[str, Any]] | None = None
    artifacts: list[dict[str, Any]] | None = None
    verification: dict[str, Any] | None = None
    analysis_context: dict[str, Any] | None = None
    estimated_cost_bytes: int | None = None
    execution_time_ms: float | None = None
    error: str | None = None
    is_partial: bool | None = None
    requires_hitl: bool | None = None
    metadata: dict[str, Any] | None = None


class SavedAnalysisSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    source_conversation_id: str
    source_turn_id: str
    source_title: str | None = None
    source_created_at: UTCDateTime
    response: SavedAnalysisTurnResponse


class SavedAnalysisExportArtifact(BaseModel):
    artifact_key: str
    task_id: str
    title: str
    columns: list[str]
    row_count: int
    total_row_count: int
    truncated: bool


class SavedAnalysisResponse(BaseModel):
    id: str
    title: str
    source_conversation_id: str | None = None
    source_turn_id: str | None = None
    schema_version: int
    snapshot: SavedAnalysisSnapshot | None = None
    export_artifacts: list[SavedAnalysisExportArtifact] = Field(default_factory=list)
    pinned: bool
    restricted: bool = False
    created_at: UTCDateTime
    updated_at: UTCDateTime


class SavedAnalysisListResponse(BaseModel):
    items: list[SavedAnalysisResponse]
    total: int
    offset: int
    limit: int
