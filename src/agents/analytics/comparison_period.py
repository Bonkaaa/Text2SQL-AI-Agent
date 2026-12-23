"""Calendar helpers for comparison periods with explicit, validated grain."""

from datetime import date
from typing import Literal

CalendarGrain = Literal["month", "quarter", "year"]


def previous_calendar_period(
    start: date, end_exclusive: date, grain: CalendarGrain
) -> tuple[date, date]:
    """Return the previous complete period, rejecting irregular boundaries."""
    if start.day != 1:
        raise ValueError("Calendar period must start on the first day of a month")
    months = {"month": 1, "quarter": 3, "year": 12}.get(grain)
    if months is None:
        raise ValueError("Unsupported calendar grain")
    if grain == "quarter" and start.month not in (1, 4, 7, 10):
        raise ValueError("Quarter must start in January, April, July or October")
    if grain == "year" and start.month != 1:
        raise ValueError("Calendar year must start in January")

    def shift(value: date, offset: int) -> date:
        absolute = (value.year - 1) * 12 + value.month - 1 + offset
        if not 0 <= absolute < 9999 * 12:
            raise ValueError("Calendar period is outside the supported date range")
        year, month = divmod(absolute, 12)
        return date(year + 1, month + 1, 1)

    if shift(start, months) != end_exclusive:
        raise ValueError("Period boundaries do not match the declared calendar grain")
    return shift(start, -months), start
