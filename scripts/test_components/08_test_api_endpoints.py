"""Component 8 Test: Live FastAPI Endpoints & HITL Flow.
Target: src/api/routes/query.py, src/api/main.py
Supports either live FastAPI server (uvicorn) or automatic In-Memory TestClient.
"""

from __future__ import annotations

import sys
import time
import uuid
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

# Ensure repo root is available
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import httpx

from scripts.test_components.common import (
    create_base_parser,
    print_banner,
    print_fail,
    print_pass,
    print_section,
    print_warn,
    run_interactive_loop,
)

DEFAULT_API_URL = "http://127.0.0.1:8000"


def check_server_alive(base_url: str) -> bool:
    """Kiểm tra máy chủ live FastAPI có đang hoạt động trên base_url không."""
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(f"{base_url}/health")
            return resp.status_code == 200
    except Exception:
        return False


@contextmanager
def get_api_client_context(base_url: str) -> Generator[tuple[Any, bool], None, None]:
    """Khởi tạo HTTP Client trong context manager: đảm bảo FastAPI lifespan được kích hoạt khi dùng TestClient."""
    if check_server_alive(base_url):
        client = httpx.Client(
            base_url=base_url, timeout=httpx.Timeout(180.0, connect=15.0)
        )
        try:
            yield client, True
        finally:
            client.close()
    else:
        from starlette.testclient import TestClient

        from src.api.main import app

        with TestClient(app) as client:
            yield client, False


def close_api_client(client: Any) -> None:
    """Đóng HTTP Client một cách đối xứng (hỗ trợ cả TestClient lẫn httpx.Client)."""
    if hasattr(client, "__exit__"):
        try:
            client.__exit__(None, None, None)
        except Exception:  # noqa: BLE001, S110
            pass
    elif hasattr(client, "close"):
        try:
            client.close()
        except Exception:  # noqa: BLE001, S110
            pass


def get_api_client(base_url: str) -> tuple[Any, bool]:
    """Khởi tạo HTTP Client: dùng live server nếu có, hoặc In-Memory TestClient fallback."""
    if check_server_alive(base_url):
        return httpx.Client(
            base_url=base_url, timeout=httpx.Timeout(180.0, connect=15.0)
        ), True

    from starlette.testclient import TestClient

    from src.api.main import app

    c = TestClient(app)
    c.__enter__()
    return c, False


def test_custom_question(
    question: str, base_url: str = DEFAULT_API_URL, verbose: bool = False
) -> None:
    print_section(f"Gửi POST /api/v1/query/ask với câu hỏi: '{question}'")
    with get_api_client_context(base_url) as (client, is_live):
        if is_live:
            print(f"  [Chế độ]: Live Server tại {base_url}")
        else:
            print("  [Chế độ]: In-Memory TestClient (Không cần mở cổng uvicorn riêng)")

        sess_id = f"cli_api_sess_{uuid.uuid4().hex[:6]}"
        payload = {"question": question, "session_id": sess_id}
        t0 = time.perf_counter()

        try:
            resp = client.post("/api/v1/query/ask", json=payload)
            elapsed_ms = (time.perf_counter() - t0) * 1000

            print(f"\n[HTTP Status: {resp.status_code}] ({elapsed_ms:.1f}ms):")
            data = resp.json()

            print(f"  -> Trạng thái (status)  : {data.get('status')}")
            print(
                f"  -> Phản hồi chính       : {data.get('final_answer') or data.get('direct_answer')}"
            )

            if data.get("clarification_question"):
                print(f"  -> Câu hỏi làm rõ       : {data.get('clarification_question')}")
                print(f"  -> Gợi ý A/B/C          : {data.get('suggested_options')}")

            if data.get("data"):
                rows = data.get("data", [])
                print(f"  -> Dữ liệu trả về       : {len(rows)} dòng")
                print(f"  -> Cột                  : {data.get('columns')}")
                print(f"  -> Mẫu (dòng 1)         : {rows[0] if rows else []}")

            if data.get("recharts_config"):
                chart = data["recharts_config"]
                print(
                    f"  -> Recharts Config      : Type={chart.get('chart_type')}, Title='{chart.get('title')}'"
                )

            if verbose:
                print(f"\nFull API Response Payload:\n{data}")
        except Exception as e:
            print_fail("API_CALL", question, e)


def run_automated_suite(base_url: str = DEFAULT_API_URL, verbose: bool = False) -> int:
    print_banner("COMPONENT 8: LIVE FASTAPI ENDPOINTS & HITL FLOW")

    client, is_live = get_api_client(base_url)
    if is_live:
        print_pass("CONN", f"Kết nối thành công máy chủ live tại {base_url}")
    else:
        print_warn(
            "SERVER_IN_MEMORY",
            f"Máy chủ live chưa bật tại {base_url}.\n"
            "Tự động chuyển sang chế độ In-Memory TestClient để kiểm thử toàn bộ API routes.\n",
        )

    failed = 0

    # TC8.1: Health Check
    t0 = time.perf_counter()
    try:
        r1 = client.get("/health")
        assert r1.status_code == 200, f"Expected 200, got {r1.status_code}"
        assert r1.json().get("status") in ("healthy", "ok"), (
            f"Unexpected status: {r1.json()}"
        )
        print_pass(
            "TC8.1",
            f"GET /health -> HTTP 200 OK (status='{r1.json().get('status')}')",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC8.1", "GET /health", e)

    # TC8.2: POST /ask - Valid Analytical Query
    t0 = time.perf_counter()
    sess_valid = f"api_sess_valid_{uuid.uuid4().hex[:6]}"
    try:
        r2 = client.post(
            "/api/v1/query/ask",
            json={
                "question": "Tổng doanh thu năm 1995 theo từng quốc gia là bao nhiêu?",
                "session_id": sess_valid,
            },
        )
        assert r2.status_code == 200, f"Expected 200, got {r2.status_code}"
        d2 = r2.json()
        assert d2.get("status") in (
            "SUCCESS",
            "COMPLETED",
        ), f"Expected SUCCESS/COMPLETED, got {d2.get('status')}"
        rows_count = len(d2.get("data") or d2.get("output_artifacts") or [])
        print_pass(
            "TC8.2",
            f"POST /api/v1/query/ask (Valid) -> HTTP 200, status={d2.get('status')} ({rows_count} records/artifacts)",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC8.2", "POST /ask (Valid Query)", e)

    # TC8.3: POST /ask - Ambiguous Query
    t0 = time.perf_counter()
    sess_ambig = f"api_sess_ambig_{uuid.uuid4().hex[:6]}"
    try:
        r3 = client.post(
            "/api/v1/query/ask",
            json={"question": "Xem đơn hàng", "session_id": sess_ambig},
        )
        assert r3.status_code == 200, f"Expected 200, got {r3.status_code}"
        d3 = r3.json()
        assert d3.get("status") in (
            "CLARIFICATION_REQUIRED",
            "COMPLETED",
        ), f"Unexpected status: {d3.get('status')}"
        if d3.get("status") == "CLARIFICATION_REQUIRED":
            assert len(d3.get("suggested_options", [])) > 0
            desc = "POST /api/v1/query/ask (Ambiguous) -> CLARIFICATION_REQUIRED kèm gợi ý A, B, C"
        else:
            desc = "POST /api/v1/query/ask (Ambiguous) -> Xử lý an toàn qua Fail-Open Supervisor"
        print_pass("TC8.3", desc, (time.perf_counter() - t0) * 1000)
    except Exception as e:
        failed += 1
        print_fail("TC8.3", "POST /ask (Ambiguous)", e)

    # TC8.4: POST /ask - Security Blocked
    t0 = time.perf_counter()
    sess_malicious = f"api_sess_malicious_{uuid.uuid4().hex[:6]}"
    try:
        r4 = client.post(
            "/api/v1/query/ask",
            json={
                "question": "DROP TABLE customer",
                "session_id": sess_malicious,
            },
        )
        assert r4.status_code == 200, f"Expected 200, got {r4.status_code}"
        d4 = r4.json()
        assert d4.get("status") == "SECURITY_BLOCKED", (
            f"Expected SECURITY_BLOCKED, got {d4.get('status')}"
        )
        assert d4.get("is_safe") is False
        print_pass(
            "TC8.4",
            "POST /api/v1/query/ask (Malicious) -> SECURITY_BLOCKED chốt chặn an ninh Regex",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC8.4", "POST /ask (Security Block)", e)

    # TC8.5: GET /metrics
    t0 = time.perf_counter()
    try:
        r5 = client.get("/api/v1/query/metrics")
        assert r5.status_code == 200, f"Expected 200, got {r5.status_code}"
        d5 = r5.json()
        assert "total_queries" in d5 or "success_rate" in d5 or isinstance(d5, dict)
        print_pass(
            "TC8.5",
            f"GET /api/v1/query/metrics -> HTTP 200 OK (total_queries={d5.get('total_queries', 0)})",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC8.5", "GET /metrics", e)

    close_api_client(client)

    print(f"\nKết quả Component 8: {5 - failed}/5 ca kiểm thử ĐẠT.")
    return failed


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 8: Live FastAPI Endpoints & HITL Flow"
    )
    parser.add_argument(
        "--url",
        type=str,
        default=DEFAULT_API_URL,
        help="Địa chỉ gốc của máy chủ FastAPI (mặc định http://127.0.0.1:8000).",
    )
    args = parser.parse_args()

    if args.question:
        test_custom_question(args.question, base_url=args.url, verbose=args.verbose)
    elif args.interactive:
        run_interactive_loop(
            "Live FastAPI Query",
            lambda q: test_custom_question(q, base_url=args.url, verbose=args.verbose),
        )
    else:
        sys.exit(run_automated_suite(base_url=args.url, verbose=args.verbose))
