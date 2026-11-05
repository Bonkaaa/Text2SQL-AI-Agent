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


def test_semantic_validation_unexpected_empty_out_of_range_date():
    """Empty result due to year outside 1992-1998 should be flagged with helpful feedback."""
    sql = "SELECT * FROM orders WHERE extract(year from o_orderdate) = 2024"
    data = []
    columns = ["o_orderkey", "o_orderdate"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=0,
        question="Đơn hàng năm 2024",
    )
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
    # Không được coi là SEMANTIC_OUT_OF_BOUNDS_DATE vì 2000 là LIMIT và 2001 là key ID
    assert res.is_valid is True


def test_semantic_validation_unexpected_empty_literal_date():
    """Out-of-bounds year in date literal like '2024-05-01' should be flagged."""
    sql = "SELECT * FROM orders WHERE o_orderdate >= '2024-05-01'"
    data = []
    columns = ["o_orderkey", "o_orderdate"]
    res = validate_execution_semantics(
        sql=sql,
        data=data,
        columns=columns,
        row_count=0,
        question="Đơn hàng sau tháng 5/2024",
    )
    assert res.is_valid is False
    assert res.error_type == "SEMANTIC_OUT_OF_BOUNDS_DATE"


def test_semantic_validation_unexpected_empty_invalid_categorical():
    """Empty result due to mistyped categorical value ('AUTO' vs 'AUTOMOBILE') should be flagged."""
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
