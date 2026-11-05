"""Component 5 Test: Consultation SubAgent & Metadata Catalog Specialist.
Target: src/agents/consultation.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

# Ensure repo root is available
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from deepagents import create_deep_agent
from langchain_core.messages import HumanMessage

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
from src.agents.prompts import CONSULTATION_SYSTEM_PROMPT
from src.agents.tools import (
    DIRECT_CHAT_TOOLS,
    search_business_definition,
    search_tables_and_columns,
)
from src.config import get_settings
from src.services import get_chat_model


def get_compiled_consultant():
    settings = get_settings()
    llm = get_chat_model(tier="tier2") or settings.tier2_model
    return create_deep_agent(
        model=llm,
        tools=list(DIRECT_CHAT_TOOLS),
        system_prompt=CONSULTATION_SYSTEM_PROMPT,
        name="consultation-agent-test",
    )


def test_custom_question(question: str, verbose: bool = False) -> None:
    print_section(f"Đang hỏi Consultation Agent: '{question}'")
    agent = get_compiled_consultant()

    t0 = time.perf_counter()
    res = agent.invoke({"messages": [HumanMessage(content=question)]})
    elapsed_ms = (time.perf_counter() - t0) * 1000

    messages = res.get("messages", [])
    last_msg = extract_text_content(messages[-1].content) if messages else ""

    print(f"\n[Consultant Response] ({elapsed_ms:.1f}ms):")
    print("-" * 50)
    print(last_msg)
    print("-" * 50)

    if verbose:
        print(f"Tổng số lượt trao đổi: {len(messages)}")
        for i, m in enumerate(messages):
            sender = getattr(m, "type", m.__class__.__name__)
            print(f"  [{i}] {sender}: {extract_text_content(m.content)[:100]}...")


def run_automated_suite(verbose: bool = False) -> int:
    print_banner("COMPONENT 5: CONSULTATION SUBAGENT SUITE")
    if not check_prerequisites(require_db=False):
        return 1

    failed = 0

    # TC5.1: Tool 1 - search_tables_and_columns
    t0 = time.perf_counter()
    try:
        res1 = search_tables_and_columns("lineitem orders", top_k=2)
        assert len(res1) > 0 and "schema_ddl" in res1[0]
        print_pass(
            "TC5.1",
            f"Metadata Tool: search_tables_and_columns -> Trả về DDL: {[r['table'] for r in res1]}",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC5.1", "search_tables_and_columns", e)

    # TC5.2: Tool 2 - search_business_definition
    t0 = time.perf_counter()
    try:
        res2 = search_business_definition("doanh thu thuần")
        assert res2.get("found") is True
        formula = res2.get("formula", "")
        assert len(formula) > 0
        print_pass(
            "TC5.2",
            f"Metadata Tool: search_business_definition -> Công thức chuẩn: {formula}",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC5.2", "search_business_definition", e)

    # TC5.3: Live Consultation Agent - Greeting (0 SQL, 0 Database queries)
    t0 = time.perf_counter()
    try:
        agent = get_compiled_consultant()
        res3 = agent.invoke(
            {"messages": [HumanMessage(content="Xin chào bạn, bạn là ai?")]}
        )
        ans = extract_text_content(res3["messages"][-1].content)
        assert len(ans) > 10
        print_pass(
            "TC5.3",
            f"Consultant Greeting -> Phản hồi thân thiện tự nhiên: {ans[:60]}...",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC5.3", "Consultant Greeting", e)

    # TC5.4: Live Consultation Agent - Schema Inquiry (Uses tool, no SQL)
    t0 = time.perf_counter()
    try:
        agent = get_compiled_consultant()
        res4 = agent.invoke(
            {
                "messages": [
                    HumanMessage(
                        content="Bảng lineitem trong hệ thống lưu thông tin gì?"
                    )
                ]
            }
        )
        ans4 = extract_text_content(res4["messages"][-1].content)
        assert (
            "lineitem" in ans4.lower()
            or "chi tiết" in ans4.lower()
            or "đơn hàng" in ans4.lower()
        )
        print_pass(
            "TC5.4",
            "Consultant Schema Q&A -> Tra cứu metadata và giải thích tiếng Việt chuẩn",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC5.4", "Consultant Schema Q&A", e)

    print(f"\nKết quả Component 5: {4 - failed}/4 ca kiểm thử ĐẠT.")
    return failed


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 5: Consultation SubAgent (Catalog Q&A, 0 SQL)"
    )
    args = parser.parse_args()

    if args.question:
        test_custom_question(args.question, verbose=args.verbose)
    elif args.interactive:
        run_interactive_loop(
            "Consultation Agent (Trò chuyện / Hỏi metadata)",
            lambda q: test_custom_question(q, verbose=args.verbose),
        )
    else:
        sys.exit(run_automated_suite(verbose=args.verbose))
