"""Pydantic V2 Schemas cho FastAPI Gateway Endpoints (Component 5.1).

Bao gồm các cấu trúc dữ liệu Request / Response cho:
- /api/v1/query/ask: Nhận câu hỏi, trả về kết quả hoặc trạng thái cần làm rõ / chờ phê duyệt.
- /api/v1/query/approve: Nhận quyết định phê duyệt con người (HITL).
- /api/v1/audit/logs: Xem nhật ký audit trail của hệ thống (chỉ dành cho Admin).
- /health: Trạng thái kết nối dịch vụ.
"""

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from src.models.artifacts import ArtifactBundle, QueryArtifact

# ==============================================================================
# 1. SCHEMAS CHO /api/v1/query/ask
# ==============================================================================


class AskQueryRequest(BaseModel):
    """Schema yêu cầu gửi câu hỏi phân tích dữ liệu."""

    question: str = Field(
        ...,
        min_length=1,
        description="Câu hỏi ngôn ngữ tự nhiên về dữ liệu kinh doanh / TPC-H",
        examples=["Top 5 khách hàng có tổng chi tiêu cao nhất năm 1995"],
    )
    session_id: str = Field(min_length=1, max_length=64)
    turn_id: UUID
    reference_turn_id: UUID | None = Field(
        default=None,
        description="ID lượt trợ lý (server-issued turn UUID) làm ngữ cảnh tham chiếu trong cùng conversation",
    )
    reference_analysis_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        description="ID snapshot phân tích do máy chủ cấp làm ngữ cảnh cho lần chạy mới",
    )

    @model_validator(mode="after")
    def validate_reference_source(self) -> "AskQueryRequest":
        if self.reference_turn_id is not None and self.reference_analysis_id is not None:
            raise ValueError("Chỉ được chọn một lượt hoặc một phân tích đã lưu để tham chiếu.")
        return self

    @field_validator("question")
    @classmethod
    def validate_question(cls, question: str) -> str:
        if not question.strip():
            raise ValueError("Câu hỏi không được để trống.")
        return question.strip()

    user_id: str | None = Field(default=None, deprecated=True)
    role: str | None = Field(default=None, deprecated=True)

    session_token: str | None = Field(
        default=None,
        description="Mã bí mật xác thực quyền sở hữu phiên làm việc (Session Secret Token)",
        examples=["k9e3_abc123..."],
    )


class ApprovalPreview(BaseModel):
    approval_id: str
    session_id: str
    turn_id: UUID
    task_id: str
    reason: str | None = None
    sql_preview: str
    estimated_bytes: int | None = None
    estimated_rows: int | None = None
    expires_at: str


class TraceEvent(BaseModel):
    """User-safe progress event for one pipeline turn."""

    event_id: int
    stage: str
    status: Literal[
        "running",
        "completed",
        "retrying",
        "waiting",
        "blocked",
        "failed",
        "skipped",
    ]
    message: str
    task_id: str | None = None
    task_description: str | None = None
    attempt: int | None = None
    max_attempts: int | None = None
    duration_ms: float | None = None
    attempt_id: str | None = None
    attempt_kind: str | None = None
    sql_dispatched_count: int | None = None
    active_elapsed_ms: float | None = None
    waiting_approval_ms: float | None = None
    terminal_reason: str | None = None
    created_at: str
    terminal: bool = False


class QueryResponse(BaseModel):
    """Schema phản hồi kết quả truy vấn phân tích (Kiến trúc v4.0 Evolution).

    Cấu trúc phân lớp:
    1. Single Source of Truth cho Frontend UI: `response_package` (chứa artifacts KPI, Chart, Table, Callout cùng insight).
    2. Legacy Flat Compatibility: `sql`, `data`, `columns`, `recharts_config`, `output_artifacts` (phục vụ client cũ & CLI).
    3. Pre-Flight Governance: `is_safe`, `safety_category`, `refusal_reason`, `is_ambiguous`, `clarification_question`.
    4. Execution Provenance: `tasks`, `artifacts`, `metadata`.
    5. Runtime Controls: `requires_hitl`, `estimated_cost_bytes`, `execution_time_ms`, `error`.
    """

    session_id: str = Field(description="Mã phiên làm việc")
    turn_id: UUID | None = None
    approval_id: str | None = None
    approval: ApprovalPreview | None = None
    is_partial: bool = False
    status: Literal[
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
    ] = Field(description="Trạng thái kết quả xử lý")
    question: str = Field(description="Câu hỏi gốc của người dùng")
    final_answer: str | None = Field(
        default=None,
        description="Câu trả lời tóm tắt trực diện cho người dùng (Direct Answer)",
    )

    # ==========================================================================
    # Presentation & UI Layer (Single Source of Truth v4.0)
    # ==========================================================================
    response_package: dict[str, Any] | None = Field(
        default=None,
        description="Gói phản hồi đa chiều hoàn chỉnh (Single Source of Truth cho Frontend Component Registry)",
    )

    # ==========================================================================
    # Legacy Flat Compatibility Layer (Phục vụ client v1-v3, CLI & Fallback)
    # ==========================================================================
    output_artifacts: list[dict[str, Any]] | None = Field(
        default=None,
        description="[Legacy Compat] Danh sách ArtifactItem trích xuất từ response_package.artifacts",
    )
    sql: str | None = Field(
        default=None,
        description="[Legacy Compat] Câu lệnh SELECT SQL chính đã được sinh và kiểm duyệt",
    )
    data: list[dict[str, Any]] | None = Field(
        default=None,
        description="[Legacy Compat] Dữ liệu kết quả truy vấn chính từ Data Warehouse",
    )
    columns: list[str] | None = Field(
        default=None,
        description="[Legacy Compat] Danh sách tên các cột dữ liệu chính trả về",
    )
    data_schema_version: int | None = Field(
        default=None,
        description="Phiên bản lược đồ mã hóa giá trị gốc (canonical)",
    )
    data_encoding: str | None = Field(
        default=None,
        description="Chuẩn mã hóa dữ liệu (ví dụ: 'typed-v1')",
    )
    column_types: dict[str, dict[str, Any]] | None = Field(
        default=None,
        description="Siêu dữ liệu kiểu cột/số thực tế đi kèm dữ liệu chính",
    )
    recharts_config: dict[str, Any] | None = Field(
        default=None,
        description="[Legacy Compat] Cấu hình Recharts JSON của biểu đồ chính",
    )
    insight: dict[str, Any] | str | None = Field(
        default=None,
        description="[Legacy Compat] Tóm tắt insight phân tích kinh doanh",
    )
    visualization: dict[str, Any] | None = Field(
        default=None,
        description="[Legacy Compat] Cấu hình trực quan hóa chính",
    )
    artifact_bundle: ArtifactBundle | None = Field(
        default=None,
        description="[Legacy Compat] Gói kết quả tương thích ngược",
    )

    # ==========================================================================
    # Pre-Flight Security & Clarification Layer (v4 - Phase 2.5)
    # ==========================================================================
    is_safe: bool = Field(
        default=True,
        description="Đánh dấu câu hỏi an toàn (True) hay vi phạm an ninh/ngoài miền (False)",
    )
    safety_category: str | None = Field(
        default=None,
        description="Phân loại an toàn nếu bị chặn (UNSAFE_PROMPT_INJECTION, UNSUPPORTED_OUT_OF_DOMAIN,...)",
    )
    refusal_reason: str | None = Field(
        default=None,
        description="Lý do từ chối cứng theo tiêu chuẩn Hardcoded Refusal",
    )
    is_ambiguous: bool = Field(
        default=False,
        description="Đánh dấu câu hỏi có bị mơ hồ hay không",
    )
    clarification_question: str | None = Field(
        default=None,
        description="Câu hỏi làm rõ nếu status là CLARIFICATION_REQUIRED",
    )
    suggested_options: list[str] = Field(
        default_factory=list,
        description="Danh sách các phương án gợi ý A, B, C khi câu hỏi mơ hồ",
    )

    # ==========================================================================
    # Analytics & Execution Provenance Layer
    # ==========================================================================
    intent: Literal["CONVERSATION", "ANALYTICS"] | None = Field(
        default=None,
        description="Phân luồng ý định người dùng (CONVERSATION / METADATA vs ANALYTICS)",
    )
    tasks: list[dict[str, Any]] | None = Field(
        default=None,
        description="Danh sách tóm tắt các tác vụ trong AnalysisPlan",
    )
    artifacts: list[dict[str, Any]] | list[QueryArtifact] | None = Field(
        default=None,
        description="Danh sách bằng chứng truy vấn đã thực thi (QueryArtifacts)",
    )
    trace_events: list[TraceEvent] = Field(
        default_factory=list,
        description="Các mốc pipeline đã lọc để hiển thị trong timeline người dùng",
    )
    metadata: dict[str, Any] | None = Field(
        default=None,
        description="Thông tin metadata thực thi (query_count, execution_time_ms,...)",
    )
    analysis_context: dict[str, Any] | None = Field(
        default=None,
        description="Ngữ cảnh phân tích đã chuẩn hóa và kiểm duyệt của lượt hiện tại",
    )
    response_type: Literal[
        "answer", "partial", "insufficient_data", "clarify", "blocked", "error"
    ] | None = Field(
        default=None,
        description="Phân loại mức độ hoàn tất định lượng của câu trả lời",
    )
    verification: dict[str, Any] | None = Field(
        default=None,
        description="Ledger kiểm chứng định lượng và requirement verdicts (schema_version=1)",
    )

    # ==========================================================================
    # Runtime & Governance Controls
    # ==========================================================================
    requires_hitl: bool = Field(
        default=False,
        description="Đánh dấu câu truy vấn có đang dừng chờ phê duyệt HITL hay không",
    )
    estimated_cost_bytes: int | None = Field(
        default=None,
        description="Ước tính dung lượng quét dữ liệu nếu cần duyệt chi phí",
    )
    execution_time_ms: float = Field(
        default=0.0,
        description="Tổng thời gian xử lý toàn trình (mili-giây)",
    )
    error: str | None = Field(
        default=None,
        description="Thông báo lỗi chi tiết nếu status là ERROR",
    )
    session_token: str | None = Field(
        default=None,
        description="Token bí mật xác thực phiên làm việc (dùng cho các request tiếp theo)",
    )


# ==============================================================================
# 2. SCHEMAS CHO /api/v1/query/approve
# ==============================================================================


class ApprovalRequest(BaseModel):
    """Schema yêu cầu phê duyệt hoặc từ chối câu truy vấn chờ HITL."""

    session_id: str = Field(
        ...,
        description="Mã phiên đang tạm dừng tại chốt chặn interrupt()",
    )
    turn_id: UUID
    task_id: str | None = Field(
        default=None,
        description="Mã nhiệm vụ phân tích cụ thể (tùy chọn)",
    )
    approval_id: str = Field(
        min_length=1,
        description="Mã phê duyệt duy nhất",
    )
    session_token: str | None = Field(
        default=None,
        description="Token bí mật xác thực phiên làm việc (tùy chọn nếu đã dùng header)",
    )
    approved: bool = Field(
        ...,
        description="Quyết định phê duyệt: True (Đồng ý thực thi) hoặc False (Từ chối)",
    )
    rejection_reason: str | None = Field(
        default=None,
        description="Lý do từ chối nếu approved=False",
    )


class ApprovalResponse(BaseModel):
    """Schema phản hồi kết quả sau khi gửi quyết định duyệt."""

    session_id: str = Field(description="Mã phiên làm việc")
    turn_id: UUID | None = None
    task_id: str | None = None
    turn: QueryResponse | None = None
    approval_id: str | None = Field(default=None, description="Mã phê duyệt duy nhất")
    approved: bool = Field(description="Quyết định đã được tiếp nhận")
    status: str = Field(description="Trạng thái thực thi sau phê duyệt")
    message: str = Field(description="Thông báo chi tiết")
    session_token: str | None = Field(
        default=None,
        description="Token bí mật xác thực phiên làm việc",
    )
    data: list[dict[str, Any]] | None = Field(
        default=None,
        description="Dữ liệu truy vấn trả về nếu được duyệt thành công",
    )
    columns: list[str] | None = Field(
        default=None,
        description="Danh sách cột dữ liệu trả về",
    )


# ==============================================================================
# 4. SCHEMAS CHO /api/v1/audit/logs
# ==============================================================================


class AuditLogsResponse(BaseModel):
    """Schema phản hồi nhật ký kiểm toán hệ thống (Audit Trail)."""

    total: int = Field(description="Tổng số bản ghi thỏa mãn điều kiện lọc")
    limit: int = Field(description="Số lượng bản ghi tối đa trả về")
    offset: int = Field(description="Vị trí bắt đầu đọc bản ghi")
    logs: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Danh sách các bản ghi nhật ký audit log",
    )


# ==============================================================================
# 5. SCHEMAS CHO /health
# ==============================================================================


class HealthResponse(BaseModel):
    """Schema liveness; dependency readiness nằm ở endpoint riêng."""

    status: str = Field(default="healthy", description="Trạng thái liveness của API")
    database: str = Field(
        default="not_checked",
        description="Readiness của database được báo riêng tại /ready",
    )
    version: str = Field(default="1.0.0", description="Phiên bản API Gateway")
