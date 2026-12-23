from __future__ import annotations

from datetime import UTC, date, datetime
from functools import lru_cache
from typing import Literal, Self
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Tự động nạp các biến môi trường vào os.environ cho LangChain/LangSmith
load_dotenv()


class Settings(BaseSettings):
    """Cấu hình tập trung cho AI Agent Text-to-SQL đọc từ biến môi trường (.env)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
        case_sensitive=False,
    )

    # --- Ứng Dụng (Application) ---
    app_name: str = Field(default="text2sql-agent", description="Tên ứng dụng")
    app_env: Literal["development", "production", "testing"] = Field(
        default="development", description="Môi trường chạy"
    )
    debug: bool = Field(default=True, description="Chế độ debug")
    log_level: str = Field(default="INFO", description="Mức độ log")

    # --- API Gateway ---
    api_host: str = Field(default="0.0.0.0", description="Host lắng nghe của FastAPI")
    api_port: int = Field(default=8000, description="Port chạy server")
    api_prefix: str = Field(default="/api/v1", description="Prefix đường dẫn API")
    enable_demo_auth: bool = False
    cors_origins: list[str] = Field(default_factory=list)
    public_registration_enabled: bool | None = None
    rate_limits_enabled: bool | None = None
    login_ip_limit: int = Field(default=30, ge=1)
    login_account_limit: int = Field(default=10, ge=1)
    auth_window_seconds: int = Field(default=300, ge=1)
    ai_turn_limit: int = Field(default=20, ge=1)
    ai_window_seconds: int = Field(default=3600, ge=1)
    rate_limit_max_keys: int = Field(default=10000, ge=2)
    jwt_secret_key: str = Field(repr=False, description="Khóa ký JWT từ môi trường")
    jwt_algorithm: str = Field(default="HS256", description="Thuật toán mã hóa JWT")
    jwt_access_token_expire_minutes: int = Field(
        default=1440,
        description="Thời hạn sống của JWT Access Token tính theo phút (1440p = 24h)",
    )

    # --- LLM Providers & Tiering Strategy ---
    llm_provider: Literal["openai", "gemini", "deepseek", "mistral"] = Field(
        default="openai", description="Nhà cung cấp LLM mặc định"
    )
    # 1. OpenAI
    openai_api_key: str | None = Field(default=None, description="Khóa API OpenAI")
    openai_tier1_model: str = Field(
        default="gpt-4o", description="Model Tier 1 của OpenAI"
    )
    openai_tier2_model: str = Field(
        default="gpt-4o-mini", description="Model Tier 2 của OpenAI"
    )

    # 2. Google Gemini
    gemini_api_key: str | None = Field(
        default=None, description="Khóa API Google Gemini"
    )
    gemini_tier1_model: str = Field(
        default="gemini-1.5-pro", description="Model Tier 1 của Google Gemini"
    )
    gemini_tier2_model: str = Field(
        default="gemini-1.5-flash", description="Model Tier 2 của Google Gemini"
    )

    # 3. DeepSeek
    deepseek_api_key: str | None = Field(default=None, description="Khóa API DeepSeek")
    deepseek_base_url: str = Field(
        default="https://api.deepseek.com/v1",
        description="Base URL của DeepSeek API",
    )
    deepseek_tier1_model: str = Field(
        default="deepseek-reasoner", description="Model Tier 1 của DeepSeek"
    )
    deepseek_tier2_model: str = Field(
        default="deepseek-chat", description="Model Tier 2 của DeepSeek"
    )

    # 4. Mistral AI
    mistral_api_key: str | None = Field(default=None, description="Khóa API Mistral AI")
    mistral_tier1_model: str = Field(
        default="mistral-large-latest", description="Model Tier 1 của Mistral AI"
    )
    mistral_tier2_model: str = Field(
        default="mistral-small-latest", description="Model Tier 2 của Mistral AI"
    )

    # Tier 1 & 2 Models: Nếu để None hoặc rỗng, sẽ tự động phân giải theo provider được chọn
    tier1_model: str | None = Field(
        default=None,
        description="Model mạnh mẽ cho SQL Generator (nếu không set sẽ lấy theo provider)",
    )
    tier2_model: str | None = Field(
        default=None,
        description="Model nhẹ tối ưu chi phí (nếu không set sẽ lấy theo provider)",
    )

    @model_validator(mode="after")
    def resolve_tier_models(self) -> Self:
        provider_defaults = {
            "openai": (self.openai_tier1_model, self.openai_tier2_model),
            "gemini": (self.gemini_tier1_model, self.gemini_tier2_model),
            "deepseek": (self.deepseek_tier1_model, self.deepseek_tier2_model),
            "mistral": (self.mistral_tier1_model, self.mistral_tier2_model),
        }
        default_t1, default_t2 = provider_defaults.get(
            self.llm_provider, (self.openai_tier1_model, self.openai_tier2_model)
        )
        if not self.tier1_model:
            self.tier1_model = default_t1
        if not self.tier2_model:
            self.tier2_model = default_t2
        return self

    @property
    def demo_auth_enabled(self) -> bool:
        return self.enable_demo_auth and self.app_env in {"development", "testing"}

    @property
    def registration_enabled(self) -> bool:
        if self.public_registration_enabled is not None:
            return self.public_registration_enabled
        return self.app_env != "production"

    @property
    def enforce_rate_limits(self) -> bool:
        if self.rate_limits_enabled is not None:
            return self.rate_limits_enabled
        return self.app_env == "production"

    @property
    def allowed_cors_origins(self) -> list[str]:
        if self.cors_origins or self.app_env == "production":
            return self.cors_origins
        return ["http://localhost:3000", "http://127.0.0.1:3000"]

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, origins: list[str]) -> list[str]:
        result = []
        for origin in origins:
            try:
                parsed = urlsplit(origin)
                port = parsed.port
            except ValueError as exc:
                raise ValueError("Invalid CORS origin") from exc
            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or "*" in origin
                or any(c.isspace() for c in origin)
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path not in {"", "/"}
                or "?" in origin
                or "#" in origin
                or port == 0
            ):
                raise ValueError("CORS origins must be explicit HTTP(S) origins")
            result.append(origin.rstrip("/"))
        return list(dict.fromkeys(result))

    @model_validator(mode="after")
    def validate_production_security(self) -> Self:
        key = self.jwt_secret_key.strip()
        if not key:
            raise ValueError("JWT_SECRET_KEY phải được cấp từ môi trường.")
        if self.app_env == "production":
            if any(not origin.startswith("https://") for origin in self.cors_origins):
                raise ValueError("Production CORS origins must use HTTPS")
            if self.enable_demo_auth:
                raise ValueError("ENABLE_DEMO_AUTH phải tắt trong production.")
            # Những giá trị mẫu từng có trong settings và Docker Compose.
            legacy_keys = {
                "dev_super_secret_jwt_key_2026_change_in_prod",
                "querypilot_jwt_secret_key_production_2026_min_32_characters",
            }
            if len(key.encode("utf-8")) < 32 or key in legacy_keys:
                raise ValueError(
                    "JWT_SECRET_KEY production phải dùng khóa riêng từ 32 byte."
                )
        return self

    llm_temperature: float = Field(
        default=0.0,
        ge=0.0,
        le=2.0,
        description="Nhiệt độ sinh LLM (0.0 cho SQL tất định)",
    )
    llm_max_tokens: int = Field(
        default=2048, gt=0, description="Số token tối đa sinh ra"
    )

    # --- Database & Warehouse ---
    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/app.db",
        description="Đường dẫn Database URL cho Application DB (SQLite dev, PostgreSQL prod)",
    )
    checkpoints_db_path: str = Field(
        default="./data/checkpoints.sqlite",
        description="Đường dẫn file SQLite lưu trữ LangGraph checkpoints bền vững",
    )
    duckdb_path: str = Field(
        default="./data/tpch.duckdb",
        description="Đường dẫn file DuckDB local (chuẩn TPC-H 8 bảng)",
    )
    duckdb_expected_sha256: str | None = Field(
        default=None,
        description="SHA-256 bắt buộc cho warehouse DuckDB trong production",
    )
    pending_approvals_db_path: str = Field(
        default="./data/pending_approvals.sqlite",
        description="Đường dẫn SQLite lưu trữ bền vững pending approvals và session ownership",
    )
    bigquery_project: str | None = Field(
        default=None, description="Google Cloud Project ID"
    )
    bigquery_dataset: str | None = Field(
        default=None, description="BigQuery Dataset ID"
    )

    # --- Governance & Guardrails ---
    default_row_limit: int = Field(
        default=1000, gt=0, description="Giới hạn số dòng tối đa cho phép trả về"
    )
    max_retries: int = Field(
        default=3,
        gt=0,
        description="Số lần tối đa tự sửa lỗi SQL khi gặp ngoại lệ (được clamp tối đa 3 ở runtime theo guardrail)",
    )
    max_bytes_scanned: int = Field(
        default=1073741824,
        gt=0,
        description="Ngưỡng dung lượng quét tối đa (1GB = 1073741824 bytes)",
    )
    query_timeout_seconds: int = Field(
        default=30,
        gt=0,
        description="Thời gian timeout tối đa cho 1 truy vấn SQL (giây)",
    )
    supervisor_tool_call_limit: int = Field(
        default=20,
        gt=0,
        description="Giới hạn số lần gọi công cụ (tool calls) tối đa cho Supervisor trong một lần chạy",
    )
    supervisor_tool_call_thread_limit: int = Field(
        default=100,
        gt=0,
        description="Giới hạn số lần gọi công cụ (tool calls) tối đa cho Supervisor trong toàn bộ thread",
    )
    supervisor_model_call_limit: int = Field(
        default=20,
        gt=0,
        description="Giới hạn số lần gọi LLM (model calls) tối đa cho Supervisor trong một lần chạy",
    )
    supervisor_model_call_thread_limit: int = Field(
        default=100,
        gt=0,
        description="Giới hạn số lần gọi LLM (model calls) tối đa cho Supervisor trong toàn bộ thread",
    )
    max_conversation_history_messages: int = Field(
        default=40,
        gt=0,
        description="Ngưỡng số lượng tin nhắn tối đa kích hoạt tóm tắt để tránh tràn context window",
    )
    keep_recent_messages: int = Field(
        default=20,
        gt=0,
        description="Số lượng tin nhắn hội thoại gần nhất được giữ nguyên vẹn khi tóm tắt",
    )
    enable_context_summarization: bool = Field(
        default=True,
        description="Bật/tắt tính năng tự động tóm tắt ngữ cảnh cũ khi hội thoại kéo dài nhiều lượt",
    )

    # --- Dynamic Risk-based HITL Gatekeeper Policy ---
    hitl_enabled: bool = Field(
        default=True,
        description="Bật/tắt cơ chế đánh giá rủi ro và phê duyệt Human-In-The-Loop (HITL)",
    )
    sql_run_approval_ttl_seconds: int = Field(
        default=900,
        gt=0,
        description="Thời hạn xác nhận truy vấn SQL viết tay (giây)",
    )
    hitl_lease_timeout_seconds: int = Field(
        default=60,
        gt=0,
        description="Thời gian timeout (giây) cho lease trạng thái PROCESSING trước khi cho phép reclaim",
    )
    hitl_budget_ratio_threshold: float = Field(
        default=0.4,
        ge=0.0,
        le=1.0,
        description="Tỷ lệ dung lượng quét so với max_bytes_scanned kích hoạt HITL (mặc định: 0.4 = 40%)",
    )
    hitl_rows_threshold: int = Field(
        default=1_500_000,
        ge=0,
        description="Số lượng dòng quét ước tính tối đa cho phép chạy tự động mà không cần duyệt HITL",
    )
    hitl_heavy_tables: str = Field(
        default="lineitem,orders,partsupp",
        description="Danh sách các bảng kích thước lớn (Heavy Tables) phân tách bằng dấu phẩy, cấu hình linh hoạt theo từng DB",
    )
    hitl_time_columns: str = Field(
        default="o_orderdate,l_shipdate,l_commitdate,l_receiptdate",
        description="Danh sách các cột phân vùng / mốc thời gian dùng để kiểm tra tính đầy đủ của bộ lọc WHERE",
    )

    @property
    def heavy_tables_set(self) -> set[str]:
        """Tập hợp các bảng lớn có rủi ro chi phí cao (chuẩn hóa viết thường)."""
        return {
            t.strip().lower() for t in self.hitl_heavy_tables.split(",") if t.strip()
        }

    @property
    def time_columns_set(self) -> set[str]:
        """Tập hợp tên các cột thời gian/phân vùng để kiểm tra điều kiện lọc (chuẩn hóa viết thường)."""
        return {
            c.strip().lower() for c in self.hitl_time_columns.split(",") if c.strip()
        }

    # --- Analytics Subagent & Multi-Query Budget (Architecture v4.0) ---
    llm_call_timeout_seconds: float = Field(
        default=45.0,
        gt=0.0,
        le=120.0,
        description="Giới hạn timeout mỗi lần gọi provider LLM (giây)",
    )
    warehouse_cleanup_grace_seconds: float = Field(
        default=2.0,
        gt=0.0,
        le=30.0,
        description="Thời gian chờ cleanup/join worker local sau khi interrupt query warehouse (giây)",
    )
    warehouse_explain_timeout_seconds: float = Field(
        default=5.0,
        gt=0.0,
        le=30.0,
        description="Giới hạn timeout cho lệnh EXPLAIN/dry-run (giây)",
    )
    duckdb_max_bytes_scanned: int | None = Field(
        default=None,
        gt=0,
        description="Ghi đè hard byte cap riêng cho DuckDB (nếu None dùng max_bytes_scanned)",
    )
    duckdb_hitl_rows_threshold: int | None = Field(
        default=None,
        ge=0,
        description="Ghi đè ngưỡng số dòng kích hoạt HITL riêng cho DuckDB (nếu None dùng hitl_rows_threshold)",
    )
    bigquery_max_bytes_scanned: int | None = Field(
        default=None,
        gt=0,
        description="Ghi đè hard byte cap riêng cho BigQuery (nếu None dùng max_bytes_scanned)",
    )
    bigquery_hitl_rows_threshold: int | None = Field(
        default=None,
        ge=0,
        description="Ghi đè ngưỡng số dòng kích hoạt HITL riêng cho BigQuery (nếu None dùng hitl_rows_threshold)",
    )
    max_analysis_tasks: int = Field(
        default=3,
        ge=1,
        le=3,
        description="Số lượng nhiệm vụ tối đa được phân rã trong một kế hoạch phân tích AnalysisPlan (tối đa 3 theo architecture v4)",
    )
    max_analysis_queries: int = Field(
        default=5,
        gt=0,
        description="Số lượng truy vấn SQL tối đa được phép chạy trong một phiên phân tích (bao gồm retry)",
    )
    max_analysis_runtime_seconds: int = Field(
        default=120,
        gt=0,
        description="Thời gian tối đa (giây) cho toàn bộ phiên phân tích dữ liệu đa truy vấn",
    )

    def effective_max_bytes(self, engine_kind: str = "duckdb") -> int:
        kind = (engine_kind or "duckdb").strip().lower()
        if kind == "bigquery" and self.bigquery_max_bytes_scanned is not None:
            return self.bigquery_max_bytes_scanned
        if kind == "duckdb" and self.duckdb_max_bytes_scanned is not None:
            return self.duckdb_max_bytes_scanned
        return self.max_bytes_scanned

    def effective_hitl_rows_threshold(self, engine_kind: str = "duckdb") -> int:
        kind = (engine_kind or "duckdb").strip().lower()
        if kind == "bigquery" and self.bigquery_hitl_rows_threshold is not None:
            return self.bigquery_hitl_rows_threshold
        if kind == "duckdb" and self.duckdb_hitl_rows_threshold is not None:
            return self.duckdb_hitl_rows_threshold
        return self.hitl_rows_threshold

    # --- Observability & Execution Traces ---
    enable_trace_logging: bool = Field(
        default=True,
        description="Bật/tắt tính năng lưu vết thực thi các Subagents vào thư mục outputs/",
    )
    trace_output_dir: str = Field(
        default="outputs",
        description="Đường dẫn thư mục lưu vết thực thi phiên truy vấn",
    )

    # --- Analytics Business Clock ---
    analytics_reference_date: date | None = Field(
        default=None,
        description="Ngày tham chiếu nghiệp vụ cố định cho kỳ tương đối (YYYY-MM-DD); None sẽ lấy theo analytics_timezone",
    )
    analytics_timezone: str = Field(
        default="UTC",
        description="Múi giờ IANA chuẩn dùng khi suy diễn ngày hiện tại (mặc định UTC)",
    )

    @field_validator("analytics_timezone")
    @classmethod
    def validate_analytics_timezone(cls, value: str) -> str:
        tz = value.strip()
        if not tz:
            raise ValueError(
                "ANALYTICS_TIMEZONE không được để trống; hãy cấu hình 'UTC' hoặc múi giờ IANA hợp lệ."
            )
        if tz.upper() == "UTC":
            return "UTC"
        try:
            ZoneInfo(tz)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(
                f"Múi giờ ANALYTICS_TIMEZONE '{tz}' không hợp lệ hoặc thiếu tzdata; "
                "hãy dùng 'UTC' hoặc cài tzdata và khai báo tên IANA hợp lệ."
            ) from exc
        return tz

    # --- LangSmith Tracing & Observability ---
    langchain_tracing_v2: bool = Field(
        default=False, description="Bật/tắt tính năng LangSmith Tracing v2"
    )
    langchain_api_key: str | None = Field(
        default=None, description="Khóa API của LangSmith"
    )
    langchain_project: str = Field(
        default="text2sql-agent", description="Tên project lưu vết trên LangSmith"
    )
    langchain_endpoint: str = Field(
        default="https://api.smith.langchain.com",
        description="Endpoint của LangSmith API",
    )


def resolve_business_reference_clock(
    settings: Settings | None = None,
) -> tuple[date, str]:
    """Chốt một lần ngày tham chiếu nghiệp vụ và múi giờ cấu hình cho mỗi turn."""
    cfg = settings or get_settings()
    tz = cfg.analytics_timezone
    if cfg.analytics_reference_date is not None:
        return cfg.analytics_reference_date, tz
    tzinfo = UTC if tz == "UTC" else ZoneInfo(tz)
    return datetime.now(tzinfo).date(), tz


@lru_cache
def get_settings() -> Settings:
    """Hàm singleton lấy đối tượng cấu hình Settings được cache qua lru_cache."""
    return Settings()
