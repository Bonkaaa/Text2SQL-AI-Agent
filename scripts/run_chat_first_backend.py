"""Run the chat-first backend baseline with disposable local storage."""

import argparse
import os
import secrets
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    "api": (
        "tests/test_auth_and_db.py",
        "tests/test_phase2_conversations.py",
        "tests/agents/test_analytics_graph.py::test_analytics_subagent_carries_turn_context_in_async_and_sync_adapters",
        "tests/test_api.py",
        "tests/test_api_v4.py",
        "tests/agents/test_analysis_completeness.py",
        "tests/test_saved_queries_and_dashboard.py",
        "tests/test_agents/test_supervisor_hitl.py",
        "tests/core/test_config.py",
        "tests/evals/test_benchmark_matrix.py::test_role_matrix_api_endpoint_ask_admin_vs_analyst",
        "tests/test_chat_first_baseline.py",
    ),
    "hitl": (
        "tests/agents/test_pending_store_durable.py",
        "tests/agents/test_control_pipeline.py",
        "tests/test_response_assembler.py",
    ),
    "evals": (
        "tests/evals/test_self_service_dataset.py",
        "tests/evals/test_self_service_runner.py",
    ),
    "gate1": (
        "tests/utils/test_schema_context.py",
        "tests/test_metadata_tools.py",
        "tests/agents/test_schema_retriever.py",
        "tests/test_grounding_profiling.py",
        "tests/agents/test_analysis_intent.py",
        "tests/agents/test_task_executor.py",
        "tests/utils/test_db_connector.py",
        "tests/utils/test_numeric_values.py",
        "tests/test_response_assembler.py",
        "tests/test_semantic_validator.py",
        "tests/test_sql_run_schema.py",
        "tests/api/test_approval_resume_invalidation.py",
    ),
    "gate2": (
        "tests/api/test_analysis_context.py",
        "tests/agents/test_preflight_gatekeeper.py",
        "tests/agents/test_supervisor.py",
        "tests/agents/test_supervisor_preflight.py",
        "tests/agents/test_multi_turn_context.py",
    ),
    "gate3": (
        "tests/agents/test_analysis_budget.py",
        "tests/agents/test_self_correction.py",
        "tests/test_resource_approval_phase2.py",
        "tests/core/test_llm_service.py",
        "tests/test_turn_trace.py",
    ),
    "gate4": ("tests/agents/verification",),
    "gate5": (
        "tests/api/test_saved_analyses.py",
        "tests/api/test_stored_result_projection.py",
        "tests/api/test_gate5_scope_integration.py",
        "tests/test_admin_query_history.py",
    ),
}
AUDIT_FILE = Path("data/logs/audit.jsonl")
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


def storage_env(work: Path) -> dict[str, str]:
    return {
        "DATABASE_URL": f"sqlite+aiosqlite:///{(work / 'app.db').as_posix()}",
        "CHECKPOINTS_DB_PATH": str(work / "checkpoints.sqlite"),
        "PENDING_APPROVALS_DB_PATH": str(work / "pending.sqlite"),
        "DUCKDB_PATH": str(work / "tpch.duckdb"),
        "TRACE_OUTPUT_DIR": str(work / "trace"),
    }


def baseline_env(parent: dict[str, str], work: Path) -> dict[str, str]:
    return {
        **{key: value for key, value in parent.items() if key.upper() in HOST_ENV},
        **storage_env(work),
        "APP_ENV": "testing",
        "JWT_SECRET_KEY": secrets.token_urlsafe(32),
        "PYTHONPATH": str(ROOT),
        "PYTHON_DOTENV_DISABLED": "1",
        "PYTHONUTF8": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "ENABLE_TRACE_LOGGING": "false",
        "LANGCHAIN_TRACING": "false",
        "LANGCHAIN_TRACING_V2": "false",
        "LANGSMITH_TRACING": "false",
        "TEMP": str(work),
        "TMP": str(work),
        "TMPDIR": str(work),
    }


def checkout_snapshot() -> dict[Path, tuple[int, int]]:
    snapshot = {}
    for directory in (ROOT / "data", ROOT / "outputs"):
        if not directory.is_dir():
            continue
        for path in (directory, *directory.rglob("*")):
            info = path.stat()
            snapshot[path] = (info.st_size, info.st_mtime_ns)
    return snapshot


def select_test_nodes(group: str, node_ids: tuple[str, ...]) -> list[str]:
    """Select requested pytest nodes only from the registered group surface."""
    selected = list(GROUPS[group])
    if not node_ids:
        return selected

    allowed_files = {item.partition("::")[0] for item in selected}
    allowed_nodes = {item for item in selected if "::" in item}
    allowed_dirs = [
        (ROOT / item).resolve() for item in allowed_files if (ROOT / item).is_dir()
    ]

    def is_registered_node(node_id: str) -> bool:
        if node_id in allowed_nodes:
            return True
        relative_path = node_id.partition("::")[0]
        if relative_path in allowed_files:
            return True
        candidate = (ROOT / relative_path).resolve()
        return candidate.is_file() and any(
            candidate.is_relative_to(directory) for directory in allowed_dirs
        )

    invalid = [node_id for node_id in node_ids if not is_registered_node(node_id)]
    if invalid:
        raise ValueError(
            f"Node IDs are not part of group {group}: {', '.join(invalid)}"
        )
    return list(node_ids)


def run_worker(group: str, node_ids: tuple[str, ...] = ()) -> int:
    work = Path.cwd().resolve()
    if work.name != group or not work.parent.name.startswith("querypilot-phase0-"):
        raise RuntimeError("Start workers through the chat-first baseline runner")

    import duckdb
    import pytest

    # Keep older supported python-dotenv versions from discovering the checkout .env.
    with patch("dotenv.load_dotenv", return_value=False):
        from src.config import get_settings
        from src.utils.audit_logger import get_audit_logger
        from src.utils.tpch_seeder import seed_tpch_data

        settings = get_settings()
        for key, expected in storage_env(work).items():
            if getattr(settings, key.lower()) != expected:
                raise RuntimeError(f"Unexpected test storage setting: {key}")
        audit = get_audit_logger().log_file_path.resolve()
        if not audit.is_relative_to(work):
            raise RuntimeError("Audit path must be inside the test workspace")
        if (
            settings.app_env != "testing"
            or settings.enable_trace_logging
            or settings.langchain_tracing_v2
        ):
            raise RuntimeError("Unexpected test environment or tracing configuration")

        try:
            with duckdb.connect(
                config={
                    "autoinstall_known_extensions": "false",
                    "autoload_known_extensions": "false",
                }
            ) as conn:
                conn.execute("LOAD tpch")
        except duckdb.Error:
            print(
                f"Install the TPC-H extension for DuckDB {duckdb.__version__} "
                "before running the baseline.",
                file=sys.stderr,
            )
            return 1
        seed_tpch_data(db_path=settings.duckdb_path, scale_factor=0.01).close()

        selected = select_test_nodes(group, node_ids)
        result = pytest.main(
            [
                "-c",
                str(ROOT / "pyproject.toml"),
                "-p",
                "pytest_asyncio.plugin",
                "-p",
                "no:cacheprovider",
                "--basetemp",
                str(work / "pytest"),
                "-q",
                "-ra",
                *(str(ROOT / path) for path in selected),
            ]
        )
        if result == 0 and group == "api" and not node_ids:
            written = (
                work / "app.db",
                work / "checkpoints.sqlite",
                work / "pending.sqlite",
                work / "tpch.duckdb",
                work / AUDIT_FILE,
            )
            trace_probes = tuple(work.glob("trace/*/probe.json"))
            if not trace_probes or any(
                not path.is_file() or path.stat().st_size == 0
                for path in (*written, *trace_probes)
            ):
                raise RuntimeError(
                    "The API baseline did not produce all storage probes"
                )
            print(
                "Application DB, checkpoints, pending, DuckDB, audit and trace verified."
            )
        return result


def main(groups: tuple[str, ...], node_ids: tuple[str, ...]) -> int:
    before = checkout_snapshot()
    with TemporaryDirectory(prefix="querypilot-phase0-") as temporary:
        root = Path(temporary).resolve()
        if root.is_relative_to(ROOT):
            raise RuntimeError("Use a temporary directory outside the checkout")
        inherited = root / "inherited"
        canaries = [
            *(
                inherited / name
                for name in (
                    "app.db",
                    "checkpoints.sqlite",
                    "pending.sqlite",
                    "tpch.duckdb",
                )
            ),
            inherited / "trace" / "canary.txt",
            inherited / AUDIT_FILE,
        ]
        for path in canaries:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"phase0 canary")
        inherited_paths = set(inherited.rglob("*"))
        parent = {**os.environ, **storage_env(inherited)}
        codes = []
        for group in groups:
            work = root / group
            work.mkdir()
            print(f"Running chat-first {group} baseline", flush=True)
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(Path(__file__).resolve()),
                    "--worker",
                    group,
                    *(item for node_id in node_ids for item in ("--node-id", node_id)),
                ],
                cwd=work,
                env=baseline_env(parent, work),
                check=False,
            )
            codes.append(result.returncode)
        if set(inherited.rglob("*")) != inherited_paths or any(
            not path.is_file() or path.read_bytes() != b"phase0 canary"
            for path in canaries
        ):
            print("An inherited storage canary changed.", file=sys.stderr)
            return 1
        if checkout_snapshot() != before:
            print("Checkout data/ or outputs/ changed.", file=sys.stderr)
            return 1
        print("Inherited canaries and checkout data/ and outputs/ are unchanged.")
        return next((code for code in codes if code), 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=("all", *GROUPS), default="all")
    parser.add_argument("--node-id", action="append", default=[])
    parser.add_argument("--worker", choices=GROUPS)
    args = parser.parse_args()
    if args.worker:
        raise SystemExit(run_worker(args.worker, tuple(args.node_id)))
    if args.node_id and args.group not in {
        "api",
        "gate1",
        "gate2",
        "gate3",
        "gate4",
        "gate5",
    }:
        parser.error(
            "--node-id can only be used with --group api, --group gate1, "
            "--group gate2, --group gate3, --group gate4, or --group gate5"
        )
    if args.group == "all":
        selected_groups = tuple(GROUPS)
    else:
        selected_groups = (args.group,)
    raise SystemExit(main(selected_groups, tuple(args.node_id)))
