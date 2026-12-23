"""Component 7 Test: Task SQL Generator (DuckDB Dialect & TPC-H Golden Rules).
Target: src/agents/sql_generator.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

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
from src.agents.schema_retriever import retrieve_schema_context
from src.agents.sql_generator import generate_sql
from src.models.rbac import _ANALYST_DENIED_COLUMNS
from src.models.state import SchemaContextResult
from src.utils.ast_sanitizer import sanitize_and_validate_sql
from src.utils.db_connector import DuckDBConnector


def build_schema_snapshot(schema_res: SchemaContextResult) -> dict[str, Any]:
    """Trích xuất snapshot thông tin từ Schema Retriever để lưu vết trace."""
    return {
        "selected_tables": schema_res.selected_tables,
        "join_conditions_suggested": schema_res.join_conditions,
        "categorical_filters_detected": schema_res.categorical_filters,
        "metric_formulas_injected": schema_res.metric_formulas,
        "context_chars": len(schema_res.context_markdown),
    }


def analyze_schema_alignment(sql: str, selected_tables: list[str]) -> dict[str, Any]:
    """Phân tích AST câu SQL và đối chiếu với Schema Context đã cung cấp."""
    if not sql or not sql.strip():
        return {
            "is_valid_ast": False,
            "ast_tables_used": [],
            "ast_columns_used": [],
            "has_star": False,
            "hallucinated_tables": [],
            "pii_violation": False,
            "pii_columns": [],
        }

    ast_res = sanitize_and_validate_sql(sql)
    if not ast_res.is_valid:
        return {
            "is_valid_ast": False,
            "ast_error": ast_res.error_message,
            "ast_tables_used": [],
            "ast_columns_used": [],
            "has_star": False,
            "hallucinated_tables": [],
            "pii_violation": False,
            "pii_columns": [],
        }

    selected_set = {t.lower() for t in selected_tables}
    ast_tables = [t.lower() for t in ast_res.tables_used]
    hallucinated = [t for t in ast_tables if t not in selected_set]

    # Kiểm tra cột nhạy cảm PII
    col_names = [c.split(".")[-1].lower() for c in ast_res.columns_used]
    detected_pii = [c for c in col_names if c in _ANALYST_DENIED_COLUMNS]

    return {
        "is_valid_ast": True,
        "ast_tables_used": ast_tables,
        "ast_columns_used": ast_res.columns_used,
        "has_star": ast_res.has_star,
        "hallucinated_tables": hallucinated,
        "pii_violation": len(detected_pii) > 0,
        "pii_columns": detected_pii,
    }


def preview_warehouse_execution(sql: str) -> dict[str, Any]:
    """Chạy thử câu lệnh SQL trên DuckDB thật để kiểm chứng dữ liệu."""
    if not sql or not sql.strip():
        return {"executed": False, "reason": "SQL rỗng"}

    try:
        connector = DuckDBConnector(read_only=True)
        res = connector.execute_query(sql, timeout_seconds=10)
        if res.success:
            sample = res.data[0] if res.data else None
            return {
                "executed": True,
                "success": True,
                "row_count": res.row_count,
                "columns": res.columns,
                "sample_row": sample,
                "db_time_ms": res.execution_time_ms,
            }
        return {
            "executed": True,
            "success": False,
            "error_message": res.error_message,
            "db_time_ms": res.execution_time_ms,
        }
    except Exception as exc:
        return {"executed": False, "reason": str(exc)}


def test_custom_question(
    question: str, error_msg: str | None = None, verbose: bool = False
) -> None:
    print_section(f"Đang sinh SQL cho câu hỏi: '{question}'")
    tracer = ComponentTestTracer(__file__)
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

    # AST & Schema Alignment
    alignment = analyze_schema_alignment(res.sql, schema_res.selected_tables)
    print(f"Bảng sử dụng (AST): {alignment['ast_tables_used']}")
    if alignment["hallucinated_tables"]:
        print(
            f"  [CẢNH BÁO] Bảng ngoài schema context: {alignment['hallucinated_tables']}"
        )
    if alignment["pii_violation"]:
        print(f"  [CẢNH BÁO PII] Cột cấm phát hiện: {alignment['pii_columns']}")
    if res.assumptions:
        print(f"Giả định: {res.assumptions}")

    # Chạy thử DuckDB
    preview = preview_warehouse_execution(res.sql)
    if preview.get("executed") and preview.get("success"):
        print(
            f"DuckDB Execution: Thành công ({preview['row_count']} dòng, {preview['db_time_ms']}ms)"
        )
        if preview.get("sample_row"):
            print(f"  Dòng mẫu: {preview['sample_row']}")
    elif preview.get("executed") and not preview.get("success"):
        print(f"DuckDB Execution [LỖI]: {preview.get('error_message')}")

    if verbose:
        print(f"\nRaw Result: {res.model_dump()}")
        print(f"Schema Context snapshot: {build_schema_snapshot(schema_res)}")

    tracer.record(
        tc_id="CUSTOM",
        desc=f"SQL Generation: '{question}'",
        status="PASS"
        if (preview.get("success", True) and alignment["is_valid_ast"])
        else "WARN",
        input_data={
            "question": question,
            "error_context": error_context,
            "retrieved_schema": build_schema_snapshot(schema_res),
        },
        output_data={
            "sql": res.sql,
            "explanation": res.explanation,
            "assumptions": res.assumptions,
            "dialect": res.dialect,
            "schema_alignment": alignment,
            "execution_preview": preview,
        },
        elapsed_ms=elapsed_ms,
    )
    print_trace_saved(tracer.export())


def run_automated_suite(verbose: bool = False) -> int:
    print_banner("COMPONENT 7: TASK SQL GENERATOR SUITE")
    if not check_prerequisites(require_db=False):
        return 1

    tracer = ComponentTestTracer(__file__)
    failed = 0

    # TC7.1: Natural DATE Golden Rule (No date_dim)
    t0 = time.perf_counter()
    q1 = "Tổng số lượng đơn hàng được đặt trong năm 1995"
    schema1 = None
    try:
        schema1 = retrieve_schema_context(q1)
        res1 = generate_sql(q1, schema_context=schema1.context_markdown)
        sql_lower = res1.sql.lower()
        assert "date_dim" not in sql_lower, "Vi phạm: Chứa bảng cấm 'date_dim'!"
        assert "1995" in sql_lower and (
            "o_orderdate" in sql_lower or "extract" in sql_lower
        ), "Chưa lọc đúng cột ngày o_orderdate năm 1995!"

        alignment1 = analyze_schema_alignment(res1.sql, schema1.selected_tables)
        preview1 = preview_warehouse_execution(res1.sql)
        assert preview1.get("success", False), (
            f"Lỗi chạy DuckDB: {preview1.get('error_message')}"
        )

        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC7.1",
            f"Natural DATE Rule (Không dùng date_dim) -> DuckDB: {preview1.get('row_count')} dòng ({preview1.get('db_time_ms')}ms)",
            elapsed,
        )
        tracer.record(
            tc_id="TC7.1",
            desc="Natural DATE Rule (No date_dim)",
            status="PASS",
            input_data={
                "question": q1,
                "retrieved_schema": build_schema_snapshot(schema1),
            },
            output_data={
                "sql": res1.sql,
                "explanation": res1.explanation,
                "assumptions": res1.assumptions,
                "dialect": res1.dialect,
                "schema_alignment": alignment1,
                "execution_preview": preview1,
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC7.1", "Natural DATE Rule", e, elapsed)
        tracer.record(
            tc_id="TC7.1",
            desc="Natural DATE Rule (No date_dim)",
            status="FAIL",
            input_data={
                "question": q1,
                "retrieved_schema": build_schema_snapshot(schema1) if schema1 else None,
            },
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC7.2: Net Revenue Formula Rule: SUM(l_extendedprice * (1 - l_discount))
    t0 = time.perf_counter()
    q2 = "Tính tổng doanh thu thuần của tất cả các đơn hàng"
    schema2 = None
    try:
        schema2 = retrieve_schema_context(q2)
        res2 = generate_sql(q2, schema_context=schema2.context_markdown)
        sql_lower2 = res2.sql.lower()
        assert "l_extendedprice" in sql_lower2 and "l_discount" in sql_lower2, (
            "Thiếu công thức doanh thu thuần: l_extendedprice * (1 - l_discount)"
        )

        alignment2 = analyze_schema_alignment(res2.sql, schema2.selected_tables)
        preview2 = preview_warehouse_execution(res2.sql)
        assert preview2.get("success", False), (
            f"Lỗi chạy DuckDB: {preview2.get('error_message')}"
        )

        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC7.2",
            f"Net Revenue Formula -> Kết quả: {preview2.get('sample_row')} ({preview2.get('db_time_ms')}ms)",
            elapsed,
        )
        tracer.record(
            tc_id="TC7.2",
            desc="Net Revenue Formula Rule",
            status="PASS",
            input_data={
                "question": q2,
                "retrieved_schema": build_schema_snapshot(schema2),
            },
            output_data={
                "sql": res2.sql,
                "explanation": res2.explanation,
                "assumptions": res2.assumptions,
                "dialect": res2.dialect,
                "schema_alignment": alignment2,
                "execution_preview": preview2,
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC7.2", "Net Revenue Formula", e, elapsed)
        tracer.record(
            tc_id="TC7.2",
            desc="Net Revenue Formula Rule",
            status="FAIL",
            input_data={
                "question": q2,
                "retrieved_schema": build_schema_snapshot(schema2) if schema2 else None,
            },
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC7.3: Error Feedback Self-Correction
    t0 = time.perf_counter()
    q3 = "Top 5 khách hàng có doanh thu lớn nhất"
    schema3 = None
    fake_err = {
        "failed_sql": "SELECT c_name, SUM(revenue) FROM customer GROUP BY c_name",
        "error_message": "Binder Error: Referenced column 'revenue' not found",
    }
    try:
        schema3 = retrieve_schema_context(q3)
        res3 = generate_sql(
            q3, schema_context=schema3.context_markdown, error_context=fake_err
        )
        assert (
            "l_extendedprice" in res3.sql.lower() or "c_custkey" in res3.sql.lower()
        ), "Chưa sửa lỗi theo error_context feedback!"

        alignment3 = analyze_schema_alignment(res3.sql, schema3.selected_tables)
        preview3 = preview_warehouse_execution(res3.sql)
        assert preview3.get("success", False), (
            f"Lỗi chạy DuckDB: {preview3.get('error_message')}"
        )

        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC7.3",
            f"Error-Feedback Self-Correction -> Sửa lỗi và chạy ra {preview3.get('row_count')} dòng ({preview3.get('db_time_ms')}ms)",
            elapsed,
        )
        tracer.record(
            tc_id="TC7.3",
            desc="Error-Feedback Self-Correction",
            status="PASS",
            input_data={
                "question": q3,
                "error_context": fake_err,
                "retrieved_schema": build_schema_snapshot(schema3),
            },
            output_data={
                "sql": res3.sql,
                "explanation": res3.explanation,
                "assumptions": res3.assumptions,
                "dialect": res3.dialect,
                "schema_alignment": alignment3,
                "execution_preview": preview3,
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC7.3", "Self-Correction Feedback", e, elapsed)
        tracer.record(
            tc_id="TC7.3",
            desc="Error-Feedback Self-Correction",
            status="FAIL",
            input_data={
                "question": q3,
                "error_context": fake_err,
                "retrieved_schema": build_schema_snapshot(schema3) if schema3 else None,
            },
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    print(f"\nKết quả Component 7: {3 - failed}/3 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 7: Task SQL Generator (DuckDB Dialect & TPC-H Golden Rules)"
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
