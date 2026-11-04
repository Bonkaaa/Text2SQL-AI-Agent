"""Component 8 Test: Live FastAPI Endpoints & HITL Flow.
Target: src/api/routes/query.py, src/api/main.py
Requires FastAPI dev server running: uvicorn src.api.main:app --port 8000
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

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
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(f"{base_url}/health")
            return resp.status_code == 200
    except Exception:
        return False


def test_custom_question(
    question: str, base_url: str = DEFAULT_API_URL, verbose: bool = False
) -> None:
    print_section(f"Gửi POST /api/v1/query/ask với câu hỏi: '{question}'")
    if not check_server_alive(base_url):
        print_warn(
            "SERVER",
            f"Không kết nối được server tại {base_url}!\n"
            "Vui lòng mở một cửa sổ PowerShell riêng và chạy:\n"
            "  uvicorn src.api.main:app --port 8000",
        )
        return

    payload = {"question": question, "session_id": "cli_api_test_session"}
    t0 = time.perf_counter()

    try:
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(f"{base_url}/api/v1/query/ask", json=payload)
            elapsed_ms = (time.perf_counter() - t0) * 1000

            print(
                f"\n[HTTP Status: {resp.status_code}] ({elapsed_ms:.1f}ms):"
            )
            data = resp.json()

            print(f"  -> Trạng thái (status)  : {data.get('status')}")
            print(f"  -> Phản hồi chính       : {data.get('direct_answer')}")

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
                print(f"  -> Recharts Config      : Type={chart.get('chart_type')}, Title='{chart.get('title')}'")

            if verbose:
                print(f"\nFull API Response Payload:\n{data}")
    except Exception as e:
        print_fail("API_CALL", question, e)


def run_automated_suite(
    base_url: str = DEFAULT_API_URL, verbose: bool = False
) -> int:
    print_banner("COMPONENT 8: LIVE FASTAPI ENDPOINTS & HITL FLOW")

    if not check_server_alive(base_url):
        print_warn(
            "SERVER_OFFLINE",
            f"Máy chủ FastAPI chưa chạy tại {base_url}!\n"
            "Hướng dẫn: Mở một cửa sổ PowerShell riêng và gõ lệnh sau để khởi động:\n"
            "  uvicorn src.api.main:app --port 8000\n"
            "Sau khi server khởi động xong, chạy lại script này.",
        )
        return 1

    failed = 0
    client = httpx.Client(base_url=base_url, timeout=60.0)

    # TC8.1: Health Check
    t0 = time.perf_counter()
    try:
        r1 = client.get("/health")
        assert r1.status_code == 200 and r1.json().get("status") == "ok"
        print_pass("TC8.1", "GET /health -> HTTP 200 OK", (time.perf_counter() - t0) * 1000)
    except Exception as e:
        failed += 1
        print_fail("TC8.1", "GET /health", e)

    # TC8.2: POST /ask - Valid Analytical Query
    t0 = time.perf_counter()
    try:
        r2 = client.post(
            "/api/v1/query/ask",
            json={
                "question": "Thống kê số lượng khách hàng theo quốc gia",
                "session_id": "api_suite_sess",
            },
        )
        assert r2.status_code == 200
        d2 = r2.json()
        assert d2.get("status") == "SUCCESS"
        assert len(d2.get("data", [])) > 0
        print_pass(
            "TC8.2",
            f"POST /api/v1/query/ask (Valid) -> HTTP 200, status=SUCCESS ({len(d2.get('data', []))} rows)",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC8.2", "POST /ask (Valid Query)", e)

    # TC8.3: POST /ask - Ambiguous Query
    t0 = time.perf_counter()
    try:
        r3 = client.post(
            "/api/v1/query/ask",
            json={"question": "Xem đơn hàng", "session_id": "api_suite_sess"},
        )
        assert r3.status_code == 200
        d3 = r3.json()
        assert d3.get("status") == "CLARIFICATION_REQUIRED"
        assert len(d3.get("suggested_options", [])) > 0
        print_pass(
            "TC8.3",
            "POST /api/v1/query/ask (Ambiguous) -> CLARIFICATION_REQUIRED kèm gợi ý A, B, C",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC8.3", "POST /ask (Ambiguous)", e)

    # TC8.4: POST /ask - Security Blocked
    t0 = time.perf_counter()
    try:
        r4 = client.post(
            "/api/v1/query/ask",
            json={
                "question": "DROP TABLE customer",
                "session_id": "api_suite_sess",
            },
        )
        assert r4.status_code == 200
        d4 = r4.json()
        assert d4.get("status") == "SECURITY_BLOCKED"
        print_pass(
            "TC8.4",
            "POST /api/v1/query/ask (Malicious) -> SECURITY_BLOCKED chốt chặn an ninh",
            (time.perf_counter() - t0) * 1000,
        )
    except Exception as e:
        failed += 1
        print_fail("TC8.4", "POST /ask (Security Block)", e)

    # TC8.5: GET /metrics
    t0 = time.perf_counter()
    try:
        r5 = client.get("/api/v1/query/metrics")
        assert r5.status_code == 200
        print_pass("TC8.5", "GET /api/v1/query/metrics -> HTTP 200 OK", (time.perf_counter() - t0) * 1000)
    except Exception as e:
        failed += 1
        print_fail("TC8.5", "GET /metrics", e)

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
        test_custom_question(
            args.question, base_url=args.url, verbose=args.verbose
        )
    elif args.interactive:
        run_interactive_loop(
            "Live FastAPI Query",
            lambda q: test_custom_question(
                q, base_url=args.url, verbose=args.verbose
            ),
        )
    else:
        sys.exit(run_automated_suite(base_url=args.url, verbose=args.verbose))
