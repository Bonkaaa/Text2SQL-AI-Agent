"""Common test utilities for AI Agent Component Testing Suite.
Pure standard library: ANSI formatting, CLI parser helpers, and environment verification.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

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


def extract_text_content(content: Any) -> str:
    """Trích xuất chuỗi văn bản sạch từ message.content (hỗ trợ cả str và list parts của LangChain/Gemini)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict) and "text" in part:
                parts.append(str(part["text"]))
        return "\n".join(parts)
    return str(content)


def check_prerequisites(require_db: bool = True) -> bool:
    """Kiểm tra điều kiện môi trường (.env, API keys, database) trước khi test."""
    from src.config import get_settings

    settings = get_settings()
    has_gemini = bool(
        settings.gemini_api_key
        or os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
    )
    has_openai = bool(settings.openai_api_key or os.getenv("OPENAI_API_KEY"))
    has_deepseek = bool(settings.deepseek_api_key or os.getenv("DEEPSEEK_API_KEY"))
    has_mistral = bool(settings.mistral_api_key or os.getenv("MISTRAL_API_KEY"))

    if not (has_gemini or has_openai or has_deepseek or has_mistral):
        print_warn(
            "ENV",
            "Chưa cấu hình API Key (GEMINI_API_KEY, OPENAI_API_KEY, ...) trong .env!",
        )

    if require_db:
        db_path = Path(settings.duckdb_path).resolve()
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
