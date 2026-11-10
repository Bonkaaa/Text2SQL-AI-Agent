from __future__ import annotations

from collections.abc import Generator
from unittest.mock import Mock

import duckdb
import pytest
import sqlglot
from sqlglot import exp

from src.agents.analytics.semantic_validator import (
    SemanticValidationResult,
    validate_execution_semantics,
)
from src.utils.db_connector import DuckDBConnector, QueryResult


class RecordingConnector(DuckDBConnector):
    def __init__(self, connection: duckdb.DuckDBPyConnection) -> None:
        super().__init__(db_path=":memory:", connection=connection)
        self.sql_calls: list[str] = []

    def execute_query(self, sql: str, timeout_seconds: int = 30) -> QueryResult:
        assert all(
            isinstance(statement, (exp.Select, exp.Union))
            for statement in sqlglot.parse(sql, read="duckdb")
        ), "Only SELECT queries may execute through the test connector"
        self.sql_calls.append(sql)
        return super().execute_query(sql, timeout_seconds=timeout_seconds)


@pytest.fixture(autouse=True)
def forbid_configured_warehouse(
    monkeypatch: pytest.MonkeyPatch,
) -> Generator[None, None, None]:
    getter = Mock(
        side_effect=AssertionError("Configured warehouse access is forbidden")
    )
    monkeypatch.setattr("src.utils.db_connector.get_duckdb_connector", getter)
    yield
    getter.assert_not_called()


@pytest.fixture
def warehouse() -> Generator[RecordingConnector, None, None]:
    connection = duckdb.connect(
        ":memory:",
        config={
            "autoinstall_known_extensions": "false",
            "autoload_known_extensions": "false",
        },
    )
    try:
        connection.execute(
            """
            CREATE TABLE customer (
                c_custkey INTEGER NOT NULL,
                c_mktsegment VARCHAR NOT NULL
            );
            INSERT INTO customer VALUES (1, 'AUTOMOBILE'), (2, 'BUILDING');
            CREATE TABLE orders (
                o_orderkey INTEGER NOT NULL,
                o_custkey INTEGER NOT NULL,
                o_orderstatus VARCHAR NOT NULL,
                o_totalprice DECIMAL(15, 2) NOT NULL,
                o_orderdate DATE NOT NULL
            );
            INSERT INTO orders VALUES (10, 2, 'F', 100, DATE '1995-01-01');
            CREATE TABLE lineitem (
                l_orderkey INTEGER NOT NULL,
                l_extendedprice DECIMAL(15, 2) NOT NULL,
                l_discount DECIMAL(4, 2) NOT NULL,
                l_quantity INTEGER NOT NULL,
                l_shipdate DATE NOT NULL
            );
            INSERT INTO lineitem VALUES (10, 100, 0.05, 1, DATE '1995-01-01');
            """
        )
        yield RecordingConnector(connection)
    finally:
        connection.close()


def _execute_and_validate(
    sql: str,
    warehouse: RecordingConnector,
    question: str = "Total value in the warehouse",
) -> tuple[QueryResult, SemanticValidationResult]:
    output = warehouse.execute_query(sql)
    assert output.success, output.error_message
    warehouse.sql_calls.clear()
    result = validate_execution_semantics(
        sql=sql,
        data=output.data,
        columns=output.columns,
        row_count=output.row_count,
        question=question,
        db_connector=warehouse,
    )
    return output, result


def test_semantic_validation_valid_result_passes():
    """Valid result with rows should pass with is_valid=True."""
    sql = "SELECT c_name, c_acctbal FROM customer WHERE c_mktsegment = 'AUTOMOBILE' LIMIT 5"
    data = [{"c_name": "Cust#1", "c_acctbal": 100.0}]
    columns = ["c_name", "c_acctbal"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=1,
        question="Khách hàng ngành ô tô",
    )
    assert res.is_valid is True
    assert res.error_type is None


def test_semantic_validation_null_aggregates_rejected():
    """If all aggregate values in data rows are None/NULL, flag as error."""
    sql = "SELECT c_mktsegment, SUM(c_acctbal) as total_bal FROM customer GROUP BY 1"
    data = [{"c_mktsegment": "AUTOMOBILE", "total_bal": None}]
    columns = ["c_mktsegment", "total_bal"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=1,
        question="Tổng số dư ngành ô tô",
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_NULL_AGGREGATE"
    assert "NULL" in res.actionable_feedback


def test_semantic_validation_ast_aggregate_with_neutral_alias():
    """AST detection: neutral alias like 'metric' or 'latest_date' on MIN/MAX/AVG should be recognized as aggregate."""
    sql = "SELECT c_mktsegment, AVG(c_acctbal) as metric, MAX(c_acctbal) as max_val FROM customer GROUP BY 1"
    data = [{"c_mktsegment": "AUTOMOBILE", "metric": None, "max_val": None}]
    columns = ["c_mktsegment", "metric", "max_val"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=1,
        question="Chỉ số khách hàng ngành ô tô",
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_NULL_AGGREGATE"


def test_semantic_validation_non_aggregate_price_column_not_flagged():
    """Non-aggregate columns with names like 'p_retailprice' or 's_acctbal' should NOT be flagged as aggregate NULLs."""
    sql = "SELECT p_partkey, p_retailprice FROM part WHERE p_size = 10 LIMIT 5"
    data = [{"p_partkey": 1, "p_retailprice": None}]
    columns = ["p_partkey", "p_retailprice"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=1,
        question="Lấy giá của phụ tùng",
    )
    # Cột không phải hàm tổng hợp, không được bắt lỗi SEMANTIC_NULL_AGGREGATE
    assert res.is_valid is True


def test_semantic_validation_legitimate_out_of_bounds_year_passes_as_no_data():
    """User intentionally asks for 2024 -> SQL filtering 2024 with 0 rows is legitimate empty data, NOT an error."""
    sql = "SELECT * FROM orders WHERE extract(year from o_orderdate) = 2024"
    data = []
    columns = ["o_orderkey", "o_orderdate"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=0,
        question="Tổng số đơn hàng trong năm 2024 là bao nhiêu?",
    )
    # Câu hỏi người dùng yêu cầu năm 2024, truy vấn trả về 0 dòng là đúng thực tế kho dữ liệu
    assert res.is_valid is True
    assert res.error_type is None


def test_semantic_validation_hallucinated_out_of_bounds_year_fails():
    """Model hallucinates year 2024 when user question did NOT request 2024 -> Flag as SEMANTIC_OUT_OF_BOUNDS_DATE."""
    sql = "SELECT * FROM orders WHERE extract(year from o_orderdate) = 2024"
    data = []
    columns = ["o_orderkey", "o_orderdate"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=0,
        question="Tổng số đơn hàng gần đây trong hệ thống",
    )
    # Câu hỏi không hỏi năm 2024, model tự hallucinate năm 2024 -> Cần báo lỗi để tự sửa
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_OUT_OF_BOUNDS_DATE"
    assert "1992" in res.actionable_feedback
    assert "1998" in res.actionable_feedback


def test_semantic_validation_ignores_non_date_numbers():
    """Non-date 4-digit numbers like LIMIT 2000 or c_custkey = 2001 should not be flagged as out-of-bounds dates."""
    sql = "SELECT c_custkey FROM customer WHERE c_custkey = 2001 LIMIT 2000"
    data = []
    columns = ["c_custkey"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=0,
        question="Khách hàng mã 2001",
    )
    assert res.is_valid is True


def test_semantic_validation_unexpected_empty_invalid_categorical():
    """Empty result due to mistyped categorical alias ('AUTO' vs 'AUTOMOBILE') should be flagged on predicate column."""
    sql = "SELECT * FROM customer WHERE c_mktsegment = 'AUTO'"
    data = []
    columns = ["c_custkey", "c_mktsegment"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=0,
        question="Khách hàng nhóm AUTO",
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_INVALID_CATEGORICAL"
    assert "AUTOMOBILE" in res.actionable_feedback


def test_semantic_validation_categorical_typo_with_difflib():
    """Typo like 'AUTOMOBLIE' on c_mktsegment should be detected and suggested 'AUTOMOBILE'."""
    sql = "SELECT * FROM customer WHERE c_mktsegment = 'AUTOMOBLIE'"
    data = []
    columns = ["c_custkey", "c_mktsegment"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=0,
        question="Khách hàng nhóm AUTOMOBLIE",
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_INVALID_CATEGORICAL"
    assert "AUTOMOBILE" in res.actionable_feedback


def test_semantic_validation_literal_in_case_when_ignored():
    """Literal 'Auto' inside CASE WHEN or SELECT expression should NOT be flagged as categorical error."""
    sql = "SELECT CASE WHEN o_orderstatus = 'F' THEN 'Auto' ELSE 'Manual' END, o_orderkey FROM orders WHERE o_orderstatus = 'F'"
    data = []
    columns = ["order_type", "o_orderkey"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=0,
        question="Đơn hàng loại F",
    )
    # Không được bắt nhầm 'Auto' trong THEN expression
    assert res.is_valid is True


def test_semantic_validation_categorical_wrapped_in_upper_or_lower():
    """Kiểm tra nhận diện đúng cột danh mục khi bị bọc trong hàm UPPER() hoặc LOWER()."""
    sql = "SELECT c_custkey FROM customer WHERE UPPER(c_mktsegment) = 'AUTO'"
    res = validate_execution_semantics(
        sql=sql,
        data=[],
        columns=["c_custkey"],
        row_count=0,
        question="Khách hàng ngành AUTO",
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_INVALID_CATEGORICAL"
    assert "AUTOMOBILE" in res.actionable_feedback


def test_semantic_validation_scalar_aggregate_null_on_empty_match_passes_as_no_data(
    warehouse: RecordingConnector,
) -> None:
    """SUM/AVG/MIN/MAX trên tập lọc không khớp hàng nào trả về 1 dòng NULL là kết quả no_data hợp lệ."""
    sql = "SELECT SUM(l_extendedprice) AS revenue, AVG(l_quantity) AS avg_qty FROM lineitem WHERE l_shipdate = '1995-12-31' AND l_orderkey < 0"
    data = [{"revenue": None, "avg_qty": None}]
    columns = ["revenue", "avg_qty"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=1,
        question="Doanh thu đơn hàng âm ngày 31 tháng 12 năm 1995",
        db_connector=warehouse,
    )
    assert res.is_valid is True
    assert res.actionable_feedback is not None
    assert "Không có bản ghi phù hợp" in res.actionable_feedback


def test_semantic_validation_group_by_aggregate_null_fails():
    """Khi có GROUP BY mà aggregate bị NULL (do lỗi biểu thức/chia 0) thì phải báo SEMANTIC_NULL_AGGREGATE."""
    sql = "SELECT o_orderstatus, SUM(o_totalprice) AS total FROM orders GROUP BY o_orderstatus"
    data = [{"o_orderstatus": "F", "total": None}]
    columns = ["o_orderstatus", "total"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=1,
        question="Doanh thu theo trạng thái đơn hàng",
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_NULL_AGGREGATE"
    assert "COALESCE" in res.actionable_feedback


def test_semantic_validation_ast_date_predicate_extract_year_between():
    """Bắt chính xác điều kiện BETWEEN dạng số nguyên trên EXTRACT(year) qua AST."""
    sql = "SELECT count(*) FROM orders WHERE EXTRACT(year FROM o_orderdate) BETWEEN 2024 AND 2025"
    res = validate_execution_semantics(
        sql=sql,
        data=[],
        columns=["count(*)"],
        row_count=0,
        question="Đơn hàng trong năm gần đây",
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_OUT_OF_BOUNDS_DATE"


def test_semantic_validation_date_in_comment_ignored():
    """Comment chứa năm 2099 không được gây false positive SEMANTIC_OUT_OF_BOUNDS_DATE."""
    sql = "-- Query for 2099 targets\nSELECT count(*) FROM orders WHERE o_orderdate >= '1995-01-01'"
    res = validate_execution_semantics(
        sql=sql,
        data=[{"count(*)": 100}],
        columns=["count(*)"],
        row_count=1,
        question="Đơn hàng từ năm 1995",
    )
    assert res.is_valid is True


def test_semantic_validation_categorical_in_select_case_ignored():
    """Literal 'AUTO' trong SELECT CASE WHEN không được bắt nhầm khi WHERE lọc đúng 'AUTOMOBILE'."""
    sql = (
        "SELECT CASE WHEN c_mktsegment = 'AUTO' THEN 'Car' ELSE 'Other' END AS lbl, c_custkey "
        "FROM customer WHERE c_mktsegment = 'AUTOMOBILE'"
    )
    res = validate_execution_semantics(
        sql=sql,
        data=[],
        columns=["lbl", "c_custkey"],
        row_count=0,
        question="Khách hàng ngành AUTOMOBILE",
    )
    assert res.is_valid is True


def test_semantic_validation_orderkey_is_not_date_predicate():
    """Điều kiện lọc trên o_orderkey = 2024 không được coi là date predicate."""
    sql = "SELECT * FROM orders WHERE o_orderkey = 2024"
    res = validate_execution_semantics(
        sql=sql,
        data=[],
        columns=["o_orderkey", "o_custkey"],
        row_count=0,
        question="Lấy chi tiết đơn hàng số 2024",
    )
    # Không bị bắt nhầm lỗi out of bounds date vì o_orderkey là khóa đơn hàng, không phải cột ngày
    assert res.error_type != "SEMANTIC_OUT_OF_BOUNDS_DATE"


@pytest.mark.parametrize(
    ("sql", "error_type"),
    [
        (
            (
                "WITH target AS (SELECT c_custkey FROM customer "
                "WHERE c_mktsegment = 'AUTO') SELECT c_custkey FROM target"
            ),
            "SEMANTIC_INVALID_CATEGORICAL",
        ),
        (
            (
                "SELECT c_custkey FROM (SELECT c_custkey FROM customer "
                "WHERE c_mktsegment = 'AUTO') AS target"
            ),
            "SEMANTIC_INVALID_CATEGORICAL",
        ),
        (
            (
                "SELECT c_custkey FROM customer WHERE c_mktsegment = 'AUTO' "
                "UNION ALL SELECT c_custkey FROM customer WHERE c_mktsegment = 'AUTO'"
            ),
            "SEMANTIC_INVALID_CATEGORICAL",
        ),
        (
            (
                "WITH target AS (SELECT o_totalprice FROM orders "
                "WHERE EXTRACT(year FROM o_orderdate) = 2024) "
                "SELECT * FROM target WHERE o_totalprice > 0"
            ),
            "SEMANTIC_OUT_OF_BOUNDS_DATE",
        ),
    ],
    ids=["cte", "derived-table", "union", "nested-date"],
)
def test_nested_filters_are_validated(
    warehouse: RecordingConnector, sql: str, error_type: str
) -> None:
    output, res = _execute_and_validate(sql, warehouse, "Recent warehouse results")
    assert output.row_count == 0
    assert res.is_valid is False
    assert res.error_type == error_type
    assert res.actionable_feedback is not None
    assert (
        "AUTOMOBILE" if error_type == "SEMANTIC_INVALID_CATEGORICAL" else "1992"
    ) in res.actionable_feedback


def test_semantic_validation_unaliased_grouped_aggregate_null_rejected():
    """ISSUE-04: Cột aggregate không đặt alias trả về NULL trong GROUP BY phải bị bắt lỗi."""
    sql = "SELECT o_orderstatus, SUM(NULLIF(o_totalprice, o_totalprice)) FROM orders GROUP BY o_orderstatus"
    data = [{"o_orderstatus": "O", "sum(nullif(o_totalprice, o_totalprice))": None}]
    columns = ["o_orderstatus", "sum(nullif(o_totalprice, o_totalprice))"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=1,
        question="Tổng giá theo trạng thái",
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_NULL_AGGREGATE"


def test_semantic_validation_zero_count_with_null_metric_catches_categorical_typo():
    """ISSUE-05: Truy vấn có COUNT(*)=0 đi kèm SUM(...)=NULL phải bắt lỗi typo 'AUTO' chứ không bỏ qua."""
    sql = (
        "SELECT COUNT(*) AS n, SUM(o_totalprice) AS total "
        "FROM customer JOIN orders ON c_custkey = o_custkey "
        "WHERE c_mktsegment = 'AUTO'"
    )
    data = [{"n": 0, "total": None}]
    columns = ["n", "total"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=1,
        question="Đếm và tính tổng đơn hàng ngành AUTO",
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_INVALID_CATEGORICAL"
    assert "AUTOMOBILE" in res.actionable_feedback


def test_semantic_validation_scalar_null_with_matching_rows_fails(
    warehouse: RecordingConnector,
) -> None:
    """ISSUE-06: Phép tính SUM trả về NULL khi có dòng dữ liệu khớp trong DB phải bị coi là lỗi tính toán."""
    sql = (
        "SELECT SUM(NULLIF(l_extendedprice, l_extendedprice) * (1 - l_discount)) "
        "AS revenue "
        "FROM lineitem WHERE l_shipdate = DATE '1995-01-01'"
    )
    output, res = _execute_and_validate(sql, warehouse, "Net revenue on 1995-01-01")
    assert output.data == [{"revenue": None}]
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_NULL_AGGREGATE"
    assert "công thức tổng hợp trả về NULL" in res.actionable_feedback


@pytest.mark.parametrize("alias", ["", " AS total"], ids=["unnamed", "aliased"])
def test_expanded_star_null_aggregate_rejected(
    warehouse: RecordingConnector, alias: str
) -> None:
    sql = (
        f"SELECT o.*, SUM(NULLIF(o.o_totalprice, o.o_totalprice)){alias} "
        "FROM orders AS o GROUP BY ALL"
    )
    output, res = _execute_and_validate(sql, warehouse)
    assert output.row_count == 1
    assert output.data[0][output.columns[-1]] is None
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_NULL_AGGREGATE"


@pytest.mark.parametrize("operator", ["UNION", "UNION ALL"])
@pytest.mark.parametrize("alias", ["", " AS own_total"], ids=["unnamed", "aliased"])
def test_later_union_branch_null_aggregate_rejected(
    warehouse: RecordingConnector, operator: str, alias: str
) -> None:
    sql = (
        "SELECT 'empty' AS status, CAST(NULL AS DECIMAL(15, 2)) AS total "
        f"WHERE FALSE {operator} "
        f"SELECT o_orderstatus, SUM(NULLIF(o_totalprice, o_totalprice)){alias} "
        "FROM orders GROUP BY o_orderstatus"
    )
    output, res = _execute_and_validate(sql, warehouse)
    assert output.data == [{"status": "F", "total": None}]
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_NULL_AGGREGATE"


@pytest.mark.parametrize(
    "counter",
    [
        "COUNT(o.o_orderkey)",
        "COUNT(*) FILTER (WHERE o.o_orderstatus = 'O')",
        "COUNT(*) - 1",
        "COUNT(NULL)",
    ],
    ids=["nullable", "filtered", "transformed", "null-constant"],
)
def test_positive_count_with_zero_counter_is_not_empty(
    warehouse: RecordingConnector, counter: str
) -> None:
    sql = (
        f"SELECT COUNT(*) AS customers, {counter} AS skipped "
        "FROM customer AS c LEFT JOIN orders AS o ON c.c_custkey = o.o_custkey "
        "WHERE c.c_custkey = 1 AND c.c_mktsegment IN ('AUTOMOBILE', 'AUTO')"
    )
    output, res = _execute_and_validate(
        sql, warehouse, "Automobile customers and orders"
    )
    assert output.data == [{"customers": 1, "skipped": 0}]
    assert res.is_valid is True
    assert res.error_type is None
    assert res.actionable_feedback is None
    assert warehouse.sql_calls == []


@pytest.mark.parametrize(
    "counter",
    [
        "COUNT(NULLIF(o_totalprice, o_totalprice))",
        "COUNT(*) FILTER (WHERE o_orderstatus = 'O')",
        "COUNT(*) - 1",
        "COUNT(NULL)",
    ],
    ids=["nullable", "filtered", "transformed", "null-constant"],
)
def test_zero_non_cardinality_counter_does_not_hide_null_formula(
    warehouse: RecordingConnector, counter: str
) -> None:
    sql = (
        f"SELECT {counter} AS n, SUM(NULLIF(o_totalprice, o_totalprice)) AS total "
        "FROM orders WHERE o_orderstatus = 'F'"
    )
    output, res = _execute_and_validate(sql, warehouse)
    assert output.data == [{"n": 0, "total": None}]
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_NULL_AGGREGATE"
    assert warehouse.sql_calls


@pytest.mark.parametrize("counter", ["COUNT(*)", "COUNT(1)", "COUNT('row')"])
@pytest.mark.parametrize(
    "requested_year", [False, True], ids=["unintended", "requested"]
)
def test_zero_input_count_checks_dates_without_a_connector(
    warehouse: RecordingConnector, counter: str, requested_year: bool
) -> None:
    sql = (
        f"SELECT {counter} AS n, SUM(o_totalprice) AS total "
        "FROM orders WHERE EXTRACT(year FROM o_orderdate) = 2024"
    )
    output = warehouse.execute_query(sql)
    assert output.success, output.error_message
    assert output.data == [{"n": 0, "total": None}]
    warehouse.sql_calls.clear()
    res = validate_execution_semantics(
        sql=sql,
        data=output.data,
        columns=output.columns,
        row_count=output.row_count,
        question="Total value in 2024" if requested_year else "Recent total value",
    )
    assert res.is_valid is requested_year
    assert res.error_type == (None if requested_year else "SEMANTIC_OUT_OF_BOUNDS_DATE")
    assert warehouse.sql_calls == []


@pytest.mark.parametrize("counter", ["COUNT(*)", "COUNT(1)", "COUNT('row')"])
def test_positive_input_count_rejects_null_formula_without_a_connector(
    warehouse: RecordingConnector, counter: str
) -> None:
    sql = (
        f"SELECT {counter} AS n, SUM(NULLIF(o_totalprice, o_totalprice)) AS total "
        "FROM orders WHERE o_orderstatus = 'F'"
    )
    output = warehouse.execute_query(sql)
    assert output.success, output.error_message
    assert output.data == [{"n": 1, "total": None}]
    warehouse.sql_calls.clear()
    res = validate_execution_semantics(
        sql=sql,
        data=output.data,
        columns=output.columns,
        row_count=output.row_count,
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_NULL_AGGREGATE"
    assert warehouse.sql_calls == []


def test_grouped_cte_outer_scalar_empty_sum_is_valid(
    warehouse: RecordingConnector,
) -> None:
    sql = (
        "WITH yearly AS (SELECT EXTRACT(year FROM o_orderdate) AS year, "
        "SUM(o_totalprice) AS total FROM orders GROUP BY 1) "
        "SELECT SUM(total) AS total FROM yearly WHERE year = 2024"
    )
    output, res = _execute_and_validate(sql, warehouse, "Total value in 2024")
    assert output.data == [{"total": None}]
    assert res.is_valid is True
    assert res.error_type is None
    assert res.actionable_feedback is not None
    assert "Không có bản ghi phù hợp" in res.actionable_feedback
    assert warehouse.sql_calls


@pytest.mark.parametrize(
    ("where", "post_clauses", "empty"),
    [
        ("o_orderkey < 0", "HAVING COUNT(*) = 0", True),
        ("o_orderkey < 0", "ORDER BY total", True),
        ("o_orderkey < 0", "HAVING COUNT(*) = 0 ORDER BY total", True),
        ("o_orderkey = 10", "ORDER BY total", False),
        ("o_orderkey = 10", "HAVING COUNT(*) > 0 ORDER BY total", False),
    ],
    ids=["empty-having", "empty-order", "empty-both", "matched-order", "matched-both"],
)
def test_scalar_null_probe_uses_pre_aggregation_input(
    warehouse: RecordingConnector, where: str, post_clauses: str, empty: bool
) -> None:
    sql = (
        "SELECT SUM(NULLIF(o_totalprice, o_totalprice)) AS total "
        f"FROM orders WHERE {where} {post_clauses}"
    )
    output, res = _execute_and_validate(sql, warehouse)
    assert output.data == [{"total": None}]
    assert res.is_valid is empty
    assert res.error_type == (None if empty else "SEMANTIC_NULL_AGGREGATE")
    assert warehouse.sql_calls
    probe_ast = sqlglot.parse_one(warehouse.sql_calls[-1], read="duckdb")
    assert probe_ast.args.get("having") is None
    assert probe_ast.args.get("order") is None


def test_correlated_projection_sum_with_empty_inner_scope_is_valid(
    warehouse: RecordingConnector,
) -> None:
    sql = (
        "SELECT (SELECT SUM(o_totalprice) FROM orders "
        "WHERE o_custkey = c.c_custkey) AS total "
        "FROM customer AS c WHERE c.c_custkey = 1"
    )
    output, res = _execute_and_validate(
        sql, warehouse, "Total order value for customer 1"
    )
    assert output.data == [{"total": None}]
    assert res.is_valid is True
    assert res.error_type is None
    assert res.actionable_feedback is None
    assert len(warehouse.sql_calls) == 1
    assert "EXISTS" in warehouse.sql_calls[0]
    assert "o_custkey = c.c_custkey" in warehouse.sql_calls[0]


@pytest.mark.parametrize("failure", ["unavailable", "unsuccessful", "raising"])
def test_scalar_null_unknown_cardinality_fails_verification(
    warehouse: RecordingConnector, failure: str
) -> None:
    sql = (
        "SELECT SUM(NULLIF(l_extendedprice, l_extendedprice)) AS revenue "
        "FROM lineitem WHERE l_shipdate = DATE '1995-01-01'"
    )
    output = warehouse.execute_query(sql)
    assert output.success, output.error_message
    assert output.data == [{"revenue": None}]
    connector = None
    if failure != "unavailable":
        connector = Mock(spec=DuckDBConnector)
        if failure == "unsuccessful":
            connector.execute_query.return_value = QueryResult(
                success=False, error_message="Isolated probe timeout"
            )
        else:
            connector.execute_query.side_effect = duckdb.ConnectionException(
                "Isolated unavailable connection"
            )
    res = validate_execution_semantics(
        sql=sql,
        data=output.data,
        columns=output.columns,
        row_count=output.row_count,
        question="Revenue on 1995-01-01",
        db_connector=connector,
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_VERIFICATION_FAILED"
    assert res.actionable_feedback is not None
    if connector is not None:
        connector.execute_query.assert_called_once()


@pytest.mark.parametrize("operator", ["UNION", "UNION ALL", "UNION ALL BY NAME"])
def test_scalar_union_empty_counts_preserve_no_data(
    warehouse: RecordingConnector, operator: str
) -> None:
    sql = (
        "SELECT COUNT(*) AS n, SUM(o_totalprice) AS total FROM orders "
        f"WHERE EXTRACT(year FROM o_orderdate) = 2024 {operator} "
        "SELECT COUNT(*) AS n, SUM(o_totalprice) AS total FROM orders "
        "WHERE EXTRACT(year FROM o_orderdate) = 2025"
    )
    output, result = _execute_and_validate(
        sql, warehouse, "Total value in 2024 and 2025"
    )
    assert all(row == {"n": 0, "total": None} for row in output.data)
    assert result.is_valid is True
    assert result.error_type is None
    assert warehouse.sql_calls == []


def test_union_by_name_maps_reordered_metric(
    warehouse: RecordingConnector,
) -> None:
    sql = (
        "SELECT SUM(NULLIF(o_totalprice,o_totalprice)) AS total, o_orderstatus AS status "
        "FROM orders GROUP BY o_orderstatus HAVING FALSE UNION ALL BY NAME "
        "SELECT o_orderstatus AS status, SUM(NULLIF(o_totalprice,o_totalprice)) AS total "
        "FROM orders GROUP BY o_orderstatus"
    )
    output, result = _execute_and_validate(sql, warehouse)
    assert output.data == [{"total": None, "status": "F"}]
    assert result.is_valid is False
    assert result.error_type == "SEMANTIC_NULL_AGGREGATE"
    assert "'total'" in result.actionable_feedback
    assert "'status'" not in result.actionable_feedback


def test_probe_preserves_alias_used_by_where(
    warehouse: RecordingConnector,
) -> None:
    sql = (
        "SELECT DATE '2024-01-01' AS cutoff, SUM(o_totalprice) AS total "
        "FROM orders WHERE o_orderdate >= cutoff"
    )
    output, result = _execute_and_validate(sql, warehouse, "Total value since 2024")
    assert output.data[0]["total"] is None
    assert result.is_valid is True
    assert result.error_type is None
    assert "AS cutoff" in warehouse.sql_calls[0]


def test_window_empty_frame_is_not_a_null_formula(
    warehouse: RecordingConnector,
) -> None:
    sql = (
        "SELECT COUNT(*) OVER() AS n, SUM(o_totalprice) OVER(ORDER BY o_orderkey "
        "ROWS BETWEEN 1 PRECEDING AND 1 PRECEDING) AS previous_total FROM orders"
    )
    output, result = _execute_and_validate(sql, warehouse)
    assert output.data == [{"n": 1, "previous_total": None}]
    assert result.is_valid is True
    assert result.actionable_feedback is None
    assert warehouse.sql_calls == []


@pytest.mark.parametrize("year", [1995, 2024])
def test_filtered_sum_uses_its_own_input(
    warehouse: RecordingConnector, year: int
) -> None:
    sql = (
        "SELECT COUNT(*) AS all_orders, SUM(NULLIF(o_totalprice, o_totalprice)) "
        f"FILTER(WHERE EXTRACT(year FROM o_orderdate) = {year}) AS total FROM orders"
    )
    output, result = _execute_and_validate(sql, warehouse, f"Total value in {year}")
    assert output.data == [{"all_orders": 1, "total": None}]
    assert result.is_valid is (year == 2024)
    assert result.error_type == (None if year == 2024 else "SEMANTIC_NULL_AGGREGATE")
    assert warehouse.sql_calls


def test_correlated_null_formula_with_matching_inner_input_is_rejected(
    warehouse: RecordingConnector,
) -> None:
    sql = (
        "SELECT (SELECT SUM(NULLIF(o_totalprice,o_totalprice)) FROM orders "
        "WHERE o_custkey = c.c_custkey) AS total "
        "FROM customer c WHERE c.c_custkey = 2"
    )
    output, result = _execute_and_validate(
        sql, warehouse, "Total order value for customer 2"
    )
    assert output.data == [{"total": None}]
    assert result.is_valid is False
    assert result.error_type == "SEMANTIC_NULL_AGGREGATE"
    assert "EXISTS" in warehouse.sql_calls[0]
    assert result.actionable_feedback is not None
