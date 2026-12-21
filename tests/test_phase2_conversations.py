"""TDD Test Suite cho Giai đoạn 2: LangGraph Memory & Conversation Management.

Bao gồm:
1. Kiểm tra tính bền vững của SqliteSaver (Checkpoint tồn tại qua các instance khác nhau).
2. Kiểm tra API CRUD Conversations (/api/v1/conversations).
3. Kiểm tra bảo vệ quyền sở hữu cuộc trò chuyện giữa các User (Isolation).
4. Kiểm tra Hook tự động lưu câu hỏi và câu trả lời vào bảng Messages sau khi gọi /api/v1/query/ask.
"""

import asyncio
import json
import sqlite3
import subprocess
import sys
import uuid
from datetime import date
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient
from langgraph.checkpoint.sqlite import SqliteSaver

from src.api.main import app
from src.database import init_db


@pytest.fixture(autouse=True)
async def setup_test_db():
    """Khởi tạo database trước mỗi test."""
    await init_db()


def test_sqlite_checkpointer_persistence(tmp_path):
    """Kiểm tra SqliteSaver lưu và nạp lại trạng thái bền vững từ file đĩa."""
    db_file = str(tmp_path / "test_checkpoints.sqlite")

    # Instance 1: Ghi checkpoint
    conn1 = sqlite3.connect(db_file, check_same_thread=False)
    saver1 = SqliteSaver(conn1)
    saver1.setup()

    config = {"configurable": {"thread_id": "thread_demo_1", "checkpoint_ns": ""}}
    checkpoint = {
        "v": 1,
        "ts": "2026-10-10T00:00:00Z",
        "id": "chk_001",
        "channel_values": {"messages": ["Xin chào", "Tôi là trợ lý AI"]},
        "channel_versions": {"messages": 1},
        "versions_seen": {},
        "pending_sends": [],
    }
    metadata = {"source": "input", "step": 1, "writes": {}, "parents": {}}

    saver1.put(config, checkpoint, metadata, {})
    conn1.close()

    # Instance 2: Kết nối file mới và đọc lại checkpoint
    conn2 = sqlite3.connect(db_file, check_same_thread=False)
    saver2 = SqliteSaver(conn2)
    recovered_tuple = saver2.get_tuple(config)

    assert recovered_tuple is not None
    assert recovered_tuple.checkpoint["channel_values"]["messages"] == [
        "Xin chào",
        "Tôi là trợ lý AI",
    ]
    conn2.close()


@pytest.mark.parametrize(
    ("start", "end", "grain", "previous"),
    [
        (
            date(2024, 3, 1),
            date(2024, 4, 1),
            "month",
            (date(2024, 2, 1), date(2024, 3, 1)),
        ),
        (
            date(2024, 1, 1),
            date(2024, 4, 1),
            "quarter",
            (date(2023, 10, 1), date(2024, 1, 1)),
        ),
        (
            date(2024, 1, 1),
            date(2025, 1, 1),
            "year",
            (date(2023, 1, 1), date(2024, 1, 1)),
        ),
    ],
)
def test_previous_calendar_period_uses_explicit_grain(start, end, grain, previous):
    from src.agents.analytics.comparison_period import previous_calendar_period

    assert previous_calendar_period(start, end, grain) == previous


def test_previous_calendar_period_rejects_irregular_range():
    from src.agents.analytics.comparison_period import previous_calendar_period

    with pytest.raises(ValueError):
        previous_calendar_period(date(2024, 2, 15), date(2024, 3, 15), "month")


@pytest.mark.asyncio
async def test_eligible_history_excludes_pending_and_other_conversations(api_headers):
    from src.api.conversation_turns import eligible_history
    from src.database.models import Message
    from src.database.session import get_session_factory

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        first = (
            await client.post("/api/v1/conversations", headers=headers, json={})
        ).json()["id"]
        other = (
            await client.post("/api/v1/conversations", headers=headers, json={})
        ).json()["id"]

    good, pending, blocked, foreign = (str(uuid.uuid4()) for _ in range(4))
    async with get_session_factory()() as db:
        for conversation, turn, status in [
            (first, good, "COMPLETED"),
            (first, pending, "PENDING_APPROVAL"),
            (first, blocked, "SECURITY_BLOCKED"),
            (other, foreign, "COMPLETED"),
        ]:
            db.add_all(
                [
                    Message(
                        conversation_id=conversation,
                        sender="user",
                        turn_id=turn,
                        content=f"question {turn}",
                    ),
                    Message(
                        conversation_id=conversation,
                        sender="assistant",
                        turn_id=turn,
                        status=status,
                        content="sensitive result",
                    ),
                ]
            )
        await db.commit()
        history, truncated = await eligible_history(db, first)

    assert history == [
        {
            "turn_id": good,
            "question": f"question {good}",
            "resolved_question": None,
            "resolution_origin": "inferred_legacy",
            "analysis_mode": None,
            "assumptions": [],
            "comparison": None,
            "incomplete": False,
        }
    ]
    assert not truncated


@pytest.mark.asyncio
async def test_supervisor_binds_resolution_before_invoking_graph(tmp_path, monkeypatch):
    from unittest.mock import MagicMock

    from langchain_core.messages import AIMessage

    from src.agents.analytics.intent import (
        build_default_resolver_catalog,
        resolve_analysis_intent,
    )
    from src.agents.supervisor import arun_supervisor
    from src.api.analysis_context import (
        ConversationScopeState,
        ScopeHeadCandidate,
        summarize_context_for_llm,
    )
    from src.models.analysis import (
        AnalysisIntentDraft,
        FilterDraft,
        MetricDraft,
        PeriodDraft,
    )
    from src.models.artifacts import InputPreflightEvaluation, PreflightDecision
    from src.utils.db_connector import get_current_source_identity
    from src.utils.session_context import current_resolved_question
    from src.utils.session_tracer import SessionTracer

    source_id = str(uuid.uuid4())
    source_identity = get_current_source_identity()
    prior_res = resolve_analysis_intent(
        "Doanh thu tháng 1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range",
                start="1995-01-01",
                end_exclusive="1995-02-01",
                grain="month",
            ),
        ),
        catalog=build_default_resolver_catalog(),
        source_identity=source_identity,
    )
    assert prior_res.status == "resolved" and prior_res.context is not None
    head = ScopeHeadCandidate(
        turn_id=source_id,
        question="Doanh thu tháng 1/1995",
        status="COMPLETED",
        resolved_reference_turn_id=None,
        analysis_context=prior_res.context,
        summary_for_llm=summarize_context_for_llm(
            source_id, "Doanh thu tháng 1/1995", prior_res.context
        ),
    )
    scope_state = ConversationScopeState(
        eligible_heads=[head],
        all_reusable_turns={source_id: head},
        has_any_prior_turns=True,
    )

    resolved = "Vẫn kỳ đó, chỉ MACHINERY"
    draft = AnalysisIntentDraft(
        scope_action="inherit",
        filters=[FilterDraft(column="customer_segment", operator="eq", value="MACHINERY")],
    )
    evaluation = InputPreflightEvaluation(
        is_safe=True,
        needs_clarification=False,
        resolved_question=resolved,
        source_turn_ids=[source_id],
        analysis_mode="MULTI_STEP",
        intent_draft=draft,
    )
    monkeypatch.setattr(
        "src.agents.supervisor.evaluate_input_preflight",
        lambda **kwargs: PreflightDecision(
            decision="ALLOWED",
            is_safe=True,
            evaluation=evaluation,
            intent_draft=draft,
        ),
    )
    events = []

    async def bind(value):
        events.append(("bound", value))

    async def invoke(state, **kwargs):
        from src.utils.session_context import (
            current_analysis_mode,
            get_bound_turn_scope,
        )

        bound = get_bound_turn_scope(session_id="test-resolution")
        events.append(
            (
                "invoke",
                state.get("original_question"),
                bound.analysis_context["context_hash"] if bound and bound.analysis_context else None,
                current_analysis_mode.get(),
            )
        )
        from src.models.artifacts import QueryArtifact

        return {
            "messages": [state["messages"][-1], AIMessage(content="Doanh thu thuần đạt 100.00 USD.")],
            "artifacts": [
                QueryArtifact(
                    task_id="task_1",
                    sql=(
                        "SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue "
                        "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
                        "JOIN customer c ON o.o_custkey = c.c_custkey "
                        "WHERE o.o_orderdate >= DATE '1995-01-01' AND o.o_orderdate < DATE '1995-02-01' "
                        "AND c.c_mktsegment = 'MACHINERY'"
                    ),
                    status="SUCCESS",
                    columns=["net_revenue"],
                    data=[{"net_revenue": "100.0000"}],
                    row_count=1,
                    data_schema_version=1,
                    data_encoding="typed-v1",
                    column_types={"net_revenue": {"type": "decimal"}},
                )
            ],
        }

    agent = MagicMock()
    agent.checkpointer = None
    agent.ainvoke = invoke
    result = await arun_supervisor(
        question="Vẫn kỳ đó, chỉ MACHINERY",
        session_id="test-resolution",
        agent=agent,
        tracer=SessionTracer(session_id="test-resolution", base_dir=tmp_path),
        scope_state=scope_state,
        bind_resolution=bind,
    )

    assert result["status"] == "COMPLETED"
    assert events[0][0] == "bound"
    assert events[0][1]["source_turn_ids"] == [source_id]
    assert events[0][1]["resolved_reference_turn_id"] == source_id
    assert events[1][0] == "invoke"
    assert events[1][1] == "Vẫn kỳ đó, chỉ MACHINERY"
    assert events[1][2] == result["analysis_context"]["context_hash"]
    assert events[1][3] == "MULTI_STEP"
    assert result["turn_resolution"]["resolution_origin"] == "persisted"
    assert current_resolved_question.get() is None


@pytest.mark.asyncio
async def test_supervisor_does_not_mix_independent_question_with_pending_clarification(
    tmp_path, monkeypatch
):
    from unittest.mock import MagicMock

    from langchain_core.messages import AIMessage

    from src.agents.supervisor import arun_supervisor
    from src.api.analysis_context import (
        ConversationScopeState,
        PendingClarificationState,
    )
    from src.models.analysis import AnalysisIntentDraft, MetricDraft, PeriodDraft
    from src.models.artifacts import InputPreflightEvaluation, PreflightDecision
    from src.utils.session_tracer import SessionTracer

    pending_draft = AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="net_revenue")],
        missing_user_inputs=["period"],
    )
    scope_state = ConversationScopeState(
        pending_clarification=PendingClarificationState(
            turn_id="pending-turn",
            original_question="Doanh thu?",
            clarification_question="Bạn muốn xem kỳ nào?",
            draft=pending_draft,
            missing_fields=["period"],
        ),
        has_any_prior_turns=True,
    )
    standalone_draft = AnalysisIntentDraft(
        scope_action="reset",
        metrics=[MetricDraft(metric_ref="net_revenue")],
        period=PeriodDraft(kind="all_available"),
    )
    evaluation = InputPreflightEvaluation(
        is_safe=True,
        needs_clarification=False,
        analysis_mode="DIRECT",
        intent_draft=standalone_draft,
    )
    monkeypatch.setattr(
        "src.agents.supervisor.evaluate_input_preflight",
        lambda **kwargs: PreflightDecision(
            decision="ALLOWED",
            is_safe=True,
            evaluation=evaluation,
            intent_draft=standalone_draft,
        ),
    )
    calls = []

    async def invoke(state, **kwargs):
        from src.models.artifacts import QueryArtifact

        calls.append(state)
        return {
            "messages": [*state["messages"], AIMessage(content="Doanh thu thuần đạt 250.00 USD.")],
            "artifacts": [
                QueryArtifact(
                    task_id="task_1",
                    sql="SELECT SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue FROM lineitem l",
                    status="SUCCESS",
                    columns=["net_revenue"],
                    data=[{"net_revenue": "250.0000"}],
                    row_count=1,
                    data_schema_version=1,
                    data_encoding="typed-v1",
                    column_types={"net_revenue": {"type": "decimal"}},
                )
            ],
        }

    agent = MagicMock()
    agent.checkpointer = None
    agent.ainvoke = invoke
    bindings = []

    async def bind(value):
        bindings.append(value)

    question = "Tổng doanh thu toàn bộ lịch sử"
    result = await arun_supervisor(
        question=question,
        session_id="independent-after-clarification",
        agent=agent,
        tracer=SessionTracer(
            session_id="independent-after-clarification", base_dir=tmp_path
        ),
        scope_state=scope_state,
        bind_resolution=bind,
    )

    assert result["status"] == "COMPLETED"
    assert bindings[0]["resolution_origin"] == "standalone"
    assert bindings[0]["source_turn_ids"] == []
    assert "clarification_turn_id" not in result["turn_resolution"]
    assert [message.content for message in calls[0]["messages"]] == [question]


def test_turn_resolution_derives_previous_calendar_period_and_records_provenance():
    from src.agents.turn_resolution import build_turn_resolution
    from src.models.artifacts import InputPreflightEvaluation

    evaluation = InputPreflightEvaluation(
        is_safe=True,
        needs_clarification=False,
        resolved_question="Doanh thu tháng 4/1995 giảm so với kỳ nào?",
        comparison_kind="previous_period",
        focal_start="1995-04-01",
        focal_end_exclusive="1995-05-01",
        focal_grain="month",
        analysis_mode="MULTI_STEP",
    )
    resolved, record = build_turn_resolution(
        "Doanh thu tháng 4/1995 giảm ở đâu?", evaluation
    )

    assert "1995-03-01 đến trước 1995-04-01" in resolved
    assert record["comparison"] == {
        "kind": "previous_period",
        "source": "derived",
        "focal_start": "1995-04-01",
        "focal_end_exclusive": "1995-05-01",
        "grain": "month",
        "comparison_start": "1995-03-01",
        "comparison_end_exclusive": "1995-04-01",
    }
    assert record["assumptions"]


def test_turn_resolution_rejects_unknown_source_turn():
    from src.agents.turn_resolution import build_turn_resolution
    from src.models.artifacts import InputPreflightEvaluation

    evaluation = InputPreflightEvaluation(
        is_safe=True,
        needs_clarification=False,
        resolved_question="Doanh thu tháng 1/1995",
        source_turn_ids=["not-in-history"],
    )
    with pytest.raises(ValueError, match="unavailable"):
        build_turn_resolution("Vẫn kỳ đó", evaluation, [])


def test_standalone_question_does_not_inherit_pending_clarification():
    from src.agents.turn_resolution import build_turn_resolution
    from src.models.artifacts import InputPreflightEvaluation

    evaluation = InputPreflightEvaluation(is_safe=True, needs_clarification=False)
    question = "Tổng doanh thu năm 1996"
    resolved, record = build_turn_resolution(
        question,
        evaluation,
        clarification_context=("Doanh thu?", "Bạn muốn xem năm nào?"),
        clarification_turn_id="pending-turn",
    )

    assert resolved == question
    assert record["resolution_origin"] == "standalone"
    assert record["source_turn_ids"] == []
    assert "clarification_turn_id" not in record


def test_pending_clarification_is_bound_only_when_cited():
    from src.agents.turn_resolution import build_turn_resolution
    from src.models.artifacts import InputPreflightEvaluation

    evaluation = InputPreflightEvaluation(
        is_safe=True,
        needs_clarification=False,
        resolved_question="Doanh thu thuần năm 1995",
        source_turn_ids=["pending-turn"],
    )
    resolved, record = build_turn_resolution(
        "1995",
        evaluation,
        clarification_context=("Doanh thu?", "Bạn muốn xem năm nào?"),
        clarification_turn_id="pending-turn",
    )

    assert resolved == "Doanh thu thuần năm 1995"
    assert record["source_turn_ids"] == []
    assert record["clarification_turn_id"] == "pending-turn"
    assert record["resolution_origin"] == "persisted"


def test_followup_preserves_paraphrased_assumption_and_recalculates_changed_period():
    from src.agents.turn_resolution import build_turn_resolution
    from src.models.artifacts import InputPreflightEvaluation

    assumption = "Kỳ đối chiếu giả định: 1995-03-01 đến trước 1995-04-01."
    prior = {
        "turn_id": "april-turn",
        "question": "Điều tra doanh thu tháng 4/1995",
        "resolved_question": "Doanh thu tháng 4/1995 so với tháng 3/1995",
        "resolution_origin": "persisted",
        "analysis_mode": "MULTI_STEP",
        "assumptions": [assumption],
        "comparison": {
            "kind": "previous_period",
            "source": "derived",
            "focal_start": "1995-04-01",
            "focal_end_exclusive": "1995-05-01",
            "grain": "month",
            "comparison_start": "1995-03-01",
            "comparison_end_exclusive": "1995-04-01",
        },
    }
    paraphrase = InputPreflightEvaluation(
        is_safe=True,
        needs_clarification=False,
        resolved_question="Chỉ MACHINERY; so với tháng liền trước.",
        source_turn_ids=["april-turn"],
        analysis_mode="MULTI_STEP",
        comparison_kind="previous_period",
        focal_start="1995-04-01",
        focal_end_exclusive="1995-05-01",
        focal_grain="month",
    )
    resolved_same, same = build_turn_resolution("Chỉ MACHINERY", paraphrase, [prior])
    assert same["assumptions"] == [assumption]
    assert assumption in resolved_same

    changed = paraphrase.model_copy(
        update={
            "resolved_question": "Tháng 5/1995; so với tháng 3/1995",
            "focal_start": "1995-05-01",
            "focal_end_exclusive": "1995-06-01",
        }
    )
    resolved_new, new = build_turn_resolution(
        "Tháng 5 thay cho tháng 4", changed, [prior]
    )
    assert assumption not in new["assumptions"]
    assert "1995-04-01 đến trước 1995-05-01" in new["assumptions"][0]
    assert "Kỳ đối chiếu trước đã được thay thế" in resolved_new
    assert new["comparison"]["comparison_start"] == "1995-04-01"
    assert new["comparison"]["focal_start"] == "1995-05-01"


def test_multistep_followup_honors_explicit_no_comparison():
    from src.agents.turn_resolution import build_turn_resolution
    from src.models.artifacts import InputPreflightEvaluation

    assumption = "Kỳ đối chiếu giả định: 1995-03-01 đến trước 1995-04-01."
    prior = {
        "turn_id": "april-investigation",
        "question": "Điều tra doanh thu tháng 4/1995",
        "resolved_question": "Doanh thu tháng 4/1995 so với tháng 3/1995",
        "resolution_origin": "persisted",
        "analysis_mode": "MULTI_STEP",
        "assumptions": [assumption],
        "comparison": {
            "kind": "previous_period",
            "source": "derived",
            "focal_start": "1995-04-01",
            "focal_end_exclusive": "1995-05-01",
            "grain": "month",
            "comparison_start": "1995-03-01",
            "comparison_end_exclusive": "1995-04-01",
        },
    }
    evaluation = InputPreflightEvaluation(
        is_safe=True,
        needs_clarification=False,
        resolved_question=(
            "Hai bảng phân rã doanh thu tháng 4 theo phân khúc và khu vực; "
            "không so sánh với tháng trước."
        ),
        source_turn_ids=["april-investigation"],
        analysis_mode="MULTI_STEP",
        comparison_kind="none",
        focal_start="1995-04-01",
        focal_end_exclusive="1995-05-01",
        focal_grain="month",
    )

    resolved, record = build_turn_resolution(
        "Phân rã riêng doanh thu tháng 4 theo phân khúc và khu vực, không so sánh",
        evaluation,
        [prior],
    )

    assert record["analysis_mode"] == "MULTI_STEP"
    assert record["comparison"] is None
    assert record["assumptions"] == []
    assert assumption not in resolved


def test_direct_followup_keeps_requested_inherited_comparison_provenance():
    from src.agents.turn_resolution import build_turn_resolution
    from src.models.artifacts import InputPreflightEvaluation

    assumption = "Kỳ đối chiếu giả định: 1995-03-01 đến trước 1995-04-01."
    prior = {
        "turn_id": "april-investigation",
        "question": "Điều tra doanh thu tháng 4/1995",
        "resolved_question": "Doanh thu tháng 4/1995 so với tháng 3/1995",
        "resolution_origin": "persisted",
        "analysis_mode": "MULTI_STEP",
        "assumptions": [assumption],
        "comparison": {
            "kind": "previous_period",
            "source": "derived",
            "focal_start": "1995-04-01",
            "focal_end_exclusive": "1995-05-01",
            "grain": "month",
            "comparison_start": "1995-03-01",
            "comparison_end_exclusive": "1995-04-01",
        },
    }
    evaluation = InputPreflightEvaluation(
        is_safe=True,
        needs_clarification=False,
        resolved_question="Chỉ lấy hai tổng doanh thu tháng 4 và tháng 3/1995",
        source_turn_ids=["april-investigation"],
        analysis_mode="DIRECT",
        comparison_kind="previous_period",
        focal_start="1995-04-01",
        focal_end_exclusive="1995-05-01",
        focal_grain="month",
    )

    resolved, record = build_turn_resolution(
        "Cho tôi hai tổng doanh thu và mức chênh lệch",
        evaluation,
        [prior],
    )

    assert record["analysis_mode"] == "DIRECT"
    assert record["comparison"] == prior["comparison"]
    assert record["assumptions"] == [assumption]
    assert assumption in resolved


@pytest.mark.asyncio
async def test_eligible_history_marks_truncation_and_uses_only_valid_resolution(
    api_headers,
):
    from src.api.conversation_turns import eligible_history
    from src.database.models import Message
    from src.database.session import get_session_factory

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        conversation_id = (
            await client.post("/api/v1/conversations", headers=headers, json={})
        ).json()["id"]

    turns = [str(uuid.uuid4()) for _ in range(13)]
    async with get_session_factory()() as db:
        for index, turn_id in enumerate(turns):
            question = f"question {index}"
            metadata = {
                "_resolution": {
                    "schema_version": 1,
                    "original_question": question,
                    "resolved_question": f"resolved {index}",
                    "source_turn_ids": [],
                    "resolution_origin": "standalone",
                    "assumptions": ["assumption"],
                }
            }
            db.add_all(
                [
                    Message(
                        conversation_id=conversation_id,
                        sender="user",
                        turn_id=turn_id,
                        content=question,
                    ),
                    Message(
                        conversation_id=conversation_id,
                        sender="assistant",
                        turn_id=turn_id,
                        status="COMPLETED",
                        content="answer",
                        metadata_json=metadata,
                    ),
                ]
            )
        await db.commit()
        history, truncated = await eligible_history(db, conversation_id, limit=12)

    assert len(history) == 12
    assert truncated
    assert all(item["resolved_question"] for item in history)
    assert all(item["resolution_origin"] == "standalone" for item in history)


@pytest.mark.asyncio
async def test_eligible_history_never_uses_partially_clipped_scope(api_headers):
    from src.agents.turn_resolution import (
        ContextResolutionClarificationError,
        build_turn_resolution,
    )
    from src.api.conversation_turns import eligible_history
    from src.database.models import Message
    from src.database.session import get_session_factory
    from src.models.artifacts import InputPreflightEvaluation

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        conversation_id = (
            await client.post("/api/v1/conversations", headers=headers, json={})
        ).json()["id"]

    turn_id = str(uuid.uuid4())
    question = "Doanh thu tháng 1/1995 " + "x" * 4100 + " chỉ MACHINERY"
    resolution = {
        "schema_version": 1,
        "original_question": question,
        "resolved_question": "Doanh thu tháng 1/1995 chỉ MACHINERY",
        "source_turn_ids": [],
        "resolution_origin": "standalone",
        "assumptions": [],
    }
    async with get_session_factory()() as db:
        db.add_all(
            [
                Message(
                    conversation_id=conversation_id,
                    sender="user",
                    turn_id=turn_id,
                    content=question,
                ),
                Message(
                    conversation_id=conversation_id,
                    sender="assistant",
                    turn_id=turn_id,
                    status="COMPLETED",
                    content="answer",
                    metadata_json={"_resolution": resolution},
                ),
            ]
        )
        await db.commit()
        history, truncated = await eligible_history(db, conversation_id)

    item = history[0]
    assert truncated
    assert item["incomplete"] is True
    assert item["resolved_question"] is None
    assert item["assumptions"] == []
    assert "MACHINERY" not in item["question"]
    evaluation = InputPreflightEvaluation(
        is_safe=True,
        needs_clarification=False,
        resolved_question="Doanh thu tháng 1/1995 chỉ MACHINERY",
        source_turn_ids=[turn_id],
    )
    with pytest.raises(ContextResolutionClarificationError):
        build_turn_resolution("Vẫn kỳ đó", evaluation, history)


@pytest.mark.asyncio
async def test_conversations_crud_api(api_headers):
    """Kiểm tra đầy đủ vòng đời CRUD của API /api/v1/conversations."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = await api_headers("Analyst")

        # 1. Tạo cuộc trò chuyện mới
        conv_title = "Phân tích doanh số quý 3"
        res_create = await client.post(
            "/api/v1/conversations",
            json={"title": conv_title},
            headers=headers,
        )
        assert res_create.status_code == 201
        created_data = res_create.json()
        conv_id = created_data["id"]
        assert created_data["title"] == conv_title
        assert "created_at" in created_data

        # 2. Lấy danh sách cuộc trò chuyện
        res_list = await client.get("/api/v1/conversations", headers=headers)
        assert res_list.status_code == 200
        items = res_list.json()
        assert any(item["id"] == conv_id for item in items)

        # 3. Lấy chi tiết cuộc trò chuyện kèm messages
        res_detail = await client.get(
            f"/api/v1/conversations/{conv_id}",
            headers=headers,
        )
        assert res_detail.status_code == 200
        detail_data = res_detail.json()
        assert detail_data["id"] == conv_id
        assert detail_data["title"] == conv_title
        assert isinstance(detail_data["messages"], list)

        # 4. Đổi tên cuộc trò chuyện
        new_title = "Phân tích doanh số quý 3 (Đã cập nhật)"
        res_patch = await client.patch(
            f"/api/v1/conversations/{conv_id}",
            json={"title": new_title},
            headers=headers,
        )
        assert res_patch.status_code == 200
        assert res_patch.json()["title"] == new_title

        # 5. Xóa cuộc trò chuyện
        res_del = await client.delete(
            f"/api/v1/conversations/{conv_id}",
            headers=headers,
        )
        assert res_del.status_code == 200

        # 6. Kiểm tra không còn tồn tại
        res_get_deleted = await client.get(
            f"/api/v1/conversations/{conv_id}",
            headers=headers,
        )
        assert res_get_deleted.status_code == 404


@pytest.mark.asyncio
async def test_conversation_ownership_isolation(api_headers):
    """Kiểm tra User B không thể truy cập hoặc thao tác trên cuộc trò chuyện của User A."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers_a = await api_headers("Analyst")
        headers_b = await api_headers("Analyst")

        # User A tạo cuộc trò chuyện
        res_create = await client.post(
            "/api/v1/conversations",
            json={"title": "Bí mật kinh doanh của User A"},
            headers=headers_a,
        )
        assert res_create.status_code == 201
        conv_id = res_create.json()["id"]

        # User B cố gắng đọc cuộc trò chuyện của User A -> Phải trả về 404
        res_read_b = await client.get(
            f"/api/v1/conversations/{conv_id}",
            headers=headers_b,
        )
        assert res_read_b.status_code == 404

        # User B cố gắng đổi tên cuộc trò chuyện của User A -> Phải trả về 404
        res_patch_b = await client.patch(
            f"/api/v1/conversations/{conv_id}",
            json={"title": "Hacked title"},
            headers=headers_b,
        )
        assert res_patch_b.status_code == 404

        # User B cố gắng xóa cuộc trò chuyện của User A -> Phải trả về 404
        res_del_b = await client.delete(
            f"/api/v1/conversations/{conv_id}",
            headers=headers_b,
        )
        assert res_del_b.status_code == 404


@pytest.mark.asyncio
async def test_auto_record_query_to_conversation(
    monkeypatch: pytest.MonkeyPatch,
    api_headers,
) -> None:
    """Kiểm tra luồng gọi /api/v1/query/ask tự động lưu Conversation và Messages vào database."""
    supervisor = AsyncMock(
            return_value={
                "status": "COMPLETED",
                "final_answer": "Kết quả thử.",
                "sql": "SELECT 1 AS result",
            }
    )
    monkeypatch.setattr("src.api.routes.query.arun_supervisor", supervisor)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = await api_headers("Analyst")
        session_id = (
            await client.post("/api/v1/conversations", headers=headers, json={})
        ).json()["id"]

        # Gửi câu hỏi qua /ask
        question_text = "Câu hỏi test tự động lưu lịch sử hội thoại"
        turn_id = str(uuid.uuid4())
        res_ask = await client.post(
            "/api/v1/query/ask",
            json={
                "question": question_text,
                "turn_id": turn_id,
                "session_id": session_id,
            },
            headers=headers,
        )
        assert res_ask.status_code == 200
        assert supervisor.await_args.kwargs["thread_id"] == f"{session_id}:{turn_id}"

        # Kiểm tra API /conversations/{session_id} đã có cuộc trò chuyện và 2 messages
        res_conv = await client.get(
            f"/api/v1/conversations/{session_id}",
            headers=headers,
        )
        assert res_conv.status_code == 200
        conv_data = res_conv.json()
        assert conv_data["id"] == session_id
        assert len(conv_data["messages"]) >= 2

        # Tin nhắn người dùng
        user_msg = conv_data["messages"][0]
        assert user_msg["sender"] == "user"
        assert user_msg["content"] == question_text

        # Tin nhắn phản hồi của Assistant
        asst_msg = conv_data["messages"][1]
        assert asst_msg["sender"] == "assistant"
        assert asst_msg["metadata_json"] is not None
        assert "status" in asst_msg["metadata_json"]


@pytest.mark.asyncio
async def test_turn_admission_delete_and_retry(
    api_headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    entered = asyncio.Event()
    release = asyncio.Event()

    async def supervisor(question: str, **_: object) -> dict:
        if question == "Đợi A":
            entered.set()
            await release.wait()
        return {
            "status": "COMPLETED",
            "final_answer": question,
            "sql": "SELECT 1 AS result",
        }

    agent = AsyncMock(side_effect=supervisor)
    monkeypatch.setattr("src.api.routes.query.arun_supervisor", agent)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        create = "/api/v1/conversations"
        session_a = (await client.post(create, headers=headers, json={})).json()["id"]
        session_b = (await client.post(create, headers=headers, json={})).json()["id"]
        payload_a = {
            "session_id": session_a,
            "turn_id": str(uuid.uuid4()),
            "question": "Đợi A",
        }
        payload_b = {
            "session_id": session_b,
            "turn_id": str(uuid.uuid4()),
            "question": "Trả B",
        }
        path_a = f"{create}/{session_a}"
        ask = "/api/v1/query/ask"
        task = asyncio.create_task(client.post(ask, headers=headers, json=payload_a))
        try:
            await asyncio.wait_for(entered.wait(), 5)
            detail = await client.get(path_a, headers=headers)
            assert detail.json()["active_turn_id"] == payload_a["turn_id"]
            assert detail.json()["messages"][-1]["status"] == "RUNNING"
            for turn_id in (payload_a["turn_id"], str(uuid.uuid4())):
                busy = await client.post(
                    ask, headers=headers, json={**payload_a, "turn_id": turn_id}
                )
                assert busy.status_code == 409
            assert (await client.delete(path_a, headers=headers)).status_code == 409
            answer_b = await client.post(ask, headers=headers, json=payload_b)
            assert answer_b.json()["final_answer"] == "Trả B"
        finally:
            release.set()
            answer_a = await task
        assert answer_a.json()["final_answer"] == "Đợi A"
        assert (
            await client.post(ask, headers=headers, json=payload_a)
        ).json() == answer_a.json()
        conflict = await client.post(
            ask, headers=headers, json={**payload_a, "question": "Câu khác"}
        )
        assert conflict.json()["detail"]["code"] == "TURN_ID_CONFLICT"
        assert (await client.delete(path_a, headers=headers)).status_code == 200
        assert (
            await client.post(ask, headers=headers, json=payload_a)
        ).status_code == 404
        assert agent.await_count == 2


@pytest.mark.asyncio
async def test_recover_running_turn_and_continue_clarification(
    api_headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src.config import get_settings
    from src.database.models import Message
    from src.database.session import get_session_factory

    agent = AsyncMock(
        side_effect=[
            {"status": "CLARIFICATION_REQUIRED", "clarification_question": "Năm nào?"},
            {"status": "COMPLETED", "final_answer": "Doanh thu 1995"},
        ]
    )
    monkeypatch.setattr("src.api.routes.query.arun_supervisor", agent)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        created = await client.post("/api/v1/conversations", headers=headers, json={})
        session_id = created.json()["id"]
        stale = str(uuid.uuid4())
        async with get_session_factory()() as db:
            db.add_all(
                [
                    Message(
                        conversation_id=session_id,
                        sender="user",
                        turn_id=stale,
                        content="Câu cũ",
                    ),
                    Message(
                        conversation_id=session_id,
                        sender="assistant",
                        turn_id=stale,
                        content="",
                        status="RUNNING",
                        metadata_json={"question": "Câu cũ"},
                    ),
                ]
            )
            await db.commit()
        path = f"/api/v1/conversations/{session_id}"
        restarted = await asyncio.to_thread(
            subprocess.run,
            [
                sys.executable,
                "-B",
                "-c",
                """
import asyncio
import json
import sys
from httpx import ASGITransport, AsyncClient
from src.api.main import app
from src.config import get_settings

async def recover():
    db_url, path, headers = json.load(sys.stdin)
    get_settings().database_url = db_url
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(path, headers=headers)
        response.raise_for_status()
        print(response.json()["messages"][-1]["status"])

asyncio.run(recover())
""",
            ],
            input=json.dumps([get_settings().database_url, path, headers]),
            text=True,
            capture_output=True,
            check=True,
            timeout=30,
        )
        assert restarted.stdout.strip() == "ERROR"
        detail = (await client.get(path, headers=headers)).json()
        assert detail["active_turn_id"] is None
        assert detail["messages"][-1]["status"] == "ERROR"
        ask = "/api/v1/query/ask"
        for question, expected in [
            ("Doanh thu?", "CLARIFICATION_REQUIRED"),
            ("1995", "COMPLETED"),
        ]:
            response = await client.post(
                ask,
                headers=headers,
                json={
                    "session_id": session_id,
                    "turn_id": str(uuid.uuid4()),
                    "question": question,
                },
            )
            assert response.json()["status"] == expected
        assert agent.await_args.kwargs["clarification_context"] == (
            "Doanh thu?",
            "Năm nào?",
        )


@pytest.mark.asyncio
async def test_truncated_pending_clarification_is_not_reused(
    api_headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy import select

    from src.database.models import Message
    from src.database.session import get_session_factory

    agent = AsyncMock(
        side_effect=[
            {"status": "CLARIFICATION_REQUIRED", "clarification_question": "Năm nào?"},
            {"status": "COMPLETED", "final_answer": "Doanh thu 1995"},
        ]
    )
    monkeypatch.setattr("src.api.routes.query.arun_supervisor", agent)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        created = await client.post("/api/v1/conversations", headers=headers, json={})
        session_id = created.json()["id"]
        first_turn = str(uuid.uuid4())
        await client.post(
            "/api/v1/query/ask",
            headers=headers,
            json={
                "session_id": session_id,
                "turn_id": first_turn,
                "question": "Doanh thu?",
            },
        )
        async with get_session_factory()() as db:
            pending = await db.scalar(
                select(Message).where(
                    Message.conversation_id == session_id,
                    Message.turn_id == first_turn,
                    Message.sender == "assistant",
                )
            )
            pending.metadata_json = {
                **(pending.metadata_json or {}),
                "_clarification_questions": "x" * 12000,
                "_clarification_questions_truncated": True,
            }
            await db.commit()
        second = await client.post(
            "/api/v1/query/ask",
            headers=headers,
            json={
                "session_id": session_id,
                "turn_id": str(uuid.uuid4()),
                "question": "1995",
            },
        )

    assert second.json()["status"] == "COMPLETED"
    assert "clarification_context" not in agent.await_args.kwargs
    assert agent.await_args.kwargs["clarification_turn_id"] is None
    assert agent.await_args.kwargs["conversation_history_truncated"] is True


def test_conversation_schema_upgrade_is_repeatable() -> None:
    from sqlalchemy import create_engine, inspect

    from src.database.session import upgrade_conversation_schema

    with create_engine("sqlite://").begin() as conn:
        conn.exec_driver_sql(
            "CREATE TABLE conversations (id TEXT PRIMARY KEY, title TEXT)"
        )
        conn.exec_driver_sql(
            "CREATE TABLE messages (id TEXT PRIMARY KEY, conversation_id TEXT, sender TEXT)"
        )
        conn.exec_driver_sql("INSERT INTO conversations VALUES ('old', 'Tên cũ')")
        conn.exec_driver_sql(
            "INSERT INTO messages VALUES ('old_message', 'old', 'user')"
        )
        for _ in range(2):
            upgrade_conversation_schema(conn)
        assert conn.exec_driver_sql(
            "SELECT title, title_is_manual FROM conversations"
        ).one() == ("Tên cũ", None)
        assert conn.exec_driver_sql("SELECT id, turn_id FROM messages").one() == (
            "old_message",
            None,
        )
        assert inspect(conn).get_indexes("messages")[0]["unique"]


@pytest.mark.asyncio
async def test_failed_result_commit_is_visible_and_never_reexecutes(
    api_headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.ext.asyncio import AsyncSession

    from src.database.models import Message

    agent = AsyncMock(return_value={"status": "COMPLETED", "final_answer": "Đã chạy"})
    monkeypatch.setattr("src.api.routes.query.arun_supervisor", agent)
    commit = AsyncSession.commit

    async def fail_result(db: AsyncSession) -> None:
        if any(
            isinstance(row, Message) and row.status == "COMPLETED" for row in db.dirty
        ):
            raise OperationalError(
                "commit", {}, RuntimeError("simulated database outage")
            )
        await commit(db)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        created = await client.post("/api/v1/conversations", headers=headers, json={})
        payload = {
            "session_id": created.json()["id"],
            "turn_id": str(uuid.uuid4()),
            "question": "Đếm số vùng",
        }
        monkeypatch.setattr(AsyncSession, "commit", fail_result)
        url = "/api/v1/query/ask"
        result = await client.post(url, headers=headers, json=payload)
        assert result.status_code == 503
        assert result.json()["detail"]["turn_id"] == payload["turn_id"]
        monkeypatch.setattr(AsyncSession, "commit", commit)
        retry = await client.post(url, headers=headers, json=payload)
        assert retry.json()["status"] == "ERROR"
        agent.assert_awaited_once()


@pytest.mark.asyncio
async def test_conversation_pagination_stays_scoped(api_headers) -> None:
    from src.database.models import Conversation
    from src.database.session import get_session_factory

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        headers = await api_headers("Analyst")
        other = await api_headers("Analyst")
        url = "/api/v1/conversations"
        created = await client.post(
            url, headers=headers, json={"title": "Tên thủ công"}
        )
        private = await client.post(url, headers=other, json={})
        async with get_session_factory()() as db:
            first = await db.get(Conversation, created.json()["id"])
            db.add_all(
                [
                    Conversation(user_id=first.user_id, title=f"Hội thoại {i}")
                    for i in range(50)
                ]
            )
            await db.commit()
        page_one = (await client.get(url, headers=headers)).json()
        page_two = (
            await client.get(url, params={"offset": 50}, headers=headers)
        ).json()
        ids = {item["id"] for item in page_one + page_two}
        assert (len(page_one), len(page_two), len(ids)) == (50, 1, 51)
        assert private.json()["id"] not in ids
        assert (
            await client.get(url, params={"limit": 101}, headers=headers)
        ).status_code == 422
