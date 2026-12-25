"""Isolate offline evaluation before importing application runtime modules."""

from __future__ import annotations

import os
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from unittest.mock import patch

_CHILD_GUARD = """\
import socket
_connect, _connect_ex, _pair = socket.socket.connect, socket.socket.connect_ex, socket.socketpair
def _deny(*args, **kwargs):
    raise AssertionError("Network access is forbidden during offline evaluation")
def _local_pair(*args, **kwargs):
    socket.socket.connect, socket.socket.connect_ex = _connect, _connect_ex
    try:
        return _pair(*args, **kwargs)
    finally:
        socket.socket.connect = socket.socket.connect_ex = _deny
socket.socketpair = _local_pair
socket.socket.connect = socket.socket.connect_ex = socket.socket.sendto = _deny
for _name in ("getaddrinfo", "gethostbyname", "gethostbyname_ex", "gethostbyaddr", "getnameinfo"):
    setattr(socket, _name, _deny)
import dotenv
dotenv.load_dotenv = lambda *args, **kwargs: False
"""


@contextmanager
def offline_environment() -> Iterator[Path]:
    """Use disposable storage and deny network access for the entire operation."""
    root = Path.cwd()
    with TemporaryDirectory(prefix="benchmark-c-offline-") as directory:
        work = Path(directory)
        # Python subprocesses used by recovery tests inherit the network guard.
        (work / "sitecustomize.py").write_text(_CHILD_GUARD, encoding="utf-8")
        env = dict(os.environ)
        for key in list(env):
            if any(
                token in key.upper()
                for token in (
                    "API_KEY",
                    "TOKEN",
                    "PASSWORD",
                    "SECRET",
                    "CREDENTIAL",
                    "LANGSMITH",
                    "LANGCHAIN",
                )
            ):
                del env[key]
        env.update(
            {
                "PYTHON_DOTENV_DISABLED": "1",
                "LANGCHAIN_TRACING_V2": "false",
                "LANGSMITH_TRACING": "false",
                "JWT_SECRET_KEY": "temporary-offline-test-key-32-characters",
                "DATABASE_URL": f"sqlite+aiosqlite:///{(work / 'app.sqlite').as_posix()}",
                "DUCKDB_PATH": str(work / "tpch.duckdb"),
                "PYTHONPATH": os.pathsep.join((str(work), str(root))),
                "PYTHONNOUSERSITE": "1",
                "CHECKPOINTS_DB_PATH": str(work / "checkpoints.sqlite"),
                "PENDING_APPROVALS_DB_PATH": str(work / "pending.sqlite"),
                "TRACE_OUTPUT_DIR": str(work / "trace"),
                "ENABLE_TRACE_LOGGING": "false",
            }
        )
        connect, connect_ex, pair = (
            socket.socket.connect,
            socket.socket.connect_ex,
            socket.socketpair,
        )

        def denied(*args: Any, **kwargs: Any) -> None:
            raise AssertionError(
                "Network access is forbidden during offline evaluation"
            )

        def internal_pair(*args: Any, **kwargs: Any) -> Any:
            socket.socket.connect, socket.socket.connect_ex = connect, connect_ex
            try:
                return pair(*args, **kwargs)
            finally:
                socket.socket.connect = socket.socket.connect_ex = denied

        with (
            patch.dict(os.environ, env, clear=True),
            patch("dotenv.load_dotenv", return_value=False),
            patch.object(socket, "socketpair", internal_pair),
            patch.object(socket.socket, "connect", denied),
            patch.object(socket.socket, "connect_ex", denied),
            patch.object(socket.socket, "sendto", denied),
            patch.object(socket, "getaddrinfo", denied),
            patch.object(socket, "gethostbyname", denied),
            patch.object(socket, "gethostbyname_ex", denied),
            patch.object(socket, "gethostbyaddr", denied),
            patch.object(socket, "getnameinfo", denied),
        ):
            os.chdir(work)
            try:
                import duckdb

                duckdb.connect(str(work / "tpch.duckdb")).close()
                yield work
            finally:
                os.chdir(root)
