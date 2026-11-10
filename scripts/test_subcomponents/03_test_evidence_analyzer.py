"""Sub-Component 3 Test: Evidence Analyzer & Drilldown Evaluator.
Target: src/agents/analytics/evidence_analyzer.py

Kiểm tra thuật toán đánh giá tính đầy đủ của các bằng chứng (QueryArtifact):
- Phát hiện trường hợp không có truy vấn nào thành công -> NO_SUCCESSFUL_QUERIES.
- Đánh giá bằng chứng thu thập được so với mục tiêu và câu hỏi ban đầu.
- Quyết định xem đã đủ dữ liệu hay cần đề xuất nhiệm vụ điều tra sâu (drilldown_tasks).
"""

from __future__ import annotations

import asyncio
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
from src.agents.analytics.evidence_analyzer import analyze_collected_evidence
from src.models.artifacts import AnalysisPlan, AnalysisTask, QueryArtifact
from src.utils.db_connector import DuckDBConnector


async def _run_custom_question_async(question: str, verbose: bool = False) -> None:
    print_section(f"Đánh giá bằng chứng cho: '{question}'")
    tracer = ComponentTestTracer(__file__)
    connector = DuckDBConnector(read_only=True)

    # Chạy 1 query thực tế từ DuckDB để tạo Artifact thật
    sql = "SELECT c_mktsegment, COUNT(*) as cnt FROM customer GROUP BY 1"
    exec_res = connector.execute_query(sql)

    artifact = QueryArtifact(
        task_id="task_1",
        sql=sql,
        status="SUCCESS",
        data=exec_res.data,
        columns=exec_res.columns,
        row_count=exec_res.row_count,
        execution_time_ms=exec_res.execution_time_ms,
    )

    plan = AnalysisPlan(
        goal=question,
        hypotheses=[],
        tasks=[AnalysisTask(task_id="task_1", description=question, status="COMPLETED")],
        max_tasks=3,
    )

    t0 = time.perf_counter()
    eval_res = await analyze_collected_evidence(
        question=question,
        plan=plan,
        artifacts=[artifact],
    )
    elapsed = (time.perf_counter() - t0) * 1000

    print(f"\n[Kết quả Đánh giá Bằng chứng] ({elapsed:.1f}ms):")
    print(f"  -> Đã đủ bằng chứng (has_enough) : {eval_res.has_enough_evidence}")
    print(f"  -> Lý do dừng (stop_reason)      : {eval_res.stop_reason}")
    print(f"  -> Tóm tắt phát hiện             : {eval_res.findings_summary}")
    if eval_res.missing_information:
        print(f"  -> Thông tin còn thiếu           : {eval_res.missing_information}")
    if eval_res.next_task:
        print(f"  -> Nhiệm vụ tiếp theo             : {eval_res.next_task.description}")

    if verbose:
        print(f"\nRaw Evaluation JSON:\n{eval_res.model_dump_json(indent=2)}")

    tracer.record(
        tc_id="CUSTOM",
        desc=f"Evidence Analysis: '{question}'",
        status="PASS",
        input_data={"question": question, "sql": sql},
        output_data=eval_res,
        elapsed_ms=elapsed,
    )
    print_trace_saved(tracer.export())


def test_custom_question(question: str, verbose: bool = False) -> None:
    asyncio.run(_run_custom_question_async(question, verbose=verbose))


async def _run_automated_suite_async(verbose: bool = False) -> int:
    print_banner("SUB-COMPONENT 3: EVIDENCE ANALYZER & DRILLDOWN EVALUATOR")
    if not check_prerequisites(require_db=True):
        return 1

    tracer = ComponentTestTracer(__file__)
    connector = DuckDBConnector(read_only=True)
    failed = 0

    # TC-SUB3.1: All Failed Artifacts -> NO_SUCCESSFUL_QUERIES
    t0 = time.perf_counter()
    try:
        plan_failed = AnalysisPlan(
            goal="Doanh số năm 1995",
            hypotheses=[],
            tasks=[AnalysisTask(task_id="t1", description="Doanh số", status="FAILED")],
            max_tasks=3,
        )
        art_failed = QueryArtifact(
            task_id="t1",
            sql="SELECT * FROM unknown_table",
            status="DB_ERROR",
            error_message="Table not found",
        )
        res_fail = await analyze_collected_evidence(
            question="Doanh số năm 1995",
            plan=plan_failed,
            artifacts=[art_failed],
        )
        assert res_fail.has_enough_evidence is False
        assert res_fail.stop_reason == "NO_SUCCESSFUL_QUERIES"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB3.1",
            f"Zero-Success Handling -> Báo đúng stop_reason='{res_fail.stop_reason}'",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB3.1",
            desc="Zero-Success Handling",
            status="PASS",
            input_data={"artifacts_status": "DB_ERROR"},
            output_data=res_fail,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB3.1", "Zero-Success Handling", e, elapsed)
        tracer.record(
            tc_id="TC-SUB3.1",
            desc="Zero-Success Handling",
            status="FAIL",
            input_data=None,
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB3.2: Complete Evidence on Real DuckDB Data
    t0 = time.perf_counter()
    q_complete = "Thống kê 5 quốc gia có doanh thu cao nhất năm 1995"
    try:
        sql_real = (
            "SELECT n.n_name, ROUND(SUM(l.l_extendedprice * (1 - l.l_discount)), 2) as net_revenue "
            "FROM lineitem l "
            "JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN customer c ON o.o_custkey = c.c_custkey "
            "JOIN nation n ON c.c_nationkey = n.n_nationkey "
            "WHERE o.o_orderdate BETWEEN '1995-01-01' AND '1995-12-31' "
            "GROUP BY n.n_name ORDER BY net_revenue DESC LIMIT 5"
        )
        exec_real = connector.execute_query(sql_real)
        assert exec_real.row_count > 0, "Truy vấn phải có dữ liệu thật từ DuckDB!"

        plan_complete = AnalysisPlan(
            goal=q_complete,
            hypotheses=[],
            tasks=[AnalysisTask(task_id="t1", description=q_complete, status="COMPLETED")],
            max_tasks=3,
        )
        art_real = QueryArtifact(
            task_id="t1",
            sql=sql_real,
            status="SUCCESS",
            data=exec_real.data,
            columns=exec_real.columns,
            row_count=exec_real.row_count,
            execution_time_ms=exec_real.execution_time_ms,
        )

        res_complete = await analyze_collected_evidence(
            question=q_complete,
            plan=plan_complete,
            artifacts=[art_real],
        )
        assert res_complete.has_enough_evidence is True, (
            f"Kỳ vọng đủ dữ liệu cho câu hỏi đơn mục tiêu, nhận: {res_complete}"
        )
        assert len(res_complete.findings_summary) > 10, "Tóm tắt phát hiện không được rỗng!"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB3.2",
            f"Complete Evidence Evaluation -> has_enough=True, findings: '{res_complete.findings_summary[:60]}...'",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB3.2",
            desc="Complete Evidence Evaluation",
            status="PASS",
            input_data={"question": q_complete, "sql": sql_real},
            output_data=res_complete,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB3.2", q_complete, e, elapsed)
        tracer.record(
            tc_id="TC-SUB3.2",
            desc="Complete Evidence Evaluation",
            status="FAIL",
            input_data={"question": q_complete},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB3.3: Partial Evidence & Drilldown Evaluation
    t0 = time.perf_counter()
    q_multi = "Phân tích vì sao doanh thu giảm và nhà cung cấp nào có đơn hàng trễ nhất"
    try:
        # Giả lập chỉ mới có bước 1 (tổng doanh thu) nhưng câu hỏi còn hỏi về nhà cung cấp
        sql_part = "SELECT EXTRACT(year FROM o_orderdate) as yr, SUM(o_totalprice) as rev FROM orders GROUP BY 1"
        exec_part = connector.execute_query(sql_part)

        plan_part = AnalysisPlan(
            goal=q_multi,
            hypotheses=["Doanh thu giảm do nhà cung cấp giao trễ"],
            tasks=[AnalysisTask(task_id="t1", description="Xem doanh thu theo năm", status="COMPLETED")],
            max_tasks=3,
        )
        art_part = QueryArtifact(
            task_id="t1",
            sql=sql_part,
            status="SUCCESS",
            data=exec_part.data,
            columns=exec_part.columns,
            row_count=exec_part.row_count,
            execution_time_ms=exec_part.execution_time_ms,
        )

        res_multi = await analyze_collected_evidence(
            question=q_multi,
            plan=plan_part,
            artifacts=[art_part],
        )
        assert res_multi.findings_summary, "Phải có tóm tắt đánh giá"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB3.3",
            f"Partial Evidence Evaluation -> Has enough: {res_multi.has_enough_evidence} | Next task: {res_multi.next_task is not None}",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB3.3",
            desc="Partial Evidence Evaluation",
            status="PASS",
            input_data={"question": q_multi},
            output_data=res_multi,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB3.3", q_multi, e, elapsed)
        tracer.record(
            tc_id="TC-SUB3.3",
            desc="Partial Evidence Evaluation",
            status="FAIL",
            input_data={"question": q_multi},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    print(f"\nKết quả Sub-Component 3: {3 - failed}/3 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


def run_automated_suite(verbose: bool = False) -> int:
    return asyncio.run(_run_automated_suite_async(verbose=verbose))


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Sub-Component 3: Evidence Analyzer & Drilldown Evaluator"
    )
    args = parser.parse_args()

    if args.question:
        test_custom_question(args.question, verbose=args.verbose)
    elif args.interactive:
        run_interactive_loop(
            "Evidence Analyzer (Nhập câu hỏi)",
            lambda q: test_custom_question(q, verbose=args.verbose),
        )
    else:
        sys.exit(run_automated_suite(verbose=args.verbose))

