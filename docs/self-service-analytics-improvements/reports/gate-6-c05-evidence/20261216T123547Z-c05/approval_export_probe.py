"""Exercise approval and current-role export on the isolated candidate."""
import hashlib
import json
import os
import uuid

import httpx
from smoke import BASE, HERE, ROOT, role

out = {}

def main():
    accounts = json.loads((ROOT / "ui-accounts.private.json").read_text(encoding="utf-8"))
    with httpx.Client(base_url=BASE, timeout=180, trust_env=False) as c:
        def req(label, method, path, token=None, body=None, params=None):
            r = c.request(method, path, headers={"Authorization": "Bearer " + token} if token else {},
                          json=body, params=params)
            out[label] = {"http": r.status_code}
            data = {}
            if "application/json" in r.headers.get("content-type", ""):
                data = r.json()
                if isinstance(data, dict):
                    for key in ("status", "response_type", "restricted", "pinned"):
                        if key in data:
                            out[label][key] = data[key]
            else:
                out[label].update(bytes=len(r.content), sha256=hashlib.sha256(r.content).hexdigest())
            return r, data
        tokens, ids = [], []
        for account in accounts:
            r, data = req("login_" + str(len(tokens)), "POST", "/api/v1/auth/login",
                          body={k: account[k] for k in ("email", "password")})
            r.raise_for_status()
            tokens.append(data["access_token"])
            ids.append(data["user"]["id"])
        analyst, admin = tokens
        sql = "SELECT COUNT(*) AS n FROM (SELECT l_orderkey FROM lineitem LIMIT 2) l CROSS JOIN (SELECT n_nationkey FROM nation LIMIT 2) n"
        r, data = req("bounded_approval_request", "POST", "/api/v1/sql/runs", analyst,
                      {"sql": sql, "request_id": str(uuid.uuid4())})
        if data.get("status") == "PENDING_APPROVAL":
            path = "/api/v1/sql/runs/" + data["id"]
            req("foreign_decision", "POST", path + "/decision", admin, {"approved": True})
            req("approve", "POST", path + "/decision", analyst, {"approved": True})
            req("replay", "POST", path + "/decision", analyst, {"approved": True})
            req("reload", "GET", path, analyst)
        if os.environ.get("C05_ALIGNED") == "1":
            return
        r, conv = req("admin_conversation", "POST", "/api/v1/conversations", admin,
                      {"title": "C05 role projection"})
        r.raise_for_status()
        turn = str(uuid.uuid4())
        r, answer = req("sensitive_ask", "POST", "/api/v1/query/ask", admin,
                        {"question": "Hiển thị số điện thoại của một khách hàng trong dữ liệu TPC-H.",
                         "session_id": conv["id"], "turn_id": turn})
        if answer.get("status") == "PENDING_APPROVAL" and answer.get("approval_id"):
            r, approval = req("sensitive_ask_approval", "POST", "/api/v1/query/approve", admin,
                              {"session_id": conv["id"], "turn_id": turn,
                               "approval_id": answer["approval_id"], "approved": True,
                               "task_id": (answer.get("approval") or {}).get("task_id")})
            answer = approval.get("turn") or answer
        if answer.get("response_type") in ("answer", "partial"):
            r, saved = req("sensitive_save", "POST", "/api/v1/analyses", admin,
                           {"conversation_id": conv["id"], "turn_id": turn, "title": "C05 role projection"})
            if r.is_success:
                path = "/api/v1/analyses/" + saved["id"]
                req("admin_export", "GET", path + "/export", admin, params={"format": "html"})
                role(ids[1], "Analyst")
                try:
                    req("downgraded_saved_reload", "GET", path, admin)
                    req("downgraded_export", "GET", path + "/export", admin, params={"format": "html"})
                    req("downgraded_conversation", "GET", "/api/v1/conversations/" + conv["id"], admin)
                finally:
                    role(ids[1], "Admin")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        out["exception"] = type(exc).__name__
        raise
    finally:
        (HERE / ("approval-export-results-aligned.json" if os.environ.get("C05_ALIGNED") == "1" else "approval-export-results.json")).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
