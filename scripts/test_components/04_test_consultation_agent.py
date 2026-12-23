"""Component 4 Test: Consultation SubAgent & Metadata Catalog Specialist.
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

from typing import Any

from deepagents import create_deep_agent
from langchain_core.messages import HumanMessage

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
from src.agents.prompts import CONSULTATION_SYSTEM_PROMPT
from src.agents.tools import (
    DIRECT_CHAT_TOOLS,
    search_business_definition,
    search_tables_and_columns,
)
from src.config import get_settings
from src.services import get_chat_model


def serialize_agent_messages(messages: list[Any]) -> list[dict[str, Any]]:
    """Chuyển đổi danh sách tin nhắn LangChain thành dữ liệu JSON cấu trúc đầy đủ."""
    serialized = []
    for m in messages:
        msg_type = getattr(m, "type", m.__class__.__name__)
        item: dict[str, Any] = {
            "type": msg_type,
            "content": extract_text_content(m.content),
        }
        if hasattr(m, "tool_calls") and m.tool_calls:
            item["tool_calls"] = m.tool_calls
        if hasattr(m, "name") and m.name:
            item["name"] = m.name
        serialized.append(item)
    return serialized


def extract_agent_tool_calls(messages: list[Any]) -> list[dict[str, Any]]:
    """Trích xuất chi tiết các tool_calls mà Agent đã thực thi."""
    calls = []
    for m in messages:
        if hasattr(m, "tool_calls") and m.tool_calls:
            for tc in m.tool_calls:
                calls.append(
                    {
                        "tool": tc.get("name") if isinstance(tc, dict) else getattr(tc, "name", None),
                        "args": tc.get("args") if isinstance(tc, dict) else getattr(tc, "args", {}),
                    }
                )
    return calls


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
    tracer = ComponentTestTracer(__file__)
    agent = get_compiled_consultant()

    t0 = time.perf_counter()
    res = agent.invoke({"messages": [HumanMessage(content=question)]})
    elapsed_ms = (time.perf_counter() - t0) * 1000

    messages = res.get("messages", [])
    last_msg = extract_text_content(messages[-1].content) if messages else ""
    tool_calls = extract_agent_tool_calls(messages)

    print(f"\n[Consultant Response] ({elapsed_ms:.1f}ms):")
    print(f"  -> Công cụ đã gọi        : {[tc['tool'] for tc in tool_calls] or ['Không (Trả lời trực tiếp)']}")
    print("-" * 50)
    print(last_msg)
    print("-" * 50)

    if verbose:
        print(f"Tổng số lượt trao đổi: {len(messages)}")
        for i, m in enumerate(messages):
            sender = getattr(m, "type", m.__class__.__name__)
            print(f"  [{i}] {sender}: {extract_text_content(m.content)[:100]}...")

    tracer.record(
        tc_id="CUSTOM",
        desc=f"Consultation Inquiry: '{question}'",
        status="PASS",
        input_data={"question": question},
        output_data={
            "response": last_msg,
            "tool_calls": tool_calls,
            "messages_count": len(messages),
            "dialogue_steps": serialize_agent_messages(messages),
        },
        elapsed_ms=elapsed_ms,
    )
    print_trace_saved(tracer.export())


def run_automated_suite(verbose: bool = False) -> int:
    print_banner("COMPONENT 4: CONSULTATION SUBAGENT SUITE")
    if not check_prerequisites(require_db=False):
        return 1

    tracer = ComponentTestTracer(__file__)
    failed = 0

    # TC4.1: Tool 1 - search_tables_and_columns
    t0 = time.perf_counter()
    try:
        res1 = search_tables_and_columns("lineitem orders", top_k=2)
        assert len(res1) > 0 and "schema_ddl" in res1[0]
        elapsed = (time.perf_counter() - t0) * 1000
        tables_found = [r["table"] for r in res1]
        print_pass(
            "TC4.1",
            f"Metadata Tool: search_tables_and_columns -> Trả về DDL: {tables_found}",
            elapsed,
        )
        tracer.record(
            tc_id="TC4.1",
            desc="Tool: search_tables_and_columns",
            status="PASS",
            input_data={"query": "lineitem orders", "top_k": 2},
            output_data={"tables": tables_found, "raw": res1},
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC4.1", "search_tables_and_columns", e, elapsed)
        tracer.record(
            tc_id="TC4.1",
            desc="Tool: search_tables_and_columns",
            status="FAIL",
            input_data={"query": "lineitem orders", "top_k": 2},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC4.2: Tool 2 - search_business_definition
    t0 = time.perf_counter()
    try:
        res2 = search_business_definition("doanh thu thuần")
        elapsed = (time.perf_counter() - t0) * 1000
        assert res2.get("found") is True
        formula = res2.get("formula", "")
        assert len(formula) > 0
        print_pass(
            "TC4.2",
            f"Metadata Tool: search_business_definition -> Công thức chuẩn: {formula}",
            elapsed,
        )
        tracer.record(
            tc_id="TC4.2",
            desc="Tool: search_business_definition",
            status="PASS",
            input_data={"term": "doanh thu thuần"},
            output_data=res2,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC4.2", "search_business_definition", e, elapsed)
        tracer.record(
            tc_id="TC4.2",
            desc="Tool: search_business_definition",
            status="FAIL",
            input_data={"term": "doanh thu thuần"},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC4.3: Live Consultation Agent - Greeting (0 SQL, 0 Database queries)
    t0 = time.perf_counter()
    try:
        agent = get_compiled_consultant()
        greeting_q = "Xin chào bạn, bạn là ai?"
        res3 = agent.invoke({"messages": [HumanMessage(content=greeting_q)]})
        elapsed = (time.perf_counter() - t0) * 1000
        ans = extract_text_content(res3["messages"][-1].content)
        tool_calls_3 = extract_agent_tool_calls(res3["messages"])
        assert len(ans) > 10
        assert len(tool_calls_3) == 0, f"Xã giao không được gọi tool, nhưng đã gọi: {tool_calls_3}"
        print_pass(
            "TC4.3",
            f"Consultant Greeting -> Phản hồi thân thiện tự nhiên (0 tool call): {ans[:50]}...",
            elapsed,
        )
        tracer.record(
            tc_id="TC4.3",
            desc="Consultant Greeting (0 tools)",
            status="PASS",
            input_data={"prompt": greeting_q},
            output_data={
                "response": ans,
                "tool_calls": tool_calls_3,
                "messages_count": len(res3["messages"]),
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC4.3", "Consultant Greeting", e, elapsed)
        tracer.record(
            tc_id="TC4.3",
            desc="Consultant Greeting",
            status="FAIL",
            input_data={"prompt": "Xin chào bạn, bạn là ai?"},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC4.4: Live Consultation Agent - Schema Inquiry (Uses tool, no SQL)
    t0 = time.perf_counter()
    schema_q = "Bảng lineitem trong hệ thống lưu thông tin gì?"
    try:
        agent = get_compiled_consultant()
        res4 = agent.invoke({"messages": [HumanMessage(content=schema_q)]})
        elapsed = (time.perf_counter() - t0) * 1000
        ans4 = extract_text_content(res4["messages"][-1].content)
        tool_calls_4 = extract_agent_tool_calls(res4["messages"])
        assert (
            "lineitem" in ans4.lower()
            or "chi tiết" in ans4.lower()
            or "đơn hàng" in ans4.lower()
        )
        assert len(tool_calls_4) > 0, "Hỏi về schema bảng lineitem bắt buộc Agent phải gọi tool metadata!"
        called_tools = [tc["tool"] for tc in tool_calls_4]
        print_pass(
            "TC4.4",
            f"Consultant Schema Q&A -> Agent đã tự gọi tools {called_tools} và giải thích tiếng Việt chuẩn",
            elapsed,
        )
        tracer.record(
            tc_id="TC4.4",
            desc="Consultant Schema Q&A",
            status="PASS",
            input_data={"prompt": schema_q},
            output_data={
                "response": ans4,
                "tool_calls": tool_calls_4,
                "dialogue_steps": serialize_agent_messages(res4["messages"]),
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC4.4", "Consultant Schema Q&A", e, elapsed)
        tracer.record(
            tc_id="TC4.4",
            desc="Consultant Schema Q&A",
            status="FAIL",
            input_data={"prompt": schema_q},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    print(f"\nKết quả Component 4: {4 - failed}/4 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 4: Consultation SubAgent (Catalog Q&A, 0 SQL)"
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
