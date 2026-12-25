"""Re-score only the recorded C03 v7 attempts. No holdout content is exported."""

from __future__ import annotations

import copy
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

from evals.benchmark_evidence import file_sha256
from evals.benchmark_scoring import SCORER_VERSION
from evals.self_service_contracts import EvalCase, _oracle_alias_index
from evals.self_service_oracle import _map_column_names, _normalize
from evals.self_service_runner import (
    _score_numeric_observations,
    _select_artifact_for_oracle,
    _validate_rescore_oracles,
)

C03_ROOT = "docs/self-service-analytics-improvements/reports/gate-6-c03-budget-campaign/20261221T083900Z-v7-resume"


@lru_cache(maxsize=8)
def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rescore_c03(root: Path) -> dict[str, Any]:
    campaign = (root / C03_ROOT).resolve()
    freeze = _read(campaign / "freeze.json")
    summary = _read(campaign / "final-review/summary.json")
    if file_sha256(campaign / "freeze.json") != summary["freeze_sha256"]:
        raise ValueError("c03_freeze_hash_mismatch")
    inventory = {
        item["path"]: item["sha256"] for item in _read(campaign / "inventory.json")
    }
    scheduled = {
        (turn["label"], case_id): turn["dataset"]
        for turn in freeze["schedule"]
        for case_id in turn["case_ids"]
    }
    datasets: dict[str, dict[str, EvalCase]] = {}
    for name in set(scheduled.values()):
        path = root / name
        if file_sha256(path) != inventory.get(name):
            raise ValueError("c03_dataset_hash_mismatch")
        # Only scheduled historical cases are used for scoring. Questions are never exported.
        used = {
            case_id
            for (_, case_id), dataset_name in scheduled.items()
            if dataset_name == name
        }
        datasets[name] = {
            case["id"]: EvalCase.model_validate(case)
            for case in _read(path)["cases"]
            if case["id"] in used
        }
    review = _read(campaign / "final-review/case-review.json")
    if len(review) != freeze["turns"] or len(
        {(r["label"], r["case_id"]) for r in review}
    ) != len(review):
        raise ValueError("c03_review_coverage_mismatch")
    comparisons = []
    for entry in review:
        case_id, label = entry["case_id"], entry["label"]
        dataset_name = scheduled.get((label, case_id))
        old = entry.get("numeric_verdicts") or []
        base = {
            "label": label,
            "case_id": case_id,
            "old": [
                {key: verdict.get(key) for key in ("oracle_id", "verdict", "reason")}
                for verdict in old
            ],
        }
        if not dataset_name or not entry.get("observation_path"):
            comparisons.append(
                {**base, "new": [], "reason": "missing_scheduled_observation"}
            )
            continue
        path = (campaign / entry["observation_path"]).resolve()
        if not path.is_relative_to(campaign.parent) or not path.is_file():
            comparisons.append(
                {**base, "new": [], "reason": "missing_observation_file"}
            )
            continue
        manifest = _read(path.parent / "manifest.json")
        payload = _read(path.parent / "oracle-results.json")
        observations = _read(path)
        matching = [obs for obs in observations if obs.get("case_id") == case_id]
        case = datasets[dataset_name][case_id]
        if (
            len(matching) != 1
            or matching[0].get("question") != case.question
            or manifest.get("run_label") != label
            or manifest.get("dataset_sha256") != inventory[dataset_name]
            or payload.get("source_sha256") != freeze["warehouse_sha256"]
            or payload.get("row_counts") != manifest.get("row_counts")
        ):
            comparisons.append({**base, "new": [], "reason": "provenance_mismatch"})
            continue
        try:
            mode, _ = _validate_rescore_oracles(label, [case], payload["results"])
            observation = copy.deepcopy(matching)
            _score_numeric_observations([case], observation, payload["results"])
            new = [
                {key: verdict.get(key) for key in ("oracle_id", "verdict", "reason")}
                for verdict in observation[0].get("numeric_verdicts", [])
            ]
            diagnostics = []
            for verdict in old:
                reason = verdict.get("reason")
                diagnostic: dict[str, Any] = {
                    "oracle_id": verdict.get("oracle_id"),
                    "category": None,
                }
                if reason == "result_columns_not_mappable":
                    inspected = (verdict.get("details") or {}).get(
                        "inspected_sources"
                    ) or []
                    kinds = {s.get("source_kind", "unknown") for s in inspected}
                    diagnostic.update(
                        category="unproven_column_equivalence",
                        source_kinds=sorted(kinds),
                        execution_artifact_present=bool(
                            kinds & {"full_artifact", "sql_result"}
                        ),
                        mapping_failure_codes=sorted(
                            {
                                (s.get("mapping_error") or {}).get("reason", "unknown")
                                for s in inspected
                            }
                        ),
                    )
                elif reason == "no_result_artifacts":
                    response = matching[0].get("response") or {}
                    category = (
                        "clarification_observed"
                        if response.get("is_ambiguous")
                        or matching[0].get("status") == "CLARIFICATION_REQUIRED"
                        else "capture_failure"
                        if matching[0].get("capture_status") != "captured"
                        else "result_artifact_missing"
                    )
                    diagnostic.update(category=category)
                elif reason == "actual_value_invalid":
                    diagnostic.update(
                        category="captured_value_not_valid_for_declared_type"
                    )
                    oracle = next(
                        (
                            q
                            for q in case.oracle_queries
                            if q.id == verdict.get("oracle_id")
                        ),
                        None,
                    )
                    if oracle:
                        selection = _select_artifact_for_oracle(
                            matching[0].get("response") or {}, oracle, matching[0]
                        )
                        selected = selection.get("selected")
                        invalid_types: set[str] = set()
                        if selected:
                            aliases, _ = _oracle_alias_index(oracle)
                            for row in selected["rows"]:
                                mapping, _ = _map_column_names(
                                    list(row), oracle, aliases
                                )
                                if not mapping:
                                    continue
                                for column in oracle.columns:
                                    value = row[mapping[column.name][0]]
                                    try:
                                        _normalize(
                                            value,
                                            column,
                                            allow_percent_suffix=bool(column.unit),
                                        )
                                    except (ArithmeticError, TypeError, ValueError):
                                        invalid_types.add(
                                            f"{column.type}:{type(value).__name__}"
                                        )
                        diagnostic["invalid_types"] = sorted(invalid_types)
                if diagnostic["category"]:
                    diagnostics.append(diagnostic)
            comparisons.append(
                {
                    **base,
                    "new": new,
                    "oracle_validation": mode,
                    "diagnostics": diagnostics,
                    "capture_status": matching[0].get("capture_status"),
                    "response_status": matching[0].get("status"),
                    "source": path.relative_to(root.resolve()).as_posix(),
                    "source_sha256": file_sha256(path),
                    "oracle_sha256": file_sha256(path.parent / "oracle-results.json"),
                }
            )
        except ValueError as exc:
            comparisons.append(
                {**base, "new": [], "reason": f"oracle_validation:{type(exc).__name__}"}
            )
    before = Counter(
        (v["verdict"], v["reason"]) for row in comparisons for v in row["old"]
    )
    after = Counter(
        (v["verdict"], v["reason"]) for row in comparisons for v in row["new"]
    )
    return {
        "scorer_version": SCORER_VERSION,
        "source": C03_ROOT + "/final-review/case-review.json",
        "source_sha256": file_sha256(campaign / "final-review/case-review.json"),
        "review_entries": len(review),
        "comparison_count": sum(len(row["old"]) for row in comparisons),
        "before": _counts(before),
        "after": _counts(after),
        "cases": comparisons,
    }


def _counts(counts: Counter[tuple[str, str | None]]) -> list[dict[str, Any]]:
    return [
        {"verdict": verdict, "reason": reason, "count": count}
        for (verdict, reason), count in sorted(
            counts.items(), key=lambda item: str(item[0])
        )
    ]
