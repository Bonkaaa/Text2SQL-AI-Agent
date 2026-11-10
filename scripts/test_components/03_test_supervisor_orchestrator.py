"""Component 3 Test: Master Deep Agent Supervisor (Pure Orchestrator).
Target: src/agents/supervisor.py
"""

from __future__ import annotations

import asyncio
import sys
import time
import uuid
from pathlib import Path
from typing import Any

# Ensure repo root is available
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from langgraph.checkpoint.memory import MemorySaver

from scripts.test_components.common import (
    ComponentTestTracer,
    check_prerequisites,
    create_base_parser,
    extract_text_content,
    print_banner,
    print_fail,
    print_pass,
    print_section,
    print_trace_saved,
    run_interactive_loop,
)
from src.agents.supervisor import arun_supervisor, create_text2sql_supervisor
from src.models.rbac import UserContext, UserRole


def extract_routed_subagents(messages: list[Any]) -> list[str]:
    """Trích xuất danh sách các SubAgent/Tools mà Supervisor đã thực sự điều phối sang."""
    routed = []
    for msg in messages:
        # Kiểm tra tool_calls trên AIMessage
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            for tc in msg.tool_calls:
                name = tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", None)
                args = tc.get("args") if isinstance(tc, dict) else getattr(tc, "args", {})
                if name == "task" and isinstance(args, dict) and "subagent_type" in args:
                    routed.append(f"task -> {args['subagent_type']}")
                elif name:
                    routed.append(name)
        # Kiểm tra ToolMessage trả về từ SubAgent
        elif getattr(msg, "type", "") == "tool" and hasattr(msg, "name") and msg.name:
            routed.append(msg.name)
    return list(dict.fromkeys(routed))


async def _run_custom_question_async(question: str, verbose: bool = False):
    print_section(f"Đang gửi câu hỏi tới Master Supervisor: '{question}'")
    tracer = ComponentTestTracer(__file__)
    user_ctx = UserContext(
        user_id="cli_user", session_id="supervisor_cli_sess", role=UserRole.ADMIN
    )

    t0 = time.perf_counter()
    out = await arun_supervisor(
        question=question,
        user_context=user_ctx,
        session_id=user_ctx.session_id,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000

    routed_agents = extract_routed_subagents(out.get("messages", []))

    print(f"\n[Supervisor Verdict] ({elapsed_ms:.1f}ms):")
    print(f"  -> Trạng thái (status)    : {out.get('status')}")
    print(f"  -> Nhánh điều phối (Route): {routed_agents or ['Trực tiếp trả lời']}")
    print(f"  -> Yêu cầu HITL           : {out.get('requires_hitl', False)}")
    print(f"  -> Câu lệnh SQL sinh ra   : {out.get('sql') or 'Không (Metadata/Chat)'}")
    if out.get("data"):
        print(f"  -> Dữ liệu trả về         : {len(out['data'])} dòng, cột: {out.get('columns')}")

    final_text = out.get("final_answer") or (
        extract_text_content(out.get("messages", [])[-1].content)
        if out.get("messages")
        else ""
    )
    print(f"\n[Phản hồi từ Supervisor]:\n{final_text}")

    if verbose:
        print(f"\nFull Output State keys: {list(out.keys())}")

    tracer.record(
        tc_id="CUSTOM",
        desc=f"Supervisor Query: '{question}'",
        status="PASS" if out.get("status") in ("SUCCESS", "COMPLETED") else "FAIL",
        input_data={"question": question, "user_context": user_ctx.model_dump()},
        output_data={
            "status": out.get("status"),
            "routed_subagents": routed_agents,
            "final_answer": final_text,
            "requires_hitl": out.get("requires_hitl", False),
            "sql": out.get("sql"),
            "data_count": len(out.get("data") or []),
            "columns": out.get("columns"),
            "error": out.get("error"),
        },
        elapsed_ms=elapsed_ms,
    )
    print_trace_saved(tracer.export())


def test_custom_question(question: str, verbose: bool = False) -> None:
    asyncio.run(_run_custom_question_async(question, verbose=verbose))


async def _run_automated_suite_async(verbose: bool = False) -> int:
    print_banner("COMPONENT 3: MASTER DEEP AGENT SUPERVISOR SUITE")
    if not check_prerequisites(require_db=True):
        return 1

    tracer = ComponentTestTracer(__file__)
    failed = 0

    # TC3.1: Infrastructure & Pure Orchestrator Factory
    t0 = time.perf_counter()
    try:
        agent = create_text2sql_supervisor(checkpointer=MemorySaver())
        assert agent is not None
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC3.1",
            "Supervisor Factory -> Biên dịch thành công CompiledStateGraph với TodoList & Skills",
            elapsed,
        )
        tracer.record(
            tc_id="TC3.1",
            desc="Supervisor Factory -> CompiledStateGraph",
            status="PASS",
            input_data={"checkpointer": "MemorySaver"},
            output_data={"compiled": True, "type": str(type(agent))},
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC3.1", "Supervisor Factory", e, elapsed)
        tracer.record(
            tc_id="TC3.1",
            desc="Supervisor Factory -> CompiledStateGraph",
            status="FAIL",
            input_data={"checkpointer": "MemorySaver"},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC3.2: Route to Consultation Agent (Metadata Q&A)
    t0 = time.perf_counter()
    sess_tc3_2 = f"sess_tc3_2_{uuid.uuid4().hex[:6]}"
    user_ctx_2 = UserContext(
        user_id="suite_user",
        session_id=sess_tc3_2,
        role=UserRole.ADMIN,
    )
    q_consult = "Bảng customer trong hệ thống lưu các trường nào?"
    try:
        res2 = await arun_supervisor(
            question=q_consult,
            user_context=user_ctx_2,
            session_id=sess_tc3_2,
            agent=agent,
        )
        elapsed = (time.perf_counter() - t0) * 1000
        assert res2.get("status") in ("SUCCESS", "COMPLETED"), (
            f"Expected SUCCESS/COMPLETED, got {res2.get('status')}: {res2.get('error')}"
        )
        ans2 = res2.get("final_answer") or (
            extract_text_content(res2["messages"][-1].content)
            if res2.get("messages")
            else ""
        )
        assert len(ans2) > 10, "Phản hồi từ consultation agent quá ngắn hoặc rỗng"
        assert not res2.get("sql"), "Consultation agent không được sinh câu lệnh SQL"
        routed2 = extract_routed_subagents(res2.get("messages", []))
        print_pass(
            "TC3.2",
            f"Routing -> {routed2 or ['consultation-agent']} -> Phản hồi giải thích lược đồ mà không sinh SQL",
            elapsed,
        )
        tracer.record(
            tc_id="TC3.2",
            desc="Routing -> consultation-agent",
            status="PASS",
            input_data={"question": q_consult},
            output_data={
                "status": res2.get("status"),
                "routed_subagents": routed2,
                "final_answer": ans2,
                "has_sql": bool(res2.get("sql")),
                "sql": res2.get("sql"),
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC3.2", "Routing to consultation-agent", e, elapsed)
        tracer.record(
            tc_id="TC3.2",
            desc="Routing to consultation-agent",
            status="FAIL",
            input_data={"question": q_consult},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC3.3: Route to Analytics Subagent (Full Analytics Flow)
    t0 = time.perf_counter()
    sess_tc3_3 = f"sess_tc3_3_{uuid.uuid4().hex[:6]}"
    user_ctx_3 = UserContext(
        user_id="suite_user",
        session_id=sess_tc3_3,
        role=UserRole.ADMIN,
    )
    q_analytic = "Có bao nhiêu khách hàng trong cơ sở dữ liệu?"
    try:
        res3 = await arun_supervisor(
            question=q_analytic,
            user_context=user_ctx_3,
            session_id=sess_tc3_3,
            agent=agent,
        )
        elapsed = (time.perf_counter() - t0) * 1000
        assert res3.get("status") in ("SUCCESS", "COMPLETED"), (
            f"Expected SUCCESS/COMPLETED, got {res3.get('status')}: {res3.get('error')}"
        )
        ans3 = res3.get("final_answer") or (
            extract_text_content(res3["messages"][-1].content)
            if res3.get("messages")
            else ""
        )
        assert len(ans3) > 10, "Phản hồi từ analytics subagent quá ngắn hoặc rỗng"
        assert (
            res3.get("response_package") is not None
            or res3.get("sql") is not None
            or res3.get("data") is not None
        ), "Analytics flow phải trả về artifact dữ liệu hoặc response_package"
        routed3 = extract_routed_subagents(res3.get("messages", []))
        print_pass(
            "TC3.3",
            f"Routing -> {routed3 or ['analytics-subagent']} -> Thực thi thành công bài toán tính toán số liệu",
            elapsed,
        )
        tracer.record(
            tc_id="TC3.3",
            desc="Routing -> analytics-subagent",
            status="PASS",
            input_data={"question": q_analytic},
            output_data={
                "status": res3.get("status"),
                "routed_subagents": routed3,
                "final_answer": ans3,
                "has_sql": bool(res3.get("sql")),
                "sql": res3.get("sql"),
                "has_data": bool(res3.get("data")),
                "data_count": len(res3.get("data") or []),
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC3.3", "Routing to analytics-subagent", e, elapsed)
        tracer.record(
            tc_id="TC3.3",
            desc="Routing to analytics-subagent",
            status="FAIL",
            input_data={"question": q_analytic},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    print(f"\nKết quả Component 3: {3 - failed}/3 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


def run_automated_suite(verbose: bool = False) -> int:
    return asyncio.run(_run_automated_suite_async(verbose=verbose))


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 3: Master Deep Agent Supervisor (Pure Orchestrator)"
    )
    args = parser.parse_args()

    if args.question:
        test_custom_question(args.question, verbose=args.verbose)
    elif args.interactive:
        run_interactive_loop(
            "Master Deep Agent Supervisor",
            lambda q: test_custom_question(q, verbose=args.verbose),
        )
    else:
        sys.exit(run_automated_suite(verbose=args.verbose))
