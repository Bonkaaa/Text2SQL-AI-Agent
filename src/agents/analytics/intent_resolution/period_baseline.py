"""Calendar period and comparison-baseline resolution."""

from __future__ import annotations

import re
from datetime import date
from typing import Literal

from src.agents.analytics.comparison_period import (
    CalendarGrain,
    previous_calendar_period,
)
from src.agents.analytics.intent_resolution._common import _ResolutionError
from src.models.analysis import (
    PeriodDraft,
    ResolvedBaseline,
    ResolvedPeriod,
    ScopeAssumption,
)
from src.utils.date_role_evidence import is_negated_at

TimeGrain = Literal["month", "quarter", "year"]


def requested_time_grain(question: str) -> TimeGrain | None:
    """Identify explicit grouping independently of the time filter."""
    patterns: tuple[tuple[TimeGrain, str], ...] = (
        ("month", r"(?:theo(?:\s+từng)?|mỗi|từng)\s+tháng\b(?!\s+(?:\d|này|trước|qua))|\b(?:by|per|each)\s+month\b"),
        ("quarter", r"(?:theo(?:\s+từng)?|mỗi|từng)\s+quý\b(?!\s+(?:\d|[iv]+\b|này|trước|qua))|\b(?:by|per|each)\s+quarter\b"),
        ("year", r"(?:theo(?:\s+từng)?|mỗi|từng)\s+năm\b(?!\s+(?:\d|nay|ngoái|trước|qua))|\b(?:by|per|each)\s+year\b|hàng\s+năm"),
    )
    return next(
        (
            grain
            for grain, pattern in patterns
            for match in re.finditer(pattern, question, re.IGNORECASE)
            if not is_negated_at(question, match.start())
        ),
        None,
    )


def has_time_anchor(question: str) -> bool:
    """Recognize time restrictions that must not become an all-data default."""
    patterns = (
        r"\b(?:gần\s+đây|dạo\s+này|vừa\s+qua|thời\s+gian\s+qua|kỳ\s+trước|cùng\s+kỳ)\b",
        r"\b(?:ngày|tuần|tháng|quý|năm|hôm)\s+(?:này|nay|ngoái|trước|sau|qua|mai|vừa\s+rồi|liền\s+trước|hiện\s+tại|gần\s+nhất)\b",
        r"\b(?:\d+|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|vài)\s+(?:ngày|tuần|tháng|quý|năm)\s+(?:qua|trước|gần\s+đây|gần\s+nhất|vừa\s+qua)\b",
        r"\b(?:trong|vòng|khoảng)\s+(?:\d+|một|hai|ba|vài)\s+(?:ngày|tuần|tháng|quý|năm)\b",
        r"\b(?:recently|lately|today|yesterday|tomorrow|ytd|qtd|mtd|previous\s+period|recent\s+period)\b",
        r"\b(?:this|current|last|previous|prior|past|next)\s+(?:\d+\s+)?(?:days?|weeks?|months?|quarters?|years?)\b",
        r"\b(?:year|quarter|month|week|day)\s+to\s+date\b",
        r"\b(?:19|20)\d{2}\b|\b\d{1,4}[-/]\d{1,2}(?:[-/]\d{2,4})?\b",
        r"\b(?:tháng|quý)\s+(?:\d{1,2}|[iv]+)\b|\b(?:tháng|quý|năm)\s+nào\b",
    )
    # A time expression remains a reason to avoid widening even when another
    # part of the clause contains a negation such as "không giới hạn số dòng".
    return any(re.search(pattern, question, re.IGNORECASE) for pattern in patterns)


def focal_period_text(question: str) -> str:
    """Exclude the comparison period while checking for a new focal window."""
    direct = re.search(
        r"\b(?:so\s+(?:sánh\s+)?với|compare(?:d)?\s+(?:to|with)|versus|vs\.?)\b",
        question,
        re.IGNORECASE,
    )
    if direct:
        return question[:direct.start()]
    named = re.search(
        r"\b(?:so\s+sánh|compare)\b(?P<focal>[^,;.!?\n]{0,80}?)\s+(?:với|with|to)\b",
        question,
        re.IGNORECASE,
    )
    return question[:named.end("focal")] if named else question


def choose_default_period(
    question: str,
    *,
    has_metrics: bool,
    snapshot: bool,
    comparison_requested: bool,
    missing_fields: list[str],
) -> ResolvedPeriod | None:
    """Apply the all-available policy only when no unresolved time anchor exists."""
    if not has_metrics or snapshot or comparison_requested:
        return None
    if any(field.casefold() in {"date_role", "reference_turn_id", "scope"} for field in missing_fields):
        return None
    if has_time_anchor(question):
        return None
    return ResolvedPeriod(kind="all_available")


def _parse_iso_date(raw: str | None, field_name: str) -> date:
    if not raw or not isinstance(raw, str):
        raise _ResolutionError("invalid_draft", f"Missing ISO date for {field_name}")
    try:
        return date.fromisoformat(raw.strip())
    except ValueError as exc:
        raise _ResolutionError(
            "invalid_draft", f"Invalid ISO date '{raw}' for {field_name}"
        ) from exc


def _resolve_relative_period(
    reference_date: date,
    unit: CalendarGrain,
    offset: int,
) -> ResolvedPeriod:
    if offset > 0:
        raise _ResolutionError(
            "invalid_draft",
            "Relative period offset must be 0 or negative for current/completed periods",
        )
    if unit == "month":
        cur_start = date(reference_date.year, reference_date.month, 1)
        months = 1
    elif unit == "quarter":
        q_month = ((reference_date.month - 1) // 3) * 3 + 1
        cur_start = date(reference_date.year, q_month, 1)
        months = 3
    else:
        cur_start = date(reference_date.year, 1, 1)
        months = 12

    def shift(anchor: date, delta_months: int) -> date:
        absolute = (anchor.year - 1) * 12 + (anchor.month - 1) + delta_months
        if not 0 <= absolute < 9999 * 12:
            raise _ResolutionError(
                "invalid_draft",
                "Relative period falls outside supported calendar range",
            )
        year, month = divmod(absolute, 12)
        return date(year + 1, month + 1, 1)

    start = shift(cur_start, offset * months)
    end_exclusive = shift(start, months)
    return ResolvedPeriod(
        kind="range", start=start, end_exclusive=end_exclusive, grain=unit
    )


def _resolve_period(
    period: PeriodDraft, business_reference_date: date | None
) -> ResolvedPeriod:
    if period.kind == "all_available":
        return ResolvedPeriod(kind="all_available", grain=period.grain)
    if period.kind == "relative":
        if business_reference_date is None:
            raise _ResolutionError(
                "unavailable",
                "Cannot resolve relative period without backend business_reference_date",
            )
        if period.relative_unit is None or period.relative_offset is None:
            raise _ResolutionError(
                "invalid_draft",
                "Relative period requires relative_unit and negative relative_offset",
            )
        return _resolve_relative_period(
            business_reference_date, period.relative_unit, period.relative_offset
        )
    start = _parse_iso_date(period.start, "period.start")
    end_exclusive = _parse_iso_date(period.end_exclusive, "period.end_exclusive")
    if start >= end_exclusive:
        raise _ResolutionError(
            "invalid_draft",
            "period.start must be strictly before period.end_exclusive",
        )
    if period.grain is not None:
        # A requested series can span several complete buckets of the same grain.
        aligned = (
            start.day == end_exclusive.day == 1
            and (period.grain != "quarter" or (start.month - 1) % 3 == (end_exclusive.month - 1) % 3 == 0)
            and (period.grain != "year" or start.month == end_exclusive.month == 1)
        )
        if not aligned:
            raise _ResolutionError(
                "invalid_draft",
                f"Invalid calendar period for grain '{period.grain}': boundaries must align with calendar buckets",
            )
    return ResolvedPeriod(
        kind="range", start=start, end_exclusive=end_exclusive, grain=period.grain
    )


def _derive_previous_baseline(
    period: ResolvedPeriod | None,
    *,
    has_snapshot_metric: bool,
) -> tuple[ResolvedBaseline, ScopeAssumption]:
    if has_snapshot_metric:
        raise _ResolutionError(
            "unavailable",
            "Cannot derive previous_period baseline for snapshot-only metric",
        )
    if (
        period is None
        or period.kind != "range"
        or period.start is None
        or period.end_exclusive is None
        or period.grain is None
    ):
        raise _ResolutionError(
            "clarification_required",
            "Cannot derive previous_period baseline without a complete calendar period and grain",
            missing_fields=["baseline"],
        )
    try:
        prev_start, prev_end = previous_calendar_period(
            period.start, period.end_exclusive, period.grain
        )
    except ValueError as exc:
        raise _ResolutionError(
            "clarification_required",
            f"Cannot derive previous_period baseline: {exc}",
            missing_fields=["baseline"],
        ) from exc
    baseline = ResolvedBaseline(
        kind="previous_period",
        source="derived",
        start=prev_start,
        end_exclusive=prev_end,
        grain=period.grain,
    )
    assumption = ScopeAssumption(
        field="baseline",
        source="derived",
        message=(
            f"Kỳ đối chiếu giả định (policy=previous_calendar_period_v1, grain={period.grain}, "
            f"nguồn=derived): {prev_start.isoformat()} đến trước {prev_end.isoformat()}."
        ),
    )
    return baseline, assumption
