"""Gate 4 entrypoints regressions."""

from __future__ import annotations

import asyncio

from tests.agents.verification._support import *


@pytest.mark.asyncio
async def test_supervisor_sync_async_and_cli_shared_completion(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    """Verify sync/async Supervisor and CLI script share Gate 4 verification + completion."""
    from langchain_core.messages import AIMessage

    from scripts import test_agent as cli_mod
    from src.agents import supervisor as sup_mod
    from src.utils import session_context as sess_mod

    db_file = tmp_path / "dummy.sqlite"
    db_file.write_text("", encoding="utf-8")

    # Patch session storage & source identity to avoid touching production workspace
    saved_sessions: list[tuple[str, dict]] = []
    monkeypatch.setattr(sess_mod, "save_session_analytics", lambda sid, payload, **_kw: saved_sessions.append((sid, dict(payload))))
    monkeypatch.setattr(sess_mod, "get_bound_turn_scope", lambda **_kw: None)
    monkeypatch.setattr(sess_mod, "get_session_analytics", lambda _sid: None)

    from src.models.artifacts import (
        InputPreflightEvaluation,
        PreflightDecisionType,
        SafetyCategory,
    )

    # All-missing-source query -> PARTIAL / insufficient_data with 0 SQL in BOTH sync & async Supervisor
    miss_draft = AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="sales_target")],
        period=PeriodDraft(kind="range", start="1995-04-01", end_exclusive="1995-05-01", grain="month"),
    )
    miss_decision = PreflightDecision(
        decision=PreflightDecisionType.ALLOWED,
        is_safe=True,
        safety_category="SAFE",
        needs_clarification=False,
        tier="tier2_llm",
        evaluation=InputPreflightEvaluation(
            is_safe=True,
            safety_category=SafetyCategory.SAFE,
            needs_clarification=False,
            analysis_mode="DIRECT",
            intent_draft=miss_draft,
        ),
        intent_draft=miss_draft,
    )
    monkeypatch.setattr(sup_mod, "evaluate_input_preflight", lambda *_a, **_kw: miss_decision)

    u_ctx = UserContext(user_id="u_sup", session_id="s_sup", role=UserRole.ANALYST)
    sync_miss = sup_mod.run_supervisor(
        "So sánh doanh thu tháng 4/1995 với chỉ tiêu doanh số",
        user_context=u_ctx,
        session_id="s_sup_1",
        business_reference_date=date(1995, 7, 1),
    )
    assert sync_miss["status"] == "PARTIAL"
    assert sync_miss["response_type"] == "insufficient_data"
    assert sync_miss["verification"]["overall_verdict"] == "insufficient_data"

    async_miss = await sup_mod.arun_supervisor(
        "So sánh doanh thu tháng 4/1995 với chỉ tiêu doanh số",
        user_context=u_ctx,
        session_id="s_sup_2",
        business_reference_date=date(1995, 7, 1),
    )
    assert async_miss["status"] == "PARTIAL"
    assert async_miss["response_type"] == "insufficient_data"

    # Mixed revenue SQL executing in fake Supervisor agent -> reconciles via shared completion helper
    rev_draft = AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="net_revenue")],
        period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
    )
    rev_decision = PreflightDecision(
        decision=PreflightDecisionType.ALLOWED,
        is_safe=True,
        safety_category="SAFE",
        needs_clarification=False,
        tier="tier2_llm",
        evaluation=InputPreflightEvaluation(
            is_safe=True,
            safety_category=SafetyCategory.SAFE,
            needs_clarification=False,
            analysis_mode="DIRECT",
            intent_draft=rev_draft,
        ),
        intent_draft=rev_draft,
    )
    monkeypatch.setattr(sup_mod, "evaluate_input_preflight", lambda *_a, **_kw: rev_decision)

    art_jan = QueryArtifact(
        task_id="task_1",
        sql="SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'",
        status="SUCCESS",
        columns=["net_revenue"],
        data=[{"net_revenue": "260320364.7229"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"net_revenue": {"type": "decimal"}},
    )

    class _FakeSyncAgent:
        def invoke(self, _inp, config=None, context=None):
            return {
                "messages": [AIMessage(content="Doanh thu tháng 1/1995 đạt 260,320,364.72.")],
                "artifacts": [art_jan.model_dump(mode="json")],
                "response_package": {
                    "status": "COMPLETED",
                    "direct_answer": "Doanh thu tháng 1/1995 đạt 260,320,364.72.",
                    "artifacts": [],
                    "executed_queries": [{"task_id": "task_1", "sql": art_jan.sql}],
                },
            }

    sync_rev = sup_mod.run_supervisor(
        "Doanh thu thuần tháng 1/1995",
        user_context=u_ctx,
        session_id="s_sup_3",
        agent=_FakeSyncAgent(),
        business_reference_date=date(1995, 7, 1),
    )
    assert sync_rev["status"] == "COMPLETED"
    assert sync_rev["response_type"] == "answer"
    assert sync_rev["verification"]["schema_version"] == 1

    # CLI entrypoint test (execute_test -> assemble_query_response with response_type & verification)
    monkeypatch.setattr(cli_mod, "get_settings", lambda: SimpleNamespace(
        duckdb_path=str(db_file),
        llm_provider="gemini",
        tier1_model="gemini-3.5-flash-lite",
        tier2_model="gemini-3.5-flash-lite",
    ))
    async def fake_cli_supervisor(*_args, **_kwargs):
        return sync_rev

    monkeypatch.setattr(cli_mod, "_run_cli_supervisor", fake_cli_supervisor)
    cli_out = tmp_path / "cli_out.json"
    res_cli = await asyncio.to_thread(
        cli_mod.execute_test, "Doanh thu thuần tháng 1/1995", output_json_path=cli_out
    )
    assert res_cli["status"] == "COMPLETED"
    assert cli_out.exists()
    written = cli_out.read_text(encoding="utf-8")
    assert '"response_type": "answer"' in written
    assert '"overall_verdict": "verified"' in written

    # Wide comparison complete_ranking_coverage + Supervisor recovery after outer LLM error
    from src.agents.analytics.query_budget import create_query_budget

    q_res = _resolve_scope(
        "So sánh doanh thu thuần Q2/1995 với Q1/1995 theo phân khúc khách hàng nào đóng góp nhiều nhất",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-04-01", end_exclusive="1995-07-01", grain="quarter"),
            baseline=BaselineDraft(kind="explicit", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
            dimensions=["customer_segment"],
        ),
    )
    assert q_res.context is not None
    art_wide = QueryArtifact(
        task_id="task_1",
        sql=(
            "SELECT c.c_mktsegment AS segment, "
            "SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01' THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS q1_net_revenue, "
            "SUM(CASE WHEN o.o_orderdate >= DATE '1995-04-01' AND o.o_orderdate < DATE '1995-07-01' THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS q2_net_revenue, "
            "q2_net_revenue - q1_net_revenue AS delta "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey JOIN customer c ON o.o_custkey = c.c_custkey "
            "GROUP BY c.c_mktsegment ORDER BY delta DESC, segment ASC LIMIT 1000"
        ),
        status="SUCCESS",
        columns=["segment", "q1_net_revenue", "q2_net_revenue"],
        data=[
            {"segment": "AUTOMOBILE", "q1_net_revenue": "100.00", "q2_net_revenue": "130.00"},
            {"segment": "BUILDING", "q1_net_revenue": "200.00", "q2_net_revenue": "230.00"},
        ],
        row_count=2,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"segment": {"type": "string"}, "q1_net_revenue": {"type": "decimal"}, "q2_net_revenue": {"type": "decimal"}},
    )
    ver_w, _, _ = await verify_post_execution([art_wide], analysis_context=q_res.context)
    assert len(ver_w.artifact_lineage) == 1
    assert ver_w.artifact_lineage[0].complete_ranking_coverage is True
    st_w, rt_w, _ = evaluate_completion(analysis_context=q_res.context, verification=ver_w, artifacts=[art_wide], finalize_next_checks=True)
    assert st_w == "COMPLETED" and rt_w == "answer"

    # Outer Supervisor LLM exception AFTER analytics_subagent verified results must recover verified turn
    monkeypatch.undo()
    b_rec = create_query_budget(session_id="s_rec", turn_id="t_rec", owner_user_id="u_sup")
    monkeypatch.setattr(sup_mod, "evaluate_input_preflight", lambda *_a, **_kw: rev_decision)
    monkeypatch.setattr(sup_mod, "get_bound_turn_scope", lambda **_kw: None) if hasattr(sup_mod, "get_bound_turn_scope") else None
    monkeypatch.setattr(sess_mod, "get_bound_turn_scope", lambda **_kw: None)
    monkeypatch.setattr(
        sup_mod,
        "get_session_analytics",
        lambda sid, execution_id=None: {
            "status": "COMPLETED",
            "response_type": "answer",
            "verification": {"schema_version": 1, "overall_verdict": "verified", "response_type": "answer", "facts": [{"fact_id": "f1", "metric_or_measure": "net_revenue", "display_value": "260,320,364.72", "verdict": "verified"}], "requirement_verdicts": [{"requirement_id": "req_1", "kind": "metric_value", "summary": "Doanh thu", "verdict": "satisfied"}]},
            "artifacts": [art_jan.model_dump(mode="json")],
            "response_package": {"status": "COMPLETED", "response_type": "answer", "direct_answer": "Doanh thu đạt 260,320,364.72.", "artifacts": []},
            "insight": "Doanh thu đạt 260,320,364.72.",
        },
    )

    class _CrashingOuterSupervisor:
        def invoke(self, *_a, **_kw):
            raise RuntimeError("Transient 429 rate limit")

    rec_res = sup_mod.run_supervisor(
        "Doanh thu thuần tháng 1/1995",
        user_context=u_ctx,
        session_id="s_rec",
        agent=_CrashingOuterSupervisor(),
        query_budget=b_rec,
        business_reference_date=date(1995, 7, 1),
    )
    assert rec_res["status"] == "COMPLETED"
    assert rec_res["response_type"] == "answer"
    assert "260,320,364.72" in rec_res["final_answer"]

    # Full-precision percent projection retains arithmetic equivalence.
    rate_ctx = _resolve_scope(
        "Tỷ lệ giao trễ năm 1995 theo nhà cung cấp >= 100 dòng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["supplier"],
            sample_floor=SampleFloorDraft(metric_or_column="line_count", operator="gte", min_count=100),
            sort=SortDraft(by="late_delivery_rate", direction="desc"),
        ),
    )
    assert rate_ctx.context is not None
    rate_art = QueryArtifact(
        task_id="task_1",
        sql=(
            "SELECT s.s_suppkey AS supplier_id, s.s_name AS supplier_name, "
            "COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) AS late_lines, "
            "COUNT(*) AS total_lines, "
            "CAST(COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) AS DOUBLE) * 100.0 / NULLIF(COUNT(*), 0) AS late_delivery_rate "
            "FROM lineitem l JOIN supplier s ON l.l_suppkey = s.s_suppkey "
            "WHERE l.l_receiptdate >= DATE '1995-01-01' AND l.l_receiptdate < DATE '1996-01-01' "
            "GROUP BY s.s_suppkey, s.s_name HAVING COUNT(*) >= 100 "
            "ORDER BY CAST(COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) AS DOUBLE) / NULLIF(COUNT(*), 0) DESC"
        ),
        status="SUCCESS",
        columns=["supplier_id", "supplier_name", "late_lines", "total_lines", "late_delivery_rate"],
        data=[{"supplier_id": 684, "supplier_name": "Supplier#000000684", "late_lines": 75, "total_lines": 101, "late_delivery_rate": 75 * 100.0 / 101}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"supplier_id": {"type": "integer"}, "supplier_name": {"type": "string"}, "late_lines": {"type": "integer"}, "total_lines": {"type": "integer"}, "late_delivery_rate": {"type": "double", "unit": "percent"}},
    )
    rate_ver, _, _ = await verify_post_execution([rate_art], analysis_context=rate_ctx.context)
    assert "RATE_ARITHMETIC_MISMATCH" not in {f.code for f in rate_ver.findings}
    st_r, rt_r, _ = evaluate_completion(analysis_context=rate_ctx.context, verification=rate_ver, artifacts=[rate_art], finalize_next_checks=True)
    assert st_r == "COMPLETED" and rt_r == "answer"

@pytest.mark.asyncio
async def test_gate4_code_review_fixes_sort_metric_supervisor_ties_units_and_rbac(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify Important #1/#2 and Minor #1-#4 Gate 4 review fixes end-to-end."""
    # Important #1: Pre-execution ORDER BY sort-metric & missing ORDER BY checks (K02)
    rate_rank_ctx = _resolve_scope(
        "Top 5 nhà cung cấp có tỷ lệ giao trễ cao nhất năm 1995 (>= 100 dòng)",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["supplier"],
            sample_floor=SampleFloorDraft(metric_or_column="line_count", operator="gte", min_count=100),
            sort=SortDraft(by="late_delivery_rate", direction="desc"),
            top_n=5,
        ),
    )
    assert rate_rank_ctx.context is not None

    wrong_sort_col = verify_sql_pre_execution(
        "SELECT s.s_suppkey, s.s_name, COUNT(*) AS total_lines, "
        "COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) AS late_lines, "
        "CAST(COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) AS DOUBLE) / NULLIF(COUNT(*), 0) AS late_delivery_rate "
        "FROM lineitem l JOIN supplier s ON l.l_suppkey = s.s_suppkey "
        "WHERE l.l_receiptdate >= DATE '1995-01-01' AND l.l_receiptdate < DATE '1996-01-01' "
        "GROUP BY s.s_suppkey, s.s_name HAVING COUNT(*) >= 100 "
        "ORDER BY total_lines DESC LIMIT 5",
        rate_rank_ctx.context,
    )
    assert not wrong_sort_col.is_accepted
    assert "WRONG_SORT_METRIC" in {f.code for f in wrong_sort_col.findings}

    wrong_sort_pos = verify_sql_pre_execution(
        "SELECT s.s_suppkey, s.s_name, COUNT(*) AS total_lines, "
        "CAST(COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) AS DOUBLE) / NULLIF(COUNT(*), 0) AS late_delivery_rate "
        "FROM lineitem l JOIN supplier s ON l.l_suppkey = s.s_suppkey "
        "WHERE l.l_receiptdate >= DATE '1995-01-01' AND l.l_receiptdate < DATE '1996-01-01' "
        "GROUP BY s.s_suppkey, s.s_name HAVING COUNT(*) >= 100 "
        "ORDER BY 3 DESC LIMIT 5",
        rate_rank_ctx.context,
    )
    assert not wrong_sort_pos.is_accepted
    assert "WRONG_SORT_METRIC" in {f.code for f in wrong_sort_pos.findings}

    good_sort_pos = verify_sql_pre_execution(
        "SELECT s.s_suppkey, s.s_name, COUNT(*) AS total_lines, "
        "CAST(COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) AS DOUBLE) * 100.0 / NULLIF(COUNT(*), 0) AS late_delivery_rate "
        "FROM lineitem l JOIN supplier s ON l.l_suppkey = s.s_suppkey "
        "WHERE l.l_receiptdate >= DATE '1995-01-01' AND l.l_receiptdate < DATE '1996-01-01' "
        "GROUP BY s.s_suppkey, s.s_name HAVING COUNT(*) >= 100 "
        "ORDER BY 4 DESC, total_lines DESC LIMIT 5",
        rate_rank_ctx.context,
    )
    assert good_sort_pos.is_accepted

    missing_order = verify_sql_pre_execution(
        "SELECT s.s_suppkey, s.s_name, "
        "CAST(COUNT(CASE WHEN l.l_receiptdate > l.l_commitdate THEN 1 END) AS DOUBLE) / NULLIF(COUNT(*), 0) AS late_delivery_rate "
        "FROM lineitem l JOIN supplier s ON l.l_suppkey = s.s_suppkey "
        "WHERE l.l_receiptdate >= DATE '1995-01-01' AND l.l_receiptdate < DATE '1996-01-01' "
        "GROUP BY s.s_suppkey, s.s_name HAVING COUNT(*) >= 100 LIMIT 5",
        rate_rank_ctx.context,
    )
    assert not missing_order.is_accepted
    assert "MISSING_SORT_ORDER" in {f.code for f in missing_order.findings}

    # Minor #1: net_revenue + total_tax coexistence & two-stage order-grain AOV CTE accepted
    tax_combo_ctx = _resolve_scope(
        "Tổng doanh thu thuần và tổng thuế năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue"), MetricDraft(metric_ref="total_tax")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
        ),
    )
    assert tax_combo_ctx.context is not None
    combo_res = verify_sql_pre_execution(
        "SELECT SUM(l_extendedprice * (1 - l_discount)) AS net_revenue, "
        "SUM(l_extendedprice * (1 - l_discount) * l_tax) AS total_tax "
        "FROM lineitem JOIN orders ON l_orderkey = o_orderkey "
        "WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1996-01-01'",
        tax_combo_ctx.context,
    )
    assert combo_res.is_accepted

    aov_ctx = _resolve_scope(
        "Giá trị đơn hàng trung bình năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="average_order_value")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
        ),
    )
    assert aov_ctx.context is not None
    aov_cte_res = verify_sql_pre_execution(
        "WITH per_order AS ("
        "SELECT o.o_orderkey, SUM(l.l_extendedprice * (1 - l.l_discount)) AS order_rev "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
        "GROUP BY o.o_orderkey) "
        "SELECT AVG(order_rev) AS aov FROM per_order",
        aov_ctx.context,
    )
    assert aov_cte_res.is_accepted

    # Minor #2: Standard grouped ranking assigns competition tie ranks (1, 1, 3)
    grp_rank_ctx = _resolve_scope(
        "Doanh thu thuần theo thị trường năm 1995 sắp xếp giảm dần",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["customer_segment"],
            sort=SortDraft(by="net_revenue", direction="desc"),
        ),
    )
    assert grp_rank_ctx.context is not None
    tie_art = QueryArtifact(
        task_id="task_tie",
        sql=(
            "SELECT c.c_mktsegment, SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN customer c ON o.o_custkey = c.c_custkey "
            "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
            "GROUP BY c.c_mktsegment ORDER BY net_revenue DESC"
        ),
        status="SUCCESS",
        columns=["c_mktsegment", "net_revenue"],
        data=[
            {"c_mktsegment": "MACHINERY", "net_revenue": "500.00"},
            {"c_mktsegment": "FURNITURE", "net_revenue": "500.00"},
            {"c_mktsegment": "BUILDING", "net_revenue": "200.00"},
        ],
        row_count=3,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"c_mktsegment": {"type": "string"}, "net_revenue": {"type": "decimal"}},
    )
    tie_ver, _, _ = await verify_post_execution([tie_art], analysis_context=grp_rank_ctx.context)
    assert [(f.entity_key.get("c_mktsegment"), f.rank, f.is_tied_rank) for f in tie_ver.facts] == [
        ("MACHINERY", 1, True),
        ("FURNITURE", 1, True),
        ("BUILDING", 3, False),
    ]

    # Minor #3: Non-monetary order_count Case B comparison facts use unit='count' & integer type
    cnt_cmp_ctx = _resolve_scope(
        "So sánh số lượng đơn hàng Q2/1995 với Q1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=PeriodDraft(kind="range", start="1995-04-01", end_exclusive="1995-07-01", grain="quarter"),
            baseline=BaselineDraft(kind="explicit", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
        ),
    )
    assert cnt_cmp_ctx.context is not None
    cnt_cmp_art = QueryArtifact(
        task_id="task_cnt_cmp",
        sql=(
            "SELECT COUNT(DISTINCT CASE WHEN o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-04-01' THEN o_orderkey END) AS baseline_cnt, "
            "COUNT(DISTINCT CASE WHEN o_orderdate >= DATE '1995-04-01' AND o_orderdate < DATE '1995-07-01' THEN o_orderkey END) AS focal_cnt "
            "FROM orders WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1995-07-01'"
        ),
        status="SUCCESS",
        columns=["baseline_cnt", "focal_cnt"],
        data=[{"baseline_cnt": 100, "focal_cnt": 125}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"baseline_cnt": {"type": "integer"}, "focal_cnt": {"type": "integer"}},
    )
    cnt_ver, _, _ = await verify_post_execution([cnt_cmp_art], analysis_context=cnt_cmp_ctx.context)
    by_measure = {f.metric_or_measure: f for f in cnt_ver.facts}
    assert by_measure["baseline_total"].unit == "count" and by_measure["baseline_total"].numeric_type == "integer"
    assert by_measure["focal_total"].unit == "count" and by_measure["focal_total"].display_value == "125"
    assert by_measure["total_delta"].unit == "count" and by_measure["total_delta"].display_value == "25"

    # Minor #4: RBAC projection catches entity_key dimension values naming denied PII columns
    from src.utils.response_projection import check_payload_projection_access

    analyst = UserContext(user_id="u_rb", session_id="s_rb", role=UserRole.ANALYST)
    pii_payload = {
        "status": "COMPLETED",
        "response_type": "answer",
        "verification": {
            "schema_version": 1,
            "overall_verdict": "verified",
            "response_type": "answer",
            "facts": [
                {
                    "fact_id": "fact_1",
                    "metric_or_measure": "net_revenue",
                    "display_value": "100.00",
                    "entity_key": {"dimension": "customer.c_phone", "value": "15-123-456"},
                    "verdict": "verified",
                }
            ],
        },
    }
    allowed_proj, deny_reason = check_payload_projection_access(pii_payload, analyst)
    assert not allowed_proj and deny_reason == "UNAUTHORIZED_ACCESS"

    # Important #2: Real (non-mocked) Supervisor skipping analytics_subagent on data_analysis cannot return COMPLETED
    from langchain_core.messages import AIMessage

    import src.agents.supervisor as sup_mod
    import src.utils.session_context as sess_mod
    from src.models.artifacts import (
        InputPreflightEvaluation,
        PreflightDecisionType,
        SafetyCategory,
    )

    skip_draft = AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="net_revenue"), MetricDraft(metric_ref="total_tax")],
        period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
    )
    skip_decision = PreflightDecision(
        decision=PreflightDecisionType.ALLOWED,
        is_safe=True,
        safety_category="SAFE",
        needs_clarification=False,
        tier="tier2_llm",
        evaluation=InputPreflightEvaluation(
            is_safe=True,
            safety_category=SafetyCategory.SAFE,
            needs_clarification=False,
            analysis_mode="DIRECT",
            intent_draft=skip_draft,
        ),
        intent_draft=skip_draft,
    )
    monkeypatch.setattr(sup_mod, "evaluate_input_preflight", lambda *_a, **_kw: skip_decision)
    monkeypatch.setattr(sess_mod, "get_bound_turn_scope", lambda **_kw: None)

    class _SkippingRealSupervisor:
        def invoke(self, *_a, **_kw):
            return {"messages": [AIMessage(content="Tổng doanh thu đạt 999 USD.")]}

        async def ainvoke(self, *_a, **_kw):
            return {"messages": [AIMessage(content="Tổng doanh thu đạt 999 USD.")]}

    b_sync = create_query_budget(session_id="s_skip_1", turn_id="t_skip_1", owner_user_id="u_sup")
    res_skip_sync = sup_mod.run_supervisor(
        "Tổng doanh thu thuần và tổng thuế năm 1995",
        user_context=UserContext(user_id="u_sup", session_id="s_skip_1", role=UserRole.ANALYST),
        session_id="s_skip_1",
        agent=_SkippingRealSupervisor(),
        bound_context=tax_combo_ctx.context,
        query_budget=b_sync,
        business_reference_date=date(1995, 7, 1),
    )
    assert res_skip_sync["status"] == "PARTIAL"
    assert res_skip_sync["response_type"] == "partial"
    assert res_skip_sync["verification"] is not None
    assert "MISSING_ANALYTICS_EXECUTION" in {
        f["code"] for f in (res_skip_sync["verification"].get("findings") or [])
    }

    b_async = create_query_budget(session_id="s_skip_2", turn_id="t_skip_2", owner_user_id="u_sup")
    res_skip_async = await sup_mod.arun_supervisor(
        "Tổng doanh thu thuần và tổng thuế năm 1995",
        user_context=UserContext(user_id="u_sup", session_id="s_skip_2", role=UserRole.ANALYST),
        session_id="s_skip_2",
        agent=_SkippingRealSupervisor(),
        bound_context=tax_combo_ctx.context,
        query_budget=b_async,
        business_reference_date=date(1995, 7, 1),
    )
    assert res_skip_async["status"] == "PARTIAL"
    assert res_skip_async["response_type"] == "partial"
    assembled_skip = assemble_query_response(
        res_skip_async, "Tổng doanh thu thuần và tổng thuế năm 1995", "s_skip_2", 1
    )
    assert assembled_skip.status == "PARTIAL"
    assert assembled_skip.response_type == "partial"
    assert assembled_skip.verification is not None

@pytest.mark.asyncio
async def test_codex_g4_r6_02_supervisor_applies_identical_verification_gates_to_mock_and_plain_agents(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ensure supervisor runtime never branches on unittest.mock and runs identical gates for mock and plain adapters."""
    import inspect

    from langchain_core.messages import AIMessage

    from src.agents import supervisor as sup_mod
    from src.models.artifacts import (
        InputPreflightEvaluation,
        PreflightDecision,
        PreflightDecisionType,
    )
    from src.utils.session_tracer import SessionTracer

    # 1. Runtime inspection: no mock detection helper or unittest.mock import in supervisor module
    assert not hasattr(sup_mod, "_is_mocked_supervisor_agent")
    sup_src = inspect.getsource(sup_mod)
    assert "unittest.mock" not in sup_src and "NonCallableMock" not in sup_src

    may_ctx = _resolve_scope(
        "Doanh thu thuần tháng 5/1996",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1996-05-01", end_exclusive="1996-06-01", grain="month"),
        ),
    ).context
    assert may_ctx is not None
    ctx_dump = may_ctx.model_dump(mode="json")
    req_dicts = [r.model_dump(mode="json") for r in may_ctx.requirements]

    # 2. Direct parity on _reconcile_supervisor_verification_payload: missing execution, unchecked narrative, valid execution
    # 2a. Exact R6-02 missing analytics execution case
    st_miss, rt_miss, ver_miss, _pkg_m, _ans_m = sup_mod._reconcile_supervisor_verification_payload(
        status="COMPLETED",
        final_answer="Doanh thu thuần đạt 123.45 USD.",
        package=None,
        analytics_res={},
        output_state={},
        ctx_dict=ctx_dump,
        req_dicts=req_dicts,
        active_budget=None,
        interaction_kind="data_analysis",
    )
    assert st_miss == "PARTIAL" and rt_miss == "partial"
    assert ver_miss is not None
    assert "MISSING_ANALYTICS_EXECUTION" in {f["code"] for f in ver_miss["findings"]}

    # 2b. Unchecked narrative verification is still reconciled even if analytics subagent skipped narrative checks
    may_sql = (
        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "WHERE o.o_orderdate >= DATE '1996-05-01' AND o.o_orderdate < DATE '1996-06-01'"
    )
    art_ok = QueryArtifact(
        task_id="task_1",
        sql=may_sql,
        status="SUCCESS",
        columns=["net_revenue"],
        data=[{"net_revenue": "200.0000"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"net_revenue": {"type": "decimal"}},
    )
    ver_unchecked, _, _ = await verify_post_execution([art_ok], analysis_context=may_ctx)
    ver_unchecked.narrative_checked = False
    _st_bad, _rt_bad, ver_bad, _pkg_b, fixed_ans = sup_mod._reconcile_supervisor_verification_payload(
        status="COMPLETED",
        final_answer="Doanh thu thuần đạt 999.00 USD.",
        package={"session_id": "s_r6_02", "status": "COMPLETED", "direct_answer": "Doanh thu thuần đạt 999.00 USD."},
        analytics_res={"artifacts": [art_ok.model_dump(mode="json")], "verification": ver_unchecked.model_dump(mode="json")},
        output_state={},
        ctx_dict=ctx_dump,
        req_dicts=req_dicts,
        active_budget=None,
        interaction_kind="data_analysis",
    )
    assert ver_bad is not None
    assert "NARRATIVE_NUMERIC_MISMATCH" in {f["code"] for f in ver_bad["findings"]}
    assert "999" not in fixed_ans and "200.00" in fixed_ans

    # 3. End-to-end entrypoints parity (run_supervisor & arun_supervisor): MagicMock vs plain Python adapter must match identically
    class _PlainSupervisorAdapter:
        def __init__(self, payload: dict) -> None:
            self._payload = payload

        def invoke(self, *_a, **_kw) -> dict:
            return dict(self._payload)

        async def ainvoke(self, *_a, **_kw) -> dict:
            return dict(self._payload)

    draft = AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="net_revenue")],
        period=PeriodDraft(kind="range", start="1996-05-01", end_exclusive="1996-06-01", grain="month"),
    )
    decision_mock = PreflightDecision(
        decision=PreflightDecisionType.ALLOWED,
        is_safe=True,
        safety_category="SAFE",
        needs_clarification=False,
        tier="tier2_llm",
        evaluation=InputPreflightEvaluation(is_safe=True, needs_clarification=False, intent_draft=draft),
        intent_draft=draft,
    )
    monkeypatch.setattr("src.agents.supervisor.evaluate_input_preflight", lambda **_kw: decision_mock)

    scenarios = [
        # Missing execution -> both mock and plain must fail to PARTIAL with MISSING_ANALYTICS_EXECUTION
        (
            {"messages": [AIMessage(content="Doanh thu thuần đạt 123.45 USD.")]},
            "PARTIAL",
            "MISSING_ANALYTICS_EXECUTION",
        ),
        # Valid execution + grounded answer -> both mock and plain pass COMPLETED / verified cleanly
        (
            {
                "messages": [AIMessage(content="Doanh thu thuần tháng 5/1996 đạt 200.00 USD.")],
                "artifacts": [art_ok],
            },
            "COMPLETED",
            None,
        ),
    ]
    for s_idx, (payload, expected_status, expected_finding) in enumerate(scenarios, start=1):
        mock_agent = MagicMock()
        mock_agent.checkpointer = None
        mock_agent.invoke.return_value = dict(payload)
        mock_agent.ainvoke = AsyncMock(return_value=dict(payload))
        plain_agent = _PlainSupervisorAdapter(payload)

        outcomes = []
        for tag, ag in (("mock", mock_agent), ("plain", plain_agent)):
            res_sync = sup_mod.run_supervisor(
                question=may_ctx.original_question,
                session_id=f"r6_02_sync_{s_idx}_{tag}",
                agent=ag,
                tracer=SessionTracer(session_id=f"r6_02_sync_{s_idx}_{tag}", base_dir=tmp_path),
            )
            res_async = await sup_mod.arun_supervisor(
                question=may_ctx.original_question,
                session_id=f"r6_02_async_{s_idx}_{tag}",
                agent=ag,
                tracer=SessionTracer(session_id=f"r6_02_async_{s_idx}_{tag}", base_dir=tmp_path),
            )
            for res in (res_sync, res_async):
                fcodes = {f["code"] for f in (res.get("verification") or {}).get("findings", [])}
                outcomes.append((res["status"], res.get("response_type"), fcodes))
                assert res["status"] == expected_status
                if expected_finding is not None:
                    assert expected_finding in fcodes
                else:
                    assert fcodes == set()
        assert len({(st, rt, frozenset(fc)) for st, rt, fc in outcomes}) == 1




def test_gate4_node_selection_accepts_registered_directory_children() -> None:
    from scripts.run_chat_first_backend import GROUPS, select_test_nodes

    group_dir = GROUPS["gate4"][0]
    node_id = f"{group_dir}/test_sql_scope.py::test_pre_execution_accepts_equivalences_and_complex_unverifiable"

    assert select_test_nodes("gate4", (node_id,)) == [node_id]
    with pytest.raises(ValueError, match="not part of group"):
        select_test_nodes("gate4", (f"{group_dir}/../../test_api.py::test_x",))
