"""Component 6 Test: Schema & Categorical Value Retriever (Engine & Tools).
Target: src/agents/schema_retriever.py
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
    create_base_parser,
    print_banner,
    print_fail,
    print_pass,
    print_section,
    print_trace_saved,
    run_interactive_loop,
)
from src.agents.schema_retriever import (
    retrieve_schema_context,
    search_categorical_values,
    search_tables_and_columns,
)


def test_custom_question(question: str, verbose: bool = False) -> None:
    print_section(f"Đang kiểm tra trích xuất ngữ cảnh cho: '{question}'")
    tracer = ComponentTestTracer(__file__)
    t0 = time.perf_counter()
    ctx = retrieve_schema_context(question)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    print(
        f"  -> Các bảng trích xuất ({len(ctx.selected_tables)}): {ctx.selected_tables}"
    )
    print(f"  -> Điều kiện JOIN ({len(ctx.join_conditions)}): {ctx.join_conditions}")
    print(f"  -> Categorical Filters: {ctx.categorical_filters}")
    print(f"  -> Công thức Metrics : {ctx.metric_formulas}")
    print(
        f"  -> Thời gian xử lý   : {elapsed_ms:.2f}ms (Thuật toán tất định, 0 LLM token)"
    )

    if verbose:
        print("\n[Preview Markdown Context gửi cho LLM]:")
        preview = (
            ctx.context_markdown[:800] + "\n...[còn tiếp]..."
            if len(ctx.context_markdown) > 800
            else ctx.context_markdown
        )
        print(preview)

    tracer.record(
        tc_id="CUSTOM",
        desc=f"Schema Context Retrieval: '{question}'",
        status="PASS",
        input_data={"question": question},
        output_data={
            "selected_tables": ctx.selected_tables,
            "join_conditions": ctx.join_conditions,
            "categorical_filters": ctx.categorical_filters,
            "metric_formulas": ctx.metric_formulas,
            "context_markdown_length": len(ctx.context_markdown),
        },
        elapsed_ms=elapsed_ms,
    )
    print_trace_saved(tracer.export())


def run_automated_suite(verbose: bool = False) -> int:
    print_banner("COMPONENT 6: SCHEMA & CATEGORICAL RETRIEVER (DETERMINISTIC ENGINE)")
    tracer = ComponentTestTracer(__file__)
    failed = 0

    # TC6.1: Table keyword search & Pruning
    t0 = time.perf_counter()
    q1 = "doanh thu theo quốc gia năm 1995"
    try:
        tables = search_tables_and_columns(q1)
        table_names = [t["table"] for t in tables]
        assert "orders" in table_names or "lineitem" in table_names
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC6.1",
            f"Table Search & Pruning -> Tìm thấy các bảng cốt lõi: {table_names[:4]}",
            elapsed,
        )
        tracer.record(
            tc_id="TC6.1",
            desc="Table Search & Pruning",
            status="PASS",
            input_data={"query": q1},
            output_data={"tables": table_names, "raw": tables},
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC6.1", "Table Search & Pruning", e, elapsed)
        tracer.record(
            tc_id="TC6.1",
            desc="Table Search & Pruning",
            status="FAIL",
            input_data={"query": q1},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC6.2: Bridge Table Expansion & Full Context
    t0 = time.perf_counter()
    q2 = "thống kê khách hàng theo từng quốc gia"
    try:
        ctx = retrieve_schema_context(q2)
        assert "customer" in ctx.selected_tables
        assert "nation" in ctx.selected_tables
        assert len(ctx.join_conditions) > 0
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC6.2",
            f"Bridge Table & Schema Context -> Tables: {ctx.selected_tables}, Joins: {len(ctx.join_conditions)}",
            elapsed,
        )
        tracer.record(
            tc_id="TC6.2",
            desc="Bridge Table & Schema Context",
            status="PASS",
            input_data={"query": q2},
            output_data={
                "selected_tables": ctx.selected_tables,
                "join_conditions": ctx.join_conditions,
                "metric_formulas": ctx.metric_formulas,
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC6.2", "Bridge Table & Schema Context", e, elapsed)
        tracer.record(
            tc_id="TC6.2",
            desc="Bridge Table & Schema Context",
            status="FAIL",
            input_data={"query": q2},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC6.3: Categorical Value Matching (Literal Entity Linking)
    t0 = time.perf_counter()
    lit_val = "BUILDING"
    try:
        cat_matches = search_categorical_values(lit_val)
        found = any(m.get("value") == "BUILDING" for m in cat_matches)
        assert found, f"Không tìm thấy literal 'BUILDING' trong kết quả: {cat_matches}"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC6.3",
            f"Categorical Value Linking -> Khớp chính xác literal 'BUILDING': {cat_matches[0]}",
            elapsed,
        )
        tracer.record(
            tc_id="TC6.3",
            desc="Categorical Value Linking",
            status="PASS",
            input_data={"literal": lit_val},
            output_data=cat_matches,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC6.3", "Categorical Value Linking", e, elapsed)
        tracer.record(
            tc_id="TC6.3",
            desc="Categorical Value Linking",
            status="FAIL",
            input_data={"literal": lit_val},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC6.4: Semantic Metric Formulas Extraction
    t0 = time.perf_counter()
    q4 = "doanh thu thuần của lineitem"
    try:
        ctx = retrieve_schema_context(q4)
        assert any(
            "Doanh thu thuần" in m or "l_extendedprice" in m
            for m in ctx.metric_formulas
        ), f"Thiếu công thức doanh thu: {ctx.metric_formulas}"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC6.4",
            f"Metric Formulas -> Nạp đúng công thức dbt: {ctx.metric_formulas[:2]}",
            elapsed,
        )
        tracer.record(
            tc_id="TC6.4",
            desc="Metric Formulas Extraction",
            status="PASS",
            input_data={"query": q4},
            output_data={"metric_formulas": ctx.metric_formulas},
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC6.4", "Metric Formulas", e, elapsed)
        tracer.record(
            tc_id="TC6.4",
            desc="Metric Formulas Extraction",
            status="FAIL",
            input_data={"query": q4},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    print(f"\nKết quả Component 6: {4 - failed}/4 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 6: Schema & Categorical Retriever (Deterministic Engine)"
    )
    args = parser.parse_args()

    if args.question:
        test_custom_question(args.question, verbose=args.verbose)
    elif args.interactive:
        run_interactive_loop(
            "Schema & Categorical Retriever",
            lambda q: test_custom_question(q, verbose=args.verbose),
        )
    else:
        sys.exit(run_automated_suite(verbose=args.verbose))
