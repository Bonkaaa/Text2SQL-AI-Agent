"""Freeze a reviewed C03 candidate with a rotated holdout and fresh schedule."""

from __future__ import annotations

import argparse
import importlib.metadata
import sys
from datetime import date
from pathlib import Path

from scripts.c03_campaign import ROOT, load, now, save, sha, verify

HOLDOUT = "evals/datasets/self_service_holdout_v6_vi.json"


def main() -> None:
    from evals.self_service_contracts import load_dataset
    from evals.self_service_runner import _read_provider_config, _settings_allowlist

    parser = argparse.ArgumentParser()
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--review", type=Path, required=True)
    args = parser.parse_args()
    previous, out = args.previous.resolve(), args.out.resolve()
    if out.exists():
        raise RuntimeError("Candidate directory already exists")
    old = load(previous / "freeze.json")
    inventory = load(previous / "inventory.json")
    if sha(previous / "inventory.json") != old["inventory_sha256"]:
        raise RuntimeError("Previous inventory drift")
    stage = load(previous / "stage.json")
    if stage["freeze_sha256"] != sha(previous / "freeze.json"):
        raise RuntimeError("Previous stage freeze drift")
    verify(Path(stage["path"]), inventory, old)
    review = load(args.review)
    if review.get("verdict") != "APPROVED" or review.get("critical") or review.get("important"):
        raise RuntimeError("Independent review has unresolved findings")
    reviewed = review["reviewed_sha256"]
    for name, digest in reviewed.items():
        if sha(ROOT / name) != digest:
            raise RuntimeError("Reviewed source drift: " + name)
    extra = {HOLDOUT, "scripts/rotate_c03_holdout_v6.py", "scripts/c03_refreeze_v7.py"}
    changed = {item["path"] for item in inventory if sha(ROOT / item["path"]) != item["sha256"]}
    if not (changed | extra).issubset(reviewed):
        raise RuntimeError("Review does not cover all changed candidate files")
    paths = {item["path"] for item in inventory} | extra
    new_inventory = [{"path": name, "sha256": sha(ROOT / name)} for name in sorted(paths)]
    verify(ROOT, new_inventory, old)
    env, _ = _read_provider_config(date(1995, 7, 1))
    if {k: env[k] for k in old["provider"]} != old["provider"] or _settings_allowlist(
        env, date(1995, 7, 1)
    ) != old["settings"]:
        raise RuntimeError("Provider settings changed")
    schedule = []
    for split, dataset in (
        ("development", "evals/datasets/self_service_development_vi.json"),
        ("holdout", HOLDOUT),
    ):
        chains: dict[str, list[str]] = {}
        for case in load_dataset(ROOT / dataset).cases:
            chains.setdefault(case.chain_id, []).append(case.id)
        for round_no in range(1, 4):
            for number, (chain, ids) in enumerate(chains.items(), 1):
                schedule.append({
                    "label": f"{split}-{round_no}-chain-{number:02}",
                    "split": split,
                    "dataset": dataset,
                    "chain_id": chain,
                    "case_ids": ids,
                })
    out.mkdir(parents=True)
    save(out / "inventory.json", new_inventory)
    save(out / "review.json", review)
    manifest = {
        **old,
        "created_utc": now(),
        "inventory_sha256": sha(out / "inventory.json"),
        "previous_freeze_sha256": sha(previous / "freeze.json"),
        "previous_revalidation_sha256": sha(previous / "final-review-local-cap/summary.json"),
        "review_sha256": sha(out / "review.json"),
        "schedule": schedule,
        "turns": sum(len(item["case_ids"]) for item in schedule),
        "python": sys.version.split()[0],
        "distributions": sorted(
            (d.metadata["Name"].lower(), d.version) for d in importlib.metadata.distributions()
        ),
        "rotation": "v5 retired for development; v6 rotates dates and catalog values.",
        "policy": "Fresh candidate with no prior PASS credit. Stop on daily quota or credentials.",
    }
    save(out / "freeze.json", manifest)
    print("Frozen", out, "turns", manifest["turns"], "sha256", sha(out / "freeze.json"))


if __name__ == "__main__":
    main()
