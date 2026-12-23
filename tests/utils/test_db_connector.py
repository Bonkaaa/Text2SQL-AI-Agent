from types import SimpleNamespace

import pytest

from src.utils import tpch_seeder
from src.utils.db_connector import (
    DuckDBConnector,
    _probe_duckdb_connector,
    open_duckdb_connection,
)
from src.utils.tpch_seeder import seed_tpch_data


@pytest.fixture(scope="module")
def memory_db_connector():
    """Fixture tạo connector kết nối tới DuckDB in-memory có sẵn dữ liệu TPC-H."""
    conn = seed_tpch_data(db_path=":memory:", scale_factor=0.01)
    connector = DuckDBConnector(connection=conn)
    yield connector
    conn.close()


def test_execute_valid_query(memory_db_connector: DuckDBConnector):
    """Kiểm tra thực thi truy vấn hợp lệ trả về dữ liệu bảng và thời gian thực thi."""
    sql = "SELECT c_custkey, c_name, c_mktsegment FROM customer LIMIT 5"
    result = memory_db_connector.execute_query(sql)

    assert result.success is True
    assert result.row_count == 5
    assert len(result.data) == 5
    assert result.columns == ["c_custkey", "c_name", "c_mktsegment"]
    assert result.execution_time_ms >= 0.0
    assert result.error_message is None

    # Kiểm tra cấu trúc bản ghi dạng dict
    first_row = result.data[0]
    assert "c_custkey" in first_row
    assert "c_name" in first_row
    assert "c_mktsegment" in first_row


def test_execute_empty_result(memory_db_connector: DuckDBConnector):
    """Kiểm tra truy vấn hợp lệ nhưng không có bản ghi nào khớp điều kiện."""
    sql = "SELECT * FROM customer WHERE c_custkey = -99999"
    result = memory_db_connector.execute_query(sql)

    assert result.success is True
    assert result.row_count == 0
    assert result.data == []
    assert len(result.columns) > 0


def test_execute_database_error(memory_db_connector: DuckDBConnector):
    """Kiểm tra xử lý lỗi khi query cột hoặc bảng không tồn tại trong database."""
    sql = "SELECT column_does_not_exist FROM customer"
    result = memory_db_connector.execute_query(sql)

    assert result.success is False
    assert result.error_message is not None
    assert "column_does_not_exist" in result.error_message.lower()


def test_warehouse_probe_rejects_empty_table(monkeypatch):
    monkeypatch.setattr(tpch_seeder, "TPCH_TABLES", ["orders"])

    class EmptyTableConnector:
        def execute_query(self, _sql: str, timeout_seconds: int):
            return SimpleNamespace(success=True, row_count=0)

    assert _probe_duckdb_connector(EmptyTableConnector()) is False


def test_borrowed_connection_remains_open_when_connector_closes(tmp_path):
    db_path = tmp_path / "warehouse.duckdb"
    seeded = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    seeded.close()
    connection = open_duckdb_connection(str(db_path), read_only=True)
    connector = DuckDBConnector(connection=connection)

    connector.close()

    assert connection.execute("SELECT 1").fetchone() == (1,)
    connection.close()


def test_estimate_query_cost_within_budget(memory_db_connector: DuckDBConnector):
    """Kiểm tra ước lượng chi phí bằng EXPLAIN nằm trong ngân sách cho phép (1GB)."""
    sql = "SELECT * FROM lineitem JOIN orders ON l_orderkey = o_orderkey LIMIT 100"
    estimate = memory_db_connector.estimate_query_cost(
        sql,
        max_budget_bytes=1073741824,  # 1GB
    )

    assert estimate.is_within_budget is True
    assert estimate.estimated_bytes > 0
    assert estimate.estimated_rows > 0
    assert estimate.max_budget_bytes == 1073741824
    # Kiểm tra đã sử dụng đúng DuckDB EXPLAIN execution plan
    assert "EXPLAIN Cost Guard" in estimate.explanation
    assert "lineitem" in estimate.explanation


def test_estimate_query_cost_exceeds_budget(memory_db_connector: DuckDBConnector):
    """Kiểm tra chặn truy vấn khi chi phí ước lượng từ EXPLAIN vượt quá ngân sách."""
    sql = "SELECT * FROM lineitem"
    # Đặt budget cực nhỏ (100 bytes) để kích hoạt vượt budget
    estimate = memory_db_connector.estimate_query_cost(sql, max_budget_bytes=100)

    assert estimate.is_within_budget is False
    assert estimate.estimated_bytes > estimate.max_budget_bytes
    assert estimate.explanation is not None
    assert "EXPLAIN Cost Guard" in estimate.explanation


def test_execute_query_timeout(memory_db_connector: DuckDBConnector):
    """Kiểm tra xử lý timeout khi thực thi truy vấn vượt quá thời gian cho phép."""
    import concurrent.futures
    from unittest.mock import patch

    sql = "SELECT * FROM lineitem"
    with patch(
        "concurrent.futures.Future.result",
        side_effect=concurrent.futures.TimeoutError(),
    ):
        result = memory_db_connector.execute_query(sql, timeout_seconds=1)

    assert result.success is False
    assert result.error_message is not None
    assert "thời gian tối đa" in result.error_message


def test_timeout_interrupts_only_its_concurrent_query(
    memory_db_connector: DuckDBConnector,
) -> None:
    import concurrent.futures
    import threading

    start = threading.Barrier(3)
    slow_query_started = threading.Event()
    slow_interrupt_requested = threading.Event()
    fast_query_started = threading.Event()
    fast_query_release = threading.Event()
    cursors = []
    cursor_lock = threading.Lock()

    class InterruptibleCursor:
        def __init__(self, cursor) -> None:
            self._cursor = cursor
            self._is_slow_query = False
            self._is_fast_query = False
            self.interrupt_count = 0

        def execute(self, sql: str):
            if sql == "SELECT WAIT_FOR_TIMEOUT_INTERRUPT":
                self._is_slow_query = True
                slow_query_started.set()
                if not slow_interrupt_requested.wait(timeout=5):
                    raise AssertionError("slow cursor was not interrupted")
                return self
            if sql == "SELECT 42 AS answer":
                self._is_fast_query = True
                fast_query_started.set()
                if not fast_query_release.wait(timeout=5):
                    raise AssertionError("fast query was not released by the test")
            self._cursor.execute(sql)
            return self

        @property
        def description(self):
            return self._cursor.description

        def fetchall(self):
            return self._cursor.fetchall()

        def interrupt(self) -> None:
            self.interrupt_count += 1
            if self._is_slow_query:
                slow_interrupt_requested.set()

        def close(self) -> None:
            self._cursor.close()

    class InterruptibleConnection:
        def execute(self, sql: str):
            return memory_db_connector._conn.execute(sql)

        def cursor(self) -> InterruptibleCursor:
            cursor = InterruptibleCursor(memory_db_connector._conn.cursor())
            with cursor_lock:
                cursors.append(cursor)
            return cursor

    connector = DuckDBConnector(connection=InterruptibleConnection())

    def execute_slow_query():
        start.wait()
        return connector.execute_query("SELECT WAIT_FOR_TIMEOUT_INTERRUPT", 0.2)

    def execute_fast_query():
        start.wait()
        assert slow_query_started.wait(timeout=2)
        estimate = connector.estimate_query_cost("SELECT c_custkey FROM customer")
        return estimate, connector.execute_query("SELECT 42 AS answer", 5)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        slow_query = executor.submit(execute_slow_query)
        fast_query = executor.submit(execute_fast_query)
        start.wait()
        try:
            assert slow_query_started.wait(timeout=2)
            assert fast_query_started.wait(timeout=2)
            slow_result = slow_query.result(timeout=5)
            slow_cursor = next(cursor for cursor in cursors if cursor._is_slow_query)
            fast_cursor = next(cursor for cursor in cursors if cursor._is_fast_query)
            assert slow_cursor.interrupt_count == 1
            assert fast_cursor.interrupt_count == 0
        finally:
            fast_query_release.set()
        cost_estimate, fast_result = fast_query.result(timeout=5)

    assert slow_result.success is False
    assert "thời gian tối đa" in (slow_result.error_message or "")
    assert cost_estimate.is_within_budget is True
    assert "customer" in cost_estimate.explanation
    assert fast_result.success is True
    assert fast_result.data == [{"answer": 42}]


def test_concurrent_cost_estimates_use_isolated_cursors(
    memory_db_connector: DuckDBConnector,
) -> None:
    import concurrent.futures

    work = [("customer", "SELECT c_custkey FROM customer")] * 80 + [
        ("orders", "SELECT o_orderkey FROM orders")
    ] * 80

    def estimate(item: tuple[str, str]) -> tuple[str, object]:
        table, sql = item
        return table, memory_db_connector.estimate_query_cost(sql)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(estimate, work))

    for table, result in results:
        assert result.is_within_budget is True
        assert table in result.explanation


def test_estimate_query_cost_fail_closed_on_error(memory_db_connector: DuckDBConnector):
    """Kiểm tra nguyên lý Fail-Closed: Khi EXPLAIN thất bại, truy vấn phải bị đánh dấu is_within_budget=False."""
    # Câu SQL chứa bảng hoặc cú pháp sai khiến EXPLAIN không thể sinh plan
    invalid_sql = "SELECT * FROM non_existent_table_xyz"
    estimate = memory_db_connector.estimate_query_cost(
        invalid_sql, max_budget_bytes=1000000
    )

    assert estimate.is_within_budget is False
    assert estimate.estimated_bytes > estimate.max_budget_bytes
    assert "Fail-Closed" in estimate.explanation


def test_bigquery_estimate_query_cost_fail_closed_missing_lib():
    """Kiểm tra nguyên lý Fail-Closed: BigQuery connector phải từ chối khi thiếu thư viện google-cloud-bigquery."""
    from src.utils.db_connector import BigQueryConnector

    bq_connector = BigQueryConnector(project_id="test_proj", dataset_id="test_ds")
    estimate = bq_connector.estimate_query_cost("SELECT 1", max_budget_bytes=1000)

    assert estimate.is_within_budget is False
    assert estimate.estimated_bytes > estimate.max_budget_bytes
    assert "Fail-Closed" in estimate.explanation


def test_duckdb_source_identity_caches_without_rehashing_or_querying_and_hides_paths(
    tmp_path, monkeypatch
):
    """DuckDB source identity caches by (generation, db_stat, wal_stat), avoids warehouse queries, and hides physical paths."""
    import os
    from pathlib import Path

    from src.utils import db_connector

    db_path = tmp_path / "secret_dir_name" / "warehouse_alpha.duckdb"
    db_path.parent.mkdir(parents=True)
    seeded = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    seeded.close()

    connector = DuckDBConnector(db_path=str(db_path), read_only=True)
    try:
        hash_calls: list[Path] = []
        real_hash = db_connector._hash_file_sha256

        def spy_hash(path: Path) -> str:
            hash_calls.append(path)
            return real_hash(path)

        def fail_if_queried(*_args, **_kwargs):
            raise AssertionError("get_source_identity must not query warehouse data")

        monkeypatch.setattr(db_connector, "_hash_file_sha256", spy_hash)
        monkeypatch.setattr(connector, "execute_query", fail_if_queried)

        first = connector.get_source_identity()
        second = connector.get_source_identity()

        assert first.is_trusted is True
        assert first.snapshot_fingerprint is not None
        assert first.wal_present is False
        assert first.claims_transaction_isolation is False
        assert first.claims_period_completeness is False
        assert "net_revenue" in first.metric_catalog_versions
        assert first == second
        assert len(hash_calls) == 1

        # Physical path / directory / filename must never appear in public identity
        serialized = first.model_dump_json()
        assert "secret_dir_name" not in serialized
        assert "warehouse_alpha.duckdb" not in serialized
        assert str(tmp_path) not in serialized

        # Touching mtime invalidates stat cache and re-hashes; unchanged content keeps same fingerprint
        stat = db_path.stat()
        os.utime(db_path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))
        after_mtime = connector.get_source_identity()
        assert len(hash_calls) == 2
        assert after_mtime.snapshot_fingerprint == first.snapshot_fingerprint

        # Replacing file with different content changes fingerprint
        connector.close()
        replacement = seed_tpch_data(db_path=str(tmp_path / "other.duckdb"), scale_factor=0.01)
        replacement.execute("INSERT INTO region VALUES (99, 'TEST', 'changed')")
        replacement.close()
        (tmp_path / "other.duckdb").replace(db_path)

        reopened = DuckDBConnector(db_path=str(db_path), read_only=True)
        try:
            changed = reopened.get_source_identity()
            assert changed.is_trusted is True
            assert changed.connector_generation > first.connector_generation
            assert changed.snapshot_fingerprint != first.snapshot_fingerprint
        finally:
            reopened.close()
    finally:
        connector.close()


@pytest.mark.parametrize(
    "wal_scenario",
    [
        "wal_added",
        "wal_modified",
        "wal_removed",
        "wal_mid_hash_mutation",
        "wal_unreadable",
    ],
)
def test_duckdb_source_identity_wal_and_instability_handling(
    tmp_path, monkeypatch, wal_scenario: str
):
    """WAL sidecar changes affect fingerprint, and unstable/unreadable WAL marks source untrusted (never drops WAL)."""
    from pathlib import Path

    from src.utils import db_connector

    db_path = tmp_path / f"{wal_scenario}.duckdb"
    wal_path = Path(f"{db_path}.wal")
    seeded = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    seeded.close()

    connector = DuckDBConnector(db_path=str(db_path), read_only=True)
    try:
        baseline = connector.get_source_identity()
        assert baseline.is_trusted is True
        assert baseline.wal_present is False

        if wal_scenario == "wal_added":
            wal_path.write_bytes(b"wal-frame-1")
            ident = connector.get_source_identity()
            assert ident.is_trusted is True
            assert ident.wal_present is True
            assert ident.snapshot_fingerprint != baseline.snapshot_fingerprint
        elif wal_scenario == "wal_modified":
            wal_path.write_bytes(b"wal-frame-1")
            with_wal = connector.get_source_identity()
            wal_path.write_bytes(b"wal-frame-2-longer")
            modified = connector.get_source_identity()
            assert modified.is_trusted is True
            assert modified.wal_present is True
            assert modified.snapshot_fingerprint != with_wal.snapshot_fingerprint
        elif wal_scenario == "wal_removed":
            wal_path.write_bytes(b"wal-frame-1")
            with_wal = connector.get_source_identity()
            assert with_wal.wal_present is True
            wal_path.unlink()
            removed = connector.get_source_identity()
            assert removed.is_trusted is True
            assert removed.wal_present is False
            assert removed.snapshot_fingerprint == baseline.snapshot_fingerprint
        elif wal_scenario == "wal_mid_hash_mutation":
            wal_path.write_bytes(b"wal-frame-1")
            real_hash = db_connector._hash_file_sha256

            def mutate_during_wal_hash(path: Path) -> str:
                digest = real_hash(path)
                if path == wal_path:
                    wal_path.write_bytes(b"wal-frame-mutated-mid-read")
                return digest

            monkeypatch.setattr(db_connector, "_hash_file_sha256", mutate_during_wal_hash)
            unstable = connector.get_source_identity()
            assert unstable.is_trusted is False
            assert unstable.snapshot_fingerprint is None
            assert unstable.untrusted_reason == "file_or_wal_unstable"
            assert unstable.wal_present is True
        elif wal_scenario == "wal_unreadable":
            wal_path.write_bytes(b"wal-frame-1")
            real_hash = db_connector._hash_file_sha256

            def fail_wal_read(path: Path) -> str:
                if path == wal_path:
                    raise PermissionError("WAL locked")
                return real_hash(path)

            monkeypatch.setattr(db_connector, "_hash_file_sha256", fail_wal_read)
            unreadable = connector.get_source_identity()
            assert unreadable.is_trusted is False
            assert unreadable.snapshot_fingerprint is None
            assert unreadable.untrusted_reason == "file_or_wal_unstable"
            assert unreadable.wal_present is True
    finally:
        connector.close()


def test_duckdb_reconnect_advances_connector_generation_and_refreshes_identity(
    tmp_path, monkeypatch
):
    """reconnect_duckdb_connector publishes a new connector generation and invalidates prior generation identity."""
    from src.utils import db_connector

    db_path = tmp_path / "reconnect_source.duckdb"
    seeded = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    seeded.close()

    monkeypatch.setattr(db_connector, "_default_duckdb_connector", None)
    monkeypatch.setattr(db_connector, "_last_reconnect_at", 0.0)
    monkeypatch.setattr(db_connector, "_last_reconnect_result", None)
    monkeypatch.setattr(
        db_connector, "get_settings", lambda: SimpleNamespace(duckdb_path=str(db_path))
    )

    try:
        first_conn = db_connector.get_duckdb_connector()
        first_id = db_connector.get_current_source_identity()
        assert first_id.is_trusted is True

        assert db_connector.reconnect_duckdb_connector() is True
        second_conn = db_connector.get_duckdb_connector()
        second_id = db_connector.get_current_source_identity()

        assert second_conn is not first_conn
        assert second_id.connector_generation > first_id.connector_generation
        assert second_id.source_id == first_id.source_id
        assert second_id.snapshot_fingerprint == first_id.snapshot_fingerprint
    finally:
        db_connector.close_duckdb_connector()


def test_ephemeral_and_bigquery_sources_fail_closed_without_exposing_connection_details(
    memory_db_connector: DuckDBConnector,
):
    from src.utils.db_connector import BigQueryConnector

    mem_id = memory_db_connector.get_source_identity()
    assert mem_id.is_trusted is False
    assert mem_id.snapshot_fingerprint is None
    assert mem_id.untrusted_reason == "borrowed_connection_unverified"
    assert ":memory:" not in mem_id.source_id

    owned_mem = DuckDBConnector(db_path=":memory:")
    try:
        owned_mem_id = owned_mem.get_source_identity()
        assert owned_mem_id.is_trusted is False
        assert owned_mem_id.snapshot_fingerprint is None
        assert owned_mem_id.untrusted_reason == "in_memory_ephemeral"
        assert ":memory:" not in owned_mem_id.source_id
    finally:
        owned_mem.close()

    bq_id = BigQueryConnector(
        project_id="private-gcp-proj", dataset_id="secret_ds"
    ).get_source_identity()
    assert bq_id.is_trusted is False
    assert bq_id.snapshot_fingerprint is None
    assert "private-gcp-proj" not in bq_id.model_dump_json()
    assert "secret_ds" not in bq_id.model_dump_json()


def test_borrowed_connection_with_mismatched_db_path_stays_untrusted(tmp_path):
    """An injected connection on DB A with explicit db_path=B must stay untrusted and never fingerprint B."""
    db_a = tmp_path / "source_alpha.duckdb"
    db_b = tmp_path / "source_beta.duckdb"
    for target in (db_a, db_b):
        seeded = seed_tpch_data(db_path=str(target), scale_factor=0.01)
        seeded.close()

    conn_a = open_duckdb_connection(str(db_a), read_only=True)
    connector = DuckDBConnector(db_path=str(db_b), connection=conn_a)
    try:
        ident = connector.get_source_identity()
        assert ident.is_trusted is False
        assert ident.snapshot_fingerprint is None
        assert ident.untrusted_reason == "borrowed_connection_unverified"
        assert "source_alpha" not in ident.model_dump_json()
        assert "source_beta" not in ident.model_dump_json()
    finally:
        conn_a.close()


def test_relative_db_path_freezes_canonical_binding_across_cwd_changes(
    tmp_path, monkeypatch
):
    """Opening with a relative db_path freezes the canonical file so later CWD changes cannot retarget identity."""
    dir_a = tmp_path / "dir_a"
    dir_b = tmp_path / "dir_b"
    dir_a.mkdir()
    dir_b.mkdir()
    db_a = dir_a / "warehouse.duckdb"
    db_b = dir_b / "warehouse.duckdb"

    conn_a = seed_tpch_data(db_path=str(db_a), scale_factor=0.01)
    conn_a.close()
    conn_b = seed_tpch_data(db_path=str(db_b), scale_factor=0.01)
    conn_b.execute("INSERT INTO region VALUES (99, 'OTHER_DIR', 'different')")
    conn_b.close()

    monkeypatch.chdir(dir_a)
    connector = DuckDBConnector(db_path="warehouse.duckdb", read_only=True)
    try:
        before = connector.get_source_identity()
        assert before.is_trusted is True

        # Switch CWD to dir_b which also has a different warehouse.duckdb
        monkeypatch.chdir(dir_b)
        connector.invalidate_source_identity_cache()
        after = connector.get_source_identity()
        assert after.is_trusted is True
        assert after.source_id == before.source_id
        assert after.snapshot_fingerprint == before.snapshot_fingerprint
    finally:
        connector.close()


@pytest.mark.parametrize("mutate_target", ["db", "wal"])
def test_warmed_cache_hit_rechecks_db_and_wal_stat_pair_and_fails_closed_on_change(
    tmp_path, monkeypatch, mutate_target: str
):
    """On a warmed cache hit, a stat change detected during verification recheck must fail closed and clear cache."""
    from pathlib import Path

    from src.utils import db_connector

    db_path = tmp_path / f"warm_cache_{mutate_target}.duckdb"
    wal_path = Path(f"{db_path}.wal")
    seeded = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    seeded.close()
    wal_path.write_bytes(b"initial-wal")

    connector = DuckDBConnector(db_path=str(db_path), read_only=True)
    try:
        warmed = connector.get_source_identity()
        assert warmed.is_trusted is True
        assert warmed.wal_present is True

        real_stat_key = db_connector._file_stat_key
        calls = 0

        def flaky_stat_key(path: Path):
            nonlocal calls
            calls += 1
            res = real_stat_key(path)
            # First two calls match cache_key (db, wal); third/fourth are cache-hit verify recheck.
            if mutate_target == "db" and calls == 3 and path == db_path and res is not None:
                return (res[0], res[1], res[2] + 64, res[3] + 1)
            if mutate_target == "wal" and calls == 4 and path == wal_path and res is not None:
                return (res[0], res[1], res[2] + 64, res[3] + 1)
            return res

        monkeypatch.setattr(db_connector, "_file_stat_key", flaky_stat_key)
        unstable = connector.get_source_identity()
        assert unstable.is_trusted is False
        assert unstable.snapshot_fingerprint is None
        assert unstable.untrusted_reason == "file_or_wal_unstable"
        assert connector._cached_identity is None
    finally:
        connector.close()


def test_source_identity_cache_isolates_returned_objects_from_caller_mutation(tmp_path):
    """Mutating scalar or nested metric_catalog_versions on a returned SourceIdentity must never corrupt cache."""
    db_path = tmp_path / "immutable_cache.duckdb"
    seeded = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    seeded.close()

    connector = DuckDBConnector(db_path=str(db_path), read_only=True)
    try:
        first = connector.get_source_identity(
            metric_catalog_versions={"net_revenue": "1.0.0"}
        )
        orig_source_id = first.source_id
        orig_snapshot = first.snapshot_fingerprint

        # Mutate both scalar and nested fields on the first returned object
        first.source_id = "tampered:source"
        first.snapshot_fingerprint = "sha256:tampered"
        first.is_trusted = False
        first.metric_catalog_versions["net_revenue"] = "9.9.9"
        first.metric_catalog_versions["injected"] = "0.0.0"

        # Cache hit must return pristine values unaffected by caller mutation
        second = connector.get_source_identity(
            metric_catalog_versions={"net_revenue": "1.0.0"}
        )
        assert second is not first
        assert second.source_id == orig_source_id
        assert second.snapshot_fingerprint == orig_snapshot
        assert second.is_trusted is True
        assert second.metric_catalog_versions == {"net_revenue": "1.0.0"}

        # Mutating the second returned object must also leave subsequent reads pristine
        second.metric_catalog_versions["net_revenue"] = "8.8.8"
        third = connector.get_source_identity(
            metric_catalog_versions={"net_revenue": "1.0.0"}
        )
        assert third is not second
        assert third.metric_catalog_versions == {"net_revenue": "1.0.0"}
    finally:
        connector.close()


@pytest.mark.parametrize(
    "replace_stage",
    ["initial_stat", "cache_hit_recheck", "post_hash_stat"],
)
def test_open_connector_fails_closed_when_bound_path_file_identity_is_replaced(
    tmp_path, monkeypatch, replace_stage: str
):
    """Replacing the file at the bound path while _conn stays open must fail closed without breaking queries."""
    from pathlib import Path

    from src.utils import db_connector

    db_path = tmp_path / f"replaced_while_open_{replace_stage}.duckdb"
    seeded = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    seeded.close()

    connector = DuckDBConnector(db_path=str(db_path), read_only=True)
    try:
        if replace_stage in {"initial_stat", "cache_hit_recheck"}:
            warmed = connector.get_source_identity()
            assert warmed.is_trusted is True
            assert warmed.snapshot_fingerprint is not None

        real_stat_key = db_connector._file_stat_key
        db_stat_calls = 0

        def replaced_stat_key(path: Path):
            nonlocal db_stat_calls
            res = real_stat_key(path)
            if path != db_path or res is None:
                return res
            db_stat_calls += 1
            if replace_stage == "initial_stat":
                return (res[0], res[1] + 1, res[2], res[3])
            if replace_stage in {"cache_hit_recheck", "post_hash_stat"} and db_stat_calls >= 2:
                return (res[0], res[1] + 1, res[2], res[3])
            return res

        monkeypatch.setattr(db_connector, "_file_stat_key", replaced_stat_key)
        replaced = connector.get_source_identity()

        assert replaced.is_trusted is False
        assert replaced.snapshot_fingerprint is None
        assert replaced.untrusted_reason == "source_file_replaced"
        assert connector._cached_identity is None

        # Open connection must remain usable even after source identity fails closed
        query_res = connector.execute_query("SELECT 1 AS ok")
        assert query_res.success is True
        assert query_res.data == [{"ok": 1}]
    finally:
        connector.close()
