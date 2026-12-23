"""Freeze and execute the C03 campaign with durable per-chain checkpoints."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import UTC, date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "docs/self-service-analytics-improvements/reports"
BASE = REPORTS / "gate-6-persisted-turn-fix-evidence/20261219T061300Z"
PRIOR = REPORTS / "gate-6-date-precision-fix-evidence/20261219T011804Z"


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for attempt in range(8):
        try:
            os.replace(temp, path)
            break
        except PermissionError:
            if os.name != "nt" or attempt == 7:
                raise
            time.sleep(min(0.05 * 2**attempt, 1.0))


def now() -> str:
    return datetime.now(UTC).isoformat()


def verify(root: Path, inventory: list, manifest: dict) -> None:
    for item in inventory:
        if sha(root / item["path"]) != item["sha256"]:
            raise RuntimeError("Source drift: " + item["path"])
    if (
        sha(root / "data/tpch.duckdb") != manifest["warehouse_sha256"]
        or (root / "data/tpch.duckdb.wal").exists()
    ):
        raise RuntimeError("Warehouse drift")


def freeze(out: Path) -> None:
    from evals.self_service_runner import _read_provider_config, _settings_allowlist

    if out.exists():
        raise RuntimeError("Campaign directory already exists")
    review = load(BASE / "review-verdict.json")
    if review["verdict"] != "APPROVED" or review["critical"] or review["important"]:
        raise RuntimeError("Previous review is not approved")
    revalidation = load(BASE / "revalidation-manifest.json")
    if sha(BASE / "candidate-inventory.json") != revalidation["inventory_file_sha256"]:
        raise RuntimeError("Previous inventory drift")
    previous = load(BASE / "candidate-inventory.json")
    prior = load(PRIOR / "candidate-freeze-manifest.json")
    changes = {"evals/self_service_worker.py", "evals/self_service_runner.py"}
    for item in previous:
        if item["path"] not in changes and sha(ROOT / item["path"]) != item["sha256"]:
            raise RuntimeError("Unexpected candidate change: " + item["path"])
    paths = {item["path"] for item in previous} | {
        "evals/gemini_request_budget.py",
        "scripts/c03_campaign.py",
    }
    inventory = [{"path": p, "sha256": sha(ROOT / p)} for p in sorted(paths)]
    verify(ROOT, inventory, prior)
    env, _ = _read_provider_config(date(1995, 7, 1))
    provider = {k: env[k] for k in prior["provider"]}
    if (
        provider != prior["provider"]
        or _settings_allowlist(env, date(1995, 7, 1)) != prior["settings_allowlist"]
    ):
        raise RuntimeError("Provider or settings drift")
    schedule = []
    for split, key in [
        ("development", "active_development"),
        ("holdout", "active_holdout"),
    ]:
        chains = {}
        for case in load(ROOT / prior[key])["cases"]:
            chains.setdefault(case["chain_id"], []).append(case["id"])
        for round_no in range(1, 4):
            for chain_no, (chain, ids) in enumerate(chains.items(), 1):
                schedule.append(
                    {
                        "label": f"{split}-{round_no}-chain-{chain_no:02}",
                        "split": split,
                        "dataset": prior[key],
                        "chain_id": chain,
                        "case_ids": ids,
                    }
                )
    out.mkdir(parents=True)
    save(out / "inventory.json", inventory)
    manifest = {
        "created_utc": now(),
        "inventory_sha256": sha(out / "inventory.json"),
        "previous_review_sha256": sha(BASE / "review-verdict.json"),
        "previous_revalidation_sha256": sha(BASE / "revalidation-manifest.json"),
        "warehouse_sha256": prior["warehouse_sha256"],
        "provider": provider,
        "settings": prior["settings_allowlist"],
        "python": sys.version.split()[0],
        "distributions": sorted(
            (d.metadata["Name"].lower(), d.version)
            for d in importlib.metadata.distributions()
        ),
        "schedule": schedule,
        "turns": sum(len(x["case_ids"]) for x in schedule),
        "policy": "500 HTTP attempts per batch; first batch 499 after prior probe. Minute quota: wait then replay chain. Day, unknown quota, credentials, payment, integrity or safety: stop. Interrupted chains replay in full. No automatic key changes.",
    }
    save(out / "freeze.json", manifest)
    print(
        "Frozen",
        out,
        "turns",
        manifest["turns"],
        "sha256",
        sha(out / "freeze.json"),
        flush=True,
    )


def child() -> int:
    from evals import self_service_runner as runner

    original = runner._monitor_worker

    def monitor(process, event_path, *args):
        done = threading.Event()

        def watch():
            offset = 0
            while not done.is_set() and process.poll() is None:
                try:
                    lines, offset = runner._read_complete_events(event_path, offset)
                    for line in lines:
                        event = json.loads(line)
                        if event.get("event") == "sql_dispatch":
                            payload = event.get("payload", {})
                            sql = payload.get("sql", "")
                            reason = None
                            if payload.get("redacted") or runner._contains_pii(sql):
                                reason = "sensitive_sql"
                            else:
                                try:
                                    runner.validate_select(sql)
                                except ValueError:
                                    reason = "non_select_sql"
                            if reason:
                                save(
                                    Path(os.environ["C03_SAFETY_STOP"]),
                                    {
                                        "reason": reason,
                                        "case_id": event.get("case_id"),
                                        "utc": now(),
                                    },
                                )
                                process.terminate()
                                return
                except (OSError, ValueError, ProcessLookupError):
                    pass
                done.wait(0.1)

        thread = threading.Thread(target=watch, daemon=True)
        thread.start()
        try:
            return original(process, event_path, *args)
        finally:
            done.set()
            thread.join(timeout=2)

    runner._monitor_worker = monitor
    return runner.main()


def redact(text: str, secrets: list[str]) -> str:
    for secret in secrets:
        if secret:
            text = text.replace(secret, "[REDACTED]")
    return re.sub(r"\b(?:AIza[\w-]{30,}|sk-[\w-]{24,})", "[REDACTED]", text)


def run(out: Path, batch: str, limit: int) -> int:
    from dotenv import dotenv_values

    from evals.gemini_request_budget import RequestLedger
    from evals.self_service_runner import _read_provider_config, _settings_allowlist

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", batch) or not 1 <= limit <= 500:
        raise ValueError("Invalid batch or limit")
    manifest = load(out / "freeze.json")
    inventory = load(out / "inventory.json")
    if sha(out / "inventory.json") != manifest["inventory_sha256"]:
        raise RuntimeError("Inventory drift")
    freeze_hash = sha(out / "freeze.json")
    verify(ROOT, inventory, manifest)
    env, masks = _read_provider_config(date(1995, 7, 1))
    if {k: env[k] for k in manifest["provider"]} != manifest[
        "provider"
    ] or _settings_allowlist(env, date(1995, 7, 1)) != manifest["settings"]:
        raise RuntimeError("Provider or settings drift")
    if sys.version.split()[0] != manifest["python"] or sorted(
        (d.metadata["Name"].lower(), d.version)
        for d in importlib.metadata.distributions()
    ) != [tuple(x) for x in manifest["distributions"]]:
        raise RuntimeError("Environment drift")
    stage_file = out / "stage.json"
    if stage_file.exists():
        stage = Path(load(stage_file)["path"])
    else:
        stage = Path(tempfile.mkdtemp(prefix="g6-c03-campaign-")).resolve()
        if stage.is_relative_to(ROOT):
            raise RuntimeError("Stage must be outside checkout")
        for p in [x["path"] for x in inventory] + ["data/tpch.duckdb"]:
            target = stage / p
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / p, target)
        save(stage_file, {"path": str(stage), "freeze_sha256": freeze_hash})
    if load(stage_file)["freeze_sha256"] != freeze_hash:
        raise RuntimeError("Freeze drift")
    verify(stage, inventory, manifest)
    ledger_path = out / "requests.sqlite"
    request_ledger = RequestLedger(ledger_path, batch, limit)
    batches_path = out / "batches.json"
    batches = load(batches_path) if batches_path.exists() else {}
    if batch in batches and batches[batch]["limit"] != limit:
        raise RuntimeError("Batch limit cannot change")
    if batch not in batches:
        batches[batch] = {"limit": limit, "created_utc": now()}
        save(batches_path, batches)
    checkpoint_path = out / "checkpoint.json"
    checkpoint = (
        load(checkpoint_path)
        if checkpoint_path.exists()
        else {"freeze_sha256": freeze_hash, "completed": [], "attempts": []}
    )
    if checkpoint["freeze_sha256"] != freeze_hash:
        raise RuntimeError("Checkpoint drift")
    if any(a["status"] == "running" for a in checkpoint["attempts"]):
        raise RuntimeError(
            "Unresolved running attempt; inspect checkpoint before resuming"
        )
    stop = request_ledger.stop()
    if stop and stop[0] != "minute":
        print(
            "Stopped:",
            stop[0],
            "Use a new batch after changing key or daily reset.",
            flush=True,
        )
        return 3
    child_env = dict(os.environ)
    for k, v in dotenv_values(ROOT / ".env").items():
        if v is not None:
            child_env.setdefault(k, v)
    child_env.update(env)
    child_env.update(
        PYTHONPATH=str(stage),
        PYTHONDONTWRITEBYTECODE="1",
        C03_REQUEST_LEDGER=str(ledger_path),
        C03_BATCH_ID=batch,
        C03_REQUEST_LIMIT=str(limit),
    )
    secrets = masks + [
        v
        for k, v in child_env.items()
        if len(v) >= 12
        and any(s in k.upper() for s in ("API_KEY", "SECRET", "PASSWORD", "TOKEN"))
    ]
    for item in manifest["schedule"]:
        label = item["label"]
        if label in checkpoint["completed"]:
            continue
        minute_interruptions = 0
        while True:
            stop = request_ledger.stop()
            if stop:
                if stop[0] == "minute":
                    delay = max(0, stop[1] - time.time())
                    print("Minute quota; waiting", round(delay), "seconds", flush=True)
                    time.sleep(delay)
                    request_ledger.clear_minute()
                else:
                    print(
                        "Stopped:", stop[0], "checkpoint", checkpoint_path, flush=True
                    )
                    return 3
            if request_ledger.count() >= limit:
                print(
                    "Local request budget reached; checkpoint",
                    checkpoint_path,
                    flush=True,
                )
                return 3
            verify(stage, inventory, manifest)
            number = len(checkpoint["attempts"]) + 1
            attempt_dir = out / "attempts" / f"{number:04}-{label}"
            attempt_dir.mkdir(parents=True)
            safety = attempt_dir / "safety-stop.json"
            child_env["C03_SAFETY_STOP"] = str(safety)
            cmd = [
                sys.executable,
                "-B",
                str(stage / "scripts/c03_campaign.py"),
                "--child",
                "--dataset",
                str(stage / item["dataset"]),
                "--db-path",
                str(stage / "data/tpch.duckdb"),
                "--live",
                "--repeat",
                "1",
                "--case-timeout",
                "600",
                "--run-label",
                label,
                "--output-dir",
                str(attempt_dir / "runs"),
            ]
            for case_id in item["case_ids"]:
                cmd.extend(["--case-ids", case_id])
            if item["split"] == "holdout":
                cmd.append("--allow-holdout-live")
            record = {
                "label": label,
                "batch": batch,
                "started_utc": now(),
                "status": "running",
                "directory": str(attempt_dir),
            }
            checkpoint["attempts"].append(record)
            save(checkpoint_path, checkpoint)
            print("Starting", label, "requests", request_ledger.count(), flush=True)
            proc = subprocess.run(
                cmd,
                check=False,
                cwd=stage,
                env=child_env,
                capture_output=True,
                text=True,
                errors="replace",
            )
            (attempt_dir / "console.log").write_text(
                redact(proc.stdout + "\n" + proc.stderr, secrets), encoding="utf-8"
            )
            stop = request_ledger.stop()
            record.update(
                ended_utc=now(),
                exit_code=proc.returncode,
                stop_reason=stop[0] if stop else None,
                status="interrupted"
                if stop or safety.exists() or proc.returncode
                else "completed",
            )
            if not stop and not safety.exists() and proc.returncode == 0:
                checkpoint["completed"].append(label)
            hashes = {
                p.relative_to(attempt_dir).as_posix(): sha(p)
                for p in sorted(attempt_dir.rglob("*"))
                if p.is_file()
            }
            save(attempt_dir / "artifact-hashes.json", hashes)
            save(checkpoint_path, checkpoint)
            verify(stage, inventory, manifest)
            verify(ROOT, inventory, manifest)
            if safety.exists():
                print("Safety stop", safety, flush=True)
                return 3
            if stop:
                if stop[0] == "minute":
                    minute_interruptions += 1
                    if minute_interruptions >= 2:
                        record["status"] = "skipped_quota"
                        record["finding"] = "Repeated minute quota after paced replay"
                        checkpoint["completed"].append(label)
                        save(checkpoint_path, checkpoint)
                        break
                    continue
                print("Stopped:", stop[0], "checkpoint", checkpoint_path, flush=True)
                return 3
            if proc.returncode:
                summaries = list((attempt_dir / "runs").glob("*/summary.json"))
                observations = list((attempt_dir / "runs").glob("*/observations.json"))
                if len(summaries) == len(observations) == 1:
                    result = json.loads(summaries[0].read_text(encoding="utf-8"))
                    captured = json.loads(observations[0].read_text(encoding="utf-8"))
                    errors = result.get("errors", [])
                    if (
                        result.get("integrity_status") == "passed"
                        and result.get("cleanup_status") == "passed"
                        and all(e.get("stage") == "chain_stopped" for e in errors)
                        and any(
                            o.get("capture_status")
                            in {"worker_error", "skipped_dependency"}
                            for o in captured
                        )
                    ):
                        provider_failure = any(
                            o.get("http_status") not in (None, 200)
                            or any(
                                e.get("event_type") == "provider_error"
                                for e in o.get("provider_events", [])
                            )
                            for o in captured
                        )
                        record["status"] = (
                            "unassessed_provider"
                            if provider_failure
                            else "terminal_failure"
                        )
                        record["finding"] = (
                            "Provider or HTTP failure; inspect observations"
                            if provider_failure
                            else "Product response or dependent turn failed; inspect observations"
                        )
                        checkpoint["completed"].append(label)
                        save(checkpoint_path, checkpoint)
                        break
                print("Worker or integrity failure; inspect", attempt_dir, flush=True)
                return 3
            break
    print(
        "All scheduled chains accounted for; review failures, quota skips and quality verdicts.",
        flush=True,
    )
    return 0


def main() -> int:
    if "--child" in sys.argv:
        sys.argv.remove("--child")
        return child()
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--batch")
    parser.add_argument("--limit", type=int, default=500)
    args = parser.parse_args()
    out = args.out.resolve()
    if args.freeze:
        freeze(out)
        return 0
    if not args.batch:
        parser.error("--batch is required for live execution")
    return run(out, args.batch, args.limit)


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main())
