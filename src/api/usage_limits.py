"""Process-local request limits for the single-worker deployment."""

import hashlib
import math
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

from fastapi import HTTPException, Request

from src.config import get_settings


@dataclass
class Window:
    events: deque[float]
    seconds: int


class SlidingWindowLimiter:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self.clock = clock
        self.windows: dict[str, Window] = {}
        self.lock = threading.Lock()

    def consume(self, limits: list[tuple[str, int, int]], max_keys: int) -> int | None:
        """Consume all limits atomically. Return retry seconds when denied."""
        with self.lock:
            now = self.clock()
            for key, _, seconds in limits:
                window = self.windows.get(key)
                if window:
                    while window.events and window.events[0] <= now - seconds:
                        window.events.popleft()
            for key, limit, seconds in limits:
                window = self.windows.get(key)
                if window and len(window.events) >= limit:
                    return max(1, math.ceil(window.events[0] + seconds - now))
            missing = sum(key not in self.windows for key, _, _ in limits)
            if len(self.windows) + missing > max_keys:
                expired = [
                    key
                    for key, window in self.windows.items()
                    if not window.events or window.events[-1] + window.seconds <= now
                ]
                for key in expired:
                    del self.windows[key]
                missing = sum(key not in self.windows for key, _, _ in limits)
                if len(self.windows) + missing > max_keys:
                    return 1
            for key, _, seconds in limits:
                window = self.windows.setdefault(key, Window(deque(), seconds))
                window.events.append(now)
            return None


_limiter = SlidingWindowLimiter()


def enforce_limits(limits: list[tuple[str, int, int]]) -> None:
    settings = get_settings()
    if not settings.enforce_rate_limits:
        return
    retry = _limiter.consume(limits, settings.rate_limit_max_keys)
    if retry is not None:
        raise HTTPException(
            status_code=429,
            detail="Đã vượt giới hạn sử dụng. Vui lòng thử lại sau.",
            headers={"Retry-After": str(retry)},
        )


def limit_auth(request: Request, email: str | None = None) -> None:
    settings = get_settings()
    address = request.client.host if request.client else "unknown"
    scope = "login" if email is not None else "register"
    limits = [
        (f"{scope}:ip:{address}", settings.login_ip_limit, settings.auth_window_seconds)
    ]
    if email is not None:
        digest = hashlib.sha256(email.strip().lower().encode()).hexdigest()
        limits.append(
            (
                f"login:account:{digest}",
                settings.login_account_limit,
                settings.auth_window_seconds,
            )
        )
    enforce_limits(limits)


def limit_ai_turn(user_id: str) -> None:
    settings = get_settings()
    enforce_limits(
        [(f"ai:{user_id}", settings.ai_turn_limit, settings.ai_window_seconds)]
    )
