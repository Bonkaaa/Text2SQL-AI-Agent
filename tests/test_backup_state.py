import sqlite3
from contextlib import closing
from pathlib import Path

import duckdb
import pytest

from scripts.backup_state import SQLITE_FILES, transfer, verify_backup


@pytest.fixture
def state_directory(tmp_path: Path) -> Path:
    state = tmp_path / "state"
    state.mkdir()
    for name in SQLITE_FILES:
        with closing(sqlite3.connect(state / name)) as db:
            db.execute("PRAGMA user_version = 1")
            db.commit()
    with duckdb.connect(str(state / "tpch.duckdb")) as db:
        db.execute("SELECT 1")
    return state


def test_backup_restore_and_refuse_overwrite(
    state_directory: Path, tmp_path: Path
) -> None:
    backup, restored = tmp_path / "backup", tmp_path / "restored"
    transfer(state_directory, backup, restore=False)
    verify_backup(backup)
    transfer(backup, restored, restore=True)
    with closing(sqlite3.connect(restored / "app.db")) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (1,)
    with pytest.raises(ValueError, match="already exists"):
        transfer(backup, restored, restore=True)


def test_corrupt_backup_is_not_restored(state_directory: Path, tmp_path: Path) -> None:
    backup, restored = tmp_path / "backup", tmp_path / "restored"
    transfer(state_directory, backup, restore=False)
    (backup / "app.db").write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="checksum"):
        transfer(backup, restored, restore=True)
    assert not restored.exists()


def test_uncheckpointed_warehouse_is_rejected(
    state_directory: Path, tmp_path: Path
) -> None:
    (state_directory / "tpch.duckdb.wal").touch()
    with pytest.raises(ValueError, match="WAL"):
        transfer(state_directory, tmp_path / "backup", restore=False)


def test_backup_with_sqlite_sidecar_is_rejected(
    state_directory: Path, tmp_path: Path
) -> None:
    backup = tmp_path / "backup"
    transfer(state_directory, backup, restore=False)
    (backup / "app.db-wal").touch()
    with pytest.raises(ValueError, match="sidecar"):
        transfer(backup, tmp_path / "restored", restore=True)


def test_clean_wal_mode_database_can_be_backed_up(
    state_directory: Path, tmp_path: Path
) -> None:
    with closing(sqlite3.connect(state_directory / "app.db")) as db:
        assert db.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
    backup = tmp_path / "backup"
    transfer(state_directory, backup, restore=False)
    verify_backup(backup)
    transfer(backup, tmp_path / "restored", restore=True)
