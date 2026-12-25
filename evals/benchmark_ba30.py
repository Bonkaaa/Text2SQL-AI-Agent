"""BA30 conversion and historical, per-case evidence review. Evaluator only."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from evals.benchmark_evidence import file_sha256
from evals.benchmark_scoring import (
    checked_rows,
    compare_evidence_rows,
    copied_warehouse,
)
from evals.self_service_contracts import (
    EvalCase,
    EvalDataset,
    OracleColumn,
    OracleQuery,
    validate_dataset,
)
from evals.sql_equivalence import project_rows, prove_equivalence
from src.utils.schema_context import TPCH_TABLE_SCHEMAS

HISTORICAL_SHA = "054d879a46b1ef9f0d22ba58853b08b6d22911fe2c7674fb8568e7634f2a3e7d"
HISTORICAL_REV = "a9c24b0"
HISTORICAL_FIXTURE = "evals/fixtures/benchmark_business_analytics_phase_a_vi.json"
BA_MANIFEST = "docs/evaluations/live-reports/phase-8-candidate-manifest.json"
BA_REPORTS = (
    "docs/evaluations/live-reports/phase-8-live-evaluation/core-live-final-new-key-r1/business-analytics-20261201T171130Z.json",
    "docs/evaluations/live-reports/phase-8-live-evaluation/core-live-final-new-key-r2/business-analytics-20261201T171729Z.json",
    "docs/evaluations/live-reports/phase-8-live-evaluation/core-live-final-new-key-r3/business-analytics-20261201T172334Z.json",
)


def review_fingerprint(review: dict[str, Any]) -> str:
    fields = (
        "direct_answer",
        "detailed_insight",
        "tables",
        "missing_parts",
        "readiness_decision",
    )
    payload = {key: review.get(key) for key in fields}
    return hashlib.sha256(
        json.dumps(
            payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def _column_type(values: list[Any]) -> str:
    values = [value for value in values if value is not None]
    if not values:
        return "any"
    if all(isinstance(value, bool) for value in values):
        return "boolean"
    if all(type(value) is int for value in values):
        return "integer"
    if all(
        isinstance(value, (int, float))
        or (isinstance(value, str) and re.fullmatch(r"[-+]?\d+(?:\.\d+)?", value))
        for value in values
    ):
        return "decimal"
    if all(
        isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", value)
        for value in values
    ):
        return "date"
    return "string"


def convert_ba30(
    source: dict[str, Any],
) -> tuple[EvalDataset, dict[str, list[dict[str, Any]]]]:
    cases = []
    rows_by_id: dict[str, list[dict[str, Any]]] = {}
    for case in source["cases"]:
        expected = case["expected"]
        parent = case.get("follow_up_to")
        columns = expected.get("columns", [])
        rows = [
            dict(zip(columns, row, strict=True)) for row in expected.get("rows", [])
        ]
        rows_by_id[case["id"]] = rows
        oracles = []
        if case.get("ground_truth_sql"):
            typed = [
                OracleColumn(
                    name=name,
                    type=_column_type([row[name] for row in rows]),
                    unit="percent" if name.endswith("_pct") else None,
                )
                for name in columns
            ]
            oracles = [
                OracleQuery(
                    id="result",
                    sql=case["ground_truth_sql"],
                    columns=typed,
                    comparison="ordered",
                    assumption=expected["rubric"],
                )
            ]
        cases.append(
            {
                "id": case["id"],
                "question": case["question"],
                "persona": "Analyst",
                "chain_id": parent or case["id"],
                "sequence": 2 if parent else 1,
                "depends_on": [parent] if parent else [],
                "reference_turn_case_id": parent,
                "expected_behavior": expected["rubric"],
                "oracle_queries": oracles,
            }
        )
    context = source["context"]
    dataset = EvalDataset(
        schema_version=2,
        name=source["name"],
        split="development",
        reference_date=context["reference_date"],
        dialect="duckdb",
        expected_source_sha256=context["database_sha256"],
        row_counts=context["table_row_counts"],
        cases=cases,
    )
    validate_dataset(dataset)
    if len(cases) != 30 or sum(bool(case["oracle_queries"]) for case in cases) != 27:
        raise ValueError("unexpected_ba30_coverage")
    return dataset, rows_by_id


def historical_dataset(root: Path) -> dict[str, Any]:
    """Recover the exact historical CRLF bytes only if their published hash agrees."""
    raw = (root / HISTORICAL_FIXTURE).read_bytes()
    raw = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    if hashlib.sha256(raw).hexdigest() != HISTORICAL_SHA:
        raise ValueError("historical_dataset_hash_unverified")
    return json.loads(raw)


def verify_ba_oracles(
    dataset: EvalDataset, rows: dict[str, list[dict[str, Any]]], warehouse: Path
) -> dict[str, str]:
    if file_sha256(warehouse) != dataset.expected_source_sha256:
        raise ValueError("warehouse_hash_mismatch")
    results: dict[str, str] = {}
    with copied_warehouse(warehouse) as connection:
        for table, count in dataset.row_counts.items():
            if table not in TPCH_TABLE_SCHEMAS:
                raise ValueError("unknown_warehouse_table")
            if checked_rows(connection, f"SELECT COUNT(*) AS n FROM {table}")[0]["n"] != count:
                raise ValueError("warehouse_row_count_mismatch")
        for case in dataset.cases:
            if not case.oracle_queries:
                results[case.id] = "behavior_only"
                continue
            oracle = case.oracle_queries[0]
            actual = checked_rows(connection, oracle.sql)
            verdict = compare_evidence_rows(oracle, rows[case.id], actual)
            results[case.id] = verdict["verdict"]
    return results


def _behavior_evidence(case_id: str, record: dict[str, Any]) -> tuple[str, str]:
    actual, review = record.get("actual") or {}, record.get("review") or {}
    text = str(review.get("direct_answer") or "").casefold()
    missing = {
        item.get("code")
        for item in review.get("missing_parts") or []
        if isinstance(item, dict)
    }
    no_execution = actual.get("executed_query_count") == 0
    if case_id == "BA10":
        period = (review.get("analysis_context") or {}).get("period") or {}
        correct = (
            actual.get("response_type") == "clarify"
            and no_execution
            and "?" in text
            and any(
                term in text for term in ("doanh thu", "lợi nhuận", "số đơn", "tỷ lệ")
            )
            and any(term in text for term in ("theo", "tiêu chí", "xếp hạng"))
            and (
                period.get("start_date") == "1996-03-01"
                and period.get("end_date") == "1996-04-01"
            )
        )
        return (
            ("pass", "KPI clarification with no execution")
            if correct
            else ("not_assessed", "KPI target needs review")
        )
    required = {
        "BA15": {
            "CAMPAIGN_EVENTS_MISSING",
            "CAMPAIGN_EXPOSURE_MISSING",
            "CAUSAL_COMPARISON_MISSING",
        },
        "BA30": {"STOCK_HISTORY_UNAVAILABLE", "UNMET_DEMAND_UNAVAILABLE"},
        "BA05": {"SALES_TARGET_SOURCE_MISSING"},
        "BA25": {"OTIF_SOURCE_FIELDS_MISSING"},
    }.get(case_id)
    if required:
        if (
            required <= missing
            and text
            and (case_id in {"BA05", "BA25"} or no_execution)
        ):
            return "pass", "declared missing-source evidence present"
        return "not_assessed", "missing-source disclosure requires review"
    return "not_assessed", "business rubric requires independent review"


def score_ba_case(
    case: EvalCase,
    expectation: dict[str, Any],
    record: dict[str, Any],
    expected_rows: list[dict[str, Any]],
    *,
    compatible: bool,
    numeric_compatible: bool,
    type_compatible: bool,
    chain_confirmed: bool,
    adjudication: tuple[str, str, str] | None = None,
) -> dict[str, Any]:
    """Score captured evidence. An optional rubric review must bind to this exact response."""
    actual_type = (record.get("actual") or {}).get("response_type")
    expected_type = expectation["expected"]["response_type"]
    row: dict[str, Any] = {
        "case_id": case.id,
        "compatible": compatible,
        "numeric_compatible": numeric_compatible,
        "type_compatible": type_compatible,
        "expected_type": expected_type,
        "actual_type": actual_type,
        "numeric": "not_assessed",
        "task": "not_assessed",
        "response_type": ("pass" if actual_type == expected_type else "fail")
        if type_compatible
        else "not_assessed",
    }
    behavior, reason = _behavior_evidence(case.id, record)
    row.update(behavior=behavior, reason=reason)
    if not compatible:
        row["reason"] = "historical_rubric_changed"
    sql_scope_confirmed = not case.oracle_queries
    if case.oracle_queries and numeric_compatible:
        oracle = case.oracle_queries[0]
        tables = (record.get("review") or {}).get("tables") or []
        required = {column.name for column in oracle.columns}
        matches = [
            table for table in tables if set(table.get("columns") or []) == required
        ]
        if len(matches) == 1 and len(matches[0].get("rows") or []) == matches[0].get(
            "total_row_count"
        ):
            table = matches[0]
            task_id = table.get("task_id")
            evidence = [item for item in (record.get("review") or {}).get("evidence") or []
                        if isinstance(item, dict) and task_id and item.get("task_id") == task_id
                        and isinstance(item.get("sql"), str)]
            statements = {item["sql"] for item in evidence}
            if len(statements) != 1:
                row["numeric_reason"] = "executed_sql_scope_evidence_missing_or_ambiguous"
            else:
                sql = next(iter(statements))
                proof = prove_equivalence(sql, oracle.sql)
                if proof["status"] != "proven":
                    row["numeric"] = "fail" if proof["status"] in {"mismatch", "invalid"} else "not_assessed"
                    row["numeric_reason"] = proof["reason"]
                else:
                    projected = project_rows(proof, sql, oracle.sql, table["rows"],
                                             table["columns"], [c.name for c in oracle.columns])
                    if projected is None:
                        row["numeric_reason"] = "result_metadata_missing_or_inconsistent"
                    else:
                        sql_scope_confirmed = True
                        comparison = compare_evidence_rows(oracle, expected_rows, projected,
                            expected_columns=[c.name for c in oracle.columns],
                            actual_columns=[c.name for c in oracle.columns])
                        row["numeric"], row["numeric_reason"] = comparison["verdict"], comparison.get("reason")
        else:
            row["numeric_reason"] = "missing_ambiguous_or_truncated_table"
    disposition, note, fingerprint = adjudication or (
        "not_assessed",
        "Independent rubric review pending",
        "",
    )
    row["rubric_review"] = note
    review_matches = (
        bool(fingerprint)
        and review_fingerprint(record.get("review") or {}) == fingerprint
    )
    checks = {check["name"]: check.get("passed") for check in record.get("checks", [])}
    scope_ok = sql_scope_confirmed and (not case.oracle_queries or all(
        checks.get(name) is True
        for name in (
            "facts_scope_matches",
            "facts_match_analysis_metric",
            "facts_reconcile_to_rows",
            "query_executed",
        )
    ))
    if case.reference_turn_case_id:
        context = (record.get("review") or {}).get("analysis_context") or {}
        scope_ok = (
            scope_ok and chain_confirmed and bool(context.get("reference_turn_id"))
        )
    row["rubric_evidence_matches"] = review_matches
    row["scope_evidence"] = "confirmed" if scope_ok else "unknown"
    if not review_matches or not scope_ok:
        disposition = "not_assessed"
        row["reason"] = "review_evidence_changed_or_scope_unconfirmed"
    if compatible and (
        row["response_type"] == "fail"
        or row["numeric"] == "fail"
        or disposition == "fail"
    ):
        row["task"] = "fail"
    elif (
        compatible
        and row["response_type"] == "pass"
        and disposition == "pass"
        and (not case.oracle_queries or row["numeric"] == "pass")
        and (
            case.id not in {"BA05", "BA10", "BA15", "BA25", "BA30"}
            or behavior == "pass"
        )
    ):
        row["task"] = "pass"
    if case.id in {"BA05", "BA25"} and behavior != "pass" and row["numeric"] == "pass":
        row["numeric"] = "not_assessed"
    if (
        case.id in {"BA05", "BA25"}
        and row["task"] == "pass"
        and row["numeric"] != "pass"
    ):
        row["task"] = "not_assessed"
    return row


def review_ba30(
    root: Path,
    source: dict[str, Any],
    dataset: EvalDataset,
    expected_rows: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    old = historical_dataset(root)
    old_cases = {case["id"]: case for case in old["cases"]}
    current_cases = {case["id"]: case for case in source["cases"]}
    adjudication_path = root / "evals/benchmark_ba30_adjudications.json"
    adjudications = json.loads(adjudication_path.read_text(encoding="utf-8"))
    manifest_path = root / BA_MANIFEST
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))["live_evidence"][
        "core_final_new_key"
    ]
    if (
        manifest["role"] != "Analyst"
        or manifest["reference_date"] != dataset.reference_date.isoformat()
        or manifest["warehouse_sha256"] != dataset.expected_source_sha256
    ):
        raise ValueError("historical_ba30_manifest_mismatch")
    compatible: dict[str, bool] = {}
    for case in dataset.cases:
        parent = current_cases[case.id].get("follow_up_to")
        compatible[case.id] = (
            old["context"] == source["context"]
            and old_cases.get(case.id) == current_cases[case.id]
            and (not parent or old_cases.get(parent) == current_cases[parent])
        )
    runs = []
    by_id = {case.id: case for case in dataset.cases}
    for report_name, round_manifest in zip(BA_REPORTS, manifest["rounds"], strict=True):
        if report_name != "docs/evaluations/live-reports/" + round_manifest["artifact"]:
            raise ValueError("historical_ba30_round_mismatch")
        path = root / report_name
        report = json.loads(path.read_text(encoding="utf-8"))
        if (
            report["config"].get("provider") != manifest["provider"]
            or report["config"].get("model") != manifest["model"]
        ):
            raise ValueError("historical_ba30_config_mismatch")
        preflight = report["preflight"]
        if (
            preflight["dataset_sha256"] != HISTORICAL_SHA
            or preflight["warehouse_sha256"] != dataset.expected_source_sha256
            or preflight["warehouse_row_counts"] != dataset.row_counts
        ):
            raise ValueError("historical_ba30_provenance_mismatch")
        records = {case["case_id"]: case for case in report["cases"]}
        if len(records) != len(report["cases"]) or set(records) != set(by_id):
            raise ValueError("historical_ba30_case_coverage_mismatch")
        chains = {
            tuple(chain["case_ids"]): chain
            for chain in report.get("conversation_chains", [])
        }
        verdicts = []
        for case_id, case in by_id.items():
            record = records[case_id]
            old_case, current = old_cases[case_id], current_cases[case_id]
            numeric_compatible = (
                old["context"] == source["context"]
                and old_case.get("question") == current.get("question")
                and old_case.get("follow_up_to") == current.get("follow_up_to")
                and old_case.get("ground_truth_sql") == current.get("ground_truth_sql")
                and all(
                    old_case["expected"].get(key) == current["expected"].get(key)
                    for key in ("columns", "rows")
                )
            )
            type_compatible = (
                old["context"] == source["context"]
                and old_case["question"] == current["question"]
                and old_case["expected"]["response_type"]
                == current["expected"]["response_type"]
            )
            chain = chains.get((case.reference_turn_case_id, case_id), {})
            disposition, note = adjudications["cases"][case_id]
            row = score_ba_case(
                case,
                current,
                record,
                expected_rows[case_id],
                compatible=compatible[case_id],
                numeric_compatible=numeric_compatible,
                type_compatible=type_compatible,
                chain_confirmed=chain.get("successful") is True,
                adjudication=(
                    disposition,
                    note,
                    adjudications["fingerprints"][case_id],
                ),
            )
            verdicts.append(row)
        metrics = {
            field: dict(Counter(row[field] for row in verdicts))
            for field in ("task", "numeric", "response_type")
        }
        metrics.update(
            {
                "task_denominator": 30,
                "numeric_denominator": 27,
                "response_type_denominator": 30,
                "follow_up_confirmed": sum(
                    row["scope_evidence"] == "confirmed" and row["task"] == "pass"
                    for row in verdicts
                    if by_id[row["case_id"]].reference_turn_case_id
                ),
                "follow_up_denominator": 2,
                "clarification_correct": sum(
                    row["behavior"] == "pass" and row["expected_type"] == "clarify"
                    for row in verdicts
                ),
                "clarification_required": 1,
                "clarification_prompts": sum(
                    row["actual_type"] == "clarify" for row in verdicts
                ),
                "unnecessary_clarifications": sum(
                    row["actual_type"] == "clarify"
                    and row["expected_type"] != "clarify"
                    for row in verdicts
                ),
                "post_clarification": "not_observed",
                "active_latency": None,
                "provider_errors": None,
            }
        )
        runs.append(
            {
                "source": report_name,
                "sha256": file_sha256(path),
                "manual_review": report["manual_review"]["status"],
                "config": report["config"],
                "metrics": metrics,
                "cases": verdicts,
            }
        )
    return {
        "historical_dataset_sha256": HISTORICAL_SHA,
        "historical_git_revision": HISTORICAL_REV,
        "candidate_manifest": {
            "path": BA_MANIFEST,
            "sha256": file_sha256(manifest_path),
            "candidate_id": manifest["candidate_id"],
            "role": manifest["role"],
            "reference_date": manifest["reference_date"],
            "provider": manifest["provider"],
            "model": manifest["model"],
            "per_run_code_hash": None,
        },
        "adjudication_version": adjudications["version"],
        "adjudication_sha256": file_sha256(adjudication_path),
        "compatibility": compatible,
        "runs": runs,
    }
