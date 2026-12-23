"""Exercise the saved-analysis rerun contract using the original UI question."""
import json
import uuid

import httpx
from smoke import BASE, HERE, ROOT

out = {}
try:
    accounts = json.loads((ROOT / "ui-accounts.private.json").read_text(encoding="utf-8"))
    a = accounts[0]
    with httpx.Client(base_url=BASE, timeout=180, trust_env=False) as c:
        r = c.post("/api/v1/auth/login", json={k: a[k] for k in ("email", "password")})
        r.raise_for_status()
        c.headers["Authorization"] = "Bearer " + r.json()["access_token"]
        r = c.get("/api/v1/analyses")
        r.raise_for_status()
        aid = r.json()["items"][0]["id"]
        r = c.get("/api/v1/analyses/" + aid)
        r.raise_for_status()
        question = r.json()["snapshot"]["response"]["question"]
        assert question and question.strip()
        r = c.post("/api/v1/conversations", json={"title": "C05 UI rerun"})
        r.raise_for_status()
        cid, turn = r.json()["id"], str(uuid.uuid4())
        r = c.post("/api/v1/query/ask", json={"question": question, "session_id": cid,
                   "turn_id": turn, "reference_analysis_id": aid})
        out["ask"] = {"http": r.status_code}
        r.raise_for_status()
        data = r.json()
        out["ask"].update({k: data.get(k) for k in ("status", "response_type")})
        if data.get("status") == "PENDING_APPROVAL" and data.get("approval_id"):
            r = c.post("/api/v1/query/approve", json={"session_id": cid, "turn_id": turn,
                       "approval_id": data["approval_id"], "approved": True,
                       "task_id": (data.get("approval") or {}).get("task_id")})
            out["approval"] = {"http": r.status_code, "status": r.json().get("status")}
        r = c.get("/api/v1/conversations/" + cid)
        out["reload"] = {"http": r.status_code}
except Exception as exc:
    out["exception"] = type(exc).__name__
    raise
finally:
    (HERE / "ui-rerun-results.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
