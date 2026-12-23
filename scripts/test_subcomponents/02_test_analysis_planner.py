"""Sub-Component 2 Test: Analysis Planner Standalone (Pydantic DAG).
Target: src/agents/analytics/planner.py

Kiểm tra năng lực phân rã bài toán của LLM Tier 2 thành AnalysisPlan:
- Thiết lập mục tiêu phân tích (goal) rõ ràng.
- Đề xuất 1-2 giả thuyết (hypotheses) cần kiểm chứng.
- Phân rã danh sách nhiệm vụ thực thi tuần tự (tasks DAG), tuân thủ ngân sách <= 3 tasks.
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
from src.agents.analytics.planner import generate_analysis_plan


async def _run_custom_question_async(question: str, verbose: bool = False) -> None:
    print_section(f"Lập kế hoạch phân tích cho: '{question}'")
    tracer = ComponentTestTracer(__file__)
    t0 = time.perf_counter()

    plan = await generate_analysis_plan(question=question)
    elapsed = (time.perf_counter() - t0) * 1000

    print(f"\n[AnalysisPlan Hoàn chỉnh] ({elapsed:.1f}ms):")
    print(f"  -> Mục tiêu (goal)      : {plan.goal}")
    print(f"  -> Giả thuyết ({len(plan.hypotheses)})     : {plan.hypotheses}")
    print(f"  -> Số lượng nhiệm vụ    : {len(plan.tasks)} / tối đa {plan.max_tasks}")
    for i, t in enumerate(plan.tasks, 1):
        print(f"     Task {i} [{t.task_id}]: {t.description}")

    if verbose:
        print(f"\nRaw Pydantic JSON:\n{plan.model_dump_json(indent=2)}")

    tracer.record(
        tc_id="CUSTOM",
        desc=f"Analysis Plan for: '{question}'",
        status="PASS",
        input_data={"question": question},
        output_data=plan,
        elapsed_ms=elapsed,
    )
    print_trace_saved(tracer.export())


def test_custom_question(question: str, verbose: bool = False) -> None:
    asyncio.run(_run_custom_question_async(question, verbose=verbose))


async def _run_automated_suite_async(verbose: bool = False) -> int:
    print_banner("SUB-COMPONENT 2: ANALYSIS PLANNER STANDALONE")
    if not check_prerequisites(require_db=False):
        return 1

    tracer = ComponentTestTracer(__file__)
    failed = 0

    # TC-SUB2.1: Simple Analytical Query (Single Task)
    t0 = time.perf_counter()
    q_simple = "Có bao nhiêu đơn hàng được đặt trong năm 1995?"
    try:
        plan1 = await generate_analysis_plan(q_simple)
        assert plan1.goal, "Mục tiêu phân tích không được rỗng!"
        assert 1 <= len(plan1.tasks) <= 2, (
            f"Kỳ vọng 1-2 tasks cho câu hỏi đơn giản, nhận {len(plan1.tasks)}"
        )
        assert plan1.tasks[0].task_id, "Task phải có ID định danh!"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB2.1",
            f"Single-task Decomposition -> Goal: '{plan1.goal[:50]}...' | Tasks: {len(plan1.tasks)}",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB2.1",
            desc="Single-task Decomposition",
            status="PASS",
            input_data={"question": q_simple},
            output_data=plan1,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB2.1", q_simple, e, elapsed)
        tracer.record(
            tc_id="TC-SUB2.1",
            desc="Single-task Decomposition",
            status="FAIL",
            input_data={"question": q_simple},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB2.2: Complex Multi-step Business Query
    t0 = time.perf_counter()
    q_complex = (
        "Tại sao doanh số khu vực Châu Á trong quý 3 năm 1995 bị sụt giảm "
        "và những nhà cung cấp nào có đơn hàng trễ nhiều nhất?"
    )
    try:
        plan2 = await generate_analysis_plan(q_complex)
        assert plan2.goal, "Mục tiêu không được rỗng!"
        assert len(plan2.hypotheses) >= 1, (
            "Câu hỏi nguyên nhân phức tạp phải có ít nhất 1 giả thuyết!"
        )
        assert 2 <= len(plan2.tasks) <= 3, (
            f"Kỳ vọng 2-3 tasks cho câu hỏi đa biến, nhận {len(plan2.tasks)}"
        )
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB2.2",
            f"Multi-task DAG Generation -> Hypotheses: {len(plan2.hypotheses)} | Tasks: {len(plan2.tasks)}",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB2.2",
            desc="Multi-task DAG Generation",
            status="PASS",
            input_data={"question": q_complex},
            output_data=plan2,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB2.2", q_complex, e, elapsed)
        tracer.record(
            tc_id="TC-SUB2.2",
            desc="Multi-task DAG Generation",
            status="FAIL",
            input_data={"question": q_complex},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB2.3: Budget Enforcing & Task Limit
    t0 = time.perf_counter()
    q_broad = "Phân tích toàn diện hiệu quả kinh doanh của tất cả nhà cung cấp, khách hàng, chiết khấu và giao hàng qua các năm"
    try:
        plan3 = await generate_analysis_plan(q_broad, max_tasks=3)
        assert len(plan3.tasks) <= 3, (
            f"Vi phạm ngân sách: Số lượng tasks ({len(plan3.tasks)}) vượt quá max_tasks (3)"
        )
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB2.3",
            f"Budget Constraint Enforcement -> Bị chặn nghiêm ngặt <= {plan3.max_tasks} tasks",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB2.3",
            desc="Budget Constraint Enforcement",
            status="PASS",
            input_data={"question": q_broad, "max_tasks": 3},
            output_data=plan3,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB2.3", q_broad, e, elapsed)
        tracer.record(
            tc_id="TC-SUB2.3",
            desc="Budget Constraint Enforcement",
            status="FAIL",
            input_data={"question": q_broad, "max_tasks": 3},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    print(f"\nKết quả Sub-Component 2: {3 - failed}/3 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


def run_automated_suite(verbose: bool = False) -> int:
    return asyncio.run(_run_automated_suite_async(verbose=verbose))


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Sub-Component 2: Analysis Planner Standalone (Pydantic DAG)"
    )
    args = parser.parse_args()

    if args.question:
        test_custom_question(args.question, verbose=args.verbose)
    elif args.interactive:
        run_interactive_loop(
            "Analysis Planner (Nhập câu hỏi)",
            lambda q: test_custom_question(q, verbose=args.verbose),
        )
    else:
        sys.exit(run_automated_suite(verbose=args.verbose))

