"""Component 7 Test: Master Deep Agent Supervisor (Pure Orchestrator).
Target: src/agents/supervisor.py
"""

from __future__ import annotations

import asyncio
import sys
import time
import uuid
from pathlib import Path

# Ensure repo root is available
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from langgraph.checkpoint.memory import MemorySaver

from scripts.test_components.common import (
    check_prerequisites,
    create_base_parser,
    extract_text_content,
    print_banner,
    print_fail,
    print_pass,
    print_section,
    run_interactive_loop,
)
from src.agents.supervisor import arun_supervisor, create_text2sql_supervisor
from src.models.rbac import UserContext, UserRole


async def _run_custom_question_async(question: str, verbose: bool = False):
    print_section(f"Đang gửi câu hỏi tới Master Supervisor: '{question}'")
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

    print(f"\n[Supervisor Verdict] ({elapsed_ms:.1f}ms):")
    print(f"  -> Trạng thái (status)    : {out.get('status')}")
    print(f"  -> Yêu cầu HITL           : {out.get('requires_hitl', False)}")
    print(f"  -> Có dữ liệu SQL         : {bool(out.get('sql'))}")

    final_text = out.get("final_answer") or (
        extract_text_content(out.get("messages", [])[-1].content)
        if out.get("messages")
        else ""
    )
    print(f"\n[Phản hồi từ Supervisor]:\n{final_text}")

    if verbose:
        print(f"\nFull Output State keys: {list(out.keys())}")


def test_custom_question(question: str, verbose: bool = False) -> None:
    asyncio.run(_run_custom_question_async(question, verbose=verbose))


async def _run_automated_suite_async(verbose: bool = False) -> int:
    print_banner("COMPONENT 7: MASTER DEEP AGENT SUPERVISOR SUITE")
    if not check_prerequisites(require_db=True):
        return 1

    failed = 0

    # TC7.1: Infrastructure & Pure Orchestrator Factory
    t0 = time.perf_counter()
    try:
        agent = create_text2sql_supervisor(checkpointer=MemorySaver())
        assert agent is not None
        print_pass(
            "TC7.1",
            "Supervisor Factory -> Biên dịch thành công CompiledStateGraph với TodoList & Skills",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC7.1", "Supervisor Factory", e)

    # TC7.2: Route to Consultation Agent (Metadata Q&A)
    t0 = time.perf_counter()
    sess_tc7_2 = f"sess_tc7_2_{uuid.uuid4().hex[:6]}"
    user_ctx_2 = UserContext(
        user_id="suite_user",
        session_id=sess_tc7_2,
        role=UserRole.ADMIN,
    )
    try:
        q_consult = "Bảng customer trong hệ thống lưu các trường nào?"
        res2 = await arun_supervisor(
            question=q_consult,
            user_context=user_ctx_2,
            session_id=sess_tc7_2,
            agent=agent,
        )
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
        print_pass(
            "TC7.2",
            "Routing -> consultation-agent -> Phản hồi giải thích lược đồ mà không sinh SQL",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC7.2", "Routing to consultation-agent", e)

    # TC7.3: Route to Analytics Subagent (Full Analytics Flow)
    t0 = time.perf_counter()
    sess_tc7_3 = f"sess_tc7_3_{uuid.uuid4().hex[:6]}"
    user_ctx_3 = UserContext(
        user_id="suite_user",
        session_id=sess_tc7_3,
        role=UserRole.ADMIN,
    )
    try:
        q_analytic = "Có bao nhiêu khách hàng trong cơ sở dữ liệu?"
        res3 = await arun_supervisor(
            question=q_analytic,
            user_context=user_ctx_3,
            session_id=sess_tc7_3,
            agent=agent,
        )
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
        print_pass(
            "TC7.3",
            "Routing -> analytics-subagent -> Thực thi thành công bài toán tính toán số liệu",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC7.3", "Routing to analytics-subagent", e)

    print(f"\nKết quả Component 7: {3 - failed}/3 ca kiểm thử ĐẠT.")
    return failed


def run_automated_suite(verbose: bool = False) -> int:
    return asyncio.run(_run_automated_suite_async(verbose=verbose))


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 7: Master Deep Agent Supervisor (Pure Orchestrator)"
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
