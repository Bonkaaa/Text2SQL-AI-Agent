"""A failed turn must not silently expose an older scope to a follow-up."""

from datetime import date

from src.agents.analytics.intent import (
    build_default_resolver_catalog,
    resolve_analysis_intent,
)
from src.api.analysis_context import resolve_turn_scope
from src.api.analysis_context_messages import extract_scope_state_from_messages
from src.database.models import Message
from src.models.analysis import (
    AnalysisIntentDraft,
    MetricDraft,
    PeriodDraft,
    SourceIdentity,
)
from src.models.rbac import UserContext, UserRole


def test_failed_turn_blocks_implicit_scope_until_new_valid_scope() -> None:
    draft = AnalysisIntentDraft(
        metrics=[MetricDraft(metric_ref="order_count")],
        period=PeriodDraft(
            kind="range", start="1995-02-01", end_exclusive="1995-03-01", grain="month"
        ),
    )
    identity = SourceIdentity(
        source_kind="duckdb",
        source_id="duckdb:test",
        snapshot_fingerprint="sha256:test",
        connector_generation=1,
        is_trusted=True,
    )
    context = resolve_analysis_intent(
        "Số đơn tháng 2",
        draft,
        catalog=build_default_resolver_catalog(),
        business_reference_date=date(1995, 7, 1),
        source_identity=identity,
    ).context
    assert context is not None
    messages = [
        Message(
            turn_id="first", sender="user", content="Số đơn tháng 2", status="COMPLETED"
        ),
        Message(
            turn_id="first",
            sender="assistant",
            content="OK",
            status="COMPLETED",
            metadata_json={"analysis_context": context.model_dump(mode="json")},
        ),
        Message(turn_id="failed", sender="user", content="Đổi kỳ", status="COMPLETED"),
        Message(turn_id="failed", sender="assistant", content="Lỗi", status="ERROR"),
    ]
    state = extract_scope_state_from_messages(messages)
    assert state.implicit_scope_blocked
    kwargs = {
        "scope_state": state,
        "user_context": UserContext(user_id="u", session_id="s", role=UserRole.ANALYST),
        "source_identity": identity,
        "business_reference_date": date(1995, 7, 1),
    }
    followup = AnalysisIntentDraft(
        scope_action="inherit", clear_filter_columns=["customer_segment"]
    )
    blocked = resolve_turn_scope(question="Bỏ bộ lọc", draft=followup, **kwargs)
    assert blocked.status == "clarification_required"
    assert blocked.pending_clarification_payload is not None
    messages.extend(
        [
            Message(
                turn_id="clarify",
                sender="user",
                content="Bỏ bộ lọc",
                status="COMPLETED",
            ),
            Message(
                turn_id="clarify",
                sender="assistant",
                content="Chọn lượt tham chiếu",
                status="CLARIFICATION_REQUIRED",
                metadata_json={
                    "_pending_clarification": blocked.pending_clarification_payload
                },
            ),
        ]
    )
    pending_state = extract_scope_state_from_messages(messages)
    assert pending_state.implicit_scope_blocked
    assert pending_state.pending_clarification is not None
    pending_result = resolve_turn_scope(
        question="Tiếp tục",
        draft=AnalysisIntentDraft(scope_action="inherit"),
        source_turn_ids=["first"],
        **{**kwargs, "scope_state": pending_state},
    )
    assert pending_result.status == "clarification_required"
    assert pending_result.resolved_reference_turn_id is None
    explicit = resolve_turn_scope(
        question="Tiếp tục",
        draft=AnalysisIntentDraft(scope_action="inherit"),
        requested_reference_turn_id="first",
        **kwargs,
    )
    assert explicit.status == "ready"
    assert (
        resolve_turn_scope(question="Số đơn tháng 2", draft=draft, **kwargs).status
        == "ready"
    )
    messages.append(
        Message(
            turn_id="new",
            sender="assistant",
            content="OK",
            status="COMPLETED",
            metadata_json={"analysis_context": context.model_dump(mode="json")},
        )
    )
    assert not extract_scope_state_from_messages(messages).implicit_scope_blocked
