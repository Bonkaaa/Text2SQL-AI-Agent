"""Phase D regression cases using synthetic scope and data only."""

from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.agents.analytics.intent import (
    build_default_resolver_catalog,
    resolve_analysis_intent,
)
from src.agents.analytics.planner import _compile_plan_from_draft
from src.agents.analytics.query_budget import sha256_sql
from src.agents.analytics.response_synthesizer import (
    ResponseSynthesizer,
    _restrict_verification,
)
from src.agents.analytics.verification import (
    verify_post_execution_sync,
    verify_sql_pre_execution,
)
from src.agents.analytics.verification_core.narrative import _reconcile_series_trend
from src.agents.supervisor import run_supervisor
from src.models.analysis import (
    AnalysisContext,
    AnalysisIntentDraft,
    AnalysisVerification,
    ArtifactCoverageLineage,
    BaselineDraft,
    FilterDraft,
    MetricDraft,
    ObjectiveDraft,
    PeriodDraft,
    PlanDraft,
    PlanTaskDraft,
    ResolvedMetricRef,
    ResolvedPeriod,
    ResolvedSampleFloor,
    ResolvedSort,
    SortDraft,
    VerifiedFact,
)
from src.models.artifacts import (
    ArtifactSpec,
    InputPreflightEvaluation,
    QueryArtifact,
    SafetyCategory,
    SynthesisDecision,
    TableArtifact,
)


def test_kpi_clarification_keeps_safe_question_and_options() -> None:
    model = MagicMock()
    model.with_structured_output.return_value.invoke.return_value = (
        InputPreflightEvaluation(
            is_safe=True,
            safety_category=SafetyCategory.SAFE,
            needs_clarification=True,
            clarification_reason="Thiếu KPI",
            clarification_question="Bạn muốn dùng KPI nào?",
            suggested_options=["Doanh thu", "Số đơn"],
            intent_draft=AnalysisIntentDraft(missing_user_inputs=["metrics"]),
        )
    )
    agent = MagicMock()
    result = run_supervisor(
        "Nhóm khách hàng nào đang làm tốt nhất?", clarification_llm=model, agent=agent
    )
    assert result["status"] == "CLARIFICATION_REQUIRED"
    assert result["clarification_question"] == "Bạn muốn dùng KPI nào?"
    assert result["suggested_options"] == ["Doanh thu", "Số đơn"]
    agent.invoke.assert_not_called()


def test_followup_requests_order_value_decomposition_without_losing_scope() -> None:
    catalog = build_default_resolver_catalog()
    base = resolve_analysis_intent(
        "So doanh thu tháng 6 với tháng trước",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                start="1997-06-01", end_exclusive="1997-07-01", grain="month"
            ),
            baseline=BaselineDraft(kind="previous_period"),
            date_role="order_date",
        ),
        catalog=catalog,
        source_id="fixture",
        source_snapshot="fixture-snapshot",
    )
    assert base.context is not None
    followup = resolve_analysis_intent(
        "Mức thay đổi do số đơn hay giá trị bình quân mỗi đơn?",
        AnalysisIntentDraft(scope_action="inherit"),
        catalog=catalog,
        inherited_context=base.context,
        reference_turn_id="previous",
        source_id="fixture",
        source_snapshot="fixture-snapshot",
    )
    assert followup.status == "resolved" and followup.context is not None
    ctx = followup.context
    assert {m.metric_id for m in ctx.metrics} == {
        "net_revenue",
        "order_count",
        "average_order_value",
    }
    assert ctx.period == base.context.period and ctx.baseline == base.context.baseline
    assert any(r.notes == "order_value_decomposition" for r in ctx.requirements)


def test_unrelated_count_question_does_not_request_value_decomposition() -> None:
    result = resolve_analysis_intent(
        "So doanh thu và số đơn với kỳ trước",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                start="1997-06-01", end_exclusive="1997-07-01", grain="month"
            ),
            baseline=BaselineDraft(kind="previous_period"),
        ),
        catalog=build_default_resolver_catalog(),
    )
    assert result.context is not None
    assert not any(
        r.notes == "order_value_decomposition" for r in result.context.requirements
    )


def test_corrected_count_metric_keeps_its_objective_reference() -> None:
    result = resolve_analysis_intent(
        "Số lượng đơn hàng bị trễ hạn giao (receiptdate > commitdate)?",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            objectives=[
                ObjectiveDraft(
                    kind="metric_value",
                    description="Đếm đơn trễ",
                    metric_refs=["late_delivery_rate"],
                )
            ],
            missing_user_inputs=["period"],
        ),
        catalog=build_default_resolver_catalog(),
    )
    assert result.status == "resolved" and result.context is not None
    assert result.context.metrics[0].metric_id == "late_order_count"
    assert result.context.requirements[0].metric_refs == ["late_order_count"]


@pytest.mark.parametrize(
    "question",
    [
        "Tổng giá trị đơn hàng (total price) là bao nhiêu?",
        "Tổng doanh thu theo năm dùng totalprice?",
        "Top 3 đơn hàng có tổng giá trị lớn nhất?",
    ],
)
def test_explicit_order_header_value_is_not_line_revenue(question: str) -> None:
    result = resolve_analysis_intent(
        question,
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="gross_revenue")],
            sort=SortDraft(by="gross_revenue", direction="desc")
            if question.startswith("Top")
            else None,
        ),
        catalog=build_default_resolver_catalog(),
    )
    assert result.context is not None
    assert result.context.metrics[0].metric_id == "order_total_amount"
    if result.context.sort:
        assert result.context.sort.by == "order_total_amount"


def test_explicit_net_revenue_remains_line_revenue() -> None:
    result = resolve_analysis_intent(
        "Doanh thu thuần từ các dòng hàng là bao nhiêu?",
        AnalysisIntentDraft(metrics=[MetricDraft(metric_ref="net_revenue")]),
        catalog=build_default_resolver_catalog(),
    )
    assert result.context is not None
    assert result.context.metrics[0].metric_id == "net_revenue"


def test_verified_periods_produce_symmetric_order_value_effects() -> None:
    catalog = build_default_resolver_catalog()
    result = resolve_analysis_intent(
        "Doanh thu thay đổi do số đơn hay giá trị bình quân mỗi đơn?",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                start="1997-06-01", end_exclusive="1997-07-01", grain="month"
            ),
            baseline=BaselineDraft(kind="previous_period"),
            date_role="order_date",
        ),
        catalog=catalog,
        source_id="fixture",
        source_snapshot="fixture-snapshot",
    )
    assert result.context is not None
    ctx = result.context
    plan = _compile_plan_from_draft(
        PlanDraft(goal="Phân rã", tasks=[]),
        plan_id="plan_fixture",
        max_tasks=2,
        answerable_reqs=[r.requirement_id for r in ctx.requirements],
        ctx=ctx,
        requirements=ctx.requirements,
    )
    assert len(plan.tasks) == 2
    assert "1997-05-01" in plan.tasks[0].description
    assert "1997-06-01" in plan.tasks[1].description

    def artifact(
        task_id: str, start: str, end: str, revenue: int, count: int
    ) -> QueryArtifact:
        sql = f"""SELECT SUM(l_extendedprice * (1 - l_discount)) AS net_revenue,
          COUNT(DISTINCT l_orderkey) AS order_count,
          SUM(l_extendedprice * (1 - l_discount)) / NULLIF(COUNT(DISTINCT l_orderkey), 0)
            AS average_order_value
          FROM lineitem JOIN orders ON l_orderkey = o_orderkey
          WHERE o_orderdate >= DATE '{start}' AND o_orderdate < DATE '{end}'"""
        return QueryArtifact(
            task_id=task_id,
            sql=sql,
            status="SUCCESS",
            data_encoding="typed-v1",
            columns=["net_revenue", "order_count", "average_order_value"],
            data=[
                {
                    "net_revenue": Decimal(revenue),
                    "order_count": count,
                    "average_order_value": Decimal(revenue) / count,
                }
            ],
            row_count=1,
            column_types={
                "net_revenue": {"type": "DECIMAL"},
                "order_count": {"type": "INTEGER"},
                "average_order_value": {"type": "DECIMAL"},
            },
        )

    artifacts = [
        artifact("task_1", "1997-05-01", "1997-06-01", 100, 2),
        artifact("task_2", "1997-06-01", "1997-07-01", 120, 3),
    ]
    verified, _, _ = verify_post_execution_sync(artifacts, ctx, plan=plan)
    effects = {
        f.entity_key.get("component"): f
        for f in verified.facts
        if f.proof_method == "verified_order_value_decomposition"
    }
    assert effects, (
        [(f.metric_or_measure, f.period_label, f.verdict) for f in verified.facts],
        [(f.code, f.message) for f in verified.findings],
    )
    assert Decimal(effects["order_count"].canonical_value) == 45
    assert Decimal(effects["average_order_value"].canonical_value) == -25
    assert verified.contributions_reconciled is True

    stale = artifacts[1].model_copy(
        update={"invalidation_reason": "fixture invalidation"}
    )
    invalid, _, _ = verify_post_execution_sync([artifacts[0], stale], ctx, plan=plan)
    assert not any(
        f.proof_method == "verified_order_value_decomposition" for f in invalid.facts
    )


def test_delivery_followup_compares_rates_and_late_counts_by_mode() -> None:
    catalog = build_default_resolver_catalog()
    base = resolve_analysis_intent(
        "So tỷ lệ dòng đến trễ theo phương thức vận chuyển",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            dimensions=["ship_mode"],
            period=PeriodDraft(
                start="1997-01-01", end_exclusive="1997-04-01", grain="quarter"
            ),
            date_role="receipt_date",
            top_n=1,
            sort=SortDraft(by="late_delivery_rate", direction="desc"),
        ),
        catalog=catalog,
        source_id="fixture",
        source_snapshot="fixture-snapshot",
    )
    assert base.context is not None
    result = resolve_analysis_intent(
        "So tháng 3 với tháng 2, phương thức nào đóng góp lớn nhất vào biến động số dòng trễ?",
        AnalysisIntentDraft(
            scope_action="inherit",
            period=PeriodDraft(
                start="1997-03-01", end_exclusive="1997-04-01", grain="month"
            ),
            baseline=BaselineDraft(kind="previous_period"),
        ),
        catalog=catalog,
        inherited_context=base.context,
        reference_turn_id="previous",
        source_id="fixture",
        source_snapshot="fixture-snapshot",
    )
    assert result.context is not None
    ctx = result.context
    assert ctx.date_role == "receipt_date" and ctx.dimensions == ["lineitem.l_shipmode"]
    assert ctx.top_n is None and ctx.sort is None
    assert any(r.notes == "late_line_contribution" for r in ctx.requirements)
    plan = _compile_plan_from_draft(
        PlanDraft(goal="So sánh", tasks=[]),
        plan_id="plan_fixture",
        max_tasks=2,
        answerable_reqs=[r.requirement_id for r in ctx.requirements],
        ctx=ctx,
        requirements=ctx.requirements,
    )
    assert len(plan.tasks) == 2

    def artifact(
        task_id: str, start: str, end: str, rows: list[tuple[str, int, int]]
    ) -> QueryArtifact:
        sql = f"""SELECT l_shipmode AS ship_mode, COUNT(*) AS total_lines,
          COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END) AS late_lines,
          COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0)
          AS late_delivery_rate FROM lineitem
          WHERE l_receiptdate >= DATE '{start}' AND l_receiptdate < DATE '{end}' GROUP BY l_shipmode"""
        data = [
            {
                "ship_mode": mode,
                "total_lines": total,
                "late_lines": late,
                "late_delivery_rate": Decimal(late) * 100 / total,
            }
            for mode, total, late in rows
        ]
        return QueryArtifact(
            task_id=task_id,
            sql=sql,
            data=data,
            columns=list(data[0]),
            row_count=len(data),
            data_encoding="typed-v1",
            column_types={
                "total_lines": {"type": "INTEGER"},
                "late_lines": {"type": "INTEGER"},
                "late_delivery_rate": {"type": "DECIMAL", "unit": "percent"},
            },
        )

    artifacts = [
        artifact(
            "task_1", "1997-02-01", "1997-03-01", [("AIR", 100, 10), ("RAIL", 100, 30)]
        ),
        artifact(
            "task_2", "1997-03-01", "1997-04-01", [("AIR", 200, 20), ("RAIL", 100, 20)]
        ),
    ]
    verified, _, _ = verify_post_execution_sync(artifacts, ctx, plan=plan)
    effects = [
        f for f in verified.facts if f.proof_method == "verified_late_line_contribution"
    ]
    assert effects, (
        [
            (
                f.metric_or_measure,
                f.period_label,
                f.verdict,
                f.entity_key,
                f.numerator,
                f.denominator,
            )
            for f in verified.facts
        ],
        [(f.code, f.message) for f in verified.findings],
        [
            (l.artifact_key, l.lineage_valid, l.returned_row_count)
            for l in verified.artifact_lineage
        ],
    )
    assert {
        (f.entity_key.get("name"), Decimal(f.canonical_value)) for f in effects
    } == {("AIR", Decimal(10)), ("RAIL", Decimal(-10))}
    assert not any(f.rank == 1 for f in effects)  # Net late-line change is zero.
    assert verified.contributions_reconciled is True
    rates = {
        f.metric_or_measure: Decimal(f.canonical_value)
        for f in verified.facts
        if f.proof_method == "verified_period_comparison"
        and f.canonical_value is not None
    }
    assert rates["baseline_total"] == 20
    assert abs(rates["total_delta"] + Decimal(20) / 3) < Decimal("1e-20")
    changed = artifact(
        "task_2", "1997-03-01", "1997-04-01", [("AIR", 200, 30), ("RAIL", 100, 20)]
    )
    positive, _, _ = verify_post_execution_sync([artifacts[0], changed], ctx, plan=plan)
    ranks = {
        f.entity_key.get("name"): f.rank
        for f in positive.facts
        if f.proof_method == "verified_late_line_contribution"
    }
    assert ranks == {"AIR": 1, "RAIL": None}
    invalid, _, _ = verify_post_execution_sync(
        [
            artifacts[0],
            artifacts[1].model_copy(update={"invalidation_reason": "fixture"}),
        ],
        ctx,
        plan=plan,
    )
    assert not any(
        f.proof_method == "verified_late_line_contribution" for f in invalid.facts
    )


def _aov_context() -> AnalysisContext:
    return AnalysisContext(
        context_id="ctx_fixture",
        context_hash="fixture",
        original_question="Giá trị trung bình mỗi đơn trên dữ liệu hiện có?",
        metrics=[
            ResolvedMetricRef(
                metric_id="average_order_value", definition_source="catalog"
            )
        ],
        period=ResolvedPeriod(kind="all_available"),
        date_role="order_date",
    )


def test_synthesis_receives_derived_comparisons_before_raw_facts() -> None:
    raw = [
        VerifiedFact(
            fact_id=f"f{i}",
            metric_or_measure="late_delivery_rate",
            canonical_value="10",
            display_value="10%",
            numeric_type="ratio_percent",
            unit="percent",
            task_id="task",
            artifact_key="task:0",
            sql_hash="hash",
        )
        for i in range(30)
    ]
    derived = VerifiedFact(
        fact_id="effect",
        metric_or_measure="group_contribution",
        canonical_value="7",
        display_value="7",
        numeric_type="integer",
        unit="count",
        task_id="task",
        artifact_key="task:0",
        sql_hash="hash",
        proof_method="verified_late_line_contribution",
        derivation_inputs=["f0"],
    )
    synthesizer = ResponseSynthesizer(model=MagicMock())
    context = synthesizer._build_findings_context(
        [], None, AnalysisVerification(facts=[*raw, derived], artifact_lineage=[
            ArtifactCoverageLineage(
                artifact_key="task:0", task_id="task", sql_hash="hash",
                status="SUCCESS", lineage_valid=True,
            )
        ])
    )
    assert "'fact_id': 'effect'" in context


def test_aov_order_grain_cannot_include_a_finer_group() -> None:
    good = """
        WITH per_order AS (
          SELECT l_orderkey, SUM(l_extendedprice * (1 - l_discount)) AS amount
          FROM lineitem GROUP BY l_orderkey
        ) SELECT AVG(amount) AS average_order_value FROM per_order
    """
    bad = """
        WITH per_order AS (
          SELECT l_orderkey, l_suppkey, SUM(l_extendedprice * (1 - l_discount)) AS amount
          FROM lineitem GROUP BY l_orderkey, l_suppkey
        ) SELECT AVG(amount) AS average_order_value FROM per_order
    """
    assert verify_sql_pre_execution(good, _aov_context()).proof_level != "unverifiable"
    result = verify_sql_pre_execution(bad, _aov_context())
    assert result.proof_level != "equivalent_match"


def test_line_revenue_cannot_be_multiplied_by_a_second_lineitem_join() -> None:
    ctx = _aov_context().model_copy(
        update={
            "metrics": [
                ResolvedMetricRef(metric_id="net_revenue", definition_source="catalog")
            ],
        }
    )
    good = """
        SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue
        FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey
        JOIN customer c ON o.o_custkey = c.c_custkey
    """
    bad = """
        SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue
        FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey
        JOIN lineitem other ON other.l_orderkey = o.o_orderkey
    """
    assert verify_sql_pre_execution(good, ctx).is_accepted
    assert not verify_sql_pre_execution(bad, ctx).is_accepted
    hidden = """
        WITH expanded AS (
          SELECT l.l_extendedprice AS price, l.l_discount AS discount
          FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey
          JOIN lineitem other ON other.l_orderkey = o.o_orderkey
        )
        SELECT SUM(price * (1 - discount)) AS net_revenue FROM expanded
    """
    assert not verify_sql_pre_execution(hidden, ctx).is_accepted


@pytest.mark.parametrize(
    ("metric", "good", "bad"),
    [
        (
            "order_total_amount",
            "SELECT SUM(o_totalprice) AS order_total_amount FROM orders",
            "SELECT SUM(DISTINCT o_totalprice) AS order_total_amount FROM orders",
        ),
        (
            "late_order_count",
            """SELECT COUNT(DISTINCT CASE WHEN l_receiptdate > l_commitdate
           THEN l_orderkey END) AS late_order_count FROM lineitem""",
            """SELECT COUNT(CASE WHEN l_receiptdate > l_commitdate
           THEN 1 END) AS late_order_count FROM lineitem""",
        ),
        (
            "line_count",
            "SELECT COUNT(*) AS line_count FROM lineitem",
            "SELECT COUNT(DISTINCT l_orderkey) AS line_count FROM lineitem",
        ),
    ],
)
def test_business_metric_grains(metric: str, good: str, bad: str) -> None:
    ctx = _aov_context().model_copy(
        update={
            "metrics": [
                ResolvedMetricRef(metric_id=metric, definition_source="catalog")
            ],
        }
    )
    assert verify_sql_pre_execution(good, ctx).proof_level in {
        "proven_match",
        "equivalent_match",
    }
    assert not verify_sql_pre_execution(bad, ctx).is_accepted


def test_order_amount_cannot_be_summed_after_joining_lines() -> None:
    ctx = _aov_context().model_copy(
        update={
            "metrics": [
                ResolvedMetricRef(
                    metric_id="order_total_amount", definition_source="catalog"
                )
            ],
        }
    )
    sql = """SELECT SUM(o.o_totalprice) AS order_total_amount FROM orders o
             JOIN lineitem l ON l.l_orderkey = o.o_orderkey"""
    assert not verify_sql_pre_execution(sql, ctx).is_accepted


@pytest.mark.parametrize(
    "source",
    [
        "JOIN (SELECT l_orderkey FROM lineitem) x ON o.o_orderkey = x.l_orderkey",
        "JOIN x ON o.o_orderkey = x.l_orderkey",
    ],
)
def test_order_amount_rejects_unproven_derived_join_grain(source: str) -> None:
    ctx = _aov_context().model_copy(update={"metrics": [
        ResolvedMetricRef(metric_id="order_total_amount", definition_source="catalog")
    ]})
    sql = f"""WITH x AS (SELECT l_orderkey FROM lineitem)
        SELECT SUM(o.o_totalprice) AS order_total_amount FROM orders o {source}"""
    assert not verify_sql_pre_execution(sql, ctx).is_accepted


@pytest.mark.parametrize(
    "source",
    [
        ("LEFT JOIN (SELECT l_orderkey, COUNT(*) AS n FROM lineitem GROUP BY l_orderkey) x "
         "ON o.o_orderkey = x.l_orderkey"),
        "LEFT JOIN x ON o.o_orderkey = x.l_orderkey",
    ],
)
def test_order_amount_accepts_join_to_proven_unique_group(source: str) -> None:
    ctx = _aov_context().model_copy(update={"metrics": [
        ResolvedMetricRef(metric_id="order_total_amount", definition_source="catalog")
    ]})
    sql = f"""WITH x AS (SELECT l_orderkey, COUNT(*) AS n FROM lineitem GROUP BY l_orderkey)
        SELECT SUM(o.o_totalprice) AS order_total_amount FROM orders o {source}"""
    assert verify_sql_pre_execution(sql, ctx).is_accepted


@pytest.mark.parametrize(
    "sql",
    [
        """SELECT SUM(o.o_totalprice) AS order_total_amount FROM orders o
           JOIN (SELECT l_orderkey, l_suppkey FROM lineitem GROUP BY l_orderkey, l_suppkey) x
           ON o.o_orderkey = x.l_orderkey""",
        """WITH x AS (SELECT o_custkey, SUM(o_totalprice) AS amount FROM orders GROUP BY o_custkey)
           SELECT SUM(amount) AS order_total_amount FROM x
           JOIN orders o ON o.o_custkey = x.o_custkey""",
        """SELECT SUM(o.o_totalprice) AS order_total_amount FROM orders o
           JOIN (SELECT DISTINCT l_orderkey, l_suppkey FROM lineitem) x
           ON o.o_orderkey = x.l_orderkey""",
        """SELECT SUM(o.o_totalprice) AS order_total_amount FROM orders o
           JOIN (SELECT l_orderkey FROM lineitem WHERE l_orderkey = 1 GROUP BY l_orderkey) x
           ON o.o_orderkey = x.l_orderkey""",
        """SELECT SUM(o.o_totalprice) AS order_total_amount FROM orders o
           LEFT JOIN (SELECT l_orderkey FROM lineitem GROUP BY l_orderkey) x
           ON o.o_orderkey = x.l_orderkey WHERE x.l_orderkey = 1""",
    ],
)
def test_order_amount_rejects_incomplete_or_reversed_derived_keys(sql: str) -> None:
    ctx = _aov_context().model_copy(update={"metrics": [
        ResolvedMetricRef(metric_id="order_total_amount", definition_source="catalog")
    ]})
    assert not verify_sql_pre_execution(sql, ctx).is_accepted


def test_order_amount_accepts_distinct_single_derived_key() -> None:
    ctx = _aov_context().model_copy(update={"metrics": [
        ResolvedMetricRef(metric_id="order_total_amount", definition_source="catalog")
    ]})
    sql = """SELECT SUM(o.o_totalprice) AS order_total_amount FROM orders o
             LEFT JOIN (SELECT DISTINCT l_orderkey FROM lineitem) x ON o.o_orderkey = x.l_orderkey"""
    assert verify_sql_pre_execution(sql, ctx).is_accepted


def test_order_amount_accepts_complete_inner_derived_source() -> None:
    ctx = _aov_context().model_copy(update={"metrics": [
        ResolvedMetricRef(metric_id="order_total_amount", definition_source="catalog")
    ]})
    sql = """SELECT SUM(o.o_totalprice) AS order_total_amount FROM orders o
             JOIN (SELECT DISTINCT o_orderkey FROM orders) x ON o.o_orderkey = x.o_orderkey"""
    assert verify_sql_pre_execution(sql, ctx).is_accepted


def test_derived_projection_aliases_preserve_join_grain() -> None:
    revenue_ctx = _aov_context().model_copy(update={"metrics": [
        ResolvedMetricRef(metric_id="net_revenue", definition_source="catalog")
    ]})
    safe = """WITH dated AS (SELECT o_orderkey AS id, o_orderdate AS day FROM orders)
        SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue
        FROM dated d JOIN lineitem l ON d.id = l.l_orderkey"""
    assert verify_sql_pre_execution(safe, revenue_ctx).is_accepted
    order_ctx = revenue_ctx.model_copy(update={"metrics": [
        ResolvedMetricRef(metric_id="order_total_amount", definition_source="catalog")
    ]})
    unsafe = """WITH expanded AS (SELECT l_orderkey AS id FROM lineitem)
        SELECT SUM(o.o_totalprice) AS order_total_amount
        FROM orders o LEFT JOIN expanded x ON o.o_orderkey = x.id"""
    assert not verify_sql_pre_execution(unsafe, order_ctx).is_accepted


def test_values_cte_cannot_claim_a_duplicate_primary_key() -> None:
    ctx = _aov_context().model_copy(update={"metrics": [
        ResolvedMetricRef(metric_id="order_total_amount", definition_source="catalog")
    ]})
    sql = """WITH orders(o_orderkey, o_totalprice) AS (VALUES (1, 100), (1, 100)),
        lineitem(l_orderkey, l_linenumber) AS (VALUES (1, 1))
        SELECT SUM(o.o_totalprice) AS order_total_amount
        FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey"""
    assert not verify_sql_pre_execution(sql, ctx).is_accepted


def test_grouped_followup_decomposition_preserves_filters_and_periods() -> None:
    catalog = build_default_resolver_catalog()
    base = resolve_analysis_intent(
        "So doanh thu từng khu vực khách hàng theo ngày trong tháng 6 với tháng trước",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            dimensions=["customer_region"],
            filters=[FilterDraft(column="customer_region", value="EUROPE")],
            period=PeriodDraft(start="1997-06-01", end_exclusive="1997-07-01", grain="month"),
            baseline=BaselineDraft(kind="previous_period"), date_role="order_date",
        ), catalog=catalog, source_id="fixture", source_snapshot="fixture-snapshot",
    )
    assert base.context is not None
    previous = AnalysisContext.model_validate_json(base.context.model_dump_json())
    result = resolve_analysis_intent(
        "Mức thay đổi do số đơn hay giá trị bình quân mỗi đơn?",
        AnalysisIntentDraft(scope_action="inherit"), catalog=catalog,
        inherited_context=previous, reference_turn_id="previous",
        source_id="fixture", source_snapshot="fixture-snapshot",
    )
    assert result.context is not None
    ctx = result.context
    assert ctx.dimensions == [] and ctx.time_grain is None
    assert ctx.filters == previous.filters
    assert ctx.period == previous.period and ctx.baseline == previous.baseline
    plan = _compile_plan_from_draft(
        PlanDraft(goal="Phân rã", tasks=[]), plan_id="plan_fixture", max_tasks=2,
        answerable_reqs=[r.requirement_id for r in ctx.requirements],
        ctx=ctx, requirements=ctx.requirements,
    )
    assert len(plan.tasks) == 2
    assert "1997-05-01" in plan.tasks[0].description
    assert "1997-06-01" in plan.tasks[1].description


def test_distinct_order_and_line_counts_bind_to_separate_metrics() -> None:
    ctx = _aov_context().model_copy(
        update={
            "metrics": [
                ResolvedMetricRef(metric_id="order_count", definition_source="catalog"),
                ResolvedMetricRef(metric_id="line_count", definition_source="catalog"),
            ],
        }
    )
    sql = """SELECT COUNT(DISTINCT l_orderkey) AS order_count, COUNT(*) AS line_count
             FROM lineitem"""
    result = verify_sql_pre_execution(sql, ctx)
    assert result.is_accepted and result.proof_level != "unverifiable"
    assert result.column_metric_bindings == {
        "order_count": "order_count",
        "line_count": "line_count",
    }


def test_late_order_count_is_not_bound_as_all_orders() -> None:
    ctx = _aov_context().model_copy(
        update={
            "metrics": [
                ResolvedMetricRef(metric_id="order_count", definition_source="catalog"),
                ResolvedMetricRef(
                    metric_id="late_order_count", definition_source="catalog"
                ),
            ],
        }
    )
    sql = """SELECT COUNT(DISTINCT l_orderkey) AS order_count,
             COUNT(DISTINCT CASE WHEN l_receiptdate > l_commitdate THEN l_orderkey END)
             AS late_order_count FROM lineitem"""
    result = verify_sql_pre_execution(sql, ctx)
    assert result.is_accepted and result.proof_level != "unverifiable"
    assert result.column_metric_bindings == {
        "order_count": "order_count",
        "late_order_count": "late_order_count",
    }
    wrong = """SELECT COUNT(DISTINCT CASE WHEN l_receiptdate > l_commitdate THEN l_orderkey END)
               AS order_count FROM lineitem"""
    only_orders = ctx.model_copy(update={"metrics": [ctx.metrics[0]]})
    assert not verify_sql_pre_execution(wrong, only_orders).is_accepted


def test_retail_price_ranking_preserves_individual_parts() -> None:
    ctx = _aov_context().model_copy(
        update={
            "metrics": [
                ResolvedMetricRef(
                    metric_id="part_retail_price", definition_source="catalog"
                )
            ],
            "dimensions": ["part.p_partkey"],
            "date_role": "snapshot",
            "sort": ResolvedSort(by="part_retail_price", direction="desc"),
            "top_n": 5,
        }
    )
    good = """SELECT p_partkey, p_name, p_retailprice AS part_retail_price
              FROM part ORDER BY part_retail_price DESC LIMIT 5"""
    bad = """SELECT p_name, MAX(p_retailprice) AS part_retail_price
             FROM part GROUP BY p_name ORDER BY part_retail_price DESC LIMIT 5"""
    assert verify_sql_pre_execution(good, ctx).is_accepted
    assert not verify_sql_pre_execution(bad, ctx).is_accepted


def test_full_delivery_request_preserves_supported_component_and_missing_source() -> (
    None
):
    result = resolve_analysis_intent(
        "Tỷ lệ giao vừa đúng hẹn vừa đủ số lượng (OTIF) trong tháng 3/1996?",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="otif")],
            period=PeriodDraft(
                kind="range",
                start="1996-03-01",
                end_exclusive="1996-04-01",
                grain="month",
            ),
        ),
        catalog=build_default_resolver_catalog(),
    )
    assert result.status == "resolved" and result.context is not None
    assert [m.metric_id for m in result.context.metrics] == ["on_time_line_rate"]
    assert "on_time_in_full" in result.context.missing_sources
    assert any(
        r.objective_kind == "missing_source" for r in result.context.requirements
    )
    verification, _, _ = verify_post_execution_sync([], analysis_context=result.context)
    assert "on_time_in_full" in verification.missing_sources
    assert any("thực nhận" in text for text in verification.limitations)
    good = """SELECT COUNT(CASE WHEN l_receiptdate <= l_commitdate THEN 1 END)
              * 100.0 / NULLIF(COUNT(*), 0) AS on_time_line_rate FROM lineitem
              WHERE l_receiptdate >= '1996-03-01' AND l_receiptdate < '1996-04-01'"""
    wrong = good.replace("<= l_commitdate", "> l_commitdate")
    assert verify_sql_pre_execution(good, result.context).proof_level != "unverifiable"
    assert not verify_sql_pre_execution(wrong, result.context).is_accepted


def test_lost_sales_requires_historical_stockout_and_demand_sources() -> None:
    result = resolve_analysis_intent(
        "Mặt hàng nào hết hàng và doanh số mất đi do hết hàng trong tháng?",
        AnalysisIntentDraft(metrics=[MetricDraft(metric_ref="lost_sales")]),
        catalog=build_default_resolver_catalog(),
    )
    assert result.status == "unavailable"
    assert "stockout_lost_sales" in result.missing_sources


def test_target_comparison_keeps_actual_revenue_when_target_is_missing() -> None:
    result = resolve_analysis_intent(
        "Doanh thu thuần thực tế so với chỉ tiêu doanh thu là bao nhiêu?",
        AnalysisIntentDraft(metrics=[MetricDraft(metric_ref="sales_target")]),
        catalog=build_default_resolver_catalog(),
    )
    assert result.status == "resolved" and result.context is not None
    assert [m.metric_id for m in result.context.metrics] == ["net_revenue"]
    assert "sales_target" in result.context.missing_sources


def test_target_percentage_keeps_available_regional_revenue() -> None:
    result = resolve_analysis_intent(
        "Từng khu vực khách hàng đạt bao nhiêu phần trăm chỉ tiêu doanh thu thuần quý I/1996? "
        "Nơi nào hụt kế hoạch?",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="sales_target")], dimensions=["customer_region"],
            period=PeriodDraft(start="1996-01-01", end_exclusive="1996-04-01", grain="quarter"),
            date_role="order_date",
        ), catalog=build_default_resolver_catalog(),
    )
    assert result.context is not None
    assert [m.metric_id for m in result.context.metrics] == ["net_revenue"]
    assert result.context.dimensions == ["customer_region"]
    assert "sales_target" in result.context.missing_sources
    assert any(r.objective_kind == "missing_source" for r in result.context.requirements)


def test_target_without_revenue_does_not_infer_revenue() -> None:
    result = resolve_analysis_intent(
        "Chỉ tiêu số lượng bán là bao nhiêu?",
        AnalysisIntentDraft(metrics=[MetricDraft(metric_ref="sales_target")]),
        catalog=build_default_resolver_catalog(),
    )
    assert result.status == "unavailable" and result.context is None


def test_on_time_component_is_reported_as_percentage() -> None:
    ctx = _aov_context().model_copy(
        update={
            "metrics": [
                ResolvedMetricRef(
                    metric_id="on_time_line_rate", definition_source="catalog"
                )
            ],
            "date_role": "receipt_date",
        }
    )
    sql = """SELECT COUNT(CASE WHEN l_receiptdate <= l_commitdate THEN 1 END)
             * 100.0 / NULLIF(COUNT(*), 0) AS on_time_line_rate FROM lineitem"""
    artifact = QueryArtifact(
        task_id="task",
        sql=sql,
        status="SUCCESS",
        columns=["on_time_line_rate"],
        data=[{"on_time_line_rate": 75.0}],
        row_count=1,
        column_types={"on_time_line_rate": {"type": "double", "unit": "percent"}},
    )
    verification, _, _ = verify_post_execution_sync([artifact], analysis_context=ctx)
    fact = next(
        f for f in verification.facts if f.metric_or_measure == "on_time_line_rate"
    )
    assert fact.unit == "percent"
    assert float(fact.canonical_value or "0") == 75


def test_trend_requires_every_consecutive_period() -> None:
    ctx = _aov_context().model_copy(
        update={
            "metrics": [
                ResolvedMetricRef(metric_id="net_revenue", definition_source="catalog")
            ],
            "period": ResolvedPeriod(
                kind="range",
                start="1996-01-01",
                end_exclusive="1996-04-01",
                grain="quarter",
            ),
            "time_grain": "month",
        }
    )

    def fact(month: int, value: int) -> VerifiedFact:
        return VerifiedFact(
            fact_id=f"f{month}",
            metric_or_measure="net_revenue",
            canonical_value=str(value),
            display_value=str(value),
            numeric_type="decimal",
            unit="currency",
            period_label=f"T{month}/1996",
            task_id="task",
            artifact_key="task:1",
            sql_hash="hash",
            context_hash=ctx.context_hash,
            source_fingerprint="fixture",
        )

    incomplete = AnalysisVerification(facts=[fact(1, 10), fact(3, 30)])
    text, changed = _reconcile_series_trend(
        "Doanh thu thuần tăng đều.", incomplete, ctx
    )
    assert changed and "Chưa đủ" in text
    mixed = AnalysisVerification(facts=[fact(1, 10), fact(2, 30), fact(3, 20)])
    text, changed = _reconcile_series_trend("Doanh thu thuần tăng đều.", mixed, ctx)
    assert changed and "không tăng đều" in text
    increasing = AnalysisVerification(facts=[fact(1, 10), fact(2, 20), fact(3, 30)])
    assert (
        _reconcile_series_trend("Doanh thu thuần tăng đều.", increasing, ctx)[1]
        is False
    )


@pytest.mark.parametrize(
    ("question", "draft_metric", "expected"),
    [
        ("Có bao nhiêu đơn?", "order_count", "order_count"),
        (
            "Số lượng đơn giao muộn là bao nhiêu?",
            "late_delivery_rate",
            "late_order_count",
        ),
        (
            "Tỷ lệ đơn giao trễ là bao nhiêu?",
            "late_delivery_rate",
            "late_delivery_rate",
        ),
    ],
)
def test_explicit_order_count_does_not_become_a_rate(
    question: str,
    draft_metric: str,
    expected: str,
) -> None:
    result = resolve_analysis_intent(
        question,
        AnalysisIntentDraft(metrics=[MetricDraft(metric_ref=draft_metric)]),
        catalog=build_default_resolver_catalog(),
    )
    assert result.status == "resolved" and result.context is not None
    assert result.context.metrics[0].metric_id == expected


def test_ranked_part_price_is_not_a_grouped_maximum() -> None:
    result = resolve_analysis_intent(
        "Top 3 linh kiện theo giá bán lẻ",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="MAX(p_retailprice)")],
            dimensions=["part_brand"],
            top_n=3,
            sort=SortDraft(by="retail_price", direction="desc"),
        ),
        catalog=build_default_resolver_catalog(),
    )
    assert result.status == "resolved" and result.context is not None
    assert result.context.metrics[0].metric_id == "part_retail_price"
    assert result.context.dimensions == ["part.p_partkey"]


def test_plan_does_not_assign_uncovered_requirements_to_an_unrelated_task() -> None:
    draft = PlanDraft(
        goal="Phân tích",
        tasks=[PlanTaskDraft(description="Tính doanh thu", requirement_refs=["req_1"])],
    )
    plan = _compile_plan_from_draft(
        draft,
        plan_id="plan_fixture",
        max_tasks=2,
        answerable_reqs=["req_1", "req_2"],
        ctx=None,
    )
    assert plan.tasks[0].requirement_refs == ["req_1"]
    assert len(plan.tasks) == 2
    assert plan.tasks[1].requirement_refs == ["req_2"]


@pytest.mark.parametrize(
    "having",
    [
        "SUM(l_extendedprice) >= 100",
        "COUNT(DISTINCT l_orderkey) >= 100",
        "COUNT(*) >= 100.5",
        "COUNT(*) >= 100 OR 1 = 1",
        "100 >= COUNT(*)",
    ],
)
def test_sample_floor_requires_exact_line_count_and_predicate(having: str) -> None:
    ctx = _aov_context().model_copy(
        update={
            "metrics": [
                ResolvedMetricRef(
                    metric_id="late_delivery_rate", definition_source="catalog"
                )
            ],
            "dimensions": ["lineitem.l_shipmode"],
            "date_role": "receipt_date",
            "sample_floor": ResolvedSampleFloor(
                metric_or_column="line_count", operator="gte", min_count=100
            ),
        }
    )
    sql = f"""
        SELECT l_shipmode,
          COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END) * 100.0
          / NULLIF(COUNT(*), 0) AS late_delivery_rate
        FROM lineitem GROUP BY l_shipmode HAVING {having}
    """
    result = verify_sql_pre_execution(sql, ctx)
    assert not result.is_accepted
    assert any(
        f.code in {"WRONG_SAMPLE_FLOOR", "MISSING_SAMPLE_FLOOR"}
        for f in result.findings
    )


def test_sample_floor_accepts_reversed_exact_comparison() -> None:
    ctx = _aov_context().model_copy(
        update={
            "metrics": [
                ResolvedMetricRef(
                    metric_id="late_delivery_rate", definition_source="catalog"
                )
            ],
            "dimensions": ["lineitem.l_shipmode"],
            "date_role": "receipt_date",
            "sample_floor": ResolvedSampleFloor(
                metric_or_column="line_count", operator="gte", min_count=100
            ),
        }
    )
    sql = """
        SELECT l_shipmode,
          COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END) * 100.0
          / NULLIF(COUNT(*), 0) AS late_delivery_rate
    FROM lineitem GROUP BY l_shipmode HAVING 100 <= COUNT(*)
    """
    assert verify_sql_pre_execution(sql, ctx).is_accepted


@pytest.mark.asyncio
async def test_selected_table_does_not_hide_another_successful_task() -> None:
    model = MagicMock()
    model.with_structured_output.return_value.ainvoke = AsyncMock(
        return_value=SynthesisDecision(
            direct_answer="Có hai kết quả.",
            selected_artifacts=[
                ArtifactSpec(artifact_type="table", target_task_id="task_1")
            ],
        )
    )
    artifacts = [
        QueryArtifact(
            task_id=task_id,
            sql="SELECT 1",
            status="SUCCESS",
            columns=["value"],
            data=[{"value": value}],
            row_count=1,
        )
        for task_id, value in (("task_1", 10), ("task_2", 20))
    ]
    result = await ResponseSynthesizer(model=model).synthesize("So sánh", artifacts)
    tables = [item for item in result.artifacts if isinstance(item, TableArtifact)]
    assert {table.task_id for table in tables} == {"task_1", "task_2"}


@pytest.mark.asyncio
@pytest.mark.parametrize("fallback", [False, True])
@pytest.mark.parametrize("with_verification", [False, True])
async def test_synthesis_excludes_invalidated_artifacts_everywhere(
    fallback: bool, with_verification: bool,
) -> None:
    valid = QueryArtifact(task_id="task_1", sql="SELECT 3", data=[{"value": 3}], columns=["value"])
    stale = QueryArtifact(
        task_id="task_2", sql="SELECT 999", data=[{"value": 999}], columns=["value"],
        invalidation_reason="source changed", attempt_id="old",
    )
    verification = AnalysisVerification(artifact_lineage=[
        ArtifactCoverageLineage(
            artifact_key="task_1:0", task_id="task_1", sql_hash=sha256_sql(valid.sql),
            status="SUCCESS", lineage_valid=True,
        ),
        ArtifactCoverageLineage(
            artifact_key="task_2:old", task_id="task_2", attempt_id="old",
            sql_hash=sha256_sql(stale.sql), status="SUCCESS", lineage_valid=False,
        ),
    ]) if with_verification else None
    model = MagicMock()
    model.with_structured_output.return_value.ainvoke = AsyncMock(
        side_effect=RuntimeError("fixture failure") if fallback else None,
        return_value=SynthesisDecision(direct_answer="Có kết quả.", selected_artifacts=[
            ArtifactSpec(artifact_type="table", target_task_id="task_2"),
        ]),
    )
    result = await ResponseSynthesizer(model=model).synthesize(
        "So sánh", [valid, stale], verification=verification,
    )
    assert {a.task_id for a in result.artifacts if isinstance(a, TableArtifact)} == {"task_1"}
    assert [q["task_id"] for q in result.executed_queries] == ["task_1"]
    if not fallback:
        assert "999" not in str(model.with_structured_output.return_value.ainvoke.await_args)


@pytest.mark.asyncio
async def test_synthesis_rejects_unmatched_attempt_and_sql_hash() -> None:
    artifacts = [
        QueryArtifact(task_id="task", attempt_id="new", sql="SELECT 3", data=[{"value": 3}]),
        QueryArtifact(task_id="task", attempt_id="old", sql="SELECT 999", data=[{"value": 999}]),
        QueryArtifact(task_id="task", attempt_id="new", sql="SELECT 888", data=[{"value": 888}]),
    ]
    verification = AnalysisVerification(artifact_lineage=[ArtifactCoverageLineage(
        artifact_key="task:new", task_id="task", attempt_id="new", sql_hash=sha256_sql("SELECT 3"),
        status="SUCCESS", lineage_valid=True,
    )])
    model = MagicMock()
    model.with_structured_output.return_value.ainvoke = AsyncMock(
        return_value=SynthesisDecision(direct_answer="Có kết quả.", selected_artifacts=[])
    )
    result = await ResponseSynthesizer(model=model).synthesize("So sánh", artifacts, verification=verification)
    assert [q["sql"] for q in result.executed_queries] == ["SELECT 3"]
    assert "999" not in str(model.with_structured_output.return_value.ainvoke.await_args)
    assert "888" not in str(model.with_structured_output.return_value.ainvoke.await_args)


@pytest.mark.asyncio
async def test_synthesis_rejects_stale_facts_and_derived_tables() -> None:
    valid = QueryArtifact(task_id="good", attempt_id="a", sql="SELECT 3", data=[{"value": 3}])
    stale = QueryArtifact(
        task_id="old", attempt_id="b", sql="SELECT 999", data=[{"value": 999}],
        invalidation_reason="source changed",
    )
    verification = AnalysisVerification(
        artifact_lineage=[
            ArtifactCoverageLineage(
                artifact_key=f"{art.task_id}:{art.attempt_id}", task_id=art.task_id,
                attempt_id=art.attempt_id, sql_hash=sha256_sql(art.sql),
                status="SUCCESS", lineage_valid=True,
            ) for art in (valid, stale)
        ],
        facts=[VerifiedFact(
            fact_id="stale_fact", metric_or_measure="value", canonical_value="999",
            display_value="999", numeric_type="integer", task_id="old", attempt_id="b",
            artifact_key="old:b", sql_hash=sha256_sql(stale.sql),
        )],
    )
    stale_table = TableArtifact(
        task_id="old_rollup", title="Cũ", columns=["value"], rows=[{"value": 999}],
        derivation_proof={
            "source_task_id": "old", "source_attempt_id": "b",
            "source_sql_hash": sha256_sql(stale.sql), "source_fact_ids": ["stale_fact"],
        },
    )
    model = MagicMock()
    model.with_structured_output.return_value.ainvoke = AsyncMock(return_value=SynthesisDecision(
        direct_answer="Có kết quả.", selected_artifacts=[ArtifactSpec(
            artifact_type="kpi", target_task_id="old", fact_id="stale_fact", kpi_title="Giá trị",
        )],
    ))
    result = await ResponseSynthesizer(model=model).synthesize(
        "So sánh", [valid, stale], verification=verification, derived_tables=[stale_table],
    )
    assert "999" not in result.model_dump_json()
    assert "999" not in str(model.with_structured_output.return_value.ainvoke.await_args)
    assert result.status == "PARTIAL"


@pytest.mark.asyncio
async def test_synthesis_rejects_derived_facts_with_invalid_ancestors() -> None:
    baseline = QueryArtifact(task_id="base", attempt_id="a", sql="SELECT 1", data=[{"value": 1}])
    focal = QueryArtifact(task_id="focal", attempt_id="b", sql="SELECT 2", data=[{"value": 2}])

    def fact(name: str, art: QueryArtifact, inputs: list[str]) -> VerifiedFact:
        return VerifiedFact(
            fact_id=name, metric_or_measure="group_contribution", canonical_value="45",
            display_value="45", numeric_type="integer", task_id=art.task_id,
            attempt_id=art.attempt_id, artifact_key=f"{art.task_id}:{art.attempt_id}",
            sql_hash=sha256_sql(art.sql), derivation_inputs=inputs,
            proof_method="verified_order_value_decomposition" if inputs else "direct_artifact",
        )

    verification = AnalysisVerification(
        artifact_lineage=[ArtifactCoverageLineage(
            artifact_key=f"{a.task_id}:{a.attempt_id}", task_id=a.task_id, attempt_id=a.attempt_id,
            sql_hash=sha256_sql(a.sql), status="SUCCESS", lineage_valid=True,
        ) for a in (baseline, focal)],
        facts=[fact("base_input", baseline, []), fact("focal_input", focal, []),
               fact("derived_count_45", focal, ["base_input", "focal_input"]),
               fact("nested_count_45", focal, ["derived_count_45"]),
               fact("missing_input", focal, ["unknown"]),
               fact("cycle_a", focal, ["cycle_b"]), fact("cycle_b", focal, ["cycle_a"]),
               fact("ambiguous", focal, []), fact("ambiguous", focal, []),
               fact("depends_ambiguous", focal, ["ambiguous"]),
               fact("empty_derived", focal, []).model_copy(update={
                   "proof_method": "verified_order_value_decomposition",
               })],
    )
    model = MagicMock()
    model.with_structured_output.return_value.ainvoke = AsyncMock(return_value=SynthesisDecision(
        direct_answer="Có kết quả.", selected_artifacts=[
            ArtifactSpec(artifact_type="kpi", target_task_id="focal", fact_id="nested_count_45"),
            ArtifactSpec(artifact_type="kpi", target_task_id="base", fact_id="nested_count_45"),
        ],
    ))
    current = await ResponseSynthesizer(model=model).synthesize(
        "So sánh", [baseline, focal], verification=verification,
    )
    assert "nested_count_45" in current.model_dump_json()
    assert sum(item.type == "kpi" for item in current.artifacts) == 1
    baseline.invalidation_reason = "superseded execution"
    restricted = _restrict_verification(verification, [baseline, focal])
    assert {f["fact_id"] for f in restricted["facts"]} == {"focal_input"}
    assert not next(lin for lin in restricted["artifact_lineage"] if lin["task_id"] == "base")["lineage_valid"]
    result = await ResponseSynthesizer(model=model).synthesize(
        "So sánh", [baseline, focal], verification=verification,
    )
    context = str(model.with_structured_output.return_value.ainvoke.await_args)
    assert all(name not in context for name in (
        "base_input", "derived_count_45", "nested_count_45", "missing_input", "cycle_a", "cycle_b",
        "depends_ambiguous", "empty_derived",
    ))
    assert "nested_count_45" not in result.model_dump_json()
    assert not any(item.type == "kpi" for item in result.artifacts)


@pytest.mark.asyncio
@pytest.mark.parametrize("column", [None, "value"])
async def test_unknown_kpi_fact_does_not_fall_back_to_raw_value(column: str | None) -> None:
    model = MagicMock()
    model.with_structured_output.return_value.ainvoke = AsyncMock(return_value=SynthesisDecision(
        direct_answer="Có kết quả.", selected_artifacts=[ArtifactSpec(
            artifact_type="kpi", target_task_id="task", fact_id="missing", kpi_title="Đóng góp",
            kpi_metric_column=column,
        )],
    ))
    art = QueryArtifact(task_id="task", sql="SELECT 7", data=[{"value": 7}], columns=["value"])
    result = await ResponseSynthesizer(model=model).synthesize("So sánh", [art])
    assert not any(item.type == "kpi" for item in result.artifacts)


@pytest.mark.asyncio
async def test_unverified_derived_table_still_requires_a_current_source() -> None:
    valid = QueryArtifact(task_id="good", attempt_id="a", sql="SELECT 3", data=[{"value": 3}])
    stale = QueryArtifact(task_id="old", attempt_id="b", sql="SELECT 999", data=[{"value": 999}],
                          invalidation_reason="source changed")

    def derived(art: QueryArtifact, value: int) -> TableArtifact:
        return TableArtifact(
            task_id=f"{art.task_id}_rollup", title="Tổng hợp", columns=["value"], rows=[{"value": value}],
            derivation_proof={"source_task_id": art.task_id, "source_attempt_id": art.attempt_id,
                              "source_sql_hash": sha256_sql(art.sql), "source_fact_ids": ["source_fact"]},
        )

    model = MagicMock()
    model.with_structured_output.return_value.ainvoke = AsyncMock(return_value=SynthesisDecision(
        direct_answer="Có kết quả.", selected_artifacts=[],
    ))
    result = await ResponseSynthesizer(model=model).synthesize(
        "So sánh", [valid, stale], derived_tables=[derived(valid, 3), derived(stale, 999)],
    )
    assert "999" not in result.model_dump_json()
    assert "good_rollup" in result.model_dump_json()
