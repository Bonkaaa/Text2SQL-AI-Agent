import concurrent.futures
import json
import logging
import threading
import time
from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Any

import duckdb
from pydantic import BaseModel, Field

from src.config import get_settings

logger = logging.getLogger(__name__)

# Ước lượng kích thước trung bình của một ô dữ liệu trong bảng TPC-H (bytes/cell/column)
AVG_BYTES_PER_COLUMN_CELL: int = 12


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


class DuckDBConnector(BaseWarehouseConnector):
    """Warehouse Engine chính của dự án: Chạy DuckDB local, phân tích EXPLAIN JSON để Cost Guard."""

    def __init__(
        self,
        db_path: str | None = None,
        connection: duckdb.DuckDBPyConnection | None = None,
        read_only: bool = True,
    ) -> None:
        self.db_path = db_path or get_settings().duckdb_path
        self._cursor_lock = threading.Lock()
        connection_config = {"enable_external_access": "false"}
        if connection:
            self._conn = connection
        elif self.db_path == ":memory:":
            self._conn = duckdb.connect(self.db_path, config=connection_config)
        else:
            self._conn = duckdb.connect(
                self.db_path,
                read_only=read_only,
                config=connection_config,
            )
        if connection:
            # The seeder hands out an existing connection; constrain it as well.
            self._conn.execute("SET enable_external_access = false")

    def close(self) -> None:
        """Close this connector after it is no longer published to new requests."""
        with self._cursor_lock:
            self._conn.close()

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
        total_estimated_rows = 0
        total_estimated_bytes = 0
        scanned_tables_info: list[str] = []
        cursor: duckdb.DuckDBPyConnection

        try:
            # Chạy EXPLAIN (FORMAT JSON) trực tiếp trên DuckDB để lấy kế hoạch vật lý thực tế
            explain_query = f"EXPLAIN (FORMAT JSON) {sql}"
            with self._cursor_lock:
                cursor = self._conn.cursor()
            try:
                res = cursor.execute(explain_query).fetchall()
            finally:
                cursor.close()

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
                explanation=f"Không thể ước lượng chi phí qua EXPLAIN (Fail-Closed): {exc}",
            )

        # Đảm bảo mức tối thiểu 1024 bytes nếu query hợp lệ
        total_estimated_bytes = max(total_estimated_bytes, 1024)
        is_within_budget = total_estimated_bytes <= max_budget_bytes

        explanation = (
            f"[DuckDB EXPLAIN Cost Guard] Ước lượng quét ~{total_estimated_bytes:,} bytes "
            f"(~{total_estimated_rows:,} dòng) qua các node scan: {', '.join(scanned_tables_info) or 'None'}."
            f" Ngân sách tối đa: {max_budget_bytes:,} bytes."
        )

        return CostEstimateResult(
            estimated_bytes=total_estimated_bytes,
            estimated_rows=total_estimated_rows,
            is_within_budget=is_within_budget,
            max_budget_bytes=max_budget_bytes,
            explanation=explanation,
        )

    def execute_query(
        self,
        sql: str,
        timeout_seconds: int = 30,
    ) -> QueryResult:
        """Thực thi câu truy vấn trên DuckDB và đo đạc thời gian chạy.

        Args:
            sql: Câu lệnh SQL cần chạy.
            timeout_seconds: Thời gian tối đa cho phép chạy (giây).

        Returns:
            QueryResult: Dữ liệu bảng kết quả hoặc thông báo lỗi.
        """
        start_time = time.perf_counter()
        cursor: duckdb.DuckDBPyConnection | None = None

        def _execute_sync() -> tuple[list[str], list[Any]]:
            assert cursor is not None
            try:
                cursor.execute(sql)
                desc = cursor.description
                cols = [d[0] for d in desc] if desc else []
                r = cursor.fetchall()
                return cols, r
            finally:
                cursor.close()

        try:
            with self._cursor_lock:
                cursor = self._conn.cursor()
            if timeout_seconds > 0:
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(_execute_sync)
                    try:
                        columns, rows = future.result(timeout=timeout_seconds)
                    except concurrent.futures.TimeoutError:
                        try:
                            assert cursor is not None
                            cursor.interrupt()
                        except Exception as int_exc:  # noqa: BLE001
                            logger.debug(
                                "Failed to interrupt DuckDB connection: %s", int_exc
                            )
                        execution_time_ms = round(
                            (time.perf_counter() - start_time) * 1000, 2
                        )
                        return QueryResult(
                            success=False,
                            execution_time_ms=execution_time_ms,
                            error_message=(
                                f"Truy vấn vượt quá thời gian tối đa cho phép ({timeout_seconds} giây)."
                            ),
                        )
            else:
                columns, rows = _execute_sync()

            execution_time_ms = round((time.perf_counter() - start_time) * 1000, 2)

            # Chuyển đổi dữ liệu sang dạng JSON-serializable (date -> str, Decimal -> float)
            data: list[dict[str, Any]] = []
            for row in rows:
                row_dict: dict[str, Any] = {}
                for col_name, val in zip(columns, row):
                    if hasattr(val, "isoformat"):
                        row_dict[col_name] = val.isoformat()
                    elif isinstance(val, Decimal):
                        row_dict[col_name] = float(val)
                    else:
                        row_dict[col_name] = val
                data.append(row_dict)

            return QueryResult(
                success=True,
                data=data,
                columns=columns,
                row_count=len(data),
                execution_time_ms=execution_time_ms,
            )
        except duckdb.Error as exc:
            execution_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return QueryResult(
                success=False,
                execution_time_ms=execution_time_ms,
                error_message=str(exc),
            )
        except Exception as exc:  # noqa: BLE001
            execution_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return QueryResult(
                success=False,
                execution_time_ms=execution_time_ms,
                error_message=str(exc),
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


def _probe_duckdb_connector(connector: DuckDBConnector) -> bool:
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
        return _probe_duckdb_connector(get_duckdb_connector())
    except (OSError, RuntimeError, ValueError, duckdb.Error) as exc:
        logger.warning("DuckDB connection probe failed (%s).", type(exc).__name__)
        return False


def reconnect_duckdb_connector() -> bool:
    """Open and verify a replacement connector before publishing it to new requests."""
    global _default_duckdb_connector, _last_reconnect_at, _last_reconnect_result
    with _reconnect_lock:
        now = time.monotonic()
        if _last_reconnect_result is not None and now - _last_reconnect_at < 2:
            return _last_reconnect_result
        candidate: DuckDBConnector | None = None
        try:
            candidate = DuckDBConnector(db_path=get_settings().duckdb_path, read_only=True)
            connected = _probe_duckdb_connector(candidate)
            if connected:
                with _connector_lock:
                    _default_duckdb_connector = candidate
                candidate = None
            _last_reconnect_result = connected
        except (OSError, RuntimeError, ValueError, duckdb.Error) as exc:
            logger.warning("DuckDB reconnect failed (%s).", type(exc).__name__)
            _last_reconnect_result = False
        finally:
            if candidate is not None:
                candidate.close()
            _last_reconnect_at = time.monotonic()
        return bool(_last_reconnect_result)


class BigQueryConnector(BaseWarehouseConnector):
    """Optional Adapter cho Google Cloud BigQuery (dành cho triển khai Enterprise Cloud)."""

    def __init__(
        self,
        project_id: str | None = None,
        dataset_id: str | None = None,
    ) -> None:
        self.project_id = project_id
        self.dataset_id = dataset_id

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
