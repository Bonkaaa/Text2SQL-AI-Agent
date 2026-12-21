"""Freeze the reviewed C03 fixes and rotated holdout as a fresh candidate."""

from __future__ import annotations

import argparse
import importlib.metadata
import sys
from datetime import date
from pathlib import Path

from scripts.c03_campaign import ROOT, load, now, save, sha, verify

PREVIOUS = (
    ROOT
    / "docs/self-service-analytics-improvements/reports/gate-6-c03-budget-campaign/20261219T071500Z"
)


def main() -> None:
    from evals.self_service_contracts import load_dataset
    from evals.self_service_runner import _read_provider_config, _settings_allowlist

    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists():
        raise RuntimeError("Candidate directory already exists")
    review = load(args.review)
    if (
        review.get("verdict") != "APPROVED"
        or review.get("critical")
        or review.get("important")
    ):
        raise RuntimeError("Independent review has unresolved findings")
    old = load(PREVIOUS / "freeze.json")
    old_inventory = load(PREVIOUS / "inventory.json")
    if sha(PREVIOUS / "inventory.json") != old["inventory_sha256"]:
        raise RuntimeError("Previous inventory drift")
    stage = Path(load(PREVIOUS / "stage.json")["path"])
    verify(stage, old_inventory, old)
    for name, digest in review["reviewed_sha256"].items():
        if sha(ROOT / name) != digest:
            raise RuntimeError("Reviewed source drift: " + name)
    extra = {
        "scripts/c03_refreeze.py",
        "scripts/rotate_c03_holdout.py",
        "evals/datasets/self_service_holdout_v4_vi.json",
        "tests/agents/verification/test_c03_contracts.py",
        "tests/evals/test_gemini_request_budget.py",
        "tests/evals/test_c03_evidence_io.py",
    }
    changed = {
        item["path"]
        for item in old_inventory
        if sha(ROOT / item["path"]) != item["sha256"]
    } | extra
    if not changed.issubset(review["reviewed_sha256"]):
        raise RuntimeError("Review does not cover all changed candidate files")
    paths = {item["path"] for item in old_inventory} | extra
    inventory = [{"path": name, "sha256": sha(ROOT / name)} for name in sorted(paths)]
    env, _ = _read_provider_config(date(1995, 7, 1))
    if {k: env[k] for k in old["provider"]} != old["provider"] or _settings_allowlist(
        env, date(1995, 7, 1)
    ) != old["settings"]:
        raise RuntimeError("Provider settings changed")
    holdout = "evals/datasets/self_service_holdout_v4_vi.json"
    schedule = []
    for split, dataset in (
        ("development", "evals/datasets/self_service_development_vi.json"),
        ("holdout", holdout),
    ):
        cases = load_dataset(ROOT / dataset).cases
        chains: dict[str, list[str]] = {}
        for case in cases:
            chains.setdefault(case.chain_id, []).append(case.id)
        for round_no in range(1, 4):
            for number, (chain, ids) in enumerate(chains.items(), 1):
                schedule.append(
                    {
                        "label": f"{split}-{round_no}-chain-{number:02}",
                        "split": split,
                        "dataset": dataset,
                        "chain_id": chain,
                        "case_ids": ids,
                    }
                )
    out.mkdir(parents=True)
    save(out / "inventory.json", inventory)
    save(out / "review.json", review)
    manifest = {
        **old,
        "created_utc": now(),
        "inventory_sha256": sha(out / "inventory.json"),
        "previous_freeze_sha256": sha(PREVIOUS / "freeze.json"),
        "previous_revalidation_sha256": sha(PREVIOUS / "final-review/summary.json"),
        "review_sha256": sha(out / "review.json"),
        "schedule": schedule,
        "turns": sum(len(item["case_ids"]) for item in schedule),
        "python": sys.version.split()[0],
        "distributions": sorted(
            (d.metadata["Name"].lower(), d.version)
            for d in importlib.metadata.distributions()
        ),
        "rotation": "v3 retired for development; v4 paraphrased and rotated dates and catalog values",
        "policy": "Fresh candidate, no prior acceptance credit. Rolling 14 requests per 60 seconds; at most two minute interruptions per chain.",
    }
    verify(ROOT, inventory, manifest)
    save(out / "freeze.json", manifest)
    print("Frozen", out, "turns", manifest["turns"], "sha256", sha(out / "freeze.json"))


if __name__ == "__main__":
    main()
