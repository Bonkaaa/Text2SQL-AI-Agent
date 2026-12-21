"""Candidate-only restart and synthetic sensitive saved-export probe."""
import json
import os
import subprocess
import time
import uuid
from datetime import UTC, datetime

import httpx
from smoke import BASE, HERE, ROOT, role

out = {}

def database(code):
    subprocess.run(["docker", "compose", "-f", str(ROOT / "compose.json"), "exec", "-T",
                    "backend", "python", "-"], input=code, text=True, check=True, capture_output=True)

def main():
    accounts = json.loads((ROOT / "ui-accounts.private.json").read_text(encoding="utf-8"))
    with httpx.Client(base_url=BASE, timeout=30, trust_env=False) as c:
        def request(label, method, path, token=None, body=None, params=None):
            r = c.request(method, path, headers={"Authorization": "Bearer " + token} if token else {},
                          json=body, params=params)
            out[label] = {"http": r.status_code}
            if label.startswith("synthetic_"):
                out[label]["contains_canary"] = "SYNTHETIC_C05_CANARY" in r.text
                if "application/json" in r.headers.get("content-type", ""):
                    data = r.json()
                    if isinstance(data, dict) and "restricted" in data:
                        out[label]["restricted"] = data["restricted"]
            return r
        tokens, ids = [], []
        for i, account in enumerate(accounts):
            r = request("login_" + str(i), "POST", "/api/v1/auth/login",
                        body={k: account[k] for k in ("email", "password")})
            r.raise_for_status()
            tokens.append(r.json()["access_token"])
            ids.append(r.json()["user"]["id"])
        analyst, admin = tokens
        saved = request("list_before", "GET", "/api/v1/analyses", analyst)
        saved.raise_for_status()
        aid = saved.json()["items"][0]["id"]
        subprocess.run(["docker", "compose", "-f", str(ROOT / "compose.json"), "stop", "backend"],
                       check=True, capture_output=True)
        subprocess.run(["docker", "compose", "-f", str(ROOT / "compose.json"), "start", "backend"],
                       check=True, capture_output=True)
        for _ in range(90):
            try:
                if c.get("/ready").status_code == 200:
                    break
            except httpx.TransportError:
                pass
            time.sleep(2)
        request("ready_after_restart", "GET", "/ready")
        r = request("saved_after_restart", "GET", "/api/v1/analyses/" + aid, analyst)
        r.raise_for_status()
        out["saved_after_restart"]["pinned"] = r.json()["pinned"]
        request("export_after_restart", "GET", "/api/v1/analyses/" + aid + "/export", analyst,
                params={"format": "html"})
        fid = "sa_c05_" + uuid.uuid4().hex[:16]
        stamp = datetime.now(UTC).isoformat()
        snapshot = {"schema_version": 1, "source_conversation_id": "synthetic-c05",
                    "source_turn_id": str(uuid.uuid4()), "source_created_at": stamp,
                    "response": {"status": "SUCCESS", "response_type": "answer",
                                 "sql": "SELECT c_phone FROM customer",
                                 "data": [{"c_phone": "SYNTHETIC_C05_CANARY"}],
                                 "columns": ["c_phone"], "final_answer": "SYNTHETIC_C05_CANARY"}}
        # This fixture tests the saved-result read boundary. It is not a model answer.
        row = (fid, ids[1], "C05 synthetic export fixture", "synthetic-c05",
               snapshot["source_turn_id"], 1, json.dumps(snapshot), 0, stamp, stamp)
        code = ("import sqlite3\nc=sqlite3.connect('/app/state/app/app.db')\n"
                "c.execute('INSERT INTO saved_analyses(id,user_id,title,source_conversation_id,source_turn_id,"
                "schema_version,snapshot_json,is_pinned,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)',"
                + repr(row) + ")\nc.commit()\nc.close()\n")
        database(code)
        path = "/api/v1/analyses/" + fid
        try:
            r = request("synthetic_admin_export", "GET", path + "/export", admin, params={"format": "html"})
            out["synthetic_admin_export"]["contains_canary"] = "SYNTHETIC_C05_CANARY" in r.text
            request("synthetic_other_owner", "GET", path, analyst)
            role(ids[1], "Analyst")
            try:
                request("synthetic_downgraded_read", "GET", path, admin)
                request("synthetic_downgraded_export", "GET", path + "/export", admin,
                        params={"format": "html"})
            finally:
                role(ids[1], "Admin")
        finally:
            database("import sqlite3\nc=sqlite3.connect('/app/state/app/app.db')\n"
                     "c.execute('DELETE FROM saved_analyses WHERE id=?'," + repr((fid,)) +
                     ")\nc.commit()\nc.close()\n")
            out["synthetic_fixture_removed"] = True

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        out["exception"] = type(exc).__name__
        raise
    finally:
        (HERE / ("persistence-results-aligned.json" if os.environ.get("C05_ALIGNED") == "1" else "persistence-results.json")).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
