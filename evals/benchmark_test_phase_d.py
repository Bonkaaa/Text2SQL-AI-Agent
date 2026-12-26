"""Run Phase D's relevant suites with disposable storage and network disabled."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

from evals.offline_environment import offline_environment

ROOT = Path(__file__).resolve().parents[1]
AGENT_TESTS = (
    "test_analysis_budget",
    "test_analysis_completeness",
    "test_analysis_intent",
    "test_analytics_graph",
    "test_analytics_planner",
    "test_analytics_subagent",
    "test_artifact_context",
    "test_clarification",
    "test_consultation",
    "test_control_pipeline",
    "test_date_role_evidence",
    "test_evidence_analyzer",
    "test_multi_turn_context",
    "test_pending_store_durable",
    "test_phase_c_scope",
    "test_phase_d_answer_correctness",
    "test_phase_d_fixture_logic",
    "test_preflight_gatekeeper",
    "test_regex_guard",
    "test_response_synthesizer",
    "test_schema_retriever",
    "test_self_correction",
    "test_sql_generator",
    "test_supervisor_preflight",
    "test_supervisor",
    "test_synthesizer",
    "test_task_executor",
)
VERIFICATION_TESTS = (
    "test_completion",
    "test_count_display",
    "test_customer_count_presentation",
    "test_entrypoints",
    "test_general_scope_series",
    "test_narrative",
    "test_post_execution",
    "test_precision",
    "test_sql_scope",
)
API_TESTS = (
    "test_analysis_context",
    "test_approval_resume_invalidation",
    "test_failed_scope_inheritance",
    "test_gate5_scope_integration",
    "test_saved_analyses",
    "test_stored_result_projection",
    "test_turn_projection_identity",
)
OTHER_TESTS = (
    "tests/evals/test_benchmark_phase_b.py",
    "tests/evals/test_benchmark_runner.py",
    "tests/evals/test_phase_c_equivalence.py",
    "tests/evals/test_self_service_runner.py",
    "tests/utils/test_ast_sanitizer.py",
    "tests/utils/test_rbac_enforcer.py",
    "tests/utils/test_schema_context.py",
    "tests/utils/test_numeric_values.py",
    "tests/test_phase2_conversations.py",
    "tests/test_resource_approval_phase2.py",
)


def main() -> int:
    """Run only selected development tests, excluding C03 and holdout suites."""
    paths = [
        *(f"tests/agents/{name}.py" for name in AGENT_TESTS),
        *(f"tests/agents/verification/{name}.py" for name in VERIFICATION_TESTS),
        *(f"tests/api/{name}.py" for name in API_TESTS),
        *OTHER_TESTS,
    ]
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
                        "--tb=short",
                        "--basetemp",
                        str(work / "pytest"),
                        *[str(ROOT / path) for path in paths],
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
