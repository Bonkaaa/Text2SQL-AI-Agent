"""Lock the offline scorer and compare it with the saved Phase B recheck."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from typing import Any

from evals.benchmark_phase_c import ROOT, sha, write_json
from evals.offline_environment import offline_environment

SCORER_FILES = (
    "evals/sql_equivalence.py",
    "evals/benchmark_scoring.py",
    "evals/benchmark_sql50.py",
    "evals/benchmark_ba30.py",
    "evals/benchmark_evidence.py",
    "evals/benchmark_runner.py",
    "evals/self_service_runner.py",
    "evals/self_service_contracts.py",
    "evals/self_service_oracle.py",
    "evals/self_service_expression_projection.py",
    "evals/self_service_period_projection.py",
    "evals/benchmark_ba30_adjudications.json",
    "evals/benchmark_phase_c_report.py",
    "evals/offline_environment.py",
    "requirements.txt",
    "src/utils/schema_context.py",
    "src/utils/ast_sanitizer.py",
    "src/utils/rbac_enforcer.py",
    "src/models/rbac.py",
)


def scorer_hashes() -> dict[str, str]:
    return {name: sha(ROOT / name) for name in SCORER_FILES}


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def lock(output: Path) -> None:
    """Write the rule and dependency hashes before examining new scores."""
    from evals.benchmark_scoring import SCORER_VERSION
    from evals.sql_equivalence import PROOF_VERSION

    write_json(
        output / "SCORER_LOCK.json",
        {
            "scorer_version": SCORER_VERSION,
            "proof_version": PROOF_VERSION,
            "files": scorer_hashes(),
            "phase_b_recheck_sha256": sha(output / "SCORER_B_RECHECK.json"),
            "scope_spec_sha256": sha(output / "EVALUATOR_EQUIVALENCE_SPEC.md"),
            "runtime_versions": {name: version(name) for name in ("sqlglot", "duckdb")},
            "scope": "TPC-H typed relational subset, see EVALUATOR_EQUIVALENCE_SPEC.md",
            "policy": "Binary EX, independently proven SQL scope and captured or safely rerun results; unsupported is not assessed.",
            "holdout": "C03 not rescored after lock; no holdout data used for tuning.",
        },
    )


def compare(output: Path) -> None:
    """Use the same historical SQL50 and BA30 evidence for both scorers."""
    locked = read_json(output / "SCORER_LOCK.json")
    if (
        locked["files"] != scorer_hashes()
        or locked["phase_b_recheck_sha256"] != sha(output / "SCORER_B_RECHECK.json")
        or locked["scope_spec_sha256"] != sha(output / "EVALUATOR_EQUIVALENCE_SPEC.md")
        or locked["runtime_versions"] != {name: version(name) for name in ("sqlglot", "duckdb")}
    ):
        raise ValueError("scorer_or_baseline_changed_after_lock")
    baseline = read_json(output / "SCORER_B_RECHECK.json")
    with offline_environment():
        from evals.benchmark_ba30 import (
            BA_PATH,
            convert_ba30,
            review_ba30,
            verify_ba_oracles,
        )
        from evals.benchmark_sql50 import rescore_sql50

        warehouse = ROOT / "data/tpch.duckdb"
        sql = rescore_sql50(ROOT, warehouse)
        source = read_json(ROOT / BA_PATH)
        dataset, rows = convert_ba30(source)
        oracle_checks = verify_ba_oracles(dataset, rows, warehouse)
        if set(oracle_checks.values()) - {"pass", "behavior_only"}:
            raise ValueError("ba30_oracle_verification_failed")
        ba = review_ba30(ROOT, source, dataset, rows)
    old_sql = {r["case_id"]: r for r in baseline["sql50"]}
    new_sql = [
        {
            "case_id": r["case_id"],
            "expected_action": r["expected_action"],
            "ex": r["ex"],
            "reason": r["reason"],
            "first_turn": r["first_turn"],
        }
        for r in sql["cases"]
    ]
    sql_rows = [
        {
            "case_id": r["case_id"],
            "before": old_sql[r["case_id"]],
            "after": r,
            "changed": old_sql[r["case_id"]]["ex"] != r["ex"]
            or old_sql[r["case_id"]]["first_turn"] != r["first_turn"],
        }
        for r in new_sql
    ]
    runs = []
    for before, after in zip(baseline["ba30"], ba["runs"], strict=True):
        old = {r["case_id"]: r for r in before["cases"]}
        rows = []
        for r in after["cases"]:
            reduced = {
                k: r.get(k)
                for k in (
                    "case_id",
                    "numeric",
                    "numeric_reason",
                    "task",
                    "response_type",
                    "scope_evidence",
                )
            }
            rows.append(
                {
                    "case_id": r["case_id"],
                    "before": old[r["case_id"]],
                    "after": reduced,
                    "changed": any(
                        old[r["case_id"]].get(k) != reduced.get(k)
                        for k in ("numeric", "task", "response_type")
                    ),
                }
            )
        runs.append(
            {
                "source": before["source"],
                "cases": rows,
                "numeric_after": dict(Counter(r["after"]["numeric"] for r in rows)),
                "task_after": dict(Counter(r["after"]["task"] for r in rows)),
            }
        )
    result = {
        "scorer_version": locked["scorer_version"],
        "scorer_lock_sha256": sha(output / "SCORER_LOCK.json"),
        "sql50": {
            "cases": sql_rows,
            "eligible_denominator": 47,
            "total_denominator": 50,
            "ex_before": dict(Counter(r["before"]["ex"] for r in sql_rows)),
            "ex_after": dict(Counter(r["after"]["ex"] for r in sql_rows)),
        },
        "ba30": {
            "runs": runs,
            "numeric_denominator_per_run": 27,
            "task_denominator_per_run": 30,
            "oracle_verification": dict(Counter(oracle_checks.values())),
        },
        "limitations": [
            "SQL50 reruns saved SQL on a read-only copy to assess SQL results only.",
            "BA30 requires a uniquely linked executed SQL artifact and relational proof.",
            "Changes are evaluator effects on identical historical evidence, not agent improvements.",
        ],
    }
    write_json(output / "SCORER_COMPARISON.json", result)
    lines = [
        "# Đối chiếu scorer B và C",
        "",
        "Cùng bằng chứng lịch sử, cùng mẫu số. Không có lượt chạy agent mới.",
        "",
        f"SQL50 B {result['sql50']['ex_before']}; C {result['sql50']['ex_after']}.",
        "",
        "| Ca | EX B | EX C | Lý do C |",
        "|---|---|---|---|",
    ]
    lines.extend(
        f"| {r['case_id']} | {r['before']['ex']} | {r['after']['ex']} | {r['after']['reason']} |"
        for r in sql_rows
        if r["changed"]
    )
    for i, run in enumerate(runs, 1):
        lines.extend(
            [
                "",
                f"## BA30 vòng {i}",
                "",
                f"Số liệu C {run['numeric_after']}. Task C {run['task_after']}.",
                "",
                "| Ca | Số liệu B | Số liệu C | Task B | Task C | Lý do C |",
                "|---|---|---|---|---|---|",
            ]
        )
        lines.extend(
            f"| {r['case_id']} | {r['before']['numeric']} | {r['after']['numeric']} | "
            f"{r['before']['task']} | {r['after']['task']} | {r['after']['numeric_reason']} |"
            for r in run["cases"]
            if r["changed"]
        )
    lines.extend(
        [
            "",
            "Mẫu số BA30 là 27 ca số liệu và 30 ca task mỗi vòng. Ca chưa chấm vẫn nằm trong mẫu số.",
        ]
    )
    with (output / "SCORER_COMPARISON.md").open("x", encoding="utf-8") as stream:
        stream.write("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("lock", "compare"))
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    (lock if args.action == "lock" else compare)(args.output.resolve())


if __name__ == "__main__":
    main()
