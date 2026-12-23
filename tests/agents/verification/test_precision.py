"""Exact source scales constrain data-query rounding and narrowing casts."""

import pytest

from src.agents.analytics.intent import (
    build_default_resolver_catalog,
    resolve_analysis_intent,
)
from src.agents.analytics.verification_core.pre_execution import (
    verify_sql_pre_execution,
)
from src.models.analysis import AnalysisIntentDraft, MetricDraft, PeriodDraft


@pytest.mark.parametrize(
    ("expression", "accepted"),
    [
        ("SUM(l_extendedprice * (1 - l_discount))", True),
        ("ROUND(SUM(l_extendedprice * (1 - l_discount)), 2)", False),
        ("ROUND(COALESCE(SUM(l_extendedprice * (1 - l_discount)), NULL), 2)", False),
        ("ROUND(ABS(SUM(l_extendedprice * (1 - l_discount))), 2)", False),
        ("ROUND(IF(TRUE,SUM(l_extendedprice * (1 - l_discount)), NULL), 2)", False),
        ("TRUNC(SUM(l_extendedprice * (1 - l_discount)), 2)", False),
        ("ROUND(SUM(l_extendedprice * (1 - l_discount)), 4)", True),
        ("CAST(SUM(l_extendedprice * (1 - l_discount)) AS DECIMAL(32, 2))", False),
        ("CAST(SUM(l_extendedprice * (1 - l_discount)) AS DECIMAL(32, 4))", True),
        ("SUM(ROUND(l_extendedprice * (1 - l_discount), 2))", False),
    ],
)
def test_exact_source_precision(expression: str, accepted: bool) -> None:
    context = resolve_analysis_intent(
        "Doanh thu quý 2 năm 1997",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            date_role="ship_date",
            period=PeriodDraft(
                kind="range",
                start="1997-04-01",
                end_exclusive="1997-07-01",
                grain="quarter",
            ),
        ),
        catalog=build_default_resolver_catalog(),
    ).context
    assert context is not None
    sql = f"SELECT {expression} AS net_revenue FROM lineitem WHERE l_shipdate >= DATE '1997-04-01' AND l_shipdate < DATE '1997-07-01'"
    result = verify_sql_pre_execution(sql, context)
    assert result.is_accepted is accepted
    if not accepted:
        assert any(f.code == "LOSSY_METRIC_PRECISION" for f in result.findings)


def test_precision_uses_schema_scale_and_cte_expansion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.agents.analytics.verification_core import sql_expression

    monkeypatch.setitem(
        sql_expression._TPCH_COL_TYPE_SPECS, "l_extendedprice", ("decimal", 12, 3)
    )
    context = resolve_analysis_intent(
        "Revenue",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="all_available"),
        ),
        catalog=build_default_resolver_catalog(),
    ).context
    assert context is not None
    for places, accepted in ((4, False), (5, True)):
        result = verify_sql_pre_execution(
            f"WITH totals AS (SELECT SUM(l_extendedprice*(1-l_discount)) AS total FROM lineitem) "
            f"SELECT ROUND(total,{places}) AS net_revenue FROM totals",
            context,
        )
        assert result.is_accepted is accepted


@pytest.mark.parametrize(
    ("metric", "expression"),
    [
        (
            "average_order_value",
            "SUM(l_extendedprice*(1-l_discount))/NULLIF(COUNT(DISTINCT l_orderkey),0)",
        ),
        (
            "late_delivery_rate",
            "SUM(CASE WHEN l_receiptdate>l_commitdate THEN 1 ELSE 0 END)*1.0/NULLIF(COUNT(*),0)",
        ),
        (
            "returned_line_rate",
            "SUM(CASE WHEN l_returnflag='R' THEN 1 ELSE 0 END)*1.0/NULLIF(COUNT(*),0)",
        ),
    ],
)
def test_ratio_precision_is_preserved(metric: str, expression: str) -> None:
    context = resolve_analysis_intent(
        "Metrics",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref=metric)],
            period=PeriodDraft(kind="all_available"),
        ),
        catalog=build_default_resolver_catalog(),
    ).context
    assert context is not None
    for projection in (
        f"ROUND({expression},2)",
        f"CAST({expression} AS DECIMAL(32,2))",
    ):
        result = verify_sql_pre_execution(
            f"SELECT {projection} AS {metric} FROM lineitem", context
        )
        assert not result.is_accepted
        assert "LOSSY_METRIC_PRECISION" in {finding.code for finding in result.findings}


@pytest.mark.parametrize("cte", [False, True])
def test_derived_output_precision(cte: bool) -> None:
    context = resolve_analysis_intent(
        "Revenue",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="all_available"),
        ),
        catalog=build_default_resolver_catalog(),
    ).context
    assert context is not None
    sql = "SELECT SUM(l_extendedprice*(1-l_discount)) AS net_revenue, ROUND(SUM(l_extendedprice*(1-l_discount)),2) AS revenue_delta FROM lineitem"
    if cte:
        sql = f"WITH data AS ({sql}) SELECT net_revenue,revenue_delta FROM data"
    result = verify_sql_pre_execution(sql, context)
    assert not result.is_accepted
    assert "LOSSY_METRIC_PRECISION" in {finding.code for finding in result.findings}


def test_calendar_dimension_integer_cast_keeps_exact_value() -> None:
    import sqlglot

    from src.agents.analytics.verification_core.precision import (
        lossy_precision_operations,
    )

    expression = sqlglot.parse_one(
        "CAST(EXTRACT(YEAR FROM DATE '1998-01-01') AS INTEGER)"
    )
    assert lossy_precision_operations(expression) == []
