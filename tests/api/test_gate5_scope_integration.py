"""Cross-gate tests for role-aware geographic filters."""

from datetime import date

import pytest

from src.agents.analytics.intent import (
    build_default_resolver_catalog,
    resolve_analysis_intent,
)
from src.agents.analytics.verification import verify_sql_pre_execution
from src.agents.analytics.verification_core.post_execution import (
    verify_post_execution_sync,
)
from src.models.analysis import (
    AnalysisContext,
    AnalysisIntentDraft,
    FilterDraft,
    MetricDraft,
    PeriodDraft,
    ResolvedSampleFloor,
)
from src.models.artifacts import QueryArtifact


def scope_for(role: str, operator: str = "eq") -> AnalysisContext:
    resolved = resolve_analysis_intent(
        f"Doanh thu thuần theo khu vực {role} năm 1996, chỉ EUROPE",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1996-01-01", end_exclusive="1997-01-01", grain="year"),
            dimensions=[f"{role}_region"],
            filters=[FilterDraft(column=f"{role}_region", operator=operator, value="EUROPE")],
        ),
        catalog=build_default_resolver_catalog(),
        denied_columns={"c_phone", "c_address", "c_acctbal", "s_phone", "s_address", "s_acctbal"},
        business_reference_date=date(1995, 7, 1),
    )
    assert resolved.context is not None
    return resolved.context


def scoped_sql(role: str, predicate: str = "r.r_name = 'EUROPE'") -> str:
    geography = (
        "FROM customer c JOIN orders o ON c.c_custkey = o.o_custkey "
        "JOIN lineitem l ON o.o_orderkey = l.l_orderkey "
        "JOIN nation n ON c.c_nationkey = n.n_nationkey"
        if role == "customer"
        else "FROM lineitem l JOIN orders o ON o.o_orderkey = l.l_orderkey "
        "JOIN supplier s ON l.l_suppkey = s.s_suppkey "
        "JOIN nation n ON s.s_nationkey = n.n_nationkey"
    )
    return f"""
    SELECT r.r_name AS {role}_region, SUM(l.l_extendedprice * (1 - l.l_discount)) AS revenue
    {geography} JOIN region r ON n.n_regionkey = r.r_regionkey
    WHERE o.o_orderdate >= DATE '1996-01-01' AND o.o_orderdate < DATE '1997-01-01'
      AND ({predicate})
    GROUP BY r.r_name
    """


@pytest.mark.parametrize("role", ["customer", "supplier"])
def test_filtered_region_has_proven_scope(role: str) -> None:
    result = verify_sql_pre_execution(scoped_sql(role), scope_for(role))
    assert result.is_accepted and result.proof_level in {"proven_match", "equivalent_match"}, [
        finding.code for finding in result.findings
    ]


@pytest.mark.parametrize(
    "case",
    [
        "wrong_value",
        "missing",
        "or_widened",
        "wrong_key",
        "wrong_role",
        "wrong_alias",
        "left_join",
        "shared_nation",
        "extra_on",
        "renamed_columns",
    ],
)
def test_region_filter_requires_unambiguous_lineage(case: str) -> None:
    predicates = {
        "wrong_value": "r.r_name = 'ASIA'",
        "missing": "TRUE",
        "or_widened": "r.r_name = 'EUROPE' OR r.r_name = 'ASIA'",
    }
    sql = scoped_sql("customer", predicates.get(case, "r.r_name = 'EUROPE'"))
    if case == "wrong_key":
        sql = sql.replace("c.c_nationkey = n.n_nationkey", "c.c_custkey = n.n_nationkey")
    elif case == "wrong_role":
        sql = scoped_sql("supplier")
    elif case == "wrong_alias":
        sql = sql.replace("r.r_name = 'EUROPE'", "n.r_name = 'EUROPE'")
    elif case == "left_join":
        sql = sql.replace("JOIN nation n", "LEFT JOIN nation n")
    elif case == "renamed_columns":
        sql = sql.replace("JOIN nation n", "JOIN nation n(n_nationkey, n_name, n_regionkey, n_comment)")
    elif case == "shared_nation":
        sql = sql.replace(
            "JOIN nation n ON c.c_nationkey = n.n_nationkey",
            "JOIN supplier s ON l.l_suppkey = s.s_suppkey "
            "JOIN nation n ON c.c_nationkey = n.n_nationkey AND s.s_nationkey = n.n_nationkey",
        )
    elif case == "extra_on":
        sql = sql.replace(
            "c.c_nationkey = n.n_nationkey",
            "c.c_nationkey = n.n_nationkey AND n.n_name = 'FRANCE'",
        )
    result = verify_sql_pre_execution(sql, scope_for("customer"))
    assert not result.is_accepted, (result.proof_level, [f.code for f in result.findings])


def test_region_negative_equality_preserves_scope() -> None:
    context = scope_for("customer", "neq")
    good = verify_sql_pre_execution(scoped_sql("customer", "r.r_name <> 'EUROPE'"), context)
    bad = verify_sql_pre_execution(scoped_sql("customer", "r.r_name = 'EUROPE'"), context)
    assert good.is_accepted and good.proof_level in {"proven_match", "equivalent_match"}
    assert not bad.is_accepted


def test_region_non_equality_does_not_claim_proof() -> None:
    result = verify_sql_pre_execution(
        scoped_sql("customer", "r.r_name > 'EUROPE'"), scope_for("customer", "gt")
    )
    assert result.proof_level not in {"proven_match", "equivalent_match"}


@pytest.mark.parametrize(
    "change",
    [
        lambda sql: sql.replace("JOIN nation n", "JOIN nation n TABLESAMPLE RESERVOIR(1 ROWS)"),
        lambda sql: sql.replace("JOIN lineitem l", "JOIN lineitem l TABLESAMPLE RESERVOIR(1 ROWS)"),
        lambda sql: sql.replace("FROM customer c", "FROM customer c TABLESAMPLE RESERVOIR(1 ROWS)"),
        lambda sql: sql.replace("JOIN region r", "JOIN region r TABLESAMPLE RESERVOIR(1 ROWS)"),
        lambda sql: sql + " USING SAMPLE 10 PERCENT",
        lambda sql: sql + " HAVING r.r_name = 'ASIA'",
        lambda sql: sql + " OFFSET 1",
    ],
    ids=["sample_nation", "sample_lineitem", "sample_customer", "sample_region",
         "sample_select", "unrequested_having", "offset"],
)
def test_geographic_scope_rejects_unrequested_row_reduction(change) -> None:
    result = verify_sql_pre_execution(change(scoped_sql("customer")), scope_for("customer"))
    assert not result.is_accepted, (result.proof_level, [f.code for f in result.findings])


@pytest.mark.parametrize(
    "having",
    [
        "COUNT(*) >= 2 AND r.r_name = 'ASIA'",
        "COUNT(*) >= 2 AND COUNT(*) > 30",
        "2 >= COUNT(*)",
        "SUM(l.l_extendedprice) >= 2",
        "COUNT(DISTINCT l.l_orderkey) >= 2",
        "COUNT(* EXCLUDE (l.l_discount)) >= 2",
        "COUNT(*) >= 2 OR r.r_name = 'ASIA'",
        "COUNT(*) >= 2.9",
    ],
)
def test_geographic_sample_floor_requires_entire_having(having: str) -> None:
    context = scope_for("customer").model_copy(update={
        "sample_floor": ResolvedSampleFloor(metric_or_column="lineitem", operator="gte", min_count=2)
    })
    result = verify_sql_pre_execution(scoped_sql("customer") + f" HAVING {having}", context)
    assert not result.is_accepted, (result.proof_level, [f.code for f in result.findings])


@pytest.mark.parametrize("having", ["COUNT(*) >= 2", "2 <= COUNT(*)"])
def test_geographic_sample_floor_accepts_exact_line_count(having: str) -> None:
    context = scope_for("supplier").model_copy(update={
        "sample_floor": ResolvedSampleFloor(metric_or_column="lineitem", operator="gte", min_count=2)
    })
    result = verify_sql_pre_execution(scoped_sql("supplier") + f" HAVING {having}", context)
    assert result.is_accepted and result.proof_level in {"proven_match", "equivalent_match"}


def test_geographic_sample_floor_checks_target_and_strictness() -> None:
    context = scope_for("customer").model_copy(update={
        "sample_floor": ResolvedSampleFloor(metric_or_column="line_count", operator="gt", min_count=2)
    })
    sql = scoped_sql("customer")
    assert verify_sql_pre_execution(sql + " HAVING COUNT(*) > 2", context).proof_level == "proven_match"
    assert not verify_sql_pre_execution(sql + " HAVING COUNT(*) >= 2", context).is_accepted
    assert not verify_sql_pre_execution(sql, context).is_accepted
    wrong_target = context.model_copy(update={
        "sample_floor": ResolvedSampleFloor(metric_or_column="order_count", operator="gt", min_count=2)
    })
    assert not verify_sql_pre_execution(sql + " HAVING COUNT(*) > 2", wrong_target).is_accepted


def test_geographic_sampled_result_cannot_be_a_verified_fact() -> None:
    context = scope_for("customer")
    sql = scoped_sql("customer").replace(
        "JOIN nation n", "JOIN nation n TABLESAMPLE RESERVOIR(1 ROWS)"
    )
    artifact = QueryArtifact(
        sql=sql,
        status="SUCCESS",
        columns=["customer_region", "revenue"],
        data=[{"customer_region": "EUROPE", "revenue": "10.00"}],
        row_count=1,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={"customer_region": {"type": "string"}, "revenue": {"type": "decimal"}},
    )
    control = artifact.model_copy(update={
        "sql": scoped_sql("customer"),
        "data": [{"customer_region": "EUROPE", "revenue": "20.00"}],
    })
    control_verification, _, _ = verify_post_execution_sync([control], context)
    assert any(fact.verdict == "verified" for fact in control_verification.facts)
    verification, _, _ = verify_post_execution_sync([artifact], context)
    assert not any(fact.verdict == "verified" for fact in verification.facts)
