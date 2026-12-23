"""Regression checks for reviewed period and export labels."""
from datetime import date

from src.agents.analytics.verification_core.period_mapping import (
    _format_period_range_label,
)
from src.api.routes.analyses import _scope_summary
from src.models.analysis import ResolvedBaseline, ResolvedPeriod


def test_period_labels_preserve_multi_bucket_bounds() -> None:
    month = ResolvedPeriod(kind="range", start=date(1995, 1, 1),
                           end_exclusive=date(1995, 2, 1), grain="month")
    assert _format_period_range_label(month) == "T1/1995"
    annual = ResolvedBaseline(kind="explicit", source="explicit", start=date(1995, 1, 1),
                              end_exclusive=date(1996, 1, 1), grain="month")
    assert _format_period_range_label(annual) == "[1995-01-01, 1996-01-01)"
    partial = ResolvedPeriod(kind="range", start=date(1995, 2, 1),
                             end_exclusive=date(1995, 5, 1), grain="quarter")
    assert _format_period_range_label(partial) == "[1995-02-01, 1995-05-01)"


def test_scope_summary_localizes_all_labels() -> None:
    context = {"metrics": [{"label": "Doanh thu"}],
               "period": {"start": "1995-01-01", "end_exclusive": "1996-01-01"},
               "baseline": {"start": "1994-01-01", "end_exclusive": "1995-01-01"},
               "date_role": "order_date", "filters": [{"column": "r_name", "value": "ASIA"}],
               "dimensions": ["region"], "source_id": "warehouse"}
    vi = _scope_summary(context, "vi")
    assert all(label in vi for label in ("Chỉ số", "Kỳ:", "Kỳ gốc", "Vai trò ngày",
                                          "Bộ lọc", "Phân nhóm", "Nguồn", "không gồm ngày cuối"))
    assert "Metrics:" in _scope_summary(context, "en")
