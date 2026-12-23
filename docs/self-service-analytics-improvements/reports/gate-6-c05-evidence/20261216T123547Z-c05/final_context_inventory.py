"""Hash the final deployed build contexts and compare Linux versions to C02."""
import hashlib
import json
from pathlib import Path

here = Path(__file__).resolve().parent
root = Path(json.loads((here / "run.json").read_text(encoding="utf-8-sig"))["external_root"])
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(root):
    return [{"path": p.relative_to(root).as_posix(), "bytes": p.stat().st_size, "sha256": sha(p)}
            for p in sorted(root.rglob("*")) if p.is_file()]
contexts = {n: inventory(root / n) for n in ("backend", "frontend")}
(here / "final-build-context-inventory.json").write_text(json.dumps(contexts, indent=2) + "\n", encoding="utf-8")
base = here.parents[1] / "gate-6-c02-evidence/20261216-c02/python-distributions.json"
normalize = lambda s: s.lower().replace("_", "-").replace(".", "-")
old = {normalize(x["name"]): x["version"] for x in json.loads(base.read_text(encoding="utf-8-sig"))}
runtime = json.loads((here / "container-runtime-aligned.json").read_text(encoding="utf-8-sig"))
new = {normalize(n): v for n, v in runtime["packages"]}
comparison = {"shared_changed": [{"name": n, "c02": old[n], "linux": new[n]} for n in sorted(old.keys() & new.keys())
                                 if old[n] != new[n]],
              "linux_only": sorted(new.keys() - old.keys()), "c02_only": sorted(old.keys() - new.keys())}
(here / "dependency-comparison.json").write_text(json.dumps(comparison, indent=2) + "\n", encoding="utf-8")
print("Shared version differences:", len(comparison["shared_changed"]), "Linux-only:", len(comparison["linux_only"]))
