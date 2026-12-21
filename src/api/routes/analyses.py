"""User-owned, immutable snapshots of completed analytical turns."""

from __future__ import annotations

import csv
import html as html_lib
import io
import math
import re
from datetime import UTC
from decimal import Decimal, InvalidOperation
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.analytics.query_budget import sha256_sql
from src.api.dependencies import get_current_user_context
from src.database.models import Conversation, Message, SavedAnalysis, utc_now
from src.database.session import get_async_db
from src.models.analysis import VerifiedFact
from src.models.rbac import UserContext
from src.models.saved_analysis_schemas import (
    SavedAnalysisCreateRequest,
    SavedAnalysisExportArtifact,
    SavedAnalysisListResponse,
    SavedAnalysisResponse,
    SavedAnalysisSnapshot,
    SavedAnalysisUpdateRequest,
)
from src.utils.response_projection import project_stored_payload_for_user
from src.utils.verification_provenance import (
    artifact_matches_lineage,
    verification_facts_are_bound,
)

router = APIRouter(prefix="/analyses", tags=["Saved Analyses"])
_SAVEABLE_STATUSES = {"COMPLETED", "SUCCESS", "PARTIAL"}
_SAVEABLE_RESPONSE_TYPES = {None, "answer", "partial", "insufficient_data"}
_RESTRICTED_ANALYSIS_TITLE = "Kết quả bị giới hạn theo quyền hiện tại"
_NUMERIC_TYPES = {
    "DECIMAL",
    "NUMERIC",
    "INTEGER",
    "BIGINT",
    "SMALLINT",
    "TINYINT",
    "HUGEINT",
    "FLOAT",
    "DOUBLE",
    "REAL",
}
_FORMULA_PREFIX = re.compile(r"^[\s\x00-\x1f]*[=+\-@]")


def _finite_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        return False
    try:
        return Decimal(str(value)).is_finite()
    except InvalidOperation:
        return False


def _has_usable_data(payload: dict[str, Any]) -> bool:
    """Reject malformed stored results before creating an immutable snapshot."""
    package = payload.get("response_package")
    package = package if isinstance(package, dict) else {}
    row_sets = [payload.get("data")]
    usable = False
    for collection in (payload.get("artifacts"), payload.get("output_artifacts"), package.get("artifacts")):
        if collection is None:
            continue
        if not isinstance(collection, list):
            return False
        for artifact in collection:
            if not isinstance(artifact, dict):
                return False
            if artifact.get("type") == "kpi":
                value = artifact.get("value")
                if (
                    not isinstance(value, (str, int, float))
                    or isinstance(value, bool)
                    or isinstance(value, float) and not math.isfinite(value)
                ):
                    return False
                usable |= _finite_number(value)
            row_sets.extend((artifact.get("data"), artifact.get("rows")))

    for rows in row_sets:
        if rows is None:
            continue
        if not isinstance(rows, list):
            return False
        for row in rows:
            if not isinstance(row, dict) or not row or not all(
                isinstance(key, str) and key and (
                    value is None or isinstance(value, (str, int))
                    or isinstance(value, float) and math.isfinite(value)
                )
                for key, value in row.items()
            ):
                return False
            usable |= any(value is not None for value in row.values())

    metadata = payload.get("metadata")
    for verification in (
        payload.get("verification"),
        package.get("verification"),
        metadata.get("verification") if isinstance(metadata, dict) else None,
    ):
        if not verification_facts_are_bound(verification, payload.get("artifacts")):
            return False
        if not isinstance(verification, dict) or verification.get("facts") is None:
            continue
        if not isinstance(verification["facts"], list):
            return False
        for raw_fact in verification["facts"]:
            try:
                fact = VerifiedFact.model_validate(raw_fact)
            except ValidationError:
                return False
            if fact.verdict == "verified" and not fact.is_undefined and fact.numeric_type in {
                "decimal", "integer", "ratio_percent", "float_approx"
            }:
                if not (
                    _finite_number(fact.canonical_value) and fact.display_value.strip()
                    and all((fact.task_id, fact.attempt_id, fact.artifact_key, fact.sql_hash))
                ):
                    return False
                usable = True
    return usable


def _dict_items(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _verified_export_entries(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Bind exportable presentation tables to one successful query attempt and its ledger."""
    package = payload.get("response_package")
    package = package if isinstance(package, dict) else {}
    canonical_tables = package.get("artifacts")
    if not isinstance(canonical_tables, list):
        canonical_tables = payload.get("output_artifacts")
    tables = [
        item
        for item in _dict_items(canonical_tables)
        if item.get("type") == "table" and isinstance(item.get("rows"), list)
    ]
    verification = payload.get("verification")
    if not isinstance(verification, dict):
        verification = package.get("verification")
    lineage = _dict_items(verification.get("artifact_lineage")) if isinstance(verification, dict) else []
    query_artifacts = [
        item
        for item in _dict_items(payload.get("artifacts"))
        if str(item.get("status") or "").upper() == "SUCCESS"
        and isinstance(item.get("sql"), str)
        and isinstance(item.get("data"), list)
    ]
    entries: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for table in tables:
        task_id = table.get("task_id")
        if not isinstance(task_id, str) or not task_id:
            continue
        candidates = [item for item in query_artifacts if item.get("task_id") == task_id]
        if isinstance(table.get("attempt_id"), str):
            candidates = [item for item in candidates if item.get("attempt_id") == table["attempt_id"]]
        if isinstance(table.get("sql_hash"), str):
            candidates = [
                item for item in candidates if sha256_sql(item["sql"]) == table["sql_hash"]
            ]
        matched: list[tuple[dict[str, Any], dict[str, Any]]] = []
        for artifact in candidates:
            attempt_id = artifact.get("attempt_id")
            if not isinstance(attempt_id, str) or not attempt_id:
                continue
            for line in lineage:
                if (
                    artifact_matches_lineage(artifact, line)
                    and (
                        not table.get("artifact_key")
                        or table.get("artifact_key") == line.get("artifact_key")
                    )
                ):
                    matched.append((artifact, line))
        if len(matched) != 1:
            continue
        artifact, line = matched[0]
        artifact_key = line.get("artifact_key")
        if not isinstance(artifact_key, str) or not artifact_key or artifact_key in seen_keys:
            continue
        columns = artifact.get("columns")
        if not isinstance(columns, list) or any(not isinstance(col, str) for col in columns):
            continue
        rows = [row for row in artifact["data"] if isinstance(row, dict)]
        total_row_count = table.get("total_row_count")
        if not isinstance(total_row_count, int) or total_row_count < len(rows):
            total_row_count = len(rows)
        entries.append(
            {
                "artifact_key": artifact_key,
                "task_id": task_id,
                "title": str(table.get("title") or task_id),
                "columns": columns,
                "rows": rows,
                "column_types": artifact.get("column_types")
                if isinstance(artifact.get("column_types"), dict)
                else table.get("column_types")
                if isinstance(table.get("column_types"), dict)
                else {},
                "row_count": len(rows),
                "total_row_count": total_row_count,
                "truncated": bool(line.get("is_truncated_at_cap"))
                or total_row_count > len(rows),
                "sql_limit": line.get("sql_limit_value") if line.get("is_sql_limited") else None,
                "attempt_id": artifact["attempt_id"],
                "sql_hash": sha256_sql(artifact["sql"]),
            }
        )
        seen_keys.add(artifact_key)
    return entries


def _export_descriptor(entry: dict[str, Any]) -> SavedAnalysisExportArtifact:
    return SavedAnalysisExportArtifact(
        artifact_key=entry["artifact_key"],
        task_id=entry["task_id"],
        title=entry["title"],
        columns=entry["columns"],
        row_count=entry["row_count"],
        total_row_count=entry["total_row_count"],
        truncated=entry["truncated"],
    )


def _scope_summary(context: Any, locale: Literal["vi", "en"] = "en") -> str:
    if not isinstance(context, dict):
        return ""
    labels = (
        {"metrics": "Chỉ số", "period": "Kỳ", "baseline": "Kỳ gốc", "date": "Vai trò ngày",
         "filters": "Bộ lọc", "breakdown": "Phân nhóm", "floor": "Ngưỡng mẫu",
         "source": "Nguồn", "snapshot": "Ảnh chụp", "to": "đến", "exclusive": "không gồm ngày cuối"}
        if locale == "vi" else
        {"metrics": "Metrics", "period": "Period", "baseline": "Baseline", "date": "Date role",
         "filters": "Filters", "breakdown": "Breakdown", "floor": "Sample floor",
         "source": "Source", "snapshot": "Snapshot", "to": "to", "exclusive": "end exclusive"}
    )
    pieces: list[str] = []
    metrics = context.get("metrics")
    if isinstance(metrics, list):
        metric_labels = [
            str(item.get("label") or item.get("metric_id"))
            for item in metrics
            if isinstance(item, dict) and (item.get("label") or item.get("metric_id"))
        ]
        if metric_labels:
            pieces.append(labels["metrics"] + ": " + ", ".join(metric_labels))
    period = context.get("period")
    if isinstance(period, dict):
        start = period.get("start")
        end = period.get("end_exclusive")
        if start or end:
            pieces.append(f"{labels['period']}: {start or '—'} {labels['to']} {end or '—'} ({labels['exclusive']})")
    baseline = context.get("baseline")
    if isinstance(baseline, dict):
        start = baseline.get("start")
        end = baseline.get("end_exclusive")
        if start or end:
            pieces.append(f"{labels['baseline']}: {start or '—'} {labels['to']} {end or '—'} ({labels['exclusive']})")
    if context.get("date_role"):
        pieces.append(f"{labels['date']}: {context['date_role']}")
    filters = context.get("filters")
    if isinstance(filters, list):
        values = [
            f"{item.get('column')} {item.get('operator', '')} {item.get('value') or ', '.join(item.get('values') or [])}".strip()
            for item in filters
            if isinstance(item, dict) and item.get("column")
        ]
        if values:
            pieces.append(labels["filters"] + ": " + "; ".join(values))
    dimensions = context.get("dimensions")
    if isinstance(dimensions, list) and dimensions:
        pieces.append(labels["breakdown"] + ": " + ", ".join(str(item) for item in dimensions))
    floor = context.get("sample_floor")
    if isinstance(floor, dict) and floor.get("metric_or_column") and floor.get("min_count"):
        pieces.append(
            f"{labels['floor']}: {floor['metric_or_column']} {floor.get('operator', '')} {floor['min_count']}"
        )
    if context.get("source_id"):
        pieces.append(f"{labels['source']}: {context['source_id']}")
    if context.get("source_snapshot"):
        pieces.append(f"{labels['snapshot']}: {context['source_snapshot']}")
    return " | ".join(pieces)


def _spreadsheet_safe(value: Any, column_type: Any = None) -> str:
    if value is None:
        return ""
    text = str(value)
    type_name = (
        str(column_type.get("type") or column_type.get("raw_type") or "").upper()
        if isinstance(column_type, dict)
        else ""
    )
    if type_name in _NUMERIC_TYPES and re.fullmatch(r"-?\d+(?:\.\d+)?", text):
        return text
    return "'" + text if _FORMULA_PREFIX.match(text) else text


def _html_cell(value: Any, column_type: Any, locale: Literal["vi", "en"]) -> str:
    """Format typed numeric cells without changing their canonical precision."""
    text = str(value if value is not None else "")
    type_name = (
        str(column_type.get("type") or column_type.get("raw_type") or "").upper()
        if isinstance(column_type, dict) else ""
    )
    match = re.fullmatch(r"(-?)(\d+)(?:\.(\d+))?", text)
    if type_name in _NUMERIC_TYPES and match:
        sign, integer, fraction = match.groups()
        grouped = re.sub(r"\B(?=(\d{3})+(?!\d))", "." if locale == "vi" else ",", integer)
        text = sign + grouped + (("," if locale == "vi" else ".") + fraction if fraction else "")
    return html_lib.escape(text, quote=True)


def _csv_export(
    entry: dict[str, Any], snapshot: dict[str, Any], response_payload: dict[str, Any],
    title: str, locale: Literal["vi", "en"] = "en",
) -> bytes:
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\r\n")
    context = response_payload.get("analysis_context")
    verification = response_payload.get("verification")
    if not isinstance(verification, dict):
        package = response_payload.get("response_package")
        verification = package.get("verification") if isinstance(package, dict) else {}
    limitations = verification.get("limitations") if isinstance(verification, dict) else []
    source_time = snapshot.get("source_created_at", "")
    labels = (
        ("Phân tích đã lưu", "Thời điểm nguồn", "Phạm vi", "Giới hạn", "Kết quả",
         "Số dòng xuất", "Tổng số dòng", "Đã cắt", "Giới hạn SQL", "có", "không")
        if locale == "vi" else
        ("Saved analysis", "Source timestamp", "Scope", "Limitations", "Artifact",
         "Rows exported", "Total rows", "Truncated", "SQL limit", "yes", "no")
    )
    writer.writerow([labels[0], _spreadsheet_safe(title)])
    writer.writerow([labels[1], _spreadsheet_safe(source_time)])
    writer.writerow([labels[2], _spreadsheet_safe(_scope_summary(context, locale))])
    writer.writerow([labels[3], _spreadsheet_safe("; ".join(str(item) for item in limitations or []))])
    writer.writerow([labels[4], _spreadsheet_safe(entry["title"])])
    writer.writerow([labels[5], entry["row_count"]])
    writer.writerow([labels[6], entry["total_row_count"]])
    writer.writerow([labels[7], labels[9] if entry["truncated"] else labels[10]])
    writer.writerow([labels[8], entry.get("sql_limit") or ""])
    writer.writerow([])
    writer.writerow([_spreadsheet_safe(col) for col in entry["columns"]])
    for row in entry["rows"]:
        writer.writerow(
            [
                _spreadsheet_safe(
                    row.get(col), entry["column_types"].get(col)
                )
                for col in entry["columns"]
            ]
        )
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def _html_export(
    analysis: SavedAnalysis,
    snapshot: dict[str, Any],
    response_payload: dict[str, Any],
    entries: list[dict[str, Any]],
    locale: Literal["vi", "en"] = "en",
) -> str:
    esc = lambda value: html_lib.escape(str(value if value is not None else ""), quote=True)
    context = response_payload.get("analysis_context")
    scope = _scope_summary(context, locale)
    package = response_payload.get("response_package")
    verification = response_payload.get("verification")
    if not isinstance(verification, dict) and isinstance(package, dict):
        verification = package.get("verification")
    limitations = verification.get("limitations") if isinstance(verification, dict) else []
    answer = response_payload.get("final_answer")
    labels = (
        {"summary": "Tóm tắt", "limits": "Giới hạn", "rows": "Số dòng xuất",
         "truncated": "Đã cắt", "source": "Thời điểm nguồn", "scope": "Phạm vi", "limit": "Giới hạn SQL"}
        if locale == "vi" else
        {"summary": "Summary", "limits": "Limitations", "rows": "Rows exported",
         "truncated": "Truncated", "source": "Source timestamp", "scope": "Scope", "limit": "SQL limit"}
    )
    summary = (
        f"<section><h2>{labels['summary']}</h2><p style=\"white-space:pre-wrap\">{esc(answer)}</p></section>"
        if answer
        else ""
    )
    tables: list[str] = []
    for entry in entries:
        head = "".join(f"<th scope=\"col\">{esc(col)}</th>" for col in entry["columns"])
        body = "".join(
            "<tr>" + "".join(
                f"<td>{_html_cell(row.get(col), entry['column_types'].get(col), locale)}</td>"
                for col in entry["columns"]
            ) + "</tr>"
            for row in entry["rows"]
        )
        truncation = f" · {labels['truncated']}" if entry["truncated"] else ""
        sql_limit = f" · {labels['limit']}: {esc(entry['sql_limit'])}" if entry.get("sql_limit") else ""
        tables.append(
            f"<section><h2>{esc(entry['title'])}</h2>"
            f"<p>{labels['rows']}: {entry['row_count']} / {entry['total_row_count']}{truncation}{sql_limit}</p>"
            f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></section>"
        )
    limits = "".join(f"<li>{esc(item)}</li>" for item in (limitations or []))
    return (
        f"<!doctype html><html lang=\"{locale}\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
        f"<title>{esc(analysis.title)}</title><style>body{{font:14px system-ui;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#172033}}"
        "table{border-collapse:collapse;width:100%;margin:1rem 0 2rem}th,td{border:1px solid #cbd5e1;padding:.5rem;text-align:left}th{background:#f1f5f9}"
        "section{overflow-x:auto}li{margin:.25rem 0}</style></head><body>"
        f"<h1>{esc(analysis.title)}</h1><p>{esc(response_payload.get('question'))}</p>"
        f"<dl><dt>{labels['source']}</dt><dd>{esc(snapshot.get('source_created_at'))}</dd>"
        f"<dt>{labels['scope']}</dt><dd>{esc(scope)}</dd></dl>"
        f"{summary}<h2>{labels['limits']}</h2><ul>{limits}</ul>{''.join(tables)}</body></html>"
    )


def _response(
    record: SavedAnalysis,
    user_context: UserContext,
    *,
    include_snapshot: bool,
) -> SavedAnalysisResponse:
    snapshot: SavedAnalysisSnapshot | None = None
    restricted = True
    raw_snapshot = record.snapshot_json
    projected: dict[str, Any] | None = None
    if isinstance(raw_snapshot, dict):
        response_payload = raw_snapshot.get("response")
        if isinstance(response_payload, dict):
            projected, restricted = project_stored_payload_for_user(
                response_payload,
                user_context,
                status=response_payload.get("status"),
            )
        if projected is None:
            restricted = True
        elif include_snapshot:
            snapshot = SavedAnalysisSnapshot.model_validate(
                {
                    **raw_snapshot,
                    "source_title": None,
                    "response": projected,
                }
            )

    export_artifacts = (
        [
            _export_descriptor(entry)
            for entry in _verified_export_entries(projected)
        ]
        if projected is not None and include_snapshot and not restricted
        else []
    )
    return SavedAnalysisResponse(
        id=record.id,
        title=_RESTRICTED_ANALYSIS_TITLE if restricted else record.title,
        source_conversation_id=record.source_conversation_id,
        source_turn_id=record.source_turn_id,
        schema_version=record.schema_version,
        snapshot=snapshot,
        export_artifacts=export_artifacts,
        pinned=record.is_pinned,
        restricted=restricted,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


async def _owned_analysis(
    db: AsyncSession, analysis_id: str, owner_id: str
) -> SavedAnalysis:
    record = await db.scalar(
        select(SavedAnalysis).where(
            SavedAnalysis.id == analysis_id,
            SavedAnalysis.user_id == owner_id,
        )
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy phân tích đã lưu.")
    return record


@router.post(
    "", response_model=SavedAnalysisResponse, status_code=status.HTTP_201_CREATED
)
async def create_saved_analysis(
    request: SavedAnalysisCreateRequest,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> SavedAnalysisResponse:
    """Create a snapshot from the owner's persisted terminal chat turn."""
    conversation = await db.scalar(
        select(Conversation).where(
            Conversation.id == request.conversation_id,
            Conversation.user_id == user_context.user_id,
        )
    )
    if conversation is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy lượt phân tích.")

    message = await db.scalar(
        select(Message).where(
            Message.conversation_id == conversation.id,
            Message.turn_id == request.turn_id,
            Message.sender == "assistant",
        )
    )
    if message is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy lượt phân tích.")

    payload = (
        dict(message.metadata_json) if isinstance(message.metadata_json, dict) else {}
    )
    operation_status = str(message.status or payload.get("status") or "").upper()
    response_type = payload.get("response_type")
    if (
        operation_status not in _SAVEABLE_STATUSES
        or response_type not in _SAVEABLE_RESPONSE_TYPES
        or not _has_usable_data(payload)
    ):
        raise HTTPException(
            status_code=409,
            detail="Chỉ có thể lưu lượt trả lời hoặc một phần đã có dữ liệu hợp lệ.",
        )

    projected, restricted = project_stored_payload_for_user(
        payload,
        user_context,
        status=operation_status,
    )
    if restricted or projected is None:
        raise HTTPException(
            status_code=403,
            detail="Bạn không có quyền lưu kết quả phân tích này.",
        )
    if not _has_usable_data(projected):
        raise HTTPException(
            status_code=409,
            detail="Lượt phân tích không còn dữ liệu có thể lưu.",
        )
    title = request.title.strip()
    if not title:
        raise HTTPException(status_code=422, detail="Tiêu đề không được để trống.")

    existing = await db.scalar(
        select(SavedAnalysis).where(
            SavedAnalysis.user_id == user_context.user_id,
            SavedAnalysis.source_conversation_id == conversation.id,
            SavedAnalysis.source_turn_id == request.turn_id,
        )
    )
    if existing is not None:
        return _response(existing, user_context, include_snapshot=True)

    source_created_at = message.created_at
    if source_created_at.tzinfo is None:
        source_created_at = source_created_at.replace(tzinfo=UTC)
    snapshot = SavedAnalysisSnapshot(
        source_conversation_id=conversation.id,
        source_turn_id=request.turn_id,
        source_title=None,
        source_created_at=source_created_at,
        response=projected,
    )
    record = SavedAnalysis(
        user_id=user_context.user_id,
        title=title,
        source_conversation_id=conversation.id,
        source_turn_id=request.turn_id,
        schema_version=1,
        snapshot_json=snapshot.model_dump(mode="json"),
    )
    db.add(record)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        existing = await db.scalar(
            select(SavedAnalysis).where(
                SavedAnalysis.user_id == user_context.user_id,
                SavedAnalysis.source_conversation_id == request.conversation_id,
                SavedAnalysis.source_turn_id == request.turn_id,
            )
        )
        if existing is None:
            raise
        return _response(existing, user_context, include_snapshot=True)
    await db.refresh(record)
    return _response(record, user_context, include_snapshot=True)


@router.get("", response_model=SavedAnalysisListResponse)
async def list_saved_analyses(
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    pinned: bool | None = None,
) -> SavedAnalysisListResponse:
    conditions = [SavedAnalysis.user_id == user_context.user_id]
    if pinned is not None:
        conditions.append(SavedAnalysis.is_pinned.is_(pinned))
    total = (
        await db.scalar(
            select(func.count()).select_from(SavedAnalysis).where(*conditions)
        )
        or 0
    )
    records = await db.scalars(
        select(SavedAnalysis)
        .where(*conditions)
        .order_by(SavedAnalysis.updated_at.desc(), SavedAnalysis.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return SavedAnalysisListResponse(
        items=[
            _response(record, user_context, include_snapshot=False)
            for record in records
        ],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/{analysis_id}", response_model=SavedAnalysisResponse)
async def get_saved_analysis(
    analysis_id: str,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> SavedAnalysisResponse:
    record = await _owned_analysis(db, analysis_id, user_context.user_id)
    return _response(record, user_context, include_snapshot=True)


@router.get("/{analysis_id}/export")
async def export_saved_analysis(
    analysis_id: str,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
    format: Literal["csv", "html"] = "csv",
    artifact_key: str | None = None,
    locale: Literal["vi", "en"] = "en",
) -> Response:
    """Export a current-role projection of a saved snapshot without querying the warehouse."""
    record = await _owned_analysis(db, analysis_id, user_context.user_id)
    raw_snapshot = record.snapshot_json
    raw_response = raw_snapshot.get("response") if isinstance(raw_snapshot, dict) else None
    if not isinstance(raw_response, dict):
        raise HTTPException(status_code=409, detail="Snapshot không khả dụng để xuất.")
    projected, restricted = project_stored_payload_for_user(
        raw_response, user_context, status=raw_response.get("status")
    )
    if restricted or projected is None:
        raise HTTPException(status_code=403, detail="Kết quả bị giới hạn theo quyền hiện tại.")
    entries = _verified_export_entries(projected)
    if format == "csv":
        if not artifact_key:
            raise HTTPException(status_code=422, detail="Cần chọn artifact cần xuất.")
        entry = next(
            (candidate for candidate in entries if candidate["artifact_key"] == artifact_key),
            None,
        )
        if entry is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy artifact để xuất.")
        snapshot = raw_snapshot if isinstance(raw_snapshot, dict) else {}
        return Response(
            content=_csv_export(entry, snapshot, projected, record.title, locale),
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="analysis.csv"', "Cache-Control": "private, no-store"},
        )
    snapshot = raw_snapshot if isinstance(raw_snapshot, dict) else {}
    html_document = _html_export(record, snapshot, projected, entries, locale)
    return Response(
        content=html_document,
        media_type="text/html; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="analysis.html"', "Cache-Control": "private, no-store"},
    )


@router.patch("/{analysis_id}", response_model=SavedAnalysisResponse)
async def update_saved_analysis(
    analysis_id: str,
    request: SavedAnalysisUpdateRequest,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> SavedAnalysisResponse:
    record = await _owned_analysis(db, analysis_id, user_context.user_id)
    if "title" in request.model_fields_set:
        title = (request.title or "").strip()
        if not title:
            raise HTTPException(status_code=422, detail="Tiêu đề không được để trống.")
        record.title = title
    if "pinned" in request.model_fields_set:
        record.is_pinned = bool(request.pinned)
    record.updated_at = utc_now()
    await db.commit()
    await db.refresh(record)
    return _response(record, user_context, include_snapshot=True)


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_saved_analysis(
    analysis_id: str,
    user_context: Annotated[UserContext, Depends(get_current_user_context)],
    db: Annotated[AsyncSession, Depends(get_async_db)],
) -> Response:
    record = await _owned_analysis(db, analysis_id, user_context.user_id)
    await db.delete(record)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
