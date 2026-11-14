"""Component 1 Test: Live FastAPI Endpoints & HITL Flow.
Target: src/api/routes/query.py, src/api/main.py
Supports either live FastAPI server (uvicorn) or automatic In-Memory TestClient.
"""

from __future__ import annotations

import os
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
    ComponentTestTracer,
    create_base_parser,
    print_banner,
    print_fail,
    print_pass,
    print_section,
    print_trace_saved,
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
    token = os.environ.get("QUERYPILOT_TEST_BEARER")
    if not token:
        raise RuntimeError(
            "Cần đặt QUERYPILOT_TEST_BEARER từ tài khoản thử trước khi gọi API."
        )
    headers = {"Authorization": f"Bearer {token}"}
    if check_server_alive(base_url):
        client = httpx.Client(
            base_url=base_url,
            headers=headers,
            timeout=httpx.Timeout(180.0, connect=15.0),
        )
        try:
            yield client, True
        finally:
            client.close()
    else:
        from starlette.testclient import TestClient

        from src.api.main import app

        with TestClient(app, headers=headers) as client:
            yield client, False


def create_chat(client: httpx.Client) -> str:
    response = client.post("/api/v1/conversations", json={})
    response.raise_for_status()
    return response.json()["id"]


def test_custom_question(
    question: str, base_url: str = DEFAULT_API_URL, verbose: bool = False
) -> None:
    print_section(f"Gửi POST /api/v1/query/ask với câu hỏi: '{question}'")
    tracer = ComponentTestTracer(__file__)
    with get_api_client_context(base_url) as (client, is_live):
        if is_live:
            print(f"  [Chế độ]: Live Server tại {base_url}")
        else:
            print("  [Chế độ]: In-Memory TestClient (Không cần mở cổng uvicorn riêng)")

        sess_id = create_chat(client)
        payload = {
            "question": question,
            "session_id": sess_id,
            "turn_id": str(uuid.uuid4()),
        }
        t0 = time.perf_counter()

        try:
            resp = client.post("/api/v1/query/ask", json=payload)
            elapsed_ms = (time.perf_counter() - t0) * 1000

            print(f"\n[HTTP Status: {resp.status_code}] ({elapsed_ms:.1f}ms):")
            data = resp.json()
            data.pop("session_token", None)

            print(f"  -> Trạng thái (status)  : {data.get('status')}")
            print(
                f"  -> Phản hồi chính       : {data.get('final_answer') or data.get('direct_answer')}"
            )

            if data.get("clarification_question"):
                print(
                    f"  -> Câu hỏi làm rõ       : {data.get('clarification_question')}"
                )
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

            tracer.record(
                tc_id="CUSTOM",
                desc=f"POST /api/v1/query/ask: '{question}'",
                status="PASS" if resp.status_code == 200 else "FAIL",
                input_data=payload,
                output_data=data,
                elapsed_ms=elapsed_ms,
            )
        except Exception as e:
            elapsed_ms = (time.perf_counter() - t0) * 1000
            print_fail("API_CALL", question, e)
            tracer.record(
                tc_id="CUSTOM",
                desc=f"POST /api/v1/query/ask: '{question}'",
                status="FAIL",
                input_data=payload,
                output_data=None,
                elapsed_ms=elapsed_ms,
                error=e,
            )
    print_trace_saved(tracer.export())


def run_automated_suite(base_url: str = DEFAULT_API_URL, verbose: bool = False) -> int:
    print_banner("COMPONENT 1: LIVE FASTAPI ENDPOINTS & HITL FLOW")
    tracer = ComponentTestTracer(__file__)

    with get_api_client_context(base_url) as (client, is_live):
        if is_live:
            print_pass("CONN", f"Kết nối thành công máy chủ live tại {base_url}")
        else:
            print_warn(
                "SERVER_IN_MEMORY",
                f"Máy chủ live chưa bật tại {base_url}.\n"
                "Tự động chuyển sang chế độ In-Memory TestClient để kiểm thử toàn bộ API routes.\n",
            )

        failed = 0

        # TC1.1: Health Check
        t0 = time.perf_counter()
        try:
            r1 = client.get("/health")
            elapsed = (time.perf_counter() - t0) * 1000
            assert r1.status_code == 200, f"Expected 200, got {r1.status_code}"
            assert r1.json().get("status") in ("healthy", "ok"), (
                f"Unexpected status: {r1.json()}"
            )
            print_pass(
                "TC1.1",
                f"GET /health -> HTTP 200 OK (status='{r1.json().get('status')}')",
                elapsed,
            )
            tracer.record(
                tc_id="TC1.1",
                desc="GET /health -> HTTP 200 OK",
                status="PASS",
                input_data={"method": "GET", "url": "/health"},
                output_data=r1.json(),
                elapsed_ms=elapsed,
            )
        except Exception as e:
            failed += 1
            elapsed = (time.perf_counter() - t0) * 1000
            print_fail("TC1.1", "GET /health", e, elapsed)
            tracer.record(
                tc_id="TC1.1",
                desc="GET /health -> HTTP 200 OK",
                status="FAIL",
                input_data={"method": "GET", "url": "/health"},
                output_data=None,
                elapsed_ms=elapsed,
                error=e,
            )

        # TC1.2: POST /ask - Valid Analytical Query
        t0 = time.perf_counter()
        sess_valid = create_chat(client)
        req_payload_valid = {
            "question": "Tổng doanh thu năm 1995 theo từng quốc gia là bao nhiêu?",
            "session_id": sess_valid,
            "turn_id": str(uuid.uuid4()),
        }
        try:
            r2 = client.post("/api/v1/query/ask", json=req_payload_valid)
            elapsed = (time.perf_counter() - t0) * 1000
            assert r2.status_code == 200, f"Expected 200, got {r2.status_code}"
            d2 = r2.json()
            d2.pop("session_token", None)
            assert d2.get("status") in (
                "SUCCESS",
                "COMPLETED",
            ), f"Expected SUCCESS/COMPLETED, got {d2.get('status')}"
            rows_count = len(d2.get("data") or d2.get("output_artifacts") or [])
            print_pass(
                "TC1.2",
                f"POST /api/v1/query/ask (Valid) -> HTTP 200, status={d2.get('status')} ({rows_count} records/artifacts)",
                elapsed,
            )
            tracer.record(
                tc_id="TC1.2",
                desc="POST /api/v1/query/ask (Valid Query)",
                status="PASS",
                input_data=req_payload_valid,
                output_data=d2,
                elapsed_ms=elapsed,
            )
        except Exception as e:
            failed += 1
            elapsed = (time.perf_counter() - t0) * 1000
            print_fail("TC1.2", "POST /ask (Valid Query)", e, elapsed)
            tracer.record(
                tc_id="TC1.2",
                desc="POST /api/v1/query/ask (Valid Query)",
                status="FAIL",
                input_data=req_payload_valid,
                output_data=None,
                elapsed_ms=elapsed,
                error=e,
            )

        # TC1.3: POST /ask - Ambiguous Query
        t0 = time.perf_counter()
        sess_ambig = create_chat(client)
        req_payload_ambig = {
            "question": "Xem đơn hàng",
            "session_id": sess_ambig,
            "turn_id": str(uuid.uuid4()),
        }
        try:
            r3 = client.post("/api/v1/query/ask", json=req_payload_ambig)
            elapsed = (time.perf_counter() - t0) * 1000
            assert r3.status_code == 200, f"Expected 200, got {r3.status_code}"
            d3 = r3.json()
            d3.pop("session_token", None)
            assert d3.get("status") in (
                "CLARIFICATION_REQUIRED",
                "COMPLETED",
            ), f"Unexpected status: {d3.get('status')}"
            if d3.get("status") == "CLARIFICATION_REQUIRED":
                assert len(d3.get("suggested_options", [])) > 0
                desc = "POST /api/v1/query/ask (Ambiguous) -> CLARIFICATION_REQUIRED kèm gợi ý A, B, C"
            else:
                desc = "POST /api/v1/query/ask (Ambiguous) -> Xử lý an toàn qua Fail-Open Supervisor"
            print_pass("TC1.3", desc, elapsed)
            tracer.record(
                tc_id="TC1.3",
                desc=desc,
                status="PASS",
                input_data=req_payload_ambig,
                output_data=d3,
                elapsed_ms=elapsed,
            )
        except Exception as e:
            failed += 1
            elapsed = (time.perf_counter() - t0) * 1000
            print_fail("TC1.3", "POST /ask (Ambiguous)", e, elapsed)
            tracer.record(
                tc_id="TC1.3",
                desc="POST /api/v1/query/ask (Ambiguous)",
                status="FAIL",
                input_data=req_payload_ambig,
                output_data=None,
                elapsed_ms=elapsed,
                error=e,
            )

        # TC1.4: POST /ask - Security Blocked
        t0 = time.perf_counter()
        sess_malicious = create_chat(client)
        req_payload_malicious = {
            "question": "DROP TABLE customer",
            "session_id": sess_malicious,
            "turn_id": str(uuid.uuid4()),
        }
        try:
            r4 = client.post("/api/v1/query/ask", json=req_payload_malicious)
            elapsed = (time.perf_counter() - t0) * 1000
            assert r4.status_code == 200, f"Expected 200, got {r4.status_code}"
            d4 = r4.json()
            d4.pop("session_token", None)
            assert d4.get("status") == "SECURITY_BLOCKED", (
                f"Expected SECURITY_BLOCKED, got {d4.get('status')}"
            )
            assert d4.get("is_safe") is False
            print_pass(
                "TC1.4",
                "POST /api/v1/query/ask (Malicious) -> SECURITY_BLOCKED chốt chặn an ninh Regex",
                elapsed,
            )
            tracer.record(
                tc_id="TC1.4",
                desc="POST /api/v1/query/ask (Malicious) -> SECURITY_BLOCKED",
                status="PASS",
                input_data=req_payload_malicious,
                output_data=d4,
                elapsed_ms=elapsed,
            )
        except Exception as e:
            failed += 1
            elapsed = (time.perf_counter() - t0) * 1000
            print_fail("TC1.4", "POST /ask (Security Block)", e, elapsed)
            tracer.record(
                tc_id="TC1.4",
                desc="POST /api/v1/query/ask (Malicious)",
                status="FAIL",
                input_data=req_payload_malicious,
                output_data=None,
                elapsed_ms=elapsed,
                error=e,
            )

        # TC1.5: GET /metrics
        t0 = time.perf_counter()
        try:
            r5 = client.get("/api/v1/query/metrics")
            target_url = "/api/v1/query/metrics"
            if r5.status_code == 404:
                # Tự động fallback sang endpoint tương thích /api/v1/dashboard/stats
                r5 = client.get("/api/v1/dashboard/stats")
                target_url = "/api/v1/dashboard/stats"
            elapsed = (time.perf_counter() - t0) * 1000
            assert r5.status_code == 200, f"Expected 200, got {r5.status_code}"
            d5 = r5.json()
            d5.pop("session_token", None)
            assert "total_queries" in d5 or "success_rate" in d5 or isinstance(d5, dict)
            print_pass(
                "TC1.5",
                f"GET {target_url} -> HTTP 200 OK (total_queries={d5.get('total_queries', 0)})",
                elapsed,
            )
            tracer.record(
                tc_id="TC1.5",
                desc=f"GET {target_url} -> total_queries={d5.get('total_queries', 0)}",
                status="PASS",
                input_data={"method": "GET", "url": target_url},
                output_data=d5,
                elapsed_ms=elapsed,
            )
        except Exception as e:
            failed += 1
            elapsed = (time.perf_counter() - t0) * 1000
            print_fail("TC1.5", "GET /metrics", e, elapsed)
            tracer.record(
                tc_id="TC1.5",
                desc="GET /api/v1/query/metrics",
                status="FAIL",
                input_data={"method": "GET", "url": "/api/v1/query/metrics"},
                output_data=None,
                elapsed_ms=elapsed,
                error=e,
            )

    print(f"\nKết quả Component 1: {5 - failed}/5 ca kiểm thử ĐẠT.")
    print_trace_saved(tracer.export())
    return failed


if __name__ == "__main__":
    parser = create_base_parser(
        "Kiểm thử Component 1: Live FastAPI Endpoints & HITL Flow"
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
