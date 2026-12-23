"""Component 5 Test: Analytics LangGraph Subgraph (v4.0 Multi-Query Loop & Data Hydration).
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
from src.agents.analytics import (
    ResponseSynthesizer,
    aexecute_analysis_task,
    build_analytics_graph,
    generate_analysis_plan,
)
from src.models.rbac import UserContext, UserRole


async def _run_custom_question_async(question: str, verbose: bool = False):
    print_section(f"Đang chạy Analytics Subgraph cho câu hỏi: '{question}'")
    tracer = ComponentTestTracer(__file__)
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
        if pkg.detailed_insight:
            for ins in pkg.detailed_insight:
                print(f"  - {ins}")
        print(f"  Artifacts đã hydrate: {len(pkg.artifacts)} khối")
        for art in pkg.artifacts:
            print(f"     - {art.type.value} [{art.title}]")

    if verbose and pkg:
        print(f"\nRaw ResponsePackage:\n{pkg.model_dump_json(indent=2)}")

    tracer.record(
        tc_id="CUSTOM",
        desc=f"Analytics Subgraph: '{question}'",
        status="PASS",
        input_data={"question": question},
        output_data={
            "plan": plan.model_dump() if plan else None,
            "artifacts_count": len(artifacts),
            "artifacts": [a.model_dump() for a in artifacts],
            "response_package": pkg.model_dump() if pkg else None,
        },
        elapsed_ms=elapsed_ms,
    )
    print_trace_saved(tracer.export())


def test_custom_question(question: str, verbose: bool = False) -> None:
    asyncio.run(_run_custom_question_async(question, verbose=verbose))


async def _run_automated_suite_async(verbose: bool = False) -> int:
    print_banner("COMPONENT 5: ANALYTICS LANGGRAPH SUBGRAPH SUITE")
    if not check_prerequisites(require_db=True):
        return 1

    tracer = ComponentTestTracer(__file__)
    failed = 0
    user_ctx = UserContext(
        user_id="test_runner",
        session_id="suite_analytics_sess",
        role=UserRole.ADMIN,
    )

    # TC5.1: Analysis Planner Node (Pydantic DAG)
    t0 = time.perf_counter()
    q1 = "Đánh giá doanh thu khu vực Châu Á năm 1995 và xác định top 3 nhà cung cấp có doanh số cao nhất"
    plan = None
    artifact = None
    try:
        plan = await generate_analysis_plan(q1)
        assert plan.goal and len(plan.tasks) >= 1
        assert len(plan.tasks) <= 3, "Vượt ngân sách task (<= 3)!"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC5.1",
            f"Analysis Planner Node -> Sinh {len(plan.tasks)} tasks cho goal: '{plan.goal[:50]}...'",
            elapsed,
        )
        tracer.record(
            tc_id="TC5.1",
            desc=f"Analysis Planner: '{q1[:40]}...'",
            status="PASS",
            input_data={"question": q1},
            output_data=plan,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC5.1", "Analysis Planner Node", e, elapsed)
        tracer.record(
            tc_id="TC5.1",
            desc="Analysis Planner Node",
            status="FAIL",
            input_data={"question": q1},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC5.2: Single Task Execution through Pipeline
    t0 = time.perf_counter()
    try:
        if plan and plan.tasks:
            sample_task = plan.tasks[0]
            artifact = await aexecute_analysis_task(sample_task, user_context=user_ctx)
            assert artifact.status == "SUCCESS"
            assert artifact.row_count >= 0
            elapsed = (time.perf_counter() - t0) * 1000
            print_pass(
                "TC5.2",
                f"Task Executor Node -> Chạy thành công Task {sample_task.task_id} ({artifact.row_count} rows)",
                elapsed,
            )
            tracer.record(
                tc_id="TC5.2",
                desc=f"Task Executor: Task {sample_task.task_id}",
                status="PASS",
                input_data={"task": sample_task.model_dump()},
                output_data=artifact,
                elapsed_ms=elapsed,
            )
        else:
            raise RuntimeError("Thiếu task để test!")
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC5.2", "Task Executor Node", e, elapsed)
        tracer.record(
            tc_id="TC5.2",
            desc="Task Executor Node",
            status="FAIL",
            input_data=None,
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC5.3: Response Synthesizer (One-Shot Spec + Data Hydration)
    t0 = time.perf_counter()
    try:
        synth = ResponseSynthesizer()
        pkg = await synth.asynthesize(question=q1, plan=plan, artifacts=[artifact])
        assert pkg.direct_answer and len(pkg.artifacts) > 0
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC5.3",
            f"Response Synthesizer -> Hydrate thành công {len(pkg.artifacts)} typed artifacts (0% regex)",
            elapsed,
        )
        tracer.record(
            tc_id="TC5.3",
            desc="Response Synthesizer Node",
            status="PASS",
            input_data={"question": q1, "artifacts_count": 1},
            output_data=pkg,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC5.3", "Response Synthesizer", e, elapsed)
        tracer.record(
            tc_id="TC5.3",
            desc="Response Synthesizer Node",
            status="FAIL",
            input_data={"question": q1},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC5.4: Full End-to-End Analytics Graph
    t0 = time.perf_counter()
    q_e2e = "Thống kê số lượng đơn hàng theo từng năm"
    try:
        graph = build_analytics_graph()
        full_res = await graph.ainvoke(
            {
                "question": q_e2e,
                "user_context": user_ctx,
                "session_id": "test_e2e_sess",
                "artifacts": [],
            }
        )
        assert len(full_res.get("artifacts", [])) > 0
        assert full_res.get("response_package") is not None
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC5.4",
            "Full Analytics Graph -> Hoàn thành toàn trình chu trình đa nhiệm qua LangGraph",
            elapsed,
        )
        tracer.record(
            tc_id="TC5.4",
            desc="Full Analytics Graph E2E",
            status="PASS",
            input_data={"question": q_e2e},
            output_data={
                "artifacts_count": len(full_res.get("artifacts", [])),
                "response_package": full_res.get("response_package"),
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC5.4", "Full Analytics Graph", e, elapsed)
        tracer.record(
            tc_id="TC5.4",
            desc="Full Analytics Graph E2E",
            status="FAIL",
            input_data={"question": q_e2e},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    print(f"\nKết quả Component 5: {4 - failed}/4 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


def run_automated_suite(verbose: bool = False) -> int:
    return asyncio.run(_run_automated_suite_async(verbose=verbose))


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 5: Analytics LangGraph Subgraph (Planner, Evidence, Hydration)"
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
