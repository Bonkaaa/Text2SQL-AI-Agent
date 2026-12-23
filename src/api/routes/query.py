"""Router xử lý các yêu cầu truy vấn phân tích dữ liệu (/api/v1/query).

Bao gồm:
- POST /ask: Tiếp nhận câu hỏi, điều phối Deep Agent Supervisor, trả về kết quả hoặc yêu cầu làm rõ / chờ duyệt.
- POST /approve: Tiếp nhận quyết định phê duyệt Human-in-the-loop (HITL).
"""

import asyncio
import logging
import sqlite3
import time
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from src.agents.analytics.intent import validate_context_source_versions
from src.agents.analytics.query_budget import (
    bind_query_budget,
    close_query_budget,
    create_query_budget,
    get_active_query_budget,
    record_late_result_discarded,
    release_sql_attempt,
    reset_query_budget,
    summarize_query_budget,
)
from src.agents.control_pipeline.pending_store import (
    get_pending_store,
)
from src.agents.supervisor import arun_supervisor
from src.api.analysis_context import (
    build_turn_request_fingerprint,
    is_candidate_allowed_for_preflight,
    is_pending_draft_allowed_for_preflight,
    load_conversation_scope_state,
    matches_turn_request_fingerprint,
    normalize_requested_reference,
    validate_explicit_reference_turn,
)
from src.api.conversation_turns import (
    DEFAULT_TITLE,
    active_turn,
    busy,
    eligible_history,
    interrupted_checkpoint,
    live,
    lock_conversation,
    messages_for_turn,
    save_response,
    turn_error,
)
from src.api.dependencies import (
    get_current_user_context,
    get_shared_checkpointer,
    require_admin_role,
)
from src.api.resource_approval import continue_approval
from src.api.routes.dashboard import get_dashboard_stats
from src.api.usage_limits import limit_ai_turn
from src.config import resolve_business_reference_clock
from src.database.models import Message, SavedAnalysis, utc_now
from src.database.session import get_session_factory
from src.models.analysis import AnalysisContext, AnalysisQueryBudget
from src.models.api_schemas import (
    ApprovalRequest,
    ApprovalResponse,
    AskQueryRequest,
    QueryResponse,
)
from src.models.rbac import UserContext
from src.utils.db_connector import get_current_source_identity
from src.utils.response_projection import (
    project_query_response_for_user,
    project_stored_payload_for_user,
)
from src.utils.session_context import current_chat_user
from src.utils.turn_trace import (
    begin_turn_trace,
    discard_turn_trace,
    emit_trace_event,
    get_trace_events,
    publish_trace_event,
    restore_turn_trace,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/query", tags=["Query"])


async def discard_interrupted_checkpoint(
    session_id: str,
    turn_thread_ids: list[str] | None = None,
) -> None:
    from src.agents.supervisor import get_shared_async_checkpointer

    saver = get_shared_async_checkpointer()
    candidates = [session_id, *(turn_thread_ids or [])]
    for tid in dict.fromkeys(candidates):
        if await interrupted_checkpoint(tid):
            if saver:
                await saver.adelete_thread(tid)
            else:
                get_shared_checkpointer().delete_thread(tid)


async def finish_turn(
    response: QueryResponse,
    expected: str,
    bindings: dict[str, Any] | None = None,
    source: str | None = None,
) -> None:
    turn_id = str(response.turn_id)
    for attempt in range(2):
        try:
            async with get_session_factory()() as db:
                conv = await lock_conversation(db, response.session_id, None)
                rows = await messages_for_turn(db, conv.id, turn_id)
                assistant = rows.get("assistant")
                if (
                    assistant is None
                    or assistant.status != expected
                    or (
                        source is not None
                        and (assistant.metadata_json or {}).get("approval_id") != source
                    )
                ):
                    if assistant is not None and assistant.status not in {
                        "RUNNING",
                        "PENDING_APPROVAL",
                        "PROCESSING_APPROVAL",
                    }:
                        active_budget = get_active_query_budget(
                            session_id=response.session_id,
                            turn_id=turn_id,
                        )
                        if active_budget is not None:
                            record_late_result_discarded(active_budget)
                    if (
                        assistant
                        and assistant.metadata_json
                        and assistant.status == response.status
                    ):
                        return
                    raise HTTPException(409, "Lượt không còn hoạt động.")
                if bindings:
                    assistant.metadata_json = {
                        **(assistant.metadata_json or {}),
                        **bindings,
                    }
                save_response(db, conv, assistant, response)
                conv.updated_at = utc_now()
                await db.commit()
                return
        except SQLAlchemyError:
            logger.exception(
                "Cannot finalize session_id=%s turn_id=%s attempt=%d",
                response.session_id,
                turn_id,
                attempt + 1,
            )
    raise turn_error(
        503, "TURN_PERSISTENCE_FAILED", "Chưa thể lưu kết quả lượt này.", turn_id
    )


@router.post(
    "/ask", response_model=QueryResponse, response_model_exclude={"session_token"}
)
async def ask_query(
    request: AskQueryRequest,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
) -> QueryResponse:
    from src.utils.response_assembler import assemble_query_response

    session_id, turn_id = request.session_id, str(request.turn_id)
    requested_ref = normalize_requested_reference(request.reference_turn_id)
    requested_analysis_ref = normalize_requested_reference(
        request.reference_analysis_id
    )
    key = (session_id, turn_id, None)
    registered = False
    trace_generation: int | None = None
    clarification = None
    history: list[dict[str, Any]] = []
    clarification_context_truncated = False
    scope_state = None
    explicit_ref: str | None = None
    biz_date, biz_tz = resolve_business_reference_clock()
    prior_turn_threads: list[str] = []
    try:
        async with get_session_factory()() as db:
            conv = await lock_conversation(db, session_id, user_context.user_id)
            active = await active_turn(db, conv)
            rows = await messages_for_turn(db, session_id, turn_id)
            if rows:
                if not matches_turn_request_fingerprint(
                    rows.get("user"),
                    rows.get("assistant"),
                    question=request.question,
                    requested_reference_turn_id=requested_ref,
                    requested_reference_analysis_id=requested_analysis_ref,
                ):
                    raise turn_error(
                        409,
                        "TURN_ID_CONFLICT",
                        "Mã lượt đã dùng cho câu hỏi hoặc lượt tham chiếu khác.",
                        turn_id,
                    )
                answer = rows["assistant"]
                if answer.status in {"RUNNING", "PROCESSING_APPROVAL"}:
                    raise busy(turn_id)
                response = QueryResponse.model_validate(answer.metadata_json)
                response.turn_id = request.turn_id
                await db.commit()
                projected = project_query_response_for_user(response, user_context)
                projected.turn_id = request.turn_id
                return projected
            if active:
                await db.commit()
                raise busy(str(active.turn_id))

            allowed, _, _ = get_pending_store().register_or_verify_session(
                session_id, user_context.user_id, authenticated_owner=True
            )
            if not allowed:
                logger.warning(
                    "Ownership mismatch session_id=%s user_id=%s",
                    session_id,
                    user_context.user_id,
                )
                raise HTTPException(403, "Không thể xác minh quyền sở hữu hội thoại.")
            scope_state = await load_conversation_scope_state(db, session_id)
            explicit_ref = validate_explicit_reference_turn(
                scope_state,
                requested_ref,
                current_turn_id=turn_id,
            )
            if requested_analysis_ref is not None:
                saved_analysis = await db.scalar(
                    select(SavedAnalysis).where(
                        SavedAnalysis.id == requested_analysis_ref,
                        SavedAnalysis.user_id == user_context.user_id,
                    )
                )
                if saved_analysis is None:
                    raise turn_error(
                        404,
                        "ANALYSIS_NOT_FOUND",
                        "Không tìm thấy phân tích đã lưu.",
                        turn_id,
                    )
                raw_snapshot = saved_analysis.snapshot_json
                raw_response = (
                    raw_snapshot.get("response")
                    if isinstance(raw_snapshot, dict)
                    else None
                )
                if not isinstance(raw_response, dict):
                    raise turn_error(
                        409,
                        "ANALYSIS_CONTEXT_UNAVAILABLE",
                        "Phân tích đã lưu không có ngữ cảnh để chạy lại.",
                        turn_id,
                    )
                projected, restricted = project_stored_payload_for_user(
                    raw_response,
                    user_context,
                    status=raw_response.get("status"),
                )
                if restricted:
                    raise turn_error(
                        403,
                        "ANALYSIS_SCOPE_RESTRICTED",
                        "Phạm vi của phân tích đã lưu không còn được phép theo vai trò hiện tại.",
                        turn_id,
                    )
                raw_context = projected.get("analysis_context")
                if not isinstance(raw_context, dict):
                    raise turn_error(
                        409,
                        "ANALYSIS_CONTEXT_UNAVAILABLE",
                        "Phân tích đã lưu không có ngữ cảnh chuẩn để chạy lại.",
                        turn_id,
                    )
                try:
                    reference_context = AnalysisContext.model_validate(raw_context)
                except ValidationError as exc:
                    raise turn_error(
                        409,
                        "ANALYSIS_CONTEXT_UNAVAILABLE",
                        "Ngữ cảnh của phân tích đã lưu không còn hợp lệ.",
                        turn_id,
                    ) from exc
                current_identity = get_current_source_identity()
                source_check = validate_context_source_versions(
                    reference_context, current_identity=current_identity
                )
                if not source_check.is_compatible:
                    raise turn_error(
                        409,
                        "ANALYSIS_SOURCE_STALE",
                        source_check.detail
                        or "Nguồn dữ liệu hoặc phiên bản chỉ số đã thay đổi.",
                        turn_id,
                    )
                if not is_candidate_allowed_for_preflight(
                    reference_context,
                    user_context=user_context,
                    source_identity=current_identity,
                ):
                    raise turn_error(
                        403,
                        "ANALYSIS_SCOPE_RESTRICTED",
                        "Phạm vi của phân tích đã lưu không còn được phép theo vai trò hiện tại.",
                        turn_id,
                    )
                scope_state.reference_analysis_id = requested_analysis_ref
                scope_state.reference_analysis_context = reference_context
            prior_turn_ids = await db.scalars(
                select(Message.turn_id).where(
                    Message.conversation_id == session_id,
                    Message.sender == "assistant",
                    Message.turn_id.is_not(None),
                    Message.status.in_(("CANCELLED", "EXPIRED", "ERROR")),
                )
            )
            prior_turn_threads = [f"{session_id}:{tid}" for tid in prior_turn_ids if tid]
            history, history_truncated = await eligible_history(
                db, session_id, user_context=user_context
            )
            previous = await db.scalar(
                select(Message)
                .where(
                    Message.conversation_id == session_id, Message.sender == "assistant"
                )
                .order_by(Message.created_at.desc(), Message.id.desc())
            )
            if previous and previous.status == "CLARIFICATION_REQUIRED":
                metadata = previous.metadata_json or {}
                clarification_context_truncated = bool(
                    metadata.get("_clarification_questions_truncated")
                )
                projected_pending, pending_restricted = project_stored_payload_for_user(
                    metadata,
                    user_context,
                    status=previous.status,
                )
                pending_allowed = projected_pending is not None and not pending_restricted
                if pending_allowed and scope_state.pending_clarification is not None:
                    pending_allowed = is_pending_draft_allowed_for_preflight(
                        scope_state.pending_clarification,
                        all_reusable_turns=scope_state.all_reusable_turns,
                        user_context=user_context,
                        source_identity=get_current_source_identity(),
                    )
                if clarification_context_truncated or not pending_allowed:
                    history_truncated = True
                    clarification_turn_id = None
                else:
                    clarification = (
                        metadata.get("_clarification_questions")
                        or metadata.get("question", ""),
                        metadata.get("clarification_question") or previous.content,
                    )
                    clarification_turn_id = str(previous.turn_id)
            else:
                clarification_turn_id = None
            limit_ai_turn(user_context.user_id)
            if (
                previous is None
                and conv.title_is_manual is not True
                and conv.title == DEFAULT_TITLE
            ):
                conv.title = request.question[:60] + (
                    "..." if len(request.question) > 60 else ""
                )
            conv.updated_at = utc_now()
            req_fp = build_turn_request_fingerprint(
                request.question, explicit_ref, requested_analysis_ref
            )
            db.add_all(
                [
                    Message(
                        conversation_id=session_id,
                        turn_id=turn_id,
                        sender="user",
                        content=request.question,
                        metadata_json={"_request_fingerprint": req_fp},
                    ),
                    Message(
                        conversation_id=session_id,
                        turn_id=turn_id,
                        sender="assistant",
                        content="",
                        status="RUNNING",
                        metadata_json={
                            "question": request.question,
                            "requested_reference_turn_id": explicit_ref,
                            "requested_reference_analysis_id": requested_analysis_ref,
                            "business_reference_date": biz_date.isoformat(),
                            "analytics_timezone": biz_tz,
                            "_request_fingerprint": req_fp,
                            "_created_by_role": user_context.role.value,
                        },
                    ),
                ]
            )
            live.add(key)
            registered = True
            await db.commit()
            trace_generation = begin_turn_trace(session_id, turn_id)

        budget = create_query_budget(
            session_id=session_id,
            turn_id=turn_id,
            owner_user_id=user_context.user_id,
            execution_scope="chat_turn",
            role=user_context.role.value,
            policy_max_bytes=user_context.max_cost_bytes,
        )
        bindings: dict[str, Any] = {
            "requested_reference_turn_id": explicit_ref,
            "requested_reference_analysis_id": requested_analysis_ref,
            "business_reference_date": biz_date.isoformat(),
            "analytics_timezone": biz_tz,
            "_created_by_role": user_context.role.value,
        }
        result: dict[str, Any] = {}
        try:

            async def bind_resolution(payload: dict[str, Any]) -> None:
                res_record = payload.get("_resolution") if isinstance(payload.get("_resolution"), dict) else payload
                ctx_payload = payload.get("analysis_context")
                res_ref = payload.get("resolved_reference_turn_id")
                res_analysis_ref = payload.get("resolved_reference_analysis_id")
                try:
                    async with get_session_factory()() as bind_db:
                        conv_locked = await lock_conversation(bind_db, session_id, user_context.user_id)
                        if conv_locked.user_id != user_context.user_id:
                            raise turn_error(403, "OWNERSHIP_MISMATCH", "Không khớp chủ sở hữu.", turn_id)
                        turn_rows = await messages_for_turn(bind_db, session_id, turn_id)
                        assistant = turn_rows.get("assistant")
                        if assistant is None or assistant.status != "RUNNING":
                            raise turn_error(409, "TURN_STATE_CHANGED", "Lượt không còn ở trạng thái RUNNING.", turn_id)
                        if res_ref is not None:
                            ref_rows = await messages_for_turn(bind_db, session_id, str(res_ref))
                            ref_asst = ref_rows.get("assistant")
                            if ref_asst is None or ref_asst.status not in {"COMPLETED", "SUCCESS", "PARTIAL"}:
                                raise turn_error(409, "REFERENCE_TURN_CHANGED", "Lượt tham chiếu không còn hợp lệ.", turn_id)
                        if isinstance(ctx_payload, dict):
                            ctx_obj = AnalysisContext.model_validate(ctx_payload)
                            current_src = get_current_source_identity()
                            src_check = validate_context_source_versions(
                                ctx_obj, current_identity=current_src
                            )
                            if not src_check.is_compatible:
                                raise turn_error(
                                    409,
                                    "SOURCE_STATE_CHANGED",
                                    src_check.detail or "Nguồn dữ liệu đã thay đổi trước khi dispatch.",
                                    turn_id,
                                )
                            budget.binding.context_hash = ctx_obj.context_hash
                            budget.binding.source_id = current_src.source_id
                            budget.binding.source_snapshot = (
                                current_src.snapshot_fingerprint
                            )
                            budget.binding.source_generation = (
                                current_src.connector_generation
                            )
                        new_meta = {
                            **(assistant.metadata_json or {}),
                            "_resolution": res_record,
                            "requested_reference_turn_id": explicit_ref,
                            "resolved_reference_turn_id": res_ref,
                            "requested_reference_analysis_id": requested_analysis_ref,
                            "resolved_reference_analysis_id": res_analysis_ref,
                            "business_reference_date": biz_date.isoformat(),
                            "analytics_timezone": biz_tz,
                        }
                        if isinstance(ctx_payload, dict):
                            new_meta["analysis_context"] = ctx_payload
                            new_meta["context_hash"] = ctx_payload.get("context_hash")
                        if isinstance(payload.get("requirements"), list):
                            new_meta["requirements"] = payload["requirements"]
                        assistant.metadata_json = new_meta
                        await bind_db.commit()
                except HTTPException:
                    raise
                except (SQLAlchemyError, sqlite3.Error) as exc:
                    raise turn_error(
                        503,
                        "TURN_PERSISTENCE_FAILED",
                        "Không thể lưu ràng buộc ngữ cảnh trước khi truy vấn.",
                        turn_id,
                    ) from exc

                bindings["_resolution"] = res_record
                bindings["resolved_reference_turn_id"] = res_ref
                bindings["resolved_reference_analysis_id"] = res_analysis_ref
                if isinstance(ctx_payload, dict):
                    bindings["analysis_context"] = ctx_payload
                    bindings["context_hash"] = ctx_payload.get("context_hash")
                if isinstance(payload.get("requirements"), list):
                    bindings["requirements"] = payload["requirements"]

            await discard_interrupted_checkpoint(session_id, prior_turn_threads)
            started = time.time()
            context = UserContext(
                user_id=user_context.user_id,
                role=user_context.role,
                session_id=session_id,
                turn_id=turn_id,
                max_cost_bytes=user_context.max_cost_bytes,
            )
            token = current_chat_user.set(context)
            budget_token = bind_query_budget(budget)
            try:
                result = await arun_supervisor(
                    question=request.question,
                    user_context=context,
                    session_id=session_id,
                    thread_id=f"{session_id}:{turn_id}",
                    bind_resolution=bind_resolution,
                    conversation_history_truncated=history_truncated,
                    clarification_turn_id=clarification_turn_id,
                    requested_reference_turn_id=explicit_ref,
                    scope_state=scope_state,
                    business_reference_date=biz_date,
                    analytics_timezone=biz_tz,
                    query_budget=budget,
                    execution_scope="chat_turn",
                    **({"conversation_history": history} if history else {}),
                    **(
                        {"clarification_context": clarification}
                        if clarification
                        else {}
                    ),
                )
            finally:
                reset_query_budget(budget_token)
                current_chat_user.reset(token)
            response = assemble_query_response(
                result=result,
                question=request.question,
                session_id=session_id,
                elapsed_ms=round((time.time() - started) * 1000, 2),
                user_context=user_context,
                pending_since=started,
            )
            response.turn_id = request.turn_id
            if response.status == "CLARIFICATION_REQUIRED":
                prior_questions = (
                    clarification[0]
                    if clarification and not clarification_context_truncated
                    else ""
                )
                full_questions = "\n".join(
                    item for item in (prior_questions, request.question) if item
                )
                bindings["_clarification_questions"] = full_questions[-12000:]
                bindings["_clarification_questions_truncated"] = (
                    len(full_questions) > 12000
                )
                if isinstance(result.get("pending_clarification"), dict):
                    bindings["_pending_clarification"] = result["pending_clarification"]
            pending = get_pending_store().chat_pending(session_id, turn_id)
            if pending:
                from src.api.resource_approval import turn_response

                bindings["_approval_id"] = pending.approval_id
                response = turn_response(
                    pending, "PENDING_APPROVAL", "Truy vấn cần xác nhận tài nguyên."
                )
            elif response.status == "PENDING_APPROVAL":
                response = QueryResponse(
                    session_id=session_id,
                    turn_id=request.turn_id,
                    question=request.question,
                    status="ERROR",
                    error="Không tìm thấy yêu cầu phê duyệt hợp lệ.",
                )
        except HTTPException:
            # Propagate 409/422/503 from CAS bind without executing SQL or returning fake success.
            # Mark assistant row as ERROR cleanly in a best-effort short transaction before re-raising.
            try:
                err_resp = QueryResponse(
                    session_id=session_id,
                    turn_id=request.turn_id,
                    question=request.question,
                    status="ERROR",
                    error="Không thể ràng buộc ngữ cảnh trước khi thực thi.",
                )
                await finish_turn(err_resp, "RUNNING", bindings)
            except Exception:
                logger.debug(
                    "Failed to persist terminal RUNNING error turn session_id=%s turn_id=%s",
                    session_id,
                    turn_id,
                    exc_info=True,
                )
            raise
        except Exception:
            logger.exception("Ask failed session_id=%s turn_id=%s", session_id, turn_id)
            response = QueryResponse(
                session_id=session_id,
                turn_id=request.turn_id,
                question=request.question,
                status="ERROR",
                error="Không thể hoàn tất lượt phân tích.",
            )
        trace_status, trace_message = {
            "COMPLETED": ("completed", "Lượt phân tích đã hoàn tất."),
            "SUCCESS": ("completed", "Lượt phân tích đã hoàn tất."),
            "PARTIAL": ("completed", "Lượt phân tích đã hoàn tất một phần."),
            "CLARIFICATION_REQUIRED": ("completed", "Cần thêm thông tin để tiếp tục."),
            "PENDING_APPROVAL": (
                "waiting",
                "Lượt phân tích đang chờ xác nhận tài nguyên.",
            ),
            "SECURITY_BLOCKED": (
                "blocked",
                "Lượt phân tích bị chặn bởi chính sách an toàn.",
            ),
        }.get(response.status, ("failed", "Lượt phân tích chưa thể hoàn tất."))
        qb_meta = (
            response.metadata.get("query_budget")
            if isinstance(response.metadata, dict)
            and isinstance(response.metadata.get("query_budget"), dict)
            else summarize_query_budget(budget) or {}
        )
        qb_counters = (
            qb_meta.get("counters")
            if isinstance(qb_meta.get("counters"), dict)
            else {}
        )
        qb_timing = (
            qb_meta.get("timing")
            if isinstance(qb_meta.get("timing"), dict)
            else {}
        )
        terminal_event = emit_trace_event(
            session_id,
            turn_id,
            stage="turn",
            status=trace_status,
            message=trace_message,
            duration_ms=response.execution_time_ms,
            sql_dispatched_count=qb_counters.get("sql_dispatched_count"),
            active_elapsed_ms=qb_timing.get("elapsed_active_ms"),
            waiting_approval_ms=qb_timing.get("waiting_approval_ms"),
            terminal_reason=(
                response.metadata.get("budget_terminal_reason")
                if isinstance(response.metadata, dict)
                else None
            )
            or qb_meta.get("terminal_reason")
            or qb_meta.get("stopped_reason"),
            terminal=True,
            defer_broadcast=True,
        )
        response.trace_events = get_trace_events(session_id, turn_id)
        if tracer := result.get("tracer"):
            tracer.log_artifact(
                "query_response.json",
                response.model_dump(mode="json", exclude={"session_token"}),
            )
        try:
            await finish_turn(response, "RUNNING", bindings)
        except BaseException:
            if trace_generation is not None:
                discard_turn_trace(session_id, turn_id, generation=trace_generation)
            raise
        if trace_generation is not None:
            publish_trace_event(
                session_id, turn_id, terminal_event, generation=trace_generation
            )
            discard_turn_trace(session_id, turn_id, generation=trace_generation)
        projected = project_query_response_for_user(response, user_context)
        projected.turn_id = request.turn_id
        return projected
    except (SQLAlchemyError, sqlite3.Error) as exc:
        logger.exception("Cannot admit session_id=%s turn_id=%s", session_id, turn_id)
        raise turn_error(
            503, "TURN_PERSISTENCE_FAILED", "Chưa thể lưu lượt chat.", turn_id
        ) from exc
    finally:
        if registered:
            live.discard(key)
            if trace_generation is not None:
                discard_turn_trace(session_id, turn_id, generation=trace_generation)


@router.post("/approve", response_model=ApprovalResponse)
async def approve_query(
    request: ApprovalRequest,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
) -> ApprovalResponse:
    from src.api.resource_approval import (
        _trace_approval,
        _validate_approval_resume_snapshot,
        audit_decision,
        decision_response,
        turn_response,
    )

    store = get_pending_store()
    turn_id = str(request.turn_id)
    key = (request.session_id, turn_id, request.approval_id)
    worker = str(uuid4())
    registered = False
    trace_generation: int | None = None
    try:
        async with get_session_factory()() as db:
            conv = await lock_conversation(db, request.session_id, user_context.user_id)
            pending = store.get(approval_id=request.approval_id, session_id=conv.id)
            if (
                pending is None
                or pending.turn_id != turn_id
                or not pending.snapshot
                or pending.user_context is None
                or pending.user_context.user_id != conv.user_id
                or (request.task_id is not None and request.task_id != pending.task_id)
            ):
                raise HTTPException(404, "Không tìm thấy yêu cầu xác nhận.")
            await active_turn(db, conv)
            assistant = (await messages_for_turn(db, conv.id, turn_id)).get("assistant")
            if assistant is None:
                raise HTTPException(404, "Không tìm thấy lượt chat.")
            pending = store.get(approval_id=request.approval_id, session_id=conv.id)
            response = QueryResponse.model_validate(assistant.metadata_json)
            if pending.status != "PENDING":
                await db.commit()
                return decision_response(
                    pending,
                    project_query_response_for_user(response, user_context),
                    user_context=user_context,
                )
            if response.approval_id != pending.approval_id:
                raise HTTPException(404, "Yêu cầu xác nhận không còn hoạt động.")
            trace_generation = restore_turn_trace(
                conv.id,
                turn_id,
                response.trace_events,
                resume=request.approved,
            )
            if not request.approved:
                reason = request.rejection_reason or "Người gửi đã hủy truy vấn."
                reject_result: dict[str, Any] = {
                    "approved": False,
                    "status": "REJECTED",
                    "message": reason,
                }
                raw_rej_budget = (pending.snapshot or {}).get("query_budget")
                if isinstance(raw_rej_budget, dict):
                    try:
                        rej_budget = AnalysisQueryBudget.model_validate(raw_rej_budget)
                        att_id = (pending.snapshot or {}).get("reserved_attempt_id")
                        if att_id:
                            release_sql_attempt(
                                rej_budget,
                                str(att_id),
                                reason=reason,
                                rejected_before_dispatch=False,
                            )
                        close_query_budget(
                            rej_budget,
                            terminal_reason="cancelled",
                            detail=reason,
                        )
                        reject_result["query_budget"] = rej_budget.model_dump(
                            mode="json"
                        )
                        reject_result["budget_terminal_reason"] = "cancelled"
                    except Exception:
                        logger.debug(
                            "Could not close persisted budget on rejection",
                            exc_info=True,
                        )
                if store.transition_chat(
                    pending,
                    "REJECTED",
                    result=reject_result,
                ):
                    audit_decision(pending, "REJECTED", reason)
                await active_turn(db, conv)
                assistant = (await messages_for_turn(db, conv.id, turn_id))["assistant"]
                response = QueryResponse.model_validate(assistant.metadata_json)
                _trace_approval(
                    pending,
                    "blocked",
                    "Người dùng đã hủy xác nhận tài nguyên.",
                )
                rej_qb = (
                    response.metadata.get("query_budget")
                    if isinstance(response.metadata, dict)
                    and isinstance(response.metadata.get("query_budget"), dict)
                    else {}
                )
                terminal_event = emit_trace_event(
                    conv.id,
                    turn_id,
                    stage="approval",
                    status="blocked",
                    message="Lượt phân tích đã dừng sau khi hủy xác nhận.",
                    sql_dispatched_count=(
                        rej_qb.get("counters", {}).get("sql_dispatched_count")
                        if isinstance(rej_qb.get("counters"), dict)
                        else None
                    ),
                    active_elapsed_ms=(
                        rej_qb.get("timing", {}).get("elapsed_active_ms")
                        if isinstance(rej_qb.get("timing"), dict)
                        else None
                    ),
                    waiting_approval_ms=(
                        rej_qb.get("timing", {}).get("waiting_approval_ms")
                        if isinstance(rej_qb.get("timing"), dict)
                        else None
                    ),
                    terminal_reason="cancelled",
                    terminal=True,
                    defer_broadcast=True,
                )
                response.trace_events = get_trace_events(conv.id, turn_id)
                save_response(db, conv, assistant, response)
                await db.commit()
                publish_trace_event(
                    conv.id, turn_id, terminal_event, generation=trace_generation
                )
                discard_turn_trace(conv.id, turn_id, generation=trace_generation)
                return decision_response(
                    store.get(approval_id=pending.approval_id),
                    project_query_response_for_user(response, user_context),
                    user_context=user_context,
                )
            preflight = _validate_approval_resume_snapshot(
                pending,
                user_context.model_copy(
                    update={"session_id": pending.session_id, "turn_id": pending.turn_id}
                ),
                pending.snapshot or {},
            )
            if preflight.failure is not None:
                failure = preflight.failure
                logger.warning("Approval preflight rejected reason=%s", failure.reason)
                from src.api.conversation_turns import _expire_or_fail_pending_budget

                failure_result = _expire_or_fail_pending_budget(
                    pending, failure.reason, "binding_invalidated", {
                        "status": "FAILED", "approved": False,
                        "invalidation_reason": failure.reason,
                        "message": failure.user_message,
                    },
                )
                transitioned = store.transition_chat(pending, "FAILED", result=failure_result)
                if transitioned:
                    pending = store.get(approval_id=pending.approval_id)
                    assert pending is not None
                    audit_decision(pending, "FAILED", f"{failure.reason}: {failure.detail}")
                    try:
                        response = turn_response(pending, "ERROR", failure.user_message)
                    except ValidationError:
                        # Persisted plan or artifacts may themselves be malformed.
                        # Never project unvalidated persisted data on this path.
                        response = QueryResponse(
                            session_id=pending.session_id,
                            turn_id=UUID(turn_id),
                            question=str((pending.snapshot or {}).get("question") or ""),
                            status="ERROR",
                            final_answer=failure.user_message,
                            metadata={"invalidation_reason": failure.reason},
                        )
                    terminal_event = emit_trace_event(
                        conv.id, turn_id, stage="approval", status="blocked",
                        message=failure.user_message, terminal=True, defer_broadcast=True,
                        terminal_reason="binding_invalidated",
                    )
                    response.trace_events = get_trace_events(conv.id, turn_id)
                    save_response(db, conv, assistant, response)
                await db.commit()
                if transitioned:
                    publish_trace_event(conv.id, turn_id, terminal_event, generation=trace_generation)
                    discard_turn_trace(conv.id, turn_id, generation=trace_generation)
                return decision_response(
                    store.get(approval_id=request.approval_id),
                    project_query_response_for_user(response, user_context),
                    user_context=user_context,
                )
            if not store.transition_chat(pending, "PROCESSING", worker=worker):
                await active_turn(db, conv)
                await db.commit()
                return decision_response(
                    store.get(approval_id=pending.approval_id),
                    project_query_response_for_user(
                        QueryResponse.model_validate(assistant.metadata_json),
                        user_context,
                    ),
                    user_context=user_context,
                )
            pending = store.get(approval_id=pending.approval_id)
            live.add(key)
            registered = True
            processing_response = turn_response(
                pending, "PROCESSING_APPROVAL", "Đang xử lý truy vấn."
            )
            processing_response.trace_events = get_trace_events(conv.id, turn_id)
            save_response(
                db,
                conv,
                assistant,
                processing_response,
            )
            await db.commit()

        work = asyncio.create_task(
            continue_approval(
                pending,
                user_context.model_copy(
                    update={
                        "session_id": pending.session_id,
                        "turn_id": pending.turn_id,
                        "session_token": None,
                    }
                ),
            )
        )
        try:
            await asyncio.shield(work)
        except asyncio.CancelledError:
            await work
            raise
        live.discard(key)
        async with get_session_factory()() as db:
            conv = await lock_conversation(db, request.session_id, user_context.user_id)
            await active_turn(db, conv)
            assistant = (await messages_for_turn(db, conv.id, turn_id))["assistant"]
            response = QueryResponse.model_validate(assistant.metadata_json)
            if response.status == "PENDING_APPROVAL":
                trace_status, trace_message = (
                    "waiting",
                    "Lượt phân tích đang chờ xác nhận tài nguyên.",
                )
            elif response.status in {"COMPLETED", "SUCCESS", "PARTIAL"}:
                trace_status, trace_message = "completed", "Lượt phân tích đã hoàn tất."
            elif response.status == "SECURITY_BLOCKED":
                trace_status, trace_message = (
                    "blocked",
                    "Lượt phân tích bị chặn bởi chính sách an toàn.",
                )
            elif response.status == "PROCESSING_APPROVAL":
                trace_status, trace_message = (
                    "running",
                    "Đang tiếp tục thực thi truy vấn đã xác nhận.",
                )
            else:
                trace_status, trace_message = (
                    "failed",
                    "Lượt phân tích chưa thể hoàn tất.",
                )
            terminal = response.status != "PROCESSING_APPROVAL"
            app_qb = (
                response.metadata.get("query_budget")
                if isinstance(response.metadata, dict)
                and isinstance(response.metadata.get("query_budget"), dict)
                else {}
            )
            app_counters = (
                app_qb.get("counters")
                if isinstance(app_qb.get("counters"), dict)
                else {}
            )
            app_timing = (
                app_qb.get("timing") if isinstance(app_qb.get("timing"), dict) else {}
            )
            terminal_event = emit_trace_event(
                conv.id,
                turn_id,
                stage="turn",
                status=trace_status,
                message=trace_message,
                duration_ms=response.execution_time_ms,
                sql_dispatched_count=app_counters.get("sql_dispatched_count"),
                active_elapsed_ms=app_timing.get("elapsed_active_ms"),
                waiting_approval_ms=app_timing.get("waiting_approval_ms"),
                terminal_reason=(
                    response.metadata.get("budget_terminal_reason")
                    if isinstance(response.metadata, dict)
                    else None
                )
                or app_qb.get("terminal_reason")
                or app_qb.get("stopped_reason"),
                terminal=terminal,
                defer_broadcast=terminal,
            )
            response.trace_events = get_trace_events(conv.id, turn_id)
            save_response(db, conv, assistant, response)
            await db.commit()
            if terminal:
                publish_trace_event(
                    conv.id, turn_id, terminal_event, generation=trace_generation
                )
                discard_turn_trace(conv.id, turn_id, generation=trace_generation)
        return decision_response(
            store.get(approval_id=request.approval_id),
            project_query_response_for_user(response, user_context),
            user_context=user_context,
        )
    except (SQLAlchemyError, sqlite3.Error) as exc:
        if trace_generation is not None:
            discard_turn_trace(request.session_id, turn_id, generation=trace_generation)
        logger.exception("Cannot persist approval session_id=%s", request.session_id)
        raise turn_error(
            503, "TURN_PERSISTENCE_FAILED", "Chưa thể lưu quyết định.", turn_id
        ) from exc
    finally:
        if registered:
            live.discard(key)


router.add_api_route(
    "/metrics",
    get_dashboard_stats,
    methods=["GET"],
    dependencies=[Depends(require_admin_role)],
    summary="Lấy số liệu metrics vận hành hệ thống",
)
