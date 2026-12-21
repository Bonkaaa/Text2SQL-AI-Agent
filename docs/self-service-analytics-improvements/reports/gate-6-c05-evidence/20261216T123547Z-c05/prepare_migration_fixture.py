"""Export checkout schema only, never rows, to an isolated migration fixture."""
import json
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

here = Path(__file__).resolve().parent
root = Path(json.loads((here / "run.json").read_text(encoding="utf-8-sig"))["external_root"])
fixture = root / "fixture"
fixture.mkdir(exist_ok=True)
source = Path("data/app.db").resolve()
assert not Path(str(source) + "-wal").exists(), "Source WAL requires a consistent snapshot"
with closing(sqlite3.connect(source.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
    schema = [r[0] for r in db.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL "
        "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
(fixture / "schema.json").write_text(json.dumps(schema), encoding="utf-8")
shutil.copy2(here / "migration_probe.py", fixture / "migration_probe.py")
print("Schema-only fixture tables:", len(schema))
