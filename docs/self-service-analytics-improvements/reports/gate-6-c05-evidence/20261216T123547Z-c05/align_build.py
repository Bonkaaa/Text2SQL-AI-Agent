"""Create a deployment-only dependency overlay from the C02 inventory."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(json.loads((HERE / "run.json").read_text(encoding="utf-8-sig"))["external_root"])
BASE = HERE.parents[1] / "gate-6-c02-evidence/20261216-c02/python-distributions.json"

def main():
    baseline = json.loads(BASE.read_text(encoding="utf-8-sig"))
    initial = json.loads((HERE / "container-runtime.json").read_text(encoding="utf-8-sig"))
    normalize = lambda n: n.lower().replace("_", "-").replace(".", "-")
    present = {normalize(n) for n, _ in initial["packages"]}
    pins = sorted({normalize(r["name"]): r["version"] for r in baseline
                   if normalize(r["name"]) in present}.items())
    constraints = "".join(f"{n}=={v}\n" for n, v in pins)
    (ROOT / "backend/c02-constraints.txt").write_text(constraints, encoding="utf-8")
    (HERE / "c02-constraints.txt").write_text(constraints, encoding="utf-8")
    dockerfile = ROOT / "backend/Dockerfile"
    text = dockerfile.read_text(encoding="utf-8")
    assert "COPY requirements.txt ." in text and "-r requirements.txt" in text
    text = text.replace("COPY requirements.txt .", "COPY requirements.txt c02-constraints.txt ./")
    text = text.replace("-r requirements.txt", "-c c02-constraints.txt -r requirements.txt")
    dockerfile.write_text(text, encoding="utf-8")
    (HERE / "Dockerfile.aligned").write_text(text, encoding="utf-8")
    compose = json.loads((ROOT / "compose.json").read_text(encoding="utf-8"))
    compose["services"]["backend"]["image"] += "-aligned"
    output = json.dumps(compose, ensure_ascii=False, indent=2) + "\n"
    (ROOT / "compose.json").write_text(output, encoding="utf-8")
    (HERE / "compose.aligned.public.json").write_text(output, encoding="utf-8")
    print("Deployment-only constraints:", len(pins))

if __name__ == "__main__":
    main()
