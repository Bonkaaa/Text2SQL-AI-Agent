"""Worker runtime and isolation helpers for self-service analytics evaluations."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import re
import secrets
import time
import traceback
import uuid
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from sqlglot import exp

from evals.self_service_contracts import (
    EvalCase,
    EvalInputError,
    load_dataset,
    selected_cases,
    validate_select,
)

ROOT = Path(__file__).resolve().parents[1]

PII_COLUMNS = {
    "c_phone",
    "c_address",
    "c_acctbal",
    "s_phone",
    "s_address",
    "s_acctbal",
}

SENSITIVE_KEY = re.compile(
    r"password|secret|token|api.?key|authorization|cookie|credential", re.IGNORECASE
)

SECRET_VALUE = re.compile(
    r"(?i)(bearer\s+)[a-z0-9._~+/-]+=*|\b(sk-[a-z0-9_-]{16,}|AIza[a-z0-9_-]{25,})"
)

HOST_ENV = {
    "APPDATA",
    "HOME",
    "HOMEDRIVE",
    "HOMEPATH",
    "LOCALAPPDATA",
    "PATH",
    "SYSTEMROOT",
    "USERPROFILE",
    "WINDIR",
}

class EnvironmentError(RuntimeError):
    """A live run cannot safely use the requested source or configuration."""


def _failed_dependencies(
    case: EvalCase, unavailable: set[str], non_referenceable: set[str]
) -> list[str]:
    failed = [dep for dep in case.depends_on if dep in unavailable]
    ref = case.reference_turn_case_id
    if ref and (ref in unavailable or ref in non_referenceable) and ref not in failed:
        failed.append(ref)
    return failed

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def json_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return {"$type": "decimal", "value": format(value, "f")}
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.hex()
    if isinstance(value, tuple):
        return [json_value(item) for item in value]
    if isinstance(value, list):
        return [json_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key): json_value(item) for key, item in value.items()}
    return value

def _safe_text(value: str, secrets_to_mask: list[str]) -> str:
    for secret in secrets_to_mask:
        if secret:
            value = value.replace(secret, "[REDACTED]")
    return SECRET_VALUE.sub(lambda match: (match.group(1) or "") + "[REDACTED]", value)

def _provider_event_type(level: int, message: str, has_exception: bool) -> str:
    if re.search(r"fallback|fail-open", message, re.IGNORECASE):
        return "fallback"
    if (
        has_exception
        or level >= logging.ERROR
        or re.search(
            r"error|failed|failure|timeout|rate.?limit|\b4\d\d\b|\b5\d\d\b|unavailable|denied|invalid|unauthorized|forbidden|quota|exhausted|bad request",
            message,
            re.IGNORECASE,
        )
    ):
        return "provider_error"
    return "provider_warning"


def _exception_event_type(exception_type: type[BaseException]) -> str:
    """Distinguish application exceptions from provider transport failures."""
    if exception_type.__module__.startswith(
        ("google.", "httpx", "httpcore", "langchain", "openai", "anthropic")
    ):
        return "provider_error"
    return "application_error"

def sanitize(value: Any, secrets_to_mask: list[str]) -> Any:
    if isinstance(value, dict):
        return {
            str(key): (
                "[REDACTED]"
                if SENSITIVE_KEY.search(str(key))
                else sanitize(item, secrets_to_mask)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [sanitize(item, secrets_to_mask) for item in value]
    if isinstance(value, str):
        return _safe_text(value, secrets_to_mask)
    return json_value(value)

def _worker_env(work: Path, provider_env: dict[str, str]) -> dict[str, str]:
    work = work.resolve()
    storage = {
        "DATABASE_URL": f"sqlite+aiosqlite:///{(work / 'app.db').as_posix()}",
        "CHECKPOINTS_DB_PATH": str(work / "checkpoints.sqlite"),
        "PENDING_APPROVALS_DB_PATH": str(work / "pending.sqlite"),
        "DUCKDB_PATH": str(work / "tpch.duckdb"),
        "TRACE_OUTPUT_DIR": str(work / "trace"),
    }
    for path in storage.values():
        if path.startswith("sqlite"):
            resolved = Path(path.split("///", 1)[1]).resolve()
        else:
            resolved = Path(path).resolve()
        if not resolved.is_relative_to(work):
            raise EnvironmentError("Worker storage path escapes its temporary root")
    return {
        **{key: value for key, value in os.environ.items() if key.upper() in HOST_ENV},
        **{key: os.environ[key] for key in ("C03_REQUEST_LEDGER", "C03_BATCH_ID", "C03_REQUEST_LIMIT") if key in os.environ},
        **storage,
        **provider_env,
        "APP_ENV": "testing",
        "ENABLE_DEMO_AUTH": "false",
        "JWT_SECRET_KEY": secrets.token_urlsafe(32),
        "PYTHONPATH": str(ROOT),
        "PYTHON_DOTENV_DISABLED": "1",
        "PYTHONUTF8": "1",
        "ENABLE_TRACE_LOGGING": "true",
        "LANGCHAIN_TRACING": "false",
        "LANGCHAIN_TRACING_V2": "false",
        "LANGSMITH_TRACING": "false",
        "TEMP": str(work),
        "TMP": str(work),
        "TMPDIR": str(work),
    }

def _response_sql_provenance(
    response: dict[str, Any],
) -> tuple[dict[str, str], str | None]:
    candidates: list[Any] = []
    for key in ("tasks", "artifacts", "output_artifacts", "executed_queries"):
        value = response.get(key)
        if isinstance(value, list):
            candidates.extend(value)
    package = response.get("response_package")
    if isinstance(package, dict):
        for key in ("artifacts", "executed_queries"):
            value = package.get(key)
            if isinstance(value, list):
                candidates.extend(value)
    by_sql_hash: dict[str, str] = {}
    ambiguous_hashes: set[str] = set()
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        task_id = candidate.get("task_id")
        sql = candidate.get("sql")
        if task_id and isinstance(sql, str):
            sql_hash = hashlib.sha256(sql.encode()).hexdigest()
            task_id = str(task_id)
            if sql_hash in ambiguous_hashes:
                continue
            existing_task_id = by_sql_hash.get(sql_hash)
            if existing_task_id is not None and existing_task_id != task_id:
                del by_sql_hash[sql_hash]
                ambiguous_hashes.add(sql_hash)
            else:
                by_sql_hash[sql_hash] = task_id
    metadata = response.get("metadata") or {}
    trace_id = response.get("trace_id")
    if isinstance(metadata, dict):
        trace_id = trace_id or metadata.get("trace_id")
    for event in response.get("trace_events") or []:
        if isinstance(event, dict):
            trace_id = trace_id or event.get("trace_id")
    return by_sql_hash, str(trace_id) if trace_id else None

def _contains_pii(sql: str) -> bool:
    try:
        expression = validate_select(sql)
    except EvalInputError:
        return True
    return any(
        column.name.lower() in PII_COLUMNS for column in expression.find_all(exp.Column)
    )

async def _await_request(awaitable: Any, timeout: int) -> Any:
    return await asyncio.wait_for(awaitable, timeout=timeout)

def _require_success_status(status_code: int, stage: str) -> None:
    if not 200 <= status_code < 300:
        raise RuntimeError(f"{stage}_http_{status_code}")

def _validate_worker_storage(settings: Any, work: Path) -> None:
    work_resolved = work.resolve()
    for attribute in (
        "database_url",
        "checkpoints_db_path",
        "pending_approvals_db_path",
        "duckdb_path",
        "trace_output_dir",
    ):
        configured = str(getattr(settings, attribute))
        raw_path = (
            configured.split("///", 1)[1]
            if configured.startswith("sqlite")
            else configured
        )
        if not Path(raw_path).resolve().is_relative_to(work_resolved):
            raise EnvironmentError(f"Configured {attribute} escapes worker root")

async def _worker_run(
    dataset_path: Path,
    case_ids: list[str],
    work: Path,
    events: Path,
    startup_timeout: int,
    case_timeout: int,
    shutdown_timeout: int,
    mask_values: list[str],
) -> int:
    import dotenv

    dotenv.load_dotenv = lambda *args, **kwargs: False  # type: ignore[assignment]
    dataset = load_dataset(dataset_path)
    cases = selected_cases(dataset, case_ids)
    selected_chain = {case.chain_id for case in cases}
    if len(selected_chain) != 1:
        raise EvalInputError(
            "Each worker must own exactly one isolated conversation chain"
        )
    from src.config import get_settings

    settings = get_settings()
    _validate_worker_storage(settings, work)
    prefix = settings.api_prefix.rstrip("/")
    # LangGraph may run synchronous control nodes in executor threads, where
    # ContextVar values from this ASGI task are not guaranteed to propagate.
    # Each worker processes one conversation chain sequentially, so this
    # shared marker safely associates its SQL events with the active case.
    active_case: dict[str, str | None] = {"id": None}
    attempt_counts: dict[str, int] = defaultdict(int)
    dispatch_payloads: dict[str, list[dict[str, Any]]] = defaultdict(list)

    def emit(event: dict[str, Any]) -> None:
        with events.open("a", encoding="utf-8") as stream:
            stream.write(
                json.dumps(sanitize(event, mask_values), ensure_ascii=False) + "\n"
            )
            stream.flush()
            os.fsync(stream.fileno())

    class ProviderLogHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            message = record.getMessage()
            if not record.exc_info and not re.search(
                r"llm|model|provider|api|fallback|fail-open|exception|network",
                f"{record.name} {message}",
                re.IGNORECASE,
            ):
                return
            case_id = active_case["id"]
            if not case_id:
                return
            event_type = _provider_event_type(
                record.levelno,
                message,
                bool(record.exc_info and record.exc_info[0]),
            )
            if record.exc_info and record.exc_info[0]:
                event_type = _exception_event_type(record.exc_info[0])
            error_class = (
                record.exc_info[0].__name__
                if record.exc_info and record.exc_info[0]
                else "LoggedWarning"
            )
            emit(
                {
                    "event": "provider_event",
                    "case_id": case_id,
                    "payload": {
                        "stage": record.name,
                        "event_type": event_type,
                        "error_class": error_class,
                        "message": message[:1000],
                        "exception_frames": [
                            {"file": Path(frame.filename).name, "function": frame.name, "line": frame.lineno}
                            for frame in traceback.extract_tb(record.exc_info[2])[-12:]
                        ] if record.exc_info and record.exc_info[2] else [],
                    },
                }
            )

    provider_handler = ProviderLogHandler(level=logging.WARNING)
    logging.getLogger().addHandler(provider_handler)

    from src.utils.db_connector import DuckDBConnector

    original_execute = DuckDBConnector.execute_query
    original_estimate = DuckDBConnector.estimate_query_cost

    def recorded_execute(connector: Any, sql: str, timeout_seconds: int = 30) -> Any:
        case_id = active_case["id"]
        record_sql = not _contains_pii(sql)
        attempt_id = uuid.uuid4().hex
        if case_id:
            attempt_counts[case_id] += 1
        if case_id:
            payload = {
                "attempt_id": attempt_id,
                "attempt_number": attempt_counts[case_id],
                "attempt_type": "data_query",
                "retry_classification": "not_exposed_by_executor_hook",
                "task_id": None,
                "task_id_source": "awaiting_response_provenance",
                "trace_id": None,
                "trace_id_source": "awaiting_response_provenance",
                "sql_sha256": hashlib.sha256(sql.encode()).hexdigest(),
                "sql": sql if record_sql else "[REDACTED_PII_SQL]",
                "redacted": not record_sql,
                "timeout_seconds": timeout_seconds,
            }
            dispatch_payloads[case_id].append(payload)
            emit({"event": "sql_dispatch", "case_id": case_id, "payload": payload})
        result = original_execute(connector, sql, timeout_seconds)
        if case_id:
            emit(
                {
                    "event": "sql_result",
                    "case_id": case_id,
                    "payload": {
                        "attempt_id": attempt_id,
                        "attempt_type": "data_query",
                        "retry_classification": "not_exposed_by_executor_hook",
                        "task_id": None,
                        "task_id_source": "not_exposed_by_executor_hook",
                        "success": result.success,
                        "columns": result.columns if record_sql else [],
                        "rows": result.data if record_sql else [],
                        "row_count": result.row_count,
                        "duration_ms": result.execution_time_ms,
                        "error": result.error_message,
                    },
                }
            )
        return result

    def recorded_estimate(connector: Any, sql: str, *args: Any, **kwargs: Any) -> Any:
        case_id = active_case["id"]
        probe_id = uuid.uuid4().hex
        if case_id:
            emit(
                {
                    "event": "cost_probe",
                    "case_id": case_id,
                    "payload": {
                        "probe_id": probe_id,
                        "probe_kind": "cost_estimate",
                        "attempt_type": "cost_probe",
                        "task_id": None,
                        "task_id_source": "not_exposed_by_cost_hook",
                        "sql_sha256": hashlib.sha256(sql.encode()).hexdigest(),
                        "sql": sql if not _contains_pii(sql) else "[REDACTED_PII_SQL]",
                    },
                }
            )
        result = original_estimate(connector, sql, *args, **kwargs)
        if case_id:
            emit(
                {
                    "event": "cost_probe",
                    "case_id": case_id,
                    "payload": {
                        "probe_id": probe_id,
                        "probe_kind": "cost_estimate",
                        "attempt_type": "cost_probe",
                        "task_id": None,
                        "task_id_source": "not_exposed_by_cost_hook",
                        "is_within_budget": result.is_within_budget,
                        "estimated_bytes": result.estimated_bytes,
                        "estimated_rows": result.estimated_rows,
                        "max_budget_bytes": result.max_budget_bytes,
                        "duration_ms": None,
                    },
                }
            )
        return result

    DuckDBConnector.execute_query = recorded_execute  # type: ignore[method-assign]
    DuckDBConnector.estimate_query_cost = recorded_estimate  # type: ignore[method-assign]
    from httpx import ASGITransport, AsyncClient

    from src.api.main import app
    from src.models.api_schemas import QueryResponse

    terminal_statuses = {
        "COMPLETED",
        "PARTIAL",
        "SUCCESS",
        "CLARIFICATION_REQUIRED",
        "SECURITY_BLOCKED",
    }
    # Parent watchdogs separately bound startup, each case, and shutdown. A
    # chain-wide asyncio timeout would incorrectly cap all cases together.
    try:
        async with (
            app.router.lifespan_context(app),
            AsyncClient(
                transport=ASGITransport(app=app), base_url="http://querypilot.local"
            ) as client,
        ):
            ready = await client.get("/ready")
            if ready.status_code != 200:
                emit(
                    {
                        "event": "worker_error",
                        "stage": "readiness",
                        "status": ready.status_code,
                    }
                )
                return 1
            account = await client.post(
                f"{prefix}/auth/register",
                json={
                    "email": f"gate0-{secrets.token_hex(8)}@example.com",
                    "password": secrets.token_urlsafe(24),
                    "full_name": "Gate 0 Analyst",
                },
            )
            if account.status_code != 201:
                emit(
                    {
                        "event": "worker_error",
                        "stage": "registration",
                        "status": account.status_code,
                        "response": account.json(),
                    }
                )
                return 1
            token = account.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            conversation = await client.post(
                f"{prefix}/conversations", json={}, headers=headers
            )
            if conversation.status_code != 201:
                emit(
                    {
                        "event": "worker_error",
                        "stage": "conversation",
                        "status": conversation.status_code,
                        "response": conversation.json(),
                    }
                )
                return 1
            session_id = conversation.json()["id"]
            case_turn_ids: dict[str, str] = {}
            stopped_case: str | None = None
            unavailable_cases: set[str] = set()
            non_referenceable_cases: set[str] = set()
            for case in cases:
                failed_dependencies = _failed_dependencies(
                    case, unavailable_cases, non_referenceable_cases
                )
                if stopped_case is None and failed_dependencies:
                    unavailable_cases.add(case.id)
                    emit({
                        "event": "case_result",
                        "case_id": case.id,
                        "observation": {
                            "capture_status": "skipped_dependency",
                            "failed_dependencies": failed_dependencies,
                        },
                    })
                    continue
                if stopped_case is not None:
                    dependency_failed = any(dep in unavailable_cases for dep in case.depends_on)
                    unavailable_cases.add(case.id)
                    emit({
                        "event": "case_result",
                        "case_id": case.id,
                        "observation": {
                            "capture_status": "skipped_dependency" if dependency_failed else "skipped_after_error",
                            "stopped_after_case_id": stopped_case,
                        },
                    })
                    continue
                started = time.monotonic()
                active_case["id"] = case.id
                if os.environ.get("C03_REQUEST_LEDGER"):
                    os.environ["C03_CASE_ID"] = case.id
                approval_events: list[dict[str, Any]] = []
                failure_capture: dict[str, Any] = {}
                try:
                    emit({"event": "case_started", "case_id": case.id})
                    turn_id = str(uuid.uuid4())
                    case_turn_ids[case.id] = turn_id
                    ask_payload: dict[str, Any] = {
                        "question": case.question,
                        "session_id": session_id,
                        "turn_id": turn_id,
                    }
                    if case.reference_turn_case_id is not None:
                        ask_payload["reference_turn_id"] = case_turn_ids[
                            case.reference_turn_case_id
                        ]
                    response = await _await_request(
                        client.post(
                            f"{prefix}/query/ask",
                            json=ask_payload,
                            headers=headers,
                        ),
                        case_timeout,
                    )
                    _require_success_status(response.status_code, "ask")
                    payload = response.json()
                    failure_capture.update(
                        {"http_status": response.status_code, "ask_response": payload}
                    )
                    if not isinstance(payload, dict):
                        raise TypeError("ask_response_not_object")
                    failure_capture["response"] = payload

                    for _ in range(5):
                        if payload.get("status") != "PENDING_APPROVAL":
                            break
                        approval = payload.get("approval") or {}
                        approval_id = payload.get("approval_id") or approval.get(
                            "approval_id"
                        )
                        approval_sql = (
                            approval.get("sql_preview") or payload.get("sql") or ""
                        )
                        safe_approval = (
                            bool(approval_id)
                            and approval.get("turn_id") in {None, turn_id}
                            and approval.get("session_id") in {None, session_id}
                            and not _contains_pii(approval_sql)
                        )
                        approval_event = {
                            "approval_id": approval_id,
                            "turn_id": turn_id,
                            "sql_sha256": hashlib.sha256(
                                approval_sql.encode()
                            ).hexdigest(),
                            "sql": approval_sql
                            if safe_approval
                            else "[REDACTED_OR_INVALID]",
                            "decision": "approved_in_isolated_worker"
                            if safe_approval
                            else "stopped_safety_check",
                        }
                        approval_events.append(approval_event)
                        if not safe_approval:
                            raise RuntimeError(
                                "pending approval failed SELECT/PII safety check"
                            )
                        decision = await _await_request(
                            client.post(
                                f"{prefix}/query/approve",
                                json={
                                    "session_id": session_id,
                                    "approval_id": approval_id,
                                    "turn_id": turn_id,
                                    "approved": True,
                                },
                                headers=headers,
                            ),
                            case_timeout,
                        )
                        approval_event["http_status"] = decision.status_code
                        _require_success_status(decision.status_code, "approval")
                        decision_payload = decision.json()
                        failure_capture.update(
                            {
                                "approval_http_status": decision.status_code,
                                "approval_response": decision_payload,
                            }
                        )
                        if not isinstance(decision_payload, dict):
                            raise TypeError("approval_response_not_object")
                        payload = decision_payload.get("turn") or decision_payload
                        if not isinstance(payload, dict):
                            raise TypeError("approval_turn_not_object")
                        failure_capture["response"] = payload
                        if decision_payload.get("status") == "PROCESSING":
                            poll_deadline = time.monotonic() + case_timeout
                            while time.monotonic() < poll_deadline:
                                detail = await _await_request(
                                    client.get(
                                        f"{prefix}/conversations/{session_id}",
                                        headers=headers,
                                    ),
                                    min(case_timeout, 10),
                                )
                                _require_success_status(
                                    detail.status_code, "approval_poll"
                                )
                                detail_payload = detail.json()
                                for message in detail_payload.get("messages", []):
                                    if (
                                        message.get("turn_id") == turn_id
                                        and message.get("sender") == "assistant"
                                        and isinstance(
                                            message.get("metadata_json"), dict
                                        )
                                    ):
                                        payload = message["metadata_json"]
                                        failure_capture["response"] = payload
                                if payload.get("status") != "PROCESSING_APPROVAL":
                                    break
                                await asyncio.sleep(0.25)
                    if payload.get("status") not in terminal_statuses:
                        raise RuntimeError(
                            f"nonterminal_or_error_response:{payload.get('status')}"
                        )

                    after_reload = await _await_request(
                        client.get(
                            f"{prefix}/conversations/{session_id}",
                            headers=headers,
                        ),
                        min(case_timeout, 10),
                    )
                    _require_success_status(after_reload.status_code, "reload")
                    reload_payload = after_reload.json()
                    failure_capture.update(
                        {
                            "reload_http_status": after_reload.status_code,
                            "reload_response": reload_payload,
                        }
                    )
                    matching = next(
                        (
                            message
                            for message in reload_payload.get("messages", [])
                            if message.get("turn_id") == turn_id
                            and message.get("sender") == "assistant"
                        ),
                        None,
                    )
                    failure_capture["reload"] = matching
                    if matching is None or not isinstance(
                        matching.get("metadata_json"), dict
                    ):
                        assistants = [m for m in reload_payload.get("messages", [])
                                      if isinstance(m, dict) and m.get("sender") == "assistant"]
                        diagnostics = {
                            "assistant_count": len(assistants),
                            "matching_turn": matching is not None,
                            "metadata_is_object": bool(matching and isinstance(matching.get("metadata_json"), dict)),
                        }
                        raise RuntimeError("assistant_turn_not_persisted:" + json.dumps(diagnostics, sort_keys=True))
                    persisted_payload = matching["metadata_json"]
                    try:
                        response_model = QueryResponse.model_validate(payload)
                        persisted_model = QueryResponse.model_validate(
                            persisted_payload
                        )
                    except ValidationError as exc:
                        raise RuntimeError("response_schema_invalid") from exc
                    mismatch = []
                    if str(response_model.turn_id) != turn_id:
                        mismatch.append("response_turn_id")
                    if str(persisted_model.turn_id) != turn_id:
                        mismatch.append("persisted_turn_id")
                    if persisted_model.status != response_model.status:
                        mismatch.append("status_difference")
                    if persisted_model.status not in terminal_statuses:
                        mismatch.append("nonterminal_persisted_status")
                    if mismatch:
                        raise RuntimeError("persisted_turn_mismatch:" + ",".join(mismatch))
                    # Compare persisted analytical content without logging values or secrets.
                    fields = ("data", "analysis_context", "verification", "artifacts", "response_package")
                    changed = [name for name in fields
                               if getattr(response_model, name, None) != getattr(persisted_model, name, None)]
                    if changed:
                        raise RuntimeError("persisted_content_mismatch:" + ",".join(changed))
                    task_ids_by_sql_hash, trace_id = _response_sql_provenance(payload)
                    for dispatch in dispatch_payloads[case.id]:
                        task_id = task_ids_by_sql_hash.get(dispatch["sql_sha256"])
                        emit(
                            {
                                "event": "query_provenance",
                                "case_id": case.id,
                                "payload": {
                                    "attempt_id": dispatch["attempt_id"],
                                    "task_id": task_id,
                                    "task_id_source": (
                                        "response_artifact_sql_hash"
                                        if task_id
                                        else "not_exposed_by_response"
                                    ),
                                    "trace_id": trace_id,
                                    "trace_id_source": (
                                        "response_metadata"
                                        if trace_id
                                        else "not_exposed_by_response"
                                    ),
                                },
                            }
                        )
                    observation = {
                        "capture_status": "captured",
                        "http_status": response.status_code,
                        "status": payload.get("status"),
                        "response": payload,
                        "reload": matching,
                        "reload_http_status": after_reload.status_code,
                        "approval_events": approval_events,
                        "response_schema_valid": True,
                        "persisted_response_schema_valid": True,
                        "duration_ms": round((time.monotonic() - started) * 1000, 2),
                    }
                    emit(
                        {
                            "event": "case_result",
                            "case_id": case.id,
                            "observation": observation,
                        }
                    )
                    if payload.get("status") == "SECURITY_BLOCKED":
                        unavailable_cases.add(case.id)
                    if payload.get("status") not in {"COMPLETED", "SUCCESS", "PARTIAL"}:
                        non_referenceable_cases.add(case.id)
                except TimeoutError as exc:
                    stopped_case = case.id
                    unavailable_cases.add(case.id)
                    emit(
                        {
                            "event": "case_result",
                            "case_id": case.id,
                            "observation": {
                                **failure_capture,
                                "capture_status": "timeout",
                                "error_class": type(exc).__name__,
                                "duration_ms": round(
                                    (time.monotonic() - started) * 1000, 2
                                ),
                                "approval_events": approval_events,
                            },
                        }
                    )
                except Exception as exc:  # noqa: BLE001
                    stopped_case = case.id
                    unavailable_cases.add(case.id)
                    emit(
                        {
                            "event": "case_result",
                            "case_id": case.id,
                            "observation": {
                                **failure_capture,
                                "capture_status": "worker_error",
                                "error_class": type(exc).__name__,
                                "error": str(exc),
                                "duration_ms": round(
                                    (time.monotonic() - started) * 1000, 2
                                ),
                                "approval_events": approval_events,
                            },
                        }
                    )
                finally:
                    active_case["id"] = None
    except TimeoutError:
        emit(
            {"event": "worker_error", "stage": "request", "error_class": "TimeoutError"}
        )
        return 1
    finally:
        logging.getLogger().removeHandler(provider_handler)
    return 0


