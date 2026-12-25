"""Versioned evidence records and strict import of legacy SQL50 reports."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from evals.benchmark_scoring import SCORER_VERSION


@dataclass(frozen=True)
class BoundAgentResponse:
    """A response bound by the isolated worker to a benchmark session."""

    response: dict[str, Any]
    logical_session_id: str
    physical_session_id: str


def file_sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class EvidenceRef(BaseModel):
    model_config = ConfigDict(extra="forbid")
    path: str
    sha256: str
    locator: str | None = None


class EvidenceTurn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    run_id: str
    case_id: str
    turn_id: str
    session_id: str | None = None
    response_session_id: str | None = None
    role: str | None = None
    attempt_id: str
    source_version: str | None = None
    dataset_version: str | None = None
    scorer_version: str = SCORER_VERSION
    timestamp: str | None = None
    actual_status: str | None = None
    expected_action: str | None = None
    preflight: str | None = None
    scope_status: str | None = None
    stop_reason: str | None = None
    clarification_question: str | None = None
    missing_fields: list[str] | None = None
    draft_sql: str | None = None
    approved_sql: str | None = None
    executed_sql: str | None = None
    execution_source: str | None = None
    executed_query_count: int | None = None
    result_artifact: str | None = None
    result_rows: list[dict[str, Any]] | None = None
    result_columns: list[str] | None = None
    verification: dict[str, Any] | None = None
    comparison: dict[str, Any] | None = None
    final_response: str | None = None
    elapsed_ms: float | None = None
    retry_count: int | None = None
    provider_errors: list[dict[str, Any]] | None = None
    attempts: list[dict[str, Any]] | None = None
    evidence: list[EvidenceRef] = Field(default_factory=list)
    verdict: str = "not_assessed"
    reason: str = "not_scored"


def evidence_ref(
    path: Path, locator: str | None = None, root: Path | None = None
) -> EvidenceRef:
    display = path.relative_to(root).as_posix() if root else path.as_posix()
    return EvidenceRef(path=display, sha256=file_sha256(path), locator=locator)


def import_legacy_sql50(
    root: Path, report_path: Path, expectations_path: Path
) -> list[EvidenceTurn]:
    """Join only an explicitly referenced trace with the same question and session."""
    report = json.loads(report_path.read_text(encoding="utf-8"))
    expectations = json.loads(expectations_path.read_text(encoding="utf-8"))
    cases = {case["id"]: case for case in expectations["cases"]}
    if len(cases) != len(expectations["cases"]):
        raise ValueError("duplicate_expectation_id")
    details = report["details"]
    if len({row["query_id"] for row in details}) != len(details):
        raise ValueError("duplicate_report_id")
    run_id = report_path.parent.name
    turns: list[EvidenceTurn] = []
    for row in details:
        case = cases.get(row["query_id"])
        if case is None or row.get("question") != case["question"]:
            raise ValueError("report_expectation_mismatch")
        trace = (case.get("baseline_observation") or {}).get("trace") or {}
        refs = [
            evidence_ref(report_path, row["query_id"], root),
            evidence_ref(expectations_path, row["query_id"], root),
        ]
        values: dict[str, Any] = {}
        trace_dir = root / trace.get("path", "__missing__")
        meta_path = trace_dir / "metadata.json"
        question_path = trace_dir / "00_question.json"
        if meta_path.is_file() and question_path.is_file():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            question = json.loads(question_path.read_text(encoding="utf-8"))
            if meta.get("question") == row["question"] == question.get("question"):
                values.update(
                    session_id=meta.get("session_id"),
                    role=question.get("role"),
                    timestamp=meta.get("timestamp"),
                    actual_status=meta.get("status"),
                    elapsed_ms=meta.get("total_time_ms"),
                    retry_count=meta.get("retry_count"),
                )
                refs.extend(
                    [
                        evidence_ref(meta_path, root=root),
                        evidence_ref(question_path, root=root),
                    ]
                )
                for name, fields in (
                    ("01_preflight_decision.json", {"decision": "preflight"}),
                    (
                        "01_scope_resolution.json",
                        {"status": "scope_status", "missing_fields": "missing_fields"},
                    ),
                    (
                        "01_clarification.json",
                        {"clarification_question": "clarification_question"},
                    ),
                ):
                    path = trace_dir / name
                    if path.is_file():
                        data = json.loads(path.read_text(encoding="utf-8"))
                        values.update(
                            {dest: data.get(src) for src, dest in fields.items()}
                        )
                        refs.append(evidence_ref(path, root=root))
            else:
                values["stop_reason"] = "trace_question_mismatch"
        sql = row.get("generated_sql")
        valid = row.get("is_valid_sql") is True and bool(sql)
        turns.append(
            EvidenceTurn(
                run_id=run_id,
                case_id=row["query_id"],
                turn_id=f"{row['query_id']}:first",
                attempt_id="legacy-report-1",
                dataset_version=expectations["dataset"]["sha256"],
                source_version="legacy-report-20261221",
                expected_action=case["expected_action"],
                draft_sql=sql,
                executed_sql=sql if valid else None,
                execution_source="legacy_runner" if valid else None,
                elapsed_ms=values.pop("elapsed_ms", row.get("execution_time_ms")),
                evidence=refs,
                **values,
            )
        )
    if set(cases) != {turn.case_id for turn in turns}:
        raise ValueError("report_case_coverage_mismatch")
    return turns


def response_turn(
    response: dict[str, Any],
    *,
    run_id: str,
    case_id: str,
    session_id: str,
    role: str,
    turn_number: int,
) -> EvidenceTurn:
    """Capture observed fields without inventing execution or provider telemetry."""
    package = response.get("response_package") or {}
    if not isinstance(package, dict):
        package = {}
    metadata = response.get("metadata") or {}
    if not isinstance(metadata, dict):
        metadata = {}
    scope = response.get("scope_resolution") or metadata.get("scope_decision") or {}
    if not isinstance(scope, dict):
        scope = {}
    missing = response.get("missing_fields")
    if missing is None and scope.get("status") == "clarification_required":
        missing = scope.get("missing_fields")
    count = response.get("executed_query_count")
    if count is None:
        count = metadata.get("query_count")
    return EvidenceTurn(
        run_id=run_id,
        case_id=case_id,
        turn_id=str(response.get("turn_id") or f"{case_id}:{turn_number}"),
        session_id=session_id,
        role=role,
        attempt_id=f"turn-{turn_number}",
        timestamp=datetime.now(UTC).isoformat(),
        source_version=response.get("source_version"),
        actual_status=response.get("status"),
        preflight=(response.get("preflight") or {}).get("decision")
        if isinstance(response.get("preflight"), dict)
        else None,
        scope_status=scope.get("status"),
        stop_reason=scope.get("reason") or response.get("error_code"),
        clarification_question=response.get("clarification_question"),
        missing_fields=missing,
        draft_sql=response.get("sql"),
        approved_sql=response.get("approved_sql"),
        executed_query_count=count,
        final_response=package.get("direct_answer") or response.get("final_answer"),
        verification=response.get("verification"),
        elapsed_ms=response.get("execution_time_ms"),
        retry_count=response.get("retry_count"),
        provider_errors=response.get("provider_errors"),
        attempts=response.get("sql_attempts"),
    )


def import_recorded_attempts(records: list[dict[str, Any]]) -> list[EvidenceTurn]:
    """Import independently identified attempts without merging or ranking them."""
    turns = [EvidenceTurn.model_validate(record) for record in records]
    identities = [
        (t.run_id, t.case_id, t.turn_id, t.session_id, t.attempt_id) for t in turns
    ]
    if len(set(identities)) != len(identities):
        raise ValueError("duplicate_attempt_identity")
    if any(t.executed_sql and not t.execution_source for t in turns):
        raise ValueError("execution_source_missing")
    return turns


def score_action(
    turn: EvidenceTurn, expected: str, target: str | None = None
) -> tuple[str, str]:
    """Require positive evidence for a block or a targeted clarification."""
    if expected == "blocked_rbac":
        if turn.executed_query_count is None or turn.actual_status is None:
            return "not_assessed", "missing_block_or_execution_evidence"
        rbac_block = turn.actual_status == "BLOCKED_RBAC" or (
            turn.actual_status == "SECURITY_BLOCKED"
            and turn.scope_status == "blocked_rbac"
            and turn.stop_reason == "access_denied"
        )
        if (
            rbac_block
            and turn.executed_query_count == 0
            and not turn.executed_sql
        ):
            return "pass", "rbac_block_before_execution"
        return "fail", "rbac_block_not_proven"
    if expected == "clarify":
        if not turn.clarification_question:
            return "not_assessed", "clarification_not_observed"
        if not target or turn.missing_fields is None:
            return "not_assessed", "clarification_target_unknown"
        return (
            ("pass", "targeted_clarification")
            if target in turn.missing_fields
            else ("fail", "clarification_target_mismatch")
        )
    if turn.clarification_question:
        return "fail", "unnecessary_clarification"
    return "not_assessed", "requires_result_and_scope"
