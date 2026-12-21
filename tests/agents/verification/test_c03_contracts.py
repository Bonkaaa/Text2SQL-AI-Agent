"""Regression tests for the generalized C03 contract fixes."""

from __future__ import annotations

import pytest
import sqlglot

from evals.gemini_request_budget import PacingDelay, RequestLedger
from evals.self_service_runner import _response_date_roles
from evals.self_service_worker import _exception_event_type
from src.agents.analytics.intent import build_default_resolver_catalog
from src.agents.analytics.intent_resolution.catalog import (
    _question_geographic_dimension,
)
from src.agents.analytics.query_budget import sha256_sql
from src.agents.analytics.response_synthesizer import _contribution_ordered_rows
from src.agents.analytics.verification_core.narrative import (
    validate_and_reconcile_narrative,
)
from src.agents.analytics.verification_core.pre_execution import (
    verify_sql_pre_execution,
)
from src.agents.analytics.verification_core.sql_scope import (
    _bind_geographic_filter_columns,
)
from src.models.analysis import (
    AnalysisIntentDraft,
    AnalysisVerification,
    ArtifactCoverageLineage,
    FilterDraft,
    MetricDraft,
    ObjectiveDraft,
    PeriodDraft,
    VerifiedFact,
)
from src.models.artifacts import QueryArtifact, ResponsePackage
from src.models.rbac import UserContext
from src.utils.date_role_evidence import explicit_period_cues, has_grounded_date_role
from src.utils.response_projection import project_stored_payload_for_user
from src.utils.verification_provenance import derived_period_table_is_bound
from tests.agents.verification._support import _resolve_scope


def test_orders_geography_suffix_and_wrong_role():
    resolved = _resolve_scope(
        "Đếm đơn của khách ở vùng EUROPE năm 1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=PeriodDraft(
                kind="range",
                start="1995-01-01",
                end_exclusive="1996-01-01",
                grain="year",
            ),
            filters=[
                FilterDraft(column="customer_region", operator="eq", value="EUROPE")
            ],
        ),
    )
    assert resolved.context is not None
    sql = "SELECT COUNT(*) FROM orders o JOIN customer c ON o.o_custkey=c.c_custkey JOIN nation n ON c.c_nationkey=n.n_nationkey JOIN region r ON n.n_regionkey=r.r_regionkey WHERE r.r_name='EUROPE'"
    _, ok = _bind_geographic_filter_columns(sqlglot.parse_one(sql), resolved.context)
    assert ok
    reversed_from = "SELECT COUNT(*) FROM customer c JOIN orders o ON o.o_custkey=c.c_custkey JOIN nation n ON c.c_nationkey=n.n_nationkey JOIN region r ON n.n_regionkey=r.r_regionkey WHERE r.r_name='EUROPE'"
    assert _bind_geographic_filter_columns(
        sqlglot.parse_one(reversed_from), resolved.context
    )[1]
    wrong_role = reversed_from.replace("c.c_nationkey=n.n_nationkey", "o.o_orderkey=n.n_nationkey")
    assert not _bind_geographic_filter_columns(
        sqlglot.parse_one(wrong_role), resolved.context
    )[1]
    bad = sql.replace("c.c_nationkey", "c.c_custkey")
    assert not _bind_geographic_filter_columns(
        sqlglot.parse_one(bad), resolved.context
    )[1]


def test_shared_geographic_column_uses_named_entity_role():
    resolved = _resolve_scope(
        "Đếm đơn theo phân khúc của khách thuộc ASIA năm 1995.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"),
            filters=[FilterDraft(column="r_name", operator="eq", value="ASIA")],
            dimensions=["c_mktsegment"],
        ),
    )
    assert resolved.context is not None
    assert resolved.context.filters[0].column == "customer_region"
    resolved = _resolve_scope(
        "Giá trị tồn kho theo nước nhà cung cấp.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="inventory_value")], dimensions=["n_name"]
        ),
    )
    assert resolved.context is not None
    assert resolved.context.dimensions == ["supplier_nation"]
    assert _question_geographic_dimension(
        "n_name",
        build_default_resolver_catalog(),
        "Doanh thu theo nhà cung cấp, không tính khách hàng ở FRANCE.",
    ) == "n_name"


def test_catalog_default_and_event_resolve_date_scope():
    period = PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year")
    resolved = _resolve_scope(
        "Xếp nhà cung cấp năm 1995. Quy ước giao trễ là ngày nhận hàng sau ngày cam kết.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="late_delivery_rate")],
            period=period,
        ),
    )
    assert resolved.context is not None
    assert resolved.context.date_role == "receipt_date"
    resolved = _resolve_scope(
        "Doanh thu của hàng xuất trong năm 1995.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=period,
        ),
    )
    assert resolved.context is not None
    assert resolved.context.date_role == "ship_date"


def test_time_series_rejects_scalar_total():
    resolved = _resolve_scope(
        "Doanh thu thuần từng tháng năm 1995.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="month"),
            objectives=[ObjectiveDraft(kind="time_series", description="Doanh thu từng tháng")],
        ),
    )
    assert resolved.context is not None
    sql = "SELECT SUM(l_extendedprice * (1-l_discount)) AS net_revenue FROM lineitem JOIN orders ON l_orderkey=o_orderkey WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1996-01-01'"
    result = verify_sql_pre_execution(sql, resolved.context)
    assert "MISSING_TIME_SERIES_PROJECTION" in {f.code for f in result.findings}
    grouped = sql.replace("SELECT SUM", "SELECT DATE_TRUNC('month', o_orderdate) AS bucket, SUM") + " GROUP BY 1"
    assert "MISSING_TIME_SERIES_PROJECTION" not in {
        f.code for f in verify_sql_pre_execution(grouped, resolved.context).findings
    }
    cast = grouped.replace(
        "DATE_TRUNC('month', o_orderdate)", "CAST(DATE_TRUNC('month', o_orderdate) AS DATE)"
    )
    assert "MISSING_TIME_SERIES_PROJECTION" not in {
        f.code for f in verify_sql_pre_execution(cast, resolved.context).findings
    }
    for extra in ("o_orderdate", "l_shipdate"):
        oversplit = grouped + ", " + extra
        assert "MISSING_TIME_SERIES_PROJECTION" not in {
            f.code for f in verify_sql_pre_execution(oversplit, resolved.context).findings
        }
    extracted = sql.replace(
        "SELECT SUM", "SELECT EXTRACT(YEAR FROM o_orderdate) AS yr, "
        "EXTRACT(MONTH FROM o_orderdate) AS mo, SUM"
    ) + " GROUP BY 1, 2"
    assert verify_sql_pre_execution(extracted, resolved.context).proof_level == "unverifiable"


def test_date_evidence_snapshot_and_conflict():
    from src.utils.date_role_evidence import explicit_period_cues

    assert "receipt_date" not in explicit_period_cues(
        "Doanh thu năm 1995. Quy ước giao trễ là ngày nhận hàng > lineitem.l_commitdate."
    )
    assert has_grounded_date_role("đơn đặt năm 1995", "order_date", "đơn đặt")
    assert has_grounded_date_role("tồn kho hiện tại", "snapshot", "hiện tại")
    assert not has_grounded_date_role("hàng nhận năm 1995", "order_date", "hàng nhận")
    assert not has_grounded_date_role("hàng nhận năm 1995", "snapshot", "hiện tại")
    for evidence in ("hiện tại l_shipdate", "hiện tại ngày nhận hàng", "snapshot o_orderdate"):
        assert not has_grounded_date_role(evidence, "snapshot", evidence)


def test_named_filter_dimension_over_free_text_column():
    resolved = _resolve_scope(
        "Giá trị tồn kho của loại SMALL POLISHED COPPER theo nước nhà cung cấp?",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="inventory_value")],
            filters=[FilterDraft(column="part.p_name", operator="eq", value="SMALL POLISHED COPPER")],
        ),
    )
    assert resolved.context is not None
    assert resolved.context.filters[0].column == "part.p_type"


def test_named_filter_cue_respects_explicit_column_and_negation():
    draft = AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="inventory_value")],
        filters=[FilterDraft(column="part.p_name", operator="eq", value="ALPHA")],
    )
    resolved = _resolve_scope(
        "Giá trị tồn kho của loại ALPHA, lọc chính xác part.p_name = 'ALPHA'.", draft
    )
    assert resolved.context is None
    assert resolved.status == "clarification_required"
    resolved = _resolve_scope(
        "Giá trị tồn kho của sản phẩm có tên ALPHA, không phải loại ALPHA.", draft
    )
    assert resolved.context is not None
    assert resolved.context.filters[0].column == "part.p_name"


def test_period_event_overrides_metric_default():
    resolved = _resolve_scope(
        "Năm 1994, hàng xuất bằng MAIL mang lại doanh thu thuần bao nhiêu?",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1994-01-01", end_exclusive="1995-01-01", grain="year"
            ),
        ),
    )
    assert resolved.context is not None
    assert resolved.context.date_role == "ship_date"


def test_verified_answer_discloses_explicit_period_role():
    resolved = _resolve_scope(
        "Tính doanh thu theo ngày nhận hàng năm 1995.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            date_role="receipt_date",
            period=PeriodDraft(
                kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"
            ),
        ),
    )
    assert resolved.context is not None
    package = ResponsePackage(session_id="s", direct_answer="Kết quả đã đối soát.")
    fact = VerifiedFact(
        fact_id="f", metric_or_measure="net_revenue", display_value="10",
        numeric_type="decimal", task_id="t", artifact_key="t:a", sql_hash="hash",
        context_hash=resolved.context.context_hash,
    )
    lineage = ArtifactCoverageLineage(
        artifact_key="t:a", task_id="t", sql_hash="hash", status="SUCCESS", lineage_valid=True
    )
    verification = AnalysisVerification(facts=[fact], artifact_lineage=[lineage])
    result, _ = validate_and_reconcile_narrative(
        package, verification, resolved.context
    )
    assert _response_date_roles({"final_answer": result.direct_answer}) == {"receipt_date"}
    again, _ = validate_and_reconcile_narrative(result, verification, resolved.context)
    assert again.direct_answer == result.direct_answer
    unverified, _ = validate_and_reconcile_narrative(package, AnalysisVerification(), resolved.context)
    assert "l_receiptdate" not in unverified.direct_answer
    repaired, _ = validate_and_reconcile_narrative(
        package.model_copy(update={"direct_answer": "Doanh thu thuần là 999.00."}),
        verification,
        resolved.context,
    )
    assert _response_date_roles({"final_answer": repaired.direct_answer}) == {"receipt_date"}
    for invalid_fact in (
        fact.model_copy(update={"context_hash": "other"}),
        fact.model_copy(update={"normalized_scope": {"date_role": "order_date"}}),
        fact.model_copy(update={"sql_hash": "other"}),
    ):
        invalid, _ = validate_and_reconcile_narrative(
            package, AnalysisVerification(facts=[invalid_fact], artifact_lineage=[lineage]),
            resolved.context,
        )
        assert "l_receiptdate" not in invalid.direct_answer


def test_negated_period_cues_do_not_override_scope():
    question = "Không dùng ngày xuất kho, hãy tính doanh thu thuần năm 1995."
    assert not explicit_period_cues(question)
    assert not has_grounded_date_role(question, "ship_date", "ngày xuất kho")
    question = "Không dùng orders.o_orderdate, hãy tính doanh thu năm 1995."
    assert not explicit_period_cues(question)
    assert set(explicit_period_cues(question, negated=True)) == {"order_date"}
    assert not has_grounded_date_role(question, "order_date", "o_orderdate")
    assert not has_grounded_date_role(question, "order_date", "orders.o_orderdate")
    assert not has_grounded_date_role(
        "Không dùng ngày xuất kho. Hãy tính doanh thu năm 1995.",
        "ship_date",
        "Không dùng ngày xuất kho.",
    )
    assert not has_grounded_date_role(question, "ship_date", "Không dùng ngày xuất kho")
    question = "Theo ngày đặt hàng, không theo ngày xuất kho, tính doanh thu năm 1995."
    assert set(explicit_period_cues(question)) == {"order_date"}
    assert has_grounded_date_role(question, "order_date", "ngày đặt hàng")
    assert not has_grounded_date_role(question, "ship_date", "ngày xuất kho")


def test_contrast_and_predicate_dates_do_not_bind_the_wrong_period():
    question = "Không dùng ngày đặt mà dùng ngày nhận hàng để tính doanh thu năm 1995."
    assert set(explicit_period_cues(question)) == {"receipt_date"}
    assert set(explicit_period_cues(question, negated=True)) == {"order_date"}
    question = "Doanh thu thuần năm 1995 với điều kiện ngày xuất kho sau ngày cam kết."
    assert not explicit_period_cues(question)
    assert not has_grounded_date_role(question, "ship_date", "ngày xuất kho")
    assert not has_grounded_date_role(question, "ship_date", "với điều kiện ngày xuất kho")
    for definition in (
        "Quy ước gửi muộn là ngày xuất kho sau ngày cam kết.",
        "Quy ước gửi muộn là ngày nhận hàng > ngày cam kết.",
    ):
        assert not explicit_period_cues("Tính doanh thu năm 1995. " + definition)
    assert set(explicit_period_cues(
        "Doanh thu theo ngày nhận hàng sau 1995-01-01 và trước 1996-01-01."
    )) == {"receipt_date"}
    assert not has_grounded_date_role(question + ".", "ship_date", "với điều kiện ngày xuất kho sau ngày cam kết.")
    resolved = _resolve_scope(
        "Không dùng ngày đặt để tính doanh thu thuần năm 1995.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="year"
            ),
        ),
    )
    assert resolved.status == "clarification_required"


def test_rollup_proof_requires_bound_values():
    sql = "SELECT 1"
    h = sha256_sql(sql)
    facts = {
        fid: {
            "verdict": "verified",
            "proof_method": "additive_partition_rollup",
            "task_id": "task",
            "attempt_id": "attempt",
            "sql_hash": h,
            "normalized_scope": {"metric_id": "net_revenue"},
            "metric_or_measure": role,
            "period_label": label,
            "canonical_value": value,
        }
        for fid, role, label, value in [
            ("b", "baseline_total", "Q1/1995", "10.00"),
            ("f", "focal_total", "Q2/1995", "15.00"),
        ]
    }
    table = {
        "task_id": "task_rollup",
        "type": "table",
        "rows": [
            {"quarter": "Q1", "net_revenue": "10"},
            {"quarter": "Q2", "net_revenue": "15"},
        ],
        "derivation_proof": {
            "method": "additive_partition_rollup",
            "source_task_id": "task",
            "source_attempt_id": "attempt",
            "source_sql_hash": h,
            "metric_id": "net_revenue",
            "period_grain": "quarter",
            "source_fact_ids": ["b", "f"],
        },
    }
    assert derived_period_table_is_bound(table, {"task": {sql}}, facts)
    table["rows"][0]["net_revenue"] = "99"
    assert not derived_period_table_is_bound(table, {"task": {sql}}, facts)
    table["rows"][0]["net_revenue"] = "10"
    table["derivation_proof"]["source_attempt_id"] = "forged"
    assert not derived_period_table_is_bound(table, {"task": {sql}}, facts)


def test_contribution_rows_follow_verified_rank():
    source = QueryArtifact(
        task_id="task",
        attempt_id="attempt",
        sql="SELECT 1",
        data=[{"segment": "B"}, {"segment": "A"}],
    )
    facts = {
        v: {
            "metric_or_measure": "group_contribution",
            "verdict": "verified",
            "task_id": "task",
            "attempt_id": "attempt",
            "sql_hash": sha256_sql(source.sql),
            "rank": n,
            "entity_key": {"dimension": "segment", "value": v},
        }
        for n, v in enumerate(["A", "B"], 1)
    }
    assert _contribution_ordered_rows(source, facts) == [
        {"segment": "A"},
        {"segment": "B"},
    ]
    facts["A"]["attempt_id"] = "other"
    assert _contribution_ordered_rows(source, facts) == source.data


def test_technical_error_without_results_is_safe():
    payload = {
        "status": "ERROR",
        "session_id": "s",
        "question": "question",
        "error": "internal details",
        "response_type": "error",
    }
    result, restricted = project_stored_payload_for_user(
        payload, UserContext(user_id="u", session_id="s")
    )
    assert not restricted
    assert result is not None and result["status"] == "ERROR"
    assert "internal details" not in str(result)


def test_rolling_window_is_atomic(tmp_path):
    ledger = RequestLedger(tmp_path / "requests.sqlite", "batch")
    for _ in range(14):
        ledger.reserve("case")
    with pytest.raises(PacingDelay) as exc:
        ledger.reserve("case")
    assert 0 < exc.value.seconds <= 61
    assert ledger.count() == 14


def test_exception_classification_distinguishes_application_and_transport():
    import httpx

    assert _exception_event_type(ValueError) == "application_error"
    assert _exception_event_type(httpx.ConnectError) == "provider_error"


def test_partsupp_supplier_geography():
    resolved = _resolve_scope(
        "Giá trị tồn kho hiện tại theo vùng nhà cung cấp",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="inventory_value")],
            filters=[FilterDraft(column="supplier_region", operator="eq", value="AMERICA")],
        ),
    )
    assert resolved.context is not None
    sql = """SELECT SUM(ps.ps_availqty * ps.ps_supplycost)
    FROM partsupp ps JOIN supplier s ON ps.ps_suppkey=s.s_suppkey
    JOIN nation n ON s.s_nationkey=n.n_nationkey
    JOIN region r ON n.n_regionkey=r.r_regionkey WHERE r.r_name='AMERICA'"""
    assert _bind_geographic_filter_columns(sqlglot.parse_one(sql), resolved.context)[1]


def test_calendar_group_requires_requested_geographic_role():
    from src.agents.analytics.verification_core.period_mapping import (
        calendar_group_column,
    )

    resolved = _resolve_scope(
        "Doanh thu thuần từng tháng năm 1995 theo vùng khách.",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1996-01-01", grain="month"),
            dimensions=["customer_region"],
            objectives=[ObjectiveDraft(kind="time_series", description="Doanh thu từng tháng")],
        ),
    )
    assert resolved.context is not None
    sql = """SELECT DATE_TRUNC('month', o.o_orderdate) AS bucket, cr.r_name,
    SUM(l.l_extendedprice * (1-l.l_discount)) AS net_revenue
    FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey
    JOIN customer c ON o.o_custkey=c.c_custkey
    JOIN nation cn ON c.c_nationkey=cn.n_nationkey
    JOIN region cr ON cn.n_regionkey=cr.r_regionkey"""
    assert calendar_group_column(sql + " GROUP BY 1, 2", resolved.context) == "bucket"
    wrong = sql.replace("cr.r_name,", "sr.r_name,") + """
    JOIN supplier s ON l.l_suppkey=s.s_suppkey
    JOIN nation sn ON s.s_nationkey=sn.n_nationkey
    JOIN region sr ON sn.n_regionkey=sr.r_regionkey GROUP BY 1, 2"""
    assert calendar_group_column(wrong, resolved.context) is None


def test_contribution_order_checks_period_delta():
    from src.agents.analytics.verification import verify_sql_pre_execution
    from src.models.analysis import BaselineDraft

    resolved = _resolve_scope(
        "So sánh doanh thu thuần Q2/1995 với Q1/1995, phân khúc nào đóng góp nhiều nhất?",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-04-01", end_exclusive="1995-07-01", grain="quarter"),
            baseline=BaselineDraft(kind="explicit", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
            dimensions=["customer_segment"],
        ),
    )
    assert resolved.context is not None
    sql = """SELECT c.c_mktsegment,
    SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01' THEN l.l_extendedprice*(1-l.l_discount) ELSE 0 END) AS q1,
    SUM(CASE WHEN o.o_orderdate >= DATE '1995-04-01' AND o.o_orderdate < DATE '1995-07-01' THEN l.l_extendedprice*(1-l.l_discount) ELSE 0 END) AS q2,
    SUM(CASE WHEN o.o_orderdate >= DATE '1995-04-01' AND o.o_orderdate < DATE '1995-07-01' THEN l.l_extendedprice*(1-l.l_discount) ELSE 0 END)
    - SUM(CASE WHEN o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-04-01' THEN l.l_extendedprice*(1-l.l_discount) ELSE 0 END) AS delta,
    SUM(l.l_extendedprice*(1-l.l_discount)) AS net_revenue
    FROM lineitem l JOIN orders o ON l.l_orderkey=o.o_orderkey
    JOIN customer c ON o.o_custkey=c.c_custkey
    WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-07-01'
    GROUP BY c.c_mktsegment ORDER BY """
    bad = verify_sql_pre_execution(sql + "net_revenue DESC", resolved.context)
    assert "CONTRIBUTION_SORT_UNPROVEN" in {f.code for f in bad.findings}
    good = verify_sql_pre_execution(sql + "delta DESC, c.c_mktsegment ASC", resolved.context)
    assert "CONTRIBUTION_SORT_UNPROVEN" not in {f.code for f in good.findings}
    for wrong in (
        "net_revenue DESC, c.c_mktsegment",
        "2 * delta DESC, c.c_mktsegment",
        "delta DESC, net_revenue DESC, c.c_mktsegment ASC",
        "delta DESC, c.c_mktsegment DESC, c.c_mktsegment ASC",
    ):
        result = verify_sql_pre_execution(sql + wrong, resolved.context)
        assert "CONTRIBUTION_SORT_UNPROVEN" in {f.code for f in result.findings}
    missing = verify_sql_pre_execution(sql.removesuffix("ORDER BY "), resolved.context)
    assert "CONTRIBUTION_SORT_UNPROVEN" in {f.code for f in missing.findings}
