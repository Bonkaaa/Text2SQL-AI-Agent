"""Replay saved Phase A intent drafts through the current deterministic turn boundary.

No provider, warehouse, or application service is invoked. Historical evidence is
read in place and remains immutable. Output is always written to a new run directory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

from evals.offline_environment import offline_environment

ROOT = Path(__file__).resolve().parents[1]
EXPECTATIONS = ROOT / "docs/evaluations/benchmark-phase-a/SQL50_EXPECTATIONS.json"
REPORT = ROOT / "docs/evaluations/qa-web-20261221T110224Z/benchmark-live-new-key.json"
DATASET = ROOT / "evals/datasets/benchmark_vi.json"
CODE = (
    "src/agents/prompts/preflight_prompt.py",
    "src/agents/preflight_gatekeeper.py",
    "src/agents/analytics/intent.py",
    "src/agents/analytics/intent_resolution",
    "src/agents/analytics/verification_core",
    "src/utils/period_evidence.py",
    "src/utils/date_role_evidence.py",
    "src/utils/response_assembler.py",
    "src/models/analysis.py",
    "src/api/analysis_context.py",
    "src/api/resource_approval.py",
    "src/api/analysis_context_messages.py",
    "src/agents/supervisor.py",
    "evals/benchmark_runner.py",
    "evals/benchmark_sql50.py",
    "evals/benchmark_ba30.py",
    "evals/benchmark_ba30_adjudications.json",
    "evals/benchmark_evidence.py",
    "evals/benchmark_phase_c_report.py",
    "evals/benchmark_scoring.py",
    "evals/self_service_expression_projection.py",
    "evals/self_service_period_projection.py",
    "evals/self_service_runner.py",
    "evals/benchmark_phase_c.py",
    "evals/offline_environment.py",
    "evals/sql_equivalence.py",
    "evals/phase_c_scope_review.py",
)


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def code_hashes() -> dict[str, str]:
    files = [
        p
        for name in CODE
        for p in (
            [ROOT / name]
            if (ROOT / name).is_file()
            else sorted((ROOT / name).rglob("*.py"))
        )
    ]
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in files}


def write_json(path: Path, data: Any) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, default=str)
        stream.write("\n")


def error_category(messages: list[str]) -> list[str]:
    """Keep diagnostic categories without copying SQL or private values."""
    result = []
    for message in messages:
        lowered = message.lower()
        result.append(
            next(
                (
                    label
                    for text, label in (
                        ("access denied", "access_denied"),
                        ("unknown schema", "unknown_schema_column"),
                        ("not supported", "unsupported_reference"),
                        ("snapshot", "snapshot_history"),
                        ("metric", "metric_validation"),
                        ("date_role", "date_role_validation"),
                        ("column", "column_validation"),
                        ("period", "period_validation"),
                    )
                    if text in lowered
                ),
                "other_validation_error",
            )
        )
    return result


def replay() -> dict[str, Any]:
    """Run the actual resolver and supervisor routing with recorded drafts and mocks."""
    expectations = json.loads(EXPECTATIONS.read_text(encoding="utf-8"))
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    original = {r["query_id"]: r for r in report["details"]}
    source_sql = {
        r["id"]: r["ground_truth_sql"]
        for r in json.loads(DATASET.read_text(encoding="utf-8"))
    }
    with offline_environment():
        from evals.phase_c_scope_review import review_scope
        from src.agents import supervisor
        from src.agents.analytics.intent import (
            build_default_resolver_catalog,
            resolve_analysis_intent,
        )
        from src.api.analysis_context import ConversationScopeState, resolve_turn_scope
        from src.models.analysis import AnalysisIntentDraft, SourceIdentity
        from src.models.artifacts import PreflightDecision
        from src.models.rbac import UserContext, UserRole

        catalog = build_default_resolver_catalog()
        identity = SourceIdentity(
            source_id="replay-fixture",
            source_kind="duckdb",
            connector_generation=1,
            snapshot_fingerprint="synthetic-replay-snapshot",
            is_trusted=True,
            metric_catalog_versions={k: v.version for k, v in catalog.metrics.items()},
        )
        user = UserContext(
            user_id="offline-replay", session_id="replay", role=UserRole.ANALYST
        )
        cases: list[dict[str, Any]] = []
        for case in expectations["cases"]:
            cid = case["id"]
            observation = case["baseline_observation"]
            trace = observation.get("trace") or {}
            directory = ROOT / trace.get("path", "__missing__")
            paths = [
                directory / n
                for n in (
                    "metadata.json",
                    "00_question.json",
                    "01_preflight_decision.json",
                    "01_scope_resolution.json",
                    "01_conversation_history.json",
                )
            ]
            entry: dict[str, Any] = {
                "case_id": cid,
                "expected_action": case["expected_action"],
                "historical": {
                    k: observation.get(k)
                    for k in (
                        "sql_present",
                        "legacy_valid_sql",
                        "legacy_execution_match",
                        "trace_group",
                    )
                },
                "trace_path": trace.get("path"),
                "sources": {},
                "missing_evidence": [],
            }
            for p in paths:
                if p.is_file():
                    entry["sources"][p.name] = sha(p)
                else:
                    entry["missing_evidence"].append(p.name)
            if cid not in original or original[cid].get("question") != case["question"]:
                entry["replay_status"] = "report_question_mismatch"
                cases.append(entry)
                continue
            if not all(p.is_file() for p in paths[:3]):
                entry["replay_status"] = "missing_trace"
                cases.append(entry)
                continue
            meta, question_record, preflight_data = [
                json.loads(p.read_text(encoding="utf-8")) for p in paths[:3]
            ]
            if (
                meta.get("question") != case["question"]
                or question_record.get("question") != case["question"]
                or question_record.get("role") != "Analyst"
                or not meta.get("session_id")
            ):
                entry["replay_status"] = "trace_identity_mismatch"
                cases.append(entry)
                continue
            if trace.get("timestamp") and meta.get("timestamp") != trace["timestamp"]:
                entry["missing_evidence"].append("timestamp_mismatch")
            entry["missing_evidence"].extend(
                ["turn_id_not_recorded", "historical_source_identity_not_recorded"]
            )
            try:
                preflight = PreflightDecision.model_validate(preflight_data)
                raw_draft = preflight_data.get("intent_draft")
                if raw_draft is None:
                    entry["replay_status"] = "missing_draft"
                    cases.append(entry)
                    continue
                draft = AnalysisIntentDraft.model_validate(raw_draft)
            except ValueError:
                entry["replay_status"] = "invalid_historical_draft"
                cases.append(entry)
                continue
            q = case["question"]
            direct = resolve_analysis_intent(
                q,
                draft,
                catalog=catalog,
                allowed_tables=user.allowed_tables,
                denied_columns=user.denied_columns,
                source_identity=identity,
                business_reference_date=date(2026, 12, 21),
            )
            scope = resolve_turn_scope(
                question=q,
                draft=draft,
                scope_state=ConversationScopeState(),
                user_context=user,
                source_identity=identity,
                business_reference_date=date(2026, 12, 21),
                catalog=catalog,
            )
            tracer = MagicMock()
            with (
                patch.object(
                    supervisor, "_safe_current_source_identity", return_value=identity
                ),
                patch(
                    "src.agents.analytics.nodes.planner_node", new_callable=MagicMock
                ) as planner,
                patch(
                    "src.agents.analytics.nodes.executor_node", new_callable=MagicMock
                ) as executor,
                patch(
                    "src.agents.analytics.task_executor.aexecute_analysis_task",
                    new_callable=MagicMock,
                ) as data_executor,
            ):
                stopped, binding = supervisor._process_preflight_and_resolve_scope(
                    question=q,
                    preflight=preflight,
                    active_user_context=user,
                    active_session_id="replay",
                    active_tracer=tracer,
                    scope_state=ConversationScopeState(),
                    requested_reference_turn_id=None,
                    business_reference_date=date(2026, 12, 21),
                    analytics_timezone="UTC",
                    conversation_history=[],
                    conversation_history_truncated=False,
                    clarification_context=None,
                    clarification_turn_id=None,
                )
                if (
                    stopped is None
                    and binding.get("interaction_kind") == "data_analysis"
                ):
                    planner(binding)  # mocked dispatch boundary; no graph is invoked
            ctx = scope.context
            entry.update(
                {
                    "replay_status": "replayed",
                    "preflight": preflight.decision.value,
                    "draft_missing_fields": draft.missing_user_inputs,
                    "draft_period_kind": draft.period.kind if draft.period else None,
                    "resolver_status": direct.status,
                    "resolver_reason": direct.unavailable_reason,
                    "resolver_errors": error_category(direct.validation_errors),
                    "resolver_missing_fields": direct.missing_fields,
                    "scope_status": scope.status,
                    "scope_reason": scope.reason_code or scope.unavailable_reason,
                    "scope_missing_fields": scope.missing_fields,
                    "supervisor_status": stopped.get("status") if stopped else "BOUND",
                    "supervisor_error_code": stopped.get("error_code")
                    if stopped
                    else None,
                    "supervisor_missing_fields": stopped.get("missing_fields", [])
                    if stopped
                    else [],
                    "planner_calls": planner.call_count,
                    "executor_calls": executor.call_count + data_executor.call_count,
                    "scope_review": review_scope(ctx, case, source_sql[cid], catalog)
                    if ctx
                    else None,
                    "context": (
                        {
                            "metrics": [m.metric_id for m in ctx.metrics],
                            "period": ctx.period.model_dump(mode="json")
                            if ctx.period
                            else None,
                            "metric_definitions": [
                                {
                                    "id": m.metric_id,
                                    "source": m.definition_source,
                                    "expression_sha256": hashlib.sha256(
                                        (m.expression or "").encode()
                                    ).hexdigest(),
                                }
                                for m in ctx.metrics
                            ],
                            "filters": [
                                {
                                    "column": f.column,
                                    "operator": f.operator,
                                    "value_sha256": hashlib.sha256(
                                        json.dumps(
                                            [f.value, f.values],
                                            default=str,
                                            sort_keys=True,
                                        ).encode()
                                    ).hexdigest(),
                                }
                                for f in ctx.filters
                            ],
                            "sort": ctx.sort.model_dump(mode="json")
                            if ctx.sort
                            else None,
                            "top_n": ctx.top_n,
                            "baseline": ctx.baseline.model_dump(mode="json")
                            if ctx.baseline
                            else None,
                            "date_role": ctx.date_role,
                            "time_grain": ctx.time_grain,
                            "dimensions": ctx.dimensions,
                            "context_hash": ctx.context_hash,
                            "assumptions": [a.field for a in ctx.assumptions],
                            "provenance": ctx.field_provenance,
                            "provenance_sources": ctx.provenance_sources,
                            "reference_turn_id": ctx.reference_turn_id,
                        }
                        if ctx
                        else None
                    ),
                }
            )
            cases.append(entry)
    return {
        "version": "phase-c-replay-v1",
        "configuration": {
            "role": "Analyst",
            "business_reference_date": "2026-12-21",
            "timezone": "UTC",
            "source_identity": "synthetic",
            "planner": "mocked boundary",
            "executor": "never invoked",
            "preflight": "historical, unsanitized draft",
            "provider_calls": 0,
        },
        "expectations_sha256": sha(EXPECTATIONS),
        "report_sha256": sha(REPORT),
        "dataset_sha256": sha(DATASET),
        "counts": dict(
            Counter(c.get("supervisor_status", c["replay_status"]) for c in cases)
        ),
        "cases": cases,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--phase", choices=("before", "after"), required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if args.phase == "before":
        output.mkdir(parents=True, exist_ok=False)
        revision = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        write_json(
            output / "MANIFEST.json",
            {
                "version": "phase-c-v1",
                "revision": revision,
                "code_sha256_before": code_hashes(),
                "inputs": {
                    p.relative_to(ROOT).as_posix(): sha(p)
                    for p in (EXPECTATIONS, REPORT)
                },
                "limitations": [
                    "Historical turn IDs and source identities may be absent; replay uses a synthetic source and empty conversation.",
                    "Planner is a mocked boundary; no SQL or provider is executed.",
                ],
            },
        )
    elif not output.is_dir():
        raise ValueError("before run directory required")
    write_json(output / f"REPLAY_{args.phase.upper()}.json", replay())
    print(f"Wrote {args.phase} replay to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
