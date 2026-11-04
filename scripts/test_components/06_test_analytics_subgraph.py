"""Component 6 Test: Analytics LangGraph Subgraph (v4.0 Multi-Query Loop & Data Hydration).
Target: src/agents/analytics/graph.py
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
    check_prerequisites,
    create_base_parser,
    print_banner,
    print_fail,
    print_pass,
    print_section,
    run_interactive_loop,
)
from src.agents.analytics import (
    ResponseSynthesizer,
    aexecute_analysis_task,
    build_analytics_graph,
    generate_analysis_plan,
)
from src.models.rbac import UserContext, UserRole


async def _run_custom_question_async(question: str, verbose: bool = False):
    print_section(f"Đang chạy Analytics Subgraph cho câu hỏi: '{question}'")
    graph = build_analytics_graph()
    user_ctx = UserContext(
        user_id="cli_analyst",
        session_id="analytics_test_session",
        role=UserRole.ADMIN,
    )

    t0 = time.perf_counter()
    state = {
        "question": question,
        "user_context": user_ctx,
        "session_id": user_ctx.session_id,
        "artifacts": [],
    }

    result = await graph.ainvoke(state)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    plan = result.get("plan")
    artifacts = result.get("artifacts", [])
    pkg = result.get("response_package")

    print(f"\n[Analytics Execution Summary] ({elapsed_ms:.1f}ms):")
    if plan:
        print(f"  -> Mục tiêu (Goal): {plan.goal}")
        print(f"  -> Giả thuyết: {plan.hypotheses}")
        print(f"  -> Số nhiệm vụ đã lập: {len(plan.tasks)}")
        for i, t in enumerate(plan.tasks):
            print(f"     * Task {i + 1} [{t.status}]: {t.description}")

    print(f"  -> Số QueryArtifacts thu thập: {len(artifacts)}")
    for a in artifacts:
        print(
            f"     * Task {a.task_id} ({a.status}): {a.row_count} rows | {a.execution_time_ms:.1f}ms"
        )
        print(f"       SQL: {a.sql.strip()[:80]}...")

    if pkg:
        print("\n[Synthesized Insight]:")
        print(f"  {pkg.direct_answer}")
        if pkg.executive_summary:
            print(f"  Summary: {pkg.executive_summary}")
        print(f"  Artifacts đã hydrate: {len(pkg.artifacts)} khối")
        for art in pkg.artifacts:
            print(f"     - {art.type.value} [{art.title}]")

    if verbose and pkg:
        print(f"\nRaw ResponsePackage:\n{pkg.model_dump_json(indent=2)}")


def test_custom_question(question: str, verbose: bool = False) -> None:
    asyncio.run(_run_custom_question_async(question, verbose=verbose))


async def _run_automated_suite_async(verbose: bool = False) -> int:
    print_banner("COMPONENT 6: ANALYTICS LANGGRAPH SUBGRAPH SUITE")
    if not check_prerequisites(require_db=True):
        return 1

    failed = 0
    user_ctx = UserContext(
        user_id="test_runner",
        session_id="suite_analytics_sess",
        role=UserRole.ADMIN,
    )

    # TC6.1: Analysis Planner Node (Pydantic DAG)
    t0 = time.perf_counter()
    q1 = "Đánh giá doanh thu khu vực Châu Á năm 1995 và xác định top 3 nhà cung cấp có doanh số cao nhất"
    try:
        plan = await generate_analysis_plan(q1)
        assert plan.goal and len(plan.tasks) >= 1
        assert len(plan.tasks) <= 3, "Vượt ngân sách task (<= 3)!"
        print_pass(
            "TC6.1",
            f"Analysis Planner Node -> Sinh {len(plan.tasks)} tasks cho goal: '{plan.goal[:50]}...'",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC6.1", "Analysis Planner Node", e)

    # TC6.2: Single Task Execution through Pipeline
    t0 = time.perf_counter()
    try:
        if plan and plan.tasks:
            sample_task = plan.tasks[0]
            artifact = await aexecute_analysis_task(
                sample_task, user_context=user_ctx
            )
            assert artifact.status == "SUCCESS"
            assert artifact.row_count >= 0
            print_pass(
                "TC6.2",
                f"Task Executor Node -> Chạy thành công Task {sample_task.task_id} ({artifact.row_count} rows)",
                (time.perf_counter() - t0) * 1000,
            )
        else:
            raise RuntimeError("Thiếu task để test!")
    except Exception as e:
        failed += 1
        print_fail("TC6.2", "Task Executor Node", e)

    # TC6.3: Response Synthesizer (One-Shot Spec + Data Hydration)
    t0 = time.perf_counter()
    try:
        synth = ResponseSynthesizer()
        pkg = await synth.asynthesize(
            question=q1, plan=plan, artifacts=[artifact]
        )
        assert pkg.direct_answer and len(pkg.artifacts) > 0
        print_pass(
            "TC6.3",
            f"Response Synthesizer -> Hydrate thành công {len(pkg.artifacts)} typed artifacts (0% regex)",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC6.3", "Response Synthesizer", e)

    # TC6.4: Full End-to-End Analytics Graph
    t0 = time.perf_counter()
    try:
        graph = build_analytics_graph()
        full_res = await graph.ainvoke(
            {
                "question": "Thống kê số lượng đơn hàng theo từng năm",
                "user_context": user_ctx,
                "session_id": "test_e2e_sess",
                "artifacts": [],
            }
        )
        assert len(full_res.get("artifacts", [])) > 0
        assert full_res.get("response_package") is not None
        print_pass(
            "TC6.4",
            f"Full Analytics Graph -> Hoàn thành toàn trình chu trình đa nhiệm qua LangGraph",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC6.4", "Full Analytics Graph", e)

    print(f"\nKết quả Component 6: {4 - failed}/4 ca kiểm thử ĐẠT.")
    return failed


def run_automated_suite(verbose: bool = False) -> int:
    return asyncio.run(_run_automated_suite_async(verbose=verbose))


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 6: Analytics LangGraph Subgraph (Planner, Evidence, Hydration)"
    )
    args = parser.parse_args()

    if args.question:
        test_custom_question(args.question, verbose=args.verbose)
    elif args.interactive:
        run_interactive_loop(
            "Analytics Subgraph (Phân tích đa bước)",
            lambda q: test_custom_question(q, verbose=args.verbose),
        )
    else:
        sys.exit(run_automated_suite(verbose=args.verbose))
