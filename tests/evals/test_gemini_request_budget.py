"""Offline tests for the C03 HTTP budget."""

import asyncio
import sqlite3

import httpx
import pytest

from evals.gemini_request_budget import (
    RequestBudgetStopped,
    RequestLedger,
    install_request_budget,
    quota_kind,
)


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("GenerateRequestsPerDayPerProject", "day"),
        ("GenerateRequestsPerMinutePerProject", "minute"),
        ("quota exceeded", "unknown"),
        ("per minute and per day", "day"),
    ],
)
def test_quota_kind(body, expected):
    assert quota_kind(body) == expected


def test_ledger_limit_and_batch(tmp_path):
    path = tmp_path / "requests.sqlite"
    ledger = RequestLedger(path, "one", 2)
    first = ledger.reserve("a")
    ledger.finish(first, "200")
    ledger.reserve("b")
    with pytest.raises(RequestBudgetStopped, match="local_budget"):
        ledger.reserve("c")
    assert ledger.count() == 2
    other = RequestLedger(path, "two", 2)
    other.reserve("c")
    assert other.count() == 1


def test_minute_can_clear_but_day_cannot(tmp_path):
    ledger = RequestLedger(tmp_path / "requests.sqlite", "one")
    ledger.finish(ledger.reserve("a"), "429", "minute")
    assert ledger.stop()[0] == "minute"
    ledger.clear_minute()
    ledger.finish(ledger.reserve("b"), "429", "day")
    ledger.clear_minute()
    assert ledger.stop()[0] == "day"
    with pytest.raises(RequestBudgetStopped, match="day"):
        ledger.reserve("c")


def test_http_attempts_sync_async_and_stop(tmp_path, monkeypatch):
    from google.genai import _api_client

    monkeypatch.setenv("C03_REQUEST_LEDGER", str(tmp_path / "requests.sqlite"))
    monkeypatch.setenv("C03_BATCH_ID", "one")
    monkeypatch.setenv("C03_REQUEST_LIMIT", "3")
    monkeypatch.setattr(
        _api_client.BaseApiClient,
        "_use_aiohttp",
        _api_client.BaseApiClient._use_aiohttp,
    )
    monkeypatch.setattr(
        httpx.Client, "_send_single_request", httpx.Client._send_single_request
    )
    monkeypatch.setattr(
        httpx.AsyncClient,
        "_send_single_request",
        httpx.AsyncClient._send_single_request,
    )
    install_request_budget()

    def reply(request):
        return httpx.Response(200, json={"ok": True})

    url = "https://generativelanguage.googleapis.com/v1/models/test"
    with httpx.Client(transport=httpx.MockTransport(reply)) as client:
        assert client.get(url).status_code == 200
        assert client.get("https://example.com").status_code == 200

    async def exercise():
        async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
            assert (await client.get(url)).status_code == 200

    asyncio.run(exercise())
    with httpx.Client(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(429, text="RequestsPerDay")
        )
    ) as client:
        with pytest.raises(RequestBudgetStopped, match="day"):
            client.get(url)
        with pytest.raises(RequestBudgetStopped, match="day"):
            client.get(url)
    with sqlite3.connect(tmp_path / "requests.sqlite") as db:
        assert db.execute("SELECT status FROM attempts ORDER BY id").fetchall() == [
            ("200",),
            ("200",),
            ("429",),
        ]
