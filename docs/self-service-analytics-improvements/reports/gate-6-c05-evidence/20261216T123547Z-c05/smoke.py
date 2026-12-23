"""C05 bounded HTTP smoke. Credentials remain in the external private directory."""
import hashlib
import json
import os
import secrets
import subprocess
import uuid
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
ROOT = Path(json.loads((HERE / "run.json").read_text(encoding="utf-8-sig"))["external_root"])
BASE = "http://127.0.0.1:18086"
results = {}

def role(user_id, value):
    assert value in ("Admin", "Analyst")
    code = ("import sqlite3; from contextlib import closing; "
            "c=sqlite3.connect('/app/state/app/app.db'); "
            f"c.execute('UPDATE users SET role=? WHERE id=?',({value!r},{user_id!r})); "
            "c.commit(); c.close()")
    subprocess.run(["docker", "compose", "-f", str(ROOT / "compose.json"), "exec", "-T",
                    "backend", "python", "-c", code], check=True, capture_output=True)

def main():
    aligned = os.environ.get("C05_ALIGNED") == "1"
    accounts = [{"email": f"c05-{kind}-{secrets.token_hex(4)}@example.com",
                 "password": secrets.token_urlsafe(24), "full_name": "C05 " + kind}
                for kind in ("analyst", "admin")]
    if aligned:
        accounts = json.loads((ROOT / "ui-accounts.private.json").read_text(encoding="utf-8"))
    else:
        (ROOT / "ui-accounts.private.json").write_text(json.dumps(accounts), encoding="utf-8")
    with httpx.Client(base_url=BASE, timeout=180, trust_env=False) as client:
        def call(label, method, url, token=None, body=None, params=None):
            headers = {"Authorization": "Bearer " + token} if token else {}
            r = client.request(method, url, headers=headers, json=body, params=params)
            results[label] = {"http": r.status_code}
            if "application/json" in r.headers.get("content-type", ""):
                try:
                    data = r.json()
                    if isinstance(data, dict):
                        for k in ("status", "response_type", "role", "pinned", "restricted"):
                            if k in data:
                                results[label][k] = data[k]
                    return r, data
                except ValueError:
                    pass
            results[label]["bytes"] = len(r.content)
            results[label]["sha256"] = hashlib.sha256(r.content).hexdigest()
            return r, {}
        _, ready = call("ready", "GET", "/ready")
        results["ready"]["checks"] = ready.get("checks")
        call("ui", "GET", "http://127.0.0.1:13006/")
        tokens, ids = [], []
        for i, account in enumerate(accounts):
            r, data = call(f"register_{i}", "POST", "/api/v1/auth/register", body=account)
            r.raise_for_status()
            ids.append(data["user"]["id"])
            if i == 1:
                role(ids[i], "Admin")
            r, data = call(f"login_{i}", "POST", "/api/v1/auth/login",
                           body={k: account[k] for k in ("email", "password")})
            r.raise_for_status()
            tokens.append(data["access_token"])
            call(f"me_{i}", "GET", "/api/v1/auth/me", tokens[i])
        analyst, admin = tokens
        r, conv = call("create_conversation", "POST", "/api/v1/conversations", analyst,
                       {"title": "C05 smoke"})
        r.raise_for_status()
        cid, turn = conv["id"], str(uuid.uuid4())
        call("other_owner_conversation", "GET", "/api/v1/conversations/" + cid, admin)
        r, answer = call("ask", "POST", "/api/v1/query/ask", analyst,
                         {"question": "Đếm số nhà cung cấp theo từng khu vực.",
                          "session_id": cid, "turn_id": turn})
        if answer.get("status") == "PENDING_APPROVAL" and answer.get("approval_id"):
            r, approval = call("ask_approval", "POST", "/api/v1/query/approve", analyst,
                               {"session_id": cid, "turn_id": turn,
                                "approval_id": answer["approval_id"], "approved": True,
                                "task_id": (answer.get("approval") or {}).get("task_id")})
            answer = approval.get("turn") or answer
        r, reload = call("reload_conversation", "GET", "/api/v1/conversations/" + cid, analyst)
        results["reload_conversation"]["message_count"] = len(reload.get("messages", []))
        if answer.get("response_type") in ("answer", "partial"):
            r, saved = call("save", "POST", "/api/v1/analyses", analyst,
                            {"conversation_id": cid, "turn_id": turn, "title": "C05 smoke"})
            if r.is_success:
                aid = saved["id"]
                call("pin", "PATCH", "/api/v1/analyses/" + aid, analyst, {"pinned": True})
                _, saved = call("reload_saved", "GET", "/api/v1/analyses/" + aid, analyst)
                call("other_owner_saved", "GET", "/api/v1/analyses/" + aid, admin)
                call("export_html", "GET", "/api/v1/analyses/" + aid + "/export", analyst,
                     params={"format": "html"})
                artifacts = saved.get("export_artifacts") or []
                if artifacts:
                    call("export_csv", "GET", "/api/v1/analyses/" + aid + "/export", analyst,
                         params={"format": "csv", "artifact_key": artifacts[0]["artifact_key"]})
                if aligned:
                    r, rerun_conv = call("rerun_conversation", "POST", "/api/v1/conversations",
                                         analyst, {"title": "C05 rerun"})
                    r.raise_for_status()
                    rerun_turn = str(uuid.uuid4())
                    _, rerun = call("rerun_saved", "POST", "/api/v1/query/ask", analyst,
                                    {"question": "Chạy lại phân tích đã lưu.", "session_id": rerun_conv["id"],
                                     "turn_id": rerun_turn, "reference_analysis_id": aid})
                    if rerun.get("status") == "PENDING_APPROVAL" and rerun.get("approval_id"):
                        call("rerun_approval", "POST", "/api/v1/query/approve", analyst,
                             {"session_id": rerun_conv["id"], "turn_id": rerun_turn,
                              "approval_id": rerun["approval_id"], "approved": True,
                              "task_id": (rerun.get("approval") or {}).get("task_id")})
        r, pending = call("sql_request", "POST", "/api/v1/sql/runs", analyst,
                          {"sql": "SELECT COUNT(*) AS n FROM lineitem", "request_id": str(uuid.uuid4())})
        if pending.get("status") == "PENDING_APPROVAL":
            rid = pending["id"]
            call("other_owner_approval", "POST", "/api/v1/sql/runs/" + rid + "/decision", admin,
                 {"approved": True})
            call("sql_approve", "POST", "/api/v1/sql/runs/" + rid + "/decision", analyst,
                 {"approved": True})
            call("sql_replay", "POST", "/api/v1/sql/runs/" + rid + "/decision", analyst,
                 {"approved": True})
            call("sql_reload", "GET", "/api/v1/sql/runs/" + rid, analyst)
        r, sensitive = call("admin_sensitive_sql", "POST", "/api/v1/sql/runs", admin,
                            {"sql": "SELECT c_phone FROM customer LIMIT 1",
                             "request_id": str(uuid.uuid4())})
        if sensitive.get("status") == "PENDING_APPROVAL":
            r, sensitive = call("admin_sensitive_approve", "POST",
                                "/api/v1/sql/runs/" + sensitive["id"] + "/decision", admin,
                                {"approved": True})
        if sensitive.get("status") == "SUCCESS":
            role(ids[1], "Analyst")
            try:
                call("downgraded_sensitive_reload", "GET", "/api/v1/sql/runs/" + sensitive["id"], admin)
            finally:
                role(ids[1], "Admin")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        results["exception"] = type(exc).__name__
        raise
    finally:
        (HERE / ("smoke-results-aligned.json" if os.environ.get("C05_ALIGNED") == "1" else "smoke-results.json")).write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n",
                                                encoding="utf-8")
