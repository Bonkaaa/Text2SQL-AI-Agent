from datetime import date

import pytest

from src.agents.analytics.intent_resolution._common import _ResolutionError
from src.agents.analytics.intent_resolution.filters import _validate_filter
from src.agents.analytics.verification_core.artifact_processing import (
    _series_bucket_label,
)
from src.models.analysis import FilterDraft, ResolverCatalog


@pytest.mark.parametrize("role", ["customer_region", "supplier_region"])
def test_categorical_filter_preserves_explicit_entity_role(role: str) -> None:
    from src.agents.analytics.intent import build_default_resolver_catalog

    result = _validate_filter(
        FilterDraft(column=role, value="EUROPE"),
        build_default_resolver_catalog(),
        allowed_tables=None,
        denied_columns=None,
        question=f"Doanh thu theo khu vực {role.split('_')[0]}, chỉ EUROPE",
    )
    assert result.column == role
    assert result.value == "EUROPE"


def test_categorical_filter_rejects_ambiguous_physical_column() -> None:
    from src.agents.analytics.intent import build_default_resolver_catalog

    with pytest.raises(_ResolutionError) as exc:
        _validate_filter(
            FilterDraft(column="region.r_name", value="EUROPE"),
            build_default_resolver_catalog(),
            allowed_tables=None,
            denied_columns=None,
            question="Doanh thu khu vực EUROPE",
        )
    assert exc.value.status == "clarification_required"


def test_exact_categorical_value_resolves_without_explicit_column() -> None:
    catalog = ResolverCatalog(
        tables={"a": frozenset({"kind"}), "b": frozenset({"category"})},
        categorical_values={"blue": frozenset({"a.kind"})},
    )
    result = _validate_filter(
        FilterDraft(column="b.category", value="blue"),
        catalog,
        allowed_tables=None,
        denied_columns=None,
        question="Show totals for blue",
    )
    assert result.column == "a.kind"


def test_ambiguous_categorical_value_requires_confirmation() -> None:
    catalog = ResolverCatalog(
        tables={"a": frozenset({"kind"}), "b": frozenset({"category"})},
        categorical_values={"blue": frozenset({"a.kind", "b.category"})},
    )
    try:
        _validate_filter(
            FilterDraft(column="b.category", value="blue"),
            catalog,
            allowed_tables=None,
            denied_columns=None,
            question="Show totals for blue",
        )
    except _ResolutionError as exc:
        assert exc.status == "clarification_required"
    else:
        raise AssertionError("Ambiguous value must be clarified")


def test_calendar_labels_include_year() -> None:
    assert _series_bucket_label(date(2024, 2, 1), "month") == "T2/2024"
    assert _series_bucket_label("2025-02-01", "quarter") == "Q1/2025"
    assert _series_bucket_label("invalid", "month") is None


def test_series_requires_each_group_to_cover_each_period() -> None:
    from src.agents.analytics.verification_core.completion import evaluate_completion
    from src.models.analysis import (
        AnalysisContext,
        AnalysisRequirement,
        AnalysisVerification,
        ResolvedPeriod,
        VerifiedFact,
    )

    req = AnalysisRequirement(
        requirement_id="series",
        objective_kind="time_series",
        description="Monthly values",
        metric_refs=["count"],
    )
    ctx = AnalysisContext(
        context_id="test",
        context_hash="test",
        original_question="Monthly values",
        period=ResolvedPeriod(
            kind="range",
            start=date(2024, 1, 1),
            end_exclusive=date(2024, 3, 1),
            grain="month",
        ),
        requirements=[req],
    )

    def fact(group: str, period: str) -> VerifiedFact:
        return VerifiedFact(
            fact_id=group + period,
            metric_or_measure="count",
            display_value="1",
            numeric_type="integer",
            task_id="t",
            artifact_key="a",
            sql_hash="s",
            entity_key={"group": group},
            period_label=period,
        )

    facts = [fact("a", "T1/2024"), fact("b", "T2/2024")]
    _, _, incomplete = evaluate_completion(
        analysis_context=ctx, verification=AnalysisVerification(facts=facts)
    )
    assert incomplete.requirement_verdicts[0].verdict == "missing"
    facts.extend([fact("a", "T2/2024"), fact("b", "T1/2024")])
    _, _, complete = evaluate_completion(
        analysis_context=ctx, verification=AnalysisVerification(facts=facts)
    )
    assert complete.requirement_verdicts[0].verdict == "satisfied"


async def test_calendar_series_from_grouped_sql() -> None:
    from src.agents.analytics.intent import (
        build_default_resolver_catalog,
        resolve_analysis_intent,
    )
    from src.agents.analytics.verification import (
        evaluate_completion,
        verify_post_execution,
    )
    from src.models.analysis import (
        AnalysisIntentDraft,
        MetricDraft,
        ObjectiveDraft,
        PeriodDraft,
    )
    from src.models.artifacts import QueryArtifact

    draft = AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="net_revenue")],
        period=PeriodDraft(
            start="1995-01-01", end_exclusive="1995-03-01", grain="month"
        ),
        objectives=[ObjectiveDraft(kind="time_series", description="Monthly revenue")],
    )
    ctx = resolve_analysis_intent(
        "Revenue by month", draft, catalog=build_default_resolver_catalog()
    ).context
    assert ctx is not None
    art = QueryArtifact(
        task_id="t",
        status="SUCCESS",
        sql="SELECT DATE_TRUNC('month', o.o_orderdate) AS bucket, SUM(l.l_extendedprice * (1-l.l_discount)) AS net_revenue FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-03-01' GROUP BY 1",
        columns=["bucket", "net_revenue"],
        data=[
            {"bucket": "1995-01-01", "net_revenue": "10.00"},
            {"bucket": "1995-02-01", "net_revenue": "20.00"},
        ],
        row_count=2,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"net_revenue": {"type": "decimal"}},
    )
    ver, _, _ = await verify_post_execution([art], analysis_context=ctx)
    _, _, result = evaluate_completion(
        analysis_context=ctx, verification=ver, artifacts=[art]
    )
    assert result.requirement_verdicts[0].verdict == "satisfied", (
        ver.facts,
        ver.findings,
    )


def test_categorical_alias_resolves_like_canonical_value() -> None:
    from src.agents.analytics.intent import build_default_resolver_catalog

    result = _validate_filter(
        FilterDraft(column="part_type", value="BUILDING"),
        build_default_resolver_catalog(),
        allowed_tables=None,
        denied_columns=None,
        question="Doanh thu ngành xây dựng",
    )
    assert result.column == "customer.c_mktsegment"
    assert result.value == "BUILDING"


def test_alias_value_is_canonicalized() -> None:
    from src.agents.analytics.intent import build_default_resolver_catalog

    result = _validate_filter(
        FilterDraft(column="customer_segment", value="xây dựng"),
        build_default_resolver_catalog(),
        allowed_tables=None,
        denied_columns=None,
        question="Doanh thu phân khúc xây dựng",
    )
    assert result.value == "BUILDING"


def test_mixed_known_and_unknown_values_do_not_hide_conflict() -> None:
    import pytest

    catalog = ResolverCatalog(
        tables={"a": frozenset({"kind"}), "b": frozenset({"category"})},
        categorical_values={"blue": frozenset({"a.kind"})},
    )
    with pytest.raises(_ResolutionError):
        _validate_filter(
            FilterDraft(column="b.category", operator="in", values=["blue", "unknown"]),
            catalog,
            allowed_tables=None,
            denied_columns=None,
            question="blue or unknown",
        )
