"""Ground explicit calendar windows in the user's words."""

from __future__ import annotations

import calendar
import re
from datetime import date, timedelta
from typing import Literal

from src.utils.date_role_evidence import is_negated_at

Grain = Literal["month", "quarter", "year"]
Window = tuple[date, date, Grain | None]
_YEAR = r"(?:19|20)\d{2}"
_MONTHS = {
    "một": 1,
    "hai": 2,
    "ba": 3,
    "tư": 4,
    "bốn": 4,
    "năm": 5,
    "sáu": 6,
    "bảy": 7,
    "tám": 8,
    "chín": 9,
    "mười": 10,
    "mười một": 11,
    "mười hai": 12,
    "giêng": 1,
    "chạp": 12,
    **{name.lower(): i for i, name in enumerate(calendar.month_name) if name},
    **{name.lower(): i for i, name in enumerate(calendar.month_abbr) if name},
}
_ENGLISH_MONTHS = {
    name.lower() for name in (*calendar.month_name, *calendar.month_abbr) if name
}
_QUARTERS = {
    "1": 1,
    "2": 2,
    "3": 3,
    "4": 4,
    "i": 1,
    "ii": 2,
    "iii": 3,
    "iv": 4,
    "đầu": 1,
    "một": 1,
    "hai": 2,
    "ba": 3,
    "tư": 4,
    "first": 1,
    "second": 2,
    "third": 3,
    "fourth": 4,
}


def _month_window(year: int, month: int, months: int) -> tuple[date, date]:
    start = date(year, month, 1)
    end_year, end_month = divmod(year * 12 + month - 1 + months, 12)
    return start, date(end_year, end_month + 1, 1)


def explicit_calendar_window(question: str) -> Window | None:
    """Resolve one explicit window independently of the model's proposed grain.

    Competing dates and unrecognized expressions remain unresolved.
    """
    text = question.casefold()
    text = re.sub(
        r"(?:theo(?:\s+từng)?|mỗi|từng)\s+(?:tháng|quý|năm)\b|\b(?:by|per|each)\s+(?:month|quarter|year)\b",
        " ",
        text,
    )
    years = list(re.finditer(rf"\b{_YEAR}\b", text))
    date_token = rf"(?:{_YEAR}-\d{{2}}-\d{{2}}|\d{{1,2}}/\d{{1,2}}/{_YEAR})"
    range_prefix = r"(?:từ|from)\s+(?:(?:ngày|năm|date|year)\s+)?"
    range_join = r"\s+(?:đến|tới|to|through)\s+(?:(?:ngày|năm|date|year)\s+)?"
    dates = re.search(
        rf"\b{range_prefix}({date_token}){range_join}({date_token})\b", text
    )
    year_range = re.search(rf"\b{range_prefix}({_YEAR}){range_join}({_YEAR})\b", text)
    try:
        if dates and len(years) == 2 and not is_negated_at(text, dates.start()):

            def parse_day(value: str) -> date:
                if "/" in value:
                    day, month, year = map(int, value.split("/"))
                    return date(year, month, day)
                return date.fromisoformat(value)

            start, last = parse_day(dates[1]), parse_day(dates[2])
            return (start, last + timedelta(days=1), None) if start <= last else None
        if (
            year_range
            and len(years) == 2
            and not is_negated_at(text, year_range.start())
        ):
            first, last = int(year_range[1]), int(year_range[2])
            return (
                (date(first, 1, 1), date(last + 1, 1, 1), "year")
                if first <= last
                else None
            )
    except (ValueError, OverflowError):
        return None
    if re.search(
        r"\b(?:trước|sau|before|after|since|until|onward|and\s+earlier|and\s+later)\b"
        rf"|\b(?:from|từ)\s+(?:(?:năm|ngày|year|date|tháng|quý|month|quarter)\s+)?(?:{_YEAR}|\d)\b"
        r"|\b(?:đến|tới)\s+(?:nay|giờ|hiện\s+tại)\b",
        text,
    ):
        return None
    if len(years) != 1 or is_negated_at(text, years[0].start()):
        return None
    year = int(years[0].group())
    if re.search(
        r"\b(?:trước|sau|last|next|previous|prior)\s+(?:tháng|quý|năm|month|quarter|year)\b",
        text,
    ):
        return None
    if re.search(
        r"(?:tháng|quý|month|quarter|\bq)\s*\d+\s*(?:đến|tới|và|to|through|and|or)\s*\d+",
        text,
    ):
        return None
    iso = re.search(rf"\b({_YEAR})-(\d{{2}})(?:-(\d{{2}}))?\b", text)
    dmy = re.search(rf"(?<![\d/])(\d{{1,2}})/(\d{{1,2}})/({_YEAR})\b", text)
    try:
        if iso:
            y, m = int(iso[1]), int(iso[2])
            if iso[3]:
                start = date(y, m, int(iso[3]))
                return start, start + timedelta(days=1), None
            start, end = _month_window(y, m, 1)
            return start, end, "month"
        if dmy:
            start = date(int(dmy[3]), int(dmy[2]), int(dmy[1]))
            return start, start + timedelta(days=1), None
        quarter_tokens = "|".join(sorted(_QUARTERS, key=len, reverse=True))
        quarters = list(
            re.finditer(
                rf"(?:\bquý\s+(?:thứ\s+)?|\bquarter\s+|\bq)({quarter_tokens})\b",
                text,
            )
        )
        month_tokens = "|".join(sorted(_MONTHS, key=len, reverse=True))
        english_tokens = "|".join(sorted(_ENGLISH_MONTHS, key=len, reverse=True))
        months = list(
            re.finditer(
                rf"\b(?:tháng|month)\s+(\d{{1,2}}|{month_tokens})\b|\b({english_tokens})\b(?=\s+{_YEAR}\b)|(?<![\d/])(\d{{1,2}})/{_YEAR}\b",
                text,
            )
        )
        if quarters and not months and len(quarters) == 1:
            q = _QUARTERS[quarters[0][1]]
            start, end = _month_window(year, (q - 1) * 3 + 1, 3)
            return start, end, "quarter"
        if months and not quarters and len(months) == 1:
            token = next(group for group in months[0].groups() if group)
            month = int(token) if token.isdigit() else _MONTHS[token]
            start, end = _month_window(year, month, 1)
            return start, end, "month"
        if (
            quarters
            or months
            or re.search(r"\b(?:tháng|quý|ngày|month|quarter|day|q\d)\b", text)
        ):
            return None
        start, end = _month_window(year, 1, 12)
        return start, end, "year"
    except (ValueError, KeyError, OverflowError):
        return None
