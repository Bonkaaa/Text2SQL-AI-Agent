"""Sub-Component 1 Test: Deterministic Semantic Result Validator.
Target: src/agents/analytics/semantic_validator.py

Kiểm tra tính đúng đắn ngữ nghĩa của kết quả DuckDB sau khi SQL đã thực thi:
- Bắt lỗi NULL trên các cột hàm tổng hợp (SUM, AVG) qua AST sqlglot.
- Phát hiện kết quả rỗng do điều kiện năm ngoài khoảng TPC-H (1992 - 1998).
- Phát hiện typo/sai chính tả trên giá trị danh mục (CATEGORICAL_REGISTRY).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

# Ensure repo root is available
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.test_components.common import (
    ComponentTestTracer,
    check_prerequisites,
    create_base_parser,
    print_banner,
    print_fail,
    print_pass,
    print_section,
    print_trace_saved,
    run_interactive_loop,
)
from src.agents.analytics.semantic_validator import validate_execution_semantics
from src.utils.db_connector import DuckDBConnector


def test_custom_sql(
    sql: str, question: str = "", verbose: bool = False
) -> None:
    print_section(f"Kiểm tra ngữ nghĩa SQL: {sql}")
    tracer = ComponentTestTracer(__file__)
    connector = DuckDBConnector(read_only=True)
    t0 = time.perf_counter()

    exec_res = connector.execute_query(sql)

    val_res = validate_execution_semantics(
        sql=sql,
        data=exec_res.data,
        columns=exec_res.columns,
        row_count=exec_res.row_count,
        question=question or "Truy vấn phân tích",
        db_connector=connector,
    )
    elapsed = (time.perf_counter() - t0) * 1000

    print(f"\n[Kết quả Thực thi DuckDB] ({exec_res.execution_time_ms:.1f}ms):")
    print(f"  -> Thành công       : {exec_res.success}")
    print(f"  -> Số dòng trả về   : {exec_res.row_count}")
    if exec_res.data:
        print(f"  -> Dữ liệu mẫu      : {exec_res.data[:2]}")

    print(f"\n[Kết quả Semantic Validation] ({elapsed:.1f}ms):")
    print(f"  -> Hợp lệ (is_valid): {val_res.is_valid}")
    if not val_res.is_valid:
        print(f"  -> Loại lỗi ngữ nghĩa: {val_res.error_type}")
        print(f"  -> Chỉ dẫn sửa đổi   : {val_res.actionable_feedback}")

    if verbose:
        print(f"\nRaw Validation Result: {val_res}")

    tracer.record(
        tc_id="CUSTOM",
        desc=f"Semantic Validation: '{sql}'",
        status="PASS" if val_res.is_valid else "FAIL",
        input_data={"sql": sql, "question": question},
        output_data={
            "is_valid": val_res.is_valid,
            "error_type": val_res.error_type,
            "actionable_feedback": val_res.actionable_feedback,
            "row_count": exec_res.row_count,
            "data_sample": exec_res.data[:2] if exec_res.data else [],
        },
        elapsed_ms=elapsed,
    )
    print_trace_saved(tracer.export())


def run_automated_suite(verbose: bool = False) -> int:
    print_banner("SUB-COMPONENT 1: DETERMINISTIC SEMANTIC RESULT VALIDATOR")
    if not check_prerequisites(require_db=True):
        return 1

    tracer = ComponentTestTracer(__file__)
    connector = DuckDBConnector(read_only=True)
    failed = 0

    # TC-SUB1.1: NULL Aggregate Detection
    t0 = time.perf_counter()
    sql_null = "SELECT SUM(CASE WHEN l_orderkey > 0 THEN NULL ELSE l_extendedprice END) as total_rev FROM lineitem"
    try:
        exec_null = connector.execute_query(sql_null)
        res_null = validate_execution_semantics(
            sql=sql_null,
            data=exec_null.data,
            columns=exec_null.columns,
            row_count=exec_null.row_count,
            question="Tính tổng doanh thu đơn hàng",
            db_connector=connector,
        )
        assert res_null.is_valid is False, "Kỳ vọng phát hiện lỗi NULL aggregate!"
        assert res_null.error_type in (
            "SEMANTIC_NULL_AGGREGATE",
            "NULL_AGGREGATE_PROJECTION",
            "SEMANTIC_EMPTY_RESULT",
        ), f"Unexpected error_type: {res_null.error_type}"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB1.1",
            f"NULL Aggregate Detection -> Bắt đúng lỗi: {res_null.error_type} ({res_null.actionable_feedback[:60]}...)",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB1.1",
            desc="NULL Aggregate Detection",
            status="PASS",
            input_data={"sql": sql_null},
            output_data={
                "is_valid": res_null.is_valid,
                "error_type": res_null.error_type,
                "feedback": res_null.actionable_feedback,
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB1.1", "NULL Aggregate Detection", e, elapsed)
        tracer.record(
            tc_id="TC-SUB1.1",
            desc="NULL Aggregate Detection",
            status="FAIL",
            input_data={"sql": sql_null},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB1.2: Typo in Categorical Value
    t0 = time.perf_counter()
    sql_typo = "SELECT c_custkey, c_name FROM customer WHERE c_mktsegment = 'AUTOMOBLIE'"
    try:
        exec_typo = connector.execute_query(sql_typo)
        res_typo = validate_execution_semantics(
            sql=sql_typo,
            data=exec_typo.data,
            columns=exec_typo.columns,
            row_count=exec_typo.row_count,
            question="Danh sách khách hàng thuộc phân khúc AUTOMOBLIE",
            db_connector=connector,
        )
        assert res_typo.is_valid is False, "Kỳ vọng phát hiện lỗi typo danh mục!"
        assert res_typo.error_type == "SEMANTIC_INVALID_CATEGORICAL"
        assert "AUTOMOBILE" in str(res_typo.actionable_feedback)
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB1.2",
            "Categorical Typo Detection -> Gợi ý sửa 'AUTOMOBLIE' thành 'AUTOMOBILE'",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB1.2",
            desc="Categorical Typo Detection",
            status="PASS",
            input_data={"sql": sql_typo},
            output_data={
                "is_valid": res_typo.is_valid,
                "error_type": res_typo.error_type,
                "feedback": res_typo.actionable_feedback,
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB1.2", "Categorical Typo Detection", e, elapsed)
        tracer.record(
            tc_id="TC-SUB1.2",
            desc="Categorical Typo Detection",
            status="FAIL",
            input_data={"sql": sql_typo},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB1.3: Hallucinated Out-of-bounds Year in SQL
    t0 = time.perf_counter()
    sql_year = "SELECT o_orderkey, o_totalprice FROM orders WHERE o_orderdate BETWEEN '2025-01-01' AND '2025-12-31'"
    try:
        exec_year = connector.execute_query(sql_year)
        res_year = validate_execution_semantics(
            sql=sql_year,
            data=exec_year.data,
            columns=exec_year.columns,
            row_count=exec_year.row_count,
            question="Cho tôi xem danh sách đơn hàng gần đây",
            db_connector=connector,
        )
        assert res_year.is_valid is False, "Kỳ vọng bắt lỗi năm ngoài biên TPC-H!"
        assert res_year.error_type in (
            "SEMANTIC_OUT_OF_BOUNDS_DATE",
            "EMPTY_RESULT_OUT_OF_BOUNDS_DATE",
        )
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB1.3",
            f"Out-of-bounds Date Detection -> Bắt đúng lỗi tự sinh năm 2025: {res_year.error_type}",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB1.3",
            desc="Out-of-bounds Date Detection",
            status="PASS",
            input_data={"sql": sql_year},
            output_data={
                "is_valid": res_year.is_valid,
                "error_type": res_year.error_type,
                "feedback": res_year.actionable_feedback,
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB1.3", "Out-of-bounds Date Detection", e, elapsed)
        tracer.record(
            tc_id="TC-SUB1.3",
            desc="Out-of-bounds Date Detection",
            status="FAIL",
            input_data={"sql": sql_year},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB1.4: Valid Analytical Query on Real TPC-H DuckDB
    t0 = time.perf_counter()
    sql_valid = "SELECT c_mktsegment, COUNT(*) as customer_count FROM customer GROUP BY c_mktsegment ORDER BY customer_count DESC LIMIT 5"
    try:
        exec_valid = connector.execute_query(sql_valid)
        assert exec_valid.row_count > 0, "Dữ liệu bảng customer không được rỗng!"
        res_valid = validate_execution_semantics(
            sql=sql_valid,
            data=exec_valid.data,
            columns=exec_valid.columns,
            row_count=exec_valid.row_count,
            question="Thống kê số lượng khách hàng theo từng phân khúc",
            db_connector=connector,
        )
        assert res_valid.is_valid is True, f"Kỳ vọng hợp lệ, nhưng nhận: {res_valid}"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB1.4",
            f"Valid SQL Validation -> Hợp lệ hoàn toàn ({exec_valid.row_count} dòng dữ liệu thật)",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB1.4",
            desc="Valid SQL Validation",
            status="PASS",
            input_data={"sql": sql_valid},
            output_data={
                "is_valid": res_valid.is_valid,
                "row_count": exec_valid.row_count,
                "sample": exec_valid.data[:2],
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB1.4", "Valid SQL Validation", e, elapsed)
        tracer.record(
            tc_id="TC-SUB1.4",
            desc="Valid SQL Validation",
            status="FAIL",
            input_data={"sql": sql_valid},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    print(f"\nKết quả Sub-Component 1: {4 - failed}/4 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Sub-Component 1: Deterministic Semantic Result Validator"
    )
    parser.add_argument(
        "-s",
        "--sql",
        type=str,
        default=None,
        help="Câu lệnh SQL tùy ý cần kiểm tra tính đúng đắn ngữ nghĩa.",
    )
    args = parser.parse_args()

    target_sql = args.sql or args.question
    if target_sql:
        test_custom_sql(target_sql, question=args.question or "", verbose=args.verbose)
    elif args.interactive:
        run_interactive_loop(
            "Semantic Validator (Gõ SQL kiểm tra)",
            lambda sql_cmd: test_custom_sql(
                sql_cmd, question=args.question or "", verbose=args.verbose
            ),
            prompt="Nhập câu SQL test > ",
        )
    else:
        sys.exit(run_automated_suite(verbose=args.verbose))
