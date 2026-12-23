from typing import Any, Literal, NotRequired, TypedDict

from pydantic import BaseModel, Field, model_validator

from src.models.artifacts import (
    AnalysisPlan,
    ArtifactBundle,
    EvidenceEvaluation,
    InputPreflightEvaluation,
    PreflightDecision,
    PreflightDecisionType,
    QueryArtifact,
    ResponsePackage,
    SafetyCategory,
)
from src.models.rbac import UserContext


class ClarificationResult(BaseModel):
    """Kết quả phân tích độ rõ ràng của câu hỏi người dùng."""

    needs_clarification: bool = Field(
        description="True nếu câu hỏi thiếu điều kiện lọc cốt lõi"
    )
    reason: str | None = Field(
        default=None, description="Lý do câu hỏi bị đánh giá là mơ hồ"
    )
    clarification_question: str | None = Field(
        default=None, description="Câu hỏi làm rõ gợi ý cho người dùng"
    )
    suggested_options: list[str] = Field(
        default_factory=list,
        description="Danh sách các tùy chọn gợi ý (A, B, C...)",
    )

    @property
    def is_ambiguous(self) -> bool:
        """Alias tương thích cho needs_clarification."""
        return self.needs_clarification


class SchemaContextResult(BaseModel):
    """Kết quả trích xuất ngữ cảnh lược đồ từ Schema & Value Retriever Subagent."""

    selected_tables: list[str] = Field(
        default_factory=list,
        description="Danh sách các bảng TPC-H liên quan được chọn lọc",
    )
    join_conditions: list[str] = Field(
        default_factory=list,
        description="Các điều kiện JOIN chuẩn giữa các bảng được chọn",
    )
    categorical_filters: dict[str, str] = Field(
        default_factory=dict,
        description="Từ điển các giá trị phân loại danh mục ánh xạ từ câu hỏi (ví dụ: {'c_mktsegment': 'BUILDING'})",
    )
    metric_formulas: list[str] = Field(
        default_factory=list,
        description="Danh sách các công thức tính toán chỉ số nghiệp vụ chuẩn (dbt semantic metrics)",
    )
    context_markdown: str = Field(
        description="Chuỗi Markdown cô đọng chứa DDL, JOIN, và Categorical context đưa vào prompt cho SQL Generator"
    )


class SQLGenerationResult(BaseModel):
    """Kết quả sinh câu lệnh SQL từ SQL Generator Subagent."""

    sql: str = Field(
        description="Câu lệnh SELECT SQL thuần túy, tuyệt đối không bọc markdown ```sql ```"
    )
    dialect: Literal["duckdb", "bigquery"] = Field(
        default="duckdb",
        description="Dialect của câu lệnh SQL (mặc định: duckdb)",
    )
    explanation: str = Field(
        description="Tóm tắt ngắn gọn logic truy vấn và các bước tính toán"
    )
    assumptions: list[str] = Field(
        default_factory=list,
        description="Các giả định ngầm định được áp dụng (nếu có)",
    )


class DiagnosticResult(BaseModel):
    """Kết quả chẩn đoán lỗi có cấu trúc từ Error Diagnostic Agent."""

    error_category: Literal[
        "AST_VIOLATION",
        "RBAC_VIOLATION",
        "COST_EXCEEDED",
        "DB_RUNTIME_ERROR",
        "TIMEOUT",
        "HITL_REJECTED",
        "UNKNOWN_ERROR",
    ] = Field(description="Phân loại lỗi kỹ thuật chính")
    root_cause: str = Field(description="Nguyên nhân cốt lõi gây ra lỗi truy vấn SQL")
    offending_entity: str | None = Field(
        default=None,
        description="Tên cột, bảng, hoặc từ khóa cấm vi phạm (ví dụ: 'c_phone')",
    )
    suggested_fix: str = Field(
        description="Hướng dẫn sửa kỹ thuật cụ thể cho SQL Generator"
    )
    actionable_feedback: str = Field(
        description="Đoạn văn bản tóm tắt 2-3 câu nạp trực tiếp vào prompt retry của SQL Generator"
    )


class SelfCorrectionResult(BaseModel):
    """Kết quả thực thi vòng lặp tự sửa lỗi Bounded Self-Correction."""

    success: bool = Field(
        description="True nếu truy vấn SQL hợp lệ và thực thi thành công"
    )
    sql: str = Field(
        description="Câu lệnh SQL cuối cùng (thành công hoặc lần thử cuối)"
    )
    data: list[dict[str, Any]] | None = Field(
        default=None, description="Dữ liệu kết quả truy vấn"
    )
    columns: list[str] | None = Field(
        default=None, description="Danh sách các cột kết quả"
    )
    retry_count: int = Field(default=0, description="Số lần đã thử lại sửa lỗi")
    explanation: str | None = Field(
        default=None, description="Giải thích logic truy vấn"
    )
    error_message: str | None = Field(
        default=None, description="Thông báo lỗi nếu thất bại"
    )
    error_type: str | None = Field(
        default=None, description="Mã phân loại lỗi kỹ thuật"
    )
    actionable_feedback: str | None = Field(
        default=None, description="Chỉ dẫn sửa lỗi từ lần thất bại cuối"
    )
    diagnostic_result: DiagnosticResult | None = Field(
        default=None, description="Kết quả chẩn đoán lỗi chi tiết"
    )
    execution_time_ms: float = Field(default=0.0, description="Thời gian thực thi (ms)")
    bytes_scanned: int = Field(default=0, description="Dung lượng dữ liệu quét (bytes)")
    history: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Lịch sử các lần thử và phản hồi lỗi",
    )


class RechartsConfig(BaseModel):
    """Cấu hình render biểu đồ Recharts trả về cho Frontend UI."""

    chart_type: Literal["bar", "line", "area", "pie", "table"] = Field(
        description="Loại biểu đồ trực quan hóa"
    )
    title: str = Field(description="Tiêu đề biểu đồ")
    x_axis: str = Field(description="Tên trường dữ liệu cho trục hoành (X)")
    y_axis: list[str] | str = Field(
        description="Tên trường (hoặc danh sách trường) dữ liệu cho trục tung (Y)"
    )
    description: str | None = Field(
        default=None, description="Mô tả ngắn gọn về biểu đồ"
    )


class SynthesizerResult(BaseModel):
    """Kết quả phân tích dữ liệu, diễn giải insight và cấu hình biểu đồ từ Response Synthesizer Subagent.

    .. deprecated:: Architecture v4.0 (Phase 3)
        Khuyến nghị sử dụng Composable ResponsePackage thay thế.
    """

    chart_type: Literal["bar", "line", "pie", "area", "table"] = Field(
        default="table",
        description="Loại biểu đồ trực quan hóa được đề xuất",
    )
    recharts_config: dict[str, Any] = Field(
        default_factory=dict,
        description="Cấu hình JSON chi tiết cho Recharts Frontend (x_key, y_keys, series_labels, title...)",
    )
    business_insight: str = Field(
        description="2-3 câu diễn giải số liệu nổi bật bằng tiếng Việt, nêu rõ con số cụ thể và xu hướng",
    )
    summary_metrics: dict[str, Any] = Field(
        default_factory=dict,
        description="Các giá trị tổng hợp định lượng cốt lõi (ví dụ: total_revenue, top_segment, max_value, count)",
    )

    @model_validator(mode="after")
    def sync_chart_type(self) -> "SynthesizerResult":
        """Đồng bộ chart_type vào recharts_config nhằm triệt tiêu mâu thuẫn hai thuộc tính."""
        if (
            isinstance(self.recharts_config, dict)
            and "chart_type" not in self.recharts_config
        ):
            self.recharts_config["chart_type"] = self.chart_type
        return self


class ControlPipelineInput(TypedDict, total=False):
    """Input đầu vào cho LangGraph Control Pipeline."""

    sql: str
    user_context: UserContext
    session_id: str
    question: str | None
    hitl_required: bool
    hitl_approved: bool | None
    approved_sql: str | None
    defer_hitl: bool
    skip_diagnostics: bool
    manual_sql: bool
    expected_source_identity: dict[str, Any] | None
    expected_snapshot: dict[str, Any] | None
    query_budget: Any
    attempt_id: str | None
    analysis_plan_id: str | None
    analysis_task_id: str | None
    processing_approval_id: str | None
    processing_owner: str | None
    skip_semantic_validation: bool


class ControlPipelineOutput(TypedDict):
    """Kết quả đầu ra từ LangGraph Control Pipeline."""

    is_valid: bool
    status: Literal[
        "SUCCESS",
        "BLOCKED_AST",
        "BLOCKED_RBAC",
        "BLOCKED_COST",
        "BLOCKED_HITL",
        "DB_ERROR",
        "TIMEOUT",
        "SEMANTIC_ERROR",
    ]
    error_type: str | None
    error_message: str | None
    actionable_feedback: str | None
    diagnostic_result: DiagnosticResult | None
    data: list[dict[str, Any]] | None
    columns: list[str] | None
    row_count: int
    tables_used: list[str]
    columns_used: list[str]
    bytes_scanned: int
    execution_time_ms: float
    hitl_required: bool | None
    hitl_reason: str | None
    semantic_validation: NotRequired[dict[str, Any]]
    sanitized_sql: NotRequired[str]
    estimated_rows: NotRequired[int | None]
    data_schema_version: NotRequired[int | None]
    data_encoding: NotRequired[str | None]
    column_types: NotRequired[dict[str, dict[str, Any]]]
    invalidation_reason: NotRequired[str | None]
    captured_source_identity: NotRequired[dict[str, Any] | None]
    budget_terminal_reason: NotRequired[str | None]
    worker_state: NotRequired[str | None]
    connector_quarantined: NotRequired[bool]


class ControlState(TypedDict, total=False):
    """Trạng thái nội bộ của Subgraph LangGraph Control Pipeline."""

    sql: str
    question: str | None
    user_context: UserContext
    session_id: str
    schema_context: str | None

    # Trạng thái xử lý và phân loại lỗi
    status: Literal[
        "SUCCESS",
        "BLOCKED_AST",
        "BLOCKED_RBAC",
        "BLOCKED_COST",
        "BLOCKED_HITL",
        "DB_ERROR",
        "TIMEOUT",
        "SEMANTIC_ERROR",
    ]
    error_type: str | None
    error_message: str | None
    execution_time_ms: float

    # Kết quả kiểm duyệt AST
    ast_valid: bool
    tables_used: list[str]
    columns_used: list[str]
    has_star: bool

    # Kết quả kiểm duyệt RBAC
    rbac_valid: bool

    # Kết quả kiểm duyệt Chi phí (Cost Guard)
    cost_valid: bool
    estimated_bytes: int
    estimated_rows: int | None
    approved_sql: str | None
    defer_hitl: bool
    skip_diagnostics: bool
    manual_sql: bool
    expected_source_identity: dict[str, Any] | None
    expected_snapshot: dict[str, Any] | None
    invalidation_reason: str | None
    captured_source_identity: dict[str, Any] | None
    query_budget: Any
    attempt_id: str | None
    analysis_plan_id: str | None
    analysis_task_id: str | None
    processing_approval_id: str | None
    processing_owner: str | None
    skip_semantic_validation: bool
    budget_terminal_reason: str | None
    worker_state: str | None
    connector_quarantined: bool

    # Phê duyệt người dùng (HITL interrupt)
    hitl_required: bool
    hitl_approved: bool | None
    hitl_resumed: bool
    hitl_reason: str | None

    # Chẩn đoán lỗi thông minh (Error Diagnostic Agent)
    actionable_feedback: str | None
    diagnostic_result: DiagnosticResult | None

    # Kết quả thực thi
    execution_result: ControlPipelineOutput | None


class AgentState(TypedDict, total=False):
    """Trạng thái tổng thể của Master Supervisor Agent Graph."""

    session_id: str
    user_context: UserContext
    question: str

    # Khâu Pre-flight Guardrails & Clarification
    preflight_decision: PreflightDecision | None
    is_safe: bool
    safety_category: str | None
    refusal_reason: str | None
    needs_clarification: bool
    clarification_question: str | None
    clarification_options: list[str] | None

    # Khâu Schema Retrieval
    schema_context: str | None

    # Khâu SQL Generation & Self-correction
    draft_sql: str | None
    retry_count: int
    error_context: str | None
    diagnostic_result: DiagnosticResult | None

    # Khâu Thực thi và Kiểm soát (Control Pipeline)
    query_result: ControlPipelineOutput | None
    query_artifact: QueryArtifact | None
    hitl_approved: bool | None

    # Khâu Phản hồi và Trực quan hóa
    response_insight: str | None
    visualization_config: dict[str, Any] | None
    artifact_bundle: ArtifactBundle | None
    response_package: ResponsePackage | None


class AnalyticsState(TypedDict, total=False):
    """Trạng thái luân chuyển bên trong Analytics Subgraph (Kiến trúc v4.1)."""

    question: str
    original_question: str
    analysis_context: dict[str, Any] | None
    requirements: list[dict[str, Any]]
    business_reference_date: str | None
    analytics_timezone: str | None
    turn_resolution: dict[str, Any] | None
    analysis_mode: Literal["DIRECT", "MULTI_STEP"] | None
    user_context: UserContext
    session_id: str
    plan: AnalysisPlan | None
    artifacts: list[QueryArtifact]
    expected_source_identity: dict[str, Any] | None
    expected_snapshot: dict[str, Any] | None
    invalidation_reason: str | None
    query_budget: Any
    budget_terminal_reason: str | None
    current_evaluation: EvidenceEvaluation | None
    insight: str | None
    visualization: dict[str, Any] | None
    response_package: ResponsePackage | None
    verification: dict[str, Any] | None
    response_type: str | None
    derived_tables: list[Any]
    status: Literal["COMPLETED", "PARTIAL", "FAILED"]
    error_message: str | None


__all__ = [
    "AgentState",
    "AnalyticsState",
    "ClarificationResult",
    "ControlPipelineInput",
    "ControlPipelineOutput",
    "ControlState",
    "DiagnosticResult",
    "InputPreflightEvaluation",
    "PreflightDecision",
    "PreflightDecisionType",
    "RechartsConfig",
    "SQLGenerationResult",
    "SafetyCategory",
    "SchemaContextResult",
    "SelfCorrectionResult",
    "SynthesizerResult",
]
