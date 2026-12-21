"""Record C05 identity and integrity without inspecting container environments."""
import hashlib
import json
import platform
import subprocess
from datetime import UTC, datetime
from pathlib import Path

here = Path(__file__).resolve().parent
reports = here.parents[1]
repo = Path.cwd()
def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def command(*args):
    return subprocess.check_output(args, cwd=repo)
def write(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")

run = read(here / "run.json")
root = Path(run["external_root"])
base_path = reports / "gate-6-c02-candidate-manifest.json"
base = read(base_path)
runtime = read(here / "container-runtime-aligned.json")
before, after = read(here / "protected-before.json"), read(here / "protected-after.json")
old = {x["path"]: x for x in before}
new = {x["path"]: x for x in after}
storage_changes = [p for p in sorted(old.keys() | new.keys()) if old.get(p) != new.get(p)]
workspace = read(here / "workspace-after.json")
checks = []
for entry in base["datasets"] + base["oracle"]["component_hashes"] + base["dependencies"]["lock_and_requirements"]:
    p = repo / entry["path"]
    actual = sha(p) if p.is_file() else None
    checks.append({"path": entry["path"], "sha256": actual, "matches_c02": actual == entry["sha256"]})
write(here / "input-hash-verification.json", checks)
status = command("git", "status", "--porcelain=v1", "-z", "--untracked-files=all")
diff = command("git", "diff", "--binary", "HEAD", "--")
staged = command("git", "diff", "--cached", "--binary", "--")
(here / "git-status.txt").write_bytes(status.replace(b"\0", b"\n"))
project = "g6-c05-20261216-123547-clean"
mounts = json.loads(command("docker", "inspect", "--format", "{{json .Mounts}}", project + "-backend-1"))
images = {}
for name in ("g6-c05-20261216-123547-backend-aligned", "g6-c05-20261216-123547-frontend"):
    images[name] = command("docker", "image", "inspect", "--format", "{{.Id}} {{.Os}}/{{.Architecture}}", name).decode().strip()
compose = str(root / "compose.json")
frontend = command("docker", "compose", "-f", compose, "exec", "-T", "frontend", "node", "-p",
                   "JSON.stringify({node:process.version,next:require('next/package.json').version})")
ps = command("docker", "compose", "-f", compose, "ps", "--format", "json")
(here / "compose-ps-final.jsonl").write_bytes(ps)
write(here / "docker-final.json", {"version": json.loads(command("docker", "version", "--format", "{{json .}}")),
      "compose_version": command("docker", "compose", "version", "--short").decode().strip(),
      "images": images, "backend_mounts": mounts, "frontend_runtime": json.loads(frontend)})
manifest = {
    "schema_version": 1, "package": "G6-C05 / T4", "run_id": run["run_id"],
    "created_utc": datetime.now(UTC).isoformat(), "status": "LOCAL_REVIEW_READY_WITH_LIMITATIONS",
    "acceptance_eligible": False, "acceptance_live_executed": False, "later_packages_executed": False,
    "input": {"path": base_path.name, "sha256": sha(base_path)},
    "git": {"branch": workspace["branch"], "head": workspace["head"],
            "tracked_diff_head_sha256": hashlib.sha256(diff).hexdigest(),
            "staged_diff_sha256": hashlib.sha256(staged).hexdigest(),
            "status_sha256": hashlib.sha256(status).hexdigest(),
            "status_note": "NUL-separated status hash; displayed file uses newlines. Diff snapshot precedes report/checklist completion."},
    "runtime_content": workspace, "c02_runtime_sha256": base["candidate"]["runtime_content_sha256"],
    "input_hashes_match": all(x["matches_c02"] for x in checks),
    "storage_integrity": {"before_count": len(before), "after_count": len(after), "changed_paths": storage_changes,
                          "before_sha256": sha(here / "protected-before.json"),
                          "after_sha256": sha(here / "protected-after.json")},
    "warehouse": {**runtime["warehouse"], "source": "data/tpch.duckdb", "same_c02":
                  runtime["warehouse"]["sha256"] == base["warehouse"]["sha256"],
                  "provenance": "Byte copy of checkout warehouse, stable before/after copy; G0 match per C02. Original generation seed unverified.",
                  "source_wal": "Absent at copy; original never seeded or written"},
    "settings": runtime["settings"], "schemas": runtime["databases"],
    "environment": {"host": platform.platform(), "container": runtime["platform"],
                    "runtime_details": "container-runtime-aligned.json", "dependency_comparison": read(here / "dependency-comparison.json"),
                    "docker_details": "docker-final.json"},
    "deployment": {"project": project, "ui": "http://127.0.0.1:13006", "api": "http://127.0.0.1:18086",
                   "compose": "compose.clean.public.json", "compose_sha256": sha(here / "compose.clean.public.json"),
                   "private_root": str(root), "images": images,
                   "context_inventory_sha256": sha(here / "final-build-context-inventory.json"),
                   "constraints_sha256": sha(here / "c02-constraints.txt"),
                   "initial_project": "g6-c05-20261216-123547 (stopped, volumes retained)"},
    "evidence": "gate-6-c05-evidence/" + run["run_id"], "report": "gate-6-c05-report.md",
    "limitations": ["C02 Windows and Linux dependencies differ in three shared versions; see dependency-comparison.json.",
                    "No full Linux regression or acceptance was run in C05.",
                    "Approval replay HTTP success does not establish dispatch count; C04 owns instrumentation.",
                    "Sensitive saved export used a synthetic fixture; real sensitive ask was blocked.",
                    "UI matrix and narrative quality remain unassessed."]}
write(reports / "gate-6-c05-candidate-manifest.json", manifest)
print(json.dumps({"storage_changes": len(storage_changes), "inputs_match": manifest["input_hashes_match"],
                  "runtime_changes": workspace["changes_from_c02"], "images": images}))
