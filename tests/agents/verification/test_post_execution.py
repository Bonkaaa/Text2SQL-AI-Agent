"""Gate 4 post execution regressions."""

from __future__ import annotations

from tests.agents.verification._support import *


@pytest.mark.asyncio
async def test_codex_g4_r03_rollup_cube_overlapping_partitions_and_single_null_group() -> None:
    conn = _setup_duckdb_tpch_mini()
    cmp_res = _resolve_scope(
        "So sánh doanh thu thuần năm 1995 với năm 1994 theo phân khúc khách hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            baseline=BaselineDraft(kind="explicit", start="1994-01-01", end_exclusive="1995-01-01", grain="year"),
            dimensions=["customer_segment"],
        ),
    )
    assert cmp_res.context is not None

    # Overlapping ROLLUP subtotals must be blocked and contradicted!
    rollup_sql = (
        "SELECT COALESCE(c.c_mktsegment, 'NULL_SEG') AS segment, "
        "SUM(CASE WHEN o.o_orderdate >= DATE '1994-01-01' AND o.o_orderdate < DATE '1995-01-01' "
        "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS y1994_net_revenue, "
        "SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
        "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS y1995_net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "GROUP BY c.c_mktsegment, ROLLUP(o.o_orderkey)"
    )
    art_rollup = _run_duckdb_artifact(conn, rollup_sql, task_id="task_1")
    ver_r, derived_r, _ = await verify_post_execution([art_rollup], analysis_context=cmp_res.context)
    assert ver_r.artifact_lineage[0].can_derive_total is False
    assert "OVERLAPPING_PARTITION_GROUPS" in {f.code for f in ver_r.findings}
    assert derived_r == []
    st_r, rt_r, _ = evaluate_completion(
        analysis_context=cmp_res.context, verification=ver_r, artifacts=[art_rollup], finalize_next_checks=True
    )
    assert st_r == "PARTIAL" and rt_r == "partial"

    # Valid non-overlapping partition INCLUDING a single NULL segment group rolls up cleanly
    valid_null_sql = (
        "SELECT c.c_mktsegment AS segment, "
        "SUM(CASE WHEN o.o_orderdate >= DATE '1994-01-01' AND o.o_orderdate < DATE '1995-01-01' "
        "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS y1994_net_revenue, "
        "SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
        "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS y1995_net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "GROUP BY c.c_mktsegment"
    )
    art_valid_null = _run_duckdb_artifact(conn, valid_null_sql, task_id="task_1")
    assert any(r["segment"] is None for r in art_valid_null.data)
    ver_vn, derived_vn, _ = await verify_post_execution([art_valid_null], analysis_context=cmp_res.context)
    assert ver_vn.artifact_lineage[0].can_derive_total is True
    assert ver_vn.totals_reconciled is True and len(derived_vn) == 1
    st_vn, rt_vn, _ = evaluate_completion(
        analysis_context=cmp_res.context, verification=ver_vn, artifacts=[art_valid_null], finalize_next_checks=True
    )
    assert st_vn == "COMPLETED" and rt_vn == "answer"

@pytest.mark.asyncio
async def test_codex_g4_r04_multi_metric_binding_and_partial_vs_complete_requirements() -> None:
    conn = _setup_duckdb_tpch_mini()
    multi_res = _resolve_scope(
        "Tổng doanh thu thuần và tổng thuế năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue"), MetricDraft(metric_ref="total_tax")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
        ),
    )
    assert multi_res.context is not None

    # Single-metric artifact when 2 metrics are required -> total_tax is missing -> PARTIAL
    only_net_sql = (
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS col_x "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01'"
    )
    art_only_net = _run_duckdb_artifact(conn, only_net_sql, task_id="task_1")
    # Multi-step simulates partial execution where task_1 only ran net_revenue
    partial_plan = AnalysisPlan(
        plan_id="plan_mm",
        goal="Doanh thu và thuế",
        tasks=[
            AnalysisTask(task_id="task_1", plan_id="plan_mm", description="net_revenue", requirement_refs=[r.requirement_id for r in multi_res.context.requirements if "net_revenue" in r.metric_refs] or ["req_1"], status="COMPLETED"),
            AnalysisTask(task_id="task_2", plan_id="plan_mm", description="total_tax", requirement_refs=[r.requirement_id for r in multi_res.context.requirements if "total_tax" in r.metric_refs] or ["req_2"], status="FAILED"),
        ],
    )
    ver_p, _, _ = await verify_post_execution(
        [art_only_net],
        analysis_context=multi_res.context,
        plan=partial_plan,
    )
    combined_req = AnalysisRequirement(
        requirement_id="req_both",
        objective_kind="metric_value",
        description="Cả doanh thu thuần và tổng thuế",
        metric_refs=["net_revenue", "total_tax"],
    )
    st_p, rt_p, ver_p = evaluate_completion(
        analysis_context=multi_res.context,
        requirements=[combined_req],
        verification=ver_p,
        artifacts=[art_only_net],
        finalize_next_checks=True,
    )
    assert st_p == "PARTIAL" and rt_p == "partial"
    assert ver_p.requirement_verdicts[0].verdict == "missing"

    # Reversed-order opaque aliases -> AST binds col_a->total_tax and col_b->net_revenue accurately
    rev_alias_sql = (
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount) * l.l_tax) AS col_a, "
        "SUM(l.l_extendedprice * (1 - l.l_discount)) AS col_b "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01'"
    )
    art_both = _run_duckdb_artifact(conn, rev_alias_sql, task_id="task_1")
    ver_ok, _, _ = await verify_post_execution([art_both], analysis_context=multi_res.context)
    by_measure = {f.metric_or_measure: f for f in ver_ok.facts}
    assert {"net_revenue", "total_tax"} <= set(by_measure.keys())
    st_ok, rt_ok, ver_ok = evaluate_completion(
        analysis_context=multi_res.context,
        requirements=[combined_req],
        verification=ver_ok,
        artifacts=[art_both],
        finalize_next_checks=True,
    )
    assert st_ok == "COMPLETED" and rt_ok == "answer"
    assert ver_ok.requirement_verdicts[0].verdict == "satisfied"

@pytest.mark.asyncio
async def test_codex_g4_r2_03_inner_cte_rollup_cube_grouping_sets_and_unsafe_join_block_rollup() -> None:
    """Block rollup & total double-counting when ROLLUP/CUBE/GROUPING SETS or bogus JOIN sits inside a CTE."""
    conn = _setup_duckdb_tpch_mini()
    cmp_res = _resolve_scope(
        "So sánh doanh thu thuần năm 1995 với năm 1994 theo phân khúc khách hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            baseline=BaselineDraft(kind="explicit", start="1994-01-01", end_exclusive="1995-01-01", grain="year"),
            dimensions=["customer_segment"],
        ),
    )
    assert cmp_res.context is not None
    bd_ctx = _resolve_scope(
        "Doanh thu thuần năm 1995 theo phân khúc khách hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["customer_segment"],
        ),
    ).context
    assert bd_ctx is not None

    # 1. Inner CTE with ROLLUP fed into outer GROUP BY breakdown + additive rollup check -> blocked
    inner_rollup_sql = (
        "WITH seg_rollup AS ("
        "SELECT c.c_mktsegment AS seg, "
        "SUM(l.l_extendedprice * (1 - l.l_discount)) AS sub_rev "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
        "GROUP BY ROLLUP(c.c_mktsegment)"
        ") "
        "SELECT COALESCE(seg, 'TOTAL') AS segment, SUM(sub_rev) AS net_revenue "
        "FROM seg_rollup GROUP BY 1"
    )
    budget = create_query_budget(session_id="s_r2_03", turn_id="t_r2_03", owner_user_id="u_r2")
    att1 = _complete_budget_attempt(budget, task_id="task_1", plan_id="p_r2_03", sql=inner_rollup_sql)
    art1 = _run_duckdb_artifact(conn, inner_rollup_sql, task_id="task_1", attempt_id=att1.attempt_id)
    ver1, derived1, _ = await verify_post_execution(
        [art1], analysis_context=bd_ctx, query_budget=budget, require_attempt_lineage=True
    )
    assert ver1.artifact_lineage[0].can_derive_total is False
    assert derived1 == []
    st1, rt1, ver1 = evaluate_completion(
        analysis_context=bd_ctx, verification=ver1, artifacts=[art1], finalize_next_checks=True
    )
    assert st1 == "PARTIAL" and rt1 == "partial" and ver1.overall_verdict != "verified"

    # 2. Inner CTE with ROLLUP summed to a scalar -> WRONG_METRIC_FORMULA (no silent SUM(SUM) collapse!)
    scalar_rollup_sql = (
        "WITH seg_rollup AS ("
        "SELECT c.c_mktsegment AS seg, "
        "SUM(l.l_extendedprice * (1 - l.l_discount)) AS sub_rev "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
        "GROUP BY CUBE(c.c_mktsegment)"
        ") SELECT SUM(sub_rev) AS net_revenue FROM seg_rollup"
    )
    single_ctx = _resolve_scope(
        "Doanh thu thuần năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
        ),
    ).context
    assert single_ctx is not None
    pre_sc = verify_sql_pre_execution(scalar_rollup_sql, single_ctx)
    assert not pre_sc.is_accepted and "WRONG_METRIC_FORMULA" in {f.code for f in pre_sc.findings}

    # 3. Direct comparison breakdown with invalid join key cannot synthesize totals via rollup
    bad_join_cmp_sql = (
        "SELECT COALESCE(c.c_mktsegment, 'NULL_SEG') AS segment, "
        "SUM(CASE WHEN o.o_orderdate >= DATE '1994-01-01' AND o.o_orderdate < DATE '1995-01-01' "
        "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS y1994_net_revenue, "
        "SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
        "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS y1995_net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_orderkey = c.c_custkey "
        "GROUP BY 1"
    )
    att2 = _complete_budget_attempt(budget, task_id="task_2", plan_id="p_r2_03", sql=bad_join_cmp_sql)
    art2 = _run_duckdb_artifact(conn, bad_join_cmp_sql, task_id="task_2", attempt_id=att2.attempt_id)
    ver2, derived2, _ = await verify_post_execution(
        [art2], analysis_context=cmp_res.context, query_budget=budget, require_attempt_lineage=True
    )
    assert ver2.artifact_lineage[0].can_derive_total is False
    assert ver2.artifact_lineage[0].rollup_blocked_reason in {"INVALID_JOIN_KEY", "unsafe_join_condition"}
    assert derived2 == []
    from src.agents.analytics.verification_core.post_execution import (
        _check_rollup_sql_conditions,
    )

    direct_ok_rollup, direct_reason_rollup = _check_rollup_sql_conditions(
        inner_rollup_sql, ver1.artifact_lineage[0], bd_ctx, pre_proof="proven_match"
    )
    assert not direct_ok_rollup and direct_reason_rollup == "overlapping_grouping_sets"
    direct_ok_join, direct_reason_join = _check_rollup_sql_conditions(
        bad_join_cmp_sql, ver2.artifact_lineage[0], cmp_res.context, pre_proof="proven_match"
    )
    assert not direct_ok_join and direct_reason_join == "unsafe_join_condition"

@pytest.mark.asyncio
async def test_codex_g4_r3_03_multi_hop_cte_wrapped_sum_and_derived_table_rollup_blocked_on_scalar_path() -> None:
    """Block 2-hop CTE, SELECT *, SUM(rev)+0, inline derived-table, and pass-through ROLLUP on scalar path."""
    conn = _setup_r3_duckdb_fixture()
    jan_ctx = _resolve_scope(
        "Doanh thu thuần tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert jan_ctx is not None
    budget = create_query_budget(session_id="s_r3_03", turn_id="t_r3_03", owner_user_id="u_r3")

    # 1. Exact Codex R3-03 two-hop CTE repro + SELECT *, SUM(rev)+0, inline subquery ROLLUP, direct pass-through
    for bad_rollup_sql, tid in (
        (
            (
                "WITH r AS ("
                "SELECT o.o_orderkey, SUM(l.l_extendedprice * (1 - l.l_discount)) AS rev "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
                "GROUP BY ROLLUP(o.o_orderkey)"
                "), r2 AS (SELECT rev FROM r) "
                "SELECT SUM(rev) AS net_revenue FROM r2"
            ),
            "task_1",
        ),
        (
            (
                "WITH r AS ("
                "SELECT o.o_orderkey, SUM(l.l_extendedprice * (1 - l.l_discount)) AS rev "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
                "GROUP BY ROLLUP(o.o_orderkey)"
                "), r2 AS (SELECT * FROM r) "
                "SELECT SUM(rev) AS net_revenue FROM r2"
            ),
            "task_2",
        ),
        (
            (
                "WITH r AS ("
                "SELECT o.o_orderkey, SUM(l.l_extendedprice * (1 - l.l_discount)) AS rev "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
                "GROUP BY ROLLUP(o.o_orderkey)"
                ") SELECT SUM(rev) + 0 AS net_revenue FROM r"
            ),
            "task_3",
        ),
        (
            (
                "SELECT SUM(rev) AS net_revenue FROM ("
                "SELECT o.o_orderkey, SUM(l.l_extendedprice * (1 - l.l_discount)) AS rev "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
                "GROUP BY ROLLUP(o.o_orderkey)"
                ") sub"
            ),
            "task_4",
        ),
        (
            (
                "WITH r AS ("
                "SELECT o.o_orderkey, SUM(l.l_extendedprice * (1 - l.l_discount)) AS rev "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
                "GROUP BY ROLLUP(o.o_orderkey)"
                ") SELECT rev AS net_revenue FROM r WHERE o_orderkey IS NULL"
            ),
            "task_5",
        ),
    ):
        pre_r = verify_sql_pre_execution(bad_rollup_sql, jan_ctx)
        assert not pre_r.is_accepted and pre_r.proof_level == "proven_contradiction"
        assert {"OVERLAPPING_PARTITION_GROUPS", "WRONG_METRIC_FORMULA"} & {f.code for f in pre_r.findings}
        att_r = _complete_budget_attempt(budget, task_id=tid, plan_id="p_r3_03", sql=bad_rollup_sql)
        art_r = _run_duckdb_artifact(conn, bad_rollup_sql, task_id=tid, attempt_id=att_r.attempt_id)
        ver_r, _, _ = await verify_post_execution(
            [art_r], analysis_context=jan_ctx, query_budget=budget, require_attempt_lineage=True
        )
        st_r, rt_r, ver_r = evaluate_completion(analysis_context=jan_ctx, verification=ver_r, artifacts=[art_r], finalize_next_checks=True)
        assert st_r == "PARTIAL" and rt_r == "partial" and ver_r.overall_verdict != "verified"

    # 2. Valid plain two-hop grouped CTE equivalence remains accepted & COMPLETED / verified (270.0000)
    ok_two_hop_sql = (
        "WITH r AS ("
        "SELECT o.o_orderkey, SUM(l.l_extendedprice * (1 - l.l_discount)) AS rev "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
        "GROUP BY o.o_orderkey"
        "), r2 AS (SELECT rev FROM r) "
        "SELECT SUM(rev) AS net_revenue FROM r2"
    )
    ok_pre = verify_sql_pre_execution(ok_two_hop_sql, jan_ctx)
    assert ok_pre.is_accepted and ok_pre.proof_level == "equivalent_match"
    ok_budget = create_query_budget(session_id="s_r3_03_ok", turn_id="t_r3_03_ok", owner_user_id="u_r3")
    att_ok = _complete_budget_attempt(ok_budget, task_id="task_1", plan_id="p_r3_03_ok", sql=ok_two_hop_sql)
    art_ok = _run_duckdb_artifact(conn, ok_two_hop_sql, task_id="task_1", attempt_id=att_ok.attempt_id)
    assert art_ok.data[0]["net_revenue"] == "270.0000"
    ver_ok, _, _ = await verify_post_execution(
        [art_ok], analysis_context=jan_ctx, query_budget=ok_budget, require_attempt_lineage=True
    )
    st_ok, rt_ok, ver_ok = evaluate_completion(analysis_context=jan_ctx, verification=ver_ok, artifacts=[art_ok], finalize_next_checks=True)
    assert st_ok == "COMPLETED" and rt_ok == "answer" and ver_ok.overall_verdict == "verified"

def test_rounded_period_totals_use_proven_delta_and_reject_reversed_formula() -> None:
    from decimal import ROUND_HALF_UP, Decimal

    import duckdb

    period_ctx = _resolve_scope(
        "So sánh doanh thu thuần tháng 5/1998 với tháng 4/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1998-05-01", end_exclusive="1998-06-01", grain="month"
            ),
            baseline=BaselineDraft(
                kind="explicit", start="1998-04-01", end_exclusive="1998-05-01", grain="month"
            ),
        ),
    )
    assert period_ctx.context is not None
    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE orders (o_orderkey BIGINT, o_orderdate DATE)")
    conn.execute(
        "CREATE TABLE lineitem (l_orderkey BIGINT, l_extendedprice DECIMAL(20,4), "
        "l_discount DECIMAL(9,4), l_shipmode VARCHAR)"
    )
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?)",
        [(1, date(1998, 4, 15)), (2, date(1998, 5, 15))],
    )
    conn.executemany(
        "INSERT INTO lineitem VALUES (?, ?, ?, ?)",
        [
            (1, Decimal("1000000.0051"), Decimal(0), "SHIP"),
            (2, Decimal("999500.0048"), Decimal(0), "SHIP"),
        ],
    )

    baseline_sum = (
        "SUM(CASE WHEN o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-05-01' "
        "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END)"
    )
    focal_sum = (
        "SUM(CASE WHEN o.o_orderdate >= DATE '1998-05-01' AND o.o_orderdate < DATE '1998-06-01' "
        "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END)"
    )
    sql = (
        f"SELECT ROUND({baseline_sum}, 4) AS apr_1998_net_revenue, "
        f"ROUND({focal_sum}, 4) AS may_1998_net_revenue, "
        f"ROUND({focal_sum} - {baseline_sum}, 4) AS revenue_delta "
        "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
        "WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-06-01'"
    )
    try:
        expected_pct = (
            (Decimal("-500.0003") * Decimal(100)) / Decimal("1000000.0051")
        ).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        budget = create_query_budget(
            session_id="rounded-period-values", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        attempt = _complete_budget_attempt(budget, task_id="task_1", plan_id=None, sql=sql)
        artifact = _run_duckdb_artifact(conn, sql, attempt_id=attempt.attempt_id)
        verification, _, _ = verify_post_execution_sync(
            [artifact],
            analysis_context=period_ctx.context,
            query_budget=budget,
            require_attempt_lineage=True,
        )
        by_measure = {fact.metric_or_measure: fact for fact in verification.facts}
        assert artifact.data[0]["apr_1998_net_revenue"] == "1000000.0051"
        assert artifact.data[0]["may_1998_net_revenue"] == "999500.0048"
        assert artifact.data[0]["revenue_delta"] == "-500.0003"
        assert by_measure["total_delta"].canonical_value == "-500.0003"
        assert by_measure["total_delta"].verdict == "verified"
        assert by_measure["pct_change"].canonical_value == f"{expected_pct:.4f}"
        assert by_measure["pct_change"].verdict == "verified"
        assert verification.artifact_lineage[0].lineage_valid is True

        cte_sql = (
            f"WITH period_totals AS ({sql}) "
            "SELECT apr_1998_net_revenue, may_1998_net_revenue, revenue_delta FROM period_totals"
        )
        cte_budget = create_query_budget(
            session_id="cte-rounded-period-values", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        cte_attempt = _complete_budget_attempt(
            cte_budget, task_id="task_1", plan_id=None, sql=cte_sql
        )
        cte_artifact = _run_duckdb_artifact(conn, cte_sql, attempt_id=cte_attempt.attempt_id)
        cte_verification, _, _ = verify_post_execution_sync(
            [cte_artifact],
            analysis_context=period_ctx.context,
            query_budget=cte_budget,
            require_attempt_lineage=True,
        )
        cte_facts = {fact.metric_or_measure: fact for fact in cte_verification.facts}
        assert cte_facts["total_delta"].canonical_value == "-500.0003"
        assert cte_facts["total_delta"].verdict == "verified"

        cast_sql = (
            f"SELECT CAST({baseline_sum} AS DECIMAL(18, 2)) AS apr_1998_net_revenue, "
            f"CAST({focal_sum} AS DECIMAL(18, 2)) AS may_1998_net_revenue "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-06-01'"
        )
        cast_budget = create_query_budget(
            session_id="lossy-period-cast", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        cast_attempt = _complete_budget_attempt(
            cast_budget, task_id="task_1", plan_id=None, sql=cast_sql
        )
        cast_artifact = _run_duckdb_artifact(conn, cast_sql, attempt_id=cast_attempt.attempt_id)
        cast_verification, _, _ = verify_post_execution_sync(
            [cast_artifact],
            analysis_context=period_ctx.context,
            query_budget=cast_budget,
            require_attempt_lineage=True,
        )
        assert "LOSSY_METRIC_PRECISION" in {finding.code for finding in cast_verification.findings}
        assert not any(fact.verdict == "verified" for fact in cast_verification.facts)

        shadowed_cte_sql = (
            f"WITH period_totals AS ({sql}), "
            "shadow AS (WITH period_totals AS (SELECT 1 AS marker) "
            "SELECT marker FROM period_totals) "
            "SELECT apr_1998_net_revenue, may_1998_net_revenue, revenue_delta "
            "FROM period_totals WHERE EXISTS (SELECT 1 FROM shadow)"
        )
        shadow_budget = create_query_budget(
            session_id="shadowed-period-cte", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        shadow_attempt = _complete_budget_attempt(
            shadow_budget, task_id="task_1", plan_id=None, sql=shadowed_cte_sql
        )
        shadow_artifact = _run_duckdb_artifact(
            conn, shadowed_cte_sql, attempt_id=shadow_attempt.attempt_id
        )
        shadow_verification, _, _ = verify_post_execution_sync(
            [shadow_artifact],
            analysis_context=period_ctx.context,
            query_budget=shadow_budget,
            require_attempt_lineage=True,
        )
        shadow_deltas = [
            fact for fact in shadow_verification.facts if fact.metric_or_measure == "total_delta"
        ]
        assert not any(
            fact.verdict == "verified" and fact.canonical_value is not None
            for fact in shadow_deltas
        )

        conn.executemany(
            "INSERT INTO orders VALUES (?, ?)",
            [(3, date(1998, 4, 15)), (4, date(1998, 5, 15)), (5, date(1998, 4, 15)), (6, date(1998, 5, 15))],
        )
        conn.executemany(
            "INSERT INTO lineitem VALUES (?, ?, ?, ?)",
            [
                (3, Decimal("500.0051"), Decimal(0), "AIR"),
                (4, Decimal("499.9948"), Decimal(0), "AIR"),
                (5, Decimal("100.0049"), Decimal(0), "MAIL"),
                (6, Decimal("200.0048"), Decimal(0), "MAIL"),
            ],
        )
        grouped_sql = (
            f"SELECT l.l_shipmode, ROUND({baseline_sum}, 4) AS apr_1998_net_revenue, "
            f"ROUND({focal_sum}, 4) AS may_1998_net_revenue, "
            f"ROUND({focal_sum} - {baseline_sum}, 4) AS revenue_delta "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-06-01' "
            "GROUP BY l.l_shipmode ORDER BY revenue_delta ASC"
        )
        grouped_budget = create_query_budget(
            session_id="rounded-group-values", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        grouped_attempt = _complete_budget_attempt(
            grouped_budget, task_id="task_1", plan_id=None, sql=grouped_sql
        )
        grouped_artifact = _run_duckdb_artifact(
            conn, grouped_sql, attempt_id=grouped_attempt.attempt_id
        )
        grouped_verification, _, _ = verify_post_execution_sync(
            [grouped_artifact],
            analysis_context=period_ctx.context,
            query_budget=grouped_budget,
            require_attempt_lineage=True,
        )
        grouped_deltas = sorted(
            (
                fact
                for fact in grouped_verification.facts
                if fact.metric_or_measure == "group_delta"
            ),
            key=lambda fact: fact.rank or 99,
        )
        assert [(fact.entity_key["value"], fact.canonical_value, fact.rank, fact.verdict) for fact in grouped_deltas] == [
            ("SHIP", "-500.0003", 1, "verified"),
            ("MAIL", "99.9999", 2, "verified"),
            ("AIR", "-0.0103", 3, "verified"),
        ]

        cte_grouped_sql = (
            f"WITH rounded_breakdown AS ({grouped_sql}) "
            "SELECT l_shipmode, 0 AS guard_a, 0 AS guard_b, 0 AS guard_c, "
            "apr_1998_net_revenue, may_1998_net_revenue, revenue_delta "
            "FROM rounded_breakdown "
            "GROUP BY l_shipmode, apr_1998_net_revenue, may_1998_net_revenue, revenue_delta"
        )
        cte_grouped_budget = create_query_budget(
            session_id="cte-rounded-group-rollup", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        cte_grouped_attempt = _complete_budget_attempt(
            cte_grouped_budget, task_id="task_1", plan_id=None, sql=cte_grouped_sql
        )
        cte_grouped_artifact = _run_duckdb_artifact(
            conn, cte_grouped_sql, attempt_id=cte_grouped_attempt.attempt_id
        )
        cte_grouped_verification, _, _ = verify_post_execution_sync(
            [cte_grouped_artifact],
            analysis_context=period_ctx.context,
            query_budget=cte_grouped_budget,
            require_attempt_lineage=True,
        )
        assert not any(
            fact.metric_or_measure == "total_delta"
            and fact.verdict == "verified"
            and fact.canonical_value is not None
            for fact in cte_grouped_verification.facts
        )

        wrong_sql = sql.replace(
            f"ROUND({focal_sum} - {baseline_sum}, 4)",
            f"ROUND({baseline_sum} - {focal_sum}, 4)",
        )
        wrong_budget = create_query_budget(
            session_id="wrong-period-polarity", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        wrong_attempt = _complete_budget_attempt(
            wrong_budget, task_id="task_1", plan_id=None, sql=wrong_sql
        )
        wrong_artifact = _run_duckdb_artifact(conn, wrong_sql, attempt_id=wrong_attempt.attempt_id)
        wrong_verification, _, _ = verify_post_execution_sync(
            [wrong_artifact],
            analysis_context=period_ctx.context,
            query_budget=wrong_budget,
            require_attempt_lineage=True,
        )
        wrong_delta = next(
            fact for fact in wrong_verification.facts if fact.metric_or_measure == "total_delta"
        )
        assert wrong_delta.verdict == "contradicted"
        assert "ROW_DELTA_MISMATCH" in {finding.code for finding in wrong_verification.findings}

        unknown_sql = sql.replace(
            f"ROUND({focal_sum} - {baseline_sum}, 4)",
            f"ROUND({focal_sum} + {baseline_sum}, 4)",
        )
        unknown_budget = create_query_budget(
            session_id="unproven-period-delta", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        unknown_attempt = _complete_budget_attempt(
            unknown_budget, task_id="task_1", plan_id=None, sql=unknown_sql
        )
        unknown_artifact = _run_duckdb_artifact(conn, unknown_sql, attempt_id=unknown_attempt.attempt_id)
        unknown_verification, _, _ = verify_post_execution_sync(
            [unknown_artifact],
            analysis_context=period_ctx.context,
            query_budget=unknown_budget,
            require_attempt_lineage=True,
        )
        unknown_delta = next(
            fact for fact in unknown_verification.facts if fact.metric_or_measure == "total_delta"
        )
        assert unknown_delta.verdict == "unverifiable"
        assert unknown_delta.canonical_value is None

        conn.executemany(
            "INSERT INTO orders VALUES (?, ?)",
            [(7, date(1998, 4, 15)), (8, date(1998, 5, 15))],
        )
        conn.executemany(
            "INSERT INTO lineitem VALUES (?, ?, ?, ?)",
            [
                (7, Decimal("0.0040"), Decimal(0), "ZERO"),
                (8, Decimal("1.0000"), Decimal(0), "ZERO"),
            ],
        )
        zero_context_result = _resolve_scope(
            "So sánh doanh thu thuần tháng 5/1998 với tháng 4/1998 cho ship mode ZERO",
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=PeriodDraft(
                    kind="range", start="1998-05-01", end_exclusive="1998-06-01", grain="month"
                ),
                baseline=BaselineDraft(
                    kind="explicit", start="1998-04-01", end_exclusive="1998-05-01", grain="month"
                ),
                filters=[FilterDraft(column="l_shipmode", operator="eq", value="ZERO")],
            ),
        )
        assert zero_context_result.context is not None
        zero_sql = sql.replace(
            "WHERE o.o_orderdate >=",
            "WHERE l.l_shipmode = 'ZERO' AND o.o_orderdate >=",
        )
        zero_budget = create_query_budget(
            session_id="rounded-zero-baseline", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        zero_attempt = _complete_budget_attempt(
            zero_budget, task_id="task_1", plan_id=None, sql=zero_sql
        )
        zero_artifact = _run_duckdb_artifact(conn, zero_sql, attempt_id=zero_attempt.attempt_id)
        zero_verification, _, _ = verify_post_execution_sync(
            [zero_artifact],
            analysis_context=zero_context_result.context,
            query_budget=zero_budget,
            require_attempt_lineage=True,
        )
        zero_facts = {fact.metric_or_measure: fact for fact in zero_verification.facts}
        assert zero_artifact.data[0]["apr_1998_net_revenue"] == "0.0040"
        assert zero_facts["total_delta"].canonical_value == "0.9960"
        assert zero_facts["pct_change"].verdict == "unverifiable"
        assert zero_facts["pct_change"].is_undefined is False

        long_sql = (
            "SELECT CASE WHEN o.o_orderdate < DATE '1998-05-01' THEN 'April' ELSE 'May' END AS month_name, "
            "ROUND(SUM(l.l_extendedprice * (1 - l.l_discount)), 4) AS net_revenue "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE l.l_shipmode = 'ZERO' AND o.o_orderdate >= DATE '1998-04-01' "
            "AND o.o_orderdate < DATE '1998-06-01' GROUP BY month_name ORDER BY month_name"
        )
        long_budget = create_query_budget(
            session_id="long-format-rounded-periods", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        long_attempt = _complete_budget_attempt(long_budget, task_id="task_1", plan_id=None, sql=long_sql)
        long_artifact = _run_duckdb_artifact(conn, long_sql, attempt_id=long_attempt.attempt_id)
        long_verification, _, _ = verify_post_execution_sync(
            [long_artifact],
            analysis_context=zero_context_result.context,
            query_budget=long_budget,
            require_attempt_lineage=True,
        )
        long_facts = {fact.metric_or_measure: fact for fact in long_verification.facts}
        assert long_artifact.data[0]["net_revenue"] == "0.0040"
        assert long_facts["total_delta"].verdict == "unverifiable"
        assert long_facts["total_delta"].canonical_value is None
        assert long_facts["pct_change"].verdict == "unverifiable"
        assert long_facts["pct_change"].is_undefined is False

        union_sql = (
            f"SELECT 'FIRST' AS l_shipmode, ROUND({baseline_sum}, 4) AS apr_1998_net_revenue, "
            f"ROUND({focal_sum}, 4) AS may_1998_net_revenue, "
            f"ROUND({focal_sum} - {baseline_sum}, 4) AS revenue_delta "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-06-01' "
            "UNION ALL "
            f"SELECT 'SECOND', ROUND({baseline_sum}, 4), ROUND({focal_sum}, 4), "
            f"ROUND({focal_sum} - {baseline_sum}, 4) "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-06-01'"
        )
        union_budget = create_query_budget(
            session_id="union-rounded-periods", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        union_attempt = _complete_budget_attempt(
            union_budget, task_id="task_1", plan_id=None, sql=union_sql
        )
        union_artifact = _run_duckdb_artifact(conn, union_sql, attempt_id=union_attempt.attempt_id)
        union_verification, _, _ = verify_post_execution_sync(
            [union_artifact],
            analysis_context=period_ctx.context,
            query_budget=union_budget,
            require_attempt_lineage=True,
        )
        union_period_facts = [
            fact
            for fact in union_verification.facts
            if fact.metric_or_measure in {"total_delta", "group_delta"}
        ]
        assert union_period_facts
        assert all(fact.verdict == "unverifiable" for fact in union_period_facts)
        assert all(fact.rank is None for fact in union_period_facts)

        nested_sql = sql.replace(
            f"ROUND({baseline_sum}, 4)", f"ROUND(ROUND({baseline_sum}, 1), 4)"
        ).replace(
            f"ROUND({focal_sum}, 4)", f"ROUND(ROUND({focal_sum}, 1), 4)"
        ).replace(
            f"ROUND({focal_sum} - {baseline_sum}, 4)",
            f"ROUND(ROUND({focal_sum} - {baseline_sum}, 1), 4)",
        )
        nested_budget = create_query_budget(
            session_id="nested-period-rounding", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        nested_attempt = _complete_budget_attempt(
            nested_budget, task_id="task_1", plan_id=None, sql=nested_sql
        )
        nested_artifact = _run_duckdb_artifact(conn, nested_sql, attempt_id=nested_attempt.attempt_id)
        nested_verification, _, _ = verify_post_execution_sync(
            [nested_artifact],
            analysis_context=period_ctx.context,
            query_budget=nested_budget,
            require_attempt_lineage=True,
        )
        assert "LOSSY_METRIC_PRECISION" in {finding.code for finding in nested_verification.findings}
        assert not any(fact.verdict == "verified" for fact in nested_verification.facts)

        cross_budget = create_query_budget(
            session_id="cross-rounded-artifacts", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        direct_attempt = _complete_budget_attempt(
            cross_budget, task_id="direct_totals", plan_id=None, sql=sql
        )
        grouped_attempt = _complete_budget_attempt(
            cross_budget, task_id="breakdown", plan_id=None, sql=grouped_sql
        )
        direct_artifact = _run_duckdb_artifact(
            conn, sql, task_id="direct_totals", attempt_id=direct_attempt.attempt_id
        )
        cross_grouped_artifact = _run_duckdb_artifact(
            conn, grouped_sql, task_id="breakdown", attempt_id=grouped_attempt.attempt_id
        )
        cross_verification, _, _ = verify_post_execution_sync(
            [direct_artifact, cross_grouped_artifact],
            analysis_context=period_ctx.context,
            query_budget=cross_budget,
            require_attempt_lineage=True,
        )
        assert cross_verification.totals_reconciled is True
        assert cross_verification.contributions_reconciled is True
        cross_contributions = {
            fact.entity_key["value"]: fact
            for fact in cross_verification.facts
            if fact.metric_or_measure == "group_contribution"
        }
        assert set(cross_contributions) == {"SHIP", "AIR", "MAIL", "ZERO"}
        assert cross_contributions["SHIP"].entity_key["share_pct"] == "125.31%"
        assert cross_contributions["SHIP"].verdict == "verified"

        nested_direct_sql = sql.replace(
            f"ROUND({baseline_sum}, 4)", f"ROUND(ROUND({baseline_sum}, 1), 4)"
        ).replace(
            f"ROUND({focal_sum}, 4)", f"ROUND(ROUND({focal_sum}, 1), 4)"
        )
        exact_grouped_sql = (
            f"SELECT l.l_shipmode, {baseline_sum} AS apr_1998_net_revenue, "
            f"{focal_sum} AS may_1998_net_revenue, {focal_sum} - {baseline_sum} AS revenue_delta "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-06-01' "
            "GROUP BY l.l_shipmode"
        )
        nested_cross_budget = create_query_budget(
            session_id="nested-direct-unknown-reconciliation",
            turn_id=str(uuid.uuid4()),
            owner_user_id="user",
        )
        nested_direct_attempt = _complete_budget_attempt(
            nested_cross_budget, task_id="nested_direct", plan_id=None, sql=nested_direct_sql
        )
        exact_grouped_attempt = _complete_budget_attempt(
            nested_cross_budget, task_id="exact_breakdown", plan_id=None, sql=exact_grouped_sql
        )
        nested_direct_artifact = _run_duckdb_artifact(
            conn,
            nested_direct_sql,
            task_id="nested_direct",
            attempt_id=nested_direct_attempt.attempt_id,
        )
        exact_grouped_artifact = _run_duckdb_artifact(
            conn,
            exact_grouped_sql,
            task_id="exact_breakdown",
            attempt_id=exact_grouped_attempt.attempt_id,
        )
        nested_cross_verification, _, _ = verify_post_execution_sync(
            [nested_direct_artifact, exact_grouped_artifact],
            analysis_context=period_ctx.context,
            query_budget=nested_cross_budget,
            require_attempt_lineage=True,
        )
        assert "LOSSY_METRIC_PRECISION" in {finding.code for finding in nested_cross_verification.findings}
        assert not any(
            fact.task_id == "nested_direct" and fact.verdict == "verified"
            for fact in nested_cross_verification.facts
        )
        assert "TOTALS_CONTRIBUTION_MISMATCH" not in {
            finding.code for finding in nested_cross_verification.findings
        }

        conn.executemany(
            "INSERT INTO orders VALUES (?, ?)",
            [
                (9, date(1998, 4, 15)),
                (10, date(1998, 5, 15)),
                (11, date(1998, 4, 15)),
                (12, date(1998, 5, 15)),
            ],
        )
        conn.executemany(
            "INSERT INTO lineitem VALUES (?, ?, ?, ?)",
            [
                (9, Decimal("100.0000"), Decimal(0), "MICRO"),
                (10, Decimal("100.0040"), Decimal(0), "MICRO"),
                (11, Decimal("100.0000"), Decimal(0), "REST"),
                (12, Decimal("100.0060"), Decimal(0), "REST"),
            ],
        )
        micro_context_result = _resolve_scope(
            "So sánh doanh thu thuần tháng 5/1998 với tháng 4/1998 cho ship mode MICRO và REST",
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=PeriodDraft(
                    kind="range", start="1998-05-01", end_exclusive="1998-06-01", grain="month"
                ),
                baseline=BaselineDraft(
                    kind="explicit", start="1998-04-01", end_exclusive="1998-05-01", grain="month"
                ),
                filters=[FilterDraft(column="l_shipmode", operator="in", values=["MICRO", "REST"])],
            ),
        )
        assert micro_context_result.context is not None
        micro_sql = sql.replace(
            "WHERE o.o_orderdate >=",
            "WHERE l.l_shipmode IN ('MICRO', 'REST') AND o.o_orderdate >=",
        )
        micro_grouped_sql = grouped_sql.replace(
            "WHERE o.o_orderdate >=",
            "WHERE l.l_shipmode IN ('MICRO', 'REST') AND o.o_orderdate >=",
        )
        micro_budget = create_query_budget(
            session_id="rounded-small-contribution", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        micro_direct_attempt = _complete_budget_attempt(
            micro_budget, task_id="micro_totals", plan_id=None, sql=micro_sql
        )
        micro_group_attempt = _complete_budget_attempt(
            micro_budget, task_id="micro_breakdown", plan_id=None, sql=micro_grouped_sql
        )
        micro_direct_artifact = _run_duckdb_artifact(
            conn, micro_sql, task_id="micro_totals", attempt_id=micro_direct_attempt.attempt_id
        )
        micro_group_artifact = _run_duckdb_artifact(
            conn, micro_grouped_sql, task_id="micro_breakdown", attempt_id=micro_group_attempt.attempt_id
        )
        micro_verification, _, _ = verify_post_execution_sync(
            [micro_direct_artifact, micro_group_artifact],
            analysis_context=micro_context_result.context,
            query_budget=micro_budget,
            require_attempt_lineage=True,
        )
        assert micro_verification.totals_reconciled is True
        assert micro_verification.contributions_reconciled is True
        micro_contribution = next(
            fact
            for fact in micro_verification.facts
            if fact.metric_or_measure == "group_contribution"
            and fact.entity_key["value"] == "MICRO"
        )
        assert micro_contribution.entity_key["share_pct"] is None
        assert micro_contribution.verdict == "unverifiable"
        assert micro_contribution.rank == 2

        rounded_direction_context = _resolve_scope(
            "Doanh thu thuần tháng 5/1998 đang tăng so với tháng 4/1998 cho ship mode MICRO",
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=PeriodDraft(
                    kind="range", start="1998-05-01", end_exclusive="1998-06-01", grain="month"
                ),
                baseline=BaselineDraft(
                    kind="explicit", start="1998-04-01", end_exclusive="1998-05-01", grain="month"
                ),
                filters=[FilterDraft(column="l_shipmode", operator="eq", value="MICRO")],
            ),
        )
        assert rounded_direction_context.context is not None
        rounded_direction_sql = sql.replace(
            "WHERE o.o_orderdate >=",
            "WHERE l.l_shipmode = 'MICRO' AND o.o_orderdate >=",
        )
        rounded_direction_budget = create_query_budget(
            session_id="premise-rounded-zero-delta", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        rounded_direction_attempt = _complete_budget_attempt(
            rounded_direction_budget,
            task_id="rounded_direction",
            plan_id=None,
            sql=rounded_direction_sql,
        )
        rounded_direction_artifact = _run_duckdb_artifact(
            conn,
            rounded_direction_sql,
            task_id="rounded_direction",
            attempt_id=rounded_direction_attempt.attempt_id,
        )
        rounded_direction_verification, _, _ = verify_post_execution_sync(
            [rounded_direction_artifact],
            analysis_context=rounded_direction_context.context,
            query_budget=rounded_direction_budget,
            require_attempt_lineage=True,
        )
        rounded_premise = rounded_direction_verification.premise_check
        assert rounded_premise is not None
        assert rounded_premise.observed_direction == "up"
        assert rounded_premise.premise_confirmed is True
        assert "PREMISE_CONTRADICTED_BY_DATA" not in {
            finding.code for finding in rounded_direction_verification.findings
        }

        premise_context_result = _resolve_scope(
            "Doanh thu thuần tháng 5/1998 đang giảm so với tháng 4/1998",
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=PeriodDraft(
                    kind="range", start="1998-05-01", end_exclusive="1998-06-01", grain="month"
                ),
                baseline=BaselineDraft(
                    kind="explicit", start="1998-04-01", end_exclusive="1998-05-01", grain="month"
                ),
            ),
        )
        assert premise_context_result.context is not None
        premise_budget = create_query_budget(
            session_id="premise-matched-delta", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        premise_attempt = _complete_budget_attempt(
            premise_budget, task_id="premise_totals", plan_id=None, sql=sql
        )
        premise_artifact = _run_duckdb_artifact(
            conn, sql, task_id="premise_totals", attempt_id=premise_attempt.attempt_id
        )
        premise_verification, _, _ = verify_post_execution_sync(
            [premise_artifact],
            analysis_context=premise_context_result.context,
            query_budget=premise_budget,
            require_attempt_lineage=True,
        )
        assert premise_verification.premise_check is not None
        assert premise_verification.premise_check.premise_confirmed is True

        mixed_premise_budget = create_query_budget(
            session_id="premise-mismatched-artifact-delta",
            turn_id=str(uuid.uuid4()),
            owner_user_id="user",
        )
        valid_attempt = _complete_budget_attempt(
            mixed_premise_budget, task_id="valid_totals", plan_id=None, sql=sql
        )
        unproven_attempt = _complete_budget_attempt(
            mixed_premise_budget, task_id="unproven_totals", plan_id=None, sql=unknown_sql
        )
        valid_artifact = _run_duckdb_artifact(
            conn, sql, task_id="valid_totals", attempt_id=valid_attempt.attempt_id
        )
        unproven_artifact = _run_duckdb_artifact(
            conn, unknown_sql, task_id="unproven_totals", attempt_id=unproven_attempt.attempt_id
        )
        mixed_premise_verification, _, _ = verify_post_execution_sync(
            [valid_artifact, unproven_artifact],
            analysis_context=premise_context_result.context,
            query_budget=mixed_premise_budget,
            require_attempt_lineage=True,
        )
        assert any(
            fact.metric_or_measure == "total_delta" and fact.verdict == "verified"
            for fact in mixed_premise_verification.facts
        )
        assert mixed_premise_verification.premise_check is None
    finally:
        conn.close()

def test_period_roles_follow_sql_date_mapping_in_wide_and_long_results() -> None:
    from decimal import Decimal

    import duckdb

    context_result = _resolve_scope(
        "So sánh doanh thu thuần tháng 5/1998 với tháng 4/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1998-05-01", end_exclusive="1998-06-01", grain="month"
            ),
            baseline=BaselineDraft(
                kind="explicit", start="1998-04-01", end_exclusive="1998-05-01", grain="month"
            ),
        ),
    )
    assert context_result.context is not None
    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE orders (o_orderkey BIGINT, o_orderdate DATE)")
    conn.execute(
        "CREATE TABLE lineitem (l_orderkey BIGINT, l_extendedprice DECIMAL(20,4), l_discount DECIMAL(9,4))"
    )
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?)",
        [(1, date(1998, 4, 15)), (2, date(1998, 5, 15))],
    )
    conn.executemany(
        "INSERT INTO lineitem VALUES (?, ?, ?)",
        [(1, Decimal("100.0051"), Decimal(0)), (2, Decimal("90.0048"), Decimal(0))],
    )
    try:
        baseline_sum = (
            "SUM(CASE WHEN o.o_orderdate >= DATE '1998-04-01' "
            "AND o.o_orderdate < DATE '1998-05-01' "
            "THEN l.l_extendedprice * (1 - l.l_discount) END)"
        )
        focal_sum = (
            "SUM(CASE WHEN o.o_orderdate >= DATE '1998-05-01' "
            "AND o.o_orderdate < DATE '1998-06-01' "
            "THEN l.l_extendedprice * (1 - l.l_discount) END)"
        )
        wide_sql = (
            f"SELECT ROUND({focal_sum}, 4) AS apr_1998_net_revenue, "
            f"ROUND({baseline_sum}, 4) AS may_1998_net_revenue, "
            f"ROUND({baseline_sum} - {focal_sum}, 4) AS revenue_delta "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-06-01'"
        )
        wide_budget = create_query_budget(
            session_id="wide-period-role-from-dates", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        wide_attempt = _complete_budget_attempt(
            wide_budget, task_id="task_1", plan_id=None, sql=wide_sql
        )
        wide_artifact = _run_duckdb_artifact(conn, wide_sql, attempt_id=wide_attempt.attempt_id)
        wide_verification, _, _ = verify_post_execution_sync(
            [wide_artifact],
            analysis_context=context_result.context,
            query_budget=wide_budget,
            require_attempt_lineage=True,
        )
        wide_delta = next(
            fact for fact in wide_verification.facts if fact.metric_or_measure == "total_delta"
        )
        assert wide_delta.verdict == "contradicted"
        assert "ROW_DELTA_MISMATCH" in {finding.code for finding in wide_verification.findings}

        long_sql = (
            "SELECT CASE WHEN o.o_orderdate < DATE '1998-05-01' THEN 'May' ELSE 'April' END AS month_name, "
            "SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-06-01' "
            "GROUP BY month_name"
        )
        long_budget = create_query_budget(
            session_id="long-period-role-from-case", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        long_attempt = _complete_budget_attempt(
            long_budget, task_id="task_1", plan_id=None, sql=long_sql
        )
        long_artifact = _run_duckdb_artifact(conn, long_sql, attempt_id=long_attempt.attempt_id)
        long_verification, _, _ = verify_post_execution_sync(
            [long_artifact],
            analysis_context=context_result.context,
            query_budget=long_budget,
            require_attempt_lineage=True,
        )
        long_delta = next(
            fact for fact in long_verification.facts if fact.metric_or_measure == "total_delta"
        )
        assert Decimal(long_delta.canonical_value) == Decimal("-10.0003")
        assert long_delta.verdict == "verified"
    finally:
        conn.close()

def test_null_period_group_values_keep_totals_separate_from_contributions() -> None:
    from decimal import Decimal

    import duckdb

    context_result = _resolve_scope(
        "So sánh doanh thu thuần tháng 5/1998 với tháng 4/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1998-05-01", end_exclusive="1998-06-01", grain="month"
            ),
            baseline=BaselineDraft(
                kind="explicit", start="1998-04-01", end_exclusive="1998-05-01", grain="month"
            ),
        ),
    )
    assert context_result.context is not None
    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE orders (o_orderkey BIGINT, o_orderdate DATE)")
    conn.execute(
        "CREATE TABLE lineitem (l_orderkey BIGINT, l_extendedprice DECIMAL(20,4), "
        "l_discount DECIMAL(9,4), l_shipmode VARCHAR)"
    )
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?)",
        [(1, date(1998, 4, 15)), (2, date(1998, 5, 15))],
    )
    conn.executemany(
        "INSERT INTO lineitem VALUES (?, ?, ?, ?)",
        [(1, Decimal("10.0000"), Decimal(0), "BASE_ONLY"), (2, Decimal("20.0000"), Decimal(0), "FOCAL_ONLY")],
    )
    try:
        baseline_sum = (
            "SUM(CASE WHEN o.o_orderdate >= DATE '1998-04-01' "
            "AND o.o_orderdate < DATE '1998-05-01' "
            "THEN l.l_extendedprice * (1 - l.l_discount) END)"
        )
        focal_sum = (
            "SUM(CASE WHEN o.o_orderdate >= DATE '1998-05-01' "
            "AND o.o_orderdate < DATE '1998-06-01' "
            "THEN l.l_extendedprice * (1 - l.l_discount) END)"
        )
        direct_sql = (
            f"SELECT {baseline_sum} AS apr_1998_net_revenue, {focal_sum} AS may_1998_net_revenue, "
            f"{focal_sum} - {baseline_sum} AS revenue_delta "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-06-01'"
        )
        grouped_sql = (
            f"SELECT l.l_shipmode, {baseline_sum} AS apr_1998_net_revenue, "
            f"{focal_sum} AS may_1998_net_revenue, {focal_sum} - {baseline_sum} AS revenue_delta "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-06-01' "
            "GROUP BY l.l_shipmode"
        )
        grouped_only_budget = create_query_budget(
            session_id="null-period-group-only", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        grouped_only_attempt = _complete_budget_attempt(
            grouped_only_budget, task_id="breakdown", plan_id=None, sql=grouped_sql
        )
        grouped_only_artifact = _run_duckdb_artifact(
            conn, grouped_sql, task_id="breakdown", attempt_id=grouped_only_attempt.attempt_id
        )
        assert any(
            row["apr_1998_net_revenue"] is None or row["may_1998_net_revenue"] is None
            for row in grouped_only_artifact.data
        )
        grouped_only_verification, _, _ = verify_post_execution_sync(
            [grouped_only_artifact],
            analysis_context=context_result.context,
            query_budget=grouped_only_budget,
            require_attempt_lineage=True,
        )
        assert not any(
            fact.metric_or_measure in {"baseline_total", "focal_total", "total_delta"}
            and fact.verdict == "verified"
            for fact in grouped_only_verification.facts
        )

        cross_budget = create_query_budget(
            session_id="null-period-cross-artifact", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        direct_attempt = _complete_budget_attempt(
            cross_budget, task_id="direct", plan_id=None, sql=direct_sql
        )
        grouped_attempt = _complete_budget_attempt(
            cross_budget, task_id="breakdown", plan_id=None, sql=grouped_sql
        )
        direct_artifact = _run_duckdb_artifact(
            conn, direct_sql, task_id="direct", attempt_id=direct_attempt.attempt_id
        )
        grouped_artifact = _run_duckdb_artifact(
            conn, grouped_sql, task_id="breakdown", attempt_id=grouped_attempt.attempt_id
        )
        assert Decimal(direct_artifact.data[0]["apr_1998_net_revenue"]) == Decimal(10)
        assert Decimal(direct_artifact.data[0]["may_1998_net_revenue"]) == Decimal(20)
        cross_verification, _, _ = verify_post_execution_sync(
            [direct_artifact, grouped_artifact],
            analysis_context=context_result.context,
            query_budget=cross_budget,
            require_attempt_lineage=True,
        )
        assert cross_verification.totals_reconciled is True
        assert cross_verification.contributions_reconciled is None
        assert "TOTALS_CONTRIBUTION_MISMATCH" not in {
            finding.code for finding in cross_verification.findings
        }
        assert not any(fact.metric_or_measure == "group_contribution" for fact in cross_verification.facts)
    finally:
        conn.close()

def test_unsupported_long_period_mappings_cannot_emit_verified_period_facts() -> None:
    from decimal import Decimal

    import duckdb

    context_result = _resolve_scope(
        "So sánh doanh thu thuần tháng 5/1998 với tháng 4/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1998-05-01", end_exclusive="1998-06-01", grain="month"
            ),
            baseline=BaselineDraft(
                kind="explicit", start="1998-04-01", end_exclusive="1998-05-01", grain="month"
            ),
        ),
    )
    assert context_result.context is not None
    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE orders (o_orderkey BIGINT, o_orderdate DATE)")
    conn.execute(
        "CREATE TABLE lineitem (l_orderkey BIGINT, l_extendedprice DECIMAL(20,4), "
        "l_discount DECIMAL(9,4), l_shipdate DATE, l_shipmode VARCHAR)"
    )
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?)",
        [(1, date(1998, 4, 1)), (2, date(1998, 4, 15)), (3, date(1998, 5, 15))],
    )
    conn.executemany(
        "INSERT INTO lineitem VALUES (?, ?, ?, ?, ?)",
        [
            (1, Decimal("10.0000"), Decimal(0), date(1998, 5, 15), "AIR"),
            (2, Decimal("100.0000"), Decimal(0), date(1998, 4, 15), "MAIL"),
            (3, Decimal("90.0000"), Decimal(0), date(1998, 4, 20), "MAIL"),
        ],
    )
    sql_by_case = {
        "partial-day-condition": (
            "CASE WHEN o.o_orderdate < DATE '1998-05-01' "
            "AND EXTRACT(DAY FROM o.o_orderdate) = 1 THEN 'April' ELSE 'May' END"
        ),
        "wrong-date-role": (
            "CASE WHEN l.l_shipdate < DATE '1998-05-01' THEN 'April' ELSE 'May' END"
        ),
        "non-date-condition": (
            "CASE WHEN l.l_shipmode = 'AIR' THEN 'April' ELSE 'May' END"
        ),
        "role-labels-with-renamed-alias": (
            "CASE WHEN l.l_shipmode = 'AIR' THEN 'baseline' ELSE 'focal' END"
        ),
    }
    try:
        for case_id, label_expr in sql_by_case.items():
            sql = (
                f"SELECT {label_expr} AS bucket, "
                "SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
                "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
                "WHERE o.o_orderdate >= DATE '1998-04-01' "
                "AND o.o_orderdate < DATE '1998-06-01' GROUP BY bucket"
            )
            budget = create_query_budget(
                session_id=f"unsupported-period-map-{case_id}",
                turn_id=str(uuid.uuid4()),
                owner_user_id="user",
            )
            attempt = _complete_budget_attempt(budget, task_id="task_1", plan_id=None, sql=sql)
            artifact = _run_duckdb_artifact(conn, sql, attempt_id=attempt.attempt_id)
            assert len(artifact.data) == 2
            verification, _, _ = verify_post_execution_sync(
                [artifact],
                analysis_context=context_result.context,
                query_budget=budget,
                require_attempt_lineage=True,
            )
            labeled_metrics = [
                fact
                for fact in verification.facts
                if fact.metric_or_measure == "net_revenue" and fact.period_label is not None
            ]
            assert len(labeled_metrics) == 2
            assert all(fact.verdict == "unverifiable" for fact in labeled_metrics)
            assert not any(
                fact.metric_or_measure in {"baseline_total", "focal_total", "total_delta"}
                and fact.verdict == "verified"
                for fact in verification.facts
            )

    finally:
        conn.close()

def test_calendar_conjuncts_are_intersected_before_period_mapping() -> None:
    from decimal import Decimal

    import duckdb

    from src.models.analysis import BaselineDraft, MetricDraft, PeriodDraft

    context_result = _resolve_scope(
        "So sánh doanh thu thuần Q2/1998 với Q1/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1998-04-01", end_exclusive="1998-07-01", grain="quarter"
            ),
            baseline=BaselineDraft(
                kind="explicit", start="1998-01-01", end_exclusive="1998-04-01", grain="quarter"
            ),
        ),
    )
    assert context_result.context is not None
    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE orders (o_orderkey BIGINT, o_orderdate DATE)")
    conn.execute(
        "CREATE TABLE lineitem (l_orderkey BIGINT, l_extendedprice DECIMAL(20,4), "
        "l_discount DECIMAL(9,4), l_shipmode VARCHAR, l_tax DECIMAL(9,4))"
    )
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?)",
        [
            (1, date(1998, 1, 15)),
            (2, date(1998, 2, 15)),
            (3, date(1998, 4, 15)),
            (4, date(1998, 6, 15)),
        ],
    )
    conn.executemany(
        "INSERT INTO lineitem VALUES (?, ?, ?, ?, ?)",
        [
            (1, Decimal("10.0000"), Decimal(0), "AIR", Decimal("10.0000")),
            (2, Decimal("20.0000"), Decimal(0), "MAIL", Decimal("999.0000")),
            (3, Decimal("30.0000"), Decimal(0), "AIR", Decimal("30.0000")),
            (4, Decimal("40.0000"), Decimal(0), "MAIL", Decimal("999.0000")),
        ],
    )
    predicates = {
        "month-extract": (
            "o.o_orderdate >= DATE '1998-01-01' AND o.o_orderdate < DATE '1998-04-01' "
            "AND EXTRACT(MONTH FROM o.o_orderdate) = 1"
        ),
        "month-trunc": (
            "o.o_orderdate >= DATE '1998-01-01' AND o.o_orderdate < DATE '1998-04-01' "
            "AND DATE_TRUNC('month', o.o_orderdate) = DATE '1998-01-01'"
        ),
        "quarter-and-month": (
            "EXTRACT(QUARTER FROM o.o_orderdate) = 1 AND EXTRACT(MONTH FROM o.o_orderdate) = 1"
        ),
    }
    try:
        for case_id, q1_predicate in predicates.items():
            sql = (
                f"SELECT CASE WHEN {q1_predicate} THEN 'Q1' ELSE 'Q2' END AS period, "
                "SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
                "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
                "WHERE o.o_orderdate >= DATE '1998-01-01' AND o.o_orderdate < DATE '1998-07-01' "
                "GROUP BY period"
            )
            budget = create_query_budget(
                session_id=f"calendar-conjuncts-{case_id}", turn_id=str(uuid.uuid4()), owner_user_id="user"
            )
            attempt = _complete_budget_attempt(budget, task_id="task_1", plan_id=None, sql=sql)
            artifact = _run_duckdb_artifact(conn, sql, attempt_id=attempt.attempt_id)
            assert {row["period"]: Decimal(row["net_revenue"]) for row in artifact.data} == {
                "Q1": Decimal(10),
                "Q2": Decimal(90),
            }
            verification, _, _ = verify_post_execution_sync(
                [artifact],
                analysis_context=context_result.context,
                query_budget=budget,
                require_attempt_lineage=True,
            )
            assert not any(
                fact.metric_or_measure in {"baseline_total", "focal_total", "total_delta"}
                and fact.verdict == "verified"
                for fact in verification.facts
            )

        q1_sum = (
            "SUM(l.l_extendedprice * (1 - l.l_discount)) "
            "FILTER (WHERE o.o_orderdate >= DATE '1998-01-01' "
            "AND o.o_orderdate < DATE '1998-04-01' "
            "AND EXTRACT(MONTH FROM o.o_orderdate) = 1)"
        )
        q2_sum = (
            "SUM(l.l_extendedprice * (1 - l.l_discount)) "
            "FILTER (WHERE o.o_orderdate >= DATE '1998-04-01' "
            "AND o.o_orderdate < DATE '1998-07-01')"
        )
        or_sql = (
            f"SELECT {q1_sum} AS q1_net_revenue, {q2_sum} AS q2_net_revenue, "
            f"({q2_sum}) - ({q1_sum}) AS revenue_delta "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE (o.o_orderdate >= DATE '1998-01-01' AND o.o_orderdate < DATE '1998-04-01' "
            "AND EXTRACT(MONTH FROM o.o_orderdate) = 1) "
            "OR (o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-07-01')"
        )
        oracle_q1, oracle_q2 = conn.execute(
            "SELECT "
            "SUM(CASE WHEN o.o_orderdate >= DATE '1998-01-01' AND o.o_orderdate < DATE '1998-04-01' "
            "THEN l.l_extendedprice * (1 - l.l_discount) END), "
            "SUM(CASE WHEN o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-07-01' "
            "THEN l.l_extendedprice * (1 - l.l_discount) END) "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey"
        ).fetchone()
        assert (oracle_q1, oracle_q2) == (Decimal(30), Decimal(70))
        or_budget = create_query_budget(
            session_id="calendar-conjunct-or-scope", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        or_attempt = _complete_budget_attempt(
            or_budget, task_id="task_1", plan_id=None, sql=or_sql
        )
        or_artifact = _run_duckdb_artifact(conn, or_sql, attempt_id=or_attempt.attempt_id)
        assert {
            key: Decimal(value) for key, value in or_artifact.data[0].items()
        } == {
            "q1_net_revenue": Decimal(10),
            "q2_net_revenue": Decimal(70),
            "revenue_delta": Decimal(60),
        }
        or_verification, _, _ = verify_post_execution_sync(
            [or_artifact],
            analysis_context=context_result.context,
            query_budget=or_budget,
            require_attempt_lineage=True,
        )
        assert not any(
            fact.metric_or_measure in {"baseline_total", "focal_total", "total_delta"}
            and fact.verdict == "verified"
            for fact in or_verification.facts
        )

        mode_q1_sum = (
            "SUM(l.l_extendedprice * (1 - l.l_discount)) "
            "FILTER (WHERE o.o_orderdate >= DATE '1998-01-01' "
            "AND o.o_orderdate < DATE '1998-04-01')"
        )
        mode_q2_sum = (
            "SUM(l.l_extendedprice * (1 - l.l_discount)) "
            "FILTER (WHERE o.o_orderdate >= DATE '1998-04-01' "
            "AND o.o_orderdate < DATE '1998-07-01')"
        )
        mode_or_sql = (
            f"SELECT {mode_q1_sum} AS q1_net_revenue, {mode_q2_sum} AS q2_net_revenue, "
            f"({mode_q2_sum}) - ({mode_q1_sum}) AS revenue_delta "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE (o.o_orderdate >= DATE '1998-01-01' AND o.o_orderdate < DATE '1998-04-01' "
            "AND l.l_shipmode = 'AIR') "
            "OR (o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-07-01')"
        )
        mode_pre = verify_sql_pre_execution(mode_or_sql, context_result.context)
        assert mode_pre.is_accepted and mode_pre.proof_level == "unverifiable"
        mode_budget = create_query_budget(
            session_id="calendar-conjunct-or-category-scope",
            turn_id=str(uuid.uuid4()),
            owner_user_id="user",
        )
        mode_attempt = _complete_budget_attempt(
            mode_budget, task_id="task_1", plan_id=None, sql=mode_or_sql
        )
        mode_artifact = _run_duckdb_artifact(
            conn, mode_or_sql, attempt_id=mode_attempt.attempt_id
        )
        assert {
            key: Decimal(value) for key, value in mode_artifact.data[0].items()
        } == {
            "q1_net_revenue": Decimal(10),
            "q2_net_revenue": Decimal(70),
            "revenue_delta": Decimal(60),
        }
        mode_verification, _, _ = verify_post_execution_sync(
            [mode_artifact],
            analysis_context=context_result.context,
            query_budget=mode_budget,
            require_attempt_lineage=True,
        )
        mode_totals = [
            fact
            for fact in mode_verification.facts
            if fact.metric_or_measure in {"baseline_total", "focal_total", "total_delta"}
        ]
        assert mode_totals
        assert all(fact.verdict == "unverifiable" for fact in mode_totals)

        direct_mode_sql = (
            f"SELECT {mode_q1_sum} AS q1_net_revenue, {mode_q2_sum} AS q2_net_revenue, "
            f"({mode_q2_sum}) - ({mode_q1_sum}) AS revenue_delta "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE ((o.o_orderdate >= DATE '1998-01-01' AND o.o_orderdate < DATE '1998-04-01') "
            "OR (o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-07-01')) "
            "AND l.l_shipmode = 'AIR'"
        )
        direct_mode_pre = verify_sql_pre_execution(direct_mode_sql, context_result.context)
        assert direct_mode_pre.is_accepted and direct_mode_pre.proof_level == "unverifiable"
        direct_mode_budget = create_query_budget(
            session_id="calendar-direct-category-scope",
            turn_id=str(uuid.uuid4()),
            owner_user_id="user",
        )
        direct_mode_attempt = _complete_budget_attempt(
            direct_mode_budget, task_id="task_1", plan_id=None, sql=direct_mode_sql
        )
        direct_mode_artifact = _run_duckdb_artifact(
            conn, direct_mode_sql, attempt_id=direct_mode_attempt.attempt_id
        )
        assert {
            key: Decimal(value) for key, value in direct_mode_artifact.data[0].items()
        } == {
            "q1_net_revenue": Decimal(10),
            "q2_net_revenue": Decimal(30),
            "revenue_delta": Decimal(20),
        }
        assert (oracle_q1, oracle_q2) == (Decimal(30), Decimal(70))
        direct_mode_verification, _, _ = verify_post_execution_sync(
            [direct_mode_artifact],
            analysis_context=context_result.context,
            query_budget=direct_mode_budget,
            require_attempt_lineage=True,
        )
        direct_mode_totals = [
            fact
            for fact in direct_mode_verification.facts
            if fact.metric_or_measure in {"baseline_total", "focal_total", "total_delta"}
        ]
        assert direct_mode_totals
        assert all(fact.verdict == "unverifiable" for fact in direct_mode_totals)

        join_scope_sql = (
            f"SELECT {mode_q1_sum} AS q1_net_revenue, {mode_q2_sum} AS q2_net_revenue, "
            f"({mode_q2_sum}) - ({mode_q1_sum}) AS revenue_delta "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "AND l.l_extendedprice = l.l_tax "
            "WHERE (o.o_orderdate >= DATE '1998-01-01' AND o.o_orderdate < DATE '1998-04-01') "
            "OR (o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-07-01')"
        )
        join_scope_pre = verify_sql_pre_execution(join_scope_sql, context_result.context)
        assert join_scope_pre.is_accepted and join_scope_pre.proof_level == "unverifiable"
        join_scope_budget = create_query_budget(
            session_id="calendar-inner-join-equality-scope",
            turn_id=str(uuid.uuid4()),
            owner_user_id="user",
        )
        join_scope_attempt = _complete_budget_attempt(
            join_scope_budget, task_id="task_1", plan_id=None, sql=join_scope_sql
        )
        join_scope_artifact = _run_duckdb_artifact(
            conn, join_scope_sql, attempt_id=join_scope_attempt.attempt_id
        )
        assert {
            key: Decimal(value) for key, value in join_scope_artifact.data[0].items()
        } == {
            "q1_net_revenue": Decimal(10),
            "q2_net_revenue": Decimal(30),
            "revenue_delta": Decimal(20),
        }
        join_scope_verification, _, _ = verify_post_execution_sync(
            [join_scope_artifact],
            analysis_context=context_result.context,
            query_budget=join_scope_budget,
            require_attempt_lineage=True,
        )
        join_scope_totals = [
            fact
            for fact in join_scope_verification.facts
            if fact.metric_or_measure in {"baseline_total", "focal_total", "total_delta"}
        ]
        assert join_scope_totals
        assert all(fact.verdict == "unverifiable" for fact in join_scope_totals)
        assert (oracle_q1, oracle_q2) == (Decimal(30), Decimal(70))

        full_q1_sum = (
            "SUM(l.l_extendedprice * (1 - l.l_discount)) "
            "FILTER (WHERE o.o_orderdate >= DATE '1998-01-01' "
            "AND o.o_orderdate < DATE '1998-04-01')"
        )
        full_q2_sum = (
            "SUM(l.l_extendedprice * (1 - l.l_discount)) "
            "FILTER (WHERE o.o_orderdate >= DATE '1998-04-01' "
            "AND o.o_orderdate < DATE '1998-07-01')"
        )
        neq_sql = (
            f"SELECT {full_q1_sum} AS q1_net_revenue, {full_q2_sum} AS q2_net_revenue, "
            f"({full_q2_sum}) - ({full_q1_sum}) AS revenue_delta "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE o.o_orderdate >= DATE '1998-01-01' AND o.o_orderdate < DATE '1998-07-01' "
            "AND o.o_orderdate <> DATE '1998-04-15'"
        )
        neq_budget = create_query_budget(
            session_id="date-neq-restriction", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        neq_attempt = _complete_budget_attempt(
            neq_budget, task_id="task_1", plan_id=None, sql=neq_sql
        )
        neq_artifact = _run_duckdb_artifact(conn, neq_sql, attempt_id=neq_attempt.attempt_id)
        assert {
            key: Decimal(value) for key, value in neq_artifact.data[0].items()
        } == {
            "q1_net_revenue": Decimal(30),
            "q2_net_revenue": Decimal(40),
            "revenue_delta": Decimal(10),
        }
        neq_verification, _, _ = verify_post_execution_sync(
            [neq_artifact],
            analysis_context=context_result.context,
            query_budget=neq_budget,
            require_attempt_lineage=True,
        )
        assert not any(
            fact.metric_or_measure in {"baseline_total", "focal_total", "total_delta"}
            and fact.verdict == "verified"
            for fact in neq_verification.facts
        )
    finally:
        conn.close()

def test_long_period_totals_require_one_row_per_period_without_extra_grain() -> None:
    from decimal import Decimal

    import duckdb

    context_result = _resolve_scope(
        "So sánh doanh thu thuần tháng 5/1998 với tháng 4/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1998-05-01", end_exclusive="1998-06-01", grain="month"
            ),
            baseline=BaselineDraft(
                kind="explicit", start="1998-04-01", end_exclusive="1998-05-01", grain="month"
            ),
        ),
    )
    assert context_result.context is not None
    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE orders (o_orderkey BIGINT, o_orderdate DATE)")
    conn.execute(
        "CREATE TABLE lineitem (l_orderkey BIGINT, l_extendedprice DECIMAL(20,4), "
        "l_discount DECIMAL(9,4), l_shipmode VARCHAR)"
    )
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?)",
        [
            (1, date(1998, 4, 15)),
            (2, date(1998, 4, 15)),
            (3, date(1998, 5, 15)),
            (4, date(1998, 5, 15)),
        ],
    )
    conn.executemany(
        "INSERT INTO lineitem VALUES (?, ?, ?, ?)",
        [
            (1, Decimal("10.0000"), Decimal(0), "AIR"),
            (2, Decimal("20.0000"), Decimal(0), "MAIL"),
            (3, Decimal("30.0000"), Decimal(0), "AIR"),
            (4, Decimal("40.0000"), Decimal(0), "MAIL"),
        ],
    )
    try:
        sql = (
            "SELECT CASE WHEN o.o_orderdate >= DATE '1998-04-01' "
            "AND o.o_orderdate < DATE '1998-05-01' THEN 'April' ELSE 'May' END AS month_name, "
            "l.l_shipmode, SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
            "WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-06-01' "
            "GROUP BY month_name, l.l_shipmode ORDER BY month_name, l.l_shipmode"
        )
        budget = create_query_budget(
            session_id="long-period-extra-group", turn_id=str(uuid.uuid4()), owner_user_id="user"
        )
        attempt = _complete_budget_attempt(budget, task_id="task_1", plan_id=None, sql=sql)
        artifact = _run_duckdb_artifact(conn, sql, attempt_id=attempt.attempt_id)
        assert len(artifact.data) == 4
        verification, _, _ = verify_post_execution_sync(
            [artifact],
            analysis_context=context_result.context,
            query_budget=budget,
            require_attempt_lineage=True,
        )
        assert not any(
            fact.metric_or_measure in {"baseline_total", "focal_total", "total_delta"}
            and fact.verdict == "verified"
            for fact in verification.facts
        )
        assert not any(
            fact.metric_or_measure == "net_revenue" and fact.verdict == "verified"
            for fact in verification.facts
        )
    finally:
        conn.close()

def test_budgeted_monthly_and_yearly_total_sql_preserves_provable_period_roles() -> None:
    from decimal import Decimal

    import duckdb

    from src.agents.analytics.verification_core.post_execution import (
        _build_totals_verification_sql,
    )

    month_context = _resolve_scope(
        "So sánh doanh thu thuần tháng 5/1998 với tháng 4/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1998-05-01", end_exclusive="1998-06-01", grain="month"
            ),
            baseline=BaselineDraft(
                kind="explicit", start="1998-04-01", end_exclusive="1998-05-01", grain="month"
            ),
        ),
    )
    year_context = _resolve_scope(
        "So sánh doanh thu thuần năm 1998 với năm 1997",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1998-01-01", end_exclusive="1999-01-01", grain="year"
            ),
            baseline=BaselineDraft(
                kind="explicit", start="1997-01-01", end_exclusive="1998-01-01", grain="year"
            ),
        ),
    )
    assert month_context.context is not None and year_context.context is not None
    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE orders (o_orderkey BIGINT, o_orderdate DATE)")
    conn.execute(
        "CREATE TABLE lineitem (l_orderkey BIGINT, l_extendedprice DECIMAL(20,4), l_discount DECIMAL(9,4))"
    )
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?)",
        [(1, date(1997, 6, 15)), (2, date(1998, 4, 15)), (3, date(1998, 5, 15))],
    )
    conn.executemany(
        "INSERT INTO lineitem VALUES (?, ?, ?)",
        [(1, Decimal("25.0000"), Decimal(0)), (2, Decimal("10.0000"), Decimal(0)), (3, Decimal("90.0000"), Decimal(0))],
    )
    try:
        for case_id, context, expected_delta in (
            ("month", month_context.context, Decimal("80.0000")),
            ("year", year_context.context, Decimal("75.0000")),
        ):
            sql = _build_totals_verification_sql(context)
            assert sql is not None and "THEN 'baseline'" in sql and "THEN 'focal'" in sql
            budget = create_query_budget(
                session_id=f"period-fallback-{case_id}", turn_id=str(uuid.uuid4()), owner_user_id="user"
            )
            attempt = _complete_budget_attempt(budget, task_id="task_1", plan_id=None, sql=sql)
            artifact = _run_duckdb_artifact(conn, sql, attempt_id=attempt.attempt_id)
            verification, _, _ = verify_post_execution_sync(
                [artifact],
                analysis_context=context,
                query_budget=budget,
                require_attempt_lineage=True,
            )
            total_delta = next(
                fact for fact in verification.facts if fact.metric_or_measure == "total_delta"
            )
            assert Decimal(total_delta.canonical_value) == expected_delta
            assert total_delta.verdict == "verified"
    finally:
        conn.close()

def test_wide_filter_period_roles_remain_verified_with_where_wrapper() -> None:
    from decimal import Decimal

    import duckdb

    context_result = _resolve_scope(
        "So sánh doanh thu thuần tháng 5/1998 với tháng 4/1998",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1998-05-01", end_exclusive="1998-06-01", grain="month"),
            baseline=BaselineDraft(kind="explicit", start="1998-04-01", end_exclusive="1998-05-01", grain="month"),
        ),
    )
    assert context_result.context is not None
    conn = duckdb.connect(":memory:")
    conn.execute("CREATE TABLE orders (o_orderkey BIGINT, o_orderdate DATE)")
    conn.execute(
        "CREATE TABLE lineitem (l_orderkey BIGINT, l_extendedprice DECIMAL(20,4), l_discount DECIMAL(9,4))"
    )
    conn.executemany(
        "INSERT INTO orders VALUES (?, ?)",
        [(1, date(1998, 4, 15)), (2, date(1998, 5, 15))],
    )
    conn.executemany(
        "INSERT INTO lineitem VALUES (?, ?, ?)",
        [(1, Decimal("100.0051"), Decimal(0)), (2, Decimal("90.0048"), Decimal(0))],
    )
    baseline_sum = (
        "SUM(l.l_extendedprice * (1 - l.l_discount)) "
        "FILTER (WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-05-01')"
    )
    focal_sum = (
        "SUM(l.l_extendedprice * (1 - l.l_discount)) "
        "FILTER (WHERE o.o_orderdate >= DATE '1998-05-01' AND o.o_orderdate < DATE '1998-06-01')"
    )
    sql = (
        f"SELECT {baseline_sum} AS april_net_revenue, "
        f"{focal_sum} AS may_net_revenue, "
        f"({focal_sum}) - ({baseline_sum}) AS revenue_delta "
        "FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
        "WHERE o.o_orderdate >= DATE '1998-04-01' AND o.o_orderdate < DATE '1998-06-01'"
    )
    budget = create_query_budget(
        session_id="wide-filter-where-wrapper", turn_id=str(uuid.uuid4()), owner_user_id="user"
    )
    attempt = _complete_budget_attempt(budget, task_id="task_1", plan_id=None, sql=sql)
    try:
        artifact = _run_duckdb_artifact(conn, sql, attempt_id=attempt.attempt_id)
        verification, _, _ = verify_post_execution_sync(
            [artifact],
            analysis_context=context_result.context,
            query_budget=budget,
            require_attempt_lineage=True,
        )
        delta = next(f for f in verification.facts if f.metric_or_measure == "total_delta")
        assert Decimal(delta.canonical_value) == Decimal("-10.0003")
        assert delta.verdict == "verified"
    finally:
        conn.close()


def test_post_execution_preserves_artifact_iteration_and_fact_id_order() -> None:
    def artifact(task_id: str, sql: str, row: dict[str, int]) -> QueryArtifact:
        columns = list(row)
        return QueryArtifact(
            task_id=task_id,
            sql=sql,
            status="SUCCESS",
            columns=columns,
            data=[row],
            row_count=1,
            data_schema_version=1,
            data_encoding="typed-v1",
            column_types={column: {"type": "INTEGER"} for column in columns},
        )

    first = artifact("first", "SELECT 101 AS alpha, 202 AS beta", {"alpha": 101, "beta": 202})
    second = artifact("second", "SELECT 303 AS gamma", {"gamma": 303})

    forward, _, _ = verify_post_execution_sync([first, second])
    assert [line.artifact_key for line in forward.artifact_lineage] == ["first:0", "second:1"]
    assert [
        (fact.fact_id, fact.task_id, fact.metric_or_measure, fact.canonical_value, fact.verdict)
        for fact in forward.facts
    ] == [
        ("fact_1", "first", "alpha", "101", "verified"),
        ("fact_2", "first", "beta", "202", "verified"),
        ("fact_3", "second", "gamma", "303", "verified"),
    ]

    reversed_result, _, _ = verify_post_execution_sync([second, first])
    assert [line.artifact_key for line in reversed_result.artifact_lineage] == ["second:0", "first:1"]
    assert [
        (fact.fact_id, fact.task_id, fact.metric_or_measure)
        for fact in reversed_result.facts
    ] == [
        ("fact_1", "second", "gamma"),
        ("fact_2", "first", "alpha"),
        ("fact_3", "first", "beta"),
    ]

@pytest.mark.asyncio
async def test_rollup_proof_reconciliation_premise_budgeted_ver_query_and_narrative() -> None:
    # 1. Additive Partition Rollup Proof (Q2 vs Q1 1995 by segment)
    q_res = _resolve_scope(
        "So sánh doanh thu thuần Q2/1995 với Q1/1995 theo phân khúc khách hàng, nêu hướng kiểm tra tiếp theo.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-04-01", end_exclusive="1995-07-01", grain="quarter"),
            baseline=BaselineDraft(kind="explicit", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
            dimensions=["customer_segment"],
            objectives=[ObjectiveDraft(kind="next_checks", description="Nêu hướng kiểm tra tiếp theo")],
        ),
    )
    assert q_res.context is not None
    sql_q = """
    SELECT c.c_mktsegment AS segment,
           SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01'
                    THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS q1_net_revenue,
           SUM(CASE WHEN o.o_orderdate >= DATE '1995-04-01' AND o.o_orderdate < DATE '1995-07-01'
                    THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS q2_net_revenue,
           SUM(CASE WHEN o.o_orderdate >= DATE '1995-04-01' AND o.o_orderdate < DATE '1995-07-01'
                    THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END)
             - SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01'
                    THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS revenue_delta
    FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey JOIN customer c ON o.o_custkey = c.c_custkey
    GROUP BY c.c_mktsegment
    """
    art_q = QueryArtifact(
        task_id="task_1",
        sql=sql_q,
        status="SUCCESS",
        columns=["segment", "q1_net_revenue", "q2_net_revenue", "revenue_delta"],
        data=[
            {"segment": "AUTOMOBILE", "q1_net_revenue": "100.0000", "q2_net_revenue": "130.0000", "revenue_delta": "30.0000"},
            {"segment": "BUILDING", "q1_net_revenue": "200.0000", "q2_net_revenue": "230.0000", "revenue_delta": "30.0000"},
        ],
        row_count=2,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={
            "segment": {"type": "string"},
            "q1_net_revenue": {"type": "decimal"},
            "q2_net_revenue": {"type": "decimal"},
            "revenue_delta": {"type": "decimal"},
        },
    )
    ver_q, derived_q, _ = await verify_post_execution([art_q], analysis_context=q_res.context)
    assert ver_q.totals_reconciled is True
    assert ver_q.contributions_reconciled is True
    assert len(derived_q) == 1 and derived_q[0].columns == ["quarter", "net_revenue"]
    assert derived_q[0].derivation_proof["method"] == "additive_partition_rollup"

    # Narrative validator catches swapped rank-1/rank-2, conflicting numbers, missing next_checks
    bad_pkg = ResponsePackage(
        session_id="s1",
        status="COMPLETED",
        direct_answer="Q2 đạt 999,999,999.00. Chỉ có 15 dòng. Nhóm hạng nhất là X.",
        detailed_insight=["Nhóm AUTOMOBILE đứng thứ hai mặc dù cùng mức 30."],
        artifacts=[derived_q[0]],
    )
    reconciled_pkg, reconciled_ver = validate_and_reconcile_narrative(
        bad_pkg, ver_q, q_res.context, selected_fact_refs=["non_existent_fact"], artifacts=[art_q]
    )
    assert reconciled_ver.narrative_checked is True
    assert "stripped_invalid_fact_refs:non_existent_fact" in reconciled_ver.narrative_repairs
    assert "300.00" in reconciled_pkg.direct_answer or "360.00" in reconciled_pkg.direct_answer
    assert len(reconciled_ver.next_checks) >= 2

    # 2. Totals/contribution mismatch across tasks -> contradicted -> PARTIAL
    art_totals_bad = QueryArtifact(
        task_id="task_0",
            sql="SELECT CASE WHEN o.o_orderdate < DATE '1995-04-01' THEN 'Q1' ELSE 'Q2' END AS quarter, SUM(l.l_extendedprice*(1-l.l_discount)) AS net_revenue FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey WHERE o.o_orderdate>=DATE '1995-01-01' AND o.o_orderdate<DATE '1995-07-01' GROUP BY 1",
        status="SUCCESS",
        columns=["quarter", "net_revenue"],
        data=[{"quarter": "Q1", "net_revenue": "500.0000"}, {"quarter": "Q2", "net_revenue": "600.0000"}],
        row_count=2,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"quarter": {"type": "string"}, "net_revenue": {"type": "decimal"}},
    )
    ver_mis, _, _ = await verify_post_execution([art_totals_bad, art_q], analysis_context=q_res.context)
    assert ver_mis.totals_reconciled is False
    assert "TOTALS_CONTRIBUTION_MISMATCH" in {f.code for f in ver_mis.findings}
    st_mis, rt_mis, _ = evaluate_completion(analysis_context=q_res.context, verification=ver_mis, artifacts=[art_totals_bad, art_q], finalize_next_checks=True)
    assert st_mis == "PARTIAL" and rt_mis == "partial"

    # 3. False-premise check (user claims drop when May actually rose vs April)
    false_prem_res = _resolve_scope(
        "Tháng 5/1995 doanh thu thuần giảm so với tháng trước, tìm nguyên nhân",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-05-01", end_exclusive="1995-06-01", grain="month"),
            baseline=BaselineDraft(kind="previous_period"),
        ),
    )
    assert false_prem_res.context is not None
    art_may = QueryArtifact(
        task_id="task_1",
        sql="SELECT c.c_mktsegment, SUM(CASE WHEN o.o_orderdate >= DATE '1995-04-01' AND o.o_orderdate < DATE '1995-05-01' THEN l.l_extendedprice*(1-l.l_discount) ELSE 0 END) AS april_net_revenue, SUM(CASE WHEN o.o_orderdate >= DATE '1995-05-01' AND o.o_orderdate < DATE '1995-06-01' THEN l.l_extendedprice*(1-l.l_discount) ELSE 0 END) AS may_net_revenue FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey JOIN customer c ON o.o_custkey=c.c_custkey GROUP BY 1",
        status="SUCCESS",
        columns=["c_mktsegment", "april_net_revenue", "may_net_revenue"],
        data=[{"c_mktsegment": "BUILDING", "april_net_revenue": "250.0000", "may_net_revenue": "275.0000"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={
            "c_mktsegment": {"type": "string"},
            "april_net_revenue": {"type": "decimal"},
            "may_net_revenue": {"type": "decimal"},
        },
    )
    ver_prem, _, _ = await verify_post_execution([art_may], analysis_context=false_prem_res.context)
    assert ver_prem.premise_check is not None
    assert ver_prem.premise_check.premise_confirmed is False
    assert ver_prem.premise_check.observed_direction == "up"

    # 4. ResponseSynthesizer kills K01 data[0] fallback on multi-row tables without fact_id
    synth_model = MagicMock()
    synth_model.with_structured_output.return_value.ainvoke = AsyncMock(
        return_value=SynthesisDecision(
            direct_answer="Q2 đạt 360.00.",
            detailed_insight=["OK"],
            selected_artifacts=[
                ArtifactSpec(artifact_type="kpi", target_task_id="task_1", kpi_title="Bad KPI"),
                ArtifactSpec(artifact_type="table", target_task_id="task_1"),
            ],
        )
    )
    pkg_no_kpi = await ResponseSynthesizer(model=synth_model).synthesize(
        "So sánh", [art_q], verification=ver_q
    )
    assert all(a.type != "kpi" for a in pkg_no_kpi.artifacts)

    # 5. Truncated top_n breakdown cannot roll up -> calls budgeted verification query within 5-SQL cap!
    trunc_res = _resolve_scope(
        "So sánh doanh thu thuần Q2/1995 với Q1/1995 theo phân khúc khách hàng top 1",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-04-01", end_exclusive="1995-07-01", grain="quarter"),
            baseline=BaselineDraft(kind="explicit", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
            dimensions=["customer_segment"],
            top_n=1,
        ),
    )
    assert trunc_res.context is not None
    art_trunc = art_q.model_copy(update={"sql": sql_q + "\nLIMIT 1", "data": art_q.data[:1], "row_count": 1})
    u_ctx = UserContext(user_id="u_v", session_id="s_v", role=UserRole.ANALYST)
    b_v = create_query_budget(session_id="s_v", turn_id="t_v", owner_user_id="u_v")
    with pytest.MonkeyPatch.context() as mp:
        called_sqls: list[str] = []

        async def _fake_ver_query(budget, **kwargs):
            called_sqls.append(kwargs["sql"])
            return {
                "is_valid": True,
                "status": "SUCCESS",
                "attempt_id": "ver_att_1",
                "data": [{"period": "baseline", "net_revenue": "300.0000"}, {"period": "focal", "net_revenue": "360.0000"}],
                "columns": ["period", "net_revenue"],
                "row_count": 2,
                "data_schema_version": 1,
                "data_encoding": "typed-v1",
                "column_types": {"net_revenue": {"type": "DECIMAL"}},
            }

        mp.setattr("src.agents.analytics.query_budget.aexecute_budgeted_verification_query", _fake_ver_query)
        ver_t, _, _ex_arts = await verify_post_execution(
            [art_trunc],
            analysis_context=trunc_res.context,
            query_budget=b_v,
            user_context=u_ctx,
        )
        assert ver_t.artifact_lineage[0].can_derive_total is False
        assert len(called_sqls) == 1
        assert "'baseline'" in called_sqls[0] and "'focal'" in called_sqls[0]
        assert any(f.metric_or_measure == "baseline_total" for f in ver_t.facts)
        mapped_verification_artifact = _ex_arts[-1]
        assert mapped_verification_artifact.task_id == "verify_totals"
        assert mapped_verification_artifact.attempt_id == "ver_att_1"
        assert mapped_verification_artifact.sql == called_sqls[0]
        assert mapped_verification_artifact.status == "SUCCESS"
        assert mapped_verification_artifact.columns == ["period", "net_revenue"]
        assert mapped_verification_artifact.data_encoding == "typed-v1"
        assert mapped_verification_artifact.column_types == {"net_revenue": {"type": "DECIMAL"}}


def test_sync_budgeted_verification_response_maps_to_typed_artifact(monkeypatch: pytest.MonkeyPatch) -> None:
    context_result = _resolve_scope(
        "So sánh doanh thu thuần năm 1995 với năm 1994",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            baseline=BaselineDraft(kind="explicit", start="1994-01-01", end_exclusive="1995-01-01", grain="year"),
        ),
    )
    assert context_result.context is not None
    budget = create_query_budget(session_id="s_sync_fallback", turn_id="t_sync_fallback", owner_user_id="u_sync")
    user_context = UserContext(user_id="u_sync", session_id="s_sync_fallback", role=UserRole.ANALYST)
    dispatched: list[dict[str, Any]] = []

    def _fake_verification_query(_budget: Any, **kwargs: Any) -> dict[str, Any]:
        dispatched.append(kwargs)
        return {
            "is_valid": True,
            "status": "SUCCESS",
            "attempt_id": "sync_ver_attempt",
            "sanitized_sql": "SELECT 'baseline' AS period, 100.00 AS net_revenue",
            "data": [{"period": "baseline", "net_revenue": "100.00"}],
            "columns": ["period", "net_revenue"],
            "row_count": 1,
            "execution_time_ms": 12.5,
            "data_schema_version": 1,
            "data_encoding": "typed-v1",
            "column_types": {
                "period": {"type": "VARCHAR"},
                "net_revenue": {"type": "DECIMAL", "scale": 2},
            },
        }

    monkeypatch.setattr(
        "src.agents.analytics.query_budget.execute_budgeted_verification_query",
        _fake_verification_query,
    )
    artifact = QueryArtifact(task_id="task_1", sql="SELECT 1 AS placeholder", status="SUCCESS", data=[], columns=[])

    verification, _, extra_artifacts = verify_post_execution_sync(
        [artifact],
        analysis_context=context_result.context,
        query_budget=budget,
        user_context=user_context,
        allow_verification_query=True,
    )

    assert len(dispatched) == 1
    assert dispatched[0]["task_id"] == "verify_totals"
    assert dispatched[0]["kind"] == "verification"
    mapped = extra_artifacts[-1]
    assert (
        mapped.task_id,
        mapped.attempt_id,
        mapped.sql,
        mapped.status,
        mapped.data,
        mapped.columns,
        mapped.row_count,
        mapped.execution_time_ms,
        mapped.data_schema_version,
        mapped.data_encoding,
        mapped.column_types,
    ) == (
        "verify_totals",
        "sync_ver_attempt",
        "SELECT 'baseline' AS period, 100.00 AS net_revenue",
        "SUCCESS",
        [{"period": "baseline", "net_revenue": "100.00"}],
        ["period", "net_revenue"],
        1,
        12.5,
        1,
        "typed-v1",
        {
            "period": {"type": "VARCHAR"},
            "net_revenue": {"type": "DECIMAL", "scale": 2},
        },
    )
    assert verification.artifact_lineage[-1].task_id == "verify_totals"


@pytest.mark.parametrize(
    "response",
    [
        {"is_valid": False, "status": "SUCCESS"},
        {"is_valid": True, "status": "FAILED"},
    ],
)
def test_verification_transport_discards_invalid_or_failed_responses(response: dict[str, Any]) -> None:
    from src.agents.analytics.verification_core.verification_transport import (
        _verification_artifact_from_response,
        _VerificationQueryRequest,
    )

    request = _VerificationQueryRequest(
        sql="SELECT 1",
        task_id="verify_totals",
        plan_id=None,
        question="Verification query for baseline vs focal period totals",
        kind="verification",
    )
    assert _verification_artifact_from_response(response, request) is None

