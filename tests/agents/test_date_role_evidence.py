"""Grounded date-role choices survive preflight and remain bound to SQL checks."""

from datetime import date
from unittest.mock import MagicMock

import pytest

from src.agents.analytics.intent import (
    build_default_resolver_catalog,
    resolve_analysis_intent,
)
from src.agents.preflight_gatekeeper import evaluate_input_preflight
from src.models.analysis import AnalysisIntentDraft, MetricDraft, PeriodDraft
from src.models.artifacts import InputPreflightEvaluation


def _preflight(question: str, draft: AnalysisIntentDraft) -> AnalysisIntentDraft:
    model = MagicMock()
    model.with_structured_output.return_value.invoke.return_value = (
        InputPreflightEvaluation(
            is_safe=True,
            needs_clarification=False,
            intent_draft=draft,
        )
    )
    result = evaluate_input_preflight(question, llm=model, require_intent_draft=True)
    assert result.intent_draft is not None
    return result.intent_draft


def _draft(role: str | None, evidence: str | None) -> AnalysisIntentDraft:
    return AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="net_revenue")],
        period=PeriodDraft(
            kind="range",
            start="1998-01-01",
            end_exclusive="1998-04-01",
            grain="quarter",
        ),
        date_role=role,
        date_role_evidence=evidence,
    )


@pytest.mark.parametrize(
    ("phrase", "role"),
    [
        ("hàng xuất kho", "ship_date"),
        ("items shipped", "ship_date"),
        ("hàng khách đã nhận", "receipt_date"),
        ("orders placed", "order_date"),
    ],
)
def test_grounded_event_paraphrases_survive(phrase: str, role: str) -> None:
    question = f"Doanh thu cho {phrase} trong quý đầu 1998."
    draft = _preflight(question, _draft(role, phrase))
    result = resolve_analysis_intent(
        question,
        draft,
        catalog=build_default_resolver_catalog(),
        business_reference_date=date(1998, 4, 1),
    )
    assert result.context is not None and result.context.date_role == role
    assert result.context.field_provenance["date_role"] == "explicit"


@pytest.mark.parametrize(
    ("role", "evidence"),
    [
        ("ship_date", "not in the user message"),
        ("ship_date", "quý đầu 1998"),
        ("order_date", "l_shipdate"),
        (None, "l_shipdate"),
        ("ship_date", None),
    ],
)
def test_invalid_or_missing_evidence_cannot_default_to_another_role(
    role: str | None, evidence: str | None
) -> None:
    question = "Doanh thu của hàng xuất kho (l_shipdate) trong quý đầu 1998."
    if evidence is None:
        question = "Doanh thu của hàng xuất kho trong quý đầu 1998."
    draft = _preflight(question, _draft(role, evidence))
    result = resolve_analysis_intent(
        question, draft, catalog=build_default_resolver_catalog()
    )
    assert result.status == "clarification_required"
    assert "date_role" in result.missing_fields


def test_implicit_catalog_default_remains_implicit() -> None:
    question = "Doanh thu trong quý đầu 1998."
    draft = _preflight(question, _draft("order_date", None))
    assert draft.date_role is None
    result = resolve_analysis_intent(
        question, draft, catalog=build_default_resolver_catalog()
    )
    assert result.context is not None
    assert result.context.field_provenance["date_role"] == "catalog_default"


@pytest.mark.parametrize("evidence", [None, "ngày nhận hàng"])
def test_conflicting_role_cannot_override_user_event(evidence: str | None) -> None:
    question = "Doanh thu theo ngày nhận hàng trong quý đầu 1998."
    draft = _preflight(question, _draft("order_date", evidence))
    result = resolve_analysis_intent(
        question, draft, catalog=build_default_resolver_catalog()
    )
    assert result.status == "clarification_required"


def test_pending_date_clarification_survives_unrelated_period_reply() -> None:
    from src.api.analysis_context import merge_clarification_drafts

    base = _preflight(
        "Doanh thu hàng xuất kho trong quý đầu 1998.", _draft("ship_date", None)
    )
    reply = AnalysisIntentDraft(
        period=PeriodDraft(
            kind="range",
            start="1997-01-01",
            end_exclusive="1997-04-01",
            grain="quarter",
        )
    )
    merged = merge_clarification_drafts(
        base, reply, catalog=build_default_resolver_catalog()
    )
    result = resolve_analysis_intent(
        "Đổi sang quý đầu 1997.", merged, catalog=build_default_resolver_catalog()
    )
    assert (
        result.status == "clarification_required"
        and "date_role" in result.missing_fields
    )
    fixed = merge_clarification_drafts(
        merged,
        AnalysisIntentDraft(date_role="ship_date", date_role_evidence="xuất kho"),
        catalog=build_default_resolver_catalog(),
    )
    result = resolve_analysis_intent(
        "Dùng ngày xuất kho.", fixed, catalog=build_default_resolver_catalog()
    )
    assert result.context is not None and result.context.date_role == "ship_date"


def test_uncited_head_cannot_authorize_copied_date_role() -> None:
    from src.agents.preflight_gatekeeper import _sanitize_llm_intent_draft

    draft = _draft("ship_date", None).model_copy(update={"scope_action": "inherit"})
    clean = _sanitize_llm_intent_draft(
        draft,
        question="Doanh thu hàng xuất kho trong quý đầu 1998.",
        source_turn_ids=["selected"],
        eligible_heads_summary=[
            {"turn_id": "selected", "date_role": "order_date"},
            {"turn_id": "other", "date_role": "ship_date"},
        ],
        explicit_reference_summary=None,
        pending_clarification_summary=None,
    )
    assert "date_role" in clean.missing_user_inputs


def test_formula_date_columns_do_not_choose_a_period_role() -> None:
    question = "Tỷ lệ giao trễ (l_receiptdate > l_commitdate) trong năm 1998."
    draft = AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="late_delivery_rate")],
        period=PeriodDraft(
            kind="range", start="1998-01-01", end_exclusive="1999-01-01", grain="year"
        ),
    )
    clean = _preflight(question, draft)
    result = resolve_analysis_intent(
        question, clean, catalog=build_default_resolver_catalog()
    )
    assert result.context is not None and result.context.date_role == "receipt_date"
    assert result.context.field_provenance["date_role"] == "catalog_default"


@pytest.mark.parametrize("action", ["auto", "reset"])
def test_unrelated_history_does_not_authorize_defaulting_a_new_role(
    action: str,
) -> None:
    from src.agents.preflight_gatekeeper import _sanitize_llm_intent_draft

    draft = _draft("ship_date", None).model_copy(update={"scope_action": action})
    question = "Doanh thu hàng xuất kho trong quý đầu 1998."
    clean = _sanitize_llm_intent_draft(
        draft,
        question=question,
        source_turn_ids=[],
        eligible_heads_summary=[{"turn_id": "older", "date_role": "ship_date"}],
        explicit_reference_summary=None,
        pending_clarification_summary=None,
    )
    result = resolve_analysis_intent(
        question, clean, catalog=build_default_resolver_catalog()
    )
    assert (
        result.status == "clarification_required"
        and "date_role" in result.missing_fields
    )
