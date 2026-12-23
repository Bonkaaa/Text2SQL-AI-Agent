"""Process-local live trace events scoped to a conversation turn.

The persisted QueryResponse remains the source of truth after a turn ends. This
small hub only carries progress to currently connected SSE clients; the app is
currently deployed as a single FastAPI worker, matching conversation turn locks.
"""

from __future__ import annotations

import asyncio
from collections import deque
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from itertools import count

from src.models.api_schemas import TraceEvent

MAX_TRACE_EVENTS = 256
HEARTBEAT_SECONDS = 15


@dataclass
class _TurnTrace:
    events: deque[TraceEvent] = field(default_factory=lambda: deque(maxlen=MAX_TRACE_EVENTS))
    subscribers: set[asyncio.Queue[TraceEvent | None]] = field(default_factory=set)
    deferred_event_ids: set[int] = field(default_factory=set)
    started: bool = False
    generation: int = 0


_traces: dict[tuple[str, str], _TurnTrace] = {}
_generation_ids = count(1)
TraceSnapshot = Callable[[], Awaitable[tuple[bool, list[TraceEvent]]]]


def _key(session_id: str, turn_id: str) -> tuple[str, str]:
    return (session_id, turn_id)


def begin_turn_trace(session_id: str, turn_id: str) -> int:
    key = _key(session_id, turn_id)
    trace = _traces.setdefault(key, _TurnTrace())
    trace.generation = next(_generation_ids)
    trace.started = True
    if not trace.events:
        emit_trace_event(
            session_id,
            turn_id,
            stage="turn",
            status="running",
            message="Đã tiếp nhận câu hỏi và bắt đầu phân tích.",
        )
    return trace.generation


def restore_turn_trace(
    session_id: str,
    turn_id: str,
    events: list[TraceEvent | dict[str, object]],
    *,
    resume: bool = False,
) -> int:
    key = _key(session_id, turn_id)
    existing = _traces.get(key)
    if existing is None:
        restored = _TurnTrace()
        restored.events.extend(TraceEvent.model_validate(event) for event in events[-MAX_TRACE_EVENTS:])
        _traces[key] = restored
        existing = restored
    elif events and not existing.events:
        existing.events.extend(TraceEvent.model_validate(event) for event in events[-MAX_TRACE_EVENTS:])
    existing.started = True
    existing.generation = next(_generation_ids)

    if existing.events and existing.events[-1].terminal:
        previous_terminal = existing.events[-1]
        existing.events[-1] = previous_terminal.model_copy(update={"terminal": False})
        existing.deferred_event_ids.discard(previous_terminal.event_id)
    if resume:
        emit_trace_event(
            session_id,
            turn_id,
            stage="approval",
            status="running",
            message="Đang tiếp tục lượt phân tích sau khi xác nhận.",
        )
    return existing.generation


def emit_trace_event(
    session_id: str,
    turn_id: str,
    *,
    stage: str,
    status: str,
    message: str,
    task_id: str | None = None,
    task_description: str | None = None,
    attempt: int | None = None,
    max_attempts: int | None = None,
    duration_ms: float | None = None,
    attempt_id: str | None = None,
    attempt_kind: str | None = None,
    sql_dispatched_count: int | None = None,
    active_elapsed_ms: float | None = None,
    waiting_approval_ms: float | None = None,
    terminal_reason: str | None = None,
    terminal: bool = False,
    defer_broadcast: bool = False,
) -> TraceEvent:
    key = _key(session_id, turn_id)
    trace = _traces.setdefault(key, _TurnTrace())
    event = TraceEvent(
        event_id=(trace.events[-1].event_id + 1) if trace.events else 1,
        stage=stage,
        status=status,  # type: ignore[arg-type]
        message=message,
        task_id=task_id,
        task_description=task_description,
        attempt=attempt,
        max_attempts=max_attempts,
        duration_ms=round(duration_ms, 2) if duration_ms is not None else None,
        attempt_id=attempt_id,
        attempt_kind=attempt_kind,
        sql_dispatched_count=sql_dispatched_count,
        active_elapsed_ms=active_elapsed_ms,
        waiting_approval_ms=waiting_approval_ms,
        terminal_reason=terminal_reason,
        created_at=datetime.now(UTC).isoformat(),
        terminal=terminal,
    )
    trace.events.append(event)
    if defer_broadcast:
        trace.deferred_event_ids.add(event.event_id)
    else:
        _broadcast(trace, event)
    return event


def _broadcast(trace: _TurnTrace, event: TraceEvent) -> None:
    for queue in tuple(trace.subscribers):
        if queue.full():
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        queue.put_nowait(event)


def publish_trace_event(
    session_id: str,
    turn_id: str,
    event: TraceEvent,
    *,
    generation: int | None = None,
) -> None:
    """Publish an event after its containing response has been persisted."""
    trace = _traces.get(_key(session_id, turn_id))
    if (
        trace is None
        or (generation is not None and trace.generation != generation)
        or event.event_id not in trace.deferred_event_ids
    ):
        return
    trace.deferred_event_ids.discard(event.event_id)
    _broadcast(trace, event)


def discard_turn_trace(
    session_id: str, turn_id: str, *, generation: int | None = None
) -> None:
    """Release completed in-memory history; callers can replay the saved response."""
    key = _key(session_id, turn_id)
    trace = _traces.get(key)
    if trace is None or (generation is not None and trace.generation != generation):
        return
    _traces.pop(key, None)
    for queue in tuple(trace.subscribers):
        if queue.full():
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        queue.put_nowait(None)


def has_started_turn_trace(session_id: str, turn_id: str) -> bool:
    trace = _traces.get(_key(session_id, turn_id))
    return bool(trace and trace.started)


def get_trace_events(session_id: str, turn_id: str) -> list[TraceEvent]:
    trace = _traces.get(_key(session_id, turn_id))
    return list(trace.events) if trace else []


async def stream_turn_trace(
    session_id: str,
    turn_id: str,
    *,
    after_event_id: int = 0,
    create_if_missing: bool = False,
    snapshot: TraceSnapshot | None = None,
) -> AsyncIterator[TraceEvent | None]:
    key = _key(session_id, turn_id)
    trace = _traces.get(key)
    if trace is None:
        if not create_if_missing:
            return
        trace = _traces.setdefault(key, _TurnTrace())
    queue: asyncio.Queue[TraceEvent] = asyncio.Queue(maxsize=MAX_TRACE_EVENTS)
    trace.subscribers.add(queue)
    last_event_id = after_event_id
    try:
        if snapshot is not None:
            finished, saved_events = await snapshot()
            for event in saved_events:
                if event.event_id > last_event_id:
                    last_event_id = event.event_id
                    yield event
                    if event.terminal:
                        return
            if finished:
                return
        for event in tuple(trace.events):
            if event.event_id > last_event_id and event.event_id not in trace.deferred_event_ids:
                last_event_id = event.event_id
                yield event
                if event.terminal:
                    return
        while True:
            try:
                event = await asyncio.wait_for(queue.get(), timeout=HEARTBEAT_SECONDS)
            except TimeoutError:
                if snapshot is not None:
                    finished, saved_events = await snapshot()
                    for saved in saved_events:
                        if saved.event_id > last_event_id:
                            last_event_id = saved.event_id
                            yield saved
                            if saved.terminal:
                                return
                    if finished:
                        return
                yield None
                continue
            if event is None:
                return
            if snapshot is not None:
                finished, saved_events = await snapshot()
                for saved in saved_events:
                    if saved.event_id > last_event_id:
                        last_event_id = saved.event_id
                        yield saved
                        if saved.terminal:
                            return
                if finished:
                    return
            if event.event_id <= last_event_id:
                continue
            last_event_id = event.event_id
            yield event
            if event.terminal:
                return
    finally:
        trace.subscribers.discard(queue)
        if _traces.get(key) is trace and not trace.events and not trace.subscribers:
            _traces.pop(key, None)
