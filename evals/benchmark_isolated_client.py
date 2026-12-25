"""Opt-in, isolated API client for future benchmark runs. Offline scoring never imports the app.

The worker uses the application over an in-process ASGI transport. Pending approvals
are returned to the evaluator and are never implicitly approved.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import os
import secrets
import shutil
import sys
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from evals.benchmark_evidence import BoundAgentResponse, file_sha256
from evals.self_service_worker import _worker_env, sanitize
from src.models.rbac import UserContext, UserRole

_MARKER = "BENCHMARK_MESSAGE:"


def _send(stream: Any, value: dict[str, Any]) -> None:
    stream.write(_MARKER + json.dumps(value, ensure_ascii=True, default=str) + "\n")
    stream.flush()


async def _worker(work: Path) -> int:
    # Only this explicitly requested worker imports the application.
    import dotenv

    dotenv.load_dotenv = lambda *args, **kwargs: False  # type: ignore[assignment]
    from httpx import ASGITransport, AsyncClient

    from evals.self_service_runner import _code_fingerprint
    from evals.self_service_worker import _validate_worker_storage
    from src.config import get_settings

    settings = get_settings()
    _validate_worker_storage(settings, work)
    source_hash, _ = _code_fingerprint()
    from src.api.main import app

    protocol = sys.stdout
    sessions: dict[str, tuple[str, str | None]] = {}
    with contextlib.redirect_stdout(sys.stderr):
        async with (
            app.router.lifespan_context(app),
            AsyncClient(
                transport=ASGITransport(app=app), base_url="http://benchmark.local"
            ) as client,
        ):
            prefix = settings.api_prefix.rstrip("/")
            registration = await client.post(
                f"{prefix}/auth/register",
                json={
                    "email": f"benchmark-{secrets.token_hex(12)}@example.com",
                    "password": secrets.token_urlsafe(32),
                    "full_name": "Benchmark Analyst",
                },
            )
            registration.raise_for_status()
            headers = {"Authorization": f"Bearer {registration.json()['access_token']}"}
            _send(protocol, {"ready": True})
            while line := await asyncio.to_thread(sys.stdin.readline):
                try:
                    request = json.loads(line)
                    logical_session = request["session_id"]
                    if logical_session not in sessions:
                        conversation = await client.post(
                            f"{prefix}/conversations", json={}, headers=headers
                        )
                        conversation.raise_for_status()
                        sessions[logical_session] = (conversation.json()["id"], None)
                    session, reference = sessions[logical_session]
                    turn_id = str(uuid.uuid4())
                    payload = {
                        "question": request["question"],
                        "session_id": session,
                        "turn_id": turn_id,
                    }
                    if reference:
                        payload["reference_turn_id"] = reference
                    response = await client.post(
                        f"{prefix}/query/ask", json=payload, headers=headers
                    )
                    response.raise_for_status()
                    result = response.json()
                    if result.get("session_id") != session:
                        raise ValueError("response_session_conflict")
                    result["source_version"] = f"code-sha256:{source_hash}"
                    sessions[logical_session] = (session, turn_id)
                    secrets_to_mask = [
                        os.environ.get(key, "")
                        for key in (
                            "OPENAI_API_KEY",
                            "GEMINI_API_KEY",
                            "GOOGLE_API_KEY",
                            "DEEPSEEK_API_KEY",
                            "MISTRAL_API_KEY",
                        )
                    ]
                    _send(protocol, {
                        "response": sanitize(result, secrets_to_mask),
                        "logical_session_id": logical_session,
                        "physical_session_id": session,
                    })
                except (ValueError, KeyError, TypeError) as exc:
                    _send(protocol, {"error": type(exc).__name__})
    return 0


@asynccontextmanager
async def isolated_client(
    warehouse: Path, reference_date: date | None = None
) -> AsyncIterator[Any]:
    """Start a fresh worker only after an explicit live invocation by the caller."""
    from evals.self_service_runner import _read_provider_config

    provider_env, _ = _read_provider_config(reference_date)
    with TemporaryDirectory(prefix="benchmark-agent-") as directory:
        work = Path(directory).resolve()
        copied = work / "tpch.duckdb"
        shutil.copyfile(warehouse, copied)
        if file_sha256(copied) != file_sha256(warehouse):
            raise ValueError("warehouse_copy_hash_mismatch")
        env = _worker_env(work, provider_env)
        for key in ("C03_REQUEST_LEDGER", "C03_BATCH_ID", "C03_REQUEST_LIMIT"):
            env.pop(key, None)
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-B",
            "-m",
            "evals.benchmark_isolated_client",
            "--worker",
            str(work),
            cwd=work,
            env=env,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )

        async def receive() -> dict[str, Any]:
            assert process.stdout is not None
            while line := await asyncio.wait_for(
                process.stdout.readline(), timeout=180
            ):
                decoded = line.decode("utf-8", errors="replace")
                if decoded.startswith(_MARKER):
                    return json.loads(decoded[len(_MARKER) :])
            raise OSError("isolated_worker_stopped")

        bindings: dict[str, str] = {}

        async def ask(
            *, question: str, user_context: UserContext, session_id: str
        ) -> BoundAgentResponse:
            if user_context.role != UserRole.ANALYST:
                raise ValueError("isolated_client_requires_analyst")
            assert process.stdin is not None
            process.stdin.write(
                (
                    json.dumps({"question": question, "session_id": session_id}) + "\n"
                ).encode()
            )
            await process.stdin.drain()
            message = await receive()
            if "response" not in message:
                raise OSError("isolated_worker_request_failed")
            return bind_response(message, session_id, bindings)

        try:
            if not (await receive()).get("ready"):
                raise OSError("isolated_worker_not_ready")
            yield ask
        finally:
            if process.stdin:
                process.stdin.close()
            try:
                await asyncio.wait_for(process.wait(), timeout=10)
            except TimeoutError:
                process.kill()
                await process.wait()


def bind_response(
    message: dict[str, Any], logical_session_id: str, bindings: dict[str, str]
) -> BoundAgentResponse:
    """Validate the worker's session mapping and reject cross-session reuse."""
    response = message.get("response")
    physical = message.get("physical_session_id")
    if (
        not isinstance(response, dict)
        or not isinstance(physical, str)
        or not physical
        or message.get("logical_session_id") != logical_session_id
        or response.get("session_id") != physical
        or bindings.get(logical_session_id, physical) != physical
        or any(key != logical_session_id and value == physical for key, value in bindings.items())
    ):
        raise OSError("isolated_worker_session_conflict")
    bindings[logical_session_id] = physical
    return BoundAgentResponse(response, logical_session_id, physical)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", required=True, type=Path)
    args = parser.parse_args()
    if (
        not args.worker.is_dir()
        or Path(os.environ.get("DUCKDB_PATH", "")).resolve().parent
        != args.worker.resolve()
    ):
        raise ValueError("invalid_worker_root")
    raise SystemExit(asyncio.run(_worker(args.worker.resolve())))


if __name__ == "__main__":
    main()
