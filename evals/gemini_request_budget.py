"""Durable HTTP attempt accounting for isolated C03 evaluation workers."""

from __future__ import annotations

import asyncio
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any

import httpx


class RequestBudgetStopped(BaseException):
    """Stop dispatch through provider retry handlers."""


class PacingDelay(Exception):
    """A rolling request window is full."""

    def __init__(self, seconds: float) -> None:
        self.seconds = seconds
        super().__init__(seconds)


def quota_kind(body: str) -> str:
    """Classify explicit Gemini quota metrics."""
    value = body.lower()
    if re.search(r"per.?day|requestsperday|requests_per_day|\brpd\b|daily", value):
        return "day"
    if re.search(r"per.?minute|requestsperminute|requests_per_minute|\brpm\b", value):
        return "minute"
    return "unknown"


class RequestLedger:
    def __init__(self, path: Path, batch: str, limit: int = 500) -> None:
        self.path, self.batch, self.limit = path, batch, limit
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY, batch TEXT, case_id TEXT, reserved REAL, status TEXT, quota TEXT)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS stops (batch TEXT PRIMARY KEY, reason TEXT, until REAL)"
            )

    def connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=30)

    def reserve(self, case_id: str) -> int:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            stop = db.execute(
                "SELECT reason FROM stops WHERE batch=?", (self.batch,)
            ).fetchone()
            count = db.execute(
                "SELECT count(*) FROM attempts WHERE batch=?", (self.batch,)
            ).fetchone()[0]
            if stop or count >= self.limit:
                reason = stop[0] if stop else "local_budget"
                db.execute(
                    "INSERT OR IGNORE INTO stops VALUES (?,?,?)",
                    (self.batch, reason, 0),
                )
                db.commit()
                raise RequestBudgetStopped(reason)
            recent = db.execute(
                "SELECT reserved FROM attempts WHERE batch=? AND reserved>? ORDER BY reserved",
                (self.batch, time.time() - 60),
            ).fetchall()
            if len(recent) >= 14:
                raise PacingDelay(max(0.1, recent[-14][0] + 60.1 - time.time()))
            cur = db.execute(
                "INSERT INTO attempts(batch,case_id,reserved,status) VALUES (?,?,?,?)",
                (self.batch, case_id, time.time(), "reserved"),
            )
            return int(cur.lastrowid)

    def finish(
        self, attempt: int, status: str, quota: str = "", retry_seconds: float = 65
    ) -> None:
        with self.connect() as db:
            db.execute(
                "UPDATE attempts SET status=?,quota=? WHERE id=?",
                (status, quota, attempt),
            )
            if quota:
                db.execute(
                    "INSERT OR REPLACE INTO stops VALUES (?,?,?)",
                    (
                        self.batch,
                        quota,
                        time.time() + retry_seconds if quota == "minute" else 0,
                    ),
                )

    def stop(self) -> tuple[str, float] | None:
        with self.connect() as db:
            return db.execute(
                "SELECT reason,until FROM stops WHERE batch=?", (self.batch,)
            ).fetchone()

    def clear_minute(self) -> None:
        with self.connect() as db:
            db.execute(
                "DELETE FROM stops WHERE batch=? AND reason='minute'", (self.batch,)
            )

    def count(self) -> int:
        with self.connect() as db:
            return int(
                db.execute(
                    "SELECT count(*) FROM attempts WHERE batch=?", (self.batch,)
                ).fetchone()[0]
            )


def install_request_budget() -> None:
    path = os.environ.get("C03_REQUEST_LEDGER")
    if not path:
        return
    from google.genai import _api_client

    _api_client.BaseApiClient._use_aiohttp = lambda self: False
    ledger = RequestLedger(
        Path(path),
        os.environ["C03_BATCH_ID"],
        int(os.environ.get("C03_REQUEST_LIMIT", "500")),
    )
    sync_send = httpx.Client._send_single_request
    async_send = httpx.AsyncClient._send_single_request

    def reserve(request: httpx.Request) -> int | None:
        if request.url.host != "generativelanguage.googleapis.com":
            return None
        return ledger.reserve(os.environ.get("C03_CASE_ID", "worker"))

    def classify(status: int, body: str) -> str:
        if status == 429:
            return quota_kind(body)
        if status in (401, 403):
            return "credential"
        return "payment" if status == 402 else ""

    def complete(attempt: int, status: int, body: str, retry_after: str | None) -> None:
        quota = classify(status, body)
        try:
            delay = max(65.0, float(retry_after or 0))
        except ValueError:
            delay = 65.0
        ledger.finish(attempt, str(status), quota, delay)
        if quota:
            raise RequestBudgetStopped(quota)

    def sync(self: Any, request: httpx.Request) -> httpx.Response:
        while True:
            try:
                attempt = reserve(request)
                break
            except PacingDelay as exc:
                time.sleep(exc.seconds)
        try:
            response = sync_send(self, request)
            if attempt is not None:
                body = (
                    response.read().decode("utf-8", "replace")
                    if response.status_code == 429
                    else ""
                )
                complete(
                    attempt,
                    response.status_code,
                    body,
                    response.headers.get("retry-after"),
                )
            return response
        except Exception:
            if attempt is not None:
                ledger.finish(attempt, "transport_error")
            raise

    async def asynchronous(self: Any, request: httpx.Request) -> httpx.Response:
        while True:
            try:
                attempt = reserve(request)
                break
            except PacingDelay as exc:
                await asyncio.sleep(exc.seconds)
        try:
            response = await async_send(self, request)
            if attempt is not None:
                body = (
                    (await response.aread()).decode("utf-8", "replace")
                    if response.status_code == 429
                    else ""
                )
                complete(
                    attempt,
                    response.status_code,
                    body,
                    response.headers.get("retry-after"),
                )
            return response
        except Exception:
            if attempt is not None:
                ledger.finish(attempt, "transport_error")
            raise

    httpx.Client._send_single_request = sync
    httpx.AsyncClient._send_single_request = asynchronous
