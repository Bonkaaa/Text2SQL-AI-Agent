"""Component 2 Test: Schema & Categorical Value Retriever (Engine & Tools).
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
    create_base_parser,
    print_banner,
    print_fail,
    print_pass,
    print_section,
    run_interactive_loop,
)
from src.agents.schema_retriever import (
    retrieve_schema_context,
    search_categorical_values,
    search_tables_and_columns,
)


def test_custom_question(question: str, verbose: bool = False) -> None:
    print_section(f"Đang kiểm tra trích xuất ngữ cảnh cho: '{question}'")
    t0 = time.perf_counter()
    ctx = retrieve_schema_context(question)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    print(f"  -> Các bảng trích xuất ({len(ctx.selected_tables)}): {ctx.selected_tables}")
    print(
        f"  -> Điều kiện JOIN ({len(ctx.join_conditions)}): {ctx.join_conditions}"
    )
    print(f"  -> Categorical Filters: {ctx.categorical_filters}")
    print(f"  -> Công thức Metrics : {ctx.metric_formulas}")
    print(f"  -> Thời gian xử lý   : {elapsed_ms:.2f}ms (Thuật toán tất định, 0 LLM token)")

    if verbose:
        print("\n[Preview Markdown Context gửi cho LLM]:")
        preview = (
            ctx.context_markdown[:800] + "\n...[còn tiếp]..."
            if len(ctx.context_markdown) > 800
            else ctx.context_markdown
        )
        print(preview)


def run_automated_suite(verbose: bool = False) -> int:
    print_banner(
        "COMPONENT 2: SCHEMA & CATEGORICAL RETRIEVER (DETERMINISTIC ENGINE)"
    )
    failed = 0

    # TC2.1: Table keyword search & Pruning
    t0 = time.perf_counter()
    try:
        tables = search_tables_and_columns("doanh thu theo quốc gia năm 1995")
        table_names = [t["table"] for t in tables]
        assert "orders" in table_names or "lineitem" in table_names
        print_pass(
            "TC2.1",
            f"Table Search & Pruning -> Tìm thấy các bảng cốt lõi: {table_names[:4]}",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail(
            "TC2.1", "Table Search & Pruning", e, (time.perf_counter() - t0) * 1000
        )

    # TC2.2: Bridge Table Expansion & Full Context
    t0 = time.perf_counter()
    try:
        ctx = retrieve_schema_context("thống kê khách hàng theo từng quốc gia")
        # customer + nation -> should automatically have bridge joins or direct relations
        assert "customer" in ctx.selected_tables
        assert "nation" in ctx.selected_tables
        assert len(ctx.join_conditions) > 0
        print_pass(
            "TC2.2",
            f"Bridge Table & Schema Context -> Tables: {ctx.selected_tables}, Joins: {len(ctx.join_conditions)}",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail(
            "TC2.2",
            "Bridge Table & Schema Context",
            e,
            (time.perf_counter() - t0) * 1000,
        )

    # TC2.3: Categorical Value Matching (Literal Entity Linking)
    t0 = time.perf_counter()
    try:
        cat_matches = search_categorical_values("BUILDING")
        found = any(m.get("value") == "BUILDING" for m in cat_matches)
        assert found, f"Không tìm thấy literal 'BUILDING' trong kết quả: {cat_matches}"
        print_pass(
            "TC2.3",
            f"Categorical Value Linking -> Khớp chính xác literal 'BUILDING': {cat_matches[0]}",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail(
            "TC2.3",
            "Categorical Value Linking",
            e,
            (time.perf_counter() - t0) * 1000,
        )

    # TC2.4: Semantic Metric Formulas Extraction
    t0 = time.perf_counter()
    try:
        ctx = retrieve_schema_context("doanh thu thuần của lineitem")
        assert any(
            "Doanh thu thuần" in m or "l_extendedprice" in m
            for m in ctx.metric_formulas
        ), f"Thiếu công thức doanh thu: {ctx.metric_formulas}"
        print_pass(
            "TC2.4",
            f"Metric Formulas -> Nạp đúng công thức dbt: {ctx.metric_formulas[:2]}",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail(
            "TC2.4", "Metric Formulas", e, (time.perf_counter() - t0) * 1000
        )

    print(f"\nKết quả Component 2: {4 - failed}/4 ca kiểm thử ĐẠT.")
    return failed


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 2: Schema & Categorical Retriever (Deterministic Engine)"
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
