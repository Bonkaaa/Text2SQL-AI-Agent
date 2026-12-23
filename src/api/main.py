"""FastAPI Application Entrypoint (Component 5.1).

Cung cấp:
- Khởi tạo ứng dụng FastAPI với Lifespan event (Warmup DuckDB TPC-H database).
- Cấu hình Middleware CORS kết nối Next.js Frontend.
- Đăng ký các API Routers (/api/v1/query, /api/v1/audit).
- Cung cấp endpoints kiểm tra sức khỏe (/health, /api/v1/health).
- Chuẩn hóa xử lý lỗi ngoại lệ toàn cục.
"""

import asyncio
import hashlib
import logging
import sqlite3
from collections.abc import AsyncGenerator
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path
from typing import Any

import duckdb
from fastapi import FastAPI, Request, status
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from src.agents.control_pipeline.pending_store import get_pending_store
from src.agents.supervisor import (
    get_shared_async_checkpointer,
    get_supervisor_agent_singleton,
    reset_supervisor_agent_singleton,
    set_shared_async_checkpointer,
)
from src.api.routes import (
    analyses_router,
    audit_router,
    auth_router,
    conversations_router,
    dashboard_router,
    query_router,
    saved_queries_router,
)
from src.api.routes.data_dictionary import router as data_dictionary_router
from src.api.routes.history import router as history_router
from src.api.routes.notifications import router as notifications_router
from src.api.routes.sql_runs import router as sql_runs_router
from src.api.routes.warehouse import router as warehouse_router
from src.config import get_settings
from src.database import Base, get_engine, init_db
from src.database.session import dispose_database
from src.models.api_schemas import HealthResponse
from src.services.llm_service import llm_configuration_ready
from src.utils.db_connector import close_duckdb_connector, open_duckdb_connection
from src.utils.tpch_seeder import TPCH_TABLES, seed_tpch_data, verify_tpch_tables

logger = logging.getLogger(__name__)


# ==============================================================================
# 1. LIFESPAN CONTEXT MANAGER
# ==============================================================================


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, Any]:
    """Quản lý vòng đời khởi động và tắt ứng dụng FastAPI.

    - Khởi động: Kiểm tra / nạp dữ liệu mẫu TPC-H (8 bảng) vào DuckDB nếu chưa có.
    - Dọn dẹp: Đóng các kết nối khi ứng dụng dừng hoạt động.
    """
    settings = get_settings()
    logger.info("Đang khởi động FastAPI Gateway (%s)...", settings.app_env)

    try:
        _initialize_warehouse(settings.duckdb_path)
    except (OSError, RuntimeError, duckdb.DatabaseError) as exc:
        logger.warning("Cảnh báo khi khởi tạo DuckDB trong lifespan: %s", exc)

    try:
        # Khởi tạo Application Database và seed persona khi bật demo
        app.state.application_database_initialized = False
        await init_db()
        app.state.application_database_initialized = True
        logger.info("Khởi tạo Application Database (SQLAlchemy 2.0 Async) thành công.")
    except (OSError, RuntimeError, ValueError, SQLAlchemyError) as exc:
        logger.error(
            "Application Database chưa khởi tạo được; backend sẽ sống nhưng chưa sẵn sàng (%s).",
            type(exc).__name__,
        )

    # Khởi tạo Checkpointer AsyncSqliteSaver và Supervisor Graph singleton cho vòng đời ứng dụng
    async with AsyncExitStack() as stack:
        try:
            db_path = Path(settings.checkpoints_db_path).resolve()
            db_path.parent.mkdir(parents=True, exist_ok=True)
            async_saver = await stack.enter_async_context(
                AsyncSqliteSaver.from_conn_string(str(db_path))
            )
            await async_saver.setup()
        except (OSError, RuntimeError, ValueError, sqlite3.Error) as exc:
            async_saver = None
            logger.error(
                "Checkpointer chưa sẵn sàng; backend sẽ sống nhưng chưa sẵn sàng (%s).",
                type(exc).__name__,
            )

        if async_saver is not None:
            set_shared_async_checkpointer(async_saver)
            try:
                get_supervisor_agent_singleton()
                logger.info(
                    "Khởi tạo Supervisor Agent Graph và AsyncSqliteSaver thành công trong lifespan."
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Không thể tiền khởi tạo Supervisor Graph trong lifespan (sẽ khởi tạo lười/lazy khi có API key hợp lệ): %s",
                    exc,
                )
        else:
            set_shared_async_checkpointer(None)

        try:
            yield
        finally:
            set_shared_async_checkpointer(None)
            reset_supervisor_agent_singleton()
            app.state.application_database_initialized = None
            close_duckdb_connector()
            await dispose_database()
            logger.info("Dọn dẹp AsyncSqliteSaver và Supervisor Graph khi shutdown.")


# ==============================================================================
# 2. KHỞI TẠO FASTAPI APP
# ==============================================================================

settings = get_settings()

app = FastAPI(
    title="Text-to-SQL AI Agent Self-Service Analytics API",
    description=(
        "Hệ thống AI Agent Text-to-SQL Self-Service Analytics cho dữ liệu doanh nghiệp "
        "(Chuẩn TPC-DS Benchmark - 24 bảng). Tích hợp DeepAgents Supervisor, LangGraph Control Pipeline, "
        "và Recharts JSON Visualization."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# Cấu hình CORS Middleware cho phép kết nối từ Next.js Web Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==============================================================================
# 3. GLOBAL EXCEPTION HANDLERS
# ==============================================================================


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> Response:
    if request.url.path.startswith(f"{settings.api_prefix}/auth/"):
        return JSONResponse(
            status_code=422,
            content={
                "detail": [
                    {key: error[key] for key in ("type", "loc", "msg")}
                    for error in exc.errors()
                ]
            },
        )
    return await request_validation_exception_handler(request, exc)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Bắt và chuẩn hóa mọi ngoại lệ chưa được xử lý thành phản hồi JSON có cấu trúc."""
    logger.exception("Ngoại lệ chưa xử lý tại %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "INTERNAL_SERVER_ERROR",
            "detail": str(exc) if settings.debug else "Đã xảy ra lỗi máy chủ nội bộ.",
            "path": request.url.path,
        },
    )


# ==============================================================================
# 4. ĐĂNG KÝ ROUTERS & HEALTH CHECK
# ==============================================================================

# Đăng ký các routers với tiền tố api_prefix (mặc định: /api/v1)
app.include_router(auth_router, prefix=settings.api_prefix)
app.include_router(conversations_router, prefix=settings.api_prefix)
app.include_router(analyses_router, prefix=settings.api_prefix)
app.include_router(query_router, prefix=settings.api_prefix)
app.include_router(audit_router, prefix=settings.api_prefix)
app.include_router(saved_queries_router, prefix=settings.api_prefix)
app.include_router(dashboard_router, prefix=settings.api_prefix)
app.include_router(data_dictionary_router, prefix=settings.api_prefix)
app.include_router(notifications_router, prefix=settings.api_prefix)
app.include_router(history_router, prefix=settings.api_prefix)
app.include_router(sql_runs_router, prefix=settings.api_prefix)
app.include_router(warehouse_router, prefix=settings.api_prefix)


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Kiểm tra tình trạng hoạt động (Root Health Check)",
)
@app.get(
    f"{settings.api_prefix}/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Kiểm tra tình trạng hoạt động (API v1 Health Check)",
)
async def health_check() -> HealthResponse:
    """Báo liveness của tiến trình; readiness được kiểm tra riêng."""
    return HealthResponse(
        status="healthy",
        database="not_checked",
        version="1.0.0",
    )


async def _application_database_ready() -> bool:
    """Kiểm kết nối và schema ứng dụng mà không đọc dữ liệu người dùng."""
    if getattr(app.state, "application_database_initialized", None) is False:
        return False
    try:
        async with get_engine().connect() as connection:
            table_names = await connection.run_sync(
                lambda sync_connection: set(inspect(sync_connection).get_table_names())
            )
            if not set(Base.metadata.tables).issubset(table_names):
                return False
            await connection.execute(text("SELECT 1"))
        return True
    except (OSError, SQLAlchemyError, RuntimeError, ValueError) as exc:
        logger.warning(
            "Application Database readiness probe failed (%s).",
            type(exc).__name__,
        )
        return False


def _initialize_warehouse(db_path: str) -> None:
    """Reuse a verified warehouse with a read-only probe before seeding a new one."""
    settings = get_settings()
    if settings.app_env == "production":
        if not _warehouse_ready(db_path):
            raise RuntimeError(
                "Production warehouse is missing, invalid, or does not match its configured SHA-256."
            )
        logger.info("Đã xác minh warehouse production theo SHA-256 ở chế độ chỉ đọc.")
        return

    if db_path != ":memory:" and _warehouse_ready(db_path):
        logger.info("Đã xác minh kho DuckDB TPC-H hiện có ở chế độ chỉ đọc.")
        return

    connection = seed_tpch_data(db_path=db_path, scale_factor=0.1)
    connection.close()
    logger.info("Khởi tạo kết nối DuckDB TPC-H (8 bảng) thành công.")


def _warehouse_ready(db_path: str | None = None) -> bool:
    """Kiểm file warehouse và sự tồn tại của dữ liệu TPC-H đã seed."""
    connection: duckdb.DuckDBPyConnection | None = None
    try:
        settings = get_settings()
        warehouse_path = Path(db_path or settings.duckdb_path)
        if not warehouse_path.is_file():
            return False
        expected_sha256 = (settings.duckdb_expected_sha256 or "").strip().lower()
        if settings.app_env == "production" and not expected_sha256:
            logger.warning("Production warehouse SHA-256 is not configured.")
            return False
        if expected_sha256:
            if len(expected_sha256) != 64:
                logger.warning("Configured warehouse SHA-256 has an invalid length.")
                return False
            try:
                bytes.fromhex(expected_sha256)
            except ValueError:
                logger.warning("Configured warehouse SHA-256 is not hexadecimal.")
                return False
            with warehouse_path.open("rb") as warehouse_file:
                actual_sha256 = hashlib.file_digest(
                    warehouse_file, "sha256"
                ).hexdigest()
            if actual_sha256 != expected_sha256:
                logger.warning("Warehouse does not match the configured release SHA-256.")
                return False
        connection = open_duckdb_connection(str(warehouse_path), read_only=True)
        return verify_tpch_tables(connection) and all(
            connection.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone() is not None
            for table in TPCH_TABLES
        )
    except (OSError, duckdb.Error, RuntimeError, ValueError) as exc:
        logger.warning("Warehouse readiness probe failed (%s).", type(exc).__name__)
        return False
    finally:
        if connection is not None:
            connection.close()


async def _checkpointer_ready() -> bool:
    """Kiểm đọc được checkpoint store đang được lifespan chia sẻ."""
    try:
        checkpointer = get_shared_async_checkpointer()
        if checkpointer is None:
            return False
        await checkpointer.aget_tuple(
            {"configurable": {"thread_id": "__readiness_probe__"}}
        )
        async with checkpointer.lock:
            async with checkpointer.conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ) as cursor:
                tables = {row[0] for row in await cursor.fetchall()}
            if not {"checkpoints", "writes"}.issubset(tables):
                return False
            async with checkpointer.conn.execute("PRAGMA user_version") as cursor:
                user_version = int((await cursor.fetchone())[0])
            try:
                await checkpointer.conn.execute("BEGIN")
                await checkpointer.conn.execute(f"PRAGMA user_version = {user_version}")
            finally:
                await checkpointer.conn.rollback()
        return True
    except (OSError, RuntimeError, ValueError, sqlite3.Error) as exc:
        logger.warning("Checkpointer readiness probe failed (%s).", type(exc).__name__)
        return False


def _pending_store_ready() -> bool:
    """Kiểm đọc được bảng pending approval trên kho cấu hình."""
    try:
        return get_pending_store().check_health()
    except (OSError, sqlite3.Error) as exc:
        logger.warning("Pending store readiness probe failed (%s).", type(exc).__name__)
        return False


@app.get("/ready", tags=["Health"], summary="Kiểm tra khả năng phục vụ request")
@app.get(
    f"{settings.api_prefix}/ready",
    tags=["Health"],
    summary="Kiểm tra readiness của API",
    include_in_schema=False,
)
async def readiness_check() -> JSONResponse:
    """Kiểm tra các kho dữ liệu và cấu hình LLM bắt buộc ở production."""
    checks = {
        "application_database": await _application_database_ready(),
        "warehouse": await asyncio.to_thread(_warehouse_ready),
        "checkpointer": await _checkpointer_ready(),
        "pending_store": await asyncio.to_thread(_pending_store_ready),
    }
    if settings.app_env == "production":
        checks["llm_configuration"] = llm_configuration_ready(settings)
    ready = all(checks.values())
    return JSONResponse(
        status_code=200 if ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "status": "ready" if ready else "not_ready",
            "checks": {
                name: "ready" if result else "unavailable"
                for name, result in checks.items()
            },
        },
    )


@app.get(
    "/",
    tags=["Root"],
    summary="Trang chào mừng API Gateway",
)
async def root_info() -> dict[str, Any]:
    """Thông tin chào mừng và đường dẫn tài liệu Swagger."""
    return {
        "message": "Chào mừng đến với Text-to-SQL AI Agent Self-Service Analytics Gateway",
        "docs_url": "/docs",
        "version": "1.0.0",
        "status": "online",
    }
