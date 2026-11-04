"""Common test utilities for AI Agent Component Testing Suite.
Pure standard library: ANSI formatting, CLI parser helpers, and environment verification.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Any, Callable

# Ensure repository root is on sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# ANSI Color codes (supported natively in modern Windows Terminal & PowerShell)
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"


def print_banner(title: str) -> None:
    line = "=" * 70
    print(f"\n{CYAN}{BOLD}{line}{RESET}")
    print(f"{CYAN}{BOLD}  {title}{RESET}")
    print(f"{CYAN}{BOLD}{line}{RESET}\n")


def print_section(name: str) -> None:
    print(f"\n{BOLD}--- {name} ---{RESET}")


def print_pass(tc_id: str, desc: str, elapsed_ms: float = 0.0) -> None:
    time_str = f" ({elapsed_ms:.1f}ms)" if elapsed_ms > 0 else ""
    print(f"  {GREEN}[PASS]{RESET} {BOLD}{tc_id}{RESET}: {desc}{time_str}")


def print_fail(tc_id: str, desc: str, error: Any, elapsed_ms: float = 0.0) -> None:
    time_str = f" ({elapsed_ms:.1f}ms)" if elapsed_ms > 0 else ""
    print(f"  {RED}[FAIL]{RESET} {BOLD}{tc_id}{RESET}: {desc}{time_str}")
    print(f"         {RED}Error: {error}{RESET}")


def print_warn(tc_id: str, desc: str) -> None:
    print(f"  {YELLOW}[WARN]{RESET} {BOLD}{tc_id}{RESET}: {desc}")


def check_prerequisites(require_db: bool = True) -> bool:
    """Kiểm tra điều kiện môi trường (.env, API keys, database) trước khi test."""
    from src.config import get_settings

    settings = get_settings()
    has_gemini = bool(settings.google_api_key or os.getenv("GEMINI_API_KEY"))
    has_openai = bool(settings.openai_api_key or os.getenv("OPENAI_API_KEY"))

    if not (has_gemini or has_openai):
        print_warn("ENV", "Chưa cấu hình GEMINI_API_KEY hoặc OPENAI_API_KEY trong .env!")

    if require_db:
        db_path = Path(settings.duckdb_database_path).resolve()
        if not db_path.exists():
            print_warn(
                "DB",
                f"Không tìm thấy DuckDB tại {db_path}. Vui lòng chạy: python scripts/init_db.py",
            )
            return False
    return True


def create_base_parser(description: str) -> argparse.ArgumentParser:
    """Tạo parser chuẩn hóa cho tất cả các component test scripts."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "-q",
        "--question",
        type=str,
        default=None,
        help="Câu hỏi nghiệp vụ tùy ý do bạn tự đặt để kiểm thử trực tiếp.",
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help="Bật chế độ REPL tương tác, gõ câu hỏi liên tục từ bàn phím.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="In chi tiết dữ liệu thô (raw payload, tokens, execution trace).",
    )
    return parser


def run_interactive_loop(
    title: str,
    handler: Callable[[str], None],
    prompt: str = "Nhập câu hỏi test (hoặc 'exit' để thoát) > ",
) -> None:
    """Vòng lặp REPL nhập liệu trực tiếp từ terminal."""
    print_banner(f"INTERACTIVE MODE: {title}")
    while True:
        try:
            user_input = input(f"\n{CYAN}{prompt}{RESET}").strip()
            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit", "q"):
                print("Thoát chế độ tương tác.")
                break
            handler(user_input)
        except (KeyboardInterrupt, EOFError):
            print("\nĐã ngắt tương tác.")
            break
