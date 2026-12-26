"""Deterministic unit tests for standalone G1-T3 models and pure intent resolver."""

from __future__ import annotations

from datetime import date

import pytest
from pydantic import ValidationError

from src.agents.analytics.intent import (
    build_default_resolver_catalog,
    resolve_analysis_intent,
    validate_source_and_metric_versions,
)
from src.models.analysis import (
    AnalysisContext,
    AnalysisIntentDraft,
    AnalysisRequirement,
    BaselineDraft,
    CatalogJoinEdge,
    CatalogMetricInfo,
    FilterDraft,
    MetricDraft,
    ObjectiveDraft,
    PeriodDraft,
    ResolverCatalog,
    SampleFloorDraft,
    SortDraft,
    SourceIdentity,
)

ANALYST_DENIED_PII = {
    "c_phone",
    "c_address",
    "c_acctbal",
    "s_phone",
    "s_address",
    "s_acctbal",
}


def _sample_catalog(*, net_revenue_version: str = "1.0.0") -> ResolverCatalog:
    return ResolverCatalog(
        tables={
            "orders": frozenset(
                {"o_orderkey", "o_custkey", "o_orderdate", "o_orderstatus"}
            ),
            "lineitem": frozenset(
                {
                    "l_orderkey",
                    "l_partkey",
                    "l_suppkey",
                    "l_linenumber",
                    "l_quantity",
                    "l_extendedprice",
                    "l_discount",
                    "l_tax",
                    "l_returnflag",
                    "l_shipdate",
                    "l_commitdate",
                    "l_receiptdate",
                    "l_shipmode",
                }
            ),
            "customer": frozenset(
                {
                    "c_custkey",
                    "c_name",
                    "c_mktsegment",
                    "c_nationkey",
                    "c_phone",
                    "c_address",
                    "c_acctbal",
                }
            ),
            "supplier": frozenset(
                {
                    "s_suppkey",
                    "s_name",
                    "s_nationkey",
                    "s_phone",
                    "s_address",
                    "s_acctbal",
                }
            ),
            "partsupp": frozenset(
                {"ps_partkey", "ps_suppkey", "ps_availqty", "ps_supplycost"}
            ),
            "nation": frozenset({"n_nationkey", "n_name", "n_regionkey"}),
            "region": frozenset({"r_regionkey", "r_name"}),
        },
        metrics={
            "net_revenue": CatalogMetricInfo(
                metric_id="net_revenue",
                version=net_revenue_version,
                aliases=("doanh thu thuần", "net revenue"),
                default_for_terms=("doanh thu", "revenue"),
                default_source="catalog_default",
                default_date_role="order_date",
                allowed_date_roles=("order_date", "ship_date", "receipt_date"),
                unit_kind="money",
                display_unit="money",
                required_tables=("lineitem",),
                required_columns=("l_extendedprice", "l_discount"),
            ),
            "gross_revenue": CatalogMetricInfo(
                metric_id="gross_revenue",
                version="1.0.0",
                aliases=("giá trị theo giá niêm yết", "gross revenue"),
                default_date_role="order_date",
                allowed_date_roles=("order_date", "ship_date", "receipt_date"),
                unit_kind="money",
                display_unit="money",
                required_tables=("lineitem",),
                required_columns=("l_extendedprice",),
            ),
            "late_delivery_rate": CatalogMetricInfo(
                metric_id="late_delivery_rate",
                version="1.0.0",
                aliases=("tỷ lệ giao trễ", "late delivery rate"),
                default_date_role="receipt_date",
                allowed_date_roles=("receipt_date", "order_date", "ship_date"),
                unit_kind="percentage",
                display_unit="percentage_0_100",
                required_tables=("lineitem",),
                required_columns=("l_receiptdate", "l_commitdate"),
            ),
            "inventory_value": CatalogMetricInfo(
                metric_id="inventory_value",
                version="1.0.0",
                aliases=("giá trị tồn kho", "inventory value"),
                default_date_role="snapshot",
                allowed_date_roles=("snapshot",),
                unit_kind="money",
                display_unit="money",
                is_snapshot=True,
                required_tables=("partsupp",),
                required_columns=("ps_availqty", "ps_supplycost"),
            ),
        },
        date_roles=frozenset(
            {"order_date", "ship_date", "receipt_date", "snapshot", "not_applicable"}
        ),
        date_role_columns={
            "order_date": "orders.o_orderdate",
            "ship_date": "lineitem.l_shipdate",
            "receipt_date": "lineitem.l_receiptdate",
        },
        join_edges=(
            CatalogJoinEdge(
                from_table="lineitem",
                to_table="orders",
                join_keys=(("l_orderkey", "o_orderkey"),),
                role="lineitem_order",
                cardinality="many_to_one",
            ),
            CatalogJoinEdge(
                from_table="orders",
                to_table="customer",
                join_keys=(("o_custkey", "c_custkey"),),
                role="order_customer",
                cardinality="many_to_one",
            ),
            CatalogJoinEdge(
                from_table="lineitem",
                to_table="supplier",
                join_keys=(("l_suppkey", "s_suppkey"),),
                role="lineitem_supplier",
                cardinality="many_to_one",
            ),
            CatalogJoinEdge(
                from_table="lineitem",
                to_table="partsupp",
                join_keys=(("l_partkey", "ps_partkey"), ("l_suppkey", "ps_suppkey")),
                role="lineitem_partsupp",
                cardinality="many_to_one",
            ),
            CatalogJoinEdge(
                from_table="partsupp",
                to_table="supplier",
                join_keys=(("ps_suppkey", "s_suppkey"),),
                role="partsupp_supplier",
                cardinality="many_to_one",
            ),
            CatalogJoinEdge(
                from_table="customer",
                to_table="nation",
                join_keys=(("c_nationkey", "n_nationkey"),),
                role="customer_geography",
                cardinality="many_to_one",
            ),
            CatalogJoinEdge(
                from_table="supplier",
                to_table="nation",
                join_keys=(("s_nationkey", "n_nationkey"),),
                role="supplier_geography",
                cardinality="many_to_one",
            ),
            CatalogJoinEdge(
                from_table="nation",
                to_table="region",
                join_keys=(("n_regionkey", "r_regionkey"),),
                role="geography_hierarchy",
                cardinality="many_to_one",
            ),
        ),
        dimensions={
            "segment": "customer.c_mktsegment",
            "supplier": "supplier.s_name",
            "ship_mode": "lineitem.l_shipmode",
            "region": "region.r_name",
        },
    )


def test_draft_schema_rejects_backend_authority_and_requirement_forbids_verified() -> (
    None
):
    for forbidden_field in (
        "owner",
        "role",
        "source_snapshot",
        "sql",
        "approval_id",
        "budget",
        "verified",
    ):
        with pytest.raises(ValidationError):
            AnalysisIntentDraft.model_validate({forbidden_field: "injected"})

    with pytest.raises(ValidationError):
        AnalysisIntentDraft.model_validate({"clear_fields": ["owner"]})

    for disallowed_status in ("satisfied", "verified"):
        with pytest.raises(ValidationError):
            AnalysisRequirement.model_validate(
                {
                    "requirement_id": "req_1",
                    "objective_kind": "metric_value",
                    "description": "Compute metric",
                    "evidence_status": disallowed_status,
                }
            )


@pytest.mark.parametrize(
    ("dimension", "expected_column"),
    [
        ("supplier", "supplier.s_name"),
        ("ship_mode", "lineitem.l_shipmode"),
        ("lineitem.l_returnflag", "lineitem.l_returnflag"),
    ],
)
def test_same_rate_metric_resolves_across_dimensions_without_family_dispatch(
    dimension: str, expected_column: str
) -> None:
    catalog = _sample_catalog()
    draft = AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="tỷ lệ giao trễ")],
        period=PeriodDraft(
            kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"
        ),
        dimensions=[dimension],
        sort=SortDraft(by="late_delivery_rate", direction="desc"),
        top_n=10,
        sample_floor=SampleFloorDraft(
            metric_or_column="line_count", operator="gte", min_count=100
        ),
        objectives=[
            ObjectiveDraft(kind="ranking", description="Rank groups by late rate"),
            ObjectiveDraft(
                kind="numerator_denominator",
                description="Show late count and total count",
            ),
            ObjectiveDraft(kind="limitation", description="State caveats"),
        ],
    )

    result = resolve_analysis_intent(
        "Top 10 by late delivery rate in 1995",
        draft,
        catalog=catalog,
        denied_columns=ANALYST_DENIED_PII,
    )

    assert result.status == "resolved"
    assert result.context is not None
    ctx = result.context
    assert [m.metric_id for m in ctx.metrics] == ["late_delivery_rate"]
    assert ctx.dimensions == [expected_column]
    assert ctx.date_role == "receipt_date"
    assert ctx.field_provenance["date_role"] == "catalog_default"
    assert any(a.field == "date_role" and a.source == "catalog_default" for a in ctx.assumptions)
    assert ctx.sort is not None and ctx.sort.by == "late_delivery_rate"
    assert ctx.top_n == 10
    assert ctx.sample_floor is not None and ctx.sample_floor.min_count == 100
    assert len(ctx.requirements) == 3
    assert all(req.evidence_status == "missing" for req in ctx.requirements)


def test_default_term_vs_exact_legacy_id_and_ambiguous_alias() -> None:
    catalog = _sample_catalog()
    period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )

    # Generic "doanh thu" resolves to net_revenue with catalog_default assumption
    default_res = resolve_analysis_intent(
        "Doanh thu tháng 1/1995",
        AnalysisIntentDraft(metrics=[MetricDraft(metric_ref="doanh thu")], period=period),
        catalog=catalog,
    )
    assert default_res.status == "resolved"
    assert default_res.context is not None
    assert default_res.context.metrics[0].metric_id == "net_revenue"
    assert default_res.context.field_provenance["metrics"] == "catalog_default"
    assert any(a.field == "metrics" for a in default_res.context.assumptions)

    # Exact legacy ID gross_revenue keeps its exact ID
    legacy_res = resolve_analysis_intent(
        "gross_revenue Jan 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="gross_revenue")], period=period
        ),
        catalog=catalog,
    )
    assert legacy_res.status == "resolved"
    assert legacy_res.context is not None
    assert legacy_res.context.metrics[0].metric_id == "gross_revenue"
    assert legacy_res.context.field_provenance["metrics"] == "explicit"

    # Ambiguous alias across two metrics requires clarification
    ambiguous_catalog = ResolverCatalog(
        tables=catalog.tables,
        date_roles=catalog.date_roles,
        dimensions=catalog.dimensions,
        metrics={
            **catalog.metrics,
            "gross_revenue": CatalogMetricInfo(
                metric_id="gross_revenue",
                version="1.0.0",
                aliases=("doanh thu thuần",),
                default_date_role="order_date",
                allowed_date_roles=("order_date",),
            ),
        },
    )
    ambiguous_res = resolve_analysis_intent(
        "Doanh thu thuần tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="doanh thu thuần")], period=period
        ),
        catalog=ambiguous_catalog,
    )
    assert ambiguous_res.status == "clarification_required"
    assert "metrics" in ambiguous_res.missing_fields


def test_patch_semantics_set_leave_clear_and_conflict_rejection() -> None:
    catalog = _sample_catalog()
    base_res = resolve_analysis_intent(
        "Doanh thu thuần tháng 1/1995 cho AUTOMOBILE tại ASIA",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range",
                start="1995-01-01",
                end_exclusive="1995-02-01",
                grain="month",
            ),
            filters=[
                FilterDraft(column="segment", operator="eq", value="AUTOMOBILE"),
                FilterDraft(column="region", operator="eq", value="ASIA"),
            ],
        ),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert base_res.status == "resolved" and base_res.context is not None

    # 1. Leave metrics/period unchanged; replace segment filter only (no union with AUTOMOBILE)
    followup = resolve_analysis_intent(
        "Vẫn kỳ đó, đổi sang MACHINERY",
        AnalysisIntentDraft(
            filters=[FilterDraft(column="segment", operator="eq", value="MACHINERY")]
        ),
        catalog=catalog,
        inherited_context=base_res.context,
        reference_turn_id="turn-1",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert followup.status == "resolved" and followup.context is not None
    assert followup.context.reference_turn_id == "turn-1"
    assert followup.context.field_provenance["metrics"] == "inherited"
    assert followup.context.field_provenance["period"] == "inherited"
    assert followup.context.field_provenance["filters"] == "explicit"
    filters_by_col = {f.column: f.value for f in followup.context.filters}
    assert filters_by_col == {
        "customer.c_mktsegment": "MACHINERY",
        "region.r_name": "ASIA",
    }

    # 2. Clear only segment filter keeps region filter intact
    clear_one = resolve_analysis_intent(
        "Bỏ bộ lọc phân khúc",
        AnalysisIntentDraft(clear_filter_columns=["segment"]),
        catalog=catalog,
        inherited_context=followup.context,
        reference_turn_id="turn-2",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert clear_one.status == "resolved" and clear_one.context is not None
    assert [f.column for f in clear_one.context.filters] == ["region.r_name"]

    # 3. Clear all filters removes every filter
    clear_all = resolve_analysis_intent(
        "Bỏ tất cả bộ lọc",
        AnalysisIntentDraft(clear_fields=["filters"]),
        catalog=catalog,
        inherited_context=followup.context,
        reference_turn_id="turn-2",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert clear_all.status == "resolved" and clear_all.context is not None
    assert clear_all.context.filters == []

    # 4. Contradictory set + clear on same field or filter column is rejected as invalid_draft
    conflict_field = resolve_analysis_intent(
        "Conflicting period",
        AnalysisIntentDraft(
            period=PeriodDraft(kind="range", start="1995-02-01", end_exclusive="1995-03-01"),
            clear_fields=["period"],
        ),
        catalog=catalog,
        inherited_context=base_res.context,
    )
    assert conflict_field.status == "invalid_draft"
    assert conflict_field.conflicting_fields == ["period"]

    conflict_filter = resolve_analysis_intent(
        "Conflicting filter",
        AnalysisIntentDraft(
            filters=[FilterDraft(column="segment", operator="eq", value="BUILDING")],
            clear_filter_columns=["customer.c_mktsegment"],
        ),
        catalog=catalog,
        inherited_context=base_res.context,
    )
    assert conflict_filter.status == "invalid_draft"
    assert conflict_filter.conflicting_fields == ["filters:customer.c_mktsegment"]


def test_explicit_vs_derived_baseline_and_snapshot_and_relative_period() -> None:
    catalog = _sample_catalog()

    # Explicit Q1 vs Q2 comparison must NOT emit a derived baseline assumption (K06)
    explicit_res = resolve_analysis_intent(
        "So sánh doanh thu thuần Q2/1995 với Q1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1995-04-01", end_exclusive="1995-07-01", grain="quarter"
            ),
            baseline=BaselineDraft(
                kind="explicit", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"
            ),
        ),
        catalog=catalog,
    )
    assert explicit_res.status == "resolved" and explicit_res.context is not None
    assert explicit_res.context.baseline is not None
    assert explicit_res.context.baseline.source == "explicit"
    assert explicit_res.context.field_provenance["baseline"] == "explicit"
    assert not any(a.field == "baseline" for a in explicit_res.context.assumptions)

    # Derived previous_period baseline computes March 1995 for April 1995
    derived_res = resolve_analysis_intent(
        "Tháng 4/1995 doanh thu tụt",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1995-04-01", end_exclusive="1995-05-01", grain="month"
            ),
            baseline=BaselineDraft(kind="previous_period"),
        ),
        catalog=catalog,
    )
    assert derived_res.status == "resolved" and derived_res.context is not None
    assert derived_res.context.baseline is not None
    assert derived_res.context.baseline.source == "derived"
    assert derived_res.context.baseline.start == date(1995, 3, 1)
    assert derived_res.context.baseline.end_exclusive == date(1995, 4, 1)
    assert any(a.field == "baseline" and a.source == "derived" for a in derived_res.context.assumptions)

    # Snapshot metric resolves without period and rejects previous_period baseline
    snap_ok = resolve_analysis_intent(
        "Giá trị tồn kho hiện tại",
        AnalysisIntentDraft(metrics=[MetricDraft(metric_ref="inventory_value")]),
        catalog=catalog,
    )
    assert snap_ok.status == "resolved" and snap_ok.context is not None
    assert snap_ok.context.date_role == "snapshot"

    snap_bad_baseline = resolve_analysis_intent(
        "Tồn kho so với kỳ trước",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="inventory_value")],
            period=PeriodDraft(
                kind="range", start="1995-04-01", end_exclusive="1995-05-01", grain="month"
            ),
            baseline=BaselineDraft(kind="previous_period"),
        ),
        catalog=catalog,
    )
    assert snap_bad_baseline.status == "unavailable"

    # Relative period relies on backend business_reference_date (no hardcoded year)
    rel_ok = resolve_analysis_intent(
        "Doanh thu tháng trước",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="relative", relative_unit="month", relative_offset=-1),
        ),
        catalog=catalog,
        business_reference_date=date(2026, 3, 15),
    )
    assert rel_ok.status == "resolved" and rel_ok.context is not None
    assert rel_ok.context.period is not None
    assert rel_ok.context.period.start == date(2026, 2, 1)
    assert rel_ok.context.period.end_exclusive == date(2026, 3, 1)

    rel_no_ref = resolve_analysis_intent(
        "Doanh thu tháng trước",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="relative", relative_unit="month", relative_offset=-1),
        ),
        catalog=catalog,
    )
    assert rel_no_ref.status == "unavailable"


def test_adhoc_expression_accepts_safe_formula_and_rejects_unsafe_or_pii() -> None:
    catalog = _sample_catalog()
    period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )

    safe_res = resolve_analysis_intent(
        "Tính doanh thu thuần bình quân mỗi dòng",
        AnalysisIntentDraft(
            metrics=[
                MetricDraft(
                    expression="SUM(l_extendedprice * (1 - l_discount)) / NULLIF(COUNT(*), 0)",
                    label="Avg net revenue per line",
                )
            ],
            period=period,
            date_role="order_date",
        ),
        catalog=catalog,
        denied_columns=ANALYST_DENIED_PII,
    )
    assert safe_res.status == "resolved" and safe_res.context is not None
    metric = safe_res.context.metrics[0]
    assert metric.definition_source == "user"
    assert metric.verification_status == "unverified_expression"
    assert safe_res.context.requirements[0].evidence_status == "missing"

    # PII column in ad-hoc expression or filter is rejected
    pii_expr = resolve_analysis_intent(
        "Tổng số dư tài khoản khách hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="SUM(c_acctbal)")],
            period=period,
            date_role="order_date",
        ),
        catalog=catalog,
        denied_columns=ANALYST_DENIED_PII,
    )
    assert pii_expr.status == "unavailable"

    pii_filter = resolve_analysis_intent(
        "Lọc theo số điện thoại",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            filters=[FilterDraft(column="customer.c_phone", operator="eq", value="123")],
        ),
        catalog=catalog,
        denied_columns=ANALYST_DENIED_PII,
    )
    assert pii_filter.status == "unavailable"

    # Unsafe SQL constructs (subquery, arbitrary function, DDL) are rejected
    for bad_expr in (
        "(SELECT SUM(l_extendedprice) FROM lineitem)",
        "READ_CSV('secret.csv')",
        "DROP TABLE orders",
        "SUM(*)",
        "*",
        "COUNT(lineitem.*)",
    ):
        bad_res = resolve_analysis_intent(
            "Unsafe",
            AnalysisIntentDraft(
                metrics=[MetricDraft(expression=bad_expr)],
                period=period,
                date_role="order_date",
            ),
            catalog=catalog,
            denied_columns=ANALYST_DENIED_PII,
        )
        assert bad_res.status in {"unavailable", "invalid_draft"}

    # Unknown catalog metric ID is never silently promoted to catalog
    unknown_metric = resolve_analysis_intent(
        "Customer lifetime value",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="customer_ltv")], period=period
        ),
        catalog=catalog,
    )
    assert unknown_metric.status == "invalid_draft"


def test_invalid_dates_sort_sample_and_stale_reuse_rejection() -> None:
    catalog = _sample_catalog()
    valid_period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )

    # Reversed date range
    bad_range = resolve_analysis_intent(
        "Bad dates",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-02-01", end_exclusive="1995-01-01"),
        ),
        catalog=catalog,
    )
    assert bad_range.status == "invalid_draft"

    # Irregular calendar period for declared month grain
    bad_grain = resolve_analysis_intent(
        "Bad grain",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1995-01-15", end_exclusive="1995-02-15", grain="month"
            ),
        ),
        catalog=catalog,
    )
    assert bad_grain.status == "invalid_draft"

    # Invalid top_n and sample_floor
    bad_top = resolve_analysis_intent(
        "Top 0",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=valid_period,
            top_n=0,
        ),
        catalog=catalog,
    )
    assert bad_top.status == "invalid_draft"

    bad_floor = resolve_analysis_intent(
        "Sample floor 0",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=valid_period,
            sample_floor=SampleFloorDraft(min_count=0),
        ),
        catalog=catalog,
    )
    assert bad_floor.status == "invalid_draft"

    # Unknown sort column
    bad_sort = resolve_analysis_intent(
        "Bad sort",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=valid_period,
            sort=SortDraft(by="nonexistent_col", direction="desc"),
        ),
        catalog=catalog,
    )
    assert bad_sort.status == "invalid_draft"

    # Missing period for non-snapshot metric triggers clarification_required
    missing_period = resolve_analysis_intent(
        "Doanh thu tụt, xem giúp tôi",
        AnalysisIntentDraft(metrics=[MetricDraft(metric_ref="net_revenue")]),
        catalog=catalog,
    )
    assert missing_period.status == "clarification_required"
    assert "period" in missing_period.missing_fields

    # Stale source snapshot or metric version blocks silent inheritance
    base_res = resolve_analysis_intent(
        "Doanh thu tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")], period=valid_period
        ),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert base_res.context is not None

    stale_snap = resolve_analysis_intent(
        "Vẫn kỳ đó, lọc MACHINERY",
        AnalysisIntentDraft(
            scope_action="inherit",
            filters=[FilterDraft(column="segment", operator="eq", value="MACHINERY")],
        ),
        catalog=catalog,
        inherited_context=base_res.context,
        source_id="tpch",
        source_snapshot="snap-v2",
    )
    assert stale_snap.status == "clarification_required"
    assert stale_snap.reuse_rejected_reason == "source_snapshot_mismatch"

    stale_version = resolve_analysis_intent(
        "Vẫn kỳ đó, lọc MACHINERY",
        AnalysisIntentDraft(
            scope_action="inherit",
            filters=[FilterDraft(column="segment", operator="eq", value="MACHINERY")],
        ),
        catalog=_sample_catalog(net_revenue_version="2.0.0"),
        inherited_context=base_res.context,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert stale_version.status == "clarification_required"
    assert stale_version.reuse_rejected_reason == "metric_version_mismatch"


@pytest.mark.parametrize(
    "admin_draft",
    [
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
            ),
            dimensions=["customer.c_acctbal"],
        ),
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
            ),
            filters=[FilterDraft(column="customer.c_phone", operator="eq", value="123")],
        ),
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="SUM(c_acctbal)", label="Total acctbal")],
            period=PeriodDraft(
                kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
            ),
            date_role="order_date",
        ),
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
            ),
            sort=SortDraft(by="net_revenue", direction="desc", tie_breaker="customer.c_acctbal"),
        ),
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
            ),
            sample_floor=SampleFloorDraft(metric_or_column="customer.c_acctbal", min_count=10),
        ),
    ],
)
def test_inherited_admin_pii_context_fails_closed_under_analyst_rbac(
    admin_draft: AnalysisIntentDraft,
) -> None:
    catalog = _sample_catalog()
    admin_res = resolve_analysis_intent(
        "Admin query with sensitive column",
        admin_draft,
        catalog=catalog,
        denied_columns=set(),
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert admin_res.status == "resolved" and admin_res.context is not None

    analyst_followup = resolve_analysis_intent(
        "Vẫn kỳ đó, lọc ASIA",
        AnalysisIntentDraft(
            filters=[FilterDraft(column="region", operator="eq", value="ASIA")]
        ),
        catalog=catalog,
        denied_columns=ANALYST_DENIED_PII,
        inherited_context=admin_res.context,
        reference_turn_id="turn-admin",
        source_id="tpch",
        source_snapshot="snap-v1",
    )

    assert analyst_followup.status == "unavailable"
    assert analyst_followup.context is None
    assert analyst_followup.reuse_rejected_reason == "inherited_scope_access_denied"


def test_inherited_source_id_mismatch_and_stale_column_reject_reuse() -> None:
    catalog = _sample_catalog()
    base_res = resolve_analysis_intent(
        "Doanh thu tháng 1/1995 theo phân khúc",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
            ),
            dimensions=["segment"],
        ),
        catalog=catalog,
        source_id="tpch-primary",
        source_snapshot="snap-v1",
    )
    assert base_res.status == "resolved" and base_res.context is not None

    # Differing source_id blocks inheritance
    diff_source = resolve_analysis_intent(
        "Vẫn kỳ đó, chỉ tính MACHINERY",
        AnalysisIntentDraft(
            scope_action="inherit",
            filters=[FilterDraft(column="segment", operator="eq", value="MACHINERY")],
        ),
        catalog=catalog,
        inherited_context=base_res.context,
        source_id="tpch-secondary",
        source_snapshot="snap-v1",
    )
    assert diff_source.status == "clarification_required"
    assert diff_source.context is None
    assert diff_source.reuse_rejected_reason == "source_id_mismatch"

    # Removed column in current catalog blocks stale inheritance
    narrowed_catalog = ResolverCatalog(
        tables={
            **catalog.tables,
            "customer": frozenset({"c_custkey", "c_name", "c_nationkey"}),
        },
        metrics=catalog.metrics,
        date_roles=catalog.date_roles,
        dimensions={k: v for k, v in catalog.dimensions.items() if k != "segment"},
    )
    stale_col = resolve_analysis_intent(
        "Vẫn kỳ đó, lọc ASIA",
        AnalysisIntentDraft(
            filters=[FilterDraft(column="region", operator="eq", value="ASIA")]
        ),
        catalog=narrowed_catalog,
        inherited_context=base_res.context,
        source_id="tpch-primary",
        source_snapshot="snap-v1",
    )
    assert stale_col.status == "clarification_required"
    assert stale_col.context is None
    assert stale_col.reuse_rejected_reason == "inherited_scope_stale"


def test_inherited_stale_date_role_removed_from_catalog_fails_closed() -> None:
    catalog = _sample_catalog()
    ship_res = resolve_analysis_intent(
        "Doanh thu tháng 1/1995 theo ngày giao hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
            ),
            date_role="ship_date",
        ),
        catalog=catalog,
        source_id="tpch-primary",
        source_snapshot="snap-v1",
    )
    assert ship_res.status == "resolved" and ship_res.context is not None
    assert ship_res.context.date_role == "ship_date"

    # Current catalog drops ship_date from date_roles while keeping net_revenue metadata/version unchanged
    catalog_without_ship_date = ResolverCatalog(
        tables=catalog.tables,
        metrics=catalog.metrics,
        date_roles=catalog.date_roles - {"ship_date"},
        dimensions=catalog.dimensions,
    )
    followup = resolve_analysis_intent(
        "Vẫn kỳ đó, lọc ASIA",
        AnalysisIntentDraft(
            filters=[FilterDraft(column="region", operator="eq", value="ASIA")]
        ),
        catalog=catalog_without_ship_date,
        inherited_context=ship_res.context,
        reference_turn_id="turn-ship",
        source_id="tpch-primary",
        source_snapshot="snap-v1",
    )
    assert followup.status == "clarification_required"
    assert followup.context is None
    assert followup.reuse_rejected_reason == "inherited_scope_stale"


def test_adhoc_expression_rejects_qualified_namespace_in_draft_and_inherited() -> None:
    catalog = _sample_catalog()
    period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )

    for qualified_expr in (
        "SUM(other_schema.lineitem.l_extendedprice)",
        "SUM(other_db.main.lineitem.l_extendedprice)",
    ):
        res = resolve_analysis_intent(
            "Qualified expression bypass",
            AnalysisIntentDraft(
                metrics=[MetricDraft(expression=qualified_expr)],
                period=period,
                date_role="order_date",
            ),
            catalog=catalog,
            source_id="tpch",
            source_snapshot="snap-v1",
        )
        assert res.status == "unavailable"
        assert res.context is None

    valid = resolve_analysis_intent(
        "Canonical ad-hoc expression",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="SUM(l_extendedprice)")],
            period=period,
            date_role="order_date",
        ),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert valid.status == "resolved" and valid.context is not None
    assert valid.context.metrics[0].expression == "SUM(lineitem.l_extendedprice)"

    tampered_inherited = valid.context.model_copy(
        update={
            "metrics": [
                valid.context.metrics[0].model_copy(
                    update={"expression": "SUM(other_schema.lineitem.l_extendedprice)"}
                )
            ]
        }
    )
    inherited_res = resolve_analysis_intent(
        "Vẫn kỳ đó, lọc ASIA",
        AnalysisIntentDraft(
            filters=[FilterDraft(column="region", operator="eq", value="ASIA")]
        ),
        catalog=catalog,
        inherited_context=tampered_inherited,
        reference_turn_id="turn-tampered",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert inherited_res.status == "unavailable"
    assert inherited_res.context is None
    assert inherited_res.reuse_rejected_reason == "inherited_scope_access_denied"


def test_duplicate_column_draft_filters_preserved_and_replace_inherited() -> None:
    catalog = _sample_catalog()
    period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )
    base_res = resolve_analysis_intent(
        "Doanh thu tháng 1/1995 với số lượng >= 5 tại ASIA",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            filters=[
                FilterDraft(column="l_quantity", operator="gte", value="5"),
                FilterDraft(column="region", operator="eq", value="ASIA"),
            ],
        ),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert base_res.status == "resolved" and base_res.context is not None

    followup = resolve_analysis_intent(
        "Đổi khoảng số lượng sang 10 đến 50",
        AnalysisIntentDraft(
            filters=[
                FilterDraft(column="l_quantity", operator="gte", value="10"),
                FilterDraft(column="lineitem.l_quantity", operator="lte", value="50"),
            ]
        ),
        catalog=catalog,
        inherited_context=base_res.context,
        reference_turn_id="turn-qty",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert followup.status == "resolved" and followup.context is not None
    qty_predicates = [
        (f.operator, f.value)
        for f in followup.context.filters
        if f.column == "lineitem.l_quantity"
    ]
    assert qty_predicates == [("gte", "10"), ("lte", "50")]
    assert any(
        f.column == "region.r_name" and f.value == "ASIA"
        for f in followup.context.filters
    )


def test_missing_source_bindings_fail_closed_for_inheritance() -> None:
    catalog = _sample_catalog()
    period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )
    bound_base = resolve_analysis_intent(
        "Doanh thu tháng 1/1995",
        AnalysisIntentDraft(metrics=[MetricDraft(metric_ref="net_revenue")], period=period),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert bound_base.status == "resolved" and bound_base.context is not None

    missing_curr_id = resolve_analysis_intent(
        "Vẫn kỳ đó, lọc ASIA",
        AnalysisIntentDraft(
            scope_action="inherit",
            filters=[FilterDraft(column="region", operator="eq", value="ASIA")],
        ),
        catalog=catalog,
        inherited_context=bound_base.context,
        source_id=None,
        source_snapshot="snap-v1",
    )
    assert missing_curr_id.status == "clarification_required"
    assert missing_curr_id.context is None
    assert missing_curr_id.reuse_rejected_reason == "source_id_missing"

    missing_curr_snap = resolve_analysis_intent(
        "Vẫn kỳ đó, lọc ASIA",
        AnalysisIntentDraft(
            scope_action="auto",
            filters=[FilterDraft(column="region", operator="eq", value="ASIA")],
        ),
        catalog=catalog,
        inherited_context=bound_base.context,
        source_id="tpch",
        source_snapshot=None,
    )
    assert missing_curr_snap.status == "clarification_required"
    assert missing_curr_snap.context is None
    assert missing_curr_snap.reuse_rejected_reason == "source_snapshot_missing"

    unbound_base = resolve_analysis_intent(
        "Doanh thu tháng 1/1995 không snapshot",
        AnalysisIntentDraft(metrics=[MetricDraft(metric_ref="net_revenue")], period=period),
        catalog=catalog,
        source_id="tpch",
        source_snapshot=None,
    )
    assert unbound_base.status == "resolved" and unbound_base.context is not None

    missing_prev_snap = resolve_analysis_intent(
        "Vẫn kỳ đó, lọc ASIA",
        AnalysisIntentDraft(
            scope_action="inherit",
            filters=[FilterDraft(column="region", operator="eq", value="ASIA")],
        ),
        catalog=catalog,
        inherited_context=unbound_base.context,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert missing_prev_snap.status == "clarification_required"
    assert missing_prev_snap.context is None
    assert missing_prev_snap.reuse_rejected_reason == "source_snapshot_missing"


def test_surviving_inherited_filter_preserves_reference_turn_id_when_other_fields_explicit() -> (
    None
):
    catalog = _sample_catalog()
    period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )
    base_res = resolve_analysis_intent(
        "Doanh thu tháng 1/1995 cho AUTOMOBILE tại ASIA",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            date_role="order_date",
            filters=[
                FilterDraft(column="segment", operator="eq", value="AUTOMOBILE"),
                FilterDraft(column="region", operator="eq", value="ASIA"),
            ],
        ),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert base_res.status == "resolved" and base_res.context is not None

    # Every non-filter field is explicit AND a new filter replaces segment,
    # while inherited region=ASIA survives untouched -> must retain reference_turn_id
    followup = resolve_analysis_intent(
        "Doanh thu tháng 1/1995 đổi sang MACHINERY",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            date_role="order_date",
            filters=[FilterDraft(column="segment", operator="eq", value="MACHINERY")],
        ),
        catalog=catalog,
        inherited_context=base_res.context,
        reference_turn_id="turn-base",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert followup.status == "resolved" and followup.context is not None
    assert followup.context.reference_turn_id == "turn-base"
    assert {f.column: f.value for f in followup.context.filters} == {
        "region.r_name": "ASIA",
        "customer.c_mktsegment": "MACHINERY",
    }


def test_range_period_with_adhoc_metrics_only_requires_valid_temporal_date_role() -> None:
    catalog = _sample_catalog()
    period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )

    missing_role = resolve_analysis_intent(
        "Tính tổng giá trị mở rộng tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="SUM(l_extendedprice)")],
            period=period,
        ),
        catalog=catalog,
    )
    assert missing_role.status == "clarification_required"
    assert missing_role.context is None
    assert "date_role" in missing_role.missing_fields

    non_temporal_role = resolve_analysis_intent(
        "Tính tổng giá trị mở rộng tháng 1/1995 kiểu snapshot",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="SUM(l_extendedprice)")],
            period=period,
            date_role="snapshot",
        ),
        catalog=catalog,
    )
    assert non_temporal_role.status == "invalid_draft"
    assert non_temporal_role.context is None

    explicit_role = resolve_analysis_intent(
        "Tính tổng giá trị mở rộng tháng 1/1995 theo ngày đặt hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="SUM(l_extendedprice)")],
            period=period,
            date_role="order_date",
        ),
        catalog=catalog,
    )
    assert explicit_role.status == "resolved" and explicit_role.context is not None
    assert explicit_role.context.date_role == "order_date"


def test_explicit_inherit_without_inherited_context_fails_closed() -> None:
    catalog = _sample_catalog()
    period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )
    explicit_inherit_draft = AnalysisIntentDraft(
        scope_action="inherit",
        metrics=[MetricDraft(metric_ref="net_revenue")],
        period=period,
        date_role="order_date",
    )

    res = resolve_analysis_intent(
        "Vẫn theo bối cảnh trước, xem doanh thu thuần tháng 1/1995",
        explicit_inherit_draft,
        catalog=catalog,
        inherited_context=None,
        source_id=None,
        source_snapshot=None,
    )
    assert res.status == "clarification_required"
    assert res.context is None
    assert res.reuse_rejected_reason == "inherited_context_missing"

    # Fresh auto/reset queries without inherited_context still resolve normally
    for action in ("auto", "reset"):
        fresh = resolve_analysis_intent(
            "Doanh thu thuần tháng 1/1995",
            AnalysisIntentDraft(
                scope_action=action,
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=period,
                date_role="order_date",
            ),
            catalog=catalog,
            inherited_context=None,
            source_id=None,
            source_snapshot=None,
        )
        assert fresh.status == "resolved" and fresh.context is not None


def test_mixed_snapshot_and_adhoc_metric_requires_period_and_temporal_date_role() -> (
    None
):
    catalog = _sample_catalog()
    period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )
    mixed_metrics = [
        MetricDraft(metric_ref="inventory_value"),
        MetricDraft(expression="SUM(l_extendedprice)", label="Gross line value"),
    ]

    # 1. Mixed snapshot + ad-hoc with no period must NOT inherit snapshot eligibility
    no_period = resolve_analysis_intent(
        "Xem giá trị tồn kho và tổng giá trị mở rộng",
        AnalysisIntentDraft(metrics=mixed_metrics),
        catalog=catalog,
    )
    assert no_period.status == "clarification_required"
    assert no_period.context is None
    assert "period" in no_period.missing_fields

    # 2. Mixed snapshot + ad-hoc with range period must NOT satisfy date_role from snapshot default
    default_snapshot = resolve_analysis_intent(
        "Xem giá trị tồn kho và tổng giá trị mở rộng tháng 1/1995",
        AnalysisIntentDraft(metrics=mixed_metrics, period=period),
        catalog=catalog,
    )
    assert default_snapshot.status == "clarification_required"
    assert default_snapshot.context is None
    assert "date_role" in default_snapshot.missing_fields

    # 3. Mixed snapshot + ad-hoc with range period and explicit snapshot role is invalid_draft
    explicit_snapshot = resolve_analysis_intent(
        "Xem giá trị tồn kho và tổng giá trị mở rộng tháng 1/1995 theo snapshot",
        AnalysisIntentDraft(
            metrics=mixed_metrics, period=period, date_role="snapshot"
        ),
        catalog=catalog,
    )
    assert explicit_snapshot.status == "invalid_draft"
    assert explicit_snapshot.context is None


def test_snapshot_metric_rejects_explicit_and_inherited_historical_baselines() -> None:
    catalog = _sample_catalog()
    q2 = PeriodDraft(
        kind="range", start="1995-04-01", end_exclusive="1995-07-01", grain="quarter"
    )
    q1_baseline = BaselineDraft(
        kind="explicit", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"
    )

    # 1. Explicit baseline on inventory_value must fail closed with unavailable
    explicit_snap_baseline = resolve_analysis_intent(
        "So sánh giá trị tồn kho Q2/1995 với Q1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="inventory_value")],
            period=q2,
            baseline=q1_baseline,
        ),
        catalog=catalog,
    )
    assert explicit_snap_baseline.status == "unavailable"
    assert explicit_snap_baseline.context is None

    # 2. Switching an inherited context with an explicit baseline to inventory_value must fail closed
    base_res = resolve_analysis_intent(
        "So sánh doanh thu thuần Q2/1995 với Q1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=q2,
            baseline=q1_baseline,
        ),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert base_res.status == "resolved" and base_res.context is not None
    assert base_res.context.baseline is not None

    switched_to_snapshot = resolve_analysis_intent(
        "Đổi sang giá trị tồn kho",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="inventory_value")],
        ),
        catalog=catalog,
        inherited_context=base_res.context,
        reference_turn_id="turn-q2",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert switched_to_snapshot.status == "unavailable"
    assert switched_to_snapshot.context is None

    # Explicitly clearing only baseline while inherited Q2 period remains active must fail closed
    inherited_period_only = resolve_analysis_intent(
        "Đổi sang giá trị tồn kho và bỏ kỳ đối chiếu",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="inventory_value")],
            clear_fields=["baseline"],
        ),
        catalog=catalog,
        inherited_context=base_res.context,
        reference_turn_id="turn-q2",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert inherited_period_only.status == "clarification_required"
    assert inherited_period_only.context is None
    assert "period" in inherited_period_only.missing_fields

    # Explicit historical range period on inventory_value (even without baseline) must fail closed
    explicit_period_only = resolve_analysis_intent(
        "Giá trị tồn kho Q2/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="inventory_value")],
            period=q2,
        ),
        catalog=catalog,
    )
    assert explicit_period_only.status == "unavailable"
    assert explicit_period_only.context is None

    # Explicitly clearing both baseline and period when switching to inventory_value resolves cleanly
    cleared_both = resolve_analysis_intent(
        "Đổi sang giá trị tồn kho hiện tại, bỏ kỳ thời gian và kỳ đối chiếu",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="inventory_value")],
            clear_fields=["baseline", "period"],
        ),
        catalog=catalog,
        inherited_context=base_res.context,
        reference_turn_id="turn-q2",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert cleared_both.status == "resolved" and cleared_both.context is not None
    assert cleared_both.context.baseline is None
    assert cleared_both.context.period is None
    assert cleared_both.context.date_role == "snapshot"


def test_inherited_canonical_schema_column_sort_and_top_n_survive_filter_followup() -> (
    None
):
    catalog = _sample_catalog()
    period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )

    base_res = resolve_analysis_intent(
        "Top 10 theo số lượng của tổng giá trị dòng tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[
                MetricDraft(expression="SUM(l_extendedprice)", label="Line price")
            ],
            period=period,
            date_role="order_date",
            sort=SortDraft(by="lineitem.l_quantity", direction="desc"),
            top_n=10,
        ),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert base_res.status == "resolved" and base_res.context is not None
    assert base_res.context.sort is not None
    assert base_res.context.sort.by == "lineitem.l_quantity"
    assert base_res.context.sort.direction == "desc"
    assert base_res.context.top_n == 10

    followup = resolve_analysis_intent(
        "Chỉ lọc khu vực ASIA",
        AnalysisIntentDraft(
            filters=[FilterDraft(column="region", operator="eq", value="ASIA")]
        ),
        catalog=catalog,
        inherited_context=base_res.context,
        reference_turn_id="turn-top10",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert followup.status == "resolved" and followup.context is not None
    assert followup.context.sort is not None
    assert followup.context.sort.by == "lineitem.l_quantity"
    assert followup.context.sort.direction == "desc"
    assert followup.context.field_provenance["sort"] == "inherited"
    assert followup.context.top_n == 10
    assert followup.context.field_provenance["top_n"] == "inherited"
    assert followup.context.reference_turn_id == "turn-top10"


@pytest.mark.parametrize(
    ("change_kind", "expected_reason"),
    [
        ("source_id_changed", "source_id_mismatch"),
        ("snapshot_changed", "source_snapshot_mismatch"),
        ("reconnect_generation_changed", "source_generation_mismatch"),
        ("source_unstable_wal", "source_untrusted"),
        ("metric_version_changed", "metric_version_mismatch"),
    ],
)
def test_source_identity_and_metric_version_changes_invalidate_reuse_via_single_path(
    change_kind: str, expected_reason: str
) -> None:
    base_catalog = _sample_catalog(net_revenue_version="1.0.0")
    period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )
    base_identity = SourceIdentity(
        source_id="duckdb:aaa111",
        source_kind="duckdb",
        connector_generation=1,
        snapshot_fingerprint="sha256:snap-initial",
        is_trusted=True,
        metric_catalog_versions={"net_revenue": "1.0.0"},
    )
    base_res = resolve_analysis_intent(
        "Doanh thu thuần tháng 1/1995 tại ASIA",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            date_role="order_date",
            filters=[FilterDraft(column="region", operator="eq", value="ASIA")],
        ),
        catalog=base_catalog,
        source_identity=base_identity,
    )
    assert base_res.status == "resolved" and base_res.context is not None
    persisted_snapshot = base_res.context.model_dump(mode="json")

    curr_catalog = base_catalog
    curr_identity = base_identity
    if change_kind == "source_id_changed":
        curr_identity = base_identity.model_copy(update={"source_id": "duckdb:bbb222"})
    elif change_kind == "snapshot_changed":
        curr_identity = base_identity.model_copy(
            update={"snapshot_fingerprint": "sha256:snap-updated-wal"}
        )
    elif change_kind == "reconnect_generation_changed":
        curr_identity = base_identity.model_copy(update={"connector_generation": 2})
    elif change_kind == "source_unstable_wal":
        curr_identity = base_identity.model_copy(
            update={
                "snapshot_fingerprint": None,
                "is_trusted": False,
                "untrusted_reason": "file_or_wal_unstable",
            }
        )
    elif change_kind == "metric_version_changed":
        curr_catalog = _sample_catalog(net_revenue_version="2.0.0")
        curr_identity = base_identity.model_copy(
            update={"metric_catalog_versions": {"net_revenue": "2.0.0"}}
        )

    # 1. Unified comparator rejects compatibility with the exact reason
    check = validate_source_and_metric_versions(
        previous_source_id=base_res.context.source_id,
        previous_source_snapshot=base_res.context.source_snapshot,
        previous_source_generation=base_res.context.source_generation,
        previous_source_trusted=base_res.context.source_trusted,
        previous_metric_versions=base_res.context.metric_catalog_versions,
        current_source_id=curr_identity.source_id,
        current_source_snapshot=curr_identity.snapshot_fingerprint,
        current_source_generation=curr_identity.connector_generation,
        current_source_trusted=curr_identity.is_trusted,
        current_source_untrusted_reason=curr_identity.untrusted_reason,
        current_metric_versions=curr_identity.metric_catalog_versions,
    )
    assert check.is_compatible is False
    assert check.reason == expected_reason

    # 2. Explicit reference (scope_action='inherit') is NEVER silently replaced
    explicit_ref = resolve_analysis_intent(
        "Vẫn theo bối cảnh đó, lọc thêm phân khúc MACHINERY",
        AnalysisIntentDraft(
            scope_action="inherit",
            filters=[FilterDraft(column="segment", operator="eq", value="MACHINERY")],
        ),
        catalog=curr_catalog,
        inherited_context=base_res.context,
        reference_turn_id="turn-1",
        source_identity=curr_identity,
    )
    assert explicit_ref.status == "clarification_required"
    assert explicit_ref.context is None
    assert explicit_ref.reuse_rejected_reason == expected_reason
    assert explicit_ref.source_notice is not None and expected_reason in explicit_ref.source_notice

    # 3. Self-contained new question resolves fresh context ONLY with explicit notice and zero inheritance
    self_contained = resolve_analysis_intent(
        "Doanh thu thuần tháng 2/1995 theo ngày đặt hàng",
        AnalysisIntentDraft(
            scope_action="auto",
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1995-02-01", end_exclusive="1995-03-01", grain="month"
            ),
            date_role="order_date",
        ),
        catalog=curr_catalog,
        inherited_context=base_res.context,
        reference_turn_id="turn-1",
        source_identity=curr_identity,
    )
    assert self_contained.status == "resolved" and self_contained.context is not None
    assert self_contained.reuse_rejected_reason == expected_reason
    assert self_contained.context.reference_turn_id is None
    assert "inherited" not in self_contained.context.field_provenance.values()
    assert self_contained.context.dropped_reference_notice is not None
    assert expected_reason in self_contained.context.dropped_reference_notice
    assert self_contained.source_notice == self_contained.context.dropped_reference_notice
    assert self_contained.context.filters == []

    # 4. Old persisted context remains readable/unmodified even after source/version changed
    reloaded_old = AnalysisContext.model_validate(persisted_snapshot)
    assert reloaded_old.context_id == base_res.context.context_id
    assert reloaded_old.source_snapshot == "sha256:snap-initial"


def test_untrusted_source_never_stamps_snapshot_and_blocks_subsequent_reuse() -> None:
    catalog = _sample_catalog()
    period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )
    untrusted_identity = SourceIdentity(
        source_id="duckdb:aaa111",
        source_kind="duckdb",
        connector_generation=3,
        snapshot_fingerprint="sha256:should-be-ignored",
        is_trusted=False,
        untrusted_reason="file_or_wal_unstable",
        metric_catalog_versions={"net_revenue": "1.0.0"},
    )
    first = resolve_analysis_intent(
        "Doanh thu thuần tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            date_role="order_date",
        ),
        catalog=catalog,
        source_identity=untrusted_identity,
    )
    assert first.status == "resolved" and first.context is not None
    assert first.context.source_trusted is False
    assert first.context.source_snapshot is None
    assert first.context.source_untrusted_reason == "file_or_wal_unstable"
    assert first.source_notice is not None

    recovered_identity = SourceIdentity(
        source_id="duckdb:aaa111",
        source_kind="duckdb",
        connector_generation=3,
        snapshot_fingerprint="sha256:now-stable",
        is_trusted=True,
        metric_catalog_versions={"net_revenue": "1.0.0"},
    )
    followup = resolve_analysis_intent(
        "Vẫn kỳ đó, lọc ASIA",
        AnalysisIntentDraft(
            scope_action="inherit",
            filters=[FilterDraft(column="region", operator="eq", value="ASIA")],
        ),
        catalog=catalog,
        inherited_context=first.context,
        reference_turn_id="turn-untrusted",
        source_identity=recovered_identity,
    )
    assert followup.status == "clarification_required"
    assert followup.context is None
    assert followup.reuse_rejected_reason == "previous_source_untrusted"


def test_legacy_persisted_context_without_t4_optional_fields_remains_compatible() -> None:
    legacy_payload = {
        "schema_version": 1,
        "context_id": "ctx_legacy123",
        "context_hash": "hash_legacy123",
        "original_question": "Doanh thu tháng 1/1995",
        "source_id": "tpch",
        "source_snapshot": "snap-v1",
    }
    loaded = AnalysisContext.model_validate(legacy_payload)
    assert loaded.source_generation is None
    assert loaded.source_trusted is None
    assert loaded.metric_catalog_versions == {}
    assert loaded.dropped_reference_notice is None


def test_default_resolver_catalog_covers_metrics_and_geography_roles() -> None:
    catalog = build_default_resolver_catalog()
    expected_metrics = {
        "net_revenue",
        "gross_revenue",
        "total_discount",
        "total_tax",
        "inventory_value",
        "gross_profit",
        "late_delivery_rate",
        "order_count",
        "customer_count",
        "supplier_count",
        "average_order_value",
        "returned_line_rate",
        "revenue_with_tax",
        "order_total_amount",
        "line_count",
        "late_order_count",
        "part_retail_price",
        "on_time_line_rate",
    }
    assert set(catalog.metrics) == expected_metrics

    # Every temporal metric resolves cleanly; snapshot metric resolves without period
    temporal_period = PeriodDraft(
        kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"
    )
    for mid in expected_metrics - {"inventory_value", "customer_count", "supplier_count", "part_retail_price"}:
        res = resolve_analysis_intent(
            f"Compute {mid}",
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref=mid)],
                period=temporal_period,
            ),
            catalog=catalog,
            denied_columns=ANALYST_DENIED_PII,
        )
        assert res.status == "resolved" and res.context is not None
        assert res.context.metrics[0].metric_id == mid

    inv_res = resolve_analysis_intent(
        "Current inventory by supplier nation",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="inventory_value")],
            dimensions=["supplier_nation"],
        ),
        catalog=catalog,
        allowed_tables={"partsupp", "supplier", "nation"},
        denied_columns=ANALYST_DENIED_PII,
    )
    assert inv_res.status == "resolved" and inv_res.context is not None
    assert inv_res.context.date_role == "snapshot"
    assert inv_res.context.dimensions == ["supplier_nation"]

    # Both customer and supplier geography roles stay distinct in dimensions & filters
    geo_res = resolve_analysis_intent(
        "Net revenue by customer_nation and supplier_nation",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=temporal_period,
            dimensions=["customer_nation", "supplier_nation"],
            filters=[
                FilterDraft(column="customer_region", operator="eq", value="ASIA"),
                FilterDraft(column="supplier_region", operator="eq", value="EUROPE"),
            ],
        ),
        catalog=catalog,
        denied_columns=ANALYST_DENIED_PII,
    )
    assert geo_res.status == "resolved" and geo_res.context is not None
    assert geo_res.context.dimensions == ["customer_nation", "supplier_nation"]
    assert [(f.column, f.value) for f in geo_res.context.filters] == [
        ("customer_region", "ASIA"),
        ("supplier_region", "EUROPE"),
    ]

    # Same rate metric works across supplier and ship_mode without family dispatch
    for dim, expected in [("supplier", "supplier.s_name"), ("ship_mode", "lineitem.l_shipmode")]:
        rate_res = resolve_analysis_intent(
            f"Late rate by {dim}",
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="late_delivery_rate")],
                period=temporal_period,
                dimensions=[dim],
            ),
            catalog=catalog,
            denied_columns=ANALYST_DENIED_PII,
        )
        assert rate_res.status == "resolved" and rate_res.context is not None
        assert rate_res.context.dimensions == [expected]

    # Bare nation.n_name or n_name is ambiguous across customer vs supplier roles
    ambig_res = resolve_analysis_intent(
        "Revenue by nation.n_name",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=temporal_period,
            dimensions=["nation.n_name"],
        ),
        catalog=catalog,
    )
    assert ambig_res.status == "clarification_required"
    assert "dimension:nation.n_name" in ambig_res.missing_fields

    # RBAC checks join-path root table for geography dimensions
    rbac_blocked = resolve_analysis_intent(
        "Inventory by supplier nation",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="inventory_value")],
            dimensions=["supplier_nation"],
        ),
        catalog=catalog,
        allowed_tables={"partsupp", "nation"},
    )
    assert rbac_blocked.status == "unavailable"


def test_intent_draft_json_schema_excludes_backend_authority_fields() -> None:
    schema_text = str(AnalysisIntentDraft.model_json_schema())
    forbidden_tokens = {
        "user_id",
        "role",
        "owner",
        "source_id",
        "source_snapshot",
        "snapshot_fingerprint",
        "approval_id",
        "budget",
        "verified",
        "satisfied",
    }
    for token in forbidden_tokens:
        assert f"'{token}'" not in schema_text
        assert f'"{token}"' not in schema_text


def test_missing_period_preserved_when_previous_period_baseline_present_and_qualified_rbac_denied() -> None:
    catalog = build_default_resolver_catalog()
    res = resolve_analysis_intent(
        "Doanh thu đang giảm ở nhóm nào?",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=None,
            baseline=BaselineDraft(kind="previous_period"),
            missing_user_inputs=["period"],
        ),
        catalog=catalog,
    )
    assert res.status == "clarification_required"
    assert "period" in res.missing_fields

    denied = resolve_analysis_intent(
        "Thống kê phone khách hàng",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
            date_role="order_date",
            dimensions=["customer.c_phone"],
        ),
        catalog=catalog,
        denied_columns={"customer.c_phone"},
    )
    assert denied.status == "unavailable"


@pytest.mark.parametrize(
    (
        "metric_input",
        "date_role",
        "policy_kwargs",
        "expected_status",
        "expected_metric_id",
    ),
    [
        ("net_revenue", None, {"allowed_tables": {"customer"}}, "unavailable", None),
        ("doanh thu thuần", None, {"allowed_tables": {"customer"}}, "unavailable", None),
        ("revenue", None, {"allowed_tables": {"customer"}}, "unavailable", None),
        ("net_revenue", None, {"denied_columns": {"lineitem.l_discount"}}, "unavailable", None),
        ("doanh thu", None, {"denied_columns": {"l_extendedprice"}}, "unavailable", None),
        (
            "net_revenue",
            None,
            {"allowed_tables": {"lineitem"}, "denied_columns": ANALYST_DENIED_PII},
            "unavailable",
            None,
        ),
        (
            "net_revenue",
            "ship_date",
            {"allowed_tables": {"lineitem"}, "denied_columns": ANALYST_DENIED_PII},
            "resolved",
            "net_revenue",
        ),
        ("gross_profit", "ship_date", {"allowed_tables": {"lineitem"}}, "unavailable", None),
        (
            "gross_profit",
            "ship_date",
            {"denied_columns": {"partsupp.ps_supplycost"}},
            "unavailable",
            None,
        ),
        (
            "gross_profit",
            "order_date",
            {"allowed_tables": {"lineitem", "partsupp"}},
            "unavailable",
            None,
        ),
        (
            "gross_profit",
            "ship_date",
            {"allowed_tables": {"lineitem", "partsupp"}},
            "resolved",
            "gross_profit",
        ),
        ("inventory_value", None, {"allowed_tables": {"lineitem"}}, "unavailable", None),
        ("tồn kho", None, {"denied_columns": {"ps_availqty"}}, "unavailable", None),
        (
            "returned_line_rate",
            "ship_date",
            {"denied_columns": {"lineitem.l_returnflag"}},
            "unavailable",
            None,
        ),
        ("order_count", "order_date", {"allowed_tables": {"orders"}}, "resolved", "order_count"),
        ("order_count", "order_date", {"denied_columns": {"o_orderkey"}}, "unavailable", None),
    ],
)
def test_catalog_metric_rbac_enforces_table_and_column_dependencies(
    metric_input: str,
    date_role: str | None,
    policy_kwargs: dict[str, set[str]],
    expected_status: str,
    expected_metric_id: str | None,
) -> None:
    catalog = build_default_resolver_catalog()
    is_snapshot = metric_input in {"inventory_value", "tồn kho"}
    res = resolve_analysis_intent(
        f"Analyze {metric_input}",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref=metric_input)],
            period=None
            if is_snapshot
            else PeriodDraft(
                kind="range",
                start="2022-04-01",
                end_exclusive="2022-07-01",
                grain="quarter",
            ),
            date_role=date_role,
        ),
        catalog=catalog,
        **policy_kwargs,
    )
    assert res.status == expected_status
    if expected_metric_id is not None:
        assert res.context is not None
        assert res.context.metrics[0].metric_id == expected_metric_id
    else:
        assert res.context is None

    # Inherited catalog metrics must also fail closed when policy tightens
    full_res = resolve_analysis_intent(
        "Unrestricted baseline",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="gross_profit")],
            period=PeriodDraft(
                kind="range",
                start="2022-04-01",
                end_exclusive="2022-07-01",
                grain="quarter",
            ),
        ),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert full_res.status == "resolved" and full_res.context is not None
    tightened = resolve_analysis_intent(
        "Filter region",
        AnalysisIntentDraft(
            scope_action="inherit",
            filters=[FilterDraft(column="customer_region", operator="eq", value="ASIA")],
        ),
        catalog=catalog,
        inherited_context=full_res.context,
        reference_turn_id="turn-gp",
        source_id="tpch",
        source_snapshot="snap-v1",
        allowed_tables={"lineitem"},
    )
    assert tightened.status == "unavailable"
    assert tightened.reuse_rejected_reason == "inherited_scope_access_denied"


def test_inherited_sample_floor_validated_against_replaced_metrics_and_reusable() -> None:
    catalog = build_default_resolver_catalog()
    period = PeriodDraft(
        kind="range", start="2022-04-01", end_exclusive="2022-07-01", grain="quarter"
    )
    base = resolve_analysis_intent(
        "Order count in Q2/2022 with order_count >= 20",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=period,
            sample_floor=SampleFloorDraft(metric_or_column="order_count", min_count=20),
        ),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert base.status == "resolved" and base.context is not None

    # 1. Replacing metric without clearing dependent sample_floor must require clarification
    replaced = resolve_analysis_intent(
        "Switch metric to net_revenue",
        AnalysisIntentDraft(
            scope_action="inherit",
            metrics=[MetricDraft(metric_ref="net_revenue")],
        ),
        catalog=catalog,
        inherited_context=base.context,
        reference_turn_id="turn-1",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert replaced.status == "clarification_required"
    assert replaced.context is None
    assert "sample_floor" in replaced.missing_fields

    # 2. Replacing metric when both inherited sort and sample_floor depend on old metric reports both
    base_with_sort = resolve_analysis_intent(
        "Order count with sort and floor",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=period,
            dimensions=["customer_segment"],
            sort=SortDraft(by="order_count", direction="desc"),
            sample_floor=SampleFloorDraft(metric_or_column="order_count", min_count=20),
        ),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert base_with_sort.status == "resolved" and base_with_sort.context is not None
    both_stale = resolve_analysis_intent(
        "Switch metric to net_revenue",
        AnalysisIntentDraft(
            scope_action="inherit",
            metrics=[MetricDraft(metric_ref="net_revenue")],
        ),
        catalog=catalog,
        inherited_context=base_with_sort.context,
        reference_turn_id="turn-2",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert both_stale.status == "clarification_required"
    assert set(both_stale.missing_fields) >= {"sort", "sample_floor"}

    # 3. Explicitly clearing sample_floor (or using line_count / kept metric / schema column) resolves cleanly & stays reusable
    cleared = resolve_analysis_intent(
        "Switch metric and clear sample floor",
        AnalysisIntentDraft(
            scope_action="inherit",
            metrics=[MetricDraft(metric_ref="net_revenue")],
            clear_fields=["sample_floor"],
        ),
        catalog=catalog,
        inherited_context=base.context,
        reference_turn_id="turn-1",
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert cleared.status == "resolved" and cleared.context is not None
    assert cleared.context.sample_floor is None

    for valid_floor in ("line_count", "customer.c_custkey"):
        kept_base = resolve_analysis_intent(
            f"Order count with {valid_floor} floor",
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="order_count")],
                period=period,
                sample_floor=SampleFloorDraft(metric_or_column=valid_floor, min_count=15),
            ),
            catalog=catalog,
            source_id="tpch",
            source_snapshot="snap-v1",
        )
        assert kept_base.status == "resolved" and kept_base.context is not None
        kept_next = resolve_analysis_intent(
            "Switch metric to net_revenue",
            AnalysisIntentDraft(
                scope_action="inherit",
                metrics=[MetricDraft(metric_ref="net_revenue")],
            ),
            catalog=catalog,
            inherited_context=kept_base.context,
            reference_turn_id="turn-ok",
            source_id="tpch",
            source_snapshot="snap-v1",
        )
        assert kept_next.status == "resolved" and kept_next.context is not None
        # Reusing the emitted context verbatim must still resolve cleanly
        reused = resolve_analysis_intent(
            "Keep context and set top 5",
            AnalysisIntentDraft(scope_action="inherit", top_n=5),
            catalog=catalog,
            inherited_context=kept_next.context,
            reference_turn_id="turn-ok-2",
            source_id="tpch",
            source_snapshot="snap-v1",
        )
        assert reused.status == "resolved" and reused.context is not None


def test_requirements_canonicalize_and_validate_metric_refs() -> None:
    catalog = build_default_resolver_catalog()
    period = PeriodDraft(
        kind="range", start="2022-04-01", end_exclusive="2022-07-01", grain="quarter"
    )

    # 1. Valid multi-objective draft canonicalizes aliases, default terms, and ad-hoc labels
    ok_res = resolve_analysis_intent(
        "Compare net revenue, gross revenue and custom net margin in Q2/2022",
        AnalysisIntentDraft(
            metrics=[
                MetricDraft(metric_ref="revenue"),
                MetricDraft(metric_ref="doanh thu niêm yết"),
                MetricDraft(
                    expression="SUM(l_extendedprice - l_discount)",
                    label="Biên ròng tùy chỉnh",
                ),
            ],
            period=period,
            date_role="order_date",
            objectives=[
                ObjectiveDraft(
                    kind="comparison",
                    description="So sánh doanh thu",
                    metric_refs=["revenue", "net_revenue"],
                ),
                ObjectiveDraft(
                    kind="contribution",
                    description="So sánh giá niêm yết và chỉ số tùy chỉnh",
                    metric_refs=["gross revenue", "Biên ròng tùy chỉnh"],
                ),
                ObjectiveDraft(
                    kind="limitation",
                    description="Ghi nhận giới hạn",
                    metric_refs=[],
                ),
                ObjectiveDraft(
                    kind="metric_value",
                    description="Tham chiếu biểu thức thô chưa qualify",
                    metric_refs=["SUM(l_extendedprice - l_discount)"],
                ),
            ],
        ),
        catalog=catalog,
        denied_columns=ANALYST_DENIED_PII,
    )
    assert ok_res.status == "resolved" and ok_res.context is not None
    adhoc_id = ok_res.context.metrics[2].metric_id
    assert [r.metric_refs for r in ok_res.context.requirements] == [
        ["net_revenue"],
        ["gross_revenue", adhoc_id],
        ["net_revenue", "gross_revenue", adhoc_id],
        [adhoc_id],
    ]

    # Blank objective ref is rejected as invalid_draft
    blank_res = resolve_analysis_intent(
        "Revenue with blank objective ref",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            objectives=[
                ObjectiveDraft(
                    kind="metric_value",
                    description="Check blank ref",
                    metric_refs=["   "],
                )
            ],
        ),
        catalog=catalog,
    )
    assert blank_res.status == "invalid_draft"
    assert blank_res.context is None

    # 2. Unknown / hallucinated objective metric ref is rejected
    unknown_res = resolve_analysis_intent(
        "Revenue with hallucinated objective ref",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            objectives=[
                ObjectiveDraft(
                    kind="metric_value",
                    description="Check unknown ref",
                    metric_refs=["hallucinated_metric"],
                )
            ],
        ),
        catalog=catalog,
    )
    assert unknown_res.status == "invalid_draft"
    assert unknown_res.context is None

    # 3. Valid catalog metric that is NOT in resolved scope metrics is rejected as invalid_draft
    out_of_scope_res = resolve_analysis_intent(
        "Net revenue with wrong objective ref",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            objectives=[
                ObjectiveDraft(
                    kind="metric_value",
                    description="Refers to wrong metric",
                    metric_refs=["gross_revenue"],
                )
            ],
        ),
        catalog=catalog,
    )
    assert out_of_scope_res.status == "invalid_draft"
    assert out_of_scope_res.context is None


@pytest.mark.parametrize(
    ("metric_ref", "date_role", "policy_kwargs", "expected_status"),
    [
        # 1. net_revenue + order_date requires orders table -> fails closed; never rewrites to ship_date
        ("net_revenue", "order_date", {"allowed_tables": {"lineitem"}}, "unavailable"),
        ("net_revenue", None, {"allowed_tables": {"lineitem"}}, "unavailable"),
        # 2. Positive control: net_revenue + ship_date only needs lineitem
        ("net_revenue", "ship_date", {"allowed_tables": {"lineitem"}}, "resolved"),
        # 3. Denied chosen date-role column (qualified & unqualified) -> fails closed
        (
            "net_revenue",
            "ship_date",
            {"denied_columns": {"lineitem.l_shipdate"}},
            "unavailable",
        ),
        ("net_revenue", "ship_date", {"denied_columns": {"l_shipdate"}}, "unavailable"),
        # 4. Denied composite JOIN key (any key side, qualified & unqualified) -> no detour through part
        (
            "gross_profit",
            "ship_date",
            {"denied_columns": {"partsupp.ps_suppkey"}},
            "unavailable",
        ),
        ("gross_profit", "ship_date", {"denied_columns": {"ps_suppkey"}}, "unavailable"),
        (
            "gross_profit",
            "ship_date",
            {"denied_columns": {"partsupp.ps_partkey"}},
            "unavailable",
        ),
        (
            "gross_profit",
            "ship_date",
            {"denied_columns": {"lineitem.l_suppkey"}},
            "unavailable",
        ),
        (
            "gross_profit",
            "ship_date",
            {"denied_columns": {"lineitem.l_partkey"}},
            "unavailable",
        ),
        # 5. Formula column still denied
        (
            "gross_profit",
            "ship_date",
            {"denied_columns": {"partsupp.ps_supplycost"}},
            "unavailable",
        ),
        # 6. Positive controls: unrelated column or unused date-role column is NOT over-blocked
        (
            "gross_profit",
            "ship_date",
            {"denied_columns": {"partsupp.ps_comment"}},
            "resolved",
        ),
        (
            "gross_profit",
            "ship_date",
            {"denied_columns": {"orders.o_orderdate"}},
            "resolved",
        ),
        # Join key between lineitem and orders required only when order_date is active
        (
            "net_revenue",
            "order_date",
            {"denied_columns": {"orders.o_orderkey"}},
            "unavailable",
        ),
        (
            "net_revenue",
            "ship_date",
            {"denied_columns": {"orders.o_orderkey"}},
            "resolved",
        ),
    ],
)
def test_scope_date_role_and_join_key_rbac_fresh_and_inherited(
    metric_ref: str,
    date_role: str | None,
    policy_kwargs: dict[str, set[str]],
    expected_status: str,
) -> None:
    catalog = build_default_resolver_catalog()
    period = PeriodDraft(
        kind="range", start="2031-05-01", end_exclusive="2031-06-01", grain="month"
    )
    fresh = resolve_analysis_intent(
        f"Scope check {metric_ref} {date_role}",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref=metric_ref)],
            period=period,
            date_role=date_role,
        ),
        catalog=catalog,
        **policy_kwargs,
    )
    assert fresh.status == expected_status
    if expected_status == "resolved":
        assert fresh.context is not None
        if date_role is not None:
            assert fresh.context.date_role == date_role
    else:
        assert fresh.context is None

    unrestricted = resolve_analysis_intent(
        f"Unrestricted {metric_ref} {date_role}",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref=metric_ref)],
            period=period,
            date_role=date_role,
        ),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert unrestricted.status == "resolved" and unrestricted.context is not None
    inherited = resolve_analysis_intent(
        "Giữ scope cũ, lọc ship_mode = 'AIR'",
        AnalysisIntentDraft(
            scope_action="inherit",
            filters=[FilterDraft(column="ship_mode", operator="eq", value="AIR")],
        ),
        catalog=catalog,
        inherited_context=unrestricted.context,
        reference_turn_id="turn-base",
        source_id="tpch",
        source_snapshot="snap-v1",
        **policy_kwargs,
    )
    assert inherited.status == expected_status
    if expected_status == "resolved":
        assert inherited.context is not None
        assert inherited.context.date_role == (date_role or "order_date")
    else:
        assert inherited.context is None
        assert inherited.reuse_rejected_reason == "inherited_scope_access_denied"


def test_dimension_bridge_tables_and_post_merge_rbac_fail_closed() -> None:
    catalog = build_default_resolver_catalog()
    period = PeriodDraft(
        kind="range", start="2031-05-01", end_exclusive="2031-06-01", grain="month"
    )

    # customer_segment on net_revenue requires bridge table orders (lineitem -> orders -> customer)
    missing_bridge = resolve_analysis_intent(
        "Net revenue by customer_segment without orders permission",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            date_role="ship_date",
            dimensions=["customer_segment"],
        ),
        catalog=catalog,
        allowed_tables={"lineitem", "customer"},
    )
    assert missing_bridge.status == "unavailable"
    assert missing_bridge.context is None

    # Positive control: order_count + order_date + customer_segment only needs orders + customer
    direct_edge = resolve_analysis_intent(
        "Order count by customer_segment",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=period,
            date_role="order_date",
            dimensions=["customer_segment"],
        ),
        catalog=catalog,
        allowed_tables={"orders", "customer"},
    )
    assert direct_edge.status == "resolved" and direct_edge.context is not None

    # Inheriting allowed context then patching a disallowed date_role or dimension fails closed
    lineitem_only_base = resolve_analysis_intent(
        "Net revenue by ship_date",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            date_role="ship_date",
        ),
        catalog=catalog,
        allowed_tables={"lineitem"},
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert lineitem_only_base.status == "resolved" and lineitem_only_base.context is not None

    patched_order_date = resolve_analysis_intent(
        "Switch date_role to order_date",
        AnalysisIntentDraft(scope_action="inherit", date_role="order_date"),
        catalog=catalog,
        inherited_context=lineitem_only_base.context,
        reference_turn_id="turn-li",
        source_id="tpch",
        source_snapshot="snap-v1",
        allowed_tables={"lineitem"},
    )
    assert patched_order_date.status == "unavailable"

    patched_dim = resolve_analysis_intent(
        "Group by supplier",
        AnalysisIntentDraft(scope_action="inherit", dimensions=["supplier"]),
        catalog=catalog,
        inherited_context=lineitem_only_base.context,
        reference_turn_id="turn-li",
        source_id="tpch",
        source_snapshot="snap-v1",
        allowed_tables={"lineitem"},
    )
    assert patched_dim.status == "unavailable"

    patched_ok = resolve_analysis_intent(
        "Filter ship_mode AIR",
        AnalysisIntentDraft(
            scope_action="inherit",
            filters=[FilterDraft(column="ship_mode", operator="eq", value="AIR")],
        ),
        catalog=catalog,
        inherited_context=lineitem_only_base.context,
        reference_turn_id="turn-li",
        source_id="tpch",
        source_snapshot="snap-v1",
        allowed_tables={"lineitem"},
    )
    assert patched_ok.status == "resolved" and patched_ok.context is not None


@pytest.mark.parametrize(
    ("role_label", "target_table", "target_col", "declared_path"),
    [
        (
            "order_customer",
            "nation",
            "n_name",
            ("lineitem", "orders", "customer", "nation"),
        ),
        (
            "buyer_origin_geo",
            "nation",
            "n_name",
            ("lineitem", "orders", "customer", "nation"),
        ),
        (
            "order_customer",
            "nation",
            "n_comment",
            ("lineitem", "orders", "customer", "nation"),
        ),
        (
            "buyer_origin_geo",
            "nation",
            "n_name",
            ("orders", "customer", "nation"),
        ),
        (
            "buyer_origin_geo",
            "nation",
            "n_comment",
            ("orders", "customer", "nation"),
        ),
        (
            "buyer_origin_geo",
            "region",
            "r_comment",
            ("customer", "nation", "region"),
        ),
    ],
)
def test_dimension_declared_join_path_independent_of_entity_role_name(
    role_label: str,
    target_table: str,
    target_col: str,
    declared_path: tuple[str, ...],
) -> None:
    from src.utils.schema_context import (
        DimensionSpec,
        get_dimensions,
        validate_schema_registry,
    )

    dim_id = f"custom_ordering_{target_table}_{target_col}_dim"
    added = DimensionSpec(
        dimension_id=dim_id,
        vietnamese_name="Chiều tùy chỉnh theo lộ trình đơn hàng",
        table=target_table,
        column=target_col,
        entity_role=role_label,
        join_path=declared_path,
        description="Extended dimension testing structural join_path validation.",
    )
    extended_dims = {**get_dimensions(), dim_id: added}
    validate_schema_registry(dimensions=extended_dims)
    catalog = build_default_resolver_catalog(custom_dimensions=extended_dims)
    period = PeriodDraft(
        kind="range", start="2031-05-01", end_exclusive="2031-06-01", grain="month"
    )

    checks: list[tuple[dict[str, set[str]], str]] = [
        ({"denied_columns": {"customer.c_nationkey"}}, "unavailable"),
        ({"denied_columns": {"c_nationkey"}}, "unavailable"),
        ({"allowed_tables": {"lineitem", "supplier", target_table}}, "unavailable"),
        ({"denied_columns": {"supplier.s_nationkey"}}, "resolved"),
    ]
    unrestricted = resolve_analysis_intent(
        "Unrestricted baseline",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            date_role="ship_date",
            dimensions=[dim_id],
            filters=[FilterDraft(column=dim_id, operator="eq", value="note")],
        ),
        catalog=catalog,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert unrestricted.status == "resolved" and unrestricted.context is not None
    assert unrestricted.context.dimensions == [dim_id]
    assert unrestricted.context.filters[0].column == dim_id

    for policy_kwargs, expected_status in checks:
        fresh = resolve_analysis_intent(
            f"Fresh {dim_id}",
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=period,
                date_role="ship_date",
                dimensions=[dim_id],
            ),
            catalog=catalog,
            **policy_kwargs,
        )
        assert fresh.status == expected_status

        inherited = resolve_analysis_intent(
            "Filter ship_mode AIR",
            AnalysisIntentDraft(
                scope_action="inherit",
                filters=[FilterDraft(column="ship_mode", operator="eq", value="AIR")],
            ),
            catalog=catalog,
            inherited_context=unrestricted.context,
            reference_turn_id="turn-dim-ext",
            source_id="tpch",
            source_snapshot="snap-v1",
            **policy_kwargs,
        )
        assert inherited.status == expected_status
        if expected_status == "unavailable":
            assert inherited.reuse_rejected_reason == "inherited_scope_access_denied"

    # Positive control 1 & cross-metric inheritance:
    # Turn 1 (order_count + order_date) works without lineitem AND preserves dim_id;
    # Turn 2 switching metric to net_revenue retains declared customer path & enforces RBAC.
    allowed_order_tables = set(declared_path) | {"orders", "customer", "nation"}
    order_scoped = resolve_analysis_intent(
        "Order count by custom ordering dim",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=period,
            date_role="order_date",
            dimensions=[dim_id],
        ),
        catalog=catalog,
        allowed_tables=allowed_order_tables,
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert order_scoped.status == "resolved" and order_scoped.context is not None
    assert order_scoped.context.dimensions == [dim_id]

    switched_blocked = resolve_analysis_intent(
        "Switch metric to net_revenue",
        AnalysisIntentDraft(
            scope_action="inherit",
            metrics=[MetricDraft(metric_ref="net_revenue")],
            date_role="ship_date",
        ),
        catalog=catalog,
        inherited_context=order_scoped.context,
        reference_turn_id="turn-order-dim",
        source_id="tpch",
        source_snapshot="snap-v1",
        denied_columns={"customer.c_nationkey"},
    )
    assert switched_blocked.status == "unavailable"

    switched_ok = resolve_analysis_intent(
        "Switch metric to net_revenue with full permission",
        AnalysisIntentDraft(
            scope_action="inherit",
            metrics=[MetricDraft(metric_ref="net_revenue")],
            date_role="ship_date",
        ),
        catalog=catalog,
        inherited_context=order_scoped.context,
        reference_turn_id="turn-order-dim",
        source_id="tpch",
        source_snapshot="snap-v1",
        denied_columns={"supplier.s_nationkey"},
    )
    assert switched_ok.status == "resolved" and switched_ok.context is not None
    assert switched_ok.context.dimensions == [dim_id]

    # Positive control 2: inventory_value (partsupp) trims redundant finer-grain lineitem prefix
    # even when entity_role label is unrelated to table names
    vendor_dims = {
        **get_dimensions(),
        "supplier_nation": DimensionSpec(
            dimension_id="supplier_nation",
            vietnamese_name="Quốc gia nhà cung cấp",
            table="nation",
            column="n_name",
            entity_role="vendor_origin",
            join_path=("lineitem", "supplier", "nation"),
            description="Renamed role label on supplier geography path.",
        ),
    }
    validate_schema_registry(dimensions=vendor_dims)
    vendor_catalog = build_default_resolver_catalog(custom_dimensions=vendor_dims)
    inv_scoped = resolve_analysis_intent(
        "Inventory by supplier_nation without lineitem",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="inventory_value")],
            dimensions=["supplier_nation"],
        ),
        catalog=vendor_catalog,
        allowed_tables={"partsupp", "supplier", "nation"},
    )
    assert inv_scoped.status == "resolved" and inv_scoped.context is not None

    # Built-in customer vs supplier geography role enforcement remains exact
    cust_geo_denied = resolve_analysis_intent(
        "Customer nation with denied c_nationkey",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            date_role="ship_date",
            dimensions=["customer_nation"],
        ),
        catalog=catalog,
        denied_columns={"customer.c_nationkey"},
    )
    assert cust_geo_denied.status == "unavailable"

    supp_geo_ok = resolve_analysis_intent(
        "Supplier nation with denied c_nationkey",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
            date_role="ship_date",
            dimensions=["supplier_nation"],
        ),
        catalog=catalog,
        denied_columns={"customer.c_nationkey"},
    )
    assert supp_geo_ok.status == "resolved"


@pytest.mark.parametrize(
    (
        "metric_expr",
        "alias_dim",
        "physical_col",
        "minimal_tables",
        "missing_bridge_tables",
        "required_denials",
        "unused_denials",
    ),
    [
        (
            "COUNT(DISTINCT n_nationkey)",
            "customer_segment",
            "customer.c_mktsegment",
            {"nation", "customer"},
            {"customer"},
            ("customer.c_nationkey",),
            ("supplier.s_nationkey", "lineitem.l_orderkey"),
        ),
        (
            "COUNT(DISTINCT r_regionkey)",
            "customer_segment",
            "customer.c_mktsegment",
            {"region", "nation", "customer"},
            {"region", "customer"},
            ("customer.c_nationkey", "nation.n_regionkey"),
            ("supplier.s_nationkey", "lineitem.l_orderkey"),
        ),
        (
            "COUNT(DISTINCT n_nationkey)",
            "supplier",
            "supplier.s_name",
            {"nation", "supplier"},
            {"supplier"},
            ("supplier.s_nationkey",),
            ("customer.c_nationkey", "lineitem.l_suppkey"),
        ),
        (
            "COUNT(DISTINCT c_custkey)",
            "order_priority",
            "orders.o_orderpriority",
            {"customer", "orders"},
            {"orders"},
            ("orders.o_custkey", "customer.c_custkey"),
            ("lineitem.l_orderkey", "supplier.s_nationkey"),
        ),
    ],
)
def test_adhoc_metric_anchor_dimension_alias_and_physical_column_parity(
    metric_expr: str,
    alias_dim: str,
    physical_col: str,
    minimal_tables: set[str],
    missing_bridge_tables: set[str],
    required_denials: tuple[str, ...],
    unused_denials: tuple[str, ...],
) -> None:
    catalog = build_default_resolver_catalog()
    period = PeriodDraft(kind="all_available")

    baselines: dict[str, object] = {}
    for dim_ref in (alias_dim, physical_col):
        unrestricted = resolve_analysis_intent(
            f"Adhoc baseline for {dim_ref}",
            AnalysisIntentDraft(
                metrics=[MetricDraft(expression=metric_expr)],
                period=period,
                dimensions=[dim_ref],
            ),
            catalog=catalog,
            source_id="tpch",
            source_snapshot="snap-v1",
        )
        assert unrestricted.status == "resolved" and unrestricted.context is not None
        assert unrestricted.context.dimensions == [physical_col]
        baselines[dim_ref] = unrestricted.context

    policy_matrix: list[tuple[dict[str, set[str]], str]] = [
        ({"allowed_tables": minimal_tables}, "resolved"),
        ({"allowed_tables": missing_bridge_tables}, "unavailable"),
        *[({"denied_columns": {col}}, "unavailable") for col in required_denials],
        *[({"denied_columns": {col}}, "resolved") for col in unused_denials],
    ]

    for policy_kwargs, expected_status in policy_matrix:
        results: dict[str, tuple[str, list[str] | None, str | None]] = {}
        for dim_ref in (alias_dim, physical_col):
            fresh = resolve_analysis_intent(
                f"Fresh {metric_expr} by {dim_ref}",
                AnalysisIntentDraft(
                    metrics=[MetricDraft(expression=metric_expr)],
                    period=period,
                    dimensions=[dim_ref],
                ),
                catalog=catalog,
                **policy_kwargs,
            )
            assert fresh.status == expected_status
            results[f"fresh:{dim_ref}"] = (
                fresh.status,
                fresh.context.dimensions if fresh.context else None,
                fresh.reuse_rejected_reason,
            )

            inherited = resolve_analysis_intent(
                "Add top 5 sort",
                AnalysisIntentDraft(
                    scope_action="inherit",
                    top_n=5,
                ),
                catalog=catalog,
                inherited_context=baselines[dim_ref],
                reference_turn_id="turn-adhoc-base",
                source_id="tpch",
                source_snapshot="snap-v1",
                **policy_kwargs,
            )
            assert inherited.status == expected_status
            if expected_status == "unavailable":
                assert inherited.reuse_rejected_reason == "inherited_scope_access_denied"
            results[f"inherited:{dim_ref}"] = (
                inherited.status,
                inherited.context.dimensions if inherited.context else None,
                inherited.reuse_rejected_reason,
            )

        assert results[f"fresh:{alias_dim}"][:2] == results[f"fresh:{physical_col}"][:2]
        assert results[f"inherited:{alias_dim}"] == results[f"inherited:{physical_col}"]


def test_adhoc_metric_anchor_preserves_multi_role_and_custom_declared_paths() -> None:
    from src.utils.schema_context import (
        DimensionSpec,
        get_dimensions,
        validate_schema_registry,
    )

    custom_dims = {
        **get_dimensions(),
        "ordering_customer_nation": DimensionSpec(
            dimension_id="ordering_customer_nation",
            vietnamese_name="Quốc gia khách đặt hàng",
            table="nation",
            column="n_name",
            entity_role="order_customer",
            join_path=("lineitem", "orders", "customer", "nation"),
            description="Customer nation reachable via orders without customer prefix in role label.",
        ),
        "part_catalog_supplier": DimensionSpec(
            dimension_id="part_catalog_supplier",
            vietnamese_name="Nhà cung cấp theo danh mục sản phẩm",
            table="supplier",
            column="s_name",
            entity_role="part_catalog_supplier",
            join_path=("lineitem", "part", "partsupp", "supplier"),
            description="Custom one_to_many bridge through partsupp.",
        ),
    }
    validate_schema_registry(dimensions=custom_dims)
    catalog = build_default_resolver_catalog(custom_dimensions=custom_dims)
    all_avail = PeriodDraft(kind="all_available")

    # 1. Supplier ad-hoc anchor + customer-role nation MUST NOT shortcut supplier -> nation
    for dim_id in ("customer_nation", "ordering_customer_nation"):
        full_cust_path_tables = {"supplier", "lineitem", "orders", "customer", "nation"}
        base = resolve_analysis_intent(
            f"Suppliers vs {dim_id}",
            AnalysisIntentDraft(
                metrics=[MetricDraft(expression="COUNT(DISTINCT s_suppkey)")],
                period=all_avail,
                dimensions=[dim_id],
            ),
            catalog=catalog,
            allowed_tables=full_cust_path_tables,
            denied_columns={"supplier.s_nationkey"},
            source_id="tpch",
            source_snapshot="snap-v1",
        )
        assert base.status == "resolved" and base.context is not None
        assert base.context.dimensions == [dim_id]

        for blocked_policy in (
            {"allowed_tables": {"supplier", "nation"}},
            {"denied_columns": {"customer.c_nationkey"}},
            {"denied_columns": {"lineitem.l_suppkey"}},
            {"denied_columns": {"orders.o_custkey"}},
        ):
            fresh_blk = resolve_analysis_intent(
                f"Blocked {dim_id}",
                AnalysisIntentDraft(
                    metrics=[MetricDraft(expression="COUNT(DISTINCT s_suppkey)")],
                    period=all_avail,
                    dimensions=[dim_id],
                ),
                catalog=catalog,
                **blocked_policy,
            )
            assert fresh_blk.status == "unavailable"

            inh_blk = resolve_analysis_intent(
                "Add top 10",
                AnalysisIntentDraft(scope_action="inherit", top_n=10),
                catalog=catalog,
                inherited_context=base.context,
                reference_turn_id="turn-supp-cust-geo",
                source_id="tpch",
                source_snapshot="snap-v1",
                **blocked_policy,
            )
            assert inh_blk.status == "unavailable"
            assert inh_blk.reuse_rejected_reason == "inherited_scope_access_denied"

    # 2. Direct geography ad-hoc anchors on multi-role customer_nation / supplier_nation
    cust_nat_region = resolve_analysis_intent(
        "Distinct regions by customer_nation",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="COUNT(DISTINCT r_regionkey)")],
            period=all_avail,
            dimensions=["customer_nation"],
        ),
        catalog=catalog,
        allowed_tables={"region", "nation", "customer"},
        denied_columns={"supplier.s_nationkey"},
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert cust_nat_region.status == "resolved" and cust_nat_region.context is not None
    assert cust_nat_region.context.dimensions == ["customer_nation"]

    cust_nat_denied = resolve_analysis_intent(
        "Distinct nations by customer_nation denied c_nationkey",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="COUNT(DISTINCT n_nationkey)")],
            period=all_avail,
            dimensions=["customer_nation"],
        ),
        catalog=catalog,
        denied_columns={"customer.c_nationkey"},
    )
    assert cust_nat_denied.status == "unavailable"

    supp_nat_ok = resolve_analysis_intent(
        "Distinct nations by supplier_nation denied c_nationkey",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="COUNT(DISTINCT n_nationkey)")],
            period=all_avail,
            dimensions=["supplier_nation"],
        ),
        catalog=catalog,
        allowed_tables={"nation", "supplier"},
        denied_columns={"customer.c_nationkey"},
    )
    assert supp_nat_ok.status == "resolved" and supp_nat_ok.context is not None
    assert supp_nat_ok.context.dimensions == ["supplier_nation"]

    # 3. Multi-turn switch from ad-hoc COUNT(DISTINCT n_nationkey) to net_revenue retains customer_nation
    switched_blocked = resolve_analysis_intent(
        "Switch metric to net_revenue",
        AnalysisIntentDraft(
            scope_action="inherit",
            metrics=[MetricDraft(metric_ref="net_revenue")],
        ),
        catalog=catalog,
        inherited_context=cust_nat_region.context,
        reference_turn_id="turn-geo-switch",
        source_id="tpch",
        source_snapshot="snap-v1",
        allowed_tables={"region", "nation", "customer"},
    )
    assert switched_blocked.status == "unavailable"

    switched_ok = resolve_analysis_intent(
        "Switch metric to net_revenue with lineitem orders",
        AnalysisIntentDraft(
            scope_action="inherit",
            metrics=[MetricDraft(metric_ref="net_revenue")],
        ),
        catalog=catalog,
        inherited_context=cust_nat_region.context,
        reference_turn_id="turn-geo-switch",
        source_id="tpch",
        source_snapshot="snap-v1",
        denied_columns={"supplier.s_nationkey"},
    )
    assert switched_ok.status == "resolved" and switched_ok.context is not None
    assert switched_ok.context.dimensions == ["customer_nation"]

    # 4. Custom one_to_many bridge dimension attaches at part without pulling in lineitem
    part_bridge_ok = resolve_analysis_intent(
        "Distinct parts by part_catalog_supplier",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="COUNT(DISTINCT p_partkey)")],
            period=all_avail,
            dimensions=["part_catalog_supplier"],
        ),
        catalog=catalog,
        allowed_tables={"part", "partsupp", "supplier"},
        source_id="tpch",
        source_snapshot="snap-v1",
    )
    assert part_bridge_ok.status == "resolved" and part_bridge_ok.context is not None
    assert part_bridge_ok.context.dimensions == ["part_catalog_supplier"]

    part_bridge_denied = resolve_analysis_intent(
        "Distinct parts by part_catalog_supplier denied ps_suppkey",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="COUNT(DISTINCT p_partkey)")],
            period=all_avail,
            dimensions=["part_catalog_supplier"],
        ),
        catalog=catalog,
        denied_columns={"partsupp.ps_suppkey"},
    )
    assert part_bridge_denied.status == "unavailable"

    # 5. Incomplete draft (missing period) preserves RBAC parity between alias and physical column
    for dim_ref in ("customer_segment", "customer.c_mktsegment"):
        incomplete_denied = resolve_analysis_intent(
            f"Incomplete draft RBAC parity for {dim_ref}",
            AnalysisIntentDraft(
                metrics=[MetricDraft(expression="COUNT(DISTINCT n_nationkey)")],
                period=None,
                dimensions=[dim_ref],
            ),
            catalog=catalog,
            allowed_tables={"nation", "customer"},
            denied_columns={"customer.c_nationkey"},
        )
        assert incomplete_denied.status == "unavailable"

    # 6. Multi-table ad-hoc expression anchors at finest grain without lineitem detour
    multi_tbl_ok = resolve_analysis_intent(
        "Total order amount joined with customer attribute by order_priority",
        AnalysisIntentDraft(
            metrics=[
                MetricDraft(expression="SUM(o_totalprice + (c_custkey * 0))")
            ],
            period=all_avail,
            dimensions=["order_priority"],
        ),
        catalog=catalog,
        allowed_tables={"customer", "orders"},
    )
    assert multi_tbl_ok.status == "resolved" and multi_tbl_ok.context is not None
    assert multi_tbl_ok.context.dimensions == ["orders.o_orderpriority"]

    # 7. Custom ordering_customer_nation works cleanly with nation ad-hoc anchor & preserves ID
    custom_nation_anchor = resolve_analysis_intent(
        "Distinct nations by ordering_customer_nation",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="COUNT(DISTINCT n_nationkey)")],
            period=all_avail,
            dimensions=["ordering_customer_nation"],
        ),
        catalog=catalog,
        allowed_tables={"nation", "customer"},
        denied_columns={"supplier.s_nationkey"},
    )
    assert custom_nation_anchor.status == "resolved" and custom_nation_anchor.context is not None
    assert custom_nation_anchor.context.dimensions == ["ordering_customer_nation"]


def test_sample_floor_normalizes_line_counter_aliases_and_checks_table_rbac() -> None:
    """Line-counter aliases normalize to line_count and enforce lineitem table RBAC."""
    catalog = build_default_resolver_catalog()
    q1_1995 = PeriodDraft(
        kind="range",
        start="1995-01-01",
        end_exclusive="1995-04-01",
        grain="quarter",
    )

    for alias in ("lineitem", "lineitems", "delivery_lines"):
        resolved = resolve_analysis_intent(
            f"Tỷ lệ giao trễ Q1 1995 với tối thiểu 100 {alias}",
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="late_delivery_rate")],
                period=q1_1995,
                dimensions=["supplier_nation"],
                sample_floor=SampleFloorDraft(
                    metric_or_column=alias,
                    operator="gte",
                    min_count=100,
                ),
            ),
            catalog=catalog,
        )
        assert resolved.status == "resolved"
        assert resolved.context is not None
        assert resolved.context.sample_floor is not None
        assert resolved.context.sample_floor.metric_or_column == "line_count"

    blocked = resolve_analysis_intent(
        "Count orders with line_count floor when lineitem is blocked",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=q1_1995,
            sample_floor=SampleFloorDraft(
                metric_or_column="lineitem",
                operator="gte",
                min_count=100,
            ),
        ),
        catalog=catalog,
        allowed_tables={"orders"},
    )
    assert blocked.status != "resolved"
    assert blocked.context is None
