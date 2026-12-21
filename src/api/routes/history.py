"""Query history derived from the authenticated user's chat turns and SQL runs."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import (
    JSON,
    Float,
    Integer,
    Select,
    String,
    case,
    cast,
    func,
    literal,
    or_,
    select,
    union_all,
)
from sqlalchemy.orm import aliased

from src.api.dependencies import get_current_user_context, require_admin_role
from src.database.models import Conversation, Message, SQLRun, User
from src.database.session import get_session_factory
from src.models.rbac import UserContext
from src.models.sql_schemas import (
    AdminQueryHistoryItem,
    AdminQueryHistoryResponse,
    QueryHistoryItem,
    QueryHistoryResponse,
)
from src.utils.response_projection import (
    RESTRICTED_PROJECTION_MESSAGE,
    project_stored_payload_for_user,
)

router = APIRouter(tags=["Query History"])


def _utc_timestamp(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _chat_rows(user_id: str | None, include_actor: bool = False) -> Select[Any]:
    metadata = Message.metadata_json
    sql = func.coalesce(
        metadata["sql"].as_string(),
        metadata["artifacts"][0]["sql"].as_string(),
        metadata["tasks"][0]["query_artifact"]["sql"].as_string(),
        metadata["response_package"]["executed_queries"][0]["sql"].as_string(),
    )
    response_status = func.upper(
        func.coalesce(metadata["status"].as_string(), Message.status, "")
    )
    response_type = func.nullif(
        func.lower(func.coalesce(metadata["response_type"].as_string(), "")), ""
    )
    artifact_status = func.upper(
        func.coalesce(metadata["artifacts"][0]["status"].as_string(), "")
    )

    user_message = aliased(Message)
    question = (
        select(user_message.content)
        .where(
            user_message.conversation_id == Message.conversation_id,
            user_message.sender == "user",
            or_(
                user_message.turn_id == Message.turn_id,
                Message.turn_id.is_(None)
                & (user_message.created_at <= Message.created_at),
            ),
        )
        .order_by(user_message.created_at.desc(), user_message.id.desc())
        .limit(1)
        .correlate(Message)
        .scalar_subquery()
    )
    question = func.coalesce(metadata["question"].as_string(), question)

    raw_status = case(
        (
            Message.status.in_(["RUNNING", "PENDING_APPROVAL", "PROCESSING_APPROVAL"]),
            func.upper(Message.status),
        ),
        else_=response_status,
    )
    status = case(
        (
            raw_status.in_(
                [
                    "RUNNING",
                    "PENDING_APPROVAL",
                    "PROCESSING_APPROVAL",
                    "CLARIFICATION_REQUIRED",
                ]
            ),
            "PENDING",
        ),
        (
            or_(
                raw_status.in_(
                    ["SECURITY_BLOCKED", "BLOCKED", "CANCELLED", "REJECTED"]
                ),
                raw_status.like("BLOCKED%"),
                artifact_status.like("BLOCKED%"),
            ),
            "BLOCKED",
        ),
        (
            or_(
                raw_status == "PARTIAL",
                response_type.in_(["partial", "insufficient_data"]),
            ),
            "PARTIAL",
        ),
        (
            or_(
                raw_status.in_(["ERROR", "FAILED", "DB_ERROR", "TIMEOUT"]),
                artifact_status.in_(
                    ["ERROR", "FAILED", "DB_ERROR", "TIMEOUT", "SEMANTIC_ERROR"]
                ),
            ),
            "ERROR",
        ),
        (raw_status.in_(["SUCCESS", "COMPLETED"]), "SUCCESS"),
        else_="ERROR",
    )

    row_count = cast(
        func.coalesce(
            metadata["row_count"].as_string(),
            metadata["artifacts"][0]["row_count"].as_string(),
            metadata["response_package"]["row_count"].as_string(),
        ),
        Integer,
    )
    execution_time = cast(
        func.coalesce(
            metadata["execution_time_ms"].as_string(),
            metadata["response_package"]["total_execution_time_ms"].as_string(),
        ),
        Float,
    )
    turn_id = func.coalesce(Message.turn_id, Message.id)
    columns = [
        (literal("chat:") + Message.conversation_id + literal(":") + turn_id).label(
            "id"
        ),
        literal("chat").label("source"),
        Message.conversation_id.label("conversation_id"),
        turn_id.label("turn_id"),
        cast(literal(None), String).label("sql_run_id"),
        question.label("question"),
        sql.label("sql"),
        status.label("status"),
        raw_status.label("operation_status"),
        response_type.label("response_type"),
        metadata["verification"].as_json().label("verification"),
        row_count.label("row_count"),
        execution_time.label("execution_time_ms"),
        Message.created_at.label("timestamp"),
        func.row_number()
        .over(
            partition_by=(Message.conversation_id, turn_id),
            order_by=(Message.created_at.desc(), Message.id.desc()),
        )
        .label("turn_rank"),
    ]
    if include_actor:
        columns.extend(
            [
                Conversation.user_id.label("actor_id"),
                User.full_name.label("actor_name"),
                User.email.label("actor_email"),
            ]
        )
    query = select(*columns).join(
        Conversation, Message.conversation_id == Conversation.id
    )
    if include_actor:
        query = query.outerjoin(User, User.id == Conversation.user_id)
    conditions = [
        Message.sender == "assistant",
        or_(
            sql.is_not(None),
            Message.status.in_(
                [
                    "RUNNING",
                    "PENDING_APPROVAL",
                    "PROCESSING_APPROVAL",
                    "ERROR",
                    "DB_ERROR",
                ]
            ),
            response_status.in_(
                [
                    "PARTIAL",
                    "RUNNING",
                    "PENDING_APPROVAL",
                    "PROCESSING_APPROVAL",
                    "ERROR",
                    "DB_ERROR",
                ]
            ),
            response_type.in_(["partial", "insufficient_data"]),
        ),
        question.is_not(None),
        question != "",
    ]
    if user_id is not None:
        conditions.append(Conversation.user_id == user_id)
    ranked = query.where(*conditions).subquery()
    projected = [column for column in ranked.c if column.name != "turn_rank"]
    return select(*projected).where(ranked.c.turn_rank == 1)


def _sql_run_rows(user_id: str | None, include_actor: bool = False) -> Select[Any]:
    status = case(
        (SQLRun.status.in_(["RUNNING", "PENDING_APPROVAL"]), "PENDING"),
        (
            or_(
                SQLRun.status.like("BLOCKED%"),
                SQLRun.status.in_(["CANCELLED", "EXPIRED"]),
            ),
            "BLOCKED",
        ),
        (SQLRun.status.in_(["DB_ERROR", "TIMEOUT"]), "ERROR"),
        else_="SUCCESS",
    )
    columns = [
        (literal("sql:") + SQLRun.id).label("id"),
        literal("sql").label("source"),
        cast(literal(None), String).label("conversation_id"),
        cast(literal(None), String).label("turn_id"),
        SQLRun.id.label("sql_run_id"),
        SQLRun.sql.label("question"),
        SQLRun.sql.label("sql"),
        status.label("status"),
        SQLRun.status.label("operation_status"),
        cast(literal(None), String).label("response_type"),
        cast(literal(None), JSON).label("verification"),
        case((SQLRun.status == "SUCCESS", SQLRun.row_count), else_=None).label(
            "row_count"
        ),
        SQLRun.execution_time_ms.label("execution_time_ms"),
        SQLRun.created_at.label("timestamp"),
    ]
    if include_actor:
        columns.extend(
            [
                SQLRun.user_id.label("actor_id"),
                User.full_name.label("actor_name"),
                User.email.label("actor_email"),
            ]
        )
    query = select(*columns)
    if include_actor:
        query = query.outerjoin(User, User.id == SQLRun.user_id)
    if user_id is not None:
        query = query.where(SQLRun.user_id == user_id)
    return query


@router.get("/query-history", response_model=QueryHistoryResponse)
async def list_query_history(
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    q: Annotated[str, Query(max_length=200)] = "",
    status: Literal["ALL", "SUCCESS", "PARTIAL", "BLOCKED", "ERROR", "PENDING"] = "ALL",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> QueryHistoryResponse:
    combined = union_all(
        _chat_rows(user_context.user_id), _sql_run_rows(user_context.user_id)
    ).subquery()
    counts = {key: 0 for key in ("SUCCESS", "PARTIAL", "BLOCKED", "ERROR", "PENDING")}
    items: list[QueryHistoryItem] = []
    total = 0
    search_term = q.strip().casefold()
    statement = select(combined).order_by(
        combined.c.timestamp.desc(), combined.c.id.desc()
    )
    async with get_session_factory()() as db:
        result = await db.stream(statement)
        async for batch in result.mappings().partitions(500):
            batch_rows = list(batch)
            chat_refs = {
                (str(row["conversation_id"]), str(row["turn_id"]))
                for row in batch_rows
                if row["source"] == "chat" and row["conversation_id"] and row["turn_id"]
            }
            run_ids = {
                str(row["sql_run_id"]) for row in batch_rows if row["sql_run_id"]
            }
            chat_messages: dict[tuple[str, str], Message] = {}
            sql_runs: dict[str, SQLRun] = {}
            async with get_session_factory()() as projection_db:
                if chat_refs:
                    conversations = {
                        conversation_id for conversation_id, _ in chat_refs
                    }
                    turns = {turn_id for _, turn_id in chat_refs}
                    messages = await projection_db.scalars(
                        select(Message).where(
                            Message.conversation_id.in_(conversations),
                            Message.sender == "assistant",
                            or_(Message.turn_id.in_(turns), Message.id.in_(turns)),
                        )
                    )
                    chat_messages = {
                        (
                            message.conversation_id,
                            message.turn_id or message.id,
                        ): message
                        for message in messages
                    }
                if run_ids:
                    records = await projection_db.scalars(
                        select(SQLRun).where(SQLRun.id.in_(run_ids))
                    )
                    sql_runs = {record.id: record for record in records}

            for row in batch_rows:
                item = dict(row)
                item["timestamp"] = _utc_timestamp(item["timestamp"])
                if item["source"] == "chat":
                    message = chat_messages.get(
                        (str(item["conversation_id"]), str(item["turn_id"]))
                    )
                    payload = message.metadata_json if message is not None else None
                    projected, restricted = project_stored_payload_for_user(
                        payload,
                        user_context,
                        status=(
                            message.status
                            if message is not None
                            else item["operation_status"]
                        ),
                    )
                    if restricted or projected is None:
                        item["question"] = RESTRICTED_PROJECTION_MESSAGE
                        item["sql"] = None
                        item["row_count"] = None
                        item["status"] = "BLOCKED"
                        item["response_type"] = "blocked"
                        item["verification"] = None
                    else:
                        item["question"] = projected.get("question") or item["question"]
                        item["sql"] = projected.get("sql") or item["sql"]
                        item["response_type"] = projected.get("response_type")
                        verification = projected.get("verification")
                        item["verification"] = (
                            verification if isinstance(verification, dict) else None
                        )
                else:
                    run = sql_runs.get(str(item["sql_run_id"]))
                    projected, restricted = project_stored_payload_for_user(
                        {
                            "status": run.status,
                            "sql": run.sql,
                            "data": run.result_json or [],
                            "columns": run.columns_json or [],
                        }
                        if run is not None
                        else None,
                        user_context,
                        status=(
                            run.status if run is not None else item["operation_status"]
                        ),
                    )
                    if restricted or projected is None:
                        item["question"] = RESTRICTED_PROJECTION_MESSAGE
                        item["sql"] = None
                        item["row_count"] = None
                        item["status"] = "BLOCKED"
                        item["response_type"] = "blocked"
                    elif run is not None and run.status == "SUCCESS":
                        item["response_type"] = "answer"
                    elif run is not None and run.status.startswith("BLOCKED"):
                        item["response_type"] = "blocked"
                    elif run is not None and run.status in {"DB_ERROR", "TIMEOUT"}:
                        item["response_type"] = "error"

                counts[item["status"]] += 1
                matches_status = status == "ALL" or item["status"] == status
                matches_search = not search_term or any(
                    search_term in str(item.get(field) or "").casefold()
                    for field in ("question", "sql")
                )
                if matches_status and matches_search:
                    if offset <= total < offset + limit:
                        items.append(QueryHistoryItem(**item))
                    total += 1
    return QueryHistoryResponse(
        items=items,
        total=total,
        offset=offset,
        limit=limit,
        counts=counts,
    )


@router.get("/admin/query-history", response_model=AdminQueryHistoryResponse)
async def list_admin_query_history(
    user_context: Annotated[UserContext, Depends(require_admin_role)],
    actor: Annotated[str, Query(max_length=200)] = "",
    q: Annotated[str, Query(max_length=200)] = "",
    source: Literal["ALL", "chat", "sql"] = "ALL",
    status: Literal["ALL", "SUCCESS", "PARTIAL", "BLOCKED", "ERROR", "PENDING"] = "ALL",
    from_ts: datetime | None = None,
    to_ts: datetime | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> AdminQueryHistoryResponse:
    """Return a paginated, read-only view of all users' query executions."""
    del user_context  # The dependency is used for its server-verified Admin guard.
    start = _utc_timestamp(from_ts) if from_ts else None
    end = _utc_timestamp(to_ts) if to_ts else None
    if start and end and start >= end:
        raise HTTPException(status_code=422, detail="from_ts must be before to_ts")

    combined = union_all(
        _chat_rows(None, include_actor=True),
        _sql_run_rows(None, include_actor=True),
    ).subquery()
    scoped_conditions = []
    actor_term = actor.strip()
    if actor_term:
        escaped_actor = (
            actor_term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        )
        actor_pattern = f"%{escaped_actor}%"
        scoped_conditions.append(
            or_(
                combined.c.actor_id.ilike(actor_pattern, escape="\\"),
                combined.c.actor_name.ilike(actor_pattern, escape="\\"),
                combined.c.actor_email.ilike(actor_pattern, escape="\\"),
            )
        )
    if source != "ALL":
        scoped_conditions.append(combined.c.source == source)
    term = q.strip()
    if term:
        escaped_term = (
            term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        )
        pattern = f"%{escaped_term}%"
        scoped_conditions.append(
            or_(
                combined.c.question.ilike(pattern, escape="\\"),
                combined.c.sql.ilike(pattern, escape="\\"),
            )
        )
    if start:
        scoped_conditions.append(combined.c.timestamp >= start)
    if end:
        scoped_conditions.append(combined.c.timestamp < end)

    scoped = select(combined).where(*scoped_conditions).subquery()
    filtered = select(scoped)
    if status != "ALL":
        filtered = filtered.where(scoped.c.status == status)
    filtered = filtered.subquery()

    async with get_session_factory()() as db:
        total = await db.scalar(select(func.count()).select_from(filtered)) or 0
        grouped_counts = (
            await db.execute(
                select(scoped.c.status, func.count()).group_by(scoped.c.status)
            )
        ).all()
        page = (
            (
                await db.execute(
                    select(filtered)
                    .order_by(filtered.c.timestamp.desc(), filtered.c.id.desc())
                    .offset(offset)
                    .limit(limit)
                )
            )
            .mappings()
            .all()
        )

    counts = {key: 0 for key in ("SUCCESS", "PARTIAL", "BLOCKED", "ERROR", "PENDING")}
    counts.update(
        {str(row[0]): int(row[1]) for row in grouped_counts if row[0] in counts}
    )
    items = []
    for row in page:
        item = dict(row)
        item["timestamp"] = _utc_timestamp(item["timestamp"])
        items.append(AdminQueryHistoryItem(**item))
    return AdminQueryHistoryResponse(
        items=items,
        total=total,
        offset=offset,
        limit=limit,
        counts=counts,
    )
