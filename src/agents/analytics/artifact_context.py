"""Bounded model context; original query rows remain untouched for rendering."""

from __future__ import annotations

import json
import math
from decimal import Decimal
from typing import Any

from src.models.artifacts import QueryArtifact

MAX_CONTEXT_CHARS = 16_000


def _json_safe(value: Any) -> Any:
    """Keep non-finite numbers explicit without emitting invalid JSON constants."""
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    return value


def _dump(value: Any) -> str:
    return json.dumps(
        _json_safe(value), ensure_ascii=False, default=str, allow_nan=False
    )


def _clip(value: str, limit: int) -> str:
    return value if len(value) <= limit else value[:limit] + "…[truncated]"


def _artifact_record(artifact: QueryArtifact, budget: int | None) -> dict[str, Any]:
    rows = artifact.data or []
    columns = artifact.columns or list(dict.fromkeys(k for row in rows for k in row))
    record: dict[str, Any] = {
        "task_id": artifact.task_id,
        "sql": artifact.sql,
        "status": artifact.status,
        "error": artifact.error_message,
        "columns": columns,
        "returned_rows": len(rows),
        "included_rows": len(rows),
        "omitted_rows": 0,
        "truncated": False,
        "rows": rows,
    }
    if budget is None or len(_dump(record)) <= budget:
        return record

    # Statistics cover returned rows only, not the whole warehouse or hidden LIMIT rows.
    numeric: dict[str, dict[str, Any]] = {}
    extrema: list[int] = []
    for column in columns:
        values = [
            (i, row.get(column))
            for i, row in enumerate(rows)
            if isinstance(row.get(column), (int, float, Decimal))
            and not isinstance(row.get(column), bool)
            and (
                row[column].is_finite()
                if isinstance(row[column], Decimal)
                else not isinstance(row[column], float) or math.isfinite(row[column])
            )
        ]
        if values:
            low, high = (
                min(values, key=lambda item: item[1]),
                max(values, key=lambda item: item[1]),
            )
            numeric[column] = {"min": low[1], "max": high[1]}
            extrema.extend((low[0], high[0]))

    record.update(rows=[], included_rows=0, omitted_rows=len(rows), truncated=True)
    # Metadata must not crowd out other tasks. Every shortening is marked explicitly.
    for limit in (1024, 512, 256, 128, 64, 32, 16):
        record.update(
            task_id=_clip(artifact.task_id, limit),
            sql=_clip(artifact.sql, limit),
            error=_clip(artifact.error_message, limit)
            if artifact.error_message
            else None,
            columns=[_clip(c, limit) for c in columns[:limit]],
            omitted_columns=max(0, len(columns) - limit),
        )
        record["metadata_truncated"] = (
            record["task_id"] != artifact.task_id
            or record["sql"] != artifact.sql
            or record["error"] != artifact.error_message
            or record["columns"] != columns
        )
        if len(_dump(record)) <= budget:
            break
    if len(_dump(record)) > budget:
        return {}  # caller reports omitted artifacts when even metadata cannot fit

    record.update(numeric_summary={}, omitted_numeric_columns=len(numeric))
    if len(_dump(record)) > budget:
        record.pop("numeric_summary")
        record.pop("omitted_numeric_columns")
    else:
        for column, summary in numeric.items():
            record["numeric_summary"][column] = summary
            record["omitted_numeric_columns"] -= 1
            if len(_dump(record)) > budget:
                del record["numeric_summary"][column]
                record["omitted_numeric_columns"] += 1
    # Prefer first/last and extreme rows, then additional head/tail rows if they fit.
    indices = dict.fromkeys([0, len(rows) - 1, *extrema, 1, 2, len(rows) - 2])
    for index in indices:
        if index < 0 or index >= len(rows):
            continue
        row = rows[index]
        candidate = {
            k: _clip(v, 256) if isinstance(v, str) else v for k, v in row.items()
        }
        record["rows"].append(candidate)
        record["included_rows"] = len(record["rows"])
        record["omitted_rows"] = len(rows) - len(record["rows"])
        if len(_dump(record)) > budget:
            record["rows"].pop()
            record["included_rows"] = len(record["rows"])
            record["omitted_rows"] = len(rows) - len(record["rows"])
    return record


def format_artifact_context(
    artifacts: list[QueryArtifact],
    max_chars: int = MAX_CONTEXT_CHARS,
) -> str:
    """Return valid JSON under a character budget, with explicit coverage markers."""
    if max_chars < 2:
        raise ValueError("max_chars must allow at least an empty JSON object")
    complete = _dump(
        {
            "scope": "returned_query_results_only",
            "artifacts": [_artifact_record(a, None) for a in artifacts],
            "omitted_artifacts": 0,
        }
    )
    if len(complete) <= max_chars:
        return complete
    result: dict[str, Any] = {
        "scope": "returned_query_results_only",
        "artifacts": [],
        "omitted_artifacts": len(artifacts),
    }
    if len(_dump(result)) > max_chars:
        return "{}"
    remaining = max_chars - len(_dump(result))
    budget = max(0, remaining // max(1, len(artifacts)) - 2)
    for artifact in artifacts:
        record = _artifact_record(artifact, budget)
        if record:
            result["artifacts"].append(record)
            result["omitted_artifacts"] -= 1
    return _dump(result)
