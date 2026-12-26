"""Build Phase D evidence from development contracts and offline replay only."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

from evals.offline_environment import offline_environment

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "docs/evaluations"
PHASE_A = EVAL / "benchmark-phase-a"
PHASE_C = EVAL / "benchmark-phase-c/20261224T094600Z-offline"
DATA = ROOT / "evals/datasets"


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _write(path: Path, data: Any) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def _sql_structure(sql: str) -> dict[str, Any]:
    """Record structural evidence without copying SQL literals or executing SQL."""
    import sqlglot
    from sqlglot import exp

    try:
        tree = sqlglot.parse_one(sql, read="duckdb")
    except (sqlglot.errors.ParseError, ValueError):
        return {"status": "unparsed"}

    def columns(node: exp.Expression | None) -> list[str]:
        return (
            sorted({c.name.lower() for c in node.find_all(exp.Column)})
            if node is not None
            else []
        )

    return {
        "status": "parsed_without_execution",
        "tables": sorted(
            {
                t.name.lower()
                for t in tree.find_all(exp.Table)
                if t.name.lower()
                not in {c.alias.lower() for c in tree.find_all(exp.CTE)}
            }
        ),
        "columns": columns(tree),
        "aggregates": [
            {
                "function": a.sql_name(),
                "columns": columns(a),
                "distinct": isinstance(a.this, exp.Distinct),
            }
            for a in tree.find_all(exp.AggFunc)
        ],
        "groups": [columns(g) for g in tree.find_all(exp.Group)],
        "joins": [columns(j.args.get("on")) for j in tree.find_all(exp.Join)],
        "filters": [columns(w) for w in tree.find_all(exp.Where)],
        "having": [columns(h) for h in tree.find_all(exp.Having)],
        "sort": [
            {
                "columns": columns(o),
                "direction": "desc" if o.args.get("desc") else "asc",
            }
            for o in tree.find_all(exp.Ordered)
        ],
        "limits": [
            str(l.expression.this)
            for l in tree.find_all(exp.Limit)
            if isinstance(l.expression, exp.Literal) and l.expression.is_number
        ],
    }


def build(output: Path) -> None:
    """Write a structural audit. Historical verdicts are preserved verbatim."""
    replay_before = _read(output / "scope-replay/REPLAY_BEFORE.json")
    replay_after = _read(output / "scope-replay/REPLAY_AFTER.json")
    before = {c["case_id"]: c for c in replay_before["cases"]}
    after = {c["case_id"]: c for c in replay_after["cases"]}
    sql_cases = _read(PHASE_A / "SQL50_EXPECTATIONS.json")["cases"]
    ba_cases = _read(PHASE_A / "BA30_EXPECTATIONS.json")["cases"]
    sql_data = {c["id"]: c for c in _read(DATA / "benchmark_vi.json")}
    ba_scenarios = _read(PHASE_C / "BA_SCOPE_SCENARIOS.json")["results"]
    rows = []
    for case in sql_cases:
        cid = case["id"]
        old, new = before.get(cid, {}), after.get(cid, {})
        scope_review = new.get("scope_review") or {}
        checks = scope_review.get("checks") or {}
        status = new.get("supervisor_status", new.get("replay_status", "missing"))
        first = (
            "RBAC trước thực thi"
            if status == "SECURITY_BLOCKED"
            else "làm rõ phạm vi"
            if status == "CLARIFICATION_REQUIRED"
            else next(
                (f"scope.{k}" for k, v in checks.items() if v != "match"),
                "chưa kiểm chứng SQL và phản hồi",
            )
        )
        rows.append(
            {
                "id": cid,
                "suite": "SQL50",
                "expected_action": case["expected_action"],
                "scope": case["scope"],
                "requirement": case["metric_and_entity"],
                "criteria": case["acceptance_criteria"],
                "oracle": case["oracle"]["assessment"],
                "oracle_review_required": case["oracle"].get("review_required", False),
                "oracle_note": case["oracle"].get("review_note"),
                "historical_ex": case["baseline_observation"].get(
                    "legacy_execution_match"
                ),
                "before": {
                    "status": old.get("supervisor_status"),
                    "scope_review": old.get("scope_review"),
                },
                "after": {
                    "status": status,
                    "scope_review": scope_review,
                    "metrics": (new.get("context") or {}).get("metrics"),
                    "date_role": (new.get("context") or {}).get("date_role"),
                },
                "oracle_structure": _sql_structure(sql_data[cid]["ground_truth_sql"]),
                "first_unproven_or_different_stage": first,
                "impact": "bảo mật"
                if status == "SECURITY_BLOCKED"
                else "phạm vi"
                if status == "CLARIFICATION_REQUIRED"
                or scope_review.get("status") == "review"
                else "cần kiểm chứng kết quả",
                "reproduce": f"scope-replay/REPLAY_AFTER.json#{cid}; evals.benchmark_phase_c",
                "status": "structural_only",
            }
        )
    for case in ba_cases:
        cid = case["id"]
        scenario = ba_scenarios.get(cid)
        rows.append(
            {
                "id": cid,
                "suite": "BA30",
                "expected_action": case["expected_action"],
                "scope": case["scope"],
                "requirement": case["metric_and_entity"],
                "criteria": case["acceptance_criteria"],
                "relations": case.get("relations"),
                "oracle": case["oracle"]["assessment"],
                "oracle_review_required": case["oracle"].get("review_required", False),
                "oracle_note": case["oracle"].get("review_note"),
                "phase_c_synthetic_scope": scenario,
                "first_unproven_or_different_stage": "chưa có lần thực thi và phản hồi Phase D",
                "impact": "thiếu bằng chứng thực thi",
                "reproduce": "docs/evaluations/benchmark-phase-c/20261224T094600Z-offline/BA_SCOPE_SCENARIOS.json",
                "status": "historical_or_synthetic_scope_only",
            }
        )
    _write(
        output / "SCOPE_REVIEW.json",
        {
            "limits": "Cấu trúc AST và replay không chứng minh SQL tương đương hoặc điểm benchmark.",
            "cases": rows,
        },
    )
    lines = [
        "# Rà soát từng ca Phase D",
        "",
        "Chi tiết yêu cầu, cấu trúc AST, vai trò ngày và bằng chứng nằm trong [SCOPE_REVIEW.json](SCOPE_REVIEW.json).",
        "Các trường khớp trong replay chưa chứng minh kết quả SQL. BA30 chỉ có bằng chứng phạm vi lịch sử hoặc giả lập.",
        "",
        "| Ca | Hành động yêu cầu | Quan sát hoặc bước chưa chứng minh | Ảnh hưởng | Tái hiện |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        observed = row["first_unproven_or_different_stage"]
        if row["suite"] == "SQL50":
            observed = f"{row['after']['status']} · {observed}"
        lines.append(
            f"| {row['id']} | {row['expected_action']} | {observed} | "
            f"{row['impact']} | {row['reproduce']} |"
        )
    (output / "SCOPE_REVIEW.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    old_manifest = _read(PHASE_C / "MANIFEST_FINAL.json")
    old_hashes = {
        **old_manifest["agent_and_evaluation_code_sha256"],
        **old_manifest["test_sha256"],
    }
    comparison = {}
    for name, old_hash in old_hashes.items():
        if any(token in name.casefold() for token in ("holdout", "c03")):
            continue
        try:
            blob = subprocess.run(
                ["git", "show", f"HEAD:{name}"],
                cwd=ROOT,
                capture_output=True,
                check=True,
            ).stdout
            raw_hash = hashlib.sha256(blob).hexdigest()
            crlf_hash = hashlib.sha256(
                blob.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            ).hexdigest()
            committed = crlf_hash if old_hash == crlf_hash else raw_hash
        except subprocess.CalledProcessError:
            committed = None
        current = _sha(ROOT / name) if (ROOT / name).is_file() else None
        if old_hash != committed or committed != current:
            comparison[name] = {
                "phase_c": old_hash,
                "head": committed,
                "working": current,
            }
    changed = _git("diff", "--name-only").splitlines()
    untracked = _git("ls-files", "--others", "--exclude-standard").splitlines()
    code_files = sorted({p for p in changed + untracked if p.endswith(".py")})
    input_paths = [
        DATA / "benchmark_vi.json",
        DATA / "benchmark_business_analytics_vi.json",
        ROOT / "evals/contracts/sql50_phase_a.json",
        PHASE_A / "SQL50_EXPECTATIONS.json",
        PHASE_A / "BA30_EXPECTATIONS.json",
        PHASE_C / "MANIFEST_FINAL.json",
        ROOT / "evals/benchmark_scoring.py",
    ]
    tests = {}
    for log in output.glob("TEST_*.log"):
        raw = log.read_bytes()
        content = raw.decode(
            "utf-16" if raw.startswith(b"\xff\xfe") else "utf-8-sig", errors="replace"
        )
        summary = [
            line.strip()
            for line in content.splitlines()
            if re.search(r"\d+ (?:passed|failed|errors?|skipped)", line)
        ]
        tests[log.name] = {
            "sha256": _sha(log),
            "summary": summary[-1] if summary else "see log",
        }
    _write(
        output / "MANIFEST.json",
        {
            "phase": "D",
            "head": _git("rev-parse", "HEAD"),
            "branch": _git("branch", "--show-current"),
            "git_status": _git("status", "--short").splitlines(),
            "staged_files": _git("diff", "--cached", "--name-only").splitlines(),
            "configuration": {
                "role": "Analyst",
                "reference_date": "2026-12-21",
                "timezone": "UTC",
                "provider_calls": 0,
                "warehouse": "synthetic in-memory only",
                "planner": "mocked in scope replay",
                "live_benchmark": False,
            },
            "input_sha256": {
                p.relative_to(ROOT).as_posix(): _sha(p)
                for p in input_paths
                if p.is_file()
            },
            "changed_code_sha256": {
                p: _sha(ROOT / p) for p in code_files if (ROOT / p).is_file()
            },
            "phase_c_vs_head_and_working": comparison,
            "scorer_version": old_manifest["scorer_version"],
            "tests": tests,
            "checks": _read(output / "CHECKS.json")
            if (output / "CHECKS.json").is_file()
            else {},
            "replay_counts": {
                "before": replay_before["counts"],
                "after": replay_after["counts"],
            },
            "scope_status_counts": dict(
                Counter(
                    (c.get("scope_review") or {}).get("status", "not_applicable")
                    for c in after.values()
                )
            ),
            "review": "pending_external_approval",
            "limits": [
                "Không đọc holdout hoặc C03",
                "Không đo EX hoặc VSR mới",
                "Replay dùng draft lịch sử và planner giả lập",
            ],
        },
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    with offline_environment():
        build(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
