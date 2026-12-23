"""C06 approval and calendar contracts, independent of provider output."""

from datetime import date
from types import SimpleNamespace
from typing import Any

import pytest

from src.agents.analytics.comparison_period import previous_calendar_period
from src.agents.analytics.intent_resolution._common import _ResolutionError
from src.agents.analytics.intent_resolution.period_baseline import _resolve_period
from src.agents.analytics.query_budget import (
    approval_binding_matches,
    create_query_budget,
    mark_attempt_waiting_approval,
    pause_for_approval,
    reserve_sql_attempt,
)
from src.api.routes.analyses import _csv_export, _html_export
from src.models.analysis import PeriodDraft


@pytest.mark.parametrize(
    ("grain", "start", "end"),
    [
        ("month", "1995-01-01", "1996-01-01"),
        ("quarter", "1995-01-01", "1996-01-01"),
        ("year", "1992-01-01", "1999-01-01"),
        ("month", "1996-02-01", "1996-03-01"),
    ],
)
def test_calendar_series_accepts_aligned_ranges(
    grain: str, start: str, end: str
) -> None:
    result = _resolve_period(
        PeriodDraft(kind="range", grain=grain, start=start, end_exclusive=end), None
    )
    assert result.start == date.fromisoformat(start)
    assert result.end_exclusive == date.fromisoformat(end)
    assert result.grain == grain


@pytest.mark.parametrize(
    ("grain", "start", "end"),
    [
        ("month", "1995-01-02", "1996-01-01"),
        ("quarter", "1995-02-01", "1996-02-01"),
        ("year", "1992-01-01", "1998-12-31"),
    ],
)
def test_calendar_series_rejects_unaligned_ranges(
    grain: str, start: str, end: str
) -> None:
    with pytest.raises(_ResolutionError):
        _resolve_period(
            PeriodDraft(kind="range", grain=grain, start=start, end_exclusive=end), None
        )


def test_single_period_baseline_remains_strict() -> None:
    assert previous_calendar_period(date(1996, 3, 1), date(1996, 4, 1), "month") == (
        date(1996, 2, 1),
        date(1996, 3, 1),
    )
    with pytest.raises(ValueError):
        previous_calendar_period(date(1995, 1, 1), date(1996, 1, 1), "month")


@pytest.mark.parametrize(
    "field",
    [
        "owner_user_id",
        "session_id",
        "turn_id",
        "sql_run_id",
        "execution_scope",
        "execution_id",
        "approval_id",
        "approved_sql_hash",
        "source_id",
        "source_snapshot",
        "source_generation",
        "attempt_id",
        "plan_id",
        "task_id",
        "attempt_approval",
        "sql_hash",
    ],
)
def test_manual_approval_requires_all_bindings(field: str) -> None:
    source = {
        "source_id": "source",
        "snapshot_fingerprint": "snapshot",
        "connector_generation": 1,
        "is_trusted": True,
    }
    sql = "SELECT 1"
    budget = create_query_budget(
        session_id="run",
        turn_id="run",
        owner_user_id="owner",
        execution_scope="sql_run",
        sql_run_id="run",
        role="Admin",
        policy_max_bytes=100,
    )
    attempt, _ = reserve_sql_attempt(
        budget, plan_id="run", task_id="manual_sql", kind="manual", sql=sql
    )
    assert attempt is not None
    assert mark_attempt_waiting_approval(
        budget, attempt.attempt_id, approval_id="run", sanitized_sql=sql
    )
    pause_for_approval(
        budget, approval_id="run", approved_sql=sql, source_identity=source
    )
    expected: dict[str, Any] = {
        "scope": "sql_run",
        "owner": "owner",
        "session": "run",
        "turn": "run",
        "sql_run": "run",
        "plan": "run",
        "task": "manual_sql",
        "attempt": attempt.attempt_id,
        "approval": "run",
        "sql": sql,
        "source": source,
    }
    assert approval_binding_matches(budget, **expected)
    if field in {
        "approval_id",
        "approved_sql_hash",
        "source_id",
        "source_snapshot",
        "source_generation",
    }:
        setattr(budget.binding, field, None)
    elif field in {"attempt_id", "plan_id", "task_id", "sql_hash"}:
        setattr(attempt, field, "wrong")
    elif field == "attempt_approval":
        attempt.approval_id = None
    else:
        setattr(budget, field, "wrong")
    assert not approval_binding_matches(budget, **expected)


@pytest.mark.parametrize("generation", [None, 0, -1, False])
def test_approval_rejects_missing_or_invalid_source_generation(generation: Any) -> None:
    source = {
        "source_id": "source",
        "snapshot_fingerprint": "snapshot",
        "connector_generation": generation,
        "is_trusted": True,
    }
    budget = create_query_budget(
        session_id="run", turn_id="run", owner_user_id="owner",
        execution_scope="sql_run", sql_run_id="run", role="Admin", policy_max_bytes=100,
    )
    attempt, _ = reserve_sql_attempt(
        budget, plan_id="run", task_id="manual_sql", kind="manual", sql="SELECT 1"
    )
    assert attempt is not None
    assert mark_attempt_waiting_approval(
        budget, attempt.attempt_id, approval_id="run", sanitized_sql="SELECT 1"
    )
    pause_for_approval(budget, approval_id="run", approved_sql="SELECT 1", source_identity=source)
    assert not approval_binding_matches(
        budget, scope="sql_run", owner="owner", session="run", turn="run", sql_run="run",
        plan="run", task="manual_sql", attempt=attempt.attempt_id, approval="run",
        sql="SELECT 1", source=source,
    )


@pytest.mark.parametrize(("locale", "heading"), [("vi", "Giới hạn SQL"), ("en", "SQL limit")])
def test_export_preserves_limit_without_claiming_truncation(locale: Any, heading: str) -> None:
    entry = {
        "title": "Revenue", "columns": ["amount"], "rows": [{"amount": "123.4500"}],
        "column_types": {"amount": "decimal"}, "row_count": 1, "total_row_count": 1,
        "truncated": False, "sql_limit": 1,
    }
    html = _html_export(SimpleNamespace(title="<Report>"), {}, {}, [entry], locale)
    assert f'lang="{locale}"' in html
    assert f"{heading}: 1" in html
    assert "&lt;Report&gt;" in html
    assert "123.4500" in html
    assert "· Truncated" not in html and "· Đã cắt" not in html
    csv = _csv_export(entry, {}, {}, "Report").decode("utf-8-sig")
    assert "SQL limit,1" in csv and "Truncated,no" in csv
