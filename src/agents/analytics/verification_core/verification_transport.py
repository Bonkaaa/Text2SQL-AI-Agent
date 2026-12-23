"""Shared request and response mapping for budgeted verification queries."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from src.models.artifacts import AnalysisPlan, QueryArtifact


@dataclass(frozen=True, slots=True)
class _VerificationQueryRequest:
    sql: str
    task_id: str
    plan_id: str | None
    question: str
    kind: Literal["verification"]


def _build_verification_query_request(
    sql: str | None,
    plan: AnalysisPlan | None,
) -> _VerificationQueryRequest | None:
    if sql is None:
        return None
    return _VerificationQueryRequest(
        sql=sql,
        task_id="verify_totals",
        plan_id=plan.plan_id if plan else None,
        question="Verification query for baseline vs focal period totals",
        kind="verification",
    )


def _verification_artifact_from_response(
    response: Mapping[str, Any],
    request: _VerificationQueryRequest,
) -> QueryArtifact | None:
    if not response.get("is_valid") or response.get("status") != "SUCCESS":
        return None
    return QueryArtifact(
        task_id=request.task_id,
        attempt_id=response.get("attempt_id"),
        sql=response.get("sanitized_sql") or request.sql,
        status="SUCCESS",
        data=response.get("data") or [],
        columns=response.get("columns") or [],
        row_count=response.get("row_count", 0),
        execution_time_ms=response.get("execution_time_ms", 0.0),
        data_schema_version=response.get("data_schema_version"),
        data_encoding=response.get("data_encoding"),
        column_types=response.get("column_types") or {},
    )
