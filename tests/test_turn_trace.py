"""Per-turn progress event history and SSE fan-out."""

import asyncio

import pytest

from src.utils.turn_trace import (
    begin_turn_trace,
    discard_turn_trace,
    emit_trace_event,
    get_trace_events,
    publish_trace_event,
    restore_turn_trace,
    stream_turn_trace,
)


@pytest.mark.asyncio
async def test_live_stream_replays_then_receives_events_for_one_turn():
    begin_turn_trace("conversation-a", "turn-1")
    stream = stream_turn_trace("conversation-a", "turn-1")

    first = await anext(stream)
    assert first is not None and first.stage == "turn"

    emit_trace_event(
        "conversation-a",
        "turn-1",
        stage="sql_attempt",
        status="retrying",
        message="Đang thử lại.",
        task_id="task_1",
        attempt=1,
        max_attempts=4,
    )
    second = await anext(stream)
    assert second is not None
    assert second.attempt == 1
    assert second.max_attempts == 4

    emit_trace_event(
        "conversation-a",
        "turn-1",
        stage="turn",
        status="completed",
        message="Đã hoàn tất.",
        terminal=True,
    )
    last = await anext(stream)
    assert last is not None and last.terminal
    with pytest.raises(StopAsyncIteration):
        await anext(stream)


@pytest.mark.asyncio
async def test_terminal_trace_event_waits_for_persistence_before_broadcast():
    begin_turn_trace("conversation-a", "turn-terminal")
    stream = stream_turn_trace("conversation-a", "turn-terminal")
    assert (await anext(stream)).stage == "turn"
    event = emit_trace_event(
        "conversation-a",
        "turn-terminal",
        stage="turn",
        status="completed",
        message="Saved.",
        terminal=True,
        defer_broadcast=True,
    )

    waiting = asyncio.create_task(anext(stream))
    await asyncio.sleep(0)
    assert not waiting.done()
    publish_trace_event("conversation-a", "turn-terminal", event)
    assert await waiting == event
    await stream.aclose()
    discard_turn_trace("conversation-a", "turn-terminal")
    assert get_trace_events("conversation-a", "turn-terminal") == []


@pytest.mark.asyncio
async def test_stream_subscriber_survives_trace_start_race():
    stream = stream_turn_trace(
        "conversation-a", "turn-start-race", create_if_missing=True
    )
    pending_event = asyncio.create_task(anext(stream))
    await asyncio.sleep(0)
    begin_turn_trace("conversation-a", "turn-start-race")
    event = await pending_event
    assert event is not None and event.stage == "turn"
    await stream.aclose()
    discard_turn_trace("conversation-a", "turn-start-race")


@pytest.mark.asyncio
async def test_live_stream_rechecks_snapshot_before_forwarding_each_event():
    allowed = True

    async def snapshot():
        return not allowed, []

    async def next_or_none(stream):
        try:
            return await anext(stream)
        except StopAsyncIteration:
            return None

    begin_turn_trace("conversation-a", "turn-projection-change")
    stream = stream_turn_trace(
        "conversation-a", "turn-projection-change", snapshot=snapshot
    )
    assert (await anext(stream)).stage == "turn"

    waiting = asyncio.create_task(next_or_none(stream))
    await asyncio.sleep(0)
    allowed = False
    emit_trace_event(
        "conversation-a",
        "turn-projection-change",
        stage="sql_attempt",
        status="running",
        message="This event must not pass a denied snapshot.",
    )
    assert await asyncio.wait_for(waiting, timeout=1) is None
    await stream.aclose()
    discard_turn_trace("conversation-a", "turn-projection-change")


@pytest.mark.asyncio
async def test_discard_closes_subscribers_without_claiming_terminal_success():
    begin_turn_trace("conversation-a", "turn-discard")
    stream = stream_turn_trace("conversation-a", "turn-discard")
    assert (await anext(stream)).stage == "turn"
    pending_event = asyncio.create_task(anext(stream))
    await asyncio.sleep(0)

    discard_turn_trace("conversation-a", "turn-discard")
    with pytest.raises(StopAsyncIteration):
        await pending_event


@pytest.mark.asyncio
async def test_old_request_cleanup_cannot_close_a_resumed_approval_trace():
    original_generation = begin_turn_trace("conversation-a", "turn-resumed")
    terminal_event = emit_trace_event(
        "conversation-a",
        "turn-resumed",
        stage="turn",
        status="waiting",
        message="Waiting for approval.",
        terminal=True,
        defer_broadcast=True,
    )
    resumed_generation = restore_turn_trace(
        "conversation-a",
        "turn-resumed",
        get_trace_events("conversation-a", "turn-resumed"),
        resume=True,
    )
    assert resumed_generation != original_generation
    approval_terminal = emit_trace_event(
        "conversation-a",
        "turn-resumed",
        stage="turn",
        status="completed",
        message="Approval execution completed.",
        terminal=True,
        defer_broadcast=True,
    )
    saved_events = get_trace_events("conversation-a", "turn-resumed")
    discard_turn_trace(
        "conversation-a", "turn-resumed", generation=resumed_generation
    )
    next_generation = restore_turn_trace(
        "conversation-a",
        "turn-resumed",
        saved_events,
        resume=True,
    )
    assert next_generation not in {original_generation, resumed_generation}
    stream = stream_turn_trace(
        "conversation-a", "turn-resumed", after_event_id=approval_terminal.event_id
    )
    resumed_event = await anext(stream)
    assert resumed_event is not None and resumed_event.stage == "approval"

    next_event = asyncio.create_task(anext(stream))
    await asyncio.sleep(0)
    publish_trace_event(
        "conversation-a",
        "turn-resumed",
        terminal_event,
        generation=original_generation,
    )
    discard_turn_trace(
        "conversation-a", "turn-resumed", generation=original_generation
    )
    assert not next_event.done()

    event = emit_trace_event(
        "conversation-a",
        "turn-resumed",
        stage="approval_execution",
        status="running",
        message="Executing the approved query.",
    )
    assert await next_event == event
    await stream.aclose()
    discard_turn_trace(
        "conversation-a", "turn-resumed", generation=next_generation
    )


@pytest.mark.asyncio
async def test_old_stream_finalizer_does_not_remove_a_recreated_turn_trace():
    stream = stream_turn_trace(
        "conversation-a", "turn-replaced", create_if_missing=True
    )
    pending_event = asyncio.create_task(anext(stream))
    await asyncio.sleep(0)

    discard_turn_trace("conversation-a", "turn-replaced")
    generation = begin_turn_trace("conversation-a", "turn-replaced")
    with pytest.raises(StopAsyncIteration):
        await pending_event

    assert [event.stage for event in get_trace_events("conversation-a", "turn-replaced")] == [
        "turn"
    ]
    discard_turn_trace(
        "conversation-a", "turn-replaced", generation=generation
    )


def test_trace_histories_do_not_mix_conversation_or_turn_ids():
    begin_turn_trace("conversation-a", "turn-2")
    begin_turn_trace("conversation-b", "turn-2")
    emit_trace_event(
        "conversation-a",
        "turn-2",
        stage="analysis_task",
        status="running",
        message="A",
    )

    assert [event.message for event in get_trace_events("conversation-a", "turn-2")] == [
        "Đã tiếp nhận câu hỏi và bắt đầu phân tích.",
        "A",
    ]
    assert [event.message for event in get_trace_events("conversation-b", "turn-2")] == [
        "Đã tiếp nhận câu hỏi và bắt đầu phân tích."
    ]


def test_approval_execution_keeps_the_sql_attempt_number():
    from src.agents.control_pipeline.pending_store import PendingApproval
    from src.api.resource_approval import _trace_approval

    pending = PendingApproval(
        session_id="conversation-a",
        turn_id="turn-approval",
        task_id="task_1",
        sql="SELECT 1",
        snapshot={
            "trace_events": [
                {
                    "task_id": "task_1",
                    "stage": "sql_attempt",
                    "attempt": 2,
                    "max_attempts": 4,
                }
            ],
            "plan": {
                "tasks": [
                    {
                        "task_id": "task_1",
                        "description": "Compare revenue",
                        "retry_count": 1,
                    }
                ]
            },
        },
    )

    _trace_approval(pending, "completed", "Query approved.")
    event = get_trace_events("conversation-a", "turn-approval")[-1]

    assert event.stage == "approval_execution"
    assert event.attempt == 2
    assert event.max_attempts == 4


def test_trace_event_preserves_g3_budget_telemetry_fields():
    begin_turn_trace("conversation-g3", "turn-g3-trace")
    try:
        ev = emit_trace_event(
            "conversation-g3",
            "turn-g3-trace",
            stage="turn",
            status="completed",
            message="Budget telemetry check.",
            attempt_id="att_abc123",
            attempt_kind="primary",
            sql_dispatched_count=3,
            active_elapsed_ms=412.5,
            waiting_approval_ms=9500.0,
            terminal_reason="sql_budget_exhausted",
            terminal=True,
        )
        assert ev.attempt_id == "att_abc123"
        assert ev.attempt_kind == "primary"
        assert ev.sql_dispatched_count == 3
        assert ev.active_elapsed_ms == 412.5
        assert ev.waiting_approval_ms == 9500.0
        assert ev.terminal_reason == "sql_budget_exhausted"
        events = get_trace_events("conversation-g3", "turn-g3-trace")
        assert events[-1].sql_dispatched_count == 3
        assert events[-1].terminal_reason == "sql_budget_exhausted"
    finally:
        discard_turn_trace("conversation-g3", "turn-g3-trace")
