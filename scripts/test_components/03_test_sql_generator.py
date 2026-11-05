"""Component 3 Test: Task SQL Generator (DuckDB Dialect & TPC-H Golden Rules).
Target: src/agents/sql_generator.py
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
    check_prerequisites,
    create_base_parser,
    print_banner,
    print_fail,
    print_pass,
    print_section,
    run_interactive_loop,
)
from src.agents.schema_retriever import retrieve_schema_context
from src.agents.sql_generator import generate_sql
from src.utils.ast_sanitizer import sanitize_and_validate_sql


def test_custom_question(
    question: str, error_msg: str | None = None, verbose: bool = False
) -> None:
    print_section(f"Đang sinh SQL cho câu hỏi: '{question}'")
    schema_res = retrieve_schema_context(question)
    error_context = (
        {"failed_sql": "SELECT dummy FROM lineitem", "error_message": error_msg}
        if error_msg
        else None
    )

    t0 = time.perf_counter()
    res = generate_sql(
        question=question,
        schema_context=schema_res.context_markdown,
        error_context=error_context,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000

    print(f"\n[Generated DuckDB SQL] ({elapsed_ms:.1f}ms):")
    print("-" * 50)
    print(res.sql)
    print("-" * 50)
    print(f"Giải thích: {res.explanation}")
    ast_check = sanitize_and_validate_sql(res.sql) if res.sql else None
    actual_tables = ast_check.tables_used if ast_check else schema_res.selected_tables
    print(f"Bảng sử dụng (AST): {actual_tables}")
    if res.assumptions:
        print(f"Giả định: {res.assumptions}")

    if verbose:
        print(f"Raw Result: {res.model_dump()}")


def run_automated_suite(verbose: bool = False) -> int:
    print_banner("COMPONENT 3: TASK SQL GENERATOR SUITE")
    if not check_prerequisites(require_db=False):
        return 1

    failed = 0

    # TC3.1: Natural DATE Golden Rule (No date_dim)
    t0 = time.perf_counter()
    q1 = "Tổng số lượng đơn hàng được đặt trong năm 1995"
    try:
        schema1 = retrieve_schema_context(q1)
        res1 = generate_sql(q1, schema_context=schema1.context_markdown)
        sql_lower = res1.sql.lower()
        assert "date_dim" not in sql_lower, "Vi phạm: Chứa bảng cấm 'date_dim'!"
        assert "1995" in sql_lower and (
            "o_orderdate" in sql_lower or "extract" in sql_lower
        ), "Chưa lọc đúng cột ngày o_orderdate năm 1995!"
        print_pass(
            "TC3.1",
            f"Natural DATE Rule (Không dùng date_dim) -> SQL: {res1.sql.strip()[:60]}...",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail(
            "TC3.1",
            "Natural DATE Rule",
            e,
            (time.perf_counter() - t0) * 1000,
        )

    # TC3.2: Net Revenue Formula Rule: SUM(l_extendedprice * (1 - l_discount))
    t0 = time.perf_counter()
    q2 = "Tính tổng doanh thu thuần của tất cả các đơn hàng"
    try:
        schema2 = retrieve_schema_context(q2)
        res2 = generate_sql(q2, schema_context=schema2.context_markdown)
        sql_lower2 = res2.sql.lower()
        assert "l_extendedprice" in sql_lower2 and "l_discount" in sql_lower2, (
            "Thiếu công thức doanh thu thuần: l_extendedprice * (1 - l_discount)"
        )
        print_pass(
            "TC3.2",
            "Net Revenue Formula -> Áp dụng đúng công thức chiết khấu dbt metrics",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail(
            "TC3.2",
            "Net Revenue Formula",
            e,
            (time.perf_counter() - t0) * 1000,
        )

    # TC3.3: Error Feedback Self-Correction
    t0 = time.perf_counter()
    q3 = "Top 5 khách hàng có doanh thu lớn nhất"
    try:
        schema3 = retrieve_schema_context(q3)
        fake_err = {
            "failed_sql": "SELECT c_name, SUM(revenue) FROM customer GROUP BY c_name",
            "error_message": "Binder Error: Referenced column 'revenue' not found",
        }
        res3 = generate_sql(
            q3, schema_context=schema3.context_markdown, error_context=fake_err
        )
        assert (
            "l_extendedprice" in res3.sql.lower() or "c_custkey" in res3.sql.lower()
        ), "Chưa sửa lỗi theo error_context feedback!"
        print_pass(
            "TC3.3",
            "Error-Feedback Self-Correction -> Sửa thành công lỗi cột 'revenue' không tồn tại",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail(
            "TC3.3",
            "Self-Correction Feedback",
            e,
            (time.perf_counter() - t0) * 1000,
        )

    print(f"\nKết quả Component 3: {3 - failed}/3 ca kiểm thử ĐẠT.")
    return failed


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 3: Task SQL Generator (DuckDB Dialect & TPC-H Golden Rules)"
    )
    parser.add_argument(
        "-e",
        "--error",
        type=str,
        default=None,
        help="Giả lập thông báo lỗi để kiểm tra khả năng tự sửa lỗi (Self-Correction).",
    )
    args = parser.parse_args()

    if args.question:
        test_custom_question(args.question, error_msg=args.error, verbose=args.verbose)
    elif args.interactive:
        run_interactive_loop(
            "Task SQL Generator",
            lambda q: test_custom_question(q, verbose=args.verbose),
        )
    else:
        sys.exit(run_automated_suite(verbose=args.verbose))
