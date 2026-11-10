"""Sub-Component 6 Test: Strategic Metadata Discovery Tools Standalone.
Target: src/agents/tools/metadata_tools.py

Kiểm tra độc lập 4 công cụ siêu dữ liệu chiến lược phục vụ các Tác tử:
- search_tables_and_columns: Tra cứu DDL và ngữ nghĩa bảng/cột TPC-H.
- get_column_samples_and_values: Lấy danh mục giá trị thực tế của các cột phân loại.
- find_join_path: Tìm đường nối khóa ngoại ngắn nhất và bảng cầu nối qua BFS.
- search_business_definition: Tra cứu công thức dbt Semantic Metrics chuẩn hóa.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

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
from src.agents.tools.metadata_tools import (
    find_join_path,
    get_column_samples_and_values,
    search_business_definition,
    search_tables_and_columns,
)


def test_custom_tool_query(
    query: str,
    table: str | None = None,
    column: str | None = None,
    verbose: bool = False,
) -> None:
    print_section(f"Tra cứu siêu dữ liệu: query='{query}', table='{table}', col='{column}'")
    tracer = ComponentTestTracer(__file__)
    t0 = time.perf_counter()
    res_data: dict[str, Any] = {}

    if table and column:
        # Gọi tool lấy mẫu cột
        res_sample = get_column_samples_and_values(
            table=table,
            column=column,
            query=query,
        )
        print(f"\n[Giá trị mẫu cột {table}.{column}]:")
        print(f"  -> {res_sample}")
        res_data["column_samples"] = res_sample
    elif query:
        # Gọi tool tìm bảng
        res_tbl = search_tables_and_columns(query=query, top_k=3)
        print(f"\n[Kết quả tìm kiếm bảng DDL cho '{query}']:")
        for t in res_tbl:
            print(f"  -> Bảng: {t.get('table')} (Độ khớp: {t.get('similarity', 0):.2f})")
            if verbose:
                print(f"     DDL: {t.get('schema_ddl')[:200]}...")
        res_data["tables"] = res_tbl

        # Gọi tool tìm công thức chỉ số
        res_metric = search_business_definition(query=query)
        if res_metric.get("found"):
            print("\n[Công thức chỉ số nghiệp vụ]:")
            print(f"  -> Tên: {res_metric.get('metric_name')}")
            print(f"  -> Công thức dbt: {res_metric.get('formula')}")
            print(f"  -> Mô tả: {res_metric.get('description')}")
        res_data["metric"] = res_metric

    elapsed = (time.perf_counter() - t0) * 1000
    tracer.record(
        tc_id="CUSTOM",
        desc=f"Metadata lookup: '{query or f'{table}.{column}'}'",
        status="PASS",
        input_data={"query": query, "table": table, "column": column},
        output_data=res_data,
        elapsed_ms=elapsed,
    )
    print_trace_saved(tracer.export())


def run_automated_suite(verbose: bool = False) -> int:
    print_banner("SUB-COMPONENT 6: STRATEGIC METADATA DISCOVERY TOOLS")
    if not check_prerequisites(require_db=False):
        return 1

    tracer = ComponentTestTracer(__file__)
    failed = 0

    # TC-SUB6.1: search_tables_and_columns
    t0 = time.perf_counter()
    try:
        tables = search_tables_and_columns(query="chi tiết đơn hàng", top_k=2)
        table_names = [t.get("table") for t in tables]
        assert "lineitem" in table_names or "orders" in table_names, (
            f"Kỳ vọng lineitem hoặc orders, nhận: {table_names}"
        )
        assert tables[0].get("schema_ddl"), "Schema DDL không được rỗng!"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB6.1",
            f"Table DDL Search -> Tìm thấy các bảng liên quan: {table_names}",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB6.1",
            desc="Table DDL Search",
            status="PASS",
            input_data={"query": "chi tiết đơn hàng", "top_k": 2},
            output_data={"tables": table_names, "raw": tables},
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB6.1", "Table DDL Search", e, elapsed)
        tracer.record(
            tc_id="TC-SUB6.1",
            desc="Table DDL Search",
            status="FAIL",
            input_data={"query": "chi tiết đơn hàng"},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB6.2: get_column_samples_and_values
    t0 = time.perf_counter()
    try:
        sample_res = get_column_samples_and_values(
            table="customer",
            column="c_mktsegment",
        )
        values = sample_res.get("values", [])
        assert "AUTOMOBILE" in values and "BUILDING" in values, (
            f"Thiếu các phân khúc TPC-H cơ bản trong kết quả: {values}"
        )
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB6.2",
            f"Column Categorical Values -> Lấy chính xác danh mục: {values[:5]}",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB6.2",
            desc="Column Categorical Values",
            status="PASS",
            input_data={"table": "customer", "column": "c_mktsegment"},
            output_data=sample_res,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB6.2", "Column Categorical Values", e, elapsed)
        tracer.record(
            tc_id="TC-SUB6.2",
            desc="Column Categorical Values",
            status="FAIL",
            input_data={"table": "customer", "column": "c_mktsegment"},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB6.3: find_join_path via BFS
    t0 = time.perf_counter()
    try:
        join_res = find_join_path(
            table_a="lineitem",
            table_b="nation",
        )
        assert join_res.get("found") is True
        path = join_res.get("tables_chain", [])
        assert "supplier" in path or "orders" in path, (
            f"Đường nối lineitem -> nation phải qua supplier hoặc orders, nhận: {path}"
        )
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB6.3",
            f"BFS Foreign Key Join Path -> Dò thành công đường nối: {' -> '.join(path)}",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB6.3",
            desc="BFS Foreign Key Join Path",
            status="PASS",
            input_data={"table_a": "lineitem", "table_b": "nation"},
            output_data=join_res,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB6.3", "BFS Join Path", e, elapsed)
        tracer.record(
            tc_id="TC-SUB6.3",
            desc="BFS Foreign Key Join Path",
            status="FAIL",
            input_data={"table_a": "lineitem", "table_b": "nation"},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB6.4: search_business_definition
    t0 = time.perf_counter()
    try:
        metric_res = search_business_definition(query="doanh thu thuần")
        assert metric_res.get("found") is True
        formula = metric_res.get("formula", "")
        assert "l_extendedprice" in formula and "l_discount" in formula, (
            f"Công thức doanh thu thuần sai: {formula}"
        )
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB6.4",
            f"Semantic Metric Formula -> Công thức chuẩn dbt: {formula}",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB6.4",
            desc="Semantic Metric Formula",
            status="PASS",
            input_data={"query": "doanh thu thuần"},
            output_data=metric_res,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB6.4", "Semantic Metric Formula", e, elapsed)
        tracer.record(
            tc_id="TC-SUB6.4",
            desc="Semantic Metric Formula",
            status="FAIL",
            input_data={"query": "doanh thu thuần"},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    print(f"\nKết quả Sub-Component 6: {4 - failed}/4 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Sub-Component 6: Strategic Metadata Discovery Tools Standalone"
    )
    parser.add_argument(
        "-t",
        "--table",
        type=str,
        default=None,
        help="Tên bảng muốn lấy mẫu dữ liệu cột (ví dụ 'customer', 'orders').",
    )
    parser.add_argument(
        "-c",
        "--column",
        type=str,
        default=None,
        help="Tên cột muốn lấy danh mục giá trị (ví dụ 'c_mktsegment', 'l_shipmode').",
    )
    args = parser.parse_args()

    if args.question or (args.table and args.column):
        test_custom_tool_query(
            query=args.question or "",
            table=args.table,
            column=args.column,
            verbose=args.verbose,
        )
    elif args.interactive:
        run_interactive_loop(
            "Metadata Tools (Nhập từ khóa bảng/chỉ số)",
            lambda q: test_custom_tool_query(query=q, verbose=args.verbose),
        )
    else:
        sys.exit(run_automated_suite(verbose=args.verbose))
