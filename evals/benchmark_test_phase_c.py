"""Run Phase C regression tests with disposable storage and network disabled."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

from evals.offline_environment import offline_environment

ROOT = Path(__file__).resolve().parents[1]
TESTS = (
    "tests/agents/test_analysis_intent.py",
    "tests/agents/test_date_role_evidence.py",
    "tests/agents/test_preflight_gatekeeper.py",
    "tests/agents/test_multi_turn_context.py",
    "tests/agents/test_supervisor_preflight.py",
    "tests/api/test_analysis_context.py",
    "tests/api/test_failed_scope_inheritance.py",
    "tests/test_phase2_conversations.py",
    "tests/test_resource_approval_phase2.py",
    "tests/evals/test_phase_c_equivalence.py",
    "tests/evals/test_benchmark_phase_b.py",
    "tests/evals/test_benchmark_runner.py",
    "tests/evals/test_self_service_runner.py",
    "tests/agents/test_phase_c_scope.py",
)


def main() -> int:
    """Run the affected suites after isolation is established."""
    with offline_environment() as work:
        os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
        os.environ.pop("PYTEST_ADDOPTS", None)
        os.environ.pop("PYTEST_PLUGINS", None)
        import pytest

        try:
            return int(
                pytest.main(
                    [
                        "-p",
                        "pytest_asyncio.plugin",
                        "-q",
                        "--basetemp",
                        str(work / "pytest"),
                        *[str(ROOT / path) for path in TESTS],
                    ]
                )
            )
        finally:
            from src.agents.supervisor import (
                reset_default_checkpointer,
                reset_supervisor_agent_singleton,
            )
            from src.database.session import dispose_database

            reset_supervisor_agent_singleton()
            reset_default_checkpointer()
            asyncio.run(dispose_database())


if __name__ == "__main__":
    raise SystemExit(main())
