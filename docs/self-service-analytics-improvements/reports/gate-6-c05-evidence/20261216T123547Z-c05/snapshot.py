"""Read-only workspace and protected storage fingerprint."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path.cwd()
BASE = REPO / "docs/self-service-analytics-improvements/reports/gate-6-c02-evidence/20261216-c02"

def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()

def git(*args):
    return subprocess.check_output(["git", *args], cwd=REPO)

def main():
    tag = sys.argv[1]
    protected = []
    for root in ("data", "outputs"):
        for p in sorted((REPO / root).rglob("*")):
            if p.is_file():
                stat = p.stat()
                protected.append({"path": p.relative_to(REPO).as_posix(), "bytes": stat.st_size,
                                  "mtime_ns": stat.st_mtime_ns, "sha256": digest(p)})
    (HERE / ("protected-" + tag + ".json")).write_text(json.dumps(protected, indent=2) + "\n", encoding="utf-8")
    baseline = json.loads((BASE / "candidate-content-inventory.json").read_text(encoding="utf-8-sig"))
    tracked = set(git("ls-files", "-z").decode("utf-8").split("\0"))
    paths = set(git("ls-files", "-z", "--cached", "--others", "--exclude-standard").decode("utf-8").split("\0"))
    fixed = {".env.example", "Dockerfile", "docker-compose.yml", "pyproject.toml", "requirements.txt", "ruff.toml"}
    runtime = []
    for name in sorted(paths):
        if not name or not (name in fixed or name.startswith(("src/", "evals/", "scripts/", "tests/"))):
            continue
        p = REPO / name
        if p.is_file():
            runtime.append({"path": name, "bytes": p.stat().st_size, "sha256": digest(p), "tracked": name in tracked})
    old = {r["path"]: r for r in baseline}
    new = {r["path"]: r for r in runtime}
    diff = [n for n in sorted(old.keys() | new.keys()) if old.get(n) != new.get(n)]
    fingerprint = hashlib.sha256(json.dumps(runtime, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    info = {"branch": git("branch", "--show-current").decode().strip(), "head": git("rev-parse", "HEAD").decode().strip(),
            "runtime_entries": len(runtime), "runtime_sha256": fingerprint, "changes_from_c02": diff,
            "protected_entries": len(protected)}
    (HERE / ("workspace-" + tag + ".json")).write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(info))

if __name__ == "__main__":
    main()
