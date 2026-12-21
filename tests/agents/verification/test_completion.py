"""Gate 4 completion regressions."""

from __future__ import annotations

from tests.agents.verification._support import *


@pytest.mark.asyncio
async def test_shared_completion_missing_source_no_data_resume_and_projection() -> None:
    # Mixed revenue + sales target -> revenue runs, completion MUST stay PARTIAL
    mixed_res = _resolve_scope(
        "Doanh thu thuần tháng 4/1995 đạt bao nhiêu so với chỉ tiêu doanh số?",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue"), MetricDraft(metric_ref="sales_target")],
            period=PeriodDraft(kind="range", start="1995-04-01", end_exclusive="1995-05-01", grain="month"),
        ),
    )
    assert mixed_res.status == "resolved" and mixed_res.context is not None
    assert "sales_target" in mixed_res.context.missing_sources
    art_rev = QueryArtifact(
        task_id="task_1",
        sql="SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey WHERE o.o_orderdate >= DATE '1995-04-01' AND o.o_orderdate < DATE '1995-05-01'",
        status="SUCCESS",
        columns=["net_revenue"],
        data=[{"net_revenue": "255384350.4015"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"net_revenue": {"type": "decimal"}},
    )
    ver_mix, _, _ = await verify_post_execution([art_rev], analysis_context=mixed_res.context)
    st_mix, rt_mix, ver_mix = evaluate_completion(
        analysis_context=mixed_res.context,
        verification=ver_mix,
        artifacts=[art_rev],
        finalize_next_checks=True,
    )
    assert st_mix == "PARTIAL" and rt_mix == "partial"

    # All-missing-source -> unavailable(missing_source) -> PARTIAL / insufficient_data
    pure_miss = _resolve_scope(
        "Hiệu quả các chiến dịch khuyến mãi trong quý 2/1995 ra sao?",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="promotion_impact")],
            period=PeriodDraft(kind="range", start="1995-04-01", end_exclusive="1995-07-01", grain="quarter"),
        ),
    )
    assert pure_miss.status == "unavailable" and pure_miss.unavailable_reason == "missing_source"

    # Valid filter returning 0 rows -> COMPLETED / answer (no_data_valid)
    rev_res = _resolve_scope(
        "Doanh thu thuần tháng 4/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-04-01", end_exclusive="1995-05-01", grain="month"),
        ),
    )
    assert rev_res.context is not None
    empty_art = art_rev.model_copy(update={"data": [], "row_count": 0})
    ver_nd, _, _ = await verify_post_execution([empty_art], analysis_context=rev_res.context)
    st_nd, rt_nd, _ = evaluate_completion(analysis_context=rev_res.context, verification=ver_nd, artifacts=[empty_art])
    assert st_nd == "COMPLETED" and rt_nd == "answer" and ver_nd.no_data_valid

    # Approval turn_response runs verification + completion and attaches response_type & verification
    pending = PendingApproval(
        approval_id=str(uuid.uuid4()),
        session_id="s_app",
        turn_id=str(uuid.uuid4()),
        task_id="task_1",
        plan_id="plan_app",
        sql=art_rev.sql,
        user_context=UserContext(user_id="u_app", session_id="s_app", role=UserRole.ADMIN),
        snapshot={
            "snapshot_version": 1,
            "question": "Doanh thu thuần tháng 4/1995",
            "original_question": "Doanh thu thuần tháng 4/1995",
            "analysis_context": rev_res.context.model_dump(mode="json"),
            "requirements": [r.model_dump(mode="json") for r in rev_res.context.requirements],
            "plan": AnalysisPlan(
                plan_id="plan_app",
                goal="Doanh thu",
                tasks=[AnalysisTask(task_id="task_1", plan_id="plan_app", description="Doanh thu", status="COMPLETED", query_artifact=art_rev)],
            ).model_dump(mode="json"),
            "artifacts": [art_rev.model_dump(mode="json")],
        },
        execution_result={"approved": True, "status": "SUCCESS", "artifact": art_rev.model_dump(mode="json")},
    )
    tr_resp = turn_response(pending, "COMPLETED", "Hoàn tất.")
    assert tr_resp.response_type == "answer"
    assert tr_resp.verification is not None and tr_resp.verification["schema_version"] == 1

    # Assembler + RBAC downgrade projection strips verification & response_type
    assembled = assemble_query_response(
        {"status": "COMPLETED", "response_type": "answer", "verification": tr_resp.verification, "sql": "SELECT c_phone FROM customer", "data": [{"c_phone": "123"}]},
        "PII query",
        "s_app",
        10.0,
    )
    analyst = UserContext(user_id="u_a", session_id="s_app", role=UserRole.ANALYST)
    projected, restricted = project_stored_payload_for_user(
        assembled.model_dump(mode="json"), analyst, sender="assistant"
    )
    assert restricted is True
    assert projected is not None and projected["verification"] is None
    assert projected["response_type"] == "blocked"

@pytest.mark.asyncio
async def test_codex_g4_r10_02_final_completion_removes_stale_partial_warning(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.agents.analytics import nodes as nodes_mod
    from src.models.state import AnalyticsState

    ctx = _resolve_scope(
        "Doanh thu thuần tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range",
                start="1995-01-01",
                end_exclusive="1995-02-01",
                grain="month",
            ),
        ),
    ).context
    assert ctx is not None
    art = QueryArtifact(
        task_id="task_1",
        sql=(
            "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "WHERE o.o_orderdate >= DATE '1995-01-01' "
            "AND o.o_orderdate < DATE '1995-02-01'"
        ),
        status="SUCCESS",
        columns=["net_revenue"],
        data=[{"net_revenue": "100.0000"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"net_revenue": {"type": "decimal"}},
    )
    stale_notice = "Kết quả một phần. Chưa thể tổng hợp đầy đủ yêu cầu từ các kết quả hiện có."
    package = ResponsePackage(
        session_id="s_r10_02",
        status="PARTIAL",
        direct_answer=f"{stale_notice}\n\nDoanh thu thuần tháng 1/1995 đạt 100.00 USD.",
        detailed_insight=[],
        artifacts=[CalloutArtifact(variant="warning", message=stale_notice)],
    )
    monkeypatch.setattr(ResponseSynthesizer, "__init__", lambda self, *_a, **_kw: None)
    monkeypatch.setattr(
        ResponseSynthesizer,
        "synthesize",
        AsyncMock(return_value=package),
    )
    monkeypatch.setattr(nodes_mod, "checkpoint_session_analytics_progress", lambda *_a, **_kw: None)
    state = AnalyticsState(
        session_id="s_r10_02",
        turn_id="t_r10_02",
        question=ctx.original_question,
        user_role="ANALYST",
        status="COMPLETED",
        analysis_context=ctx.model_dump(mode="json"),
        requirements=[requirement.model_dump(mode="json") for requirement in ctx.requirements],
        artifacts=[art],
    )

    completion = await nodes_mod.completion_node(state)
    out = await nodes_mod.presentation_node({**state, **completion})

    assert out["status"] == "COMPLETED"
    assert out["response_type"] == "answer"
    assert "Kết quả một phần" not in out["insight"]
    assert not any(
        isinstance(item, CalloutArtifact)
        and item.variant == "warning"
        and item.message.startswith("Kết quả một phần")
        for item in out["response_package"].artifacts
    )

