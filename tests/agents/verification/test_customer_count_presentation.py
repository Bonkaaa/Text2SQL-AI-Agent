from decimal import Decimal

import sqlglot
from sqlglot import exp

from src.agents.analytics.intent import resolve_analysis_intent
from src.agents.analytics.intent_resolution.catalog import (
    build_default_resolver_catalog,
)
from src.agents.analytics.intent_resolution.metrics import _resolve_metric_draft
from src.agents.analytics.verification_core.artifact_processing import (
    _metric_fact_presentation,
)
from src.agents.analytics.verification_core.metric_proofs import (
    _verify_single_metric_expr,
)
from src.models.analysis import AnalysisIntentDraft, MetricDraft
from src.utils.schema_context import get_semantic_metrics


def test_customer_count_resolves_and_formats_as_count() -> None:
    catalog = build_default_resolver_catalog()
    for expression in (
        "COUNT(DISTINCT customer.c_custkey)",
        "COUNT(customer.c_custkey)",
        "COUNT(c_custkey)",
        "COUNT(*)",
    ):
        ref, _ = _resolve_metric_draft(
            MetricDraft(expression=expression, label="Số khách hàng"),
            catalog,
            allowed_tables=None,
            denied_columns=None,
            fallback_anchor_table="customer",
            allow_key_count=True,
        )
        assert ref.metric_id == "customer_count"
        assert ref.definition_source == "catalog"
        assert (
            _metric_fact_presentation(Decimal(15000), ref.metric_id, get_semantic_metrics())[-1]
            == "count"
        )

    non_key_ref, _ = _resolve_metric_draft(
        MetricDraft(expression="COUNT(c_nationkey)", label="Số quốc gia"),
        catalog,
        allowed_tables=None,
        denied_columns=None,
        fallback_anchor_table="customer",
        allow_key_count=True,
    )
    assert non_key_ref.metric_id.startswith("user_expr_")


def test_customer_count_star_uses_explicit_entity_scope() -> None:
    result = resolve_analysis_intent(
        "Có bao nhiêu khách hàng trong toàn bộ dữ liệu hiện có? "
        "Đếm tất cả khách hàng trong bảng customer, không lọc theo thời gian.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="COUNT(*)", label="Số khách hàng")]
        ),
        catalog=build_default_resolver_catalog(),
    )
    assert result.status == "resolved"
    assert result.context is not None
    assert result.context.metrics[0].metric_id == "customer_count"

    ambiguous = resolve_analysis_intent(
        "Đếm số khách hàng và nhà cung cấp trong dữ liệu.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="COUNT(*)", label="Số lượng")]
        ),
        catalog=build_default_resolver_catalog(),
    )
    assert ambiguous.status != "resolved"


def test_customer_count_proof_rejects_join_and_wrong_key() -> None:
    def proof(sql: str) -> str:
        select = sqlglot.parse_one(sql, read="duckdb")
        assert isinstance(select, exp.Select)
        expr = select.expressions[0]
        return _verify_single_metric_expr(expr, expr, "customer_count", select, {})

    assert proof("SELECT COUNT(DISTINCT c.c_custkey) FROM customer c") == "match"
    assert proof("SELECT COUNT(c.c_custkey) FROM customer c") == "match"
    assert proof("SELECT COUNT(customer.c_custkey) FROM customer") == "match"
    assert proof("SELECT COUNT(*) FROM customer c") == "match"
    assert (
        proof(
            "SELECT COUNT(c.c_custkey) AS total_customers "
            "FROM customer AS c LIMIT 1000"
        )
        == "match"
    )
    assert proof("SELECT ROUND(COUNT(DISTINCT c.c_custkey), -4) FROM customer c") == "unverifiable"
    assert proof("SELECT COALESCE(COUNT(DISTINCT c.c_custkey), 100) FROM customer c") == "unverifiable"
    assert proof("SELECT COUNT(DISTINCT c.c_nationkey) FROM customer c") == "contradiction"
    assert proof("SELECT COUNT(DISTINCT c.c_custkey) FROM customer c JOIN orders o ON o.o_custkey=c.c_custkey") == "unverifiable"
    assert proof("SELECT COUNT(DISTINCT c.c_custkey) FROM customer c USING SAMPLE 10%") == "unverifiable"
    assert proof("SELECT COUNT(DISTINCT c.c_custkey) FROM customer c(real_key, c_custkey)") == "unverifiable"
    assert proof("SELECT COUNT(DISTINCT c.c_custkey) FROM customer c WHERE c.c_nationkey=1") == "unverifiable"
    assert proof("SELECT COUNT(DISTINCT c.c_custkey) FROM customer c GROUP BY c.c_nationkey LIMIT 1") == "unverifiable"
    assert proof("SELECT COUNT(c.c_nationkey) FROM customer c") == "contradiction"
