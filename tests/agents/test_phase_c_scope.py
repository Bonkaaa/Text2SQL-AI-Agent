"""Phase C deterministic scope, clarification, and authorization regressions."""

from datetime import date
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from src.agents.analytics.intent import (
    build_default_resolver_catalog,
    resolve_analysis_intent,
)
from src.agents.preflight_gatekeeper import _sanitize_llm_intent_draft
from src.agents.supervisor import _process_preflight_and_resolve_scope
from src.api.analysis_context import (
    ConversationScopeState,
    PendingClarificationState,
    ScopeHeadCandidate,
    resolve_turn_scope,
)
from src.models.analysis import (
    AnalysisIntentDraft,
    BaselineDraft,
    MetricDraft,
    PeriodDraft,
    SourceIdentity,
)
from src.models.artifacts import PreflightDecision, PreflightDecisionType
from src.models.rbac import UserContext, UserRole

REFERENCE = date(1996, 4, 1)
CATALOG = build_default_resolver_catalog()
IDENTITY = SourceIdentity(
    source_kind="duckdb",
    source_id="fixture",
    snapshot_fingerprint="fixture-v1",
    connector_generation=1,
    is_trusted=True,
)
USER = UserContext(
    user_id="test", session_id="test", role=UserRole.ANALYST, turn_id="turn"
)


def draft_metric(metric: str, **kwargs: Any) -> AnalysisIntentDraft:
    return AnalysisIntentDraft(metrics=[MetricDraft(metric_ref=metric)], **kwargs)


def scope(
    question: str,
    draft: AnalysisIntentDraft,
    state: ConversationScopeState | None = None,
) -> Any:
    return resolve_turn_scope(
        question=question,
        draft=draft,
        scope_state=state or ConversationScopeState(),
        user_context=USER,
        source_identity=IDENTITY,
        business_reference_date=REFERENCE,
        catalog=CATALOG,
    )


def sanitize(question: str, draft: AnalysisIntentDraft) -> AnalysisIntentDraft:
    return _sanitize_llm_intent_draft(
        draft,
        question=question,
        source_turn_ids=None,
        eligible_heads_summary=None,
        explicit_reference_summary=None,
        pending_clarification_summary=None,
    )


@pytest.mark.parametrize(
    "question",
    [
        "Đếm tất cả đơn hàng",
        "Tổng số đơn hàng không giới hạn số dòng",
        "Số đơn hàng theo từng năm",
        "Số đơn hàng toàn bộ khách hàng",
    ],
)
def test_unbounded_aggregate_does_not_invent_period(question: str) -> None:
    proposed = draft_metric(
        "order_count",
        period=PeriodDraft(kind="all_available"),
        missing_user_inputs=["period"],
    )
    cleaned = sanitize(question, proposed)
    assert cleaned.period is None
    result = scope(question, cleaned)
    assert result.status == "ready"
    assert result.context.period.kind == "all_available"
    assert result.context.field_provenance["period"] == "derived"
    assert result.context.provenance_sources["period"] == "policy:all_available_v1"
    assert any(a.field == "period" for a in result.context.assumptions)
    if "từng năm" in question:
        assert result.context.time_grain == "year"
        assert result.context.date_role == "order_date"
        assert any(
            r.objective_kind == "time_series" for r in result.context.requirements
        )


def test_time_filter_grain_and_reference_clock_are_independent() -> None:
    draft = draft_metric(
        "order_count",
        period=PeriodDraft(kind="relative", relative_unit="month", relative_offset=-1),
    )
    result = scope("Số đơn hàng tháng trước", draft)
    assert result.status == "ready"
    assert result.context.period.start == date(1996, 3, 1)
    assert result.context.period.end_exclusive == date(1996, 4, 1)
    assert result.context.time_grain is None
    assert result.context.date_role == "order_date"
    grouped = scope("Số đơn hàng theo từng năm", draft_metric("order_count"))
    assert grouped.context.period.kind == "all_available"
    assert grouped.context.time_grain == "year"
    assert grouped.context.date_role == "order_date"
    assert (
        grouped.context.context_hash
        != scope("Số đơn hàng", draft_metric("order_count")).context.context_hash
    )


@pytest.mark.parametrize(
    "question",
    [
        "Số đơn hàng gần đây",
        "Số đơn hàng năm 1995",
        "So sánh số đơn hàng với kỳ trước",
    ],
)
def test_unresolved_time_is_not_widened(question: str) -> None:
    assert (
        scope(question, draft_metric("order_count")).status == "clarification_required"
    )


@pytest.mark.parametrize(
    "question",
    [
        "Số đơn hàng trong 30 ngày qua",
        "Số đơn hàng không giới hạn theo 30 ngày qua",
        "Số đơn hàng tuần này",
        "Số đơn hàng tuần trước",
        "Số đơn hàng trong hai tháng gần nhất",
        "Order count for the past 30 days",
    ],
)
def test_unresolved_windows_never_default_to_all_data(question: str) -> None:
    for period in (None, PeriodDraft(kind="all_available")):
        result = scope(question, draft_metric("order_count", period=period))
        assert result.status == "clarification_required"
        assert "period" in result.missing_fields


def test_negated_grouping_and_clear_time_grain() -> None:
    result = scope(
        "Tổng số đơn hàng, không nhóm theo từng năm", draft_metric("order_count")
    )
    assert result.status == "ready" and result.context.time_grain is None
    assert not any(r.objective_kind == "time_series" for r in result.context.requirements)
    replacement = scope(
        "Không nhóm theo từng năm mà theo từng tháng", draft_metric("order_count")
    )
    assert replacement.context.time_grain == "month"
    cleared = resolve_analysis_intent(
        "Bỏ nhóm theo năm, lấy tổng số đơn hàng",
        draft_metric("order_count", clear_fields=["time_grain"]),
        catalog=CATALOG,
    )
    assert cleared.status == "resolved"
    conflict = resolve_analysis_intent(
        "Số đơn hàng theo từng năm",
        draft_metric("order_count", time_grain="year", clear_fields=["time_grain"]),
        catalog=CATALOG,
    )
    assert conflict.status == "invalid_draft"
    assert conflict.conflicting_fields == ["time_grain"]


def test_snapshot_cannot_be_used_as_history() -> None:
    snapshot = scope("Giá trị tồn kho hiện tại", draft_metric("inventory_value"))
    assert snapshot.status == "ready" and snapshot.context.date_role == "snapshot"
    historical = scope("Giá trị tồn kho theo từng năm", draft_metric("inventory_value"))
    assert historical.status == "unavailable"
    assert historical.unavailable_reason == "missing_source"


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ("Khu vực của khách hàng", "customer_region"),
        ("Khu vực của nhà cung cấp", "supplier_region"),
    ],
)
def test_region_role_clarification_then_both_choices(reply: str, expected: str) -> None:
    question = "Doanh thu theo từng khu vực"
    base = draft_metric(
        "net_revenue", dimensions=["customer_region"], missing_user_inputs=["period"]
    )
    first = scope(question, base)
    assert first.status == "clarification_required"
    assert first.missing_fields == ["region_role"]
    assert len(first.suggested_options) == 2
    pending = PendingClarificationState(
        turn_id="p",
        original_question=question,
        clarification_question=first.clarification_question,
        draft=base,
        missing_fields=first.missing_fields,
    )
    state = ConversationScopeState(
        pending_clarification=pending, has_any_prior_turns=True
    )
    resolved = scope(reply, AnalysisIntentDraft(), state)
    assert resolved.status == "ready"
    assert expected in resolved.context.dimensions


def test_missing_kpi_and_independent_topic_do_not_inherit_pending() -> None:
    base = draft_metric("net_revenue")
    first = scope(
        "Tháng trước nhóm khách hàng nào đang làm tốt nhất",
        base.model_copy(
            update={
                "period": PeriodDraft(
                    kind="relative", relative_unit="month", relative_offset=-1
                )
            }
        ),
    )
    assert first.status == "clarification_required" and first.missing_fields == [
        "metrics"
    ]
    pending = PendingClarificationState(
        turn_id="p",
        original_question="Nhóm khách hàng nào đang làm tốt nhất",
        clarification_question=first.clarification_question,
        draft=base,
        missing_fields=["metrics"],
    )
    state = ConversationScopeState(
        pending_clarification=pending, has_any_prior_turns=True
    )
    fresh = scope("Đếm số đơn hàng", draft_metric("order_count"), state)
    assert (
        fresh.status == "ready" and fresh.context.metrics[0].metric_id == "order_count"
    )


def test_previous_period_requires_focal_and_resolves_from_fixed_date() -> None:
    base = draft_metric("net_revenue", baseline=BaselineDraft(kind="previous_period"))
    assert scope("So với kỳ trước", base).status == "clarification_required"
    period = PeriodDraft(kind="relative", relative_unit="month", relative_offset=-1)
    result = scope(
        "So tháng trước với tháng liền trước",
        base.model_copy(update={"period": period}),
    )
    assert result.status == "ready"
    assert result.context.baseline.start == date(1996, 2, 1)


def test_supervisor_ignores_stale_period_question_and_audits_rbac() -> None:
    def run(question: str, draft: AnalysisIntentDraft) -> Any:
        decision = PreflightDecision(
            decision=PreflightDecisionType.CLARIFICATION_REQUIRED,
            is_safe=True,
            needs_clarification=True,
            clarification_question="Which year?",
            intent_draft=draft,
            tier="tier2_llm",
        )
        return _process_preflight_and_resolve_scope(
            question=question,
            preflight=decision,
            active_user_context=USER,
            active_session_id="test",
            active_tracer=MagicMock(),
            scope_state=ConversationScopeState(),
            requested_reference_turn_id=None,
            business_reference_date=REFERENCE,
            analytics_timezone="UTC",
            conversation_history=[],
            conversation_history_truncated=False,
            clarification_context=None,
            clarification_turn_id=None,
        )

    with (
        patch(
            "src.agents.supervisor._safe_current_source_identity", return_value=IDENTITY
        ),
        patch("src.utils.audit_logger.log_audit_event") as audit,
    ):
        stopped, bound = run(
            "Đếm số đơn hàng",
            draft_metric("order_count", missing_user_inputs=["period"]),
        )
        assert (
            stopped is None
            and bound["analysis_context"]["period"]["kind"] == "all_available"
        )
        blocked, _ = run(
            "Cho tôi số điện thoại khách hàng",
            AnalysisIntentDraft(
                metrics=[MetricDraft(expression="COUNT(c_phone)", label="count")]
            ),
        )
        assert (
            blocked["status"] == "SECURITY_BLOCKED"
            and blocked["error_code"] == "BLOCKED_RBAC"
        )
        assert audit.call_args.args[0].status == "BLOCKED_RBAC"
        assert audit.call_args.args[0].turn_id == "turn"


@pytest.mark.parametrize(
    ("question", "period"),
    [
        (
            "Doanh thu tháng 2/1995",
            PeriodDraft(
                kind="range",
                start="1995-03-01",
                end_exclusive="1995-04-01",
                grain="month",
            ),
        ),
        (
            "Doanh thu tháng 2/1995",
            PeriodDraft(
                kind="range",
                start="1995-01-01",
                end_exclusive="1996-01-01",
                grain="year",
            ),
        ),
        (
            "Doanh thu tháng 2/1995",
            PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01"),
        ),
        (
            "Doanh thu quý đầu 1995",
            PeriodDraft(
                kind="range",
                start="1995-04-01",
                end_exclusive="1995-07-01",
                grain="quarter",
            ),
        ),
        (
            "Không dùng tháng trước, xem toàn bộ khách hàng",
            PeriodDraft(kind="relative", relative_unit="month", relative_offset=-1),
        ),
        *[
            (
                question,
                PeriodDraft(
                    kind="range",
                    start="1995-01-01",
                    end_exclusive="1996-01-01",
                    grain="year",
                ),
            )
            for question in (
                "Doanh thu trước 1995",
                "Doanh thu sau 1995",
                "Revenue before 1995",
            )
        ],
    ],
)
def test_preflight_rejects_ungrounded_period(
    question: str, period: PeriodDraft
) -> None:
    assert sanitize(question, draft_metric("net_revenue", period=period)).period is None


@pytest.mark.parametrize(
    ("question", "start", "end", "grain"),
    [
        ("Doanh thu tháng 2/1995", "1995-02-01", "1995-03-01", "month"),
        ("Doanh thu quý đầu 1995", "1995-01-01", "1995-04-01", "quarter"),
        ("Doanh thu theo từng tháng năm 1995", "1995-01-01", "1996-01-01", "year"),
        ("Doanh thu ngày 1995-02-03", "1995-02-03", "1995-02-04", None),
        (
            "Doanh thu từ ngày 1995-01-01 đến ngày 1995-03-31",
            "1995-01-01",
            "1995-04-01",
            None,
        ),
        ("Doanh thu từ năm 1994 đến năm 1995", "1994-01-01", "1996-01-01", "year"),
    ],
)
def test_calendar_window_is_grounded_independently(
    question: str, start: str, end: str, grain: Any
) -> None:
    period = PeriodDraft(kind="range", start=start, end_exclusive=end, grain=grain)
    assert (
        sanitize(question, draft_metric("net_revenue", period=period)).period == period
    )


@pytest.mark.asyncio
async def test_resolved_series_grain_reaches_verification() -> None:
    from src.agents.analytics.verification import (
        evaluate_completion,
        verify_post_execution,
    )
    from src.agents.analytics.verification_core.period_mapping import (
        calendar_group_column,
    )
    from src.models.artifacts import QueryArtifact

    resolved = scope("Số đơn hàng theo từng năm", draft_metric("order_count"))
    ctx = resolved.context
    assert (
        ctx
        and ctx.period
        and ctx.period.kind == "all_available"
        and ctx.time_grain == "year"
    )
    sql = "SELECT DATE_TRUNC('year', o_orderdate) AS bucket, COUNT(DISTINCT o_orderkey) AS order_count FROM orders GROUP BY 1"
    assert calendar_group_column(sql, ctx) == "bucket"
    assert calendar_group_column(sql.replace("'year'", "'month'"), ctx) is None
    art = QueryArtifact(
        task_id="t",
        status="SUCCESS",
        sql=sql,
        columns=["bucket", "order_count"],
        data=[{"bucket": "1995-01-01", "order_count": 2}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"order_count": {"type": "integer"}},
    )
    verified, _, _ = await verify_post_execution([art], analysis_context=ctx)
    _, _, completed = evaluate_completion(
        analysis_context=ctx, verification=verified, artifacts=[art]
    )
    verdicts = [v for v in completed.requirement_verdicts if v.kind == "time_series"]
    assert verdicts and verdicts[0].verdict == "satisfied", (
        verified.facts,
        verified.findings,
    )


def test_filter_grain_and_series_grain_are_independent() -> None:
    from src.agents.analytics.verification_core.period_mapping import (
        calendar_group_column,
    )

    resolved = scope(
        "Số đơn hàng theo từng năm trong tháng 2/1995",
        draft_metric(
            "order_count",
            period=PeriodDraft(
                kind="range",
                start="1995-02-01",
                end_exclusive="1995-03-01",
                grain="month",
            ),
        ),
    )
    assert resolved.context and resolved.context.time_grain == "year"
    sql = "SELECT DATE_TRUNC('year', o_orderdate) AS bucket, COUNT(*) AS order_count FROM orders GROUP BY 1"
    assert calendar_group_column(sql, resolved.context) == "bucket"
    assert (
        calendar_group_column(sql.replace("'year'", "'month'"), resolved.context)
        is None
    )


def test_region_ambiguity_survives_missing_model_dimension() -> None:
    result = scope("Doanh thu theo từng khu vực", draft_metric("net_revenue"))
    assert result.status == "clarification_required" and result.missing_fields == [
        "region_role"
    ]


@pytest.mark.parametrize(
    ("question", "wrong", "expected"),
    [
        ("Top 5 khách hàng theo doanh thu", "customer_nation", "customer.c_custkey"),
        (
            "Top 5 khách hàng có doanh thu lớn nhất",
            "customer_nation",
            "customer.c_custkey",
        ),
        ("Top 3 linh kiện có số lượng lớn nhất", "part_brand", "part.p_partkey"),
    ],
)
def test_explicit_ranked_entity_does_not_use_unrequested_groups(
    question: str, wrong: str, expected: str | None
) -> None:
    result = scope(
        question,
        draft_metric(
            "net_revenue", dimensions=[wrong], top_n=5 if "5" in question else 3
        ),
    )
    assert result.context
    if expected:
        assert result.context.dimensions == [expected]
    else:
        assert result.context.dimensions == [wrong]


def test_ranked_entity_preserves_rbac_and_ignores_negated_mentions() -> None:
    blocked = scope(
        "Top 5 khách hàng hiển thị c_phone và doanh thu",
        draft_metric("net_revenue", dimensions=["customer.c_phone"], top_n=5),
    )
    assert (
        blocked.status == "blocked_rbac"
        and blocked.unavailable_reason == "access_denied"
    )
    result = scope(
        "Không lấy Top 5 khách hàng, lấy Top 5 đơn hàng",
        draft_metric("order_count", dimensions=["customer_nation"], top_n=5),
    )
    assert result.context and result.context.dimensions == ["orders.o_orderkey"]


def test_filter_followup_retains_inherited_group() -> None:
    base = scope(
        "Doanh thu theo quốc gia khách hàng",
        draft_metric("net_revenue", dimensions=["customer_nation"]),
    )
    assert base.context
    head = ScopeHeadCandidate(
        turn_id="base",
        question="Doanh thu theo quốc gia khách hàng",
        status="COMPLETED",
        analysis_context=base.context,
        resolved_reference_turn_id=None,
        summary_for_llm={},
    )
    result = resolve_turn_scope(
        question="Chỉ lấy ở quốc gia BRAZIL",
        draft=AnalysisIntentDraft(
            scope_action="inherit",
            filters=[{"column": "customer_nation", "value": "BRAZIL"}],
        ),
        scope_state=ConversationScopeState(
            eligible_heads=[head],
            all_reusable_turns={"base": head},
            has_any_prior_turns=True,
        ),
        user_context=USER,
        source_identity=IDENTITY,
        business_reference_date=REFERENCE,
        catalog=CATALOG,
        requested_reference_turn_id="base",
    )
    assert result.context and result.context.dimensions == ["customer_nation"]


@pytest.mark.parametrize("change", ["Đổi sang tháng trước", "Chỉ lấy tháng trước"])
def test_followup_preserves_metric_and_replaces_period(change: str) -> None:
    base = scope(
        "Doanh thu năm 1995",
        draft_metric(
            "net_revenue",
            period=PeriodDraft(
                kind="range",
                start="1995-01-01",
                end_exclusive="1996-01-01",
                grain="year",
            ),
        ),
    )
    assert base.context is not None
    head = ScopeHeadCandidate(
        turn_id="base",
        question="Doanh thu năm 1995",
        status="COMPLETED",
        analysis_context=base.context,
        resolved_reference_turn_id=None,
        summary_for_llm={},
    )
    state = ConversationScopeState(
        eligible_heads=[head],
        all_reusable_turns={"base": head},
        has_any_prior_turns=True,
    )
    result = resolve_turn_scope(
        question=change,
        draft=AnalysisIntentDraft(
            scope_action="inherit",
            period=PeriodDraft(
                kind="relative", relative_unit="month", relative_offset=-1
            ),
        ),
        scope_state=state,
        user_context=USER,
        source_identity=IDENTITY,
        business_reference_date=REFERENCE,
        catalog=CATALOG,
        requested_reference_turn_id="base",
    )
    assert result.status == "ready"
    assert result.context.metrics[0].metric_id == "net_revenue"
    assert result.context.period.start == date(1996, 3, 1)
    assert result.context.reference_turn_id == "base"


@pytest.mark.parametrize(
    "question",
    [
        "So với kỳ trước",
        "So sánh với kỳ trước",
        "So sánh doanh thu với kỳ trước",
        "Compare with the previous period",
        "Compare to the previous period",
        "Compare revenue with the previous period",
    ],
)
def test_comparison_only_followup_keeps_focal_period(question: str) -> None:
    base = scope(
        "Doanh thu tháng 3 năm 1996",
        draft_metric("net_revenue", period=PeriodDraft(
            kind="range", start="1996-03-01", end_exclusive="1996-04-01", grain="month"
        )),
    )
    head = ScopeHeadCandidate(
        turn_id="base", question="Doanh thu tháng 3 năm 1996", status="COMPLETED",
        analysis_context=base.context, resolved_reference_turn_id=None, summary_for_llm={},
    )
    state = ConversationScopeState(
        eligible_heads=[head], all_reusable_turns={"base": head}, has_any_prior_turns=True
    )
    draft = AnalysisIntentDraft(scope_action="inherit", baseline=BaselineDraft(kind="previous_period"))
    result = resolve_turn_scope(
        question=question, draft=draft, scope_state=state, user_context=USER,
        source_identity=IDENTITY, business_reference_date=REFERENCE, catalog=CATALOG,
        requested_reference_turn_id="base",
    )
    assert result.status == "ready"
    assert result.context.period.start == date(1996, 3, 1)
    assert result.context.baseline.start == date(1996, 2, 1)
    unresolved = resolve_turn_scope(
        question="So sánh doanh thu trong 30 ngày qua với kỳ trước", draft=draft,
        scope_state=state, user_context=USER, source_identity=IDENTITY,
        business_reference_date=REFERENCE, catalog=CATALOG, requested_reference_turn_id="base",
    )
    assert unresolved.status == "clarification_required"
