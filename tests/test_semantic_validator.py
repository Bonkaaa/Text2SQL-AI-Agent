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
