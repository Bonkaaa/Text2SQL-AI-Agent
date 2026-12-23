"""Back up or restore a stopped single-instance deployment's data directory."""

import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

import duckdb

SQLITE_FILES = ("app.db", "checkpoints.sqlite", "pending_approvals.sqlite")
STATE_FILES = (*SQLITE_FILES, "tpch.duckdb")
MANIFEST = "manifest.json"


def digest(path: Path) -> str:
    """Hash a file without loading the warehouse into memory."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require_clean_sqlite(directory: Path) -> None:
    """Reject journals so immutable reads cannot omit committed changes."""
    for name in SQLITE_FILES:
        if any(
            (directory / (name + suffix)).exists()
            for suffix in ("-wal", "-shm", "-journal")
        ):
            raise ValueError(
                f"Unexpected SQLite sidecar: {name}. Stop writers cleanly first."
            )


def validate_state(directory: Path, *, immutable: bool = False) -> None:
    """Check the expected files and database integrity before publishing a snapshot."""
    for name in STATE_FILES:
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Missing or unsafe state file: {name}")
    if (directory / "tpch.duckdb.wal").exists():
        raise ValueError("DuckDB WAL exists. Stop the warehouse cleanly before backup.")
    for name in SQLITE_FILES:
        uri = (directory / name).resolve().as_uri() + "?mode=ro"
        if immutable:
            uri += "&immutable=1"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise ValueError(f"SQLite integrity check failed: {name}")
    with duckdb.connect(str(directory / "tpch.duckdb"), read_only=True) as db:
        db.execute("SELECT 1").fetchone()


def verify_backup(directory: Path) -> None:
    """Verify the fixed file set and checksums before restoring."""
    manifest_path = directory / MANIFEST
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("Missing or unsafe backup manifest.")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("version") != 1:
        raise ValueError("Unsupported backup manifest.")
    hashes = manifest.get("sha256")
    if not isinstance(hashes, dict) or set(hashes) != set(STATE_FILES):
        raise ValueError("Invalid backup file list.")
    require_clean_sqlite(directory)
    for name in STATE_FILES:
        path = directory / name
        if path.is_symlink() or not path.is_file() or digest(path) != hashes[name]:
            raise ValueError(f"Backup checksum failed: {name}")
    validate_state(directory, immutable=True)


def transfer(source: Path, destination: Path, *, restore: bool) -> None:
    """Publish a new directory only after all files pass validation."""
    source = source.resolve()
    if destination.exists() or destination.is_symlink():
        raise ValueError("Destination already exists; choose a new directory.")
    destination = destination.resolve()
    if source == destination or source in destination.parents:
        raise ValueError("Destination must be outside the source directory.")
    if restore:
        verify_backup(source)
    else:
        require_clean_sqlite(source)
        validate_state(source, immutable=True)
    staging = Path(tempfile.mkdtemp(prefix=".state-", dir=destination.parent))
    try:
        for name in STATE_FILES:
            target = staging / name
            if name in SQLITE_FILES and not restore:
                uri = (source / name).as_uri() + "?mode=ro&immutable=1"
                with (
                    closing(sqlite3.connect(uri, uri=True)) as src,
                    closing(sqlite3.connect(target)) as dst,
                ):
                    src.backup(dst)
            else:
                shutil.copyfile(source / name, target)
            target.chmod(0o600)
        validate_state(staging, immutable=True)
        if not restore:
            manifest = {
                "version": 1,
                "sha256": {name: digest(staging / name) for name in STATE_FILES},
            }
            (staging / MANIFEST).write_text(
                json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
            )
            (staging / MANIFEST).chmod(0o600)
            verify_backup(staging)
        if destination.exists() or destination.is_symlink():
            raise ValueError("Destination already exists; choose a new directory.")
        os.rename(staging, destination)
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("backup", "restore", "verify"))
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path, nargs="?")
    parser.add_argument(
        "--offline",
        action="store_true",
        required=True,
        help="Confirm all application writers are stopped",
    )
    args = parser.parse_args()
    if args.action == "verify":
        if args.destination is not None:
            parser.error("verify does not accept a destination")
        verify_backup(args.source)
    else:
        if args.destination is None:
            parser.error("backup and restore require a new destination directory")
        transfer(args.source, args.destination, restore=args.action == "restore")
    print(f"State {args.action} completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
