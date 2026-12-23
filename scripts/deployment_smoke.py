"""Exercise authenticated, non-LLM deployment paths with disposable test accounts."""

import argparse
import os
from urllib.parse import urlsplit
from uuid import uuid4

import httpx


def validate_origin(value: str) -> str:
    """Allow HTTPS or loopback HTTP before sending credentials."""
    parsed = urlsplit(value)
    if (
        not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
        or not (
            parsed.scheme == "https"
            or (
                parsed.scheme == "http"
                and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
            )
        )
    ):
        raise ValueError("Use an HTTPS origin or a loopback HTTP origin.")
    return value.rstrip("/")


def run_smoke(
    origin: str,
    analyst: tuple[str, str],
    admin: tuple[str, str],
    *,
    require_approval: bool = False,
) -> list[str]:
    """Run bounded checks without calling the LLM provider."""
    passed: list[str] = []
    with httpx.Client(
        base_url=validate_origin(origin), timeout=120, follow_redirects=False
    ) as client:

        def check(response: httpx.Response, expected: int, label: str) -> dict:
            if response.status_code != expected:
                raise RuntimeError(
                    f"{label}: expected HTTP {expected}, got {response.status_code}"
                )
            passed.append(label)
            return response.json() if response.content else {}

        def login(credentials: tuple[str, str], label: str) -> dict[str, str]:
            email, password = credentials
            data = check(
                client.post(
                    "/api/v1/auth/login", json={"email": email, "password": password}
                ),
                200,
                label,
            )
            return {"Authorization": "Bearer " + data["access_token"]}

        check(client.get("/health"), 200, "health")
        check(client.get("/ready"), 200, "ready")
        analyst_headers = login(analyst, "analyst login")
        admin_headers = login(admin, "admin login")
        for headers, role in ((analyst_headers, "Analyst"), (admin_headers, "Admin")):
            user = check(
                client.get("/api/v1/auth/me", headers=headers), 200, role + " identity"
            )
            if user["role"] != role:
                raise RuntimeError(f"Expected {role} account")
        conversation = check(
            client.post(
                "/api/v1/conversations",
                headers=analyst_headers,
                json={"title": "Deployment smoke"},
            ),
            201,
            "create conversation",
        )
        conversation_url = "/api/v1/conversations/" + conversation["id"]
        check(
            client.get(conversation_url, headers=analyst_headers),
            200,
            "reload conversation",
        )
        check(
            client.get(conversation_url, headers=admin_headers),
            404,
            "conversation isolation",
        )
        check(
            client.post(
                "/api/v1/sql/runs",
                headers=analyst_headers,
                json={
                    "sql": "SELECT c_phone FROM customer LIMIT 1",
                    "request_id": str(uuid4()),
                },
            ),
            403,
            "analyst PII request",
        )
        run = check(
            client.post(
                "/api/v1/sql/runs",
                headers=analyst_headers,
                json={
                    "sql": "SELECT COUNT(*) AS n FROM lineitem",
                    "request_id": str(uuid4()),
                },
            ),
            200,
            "SQL request",
        )
        if require_approval and run["status"] != "PENDING_APPROVAL":
            raise RuntimeError(
                "Expected SQL approval; check the staging HITL thresholds."
            )
        if run["status"] == "PENDING_APPROVAL":
            url = "/api/v1/sql/runs/" + run["id"]
            check(
                client.post(
                    url + "/decision", headers=admin_headers, json={"approved": True}
                ),
                404,
                "approval isolation",
            )
            run = check(
                client.post(
                    url + "/decision", headers=analyst_headers, json={"approved": True}
                ),
                200,
                "SQL approval",
            )
            check(client.get(url, headers=analyst_headers), 200, "reload SQL result")
        if run["status"] != "SUCCESS":
            raise RuntimeError(
                "SQL did not complete successfully: " + str(run["status"])
            )
    return passed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True)
    parser.add_argument("--require-approval", action="store_true")
    args = parser.parse_args()
    try:
        analyst = (
            os.environ["SMOKE_ANALYST_EMAIL"],
            os.environ["SMOKE_ANALYST_PASSWORD"],
        )
        admin = (os.environ["SMOKE_ADMIN_EMAIL"], os.environ["SMOKE_ADMIN_PASSWORD"])
    except KeyError as exc:
        parser.error(f"Missing environment variable {exc.args[0]}")
    for label in run_smoke(
        args.origin, analyst, admin, require_approval=args.require_approval
    ):
        print("PASS", label)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
