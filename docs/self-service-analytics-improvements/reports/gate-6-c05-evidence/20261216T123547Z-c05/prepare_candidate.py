"""Prepare isolated C05 build contexts and configuration. Never print credentials."""
import hashlib
import json
import os
import secrets
import shutil
from pathlib import Path

from src.config import Settings

HERE = Path(__file__).resolve().parent
RUN = json.loads((HERE / "run.json").read_text(encoding="utf-8-sig"))
ROOT = Path(RUN["external_root"])
REPO = Path.cwd()

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def ignore(directory, names):
    return [n for n in names if n in {".git", "__pycache__", "node_modules", ".pytest_cache", ".ruff_cache", ".venv", "frontend"} and (n != "frontend" or Path(directory) == REPO / "src")
            or n.startswith((".env", ".next")) or n.endswith((".pyc", ".tsbuildinfo"))]

def frontend_ignore(directory, names):
    return [n for n in names if n in {".git", "node_modules", "tests", "__tests__", "__pycache__"}
            or n.startswith((".env", ".next")) or n.endswith((".pyc", ".tsbuildinfo"))]

def inventory(folder):
    return [{"path": p.relative_to(folder).as_posix(), "bytes": p.stat().st_size, "sha256": digest(p)}
            for p in sorted(folder.rglob("*")) if p.is_file()]

def main():
    ROOT.mkdir(parents=True, exist_ok=False)
    back, front = ROOT / "backend", ROOT / "frontend"
    back.mkdir()
    for name in ("Dockerfile", "requirements.txt", "pyproject.toml", ".dockerignore"):
        shutil.copy2(REPO / name, back / name)
    shutil.copytree(REPO / "src", back / "src", ignore=ignore)
    shutil.copytree(REPO / "src/frontend", front, ignore=frontend_ignore)
    source = REPO / "data/tpch.duckdb"
    before = digest(source)
    if any(Path(str(source) + suffix).exists() for suffix in (".wal", ".shm")):
        raise RuntimeError("Warehouse has sidecar; consistent copy needs investigation")
    warehouse = ROOT / "tpch.duckdb"
    shutil.copy2(source, warehouse)
    after = digest(source)
    if before != after or digest(warehouse) != before:
        raise RuntimeError("Warehouse changed during copy")
    settings = Settings()
    if not settings.gemini_api_key:
        raise RuntimeError("Gemini API key unavailable")
    private = ROOT / "candidate.private.env"
    private.write_text("GEMINI_API_KEY=" + settings.gemini_api_key + "\nJWT_SECRET_KEY=" + secrets.token_urlsafe(48) + "\n", encoding="utf-8")
    public_env = {
        "APP_ENV": "production", "DEBUG": "false", "ENABLE_DEMO_AUTH": "false",
        "API_HOST": "0.0.0.0", "API_PORT": "8000",
        "LLM_PROVIDER": "gemini", "TIER1_MODEL": "gemini-3.5-flash-lite",
        "TIER2_MODEL": "gemini-3.5-flash-lite", "LLM_TEMPERATURE": "0",
        "MAX_ANALYSIS_TASKS": "3", "MAX_ANALYSIS_QUERIES": "5",
        "MAX_ANALYSIS_RUNTIME_SECONDS": "120", "MAX_RETRIES": "3",
        "ANALYTICS_REFERENCE_DATE": "1995-07-01", "ANALYTICS_TIMEZONE": "UTC",
        "DATABASE_URL": "sqlite+aiosqlite:////app/state/app/app.db",
        "CHECKPOINTS_DB_PATH": "/app/state/checkpoints/checkpoints.sqlite",
        "PENDING_APPROVALS_DB_PATH": "/app/state/pending/pending.sqlite",
        "DUCKDB_PATH": "/app/warehouse/tpch.duckdb",
        "TRACE_OUTPUT_DIR": "/app/outputs", "ENABLE_TRACE_LOGGING": "false"
    }
    project = "g6-c05-20261216-123547"
    compose = {
        "name": project,
        "services": {
            "backend": {
                "build": {"context": str(back)}, "image": project + "-backend",
                "env_file": [str(private)], "environment": public_env,
                "ports": ["127.0.0.1:18086:8000"],
                "volumes": [
                    {"type": "bind", "source": str(warehouse), "target": "/app/warehouse/tpch.duckdb", "read_only": True},
                    "app_data:/app/state/app", "checkpoint_data:/app/state/checkpoints",
                    "pending_data:/app/state/pending", "trace_outputs:/app/outputs"
                ],
                "healthcheck": {"test": ["CMD", "curl", "-fsS", "http://localhost:8000/ready"], "interval": "10s", "timeout": "5s", "retries": 30, "start_period": "20s"}
            },
            "frontend": {
                "build": {"context": str(front), "args": {"NEXT_PUBLIC_API_URL": "http://127.0.0.1:18086"}},
                "image": project + "-frontend", "ports": ["127.0.0.1:13006:3000"],
                "depends_on": {"backend": {"condition": "service_healthy"}}
            }
        },
        "volumes": {n: {} for n in ("app_data", "checkpoint_data", "pending_data", "trace_outputs")}
    }
    write_json(ROOT / "compose.json", compose)
    write_json(HERE / "compose.public.json", compose)
    write_json(HERE / "build-context-inventory.json", {"backend": inventory(back), "frontend": inventory(front)})
    write_json(HERE / "preparation.json", {"project": project, "warehouse_sha256_before": before,
        "warehouse_sha256_after": after, "copy_sha256": digest(warehouse),
        "warehouse_bytes": warehouse.stat().st_size, "warehouse_read_only": True,
        "api": "http://127.0.0.1:18086", "ui": "http://127.0.0.1:13006",
        "public_settings": public_env, "private_credentials": "external file; excluded from evidence"})
    print("Candidate contexts and private configuration prepared.")

if __name__ == "__main__":
    main()
