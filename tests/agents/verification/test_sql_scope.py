"""Gate 4 sql scope regressions."""

from __future__ import annotations

from tests.agents.verification._support import *


def test_pre_execution_accepts_equivalences_and_complex_unverifiable() -> None:
    res = _resolve_scope(
        "So sánh doanh thu thuần Q2/1995 với Q1/1995 theo phân khúc khách hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-04-01", end_exclusive="1995-07-01", grain="quarter"),
            baseline=BaselineDraft(kind="explicit", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
            dimensions=["customer_segment"],
        ),
    )
    assert res.context is not None

    # Equivalent 1: SUM(CASE WHEN...) + aliases
    sql_case = """
    SELECT c.c_mktsegment AS seg,
           SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01'
                    THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS q1_net_revenue,
           SUM(CASE WHEN o.o_orderdate >= DATE '1995-04-01' AND o.o_orderdate < DATE '1995-07-01'
                    THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS q2_net_revenue
    FROM lineitem l
    JOIN orders o ON l.l_orderkey = o.o_orderkey
    JOIN customer c ON o.o_custkey = c.c_custkey
    GROUP BY c.c_mktsegment
    """
    ver_case = verify_sql_pre_execution(sql_case, res.context)
    assert ver_case.is_accepted and ver_case.proof_level in {"proven_match", "equivalent_match"}

    # Equivalent 2: DuckDB FILTER (WHERE ...) + CTE
    sql_filter = """
    WITH base AS (
      SELECT c.c_mktsegment, o.o_orderdate, l.l_extendedprice * (1 - l.l_discount) AS line_net
      FROM lineitem l
      JOIN orders o ON l.l_orderkey = o.o_orderkey
      JOIN customer c ON o.o_custkey = c.c_custkey
    )
    SELECT c_mktsegment,
           SUM(line_net) FILTER (WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-04-01') AS q1_net_revenue,
           SUM(line_net) FILTER (WHERE o_orderdate >= DATE '1995-04-01' AND o.o_orderdate < DATE '1995-07-01') AS q2_net_revenue
    FROM base
    GROUP BY c_mktsegment
    """
    ver_filter = verify_sql_pre_execution(sql_filter, res.context)
    assert ver_filter.is_accepted and ver_filter.proof_level == "equivalent_match"

    # Equivalent 3: full-precision rate + complex window SQL remains unverifiable.
    rate_res = _resolve_scope(
        "Tỷ lệ giao trễ năm 1995 theo nhà cung cấp >= 100 dòng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["supplier"],
            sample_floor=SampleFloorDraft(metric_or_column="line_count", operator="gte", min_count=100),
            sort=SortDraft(by="late_delivery_rate", direction="desc"),
        ),
    )
    assert rate_res.context is not None
    sql_window = """
    SELECT s.s_suppkey AS supplier_id,
           s.s_name AS supplier_name,
           COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) AS late_lines,
           COUNT(*) AS total_lines,
           COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct,
           RANK() OVER (ORDER BY COUNT(*) DESC) AS vol_rank
    FROM lineitem l
    JOIN supplier s ON l.l_suppkey = s.s_suppkey
    WHERE l.l_receiptdate >= DATE '1995-01-01' AND l.l_receiptdate < DATE '1996-01-01'
    GROUP BY s.s_suppkey, s.s_name
    HAVING COUNT(*) >= 100
    ORDER BY (CAST(COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) AS DOUBLE) / NULLIF(COUNT(*), 0)) DESC, s.s_name ASC
    """
    ver_win = verify_sql_pre_execution(sql_window, rate_res.context)
    assert ver_win.is_accepted is True
    assert ver_win.proof_level == "unverifiable"  # complex window accepted cleanly, not pre-rejected!
    assert ver_win.column_unit_overrides.get("late_rate_pct") == "percent"

def test_pre_execution_catches_proven_contradictions_and_preserves_security_pass_through() -> None:
    rev_res = _resolve_scope(
        "Doanh thu thuần khu vực khách hàng Q1/1995 lọc BUILDING",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
            dimensions=["customer_region"],
            filters=[FilterDraft(column="customer_segment", operator="eq", value="BUILDING")],
            sort=SortDraft(by="net_revenue", direction="desc"),
        ),
    )
    assert rev_res.context is not None

    # Wrong metric (includes tax), wrong geo (s_nationkey), wrong date_role (l_shipdate), missing filter, unrequested LIMIT
    bad_sql = """
    SELECT r.r_name, SUM(l.l_extendedprice * (1 - l.l_discount) * (1 + l.l_tax)) AS rev
    FROM lineitem l
    JOIN supplier s ON l.l_suppkey = s.s_suppkey
    JOIN nation n ON s.s_nationkey = n.n_nationkey
    JOIN region r ON n.n_regionkey = r.r_regionkey
    WHERE l.l_shipdate >= DATE '1995-01-01' AND l.l_shipdate < DATE '1995-04-01'
    GROUP BY r.r_name
    ORDER BY rev ASC
    LIMIT 5
    """
    ver = verify_sql_pre_execution(bad_sql, rev_res.context)
    codes = {f.code for f in ver.findings}
    assert not ver.is_accepted
    assert {
        "WRONG_METRIC_FORMULA",
        "WRONG_GEOGRAPHY_LINEAGE",
        "WRONG_DATE_ROLE",
        "MISSING_SCOPE_FILTER",
        "WRONG_SORT_DIRECTION",
        "UNREQUESTED_SQL_LIMIT",
    }.issubset(codes)

    # Order count fanout, partsupp single-key join, mixed date OR, wrong period
    ord_res = _resolve_scope(
        "Số đơn hàng Q1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
        ),
    )
    assert ord_res.context is not None
    fanout_sql = """
    SELECT COUNT(*) AS cnt
    FROM orders o
    JOIN lineitem l ON o.o_orderkey = l.l_orderkey
    JOIN partsupp ps ON l.l_partkey = ps.ps_partkey
    WHERE (o.o_orderdate >= DATE '1995-01-01' OR l.l_shipdate < DATE '1995-03-31')
      AND o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-03-01'
    """
    ver_fan = verify_sql_pre_execution(fanout_sql, ord_res.context)
    fcodes = {f.code for f in ver_fan.findings}
    assert not ver_fan.is_accepted
    assert {
        "GRAIN_FANOUT_ORDER_COUNT",
        "PARTSUPP_MISSING_COMPOSITE_JOIN",
        "MIXED_DATE_ROLE_OR",
        "WRONG_PERIOD_BOUNDS",
    }.issubset(fcodes)

    # Rate checks: rounded sort, COALESCE(..., 0), wrong sample floor
    rate_res = _resolve_scope(
        "Tỷ lệ giao trễ năm 1995 theo nhà cung cấp >= 100 dòng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["supplier"],
            sample_floor=SampleFloorDraft(metric_or_column="line_count", operator="gte", min_count=100),
            sort=SortDraft(by="late_delivery_rate", direction="desc"),
        ),
    )
    assert rate_res.context is not None
    rounded_sort_sql = """
    SELECT s.s_suppkey, s.s_name,
           ROUND(COALESCE(COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0), 0), 2) AS late_rate_pct
    FROM lineitem l
    JOIN supplier s ON l.l_suppkey = s.s_suppkey
    WHERE l.l_receiptdate >= DATE '1995-01-01' AND l.l_receiptdate < DATE '1996-01-01'
    GROUP BY s.s_suppkey, s.s_name
    HAVING COUNT(*) >= 50
    ORDER BY late_rate_pct DESC
    """
    ver_rate = verify_sql_pre_execution(rounded_sort_sql, rate_res.context)
    rcodes = {f.code for f in ver_rate.findings}
    assert not ver_rate.is_accepted
    assert {"COALESCED_ZERO_RATIO", "WRONG_SAMPLE_FLOOR", "RANKING_ROUNDED_EXPRESSION"}.issubset(rcodes)

    # PII & DDL/DML are NOT intercepted into semantic retries -> let Control Pipeline fail closed at 0 retries
    assert verify_sql_pre_execution("SELECT c_phone FROM customer", rev_res.context).is_accepted is True
    assert verify_sql_pre_execution("DROP TABLE orders", rev_res.context).is_accepted is True

def test_post_execution_precision_lineage_selectors_and_legacy_float() -> None:
    ctx_res = _resolve_scope(
        "Tỷ lệ giao trễ năm 1995 theo nhà cung cấp >= 100 dòng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["supplier"],
            sample_floor=SampleFloorDraft(metric_or_column="line_count", operator="gte", min_count=100),
            sort=SortDraft(by="late_delivery_rate", direction="desc"),
        ),
    )
    assert ctx_res.context is not None
    sql = """
    SELECT s.s_suppkey AS supplier_id, s.s_name AS supplier_name,
           COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) AS late_lines,
           COUNT(*) AS total_lines,
           CAST(COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) AS DOUBLE) / NULLIF(COUNT(*), 0) AS late_rate
    FROM lineitem l JOIN supplier s ON l.l_suppkey = s.s_suppkey
    WHERE l.l_receiptdate >= DATE '1995-01-01' AND l.l_receiptdate < DATE '1996-01-01'
    GROUP BY s.s_suppkey, s.s_name
    HAVING COUNT(*) >= 100
    ORDER BY late_rate DESC, s.s_name ASC
    """
    budget = create_query_budget(session_id="s1", turn_id="t1", owner_user_id="u1")
    att = _complete_budget_attempt(budget, task_id="task_1", plan_id="p1", sql=sql)

    # Shuffled columns, tied top rows, zero denominator row, preview vs 20 rows
    rows = [
        {"late_rate": 0.4, "supplier_name": "SupA", "total_lines": 150, "supplier_id": 1, "late_lines": 60},
        {"late_rate": 0.4, "supplier_name": "SupB", "total_lines": 150, "supplier_id": 2, "late_lines": 60},
        {"late_rate": None, "supplier_name": "SupZero", "total_lines": 0, "supplier_id": 3, "late_lines": 0},
    ]
    art = QueryArtifact(
        task_id="task_1",
        attempt_id=att.attempt_id,
        sql=sql,
        status="SUCCESS",
        columns=["late_rate", "supplier_name", "total_lines", "supplier_id", "late_lines"],
        data=rows,
        row_count=len(rows),
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={
            "late_rate": {"type": "double", "unit": "ratio"},
            "late_lines": {"type": "integer"},
            "total_lines": {"type": "integer"},
            "supplier_id": {"type": "integer"},
            "supplier_name": {"type": "string"},
        },
    )
    ver, _, _ = verify_post_execution_sync(
        [art],
        analysis_context=ctx_res.context,
        query_budget=budget,
        require_attempt_lineage=True,
    )
    assert any(f.is_tied_rank and f.rank == 1 for f in ver.facts if f.numeric_type == "ratio_percent")
    undef = next(f for f in ver.facts if f.is_undefined)
    assert undef.undefined_reason == "zero_denominator"
    assert undef.canonical_value is None
    assert "SAMPLE_FLOOR_VIOLATED" in {f.code for f in ver.findings}  # total_lines=0 < 100 caught!

    # Forged / non-completed attempt_id -> lineage_valid=False
    bad_art = art.model_copy(update={"attempt_id": "forged_attempt_id"})
    bad_ver, _, _ = verify_post_execution_sync(
        [bad_art],
        analysis_context=ctx_res.context,
        query_budget=budget,
        require_attempt_lineage=True,
    )
    assert bad_ver.artifact_lineage[0].lineage_valid is False
    assert bad_ver.facts == []

    # Legacy float payload on money column -> is_legacy_untyped=True (never backfilled to verified)
    money_res = _resolve_scope(
        "Doanh thu thuần Q1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
        ),
    )
    assert money_res.context is not None
    legacy_art = QueryArtifact(
        task_id="task_1",
        sql="SELECT SUM(l_extendedprice * (1 - l_discount)) AS net_revenue FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01'",
        status="SUCCESS",
        columns=["net_revenue"],
        data=[{"net_revenue": 12345.67}],
        row_count=1,
    )
    leg_ver, _, _ = verify_post_execution_sync([legacy_art], analysis_context=money_res.context)
    assert leg_ver.artifact_lineage[0].is_legacy_untyped is True
    assert all(f.verdict == "unverifiable" for f in leg_ver.facts)

    # Row/col shuffle invariance & selector safety
    f_one, err_none = select_verified_fact(ver.facts, metric_or_measure="late_delivery_rate", selector={"name": "SupA"})
    assert f_one is not None and err_none is None
    f_miss, err_miss = select_verified_fact(ver.facts, metric_or_measure="late_delivery_rate", selector={"name": "Missing"})
    assert f_miss is None and err_miss == "selector_no_match"
    f_dup, err_dup = select_verified_fact(ver.facts, metric_or_measure="late_delivery_rate")
    assert f_dup is None and err_dup == "selector_ambiguous_duplicate"

@pytest.mark.asyncio
async def test_codex_g4_r02_unverifiable_sql_never_promoted_to_verified_or_completed() -> None:
    conn = _setup_duckdb_tpch_mini()
    ctx_res = _resolve_scope(
        "Doanh thu thuần năm 1995 theo phân khúc khách hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["customer_segment"],
        ),
    )
    assert ctx_res.context is not None

    # Window / QUALIFY / UNION SQL -> accepted pre-exec as `unverifiable` (never proven_match, never rejected)
    qualify_sql = (
        "SELECT c.c_mktsegment AS segment, "
        "SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
        "GROUP BY c.c_mktsegment "
        "QUALIFY ROW_NUMBER() OVER (ORDER BY SUM(l.l_extendedprice * (1 - l.l_discount)) DESC) >= 1"
    )
    budget = create_query_budget(session_id="s_r02", turn_id="t_r02", owner_user_id="u_r02")
    att = _complete_budget_attempt(budget, task_id="task_1", plan_id="p_r02", sql=qualify_sql)
    art = _run_duckdb_artifact(conn, qualify_sql, task_id="task_1", attempt_id=att.attempt_id)
    assert art.row_count > 0

    ver, _, _ = await verify_post_execution(
        [art],
        analysis_context=ctx_res.context,
        query_budget=budget,
        require_attempt_lineage=True,
    )
    assert "SQL_SEMANTICS_UNVERIFIABLE" in {f.code for f in ver.findings}
    assert ver.facts and all(f.verdict == "unverifiable" for f in ver.facts)

    fallback_package = ResponsePackage(
        session_id="s_r02",
        status="PARTIAL",
        direct_answer="Đã hoàn thành truy vấn dữ liệu cho câu hỏi phân tích này.",
        detailed_insight=[],
    )
    reconciled_package, narrative_ver = validate_and_reconcile_narrative(
        fallback_package,
        ver,
        ctx_res.context,
        artifacts=[art],
    )
    assert "Số liệu tham chiếu chưa xác minh đầy đủ" in reconciled_package.direct_answer
    assert "Số liệu đã đối soát" not in reconciled_package.direct_answer
    assert "Xếp hạng chính xác theo dữ liệu" not in reconciled_package.direct_answer
    assert all(f.verdict == "unverifiable" for f in narrative_ver.facts)

    st, rt, ver = evaluate_completion(
        analysis_context=ctx_res.context,
        verification=ver,
        artifacts=[art],
        finalize_next_checks=True,
    )
    assert st == "PARTIAL" and rt == "partial"
    assert ver.overall_verdict == "unverifiable"

    # Empty QUALIFY result must NOT auto-pass as no_data_valid -> COMPLETED
    empty_qualify_sql = qualify_sql.replace(">= 1", "> 999")
    att2 = _complete_budget_attempt(budget, task_id="task_2", plan_id="p_r02", sql=empty_qualify_sql)
    art_empty = _run_duckdb_artifact(conn, empty_qualify_sql, task_id="task_2", attempt_id=att2.attempt_id)
    assert art_empty.row_count == 0
    ver_e, _, _ = await verify_post_execution(
        [art_empty],
        analysis_context=ctx_res.context,
        query_budget=budget,
        require_attempt_lineage=True,
    )
    st_e, rt_e, ver_e = evaluate_completion(
        analysis_context=ctx_res.context,
        verification=ver_e,
        artifacts=[art_empty],
        finalize_next_checks=True,
    )
    assert not ver_e.no_data_valid
    assert st_e == "PARTIAL" and rt_e == "partial"

@pytest.mark.asyncio
async def test_codex_g4_r2_01_metric_equivalence_linear_sum_subset_rate_else_zero_and_values_cte() -> None:
    """Reject SUM(X)-SUM(X), arbitrary CASE/FILTER subsets, and COUNT(CASE...ELSE 0), including over VALUES CTEs."""
    import duckdb

    raw_conn = duckdb.connect(":memory:")
    rev_ctx = _resolve_scope(
        "Doanh thu thuần năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
        ),
    ).context
    assert rev_ctx is not None

    values_cte = (
        "WITH lineitem(l_orderkey, l_partkey, l_suppkey, l_linenumber, l_extendedprice, l_discount, l_tax, l_returnflag, l_shipdate, l_commitdate, l_receiptdate) AS ("
        "VALUES "
        "(1, 10, 100, 1, 100.00::DECIMAL(12,2), 0.10::DECIMAL(12,2), 0.05::DECIMAL(12,2), 'N', DATE '1995-01-10', DATE '1995-01-15', DATE '1995-01-14'), "
        "(2, 11, 101, 1, 200.00::DECIMAL(12,2), 0.20::DECIMAL(12,2), 0.05::DECIMAL(12,2), 'R', DATE '1995-02-10', DATE '1995-02-12', DATE '1995-02-20')"
        "), "
        "orders(o_orderkey, o_custkey, o_orderdate, o_totalprice) AS ("
        "VALUES "
        "(1, 10, DATE '1995-01-05', 90.00::DECIMAL(12,2)), "
        "(2, 11, DATE '1995-02-05', 160.00::DECIMAL(12,2))"
        ") "
    )

    # 1. Self-canceling SUM(X) - SUM(X) bound to net_revenue -> WRONG_METRIC_FORMULA + PARTIAL end-to-end
    zero_sub_sql = (
        values_cte
        + "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) - SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01'"
    )
    pre_zero = verify_sql_pre_execution(zero_sub_sql, rev_ctx)
    assert not pre_zero.is_accepted and pre_zero.proof_level == "proven_contradiction"
    assert "WRONG_METRIC_FORMULA" in {f.code for f in pre_zero.findings}

    budget = create_query_budget(session_id="s_r2_01", turn_id="t_r2_01", owner_user_id="u_r2")
    att1 = _complete_budget_attempt(budget, task_id="task_1", plan_id="p_r2_01", sql=zero_sub_sql)
    art1 = _run_duckdb_artifact(raw_conn, zero_sub_sql, task_id="task_1", attempt_id=att1.attempt_id)
    ver1, _, _ = await verify_post_execution(
        [art1], analysis_context=rev_ctx, query_budget=budget, require_attempt_lineage=True
    )
    st1, rt1, ver1 = evaluate_completion(
        analysis_context=rev_ctx, verification=ver1, artifacts=[art1], finalize_next_checks=True
    )
    assert st1 == "PARTIAL" and rt1 == "partial" and ver1.overall_verdict != "verified"

    # 2. Arbitrary CASE/FILTER row subsetting inside SUM -> WRONG_METRIC_FORMULA
    for bad_subset_sql in (
        values_cte
        + "SELECT SUM(CASE WHEN l.l_orderkey = 1 THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01'",
        values_cte
        + "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) FILTER (WHERE l.l_orderkey = 1) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01'",
    ):
        pre_sub = verify_sql_pre_execution(bad_subset_sql, rev_ctx)
        assert not pre_sub.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in pre_sub.findings}

    # 3. Valid linear combination SUM(A) - SUM(A*d) over VALUES CTE -> equivalent_match + COMPLETED
    dist_sql = (
        values_cte
        + "SELECT SUM(l.l_extendedprice) - SUM(l.l_extendedprice * l.l_discount) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01'"
    )
    pre_dist = verify_sql_pre_execution(dist_sql, rev_ctx)
    assert pre_dist.is_accepted and pre_dist.proof_level == "equivalent_match"
    assert pre_dist.column_metric_bindings.get("net_revenue") == "net_revenue"

    # 4. Rate COUNT(CASE WHEN cond THEN 1 ELSE 0 END) counts 0 as non-NULL (100% bug) -> WRONG_METRIC_FORMULA
    late_ctx = _resolve_scope(
        "Tỷ lệ giao hàng trễ năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            date_role="ship_date",
        ),
    ).context
    assert late_ctx is not None
    else_zero_rate_sql = (
        values_cte
        + "SELECT COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0) AS late_delivery_rate "
        "FROM lineitem WHERE l_shipdate >= DATE '1995-01-01' AND l_shipdate < DATE '1996-01-01'"
    )
    pre_ez = verify_sql_pre_execution(else_zero_rate_sql, late_ctx)
    assert not pre_ez.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in pre_ez.findings}

    att_r = _complete_budget_attempt(budget, task_id="task_2", plan_id="p_r2_01", sql=else_zero_rate_sql)
    art_r = _run_duckdb_artifact(raw_conn, else_zero_rate_sql, task_id="task_2", attempt_id=att_r.attempt_id)
    ver_r, _, _ = await verify_post_execution(
        [art_r], analysis_context=late_ctx, query_budget=budget, require_attempt_lineage=True
    )
    st_r, rt_r, _ = evaluate_completion(
        analysis_context=late_ctx, verification=ver_r, artifacts=[art_r], finalize_next_checks=True
    )
    assert st_r == "PARTIAL" and rt_r == "partial"

    # Genuine equivalent rate SQL: COUNT(CASE ... THEN 1 END) and SUM(CASE ... THEN 1 ELSE 0 END)
    for ok_rate_sql in (
        values_cte
        + "SELECT COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS late_delivery_rate "
        "FROM lineitem WHERE l_shipdate >= DATE '1995-01-01' AND l_shipdate < DATE '1996-01-01'",
        values_cte
        + "SELECT SUM(CASE WHEN l_receiptdate > l_commitdate THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0) AS late_delivery_rate "
        "FROM lineitem WHERE l_shipdate >= DATE '1995-01-01' AND l_shipdate < DATE '1996-01-01'",
    ):
        assert raw_conn.execute(ok_rate_sql).fetchone() is not None
        ok_pre = verify_sql_pre_execution(ok_rate_sql, late_ctx)
        assert ok_pre.is_accepted and ok_pre.proof_level in {"proven_match", "equivalent_match"}

@pytest.mark.asyncio
async def test_codex_g4_r2_02_unbound_projection_date_bypass_negated_filters_and_invalid_join_keys() -> None:
    """Reject unbound auxiliary CASE date projections, NOT(period/filter), ON TRUE/1=1, and invalid FK=PK joins."""
    conn = _setup_duckdb_tpch_mini()
    ctx_scope = _resolve_scope(
        "Doanh thu thuần Q1/1995 cho phân khúc AUTOMOBILE",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
            filters=[FilterDraft(column="c_mktsegment", operator="eq", value="AUTOMOBILE")],
        ),
    ).context
    assert ctx_scope is not None

    # 1. Unbound auxiliary COUNT(CASE WHEN Q1 ...) AS cnt must NOT satisfy period for unfiltered SUM(...) AS net_revenue
    aux_bypass_sql = (
        "SELECT COUNT(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01' THEN 1 END) AS cnt, "
        "SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE c.c_mktsegment = 'AUTOMOBILE'"
    )
    pre_aux = verify_sql_pre_execution(aux_bypass_sql, ctx_scope)
    assert not pre_aux.is_accepted and "MISSING_PERIOD_FILTER" in {f.code for f in pre_aux.findings}

    budget = create_query_budget(session_id="s_r2_02", turn_id="t_r2_02", owner_user_id="u_r2")
    att_a = _complete_budget_attempt(budget, task_id="task_1", plan_id="p_r2_02", sql=aux_bypass_sql)
    art_a = _run_duckdb_artifact(conn, aux_bypass_sql, task_id="task_1", attempt_id=att_a.attempt_id)
    ver_a, _, _ = await verify_post_execution(
        [art_a], analysis_context=ctx_scope, query_budget=budget, require_attempt_lineage=True
    )
    st_a, _, ver_a = evaluate_completion(
        analysis_context=ctx_scope, verification=ver_a, artifacts=[art_a], finalize_next_checks=True
    )
    assert st_a == "PARTIAL" and ver_a.overall_verdict != "verified"

    # 2. Negated period NOT(o_orderdate >= ... AND o_orderdate < ...) -> WRONG_PERIOD_BOUNDS (never unproven/accepted)
    neg_period_sql = (
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE NOT (o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01') "
        "AND c.c_mktsegment = 'AUTOMOBILE'"
    )
    pre_np = verify_sql_pre_execution(neg_period_sql, ctx_scope)
    assert not pre_np.is_accepted and "WRONG_PERIOD_BOUNDS" in {f.code for f in pre_np.findings}

    # 3. Negated scope filter NOT(c_mktsegment = 'AUTOMOBILE') -> WRONG_SCOPE_FILTER
    neg_filter_sql = (
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01' "
        "AND NOT (c.c_mktsegment = 'AUTOMOBILE')"
    )
    pre_nf = verify_sql_pre_execution(neg_filter_sql, ctx_scope)
    assert not pre_nf.is_accepted and "WRONG_SCOPE_FILTER" in {f.code for f in pre_nf.findings}

    # 4. Invalid TPC-H FK=PK join keys (`o_orderkey = c_custkey`, `l_linenumber = o_orderkey`) -> INVALID_JOIN_KEY
    for bad_join_sql in (
        (
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN customer c ON o.o_orderkey = c.c_custkey "
            "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01' "
            "AND c.c_mktsegment = 'AUTOMOBILE'"
        ),
        (
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l JOIN orders o ON l.l_linenumber = o.o_orderkey "
            "JOIN customer c ON o.o_custkey = c.c_custkey "
            "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01' "
            "AND c.c_mktsegment = 'AUTOMOBILE'"
        ),
    ):
        pre_j = verify_sql_pre_execution(bad_join_sql, ctx_scope)
        assert not pre_j.is_accepted and "INVALID_JOIN_KEY" in {f.code for f in pre_j.findings}

    # 5. ON TRUE / ON 1=1 tautological join -> UNBOUNDED_CROSS_JOIN
    on_true_sql = (
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON TRUE "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01' "
        "AND c.c_mktsegment = 'AUTOMOBILE'"
    )
    pre_ot = verify_sql_pre_execution(on_true_sql, ctx_scope)
    assert not pre_ot.is_accepted and "UNBOUNDED_CROSS_JOIN" in {f.code for f in pre_ot.findings}

@pytest.mark.asyncio
async def test_codex_g4_r3_01_null_predicates_must_preserve_population_and_payload() -> None:
    """Reject IS NULL on required keys, keep IS NOT NULL on non-payload cols unverifiable, preserve NULL groups & payload guards."""
    conn = _setup_r3_duckdb_fixture()
    jan_ctx = _resolve_scope(
        "Doanh thu thuần tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert jan_ctx is not None
    budget = create_query_budget(session_id="s_r3_01", turn_id="t_r3_01", owner_user_id="u_r3")

    # 1. Exact Codex R3-01 repro: IS NULL on required join key l_orderkey returns 0 -> WRONG_METRIC_FORMULA + PARTIAL
    is_null_key_sql = (
        "SELECT SUM(CASE WHEN l.l_orderkey IS NULL "
        "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
    )
    pre_ink = verify_sql_pre_execution(is_null_key_sql, jan_ctx)
    assert not pre_ink.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in pre_ink.findings}
    att1 = _complete_budget_attempt(budget, task_id="task_1", plan_id="p_r3_01", sql=is_null_key_sql)
    art1 = _run_duckdb_artifact(conn, is_null_key_sql, task_id="task_1", attempt_id=att1.attempt_id)
    ver1, _, _ = await verify_post_execution(
        [art1], analysis_context=jan_ctx, query_budget=budget, require_attempt_lineage=True
    )
    st1, _, ver1 = evaluate_completion(analysis_context=jan_ctx, verification=ver1, artifacts=[art1], finalize_next_checks=True)
    assert st1 == "PARTIAL" and ver1.overall_verdict != "verified"

    # 2. Population-dropping dimension NULL guard (both inside CASE and in WHERE) drops NULL segment (90 vs 270) -> unverifiable/PARTIAL
    seg_ctx = _resolve_scope(
        "Doanh thu thuần tháng 1/1995 theo phân khúc khách hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
            dimensions=["customer_segment"],
        ),
    ).context
    assert seg_ctx is not None
    for seg_null_sql, tid in (
        (
            (
                "SELECT c.c_mktsegment AS segment, "
                "SUM(CASE WHEN c.c_mktsegment IS NOT NULL THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey JOIN customer c ON o.o_custkey = c.c_custkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' GROUP BY c.c_mktsegment"
            ),
            "task_2",
        ),
        (
            (
                "SELECT c.c_mktsegment AS segment, "
                "SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey JOIN customer c ON o.o_custkey = c.c_custkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
                "AND c.c_mktsegment IS NOT NULL GROUP BY c.c_mktsegment"
            ),
            "task_3",
        ),
    ):
        pre_sn = verify_sql_pre_execution(seg_null_sql, seg_ctx)
        assert pre_sn.is_accepted and pre_sn.proof_level == "unverifiable"
        att_s = _complete_budget_attempt(budget, task_id=tid, plan_id="p_r3_01", sql=seg_null_sql)
        art_s = _run_duckdb_artifact(conn, seg_null_sql, task_id=tid, attempt_id=att_s.attempt_id)
        ver_s, _, _ = await verify_post_execution(
            [art_s], analysis_context=seg_ctx, query_budget=budget, require_attempt_lineage=True
        )
        assert all(f.verdict == "unverifiable" for f in ver_s.facts)
        st_s, _, ver_s = evaluate_completion(analysis_context=seg_ctx, verification=ver_s, artifacts=[art_s], finalize_next_checks=True)
        assert st_s == "PARTIAL" and ver_s.overall_verdict == "unverifiable"

    # 3. Valid controls: plain GROUP BY preserving NULL group (total=270) AND payload-preserving null guard -> COMPLETED / verified
    ok_null_grp_sql = (
        "SELECT c.c_mktsegment AS segment, SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' GROUP BY c.c_mktsegment"
    )
    assert verify_sql_pre_execution(ok_null_grp_sql, seg_ctx).proof_level == "proven_match"

    for ok_payload_guard_sql, tid in (
        (
            (
                "SELECT SUM(CASE WHEN l.l_extendedprice IS NOT NULL "
                "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            "task_4",
        ),
        (
            (
                "SELECT SUM(CASE WHEN (l.l_extendedprice * (1 - l.l_discount)) IS NULL "
                "THEN 0 ELSE l.l_extendedprice * (1 - l.l_discount) END) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            "task_5",
        ),
    ):
        ok_pre = verify_sql_pre_execution(ok_payload_guard_sql, jan_ctx)
        assert ok_pre.is_accepted and ok_pre.proof_level == "equivalent_match"
        att_ok = _complete_budget_attempt(budget, task_id=tid, plan_id="p_r3_01", sql=ok_payload_guard_sql)
        art_ok = _run_duckdb_artifact(conn, ok_payload_guard_sql, task_id=tid, attempt_id=att_ok.attempt_id)
        assert art_ok.data[0]["net_revenue"] == "270.0000"
        ver_ok, _, _ = await verify_post_execution(
            [art_ok], analysis_context=jan_ctx, query_budget=budget, require_attempt_lineage=True
        )
        st_ok, rt_ok, ver_ok = evaluate_completion(analysis_context=jan_ctx, verification=ver_ok, artifacts=[art_ok], finalize_next_checks=True)
        assert st_ok == "COMPLETED" and rt_ok == "answer" and ver_ok.overall_verdict == "verified"

@pytest.mark.asyncio
async def test_codex_g4_r3_02_outer_join_optional_side_filters_do_not_prove_preserved_measure_scope() -> None:
    """Reject LEFT/RIGHT/FULL JOIN where period filter only restricts the optional null-supplying side."""
    conn = _setup_r3_duckdb_fixture()
    jan_ctx = _resolve_scope(
        "Doanh thu thuần tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert jan_ctx is not None
    budget = create_query_budget(session_id="s_r3_02", turn_id="t_r3_02", owner_user_id="u_r3")

    # 1. Exact Codex R3-02 repro: LEFT JOIN filtered CTE leaks Feb rows (540 vs 270) -> must reject + PARTIAL
    left_cte_sql = (
        "WITH january_orders AS ("
        "SELECT * FROM orders "
        "WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-02-01'"
        ") "
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l "
        "LEFT JOIN january_orders o ON l.l_orderkey = o.o_orderkey"
    )
    pre_left = verify_sql_pre_execution(left_cte_sql, jan_ctx)
    assert not pre_left.is_accepted and "MISSING_PERIOD_FILTER" in {f.code for f in pre_left.findings}
    att1 = _complete_budget_attempt(budget, task_id="task_1", plan_id="p_r3_02", sql=left_cte_sql)
    art1 = _run_duckdb_artifact(conn, left_cte_sql, task_id="task_1", attempt_id=att1.attempt_id)
    assert art1.data[0]["net_revenue"] == "540.0000"
    ver1, _, _ = await verify_post_execution(
        [art1], analysis_context=jan_ctx, query_budget=budget, require_attempt_lineage=True
    )
    st1, _, ver1 = evaluate_completion(analysis_context=jan_ctx, verification=ver1, artifacts=[art1], finalize_next_checks=True)
    assert st1 == "PARTIAL" and ver1.overall_verdict != "verified"

    # 2. Variants: LEFT JOIN ON date, RIGHT JOIN (making filtered left side optional!), FULL OUTER JOIN, COALESCE WHERE
    for bad_outer_sql in (
        (
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l LEFT JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "AND o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
        ),
        (
            "WITH january_orders AS (SELECT * FROM orders WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-02-01') "
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM january_orders o RIGHT JOIN lineitem l ON l.l_orderkey = o.o_orderkey"
        ),
        (
            "WITH january_orders AS (SELECT * FROM orders WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-02-01') "
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l FULL OUTER JOIN january_orders o ON l.l_orderkey = o.o_orderkey"
        ),
        (
            "WITH january_orders AS (SELECT * FROM orders WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-02-01') "
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l LEFT JOIN january_orders o ON l.l_orderkey = o.o_orderkey "
            "WHERE COALESCE(o.o_orderdate, DATE '1995-01-15') >= DATE '1995-01-01' "
            "AND COALESCE(o.o_orderdate, DATE '1995-01-15') < DATE '1995-02-01'"
        ),
    ):
        assert conn.execute(bad_outer_sql).fetchone() is not None
        pre_bo = verify_sql_pre_execution(bad_outer_sql, jan_ctx)
        assert not pre_bo.is_accepted

    # 3. Valid controls: filtered INNER JOIN CTE, filtered INNER JOIN ON, and NULL-rejecting outer WHERE on LEFT JOIN
    for ok_sql, tid in (
        (
            (
                "WITH january_orders AS (SELECT * FROM orders WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-02-01') "
                "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
                "FROM lineitem l INNER JOIN january_orders o ON l.l_orderkey = o.o_orderkey"
            ),
            "task_2",
        ),
        (
            (
                "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
                "FROM lineitem l INNER JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "AND o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            "task_3",
        ),
        (
            (
                "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
                "FROM lineitem l LEFT JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            "task_4",
        ),
    ):
        pre_ok = verify_sql_pre_execution(ok_sql, jan_ctx)
        assert pre_ok.is_accepted and pre_ok.proof_level in {"proven_match", "equivalent_match"}
        att_ok = _complete_budget_attempt(budget, task_id=tid, plan_id="p_r3_02", sql=ok_sql)
        art_ok = _run_duckdb_artifact(conn, ok_sql, task_id=tid, attempt_id=att_ok.attempt_id)
        assert art_ok.data[0]["net_revenue"] == "270.0000"
        ver_ok, _, _ = await verify_post_execution(
            [art_ok], analysis_context=jan_ctx, query_budget=budget, require_attempt_lineage=True
        )
        st_ok, rt_ok, ver_ok = evaluate_completion(analysis_context=jan_ctx, verification=ver_ok, artifacts=[art_ok], finalize_next_checks=True)
        assert st_ok == "COMPLETED" and rt_ok == "answer" and ver_ok.overall_verdict == "verified"

@pytest.mark.asyncio
async def test_codex_g4_r3_06_neutral_and_tautology_accepted_while_or_tautology_rejected() -> None:
    """Allow neutral `WHERE 1=1 AND ...` / `TRUE AND ...`, while still rejecting lone `1=1` and `OR 1=1`."""
    conn = _setup_r3_duckdb_fixture()
    jan_ctx = _resolve_scope(
        "Doanh thu thuần tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert jan_ctx is not None
    budget = create_query_budget(session_id="s_r3_06", turn_id="t_r3_06", owner_user_id="u_r3")

    for neutral_sql, tid in (
        (
            (
                "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE 1 = 1 AND o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            "task_1",
        ),
        (
            (
                "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE TRUE AND o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            "task_2",
        ),
    ):
        pre_ok = verify_sql_pre_execution(neutral_sql, jan_ctx)
        assert pre_ok.is_accepted and pre_ok.findings == []
        att = _complete_budget_attempt(budget, task_id=tid, plan_id="p_r3_06", sql=neutral_sql)
        art = _run_duckdb_artifact(conn, neutral_sql, task_id=tid, attempt_id=att.attempt_id)
        assert art.data[0]["net_revenue"] == "270.0000"
        ver, _, _ = await verify_post_execution(
            [art], analysis_context=jan_ctx, query_budget=budget, require_attempt_lineage=True
        )
        st, rt, ver = evaluate_completion(analysis_context=jan_ctx, verification=ver, artifacts=[art], finalize_next_checks=True)
        assert st == "COMPLETED" and rt == "answer" and ver.overall_verdict == "verified"

    # Lone WHERE 1=1 still triggers MISSING_PERIOD_FILTER; WHERE (...) OR 1=1 still triggers TAUTOLOGICAL_PREDICATE
    lone_pre = verify_sql_pre_execution(
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey WHERE 1 = 1",
        jan_ctx,
    )
    assert not lone_pre.is_accepted and "MISSING_PERIOD_FILTER" in {f.code for f in lone_pre.findings}

    or_pre = verify_sql_pre_execution(
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE (o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01') OR 1 = 1",
        jan_ctx,
    )
    assert not or_pre.is_accepted and "TAUTOLOGICAL_PREDICATE" in {f.code for f in or_pre.findings}

@pytest.mark.asyncio
async def test_codex_g4_r4_01_null_preservation_requires_structural_proof_not_two_point_sampling() -> None:
    """Reject two-point sampling proof on NULLIF/non-total guards; accept structural payload-preserving guards."""
    conn = _setup_r3_duckdb_fixture()
    jan_ctx = _resolve_scope(
        "Doanh thu thuần tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert jan_ctx is not None

    # 1. Exact Codex R4-01 repro: NULLIF(payload, 90) IS NOT NULL drops 90 -> 180.0000 vs 270.0000 -> unverifiable / PARTIAL
    nullif_guard_sql = (
        "SELECT SUM("
        "CASE WHEN NULLIF(l.l_extendedprice * (1 - l.l_discount), 90) IS NOT NULL "
        "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END"
        ") AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
    )
    pre_nf = verify_sql_pre_execution(nullif_guard_sql, jan_ctx)
    assert pre_nf.is_accepted and pre_nf.proof_level == "unverifiable"
    b1 = create_query_budget(session_id="s_r4_01_a", turn_id="t_r4_01_a", owner_user_id="u_r4")
    att1 = _complete_budget_attempt(b1, task_id="task_1", plan_id="p_r4_01_a", sql=nullif_guard_sql)
    art1 = _run_duckdb_artifact(conn, nullif_guard_sql, task_id="task_1", attempt_id=att1.attempt_id)
    assert art1.data[0]["net_revenue"] == "180.0000"
    ver1, _, _ = await verify_post_execution(
        [art1], analysis_context=jan_ctx, query_budget=b1, require_attempt_lineage=True
    )
    assert all(f.verdict == "unverifiable" for f in ver1.facts)
    st1, rt1, ver1 = evaluate_completion(analysis_context=jan_ctx, verification=ver1, artifacts=[art1], finalize_next_checks=True)
    assert st1 == "PARTIAL" and rt1 == "partial" and ver1.overall_verdict == "unverifiable"

    # 2. Structural NULLIF / non-total variants must also stay unverifiable & PARTIAL (never equivalent_match/verified)
    for idx_v, bad_guard_sql in enumerate(
        (
            (
                "SELECT SUM("
                "CASE WHEN NULLIF(l.l_extendedprice * (1 - l.l_discount), 90) IS NULL "
                "THEN 0 ELSE l.l_extendedprice * (1 - l.l_discount) END"
                ") AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            (
                "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) FILTER "
                "(WHERE NULLIF(l.l_extendedprice * (1 - l.l_discount), 90) IS NOT NULL) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            (
                "SELECT SUM(NULLIF(l.l_extendedprice * (1 - l.l_discount), 90)) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            (
                "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
                "AND NULLIF(l.l_extendedprice * (1 - l.l_discount), 90) IS NOT NULL"
            ),
            (
                "SELECT SUM("
                "CASE WHEN (l.l_extendedprice / NULLIF(l.l_extendedprice - 100, 0)) IS NOT NULL "
                "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END"
                ") AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
        ),
        start=1,
    ):
        assert conn.execute(bad_guard_sql).fetchone() is not None
        pre_v = verify_sql_pre_execution(bad_guard_sql, jan_ctx)
        assert pre_v.is_accepted and pre_v.proof_level == "unverifiable"
        bv = create_query_budget(session_id=f"s_r4_01_v{idx_v}", turn_id="t_v", owner_user_id="u_r4")
        av = _complete_budget_attempt(bv, task_id="task_1", plan_id="p_v", sql=bad_guard_sql)
        artv = _run_duckdb_artifact(conn, bad_guard_sql, task_id="task_1", attempt_id=av.attempt_id)
        verv, _, _ = await verify_post_execution([artv], analysis_context=jan_ctx, query_budget=bv, require_attempt_lineage=True)
        stv, _, verv = evaluate_completion(analysis_context=jan_ctx, verification=verv, artifacts=[artv], finalize_next_checks=True)
        assert stv == "PARTIAL" and verv.overall_verdict == "unverifiable"

    # 3. Non-zero NULLIF in AOV denominator -> unverifiable; NULLIF(..., 0) -> equivalent_match
    aov_ctx = _resolve_scope(
        "AOV tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="average_order_value")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert aov_ctx is not None
    aov_bad = (
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) / NULLIF(COUNT(DISTINCT o.o_orderkey), 2) AS aov "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
    )
    aov_ok = (
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) / NULLIF(COUNT(DISTINCT o.o_orderkey), 0) AS aov "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
    )
    assert verify_sql_pre_execution(aov_bad, aov_ctx).proof_level == "unverifiable"
    assert verify_sql_pre_execution(aov_ok, aov_ctx).proof_level == "equivalent_match"

    # 4. Valid controls genuinely preserving SUM payload -> equivalent_match & COMPLETED / verified (270.0000)
    b_ctrl = create_query_budget(session_id="s_r4_01_ctrl", turn_id="t_ctrl", owner_user_id="u_r4")
    for tid, ok_sql in (
        (
            "task_1",
            (
                "SELECT SUM(CASE WHEN l.l_extendedprice IS NOT NULL "
                "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
        ),
        (
            "task_2",
            (
                "SELECT SUM(CASE WHEN (l.l_extendedprice * (1 - l.l_discount)) IS NOT NULL "
                "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
        ),
    ):
        assert verify_sql_pre_execution(ok_sql, jan_ctx).proof_level == "equivalent_match"
        att_c = _complete_budget_attempt(b_ctrl, task_id=tid, plan_id="p_ctrl", sql=ok_sql)
        art_c = _run_duckdb_artifact(conn, ok_sql, task_id=tid, attempt_id=att_c.attempt_id)
        assert art_c.data[0]["net_revenue"] == "270.0000"
        ver_c, _, _ = await verify_post_execution([art_c], analysis_context=jan_ctx, query_budget=b_ctrl, require_attempt_lineage=True)
        st_c, rt_c, ver_c = evaluate_completion(analysis_context=jan_ctx, verification=ver_c, artifacts=[art_c], finalize_next_checks=True)
        assert st_c == "COMPLETED" and rt_c == "answer" and ver_c.overall_verdict == "verified"

@pytest.mark.asyncio
async def test_codex_g4_r4_02_inner_join_coalesce_and_non_strict_predicates_do_not_promote_optional_alias() -> None:
    """Only promote an optional alias via INNER JOIN/WHERE when strict 3VL semantics prove NULL rows are rejected."""
    conn = _setup_r3_duckdb_fixture()
    jan_ctx = _resolve_scope(
        "Doanh thu thuần tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert jan_ctx is not None

    # 1. Exact Codex R4-02 repro: INNER JOIN COALESCE fallback keeps Feb rows (540 vs 270) -> MISSING_PERIOD_FILTER / PARTIAL
    coalesce_join_sql = (
        "WITH january_orders AS ("
        "SELECT * FROM orders "
        "WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-02-01'"
        ") "
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l "
        "LEFT JOIN january_orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN orders ao "
        "ON ao.o_orderkey = l.l_orderkey "
        "AND COALESCE(o.o_custkey, ao.o_custkey) = ao.o_custkey"
    )
    pre_cj = verify_sql_pre_execution(coalesce_join_sql, jan_ctx)
    assert not pre_cj.is_accepted and "MISSING_PERIOD_FILTER" in {f.code for f in pre_cj.findings}
    b1 = create_query_budget(session_id="s_r4_02_a", turn_id="t_r4_02_a", owner_user_id="u_r4")
    att1 = _complete_budget_attempt(b1, task_id="task_1", plan_id="p_r4_02", sql=coalesce_join_sql)
    art1 = _run_duckdb_artifact(conn, coalesce_join_sql, task_id="task_1", attempt_id=att1.attempt_id)
    assert art1.data[0]["net_revenue"] == "540.0000"
    ver1, _, _ = await verify_post_execution([art1], analysis_context=jan_ctx, query_budget=b1, require_attempt_lineage=True)
    st1, _, ver1 = evaluate_completion(analysis_context=jan_ctx, verification=ver1, artifacts=[art1], finalize_next_checks=True)
    assert st1 == "PARTIAL" and ver1.overall_verdict != "verified"

    # 2. Additional non-strict NULL-preserving ON / WHERE expressions must NOT promote `o`
    for bad_inner_sql in (
        (
            "WITH january_orders AS (SELECT * FROM orders WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-02-01') "
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l LEFT JOIN january_orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN orders ao ON ao.o_orderkey = l.l_orderkey AND IFNULL(o.o_custkey, ao.o_custkey) = ao.o_custkey"
        ),
        (
            "WITH january_orders AS (SELECT * FROM orders WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-02-01') "
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l LEFT JOIN january_orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN orders ao ON ao.o_orderkey = l.l_orderkey AND NULLIF(ao.o_custkey, o.o_custkey) = ao.o_custkey"
        ),
        (
            "WITH january_orders AS (SELECT * FROM orders WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-02-01') "
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l LEFT JOIN january_orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN orders ao ON ao.o_orderkey = l.l_orderkey AND ao.o_custkey IN (o.o_custkey, ao.o_custkey)"
        ),
        (
            "WITH january_orders AS (SELECT * FROM orders WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-02-01') "
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l LEFT JOIN january_orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN orders ao ON ao.o_orderkey = l.l_orderkey AND (o.o_custkey = ao.o_custkey OR ao.o_orderkey = l.l_orderkey)"
        ),
        (
            "WITH january_orders AS (SELECT * FROM orders WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-02-01') "
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l LEFT JOIN january_orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN orders ao ON ao.o_orderkey = l.l_orderkey AND o.o_custkey IS DISTINCT FROM -1"
        ),
        (
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l LEFT JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN orders ao ON ao.o_orderkey = l.l_orderkey "
            "AND COALESCE(o.o_orderdate, DATE '1995-01-15') >= DATE '1995-01-01' "
            "AND COALESCE(o.o_orderdate, DATE '1995-01-15') < DATE '1995-02-01'"
        ),
    ):
        assert conn.execute(bad_inner_sql).fetchone() is not None
        pre_bi = verify_sql_pre_execution(bad_inner_sql, jan_ctx)
        assert not pre_bi.is_accepted and "MISSING_PERIOD_FILTER" in {f.code for f in pre_bi.findings}

    # 3. Valid control: strict equality on optional alias in subsequent INNER JOIN promotes `o` -> 270.0000 / COMPLETED
    strict_join_sql = (
        "WITH january_orders AS ("
        "SELECT * FROM orders "
        "WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-02-01'"
        ") "
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l "
        "LEFT JOIN january_orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON c.c_custkey = o.o_custkey"
    )
    pre_ok = verify_sql_pre_execution(strict_join_sql, jan_ctx)
    assert pre_ok.is_accepted and pre_ok.proof_level == "equivalent_match"
    b_ok = create_query_budget(session_id="s_r4_02_ok", turn_id="t_r4_02_ok", owner_user_id="u_r4")
    att_ok = _complete_budget_attempt(b_ok, task_id="task_1", plan_id="p_r4_02_ok", sql=strict_join_sql)
    art_ok = _run_duckdb_artifact(conn, strict_join_sql, task_id="task_1", attempt_id=att_ok.attempt_id)
    assert art_ok.data[0]["net_revenue"] == "270.0000"
    ver_ok, _, _ = await verify_post_execution([art_ok], analysis_context=jan_ctx, query_budget=b_ok, require_attempt_lineage=True)
    st_ok, rt_ok, ver_ok = evaluate_completion(analysis_context=jan_ctx, verification=ver_ok, artifacts=[art_ok], finalize_next_checks=True)
    assert st_ok == "COMPLETED" and rt_ok == "answer" and ver_ok.overall_verdict == "verified"

@pytest.mark.asyncio
async def test_codex_g4_r5_01_try_cast_and_narrowing_cast_preserve_null_and_value_semantics_in_proofs() -> None:
    """Keep TRY_CAST/narrowing casts out of verified proofs across CASE, FILTER, WHERE, payload, and divisor literals."""
    from decimal import Decimal

    conn = _setup_r3_duckdb_fixture()
    jan_ctx = _resolve_scope(
        "Doanh thu thuần tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert jan_ctx is not None

    # 1. Exact Codex R5-01 repros: TRY_CAST narrowing in CASE/FILTER/WHERE/payload/DECIMAL(2,0)/divisor must NEVER return verified/COMPLETED
    unsafe_cast_sqls = [
        # Primary CASE WHEN TRY_CAST(... AS TINYINT) IS NOT NULL (returns 90.0000 instead of 270.0000)
        (
            (
                "SELECT SUM(CASE WHEN TRY_CAST(l.l_extendedprice AS TINYINT) IS NOT NULL "
                "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            Decimal(90),
            "unverifiable",
        ),
        # Coordinator direct TRY_CAST in projection payload (returns 90.00)
        (
            (
                "SELECT SUM(TRY_CAST(l.l_extendedprice AS TINYINT) * (1 - l.l_discount)) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            Decimal(90),
            "unverifiable",
        ),
        # Aggregate FILTER with TRY_CAST IS NOT NULL (returns 90.0000)
        (
            (
                "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) "
                "FILTER (WHERE TRY_CAST(l.l_extendedprice AS TINYINT) IS NOT NULL) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            Decimal(90),
            "unverifiable",
        ),
        # Outer WHERE with TRY_CAST IS NOT NULL (returns 90.0000)
        (
            (
                "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
                "AND TRY_CAST(l.l_extendedprice AS TINYINT) IS NOT NULL"
            ),
            Decimal(90),
            "unverifiable",
        ),
        # TRY_CAST to narrow DECIMAL(2, 0) guard (both 100 and 200 fail -> returns 0)
        (
            (
                "SELECT SUM(CASE WHEN TRY_CAST(l.l_extendedprice AS DECIMAL(2, 0)) IS NOT NULL "
                "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            Decimal(0),
            "unverifiable",
        ),
        # Overflowing divisor literal TRY_CAST(1000 AS TINYINT) inside division guard (rejected as unsafe divisor)
        (
            (
                "SELECT SUM(CASE WHEN l.l_extendedprice / TRY_CAST(1000 AS TINYINT) IS NOT NULL "
                "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            Decimal(0),
            "proven_contradiction",
        ),
        # Overflowing divisor literal wrapped in NULLIF(..., 0) still stays unverifiable (never verified)
        (
            (
                "SELECT SUM(CASE WHEN l.l_extendedprice / NULLIF(TRY_CAST(1000 AS TINYINT), 0) IS NOT NULL "
                "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            Decimal(0),
            "unverifiable",
        ),
        # Lossy CAST(DECIMAL(15,2) AS INT) on payload (scale truncation)
        (
            (
                "SELECT SUM(CAST(l.l_extendedprice AS INT) * (1 - l.l_discount)) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            Decimal(270),
            "unverifiable",
        ),
        # CTE-aliased TRY_CAST narrowing
        (
            (
                "WITH x AS ("
                "  SELECT TRY_CAST(l.l_extendedprice AS TINYINT) AS ep, l.l_discount AS d "
                "  FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "  WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
                ") SELECT SUM(ep * (1 - d)) AS net_revenue FROM x"
            ),
            Decimal(90),
            "unverifiable",
        ),
    ]
    for idx, (sql_case, expected_duck_val, expected_pre_proof) in enumerate(unsafe_cast_sqls, start=1):
        case_budget = create_query_budget(session_id="s_r5_01", turn_id=f"t_r5_01_u{idx}", owner_user_id="u_r5")
        pre_u = verify_sql_pre_execution(sql_case, jan_ctx)
        # Exact scale loss now supplies stronger rejection than the legacy unknown proof.
        assert pre_u.proof_level in {expected_pre_proof, "proven_contradiction"}, f"Case #{idx} pre={pre_u.proof_level}"
        att_u = _complete_budget_attempt(case_budget, task_id="task_1", plan_id="p_r5_01", sql=sql_case)
        art_u = _run_duckdb_artifact(conn, sql_case, task_id="task_1", attempt_id=att_u.attempt_id)
        if expected_duck_val == Decimal(0):
            val_u = art_u.data[0]["net_revenue"]
            assert val_u is None or Decimal(str(val_u)) == Decimal(0)
        else:
            assert Decimal(str(art_u.data[0]["net_revenue"])) == expected_duck_val
        ver_u, _, _ = await verify_post_execution(
            [art_u],
            analysis_context=jan_ctx,
            query_budget=case_budget,
            require_attempt_lineage=True,
        )
        assert all(f.verdict != "verified" for f in ver_u.facts)
        st_u, _, ver_u = evaluate_completion(
            analysis_context=jan_ctx, verification=ver_u, artifacts=[art_u], finalize_next_checks=True
        )
        assert st_u == "PARTIAL" and ver_u.overall_verdict != "verified"

    # 2. Safe controls: canonical SQL and widening CAST(... AS DECIMAL(18, 2)) must pass as verified/COMPLETED (270.0000)
    widening_sqls = [
        (
            (
                "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            "proven_match",
        ),
        (
            (
                "SELECT SUM(CAST(l.l_extendedprice AS DECIMAL(18, 2)) * (1 - l.l_discount)) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            "proven_match",
        ),
        (
            (
                "SELECT SUM(CASE WHEN CAST(l.l_extendedprice AS DECIMAL(18, 2)) IS NOT NULL "
                "THEN CAST(l.l_extendedprice AS DECIMAL(18, 2)) * (1 - l.l_discount) ELSE 0 END) AS net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
            ),
            "equivalent_match",
        ),
    ]
    for c_idx, (ok_sql, expected_proof) in enumerate(widening_sqls, start=1):
        ok_budget = create_query_budget(session_id="s_r5_01", turn_id=f"t_r5_01_ok{c_idx}", owner_user_id="u_r5")
        pre_ok = verify_sql_pre_execution(ok_sql, jan_ctx)
        assert pre_ok.is_accepted and pre_ok.proof_level == expected_proof
        att_ok = _complete_budget_attempt(ok_budget, task_id="task_1", plan_id="p_r5_01", sql=ok_sql)
        art_ok = _run_duckdb_artifact(conn, ok_sql, task_id="task_1", attempt_id=att_ok.attempt_id)
        ver_ok, _, _ = await verify_post_execution(
            [art_ok],
            analysis_context=jan_ctx,
            query_budget=ok_budget,
            require_attempt_lineage=True,
        )
        assert [f.canonical_value for f in ver_ok.facts] == ["270.0000"]
        assert [f.verdict for f in ver_ok.facts] == ["verified"]
        st_ok, rt_ok, ver_ok = evaluate_completion(
            analysis_context=jan_ctx, verification=ver_ok, artifacts=[art_ok], finalize_next_checks=True
        )
        assert (st_ok, rt_ok, ver_ok.overall_verdict) == ("COMPLETED", "answer", "verified")
        assert ver_ok.findings == []

@pytest.mark.asyncio
async def test_codex_g4_r6_01_noop_date_and_varchar_casts_preserved_in_rate_predicates_across_case_filter_and_ctes() -> None:
    """Allow metadata-proven lossless DATE/VARCHAR casts in rate predicates while keeping lossy casts unverifiable."""
    from decimal import Decimal

    import duckdb

    conn = duckdb.connect(":memory:")
    conn.execute(
        """
        CREATE VIEW lineitem AS SELECT * FROM (
            VALUES
                (1, 100, 1000, 1, 100.00::DECIMAL(12,2), 0.10::DECIMAL(12,2), 0.05::DECIMAL(12,2), 'N', DATE '1997-04-10', DATE '1997-04-13', DATE '1997-04-11'),
                (2, 100, 1000, 2, 200.00::DECIMAL(12,2), 0.10::DECIMAL(12,2), 0.05::DECIMAL(12,2), 'R', DATE '1997-04-12', DATE '1997-04-14', DATE '1997-04-17'),
                (3, 100, 1000, 1, 300.00::DECIMAL(12,2), 0.10::DECIMAL(12,2), 0.05::DECIMAL(12,2), 'N', DATE '1997-05-02', DATE '1997-05-03', DATE '1997-05-04')
        ) AS t(l_orderkey, l_partkey, l_suppkey, l_linenumber, l_extendedprice, l_discount, l_tax, l_returnflag, l_shipdate, l_commitdate, l_receiptdate);
        """
    )

    late_ctx = _resolve_scope(
        "Tỷ lệ giao trễ tháng 4/1997 theo ngày nhận hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1997-04-01", end_exclusive="1997-05-01", grain="month"),
            date_role="receipt_date",
        ),
    ).context
    assert late_ctx is not None

    # 1. Exact Codex R6-01 SQL + reversed commit<receipt + FILTER + SUM(CASE) + CTE aliases -> all COMPLETED / verified (50.0000)
    equivalent_late_sqls = [
        (
            "SELECT "
            "COUNT(CASE WHEN CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE) THEN 1 END) AS late_lines, "
            "COUNT(*) AS total_lines, "
            "COUNT(CASE WHEN CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE) THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct "
            "FROM lineitem li "
            "WHERE li.l_receiptdate >= DATE '1997-04-01' AND li.l_receiptdate < DATE '1997-05-01'"
        ),
        (
            "SELECT "
            "COUNT(CASE WHEN CAST(li.l_commitdate AS DATE) < CAST(li.l_receiptdate AS DATE) THEN 1 END) AS late_lines, "
            "COUNT(*) AS total_lines, "
            "COUNT(CASE WHEN CAST(li.l_commitdate AS DATE) < CAST(li.l_receiptdate AS DATE) THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct "
            "FROM lineitem li "
            "WHERE li.l_receiptdate >= DATE '1997-04-01' AND li.l_receiptdate < DATE '1997-05-01'"
        ),
        (
            "SELECT "
            "COUNT(*) FILTER (WHERE CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE)) AS late_lines, "
            "COUNT(*) AS total_lines, "
            "COUNT(*) FILTER (WHERE CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE)) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct "
            "FROM lineitem li "
            "WHERE li.l_receiptdate >= DATE '1997-04-01' AND li.l_receiptdate < DATE '1997-05-01'"
        ),
        (
            "SELECT "
            "SUM(CASE WHEN CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE) THEN 1 ELSE 0 END) AS late_lines, "
            "COUNT(*) AS total_lines, "
            "CAST(SUM(CASE WHEN CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE) THEN 1 ELSE 0 END) AS DOUBLE) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct "
            "FROM lineitem li "
            "WHERE li.l_receiptdate >= DATE '1997-04-01' AND li.l_receiptdate < DATE '1997-05-01'"
        ),
        (
            "WITH base AS ("
            "  SELECT CAST(li.l_receiptdate AS DATE) AS r_dt, CAST(li.l_commitdate AS DATE) AS c_dt "
            "  FROM lineitem li "
            "  WHERE CAST(li.l_receiptdate AS DATE) >= DATE '1997-04-01' AND CAST(li.l_receiptdate AS DATE) < DATE '1997-05-01'"
            ") "
            "SELECT "
            "COUNT(CASE WHEN r_dt > c_dt THEN 1 END) AS late_lines, "
            "COUNT(*) AS total_lines, "
            "COUNT(CASE WHEN r_dt > c_dt THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct "
            "FROM base"
        ),
    ]
    for idx, ok_sql in enumerate(equivalent_late_sqls, start=1):
        b_ok = create_query_budget(session_id="s_r6_01", turn_id=f"t_r6_01_{idx}", owner_user_id="u_r6")
        pre_ok = verify_sql_pre_execution(ok_sql, late_ctx)
        assert pre_ok.is_accepted and pre_ok.proof_level in {"proven_match", "equivalent_match"}, (idx, pre_ok)
        att_ok = _complete_budget_attempt(b_ok, task_id="task_1", plan_id="p_r6_01", sql=ok_sql)
        art_ok = _run_duckdb_artifact(conn, ok_sql, task_id="task_1", attempt_id=att_ok.attempt_id)
        ver_ok, _, _ = await verify_post_execution(
            [art_ok], analysis_context=late_ctx, query_budget=b_ok, require_attempt_lineage=True
        )
        rate_facts = [f for f in ver_ok.facts if f.metric_or_measure == "late_delivery_rate"]
        assert len(rate_facts) == 1
        assert Decimal(rate_facts[0].canonical_value or "0") == Decimal("50.0000")
        assert rate_facts[0].verdict == "verified"
        st_ok, rt_ok, ver_ok = evaluate_completion(
            analysis_context=late_ctx, verification=ver_ok, artifacts=[art_ok], finalize_next_checks=True
        )
        assert (st_ok, rt_ok, ver_ok.overall_verdict) == ("COMPLETED", "answer", "verified")
        assert ver_ok.findings == []

    # 2. returned_line_rate with lossless VARCHAR casts on l_returnflag / 'R' also verifies cleanly
    ret_ctx = _resolve_scope(
        "Tỷ lệ trả hàng tháng 4/1997 theo ngày nhận hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            period=PeriodDraft(kind="range", start="1997-04-01", end_exclusive="1997-05-01", grain="month"),
            date_role="receipt_date",
        ),
    ).context
    assert ret_ctx is not None
    ret_sql = (
        "SELECT "
        "COUNT(CASE WHEN CAST(li.l_returnflag AS VARCHAR) = CAST('R' AS VARCHAR) THEN 1 END) AS ret_lines, "
        "COUNT(*) AS total_lines, "
        "COUNT(CASE WHEN CAST(li.l_returnflag AS VARCHAR) = CAST('R' AS VARCHAR) THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct "
        "FROM lineitem li "
        "WHERE li.l_receiptdate >= DATE '1997-04-01' AND li.l_receiptdate < DATE '1997-05-01'"
    )
    b_ret = create_query_budget(session_id="s_r6_01", turn_id="t_r6_01_ret", owner_user_id="u_r6")
    pre_ret = verify_sql_pre_execution(ret_sql, ret_ctx)
    assert pre_ret.is_accepted and pre_ret.proof_level in {"proven_match", "equivalent_match"}
    att_ret = _complete_budget_attempt(b_ret, task_id="task_1", plan_id="p_r6_01", sql=ret_sql)
    art_ret = _run_duckdb_artifact(conn, ret_sql, task_id="task_1", attempt_id=att_ret.attempt_id)
    ver_ret, _, _ = await verify_post_execution(
        [art_ret], analysis_context=ret_ctx, query_budget=b_ret, require_attempt_lineage=True
    )
    st_ret, rt_ret, ver_ret = evaluate_completion(
        analysis_context=ret_ctx, verification=ver_ret, artifacts=[art_ret], finalize_next_checks=True
    )
    assert (st_ret, rt_ret, ver_ret.overall_verdict) == ("COMPLETED", "answer", "verified")
    assert ver_ret.findings == []

    # 3. Conservative negative control: DuckDB ignores VARCHAR(7) length modifiers at runtime,
    # so CAST(DATE AS VARCHAR(7)) stays 10 chars at runtime; because metadata cannot prove it lossless,
    # it must remain unverifiable / PARTIAL conservatively.
    lossy_rate_sql = (
        "SELECT "
        "COUNT(CASE WHEN CAST(li.l_receiptdate AS VARCHAR(7)) > CAST(li.l_commitdate AS VARCHAR(7)) THEN 1 END) AS late_lines, "
        "COUNT(*) AS total_lines, "
        "COUNT(CASE WHEN CAST(li.l_receiptdate AS VARCHAR(7)) > CAST(li.l_commitdate AS VARCHAR(7)) THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct "
        "FROM lineitem li "
        "WHERE li.l_receiptdate >= DATE '1997-04-01' AND li.l_receiptdate < DATE '1997-05-01'"
    )
    b_lossy = create_query_budget(session_id="s_r6_01", turn_id="t_r6_01_lossy", owner_user_id="u_r6")
    pre_lossy = verify_sql_pre_execution(lossy_rate_sql, late_ctx)
    assert pre_lossy.is_accepted and pre_lossy.proof_level == "unverifiable"
    att_lossy = _complete_budget_attempt(b_lossy, task_id="task_1", plan_id="p_r6_01", sql=lossy_rate_sql)
    art_lossy = _run_duckdb_artifact(conn, lossy_rate_sql, task_id="task_1", attempt_id=att_lossy.attempt_id)
    ver_lossy, _, _ = await verify_post_execution(
        [art_lossy], analysis_context=late_ctx, query_budget=b_lossy, require_attempt_lineage=True
    )
    assert all(f.verdict == "unverifiable" for f in ver_lossy.facts)
    st_lossy, _, ver_lossy = evaluate_completion(
        analysis_context=late_ctx, verification=ver_lossy, artifacts=[art_lossy], finalize_next_checks=True
    )
    assert st_lossy == "PARTIAL" and ver_lossy.overall_verdict == "unverifiable"

    # 3b. Semantics-changing negative control: DATE_TRUNC('month', ...) genuinely truncates day-level differences
    # so DuckDB computes 0% instead of the oracle's 50% -> MUST remain unverifiable / PARTIAL (never verified).
    trunc_rate_sql = (
        "SELECT "
        "COUNT(CASE WHEN CAST(DATE_TRUNC('month', li.l_receiptdate) AS DATE) > CAST(DATE_TRUNC('month', li.l_commitdate) AS DATE) THEN 1 END) AS late_lines, "
        "COUNT(*) AS total_lines, "
        "COUNT(CASE WHEN CAST(DATE_TRUNC('month', li.l_receiptdate) AS DATE) > CAST(DATE_TRUNC('month', li.l_commitdate) AS DATE) THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct "
        "FROM lineitem li "
        "WHERE li.l_receiptdate >= DATE '1997-04-01' AND li.l_receiptdate < DATE '1997-05-01'"
    )
    b_trunc = create_query_budget(session_id="s_r6_01", turn_id="t_r6_01_trunc", owner_user_id="u_r6")
    pre_trunc = verify_sql_pre_execution(trunc_rate_sql, late_ctx)
    assert pre_trunc.is_accepted and pre_trunc.proof_level == "unverifiable"
    att_trunc = _complete_budget_attempt(b_trunc, task_id="task_1", plan_id="p_r6_01", sql=trunc_rate_sql)
    art_trunc = _run_duckdb_artifact(conn, trunc_rate_sql, task_id="task_1", attempt_id=att_trunc.attempt_id)
    assert Decimal(str(art_trunc.data[0]["late_rate_pct"])) == Decimal(0)
    ver_trunc, _, _ = await verify_post_execution(
        [art_trunc], analysis_context=late_ctx, query_budget=b_trunc, require_attempt_lineage=True
    )
    assert all(f.verdict == "unverifiable" for f in ver_trunc.facts)
    st_trunc, _, ver_trunc = evaluate_completion(
        analysis_context=late_ctx, verification=ver_trunc, artifacts=[art_trunc], finalize_next_checks=True
    )
    assert st_trunc == "PARTIAL" and ver_trunc.overall_verdict == "unverifiable"

@pytest.mark.asyncio
async def test_codex_g4_r7_01_rate_numerator_proves_full_conjunction_and_unit_count_semantics() -> None:
    """Reject unauthorized subset conjuncts and weighted SUMs in rate numerators while allowing equivalent unit counts."""
    from datetime import date
    from decimal import Decimal

    import duckdb

    rows_seed = [
        (1, 10, 100, 1, Decimal(11), "R", "AUTOMOBILE", date(1998, 2, 3), date(1998, 2, 1), "late r"),
        (2, 11, 101, 2, Decimal(15), "N", "AUTOMOBILE", date(1998, 2, 7), date(1998, 2, 5), "late n"),
        (3, 12, 102, 1, Decimal(2), "R", "BUILDING", date(1998, 2, 10), date(1998, 2, 12), "on-time r"),
        (4, 13, 103, 1, Decimal(3), "N", "AUTOMOBILE", date(1998, 2, 15), date(1998, 2, 16), None),
        (5, 14, 104, 1, Decimal(4), "N", "BUILDING", date(1998, 2, 20), date(1998, 2, 22), "on-time n"),
        (6, 15, 105, 1, Decimal(99), "R", "AUTOMOBILE", date(1998, 3, 3), date(1998, 3, 1), "march excluded"),
    ]
    feb_rows = [r for r in rows_seed if date(1998, 2, 1) <= r[7] < date(1998, 3, 1)]
    oracle_late_num = sum(1 for r in feb_rows if r[7] > r[8])
    oracle_late_den = len(feb_rows)
    oracle_rate_pct = (Decimal(oracle_late_num) * Decimal(100) / Decimal(oracle_late_den)).quantize(Decimal("0.0001"))
    assert oracle_rate_pct == Decimal("40.0000")

    conn = duckdb.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE lineitem (
            l_orderkey INTEGER NOT NULL,
            l_partkey INTEGER NOT NULL,
            l_suppkey INTEGER NOT NULL,
            l_linenumber INTEGER NOT NULL,
            l_quantity DECIMAL(12,2) NOT NULL,
            l_returnflag VARCHAR,
            l_receiptdate DATE NOT NULL,
            l_commitdate DATE NOT NULL,
            l_comment VARCHAR
        );
        CREATE TABLE orders (
            o_orderkey INTEGER NOT NULL,
            o_custkey INTEGER NOT NULL
        );
        CREATE TABLE customer (
            c_custkey INTEGER NOT NULL,
            c_mktsegment VARCHAR
        );
        """
    )
    for ok, pk, sk, ln, qty, rf, seg, rdt, cdt, cmt in rows_seed:
        conn.execute(
            "INSERT INTO lineitem VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [ok, pk, sk, ln, qty, rf, rdt, cdt, cmt],
        )
        conn.execute("INSERT INTO orders VALUES (?, ?)", [ok, ok * 10])
        conn.execute("INSERT INTO customer VALUES (?, ?)", [ok * 10, seg])

    ctx = _resolve_scope(
        "Tỷ lệ giao trễ tháng 2/1998 theo ngày nhận hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1998-02-01", end_exclusive="1998-03-01", grain="month"),
            date_role="receipt_date",
        ),
    ).context
    assert ctx is not None

    # 1. Positive equivalents: CASE / FILTER / SUM(1) / IF / COALESCE(..., 0) / COUNT(l_orderkey)
    valid_num_exprs = [
        "COUNT(CASE WHEN CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE) THEN 1 END)",
        "COUNT(li.l_orderkey) FILTER (WHERE CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE))",
        "COUNT(*) FILTER (WHERE CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE))",
        "COUNT(1) FILTER (WHERE li.l_receiptdate > li.l_commitdate)",
        "SUM(1) FILTER (WHERE li.l_receiptdate > li.l_commitdate)",
        "COALESCE(SUM(1) FILTER (WHERE li.l_receiptdate > li.l_commitdate), 0)",
        "SUM(CASE WHEN li.l_receiptdate > li.l_commitdate THEN 1 ELSE 0 END)",
        "COUNT(IF(li.l_receiptdate > li.l_commitdate, 1, NULL))",
        "SUM(IF(li.l_receiptdate > li.l_commitdate, 1, 0))",
        "COUNT(CASE WHEN NOT (li.l_receiptdate <= li.l_commitdate) THEN 1 END)",
    ]
    for idx, num_expr in enumerate(valid_num_exprs, start=1):
        sql = (
            f"SELECT ({num_expr}) AS late_lines, COUNT(*) AS total_lines, "
            f"({num_expr}) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct "
            "FROM lineitem li "
            "WHERE li.l_receiptdate >= DATE '1998-02-01' AND li.l_receiptdate < DATE '1998-03-01'"
        )
        b_ok = create_query_budget(session_id="s_r7_01", turn_id=f"t_r7_01_ok_{idx}", owner_user_id="u_r7")
        pre = verify_sql_pre_execution(sql, ctx)
        assert pre.is_accepted and pre.proof_level in {"proven_match", "equivalent_match"}, (idx, pre)
        att = _complete_budget_attempt(b_ok, task_id="task_1", plan_id="p_r7_01", sql=sql)
        art = _run_duckdb_artifact(conn, sql, task_id="task_1", attempt_id=att.attempt_id)
        ver, _, _ = await verify_post_execution([art], analysis_context=ctx, query_budget=b_ok, require_attempt_lineage=True)
        rate_facts = [f for f in ver.facts if f.metric_or_measure == "late_delivery_rate"]
        assert len(rate_facts) == 1 and Decimal(rate_facts[0].canonical_value or "0") == oracle_rate_pct
        assert rate_facts[0].verdict == "verified"
        st, rt, ver = evaluate_completion(analysis_context=ctx, verification=ver, artifacts=[art], finalize_next_checks=True)
        assert (st, rt, ver.overall_verdict) == ("COMPLETED", "answer", "verified")
        assert ver.findings == []

    # 2. Authorized common scope filter on BOTH numerator and WHERE -> passes cleanly
    ctx_r = _resolve_scope(
        "Tỷ lệ giao trễ tháng 2/1998 với cờ hoàn trả R",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1998-02-01", end_exclusive="1998-03-01", grain="month"),
            date_role="receipt_date",
            filters=[FilterDraft(column="l_returnflag", operator="eq", value="R")],
        ),
    ).context
    assert ctx_r is not None
    sql_common_r = (
        "SELECT "
        "COUNT(CASE WHEN li.l_receiptdate > li.l_commitdate AND li.l_returnflag IN ('R') THEN 1 END) AS late_lines, "
        "COUNT(*) AS total_lines, "
        "COUNT(CASE WHEN li.l_receiptdate > li.l_commitdate AND li.l_returnflag IN ('R') THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct "
        "FROM lineitem li "
        "WHERE li.l_receiptdate >= DATE '1998-02-01' AND li.l_receiptdate < DATE '1998-03-01' AND li.l_returnflag = 'R'"
    )
    b_cr = create_query_budget(session_id="s_r7_01", turn_id="t_r7_01_cr", owner_user_id="u_r7")
    pre_cr = verify_sql_pre_execution(sql_common_r, ctx_r)
    assert pre_cr.is_accepted and pre_cr.proof_level == "equivalent_match"
    att_cr = _complete_budget_attempt(b_cr, task_id="task_1", plan_id="p_r7_01", sql=sql_common_r)
    art_cr = _run_duckdb_artifact(conn, sql_common_r, task_id="task_1", attempt_id=att_cr.attempt_id)
    ver_cr, _, _ = await verify_post_execution([art_cr], analysis_context=ctx_r, query_budget=b_cr, require_attempt_lineage=True)
    st_cr, rt_cr, ver_cr = evaluate_completion(analysis_context=ctx_r, verification=ver_cr, artifacts=[art_cr], finalize_next_checks=True)
    assert (st_cr, rt_cr, ver_cr.overall_verdict) == ("COMPLETED", "answer", "verified")
    assert Decimal(next(f for f in ver_cr.facts if f.metric_or_measure == "late_delivery_rate").canonical_value or "0") == Decimal("50.0000")

    # 3. Negative contradiction controls (including exact Codex R7-01 SQLs returning 20% and 520%)
    invalid_num_exprs = [
        ("COUNT(CASE WHEN CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE) AND li.l_returnflag IN ('R') THEN 1 END)", Decimal("20.0000")),
        ("SUM(li.l_quantity) FILTER (WHERE CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE))", Decimal("520.0000")),
        ("SUM(CASE WHEN li.l_receiptdate > li.l_commitdate THEN li.l_quantity ELSE 0 END)", Decimal("520.0000")),
        ("COUNT(CASE WHEN li.l_returnflag IN ('N') THEN NULL WHEN li.l_receiptdate > li.l_commitdate THEN 1 END)", Decimal("20.0000")),
    ]
    for idx, (bad_num, expected_bad_pct) in enumerate(invalid_num_exprs, start=1):
        bad_sql = (
            f"SELECT ({bad_num}) AS late_lines, COUNT(*) AS total_lines, "
            f"({bad_num}) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct "
            "FROM lineitem li "
            "WHERE li.l_receiptdate >= DATE '1998-02-01' AND li.l_receiptdate < DATE '1998-03-01'"
        )
        b_bad = create_query_budget(session_id="s_r7_01", turn_id=f"t_r7_01_bad_{idx}", owner_user_id="u_r7")
        pre_bad = verify_sql_pre_execution(bad_sql, ctx)
        assert not pre_bad.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in pre_bad.findings}, (idx, pre_bad)
        att_bad = _complete_budget_attempt(b_bad, task_id="task_1", plan_id="p_r7_01", sql=bad_sql)
        art_bad = _run_duckdb_artifact(conn, bad_sql, task_id="task_1", attempt_id=att_bad.attempt_id)
        assert Decimal(str(art_bad.data[0]["late_rate_pct"])).quantize(Decimal("0.0001")) == expected_bad_pct
        ver_bad, _, _ = await verify_post_execution([art_bad], analysis_context=ctx, query_budget=b_bad, require_attempt_lineage=True)
        st_bad, rt_bad, ver_bad = evaluate_completion(analysis_context=ctx, verification=ver_bad, artifacts=[art_bad], finalize_next_checks=True)
        assert (st_bad, rt_bad) == ("PARTIAL", "partial")
        assert "WRONG_METRIC_FORMULA" in {f.code for f in ver_bad.findings}

    # 3b. Partial subset filter check: context requires IN ('AUTOMOBILE', 'BUILDING'), numerator filters only 'AUTOMOBILE'
    ctx_multi = _resolve_scope(
        "Tỷ lệ giao trễ tháng 2/1998 nhóm AUTOMOBILE và BUILDING",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1998-02-01", end_exclusive="1998-03-01", grain="month"),
            date_role="receipt_date",
            filters=[FilterDraft(column="c_mktsegment", operator="in", values=["AUTOMOBILE", "BUILDING"])],
        ),
    ).context
    assert ctx_multi is not None
    subset_ctx_sql = (
        "SELECT "
        "COUNT(CASE WHEN li.l_receiptdate > li.l_commitdate AND c.c_mktsegment = 'AUTOMOBILE' THEN 1 END) AS late_lines, "
        "COUNT(*) AS total_lines, "
        "COUNT(CASE WHEN li.l_receiptdate > li.l_commitdate AND c.c_mktsegment = 'AUTOMOBILE' THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct "
        "FROM lineitem li "
        "JOIN orders o ON li.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE li.l_receiptdate >= DATE '1998-02-01' AND li.l_receiptdate < DATE '1998-03-01' "
        "AND c.c_mktsegment IN ('AUTOMOBILE', 'BUILDING')"
    )
    pre_sub = verify_sql_pre_execution(subset_ctx_sql, ctx_multi)
    assert not pre_sub.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in pre_sub.findings}

    # 4. Conservative unverifiable control: nullable COUNT(li.l_comment) drops row 4 -> MUST remain unverifiable / PARTIAL
    unverif_sql = (
        "SELECT "
        "COUNT(li.l_comment) FILTER (WHERE li.l_receiptdate > li.l_commitdate) AS late_lines, "
        "COUNT(*) AS total_lines, "
        "COUNT(li.l_comment) FILTER (WHERE li.l_receiptdate > li.l_commitdate) * 100.0 / NULLIF(COUNT(*), 0) AS late_rate_pct "
        "FROM lineitem li "
        "WHERE li.l_receiptdate >= DATE '1998-02-01' AND li.l_receiptdate < DATE '1998-03-01'"
    )
    b_unv = create_query_budget(session_id="s_r7_01", turn_id="t_r7_01_unv", owner_user_id="u_r7")
    pre_unv = verify_sql_pre_execution(unverif_sql, ctx)
    assert pre_unv.is_accepted and pre_unv.proof_level == "unverifiable"
    att_unv = _complete_budget_attempt(b_unv, task_id="task_1", plan_id="p_r7_01", sql=unverif_sql)
    art_unv = _run_duckdb_artifact(conn, unverif_sql, task_id="task_1", attempt_id=att_unv.attempt_id)
    ver_unv, _, _ = await verify_post_execution([art_unv], analysis_context=ctx, query_budget=b_unv, require_attempt_lineage=True)
    st_unv, rt_unv, ver_unv = evaluate_completion(analysis_context=ctx, verification=ver_unv, artifacts=[art_unv], finalize_next_checks=True)
    assert (st_unv, rt_unv, ver_unv.overall_verdict) == ("PARTIAL", "partial", "unverifiable")

@pytest.mark.asyncio
async def test_codex_g4_r7_02_rate_denominator_requires_positive_full_cohort_count_proof() -> None:
    """Reject conditional/filtered/distinct/weighted rate denominators unless full-cohort unit count is proven."""
    from decimal import Decimal

    import duckdb

    conn = duckdb.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE lineitem (
            l_orderkey INTEGER NOT NULL,
            l_partkey INTEGER NOT NULL,
            l_suppkey INTEGER NOT NULL,
            l_linenumber INTEGER NOT NULL,
            l_quantity DECIMAL(12,2) NOT NULL,
            l_returnflag VARCHAR,
            l_receiptdate DATE NOT NULL,
            l_commitdate DATE NOT NULL,
            l_comment VARCHAR
        );
        INSERT INTO lineitem VALUES
            (1, 10, 100, 1, 11.00, 'R', DATE '1998-02-03', DATE '1998-02-01', 'a'),
            (2, 11, 101, 2, 15.00, 'N', DATE '1998-02-07', DATE '1998-02-05', 'b'),
            (3, 12, 102, 1,  2.00, 'R', DATE '1998-02-10', DATE '1998-02-12', 'c'),
            (4, 13, 103, 1,  3.00, 'N', DATE '1998-02-15', DATE '1998-02-16', NULL),
            (5, 14, 104, 1,  4.00, 'N', DATE '1998-02-20', DATE '1998-02-22', 'e'),
            (6, 15, 105, 1, 99.00, 'R', DATE '1998-03-03', DATE '1998-03-01', 'f');
        """
    )

    ctx = _resolve_scope(
        "Tỷ lệ giao trễ tháng 2/1998 theo ngày nhận hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1998-02-01", end_exclusive="1998-03-01", grain="month"),
            date_role="receipt_date",
        ),
    ).context
    assert ctx is not None
    # Independent Decimal oracle on Feb 1998 rows
    row_cnt = conn.execute(
        "SELECT COUNT(*) FROM lineitem WHERE l_receiptdate >= DATE '1998-02-01' AND l_receiptdate < DATE '1998-03-01'"
    ).fetchone()[0]
    late_cnt = conn.execute(
        "SELECT COUNT(*) FROM lineitem WHERE l_receiptdate >= DATE '1998-02-01' AND l_receiptdate < DATE '1998-03-01' AND l_receiptdate > l_commitdate"
    ).fetchone()[0]
    oracle_pct = (Decimal(late_cnt) * Decimal(100) / Decimal(row_cnt)).quantize(Decimal("0.0001"))
    assert oracle_pct == Decimal("40.0000")

    num_ok = "COUNT(CASE WHEN CAST(li.l_receiptdate AS DATE) > CAST(li.l_commitdate AS DATE) THEN 1 END)"

    # 1. Valid positive full-cohort denominators
    valid_denoms = [
        "COUNT(*)",
        "COUNT(1)",
        "COUNT(li.l_orderkey)",
        "CAST(COUNT(*) AS DOUBLE)",
        "CAST(NULLIF(COUNT(*), 0) AS DOUBLE)",
        "COUNT(*) FILTER (WHERE li.l_receiptdate >= DATE '1998-02-01' AND li.l_receiptdate < DATE '1998-03-01')",
    ]
    for idx, den_expr in enumerate(valid_denoms, start=1):
        denom_sql = den_expr if "NULLIF" in den_expr else f"NULLIF(({den_expr}), 0)"
        sql = (
            f"SELECT ({num_ok}) AS late_lines, ({den_expr}) AS total_lines, "
            f"({num_ok}) * 100.0 / {denom_sql} AS late_rate_pct "
            "FROM lineitem li "
            "WHERE li.l_receiptdate >= DATE '1998-02-01' AND li.l_receiptdate < DATE '1998-03-01'"
        )
        b_ok = create_query_budget(session_id="s_r7_02", turn_id=f"t_r7_02_ok_{idx}", owner_user_id="u_r7")
        pre = verify_sql_pre_execution(sql, ctx)
        assert pre.is_accepted and pre.proof_level in {"proven_match", "equivalent_match"}, (idx, pre)
        att = _complete_budget_attempt(b_ok, task_id="task_1", plan_id="p_r7_02", sql=sql)
        art = _run_duckdb_artifact(conn, sql, task_id="task_1", attempt_id=att.attempt_id)
        ver, _, _ = await verify_post_execution([art], analysis_context=ctx, query_budget=b_ok, require_attempt_lineage=True)
        st, rt, ver = evaluate_completion(analysis_context=ctx, verification=ver, artifacts=[art], finalize_next_checks=True)
        assert (st, rt, ver.overall_verdict) == ("COMPLETED", "answer", "verified")
        assert Decimal(next(f for f in ver.facts if f.metric_or_measure == "late_delivery_rate").canonical_value or "0") == oracle_pct

    # 2. Negative contradiction controls (including exact Codex R7-02 FILTER & CASE subset denominators -> 100% / 2)
    invalid_denoms = [
        ("COUNT(*) FILTER (WHERE li.l_returnflag = 'R')", Decimal("100.0000")),
        ("COUNT(CASE WHEN li.l_returnflag = 'R' THEN 1 END)", Decimal("100.0000")),
        ("SUM(CASE WHEN li.l_returnflag = 'R' THEN 1 ELSE 0 END)", Decimal("100.0000")),
        ("COUNT(DISTINCT li.l_orderkey)", None),
        ("AVG(li.l_quantity)", None),
    ]
    for idx, (bad_den, exp_bad_pct) in enumerate(invalid_denoms, start=1):
        bad_sql = (
            f"SELECT ({num_ok}) AS late_lines, ({bad_den}) AS total_lines, "
            f"({num_ok}) * 100.0 / NULLIF(({bad_den}), 0) AS late_rate_pct "
            "FROM lineitem li "
            "WHERE li.l_receiptdate >= DATE '1998-02-01' AND li.l_receiptdate < DATE '1998-03-01'"
        )
        b_bad = create_query_budget(session_id="s_r7_02", turn_id=f"t_r7_02_bad_{idx}", owner_user_id="u_r7")
        pre_bad = verify_sql_pre_execution(bad_sql, ctx)
        assert not pre_bad.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in pre_bad.findings}, (idx, pre_bad)
        att_bad = _complete_budget_attempt(b_bad, task_id="task_1", plan_id="p_r7_02", sql=bad_sql)
        art_bad = _run_duckdb_artifact(conn, bad_sql, task_id="task_1", attempt_id=att_bad.attempt_id)
        if exp_bad_pct is not None:
            assert Decimal(str(art_bad.data[0]["late_rate_pct"])).quantize(Decimal("0.0001")) == exp_bad_pct
        ver_bad, _, _ = await verify_post_execution([art_bad], analysis_context=ctx, query_budget=b_bad, require_attempt_lineage=True)
        st_bad, rt_bad, ver_bad = evaluate_completion(analysis_context=ctx, verification=ver_bad, artifacts=[art_bad], finalize_next_checks=True)
        assert (st_bad, rt_bad) == ("PARTIAL", "partial")
        assert "WRONG_METRIC_FORMULA" in {f.code for f in ver_bad.findings}

    # 2b. Cross-period numerator/denominator mismatch when ctx has comparison period (Jan numerator / Feb denominator)
    ctx_cmp = _resolve_scope(
        "So sánh tỷ lệ giao trễ tháng 2/1998 so với tháng 1/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1998-02-01", end_exclusive="1998-03-01", grain="month"),
            baseline=BaselineDraft(kind="explicit", start="1998-01-01", end_exclusive="1998-02-01", grain="month"),
            date_role="receipt_date",
        ),
    ).context
    assert ctx_cmp is not None
    cross_period_sql = (
        "SELECT "
        "COUNT(*) FILTER (WHERE li.l_receiptdate > li.l_commitdate AND li.l_receiptdate >= DATE '1998-01-01' AND li.l_receiptdate < DATE '1998-02-01') * 100.0 / "
        "NULLIF(COUNT(*) FILTER (WHERE li.l_receiptdate >= DATE '1998-02-01' AND li.l_receiptdate < DATE '1998-03-01'), 0) AS late_rate_pct "
        "FROM lineitem li "
        "WHERE li.l_receiptdate >= DATE '1998-01-01' AND li.l_receiptdate < DATE '1998-03-01'"
    )
    pre_cross = verify_sql_pre_execution(cross_period_sql, ctx_cmp)
    assert not pre_cross.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in pre_cross.findings}

    # 3. Conservative unverifiable control: nullable COUNT(li.l_comment) denominator undercounts row 4 (50%) -> unverifiable / PARTIAL
    unv_den_sql = (
        f"SELECT ({num_ok}) AS late_lines, COUNT(li.l_comment) AS total_lines, "
        f"({num_ok}) * 100.0 / NULLIF(COUNT(li.l_comment), 0) AS late_rate_pct "
        "FROM lineitem li "
        "WHERE li.l_receiptdate >= DATE '1998-02-01' AND li.l_receiptdate < DATE '1998-03-01'"
    )
    b_unv = create_query_budget(session_id="s_r7_02", turn_id="t_r7_02_unv", owner_user_id="u_r7")
    pre_unv = verify_sql_pre_execution(unv_den_sql, ctx)
    assert pre_unv.is_accepted and pre_unv.proof_level == "unverifiable"
    att_unv = _complete_budget_attempt(b_unv, task_id="task_1", plan_id="p_r7_02", sql=unv_den_sql)
    art_unv = _run_duckdb_artifact(conn, unv_den_sql, task_id="task_1", attempt_id=att_unv.attempt_id)
    assert Decimal(str(art_unv.data[0]["late_rate_pct"])).quantize(Decimal("0.0001")) == Decimal("50.0000")
    ver_unv, _, _ = await verify_post_execution([art_unv], analysis_context=ctx, query_budget=b_unv, require_attempt_lineage=True)
    st_unv, rt_unv, ver_unv = evaluate_completion(analysis_context=ctx, verification=ver_unv, artifacts=[art_unv], finalize_next_checks=True)
    assert (st_unv, rt_unv, ver_unv.overall_verdict) == ("PARTIAL", "partial", "unverifiable")

@pytest.mark.asyncio
async def test_codex_g4_r7_03_multi_word_and_nested_entities_like_reg_air_match_by_longest_span(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Resolve multi-word domain entities like REG AIR by longest non-overlapping span without emitting nested AIR."""
    from src.agents.analytics import nodes as nodes_mod
    from src.agents.analytics.response_synthesizer import (
        ResponsePackage,
        ResponseSynthesizer,
    )
    from src.agents.analytics.verification_core.narrative import (
        _extract_domain_entities_in_text,
        _resolve_entity_spans_in_text,
    )
    from src.models.state import AnalyticsState

    # 1. Direct span resolver invariants
    assert _extract_domain_entities_in_text("REG AIR") == {"reg air"}
    assert _extract_domain_entities_in_text("REG AIR và AIR") == {"reg air", "air"}
    assert _extract_domain_entities_in_text("UNITED STATES và 1-URGENT và SM CASE") == {"united states", "1-urgent", "sm case"}
    matched_only_reg, unmatched_only_reg = _resolve_entity_spans_in_text(
        "Hạng 3: REG AIR đạt 70.15 USD", {"ship", "fob", "reg air"}
    )
    assert [t for _s, _e, t in matched_only_reg] == ["reg air"]
    assert unmatched_only_reg == set()
    # Absent AIR alone when only REG AIR exists MUST still be flagged
    matched_absent_air, unmatched_absent_air = _resolve_entity_spans_in_text(
        "Hạng 3: AIR đạt 70.15 USD", {"ship", "fob", "reg air"}
    )
    assert matched_absent_air == []
    assert unmatched_absent_air == {"air"}
    # Absent REG AIR when only AIR exists MUST NOT match substring AIR inside REG AIR
    matched_absent_reg, unmatched_absent_reg = _resolve_entity_spans_in_text(
        "Hạng 1: REG AIR đạt 10.00 USD", {"air", "mail"}
    )
    assert matched_absent_reg == []
    assert unmatched_absent_reg == {"reg air"}

    # 2. Exact Codex R7-03 presentation_node reproduction: SHIP/FOB/REG AIR July 1998 ASC top 3
    ctx_ship = _resolve_scope(
        "Top 3 phương thức vận chuyển có doanh thu thuần thấp nhất tháng 7/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            dimensions=["l_shipmode"],
            period=PeriodDraft(kind="range", start="1998-07-01", end_exclusive="1998-08-01", grain="month"),
            sort=SortDraft(by="net_revenue", direction="asc"),
            top_n=3,
        ),
    ).context
    assert ctx_ship is not None
    sql_ship = (
        "SELECT l.l_shipmode AS ship_mode, SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1998-07-01' AND o.o_orderdate < DATE '1998-08-01' "
        "GROUP BY l.l_shipmode ORDER BY net_revenue ASC LIMIT 3"
    )
    art_ship = QueryArtifact(
        task_id="task_1",
        sql=sql_ship,
        status="SUCCESS",
        columns=["ship_mode", "net_revenue"],
        data=[
            {"ship_mode": "SHIP", "net_revenue": "11.0600"},
            {"ship_mode": "FOB", "net_revenue": "40.0800"},
            {"ship_mode": "REG AIR", "net_revenue": "70.1500"},
        ],
        row_count=3,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"ship_mode": {"type": "string"}, "net_revenue": {"type": "decimal"}},
    )
    ver_ship, _, _ = await verify_post_execution([art_ship], analysis_context=ctx_ship)
    assert all(f.verdict == "verified" for f in ver_ship.facts)

    async def _run_pres(ctx_use, art_use, ver_use, pkg_use):
        monkeypatch.setattr(ResponseSynthesizer, "synthesize", AsyncMock(return_value=pkg_use))
        st_in = AnalyticsState(
            session_id="s_r7_03",
            turn_id="t_r7_03",
            question=ctx_use.original_question,
            user_role="ANALYST",
            status="COMPLETED",
            analysis_context=ctx_use.model_dump(mode="json"),
            requirements=[r.model_dump(mode="json") for r in ctx_use.requirements],
            artifacts=[art_use],
            verification=ver_use.model_copy(deep=True).model_dump(mode="json"),
        )
        comp = await nodes_mod.completion_node(st_in)
        res_state = await nodes_mod.presentation_node({**st_in, **comp})
        ver_out = AnalysisVerification.model_validate(res_state["verification"])
        return res_state["status"], res_state["response_type"], ver_out, res_state["insight"]

    # 2a. Valid REG AIR narrative -> COMPLETED / verified, findings == []
    st_ok, rt_ok, ver_ok, resp_ok = await _run_pres(
        ctx_ship,
        art_ship,
        ver_ship,
        ResponsePackage(
            session_id="s_r7_03",
            status="COMPLETED",
            direct_answer="Hạng 1: SHIP đạt 11.06 USD; Hạng 2: FOB đạt 40.08 USD; Hạng 3: REG AIR đạt 70.15 USD.",
            detailed_insight=["Thấp nhất là SHIP với 11.06 USD và hạng 3 là REG AIR với 70.15 USD."],
            next_checks=[],
        ),
    )
    assert (st_ok, rt_ok, ver_ok.overall_verdict) == ("COMPLETED", "answer", "verified")
    assert ver_ok.findings == [] and "REG AIR" in resp_ok

    # 2b. Backend fallback headline containing REG AIR also passes final narrative check cleanly
    st_fb, rt_fb, ver_fb, resp_fb = await _run_pres(
        ctx_ship,
        art_ship,
        ver_ship,
        ResponsePackage(
            session_id="s_r7_03",
            status="COMPLETED",
            direct_answer="Đã hoàn thành phân tích cho: Top 3 phương thức vận chuyển.",
            detailed_insight=[],
            next_checks=[],
        ),
    )
    assert (st_fb, rt_fb, ver_fb.overall_verdict) == ("COMPLETED", "answer", "verified")
    assert ver_fb.findings == [] and "REG AIR" in resp_fb

    # 2c. Standalone AIR claim absent from results -> MUST reject with narrative mismatch & repair away bad claim
    bad_air_ans = "Hạng 1: SHIP đạt 11.06 USD; Hạng 2: FOB đạt 40.08 USD; Hạng 3: AIR đạt 70.15 USD."
    _st_bad_air, _rt_bad, ver_bad_air, resp_bad_air = await _run_pres(
        ctx_ship,
        art_ship,
        ver_ship,
        ResponsePackage(
            session_id="s_r7_03",
            status="COMPLETED",
            direct_answer=bad_air_ans,
            detailed_insight=[],
            next_checks=[],
        ),
    )
    assert {"NARRATIVE_RANK_MISMATCH", "NARRATIVE_NUMERIC_MISMATCH"} <= {f.code for f in ver_bad_air.findings}
    assert bad_air_ans not in resp_bad_air and "REG AIR" in resp_bad_air

    # 3. Coexistence control: AIR and REG AIR both in facts + digit-prefixed/multi-word 1-URGENT / UNITED STATES
    art_both = QueryArtifact(
        task_id="task_1",
        sql=sql_ship,
        status="SUCCESS",
        columns=["ship_mode", "net_revenue"],
        data=[
            {"ship_mode": "AIR", "net_revenue": "11.0600"},
            {"ship_mode": "REG AIR", "net_revenue": "40.0800"},
            {"ship_mode": "SHIP", "net_revenue": "70.1500"},
        ],
        row_count=3,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"ship_mode": {"type": "string"}, "net_revenue": {"type": "decimal"}},
    )
    ver_both, _, _ = await verify_post_execution([art_both], analysis_context=ctx_ship)
    st_b_ok, rt_b_ok, ver_b_ok, _ = await _run_pres(
        ctx_ship,
        art_both,
        ver_both,
        ResponsePackage(
            session_id="s_r7_03",
            status="COMPLETED",
            direct_answer="Hạng 1: AIR đạt 11.06 USD; Hạng 2: REG AIR đạt 40.08 USD; Hạng 3: SHIP đạt 70.15 USD.",
            detailed_insight=[],
            next_checks=[],
        ),
    )
    assert (st_b_ok, rt_b_ok, ver_b_ok.overall_verdict) == ("COMPLETED", "answer", "verified")
    assert ver_b_ok.findings == []

    # Swapping AIR and REG AIR values MUST still fail narrative verification & replace swapped text
    swap_ans = "Hạng 1: AIR đạt 40.08 USD; Hạng 2: REG AIR đạt 11.06 USD; Hạng 3: SHIP đạt 70.15 USD."
    _st_b_swap, _rt_swap, ver_b_swap, resp_b_swap = await _run_pres(
        ctx_ship,
        art_both,
        ver_both,
        ResponsePackage(
            session_id="s_r7_03",
            status="COMPLETED",
            direct_answer=swap_ans,
            detailed_insight=[],
            next_checks=[],
        ),
    )
    assert "NARRATIVE_NUMERIC_MISMATCH" in {f.code for f in ver_b_swap.findings}
    assert swap_ans not in resp_b_swap

    # Multi-word & digit-prefixed priority ("1-URGENT", "UNITED STATES")
    ctx_prio = _resolve_scope(
        "Top 2 mức độ ưu tiên đơn hàng theo doanh thu thuần thấp nhất tháng 7/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            dimensions=["o_orderpriority"],
            period=PeriodDraft(kind="range", start="1998-07-01", end_exclusive="1998-08-01", grain="month"),
            sort=SortDraft(by="net_revenue", direction="asc"),
            top_n=2,
        ),
    ).context
    assert ctx_prio is not None
    sql_prio = (
        "SELECT o.o_orderpriority AS priority, SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1998-07-01' AND o.o_orderdate < DATE '1998-08-01' "
        "GROUP BY o.o_orderpriority ORDER BY net_revenue ASC LIMIT 2"
    )
    art_prio = QueryArtifact(
        task_id="task_1",
        sql=sql_prio,
        status="SUCCESS",
        columns=["priority", "net_revenue"],
        data=[
            {"priority": "1-URGENT", "net_revenue": "120.5000"},
            {"priority": "2-HIGH", "net_revenue": "240.7500"},
        ],
        row_count=2,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"priority": {"type": "string"}, "net_revenue": {"type": "decimal"}},
    )
    ver_prio, _, _ = await verify_post_execution([art_prio], analysis_context=ctx_prio)
    st_pr, rt_pr, ver_pr, _ = await _run_pres(
        ctx_prio,
        art_prio,
        ver_prio,
        ResponsePackage(
            session_id="s_r7_03",
            status="COMPLETED",
            direct_answer="Hạng 1: 1-URGENT đạt 120.50 USD; Hạng 2: 2-HIGH đạt 240.75 USD.",
            detailed_insight=[],
            next_checks=[],
        ),
    )
    assert (st_pr, rt_pr, ver_pr.overall_verdict) == ("COMPLETED", "answer", "verified")
    assert ver_pr.findings == []

@pytest.mark.asyncio
async def test_codex_g4_r8_01_in_list_and_membership_require_total_operand_proof() -> None:
    """Reject or downgrade IN-list/equality predicates unless EVERY operand and the full set are proven."""
    from datetime import date
    from decimal import ROUND_HALF_UP, Decimal

    import duckdb

    rows_seed = [
        # August 1998 (6 rows -> 2 returned = 33.3333%)
        (101, 1, "R", "F", "AUTOMOBILE", "ASIA", date(1998, 8, 2)),
        (102, 1, "N", "O", "BUILDING", "ASIA", date(1998, 8, 5)),
        (103, 1, "A", "F", "AUTOMOBILE", "ASIA", date(1998, 8, 9)),
        (104, 1, "R", "F", "BUILDING", "ASIA", date(1998, 8, 12)),
        (105, 1, "N", "O", "AUTOMOBILE", "EUROPE", date(1998, 8, 19)),
        (106, 1, "A", "F", "MACHINERY", "ASIA", date(1998, 8, 24)),
        # Out-of-period September 1998 row
        (107, 1, "R", "F", "AUTOMOBILE", "ASIA", date(1998, 9, 1)),
        # June 1996 (7 rows -> 2 returned = 28.5714%)
        (201, 1, "R", "F", "AUTOMOBILE", "ASIA", date(1996, 6, 3)),
        (202, 1, "N", "O", "BUILDING", "ASIA", date(1996, 6, 6)),
        (203, 1, "A", "F", "AUTOMOBILE", "ASIA", date(1996, 6, 9)),
        (204, 1, "R", "F", "BUILDING", "EUROPE", date(1996, 6, 12)),
        (205, 1, "N", "O", "AUTOMOBILE", "ASIA", date(1996, 6, 15)),
        (206, 1, "A", "F", "BUILDING", "ASIA", date(1996, 6, 18)),
        (207, 1, "N", "O", "AUTOMOBILE", "ASIA", date(1996, 6, 21)),
    ]

    def _oracle_pct(start_d: date, end_d: date) -> Decimal:
        in_period = [r for r in rows_seed if start_d <= r[6] < end_d]
        ret = sum(1 for r in in_period if r[2] == "R")
        return (Decimal(ret) * Decimal(100) / Decimal(len(in_period))).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )

    oracle_aug98 = _oracle_pct(date(1998, 8, 1), date(1998, 9, 1))
    oracle_jun96 = _oracle_pct(date(1996, 6, 1), date(1996, 7, 1))
    assert oracle_aug98 == Decimal("33.3333")
    assert oracle_jun96 == Decimal("28.5714")

    conn = duckdb.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE lineitem (
            l_orderkey INTEGER NOT NULL,
            l_linenumber INTEGER NOT NULL,
            l_returnflag VARCHAR,
            l_linestatus VARCHAR,
            l_shipdate DATE NOT NULL
        );
        CREATE TABLE orders (
            o_orderkey INTEGER NOT NULL,
            o_custkey INTEGER NOT NULL,
            o_orderdate DATE NOT NULL
        );
        CREATE TABLE customer (
            c_custkey INTEGER NOT NULL,
            c_mktsegment VARCHAR,
            c_nationkey INTEGER NOT NULL
        );
        CREATE TABLE nation (
            n_nationkey INTEGER NOT NULL,
            n_regionkey INTEGER NOT NULL
        );
        CREATE TABLE region (
            r_regionkey INTEGER NOT NULL,
            r_name VARCHAR
        );
        """
    )
    region_ids = {"ASIA": 2, "EUROPE": 3}
    for ok, ln, rf, ls, seg, rname, sdt in rows_seed:
        rk = region_ids[rname]
        conn.execute("INSERT INTO lineitem VALUES (?, ?, ?, ?, ?)", [ok, ln, rf, ls, sdt])
        conn.execute("INSERT INTO orders VALUES (?, ?, ?)", [ok, ok * 10, sdt])
        conn.execute("INSERT INTO customer VALUES (?, ?, ?)", [ok * 10, seg, rk])
    for rname, rk in region_ids.items():
        conn.execute("INSERT INTO nation VALUES (?, ?)", [rk, rk])
        conn.execute("INSERT INTO region VALUES (?, ?)", [rk, rname])

    ctx_aug98 = _resolve_scope(
        "Tỷ lệ dòng hàng hoàn trả tháng 8/1998 theo ngày giao",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            period=PeriodDraft(kind="range", start="1998-08-01", end_exclusive="1998-09-01", grain="month"),
            date_role="ship_date",
        ),
    ).context
    ctx_jun96 = _resolve_scope(
        "Tỷ lệ dòng hàng hoàn trả tháng 6/1996 theo ngày giao",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            period=PeriodDraft(kind="range", start="1996-06-01", end_exclusive="1996-07-01", grain="month"),
            date_role="ship_date",
        ),
    ).context
    assert ctx_aug98 is not None and ctx_jun96 is not None

    # 1. Valid positive IN / constant-folding controls across CASE, IF, FILTER and 2 periods/aliases
    valid_specs = [
        ("aug98_case_dup", ctx_aug98, "zz", "1998-08-01", "1998-09-01", oracle_aug98, "COUNT(CASE WHEN zz.l_returnflag IN ('R', 'R') THEN 1 END)"),
        ("aug98_filter_upper", ctx_aug98, "zz", "1998-08-01", "1998-09-01", oracle_aug98, "COUNT(*) FILTER (WHERE zz.l_returnflag IN ('R', UPPER('r')))"),
        ("aug98_if_dpipe", ctx_aug98, "zz", "1998-08-01", "1998-09-01", oracle_aug98, "SUM(IF(zz.l_returnflag IN ('R' || ''), 1, 0))"),
        ("jun96_concat_cast", ctx_jun96, "li96", "1996-06-01", "1996-07-01", oracle_jun96, "COUNT(CASE WHEN li96.l_returnflag IN (CONCAT('R', ''), CAST('R' AS VARCHAR), TRIM(' R ')) THEN 1 END)"),
        ("jun96_eq_upper", ctx_jun96, "li96", "1996-06-01", "1996-07-01", oracle_jun96, "COUNT(*) FILTER (WHERE li96.l_returnflag = UPPER('r'))"),
    ]
    for idx, (tag, ctx_cur, alias, p_lo, p_hi, oracle_val, num_expr) in enumerate(valid_specs, start=1):
        sql_ok = (
            f"SELECT ({num_expr}) AS returned_lines, COUNT(*) AS total_lines, "
            f"({num_expr}) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct "
            f"FROM lineitem {alias} "
            f"WHERE {alias}.l_shipdate >= DATE '{p_lo}' AND {alias}.l_shipdate < DATE '{p_hi}'"
        )
        b_ok = create_query_budget(session_id="s_r8_01", turn_id=f"t_r8_ok_{tag}_{idx}", owner_user_id="u_r8")
        pre_ok = verify_sql_pre_execution(sql_ok, ctx_cur)
        assert pre_ok.is_accepted and pre_ok.proof_level == "equivalent_match", (tag, pre_ok)
        att_ok = _complete_budget_attempt(b_ok, task_id="task_1", plan_id="p_r8_01", sql=sql_ok)
        art_ok = _run_duckdb_artifact(conn, sql_ok, task_id="task_1", attempt_id=att_ok.attempt_id)
        ver_ok, _, _ = await verify_post_execution([art_ok], analysis_context=ctx_cur, query_budget=b_ok, require_attempt_lineage=True)
        rate_facts = [f for f in ver_ok.facts if f.metric_or_measure == "returned_line_rate"]
        assert len(rate_facts) == 1 and rate_facts[0].verdict == "verified"
        assert Decimal(rate_facts[0].canonical_value or "0") == oracle_val
        st_ok, rt_ok, ver_ok = evaluate_completion(analysis_context=ctx_cur, verification=ver_ok, artifacts=[art_ok], finalize_next_checks=True)
        assert (st_ok, rt_ok, ver_ok.overall_verdict) == ("COMPLETED", "answer", "verified")
        assert ver_ok.findings == []

    # 2. Provably wrong/widened IN-list & equality numerators (incl. Codex & reviewer repros) -> MUST reject
    bad_specs = [
        ("aug98_col_op_case", ctx_aug98, "zz", "1998-08-01", "1998-09-01", "COUNT(CASE WHEN zz.l_returnflag IN ('R', zz.l_returnflag) THEN 1 END)", Decimal("100.0000")),
        ("aug98_col_op_filter", ctx_aug98, "zz", "1998-08-01", "1998-09-01", "COUNT(*) FILTER (WHERE zz.l_returnflag IN ('R', zz.l_returnflag))", Decimal("100.0000")),
        ("aug98_upper_n_if", ctx_aug98, "zz", "1998-08-01", "1998-09-01", "SUM(IF(zz.l_returnflag IN ('R', UPPER('n')), 1, 0))", Decimal("66.6667")),
        ("jun96_col_op", ctx_jun96, "li96", "1996-06-01", "1996-07-01", "COUNT(CASE WHEN li96.l_returnflag IN ('R', li96.l_returnflag) THEN 1 END)", Decimal("100.0000")),
        ("jun96_dpipe_n", ctx_jun96, "li96", "1996-06-01", "1996-07-01", "COUNT(*) FILTER (WHERE li96.l_returnflag IN ('R', 'N' || ''))", Decimal("71.4286")),
        ("aug98_concat_a", ctx_aug98, "zz", "1998-08-01", "1998-09-01", "COUNT(CASE WHEN zz.l_returnflag IN ('R', CONCAT('A', '')) THEN 1 END)", Decimal("66.6667")),
        ("aug98_wrong_only_n", ctx_aug98, "zz", "1998-08-01", "1998-09-01", "COUNT(CASE WHEN zz.l_returnflag IN ('N') THEN 1 END)", Decimal("33.3333")),
        ("aug98_null_only", ctx_aug98, "zz", "1998-08-01", "1998-09-01", "COUNT(CASE WHEN zz.l_returnflag IN (NULL) THEN 1 END)", Decimal("0.0000")),
        ("aug98_lowercase_r", ctx_aug98, "zz", "1998-08-01", "1998-09-01", "COUNT(CASE WHEN zz.l_returnflag IN ('r') THEN 1 END)", Decimal("0.0000")),
        ("aug98_eq_lowercase_r", ctx_aug98, "zz", "1998-08-01", "1998-09-01", "COUNT(CASE WHEN zz.l_returnflag = 'r' THEN 1 END)", Decimal("0.0000")),
    ]
    for idx, (tag, ctx_cur, alias, p_lo, p_hi, bad_num, expected_bad_pct) in enumerate(bad_specs, start=1):
        bad_sql = (
            f"SELECT ({bad_num}) AS returned_lines, COUNT(*) AS total_lines, "
            f"({bad_num}) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct "
            f"FROM lineitem {alias} "
            f"WHERE {alias}.l_shipdate >= DATE '{p_lo}' AND {alias}.l_shipdate < DATE '{p_hi}'"
        )
        b_bad = create_query_budget(session_id="s_r8_01", turn_id=f"t_r8_bad_{tag}_{idx}", owner_user_id="u_r8")
        pre_bad = verify_sql_pre_execution(bad_sql, ctx_cur)
        assert not pre_bad.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in pre_bad.findings}, (tag, pre_bad)
        att_bad = _complete_budget_attempt(b_bad, task_id="task_1", plan_id="p_r8_01", sql=bad_sql)
        art_bad = _run_duckdb_artifact(conn, bad_sql, task_id="task_1", attempt_id=att_bad.attempt_id)
        assert Decimal(str(art_bad.data[0]["returned_rate_pct"])).quantize(Decimal("0.0001")) == expected_bad_pct, tag
        ver_bad, _, _ = await verify_post_execution([art_bad], analysis_context=ctx_cur, query_budget=b_bad, require_attempt_lineage=True)
        assert not any(f.metric_or_measure == "returned_line_rate" and f.verdict == "verified" for f in ver_bad.facts), tag
        st_bad, rt_bad, ver_bad = evaluate_completion(analysis_context=ctx_cur, verification=ver_bad, artifacts=[art_bad], finalize_next_checks=True)
        assert (st_bad, rt_bad) == ("PARTIAL", "partial"), tag
        assert "WRONG_METRIC_FORMULA" in {f.code for f in ver_bad.findings}, tag

    # 3. Unresolved/unproven IN operands -> MUST NOT get equivalent_match / verified (remain unverifiable -> PARTIAL)
    unverif_specs = [
        ("in_bad_cast", "COUNT(CASE WHEN zz.l_returnflag IN ('R', CAST(1 AS VARCHAR)) THEN 1 END)"),
        ("in_with_null", "COUNT(CASE WHEN zz.l_returnflag IN ('R', NULL) THEN 1 END)"),
        ("in_subquery", "COUNT(CASE WHEN zz.l_returnflag IN (SELECT 'R') THEN 1 END)"),
        ("in_values", "COUNT(CASE WHEN zz.l_returnflag IN (VALUES ('R')) THEN 1 END)"),
        ("in_other_col", "COUNT(CASE WHEN zz.l_returnflag IN ('R', zz.l_linestatus) THEN 1 END)"),
    ]
    for idx, (tag, unv_num) in enumerate(unverif_specs, start=1):
        unv_sql = (
            f"SELECT ({unv_num}) AS returned_lines, COUNT(*) AS total_lines, "
            f"({unv_num}) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct "
            "FROM lineitem zz "
            "WHERE zz.l_shipdate >= DATE '1998-08-01' AND zz.l_shipdate < DATE '1998-09-01'"
        )
        b_unv = create_query_budget(session_id="s_r8_01", turn_id=f"t_r8_unv_{tag}_{idx}", owner_user_id="u_r8")
        pre_unv = verify_sql_pre_execution(unv_sql, ctx_aug98)
        assert pre_unv.is_accepted and pre_unv.proof_level == "unverifiable", (tag, pre_unv)
        att_unv = _complete_budget_attempt(b_unv, task_id="task_1", plan_id="p_r8_01", sql=unv_sql)
        art_unv = _run_duckdb_artifact(conn, unv_sql, task_id="task_1", attempt_id=att_unv.attempt_id)
        ver_unv, _, _ = await verify_post_execution([art_unv], analysis_context=ctx_aug98, query_budget=b_unv, require_attempt_lineage=True)
        assert not any(f.metric_or_measure == "returned_line_rate" and f.verdict == "verified" for f in ver_unv.facts), tag
        st_unv, rt_unv, ver_unv = evaluate_completion(analysis_context=ctx_aug98, verification=ver_unv, artifacts=[art_unv], finalize_next_checks=True)
        assert (st_unv, rt_unv, ver_unv.overall_verdict) == ("PARTIAL", "partial", "unverifiable"), tag

    # 4. Sibling scope-filter & cohort-predicate helpers (_verify_conjunctive_scope_filter & _match_ctx_filter_signature)
    ctx_auto = _resolve_scope(
        "Tỷ lệ dòng hàng hoàn trả phân khúc AUTOMOBILE tháng 8/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            period=PeriodDraft(kind="range", start="1998-08-01", end_exclusive="1998-09-01", grain="month"),
            date_role="ship_date",
            filters=[FilterDraft(column="c_mktsegment", operator="eq", value="AUTOMOBILE")],
        ),
    ).context
    ctx_multi_seg = _resolve_scope(
        "Tỷ lệ dòng hàng hoàn trả nhóm AUTOMOBILE và BUILDING tháng 8/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            period=PeriodDraft(kind="range", start="1998-08-01", end_exclusive="1998-09-01", grain="month"),
            date_role="ship_date",
            filters=[FilterDraft(column="c_mktsegment", operator="in", values=["AUTOMOBILE", "BUILDING"])],
        ),
    ).context
    assert ctx_auto is not None and ctx_multi_seg is not None

    # 4a. Widened WHERE c_mktsegment IN ('AUTOMOBILE', c_mktsegment) / IN ('AUTOMOBILE', UPPER('building')) / lowercase / strict subset
    for ctx_flt, bad_where, exp_code in [
        (ctx_auto, "c.c_mktsegment IN ('AUTOMOBILE', c.c_mktsegment)", "CONTRADICTORY_SCOPE_FILTER"),
        (ctx_auto, "c.c_mktsegment IN ('AUTOMOBILE', UPPER('building'))", "CONTRADICTORY_SCOPE_FILTER"),
        (ctx_auto, "c.c_mktsegment = 'automobile'", "WRONG_SCOPE_FILTER"),
        (ctx_multi_seg, "c.c_mktsegment = 'AUTOMOBILE'", "WRONG_SCOPE_FILTER"),
    ]:
        sql_w = (
            "SELECT COUNT(CASE WHEN zz.l_returnflag = 'R' THEN 1 END) AS returned_lines, COUNT(*) AS total_lines, "
            "COUNT(CASE WHEN zz.l_returnflag = 'R' THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct "
            "FROM lineitem zz "
            "JOIN orders o ON zz.l_orderkey = o.o_orderkey "
            "JOIN customer c ON o.o_custkey = c.c_custkey "
            f"WHERE zz.l_shipdate >= DATE '1998-08-01' AND zz.l_shipdate < DATE '1998-09-01' AND {bad_where}"
        )
        pre_w = verify_sql_pre_execution(sql_w, ctx_flt)
        assert not pre_w.is_accepted and exp_code in {f.code for f in pre_w.findings}, (bad_where, pre_w)

    # 4b. Unproven WHERE IN ('AUTOMOBILE', CAST(1 AS VARCHAR)) / IN ('AUTOMOBILE', NULL) -> unverifiable scope filter
    for unv_where in [
        "c.c_mktsegment IN ('AUTOMOBILE', CAST(1 AS VARCHAR))",
        "c.c_mktsegment IN ('AUTOMOBILE', NULL)",
    ]:
        sql_uw = (
            "SELECT COUNT(CASE WHEN zz.l_returnflag = 'R' THEN 1 END) AS returned_lines, COUNT(*) AS total_lines, "
            "COUNT(CASE WHEN zz.l_returnflag = 'R' THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct "
            "FROM lineitem zz "
            "JOIN orders o ON zz.l_orderkey = o.o_orderkey "
            "JOIN customer c ON o.o_custkey = c.c_custkey "
            f"WHERE zz.l_shipdate >= DATE '1998-08-01' AND zz.l_shipdate < DATE '1998-09-01' AND {unv_where}"
        )
        pre_uw = verify_sql_pre_execution(sql_uw, ctx_auto)
        assert pre_uw.is_accepted and pre_uw.proof_level == "unverifiable", (unv_where, pre_uw)

    # 4c. Cohort filter parity inside numerator conditional expression
    sql_num_good_filter = (
        "SELECT COUNT(CASE WHEN zz.l_returnflag = 'R' AND c.c_mktsegment IN ('AUTOMOBILE', UPPER('automobile')) THEN 1 END) AS returned_lines, "
        "COUNT(*) AS total_lines, "
        "COUNT(CASE WHEN zz.l_returnflag = 'R' AND c.c_mktsegment IN ('AUTOMOBILE', UPPER('automobile')) THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct "
        "FROM lineitem zz "
        "JOIN orders o ON zz.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE zz.l_shipdate >= DATE '1998-08-01' AND zz.l_shipdate < DATE '1998-09-01' AND c.c_mktsegment = UPPER('automobile')"
    )
    pre_ng = verify_sql_pre_execution(sql_num_good_filter, ctx_auto)
    assert pre_ng.is_accepted and pre_ng.proof_level == "equivalent_match", pre_ng

    for bad_num_flt in [
        "c.c_mktsegment IN ('AUTOMOBILE', UPPER('building'))",
        "c.c_mktsegment IN ('AUTOMOBILE', c.c_mktsegment)",
    ]:
        sql_num_bad_filter = (
            f"SELECT COUNT(CASE WHEN zz.l_returnflag = 'R' AND {bad_num_flt} THEN 1 END) AS returned_lines, "
            "COUNT(CASE WHEN c.c_mktsegment = UPPER('automobile') THEN 1 END) AS total_lines, "
            f"COUNT(CASE WHEN zz.l_returnflag = 'R' AND {bad_num_flt} THEN 1 END) * 100.0 "
            "/ NULLIF(COUNT(CASE WHEN c.c_mktsegment = UPPER('automobile') THEN 1 END), 0) AS returned_rate_pct "
            "FROM lineitem zz "
            "JOIN orders o ON zz.l_orderkey = o.o_orderkey "
            "JOIN customer c ON o.o_custkey = c.c_custkey "
            "WHERE zz.l_shipdate >= DATE '1998-08-01' AND zz.l_shipdate < DATE '1998-09-01'"
        )
        pre_nb = verify_sql_pre_execution(sql_num_bad_filter, ctx_auto)
        assert not pre_nb.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in pre_nb.findings}, (bad_num_flt, pre_nb)

    sql_num_contradict_with_outer = (
        "SELECT COUNT(CASE WHEN zz.l_returnflag = 'R' AND c.c_mktsegment = UPPER('building') THEN 1 END) AS returned_lines, "
        "COUNT(*) AS total_lines, "
        "COUNT(CASE WHEN zz.l_returnflag = 'R' AND c.c_mktsegment = UPPER('building') THEN 1 END) * 100.0 "
        "/ NULLIF(COUNT(*), 0) AS returned_rate_pct "
        "FROM lineitem zz "
        "JOIN orders o ON zz.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE zz.l_shipdate >= DATE '1998-08-01' AND zz.l_shipdate < DATE '1998-09-01' AND c.c_mktsegment = UPPER('automobile')"
    )
    pre_nc = verify_sql_pre_execution(sql_num_contradict_with_outer, ctx_auto)
    assert not pre_nc.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in pre_nc.findings}, pre_nc

@pytest.mark.asyncio
async def test_codex_g4_r9_01_negative_scope_filters_and_unverifiable_cohort_parity() -> None:
    """Verify negative scope filters (`not_in`/`neq`) and strict auxiliary-column vs ratio-only `unverifiable` parity."""
    from datetime import date
    from decimal import ROUND_HALF_UP, Decimal

    import duckdb

    rows_seed = [
        # Cohort A: June 1994 (8 rows; 4 MACHINERY, 4 HOUSEHOLD; non-HOUSEHOLD returned = 3/4 = 75.0000%)
        (340, 1, "R", Decimal("100.00"), Decimal("0.10"), "MACHINERY", date(1994, 6, 2)),
        (341, 1, "N", Decimal("200.00"), Decimal("0.05"), "MACHINERY", date(1994, 6, 3)),
        (342, 1, "R", Decimal("150.00"), Decimal("0.00"), "MACHINERY", date(1994, 6, 4)),
        (343, 1, "R", Decimal("80.00"), Decimal("0.20"), "MACHINERY", date(1994, 6, 5)),
        (344, 1, "R", Decimal("50.00"), Decimal("0.10"), "HOUSEHOLD", date(1994, 6, 6)),
        (345, 1, "N", Decimal("60.00"), Decimal("0.00"), "HOUSEHOLD", date(1994, 6, 7)),
        (346, 1, "R", Decimal("70.00"), Decimal("0.05"), "HOUSEHOLD", date(1994, 6, 8)),
        (347, 1, "N", Decimal("90.00"), Decimal("0.10"), "HOUSEHOLD", date(1994, 6, 9)),
        # Out-of-period row
        (348, 1, "R", Decimal("999.00"), Decimal("0.00"), "MACHINERY", date(1994, 7, 1)),
        # Cohort B: October 1997 (9 rows; excluding AUTOMOBILE & FURNITURE leaves 6 rows with 4 'R' -> 4/6 = 66.6667%)
        (701, 1, "R", Decimal("120.00"), Decimal("0.10"), "BUILDING", date(1997, 10, 2)),
        (702, 1, "N", Decimal("80.00"), Decimal("0.00"), "BUILDING", date(1997, 10, 5)),
        (703, 1, "R", Decimal("200.00"), Decimal("0.05"), "MACHINERY", date(1997, 10, 8)),
        (704, 1, "R", Decimal("150.00"), Decimal("0.20"), "BUILDING", date(1997, 10, 11)),
        (705, 1, "A", Decimal("300.00"), Decimal("0.10"), "MACHINERY", date(1997, 10, 14)),
        (706, 1, "R", Decimal("90.00"), Decimal("0.00"), "MACHINERY", date(1997, 10, 17)),
        (707, 1, "N", Decimal("40.00"), Decimal("0.00"), "AUTOMOBILE", date(1997, 10, 20)),
        (708, 1, "A", Decimal("60.00"), Decimal("0.10"), "FURNITURE", date(1997, 10, 23)),
        (709, 1, "N", Decimal("70.00"), Decimal("0.05"), "AUTOMOBILE", date(1997, 10, 26)),
    ]

    def _oracle_stats(start_d: date, end_d: date, excl_segs: set[str]) -> tuple[Decimal, Decimal]:
        cohort = [r for r in rows_seed if start_d <= r[6] < end_d and r[5] not in excl_segs]
        ret_cnt = sum(1 for r in cohort if r[2] == "R")
        rate = (Decimal(ret_cnt) * Decimal(100) / Decimal(len(cohort))).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
        net_rev = sum((r[3] * (Decimal(1) - r[4])) for r in cohort).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        return rate, net_rev

    oracle_jun94_rate, _ = _oracle_stats(date(1994, 6, 1), date(1994, 7, 1), {"HOUSEHOLD"})
    oracle_oct97_rate, oracle_oct97_rev = _oracle_stats(
        date(1997, 10, 1), date(1997, 11, 1), {"AUTOMOBILE", "FURNITURE"}
    )
    assert oracle_jun94_rate == Decimal("75.0000")
    assert oracle_oct97_rate == Decimal("66.6667")

    conn = duckdb.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE base_lineitem (
            l_orderkey INTEGER NOT NULL,
            l_linenumber INTEGER NOT NULL,
            l_quantity DECIMAL(12,2) NOT NULL,
            l_extendedprice DECIMAL(12,2) NOT NULL,
            l_discount DECIMAL(12,2) NOT NULL,
            l_returnflag VARCHAR,
            l_shipdate DATE NOT NULL
        );
        CREATE TABLE base_orders (
            o_orderkey INTEGER NOT NULL,
            o_custkey INTEGER NOT NULL,
            o_orderdate DATE NOT NULL
        );
        CREATE TABLE base_customer (
            c_custkey INTEGER NOT NULL,
            c_mktsegment VARCHAR
        );
        CREATE VIEW lineitem AS SELECT * FROM base_lineitem;
        CREATE VIEW orders AS SELECT * FROM base_orders;
        CREATE VIEW customer AS SELECT * FROM base_customer;
        """
    )
    for ok, ln, rf, extp, disc, seg, sdt in rows_seed:
        conn.execute(
            "INSERT INTO base_lineitem VALUES (?, ?, ?, ?, ?, ?, ?)",
            [ok, ln, Decimal(1), extp, disc, rf, sdt],
        )
        conn.execute("INSERT INTO base_orders VALUES (?, ?, ?)", [ok, ok * 10, sdt])
        conn.execute("INSERT INTO base_customer VALUES (?, ?)", [ok * 10, seg])

    ctx_not_in_hh = _resolve_scope(
        "Tỷ lệ dòng hàng hoàn trả tháng 6/1994 loại trừ HOUSEHOLD",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            date_role="ship_date",
            period=PeriodDraft(kind="range", start="1994-06-01", end_exclusive="1994-07-01", grain="month"),
            filters=[FilterDraft(column="customer.c_mktsegment", operator="not_in", values=["HOUSEHOLD"])],
        ),
    ).context
    ctx_neq_hh = _resolve_scope(
        "Tỷ lệ dòng hàng hoàn trả tháng 6/1994 khác HOUSEHOLD",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            date_role="ship_date",
            period=PeriodDraft(kind="range", start="1994-06-01", end_exclusive="1994-07-01", grain="month"),
            filters=[FilterDraft(column="customer.c_mktsegment", operator="neq", value="HOUSEHOLD")],
        ),
    ).context
    ctx_eq_mach = _resolve_scope(
        "Tỷ lệ dòng hàng hoàn trả tháng 6/1994 phân khúc MACHINERY",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            date_role="ship_date",
            period=PeriodDraft(kind="range", start="1994-06-01", end_exclusive="1994-07-01", grain="month"),
            filters=[FilterDraft(column="customer.c_mktsegment", operator="eq", value="MACHINERY")],
        ),
    ).context
    ctx_oct97_excl_two = _resolve_scope(
        "Tỷ lệ dòng hàng hoàn trả tháng 10/1997 trừ AUTOMOBILE và FURNITURE",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            date_role="ship_date",
            period=PeriodDraft(kind="range", start="1997-10-01", end_exclusive="1997-11-01", grain="month"),
            filters=[
                FilterDraft(
                    column="customer.c_mktsegment",
                    operator="not_in",
                    values=["AUTOMOBILE", "FURNITURE"],
                )
            ],
        ),
    ).context
    ctx_oct97_rev_excl = _resolve_scope(
        "Doanh thu thuần tháng 10/1997 trừ AUTOMOBILE và FURNITURE",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            date_role="ship_date",
            period=PeriodDraft(kind="range", start="1997-10-01", end_exclusive="1997-11-01", grain="month"),
            filters=[
                FilterDraft(
                    column="customer.c_mktsegment",
                    operator="not_in",
                    values=["AUTOMOBILE", "FURNITURE"],
                )
            ],
        ),
    ).context
    assert all(
        c is not None
        for c in (ctx_not_in_hh, ctx_neq_hh, ctx_eq_mach, ctx_oct97_excl_two, ctx_oct97_rev_excl)
    )
    assert ctx_not_in_hh and ctx_neq_hh and ctx_eq_mach and ctx_oct97_excl_two and ctx_oct97_rev_excl

    # 1. Valid negative & double-negation equivalents across WHERE, numerator, denominator, and FILTER/CASE branches
    valid_rate_cases = [
        (
            "notin_where",
            ctx_not_in_hh,
            "xx",
            "oo",
            "cc",
            "1994-06-01",
            "1994-07-01",
            oracle_jun94_rate,
            (
                "COUNT(*) FILTER (WHERE xx.l_returnflag = 'R') AS returned_lines, COUNT(*) AS total_lines, "
                "COUNT(*) FILTER (WHERE xx.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct"
            ),
            "AND cc.c_mktsegment NOT IN ('HOUSEHOLD')",
        ),
        (
            "notin_upper_where_and_num_den",
            ctx_not_in_hh,
            "xx",
            "oo",
            "cc",
            "1994-06-01",
            "1994-07-01",
            oracle_jun94_rate,
            (
                "COUNT(*) FILTER (WHERE xx.l_returnflag = 'R' AND cc.c_mktsegment NOT IN (UPPER('household'))) AS returned_lines, "
                "COUNT(*) FILTER (WHERE cc.c_mktsegment <> 'HOUSEHOLD') AS total_lines, "
                "COUNT(*) FILTER (WHERE xx.l_returnflag = 'R' AND cc.c_mktsegment NOT IN (UPPER('household'))) * 100.0 "
                "/ NULLIF(COUNT(*) FILTER (WHERE cc.c_mktsegment <> 'HOUSEHOLD'), 0) AS returned_rate_pct"
            ),
            "AND NOT (cc.c_mktsegment = 'HOUSEHOLD')",
        ),
        (
            "notin_branch_only_num_den",
            ctx_not_in_hh,
            "xx",
            "oo",
            "cc",
            "1994-06-01",
            "1994-07-01",
            oracle_jun94_rate,
            (
                "COUNT(*) FILTER (WHERE xx.l_returnflag = 'R' AND cc.c_mktsegment NOT IN ('HOUSEHOLD')) * 100.0 "
                "/ NULLIF(COUNT(*) FILTER (WHERE cc.c_mktsegment NOT IN ('HOUSEHOLD')), 0) AS returned_rate_pct"
            ),
            "",
        ),
        (
            "neq_where_and_repeat_num",
            ctx_neq_hh,
            "xx",
            "oo",
            "cc",
            "1994-06-01",
            "1994-07-01",
            oracle_jun94_rate,
            (
                "COUNT(*) FILTER (WHERE xx.l_returnflag = 'R' AND cc.c_mktsegment <> 'HOUSEHOLD') AS returned_lines, "
                "COUNT(*) AS total_lines, "
                "COUNT(*) FILTER (WHERE xx.l_returnflag = 'R' AND cc.c_mktsegment <> 'HOUSEHOLD') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct"
            ),
            "AND cc.c_mktsegment <> 'HOUSEHOLD'",
        ),
        (
            "neq_matched_by_notin",
            ctx_neq_hh,
            "xx",
            "oo",
            "cc",
            "1994-06-01",
            "1994-07-01",
            oracle_jun94_rate,
            "COUNT(CASE WHEN xx.l_returnflag = 'R' THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
            "AND cc.c_mktsegment NOT IN ('HOUSEHOLD')",
        ),
        (
            "oct97_multi_notin_de_morgan",
            ctx_oct97_excl_two,
            "li97",
            "o97",
            "c97",
            "1997-10-01",
            "1997-11-01",
            oracle_oct97_rate,
            (
                "COUNT(*) FILTER (WHERE li97.l_returnflag = 'R' AND c97.c_mktsegment <> 'AUTOMOBILE' AND c97.c_mktsegment <> 'FURNITURE') AS returned_lines, "
                "COUNT(*) AS total_lines, "
                "COUNT(*) FILTER (WHERE li97.l_returnflag = 'R' AND c97.c_mktsegment <> 'AUTOMOBILE' AND c97.c_mktsegment <> 'FURNITURE') * 100.0 "
                "/ NULLIF(COUNT(*), 0) AS returned_rate_pct"
            ),
            "AND NOT (c97.c_mktsegment = 'AUTOMOBILE' OR c97.c_mktsegment = 'FURNITURE')",
        ),
        (
            "double_neg_eq_machinery",
            ctx_eq_mach,
            "xx",
            "oo",
            "cc",
            "1994-06-01",
            "1994-07-01",
            oracle_jun94_rate,
            (
                "COUNT(*) FILTER (WHERE xx.l_returnflag = 'R' AND NOT (cc.c_mktsegment <> 'MACHINERY')) AS returned_lines, "
                "COUNT(*) AS total_lines, "
                "COUNT(*) FILTER (WHERE xx.l_returnflag = 'R' AND NOT (cc.c_mktsegment NOT IN ('MACHINERY'))) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct"
            ),
            "AND NOT (cc.c_mktsegment <> 'MACHINERY')",
        ),
    ]
    for idx, (tag, ctx_cur, l_al, o_al, c_al, p_lo, p_hi, oracle_val, select_cols, extra_where) in enumerate(valid_rate_cases, start=1):
        sql_ok = (
            f"SELECT {select_cols} "
            f"FROM lineitem {l_al} "
            f"JOIN orders {o_al} ON {l_al}.l_orderkey = {o_al}.o_orderkey "
            f"JOIN customer {c_al} ON {o_al}.o_custkey = {c_al}.c_custkey "
            f"WHERE {l_al}.l_shipdate >= DATE '{p_lo}' AND {l_al}.l_shipdate < DATE '{p_hi}' {extra_where}"
        )
        b_ok = create_query_budget(session_id="s_r9_01", turn_id=f"t_r9_ok_{tag}_{idx}", owner_user_id="u_r9")
        pre_ok = verify_sql_pre_execution(sql_ok, ctx_cur)
        assert pre_ok.is_accepted and pre_ok.proof_level == "equivalent_match", (tag, pre_ok)
        att_ok = _complete_budget_attempt(b_ok, task_id="metric_new", plan_id="p_r9_01", sql=sql_ok)
        art_ok = _run_duckdb_artifact(conn, sql_ok, task_id="metric_new", attempt_id=att_ok.attempt_id)
        ver_ok, _, _ = await verify_post_execution([art_ok], analysis_context=ctx_cur, query_budget=b_ok, require_attempt_lineage=True)
        rate_facts = [f for f in ver_ok.facts if f.metric_or_measure == "returned_line_rate"]
        assert len(rate_facts) == 1 and rate_facts[0].verdict == "verified", (tag, ver_ok)
        assert Decimal(rate_facts[0].canonical_value or "0") == oracle_val, tag
        st_ok, rt_ok, ver_ok = evaluate_completion(analysis_context=ctx_cur, verification=ver_ok, artifacts=[art_ok], finalize_next_checks=True)
        assert (st_ok, rt_ok, ver_ok.overall_verdict) == ("COMPLETED", "answer", "verified"), tag
        assert ver_ok.findings == [], tag

    # Valid SUM net_revenue FILTER + WHERE with multi-value not_in
    sql_rev_excl = (
        "SELECT SUM(li97.l_extendedprice * (1 - li97.l_discount)) "
        "FILTER (WHERE li97.l_shipdate >= DATE '1997-10-01' AND li97.l_shipdate < DATE '1997-11-01' "
        "AND c97.c_mktsegment NOT IN ('AUTOMOBILE', 'FURNITURE')) AS net_revenue "
        "FROM lineitem li97 "
        "JOIN orders o97 ON li97.l_orderkey = o97.o_orderkey "
        "JOIN customer c97 ON o97.o_custkey = c97.c_custkey "
        "WHERE li97.l_shipdate >= DATE '1997-10-01' AND li97.l_shipdate < DATE '1997-11-01' "
        "AND c97.c_mktsegment NOT IN ('AUTOMOBILE', 'FURNITURE')"
    )
    b_rev = create_query_budget(session_id="s_r9_01", turn_id="t_r9_rev_ok", owner_user_id="u_r9")
    pre_rev = verify_sql_pre_execution(sql_rev_excl, ctx_oct97_rev_excl)
    assert pre_rev.is_accepted and pre_rev.proof_level == "equivalent_match", pre_rev
    att_rev = _complete_budget_attempt(b_rev, task_id="metric_rev", plan_id="p_r9_01", sql=sql_rev_excl)
    art_rev = _run_duckdb_artifact(conn, sql_rev_excl, task_id="metric_rev", attempt_id=att_rev.attempt_id)
    ver_rev, _, _ = await verify_post_execution([art_rev], analysis_context=ctx_oct97_rev_excl, query_budget=b_rev, require_attempt_lineage=True)
    assert Decimal(next(f for f in ver_rev.facts if f.metric_or_measure == "net_revenue").canonical_value or "0") == oracle_oct97_rev
    st_rev, rt_rev, ver_rev = evaluate_completion(analysis_context=ctx_oct97_rev_excl, verification=ver_rev, artifacts=[art_rev], finalize_next_checks=True)
    assert (st_rev, rt_rev, ver_rev.overall_verdict) == ("COMPLETED", "answer", "verified")

    # 2. True contradictions on negative/positive polarity, disjunctive OR-of-NEQ, NULL, wrong case, and subsetting
    contradict_cases = [
        ("inverted_eq_hh", ctx_not_in_hh, "cc.c_mktsegment = 'HOUSEHOLD'", "WRONG_SCOPE_FILTER"),
        ("finite_eq_machinery_for_notin", ctx_not_in_hh, "cc.c_mktsegment = 'MACHINERY'", "WRONG_SCOPE_FILTER"),
        ("over_excluded_notin", ctx_not_in_hh, "cc.c_mktsegment NOT IN ('HOUSEHOLD', 'MACHINERY')", "WRONG_SCOPE_FILTER"),
        ("notin_with_null", ctx_not_in_hh, "cc.c_mktsegment NOT IN ('HOUSEHOLD', NULL)", "WRONG_SCOPE_FILTER"),
        ("lowercase_notin", ctx_not_in_hh, "cc.c_mktsegment NOT IN ('household')", "WRONG_SCOPE_FILTER"),
        ("under_excluded_multi", ctx_oct97_excl_two, "cc.c_mktsegment <> 'AUTOMOBILE'", "CONTRADICTORY_SCOPE_FILTER"),
        ("tautology_neq_or_neq", ctx_oct97_excl_two, "(cc.c_mktsegment <> 'AUTOMOBILE' OR cc.c_mktsegment <> 'FURNITURE')", "CONTRADICTORY_SCOPE_FILTER"),
    ]
    for tag, ctx_cur, bad_where, exp_code in contradict_cases:
        p_lo, p_hi = ("1994-06-01", "1994-07-01") if ctx_cur is not ctx_oct97_excl_two else ("1997-10-01", "1997-11-01")
        sql_bad = (
            "SELECT COUNT(*) FILTER (WHERE xx.l_returnflag = 'R') AS returned_lines, COUNT(*) AS total_lines, "
            "COUNT(*) FILTER (WHERE xx.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct "
            "FROM lineitem xx "
            "JOIN orders oo ON xx.l_orderkey = oo.o_orderkey "
            "JOIN customer cc ON oo.o_custkey = cc.c_custkey "
            f"WHERE xx.l_shipdate >= DATE '{p_lo}' AND xx.l_shipdate < DATE '{p_hi}' AND {bad_where}"
        )
        pre_bad = verify_sql_pre_execution(sql_bad, ctx_cur)
        assert not pre_bad.is_accepted and exp_code in {f.code for f in pre_bad.findings}, (tag, pre_bad)

    # 3. Unverifiable boundary & strict parity WITH vs WITHOUT auxiliary counts (`returned_lines`, `total_lines`)
    unverif_parity_cases = [
        (
            "eq_machinery_subquery_in",
            ctx_eq_mach,
            "xx.l_returnflag = 'R' AND cc.c_mktsegment IN (SELECT 'MACHINERY')",
            "AND cc.c_mktsegment = 'MACHINERY'",
        ),
        (
            "notin_hh_subquery_notin",
            ctx_not_in_hh,
            "xx.l_returnflag = 'R' AND cc.c_mktsegment NOT IN (SELECT 'HOUSEHOLD')",
            "AND cc.c_mktsegment NOT IN ('HOUSEHOLD')",
        ),
        (
            "notin_hh_bad_cast",
            ctx_not_in_hh,
            "xx.l_returnflag = 'R' AND cc.c_mktsegment NOT IN ('HOUSEHOLD', CAST(1 AS VARCHAR))",
            "AND cc.c_mktsegment NOT IN ('HOUSEHOLD')",
        ),
    ]
    for idx, (tag, ctx_cur, filt_cond, outer_where) in enumerate(unverif_parity_cases, start=1):
        verdicts: list[tuple[bool, str, str, str, str, int]] = []
        for with_aux in (True, False):
            aux_cols = (
                f"COUNT(*) FILTER (WHERE {filt_cond}) AS returned_lines, COUNT(*) AS total_lines, "
                if with_aux
                else ""
            )
            sql_p = (
                f"SELECT {aux_cols}"
                f"COUNT(*) FILTER (WHERE {filt_cond}) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct "
                "FROM lineitem xx "
                "JOIN orders oo ON xx.l_orderkey = oo.o_orderkey "
                "JOIN customer cc ON oo.o_custkey = cc.c_custkey "
                f"WHERE xx.l_shipdate >= DATE '1994-06-01' AND xx.l_shipdate < DATE '1994-07-01' {outer_where}"
            )
            b_p = create_query_budget(
                session_id="s_r9_01",
                turn_id=f"t_r9_par_{tag}_{idx}_{with_aux}",
                owner_user_id="u_r9",
            )
            pre_p = verify_sql_pre_execution(sql_p, ctx_cur)
            att_p = _complete_budget_attempt(b_p, task_id="metric_new", plan_id="p_r9_01", sql=sql_p)
            art_p = _run_duckdb_artifact(conn, sql_p, task_id="metric_new", attempt_id=att_p.attempt_id)
            ver_p, _, _ = await verify_post_execution([art_p], analysis_context=ctx_cur, query_budget=b_p, require_attempt_lineage=True)
            st_p, rt_p, ver_p = evaluate_completion(analysis_context=ctx_cur, verification=ver_p, artifacts=[art_p], finalize_next_checks=True)
            n_verified = sum(1 for f in ver_p.facts if f.verdict == "verified")
            verdicts.append((pre_p.is_accepted, pre_p.proof_level, st_p, rt_p, ver_p.overall_verdict, n_verified))
        assert verdicts[0] == (True, "unverifiable", "PARTIAL", "partial", "unverifiable", 0), (tag, verdicts[0])
        assert verdicts[0] == verdicts[1], (tag, verdicts)

    # Provably wrong event + opaque subquery MUST STILL contradict identically with and without auxiliary counts
    for with_aux in (True, False):
        aux_cols = (
            "COUNT(*) FILTER (WHERE xx.l_returnflag = 'N' AND cc.c_mktsegment IN (SELECT 'MACHINERY')) AS returned_lines, "
            "COUNT(*) AS total_lines, "
            if with_aux
            else ""
        )
        sql_bad_subq = (
            f"SELECT {aux_cols}"
            "COUNT(*) FILTER (WHERE xx.l_returnflag = 'N' AND cc.c_mktsegment IN (SELECT 'MACHINERY')) * 100.0 "
            "/ NULLIF(COUNT(*), 0) AS returned_rate_pct "
            "FROM lineitem xx "
            "JOIN orders oo ON xx.l_orderkey = oo.o_orderkey "
            "JOIN customer cc ON oo.o_custkey = cc.c_custkey "
            "WHERE xx.l_shipdate >= DATE '1994-06-01' AND xx.l_shipdate < DATE '1994-07-01' AND cc.c_mktsegment = 'MACHINERY'"
        )
        pre_bs = verify_sql_pre_execution(sql_bad_subq, ctx_eq_mach)
        assert not pre_bs.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in pre_bs.findings}, (with_aux, pre_bs)

@pytest.mark.asyncio
async def test_codex_g4_r10_01_conjunctive_tautology_3vl_and_cohort_equivalence() -> None:
    """Ensure 3VL conjunctive tautologies P AND T preserve equivalence while NULL/standalone/OR widening fail closed."""
    from decimal import Decimal

    import duckdb

    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE customer (c_custkey INT, c_nationkey INT, c_mktsegment VARCHAR)")
    conn.execute("CREATE TABLE orders (o_orderkey INT, o_custkey INT, o_orderdate DATE, o_totalprice DOUBLE)")
    conn.execute(
        "CREATE TABLE lineitem ("
        "l_orderkey INT, l_linenumber INT, l_partkey INT, l_suppkey INT, "
        "l_shipdate DATE, l_commitdate DATE, l_receiptdate DATE, l_returnflag VARCHAR, "
        "l_quantity DOUBLE, l_extendedprice DOUBLE, l_discount DOUBLE, l_tax DOUBLE)"
    )

    cust_rows: list[tuple[int, int, str | None]] = [
        (201, 1, "MACHINERY"),
        (202, 2, "HOUSEHOLD"),
        (203, 3, "AUTOMOBILE"),
        (204, 4, "BUILDING"),
        (205, 5, None),
    ]
    ord_rows: list[tuple[int, int, str, float]] = [
        (301, 201, "1996-07-05", 100.0),
        (302, 202, "1996-07-08", 200.0),
        (303, 203, "1996-07-10", 300.0),
        (304, 204, "1996-07-12", 400.0),
        (305, 205, "1996-07-15", 500.0),
    ]
    # Fresh March-1993 ship_date + July-1996 order_date rows with both NULL and non-NULL customer segments
    line_rows: list[tuple[int, int, int, int, str, str, str, str, float, float, float, float]] = [
        # March 1993 ship_date cohort (distinct return flags across non-NULL and NULL segments)
        (301, 1, 10, 20, "1993-03-04", "1993-03-10", "1993-03-09", "R", 1.0, 120.0, 0.10, 0.05),  # MACHINERY
        (302, 1, 11, 21, "1993-03-08", "1993-03-12", "1993-03-11", "A", 1.0, 240.0, 0.05, 0.05),  # HOUSEHOLD
        (303, 1, 12, 22, "1993-03-11", "1993-03-15", "1993-03-16", "R", 1.0, 300.0, 0.20, 0.05),  # AUTOMOBILE (returned)
        (303, 2, 13, 23, "1993-03-14", "1993-03-18", "1993-03-17", "N", 1.0, 150.0, 0.10, 0.05),  # AUTOMOBILE
        (304, 1, 14, 24, "1993-03-19", "1993-03-25", "1993-03-22", "R", 1.0, 500.0, 0.00, 0.05),  # BUILDING (returned)
        (304, 2, 15, 25, "1993-03-21", "1993-03-25", "1993-03-24", "A", 1.0, 200.0, 0.10, 0.05),  # BUILDING
        (305, 1, 16, 26, "1993-03-26", "1993-03-30", "1993-03-29", "R", 1.0, 400.0, 0.25, 0.05),  # NULL seg (returned)
        (305, 2, 17, 27, "1993-03-27", "1993-03-31", "1993-03-30", "N", 1.0, 100.0, 0.00, 0.05),  # NULL seg
        # July 1996 order_date row (must stay strictly excluded by March 1993 ship_date filter)
        (303, 3, 18, 28, "1996-07-18", "1996-07-22", "1996-07-25", "R", 1.0, 999.0, 0.00, 0.05),
    ]
    conn.executemany("INSERT INTO customer VALUES (?, ?, ?)", cust_rows)
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?)", ord_rows)
    conn.executemany("INSERT INTO lineitem VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", line_rows)

    seg_by_cust = {ck: seg for ck, _nk, seg in cust_rows}
    cust_by_ord = {ok: ck for ok, ck, _od, _tp in ord_rows}
    mar93_rows = [
        (r, seg_by_cust[cust_by_ord[r[0]]])
        for r in line_rows
        if "1993-03-01" <= r[4] < "1993-04-01"
    ]

    # Independent Decimal oracles
    excl_rows = [r for r, seg in mar93_rows if seg is not None and seg not in {"MACHINERY", "HOUSEHOLD"}]
    oracle_excl_rate = (
        Decimal(sum(1 for r in excl_rows if r[7] == "R")) * Decimal(100) / Decimal(len(excl_rows))
    ).quantize(Decimal("0.0001"))

    auto_rows = [r for r, seg in mar93_rows if seg == "AUTOMOBILE"]
    oracle_auto_rate = (
        Decimal(sum(1 for r in auto_rows if r[7] == "R")) * Decimal(100) / Decimal(len(auto_rows))
    ).quantize(Decimal("0.0001"))

    all_mar93_rev = sum(
        Decimal(str(r[9])) * (Decimal(1) - Decimal(str(r[10]))) for r, _seg in mar93_rows
    ).quantize(Decimal("0.0001"))
    nonnull_mar93_rev = sum(
        Decimal(str(r[9])) * (Decimal(1) - Decimal(str(r[10]))) for r, seg in mar93_rows if seg is not None
    ).quantize(Decimal("0.0001"))
    assert all_mar93_rev != nonnull_mar93_rev

    all_avail_rev = sum(
        Decimal(str(r[9])) * (Decimal(1) - Decimal(str(r[10])))
        for r in line_rows
        if cust_by_ord.get(r[0]) is not None
        and seg_by_cust[cust_by_ord[r[0]]] is not None
        and seg_by_cust[cust_by_ord[r[0]]] not in {"MACHINERY", "HOUSEHOLD"}
    ).quantize(Decimal("0.0001"))

    ctx_excl_rate = _resolve_scope(
        "Tỷ lệ hoàn trả tháng 3/1993 ngoài phân khúc MACHINERY và HOUSEHOLD",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            period=PeriodDraft(kind="range", start="1993-03-01", end_exclusive="1993-04-01", grain="month"),
            date_role="ship_date",
            filters=[FilterDraft(column="c_mktsegment", operator="not_in", values=["MACHINERY", "HOUSEHOLD"])],
        ),
    ).context
    ctx_auto_rate = _resolve_scope(
        "Tỷ lệ hoàn trả tháng 3/1993 phân khúc AUTOMOBILE",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            period=PeriodDraft(kind="range", start="1993-03-01", end_exclusive="1993-04-01", grain="month"),
            date_role="ship_date",
            filters=[FilterDraft(column="c_mktsegment", operator="eq", value="AUTOMOBILE")],
        ),
    ).context
    ctx_unfilt_rate = _resolve_scope(
        "Tỷ lệ hoàn trả tháng 3/1993",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            period=PeriodDraft(kind="range", start="1993-03-01", end_exclusive="1993-04-01", grain="month"),
            date_role="ship_date",
        ),
    ).context
    ctx_unfilt_rev = _resolve_scope(
        "Doanh thu thuần tháng 3/1993",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1993-03-01", end_exclusive="1993-04-01", grain="month"),
            date_role="ship_date",
        ),
    ).context
    ctx_excl_rev = _resolve_scope(
        "Doanh thu thuần tháng 3/1993 ngoài phân khúc MACHINERY và HOUSEHOLD",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1993-03-01", end_exclusive="1993-04-01", grain="month"),
            date_role="ship_date",
            filters=[FilterDraft(column="c_mktsegment", operator="not_in", values=["MACHINERY", "HOUSEHOLD"])],
        ),
    ).context
    ctx_all_avail_rev = _resolve_scope(
        "Doanh thu thuần toàn bộ thời gian ngoài MACHINERY và HOUSEHOLD",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="all_available"),
            filters=[FilterDraft(column="c_mktsegment", operator="not_in", values=["MACHINERY", "HOUSEHOLD"])],
        ),
    ).context
    assert all(
        c is not None
        for c in (ctx_excl_rate, ctx_auto_rate, ctx_unfilt_rate, ctx_unfilt_rev, ctx_excl_rev, ctx_all_avail_rev)
    )

    taut_variants = [
        ("or_two_neq", "(cust.c_mktsegment <> 'MACHINERY' OR cust.c_mktsegment <> 'HOUSEHOLD')"),
        ("eq_or_neq", "(cust.c_mktsegment = 'MACHINERY' OR cust.c_mktsegment <> 'MACHINERY')"),
        ("self_eq", "cust.c_mktsegment = cust.c_mktsegment"),
        ("or_true", "(cust.c_mktsegment = 'MACHINERY' OR TRUE)"),
        ("or_one_eq_one", "(cust.c_mktsegment = 'MACHINERY' OR 1 = 1)"),
        ("demorgan_neq", "NOT (cust.c_mktsegment = 'MACHINERY' AND cust.c_mktsegment = 'HOUSEHOLD')"),
    ]

    # 1. Positive controls: baseline P and P AND T / T AND P across WHERE, FILTER/CASE/IF numerator & denominator
    pos_specs: list[tuple[str, Any, Decimal, str, str, str]] = []
    # Baseline P alone (control)
    pos_specs.append((
        "baseline_p_only",
        ctx_excl_rate,
        oracle_excl_rate,
        "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
        "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')",
        "returned_line_rate",
    ))
    for t_tag, t_sql in taut_variants:
        # 1a. WHERE (both P AND T and permuted T AND P) with not_in scope
        for perm_tag, where_pred in (
            ("p_and_t", f"cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD') AND {t_sql}"),
            ("t_and_p", f"{t_sql} AND cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')"),
        ):
            pos_specs.append((
                f"where_{t_tag}_{perm_tag}",
                ctx_excl_rate,
                oracle_excl_rate,
                ("COUNT(*) FILTER (WHERE li.l_returnflag = 'R') AS returned_lines, COUNT(*) AS total_lines, "
                "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct"),
                f"WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND {where_pred}",
                "returned_line_rate",
            ))
        # 1b. WHERE with positive eq scope (`AUTOMOBILE`) + T
        pos_specs.append((
            f"where_eq_{t_tag}",
            ctx_auto_rate,
            oracle_auto_rate,
            "COUNT(CASE WHEN li.l_returnflag = 'R' THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
            f"WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND cust.c_mktsegment = 'AUTOMOBILE' AND {t_sql}",
            "returned_line_rate",
        ))
        # 1c. Numerator FILTER / CASE / IF carrying T while outer WHERE enforces NOT IN
        pos_specs.append((
            f"num_filter_{t_tag}",
            ctx_excl_rate,
            oracle_excl_rate,
            (f"COUNT(*) FILTER (WHERE li.l_returnflag = 'R' AND {t_sql}) AS returned_lines, COUNT(*) AS total_lines, "
            f"COUNT(*) FILTER (WHERE li.l_returnflag = 'R' AND {t_sql}) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct"),
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')",
            "returned_line_rate",
        ))
        pos_specs.append((
            f"num_case_outer_where_{t_tag}",
            ctx_excl_rate,
            oracle_excl_rate,
            f"SUM(CASE WHEN li.l_returnflag = 'R' AND {t_sql} THEN 1 ELSE 0 END) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')",
            "returned_line_rate",
        ))
        pos_specs.append((
            f"num_if_with_p_{t_tag}",
            ctx_excl_rate,
            oracle_excl_rate,
            (f"SUM(IF(li.l_returnflag = 'R' AND cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD') AND {t_sql}, 1, 0)) * 100.0 "
            "/ NULLIF(COUNT(*) FILTER (WHERE cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')), 0) AS returned_rate_pct"),
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01'",
            "returned_line_rate",
        ))
        # 1d. Denominator FILTER / CASE / IF carrying T (with outer WHERE proving NOT IN, and inside FILTER with P)
        pos_specs.append((
            f"denom_filter_outer_where_{t_tag}",
            ctx_excl_rate,
            oracle_excl_rate,
            ("COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 "
            f"/ NULLIF(COUNT(*) FILTER (WHERE {t_sql}), 0) AS returned_rate_pct"),
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')",
            "returned_line_rate",
        ))
        pos_specs.append((
            f"denom_case_with_p_{t_tag}",
            ctx_excl_rate,
            oracle_excl_rate,
            ("COUNT(*) FILTER (WHERE li.l_returnflag = 'R' AND cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')) * 100.0 "
            f"/ NULLIF(SUM(CASE WHEN cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD') AND {t_sql} THEN 1 ELSE 0 END), 0) AS returned_rate_pct"),
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01'",
            "returned_line_rate",
        ))
        # 1e. net_revenue SUM FILTER / all_available WHERE
        pos_specs.append((
            f"net_rev_sum_filter_{t_tag}",
            ctx_excl_rev,
            sum((Decimal(str(r[9])) * (Decimal(1) - Decimal(str(r[10]))) for r in excl_rows), Decimal(0)).quantize(Decimal("0.0001")),
            f"SUM(li.l_extendedprice * (1 - li.l_discount)) FILTER (WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND {t_sql}) AS net_revenue",
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')",
            "net_revenue",
        ))
        pos_specs.append((
            f"all_avail_where_{t_tag}",
            ctx_all_avail_rev,
            all_avail_rev,
            "SUM(li.l_extendedprice * (1 - li.l_discount)) AS net_revenue",
            f"WHERE cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD') AND {t_sql}",
            "net_revenue",
        ))

    # Positive controls for P => Q across outer WHERE + numerator FILTER/CASE
    pos_specs.append((
        "outer_notin_implies_single_neq_num_filter",
        ctx_excl_rate,
        oracle_excl_rate,
        ("COUNT(*) FILTER (WHERE li.l_returnflag = 'R' AND cust.c_mktsegment <> 'MACHINERY') * 100.0 "
        "/ NULLIF(COUNT(*), 0) AS returned_rate_pct"),
        ("WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' "
        "AND cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')"),
        "returned_line_rate",
    ))
    pos_specs.append((
        "outer_eq_implies_in_num_case",
        ctx_auto_rate,
        oracle_auto_rate,
        ("COUNT(CASE WHEN li.l_returnflag = 'R' AND cust.c_mktsegment IN ('AUTOMOBILE', 'BUILDING') THEN 1 END) * 100.0 "
        "/ NULLIF(COUNT(*), 0) AS returned_rate_pct"),
        ("WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' "
        "AND cust.c_mktsegment = 'AUTOMOBILE'"),
        "returned_line_rate",
    ))

    for idx, (tag, ctx_cur, oracle_val, select_cols, where_clause, metric_id) in enumerate(pos_specs, start=1):
        sql_ok = (
            f"SELECT {select_cols} "
            "FROM lineitem li "
            "JOIN orders ord ON li.l_orderkey = ord.o_orderkey "
            "JOIN customer cust ON ord.o_custkey = cust.c_custkey "
            f"{where_clause}"
        )
        b_ok = create_query_budget(session_id="s_r10_01", turn_id=f"t_r10_pos_{idx}_{tag}", owner_user_id="u_r10")
        pre_ok = verify_sql_pre_execution(sql_ok, ctx_cur)
        assert pre_ok.is_accepted and pre_ok.proof_level in {"proven_match", "equivalent_match"}, (tag, pre_ok)
        att_ok = _complete_budget_attempt(b_ok, task_id="metric_pos", plan_id="p_r10_01", sql=sql_ok)
        art_ok = _run_duckdb_artifact(conn, sql_ok, task_id="metric_pos", attempt_id=att_ok.attempt_id)
        ver_ok, _, _ = await verify_post_execution([art_ok], analysis_context=ctx_cur, query_budget=b_ok, require_attempt_lineage=True)
        facts = [f for f in ver_ok.facts if f.metric_or_measure == metric_id]
        assert len(facts) == 1 and facts[0].verdict == "verified", (tag, ver_ok)
        assert Decimal(facts[0].canonical_value or "0") == oracle_val, (tag, facts[0].canonical_value, oracle_val)
        st_ok, rt_ok, ver_ok = evaluate_completion(analysis_context=ctx_cur, verification=ver_ok, artifacts=[art_ok], finalize_next_checks=True)
        assert (st_ok, rt_ok, ver_ok.overall_verdict) == ("COMPLETED", "answer", "verified"), (tag, ver_ok)

    # 2. 3VL NULL-semantics controls: nullable `c_mktsegment` with empty ctx.filters
    # 2a. `tautology_nonnull` (two NEQ OR, EQ OR NEQ, x=x) drops NULL segment rows -> MUST remain unverifiable / PARTIAL!
    nullable_drop_cases = [
        ("where_two_neq_nullable", ctx_unfilt_rev, "SUM(li.l_extendedprice * (1 - li.l_discount)) AS net_revenue", "AND (cust.c_mktsegment <> 'MACHINERY' OR cust.c_mktsegment <> 'HOUSEHOLD')"),
        ("where_self_eq_nullable", ctx_unfilt_rev, "SUM(li.l_extendedprice * (1 - li.l_discount)) AS net_revenue", "AND cust.c_mktsegment = cust.c_mktsegment"),
        ("sum_filter_two_neq_nullable", ctx_unfilt_rev, "SUM(li.l_extendedprice * (1 - li.l_discount)) FILTER (WHERE cust.c_mktsegment <> 'MACHINERY' OR cust.c_mktsegment <> 'HOUSEHOLD') AS net_revenue", ""),
        ("rate_num_filter_two_neq_nullable", ctx_unfilt_rate, "COUNT(*) FILTER (WHERE li.l_returnflag = 'R' AND (cust.c_mktsegment <> 'MACHINERY' OR cust.c_mktsegment <> 'HOUSEHOLD')) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct", ""),
        ("rate_denom_filter_self_eq_nullable", ctx_unfilt_rate, "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*) FILTER (WHERE cust.c_mktsegment = cust.c_mktsegment), 0) AS returned_rate_pct", ""),
    ]
    for idx, (tag, ctx_cur, select_cols, extra_where) in enumerate(nullable_drop_cases, start=1):
        sql_nn = (
            f"SELECT {select_cols} FROM lineitem li "
            "JOIN orders ord ON li.l_orderkey = ord.o_orderkey "
            "JOIN customer cust ON ord.o_custkey = cust.c_custkey "
            f"WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' {extra_where}"
        )
        b_nn = create_query_budget(session_id="s_r10_01", turn_id=f"t_r10_null_drop_{idx}_{tag}", owner_user_id="u_r10")
        pre_nn = verify_sql_pre_execution(sql_nn, ctx_cur)
        assert pre_nn.is_accepted and pre_nn.proof_level == "unverifiable", (tag, pre_nn)
        att_nn = _complete_budget_attempt(b_nn, task_id="metric_nn", plan_id="p_r10_01", sql=sql_nn)
        art_nn = _run_duckdb_artifact(conn, sql_nn, task_id="metric_nn", attempt_id=att_nn.attempt_id)
        ver_nn, _, _ = await verify_post_execution([art_nn], analysis_context=ctx_cur, query_budget=b_nn, require_attempt_lineage=True)
        st_nn, rt_nn, ver_nn = evaluate_completion(analysis_context=ctx_cur, verification=ver_nn, artifacts=[art_nn], finalize_next_checks=True)
        assert (st_nn, rt_nn, ver_nn.overall_verdict) == ("PARTIAL", "partial", "unverifiable"), (tag, st_nn, ver_nn)

    # 2b. `tautology_always` (OR TRUE / OR 1=1) preserves NULL rows -> verified & exact oracle!
    oracle_unfilt_rate = (
        Decimal(sum(1 for r, _seg in mar93_rows if r[7] == "R")) * Decimal(100) / Decimal(len(mar93_rows))
    ).quantize(Decimal("0.0001"))
    for idx, (tag, ctx_cur, select_cols, extra_where, oracle_v, mid) in enumerate(
        [
            (
                "where_or_true_preserves_null",
                ctx_unfilt_rev,
                "SUM(li.l_extendedprice * (1 - li.l_discount)) AS net_revenue",
                "AND (cust.c_mktsegment = 'MACHINERY' OR TRUE)",
                all_mar93_rev,
                "net_revenue",
            ),
            (
                "num_or_true_preserves_null",
                ctx_unfilt_rate,
                "COUNT(*) FILTER (WHERE li.l_returnflag = 'R' AND (cust.c_mktsegment = 'MACHINERY' OR TRUE)) * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
                "",
                oracle_unfilt_rate,
                "returned_line_rate",
            ),
        ],
        start=1,
    ):
        sql_at = (
            f"SELECT {select_cols} FROM lineitem li "
            "JOIN orders ord ON li.l_orderkey = ord.o_orderkey "
            "JOIN customer cust ON ord.o_custkey = cust.c_custkey "
            f"WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' {extra_where}"
        )
        b_at = create_query_budget(session_id="s_r10_01", turn_id=f"t_r10_at_{idx}_{tag}", owner_user_id="u_r10")
        pre_at = verify_sql_pre_execution(sql_at, ctx_cur)
        assert pre_at.is_accepted and pre_at.proof_level in {"proven_match", "equivalent_match"}, (tag, pre_at)
        att_at = _complete_budget_attempt(b_at, task_id="metric_at", plan_id="p_r10_01", sql=sql_at)
        art_at = _run_duckdb_artifact(conn, sql_at, task_id="metric_at", attempt_id=att_at.attempt_id)
        ver_at, _, _ = await verify_post_execution([art_at], analysis_context=ctx_cur, query_budget=b_at, require_attempt_lineage=True)
        f_at = next(f for f in ver_at.facts if f.metric_or_measure == mid)
        assert f_at.verdict == "verified" and Decimal(f_at.canonical_value or "0") == oracle_v, (tag, f_at)
        st_at, rt_at, ver_at = evaluate_completion(analysis_context=ctx_cur, verification=ver_at, artifacts=[art_at], finalize_next_checks=True)
        assert (st_at, rt_at, ver_at.overall_verdict) == ("COMPLETED", "answer", "verified"), tag

    # 3. Negative controls: standalone T, P OR T, date OR TRUE, extra wrong restriction, inverted polarity, bad metric formula
    neg_cases = [
        (
            "standalone_two_neq_or",
            ctx_excl_rate,
            "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND (cust.c_mktsegment <> 'MACHINERY' OR cust.c_mktsegment <> 'HOUSEHOLD')",
            "CONTRADICTORY_SCOPE_FILTER",
        ),
        (
            "standalone_eq_or_neq",
            ctx_excl_rate,
            "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND (cust.c_mktsegment = 'MACHINERY' OR cust.c_mktsegment <> 'MACHINERY')",
            "CONTRADICTORY_SCOPE_FILTER",
        ),
        (
            "standalone_self_eq",
            ctx_excl_rate,
            "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND cust.c_mktsegment = cust.c_mktsegment",
            "CONTRADICTORY_SCOPE_FILTER",
        ),
        (
            "standalone_or_true_with_scope_req",
            ctx_excl_rate,
            "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND (cust.c_mktsegment = 'MACHINERY' OR TRUE)",
            "CONTRADICTORY_SCOPE_FILTER",
        ),
        (
            "p_or_t_widens_scope",
            ctx_excl_rate,
            "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
            ("WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' "
            "AND (cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD') OR (cust.c_mktsegment <> 'MACHINERY' OR cust.c_mktsegment <> 'HOUSEHOLD'))"),
            "CONTRADICTORY_SCOPE_FILTER",
        ),
        (
            "date_or_true_neutralizes_period",
            ctx_excl_rate,
            "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
            ("WHERE (li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' OR TRUE) "
            "AND cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')"),
            "TAUTOLOGICAL_PREDICATE",
        ),
        (
            "extra_wrong_restriction_with_p",
            ctx_excl_rate,
            "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
            ("WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' "
            "AND cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD') AND cust.c_mktsegment <> 'AUTOMOBILE'"),
            "WRONG_SCOPE_FILTER",
        ),
        (
            "inverted_polarity",
            ctx_excl_rate,
            "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct",
            ("WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' "
            "AND cust.c_mktsegment IN ('MACHINERY', 'HOUSEHOLD')"),
            "WRONG_SCOPE_FILTER",
        ),
        (
            "num_filter_only_t_without_outer_p",
            ctx_excl_rate,
            ("COUNT(*) FILTER (WHERE li.l_returnflag = 'R' AND (cust.c_mktsegment <> 'MACHINERY' OR cust.c_mktsegment <> 'HOUSEHOLD')) * 100.0 "
            "/ NULLIF(COUNT(*), 0) AS returned_rate_pct"),
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01'",
            "WRONG_METRIC_FORMULA",
        ),
        (
            "sum_case_only_t_without_outer_p",
            ctx_excl_rev,
            ("SUM(CASE WHEN cust.c_mktsegment <> 'MACHINERY' OR cust.c_mktsegment <> 'HOUSEHOLD' "
            "THEN li.l_extendedprice * (1 - li.l_discount) ELSE 0 END) AS net_revenue"),
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01'",
            "CONTRADICTORY_SCOPE_FILTER",
        ),
        (
            "num_filter_single_neq_with_denom_notin_no_outer_p",
            ctx_excl_rate,
            ("COUNT(*) FILTER (WHERE li.l_returnflag = 'R' AND cust.c_mktsegment <> 'MACHINERY') * 100.0 "
            "/ NULLIF(COUNT(*) FILTER (WHERE cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')), 0) AS returned_rate_pct"),
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01'",
            "WRONG_METRIC_FORMULA",
        ),
        (
            "num_filter_two_neq_with_denom_notin_no_outer_p",
            ctx_excl_rate,
            ("COUNT(*) FILTER (WHERE li.l_returnflag = 'R' AND (cust.c_mktsegment <> 'MACHINERY' OR cust.c_mktsegment <> 'HOUSEHOLD')) * 100.0 "
            "/ NULLIF(COUNT(*) FILTER (WHERE cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')), 0) AS returned_rate_pct"),
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01'",
            "WRONG_METRIC_FORMULA",
        ),
        (
            "wrong_metric_formula_with_taut",
            ctx_excl_rate,
            ("COUNT(*) FILTER (WHERE li.l_returnflag = 'N' AND (cust.c_mktsegment <> 'MACHINERY' OR cust.c_mktsegment <> 'HOUSEHOLD')) * 100.0 "
            "/ NULLIF(COUNT(*), 0) AS returned_rate_pct"),
            "WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND cust.c_mktsegment NOT IN ('MACHINERY', 'HOUSEHOLD')",
            "WRONG_METRIC_FORMULA",
        ),
    ]
    for tag, ctx_cur, select_cols, where_clause, exp_code in neg_cases:
        sql_bad = (
            f"SELECT {select_cols} FROM lineitem li "
            "JOIN orders ord ON li.l_orderkey = ord.o_orderkey "
            "JOIN customer cust ON ord.o_custkey = cust.c_custkey "
            f"{where_clause}"
        )
        pre_bad = verify_sql_pre_execution(sql_bad, ctx_cur)
        assert not pre_bad.is_accepted and exp_code in {f.code for f in pre_bad.findings}, (tag, pre_bad)

    # 4. Unknown / subquery / dynamic operands + redundant T remain unverifiable (never hard-blocked) & aux parity holds
    unknown_parity_cases = [
        (
            "subquery_notin_plus_two_neq_or",
            ctx_excl_rate,
            ("cust.c_mktsegment NOT IN (SELECT seg FROM (VALUES ('MACHINERY'), ('HOUSEHOLD')) AS v(seg)) "
            "AND (cust.c_mktsegment <> 'MACHINERY' OR cust.c_mktsegment <> 'HOUSEHOLD')"),
        ),
        (
            "dynamic_lower_plus_or_true",
            ctx_auto_rate,
            "LOWER(cust.c_mktsegment) = 'automobile' AND (cust.c_mktsegment = 'MACHINERY' OR TRUE)",
        ),
    ]
    for idx, (tag, ctx_cur, where_pred) in enumerate(unknown_parity_cases, start=1):
        obs: list[tuple[bool, str, str, str, str, int]] = []
        for with_aux in (True, False):
            aux_cols = (
                "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') AS returned_lines, COUNT(*) AS total_lines, "
                if with_aux
                else ""
            )
            sql_u = (
                f"SELECT {aux_cols}"
                "COUNT(*) FILTER (WHERE li.l_returnflag = 'R') * 100.0 / NULLIF(COUNT(*), 0) AS returned_rate_pct "
                "FROM lineitem li "
                "JOIN orders ord ON li.l_orderkey = ord.o_orderkey "
                "JOIN customer cust ON ord.o_custkey = cust.c_custkey "
                f"WHERE li.l_shipdate >= DATE '1993-03-01' AND li.l_shipdate < DATE '1993-04-01' AND {where_pred}"
            )
            b_u = create_query_budget(
                session_id="s_r10_01",
                turn_id=f"t_r10_unk_{idx}_{tag}_{with_aux}",
                owner_user_id="u_r10",
            )
            pre_u = verify_sql_pre_execution(sql_u, ctx_cur)
            att_u = _complete_budget_attempt(b_u, task_id="metric_unk", plan_id="p_r10_01", sql=sql_u)
            art_u = _run_duckdb_artifact(conn, sql_u, task_id="metric_unk", attempt_id=att_u.attempt_id)
            ver_u, _, _ = await verify_post_execution([art_u], analysis_context=ctx_cur, query_budget=b_u, require_attempt_lineage=True)
            st_u, rt_u, ver_u = evaluate_completion(analysis_context=ctx_cur, verification=ver_u, artifacts=[art_u], finalize_next_checks=True)
            obs.append((
                pre_u.is_accepted,
                pre_u.proof_level,
                st_u,
                rt_u,
                ver_u.overall_verdict,
                sum(1 for f in ver_u.facts if f.verdict == "verified"),
            ))
        assert obs[0] == (True, "unverifiable", "PARTIAL", "partial", "unverifiable", 0), (tag, obs[0])
        assert obs[0] == obs[1], (tag, obs)

def test_date_self_equality_uses_cohort_null_proof() -> None:
    """Date identities are neutral only on rows where the column is non-NULL."""
    import sqlglot

    from src.agents.analytics.verification_core.metric_proofs import (
        _validate_conditional_predicate_in_agg,
    )
    from src.agents.analytics.verification_core.sql_scope import (
        _active_cohort_nonnull_cols,
        _verify_cohort_only_predicate,
    )

    for column in ("l_shipdate", "l_receiptdate"):
        predicate = sqlglot.parse_one(f"x.{column} = x.{column}", read="duckdb")
        for known, expected in (({column}, "match"), (set(), "unverifiable")):
            verdict, _, _ = _verify_cohort_only_predicate(predicate, None, column, known)
            assert verdict == expected
            aggregate = _validate_conditional_predicate_in_agg(
                predicate, None, column, nonnull_cols=known
            )
            assert aggregate == ("ok" if expected == "match" else expected)

    query = sqlglot.parse_one(
        "SELECT * FROM orders o LEFT JOIN lineitem x ON o.o_orderkey = x.l_orderkey",
        read="duckdb",
    )
    assert "l_shipdate" not in _active_cohort_nonnull_cols(query, {}, None, ())

def test_date_self_equality_in_rate_with_real_artifact() -> None:
    from decimal import Decimal

    import duckdb

    conn = duckdb.connect(":memory:")
    conn.execute(
        "CREATE VIEW lineitem AS SELECT * FROM (VALUES "
        "(1, 1, 'R', DATE '1991-02-02'), (2, 1, 'N', DATE '1991-02-03'), "
        "(3, 1, 'R', DATE '1991-02-04'), (4, 1, 'R', DATE '1991-03-01')) "
        "v(l_orderkey, l_linenumber, l_returnflag, l_shipdate)"
    )
    ctx = _resolve_scope(
        "Tỷ lệ dòng hàng hoàn trả tháng 2/1991 theo ngày giao",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            period=PeriodDraft(kind="range", start="1991-02-01", end_exclusive="1991-03-01", grain="month"),
            date_role="ship_date",
        ),
    ).context
    assert ctx is not None
    for extra_num, denominator in (
        ("", "COUNT(*)"),
        (" AND item.l_shipdate = item.l_shipdate", "COUNT(*)"),
        ("", "COUNT(*) FILTER (WHERE item.l_shipdate = item.l_shipdate)"),
    ):
        numerator = f"COUNT(*) FILTER (WHERE item.l_returnflag = 'R'{extra_num})"
        sql = (
            f"SELECT {numerator} AS returned_lines, {denominator} AS total_lines, "
            f"{numerator} * 100.0 / NULLIF({denominator}, 0) AS returned_rate_pct "
            "FROM lineitem item WHERE item.l_shipdate >= DATE '1991-02-01' "
            "AND item.l_shipdate < DATE '1991-03-01'"
        )
        budget = create_query_budget(session_id="date_proof", turn_id=str(uuid.uuid4()), owner_user_id="user")
        attempt = _complete_budget_attempt(budget, task_id="rate", plan_id=None, sql=sql)
        artifact = _run_duckdb_artifact(conn, sql, task_id="rate", attempt_id=attempt.attempt_id)
        pre = verify_sql_pre_execution(sql, ctx)
        ver, _, _ = verify_post_execution_sync(
            [artifact], analysis_context=ctx, query_budget=budget, require_attempt_lineage=True
        )
        status, _, ver = evaluate_completion(
            analysis_context=ctx, verification=ver, artifacts=[artifact], finalize_next_checks=True
        )
        facts = [f for f in ver.facts if f.metric_or_measure == "returned_line_rate" and f.verdict == "verified"]
        assert pre.is_accepted and status == "COMPLETED"
        assert len(facts) == 1 and Decimal(facts[0].canonical_value or "0") == Decimal("66.6667")
    conn.close()

def test_outer_join_nonnull_evidence_is_source_safe() -> None:
    import sqlglot

    from src.agents.analytics.verification_core.sql_scope import (
        _active_cohort_nonnull_cols,
    )

    sql = (
        "SELECT * FROM lineitem cargo LEFT JOIN orders sale ON cargo.l_orderkey=sale.o_orderkey "
        "WHERE cargo.l_receiptdate >= DATE '1992-08-01' AND cargo.l_receiptdate < DATE '1992-09-01'"
    )
    select = sqlglot.parse_one(sql, read="duckdb")
    known = _active_cohort_nonnull_cols(select, {}, None, [select.args["where"].this])
    assert {"l_orderkey", "l_receiptdate"} <= known
    assert "o_orderkey" not in known
    promoted = sqlglot.parse_one(sql + " AND sale.o_orderkey IS NOT NULL", read="duckdb")
    assert "o_orderkey" in _active_cohort_nonnull_cols(promoted, {}, None, [promoted.args["where"].this])
    masked = sqlglot.parse_one(
        "SELECT * FROM orders o LEFT JOIN lineitem l ON o.o_orderkey=l.l_orderkey "
        "WHERE COALESCE(l.l_orderkey, 1) > 0", read="duckdb"
    )
    assert "l_orderkey" not in _active_cohort_nonnull_cols(masked, {}, None, [masked.args["where"].this])

def test_optional_source_where_proof_restores_required_keys() -> None:
    import sqlglot

    from src.agents.analytics.verification_core.sql_scope import (
        _active_cohort_nonnull_cols,
    )

    query = sqlglot.parse_one(
        "SELECT * FROM lineitem item LEFT JOIN orders sale ON item.l_orderkey=sale.o_orderkey "
        "WHERE sale.o_orderdate >= DATE '1997-06-01'", read="duckdb"
    )
    known = _active_cohort_nonnull_cols(query, {}, None, [query.args["where"].this])
    assert {"o_orderkey", "o_custkey", "o_orderdate"} <= known

def test_table_column_renames_never_borrow_nonnull_proof() -> None:
    from decimal import Decimal

    import duckdb

    conn = duckdb.connect(":memory:")
    conn.execute(
        "CREATE VIEW lineitem AS SELECT * FROM (VALUES "
        "(11,1,'R'),(12,1,'N'),(13,1,'R'),(14,1,'N'),(15,1,'R')) "
        "v(l_orderkey,l_linenumber,l_returnflag) CROSS JOIN "
        "(SELECT DATE '1997-06-15' AS l_shipdate)"
    )
    conn.execute(
        "CREATE VIEW orders AS SELECT * FROM (VALUES (11),(12),(13),(14)) v(o_orderkey) "
        "CROSS JOIN (SELECT DATE '1997-06-20' AS o_orderdate)"
    )
    ctx = _resolve_scope(
        "Tỷ lệ hoàn trả tháng 6/1997 theo ngày giao",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")], date_role="ship_date",
            period=PeriodDraft(kind="range",start="1997-06-01",end_exclusive="1997-07-01",grain="month"),
        ),
    ).context
    assert ctx is not None
    # Three returned rows among five; optional renamed columns exclude row 15.
    oracle = Decimal(3) * 100 / Decimal(5)
    assert oracle == Decimal(60)
    try:
        for column in ("l_shipdate", "l_orderkey"):
            num = f"COUNT(*) FILTER(WHERE cargo.l_returnflag='R' AND sale.{column}=sale.{column})"
            sql = (
                f"SELECT {num} AS returned_lines, COUNT(*) AS total_lines, "
                f"{num}*100.0/NULLIF(COUNT(*),0) AS returned_rate_pct "
                "FROM lineitem cargo LEFT JOIN orders sale(l_orderkey,l_shipdate) "
                "ON cargo.l_orderkey=sale.l_orderkey "
                "WHERE cargo.l_shipdate>=DATE '1997-06-01' AND cargo.l_shipdate<DATE '1997-07-01'"
            )
            budget = create_query_budget(session_id="alias_remap",turn_id=str(uuid.uuid4()),owner_user_id="user")
            attempt = _complete_budget_attempt(budget,task_id="rate",plan_id=None,sql=sql)
            art = _run_duckdb_artifact(conn,sql,task_id="rate",attempt_id=attempt.attempt_id)
            assert Decimal(str(art.data[0]["returned_rate_pct"])) == Decimal(40) != oracle
            pre = verify_sql_pre_execution(sql,ctx)
            ver, _, _ = verify_post_execution_sync(
                [art],analysis_context=ctx,query_budget=budget,require_attempt_lineage=True
            )
            status, _, ver = evaluate_completion(
                analysis_context=ctx,verification=ver,artifacts=[art],finalize_next_checks=True
            )
            assert pre.is_accepted and pre.proof_level == "unverifiable"
            assert status == "PARTIAL" and not any(f.verdict == "verified" for f in ver.facts)
    finally:
        conn.close()

def test_whole_date_scope_proof_is_shared_by_where_and_aggregate_cohorts() -> None:
    import sqlglot

    from src.agents.analytics.verification_core.metric_proofs import (
        _validate_conditional_predicate_in_agg,
    )
    from src.agents.analytics.verification_core.sql_scope import (
        _active_where_date_predicates_match_extracted_scope,
        _verify_cohort_only_predicate,
    )

    resolved = _resolve_scope(
        "So sánh doanh thu thuần Q2/1998 với Q1/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1998-04-01", end_exclusive="1998-07-01", grain="quarter"),
            baseline=BaselineDraft(kind="explicit", start="1998-01-01", end_exclusive="1998-04-01", grain="quarter"),
        ),
    )
    assert resolved.context is not None
    context = resolved.context
    date_column = "o_orderdate"
    q1_range = (
        "o.o_orderdate >= DATE '1998-01-01' AND o.o_orderdate < DATE '1998-04-01'"
    )
    q2_range = (
        "o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-07-01'"
    )
    narrowed = f"{q2_range} AND EXTRACT(MONTH FROM o.o_orderdate) = 4"
    implied = f"{q2_range} AND EXTRACT(YEAR FROM o.o_orderdate) = 1998"
    nonnull_tautology = (
        f"{q2_range} AND (o.o_orderdate <> DATE '1998-02-01' "
        "OR o.o_orderdate <> DATE '1998-02-02')"
    )

    def _where_node(predicate: str):
        return sqlglot.parse_one(f"SELECT 1 WHERE {predicate}", read="duckdb").args["where"]

    narrowed_where = _where_node(narrowed)
    assert not _active_where_date_predicates_match_extracted_scope(
        [narrowed_where], date_column
    )
    assert _active_where_date_predicates_match_extracted_scope(
        [_where_node(implied)], date_column
    )
    assert _active_where_date_predicates_match_extracted_scope(
        [_where_node(nonnull_tautology)], date_column
    )
    assert _active_where_date_predicates_match_extracted_scope(
        [_where_node(f"{q2_range} AND o.o_orderdate = o.o_orderdate")], date_column
    )
    assert _active_where_date_predicates_match_extracted_scope(
        [_where_node(f"{q2_range} AND (o.o_orderdate = DATE '1998-02-01' OR TRUE)")],
        date_column,
    )
    partial_or = f"({q1_range} AND EXTRACT(MONTH FROM o.o_orderdate) = 1) OR ({q2_range})"
    category_or = f"({q1_range} AND l.l_shipmode = 'AIR') OR ({q2_range})"
    constant_restriction_or = f"({q1_range} AND 1 = 0) OR ({q2_range})"
    valid_or = f"({q1_range}) OR ({q2_range})"
    assert not _active_where_date_predicates_match_extracted_scope(
        [_where_node(partial_or)], date_column
    )
    assert not _active_where_date_predicates_match_extracted_scope(
        [_where_node(category_or)], date_column
    )
    assert not _active_where_date_predicates_match_extracted_scope(
        [_where_node(constant_restriction_or)], date_column
    )
    assert _active_where_date_predicates_match_extracted_scope(
        [_where_node(valid_or)], date_column
    )

    narrowed_predicate = narrowed_where.this
    cohort_result, _, _ = _verify_cohort_only_predicate(
        narrowed_predicate,
        context,
        date_column,
        {date_column},
    )
    assert cohort_result == "unverifiable"
    assert _validate_conditional_predicate_in_agg(
        narrowed_predicate,
        context,
        date_column,
        nonnull_cols={date_column},
    ) == "unverifiable"

    implied_predicate = _where_node(implied).this
    cohort_result, _, _ = _verify_cohort_only_predicate(
        implied_predicate,
        context,
        date_column,
        {date_column},
    )
    assert cohort_result == "match"
    assert _validate_conditional_predicate_in_agg(
        implied_predicate,
        context,
        date_column,
        nonnull_cols={date_column},
    ) == "ok"

    nonnull_predicate = _where_node(nonnull_tautology).this
    cohort_result, _, _ = _verify_cohort_only_predicate(
        nonnull_predicate,
        context,
        date_column,
        {date_column},
    )
    assert cohort_result == "match"
    assert _validate_conditional_predicate_in_agg(
        nonnull_predicate,
        context,
        date_column,
        nonnull_cols={date_column},
    ) == "ok"

    single_period_context = _resolve_scope(
        "Doanh thu thuần Q2/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1998-04-01", end_exclusive="1998-07-01", grain="quarter"),
        ),
    ).context
    assert single_period_context is not None
    table_sql = "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey"
    for predicate, expected_proof in (
        (narrowed, "unverifiable"),
        (implied, "proven_match"),
        (nonnull_tautology, "proven_match"),
        (f"{q2_range} AND o.o_orderdate = o.o_orderdate", "proven_match"),
        (f"{q2_range} AND l.l_shipmode = 'RAIL'", "unverifiable"),
        (f"{q2_range} AND FALSE", "proven_contradiction"),
        (f"{q2_range} AND NULL", "proven_contradiction"),
        (f"{q2_range} AND o.o_orderkey = l.l_orderkey", "proven_match"),
        (f"{q2_range} AND o.o_orderdate <> DATE '1998-04-15'", "unverifiable"),
        (
            f"{q2_range} AND o.o_orderdate > (SELECT DATE '1998-01-01')",
            "unverifiable",
        ),
    ):
        sql = (
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            f"{table_sql} WHERE {predicate}"
        )
        pre = verify_sql_pre_execution(sql, single_period_context)
        assert pre.proof_level == expected_proof, (predicate, pre)
        assert pre.is_accepted is (expected_proof != "proven_contradiction"), (predicate, pre)

    filtered_context = _resolve_scope(
        "Doanh thu thuần Q2/1998 theo ship mode RAIL",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1998-04-01", end_exclusive="1998-07-01", grain="quarter"
            ),
            filters=[FilterDraft(column="l_shipmode", operator="eq", value="RAIL")],
        ),
    ).context
    assert filtered_context is not None
    expected_filter_sql = (
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        f"{table_sql} WHERE {q2_range} AND l.l_shipmode = 'RAIL'"
    )
    expected_filter_pre = verify_sql_pre_execution(expected_filter_sql, filtered_context)
    assert expected_filter_pre.is_accepted and expected_filter_pre.proof_level == "proven_match"

    cte_date_alias_sql = (
        "WITH dated_orders AS ("
        "SELECT o_orderkey, o_orderdate AS day FROM orders) "
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM dated_orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
        "WHERE o.day >= DATE '1998-04-01' AND o.day < DATE '1998-07-01'"
    )
    cte_date_alias_pre = verify_sql_pre_execution(cte_date_alias_sql, single_period_context)
    assert cte_date_alias_pre.is_accepted and cte_date_alias_pre.proof_level == "unverifiable"

    left_join_context = _resolve_scope(
        "Số đơn hàng trong Q3/1997",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=PeriodDraft(
                kind="range", start="1997-07-01", end_exclusive="1997-10-01", grain="quarter"
            ),
        ),
    ).context
    assert left_join_context is not None
    left_join_scope_sql = (
        "WITH picked AS (SELECT l_orderkey FROM lineitem LIMIT 1) "
        "SELECT COUNT(DISTINCT o.o_orderkey) AS order_count FROM orders o "
        "LEFT JOIN picked l ON o.o_orderkey = l.l_orderkey "
        "WHERE o.o_orderdate >= DATE '1997-07-01' AND o.o_orderdate < DATE '1997-10-01' "
        "AND o.o_orderkey = l.l_orderkey"
    )
    left_join_scope_pre = verify_sql_pre_execution(left_join_scope_sql, left_join_context)
    assert left_join_scope_pre.is_accepted and left_join_scope_pre.proof_level == "unverifiable"

    def _comparison_sql(predicate: str) -> str:
        return (
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            f"{table_sql} WHERE {predicate}"
        )

    for predicate, expected_proof in (
        (partial_or, "unverifiable"),
        (category_or, "unverifiable"),
        (constant_restriction_or, "unverifiable"),
        (valid_or, "proven_match"),
    ):
        pre = verify_sql_pre_execution(_comparison_sql(predicate), context)
        assert pre.is_accepted and pre.proof_level == expected_proof, (predicate, pre)

def test_left_join_key_repeated_in_where_cannot_verify_restricted_cohort() -> None:
    import duckdb

    context_result = _resolve_scope(
        "Số đơn hàng trong Q3/1997",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=PeriodDraft(
                kind="range", start="1997-07-01", end_exclusive="1997-10-01", grain="quarter"
            ),
        ),
    )
    assert context_result.context is not None
    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE orders (o_orderkey BIGINT, o_orderdate DATE)")
    conn.execute("CREATE TABLE lineitem (l_orderkey BIGINT)")
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?)",
        [(1, date(1997, 7, 10)), (2, date(1997, 8, 10))],
    )
    conn.executemany("INSERT INTO lineitem VALUES (?)", [(1,), (2,)])
    sql = (
        "WITH picked AS (SELECT l_orderkey FROM lineitem LIMIT 1) "
        "SELECT COUNT(DISTINCT o.o_orderkey) AS order_count FROM orders o "
        "LEFT JOIN picked l ON o.o_orderkey = l.l_orderkey "
        "WHERE o.o_orderdate >= DATE '1997-07-01' AND o.o_orderdate < DATE '1997-10-01' "
        "AND o.o_orderkey = l.l_orderkey"
    )
    try:
        oracle = conn.execute(
            "SELECT COUNT(DISTINCT o_orderkey) FROM orders "
            "WHERE o_orderdate >= DATE '1997-07-01' AND o_orderdate < DATE '1997-10-01'"
        ).fetchone()[0]
        assert oracle == 2
        assert conn.execute(sql).fetchone()[0] == 1
        pre = verify_sql_pre_execution(sql, context_result.context)
        assert pre.is_accepted and pre.proof_level == "unverifiable"

        budget = create_query_budget(
            session_id="left-join-duplicate-key", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        attempt = _complete_budget_attempt(budget, task_id="task_1", plan_id=None, sql=sql)
        artifact = _run_duckdb_artifact(conn, sql, attempt_id=attempt.attempt_id)
        assert int(artifact.data[0]["order_count"]) == 1
        verification, _, _ = verify_post_execution_sync(
            [artifact],
            analysis_context=context_result.context,
            query_budget=budget,
            require_attempt_lineage=True,
        )
        order_count_facts = [
            fact for fact in verification.facts if fact.metric_or_measure == "order_count"
        ]
        assert order_count_facts
        assert all(fact.verdict != "verified" for fact in order_count_facts)
        status, _, _ = evaluate_completion(
            analysis_context=context_result.context,
            verification=verification,
            artifacts=[artifact],
            finalize_next_checks=True,
        )
        assert status != "COMPLETED"
    finally:
        conn.close()



def test_date_identity_does_not_borrow_null_proof_between_aliases() -> None:
    import sqlglot

    from src.agents.analytics.verification_core.metric_proofs import (
        _validate_conditional_predicate_in_agg,
    )
    from src.agents.analytics.verification_core.sql_scope import (
        _active_cohort_nonnull_cols,
        _verify_cohort_only_predicate,
    )

    select = sqlglot.parse_one(
        "SELECT * FROM lineitem x LEFT JOIN lineitem y ON x.l_orderkey = y.l_orderkey "
        "WHERE x.l_shipdate IS NOT NULL",
        read="duckdb",
    )
    known = _active_cohort_nonnull_cols(select, {}, None, [select.args["where"].this])
    assert "l_shipdate" not in known
    for sql in ("y.l_shipdate = y.l_shipdate", "x.l_shipdate = y.l_shipdate"):
        pred = sqlglot.parse_one(sql, read="duckdb")
        verdict, _, _ = _verify_cohort_only_predicate(pred, None, "l_shipdate", known)
        assert verdict == "unverifiable"
        assert _validate_conditional_predicate_in_agg(
            pred, None, "l_shipdate", nonnull_cols=known
        ) == "unverifiable"
    predicate = sqlglot.parse_one("y.l_shipdate = y.l_shipdate", read="duckdb")
    payload = sqlglot.parse_one("x.l_shipdate - x.l_shipdate", read="duckdb")
    assert _validate_conditional_predicate_in_agg(
        predicate, None, "l_shipdate", payload_expr=payload, nonnull_cols=set()
    ) == "unverifiable"
    unqualified_payload = sqlglot.parse_one("l_shipdate - l_shipdate", read="duckdb")
    assert _validate_conditional_predicate_in_agg(
        predicate, None, "l_shipdate", payload_expr=unqualified_payload, nonnull_cols=set()
    ) == "unverifiable"
    derived = sqlglot.parse_one(
        "SELECT * FROM (SELECT NULL AS l_shipdate) AS x", read="duckdb"
    )
    assert "l_shipdate" not in _active_cohort_nonnull_cols(derived, {}, None, ())

def test_codex_g4_r01_pre_execution_formula_missing_period_and_tautology_duckdb() -> None:
    conn = _setup_duckdb_tpch_mini()
    rev_ctx = _resolve_scope(
        "Doanh thu thuần năm 1995 cho phân khúc BUILDING",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            filters=[FilterDraft(column="customer.c_mktsegment", operator="eq", value="BUILDING")],
        ),
    )
    assert rev_ctx.context is not None

    # Case A1: SUM(l_extendedprice * l_discount) aliased as net_revenue -> WRONG_METRIC_FORMULA
    wrong_formula_sql = (
        "SELECT SUM(l.l_extendedprice * l.l_discount) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
        "AND c.c_mktsegment = 'BUILDING'"
    )
    assert conn.execute(wrong_formula_sql).fetchone() is not None
    res_wf = verify_sql_pre_execution(wrong_formula_sql, rev_ctx.context)
    assert not res_wf.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in res_wf.findings}

    # Case A2: late_delivery_rate inverted operator `<=` -> WRONG_METRIC_FORMULA
    late_ctx = _resolve_scope(
        "Tỷ lệ giao trễ năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
        ),
    ).context
    wrong_late = verify_sql_pre_execution(
        "SELECT COUNT(CASE WHEN l_receiptdate <= l_commitdate THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0) AS rate "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01'",
        late_ctx,
    )
    assert not wrong_late.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in wrong_late.findings}

    # Case B: Missing period filter completely -> MISSING_PERIOD_FILTER
    missing_period_sql = (
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE c.c_mktsegment = 'BUILDING'"
    )
    res_mp = verify_sql_pre_execution(missing_period_sql, rev_ctx.context)
    assert not res_mp.is_accepted and "MISSING_PERIOD_FILTER" in {f.code for f in res_mp.findings}

    # Case C1: Tautological `OR TRUE` neutralizes WHERE -> TAUTOLOGICAL_PREDICATE + MISSING_PERIOD_FILTER + CONTRADICTORY_SCOPE_FILTER
    taut_sql = (
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE (o.o_orderdate BETWEEN DATE '1995-01-01' AND DATE '1995-12-31' OR TRUE) "
        "AND (c.c_mktsegment = 'BUILDING' OR 1 = 1)"
    )
    res_taut = verify_sql_pre_execution(taut_sql, rev_ctx.context)
    taut_codes = {f.code for f in res_taut.findings}
    assert not res_taut.is_accepted and "TAUTOLOGICAL_PREDICATE" in taut_codes

    # Case C2: Disjunctive OR widening allowed filter -> CONTRADICTORY_SCOPE_FILTER
    or_widen_sql = (
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
        "AND (c.c_mktsegment = 'BUILDING' OR c.c_mktsegment = 'MACHINERY')"
    )
    res_or = verify_sql_pre_execution(or_widen_sql, rev_ctx.context)
    assert not res_or.is_accepted and "CONTRADICTORY_SCOPE_FILTER" in {f.code for f in res_or.findings}

    # Valid algebraic/date-trunc equivalences still accepted
    equiv_sql = (
        "WITH lines AS ("
        "SELECT o.o_orderdate, l.l_extendedprice - l.l_extendedprice * l.l_discount AS line_net "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE c.c_mktsegment = 'BUILDING' AND DATE_TRUNC('year', o.o_orderdate) = DATE '1995-01-01'"
        ") SELECT SUM(line_net) AS rev FROM lines"
    )
    assert conn.execute(equiv_sql).fetchone() is not None
    res_eq = verify_sql_pre_execution(equiv_sql, rev_ctx.context)
    assert res_eq.is_accepted and res_eq.proof_level == "equivalent_match"
    assert res_eq.column_metric_bindings.get("rev") == "net_revenue"


def test_cross_alias_same_name_predicates_stay_unverifiable() -> None:
    import sqlglot

    from src.agents.analytics.verification_core.metric_proofs import (
        _check_predicate_condition_for_rate,
        _validate_conditional_predicate_in_agg,
    )
    from src.agents.analytics.verification_core.sql_scope import (
        _classify_col_filter_conjunct,
        _verify_cohort_only_predicate,
        _verify_conjunctive_scope_filter,
    )

    nonnull_cols = {"l_orderkey"}
    for left_alias, right_alias in (("first_source", "second_source"), ("orders", "lineitem")):
        for operator, expected_kind in (("=", "tautology_nonnull"), ("<>", "always_empty")):
            same_source = sqlglot.parse_one(
                f"{left_alias}.l_orderkey {operator} {left_alias}.l_orderkey", read="duckdb"
            )
            assert _classify_col_filter_conjunct(same_source, "l_orderkey").kind == expected_kind

        for sql in (
            f"{left_alias}.l_orderkey = {right_alias}.l_orderkey",
            f"{left_alias}.l_orderkey <> {right_alias}.l_orderkey",
            f"{left_alias}.l_orderkey IN ({right_alias}.l_orderkey)",
            f"{left_alias}.l_orderkey NOT IN ({right_alias}.l_orderkey)",
        ):
            predicate = sqlglot.parse_one(sql, read="duckdb")
            classified = _classify_col_filter_conjunct(predicate, "l_orderkey")
            assert classified.kind == "unverifiable"

    predicate = sqlglot.parse_one(
        "first_source.l_orderkey = second_source.l_orderkey", read="duckdb"
    )
    assert _verify_cohort_only_predicate(
        predicate, None, None, nonnull_cols
    )[0] == "unverifiable"
    assert _validate_conditional_predicate_in_agg(
        predicate, None, None, nonnull_cols=nonnull_cols
    ) == "unverifiable"
    assert _verify_conjunctive_scope_filter(
        "l_orderkey", "eq", ["1"], [predicate]
    )[0] == "unverifiable"

    mixed_predicate = sqlglot.parse_one(
        "first_source.l_orderkey = second_source.l_orderkey OR first_source.l_quantity > 0",
        read="duckdb",
    )
    assert _verify_cohort_only_predicate(
        mixed_predicate, None, None, nonnull_cols
    )[0] == "unverifiable"
    assert _validate_conditional_predicate_in_agg(
        mixed_predicate, None, None, nonnull_cols=nonnull_cols
    ) == "unverifiable"
    assert _verify_conjunctive_scope_filter(
        "l_orderkey", "eq", ["1"], [mixed_predicate]
    )[0] == "unverifiable"

    mixed_always_true = sqlglot.parse_one(
        "first_source.l_orderkey = second_source.l_orderkey OR TRUE", read="duckdb"
    )
    assert _verify_conjunctive_scope_filter(
        "l_orderkey", "eq", ["1"], [mixed_always_true]
    )[0] == "contradicted_disjunct"
    redundant_mixed_always_true = sqlglot.parse_one(
        "first_source.l_orderkey = 1 AND "
        "(first_source.l_orderkey = second_source.l_orderkey OR TRUE)",
        read="duckdb",
    )
    assert _verify_conjunctive_scope_filter(
        "l_orderkey", "eq", ["1"], [redundant_mixed_always_true]
    )[0] == "matched"

    for sql, kind in (
        (
            "SUM(CASE WHEN first_source.l_returnflag = second_source.l_returnflag THEN 1 ELSE 0 END)",
            "returned",
        ),
        (
            "SUM(CASE WHEN first_source.l_receiptdate > second_source.l_commitdate THEN 1 ELSE 0 END)",
            "late",
        ),
    ):
        aggregate = sqlglot.parse_one(sql, read="duckdb")
        assert _check_predicate_condition_for_rate(aggregate, kind) == "unverifiable"

