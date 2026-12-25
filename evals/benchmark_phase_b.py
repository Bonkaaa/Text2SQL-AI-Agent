"""Run Phase B offline. The output directory must be new. No provider entry point exists."""

from __future__ import annotations

import argparse
import json
import os
from collections import Counter
from pathlib import Path
from typing import Any

from evals.benchmark_ba30 import (
    BA_MANIFEST,
    BA_PATH,
    convert_ba30,
    review_ba30,
    verify_ba_oracles,
)
from evals.benchmark_c03 import C03_ROOT, rescore_c03
from evals.benchmark_evidence import file_sha256
from evals.benchmark_scoring import SCORER_VERSION
from evals.benchmark_sql50 import SQL_EXPECTATIONS, SQL_REPORT, rescore_sql50


def _write_json(path: Path, data: Any) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )


def _write_text(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _counter(rows: list[dict[str, Any]], field: str) -> dict[str, int]:
    return dict(Counter(str(row.get(field, "not_assessed")) for row in rows))


def write_reports(root: Path, output: Path, warehouse: Path) -> None:
    if output.exists():
        raise FileExistsError("Output must be a new directory")
    sql = rescore_sql50(root, warehouse)
    source = json.loads((root / BA_PATH).read_text(encoding="utf-8"))
    dataset, rows = convert_ba30(source)
    oracle_checks = verify_ba_oracles(dataset, rows, warehouse)
    if any(
        status not in {"pass", "behavior_only"} for status in oracle_checks.values()
    ):
        raise ValueError("BA30 oracle verification failed")
    ba = review_ba30(root, source, dataset, rows)
    c03 = rescore_c03(root)
    for obj in (sql, ba, c03):
        obj["scorer_version"] = SCORER_VERSION
    ba["oracle_verification"] = oracle_checks
    output.mkdir(parents=True, exist_ok=False)
    _write_json(output / "SQL50_RESCORE.json", sql)
    _write_json(output / "BA30_EVIDENCE_REVIEW.json", ba)
    _write_json(output / "C03_RESCORE.json", c03)
    _write_json(output / "BA30_EVAL_DATASET.json", dataset.model_dump(mode="json"))
    _write_json(output / "BA30_ORACLE_ROWS.json", rows)
    _write_json(
        output / "BA30_BEHAVIOR_EXPECTATIONS.json",
        {
            "version": SCORER_VERSION,
            "reference_date": dataset.reference_date.isoformat(),
            "source_sha256": file_sha256(root / BA_PATH),
            "cases": [
                {
                    "case_id": case["id"],
                    "response_type": case["expected"]["response_type"],
                    "follow_up_to": case.get("follow_up_to"),
                    "rubric": case["expected"]["rubric"],
                }
                for case in source["cases"]
            ],
        },
    )
    sql_lines = [
        "# SQL50 — chấm lại offline",
        "",
        "Điểm cũ 15/50 VSR, 10/50 EX. Điểm mới dùng SQL đã lưu và quy tắc đề xuất có phiên bản.",
        (
            "Runner cũ tự chạy SQL. Việc chạy lại chỉ xác minh kết quả SQL trên bản sao read-only. "
            "Báo cáo thiếu đầu ra người dùng và chứng nhận Control Pipeline."
        ),
        "",
        (
            f"SQL đủ điều kiện 47 ca. VSR {sql['vsr_revalidated']}/47, EX {sql['ex_revalidated']}/47. "
            f"Lượt đầu theo kết quả SQL đề xuất {sql['first_turn_proxy_success']}/50. "
            f"Thành công có đầu ra người dùng được xác nhận {sql['first_turn_success']}/50, "
            "các ca chưa xác nhận vẫn nằm trong mẫu số."
        ),
        (
            f"Làm rõ và RBAC theo bằng chứng `{sql['clarification']}` và `{sql['rbac']}`. "
            "Chưa quan sát được hội thoại tiếp theo, thời gian xử lý chủ động và lỗi provider."
        ),
        "",
        "| Ca | VSR cũ | EX cũ | VSR kiểm tra lại | EX mới | Lượt đầu | Lý do |",
        "|---|---|---|---|---|---|---|",
    ]
    for case in sql["cases"]:
        sql_lines.append(
            f"| {case['case_id']} | {case['legacy_valid']} | {case['legacy_match']} | {case['vsr']} | {case['ex']} | {case['first_turn']} | {case['reason']} |"
        )
    _write_text(output / "SQL50_RESCORE.md", sql_lines)
    ba_lines = [
        "# BA30 — đối chiếu bằng chứng",
        "",
        "Ba vòng lịch sử được giữ riêng. Chấm rubric là đề xuất offline, chờ review độc lập.",
        "BA08 đổi rubric. Số liệu và loại phản hồi vẫn so được khi hợp đồng tương ứng không đổi.",
        "",
    ]
    for i, run in enumerate(ba["runs"], 1):
        ba_lines.extend(
            [
                f"## Vòng {i}",
                "",
                f"Nguồn `{run['source']}`",
                "",
                f"Chỉ số và mẫu số `{run['metrics']}`.",
                "",
                "| Ca | Tương thích đầy đủ | Loại | Số liệu | Task | Lý do rubric |",
                "|---|---|---|---|---|---|",
            ]
        )
        for case in run["cases"]:
            ba_lines.append(
                f"| {case['case_id']} | {case['compatible']} | {case['response_type']} | {case['numeric']} | {case['task']} | {case['rubric_review']} |"
            )
        ba_lines.append("")
    _write_text(output / "BA30_EVIDENCE_REVIEW.md", ba_lines)
    c03_lines = [
        "# C03 v7 — đối chiếu lại",
        "",
        "Đơn vị là phép đối chiếu oracle, không phải lượt hội thoại. Không xuất nội dung holdout.",
        "",
        "| Trước | Lý do | Số lượng | Sau cùng lý do |",
        "|---|---|---|---|",
    ]
    after = {(r["verdict"], r["reason"]): r["count"] for r in c03["after"]}
    for item in c03["before"]:
        c03_lines.append(
            f"| {item['verdict']} | {item['reason'] or '—'} | {item['count']} | {after.get((item['verdict'], item['reason']), 0)} |"
        )
    changes = 0
    for case in c03["cases"]:
        old = {v["oracle_id"]: v["verdict"] for v in case["old"]}
        new = {v["oracle_id"]: v["verdict"] for v in case["new"]}
        changes += sum(old.get(key) != new.get(key) for key in old.keys() | new.keys())
    diagnostics = Counter(
        d["category"] for case in c03["cases"] for d in case.get("diagnostics", [])
    )
    c03_lines.extend(
        [
            "",
            f"Có {changes} phép đối chiếu thay đổi verdict. Chi tiết và hash nguồn nằm trong `C03_RESCORE.json`.",
            f"Phân loại bằng chứng `{dict(diagnostics)}`.",
            "",
            (
                "61 trường hợp thiếu bằng chứng ánh xạ tương đương. Bộ chấm thử ánh xạ biểu thức và kỳ khi SQL chứng minh được toàn bộ phạm vi. "
                "14 trường hợp thiếu artifact kết quả để so sánh. Hai lỗi giá trị không hợp lệ được giữ theo dữ liệu đã lưu."
            ),
            "",
            "Các trường hợp chưa đánh giá không được tính đạt. Chưa đủ bằng chứng để quy mọi lỗi ánh xạ cho agent hoặc evaluator.",
        ]
    )
    _write_text(output / "C03_RESCORE_REVIEW.md", c03_lines)
    sources = [
        SQL_REPORT,
        SQL_EXPECTATIONS,
        "evals/datasets/benchmark_vi.json",
        BA_PATH,
        BA_MANIFEST,
        "evals/benchmark_ba30_adjudications.json",
        C03_ROOT + "/freeze.json",
        C03_ROOT + "/inventory.json",
        C03_ROOT + "/final-review/case-review.json",
        C03_ROOT + "/final-review/summary.json",
    ]
    inventory = {
        "scorer_version": SCORER_VERSION,
        "sources": [
            {"path": name, "sha256": file_sha256(root / name)} for name in sources
        ],
        "warehouse": {
            "path": warehouse.relative_to(root).as_posix()
            if warehouse.is_relative_to(root)
            else str(warehouse),
            "sha256": file_sha256(warehouse),
        },
        "sql50_trace_refs": sum(len(c["evidence"]["evidence"]) for c in sql["cases"]),
        "ba30_runs": [
            {
                "source": r["source"],
                "sha256": r["sha256"],
                "manual_review": r["manual_review"],
            }
            for r in ba["runs"]
        ],
        "ba30_compatibility": ba["compatibility"],
        "c03_source": c03["source"],
        "scorer_sources": [
            {"path": name, "sha256": file_sha256(root / name)}
            for name in (
                "evals/benchmark_scoring.py",
                "evals/benchmark_evidence.py",
                "evals/benchmark_sql50.py",
                "evals/benchmark_ba30.py",
                "evals/benchmark_c03.py",
                "evals/benchmark_phase_b.py",
                "evals/benchmark_runner.py",
                "evals/benchmark_isolated_client.py",
                "evals/self_service_expression_projection.py",
                "evals/self_service_period_projection.py",
                "evals/self_service_contracts.py",
                "evals/self_service_oracle.py",
                "evals/self_service_runner.py",
                "src/utils/ast_sanitizer.py",
                "src/utils/rbac_enforcer.py",
                "src/models/rbac.py",
            )
        ],
        "missing": [
            "SQL50 original Control Pipeline execution attestation and follow-up turns",
            "SQL50 active latency and complete provider-call telemetry",
            "BA08 current-rubric review",
            "Independent BA30 human review",
            "C03 unmapped or missing result evidence",
        ],
    }
    _write_json(output / "EVIDENCE_INVENTORY.json", inventory)
    ba_stats = [
        {
            field: _counter(run["cases"], field)
            for field in ("task", "numeric", "response_type")
        }
        for run in ba["runs"]
    ]
    _write_text(
        output / "README.md",
        [
            "# Giai đoạn B — chấm lại offline",
            "",
            f"Bộ chấm `{SCORER_VERSION}`. Không gọi provider. Mỗi tập và mỗi vòng được báo riêng.",
            "",
            (
                f"- SQL50 lịch sử VSR {sql['legacy']['vsr']}/50, EX {sql['legacy']['ex']}/50. "
                f"Kiểm tra lại SQL đã lưu được {sql['vsr_revalidated']}/50 và EX {sql['ex_revalidated']}/50, "
                f"tương ứng {sql['vsr_revalidated']}/47 và {sql['ex_revalidated']}/47 ca đủ điều kiện. "
                f"Lượt đầu theo kết quả SQL đề xuất {sql['first_turn_proxy_success']}/50. "
                f"Thành công có đầu ra người dùng xác nhận {sql['first_turn_success']}/50. "
                "Bằng chứng lịch sử chưa lưu đầu ra này."
            ),
            (
                f"- BA30 tương thích toàn bộ {sum(ba['compatibility'].values())}/30. "
                f"Mỗi vòng có kết quả đề xuất {ba_stats[0]['task'].get('pass', 0)}/30 task và "
                f"{ba_stats[0]['numeric'].get('pass', 0)}/27 số liệu. BA08 chưa chấm task theo rubric hiện tại."
            ),
            "- C03 giữ số phép đối chiếu riêng. Xem `C03_RESCORE_REVIEW.md` và `C03_RESCORE.json`.",
            "",
            "Chạy từ thư mục gốc bằng môi trường Python của dự án",
            "",
            "```powershell",
            "$env:LANGCHAIN_TRACING_V2='false'",
            "$env:LANGSMITH_TRACING='false'",
            "$out = Join-Path $env:TEMP ('benchmark-b-' + [guid]::NewGuid().ToString('N'))",
            ".\\.venv\\Scripts\\python.exe -m evals.benchmark_phase_b --output $out",
            "```",
            "",
            (
                "Thư mục đầu ra phải chưa tồn tại. Các tệp `BA30_EVAL_DATASET.json`, "
                "`BA30_ORACLE_ROWS.json` và `BA30_BEHAVIOR_EXPECTATIONS.json` chỉ dành cho evaluator."
            ),
            "Các điểm mới là chấm lại bằng chứng cũ, chưa xác nhận cải thiện agent.",
        ],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--warehouse", type=Path, default=Path("data/tpch.duckdb"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    # Prevent tracing from being enabled by inherited shell settings.
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    os.environ["LANGSMITH_TRACING"] = "false"
    root = args.root.resolve()
    warehouse = (root / args.warehouse).resolve()
    write_reports(root, args.output.resolve(), warehouse)
    print(f"Offline reports written to {args.output.resolve()}")


if __name__ == "__main__":
    main()
