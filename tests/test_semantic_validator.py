from src.agents.analytics.semantic_validator import (
    validate_execution_semantics,
)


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


def test_semantic_validation_scalar_aggregate_null_on_empty_match_passes_as_no_data():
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


def test_semantic_validation_cte_nested_categorical_typo_caught():
    """ISSUE-03: Điều kiện lọc typo 'AUTO' nằm trong CTE phải được phát hiện và báo lỗi."""
    sql = "WITH target AS (SELECT c_custkey FROM customer WHERE c_mktsegment = 'AUTO') SELECT c_custkey FROM target"
    res = validate_execution_semantics(
        sql=sql,
        data=[],
        columns=["c_custkey"],
        row_count=0,
        question="Lấy khách hàng",
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_INVALID_CATEGORICAL"
    assert "AUTOMOBILE" in res.actionable_feedback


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


def test_semantic_validation_scalar_null_with_matching_rows_fails():
    """ISSUE-06: Phép tính SUM trả về NULL khi có dòng dữ liệu khớp trong DB phải bị coi là lỗi tính toán."""
    from unittest.mock import MagicMock

    from src.utils.db_connector import QueryResult

    sql = (
        "SELECT SUM(NULLIF(l_extendedprice, l_extendedprice)) AS revenue "
        "FROM lineitem WHERE l_shipdate = DATE '1995-01-01'"
    )
    data = [{"revenue": None}]
    columns = ["revenue"]

    mock_connector = MagicMock()
    # Mock probe: matching rows exist in database
    mock_connector.execute_query.return_value = QueryResult(
        success=True,
        data=[{"1": 1}],
        columns=["1"],
        row_count=1,
        execution_time_ms=1.0,
    )

    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=1,
        question="Doanh thu ngày 1995-01-01",
        db_connector=mock_connector,
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_NULL_AGGREGATE"
    assert "công thức tổng hợp trả về NULL" in res.actionable_feedback
