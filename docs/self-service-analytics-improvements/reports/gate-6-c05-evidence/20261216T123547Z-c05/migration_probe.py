"""Run in a disposable candidate container against synthetic SQLite data only."""
import asyncio
import json
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

def main():
    fixture = json.loads(Path("/tmp/c05-fixture/schema.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="c05-migration-") as directory:
        root = Path(directory)
        target, backup, restored = (root / n for n in ("app.db", "backup.db", "restored.db"))
        with closing(sqlite3.connect(target)) as db:
            for sql in fixture:
                db.execute(sql)
            for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='index' AND sql IS NOT NULL").fetchall():
                db.execute('DROP INDEX "' + name.replace('"', '""') + '"')
            db.execute("DROP TABLE IF EXISTS saved_analyses")
            removals = {
                "messages": ["turn_id"], "conversations": ["title_is_manual"],
                "users": ["password_version", "theme"],
                "sql_runs": ["submitted_sql", "data_schema_version", "data_encoding", "column_types_json",
                             "source_identity_json", "budget_json", "dispatch_record_json"]
            }
            for table, cols in removals.items():
                present = {row[1] for row in db.execute("PRAGMA table_info(" + table + ")")}
                for col in cols:
                    if col in present:
                        db.execute("ALTER TABLE " + table + " DROP COLUMN " + col)
            db.execute("INSERT INTO users(id,email,hashed_password,full_name,role,is_active,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                       ("canary", "canary@example.invalid", "synthetic", "Canary", "Analyst", 1, "1995-01-01", "1995-01-01"))
            db.execute("INSERT INTO sql_runs(id,user_id,request_id,sql,status,row_count,execution_time_ms,estimated_bytes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                       ("run-canary", "canary", "request-canary", "SELECT 1", "SUCCESS", 1, 0, 0, "1995-01-01", "1995-01-01"))
            db.commit()
            with closing(sqlite3.connect(backup)) as dst:
                db.backup(dst)
        os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///" + target.as_posix()
        from src.database.session import init_db, dispose_database
        async def migrate():
            await init_db()
            await init_db()
            await dispose_database()
        asyncio.run(migrate())
        with closing(sqlite3.connect(target)) as db:
            columns = {r[1] for r in db.execute("PRAGMA table_info(sql_runs)")}
            assert set(removals["sql_runs"]) <= columns
            assert db.execute("SELECT sql,submitted_sql FROM sql_runs WHERE id='run-canary'").fetchone() == ("SELECT 1", "SELECT 1")
            assert db.execute("SELECT count(*) FROM users WHERE id='canary'").fetchone()[0] == 1
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            assert db.execute("SELECT name FROM sqlite_master WHERE name='uq_saved_analyses_user_source'").fetchone()
            assert db.execute("SELECT name FROM sqlite_master WHERE name='uq_messages_conversation_turn_sender'").fetchone()
        with closing(sqlite3.connect(backup)) as src, closing(sqlite3.connect(restored)) as dst:
            src.backup(dst)
        with closing(sqlite3.connect(restored)) as db:
            assert "submitted_sql" not in {r[1] for r in db.execute("PRAGMA table_info(sql_runs)")}
            assert db.execute("SELECT sql FROM sql_runs WHERE id='run-canary'").fetchone()[0] == "SELECT 1"
            assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        print(json.dumps({"legacy_synthetic": "PASS", "migration_twice": "PASS", "canary_preserved": True,
                          "submitted_sql_backfilled": True, "indexes": "PASS", "backup_restore": "PASS"}))

if __name__ == "__main__":
    main()
