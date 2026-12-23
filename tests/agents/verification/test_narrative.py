"""Gate 4 narrative regressions."""

from __future__ import annotations

from tests.agents.verification._support import *


def test_codex_g4_r10_01_headline_only_certifies_verified_facts() -> None:
    def fact(
        fact_id: str,
        metric: str,
        value: str,
        *,
        verdict: str,
        numeric_type: str = "decimal",
        period_label: str | None = None,
        entity_key: dict[str, Any] | None = None,
        rank: int | None = None,
        numerator: str | None = None,
        denominator: str | None = None,
    ) -> VerifiedFact:
        return VerifiedFact(
            fact_id=fact_id,
            metric_or_measure=metric,
            display_value=value,
            numeric_type=numeric_type,
            task_id="task_1",
            artifact_key="task_1:attempt_1",
            sql_hash="sha256:test",
            verdict=verdict,
            period_label=period_label,
            entity_key=entity_key or {},
            rank=rank,
            numerator=numerator,
            denominator=denominator,
        )

    unknown = AnalysisVerification(
        facts=[
            fact("u_base", "baseline_total", "13.00", verdict="unverifiable", period_label="unknown baseline"),
            fact("u_focal", "focal_total", "17.00", verdict="unverifiable", period_label="unknown focal"),
            fact("u_delta", "total_delta", "4.00", verdict="unverifiable"),
            fact("u_pct", "pct_change", "30.77%", verdict="unverifiable", numeric_type="ratio_percent"),
            fact(
                "u_contribution",
                "group_contribution",
                "4.00 (100%)",
                verdict="unverifiable",
                entity_key={"value": "Unverified Segment"},
                rank=1,
            ),
            fact(
                "u_rate",
                "late_delivery_rate",
                "80.00%",
                verdict="unverifiable",
                numeric_type="ratio_percent",
                entity_key={"name": "Unverified Supplier"},
                rank=1,
                numerator="8",
                denominator="10",
            ),
        ]
    )
    unknown_headline = _render_fact_headline_summary(unknown, None)

    assert unknown_headline is not None
    assert unknown_headline.startswith("Số liệu tham chiếu chưa xác minh đầy đủ:")
    assert "Số liệu đã đối soát" not in unknown_headline
    assert "Đóng góp dẫn đầu" not in unknown_headline
    assert "Xếp hạng chính xác" not in unknown_headline

    mixed = AnalysisVerification(
        facts=[
            fact("u_base_first", "baseline_total", "13.00", verdict="unverifiable", period_label="unknown baseline"),
            fact("u_focal_first", "focal_total", "17.00", verdict="unverifiable", period_label="unknown focal"),
            fact("u_delta_first", "total_delta", "4.00", verdict="unverifiable"),
            fact("u_contrib_first", "group_contribution", "4.00", verdict="unverifiable", entity_key={"value": "Unverified Segment"}, rank=1),
            fact("u_rate_first", "late_delivery_rate", "80.00%", verdict="unverifiable", numeric_type="ratio_percent", entity_key={"name": "Unverified Supplier"}, rank=1),
            fact("v_base", "baseline_total", "130.00", verdict="verified", period_label="verified baseline"),
            fact("v_focal", "focal_total", "170.00", verdict="verified", period_label="verified focal"),
            fact("v_delta", "total_delta", "40.00", verdict="verified"),
            fact("v_pct", "pct_change", "30.77%", verdict="verified", numeric_type="ratio_percent"),
            fact("v_contrib", "group_contribution", "40.00", verdict="verified", entity_key={"value": "Verified Segment"}, rank=2),
            fact("v_rate", "late_delivery_rate", "75.00%", verdict="verified", numeric_type="ratio_percent", entity_key={"name": "Verified Supplier"}, rank=2),
        ]
    )
    mixed_headline = _render_fact_headline_summary(mixed, None)

    assert mixed_headline is not None
    assert "verified focal đạt 170.00" in mixed_headline
    assert "unknown focal" not in mixed_headline
    assert "Verified Segment" in mixed_headline
    assert "Unverified Segment" not in mixed_headline
    assert "Verified Supplier" in mixed_headline
    assert "Unverified Supplier" not in mixed_headline

@pytest.mark.asyncio
async def test_plan_draft_hygiene_fallback_identity_and_routing() -> None:
    # Provider PlanDraft forbids backend/authority fields
    for forbidden in ("plan_id", "task_id", "budget", "owner", "role", "source_hash", "artifacts"):
        with pytest.raises(ValidationError):
            PlanDraft.model_validate(
                {"goal": "x", "tasks": [], forbidden: "bad"}
            )
        with pytest.raises(ValidationError):
            PlanTaskDraft.model_validate(
                {"description": "x", forbidden: "bad"}
            )

    res = _resolve_scope(
        "So sánh doanh thu thuần Q2/1995 với Q1/1995 theo phân khúc khách hàng, nêu hướng kiểm tra tiếp theo.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-04-01", end_exclusive="1995-07-01", grain="quarter"),
            baseline=BaselineDraft(kind="explicit", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
            dimensions=["customer_segment"],
            objectives=[
                ObjectiveDraft(kind="comparison", description="So sánh Q2 vs Q1"),
                ObjectiveDraft(kind="next_checks", description="Nêu hướng kiểm tra tiếp theo"),
            ],
        ),
    )
    assert res.status == "resolved" and res.context is not None
    # Single-metric known-dimension comparison routes to 1-task DIRECT cleanly
    assert classify_analysis_mode(res.context.original_question, res.context, res.context.requirements) == "DIRECT"

    open_res = _resolve_scope(
        "Tháng 4/1995 doanh thu thuần giảm so với tháng trước, đâu là nguyên nhân chính?",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-04-01", end_exclusive="1995-05-01", grain="month"),
            baseline=BaselineDraft(kind="previous_period"),
        ),
    )
    assert open_res.status == "resolved" and open_res.context is not None
    assert classify_analysis_mode(open_res.context.original_question, open_res.context) == "MULTI_STEP"

    # Provider failure -> observable fallback_provider_error without dropping open-investigation tasks
    broken_model = MagicMock()
    broken_model.with_structured_output.side_effect = RuntimeError("gemini timeout")
    fb_plan = await generate_analysis_plan(
        open_res.context.original_question,
        model=broken_model,
        max_tasks=3,
        analysis_context=open_res.context,
        requirements=open_res.context.requirements,
    )
    assert fb_plan.planner_status == "fallback_provider_error"
    assert "RuntimeError" in (fb_plan.planner_error or "")
    assert fb_plan.plan_id.startswith("plan_")
    assert 2 <= len(fb_plan.tasks) <= 3

    # Invalid empty draft -> fallback_invalid_draft
    empty_model = MagicMock()
    empty_model.with_structured_output.return_value.ainvoke = AsyncMock(
        return_value=PlanDraft(goal="x", hypotheses=[], tasks=[])
    )
    inv_plan = await generate_analysis_plan(
        "Doanh thu Q1/1995", model=empty_model, max_tasks=3, analysis_context=res.context
    )
    assert inv_plan.planner_status == "fallback_invalid_draft"

    # Existing plan resume preserves exact plan_id and tasks
    resumed = await generate_analysis_plan(
        "Resume", existing_plan=fb_plan, max_tasks=3
    )
    assert resumed.plan_id == fb_plan.plan_id
    assert [t.task_id for t in resumed.tasks] == [t.task_id for t in fb_plan.tasks]

    # Bounded replan caps at 1 replan and max_tasks=3
    replanned = build_bounded_replan(
        existing_plan=inv_plan,
        missing_requirements=res.context.requirements[:1],
        analysis_context=res.context,
        max_total_tasks=3,
    )
    assert replanned is not None and replanned.replan_count == 1
    assert build_bounded_replan(
        existing_plan=replanned,
        missing_requirements=res.context.requirements[:1],
        analysis_context=res.context,
        max_total_tasks=3,
    ) is None

@pytest.mark.asyncio
async def test_codex_g4_r05_presentation_node_catches_scalar_small_partial_and_rank_mismatches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.agents.analytics import nodes as nodes_mod
    from src.models.state import AnalyticsState

    # 1. Scalar COMPLETED: catches fabricated `999.00` in direct_answer AND `888.00` in detailed_insight
    sc_ctx = _resolve_scope(
        "Doanh thu thuần tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert sc_ctx is not None
    art_sc = QueryArtifact(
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
    monkeypatch.setattr(ResponseSynthesizer, "__init__", lambda self, *_a, **_kw: None)
    monkeypatch.setattr(nodes_mod, "checkpoint_session_analytics_progress", lambda *_a, **_kw: None)
    monkeypatch.setattr(
        ResponseSynthesizer,
        "synthesize",
        AsyncMock(
            return_value=ResponsePackage(
                session_id="s_r05",
                status="COMPLETED",
                direct_answer="Doanh thu tháng 1/1995 là 999.00 USD.",
                detailed_insight=["Bổ sung sai: 888.00 USD."],
            )
        ),
    )
    sc_state = AnalyticsState(
        session_id="s_r05",
        turn_id="t_r05",
        question=sc_ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=sc_ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in sc_ctx.requirements],
        artifacts=[art_sc],
    )
    # Call presentation_node directly without pre-populated state["verification"] -> exercises fallback verification + narrative check
    out_sc = await nodes_mod.presentation_node(sc_state)
    ver_sc = out_sc["verification"]
    assert "NARRATIVE_NUMERIC_MISMATCH" in {f["code"] for f in ver_sc["findings"]}
    assert "999.00" not in out_sc["insight"] and "260,320,364.72" in out_sc["insight"]
    assert all("888.00" not in d for d in out_sc["response_package"].detailed_insight)

    # 2. Small currency precision slip (100.40 vs 100.42) + rank-1 swap ("FURNITURE cao nhất" when AUTOMOBILE rank 1)
    grp_ctx = _resolve_scope(
        "Top 2 phân khúc doanh thu thuần cao nhất năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["customer_segment"],
            sort=SortDraft(by="net_revenue", direction="desc"),
            top_n=2,
        ),
    ).context
    assert grp_ctx is not None
    art_grp = QueryArtifact(
        task_id="task_1",
        sql="SELECT c.c_mktsegment AS segment, SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey JOIN customer c ON o.o_custkey = c.c_custkey WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' GROUP BY c.c_mktsegment ORDER BY net_revenue DESC LIMIT 2",
        status="SUCCESS",
        columns=["segment", "net_revenue"],
        data=[
            {"segment": "AUTOMOBILE", "net_revenue": "200.55"},
            {"segment": "BUILDING", "net_revenue": "100.42"},
        ],
        row_count=2,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"segment": {"type": "string"}, "net_revenue": {"type": "decimal"}},
    )
    monkeypatch.setattr(
        ResponseSynthesizer,
        "synthesize",
        AsyncMock(
            return_value=ResponsePackage(
                session_id="s_r05_g",
                status="COMPLETED",
                direct_answer="BUILDING cao nhất với 100.40 USD.",
                detailed_insight=["BUILDING đạt 100.40 USD."],
            )
        ),
    )
    grp_state = AnalyticsState(
        session_id="s_r05_g",
        turn_id="t_r05_g",
        question=grp_ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=grp_ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in grp_ctx.requirements],
        artifacts=[art_grp],
    )
    comp_grp = await nodes_mod.completion_node(grp_state)
    out_grp = await nodes_mod.presentation_node({**grp_state, **comp_grp})
    codes_grp = {f["code"] for f in out_grp["verification"]["findings"]}
    assert "NARRATIVE_NUMERIC_MISMATCH" in codes_grp
    assert "NARRATIVE_RANK_MISMATCH" in codes_grp
    assert "100.40" not in out_grp["insight"] and "200.55" in out_grp["insight"]

    # 3. PARTIAL turn still validates prose and strips fabricated missing metric numbers
    mix_ctx = _resolve_scope(
        "Doanh thu thuần tháng 1/1995 so với chỉ tiêu doanh số?",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue"), MetricDraft(metric_ref="sales_target")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert mix_ctx is not None
    monkeypatch.setattr(
        ResponseSynthesizer,
        "synthesize",
        AsyncMock(
            return_value=ResponsePackage(
                session_id="s_r05_p",
                status="PARTIAL",
                direct_answer="Doanh thu tháng 1/1995 đạt 260,320,364.72 và chỉ tiêu đạt 888.00.",
                detailed_insight=[],
            )
        ),
    )
    p_state = AnalyticsState(
        session_id="s_r05_p",
        turn_id="t_r05_p",
        question=mix_ctx.original_question,
        user_role="ANALYST",
        status="PARTIAL",
        analysis_context=mix_ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in mix_ctx.requirements],
        artifacts=[art_sc],
    )
    comp_p = await nodes_mod.completion_node(p_state)
    out_p = await nodes_mod.presentation_node({**p_state, **comp_p})
    assert out_p["status"] == "PARTIAL"
    assert "NARRATIVE_NUMERIC_MISMATCH" in {f["code"] for f in out_p["verification"]["findings"]}
    assert "888.00" not in out_p["insight"]

    # 4. Irreparable claim when 0 verified facts exist -> UNRESOLVED_NARRATIVE_MISMATCH fails completion
    no_fact_pkg = ResponsePackage(
        session_id="s_r05_z",
        status="COMPLETED",
        direct_answer="Doanh thu đạt 777.00 USD.",
        detailed_insight=[],
    )
    bad_pkg_z, bad_ver_z = validate_and_reconcile_narrative(
        no_fact_pkg,
        AnalysisVerification(),
        sc_ctx,
        artifacts=[],
    )
    assert "UNRESOLVED_NARRATIVE_MISMATCH" in {f.code for f in bad_ver_z.findings}
    st_z, rt_z, _ = evaluate_completion(analysis_context=sc_ctx, verification=bad_ver_z, finalize_next_checks=True)
    assert st_z == "PARTIAL" and rt_z == "partial"
    assert "777.00" not in bad_pkg_z.direct_answer

@pytest.mark.asyncio
async def test_codex_g4_r2_04_narrative_metric_period_sign_and_unit_binding_via_presentation_node(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Catch metric swap, negative sign on positive KPI, % unit on currency, and period swap in narrative."""
    from unittest.mock import AsyncMock

    from src.agents.analytics import nodes as nodes_mod
    from src.models.state import AnalyticsState

    ctx = _resolve_scope(
        "Doanh thu thuần và tổng thuế tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue"), MetricDraft(metric_ref="total_tax")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert ctx is not None

    art = QueryArtifact(
        task_id="task_1",
        sql=(
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue, "
            "SUM(l.l_extendedprice * (1 - l.l_discount) * l.l_tax) AS total_tax "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
        ),
        status="SUCCESS",
        columns=["net_revenue", "total_tax"],
        data=[{"net_revenue": "100.0000", "total_tax": "20.0000"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"net_revenue": {"type": "decimal"}, "total_tax": {"type": "decimal"}},
    )

    monkeypatch.setattr(ResponseSynthesizer, "__init__", lambda self, *_a, **_kw: None)
    monkeypatch.setattr(nodes_mod, "checkpoint_session_analytics_progress", lambda *_a, **_kw: None)
    for bad_answer in (
        "Doanh thu thuần đạt 20.00 USD; tổng thuế là 100.00 USD.",
        "Doanh thu thuần tháng 1/1995 đạt -100.00 USD.",
        "Doanh thu thuần tháng 1/1995 đạt 100.00%.",
        "Doanh thu thuần tháng 2/1995 đạt 100.00 USD.",
    ):
        monkeypatch.setattr(
            ResponseSynthesizer,
            "synthesize",
            AsyncMock(
                return_value=ResponsePackage(
                    session_id="s_r2_04",
                    status="COMPLETED",
                    direct_answer=bad_answer,
                    detailed_insight=[],
                )
            ),
        )
        st_in = AnalyticsState(
            session_id="s_r2_04",
            turn_id="t_r2_04",
            question=ctx.original_question,
            user_role="ANALYST",
            status="COMPLETED",
            analysis_context=ctx.model_dump(mode="json"),
            requirements=[r.model_dump(mode="json") for r in ctx.requirements],
            artifacts=[art],
        )
        comp = await nodes_mod.completion_node(st_in)
        out = await nodes_mod.presentation_node({**st_in, **comp})
        fcodes = {f["code"] for f in out["verification"]["findings"]}
        assert "NARRATIVE_NUMERIC_MISMATCH" in fcodes
        assert bad_answer not in out["insight"]

@pytest.mark.asyncio
async def test_codex_g4_r2_05_next_checks_validated_before_final_gate_and_completion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Validate model next_checks before final gate and reject fabricated ROI/budget numbers."""
    from src.agents.analytics import nodes as nodes_mod
    from src.models.state import AnalyticsState

    ctx = _resolve_scope(
        "Doanh thu thuần và tổng thuế tháng 1/1995, nêu hướng kiểm tra tiếp theo.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue"), MetricDraft(metric_ref="total_tax")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
            objectives=[ObjectiveDraft(kind="next_checks", description="Nêu hướng kiểm tra tiếp theo")],
        ),
    ).context
    assert ctx is not None

    art = QueryArtifact(
        task_id="task_1",
        sql=(
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue, "
            "SUM(l.l_extendedprice * (1 - l.l_discount) * l.l_tax) AS total_tax "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
        ),
        status="SUCCESS",
        columns=["net_revenue", "total_tax"],
        data=[{"net_revenue": "100.0000", "total_tax": "20.0000"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"net_revenue": {"type": "decimal"}, "total_tax": {"type": "decimal"}},
    )

    class _FakeSynthWithBadNextChecks:
        def __init__(self) -> None:
            self._last_fact_refs = []
            self._last_next_checks = [
                "Phân bổ thêm 999.00 USD sẽ giúp tăng doanh thu 25%.",
                "ROI dự kiến là 50%.",
            ]

        async def synthesize(self, **_kwargs) -> ResponsePackage:
            return ResponsePackage(
                session_id="s_r2_05",
                status="COMPLETED",
                direct_answer="Doanh thu thuần tháng 1/1995 đạt 100.00 USD; tổng thuế là 20.00 USD.",
                detailed_insight=[],
            )

        def _create_fallback_package(self, question, artifacts, session_id, error_reason=""):
            return ResponsePackage(session_id=session_id, status="FAILED", direct_answer=error_reason)

    monkeypatch.setattr(nodes_mod, "ResponseSynthesizer", _FakeSynthWithBadNextChecks)
    monkeypatch.setattr(nodes_mod, "checkpoint_session_analytics_progress", lambda *_a, **_kw: None)
    st_in = AnalyticsState(
        session_id="s_r2_05",
        turn_id="t_r2_05",
        question=ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in ctx.requirements],
        artifacts=[art],
    )
    comp = await nodes_mod.completion_node(st_in)
    out = await nodes_mod.presentation_node({**st_in, **comp})
    ver_out = out["verification"]
    assert "NARRATIVE_NUMERIC_MISMATCH" in {f["code"] for f in ver_out["findings"]}
    joined_checks = " ".join(ver_out["next_checks"])
    assert "999" not in joined_checks and "25%" not in joined_checks and "50%" not in joined_checks
    assert "999" not in out["insight"] and "50%" not in out["insight"]
    assert len(ver_out["next_checks"]) >= 2

    # Unstripped fabricated next_checks reaching evaluate_completion directly must fail closed to PARTIAL
    ver_post, _, _ = await verify_post_execution([art], analysis_context=ctx)
    ver_post.next_checks = ["Phân bổ thêm 999.00 USD sẽ giúp tăng doanh thu 25%.", "ROI dự kiến là 50%."]
    st_bad_nc, rt_bad_nc, ver_bad_nc = evaluate_completion(
        analysis_context=ctx, verification=ver_post, artifacts=[art], finalize_next_checks=True
    )
    assert st_bad_nc == "PARTIAL" and rt_bad_nc == "partial"
    nc_verdict = next(rv for rv in ver_bad_nc.requirement_verdicts if rv.kind == "next_checks")
    assert nc_verdict.verdict == "contradicted"

@pytest.mark.asyncio
async def test_codex_g4_r3_04_narrative_absent_metric_no_fallback_and_percent_measure_binding(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Forbid absent metric fallback to another fact's number and forbid pct_change grounding late_delivery_rate."""
    from unittest.mock import AsyncMock

    from src.agents.analytics import nodes as nodes_mod
    from src.models.state import AnalyticsState

    rev_ctx = _resolve_scope(
        "Doanh thu thuần tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert rev_ctx is not None
    art_rev = QueryArtifact(
        task_id="task_1",
        sql=(
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
        ),
        status="SUCCESS",
        columns=["net_revenue"],
        data=[{"net_revenue": "100.0000"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"net_revenue": {"type": "decimal"}},
    )

    monkeypatch.setattr(ResponseSynthesizer, "__init__", lambda self, *_a, **_kw: None)
    monkeypatch.setattr(nodes_mod, "checkpoint_session_analytics_progress", lambda *_a, **_kw: None)

    for fabricated_claim in (
        "Doanh thu thuần đạt 100.00 USD; tổng thuế là 100.00 USD.",
        "Lợi nhuận gộp là 100.00 USD.",
    ):
        monkeypatch.setattr(
            ResponseSynthesizer,
            "synthesize",
            AsyncMock(
                return_value=ResponsePackage(
                    session_id="s_r3_04",
                    status="COMPLETED",
                    direct_answer=fabricated_claim,
                    detailed_insight=[],
                )
            ),
        )
        st_in = AnalyticsState(
            session_id="s_r3_04",
            turn_id="t_r3_04",
            question=rev_ctx.original_question,
            user_role="ANALYST",
            status="COMPLETED",
            analysis_context=rev_ctx.model_dump(mode="json"),
            requirements=[r.model_dump(mode="json") for r in rev_ctx.requirements],
            artifacts=[art_rev],
        )
        comp = await nodes_mod.completion_node(st_in)
        out = await nodes_mod.presentation_node({**st_in, **comp})
        assert "NARRATIVE_NUMERIC_MISMATCH" in {f["code"] for f in out["verification"]["findings"]}
        assert fabricated_claim not in out["insight"]

    # Comparison revenue turn has pct_change=+100%; claiming "Tỷ lệ giao trễ đạt 100.00%" must fail binding
    cmp_ctx = _resolve_scope(
        "So sánh doanh thu thuần tháng 2/1995 với tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-02-01", end_exclusive="1995-03-01", grain="month"),
            baseline=BaselineDraft(kind="explicit", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert cmp_ctx is not None
    art_cmp = QueryArtifact(
        task_id="task_1",
        sql=(
            "SELECT "
            "SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
            "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS jan_net_revenue, "
            "SUM(CASE WHEN o.o_orderdate >= DATE '1995-02-01' AND o.o_orderdate < DATE '1995-03-01' "
            "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS feb_net_revenue "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey"
        ),
        status="SUCCESS",
        columns=["jan_net_revenue", "feb_net_revenue"],
        data=[{"jan_net_revenue": "100.0000", "feb_net_revenue": "200.0000"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"jan_net_revenue": {"type": "decimal"}, "feb_net_revenue": {"type": "decimal"}},
    )
    monkeypatch.setattr(
        ResponseSynthesizer,
        "synthesize",
        AsyncMock(
            return_value=ResponsePackage(
                session_id="s_r3_04_pct",
                status="COMPLETED",
                direct_answer="Tỷ lệ giao trễ đạt 100.00%.",
                detailed_insight=[],
            )
        ),
    )
    st_pct = AnalyticsState(
        session_id="s_r3_04_pct",
        turn_id="t_r3_04_pct",
        question=cmp_ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=cmp_ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in cmp_ctx.requirements],
        artifacts=[art_cmp],
    )
    comp_pct = await nodes_mod.completion_node(st_pct)
    assert any(
        f["metric_or_measure"] == "pct_change" and f["canonical_value"] == "100.0000"
        for f in comp_pct["verification"]["facts"]
    )
    out_pct = await nodes_mod.presentation_node({**st_pct, **comp_pct})
    assert "NARRATIVE_NUMERIC_MISMATCH" in {f["code"] for f in out_pct["verification"]["findings"]}
    assert "Tỷ lệ giao trễ" not in out_pct["insight"]

    # Control: when both net_revenue & total_tax facts exist, multi-metric sentence passes cleanly
    both_ctx = _resolve_scope(
        "Doanh thu thuần và tổng thuế tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue"), MetricDraft(metric_ref="total_tax")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
        ),
    ).context
    assert both_ctx is not None
    art_both = QueryArtifact(
        task_id="task_1",
        sql=(
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue, "
            "SUM(l.l_extendedprice * (1 - l.l_discount) * l.l_tax) AS total_tax "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01'"
        ),
        status="SUCCESS",
        columns=["net_revenue", "total_tax"],
        data=[{"net_revenue": "100.0000", "total_tax": "20.0000"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"net_revenue": {"type": "decimal"}, "total_tax": {"type": "decimal"}},
    )
    monkeypatch.setattr(
        ResponseSynthesizer,
        "synthesize",
        AsyncMock(
            return_value=ResponsePackage(
                session_id="s_r3_04_ok",
                status="COMPLETED",
                direct_answer="Doanh thu thuần đạt 100.00 USD; tổng thuế là 20.00 USD.",
                detailed_insight=[],
            )
        ),
    )
    st_both = AnalyticsState(
        session_id="s_r3_04_ok",
        turn_id="t_r3_04_ok",
        question=both_ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=both_ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in both_ctx.requirements],
        artifacts=[art_both],
    )
    comp_b = await nodes_mod.completion_node(st_both)
    out_b = await nodes_mod.presentation_node({**st_both, **comp_b})
    assert out_b["status"] == "COMPLETED"
    assert out_b["verification"]["findings"] == []

@pytest.mark.asyncio
async def test_codex_g4_r3_05_narrative_trend_direction_and_comparison_order_reconciled_with_signed_delta(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Catch reversed trend claims ('giảm 100' when delta=+100, reversed period order, zero delta) in narrative."""
    from unittest.mock import AsyncMock

    from src.agents.analytics import nodes as nodes_mod
    from src.models.state import AnalyticsState

    cmp_ctx = _resolve_scope(
        "So sánh doanh thu thuần tháng 2/1995 với tháng 1/1995 theo phân khúc khách hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-02-01", end_exclusive="1995-03-01", grain="month"),
            baseline=BaselineDraft(kind="explicit", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
            dimensions=["customer_segment"],
        ),
    ).context
    assert cmp_ctx is not None

    def _make_cmp_artifact(jan_val: str, feb_val: str) -> QueryArtifact:
        return QueryArtifact(
            task_id="task_1",
            sql=(
                "SELECT c.c_mktsegment AS segment, "
                "SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
                "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS jan_net_revenue, "
                "SUM(CASE WHEN o.o_orderdate >= DATE '1995-02-01' AND o.o_orderdate < DATE '1995-03-01' "
                "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS feb_net_revenue "
                "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                "JOIN customer c ON o.o_custkey = c.c_custkey GROUP BY c.c_mktsegment"
            ),
            status="SUCCESS",
            columns=["segment", "jan_net_revenue", "feb_net_revenue"],
            data=[{"segment": "AUTOMOBILE", "jan_net_revenue": jan_val, "feb_net_revenue": feb_val}],
            row_count=1,
            data_schema_version=1,
            data_encoding="typed-v1",
            column_types={"segment": {"type": "string"}, "jan_net_revenue": {"type": "decimal"}, "feb_net_revenue": {"type": "decimal"}},
        )

    monkeypatch.setattr(ResponseSynthesizer, "__init__", lambda self, *_a, **_kw: None)
    monkeypatch.setattr(nodes_mod, "checkpoint_session_analytics_progress", lambda *_a, **_kw: None)

    art_up = _make_cmp_artifact("100.0000", "200.0000")
    for bad_trend in (
        "Doanh thu thuần tháng 2/1995 giảm 100.00 USD so với tháng 1/1995.",
        "Doanh thu thuần tháng 1/1995 tăng 100.00 USD so với tháng 2/1995.",
    ):
        monkeypatch.setattr(
            ResponseSynthesizer,
            "synthesize",
            AsyncMock(
                return_value=ResponsePackage(
                    session_id="s_r3_05",
                    status="COMPLETED",
                    direct_answer=bad_trend,
                    detailed_insight=[],
                )
            ),
        )
        st_in = AnalyticsState(
            session_id="s_r3_05",
            turn_id="t_r3_05",
            question=cmp_ctx.original_question,
            user_role="ANALYST",
            status="COMPLETED",
            analysis_context=cmp_ctx.model_dump(mode="json"),
            requirements=[r.model_dump(mode="json") for r in cmp_ctx.requirements],
            artifacts=[art_up],
        )
        comp = await nodes_mod.completion_node(st_in)
        assert comp["status"] == "COMPLETED"
        out = await nodes_mod.presentation_node({**st_in, **comp})
        assert "NARRATIVE_NUMERIC_MISMATCH" in {f["code"] for f in out["verification"]["findings"]}
        assert bad_trend not in out["insight"]

    # Valid direction + matching comparison order passes cleanly
    monkeypatch.setattr(
        ResponseSynthesizer,
        "synthesize",
        AsyncMock(
            return_value=ResponsePackage(
                session_id="s_r3_05_ok",
                status="COMPLETED",
                direct_answer=(
                    "Doanh thu thuần tháng 2/1995 đạt 200.00 USD so với tháng 1/1995 đạt 100.00 USD, "
                    "tăng 100.00 USD (+100.00%)."
                ),
                detailed_insight=[],
            )
        ),
    )
    st_ok = AnalyticsState(
        session_id="s_r3_05_ok",
        turn_id="t_r3_05_ok",
        question=cmp_ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=cmp_ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in cmp_ctx.requirements],
        artifacts=[art_up],
    )
    comp_ok = await nodes_mod.completion_node(st_ok)
    assert comp_ok["status"] == "COMPLETED"
    out_ok = await nodes_mod.presentation_node({**st_ok, **comp_ok})
    assert out_ok["status"] == "COMPLETED"
    assert out_ok["verification"]["findings"] == []

    # Negative delta with false "tăng" & Zero delta with false "tăng"/"giảm"
    for art_case, bad_dir in (
        (_make_cmp_artifact("200.0000", "100.0000"), "Doanh thu thuần tháng 2/1995 tăng 100.00 USD so với tháng 1/1995."),
        (_make_cmp_artifact("100.0000", "100.0000"), "Doanh thu thuần tháng 2/1995 tăng so với tháng 1/1995."),
    ):
        monkeypatch.setattr(
            ResponseSynthesizer,
            "synthesize",
            AsyncMock(
                return_value=ResponsePackage(
                    session_id="s_r3_05_neg",
                    status="COMPLETED",
                    direct_answer=bad_dir,
                    detailed_insight=[],
                )
            ),
        )
        st_neg = AnalyticsState(
            session_id="s_r3_05_neg",
            turn_id="t_r3_05_neg",
            question=cmp_ctx.original_question,
            user_role="ANALYST",
            status="COMPLETED",
            analysis_context=cmp_ctx.model_dump(mode="json"),
            requirements=[r.model_dump(mode="json") for r in cmp_ctx.requirements],
            artifacts=[art_case],
        )
        comp_n = await nodes_mod.completion_node(st_neg)
        assert comp_n["status"] == "COMPLETED"
        out_n = await nodes_mod.presentation_node({**st_neg, **comp_n})
        assert "NARRATIVE_NUMERIC_MISMATCH" in {f["code"] for f in out_n["verification"]["findings"]}
        assert bad_dir not in out_n["insight"]

@pytest.mark.asyncio
async def test_codex_g4_r4_03_multi_entity_rank_claims_bound_per_claim_and_ties(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Bind each rank claim individually so swapped multi-entity sentences and bogus ties fail NARRATIVE_RANK_MISMATCH."""
    from unittest.mock import AsyncMock

    from src.agents.analytics import nodes as nodes_mod
    from src.models.state import AnalyticsState

    top2_ctx = _resolve_scope(
        "Top 2 phân khúc khách hàng theo doanh thu thuần năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["customer_segment"],
            sort=SortDraft(by="net_revenue", direction="desc"),
            top_n=2,
        ),
    ).context
    assert top2_ctx is not None

    sql_top2 = (
        "SELECT c.c_mktsegment AS segment, SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
        "GROUP BY c.c_mktsegment ORDER BY net_revenue DESC LIMIT 2"
    )
    art_top2 = QueryArtifact(
        task_id="task_1",
        sql=sql_top2,
        status="SUCCESS",
        columns=["segment", "net_revenue"],
        data=[
            {"segment": "AUTOMOBILE", "net_revenue": "200.0000"},
            {"segment": "BUILDING", "net_revenue": "100.0000"},
        ],
        row_count=2,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"segment": {"type": "string"}, "net_revenue": {"type": "decimal"}},
    )

    monkeypatch.setattr(ResponseSynthesizer, "__init__", lambda self, *_a, **_kw: None)
    monkeypatch.setattr(nodes_mod, "checkpoint_session_analytics_progress", lambda *_a, **_kw: None)

    # 1. Exact Codex R4-03 swapped multi-entity sentence & conjunction variants must emit NARRATIVE_RANK_MISMATCH
    for bad_rank_ans in (
        "Doanh thu thuần: BUILDING cao nhất với 100.00 USD; AUTOMOBILE đứng thứ hai với 200.00 USD.",
        "AUTOMOBILE đạt 200.00 USD và đứng thứ hai còn BUILDING đứng đầu với 100.00 USD.",
        "Hạng 1 là BUILDING (100.00 USD), hạng 2 là AUTOMOBILE (200.00 USD).",
        "Doanh thu thuần: BUILDING thấp nhất? Không, BUILDING cao nhất với 100.00 USD.",
    ):
        monkeypatch.setattr(
            ResponseSynthesizer,
            "synthesize",
            AsyncMock(
                return_value=ResponsePackage(
                    session_id="s_r4_03",
                    status="COMPLETED",
                    direct_answer=bad_rank_ans,
                    detailed_insight=[],
                )
            ),
        )
        st_in = AnalyticsState(
            session_id="s_r4_03",
            turn_id="t_r4_03",
            question=top2_ctx.original_question,
            user_role="ANALYST",
            status="COMPLETED",
            analysis_context=top2_ctx.model_dump(mode="json"),
            requirements=[r.model_dump(mode="json") for r in top2_ctx.requirements],
            artifacts=[art_top2],
        )
        comp = await nodes_mod.completion_node(st_in)
        assert comp["status"] == "COMPLETED"
        out = await nodes_mod.presentation_node({**st_in, **comp})
        assert "NARRATIVE_RANK_MISMATCH" in {f["code"] for f in out["verification"]["findings"]}
        assert bad_rank_ans not in out["insight"]

    # Also catch swapped detailed_insight bullet even when direct_answer is correct
    monkeypatch.setattr(
        ResponseSynthesizer,
        "synthesize",
        AsyncMock(
            return_value=ResponsePackage(
                session_id="s_r4_03_ins",
                status="COMPLETED",
                direct_answer="Doanh thu thuần: AUTOMOBILE cao nhất với 200.00 USD; BUILDING đứng thứ hai với 100.00 USD.",
                detailed_insight=["BUILDING cao nhất với 100.00 USD; AUTOMOBILE đứng thứ hai với 200.00 USD."],
            )
        ),
    )
    st_ins = AnalyticsState(
        session_id="s_r4_03_ins",
        turn_id="t_r4_03_ins",
        question=top2_ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=top2_ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in top2_ctx.requirements],
        artifacts=[art_top2],
    )
    comp_ins = await nodes_mod.completion_node(st_ins)
    out_ins = await nodes_mod.presentation_node({**st_ins, **comp_ins})
    assert "NARRATIVE_RANK_MISMATCH" in {f["code"] for f in out_ins["verification"]["findings"]}
    assert "BUILDING cao nhất" not in out_ins["insight"]

    # 2. Valid control passes COMPLETED with zero findings
    monkeypatch.setattr(
        ResponseSynthesizer,
        "synthesize",
        AsyncMock(
            return_value=ResponsePackage(
                session_id="s_r4_03_ok",
                status="COMPLETED",
                direct_answer="Doanh thu thuần: AUTOMOBILE cao nhất với 200.00 USD; BUILDING đứng thứ hai với 100.00 USD.",
                detailed_insight=[],
            )
        ),
    )
    st_ok = AnalyticsState(
        session_id="s_r4_03_ok",
        turn_id="t_r4_03_ok",
        question=top2_ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=top2_ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in top2_ctx.requirements],
        artifacts=[art_top2],
    )
    comp_ok = await nodes_mod.completion_node(st_ok)
    out_ok = await nodes_mod.presentation_node({**st_ok, **comp_ok})
    assert out_ok["status"] == "COMPLETED"
    assert out_ok["verification"]["findings"] == []

    # 3. Tied rank=1 scenario: coordinated true tie passes, mismatched entity or nonexistent rank=2 fails
    top3_ctx = _resolve_scope(
        "Top 3 phân khúc khách hàng theo doanh thu thuần năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["customer_segment"],
            sort=SortDraft(by="net_revenue", direction="desc"),
            top_n=3,
        ),
    ).context
    assert top3_ctx is not None
    art_tie = QueryArtifact(
        task_id="task_1",
        sql=sql_top2.replace("LIMIT 2", "LIMIT 3"),
        status="SUCCESS",
        columns=["segment", "net_revenue"],
        data=[
            {"segment": "AUTOMOBILE", "net_revenue": "200.0000"},
            {"segment": "BUILDING", "net_revenue": "200.0000"},
            {"segment": "HOUSEHOLD", "net_revenue": "100.0000"},
        ],
        row_count=3,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"segment": {"type": "string"}, "net_revenue": {"type": "decimal"}},
    )
    for tie_ans, should_pass in (
        ("Doanh thu thuần: AUTOMOBILE và BUILDING đồng hạng nhất với 200.00 USD; HOUSEHOLD đứng thứ ba với 100.00 USD.", True),
        ("AUTOMOBILE và HOUSEHOLD đồng hạng nhất với 200.00 USD.", False),
        ("HOUSEHOLD đứng thứ hai với 100.00 USD.", False),
    ):
        monkeypatch.setattr(
            ResponseSynthesizer,
            "synthesize",
            AsyncMock(
                return_value=ResponsePackage(
                    session_id="s_r4_03_tie",
                    status="COMPLETED",
                    direct_answer=tie_ans,
                    detailed_insight=[],
                )
            ),
        )
        st_t = AnalyticsState(
            session_id="s_r4_03_tie",
            turn_id="t_r4_03_tie",
            question=top3_ctx.original_question,
            user_role="ANALYST",
            status="COMPLETED",
            analysis_context=top3_ctx.model_dump(mode="json"),
            requirements=[r.model_dump(mode="json") for r in top3_ctx.requirements],
            artifacts=[art_tie],
        )
        comp_t = await nodes_mod.completion_node(st_t)
        out_t = await nodes_mod.presentation_node({**st_t, **comp_t})
        fcodes = {f["code"] for f in out_t["verification"]["findings"]}
        if should_pass:
            assert fcodes == set() and out_t["status"] == "COMPLETED"
        else:
            assert "NARRATIVE_RANK_MISMATCH" in fcodes
            assert tie_ans not in out_t["insight"]

@pytest.mark.asyncio
async def test_codex_g4_r4_04_ungrounded_measures_and_causal_projections_cannot_borrow_matching_fact_numbers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Reject ROI/budget/causal/ungrounded claims even when numeric tokens coincidentally equal valid fact values."""
    from unittest.mock import AsyncMock

    from src.agents.analytics import nodes as nodes_mod
    from src.models.state import AnalyticsState

    cmp_ctx = _resolve_scope(
        "So sánh doanh thu thuần tháng 2/1995 với tháng 1/1995 theo phân khúc khách hàng trước quyết định phân bổ ngân sách, nêu hướng kiểm tra tiếp theo.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-02-01", end_exclusive="1995-03-01", grain="month"),
            baseline=BaselineDraft(kind="explicit", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
            dimensions=["customer_segment"],
            objectives=[ObjectiveDraft(kind="next_checks", description="Nêu hướng kiểm tra tiếp theo")],
        ),
    ).context
    assert cmp_ctx is not None

    art_cmp = QueryArtifact(
        task_id="task_1",
        sql=(
            "SELECT c.c_mktsegment AS segment, "
            "SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
            "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS jan_net_revenue, "
            "SUM(CASE WHEN o.o_orderdate >= DATE '1995-02-01' AND o.o_orderdate < DATE '1995-03-01' "
            "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS feb_net_revenue "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN customer c ON o.o_custkey = c.c_custkey GROUP BY c.c_mktsegment"
        ),
        status="SUCCESS",
        columns=["segment", "jan_net_revenue", "feb_net_revenue"],
        data=[{"segment": "AUTOMOBILE", "jan_net_revenue": "100.0000", "feb_net_revenue": "200.0000"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"segment": {"type": "string"}, "jan_net_revenue": {"type": "decimal"}, "feb_net_revenue": {"type": "decimal"}},
    )
    good_answer = "Doanh thu thuần tháng 2/1995 đạt 200.00 USD so với tháng 1/1995 đạt 100.00 USD, tăng 100.00 USD (+100.00%)."

    monkeypatch.setattr(nodes_mod, "checkpoint_session_analytics_progress", lambda *_a, **_kw: None)

    # 1. Exact Codex R4-04 repro: _last_next_checks uses matching values 100.00% and 100.00 USD -> must strip & flag!
    class _FakeSynthCodexR404:
        def __init__(self, *_a, **_kw) -> None:
            self._last_fact_refs = []
            self._last_next_checks = [
                "ROI dự kiến đạt 100.00%.",
                "Bổ sung 100.00 USD ngân sách sẽ tạo thêm 100.00 USD doanh thu.",
            ]

        async def synthesize(self, **_kwargs) -> ResponsePackage:
            return ResponsePackage(
                session_id="s_r4_04",
                status="COMPLETED",
                direct_answer=good_answer,
                detailed_insight=[],
            )

        def _create_fallback_package(self, question, artifacts, session_id, error_reason=""):
            return ResponsePackage(session_id=session_id, status="FAILED", direct_answer=error_reason)

    monkeypatch.setattr(nodes_mod, "ResponseSynthesizer", _FakeSynthCodexR404)
    st_nc = AnalyticsState(
        session_id="s_r4_04",
        turn_id="t_r4_04",
        question=cmp_ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=cmp_ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in cmp_ctx.requirements],
        artifacts=[art_cmp],
    )
    comp_nc = await nodes_mod.completion_node(st_nc)
    assert comp_nc["status"] == "COMPLETED"
    out_nc = await nodes_mod.presentation_node({**st_nc, **comp_nc})
    ver_nc = out_nc["verification"]
    assert "NARRATIVE_NUMERIC_MISMATCH" in {f["code"] for f in ver_nc["findings"]}
    joined_nc = " ".join(ver_nc["next_checks"])
    assert "ROI" not in joined_nc or "không có dữ liệu" in joined_nc.lower()
    assert "100.00%" not in joined_nc and "ngân sách sẽ tạo thêm" not in joined_nc
    assert "ROI dự kiến" not in out_nc["insight"] and "Bổ sung 100.00 USD" not in out_nc["insight"]

    # Unstripped claims reaching evaluate_completion directly must fail closed to contradicted / PARTIAL
    ver_direct, _, _ = await verify_post_execution([art_cmp], analysis_context=cmp_ctx)
    ver_direct.next_checks = [
        "ROI dự kiến đạt 100.00%.",
        "Bổ sung 100.00 USD ngân sách sẽ tạo thêm 100.00 USD doanh thu.",
    ]
    st_dir, rt_dir, ver_dir = evaluate_completion(
        analysis_context=cmp_ctx, verification=ver_direct, artifacts=[art_cmp], finalize_next_checks=True
    )
    assert st_dir == "PARTIAL" and rt_dir == "partial"
    assert next(rv for rv in ver_dir.requirement_verdicts if rv.kind == "next_checks").verdict == "contradicted"

    # 2. General non-ROI ungrounded measures/acronyms/projections borrowing 100.00 / 200.00 -> caught even in prose
    monkeypatch.setattr(nodes_mod, "ResponseSynthesizer", ResponseSynthesizer)
    monkeypatch.setattr(ResponseSynthesizer, "__init__", lambda self, *_a, **_kw: None)
    for bad_ungrounded in (
        "Biên EBITDA đạt 100.00%.",
        "Tỷ lệ chuyển đổi của AUTOMOBILE tháng 2/1995 đạt 100.00%.",
        "Chi phí marketing tháng 1/1995 là 100.00 USD.",
        "Chỉ tiêu doanh thu tháng 2/1995 là 200.00 USD.",
        "CTR của AUTOMOBILE tháng 2/1995 đạt 100.00%.",
    ):
        monkeypatch.setattr(
            ResponseSynthesizer,
            "synthesize",
            AsyncMock(
                return_value=ResponsePackage(
                    session_id="s_r4_04_u",
                    status="COMPLETED",
                    direct_answer=bad_ungrounded,
                    detailed_insight=[],
                )
            ),
        )
        st_u = AnalyticsState(
            session_id="s_r4_04_u",
            turn_id="t_r4_04_u",
            question=cmp_ctx.original_question,
            user_role="ANALYST",
            status="COMPLETED",
            analysis_context=cmp_ctx.model_dump(mode="json"),
            requirements=[r.model_dump(mode="json") for r in cmp_ctx.requirements],
            artifacts=[art_cmp],
        )
        comp_u = await nodes_mod.completion_node(st_u)
        out_u = await nodes_mod.presentation_node({**st_u, **comp_u})
        assert "NARRATIVE_NUMERIC_MISMATCH" in {f["code"] for f in out_u["verification"]["findings"]}
        assert bad_ungrounded not in out_u["insight"]

    # 3. Valid control with grounded numbers and qualitative next checks (even without explicit next_checks wording) passes cleanly
    monkeypatch.setattr(
        ResponseSynthesizer,
        "synthesize",
        AsyncMock(
            return_value=ResponsePackage(
                session_id="s_r4_04_ok",
                status="COMPLETED",
                direct_answer=good_answer,
                detailed_insight=[
                    "Phân khúc AUTOMOBILE đóng góp tăng 100.00 USD (+100.00%) so với tháng 1/1995.",
                ],
            )
        ),
    )
    st_ok = AnalyticsState(
        session_id="s_r4_04_ok",
        turn_id="t_r4_04_ok",
        question=cmp_ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=cmp_ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in cmp_ctx.requirements],
        artifacts=[art_cmp],
    )
    comp_ok = await nodes_mod.completion_node(st_ok)
    out_ok = await nodes_mod.presentation_node({**st_ok, **comp_ok})
    assert out_ok["status"] == "COMPLETED"
    assert out_ok["verification"]["findings"] == []

@pytest.mark.asyncio
async def test_codex_g4_r5_02_rank_claims_require_bound_entity_selector_before_or_after_marker(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Reject rank claims naming any entity absent from ranked facts regardless of position or numeric tokens."""
    from unittest.mock import AsyncMock

    from src.agents.analytics import nodes as nodes_mod
    from src.models.state import AnalyticsState

    top2_ctx = _resolve_scope(
        "Top 2 phân khúc khách hàng theo doanh thu thuần năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["customer_segment"],
            sort=SortDraft(by="net_revenue", direction="desc"),
            top_n=2,
        ),
    ).context
    assert top2_ctx is not None

    sql_top2 = (
        "SELECT c.c_mktsegment AS segment, SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
        "GROUP BY c.c_mktsegment ORDER BY net_revenue DESC LIMIT 2"
    )
    art_top2 = QueryArtifact(
        task_id="task_1",
        sql=sql_top2,
        status="SUCCESS",
        columns=["segment", "net_revenue"],
        data=[
            {"segment": "AUTOMOBILE", "net_revenue": "200.0000"},
            {"segment": "BUILDING", "net_revenue": "100.0000"},
        ],
        row_count=2,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"segment": {"type": "string"}, "net_revenue": {"type": "decimal"}},
    )

    monkeypatch.setattr(ResponseSynthesizer, "__init__", lambda self, *_a, **_kw: None)
    monkeypatch.setattr(nodes_mod, "checkpoint_session_analytics_progress", lambda *_a, **_kw: None)

    # 1. Exact Codex R5-02 repros (before/after marker, with/without numbers, catalog/custom unknown entity)
    for bad_rank_ans in (
        "Doanh thu thuần: FURNITURE cao nhất với 200.00 USD.",
        "Doanh thu thuần: FURNITURE cao nhất.",
        "Doanh thu thuần cao nhất là FURNITURE với 200.00 USD.",
        "Cao nhất thuộc về FURNITURE.",
        "Đứng đầu: Furniture.",
        "Alice cao nhất.",
        "Phân khúc Enterprise dẫn đầu với 200.00 USD.",
        "Hạng 1 là ZZZ.",
        "AUTOMOBILE đồng hạng nhất với 200.00 USD.",
    ):
        monkeypatch.setattr(
            ResponseSynthesizer,
            "synthesize",
            AsyncMock(
                return_value=ResponsePackage(
                    session_id="s_r5_02",
                    status="COMPLETED",
                    direct_answer=bad_rank_ans,
                    detailed_insight=[],
                )
            ),
        )
        st_in = AnalyticsState(
            session_id="s_r5_02",
            turn_id="t_r5_02",
            question=top2_ctx.original_question,
            user_role="ANALYST",
            status="COMPLETED",
            analysis_context=top2_ctx.model_dump(mode="json"),
            requirements=[r.model_dump(mode="json") for r in top2_ctx.requirements],
            artifacts=[art_top2],
        )
        comp = await nodes_mod.completion_node(st_in)
        assert comp["status"] == "COMPLETED"
        out = await nodes_mod.presentation_node({**st_in, **comp})
        assert "NARRATIVE_RANK_MISMATCH" in {f["code"] for f in out["verification"]["findings"]}, bad_rank_ans
        assert bad_rank_ans not in out["insight"]

    # 2. Absent entity in detailed_insight without numeric token must be stripped while keeping valid direct_answer
    good_ans = "Doanh thu thuần: AUTOMOBILE cao nhất với 200.00 USD; BUILDING đứng thứ hai với 100.00 USD."
    monkeypatch.setattr(
        ResponseSynthesizer,
        "synthesize",
        AsyncMock(
            return_value=ResponsePackage(
                session_id="s_r5_02_ins",
                status="COMPLETED",
                direct_answer=good_ans,
                detailed_insight=["FURNITURE cao nhất."],
            )
        ),
    )
    st_ins = AnalyticsState(
        session_id="s_r5_02_ins",
        turn_id="t_r5_02_ins",
        question=top2_ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=top2_ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in top2_ctx.requirements],
        artifacts=[art_top2],
    )
    comp_ins = await nodes_mod.completion_node(st_ins)
    out_ins = await nodes_mod.presentation_node({**st_ins, **comp_ins})
    assert "NARRATIVE_RANK_MISMATCH" in {f["code"] for f in out_ins["verification"]["findings"]}
    assert "FURNITURE cao nhất" not in out_ins["insight"]
    assert good_ans in out_ins["insight"]

    # 3. Absent entity borrowing matching number even WITHOUT rank marker must fail NARRATIVE_NUMERIC_MISMATCH
    borrow_ans = "Doanh thu thuần của FURNITURE đạt 200.00 USD."
    monkeypatch.setattr(
        ResponseSynthesizer,
        "synthesize",
        AsyncMock(
            return_value=ResponsePackage(
                session_id="s_r5_02_bor",
                status="COMPLETED",
                direct_answer=borrow_ans,
                detailed_insight=[],
            )
        ),
    )
    st_bor = AnalyticsState(
        session_id="s_r5_02_bor",
        turn_id="t_r5_02_bor",
        question=top2_ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=top2_ctx.model_dump(mode="json"),
        requirements=[r.model_dump(mode="json") for r in top2_ctx.requirements],
        artifacts=[art_top2],
    )
    comp_bor = await nodes_mod.completion_node(st_bor)
    out_bor = await nodes_mod.presentation_node({**st_bor, **comp_bor})
    assert "NARRATIVE_NUMERIC_MISMATCH" in {f["code"] for f in out_bor["verification"]["findings"]}
    assert borrow_ans not in out_bor["insight"]

    # 4. Tied rank scenario: real tie passes, bogus tie with absent entity FURNITURE fails
    top3_ctx = _resolve_scope(
        "Top 3 phân khúc khách hàng theo doanh thu thuần năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            dimensions=["customer_segment"],
            sort=SortDraft(by="net_revenue", direction="desc"),
            top_n=3,
        ),
    ).context
    assert top3_ctx is not None
    art_tie = QueryArtifact(
        task_id="task_1",
        sql=sql_top2.replace("LIMIT 2", "LIMIT 3"),
        status="SUCCESS",
        columns=["segment", "net_revenue"],
        data=[
            {"segment": "AUTOMOBILE", "net_revenue": "200.0000"},
            {"segment": "BUILDING", "net_revenue": "200.0000"},
            {"segment": "HOUSEHOLD", "net_revenue": "100.0000"},
        ],
        row_count=3,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"segment": {"type": "string"}, "net_revenue": {"type": "decimal"}},
    )
    for tie_ans, should_pass in (
        ("Doanh thu thuần: AUTOMOBILE và BUILDING đồng hạng nhất với 200.00 USD; HOUSEHOLD đứng thứ ba với 100.00 USD.", True),
        ("AUTOMOBILE và FURNITURE đồng hạng nhất với 200.00 USD.", False),
        ("AUTOMOBILE và Alice đồng hạng nhất với 200.00 USD.", False),
    ):
        monkeypatch.setattr(
            ResponseSynthesizer,
            "synthesize",
            AsyncMock(
                return_value=ResponsePackage(
                    session_id="s_r5_02_tie",
                    status="COMPLETED",
                    direct_answer=tie_ans,
                    detailed_insight=[],
                )
            ),
        )
        st_t = AnalyticsState(
            session_id="s_r5_02_tie",
            turn_id="t_r5_02_tie",
            question=top3_ctx.original_question,
            user_role="ANALYST",
            status="COMPLETED",
            analysis_context=top3_ctx.model_dump(mode="json"),
            requirements=[r.model_dump(mode="json") for r in top3_ctx.requirements],
            artifacts=[art_tie],
        )
        comp_t = await nodes_mod.completion_node(st_t)
        out_t = await nodes_mod.presentation_node({**st_t, **comp_t})
        fcodes = {f["code"] for f in out_t["verification"]["findings"]}
        if should_pass:
            assert fcodes == set() and out_t["status"] == "COMPLETED"
        else:
            assert "NARRATIVE_RANK_MISMATCH" in fcodes
            assert tie_ans not in out_t["insight"]

    # 5. Controls: valid multi-entity, valid scope-filtered ASIA locative context, and valid anonymous summary pass cleanly
    from src.models.analysis import ResolvedFilter

    asia_ctx = top2_ctx.model_copy(
        update={
            "original_question": "Top 2 phân khúc khách hàng theo doanh thu thuần năm 1995 tại khu vực ASIA",
            "filters": [ResolvedFilter(column="r_name", operator="eq", value="ASIA", values=["ASIA"])],
        }
    )
    sql_asia = (
        "SELECT c.c_mktsegment AS segment, SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
        "JOIN customer c ON o.o_custkey = c.c_custkey "
        "JOIN nation n ON c.c_nationkey = n.n_nationkey "
        "JOIN region r ON n.n_regionkey = r.r_regionkey "
        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1996-01-01' "
        "AND r.r_name = 'ASIA' GROUP BY c.c_mktsegment ORDER BY net_revenue DESC LIMIT 2"
    )
    art_asia = art_top2.model_copy(update={"sql": sql_asia})
    for ctrl_ctx, ctrl_art, ctrl_ans in (
        (top2_ctx, art_top2, good_ans),
        (top2_ctx, art_top2, "Doanh thu thuần cao nhất đạt 200.00 USD."),
        (asia_ctx, art_asia, "Tại khu vực ASIA, AUTOMOBILE có doanh thu thuần cao nhất với 200.00 USD."),
    ):
        monkeypatch.setattr(
            ResponseSynthesizer,
            "synthesize",
            AsyncMock(
                return_value=ResponsePackage(
                    session_id="s_r5_02_ok",
                    status="COMPLETED",
                    direct_answer=ctrl_ans,
                    detailed_insight=[],
                )
            ),
        )
        st_ok = AnalyticsState(
            session_id="s_r5_02_ok",
            turn_id="t_r5_02_ok",
            question=ctrl_ctx.original_question,
            user_role="ANALYST",
            status="COMPLETED",
            analysis_context=ctrl_ctx.model_dump(mode="json"),
            requirements=[r.model_dump(mode="json") for r in ctrl_ctx.requirements],
            artifacts=[ctrl_art],
        )
        comp_ok = await nodes_mod.completion_node(st_ok)
        out_ok = await nodes_mod.presentation_node({**st_ok, **comp_ok})
        assert out_ok["status"] == "COMPLETED"
        assert out_ok["verification"]["findings"] == []

def test_outer_join_date_identity_with_real_artifact() -> None:
    from decimal import Decimal

    import duckdb

    conn = duckdb.connect(":memory:")
    conn.execute(
        "CREATE VIEW lineitem AS SELECT * FROM (VALUES "
        "(1, 1, 'R', DATE '1992-08-02'), (2, 1, 'N', DATE '1992-08-03')) "
        "v(l_orderkey, l_linenumber, l_returnflag, l_receiptdate)"
    )
    conn.execute("CREATE VIEW orders AS SELECT 1 AS o_orderkey")
    ctx = _resolve_scope(
        "Tỷ lệ hàng hoàn trả tháng 8/1992 theo ngày nhận",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="returned_line_rate")],
            period=PeriodDraft(kind="range", start="1992-08-01", end_exclusive="1992-09-01", grain="month"),
            date_role="receipt_date",
        ),
    ).context
    assert ctx is not None
    for extra in ("", " AND cargo.l_receiptdate = cargo.l_receiptdate"):
        num = f"COUNT(*) FILTER (WHERE cargo.l_returnflag = 'R'{extra})"
        sql = (
            f"SELECT {num} AS returned_lines, COUNT(cargo.l_orderkey) AS total_lines, "
            f"{num} * 100.0 / NULLIF(COUNT(cargo.l_orderkey), 0) AS returned_rate_pct "
            "FROM lineitem cargo LEFT JOIN orders sale ON cargo.l_orderkey = sale.o_orderkey "
            "WHERE cargo.l_receiptdate >= DATE '1992-08-01' AND cargo.l_receiptdate < DATE '1992-09-01'"
        )
        budget = create_query_budget(session_id="outer_date", turn_id=str(uuid.uuid4()), owner_user_id="user")
        attempt = _complete_budget_attempt(budget, task_id="rate", plan_id=None, sql=sql)
        art = _run_duckdb_artifact(conn, sql, task_id="rate", attempt_id=attempt.attempt_id)
        verification, _, _ = verify_post_execution_sync(
            [art], analysis_context=ctx, query_budget=budget, require_attempt_lineage=True
        )
        status, _, verification = evaluate_completion(
            analysis_context=ctx, verification=verification, artifacts=[art], finalize_next_checks=True
        )
        facts = [f for f in verification.facts if f.metric_or_measure == "returned_line_rate" and f.verdict == "verified"]
        assert status == "COMPLETED" and len(facts) == 1
        assert Decimal(facts[0].canonical_value or "0") == Decimal("50.0000")
    conn.close()
