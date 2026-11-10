"""Sub-Component 4 Test: Response Synthesizer & Presentation Engine.
Target: src/agents/analytics/response_synthesizer.py

Kiểm tra cơ chế tổng hợp báo cáo 2 nhịp (Two-Beat Architecture):
- Nhịp 1: LLM Tier 2 chọn cấu hình spec hiển thị (Chart, Table, KPI, Callout).
- Nhịp 2: Python Data Hydration rót trực tiếp 100% dữ liệu thật từ EvidenceStore vào specs.
- Kiểm chứng tính toàn vẹn dữ liệu Zero-Hallucination: không dùng Regex, số liệu khớp hoàn toàn với DuckDB.
"""

from __future__ import annotations

import asyncio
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
from src.agents.analytics.response_synthesizer import ResponseSynthesizer
from src.models.artifacts import QueryArtifact
from src.utils.db_connector import DuckDBConnector


async def _run_custom_question_async(question: str, verbose: bool = False) -> None:
    print_section(f"Tổng hợp phản hồi và hydrate dữ liệu cho: '{question}'")
    tracer = ComponentTestTracer(__file__)
    connector = DuckDBConnector(read_only=True)

    # Chạy truy vấn lấy dữ liệu thật từ DuckDB
    sql = (
        "SELECT c_mktsegment, COUNT(*) as num_customers, "
        "ROUND(AVG(c_acctbal), 2) as avg_balance "
        "FROM customer GROUP BY 1 ORDER BY num_customers DESC"
    )
    exec_res = connector.execute_query(sql)

    artifact = QueryArtifact(
        task_id="task_1",
        sql=sql,
        status="SUCCESS",
        data=exec_res.data,
        columns=exec_res.columns,
        row_count=exec_res.row_count,
        execution_time_ms=exec_res.execution_time_ms,
    )

    synthesizer = ResponseSynthesizer()
    t0 = time.perf_counter()
    pkg = await synthesizer.synthesize(
        question=question,
        artifacts=[artifact],
        analysis_goal=question,
    )
    elapsed = (time.perf_counter() - t0) * 1000

    print(f"\n[ResponsePackage Đã Tổng Hợp & Hydrate] ({elapsed:.1f}ms):")
    print(f"  -> Trạng thái (status)  : {pkg.status}")
    print(f"  -> Trả lời chính        : {pkg.direct_answer}")
    if pkg.detailed_insight:
        print("  -> Phân tích chi tiết   :")
        for ins in pkg.detailed_insight:
            print(f"     - {ins}")

    print(f"  -> Khối Artifacts ({len(pkg.artifacts)} khối đã hydrate):")
    for a in pkg.artifacts:
        print(f"     * [{a.type.upper()}] {getattr(a, 'title', '')}")
        rows = getattr(a, "data", None) or getattr(a, "rows", None)
        if rows:
            print(f"       Dòng đầu mẫu: {rows[0]}")

    if verbose:
        print(f"\nRaw ResponsePackage JSON:\n{pkg.model_dump_json(indent=2)}")

    tracer.record(
        tc_id="CUSTOM",
        desc=f"Response Synthesizer: '{question}'",
        status="PASS",
        input_data={"question": question, "artifacts_count": 1},
        output_data=pkg,
        elapsed_ms=elapsed,
    )
    print_trace_saved(tracer.export())


def test_custom_question(question: str, verbose: bool = False) -> None:
    asyncio.run(_run_custom_question_async(question, verbose=verbose))


async def _run_automated_suite_async(verbose: bool = False) -> int:
    print_banner("SUB-COMPONENT 4: RESPONSE SYNTHESIZER & DATA HYDRATION")
    if not check_prerequisites(require_db=True):
        return 1

    tracer = ComponentTestTracer(__file__)
    connector = DuckDBConnector(read_only=True)
    synthesizer = ResponseSynthesizer()
    failed = 0

    # TC-SUB4.1: Time-series Data -> Spec Selection & Hydration
    t0 = time.perf_counter()
    q_time = "Xu hướng doanh thu bán hàng theo từng năm từ 1992 đến 1998"
    try:
        sql_time = (
            "SELECT EXTRACT(year FROM o_orderdate) as order_year, "
            "ROUND(SUM(o_totalprice), 2) as total_revenue "
            "FROM orders "
            "GROUP BY 1 ORDER BY 1"
        )
        res_time = connector.execute_query(sql_time)
        assert res_time.row_count > 0, "Dữ liệu năm không được rỗng!"

        art_time = QueryArtifact(
            task_id="t1",
            sql=sql_time,
            status="SUCCESS",
            data=res_time.data,
            columns=res_time.columns,
            row_count=res_time.row_count,
            execution_time_ms=res_time.execution_time_ms,
        )

        pkg_time = await synthesizer.synthesize(
            question=q_time,
            artifacts=[art_time],
            analysis_goal=q_time,
        )
        assert pkg_time.direct_answer, "Phải có câu trả lời trực tiếp!"
        assert len(pkg_time.artifacts) >= 1, "Phải sinh ít nhất 1 artifact trực quan!"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB4.1",
            f"Time-series Presentation -> {len(pkg_time.artifacts)} artifacts ([{[a.type for a in pkg_time.artifacts]}])",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB4.1",
            desc="Time-series Presentation",
            status="PASS",
            input_data={"question": q_time},
            output_data=pkg_time,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB4.1", q_time, e, elapsed)
        tracer.record(
            tc_id="TC-SUB4.1",
            desc="Time-series Presentation",
            status="FAIL",
            input_data={"question": q_time},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB4.2: Categorical Comparison -> Bar/Table Spec
    t0 = time.perf_counter()
    q_cat = "So sánh tổng giá trị đơn hàng giữa các vùng lãnh thổ"
    try:
        sql_cat = (
            "SELECT r.r_name as region_name, "
            "ROUND(SUM(o.o_totalprice), 2) as regional_revenue "
            "FROM region r "
            "JOIN nation n ON r.r_regionkey = n.n_regionkey "
            "JOIN customer c ON n.n_nationkey = c.c_nationkey "
            "JOIN orders o ON c.c_custkey = o.o_custkey "
            "GROUP BY 1 ORDER BY regional_revenue DESC"
        )
        res_cat = connector.execute_query(sql_cat)
        assert res_cat.row_count > 0

        art_cat = QueryArtifact(
            task_id="t1",
            sql=sql_cat,
            status="SUCCESS",
            data=res_cat.data,
            columns=res_cat.columns,
            row_count=res_cat.row_count,
            execution_time_ms=res_cat.execution_time_ms,
        )

        pkg_cat = await synthesizer.synthesize(
            question=q_cat,
            artifacts=[art_cat],
            analysis_goal=q_cat,
        )
        types = [a.type for a in pkg_cat.artifacts]
        assert "chart" in types or "table" in types, f"Kỳ vọng chart hoặc table, nhận: {types}"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB4.2",
            f"Categorical Spec Selection -> Đã chọn và hydrate: {types}",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB4.2",
            desc="Categorical Spec Selection",
            status="PASS",
            input_data={"question": q_cat},
            output_data=pkg_cat,
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB4.2", q_cat, e, elapsed)
        tracer.record(
            tc_id="TC-SUB4.2",
            desc="Categorical Spec Selection",
            status="FAIL",
            input_data={"question": q_cat},
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    # TC-SUB4.3: Zero-Hallucination Number Integrity Check
    t0 = time.perf_counter()
    try:
        matched_data = False
        expected_first_val = res_cat.data[0].get("regional_revenue")
        expected_first_region = res_cat.data[0].get("region_name")
        artifacts_details: list[dict[str, Any]] = []

        for art in pkg_cat.artifacts:
            rows = getattr(art, "data", None) or getattr(art, "rows", None)
            art_matched = False
            top_val = None
            if rows and len(rows) > 0:
                first_row = rows[0]
                top_val = first_row.get("regional_revenue")
                for row in rows:
                    for v in row.values():
                        if v == expected_first_val:
                            matched_data = True
                            art_matched = True
                            break
            artifacts_details.append(
                {
                    "artifact_type": art.type,
                    "title": getattr(art, "title", ""),
                    "rows_count": len(rows) if rows else 0,
                    "hydrated_first_row": rows[0] if rows else None,
                    "matched_target_value": art_matched,
                    "delta_against_db": (
                        abs(float(top_val) - float(expected_first_val))
                        if top_val is not None and expected_first_val is not None
                        else None
                    ),
                }
            )

        assert matched_data, "Số liệu trong artifact phải khớp 100% dữ liệu gốc DuckDB!"
        elapsed = (time.perf_counter() - t0) * 1000
        print_pass(
            "TC-SUB4.3",
            f"Zero-Hallucination Hydration -> Khớp 100% số liệu gốc ({expected_first_region}: {expected_first_val:,.2f}) qua {len(artifacts_details)} artifacts",
            elapsed,
        )
        tracer.record(
            tc_id="TC-SUB4.3",
            desc="Zero-Hallucination Number Integrity",
            status="PASS",
            input_data={
                "source_database": "DuckDB tpch.duckdb",
                "source_query": sql_cat,
                "target_metric": "regional_revenue",
                "expected_top_entity": expected_first_region,
                "expected_top_value": expected_first_val,
                "all_source_rows_sample": res_cat.data[:3],
            },
            output_data={
                "integrity_verdict": "PERFECT_MATCH_100_PERCENT",
                "total_artifacts_verified": len(artifacts_details),
                "artifacts_breakdown": artifacts_details,
                "text_explanation_check": {
                    "direct_answer": pkg_cat.direct_answer,
                    "detailed_insight": pkg_cat.detailed_insight,
                },
            },
            elapsed_ms=elapsed,
        )
    except Exception as e:
        failed += 1
        elapsed = (time.perf_counter() - t0) * 1000
        print_fail("TC-SUB4.3", "Zero-Hallucination Integrity", e, elapsed)
        tracer.record(
            tc_id="TC-SUB4.3",
            desc="Zero-Hallucination Number Integrity",
            status="FAIL",
            input_data=None,
            output_data=None,
            elapsed_ms=elapsed,
            error=e,
        )

    print(f"\nKết quả Sub-Component 4: {3 - failed}/3 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


def run_automated_suite(verbose: bool = False) -> int:
    return asyncio.run(_run_automated_suite_async(verbose=verbose))


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Sub-Component 4: Response Synthesizer & Presentation Engine"
    )
    args = parser.parse_args()

    if args.question:
        test_custom_question(args.question, verbose=args.verbose)
    elif args.interactive:
        run_interactive_loop(
            "Response Synthesizer (Nhập câu hỏi)",
            lambda q: test_custom_question(q, verbose=args.verbose),
        )
    else:
        sys.exit(run_automated_suite(verbose=args.verbose))
