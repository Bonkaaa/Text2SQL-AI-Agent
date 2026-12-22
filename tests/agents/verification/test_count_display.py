from decimal import Decimal

from src.agents.analytics.response_synthesizer import _column_display_label
from src.agents.analytics.verification_core.narrative import (
    _display_count,
    _fact_accepts_number,
    _find_narrative_violations,
    _localize_verified_counts,
)
from src.models.analysis import AnalysisVerification, VerifiedFact


def _fact(unit: str = "count", value: str = "4686") -> VerifiedFact:
    return VerifiedFact(
        fact_id="count", metric_or_measure="order_count", canonical_value=value,
        display_value="4,686", numeric_type="integer", unit=unit,
        task_id="task", artifact_key="artifact", sql_hash="hash",
    )


def test_count_grouping_is_bound_to_the_verified_integer() -> None:
    fact = _fact()
    assert _display_count(fact) == "4.686"
    assert _fact_accepts_number(fact, Decimal("4.686"), " đơn", raw_token="4.686")
    assert _fact_accepts_number(fact, Decimal(4686), " đơn", raw_token="4,686")
    assert not _fact_accepts_number(fact, Decimal("4.687"), " đơn", raw_token="4.687")
    assert not _fact_accepts_number(_fact("quantity"), Decimal("4.686"), "", raw_token="4.686")
    assert not _fact_accepts_number(_fact(value="4.686"), Decimal(4686), "", raw_token="4,686")
    assert not _fact_accepts_number(_fact(value="15"), Decimal("15.000"), "", raw_token="15.000")


def test_count_units_and_markdown_are_checked() -> None:
    fact = _fact()
    verification = AnalysisVerification(facts=[fact])
    for text in ("Có **4.686**% đơn hàng.", "Có 4.686 USD đơn hàng.",
                 "Có ~~4.686~~% đơn hàng.", "Có 4.686 nghìn đơn hàng."):
        assert _find_narrative_violations([("direct", 0, text)], verification, None)[0]
    assert not _find_narrative_violations(
        [("direct", 0, "Có **4.686 đơn hàng**.")], verification, None
    )[0]


def test_dynamic_column_label_cannot_invent_a_unit() -> None:
    catalog = {"order_count": "Số lượng đơn hàng"}
    assert _column_display_label("total_order_count", catalog, "Doanh thu USD") == "Số lượng đơn hàng"
    assert _column_display_label("unknown_value", catalog, "Doanh thu USD") == "unknown value"
    assert _column_display_label("previous_order_count", catalog, "") == "previous order count"


def test_localize_only_verified_integer_counts() -> None:
    verification = AnalysisVerification(facts=[_fact()])
    assert _localize_verified_counts("Có 4,686 đơn và 4,686.25 USD.", verification) == (
        "Có 4.686 đơn và 4,686.25 USD."
    )
    assert _localize_verified_counts("Có 4,687 đơn.", verification) == "Có 4,687 đơn."
    assert _localize_verified_counts(
        "[4,686 đơn hàng](https://example.org/4,686). Doanh thu là 4,686 USD.", verification
    ) == "[4.686 đơn hàng](https://example.org/4,686). Doanh thu là 4,686 USD."
    assert _localize_verified_counts("Có 4,686 khách hàng.", verification) == "Có 4,686 khách hàng."
