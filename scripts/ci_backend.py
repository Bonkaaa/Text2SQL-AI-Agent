"""Run backend CI with isolated storage and offline test credentials."""

import argparse
import os
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

from run_chat_first_backend import baseline_env

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="text2sql-ci-") as temporary:
        work = Path(temporary).resolve()
        if work.is_relative_to(ROOT):
            raise RuntimeError("CI temporary storage must be outside the checkout")
        env = baseline_env(dict(os.environ), work)
        env["ENABLE_TRACE_LOGGING"] = "true"
        env["C04_EVIDENCE"] = str(work / "c04")
        env["TEXT2SQL_CI_AUDIT_PATH"] = str(work / "audit.jsonl")
        env["QUERYPILOT_TEST_BEARER"] = secrets.token_urlsafe(32)
        (work / "c04").mkdir()
        commands = [
            [
                sys.executable,
                "-B",
                "-c",
                (
                    "from src.config import get_settings; "
                    "from src.utils.tpch_seeder import seed_tpch_data; "
                    "seed_tpch_data(db_path=get_settings().duckdb_path, scale_factor=0.01).close()"
                ),
            ],
            [
                sys.executable,
                "-B",
                "-m",
                "pytest",
                "-p",
                "pytest_asyncio.plugin",
                "-p",
                "scripts.ci_pytest_isolation",
                "-p",
                "no:cacheprovider",
                "--basetemp",
                str(work / "pytest"),
                "tests",
                "-q",
                *(
                    [
                        "-p",
                        "pytest_cov.plugin",
                        "--cov=src",
                        "--cov-report=xml:coverage.xml",
                        "--cov-report=term",
                    ]
                    if args.coverage
                    else []
                ),
            ],
            [
                sys.executable,
                "-B",
                "scripts/run_chat_first_backend.py",
                "--group",
                "api",
                "--node-id",
                "tests/test_chat_first_baseline.py",
            ],
        ]
        for index, command in enumerate(commands):
            result = subprocess.run(command, cwd=work if index == 0 else ROOT, env=env, check=False)
            if result.returncode:
                return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
