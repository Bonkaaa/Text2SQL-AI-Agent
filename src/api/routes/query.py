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
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from src.agents.control_pipeline.pending_store import (
    get_pending_store,
)
from src.agents.supervisor import arun_supervisor
from src.api.conversation_turns import (
    DEFAULT_TITLE,
    active_turn,
    busy,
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
from src.database.models import Message, utc_now
from src.database.session import get_session_factory
from src.models.api_schemas import (
    ApprovalRequest,
    ApprovalResponse,
    AskQueryRequest,
    QueryResponse,
)
from src.models.rbac import UserContext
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


async def discard_interrupted_checkpoint(session_id: str) -> None:
    from src.agents.supervisor import get_shared_async_checkpointer

    if await interrupted_checkpoint(session_id):
        saver = get_shared_async_checkpointer()
        if saver:
            await saver.adelete_thread(session_id)
        else:
            get_shared_checkpointer().delete_thread(session_id)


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
    key = (session_id, turn_id, None)
    registered = False
    trace_generation: int | None = None
    clarification = None
    try:
        async with get_session_factory()() as db:
            conv = await lock_conversation(db, session_id, user_context.user_id)
            active = await active_turn(db, conv)
            rows = await messages_for_turn(db, session_id, turn_id)
            if rows:
                if not rows.get("user") or rows["user"].content != request.question:
                    raise turn_error(
                        409,
                        "TURN_ID_CONFLICT",
                        "Mã lượt đã dùng cho câu hỏi khác.",
                        turn_id,
                    )
                answer = rows["assistant"]
                if answer.status in {"RUNNING", "PROCESSING_APPROVAL"}:
                    raise busy(turn_id)
                response = QueryResponse.model_validate(answer.metadata_json)
                await db.commit()
                return response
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
            previous = await db.scalar(
                select(Message)
                .where(
                    Message.conversation_id == session_id, Message.sender == "assistant"
                )
                .order_by(Message.created_at.desc(), Message.id.desc())
            )
            if previous and previous.status == "CLARIFICATION_REQUIRED":
                metadata = previous.metadata_json or {}
                clarification = (
                    metadata.get("question", ""),
                    metadata.get("clarification_question") or previous.content,
                )
            if (
                previous is None
                and conv.title_is_manual is not True
                and conv.title == DEFAULT_TITLE
            ):
                conv.title = request.question[:60] + (
                    "..." if len(request.question) > 60 else ""
                )
            conv.updated_at = utc_now()
            db.add_all(
                [
                    Message(
                        conversation_id=session_id,
                        turn_id=turn_id,
                        sender="user",
                        content=request.question,
                    ),
                    Message(
                        conversation_id=session_id,
                        turn_id=turn_id,
                        sender="assistant",
                        content="",
                        status="RUNNING",
                        metadata_json={"question": request.question},
                    ),
                ]
            )
            live.add(key)
            registered = True
            await db.commit()
            trace_generation = begin_turn_trace(session_id, turn_id)

        bindings: dict[str, Any] = {}
        result: dict[str, Any] = {}
        try:
            await discard_interrupted_checkpoint(session_id)
            started = time.time()
            context = UserContext(
                user_id=user_context.user_id,
                role=user_context.role,
                session_id=session_id,
                turn_id=turn_id,
                max_cost_bytes=user_context.max_cost_bytes,
            )
            token = current_chat_user.set(context)
            try:
                result = await arun_supervisor(
                    question=request.question,
                    user_context=context,
                    session_id=session_id,
                    **(
                        {"clarification_context": clarification}
                        if clarification
                        else {}
                    ),
                )
            finally:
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
            "PENDING_APPROVAL": ("waiting", "Lượt phân tích đang chờ xác nhận tài nguyên."),
            "SECURITY_BLOCKED": ("blocked", "Lượt phân tích bị chặn bởi chính sách an toàn."),
        }.get(response.status, ("failed", "Lượt phân tích chưa thể hoàn tất."))
        terminal_event = emit_trace_event(
            session_id,
            turn_id,
            stage="turn",
            status=trace_status,
            message=trace_message,
            duration_ms=response.execution_time_ms,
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
        return response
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
                return decision_response(pending, response)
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
                if store.transition_chat(
                    pending,
                    "REJECTED",
                    result={"approved": False, "status": "REJECTED", "message": reason},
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
                terminal_event = emit_trace_event(
                    conv.id,
                    turn_id,
                    stage="approval",
                    status="blocked",
                    message="Lượt phân tích đã dừng sau khi hủy xác nhận.",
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
                    response,
                )
            if not store.transition_chat(pending, "PROCESSING", worker=worker):
                await active_turn(db, conv)
                await db.commit()
                return decision_response(
                    store.get(approval_id=pending.approval_id),
                    QueryResponse.model_validate(assistant.metadata_json),
                )
            pending = store.get(approval_id=pending.approval_id)
            live.add(key)
            registered = True
            processing_response = turn_response(
                pending, "PROCESSING_APPROVAL", "Đang xử lý truy vấn."
            )
            processing_response.trace_events = get_trace_events(conv.id, turn_id)
            save_response(
                db, conv,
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
                trace_status, trace_message = "blocked", "Lượt phân tích bị chặn bởi chính sách an toàn."
            elif response.status == "PROCESSING_APPROVAL":
                trace_status, trace_message = "running", "Đang tiếp tục thực thi truy vấn đã xác nhận."
            else:
                trace_status, trace_message = "failed", "Lượt phân tích chưa thể hoàn tất."
            terminal = response.status != "PROCESSING_APPROVAL"
            terminal_event = emit_trace_event(
                conv.id,
                turn_id,
                stage="turn",
                status=trace_status,
                message=trace_message,
                duration_ms=response.execution_time_ms,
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
        return decision_response(store.get(approval_id=request.approval_id), response)
    except (SQLAlchemyError, sqlite3.Error) as exc:
        if trace_generation is not None:
            discard_turn_trace(
                request.session_id, turn_id, generation=trace_generation
            )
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
