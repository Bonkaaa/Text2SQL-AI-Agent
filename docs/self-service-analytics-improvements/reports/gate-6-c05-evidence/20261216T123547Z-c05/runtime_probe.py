"""Run inside the candidate backend. Emits only allowlisted non-secret settings."""
import hashlib
import importlib.metadata
import json
import platform
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import duckdb
from src.config import Settings

s = Settings()
keys = ("app_env", "enable_demo_auth", "llm_provider", "tier1_model", "tier2_model",
        "llm_temperature", "llm_max_tokens", "max_analysis_tasks", "max_analysis_queries",
        "max_analysis_runtime_seconds", "max_retries", "analytics_reference_date",
        "analytics_timezone", "database_url", "checkpoints_db_path", "pending_approvals_db_path",
        "duckdb_path", "enable_trace_logging", "hitl_enabled", "max_bytes_scanned",
        "hitl_rows_threshold", "hitl_budget_ratio_threshold", "query_timeout_seconds")
settings = {k: getattr(s, k) for k in keys}
databases = {}
for label, name in (("app", "/app/state/app/app.db"), ("checkpoint", s.checkpoints_db_path),
                    ("pending", s.pending_approvals_db_path)):
    p = Path(name)
    if not p.exists():
        databases[label] = {"exists": False}
        continue
    with closing(sqlite3.connect(p.as_uri() + "?mode=ro", uri=True)) as db:
        tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        versions = {}
        for table in ("checkpoint_migrations", "writes_migrations"):
            if table in tables:
                versions[table] = [r[0] for r in db.execute('SELECT v FROM "' + table + '" ORDER BY v')]
        databases[label] = {"exists": True, "user_version": db.execute("PRAGMA user_version").fetchone()[0],
                            "schema_version": db.execute("PRAGMA schema_version").fetchone()[0],
                            "tables": tables, "migration_versions": versions,
                            "schema_sha256": hashlib.sha256(json.dumps(db.execute(
                                "SELECT type,name,sql FROM sqlite_master ORDER BY type,name").fetchall()).encode()).hexdigest()}
with closing(duckdb.connect(s.duckdb_path, read_only=True)) as db:
    tables = ("region", "nation", "supplier", "customer", "part", "partsupp", "orders", "lineitem")
    counts = {t: db.execute("SELECT count(*) FROM " + t).fetchone()[0] for t in tables}
sha = hashlib.sha256()
with Path(s.duckdb_path).open("rb") as f:
    for block in iter(lambda: f.read(1024 * 1024), b""):
        sha.update(block)
print(json.dumps({"python": sys.version, "platform": platform.platform(),
                  "packages": sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions()
                                     if d.metadata["Name"]),
                  "settings": settings, "databases": databases,
                  "warehouse": {"sha256": sha.hexdigest(), "counts": counts,
                                "wal_exists": Path(s.duckdb_path + ".wal").exists()}}, default=str))
