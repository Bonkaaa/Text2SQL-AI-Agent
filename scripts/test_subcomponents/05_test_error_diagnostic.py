"""Sub-Component 5 Test: Error Diagnostic Agent Standalone.
Target: src/agents/control_pipeline/diagnostic.py

Kiểm tra tác tử phân tích lỗi kỹ thuật và tạo chỉ dẫn sửa đổi (Actionable Feedback):
- Phân tích Binder / Catalog Error (Cột không tồn tại trong schema).
- Phân tích Syntax Error (Lỗi cú pháp dialect DuckDB).
- Phân tích lỗi vi phạm chính sách bảo mật AST (chặn lệnh mutating DDL/DML).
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
from src.agents.control_pipeline.diagnostic import error_diagnostic_node


def test_custom_error(
    sql: str, error_msg: str, error_type: str = "DB_ERROR", verbose: bool = False
) -> None:
    print_section(f"Chẩn đoán lỗi SQL: '{sql}'")
    tracer = ComponentTestTracer(__file__)
    state = {
        "sql": sql,
        "error_type": error_type,
        "error_message": error_msg,
        "schema_context": "Bảng customer (c_custkey, c_name, c_mktsegment), lineitem (l_orderkey, l_extendedprice, l_discount)",
    }

    t0 = time.perf_counter()
    res = error_diagnostic_node(state)
    elapsed = (time.perf_counter() - t0) * 1000

    diag = res.get("diagnostic_result")
    print(f"\n[Kết quả Chẩn đoán Diagnostic Agent] ({elapsed:.1f}ms):")
    if diag:
        print(f"  -> Nhóm lỗi (category)  : {diag.error_category}")
        print(f"  -> Nguyên nhân gốc      : {diag.root_cause}")
        print(f"  -> Thực thể sai sót     : {diag.offending_entity}")
        print(f"  -> Đề xuất khắc phục    : {diag.suggested_fix}")
        print(f"  -> Chỉ dẫn tiếng Việt   : {diag.actionable_feedback}")

    if verbose and diag:
        print(f"\nRaw DiagnosticResult: {diag.model_dump()}")

    tracer.record(
        tc_id="CUSTOM",
        desc=f"Error Diagnostic for SQL: '{sql}'",
        status="PASS" if diag else "FAIL",
        input_data={"sql": sql, "error_message": error_msg, "error_type": error_type},
        output_data=diag,
        elapsed_ms=elapsed,
    )
    print_trace_saved(tracer.export())


def run_automated_suite(verbose: bool = False) -> int:
    print_banner("SUB-COMPONENT 5: ERROR DIAGNOSTIC AGENT STANDALONE")
    if not check_prerequisites(require_db=False):
        return 1

    tracer = ComponentTestTracer(__file__)
    failed = 0

    # TC-SUB5.1: DuckDB Binder Error (Column not found)
    t0 = time.perf_counter()
    sql1 = "SELECT c_name, revenue FROM customer GROUP BY c_name"
    err1 = "Binder Error: Referenced column 'revenue' not found in table 'customer'"
    try:
        res1 = error_diagnostic_node({
            "sql": sql1,
            "error_type": "DB_ERROR",
            "error_message": err1,
            "schema_context": "Bảng customer(c_custkey, c_name, c_mktsegment). Doanh thu nằm ở lineitem.",
        })
        diag1 = res1.get("diagnostic_result")
        assert diag1 is not None, "Phải sinh đối tượng DiagnosticResult!"
        assert diag1.actionable_feedback, "Chỉ dẫn sửa lỗi không được rỗng!"
        assert "revenue" in diag1.root_cause.lower() or "revenue" in diag1.actionable_feedback.lower()
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB5.1",
            f"Binder Error Diagnosis -> Root cause: '{diag1.root_cause[:50]}...'",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB5.1",
            desc="Binder Error Diagnosis",
            status="PASS",
            input_data={"sql": sql1, "error": err1},
            output_data=diag1,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB5.1", "Binder Error Diagnosis", e, elapsed)
        tracer.record(
            tc_id="TC-SUB5.1",
            desc="Binder Error Diagnosis",
            status="FAIL",
            input_data={"sql": sql1, "error": err1},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB5.2: SQL Syntax Error
    t0 = time.perf_counter()
    sql2 = "SELECT c_custkey, FROM customer"
    err2 = "Parser Error: syntax error at or near 'FROM'"
    try:
        res2 = error_diagnostic_node({
            "sql": sql2,
            "error_type": "SYNTAX_ERROR",
            "error_message": err2,
        })
        diag2 = res2.get("diagnostic_result")
        assert diag2 is not None
        assert "cú pháp" in diag2.actionable_feedback.lower() or "syntax" in diag2.actionable_feedback.lower()
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB5.2",
            f"Syntax Error Diagnosis -> Feedback: '{diag2.actionable_feedback[:60]}...'",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB5.2",
            desc="Syntax Error Diagnosis",
            status="PASS",
            input_data={"sql": sql2, "error": err2},
            output_data=diag2,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB5.2", "Syntax Error Diagnosis", e, elapsed)
        tracer.record(
            tc_id="TC-SUB5.2",
            desc="Syntax Error Diagnosis",
            status="FAIL",
            input_data={"sql": sql2, "error": err2},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB5.3: Mutating Statement AST Block
    t0 = time.perf_counter()
    sql3 = "DROP TABLE lineitem;"
    err3 = "Phát hiện câu lệnh cấm DROP TABLE trong AST"
    try:
        res3 = error_diagnostic_node({
            "sql": sql3,
            "error_type": "FORBIDDEN_STATEMENT",
            "error_message": err3,
        })
        diag3 = res3.get("diagnostic_result")
        assert diag3 is not None
        assert "select" in diag3.suggested_fix.lower() or "select" in diag3.actionable_feedback.lower()
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB5.3",
            f"AST Mutating Policy Diagnosis -> Đề xuất sửa: '{diag3.suggested_fix}'",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB5.3",
            desc="AST Mutating Policy Diagnosis",
            status="PASS",
            input_data={"sql": sql3, "error": err3},
            output_data=diag3,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB5.3", "AST Mutating Policy Diagnosis", e, elapsed)
        tracer.record(
            tc_id="TC-SUB5.3",
            desc="AST Mutating Policy Diagnosis",
            status="FAIL",
            input_data={"sql": sql3, "error": err3},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    print(f"\nKết quả Sub-Component 5: {3 - failed}/3 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Sub-Component 5: Error Diagnostic Agent Standalone"
    )
    parser.add_argument(
        "-s",
        "--sql",
        type=str,
        default=None,
        help="Câu lệnh SQL giả lập bị lỗi.",
    )
    parser.add_argument(
        "-e",
        "--error",
        type=str,
        default=None,
        help="Nội dung thông báo lỗi kỹ thuật giả lập.",
    )
    args = parser.parse_args()

    target_sql = args.sql or args.question
    if target_sql:
        test_custom_error(
            sql=target_sql,
            error_msg=args.error or "Syntax or Binder Error",
            verbose=args.verbose,
        )
    elif args.interactive:
        run_interactive_loop(
            "Error Diagnostic (Gõ SQL & Lỗi)",
            lambda sql_cmd: test_custom_error(
                sql=sql_cmd,
                error_msg=args.error or "Referenced column not found",
                verbose=args.verbose,
            ),
            prompt="Nhập câu SQL lỗi > ",
        )
    else:
        sys.exit(run_automated_suite(verbose=args.verbose))

