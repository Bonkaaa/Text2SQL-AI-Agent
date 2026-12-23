import concurrent.futures
import contextvars
import hashlib
import json
import logging
import os
import threading
import time
from abc import ABC, abstractmethod
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import duckdb
from pydantic import BaseModel, Field

from src.config import get_settings
from src.models.analysis import SourceIdentity
from src.utils.numeric_values import (
    DATA_ENCODING_TYPED_V1,
    DATA_SCHEMA_VERSION,
    canonicalize_rows,
)

logger = logging.getLogger(__name__)

# Ước lượng kích thước trung bình của một ô dữ liệu trong bảng TPC-H (bytes/cell/column)
AVG_BYTES_PER_COLUMN_CELL: int = 12
_HASH_CHUNK_BYTES: int = 1024 * 1024

_generation_lock = threading.Lock()
_connector_generation_counter: int = 0
_current_cleanup_grace_seconds: contextvars.ContextVar[float | None] = (
    contextvars.ContextVar("current_cleanup_grace_seconds", default=None)
)
_current_explain_timeout_seconds: contextvars.ContextVar[float | None] = (
    contextvars.ContextVar("current_explain_timeout_seconds", default=None)
)


def set_warehouse_call_deadlines(
    *,
    cleanup_grace_seconds: float | None = None,
    explain_timeout_seconds: float | None = None,
) -> tuple[contextvars.Token[float | None], contextvars.Token[float | None]]:
    return (
        _current_cleanup_grace_seconds.set(cleanup_grace_seconds),
        _current_explain_timeout_seconds.set(explain_timeout_seconds),
    )


def reset_warehouse_call_deadlines(
    tokens: tuple[contextvars.Token[float | None], contextvars.Token[float | None]],
) -> None:
    grace_tok, explain_tok = tokens
    _current_cleanup_grace_seconds.reset(grace_tok)
    _current_explain_timeout_seconds.reset(explain_tok)


def _next_connector_generation() -> int:
    global _connector_generation_counter
    with _generation_lock:
        _connector_generation_counter += 1
        return _connector_generation_counter


def _default_metric_catalog_versions() -> dict[str, str]:
    from src.utils.schema_context import get_semantic_metrics

    return {
        metric_id: metric.version
        for metric_id, metric in get_semantic_metrics().items()
    }


def _opaque_source_id(kind: str, raw_key: str) -> str:
    """Derive a stable opaque logical source_id without exposing physical paths or connection strings."""
    digest = hashlib.sha256(f"{kind}:{raw_key}".encode()).hexdigest()[:16]
    return f"{kind}:{digest}"


def _file_stat_key(path: Path) -> tuple[int, int, int, int] | None:
    try:
        st = os.stat(path)
    except FileNotFoundError:
        return None
    return (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)


def _file_identity(
    stat_key: tuple[int, int, int, int] | None,
) -> tuple[int, int] | None:
    if stat_key is None or (stat_key[0] == 0 and stat_key[1] == 0):
        return None
    return (stat_key[0], stat_key[1])


def _hash_file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(_HASH_CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def open_duckdb_connection(
    db_path: str, *, read_only: bool = True
) -> duckdb.DuckDBPyConnection:
    """Open warehouse connections with one shared, fail-closed configuration."""
    config = {"enable_external_access": "false"}
    if db_path == ":memory:":
        return duckdb.connect(db_path, config=config)
    return duckdb.connect(db_path, read_only=read_only, config=config)


class CostEstimateResult(BaseModel):
    """Kết quả ước lượng dung lượng và chi phí quét dữ liệu của câu truy vấn."""

    estimated_bytes: int = Field(description="Dung lượng dữ liệu quét ước tính (bytes)")
    estimated_rows: int | None = Field(
        default=None, description="Số dòng quét ước tính"
    )
    is_within_budget: bool = Field(
        description="True nếu chi phí quét nằm trong ngân sách cho phép"
    )
    max_budget_bytes: int = Field(
        description="Ngưỡng dung lượng tối đa được cấu hình cho người dùng"
    )
    explanation: str | None = Field(
        default=None, description="Giải thích chi tiết về ước lượng chi phí từ EXPLAIN"
    )
    estimate_unit: str = Field(
        default="bytes", description="Đơn vị chi phí ước lượng (mặc định: bytes)"
    )
    estimate_source: str = Field(
        default="explain",
        description="Nguồn gốc ước lượng chi phí từ kế hoạch thực thi",
    )
    explain_latency_ms: float = Field(
        default=0.0, description="Thời gian chạy bước EXPLAIN/dry-run (ms)"
    )
    timed_out: bool = Field(
        default=False, description="True nếu bước EXPLAIN vượt quá timeout cho phép"
    )
    syntax_or_schema_error: str | None = Field(
        default=None,
        description="Chi tiết lỗi cú pháp hoặc schema (binder/catalog error) phát hiện qua EXPLAIN",
    )


class QueryResult(BaseModel):
    """Kết quả thực thi câu lệnh SQL trên Database Warehouse."""

    success: bool = Field(description="True nếu câu truy vấn thực thi thành công")
    data: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Danh sách các bản ghi kết quả dạng dictionary",
    )
    columns: list[str] = Field(
        default_factory=list, description="Danh sách tên các cột trong kết quả"
    )
    row_count: int = Field(default=0, description="Tổng số dòng trả về")
    execution_time_ms: float = Field(
        default=0.0, description="Thời gian thực thi truy vấn (mili-giây)"
    )
    bytes_scanned: int = Field(
        default=0, description="Dung lượng dữ liệu đã quét thực tế (bytes)"
    )
    error_message: str | None = Field(
        default=None, description="Thông báo lỗi nếu thực thi thất bại"
    )
    timed_out: bool = Field(
        default=False, description="True nếu truy vấn bị ngắt do hết timeout"
    )
    worker_state: str = Field(
        default="completed",
        description="Trạng thái worker local: completed | stopped | cleanup_incomplete | quarantined_rejected",
    )
    connector_quarantined: bool = Field(
        default=False,
        description="True nếu connector bị cô lập do cleanup không hoàn tất trong grace",
    )
    error_code: str | None = Field(
        default=None, description="Mã lỗi kỹ thuật chuẩn hóa"
    )
    data_schema_version: int | None = Field(
        default=None, description="Phiên bản lược đồ mã hóa giá trị gốc (canonical)"
    )
    data_encoding: str | None = Field(
        default=None, description="Chuẩn mã hóa dữ liệu (ví dụ: 'typed-v1')"
    )
    column_types: dict[str, dict[str, Any]] = Field(
        default_factory=dict,
        description="Siêu dữ liệu kiểu số/cột thực tế từ cursor warehouse",
    )


class BaseWarehouseConnector(ABC):
    """Lớp cơ sở trừu tượng cho các kết nối Data Warehouse (Strategy Pattern)."""

    @abstractmethod
    def estimate_query_cost(
        self, sql: str, max_budget_bytes: int = 1073741824
    ) -> CostEstimateResult:
        """Ước lượng chi phí (dry-run/explain) trước khi chạy thật."""

    @abstractmethod
    def execute_query(self, sql: str, timeout_seconds: int = 30) -> QueryResult:
        """Thực thi câu truy vấn an toàn."""

    def get_source_identity(
        self, metric_catalog_versions: Mapping[str, str] | None = None
    ) -> SourceIdentity:
        """Return backend-issued logical source identity and snapshot fingerprint (fail-closed default)."""
        versions = (
            dict(metric_catalog_versions)
            if metric_catalog_versions is not None
            else _default_metric_catalog_versions()
        )
        return SourceIdentity(
            source_id=_opaque_source_id("warehouse", type(self).__name__),
            source_kind="unknown",
            connector_generation=getattr(self, "connector_generation", 1),
            snapshot_fingerprint=None,
            is_trusted=False,
            untrusted_reason="unsupported_source_fingerprint",
            metric_catalog_versions=versions,
        )


class DuckDBConnector(BaseWarehouseConnector):
    """Warehouse Engine chính của dự án: Chạy DuckDB local, phân tích EXPLAIN JSON để Cost Guard."""

    def __init__(
        self,
        db_path: str | None = None,
        connection: duckdb.DuckDBPyConnection | None = None,
        read_only: bool = True,
    ) -> None:
        self.connector_generation: int = _next_connector_generation()
        self._cursor_lock = threading.Lock()
        self._identity_lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._quarantined: bool = False
        self._quarantine_reason: str | None = None
        self._active_workers: int = 0
        self._cached_identity_key: (
            tuple[
                int,
                tuple[int, int, int, int] | None,
                tuple[int, int, int, int] | None,
            ]
            | None
        ) = None
        self._cached_identity: SourceIdentity | None = None
        self._owns_connection = connection is None
        self._bound_db_file: Path | None = None
        self._opened_file_identity: tuple[int, int] | None = None
        self._connection_binding_trusted = False

        if connection is not None:
            # Borrowed/injected connections cannot have their backing file identity
            # verified without querying or trusting caller-supplied db_path.
            self.db_path = db_path if db_path is not None else ":memory:"
            self._conn = connection
            # The seeder hands out an existing connection; constrain it as well.
            self._conn.execute("SET enable_external_access = false")
        else:
            raw_path = db_path if db_path is not None else get_settings().duckdb_path
            if raw_path == ":memory:":
                self.db_path = ":memory:"
                self._conn = open_duckdb_connection(self.db_path, read_only=read_only)
            else:
                resolved_file = Path(raw_path).resolve()
                self.db_path = str(resolved_file)
                self._bound_db_file = resolved_file
                try:
                    pre_open_identity = _file_identity(_file_stat_key(resolved_file))
                except OSError:
                    pre_open_identity = None
                self._conn = open_duckdb_connection(
                    str(resolved_file), read_only=read_only
                )
                try:
                    post_open_identity = _file_identity(_file_stat_key(resolved_file))
                except OSError:
                    post_open_identity = None
                if post_open_identity is not None and (
                    pre_open_identity is None or post_open_identity == pre_open_identity
                ):
                    self._opened_file_identity = post_open_identity
                    self._connection_binding_trusted = True

    @property
    def is_quarantined(self) -> bool:
        with self._state_lock:
            return self._quarantined

    @property
    def quarantine_reason(self) -> str | None:
        with self._state_lock:
            return self._quarantine_reason

    @property
    def active_worker_count(self) -> int:
        with self._state_lock:
            return self._active_workers

    def _mark_quarantined(self, reason: str) -> None:
        with self._state_lock:
            self._quarantined = True
            if not self._quarantine_reason:
                self._quarantine_reason = reason
        self.invalidate_source_identity_cache()

    def invalidate_source_identity_cache(self) -> None:
        """Clear cached source snapshot identity."""
        with self._identity_lock:
            self._cached_identity_key = None
            self._cached_identity = None

    def get_source_identity(
        self, metric_catalog_versions: Mapping[str, str] | None = None
    ) -> SourceIdentity:
        """Return logical source_id, connector generation, and cached file+WAL fingerprint.

        Cache is keyed by (connector_generation, db_file_stat, wal_file_stat) bound to the
        canonical file and opened file identity (st_dev, st_ino) captured at construction,
        rechecks opened identity and DB+WAL stability on every request, and always returns
        a fresh deep copy.
        """
        versions = (
            dict(metric_catalog_versions)
            if metric_catalog_versions is not None
            else _default_metric_catalog_versions()
        )
        if not self._owns_connection:
            return SourceIdentity(
                source_id=_opaque_source_id(
                    "duckdb_borrowed", f"gen:{self.connector_generation}"
                ),
                source_kind="duckdb",
                connector_generation=self.connector_generation,
                snapshot_fingerprint=None,
                is_trusted=False,
                untrusted_reason="borrowed_connection_unverified",
                wal_present=False,
                metric_catalog_versions=dict(versions),
            )
        if self._bound_db_file is None:
            return SourceIdentity(
                source_id=_opaque_source_id(
                    "duckdb_memory", f"gen:{self.connector_generation}"
                ),
                source_kind="duckdb",
                connector_generation=self.connector_generation,
                snapshot_fingerprint=None,
                is_trusted=False,
                untrusted_reason="in_memory_ephemeral",
                wal_present=False,
                metric_catalog_versions=dict(versions),
            )

        db_file = self._bound_db_file
        wal_file = Path(f"{db_file}.wal")
        logical_id = _opaque_source_id("duckdb", db_file.as_posix().lower())

        def _fail_closed(reason: str, *, wal_present: bool) -> SourceIdentity:
            self._cached_identity_key = None
            self._cached_identity = None
            return SourceIdentity(
                source_id=logical_id,
                source_kind="duckdb",
                connector_generation=self.connector_generation,
                snapshot_fingerprint=None,
                is_trusted=False,
                untrusted_reason=reason,
                wal_present=wal_present,
                metric_catalog_versions=dict(versions),
            )

        with self._identity_lock:
            if self.is_quarantined:
                return _fail_closed("connector_quarantined", wal_present=False)
            if (
                not self._connection_binding_trusted
                or self._opened_file_identity is None
            ):
                return _fail_closed(
                    "source_file_identity_unverified", wal_present=False
                )

            try:
                before_db_stat = _file_stat_key(db_file)
                before_wal_stat = _file_stat_key(wal_file)
            except OSError:
                return _fail_closed("source_unreadable", wal_present=False)

            if before_db_stat is None:
                return _fail_closed(
                    "source_unreadable", wal_present=before_wal_stat is not None
                )

            if _file_identity(before_db_stat) != self._opened_file_identity:
                return _fail_closed(
                    "source_file_replaced", wal_present=before_wal_stat is not None
                )

            cache_key = (self.connector_generation, before_db_stat, before_wal_stat)
            if (
                self._cached_identity_key == cache_key
                and self._cached_identity is not None
            ):
                try:
                    verify_db_stat = _file_stat_key(db_file)
                    verify_wal_stat = _file_stat_key(wal_file)
                except OSError:
                    return _fail_closed(
                        "file_or_wal_unstable",
                        wal_present=before_wal_stat is not None,
                    )
                if (
                    verify_db_stat is None
                    or _file_identity(verify_db_stat) != self._opened_file_identity
                    or verify_db_stat != before_db_stat
                    or verify_wal_stat != before_wal_stat
                ):
                    reason = (
                        "source_file_replaced"
                        if (
                            verify_db_stat is not None
                            and _file_identity(verify_db_stat)
                            != self._opened_file_identity
                        )
                        else "file_or_wal_unstable"
                    )
                    return _fail_closed(
                        reason,
                        wal_present=(
                            before_wal_stat is not None or verify_wal_stat is not None
                        ),
                    )
                return self._cached_identity.model_copy(
                    deep=True,
                    update={"metric_catalog_versions": dict(versions)},
                )

            try:
                db_sha256 = _hash_file_sha256(db_file)
                wal_sha256 = (
                    _hash_file_sha256(wal_file) if before_wal_stat is not None else None
                )
                after_db_stat = _file_stat_key(db_file)
                after_wal_stat = _file_stat_key(wal_file)
            except OSError:
                return _fail_closed(
                    "file_or_wal_unstable", wal_present=before_wal_stat is not None
                )

            if (
                after_db_stat is None
                or _file_identity(after_db_stat) != self._opened_file_identity
                or after_db_stat != before_db_stat
                or after_wal_stat != before_wal_stat
            ):
                reason = (
                    "source_file_replaced"
                    if (
                        after_db_stat is not None
                        and _file_identity(after_db_stat) != self._opened_file_identity
                    )
                    else "file_or_wal_unstable"
                )
                return _fail_closed(
                    reason,
                    wal_present=(
                        before_wal_stat is not None or after_wal_stat is not None
                    ),
                )

            wal_present = before_wal_stat is not None
            payload = json.dumps(
                {
                    "db_sha256": db_sha256,
                    "wal_present": wal_present,
                    "wal_sha256": wal_sha256,
                },
                sort_keys=True,
                separators=(",", ":"),
            )
            fingerprint = f"sha256:{hashlib.sha256(payload.encode()).hexdigest()}"
            identity = SourceIdentity(
                source_id=logical_id,
                source_kind="duckdb",
                connector_generation=self.connector_generation,
                snapshot_fingerprint=fingerprint,
                is_trusted=True,
                untrusted_reason=None,
                wal_present=wal_present,
                metric_catalog_versions=dict(versions),
            )
            self._cached_identity_key = cache_key
            self._cached_identity = identity.model_copy(deep=True)
            return identity.model_copy(
                deep=True,
                update={"metric_catalog_versions": dict(versions)},
            )

    def close(self) -> None:
        """Close this connector after it is no longer published to new requests."""
        self.invalidate_source_identity_cache()
        if self._owns_connection:
            if self.active_worker_count > 0:
                self._mark_quarantined("closed_with_active_worker")
                return
            with self._cursor_lock:
                self._conn.close()

    def _run_cursor_bounded(
        self,
        sql: str,
        *,
        timeout_seconds: float,
        cleanup_grace_seconds: float,
        fetch_description: bool,
    ) -> tuple[bool, Any, Any, Any, float, str, bool, str | None, str | None]:
        """Run SQL on an execution-owned cursor with interrupt, worker join, and quarantine."""
        if self.is_quarantined:
            return (
                False,
                None,
                None,
                None,
                0.0,
                "quarantined_rejected",
                True,
                "CONNECTOR_QUARANTINED",
                f"Connector đã bị cô lập do cleanup trước đó chưa hoàn tất ({self.quarantine_reason or 'quarantined'}).",
            )
        if timeout_seconds <= 0:
            return (
                False,
                None,
                None,
                None,
                0.0,
                "stopped",
                False,
                "TIMEOUT",
                "Không đủ thời gian thực thi truy vấn trong ngân sách còn lại.",
            )

        start_time = time.perf_counter()
        with self._cursor_lock:
            if self.is_quarantined:
                return (
                    False,
                    None,
                    None,
                    None,
                    0.0,
                    "quarantined_rejected",
                    True,
                    "CONNECTOR_QUARANTINED",
                    "Connector đã bị cô lập trước khi mở cursor.",
                )
            cursor = self._conn.cursor()

        with self._state_lock:
            self._active_workers += 1
        worker_done = threading.Event()

        def _worker() -> tuple[list[str], list[Any], Any]:
            try:
                cursor.execute(sql)
                desc = cursor.description if fetch_description else None
                cols = [d[0] for d in desc] if desc else []
                rows = cursor.fetchall()
                return cols, rows, desc
            finally:
                try:
                    cursor.close()
                except Exception as close_exc:  # noqa: BLE001
                    logger.debug("DuckDB cursor close failed: %s", close_exc)
                with self._state_lock:
                    self._active_workers = max(0, self._active_workers - 1)
                worker_done.set()

        executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        future = executor.submit(_worker)
        try:
            columns, rows, description = future.result(timeout=timeout_seconds)
            executor.shutdown(wait=True)
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return True, columns, rows, description, elapsed_ms, "completed", False, None, None
        except concurrent.futures.TimeoutError:
            interrupt_error: str | None = None
            try:
                cursor.interrupt()
            except Exception as int_exc:  # noqa: BLE001
                interrupt_error = f"{type(int_exc).__name__}: {int_exc}"
                logger.debug("Failed to interrupt DuckDB cursor: %s", int_exc)

            stopped = worker_done.wait(timeout=max(0.05, float(cleanup_grace_seconds)))
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            if stopped:
                executor.shutdown(wait=True)
                return (
                    False,
                    None,
                    None,
                    None,
                    elapsed_ms,
                    "stopped",
                    False,
                    "TIMEOUT",
                    f"Truy vấn vượt quá thời gian tối đa cho phép ({timeout_seconds} giây).",
                )

            executor.shutdown(wait=False, cancel_futures=True)
            reason = (
                f"interrupt_failed:{interrupt_error}"
                if interrupt_error
                else "worker_cleanup_grace_exceeded"
            )
            self._mark_quarantined(reason)
            logger.warning(
                "DuckDB connector quarantined after timeout (%s); local worker still active.",
                reason,
            )
            return (
                False,
                None,
                None,
                None,
                elapsed_ms,
                "cleanup_incomplete",
                True,
                "CLEANUP_INCOMPLETE_QUARANTINED",
                (
                    f"Truy vấn vượt quá thời gian tối đa cho phép ({timeout_seconds} giây) "
                    "và worker local chưa dừng trong cleanup grace; connector đã bị cô lập."
                ),
            )
        except Exception as exc:  # noqa: BLE001
            worker_done.wait(timeout=max(0.05, float(cleanup_grace_seconds)))
            if worker_done.is_set():
                executor.shutdown(wait=True)
            else:
                executor.shutdown(wait=False, cancel_futures=True)
                self._mark_quarantined(f"worker_exception_cleanup_incomplete:{type(exc).__name__}")
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return (
                False,
                None,
                None,
                None,
                elapsed_ms,
                "stopped" if worker_done.is_set() else "cleanup_incomplete",
                self.is_quarantined,
                "RUNTIME_ERROR",
                str(exc),
            )

    def estimate_query_cost(
        self,
        sql: str,
        max_budget_bytes: int = 1073741824,  # Mặc định 1GB
    ) -> CostEstimateResult:
        """Ước lượng chi phí quét dữ liệu bằng cách phân tích EXPLAIN (FORMAT JSON) của DuckDB.

        Args:
            sql: Câu lệnh SQL cần ước lượng.
            max_budget_bytes: Ngưỡng ngân sách dung lượng cho phép (bytes).

        Returns:
            CostEstimateResult: Kết quả phân tích từ execution plan của DuckDB.
        """
        explain_started = time.perf_counter()
        if self.is_quarantined:
            return CostEstimateResult(
                estimated_bytes=max_budget_bytes + 1,
                estimated_rows=0,
                is_within_budget=False,
                max_budget_bytes=max_budget_bytes,
                estimate_unit="bytes",
                estimate_source="fail_closed_quarantined",
                explain_latency_ms=0.0,
                explanation="Connector đã bị cô lập nên từ chối EXPLAIN (Fail-Closed).",
            )
        if sql.lstrip().upper().startswith("EXPLAIN"):
            return CostEstimateResult(
                estimated_bytes=max_budget_bytes + 1,
                estimated_rows=0,
                is_within_budget=False,
                max_budget_bytes=max_budget_bytes,
                estimate_unit="bytes",
                estimate_source="fail_closed_rejected_explain",
                explain_latency_ms=0.0,
                explanation="Không cho phép lồng EXPLAIN/EXPLAIN ANALYZE trong bước ước lượng chi phí.",
            )

        total_estimated_rows = 0
        total_estimated_bytes = 0
        scanned_tables_info: list[str] = []

        try:
            # Chạy EXPLAIN (FORMAT JSON) với timeout và không dùng EXPLAIN ANALYZE
            explain_query = f"EXPLAIN (FORMAT JSON) {sql}"
            settings = get_settings()
            explain_timeout = _current_explain_timeout_seconds.get()
            if explain_timeout is None:
                explain_timeout = float(
                    getattr(settings, "warehouse_explain_timeout_seconds", 5.0)
                )
            grace = _current_cleanup_grace_seconds.get()
            if grace is None:
                grace = float(getattr(settings, "warehouse_cleanup_grace_seconds", 2.0))
            ok, _cols, res, _desc, _dur_ms, _wstate, _quar, _ecode, err_msg = (
                self._run_cursor_bounded(
                    explain_query,
                    timeout_seconds=explain_timeout,
                    cleanup_grace_seconds=grace,
                    fetch_description=False,
                )
            )
            if not ok:
                if _ecode == "TIMEOUT":
                    return CostEstimateResult(
                        estimated_bytes=max_budget_bytes + 1,
                        estimated_rows=0,
                        is_within_budget=False,
                        max_budget_bytes=max_budget_bytes,
                        estimate_unit="bytes",
                        estimate_source="duckdb_explain_timeout",
                        explain_latency_ms=_dur_ms,
                        timed_out=True,
                        explanation=err_msg
                        or "EXPLAIN vượt quá thời gian tối đa cho phép.",
                    )
                raise duckdb.Error(err_msg or "DuckDB EXPLAIN failed")

            if not res or len(res[0]) < 2:
                raise ValueError("Missing DuckDB EXPLAIN plan")
            if res:
                plan_json_str = res[0][1]
                plan_data = json.loads(plan_json_str)
                if not isinstance(plan_data, list) or not plan_data:
                    raise ValueError("Invalid DuckDB EXPLAIN plan")

                # Hàm đệ quy duyệt qua cây kế hoạch tìm các node SCAN
                def traverse_plan(node: dict[str, Any]) -> None:
                    nonlocal total_estimated_rows, total_estimated_bytes
                    node_name = node.get("name", "")
                    extra_info = node.get("extra_info", {})

                    if "SCAN" in node_name and node_name.strip() != "DUMMY_SCAN":
                        table_name = extra_info.get("Table", "unknown_table")
                        projections = extra_info.get("Projections", [])
                        cardinality = int(extra_info["Estimated Cardinality"])
                        if cardinality < 0:
                            raise ValueError("Negative DuckDB scan cardinality")

                        num_cols = (
                            len(projections) if isinstance(projections, list) else 1
                        )
                        num_cols = num_cols or 5
                        # Dung lượng quét ước tính = số dòng x số cột thực tế được scan x kích thước ô trung bình
                        bytes_for_scan = (
                            cardinality * num_cols * AVG_BYTES_PER_COLUMN_CELL
                        )

                        total_estimated_rows += cardinality
                        total_estimated_bytes += bytes_for_scan
                        scanned_tables_info.append(
                            f"{table_name} (~{cardinality:,} rows, {num_cols} cols)"
                        )

                    for child in node.get("children", []):
                        traverse_plan(child)

                for root_node in plan_data:
                    traverse_plan(root_node)

        except (duckdb.Error, ValueError, TypeError, KeyError, AttributeError) as exc:
            explain_latency_ms = round((time.perf_counter() - explain_started) * 1000, 2)
            # Phân biệt lỗi cú pháp/schema (Binder/Catalog/Parser Error) với lỗi ước lượng chi phí
            err_str = str(exc)
            exc_type = type(exc).__name__
            is_schema_or_syntax_error = (
                "Binder" in exc_type
                or "Catalog" in exc_type
                or "Parser" in exc_type
                or "Syntax" in exc_type
                or "Binder Error" in err_str
                or "Catalog Error" in err_str
                or "Parser Error" in err_str
                or "syntax error" in err_str.lower()
            )
            if is_schema_or_syntax_error:
                logger.warning("DuckDB query validation failed in EXPLAIN: %s", exc)
                return CostEstimateResult(
                    estimated_bytes=max_budget_bytes + 1,
                    estimated_rows=0,
                    is_within_budget=False,
                    max_budget_bytes=max_budget_bytes,
                    estimate_unit="bytes",
                    estimate_source="duckdb_explain_json_error",
                    explain_latency_ms=explain_latency_ms,
                    explanation=f"Lỗi cú pháp hoặc schema phát hiện khi EXPLAIN (Fail-Closed): {exc}",
                    syntax_or_schema_error=f"Database query error: {exc}",
                )

            # Áp dụng nguyên lý Fail-Closed: Không cho phép vượt kiểm duyệt chi phí khi không ước lượng được
            logger.warning("DuckDB EXPLAIN failed: %s", exc)
            return CostEstimateResult(
                estimated_bytes=max_budget_bytes + 1,
                estimated_rows=0,
                is_within_budget=False,
                max_budget_bytes=max_budget_bytes,
                estimate_unit="bytes",
                estimate_source="duckdb_explain_json_failed",
                explain_latency_ms=explain_latency_ms,
                explanation=f"Không thể ước lượng chi phí qua EXPLAIN (Fail-Closed): {exc}",
            )

        explain_latency_ms = round((time.perf_counter() - explain_started) * 1000, 2)
        # Đảm bảo mức tối thiểu 1024 bytes nếu query hợp lệ
        total_estimated_bytes = max(total_estimated_bytes, 1024)
        is_within_budget = total_estimated_bytes <= max_budget_bytes

        explanation = (
            f"[DuckDB EXPLAIN Cost Guard] Ước lượng quét ~{total_estimated_bytes:,} bytes "
            f"(~{total_estimated_rows:,} dòng, explain={explain_latency_ms:.2f}ms) qua các node scan: "
            f"{', '.join(scanned_tables_info) or 'None'}. Ngân sách tối đa: {max_budget_bytes:,} bytes."
        )

        return CostEstimateResult(
            estimated_bytes=total_estimated_bytes,
            estimated_rows=total_estimated_rows,
            is_within_budget=is_within_budget,
            max_budget_bytes=max_budget_bytes,
            estimate_unit="bytes",
            estimate_source="duckdb_explain_json_scan_cardinality_x_projected_cols_x_12_bytes",
            explain_latency_ms=explain_latency_ms,
            explanation=explanation,
        )

    def execute_query(
        self,
        sql: str,
        timeout_seconds: float = 30,
    ) -> QueryResult:
        """Thực thi câu truy vấn trên DuckDB và đo đạc thời gian chạy.

        Args:
            sql: Câu lệnh SQL cần chạy.
            timeout_seconds: Thời gian tối đa cho phép chạy (giây).

        Returns:
            QueryResult: Dữ liệu bảng kết quả hoặc thông báo lỗi.
        """
        settings = get_settings()
        grace = _current_cleanup_grace_seconds.get()
        if grace is None:
            grace = float(getattr(settings, "warehouse_cleanup_grace_seconds", 2.0))
        effective_timeout = float(timeout_seconds) if timeout_seconds and timeout_seconds > 0 else 0.0
        if timeout_seconds == 0:
            # Backward-compatible no-timeout sentinel only if caller explicitly passes 0 outside budget.
            effective_timeout = float(settings.query_timeout_seconds)

        (
            ok,
            columns,
            rows,
            description,
            execution_time_ms,
            worker_state,
            quarantined,
            error_code,
            error_message,
        ) = self._run_cursor_bounded(
            sql,
            timeout_seconds=effective_timeout,
            cleanup_grace_seconds=grace,
            fetch_description=True,
        )
        if not ok:
            return QueryResult(
                success=False,
                execution_time_ms=execution_time_ms,
                error_message=error_message,
                timed_out=error_code in {"TIMEOUT", "CLEANUP_INCOMPLETE_QUARANTINED"},
                worker_state=worker_state,
                connector_quarantined=quarantined,
                error_code=error_code,
            )

        # Giữ nguyên Decimal dưới dạng chuỗi canonical có metadata kiểu/precision/scale
        data, column_types = canonicalize_rows(columns, rows, description)

        return QueryResult(
            success=True,
            data=data,
            columns=columns,
            row_count=len(data),
            execution_time_ms=execution_time_ms,
            data_schema_version=DATA_SCHEMA_VERSION,
            data_encoding=DATA_ENCODING_TYPED_V1,
            column_types=column_types,
            timed_out=False,
            worker_state="completed",
            connector_quarantined=False,
        )


# Singleton instance cho DuckDB Connector
_default_duckdb_connector: DuckDBConnector | None = None
_connector_lock = threading.RLock()
_reconnect_lock = threading.Lock()
_last_reconnect_at = 0.0
_last_reconnect_result: bool | None = None


def get_duckdb_connector(db_path: str | None = None) -> DuckDBConnector:
    """Singleton getter trả về DuckDBConnector kết nối tới file database cấu hình."""
    global _default_duckdb_connector
    with _connector_lock:
        if _default_duckdb_connector is None or db_path is not None:
            _default_duckdb_connector = DuckDBConnector(db_path=db_path)
        return _default_duckdb_connector


def close_duckdb_connector() -> None:
    """Close and clear the application-owned singleton at shutdown."""
    global _default_duckdb_connector, _last_reconnect_at, _last_reconnect_result
    with _connector_lock:
        connector = _default_duckdb_connector
        _default_duckdb_connector = None
        _last_reconnect_at = 0.0
        _last_reconnect_result = None
    if connector is not None:
        connector.close()


def _probe_duckdb_connector(connector: DuckDBConnector) -> bool:
    if getattr(connector, "is_quarantined", False):
        return False
    from src.utils.tpch_seeder import TPCH_TABLES

    for table in TPCH_TABLES:
        result = connector.execute_query(
            f"SELECT 1 FROM {table} LIMIT 1", timeout_seconds=5
        )
        if not result.success or result.row_count < 1:
            return False
    return True


def check_duckdb_connection() -> bool:
    """Check the currently published warehouse connector without exposing details."""
    try:
        connector = get_duckdb_connector()
        if connector.is_quarantined:
            return False
        return _probe_duckdb_connector(connector)
    except (OSError, RuntimeError, ValueError, duckdb.Error) as exc:
        logger.warning("DuckDB connection probe failed (%s).", type(exc).__name__)
        return False


def reconnect_duckdb_connector() -> bool:
    """Open and verify a replacement connector before publishing it to new requests."""
    global _default_duckdb_connector, _last_reconnect_at, _last_reconnect_result
    with _reconnect_lock:
        now = time.monotonic()
        with _connector_lock:
            current_is_quarantined = (
                _default_duckdb_connector is not None
                and _default_duckdb_connector.is_quarantined
            )
        if (
            not current_is_quarantined
            and _last_reconnect_result is not None
            and now - _last_reconnect_at < 2
        ):
            return _last_reconnect_result
        candidate: DuckDBConnector | None = None
        previous_connector: DuckDBConnector | None = None
        try:
            db_path = get_settings().duckdb_path
            candidate = DuckDBConnector(db_path=db_path, read_only=True)
            identity_ok = True
            if db_path != ":memory:":
                identity_ok = candidate.get_source_identity().is_trusted
            connected = (
                not candidate.is_quarantined
                and identity_ok
                and _probe_duckdb_connector(candidate)
            )
            if connected:
                with _connector_lock:
                    previous_connector = _default_duckdb_connector
                    _default_duckdb_connector = candidate
                candidate = None
            _last_reconnect_result = connected
        except (OSError, RuntimeError, ValueError, duckdb.Error) as exc:
            logger.warning("DuckDB reconnect failed (%s).", type(exc).__name__)
            _last_reconnect_result = False
        finally:
            if candidate is not None:
                candidate.close()
            if previous_connector is not None and previous_connector.active_worker_count == 0:
                try:
                    previous_connector.close()
                except (OSError, RuntimeError, duckdb.Error) as close_exc:
                    logger.debug("Ignoring close error on previous DuckDB connector: %s", close_exc)
            _last_reconnect_at = time.monotonic()
        return bool(_last_reconnect_result)


def get_current_source_identity(
    connector: BaseWarehouseConnector | None = None,
    metric_catalog_versions: Mapping[str, str] | None = None,
) -> SourceIdentity:
    """Issue current backend logical source identity and snapshot fingerprint."""
    active = connector if connector is not None else get_duckdb_connector()
    return active.get_source_identity(metric_catalog_versions=metric_catalog_versions)


class BigQueryConnector(BaseWarehouseConnector):
    """Optional Adapter cho Google Cloud BigQuery (dành cho triển khai Enterprise Cloud)."""

    def __init__(
        self,
        project_id: str | None = None,
        dataset_id: str | None = None,
    ) -> None:
        self.project_id = project_id
        self.dataset_id = dataset_id
        self.connector_generation: int = _next_connector_generation()

    def get_source_identity(
        self, metric_catalog_versions: Mapping[str, str] | None = None
    ) -> SourceIdentity:
        versions = (
            dict(metric_catalog_versions)
            if metric_catalog_versions is not None
            else _default_metric_catalog_versions()
        )
        raw_key = f"{self.project_id or ''}:{self.dataset_id or ''}"
        return SourceIdentity(
            source_id=_opaque_source_id("bigquery", raw_key),
            source_kind="bigquery",
            connector_generation=self.connector_generation,
            snapshot_fingerprint=None,
            is_trusted=False,
            untrusted_reason="remote_warehouse_no_local_snapshot",
            wal_present=False,
            metric_catalog_versions=versions,
        )

    def estimate_query_cost(
        self,
        sql: str,
        max_budget_bytes: int = 1073741824,
    ) -> CostEstimateResult:
        """Sử dụng flag dry_run=True của BigQuery API để đo chính xác total_bytes_processed."""
        try:
            from google.cloud import bigquery
        except ImportError:
            logger.warning(
                "Thư viện google-cloud-bigquery chưa được cài đặt (Fail-Closed)."
            )
            return CostEstimateResult(
                estimated_bytes=max_budget_bytes + 1,
                is_within_budget=False,
                max_budget_bytes=max_budget_bytes,
                explanation="Không thể ước lượng chi phí vì chưa cài đặt google-cloud-bigquery client (Fail-Closed).",
            )

        try:
            client = bigquery.Client(project=self.project_id)
            job_config = bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
            query_job = client.query(sql, job_config=job_config)

            total_bytes = query_job.total_bytes_processed or 0
            is_within_budget = total_bytes <= max_budget_bytes

            explanation = (
                f"[BigQuery dryRun] Truy vấn này sẽ quét {total_bytes:,} bytes. "
                f"Ngân sách tối đa: {max_budget_bytes:,} bytes."
            )

            return CostEstimateResult(
                estimated_bytes=total_bytes,
                is_within_budget=is_within_budget,
                max_budget_bytes=max_budget_bytes,
                explanation=explanation,
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("BigQuery dry-run error: %s", exc)
            return CostEstimateResult(
                estimated_bytes=max_budget_bytes + 1,
                is_within_budget=False,
                max_budget_bytes=max_budget_bytes,
                explanation=f"Lỗi khi thực hiện BigQuery dry-run (Fail-Closed): {exc}",
            )

    def execute_query(
        self,
        sql: str,
        timeout_seconds: int = 30,
    ) -> QueryResult:
        """Thực thi câu truy vấn trên BigQuery."""
        try:
            from google.cloud import bigquery
        except ImportError:
            return QueryResult(
                success=False,
                error_message="google-cloud-bigquery chưa được cài đặt.",
            )

        start_time = time.perf_counter()
        try:
            client = bigquery.Client(project=self.project_id)
            query_job = client.query(sql, timeout=timeout_seconds)
            results = query_job.result()

            rows = [dict(row.items()) for row in results]
            columns = (
                [field.name for field in query_job.schema] if query_job.schema else []
            )
            execution_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
            bytes_scanned = query_job.total_bytes_billed or 0

            return QueryResult(
                success=True,
                data=rows,
                columns=columns,
                row_count=len(rows),
                execution_time_ms=execution_time_ms,
                bytes_scanned=bytes_scanned,
            )
        except Exception as exc:  # noqa: BLE001
            execution_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return QueryResult(
                success=False,
                execution_time_ms=execution_time_ms,
                error_message=str(exc),
            )
