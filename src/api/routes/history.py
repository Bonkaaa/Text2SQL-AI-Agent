"""Query history derived from the authenticated user's chat turns and SQL runs."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import (
    Float,
    Integer,
    Select,
    String,
    Subquery,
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
                raw_status.in_(["ERROR", "FAILED", "DB_ERROR", "TIMEOUT", "PARTIAL"]),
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
                    "RUNNING",
                    "PENDING_APPROVAL",
                    "PROCESSING_APPROVAL",
                    "ERROR",
                    "DB_ERROR",
                ]
            ),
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


def _filtered_rows(rows: Subquery, q: str, status: str) -> Select[Any]:
    conditions = []
    if status != "ALL":
        conditions.append(rows.c.status == status)
    term = q.strip()
    if term:
        escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        conditions.append(
            or_(
                rows.c.question.ilike(pattern, escape="\\"),
                rows.c.sql.ilike(pattern, escape="\\"),
            )
        )
    return select(rows).where(*conditions)


@router.get("/query-history", response_model=QueryHistoryResponse)
async def list_query_history(
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    q: Annotated[str, Query(max_length=200)] = "",
    status: Literal["ALL", "SUCCESS", "BLOCKED", "ERROR", "PENDING"] = "ALL",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> QueryHistoryResponse:
    combined = union_all(
        _chat_rows(user_context.user_id), _sql_run_rows(user_context.user_id)
    ).subquery()
    filtered = _filtered_rows(combined, q, status).subquery()

    async with get_session_factory()() as db:
        total = await db.scalar(select(func.count()).select_from(filtered)) or 0
        grouped_counts = (
            await db.execute(
                select(combined.c.status, func.count()).group_by(combined.c.status)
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

    counts = {key: 0 for key in ("SUCCESS", "BLOCKED", "ERROR", "PENDING")}
    counts.update(
        {str(row[0]): int(row[1]) for row in grouped_counts if row[0] in counts}
    )
    items = []
    for row in page:
        item = dict(row)
        item["timestamp"] = _utc_timestamp(item["timestamp"])
        items.append(QueryHistoryItem(**item))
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
    status: Literal["ALL", "SUCCESS", "BLOCKED", "ERROR", "PENDING"] = "ALL",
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

    counts = {key: 0 for key in ("SUCCESS", "BLOCKED", "ERROR", "PENDING")}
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
