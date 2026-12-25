"""Isolated, authenticated evaluator for self-service analytics Gate 0."""

from __future__ import annotations

import argparse
import asyncio
import copy
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from contextlib import suppress
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from typing import Any

import duckdb
import sqlglot
from sqlglot import exp

from evals.self_service_contracts import (  # noqa: F401 - compatibility re-exports
    EXPECTED_ROW_COUNTS,
    REVIEW_DIMENSIONS,
    ColumnAlias,
    DerivedRatio,
    EvalCase,
    EvalDataset,
    EvalInputError,
    OracleColumn,
    OracleQuery,
    _column_alias_entries,
    _oracle_alias_index,
    _validate_oracle_column_metadata,
    load_dataset,
    selected_cases,
    validate_dataset,
    validate_select,
)
from evals.self_service_expression_projection import project_equivalent_candidate
from evals.self_service_oracle import (  # noqa: F401 - compatibility re-exports
    UNIT_LABELS,
    _convert_decimal_unit,
    _exact_rank_value,
    _map_column_names,
    _normalize,
    _normalize_unit_label,
    _oracle_rows,
    _parse_decimal_with_unit,
    _raw_column_value,
    _resolve_decimal_comparisons,
    _typed_decimal,
    compare_rows,
)
from evals.self_service_period_projection import project_period_candidate
from evals.self_service_worker import (  # noqa: F401 - compatibility re-exports
    HOST_ENV,
    PII_COLUMNS,
    SECRET_VALUE,
    SENSITIVE_KEY,
    EnvironmentError,
    _await_request,
    _contains_pii,
    _provider_event_type,
    _require_success_status,
    _response_sql_provenance,
    _safe_text,
    _validate_worker_storage,
    _worker_env,
    _worker_run,
    json_value,
    sanitize,
    sha256_file,
)
from evals.sql_equivalence import prove_equivalence

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "outputs" / "self-service-analytics" / "gate-0"
WAREHOUSE_TABLES = tuple(EXPECTED_ROW_COUNTS)
SCORER_VERSION = "g6-c02-v1"
SCORER_SCHEMA_VERSION = 2








def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{secrets.token_hex(4)}.tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    _retry_windows_io(lambda: os.replace(temporary, path))


def _retry_windows_io(operation: Any) -> None:
    """Retry transient Windows sharing violations during evidence writes and cleanup."""
    for attempt in range(8):
        try:
            operation()
            return
        except PermissionError:
            if os.name != "nt" or attempt == 7:
                raise
            time.sleep(min(0.05 * 2**attempt, 1.0))


def _source_snapshot(dataset: EvalDataset, source: Path) -> tuple[str, dict[str, int]]:
    if not source.is_file():
        raise EnvironmentError("Warehouse source file does not exist")
    source_hash = sha256_file(source)
    if source_hash != dataset.expected_source_sha256:
        raise EnvironmentError(
            "Warehouse SHA-256 differs from the dataset golden source; "
            "do not run until the source and oracle are reconciled"
        )
    row_counts: dict[str, int] = {}
    with TemporaryDirectory(prefix="querypilot-gate0-oracle-") as temporary:
        copied = Path(temporary) / "warehouse.duckdb"
        shutil.copyfile(source, copied)
        if sha256_file(copied) != source_hash:
            raise EnvironmentError("Copied warehouse checksum differs from source")
        with duckdb.connect(
            str(copied),
            read_only=True,
            config={
                "enable_external_access": "false",
                "autoinstall_known_extensions": "false",
                "autoload_known_extensions": "false",
            },
        ) as connection:
            tables = {
                row[0].lower()
                for row in connection.execute(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema='main'"
                ).fetchall()
            }
            if set(WAREHOUSE_TABLES) - tables:
                raise EnvironmentError("Golden warehouse is missing TPC-H tables")
            for table in WAREHOUSE_TABLES:
                row_counts[table] = connection.execute(
                    f"SELECT COUNT(*) FROM {table}"
                ).fetchone()[0]
    if row_counts != dataset.row_counts:
        raise EnvironmentError("Warehouse row counts differ from the dataset golden")
    return source_hash, row_counts


def _normalize_column_aliases(column: OracleColumn) -> list[dict[str, Any]]:
    entries = [
        {
            "name": alias_name,
            "unit": alias_spec.unit if alias_spec else None,
            "scale": alias_spec.scale if alias_spec else None,
        }
        for alias_name, alias_spec in _column_alias_entries(column)[1:]
    ]
    entries.sort(
        key=lambda item: (
            item["name"],
            item["unit"] or "",
            -1 if item["scale"] is None else item["scale"],
        )
    )
    return entries


def _oracle_execution_spec(oracle: OracleQuery) -> dict[str, Any]:
    return {
        "sql": oracle.sql,
        "date_role": oracle.date_role,
        "columns": [
            {
                "name": column.name,
                "type": column.type,
                "scale": column.scale,
                "unit": column.unit,
                "display_unit": column.display_unit,
                "display_scale": column.display_scale,
                "aliases": _normalize_column_aliases(column),
                "typed_aliases": sorted(
                    [
                        {
                            "name": alias.name.lower(),
                            "unit": alias.unit,
                            "scale": alias.scale,
                        }
                        for alias in column.aliases
                        if isinstance(alias, ColumnAlias)
                        and (alias.unit is not None or alias.scale is not None)
                    ],
                    key=lambda item: item["name"],
                ),
            }
            for column in oracle.columns
        ],
        "comparison": oracle.comparison,
        "key_columns": list(oracle.key_columns),
        "rank_by": oracle.rank_by,
        "rank_direction": oracle.rank_direction,
        "rank_limit": oracle.rank_limit,
        "max_rows": oracle.max_rows,
        "max_result_rows": oracle.max_result_rows,
        "derived_ratios": [
            ratio.model_dump(mode="json") for ratio in oracle.derived_ratios
        ],
    }


def _oracle_spec_sha256(spec: dict[str, Any]) -> str:
    canonical = json.dumps(
        spec, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _run_oracles(
    dataset: EvalDataset, cases: list[EvalCase], source: Path
) -> tuple[dict[str, int], list[dict[str, Any]], str]:
    source_hash, row_counts = _source_snapshot(dataset, source)
    oracle_results: list[dict[str, Any]] = []
    with TemporaryDirectory(prefix="querypilot-gate0-results-") as temporary:
        copied = Path(temporary) / "warehouse.duckdb"
        shutil.copyfile(source, copied)
        with duckdb.connect(
            str(copied),
            read_only=True,
            config={"enable_external_access": "false"},
        ) as connection:
            for case in cases:
                for oracle in case.oracle_queries:
                    started = time.perf_counter()
                    rows = _oracle_rows(connection, oracle)
                    if oracle.rank_limit and oracle.rank_by:
                        descending = oracle.rank_direction == "desc"
                        rows.sort(
                            key=lambda row: (
                                _exact_rank_value(row, oracle).copy_negate()
                                if descending
                                else _exact_rank_value(row, oracle),
                                *(row[name] for name in oracle.key_columns),
                            )
                        )
                        rows = rows[: oracle.rank_limit]
                    spec = _oracle_execution_spec(oracle)
                    oracle_results.append(
                        {
                            "case_id": case.id,
                            "oracle_id": oracle.id,
                            "sql": oracle.sql,
                            "date_role": oracle.date_role,
                            "assumption": oracle.assumption,
                            "columns": [
                                column.model_dump(mode="json")
                                for column in oracle.columns
                            ],
                            "oracle_spec": spec,
                            "oracle_spec_sha256": _oracle_spec_sha256(spec),
                            "rows": json_value(rows),
                            "row_count": len(rows),
                            "duration_ms": round(
                                (time.perf_counter() - started) * 1000, 2
                            ),
                        }
                    )
    if sha256_file(source) != source_hash:
        raise EnvironmentError("Warehouse source changed during oracle evaluation")
    return row_counts, oracle_results, source_hash


def _versions() -> dict[str, str]:
    return {
        "python": sys.version.split()[0],
        "duckdb": duckdb.__version__,
        "sqlglot": sqlglot.__version__,
    }


def _code_fingerprint() -> tuple[str, bool]:
    digest = hashlib.sha256()
    source_files: list[Path] = []
    for folder in (ROOT / "src", ROOT / "evals", ROOT / "scripts"):
        source_files.extend(
            path
            for path in folder.rglob("*.py")
            if "__pycache__" not in path.parts and ".pytest_cache" not in path.parts
        )
    for path in sorted(source_files):
        digest.update(path.relative_to(ROOT).as_posix().encode())
        digest.update(path.read_bytes())
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return digest.hexdigest(), bool(status.stdout.strip())


def _manifest(
    run_id: str,
    run_label: str | None,
    dataset_path: Path,
    dataset: EvalDataset,
    source: Path,
    source_hash: str,
    provider: dict[str, str] | None,
    timeouts: dict[str, int],
    settings_allowlist: dict[str, Any],
) -> dict[str, Any]:
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    code_hash, dirty = _code_fingerprint()
    return {
        "schema_version": SCORER_SCHEMA_VERSION,
        "scorer_version": SCORER_VERSION,
        "scorer_sha256": sha256_file(Path(__file__).resolve()),
        "run_id": run_id,
        "run_label": run_label,
        "created_at": datetime.now(UTC).isoformat(),
        "git_commit": commit or None,
        "app_code_dirty": dirty,
        "app_source_sha256": code_hash,
        "dataset": dataset_path.name,
        "dataset_schema_version": dataset.schema_version,
        "dataset_sha256": sha256_file(dataset_path),
        "split": dataset.split,
        "warehouse_name": source.name,
        "warehouse_sha256": source_hash,
        "row_counts": dataset.row_counts,
        "runtime": _versions(),
        "platform": sys.platform,
        "provider": provider or {"mode": "offline"},
        "timeouts_seconds": timeouts,
        "settings_allowlist": settings_allowlist,
        "settings_enforcement": {
            "application_settings": "Passed to the worker and enforced by app configuration where consumed.",
            "max_retries": "Application setting, clamped to the task executor hard maximum of three retries.",
            "runner_watchdogs": "startup, case, and shutdown_grace values are enforced by the parent process.",
            "not_observed": [
                "No claim is made that every application setting has a runtime enforcement hook.",
                "Settings outside settings_allowlist are not included in this manifest.",
            ],
        },
    }


def _new_run_dir(base: Path) -> tuple[str, Path]:
    run_id = f"{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(4)}"
    run_dir = base.resolve() / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    return run_id, run_dir


def _initial_review(cases: list[EvalCase]) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "rubric_dimensions": list(REVIEW_DIMENSIONS),
        "threshold": {"answer_partial_min_score": 8, "dimension_min_score": 1},
        "reviewer": None,
        "cases": [
            {
                "case_id": case.id,
                "scores": None,
                "quality_status": "pending_review",
                "notes": [],
            }
            for case in cases
        ],
    }


def _initial_observations(cases: list[EvalCase]) -> list[dict[str, Any]]:
    return [
        {
            "case_id": case.id,
            "chain_id": case.chain_id,
            "sequence": case.sequence,
            "depends_on": case.depends_on,
            "persona": case.persona,
            "question": case.question,
            "expected_behavior": case.expected_behavior,
            "capture_status": "not_started",
            "quality_status": "pending_review",
            "sql_attempts": [],
            "cost_probes": [],
            "approvals": [],
        }
        for case in cases
    ]


def _write_run_state(
    run_dir: Path,
    manifest: dict[str, Any],
    observations: list[dict[str, Any]],
    review: dict[str, Any],
    summary: dict[str, Any],
) -> None:
    _atomic_json(run_dir / "manifest.json", manifest)
    _atomic_json(run_dir / "observations.json", observations)
    _atomic_json(run_dir / "review.json", review)
    _atomic_json(run_dir / "summary.json", summary)








def _read_provider_config(
    dataset_reference_date: date | None = None,
) -> tuple[dict[str, str], list[str]]:
    from dotenv import dotenv_values

    values = {key.upper(): value for key, value in dotenv_values(ROOT / ".env").items()}
    values.update({key.upper(): value for key, value in os.environ.items()})
    provider = str(values.get("LLM_PROVIDER") or "openai").lower()
    key_name = {
        "openai": "OPENAI_API_KEY",
        "gemini": "GEMINI_API_KEY",
        "deepseek": "DEEPSEEK_API_KEY",
        "mistral": "MISTRAL_API_KEY",
    }.get(provider)
    if key_name is None:
        raise EnvironmentError(f"Unsupported configured provider: {provider}")
    credential = values.get(key_name)
    if provider == "gemini" and not credential:
        credential = values.get("GOOGLE_API_KEY")
    if not credential:
        raise EnvironmentError(f"Missing credential for configured provider {provider}")
    defaults = {
        "openai": ("gpt-4o", "gpt-4o-mini"),
        "gemini": ("gemini-1.5-pro", "gemini-1.5-flash"),
        "deepseek": ("deepseek-reasoner", "deepseek-chat"),
        "mistral": ("mistral-large-latest", "mistral-small-latest"),
    }
    tier1, tier2 = defaults[provider]
    tier1 = (
        values.get("TIER1_MODEL")
        or values.get(f"{provider.upper()}_TIER1_MODEL")
        or tier1
    )
    tier2 = (
        values.get("TIER2_MODEL")
        or values.get(f"{provider.upper()}_TIER2_MODEL")
        or tier2
    )
    ref_date_value = str(
        values.get("ANALYTICS_REFERENCE_DATE")
        or (
            dataset_reference_date.isoformat()
            if dataset_reference_date is not None
            else ""
        )
    ).strip()
    tz_value = str(values.get("ANALYTICS_TIMEZONE") or "UTC").strip() or "UTC"
    env = {
        "ANALYTICS_TIMEZONE": tz_value,
        "LLM_PROVIDER": provider,
        key_name: str(credential),
        "TIER1_MODEL": str(tier1),
        "TIER2_MODEL": str(tier2),
        "MAX_ANALYSIS_TASKS": str(values.get("MAX_ANALYSIS_TASKS") or 3),
        "MAX_ANALYSIS_QUERIES": str(values.get("MAX_ANALYSIS_QUERIES") or 5),
        "MAX_ANALYSIS_RUNTIME_SECONDS": str(
            values.get("MAX_ANALYSIS_RUNTIME_SECONDS") or 120
        ),
        "MAX_RETRIES": str(values.get("MAX_RETRIES") or 3),
        "MAX_BYTES_SCANNED": str(values.get("MAX_BYTES_SCANNED") or 1073741824),
        "QUERY_TIMEOUT_SECONDS": str(values.get("QUERY_TIMEOUT_SECONDS") or 30),
        "DEFAULT_ROW_LIMIT": str(values.get("DEFAULT_ROW_LIMIT") or 1000),
        "SUPERVISOR_TOOL_CALL_LIMIT": str(
            values.get("SUPERVISOR_TOOL_CALL_LIMIT") or 20
        ),
        "SUPERVISOR_TOOL_CALL_THREAD_LIMIT": str(
            values.get("SUPERVISOR_TOOL_CALL_THREAD_LIMIT") or 100
        ),
        "SUPERVISOR_MODEL_CALL_LIMIT": str(
            values.get("SUPERVISOR_MODEL_CALL_LIMIT") or 20
        ),
        "SUPERVISOR_MODEL_CALL_THREAD_LIMIT": str(
            values.get("SUPERVISOR_MODEL_CALL_THREAD_LIMIT") or 100
        ),
        "ENABLE_DEMO_AUTH": "false",
        "LANGCHAIN_TRACING_V2": "false",
        "LANGSMITH_TRACING": "false",
    }
    if ref_date_value:
        env["ANALYTICS_REFERENCE_DATE"] = ref_date_value
    if (
        provider == "gemini"
        and key_name == "GEMINI_API_KEY"
        and values.get("GOOGLE_API_KEY")
    ):
        env["GOOGLE_API_KEY"] = str(values["GOOGLE_API_KEY"])
    if provider == "deepseek":
        env["DEEPSEEK_BASE_URL"] = str(
            values.get("DEEPSEEK_BASE_URL") or "https://api.deepseek.com/v1"
        )
    return env, [str(credential), str(values.get("GOOGLE_API_KEY") or "")]


def _settings_allowlist(
    provider_env: dict[str, str], dataset_reference_date: date | None = None
) -> dict[str, Any]:
    integer_settings = {
        "max_analysis_tasks": "MAX_ANALYSIS_TASKS",
        "max_analysis_queries": "MAX_ANALYSIS_QUERIES",
        "max_analysis_runtime_seconds": "MAX_ANALYSIS_RUNTIME_SECONDS",
        "max_retries": "MAX_RETRIES",
        "max_bytes_scanned": "MAX_BYTES_SCANNED",
        "query_timeout_seconds": "QUERY_TIMEOUT_SECONDS",
        "default_row_limit": "DEFAULT_ROW_LIMIT",
        "supervisor_tool_call_limit": "SUPERVISOR_TOOL_CALL_LIMIT",
        "supervisor_tool_call_thread_limit": "SUPERVISOR_TOOL_CALL_THREAD_LIMIT",
        "supervisor_model_call_limit": "SUPERVISOR_MODEL_CALL_LIMIT",
        "supervisor_model_call_thread_limit": "SUPERVISOR_MODEL_CALL_THREAD_LIMIT",
    }
    defaults = {
        "MAX_ANALYSIS_TASKS": 3,
        "MAX_ANALYSIS_QUERIES": 5,
        "MAX_ANALYSIS_RUNTIME_SECONDS": 120,
        "MAX_RETRIES": 3,
        "MAX_BYTES_SCANNED": 1073741824,
        "QUERY_TIMEOUT_SECONDS": 30,
        "DEFAULT_ROW_LIMIT": 1000,
        "SUPERVISOR_TOOL_CALL_LIMIT": 20,
        "SUPERVISOR_TOOL_CALL_THREAD_LIMIT": 100,
        "SUPERVISOR_MODEL_CALL_LIMIT": 20,
        "SUPERVISOR_MODEL_CALL_THREAD_LIMIT": 100,
    }
    result: dict[str, Any] = {
        name: int(provider_env.get(env_name, defaults[env_name]))
        for name, env_name in integer_settings.items()
    }
    default_ref_date = (
        dataset_reference_date.isoformat()
        if dataset_reference_date is not None
        else None
    )
    result.update(
        {
            "analytics_reference_date": provider_env.get("ANALYTICS_REFERENCE_DATE")
            or default_ref_date,
            "analytics_timezone": provider_env.get("ANALYTICS_TIMEZONE")
            or os.environ.get("ANALYTICS_TIMEZONE")
            or "UTC",
            "api_role": "Analyst",
            "demo_auth": provider_env.get("ENABLE_DEMO_AUTH", "false").lower()
            == "true",
            "langchain_tracing": provider_env.get(
                "LANGCHAIN_TRACING_V2", "false"
            ).lower()
            == "true",
        }
    )
    return result




def _case_observation(
    observations: list[dict[str, Any]], case_id: str
) -> dict[str, Any]:
    return next(item for item in observations if item["case_id"] == case_id)


def _event_apply(
    event: dict[str, Any],
    observations: list[dict[str, Any]],
    secrets_to_mask: list[str],
) -> None:
    case_id = event.get("case_id")
    if event.get("event") == "case_result" and case_id:
        item = _case_observation(observations, case_id)
        item.update(sanitize(event["observation"], secrets_to_mask))
        for probe in item.get("cost_probes", []):
            matches = [
                attempt
                for attempt in item.get("sql_attempts", [])
                if attempt.get("event_type") == "sql_dispatch"
                and attempt.get("sql_sha256") == probe.get("sql_sha256")
            ]
            probe["linked_attempt_id"] = (
                matches[0].get("attempt_id") if len(matches) == 1 else None
            )
            probe["linkage_source"] = (
                "sql_sha256" if len(matches) == 1 else "ambiguous_or_unmatched"
            )
        return
    if event.get("event") == "query_provenance" and case_id:
        item = _case_observation(observations, case_id)
        attempt_id = event["payload"].get("attempt_id")
        attempt = next(
            (
                value
                for value in item.get("sql_attempts", [])
                if value.get("event_type") == "sql_dispatch"
                and value.get("attempt_id") == attempt_id
            ),
            None,
        )
        if attempt is not None:
            attempt.update(sanitize(event["payload"], secrets_to_mask))
        return
    if not case_id or event.get("event") not in {
        "sql_dispatch",
        "sql_result",
        "cost_probe",
        "provider_event",
        "query_provenance",
    }:
        return
    item = _case_observation(observations, case_id)
    payload = sanitize(event["payload"], secrets_to_mask)
    payload.setdefault("event_type", event["event"])
    payload["event_record_type"] = event["event"]
    if event["event"] == "cost_probe":
        item["cost_probes"].append(payload)
    elif event["event"] == "provider_event":
        item.setdefault("provider_events", []).append(payload)
    else:
        item["sql_attempts"].append(payload)




def _read_complete_events(path: Path, offset: int) -> tuple[list[str], int]:
    if not path.exists():
        return [], offset
    with path.open("rb") as stream:
        stream.seek(offset)
        chunk = stream.read()
    last_newline = chunk.rfind(b"\n")
    if last_newline < 0:
        return [], offset
    complete = chunk[: last_newline + 1]
    lines = complete.decode("utf-8").splitlines()
    return lines, offset + len(complete)


def _monitor_worker(
    process: subprocess.Popen[bytes],
    event_path: Path,
    case_timeout: int,
    startup_timeout: int,
    shutdown_timeout: int,
    observations: list[dict[str, Any]],
    secrets_to_mask: list[str],
    run_dir: Path,
    manifest: dict[str, Any],
    review: dict[str, Any],
    summary: dict[str, Any],
) -> tuple[int, str | None]:
    deadline = time.monotonic() + startup_timeout
    active_case: str | None = None
    offset = 0
    timed_out: str | None = None
    while True:
        lines, offset = _read_complete_events(event_path, offset)
        for line in lines:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("event") == "case_started":
                active_case = event.get("case_id")
                deadline = time.monotonic() + case_timeout
                _case_observation(observations, active_case)["capture_status"] = (
                    "running"
                )
            elif event.get("event") == "case_result":
                _event_apply(event, observations, secrets_to_mask)
                active_case = None
                deadline = time.monotonic() + shutdown_timeout
            else:
                _event_apply(event, observations, secrets_to_mask)
            _write_run_state(run_dir, manifest, observations, review, summary)
        if process.poll() is not None:
            lines, offset = _read_complete_events(event_path, offset)
            for line in lines:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if event.get("event") == "case_result":
                    _event_apply(event, observations, secrets_to_mask)
                    active_case = None
                else:
                    _event_apply(event, observations, secrets_to_mask)
                _write_run_state(run_dir, manifest, observations, review, summary)
            break
        if time.monotonic() > deadline:
            timed_out = active_case or "worker_startup_or_shutdown"
            process.terminate()
            try:
                process.wait(timeout=shutdown_timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            break
        time.sleep(0.2)
    return process.wait(), timed_out


def _protected_storage_snapshot(excluded_run_dir: Path) -> dict[str, Any]:
    excluded = excluded_run_dir.resolve()
    digest = hashlib.sha256()
    entry_count = 0
    for label in ("data", "outputs"):
        base = ROOT / label
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            resolved = path.resolve()
            if resolved == excluded or resolved.is_relative_to(excluded):
                continue
            relative = f"{label}/{path.relative_to(base).as_posix()}"
            digest.update(relative.encode("utf-8"))
            digest.update(b"\0")
            if path.is_dir():
                digest.update(b"directory\0")
            elif path.is_file():
                digest.update(b"file\0")
                digest.update(bytes.fromhex(sha256_file(path)))
            else:
                digest.update(b"other\0")
            entry_count += 1
    return {"sha256": digest.hexdigest(), "entries": entry_count}


def _path_tree_snapshot(root: Path) -> dict[str, str]:
    snapshot: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        snapshot[relative] = (
            "directory"
            if path.is_dir()
            else sha256_file(path)
            if path.is_file()
            else "other"
        )
    return snapshot












def _run_worker_chain(
    dataset_path: Path,
    chain: list[EvalCase],
    source: Path,
    run_dir: Path,
    startup_timeout: int,
    case_timeout: int,
    shutdown_timeout: int,
    provider_env: dict[str, str],
    secrets_to_mask: list[str],
    manifest: dict[str, Any],
    observations: list[dict[str, Any]],
    review: dict[str, Any],
    summary: dict[str, Any],
) -> tuple[int, str | None, bool, bool]:
    prefix = "querypilot-gate0-worker-"
    work = Path(mkdtemp(prefix=prefix)).resolve()
    temp_root = Path(__import__("tempfile").gettempdir()).resolve()
    process: subprocess.Popen[bytes] | None = None
    event_path = run_dir / "events.jsonl"
    code = 1
    timed_out: str | None = None
    intact = False
    cleaned = False
    try:
        if (
            not work.is_relative_to(temp_root)
            or work.is_relative_to(ROOT)
            or not work.name.startswith(prefix)
        ):
            raise EnvironmentError(
                "Worker temporary root is outside the approved temp directory"
            )
        shutil.copyfile(source, work / "tpch.duckdb")
        if sha256_file(work / "tpch.duckdb") != manifest["warehouse_sha256"]:
            raise EnvironmentError("Worker warehouse copy checksum mismatch")
        inherited = work / "inherited"
        canaries = [
            inherited / "app.db",
            inherited / "checkpoints.sqlite",
            inherited / "pending.sqlite",
            inherited / "tpch.duckdb",
            inherited / "trace" / "canary.txt",
            inherited / "data" / "logs" / "audit.jsonl",
        ]
        for canary in canaries:
            canary.parent.mkdir(parents=True, exist_ok=True)
            canary.write_bytes(b"gate0-storage-canary")
        canary_snapshot = _path_tree_snapshot(inherited)
        env_trap = work / ".env"
        (work / ".env").write_text(
            "\n".join(
                [
                    f"DATABASE_URL=sqlite+aiosqlite:///{(inherited / 'app.db').as_posix()}",
                    f"CHECKPOINTS_DB_PATH={inherited / 'checkpoints.sqlite'}",
                    f"PENDING_APPROVALS_DB_PATH={inherited / 'pending.sqlite'}",
                    f"DUCKDB_PATH={inherited / 'tpch.duckdb'}",
                    f"TRACE_OUTPUT_DIR={inherited / 'trace'}",
                    f"AUDIT_LOG_PATH={inherited / 'data' / 'logs' / 'audit.jsonl'}",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        env_trap_hash = sha256_file(env_trap)
        env = _worker_env(work, provider_env)
        env.update(
            {
                "DATABASE_URL": f"sqlite+aiosqlite:///{(work / 'app.db').as_posix()}",
                "CHECKPOINTS_DB_PATH": str(work / "checkpoints.sqlite"),
                "PENDING_APPROVALS_DB_PATH": str(work / "pending.sqlite"),
                "DUCKDB_PATH": str(work / "tpch.duckdb"),
                "TRACE_OUTPUT_DIR": str(work / "trace"),
            }
        )
        command = [
            sys.executable,
            "-B",
            str(Path(__file__).resolve()),
            "--worker",
            "--live",
            "--dataset",
            str(dataset_path.resolve()),
            "--db-path",
            str(work / "tpch.duckdb"),
            "--case-ids",
            ",".join(case.id for case in chain),
            "--worker-root",
            str(work),
            "--events",
            str(event_path),
            "--startup-timeout",
            str(startup_timeout),
            "--case-timeout",
            str(case_timeout),
            "--shutdown-timeout",
            str(shutdown_timeout),
        ]
        process = subprocess.Popen(
            command,
            cwd=work,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        code, timed_out = _monitor_worker(
            process,
            event_path,
            case_timeout,
            startup_timeout,
            shutdown_timeout,
            observations,
            secrets_to_mask,
            run_dir,
            manifest,
            review,
            summary,
        )
        intact = (
            _path_tree_snapshot(inherited) == canary_snapshot
            and sha256_file(env_trap) == env_trap_hash
        )
    except Exception as exc:  # noqa: BLE001 - always stop a live worker on harness failures.
        summary["errors"].append(
            {
                "stage": "worker_monitor_or_setup",
                "chain_id": chain[0].chain_id,
                "error_class": type(exc).__name__,
                "message": _safe_text(str(exc), secrets_to_mask),
            }
        )
    finally:
        if process is not None and process.poll() is None:
            with suppress(OSError):
                process.terminate()
            try:
                process.wait(timeout=shutdown_timeout)
            except subprocess.TimeoutExpired:
                with suppress(OSError):
                    process.kill()
                with suppress(subprocess.TimeoutExpired):
                    process.wait(timeout=shutdown_timeout)
        stopped = process is None or process.poll() is not None
        if stopped:
            try:
                if not os.environ.get("C03_REQUEST_LEDGER"):
                    event_path.unlink(missing_ok=True)
                _retry_windows_io(lambda: shutil.rmtree(work))
                cleaned = not work.exists()
            except OSError as exc:
                summary["errors"].append(
                    {
                        "stage": "worker_cleanup",
                        "chain_id": chain[0].chain_id,
                        "error_class": type(exc).__name__,
                        "message": _safe_text(str(exc), secrets_to_mask),
                    }
                )
        else:
            summary["errors"].append(
                {
                    "stage": "worker_cleanup",
                    "chain_id": chain[0].chain_id,
                    "error_class": "ProcessStillRunning",
                    "temporary_root_retained": True,
                }
            )
        if (
            not cleaned
            and stopped
            and not any(
                error.get("stage") == "worker_cleanup"
                and error.get("chain_id") == chain[0].chain_id
                for error in summary["errors"]
            )
        ):
            summary["errors"].append(
                {
                    "stage": "worker_cleanup",
                    "chain_id": chain[0].chain_id,
                    "error_class": "CleanupIncomplete",
                }
            )
    return code, timed_out, intact, cleaned


def _worker_cli(args: argparse.Namespace) -> int:
    from evals.gemini_request_budget import install_request_budget

    install_request_budget()
    work = args.worker_root.resolve()
    events = args.events.resolve()
    if work.is_relative_to(ROOT):
        raise EnvironmentError("Worker storage must be outside the checkout")
    events.parent.mkdir(parents=True, exist_ok=True)
    events.touch(exist_ok=True)
    credential_names = (
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "DEEPSEEK_API_KEY",
        "MISTRAL_API_KEY",
    )
    return asyncio.run(
        _worker_run(
            args.dataset,
            _split_worker_case_ids(args.case_ids),
            work,
            events,
            args.startup_timeout,
            args.case_timeout,
            args.shutdown_timeout,
            [os.environ.get(name, "") for name in credential_names],
        )
    )


def _split_worker_case_ids(values: list[str]) -> list[str]:
    return [case_id for value in values for case_id in value.split(",") if case_id]


SOURCE_KIND_PRIORITY = {
    "full_artifact": 0,
    "sql_result": 1,
    "ui_table": 2,
    "ui_chart": 3,
    "ui_artifact": 4,
    "legacy_response": 5,
    "model_preview": 6,
}


def _sql_row_limit(sql: str | None) -> int | None:
    if not sql or not isinstance(sql, str):
        return None
    try:
        expression = validate_select(sql)
    except EvalInputError:
        return None
    limit_expr = expression.args.get("limit")
    if (
        isinstance(limit_expr, exp.Limit)
        and isinstance(limit_expr.expression, exp.Literal)
        and limit_expr.expression.is_int
    ):
        return int(limit_expr.expression.this)
    return None


def _extract_column_units(candidate: dict[str, Any]) -> dict[str, str]:
    units: dict[str, str] = {}
    for field in ("column_types", "column_formats", "column_units"):
        mapping = candidate.get(field)
        if not isinstance(mapping, dict):
            continue
        for key, value in mapping.items():
            normalized = _normalize_unit_label(value)
            if normalized is not None:
                units[str(key)] = normalized
    return units


def _int_or_none(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _candidate_rows(candidate: dict[str, Any]) -> list[dict[str, Any]] | None:
    for key in ("data", "rows", "sample_values"):
        value = candidate.get(key)
        if isinstance(value, list) and (not value or isinstance(value[0], dict)):
            return value
    return None


def _is_preview_candidate(candidate: dict[str, Any], source_kind: str) -> bool:
    if source_kind == "model_preview":
        return True
    if candidate.get("is_preview") is True:
        return True
    if candidate.get("type") == "evidence":
        return True
    if candidate.get("scope") == "returned_query_results_only":
        return True
    if candidate.get("artifact_kind") == "preview":
        return True
    included = _int_or_none(candidate.get("included_rows"))
    omitted = _int_or_none(candidate.get("omitted_rows"))
    return included is not None and omitted is not None


def _artifact_coverage(
    candidate: dict[str, Any],
    source_kind: str,
    rows: list[dict[str, Any]],
    *,
    sql: str | None,
    sql_sha256: str | None,
    expected_rank_limit: int | None = None,
) -> dict[str, Any]:
    returned_rows = len(rows)
    reported_row_count = _int_or_none(candidate.get("row_count"))
    if reported_row_count is None:
        reported_row_count = _int_or_none(candidate.get("total_row_count"))
    explicit_omitted = _int_or_none(candidate.get("omitted_rows"))
    if explicit_omitted is not None:
        omitted_rows = max(0, explicit_omitted)
    elif reported_row_count is not None and reported_row_count > returned_rows:
        omitted_rows = reported_row_count - returned_rows
    else:
        omitted_rows = 0
    sql_limit = _sql_row_limit(sql)
    if sql_limit is None:
        sql_limit = _int_or_none(candidate.get("row_limit"))
    if sql_limit is None:
        sql_limit = _int_or_none(candidate.get("limit"))
    is_preview = _is_preview_candidate(candidate, source_kind)
    metadata_truncated = candidate.get("truncated") is True
    effective_total = (
        reported_row_count if reported_row_count is not None else returned_rows
    )
    intended_rank_limit = (
        expected_rank_limit is not None and sql_limit == expected_rank_limit
    )
    hit_sql_limit = (
        sql_limit is not None
        and not intended_rank_limit
        and effective_total >= sql_limit
    )
    row_count_shortfall = (
        reported_row_count is not None and returned_rows < reported_row_count
    )
    truncated = (
        metadata_truncated or omitted_rows > 0 or row_count_shortfall or hit_sql_limit
    )
    if is_preview and (metadata_truncated or omitted_rows > 0 or row_count_shortfall):
        truncation_reason: str | None = "preview_subset"
    elif row_count_shortfall or omitted_rows > 0:
        truncation_reason = "row_count_exceeds_returned_rows"
    elif hit_sql_limit:
        truncation_reason = "hit_sql_limit"
    elif metadata_truncated:
        truncation_reason = "metadata_flagged_truncated"
    else:
        truncation_reason = None
    if truncated:
        coverage_status = "truncated"
    elif is_preview:
        coverage_status = "preview_only"
    elif source_kind in {"full_artifact", "sql_result"}:
        coverage_status = "complete_artifact"
    else:
        coverage_status = "complete_view"
    return {
        "source_kind": source_kind,
        "artifact_id": candidate.get("artifact_id"),
        "task_id": candidate.get("task_id"),
        "attempt_id": candidate.get("attempt_id"),
        "sql_sha256": sql_sha256,
        "returned_rows": returned_rows,
        "reported_row_count": reported_row_count,
        "omitted_rows": omitted_rows,
        "sql_limit": sql_limit,
        "is_preview": is_preview,
        "truncated": truncated,
        "truncation_reason": truncation_reason,
        "coverage_status": coverage_status,
    }


def _collect_artifact_candidates(
    response: Any,
    observation: dict[str, Any] | None = None,
    *,
    expected_rank_limit: int | None = None,
) -> list[dict[str, Any]]:
    if not isinstance(response, dict):
        return []
    sql_by_task: dict[str, set[str]] = defaultdict(set)
    sql_by_attempt: dict[tuple[str, str], set[str]] = defaultdict(set)
    dispatches_by_attempt: dict[str, list[dict[str, Any]]] = defaultdict(list)
    if isinstance(observation, dict):
        for event in observation.get("sql_attempts") or []:
            if (
                isinstance(event, dict)
                and event.get("event_type") == "sql_dispatch"
                and event.get("attempt_id")
            ):
                dispatches_by_attempt[str(event["attempt_id"])].append(event)

    def remember_sql(item: dict[str, Any]) -> None:
        task, sql = item.get("task_id"), item.get("sql")
        if task and isinstance(sql, str):
            sql_by_task[str(task)].add(sql)
            if item.get("attempt_id"):
                sql_by_attempt[(str(task), str(item["attempt_id"]))].add(sql)
    package = response.get("response_package")
    if isinstance(package, dict):
        for item in package.get("executed_queries") or []:
            if (
                isinstance(item, dict)
                and item.get("task_id")
                and isinstance(item.get("sql"), str)
            ):
                remember_sql(item)
    for item in response.get("artifacts") or []:
        if (
            isinstance(item, dict)
            and item.get("task_id")
            and isinstance(item.get("sql"), str)
        ):
            remember_sql(item)
    for task in response.get("tasks") or []:
        if isinstance(task, dict):
            qa = task.get("query_artifact")
            if (
                isinstance(qa, dict)
                and qa.get("task_id")
                and isinstance(qa.get("sql"), str)
            ):
                remember_sql(qa)

    candidates: list[dict[str, Any]] = []

    def add_candidate(
        raw: dict[str, Any], source_kind: str, sql_override: str | None = None
    ) -> None:
        rows = _candidate_rows(raw)
        if rows is None:
            return
        task_id = str(raw["task_id"]) if raw.get("task_id") else None
        sql = sql_override or (
            raw.get("sql") if isinstance(raw.get("sql"), str) else None
        )
        if sql is None and task_id:
            attempt_id = raw.get("attempt_id")
            choices = (sql_by_attempt.get((task_id, str(attempt_id)), set())
                       if attempt_id else sql_by_task.get(task_id, set()))
            if len(choices) == 1:
                sql = next(iter(choices))
        if (
            sql is None
            and source_kind == "legacy_response"
            and isinstance(response.get("sql"), str)
        ):
            sql = response["sql"]
        sql_sha = raw.get("sql_sha256") or (
            hashlib.sha256(sql.encode()).hexdigest()
            if isinstance(sql, str) and sql
            else None
        )
        digest = hashlib.sha256(sql.encode()).hexdigest() if sql else None
        identity_fields = ("turn_id", "session_id", "run_id")
        binding_valid = sql_sha in (None, digest) and all(
            len({str(obj[field]) for obj in (raw, response, observation or {})
                 if isinstance(obj, dict) and obj.get(field)}) <= 1
            for field in identity_fields
        )
        dispatches = dispatches_by_attempt.get(str(raw.get("attempt_id")), [])
        if len(dispatches) > 1 or (source_kind == "sql_result" and not dispatches):
            binding_valid = False
        elif dispatches:
            dispatch = dispatches[0]
            binding_valid = binding_valid and all(
                not raw.get(field) or not dispatch.get(field)
                or str(raw[field]) == str(dispatch[field])
                for field in (*identity_fields, "task_id", "sql_sha256", "sql")
            ) and (not dispatch.get("sql") or not sql or dispatch["sql"] == sql)
        if raw.get("attempt_id") and task_id and sql:
            known = sql_by_attempt.get((task_id, str(raw["attempt_id"])), set())
            binding_valid = binding_valid and (not known or known == {sql})
        effective_kind = (
            "model_preview" if _is_preview_candidate(raw, source_kind) else source_kind
        )
        coverage = _artifact_coverage(
            raw,
            effective_kind,
            rows,
            sql=sql,
            sql_sha256=sql_sha,
            expected_rank_limit=expected_rank_limit,
        )
        columns = [str(name) for name in raw.get("columns") or []]
        if not columns and rows:
            columns = list(rows[0].keys())
        candidates.append(
            {
                "source_kind": effective_kind,
                "priority": SOURCE_KIND_PRIORITY[effective_kind],
                "rows": rows,
                "columns": columns,
                "column_units": _extract_column_units(raw),
                "coverage": coverage,
                "lineage_key": (task_id, sql_sha),
                "sql": sql,
                "binding_valid": binding_valid,
                "identity": {field: raw.get(field) for field in identity_fields},
                "execution_status": raw.get("status"),
            }
        )

    for artifact in response.get("artifacts") or []:
        if isinstance(artifact, dict):
            add_candidate(artifact, "full_artifact")

    for task in response.get("tasks") or []:
        if not isinstance(task, dict):
            continue
        artifact = task.get("query_artifact")
        if isinstance(artifact, dict):
            task_id = str(artifact.get("task_id") or task.get("task_id") or "") or None
            enriched = {**artifact, "task_id": task_id} if task_id else artifact
            add_candidate(enriched, "full_artifact")

    if isinstance(observation, dict):
        for attempt in observation.get("sql_attempts", []):
            if (
                not isinstance(attempt, dict)
                or attempt.get("event_type") != "sql_result"
                or attempt.get("success") is not True
            ):
                continue
            dispatches = dispatches_by_attempt.get(str(attempt.get("attempt_id")), [])
            dispatch = dispatches[0] if len(dispatches) == 1 else {}
            sql = dispatch.get("sql") if isinstance(dispatch.get("sql"), str) else None
            enriched = {
                **attempt,
                "task_id": attempt.get("task_id") or dispatch.get("task_id"),
                "sql_sha256": attempt.get("sql_sha256") or dispatch.get("sql_sha256"),
            }
            add_candidate(enriched, "sql_result", sql_override=sql)

    ui_items: list[Any] = []
    if isinstance(package, dict):
        ui_items.extend(package.get("artifacts") or [])
    ui_items.extend(response.get("output_artifacts") or [])
    for artifact in ui_items:
        if not isinstance(artifact, dict):
            continue
        atype = artifact.get("type")
        if atype in {"callout", "kpi", "file"}:
            continue
        if atype == "evidence":
            add_candidate(artifact, "model_preview")
        elif atype == "table":
            add_candidate(artifact, "ui_table")
        elif atype == "chart":
            add_candidate(artifact, "ui_chart")
        else:
            add_candidate(artifact, "ui_artifact")

    if "data" in response or "rows" in response:
        add_candidate(response, "legacy_response")

    for preview_key in ("preview_artifacts", "model_preview"):
        for source in (response, observation if isinstance(observation, dict) else {}):
            preview = source.get(preview_key)
            if isinstance(preview, list):
                for item in preview:
                    if isinstance(item, dict):
                        add_candidate(item, "model_preview")
            elif isinstance(preview, dict):
                if isinstance(preview.get("artifacts"), list):
                    for item in preview["artifacts"]:
                        if isinstance(item, dict):
                            add_candidate(item, "model_preview")
                else:
                    add_candidate(preview, "model_preview")

    candidates.sort(key=lambda item: item["priority"])
    return candidates


def _candidate_mapping_check(
    candidate: dict[str, Any], oracle: OracleQuery
) -> dict[str, Any] | None:
    alias_index, oracle_ambiguous = _oracle_alias_index(oracle)
    if oracle_ambiguous:
        return {
            "verdict": "not_assessed",
            "reason": "ambiguous_column_alias",
            "details": {"ambiguous_aliases": oracle_ambiguous},
        }
    rows = candidate["rows"]
    if not rows:
        _, error = _map_column_names(candidate["columns"], oracle, alias_index)
        return error
    for row in rows:
        _, error = _map_column_names(list(row.keys()), oracle, alias_index)
        if error is not None:
            return error
    return None


def _select_artifact_for_oracle(
    response: Any,
    oracle: OracleQuery,
    observation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    candidates = _collect_artifact_candidates(
        response,
        observation=observation,
        expected_rank_limit=oracle.rank_limit,
    )
    views_observed = [item["coverage"] for item in candidates]
    if not candidates:
        return {
            "selected": None,
            "error": {"verdict": "not_assessed", "reason": "no_result_artifacts"},
            "views_observed": views_observed,
        }
    matched_by_priority: dict[int, list[dict[str, Any]]] = defaultdict(list)
    ambiguous_errors: list[dict[str, Any]] = []
    unmapped_errors: list[dict[str, Any]] = []
    for candidate in candidates:
        candidate = project_equivalent_candidate(candidate, oracle)
        candidate = project_period_candidate(candidate, oracle)
        mapping_error = _candidate_mapping_check(candidate, oracle)
        if mapping_error is None:
            matched_by_priority[candidate["priority"]].append(candidate)
        elif mapping_error.get("reason") == "ambiguous_column_alias":
            ambiguous_errors.append(
                {**mapping_error, "source_kind": candidate["source_kind"]}
            )
        else:
            unmapped_errors.append(
                {**mapping_error, "source_kind": candidate["source_kind"]}
            )
    if matched_by_priority:
        best_priority = min(matched_by_priority)
        tier = matched_by_priority[best_priority]
        deduped: list[dict[str, Any]] = []
        seen_signatures: set[str] = set()
        row_unit_signatures: set[str] = set()
        for item in tier:
            coverage = item["coverage"]
            row_unit_sig = json.dumps(
                {"rows": json_value(item["rows"]), "units": item["column_units"]},
                sort_keys=True,
                ensure_ascii=False,
            )
            coverage_sig = {
                "returned_rows": coverage["returned_rows"],
                "reported_row_count": coverage["reported_row_count"],
                "omitted_rows": coverage["omitted_rows"],
                "sql_limit": coverage["sql_limit"],
                "is_preview": coverage["is_preview"],
                "truncated": coverage["truncated"],
                "truncation_reason": coverage["truncation_reason"],
                "coverage_status": coverage["coverage_status"],
            }
            sig = json.dumps(
                {"row_unit": row_unit_sig, "coverage": coverage_sig,
                 "lineage": item["lineage_key"], "attempt_id": coverage.get("attempt_id"),
                 "binding_valid": item.get("binding_valid")},
                sort_keys=True,
                ensure_ascii=False,
            )
            if sig not in seen_signatures:
                seen_signatures.add(sig)
                row_unit_signatures.add(row_unit_sig)
                deduped.append(item)
        if len(deduped) > 1:
            return {
                "selected": None,
                "error": {
                    "verdict": "needs_review",
                    "reason": "multiple_conflicting_artifacts",
                    "details": {
                        "source_kind": deduped[0]["source_kind"],
                        "conflicting_artifact_count": len(deduped),
                        "coverage_conflict": len(row_unit_signatures) == 1,
                        "coverage_statuses": sorted(
                            {item["coverage"]["coverage_status"] for item in deduped}
                        ),
                    },
                },
                "views_observed": views_observed,
            }
        return {
            "selected": deduped[0],
            "error": None,
            "views_observed": views_observed,
        }
    if ambiguous_errors:
        first = ambiguous_errors[0]
        return {
            "selected": None,
            "error": {
                "verdict": "not_assessed",
                "reason": "ambiguous_column_alias",
                "details": first.get("details", {}),
            },
            "views_observed": views_observed,
        }
    first_unmapped = unmapped_errors[0]
    return {
        "selected": None,
        "error": {
            "verdict": "not_assessed",
            "reason": "result_columns_not_mappable",
            "details": {
                **first_unmapped.get("details", {}),
                "inspected_sources": [
                    {
                        "source_kind": item["source_kind"],
                        "columns": item["columns"],
                        "mapping_error": _candidate_mapping_check(
                            project_period_candidate(project_equivalent_candidate(item, oracle), oracle), oracle
                        ),
                    }
                    for item in candidates
                ],
            },
        },
        "views_observed": views_observed,
    }


def _matching_rows(response: Any, oracle: OracleQuery) -> list[dict[str, Any]] | None:
    selection = _select_artifact_for_oracle(response, oracle)
    selected = selection["selected"]
    return selected["rows"] if selected is not None else None


DATE_ROLE_COLUMNS = {
    "order_date": {"o_orderdate"},
    "ship_date": {"l_shipdate"},
    "receipt_date": {"l_receiptdate"},
}
DATE_ROLE_PATTERNS = {
    "order_date": r"o_orderdate|order[ _-]?date|ngày đặt(?: hàng)?",
    "ship_date": r"l_shipdate|ship[ _-]?date|ngày xuất(?: hàng)?|ngày giao hàng",
    "receipt_date": r"l_receiptdate|receipt[ _-]?date|ngày nhận(?: hàng)?",
}
DATE_ROLE_NEGATION_PATTERN = re.compile(
    r"\b(?:không|chưa|chẳng|đừng|ngoại\s+trừ|thay\s+vì|bỏ\s+qua|not|no|never|without|excluding|except|rather\s+than|instead\s+of)\b",
    re.IGNORECASE,
)
DATE_ROLE_COMPARISON_AFTER_PATTERN = re.compile(
    r"^\s*(?:\)\s*|\([^)]{0,40}\)\s*)?(?:>|>=|<|<=|sau|muộn\s+hơn|trễ\s+hơn|vượt(?:\s+quá)?|after|later\s+than|exceeds?|past)\s+(?:l_commitdate|commit[ _-]?date|ngày\s+cam\s+kết|l_shipdate|ship[ _-]?date|ngày\s+(?:giao|xuất)(?:\s+hàng)?|o_orderdate|order[ _-]?date|ngày\s+đặt(?:\s+hàng)?)",
    re.IGNORECASE,
)
DATE_ROLE_SCOPE_BEFORE_PATTERN = re.compile(
    r"(?:lọc\s+(?:[^.;,!?\n]{0,40}?\s)?theo|được\s+lọc(?:\s+[^.;,!?\n]{0,30})?\s+theo|tính\s+(?:[^.;,!?\n]{0,25}?\s)?theo|áp\s+dụng(?:\s+theo|\s*:|\s+cột)?|giới\s+hạn\s+(?:trong|theo)|dựa\s+(?:trên|theo)|sử\s+dụng(?:\s+cột)?|dùng(?:\s+cột)?|chọn(?:\s+cột)?|(?:phạm\s+vi|kỳ|vai\s+trò\s+ngày)[^.;,!?\n]{0,40}?(?:theo|là|:|=|dùng|sử\s+dụng)|filter(?:ed|ing)?\s+(?:[^.;,!?\n]{0,30}?\s)?(?:by|on|using)|scoped?\s+(?:by|to|on|uses?)|date\s+(?:role|filter)\s*(?::|is|=)|applied\s+(?:date\s+role|on|by|to)|based\s+on|using\s+(?:date\s+role\s+)?)",
    re.IGNORECASE,
)
DATE_ROLE_SCOPE_AFTER_PATTERN = re.compile(
    r"^\s*(?:\)\s*|\([^)]{0,40}\)\s*)?(?:(?:thuộc|trong|nằm\s+trong|từ)\s+(?:năm|quý|tháng|kỳ|giai\s+đoạn|\d{4})|(?:in|during|within|for)\s+(?:year\s+)?(?:\d{4}|q[1-4]\b|the\s+period))",
    re.IGNORECASE,
)


def _sql_date_roles(sql: str) -> set[str]:
    expression = validate_select(sql)
    wheres = list(expression.find_all(exp.Where))
    if not wheres:
        return set()
    comparisons = (exp.GTE, exp.GT, exp.LTE, exp.LT, exp.EQ, exp.Between)
    roles: set[str] = set()
    for node in (n for where in wheres for n in where.walk()):
        if isinstance(node, exp.Between):
            candidates = [node.this]
            has_constant_bounds = all(
                not list(bound.find_all(exp.Column))
                and bool(list(bound.find_all(exp.Literal)))
                for bound in (node.args.get("low"), node.args.get("high"))
                if bound is not None
            )
            if not has_constant_bounds:
                continue
        elif isinstance(node, comparisons):
            left, right = node.this, node.expression
            left_columns = list(left.find_all(exp.Column))
            right_columns = list(right.find_all(exp.Column))
            left_is_constant = not left_columns and bool(
                list(left.find_all(exp.Literal))
            )
            right_is_constant = not right_columns and bool(
                list(right.find_all(exp.Literal))
            )
            candidates = []
            if left_columns and right_is_constant:
                candidates.extend(left_columns)
            if right_columns and left_is_constant:
                candidates.extend(right_columns)
        else:
            continue
        candidate_names = {column.name.lower() for column in candidates}
        roles.update(
            role
            for role, role_columns in DATE_ROLE_COLUMNS.items()
            if candidate_names & role_columns
        )
    return roles


def _visible_narrative_segments(response: dict[str, Any]) -> list[tuple[str, str]]:
    segments: list[tuple[str, str]] = []

    def add_text(source: str, value: Any) -> None:
        if isinstance(value, str) and value.strip():
            segments.append((source, value))

    def add_insights(value: Any) -> None:
        if isinstance(value, str):
            add_text("detailed_insight", value)
        elif isinstance(value, list):
            for item in value:
                add_text("detailed_insight", item)

    def add_callouts(items: Any) -> None:
        if not isinstance(items, list):
            return
        for item in items:
            if isinstance(item, str):
                add_text("callout", item)
            elif isinstance(item, dict):
                if item.get("type") not in {None, "callout"}:
                    continue
                if item.get("variant") == "error":
                    continue
                add_text("callout", item.get("message"))

    add_text("final_answer", response.get("final_answer"))
    add_text("direct_answer", response.get("direct_answer"))
    add_insights(response.get("detailed_insight"))
    add_callouts(response.get("callouts"))

    package = response.get("response_package")
    if isinstance(package, dict):
        add_text("direct_answer", package.get("direct_answer"))
        add_insights(package.get("detailed_insight"))
        add_callouts(package.get("callouts"))
        add_callouts(
            [
                artifact
                for artifact in (package.get("artifacts") or [])
                if isinstance(artifact, dict) and artifact.get("type") == "callout"
            ]
        )
    add_callouts(
        [
            artifact
            for artifact in (response.get("output_artifacts") or [])
            if isinstance(artifact, dict) and artifact.get("type") == "callout"
        ]
    )
    return segments


def _is_date_comparison_mention(text: str, match_end: int) -> bool:
    clause_after = re.split(r"[.;,!?\n]", text[match_end:])[0]
    return bool(DATE_ROLE_COMPARISON_AFTER_PATTERN.search(clause_after))


def _is_negated_date_role_mention(text: str, match_start: int) -> bool:
    clause = re.split(r"[.;,!?\n]", text[:match_start])[-1]
    return bool(DATE_ROLE_NEGATION_PATTERN.search(clause[-80:]))


def _has_applied_scope_binding(text: str, match_start: int, match_end: int) -> bool:
    clause_before = re.split(r"[.;,!?\n]", text[:match_start])[-1]
    clause_after = re.split(r"[.;,!?\n]", text[match_end:])[0]
    return bool(
        DATE_ROLE_SCOPE_BEFORE_PATTERN.search(clause_before[-80:])
        or DATE_ROLE_SCOPE_AFTER_PATTERN.search(clause_after)
    )


def _response_date_role_evidence(
    response: dict[str, Any],
) -> tuple[set[str], dict[str, list[str]], set[str], dict[str, list[str]]]:
    sources_by_role: dict[str, set[str]] = defaultdict(set)
    negated_sources_by_role: dict[str, set[str]] = defaultdict(set)
    for source, text in _visible_narrative_segments(response):
        for role, pattern in DATE_ROLE_PATTERNS.items():
            for match in re.finditer(pattern, text, re.IGNORECASE):
                if _is_date_comparison_mention(text, match.end()):
                    continue
                if _is_negated_date_role_mention(text, match.start()):
                    negated_sources_by_role[role].add(source)
                elif _has_applied_scope_binding(text, match.start(), match.end()):
                    sources_by_role[role].add(source)
    return (
        set(sources_by_role),
        {role: sorted(sources) for role, sources in sorted(sources_by_role.items())},
        set(negated_sources_by_role),
        {
            role: sorted(sources)
            for role, sources in sorted(negated_sources_by_role.items())
        },
    )


def _response_date_roles(response: dict[str, Any]) -> set[str]:
    disclosed, _, negated, _ = _response_date_role_evidence(response)
    return disclosed - negated


def _select_date_role_oracles(
    observation: dict[str, Any], oracles: list[OracleQuery]
) -> tuple[list[OracleQuery] | None, str | None]:
    roles = {oracle.date_role for oracle in oracles}
    if len(roles) <= 1:
        return (oracles, None) if oracles else (None, "no_oracle")
    response = observation.get("response") or {}
    sql_roles: set[str] = set()
    for attempt in observation.get("sql_attempts", []):
        if attempt.get("event_type") == "sql_dispatch" and attempt.get("sql"):
            try:
                sql_roles.update(_sql_date_roles(attempt["sql"]))
            except EvalInputError:
                observation["date_role_evidence"] = {
                    "sql_roles": sorted(sql_roles),
                    "disclosed_roles": [],
                    "disclosed_sources": {},
                    "negated_roles": [],
                    "negated_sources": {},
                }
                return None, "sql_date_role_missing_or_conflicting"
    if isinstance(response, dict):
        (
            disclosed_roles,
            disclosed_sources,
            negated_roles,
            negated_sources,
        ) = _response_date_role_evidence(response)
    else:
        disclosed_roles, disclosed_sources = set(), {}
        negated_roles, negated_sources = set(), {}
    observation["date_role_evidence"] = {
        "sql_roles": sorted(sql_roles),
        "disclosed_roles": sorted(disclosed_roles),
        "disclosed_sources": disclosed_sources,
        "negated_roles": sorted(negated_roles),
        "negated_sources": negated_sources,
    }
    if len(sql_roles) != 1:
        return None, "sql_date_role_missing_or_conflicting"
    if disclosed_roles & negated_roles:
        return None, "disclosed_date_role_missing_or_conflicting"
    if sql_roles & negated_roles:
        return None, "sql_and_disclosed_date_roles_conflict"
    if len(disclosed_roles) != 1:
        return None, "disclosed_date_role_missing_or_conflicting"
    role = next(iter(sql_roles))
    if disclosed_roles != {role}:
        return None, "sql_and_disclosed_date_roles_conflict"
    selected = [oracle for oracle in oracles if oracle.date_role == role]
    if len(selected) != 1:
        return None, "date_role_oracle_missing_or_ambiguous"
    observation["selected_date_role"] = role
    return selected, None


def _score_numeric_observations(
    cases: list[EvalCase],
    observations: list[dict[str, Any]],
    oracle_results: list[dict[str, Any]],
) -> None:
    oracle_by_case: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for result in oracle_results:
        oracle_by_case[result["case_id"]].append(result)
    for case in cases:
        observation = _case_observation(observations, case.id)
        observation.pop("selected_date_role", None)
        observation.pop("date_role_evidence", None)
        observation.pop("artifact_coverage", None)
        response = observation.get("response") or {}
        comparisons = []
        coverage_records = []
        if isinstance(response, dict):
            selected_oracles: list[OracleQuery] = []
            if case.oracle_queries:
                selected_oracles, role_error = _select_date_role_oracles(
                    observation, case.oracle_queries
                )
                if role_error:
                    observation["numeric_verdicts"] = [
                        {
                            "verdict": "needs_review",
                            "reason": role_error,
                            "available_date_roles": sorted(
                                {query.date_role for query in case.oracle_queries}
                            ),
                        }
                    ]
                    continue
            for selected_oracle in selected_oracles or []:
                selection = _select_artifact_for_oracle(
                    response, selected_oracle, observation=observation
                )
                selected_candidate = selection["selected"]
                expected_result = next(
                    (
                        result
                        for result in oracle_by_case[case.id]
                        if result["oracle_id"] == selected_oracle.id
                    ),
                    None,
                )
                coverage_records.append(
                    {
                        "oracle_id": selected_oracle.id,
                        "selected": (
                            selected_candidate["coverage"]
                            if selected_candidate is not None
                            else None
                        ),
                        "views_observed": selection["views_observed"],
                    }
                )
                if expected_result is None:
                    comparisons.append(
                        {
                            "oracle_id": selected_oracle.id,
                            "verdict": "not_assessed",
                            "reason": "oracle_result_missing",
                        }
                    )
                    continue
                if selected_candidate is None:
                    error = selection["error"] or {
                        "verdict": "not_assessed",
                        "reason": "result_columns_not_mappable",
                    }
                    comparisons.append({"oracle_id": selected_oracle.id, **error})
                    continue
                sql = selected_candidate.get("sql")
                if not selected_candidate.get("binding_valid"):
                    comparisons.append({"oracle_id": selected_oracle.id, "verdict": "not_assessed",
                                        "reason": "artifact_provenance_conflict"})
                    continue
                if not isinstance(sql, str) or not sql:
                    comparisons.append({
                        "oracle_id": selected_oracle.id, "verdict": "not_assessed",
                        "reason": "executed_sql_scope_evidence_missing",
                    })
                    continue
                period_proof = selected_candidate["coverage"].get("period_projection")
                if not period_proof:
                    proof = prove_equivalence(sql, selected_oracle.sql)
                    if proof["status"] != "proven":
                        comparisons.append({
                            "oracle_id": selected_oracle.id,
                            "verdict": "fail" if proof["status"] in {"mismatch", "invalid"} else "not_assessed",
                            "reason": proof["reason"],
                        })
                        continue
                expected_rows = expected_result["rows"]
                comparison = compare_rows(
                    selected_oracle,
                    expected_rows,
                    selected_candidate["rows"],
                    column_units=selected_candidate["column_units"],
                )
                coverage = selected_candidate["coverage"]
                if coverage["truncated"] or coverage["is_preview"]:
                    if comparison.get("verdict") == "pass":
                        comparison = {
                            "verdict": "needs_review",
                            "reason": "truncated_or_preview_artifact",
                            "expected_rows": comparison.get("expected_rows"),
                            "actual_rows": comparison.get("actual_rows"),
                            "truncated": coverage["truncated"],
                            "truncation_reason": coverage["truncation_reason"],
                            "coverage_status": coverage["coverage_status"],
                        }
                    else:
                        comparison["truncated"] = coverage["truncated"]
                        comparison["truncation_reason"] = coverage["truncation_reason"]
                        comparison["coverage_status"] = coverage["coverage_status"]
                comparisons.append(
                    {
                        "oracle_id": selected_oracle.id,
                        **comparison,
                    }
                )
        observation["numeric_verdicts"] = comparisons
        if coverage_records:
            observation["artifact_coverage"] = coverage_records


def run_once(
    args: argparse.Namespace, dataset_path: Path, dataset: EvalDataset
) -> tuple[Path, int]:
    cases = selected_cases(dataset, args.case_ids)
    run_id, run_dir = _new_run_dir(args.output_dir or DEFAULT_OUTPUT)
    protected_before = _protected_storage_snapshot(run_dir) if args.live else None
    app_code_hash_before = _code_fingerprint()[0] if args.live else None
    provider_env: dict[str, str] = {}
    secrets_to_mask: list[str] = []
    provider_meta: dict[str, str] | None = None
    if args.live:
        provider_env, secrets_to_mask = _read_provider_config(dataset.reference_date)
        provider_meta = {
            "provider": provider_env["LLM_PROVIDER"],
            "tier1_model": provider_env["TIER1_MODEL"],
            "tier2_model": provider_env["TIER2_MODEL"],
            "credentials_present": True,
        }
    timeouts = {
        "startup": args.startup_timeout,
        "case": args.case_timeout,
        "shutdown_grace": args.shutdown_timeout,
    }
    source = args.db_path.resolve()
    source_hash, row_counts = _source_snapshot(dataset, source)
    if source_hash != dataset.expected_source_sha256:
        raise EnvironmentError("Warehouse source changed during preflight")
    if row_counts != dataset.row_counts:
        raise EnvironmentError("Warehouse row counts changed during preflight")
    manifest = _manifest(
        run_id,
        args.run_label,
        dataset_path,
        dataset,
        source,
        source_hash,
        provider_meta,
        timeouts,
        _settings_allowlist(provider_env, dataset.reference_date),
    )
    observations = _initial_observations(cases)
    review = _initial_review(cases)
    summary: dict[str, Any] = {
        "schema_version": 1,
        "run_id": run_id,
        "capture_status": "captured" if args.preflight else "running",
        "quality_status": "pending_review",
        "integrity_status": "pending",
        "cleanup_status": "pending",
        "selected_case_ids": [case.id for case in cases],
        "added_prerequisite_ids": [
            case.id for case in cases if args.case_ids and case.id not in args.case_ids
        ],
        "errors": [],
    }
    if args.live:
        summary["integrity_evidence"] = {
            "protected_storage_before": protected_before,
            "protected_storage_after_each_chain": [],
            "app_code_sha256_before": app_code_hash_before,
            "warehouse_sha256_before": source_hash,
        }
    _write_run_state(run_dir, manifest, observations, review, summary)
    try:
        row_counts, oracle_results, verified_hash = _run_oracles(dataset, cases, source)
        if verified_hash != source_hash:
            raise EnvironmentError("Warehouse checksum changed during oracle execution")
        _atomic_json(
            run_dir / "oracle-results.json",
            {
                "source_sha256": source_hash,
                "row_counts": row_counts,
                "results": oracle_results,
            },
        )
        summary["oracle_status"] = "passed"
        summary["integrity_status"] = "passed"
    except (duckdb.Error, OSError, EnvironmentError, EvalInputError) as exc:
        summary["oracle_status"] = "failed"
        summary["capture_status"] = "invalid_environment"
        summary["integrity_status"] = "failed"
        summary["errors"].append(
            {
                "stage": "oracle",
                "error_class": type(exc).__name__,
                "message": _safe_text(str(exc), secrets_to_mask),
            }
        )
        _write_run_state(run_dir, manifest, observations, review, summary)
        return run_dir, 1

    if args.live:
        if dataset.split == "holdout" and not args.allow_holdout_live:
            raise EvalInputError(
                "Live holdout is disabled unless --allow-holdout-live is explicit"
            )
        chains: dict[str, list[EvalCase]] = defaultdict(list)
        for case in cases:
            chains[case.chain_id].append(case)
        all_intact = True
        all_cleaned = True
        all_protected_unchanged = True
        all_code_unchanged = True
        all_source_unchanged = True
        for chain in chains.values():
            try:
                code, timed_out, intact, cleaned = _run_worker_chain(
                    dataset_path,
                    chain,
                    source,
                    run_dir,
                    args.startup_timeout,
                    args.case_timeout,
                    args.shutdown_timeout,
                    provider_env,
                    secrets_to_mask,
                    manifest,
                    observations,
                    review,
                    summary,
                )
            except Exception as exc:  # noqa: BLE001 - isolate failures to this conversation chain.
                code, timed_out, intact, cleaned = 1, None, False, False
                summary["errors"].append(
                    {
                        "stage": "worker_cleanup",
                        "chain_id": chain[0].chain_id,
                        "error_class": type(exc).__name__,
                        "message": _safe_text(str(exc), secrets_to_mask),
                    }
                )
            all_intact = all_intact and intact
            all_cleaned = all_cleaned and cleaned
            protected_after_chain = _protected_storage_snapshot(run_dir)
            code_after_chain = _code_fingerprint()[0]
            source_after_chain = sha256_file(source)
            protected_unchanged = protected_after_chain == protected_before
            code_unchanged = code_after_chain == app_code_hash_before
            source_unchanged = source_after_chain == source_hash
            summary["integrity_evidence"]["protected_storage_after_each_chain"].append(
                {
                    "chain_id": chain[0].chain_id,
                    "snapshot": protected_after_chain,
                    "unchanged": protected_unchanged,
                }
            )
            all_protected_unchanged = all_protected_unchanged and protected_unchanged
            all_code_unchanged = all_code_unchanged and code_unchanged
            all_source_unchanged = all_source_unchanged and source_unchanged
            if not protected_unchanged:
                summary["errors"].append(
                    {
                        "stage": "protected_storage_integrity",
                        "chain_id": chain[0].chain_id,
                        "error_class": "ChecksumMismatch",
                    }
                )
            if not code_unchanged:
                summary["errors"].append(
                    {
                        "stage": "app_code_integrity",
                        "chain_id": chain[0].chain_id,
                        "error_class": "ChecksumMismatch",
                    }
                )
            if not source_unchanged:
                summary["errors"].append(
                    {
                        "stage": "source_integrity",
                        "chain_id": chain[0].chain_id,
                        "error_class": "ChecksumMismatch",
                    }
                )
            if timed_out:
                summary["errors"].append(
                    {
                        "stage": "watchdog",
                        "case_id": timed_out,
                        "error_class": "TimeoutError",
                    }
                )
                if timed_out != "worker_startup_or_shutdown":
                    _case_observation(observations, timed_out)["capture_status"] = (
                        "timeout"
                    )
            if code:
                summary["errors"].append(
                    {
                        "stage": "worker",
                        "chain_id": chain[0].chain_id,
                        "exit_code": code,
                    }
                )
            if not intact:
                summary["errors"].append(
                    {
                        "stage": "canary",
                        "chain_id": chain[0].chain_id,
                        "error_class": "IntegrityError",
                    }
                )
            if (
                code
                or timed_out
                or not intact
                or not cleaned
                or not protected_unchanged
                or not code_unchanged
                or not source_unchanged
                or any(
                    _case_observation(observations, case.id)["capture_status"] != "captured"
                    for case in chain
                )
            ):
                summary["errors"].append(
                    {"stage": "chain_stopped", "chain_id": chain[0].chain_id}
                )
                break
        _score_numeric_observations(cases, observations, oracle_results)
        source_unchanged = sha256_file(source) == source_hash
        code_unchanged = _code_fingerprint()[0] == app_code_hash_before
        protected_after = _protected_storage_snapshot(run_dir)
        protected_unchanged = protected_after == protected_before
        summary["integrity_evidence"].update(
            {
                "protected_storage_after_run": protected_after,
                "app_code_sha256_after": _code_fingerprint()[0],
                "warehouse_sha256_after": sha256_file(source),
            }
        )
        all_protected_unchanged = all_protected_unchanged and protected_unchanged
        all_code_unchanged = all_code_unchanged and code_unchanged
        all_source_unchanged = all_source_unchanged and source_unchanged
        summary["integrity_status"] = (
            "passed"
            if all_intact
            and all_protected_unchanged
            and all_code_unchanged
            and all_source_unchanged
            else "failed"
        )
        summary["cleanup_status"] = "passed" if all_cleaned else "failed"
        provider_events = [
            event for item in observations for event in item.get("provider_events", [])
        ]
        summary["provider_events_total"] = len(provider_events)
        summary["provider_errors_total"] = sum(
            event.get("event_type") == "provider_error" for event in provider_events
        )
        summary["provider_fallback_events_total"] = sum(
            event.get("event_type") == "fallback" for event in provider_events
        )
        summary["provider_warnings_total"] = sum(
            event.get("event_type") == "provider_warning" for event in provider_events
        )
        all_captured = all(
            item["capture_status"] == "captured" for item in observations
        )
        summary["capture_status"] = "captured" if all_captured else "worker_error"
        if not source_unchanged:
            summary["errors"].append(
                {"stage": "source_integrity", "error_class": "ChecksumMismatch"}
            )
        if not all_protected_unchanged:
            summary["errors"].append(
                {
                    "stage": "protected_storage_integrity",
                    "error_class": "ChecksumMismatch",
                }
            )
        if not all_code_unchanged:
            summary["errors"].append(
                {"stage": "app_code_integrity", "error_class": "ChecksumMismatch"}
            )
        if all_captured and all_intact and source_unchanged and not summary["errors"]:
            summary["quality_status"] = "pending_review"
            exit_code = 0
        else:
            exit_code = 1
    else:
        summary["cleanup_status"] = "passed"
        exit_code = 0
    _write_run_state(run_dir, manifest, observations, review, summary)
    log_lines = [
        json.dumps(
            {"run_id": run_id, "event": "run_finished", "summary": summary},
            ensure_ascii=False,
        )
    ]
    (run_dir / "runner.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    return run_dir, exit_code






def _run_artifact_hashes(run_dir: Path) -> dict[str, str]:
    required = (
        "manifest.json",
        "observations.json",
        "oracle-results.json",
        "summary.json",
    )
    hashes: dict[str, str] = {}
    for filename in required:
        path = run_dir / filename
        if not path.is_file():
            raise EvalInputError(
                f"Missing required run artifact {filename} in {run_dir}"
            )
        hashes[filename] = sha256_file(path)
    return hashes


def _sql_explicit_projection_count(sql: str) -> int | None:
    expr = validate_select(sql)
    current: exp.Expression = expr
    while isinstance(current, (exp.Subquery, exp.Union)):
        current = current.this
    if not isinstance(current, exp.Select):
        return None
    if any(
        isinstance(node, exp.Star)
        or (isinstance(node, exp.Column) and isinstance(node.this, exp.Star))
        for node in current.expressions
    ):
        return None
    return len(current.expressions)


def _verify_saved_oracle_rows(
    label: str, oracle: OracleQuery, saved: dict[str, Any]
) -> list[dict[str, Any]]:
    rows = saved.get("rows")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise EvalInputError(
            f"Source run {label} saved oracle rows are missing or malformed"
        )
    if saved.get("row_count") != len(rows):
        raise EvalInputError(
            f"Source run {label} saved oracle row_count does not match saved rows"
        )
    if len(rows) > oracle.max_result_rows:
        raise EvalInputError(
            f"Source run {label} saved oracle rows exceed max_result_rows={oracle.max_result_rows}"
        )
    expected_keys = {col.name.lower() for col in oracle.columns}
    for row in rows:
        if {str(key).lower() for key in row} != expected_keys:
            raise EvalInputError(
                f"Source run {label} saved oracle row columns differ from dataset"
            )
    if oracle.rank_by and oracle.key_columns:
        seen_rank_keys: set[tuple[str, ...]] = set()
        for row in rows:
            row_l = {str(key).lower(): val for key, val in row.items()}
            rkey = tuple(
                json.dumps(row_l[col.lower()], sort_keys=True, default=str)
                for col in oracle.key_columns
            )
            if rkey in seen_rank_keys:
                raise EvalInputError(
                    f"Source run {label} saved oracle ranking keys are not unique"
                )
            seen_rank_keys.add(rkey)
    return rows


def _verify_saved_derived_ratios(
    label: str, oracle: OracleQuery, rows: list[dict[str, Any]]
) -> None:
    if not oracle.derived_ratios:
        return
    for row in rows:
        row_l = {str(key).lower(): val for key, val in row.items()}
        for ratio in oracle.derived_ratios:
            try:
                den = _typed_decimal(row_l[ratio.denominator.lower()])
                num = _typed_decimal(row_l[ratio.numerator.lower()])
                saved_raw = row_l[ratio.name.lower()]
                saved_val = _typed_decimal(saved_raw)
            except (KeyError, TypeError, ValueError) as exc:
                raise EvalInputError(
                    f"Source run {label} saved oracle derived ratio '{ratio.name}' is invalid"
                ) from exc
            if den == 0:
                raise EvalInputError(
                    f"Source run {label} saved oracle derived ratio '{ratio.name}' has zero denominator"
                )
            expected_val = num / den
            if ratio.unit == "percent":
                expected_val = expected_val * Decimal(100)
            recomputed = expected_val.quantize(
                Decimal(1).scaleb(-ratio.scale), rounding=ROUND_HALF_UP
            )
            if saved_val != recomputed:
                raise EvalInputError(
                    f"Source run {label} saved oracle derived ratio '{ratio.name}' differs from dataset settings"
                )
            if (
                isinstance(saved_raw, dict)
                and saved_raw.get("$type") == "decimal"
                and saved_val.as_tuple().exponent != -ratio.scale
            ):
                raise EvalInputError(
                    f"Source run {label} saved oracle derived ratio '{ratio.name}' scale differs from dataset settings"
                )


def _check_compatible_oracle_calibration(
    case_id: str,
    oracle_id: str,
    label: str,
    saved_spec: dict[str, Any],
    expected_spec: dict[str, Any],
    oracle: OracleQuery,
) -> list[dict[str, Any]]:
    core_keys = (
        "sql",
        "date_role",
        "comparison",
        "key_columns",
        "rank_by",
        "rank_direction",
        "rank_limit",
        "max_rows",
        "max_result_rows",
        "derived_ratios",
    )
    for key in core_keys:
        if saved_spec.get(key) != expected_spec.get(key):
            raise EvalInputError(f"Source run {label} oracle_spec differs from dataset")
    saved_cols = saved_spec.get("columns")
    expected_cols = expected_spec["columns"]
    if not isinstance(saved_cols, list) or len(saved_cols) != len(expected_cols):
        raise EvalInputError(f"Source run {label} oracle_spec differs from dataset")

    ratios_by_name = {ratio.name.lower(): ratio for ratio in oracle.derived_ratios}
    changes: list[dict[str, Any]] = []
    for s_col, e_col in zip(saved_cols, expected_cols, strict=True):
        if not isinstance(s_col, dict):
            raise EvalInputError(f"Source run {label} oracle_spec differs from dataset")
        for core_field in ("name", "type", "scale"):
            if s_col.get(core_field) != e_col[core_field]:
                raise EvalInputError(
                    f"Source run {label} oracle_spec differs from dataset"
                )
        col_name = e_col["name"]
        s_unit = s_col.get("unit")
        e_unit = e_col["unit"]
        if s_unit != e_unit:
            ratio = ratios_by_name.get(col_name.lower())
            if not (
                s_unit is None
                and e_unit is not None
                and ratio is not None
                and ratio.unit == e_unit
            ):
                raise EvalInputError(
                    f"Source run {label} oracle_spec unit differs from dataset"
                )
            changes.append(
                {
                    "case_id": case_id,
                    "oracle_id": oracle_id,
                    "column": col_name,
                    "field": "unit",
                    "from": s_unit,
                    "to": e_unit,
                }
            )
        for display_field in ("display_unit", "display_scale"):
            s_val = s_col.get(display_field)
            e_val = e_col[display_field]
            if s_val != e_val:
                if not (s_val is None and e_val is not None):
                    raise EvalInputError(
                        f"Source run {label} oracle_spec {display_field} differs from dataset"
                    )
                changes.append(
                    {
                        "case_id": case_id,
                        "oracle_id": oracle_id,
                        "column": col_name,
                        "field": display_field,
                        "from": s_val,
                        "to": e_val,
                    }
                )
        raw_s_typed = s_col.get("typed_aliases", [])
        if not isinstance(raw_s_typed, list) or not all(
            isinstance(item, dict) and isinstance(item.get("name"), str)
            for item in raw_s_typed
        ):
            raise EvalInputError(
                f"Source run {label} oracle_spec typed_aliases are malformed"
            )
        s_typed = {
            item["name"].lower(): {
                "unit": item.get("unit"),
                "scale": item.get("scale"),
            }
            for item in raw_s_typed
        }
        e_typed = {
            item["name"]: {"unit": item["unit"], "scale": item["scale"]}
            for item in e_col["typed_aliases"]
        }
        for alias_name, alias_meta in s_typed.items():
            if alias_name not in e_typed or e_typed[alias_name] != alias_meta:
                raise EvalInputError(
                    f"Source run {label} oracle_spec typed_aliases differ from dataset"
                )
        if "aliases" not in s_col:
            raise EvalInputError(f"Source run {label} oracle_spec aliases are missing")

    saved_cols_aliases = [
        (
            e_col["name"],
            _parse_saved_alias_entries(
                s_col.get("aliases"),
                label,
                error_prefix="oracle_spec",
            ),
        )
        for s_col, e_col in zip(saved_cols, expected_cols, strict=True)
    ]
    expected_cols_aliases = [
        (e_col["name"], list(e_col.get("aliases", []))) for e_col in expected_cols
    ]
    changes.extend(
        _validate_oracle_alias_bindings(
            case_id,
            oracle_id,
            label,
            saved_cols_aliases,
            expected_cols_aliases,
            error_prefix="oracle_spec",
        )
    )
    return changes


def _parse_saved_alias_entries(
    raw_aliases: Any,
    label: str,
    *,
    error_prefix: str,
) -> list[dict[str, Any]]:
    if not isinstance(raw_aliases, list):
        raise EvalInputError(f"Source run {label} {error_prefix} aliases are malformed")
    entries: list[dict[str, Any]] = []
    for item in raw_aliases:
        if isinstance(item, str) and item:
            entries.append({"name": item.lower(), "unit": None, "scale": None})
        elif (
            isinstance(item, dict)
            and isinstance(item.get("name"), str)
            and item["name"]
        ):
            entries.append(
                {
                    "name": item["name"].lower(),
                    "unit": item.get("unit"),
                    "scale": item.get("scale"),
                }
            )
        else:
            raise EvalInputError(
                f"Source run {label} {error_prefix} aliases are malformed"
            )
    return entries


def _validate_oracle_alias_bindings(
    case_id: str,
    oracle_id: str,
    label: str,
    saved_cols_aliases: list[tuple[str, list[dict[str, Any]]]],
    expected_cols_aliases: list[tuple[str, list[dict[str, Any]]]],
    *,
    error_prefix: str,
) -> list[dict[str, Any]]:
    saved_col_names = {col_name.lower() for col_name, _ in saved_cols_aliases}
    saved_bindings: dict[str, tuple[str, dict[str, Any]]] = {}
    for col_name, entries in saved_cols_aliases:
        for entry in entries:
            alias_name = entry["name"]
            if alias_name in saved_bindings or alias_name in saved_col_names:
                raise EvalInputError(
                    f"Source run {label} {error_prefix} aliases are ambiguous or malformed"
                )
            saved_bindings[alias_name] = (
                col_name,
                {"unit": entry["unit"], "scale": entry["scale"]},
            )

    expected_bindings: dict[str, tuple[str, dict[str, Any]]] = {}
    for col_name, entries in expected_cols_aliases:
        for entry in entries:
            expected_bindings[entry["name"]] = (
                col_name,
                {"unit": entry["unit"], "scale": entry["scale"]},
            )

    def _is_typed(meta: dict[str, Any] | None) -> bool:
        return bool(meta and (meta["unit"] is not None or meta["scale"] is not None))

    for alias_name, (s_col_name, s_meta) in saved_bindings.items():
        if alias_name not in expected_bindings:
            field_kind = "typed_aliases" if _is_typed(s_meta) else "aliases"
            raise EvalInputError(
                f"Source run {label} {error_prefix} {field_kind} differ from dataset (removed alias '{alias_name}')"
            )
        e_col_name, e_meta = expected_bindings[alias_name]
        if e_col_name.lower() != s_col_name.lower() or e_meta != s_meta:
            field_kind = (
                "typed_aliases"
                if (_is_typed(s_meta) or _is_typed(e_meta))
                else "aliases"
            )
            raise EvalInputError(
                f"Source run {label} {error_prefix} {field_kind} differ from dataset (alias '{alias_name}')"
            )

    changes: list[dict[str, Any]] = []
    for alias_name, (e_col_name, e_meta) in expected_bindings.items():
        if alias_name in saved_bindings:
            continue
        if alias_name in saved_col_names:
            raise EvalInputError(
                f"Source run {label} {error_prefix} aliases collide with saved column '{alias_name}'"
            )
        if _is_typed(e_meta):
            changes.append(
                {
                    "case_id": case_id,
                    "oracle_id": oracle_id,
                    "column": e_col_name,
                    "field": "typed_alias_added",
                    "alias": alias_name,
                    **e_meta,
                }
            )
        else:
            changes.append(
                {
                    "case_id": case_id,
                    "oracle_id": oracle_id,
                    "column": e_col_name,
                    "field": "alias_added",
                    "alias": alias_name,
                }
            )
    return changes


def _validate_legacy_oracle_columns(
    case_id: str,
    oracle: OracleQuery,
    label: str,
    saved_columns: Any,
) -> list[dict[str, Any]]:
    if (
        not isinstance(saved_columns, list)
        or len(saved_columns) != len(oracle.columns)
        or not all(isinstance(col, dict) for col in saved_columns)
    ):
        raise EvalInputError(
            f"Source run {label} saved oracle schema differs from dataset"
        )
    expected_columns = [
        {"name": col.name, "type": col.type, "scale": col.scale}
        for col in oracle.columns
    ]
    normalized_saved = [
        {
            "name": col.get("name"),
            "type": col.get("type"),
            "scale": col.get("scale"),
        }
        for col in saved_columns
    ]
    if normalized_saved != expected_columns:
        raise EvalInputError(
            f"Source run {label} saved oracle schema differs from dataset"
        )
    ratios_by_name = {ratio.name.lower(): ratio for ratio in oracle.derived_ratios}
    changes: list[dict[str, Any]] = []
    for s_col, e_col in zip(saved_columns, oracle.columns, strict=True):
        s_unit = s_col.get("unit")
        if s_unit != e_col.unit:
            ratio = ratios_by_name.get(e_col.name.lower())
            if not (
                s_unit is None
                and e_col.unit is not None
                and ratio is not None
                and ratio.unit == e_col.unit
            ):
                raise EvalInputError(
                    f"Source run {label} saved oracle unit differs from dataset"
                )
            changes.append(
                {
                    "case_id": case_id,
                    "oracle_id": oracle.id,
                    "column": e_col.name,
                    "field": "unit",
                    "from": s_unit,
                    "to": e_col.unit,
                }
            )
        for display_field in ("display_unit", "display_scale"):
            s_val = s_col.get(display_field)
            e_val = getattr(e_col, display_field)
            if s_val != e_val:
                if not (s_val is None and e_val is not None):
                    raise EvalInputError(
                        f"Source run {label} saved oracle {display_field} differs from dataset"
                    )
                changes.append(
                    {
                        "case_id": case_id,
                        "oracle_id": oracle.id,
                        "column": e_col.name,
                        "field": display_field,
                        "from": s_val,
                        "to": e_val,
                    }
                )
    saved_cols_aliases = [
        (
            e_col.name,
            _parse_saved_alias_entries(
                s_col.get("aliases"),
                label,
                error_prefix="saved oracle",
            ),
        )
        for s_col, e_col in zip(saved_columns, oracle.columns, strict=True)
    ]
    expected_cols_aliases = [
        (e_col.name, _normalize_column_aliases(e_col)) for e_col in oracle.columns
    ]
    changes.extend(
        _validate_oracle_alias_bindings(
            case_id,
            oracle.id,
            label,
            saved_cols_aliases,
            expected_cols_aliases,
            error_prefix="saved oracle",
        )
    )
    return changes


def _validate_rescore_oracles(
    source_name: str,
    present_cases: list[EvalCase],
    oracle_results: Any,
) -> tuple[str, list[dict[str, Any]]]:
    if not isinstance(oracle_results, list):
        raise EvalInputError(
            f"Source run {source_name} oracle-results.json must contain a list of results"
        )
    present_case_ids = {case.id for case in present_cases}
    seen_keys: set[tuple[str, str]] = set()
    saved_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for entry in oracle_results:
        if not isinstance(entry, dict):
            raise EvalInputError(
                f"Source run {source_name} has a non-object oracle-result entry"
            )
        case_id = entry.get("case_id")
        oracle_id = entry.get("oracle_id")
        if (
            not isinstance(case_id, str)
            or not case_id
            or not isinstance(oracle_id, str)
            or not oracle_id
        ):
            raise EvalInputError(
                f"Source run {source_name} has an oracle-result entry missing case_id/oracle_id"
            )
        key = (case_id, oracle_id)
        if key in seen_keys:
            raise EvalInputError(
                f"Source run {source_name} has duplicate oracle-result entries for {case_id}/{oracle_id}"
            )
        seen_keys.add(key)
        if case_id in present_case_ids:
            saved_by_key[key] = entry

    modes: set[str] = set()
    calibration_changes: list[dict[str, Any]] = []
    for case in present_cases:
        for oracle in case.oracle_queries:
            saved = saved_by_key.get((case.id, oracle.id))
            label = f"{source_name} {case.id}/{oracle.id}"
            if saved is None:
                raise EvalInputError(
                    f"Source run {source_name} is missing saved oracle result for {case.id}/{oracle.id}"
                )
            saved_sql = saved.get("sql")
            if not isinstance(saved_sql, str) or saved_sql != oracle.sql:
                raise EvalInputError(
                    f"Source run {label} saved oracle SQL is missing or differs from dataset"
                )
            if saved.get("date_role") != oracle.date_role:
                raise EvalInputError(
                    f"Source run {label} saved oracle date_role differs from dataset"
                )
            rows = _verify_saved_oracle_rows(label, oracle, saved)
            expected_spec = _oracle_execution_spec(oracle)
            expected_sha = _oracle_spec_sha256(expected_spec)
            if "oracle_spec" in saved or "oracle_spec_sha256" in saved:
                saved_spec = saved.get("oracle_spec")
                saved_sha = saved.get("oracle_spec_sha256")
                if (
                    not isinstance(saved_spec, dict)
                    or not isinstance(saved_sha, str)
                    or saved_sha != _oracle_spec_sha256(saved_spec)
                ):
                    raise EvalInputError(
                        f"Source run {label} oracle_spec differs from dataset"
                    )
                if saved_spec == expected_spec and saved_sha == expected_sha:
                    modes.add("full_spec")
                else:
                    oracle_cal_changes = _check_compatible_oracle_calibration(
                        case.id, oracle.id, label, saved_spec, expected_spec, oracle
                    )
                    if oracle_cal_changes:
                        calibration_changes.extend(oracle_cal_changes)
                        modes.add("compatible_calibration")
                    else:
                        modes.add("full_spec")
                continue
            if oracle.rank_limit is not None:
                raise EvalInputError(
                    f"Source run {label} legacy oracle cannot be rescored with rank_limit={oracle.rank_limit}"
                )
            calibration_changes.extend(
                _validate_legacy_oracle_columns(
                    case.id, oracle, label, saved.get("columns")
                )
            )
            derived_names = {ratio.name.lower() for ratio in oracle.derived_ratios}
            expected_proj = len(
                [col for col in oracle.columns if col.name.lower() not in derived_names]
            )
            actual_proj = _sql_explicit_projection_count(oracle.sql)
            if actual_proj is not None and actual_proj != expected_proj:
                raise EvalInputError(
                    f"Source run {label} oracle SQL projection count differs from non-derived columns"
                )
            _verify_saved_derived_ratios(label, oracle, rows)
            modes.add("legacy_sql_schema_verified")

    if not modes:
        mode = "none"
    elif modes == {"full_spec", "compatible_calibration"}:
        mode = "compatible_calibration"
    elif len(modes) == 1:
        mode = next(iter(modes))
    else:
        mode = "mixed"
    return mode, calibration_changes


def _oracle_spec_diff(
    present_cases: list[EvalCase],
    saved_results: Any,
    fresh_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    present_ids = {case.id for case in present_cases}
    saved_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    if isinstance(saved_results, list):
        for entry in saved_results:
            if isinstance(entry, dict) and entry.get("case_id") in present_ids:
                saved_by_key[
                    (str(entry.get("case_id")), str(entry.get("oracle_id")))
                ] = entry
    fresh_by_key = {
        (str(entry["case_id"]), str(entry["oracle_id"])): entry
        for entry in fresh_results
        if entry.get("case_id") in present_ids
    }
    diffs: list[dict[str, Any]] = []
    for key in sorted(set(saved_by_key) | set(fresh_by_key)):
        case_id, oracle_id = key
        saved = saved_by_key.get(key)
        fresh = fresh_by_key.get(key)
        if saved is None and fresh is not None:
            diffs.append(
                {
                    "case_id": case_id,
                    "oracle_id": oracle_id,
                    "change": "added",
                    "new_oracle_spec_sha256": fresh.get("oracle_spec_sha256"),
                }
            )
        elif fresh is None and saved is not None:
            diffs.append(
                {
                    "case_id": case_id,
                    "oracle_id": oracle_id,
                    "change": "removed",
                    "previous_oracle_spec_sha256": saved.get("oracle_spec_sha256"),
                }
            )
        elif saved is not None and fresh is not None:
            saved_sql = saved.get("sql")
            fresh_sql = fresh.get("sql")
            saved_sha = saved.get("oracle_spec_sha256")
            fresh_sha = fresh.get("oracle_spec_sha256")
            if (
                saved_sql != fresh_sql
                or saved.get("date_role") != fresh.get("date_role")
                or saved_sha != fresh_sha
            ):
                diffs.append(
                    {
                        "case_id": case_id,
                        "oracle_id": oracle_id,
                        "change": "modified",
                        "sql_changed": saved_sql != fresh_sql,
                        "date_role_changed": saved.get("date_role")
                        != fresh.get("date_role"),
                        "previous_sql_sha256": (
                            hashlib.sha256(saved_sql.encode("utf-8")).hexdigest()
                            if isinstance(saved_sql, str)
                            else None
                        ),
                        "new_sql_sha256": (
                            hashlib.sha256(fresh_sql.encode("utf-8")).hexdigest()
                            if isinstance(fresh_sql, str)
                            else None
                        ),
                        "previous_oracle_spec_sha256": saved_sha,
                        "new_oracle_spec_sha256": fresh_sha,
                    }
                )
    return diffs


def rescore_runs(
    dataset_path: Path,
    source_run_dirs: list[Path],
    output_dir: Path,
    *,
    run_label: str | None = None,
    case_ids: list[str] | None = None,
    recompute_oracles: bool = False,
    db_path: Path | None = None,
) -> Path:
    if not source_run_dirs:
        raise EvalInputError("At least one --source-run-dir is required for --rescore")
    if recompute_oracles and db_path is None:
        raise EvalInputError(
            "--db-path is required when --recompute-oracles is enabled"
        )
    dataset_path = dataset_path.resolve()
    dataset = load_dataset(dataset_path)
    output_base = output_dir.resolve()
    resolved_sources = [path.resolve() for path in source_run_dirs]
    for source_dir in resolved_sources:
        if output_base == source_dir or output_base.is_relative_to(source_dir):
            raise EvalInputError(
                "Rescore output directory must not overwrite a source run directory"
            )
    rescore_id = (
        f"rescore-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(4)}"
    )
    rescore_dir = output_base / rescore_id

    scorer_hash = sha256_file(Path(__file__).resolve())
    dataset_hash = sha256_file(dataset_path)
    cases = selected_cases(dataset, case_ids)
    selected_ids = {case.id for case in cases}

    fresh_row_counts: dict[str, int] | None = None
    fresh_oracle_results: list[dict[str, Any]] | None = None
    fresh_source_hash: str | None = None
    if recompute_oracles and db_path is not None:
        fresh_row_counts, fresh_oracle_results, fresh_source_hash = _run_oracles(
            dataset, cases, db_path.resolve()
        )

    source_runs_meta: list[dict[str, Any]] = []
    run_summaries: list[dict[str, Any]] = []
    rescored_by_run: dict[str, list[dict[str, Any]]] = {}
    all_changes: list[dict[str, Any]] = []

    for source_dir in resolved_sources:
        before_hashes = _run_artifact_hashes(source_dir)
        source_manifest = json.loads(
            (source_dir / "manifest.json").read_text(encoding="utf-8")
        )
        source_summary = json.loads(
            (source_dir / "summary.json").read_text(encoding="utf-8")
        )
        source_observations = json.loads(
            (source_dir / "observations.json").read_text(encoding="utf-8")
        )
        oracle_payload = json.loads(
            (source_dir / "oracle-results.json").read_text(encoding="utf-8")
        )
        if oracle_payload.get("source_sha256") != dataset.expected_source_sha256:
            raise EnvironmentError(
                f"Source run {source_dir.name} warehouse SHA-256 differs from dataset golden source"
            )
        if oracle_payload.get("row_counts") != dataset.row_counts:
            raise EnvironmentError(
                f"Source run {source_dir.name} row counts differ from dataset golden source"
            )
        source_run_id = str(source_manifest.get("run_id") or source_dir.name)
        previous_by_case = {
            item["case_id"]: copy.deepcopy(item.get("numeric_verdicts"))
            for item in source_observations
            if isinstance(item, dict) and item.get("case_id") in selected_ids
        }
        rescored_observations = copy.deepcopy(
            [
                item
                for item in source_observations
                if isinstance(item, dict) and item.get("case_id") in selected_ids
            ]
        )
        present_case_ids = {item["case_id"] for item in rescored_observations}
        present_cases = [case for case in cases if case.id in present_case_ids]

        calibration_changes: list[dict[str, Any]] = []
        oracle_spec_changes: list[dict[str, Any]] = []
        if recompute_oracles:
            assert fresh_oracle_results is not None
            oracle_validation_mode = "recomputed_from_warehouse"
            oracle_spec_changes = _oracle_spec_diff(
                present_cases, oracle_payload.get("results", []), fresh_oracle_results
            )
            active_oracle_results = fresh_oracle_results
        else:
            if (
                not isinstance(source_summary, dict)
                or source_summary.get("oracle_status") != "passed"
            ):
                raise EvalInputError(
                    f"Source run {source_dir.name} oracle_status is not 'passed'"
                )
            oracle_validation_mode, calibration_changes = _validate_rescore_oracles(
                source_dir.name, present_cases, oracle_payload.get("results", [])
            )
            active_oracle_results = oracle_payload.get("results", [])

        _score_numeric_observations(
            present_cases, rescored_observations, active_oracle_results
        )
        case_summaries: list[dict[str, Any]] = []
        for item in rescored_observations:
            cid = item["case_id"]
            previous_verdicts = previous_by_case.get(cid)
            new_verdicts = item.get("numeric_verdicts")
            changed = previous_verdicts != new_verdicts
            entry = {
                "case_id": cid,
                "changed": changed,
                "previous_numeric_verdicts": previous_verdicts,
                "rescored_numeric_verdicts": new_verdicts,
                "selected_date_role": item.get("selected_date_role"),
                "date_role_evidence": item.get("date_role_evidence"),
                "artifact_coverage": item.get("artifact_coverage"),
            }
            case_summaries.append(entry)
            if changed:
                all_changes.append({"source_run_id": source_run_id, **entry})
        after_hashes = _run_artifact_hashes(source_dir)
        if after_hashes != before_hashes:
            raise EnvironmentError(
                f"Source run {source_dir.name} artifacts changed during rescore"
            )
        source_runs_meta.append(
            {
                "run_id": source_run_id,
                "source_dir": source_dir.name,
                "source_dataset_sha256": source_manifest.get("dataset_sha256"),
                "source_app_source_sha256": source_manifest.get("app_source_sha256"),
                "source_warehouse_sha256": source_manifest.get("warehouse_sha256"),
                "source_git_commit": source_manifest.get("git_commit"),
                "oracle_validation_mode": oracle_validation_mode,
                "calibration_changes": calibration_changes,
                "oracle_spec_changes": oracle_spec_changes,
                "input_file_sha256": before_hashes,
            }
        )
        run_summaries.append(
            {
                "source_run_id": source_run_id,
                "oracle_validation_mode": oracle_validation_mode,
                "calibration_changes": calibration_changes,
                "oracle_spec_changes": oracle_spec_changes,
                "cases": case_summaries,
            }
        )
        rescored_by_run[source_run_id] = rescored_observations

    manifest = {
        "schema_version": SCORER_SCHEMA_VERSION,
        "rescore_run_id": rescore_id,
        "run_label": run_label,
        "created_at": datetime.now(UTC).isoformat(),
        "scorer_version": SCORER_VERSION,
        "scorer_sha256": scorer_hash,
        "dataset": dataset_path.name,
        "dataset_schema_version": dataset.schema_version,
        "dataset_sha256": dataset_hash,
        "split": dataset.split,
        "recomputed_oracles": recompute_oracles,
        "input_run_ids": [item["run_id"] for item in source_runs_meta],
        "source_runs": source_runs_meta,
        "raw_artifacts_modified": False,
    }
    summary = {
        "schema_version": SCORER_SCHEMA_VERSION,
        "rescore_run_id": rescore_id,
        "scorer_version": SCORER_VERSION,
        "scorer_sha256": scorer_hash,
        "dataset_schema_version": dataset.schema_version,
        "dataset_sha256": dataset_hash,
        "recomputed_oracles": recompute_oracles,
        "input_run_ids": [item["run_id"] for item in source_runs_meta],
        "changes_count": len(all_changes),
        "changes": all_changes,
        "runs": run_summaries,
        "raw_artifacts_modified": False,
    }
    rescore_dir.mkdir(parents=True, exist_ok=False)
    _atomic_json(rescore_dir / "rescore-manifest.json", manifest)
    _atomic_json(rescore_dir / "rescore-summary.json", summary)
    _atomic_json(rescore_dir / "rescored-observations.json", rescored_by_run)
    if recompute_oracles and fresh_oracle_results is not None:
        _atomic_json(
            rescore_dir / "rescored-oracle-results.json",
            {
                "source_sha256": fresh_source_hash,
                "row_counts": fresh_row_counts,
                "results": fresh_oracle_results,
            },
        )
    return rescore_dir


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--db-path", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight", action="store_true")
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--rescore", action="store_true")
    parser.add_argument("--recompute-oracles", action="store_true")
    parser.add_argument("--source-run-dir", action="append", type=Path, default=[])
    parser.add_argument("--route", choices=("full",), default="full")
    parser.add_argument("--case-ids", action="append", default=[])
    parser.add_argument("--run-label")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--startup-timeout", type=int, default=60)
    parser.add_argument("--case-timeout", type=int, default=180)
    parser.add_argument("--shutdown-timeout", type=int, default=10)
    parser.add_argument("--allow-holdout-live", action="store_true")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--worker-root", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--events", type=Path, help=argparse.SUPPRESS)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.repeat < 1 or any(
        timeout < 1
        for timeout in (args.startup_timeout, args.case_timeout, args.shutdown_timeout)
    ):
        parser.error("repeat and timeout values must be positive")
    if args.worker:
        if not args.worker_root or not args.events:
            parser.error("worker mode requires internal storage paths")
        return _worker_cli(args)
    if not args.dataset.is_file():
        parser.error("dataset file does not exist")
    if (not args.rescore or args.recompute_oracles) and args.db_path is None:
        parser.error(
            "--db-path is required for --preflight, --live, and --recompute-oracles"
        )
    try:
        if args.rescore:
            rescore_dir = rescore_runs(
                args.dataset,
                args.source_run_dir,
                args.output_dir or DEFAULT_OUTPUT,
                run_label=args.run_label,
                case_ids=args.case_ids or None,
                recompute_oracles=args.recompute_oracles,
                db_path=args.db_path,
            )
            print(f"Rescore artifacts: {rescore_dir}")
            return 0
        dataset = load_dataset(args.dataset)
        selected_cases(dataset, args.case_ids)
        if args.live and dataset.split == "holdout" and not args.allow_holdout_live:
            raise EvalInputError(
                "Live holdout is disabled unless --allow-holdout-live is explicit"
            )
        for index in range(args.repeat):
            label = args.run_label
            if args.repeat > 1:
                args.run_label = f"{label or 'run'}-{index + 1}"
            run_dir, code = run_once(args, args.dataset.resolve(), dataset)
            print(f"Run artifacts: {run_dir}")
            args.run_label = label
            if code:
                return code
        return 0
    except (EnvironmentError, EvalInputError) as exc:
        print(f"Gate 0 runner stopped: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1 if isinstance(exc, EnvironmentError) else 2


if __name__ == "__main__":
    raise SystemExit(main())
