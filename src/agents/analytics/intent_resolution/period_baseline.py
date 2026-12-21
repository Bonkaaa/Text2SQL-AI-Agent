"""Calendar period and comparison-baseline resolution."""

from __future__ import annotations

from datetime import date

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
        return ResolvedPeriod(kind="all_available")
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
