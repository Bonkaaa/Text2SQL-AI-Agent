"""Run Phase B and directly related tests without application storage or network access."""

from __future__ import annotations

import os
import socket
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TESTS = (
    "tests/evals/test_benchmark_phase_b.py",
    "tests/evals/test_benchmark_runner.py",
    "tests/evals/test_self_service_runner.py",
)


def main() -> int:
    """Run in a temporary directory without loading the application conftest."""
    original_dir = Path.cwd()
    connect, connect_ex, pair = (
        socket.socket.connect,
        socket.socket.connect_ex,
        socket.socketpair,
    )
    sendto = socket.socket.sendto
    dns = {
        name: getattr(socket, name)
        for name in (
            "getaddrinfo",
            "gethostbyname",
            "gethostbyname_ex",
            "gethostbyaddr",
            "getnameinfo",
        )
    }

    def denied(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("Network access is forbidden in offline tests")

    def internal_pair(*args: Any, **kwargs: Any) -> Any:
        # Windows uses a loopback connection to implement asyncio's internal socket pair.
        socket.socket.connect, socket.socket.connect_ex = connect, connect_ex
        try:
            return pair(*args, **kwargs)
        finally:
            socket.socket.connect = socket.socket.connect_ex = denied

    with TemporaryDirectory(prefix="benchmark-phase-b-tests-") as directory:
        work = Path(directory)
        for name in list(os.environ):
            if name.endswith(("_API_KEY", "_ACCESS_TOKEN", "_AUTH_TOKEN")) or name in {
                "PYTEST_ADDOPTS",
                "PYTEST_PLUGINS",
                "LLM_PROVIDER",
                "C03_REQUEST_LEDGER",
            }:
                os.environ.pop(name, None)
        os.environ.update(
            {
                "PYTHON_DOTENV_DISABLED": "1",
                "LANGCHAIN_TRACING_V2": "false",
                "LANGSMITH_TRACING": "false",
                "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
                "DATABASE_URL": "sqlite+aiosqlite:///:memory:",
                "JWT_SECRET_KEY": "temporary-test-only-secret-32-characters",
                "DUCKDB_PATH": str(work / "tpch.duckdb"),
                "CHECKPOINTS_DB_PATH": str(work / "checkpoints.sqlite"),
                "PENDING_APPROVALS_DB_PATH": str(work / "pending.sqlite"),
                "TRACE_OUTPUT_DIR": str(work / "trace"),
            }
        )
        socket.socketpair = internal_pair
        socket.socket.connect = socket.socket.connect_ex = socket.socket.sendto = denied
        for name in dns:
            setattr(socket, name, denied)
        os.chdir(work)
        try:
            import pytest

            result = pytest.main(
                [
                    "--noconftest",
                    "-p",
                    "pytest_asyncio.plugin",
                    "-q",
                    "--basetemp",
                    str(work / "pytest"),
                    *[str(ROOT / path) for path in TESTS],
                ]
            )
            if "src.agents.supervisor" in sys.modules or "src.api.main" in sys.modules:
                raise RuntimeError(
                    "Application runtime was imported during offline tests"
                )
            return int(result)
        finally:
            os.chdir(original_dir)
            socket.socketpair = pair
            socket.socket.connect, socket.socket.connect_ex, socket.socket.sendto = (
                connect,
                connect_ex,
                sendto,
            )
            for name, function in dns.items():
                setattr(socket, name, function)


if __name__ == "__main__":
    raise SystemExit(main())
