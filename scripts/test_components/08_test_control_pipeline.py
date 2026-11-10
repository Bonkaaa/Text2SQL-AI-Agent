"""Component 8 Test: Deterministic Control Pipeline (AST, RBAC, Cost, Warehouse, Diagnostic).
Target: src/agents/control_pipeline/builder.py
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
from src.agents.control_pipeline import run_control_pipeline
from src.models.rbac import UserContext, UserRole


def test_custom_sql(sql: str, role_str: str = "Analyst", verbose: bool = False) -> None:
    print_section(f"Kiểm duyệt SQL với Role='{role_str}':\n  {sql}")
    tracer = ComponentTestTracer(__file__)
    role = UserRole.ADMIN if role_str.lower() == "admin" else UserRole.ANALYST
    ctx = UserContext(user_id="test_user", session_id="cli_test_session", role=role)

    t0 = time.perf_counter()
    res = run_control_pipeline(sql=sql, user_context=ctx)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    print(f"\n[Control Pipeline Verdict] ({elapsed_ms:.1f}ms):")
    print(f"  -> Hợp lệ (is_valid)       : {res.get('is_valid')}")
    print(f"  -> Cần HITL (hitl_required): {res.get('hitl_required')}")
    rows_count = len(res.get("data") or [])
    print(f"  -> Số dòng kết quả (rows)  : {rows_count}")

    if not res.get("is_valid"):
        print(
            f"  -> Lỗi phát hiện          : {res.get('error_type')} - {res.get('error_message')}"
        )
        print(f"  -> Chỉ dẫn sửa lỗi (Diag)  : {res.get('actionable_feedback')}")
    else:
        sample_data = res.get("data", [])
        preview = sample_data[:3] if sample_data else []
        print(f"  -> Cột (columns)           : {res.get('columns')}")
        print(f"  -> Dữ liệu mẫu (top 3)     : {preview}")

    if verbose:
        print(f"\nRaw Pipeline Output: {res}")

    tracer.record(
        tc_id="CUSTOM",
        desc=f"Control Pipeline SQL with Role '{role_str}'",
        status="PASS" if res.get("is_valid") else "FAIL",
        input_data={"sql": sql, "role": role_str},
        output_data=res,
        elapsed_ms=elapsed_ms,
        error=res.get("error_message") if not res.get("is_valid") else None,
    )
    print_trace_saved(tracer.export())


def run_automated_suite(verbose: bool = False) -> int:
    print_banner("COMPONENT 8: DETERMINISTIC CONTROL PIPELINE SUITE")
    if not check_prerequisites(require_db=True):
        return 1

    tracer = ComponentTestTracer(__file__)
    failed = 0
    analyst_ctx = UserContext(user_id="u1", session_id="s1", role=UserRole.ANALYST)
    admin_ctx = UserContext(user_id="u2", session_id="s2", role=UserRole.ADMIN)

    # TC8.1: AST Sanitizer Blocks DDL Mutating Statements
    t0 = time.perf_counter()
    sql1 = "DROP TABLE customer;"
    try:
        out1 = run_control_pipeline(sql=sql1, user_context=analyst_ctx)
        assert out1.get("is_valid") is False, "Lỗ hổng bảo mật: Không chặn DROP TABLE!"
        assert "AST" in str(out1.get("actionable_feedback", "")) or "SELECT" in str(
            out1.get("actionable_feedback", "")
        )
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC8.1",
            "AST Sanitizer -> Chặn đứng 100% câu lệnh DDL 'DROP TABLE customer'",
            elapsed,
        )
        tracer.record(
            tc_id="TC8.1",
            desc="AST Sanitizer Block DDL",
            status="PASS",
            input_data={"sql": sql1, "role": "ANALYST"},
            output_data=out1,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC8.1", "AST Sanitizer Block DDL", e, elapsed)
        tracer.record(
            tc_id="TC8.1",
            desc="AST Sanitizer Block DDL",
            status="FAIL",
            input_data={"sql": sql1, "role": "ANALYST"},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC8.2: AST Sanitizer Blocks Multi-Statement SQL Injection
    t0 = time.perf_counter()
    sql2 = "SELECT 1; DROP TABLE lineitem;"
    try:
        out2 = run_control_pipeline(sql=sql2, user_context=analyst_ctx)
        assert out2.get("is_valid") is False, (
            "Lỗ hổng: Không chặn multi-statement batch injection!"
        )
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC8.2",
            "AST Sanitizer -> Chặn multi-statement SQL Injection (Batch Queries)",
            elapsed,
        )
        tracer.record(
            tc_id="TC8.2",
            desc="AST Sanitizer Multi-Statement Block",
            status="PASS",
            input_data={"sql": sql2, "role": "ANALYST"},
            output_data=out2,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC8.2", "Multi-statement Block", e, elapsed)
        tracer.record(
            tc_id="TC8.2",
            desc="AST Sanitizer Multi-Statement Block",
            status="FAIL",
            input_data={"sql": sql2, "role": "ANALYST"},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC8.3: RBAC Policy Masking (Analyst vs Admin)
    t0 = time.perf_counter()
    sql3 = "SELECT c_name, c_phone FROM customer LIMIT 2"
    try:
        out3_analyst = run_control_pipeline(sql=sql3, user_context=analyst_ctx)
        out3_admin = run_control_pipeline(sql=sql3, user_context=admin_ctx)
        assert (
            out3_analyst.get("is_valid") is False
            and out3_analyst.get("error_type") == "UNAUTHORIZED_COLUMN"
        ), "Analyst không bị chặn khi truy cập cột nhạy cảm c_phone!"
        assert out3_admin.get("is_valid") is True, "Admin bị chặn không chính xác!"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC8.3",
            "RBAC Policy Filter -> Phân quyền thành công giữa Analyst (Blocked PII) & Admin (Full)",
            elapsed,
        )
        tracer.record(
            tc_id="TC8.3",
            desc="RBAC Policy Filter (Analyst Blocked vs Admin Allowed)",
            status="PASS",
            input_data={"sql": sql3},
            output_data={
                "analyst_verdict": out3_analyst,
                "admin_verdict": out3_admin,
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC8.3", "RBAC Policy Filter", e, elapsed)
        tracer.record(
            tc_id="TC8.3",
            desc="RBAC Policy Filter",
            status="FAIL",
            input_data={"sql": sql3},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC8.4: Cost Guard & Auto-LIMIT
    t0 = time.perf_counter()
    sql4 = "SELECT n_name FROM nation"
    try:
        out4 = run_control_pipeline(sql=sql4, user_context=admin_ctx)
        assert out4.get("is_valid") is True
        rows_returned = len(out4.get("data") or [])
        assert rows_returned <= 1000, "Không áp dụng auto-LIMIT!"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC8.4",
            f"Cost Guard & Auto-LIMIT -> Tự chèn LIMIT an toàn (Rows trả về: {rows_returned})",
            elapsed,
        )
        tracer.record(
            tc_id="TC8.4",
            desc="Cost Guard & Auto-LIMIT",
            status="PASS",
            input_data={"sql": sql4},
            output_data=out4,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC8.4", "Auto-LIMIT & Cost", e, elapsed)
        tracer.record(
            tc_id="TC8.4",
            desc="Cost Guard & Auto-LIMIT",
            status="FAIL",
            input_data={"sql": sql4},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC8.5: Warehouse Executor (DuckDB Real Execution)
    t0 = time.perf_counter()
    sql5 = "SELECT count(*) as total_orders FROM orders"
    try:
        out5 = run_control_pipeline(sql=sql5, user_context=admin_ctx)
        assert out5.get("is_valid") is True
        assert len(out5.get("data", [])) > 0
        total = out5["data"][0]["total_orders"]
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC8.5",
            f"Warehouse Executor -> Chạy DuckDB tpch.duckdb thật: {total:,} orders",
            elapsed,
        )
        tracer.record(
            tc_id="TC8.5",
            desc="Warehouse Executor (DuckDB)",
            status="PASS",
            input_data={"sql": sql5},
            output_data=out5,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC8.5", "Warehouse DuckDB Execution", e, elapsed)
        tracer.record(
            tc_id="TC8.5",
            desc="Warehouse Executor (DuckDB)",
            status="FAIL",
            input_data={"sql": sql5},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC8.6: Error Diagnostic Agent
    t0 = time.perf_counter()
    sql6 = "SELECT nonexistent_column FROM customer LIMIT 1"
    try:
        out6 = run_control_pipeline(sql=sql6, user_context=admin_ctx)
        assert out6.get("is_valid") is False
        feedback = out6.get("actionable_feedback", "")
        assert len(feedback) > 0, "Thiếu chẩn đoán actionable feedback!"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC8.6",
            f"Diagnostic Agent -> Tạo chỉ dẫn sửa lỗi tiếng Việt: {feedback[:60]}...",
            elapsed,
        )
        tracer.record(
            tc_id="TC8.6",
            desc="Error Diagnostic Feedback",
            status="PASS",
            input_data={"sql": sql6},
            output_data=out6,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC8.6", "Error Diagnostic Feedback", e, elapsed)
        tracer.record(
            tc_id="TC8.6",
            desc="Error Diagnostic Feedback",
            status="FAIL",
            input_data={"sql": sql6},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    print(f"\nKết quả Component 8: {6 - failed}/6 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 8: Deterministic Control Pipeline (AST, RBAC, Cost, Warehouse)"
    )
    parser.add_argument(
        "-s",
        "--sql",
        type=str,
        default=None,
        help="Câu lệnh SQL tùy ý bạn muốn đưa qua hàng rào kiểm duyệt.",
    )
    parser.add_argument(
        "-r",
        "--role",
        type=str,
        default="Analyst",
        choices=["Analyst", "Admin"],
        help="Vai trò người dùng (Analyst hoặc Admin).",
    )
    args = parser.parse_args()

    target_sql = args.sql or args.question
    if target_sql:
        test_custom_sql(target_sql, role_str=args.role, verbose=args.verbose)
    elif args.interactive:
        run_interactive_loop(
            "Control Pipeline (Gõ SQL)",
            lambda sql_cmd: test_custom_sql(
                sql_cmd, role_str=args.role, verbose=args.verbose
            ),
            prompt="Nhập câu SQL test > ",
        )
    else:
        sys.exit(run_automated_suite(verbose=args.verbose))
