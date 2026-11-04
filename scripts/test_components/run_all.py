"""Master Interactive CLI Runner for AI Agent Component Testing Suite.
Allows running single components, custom questions, or full automated evaluation.
"""

from __future__ import annotations

import argparse
import importlib
import sys
import time
from pathlib import Path

# Ensure repo root is available
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.test_components.common import (
    BOLD,
    CYAN,
    GREEN,
    RED,
    RESET,
    YELLOW,
    print_banner,
)

COMPONENT_MODULES: dict[int, str] = {
    1: "scripts.test_components.01_test_preflight_gatekeeper",
    2: "scripts.test_components.02_test_schema_retriever",
    3: "scripts.test_components.03_test_sql_generator",
    4: "scripts.test_components.04_test_control_pipeline",
    5: "scripts.test_components.05_test_consultation_agent",
    6: "scripts.test_components.06_test_analytics_subgraph",
    7: "scripts.test_components.07_test_supervisor_orchestrator",
    8: "scripts.test_components.08_test_api_endpoints",
}

MENU_TEXT = f"""
{CYAN}{BOLD}======================================================================
  AI AGENT TEXT-TO-SQL V4.0 - COMPONENT TESTING CLI MENU
======================================================================{RESET}
  {BOLD}[1]{RESET} Component 1: Pre-flight Gatekeeper (Regex Guard & LLM Clarify)
  {BOLD}[2]{RESET} Component 2: Schema & Categorical Retriever (BFS & Literal Match)
  {BOLD}[3]{RESET} Component 3: Task SQL Generator (DuckDB Dialect & Retry Feedback)
  {BOLD}[4]{RESET} Component 4: Deterministic Control Pipeline (AST, RBAC, Cost, Warehouse)
  {BOLD}[5]{RESET} Component 5: Consultation SubAgent (Catalog Q&A, 0 SQL)
  {BOLD}[6]{RESET} Component 6: Analytics Subgraph (Multi-Query Loop & Data Hydration)
  {BOLD}[7]{RESET} Component 7: Master Deep Agent Supervisor (Pure Orchestrator)
  {BOLD}[8]{RESET} Component 8: Live FastAPI Endpoints & HITL Flow (Cần uvicorn)
  ----------------------------------------------------------------------
  {BOLD}[A]{RESET} Chạy toàn bộ Test Suite tự động (1 -> 7) & Báo cáo tổng hợp
  {BOLD}[Q]{RESET} Thoát
{CYAN}{BOLD}======================================================================{RESET}
"""


def run_component(
    comp_num: int, question: str | None = None, verbose: bool = False
) -> int:
    mod_name = COMPONENT_MODULES.get(comp_num)
    if not mod_name:
        print(f"{RED}Không tìm thấy Component {comp_num}!{RESET}")
        return 1

    mod = importlib.import_module(mod_name)

    if question:
        if comp_num == 4:
            mod.test_custom_sql(question, verbose=verbose)
        else:
            mod.test_custom_question(question, verbose=verbose)
        return 0
    else:
        return mod.run_automated_suite(verbose=verbose)


def run_all_suites(verbose: bool = False) -> None:
    print_banner("CHẠY TOÀN BỘ TEST SUITE CÁC THÀNH PHẦN (1 -> 7)")
    results: dict[str, str] = {}
    t_start = time.perf_counter()

    for i in range(1, 8):
        print(f"\n{BOLD}>>> Khởi chạy Component {i}...{RESET}")
        try:
            failed = run_component(i, verbose=verbose)
            results[f"Component {i}"] = (
                f"{GREEN}PASS{RESET}" if not failed else f"{RED}FAIL{RESET}"
            )
        except Exception as e:
            results[f"Component {i}"] = f"{RED}ERROR: {e}{RESET}"

    total_time = time.perf_counter() - t_start

    print_banner(f"BẢNG TỔNG HỢP KẾT QUẢ KIỂM THỬ ({total_time:.2f}s)")
    for comp, status in results.items():
        print(f"  {comp:<15}: {status}")
    print()


def interactive_menu(verbose: bool = False) -> None:
    while True:
        try:
            print(MENU_TEXT)
            choice = input(
                f"{CYAN}Vui lòng chọn số (1..8), [A] để chạy tất cả, hoặc [Q] để thoát > {RESET}"
            ).strip()

            if choice.lower() in ("q", "quit", "exit"):
                print("Tạm biệt!")
                break
            elif choice.upper() == "A":
                run_all_suites(verbose=verbose)
            elif choice in [str(i) for i in range(1, 9)]:
                comp_num = int(choice)
                sub_choice = (
                    input(
                        "Nhập [T] để chạy Test Suite tự động, hoặc nhập câu hỏi/câu lệnh riêng: "
                    ).strip()
                )
                if sub_choice.upper() == "T" or not sub_choice:
                    run_component(comp_num, verbose=verbose)
                else:
                    run_component(comp_num, question=sub_choice, verbose=verbose)
            else:
                print(f"{YELLOW}Lựa chọn không hợp lệ. Vui lòng thử lại.{RESET}")
        except (KeyboardInterrupt, EOFError):
            print("\nĐã ngắt thao tác.")
            break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Master Test Runner cho AI Agent Components"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Chạy toàn bộ test suites từ Component 1 đến 7 tự động.",
    )
    parser.add_argument(
        "-c",
        "--component",
        type=int,
        choices=range(1, 9),
        default=None,
        help="Chỉ định số hiệu component muốn chạy (1..8).",
    )
    parser.add_argument(
        "-q",
        "--question",
        type=str,
        default=None,
        help="Câu hỏi tùy ý muốn truyền vào component.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="In chi tiết log và payload.",
    )
    args = parser.parse_args()

    if args.all:
        run_all_suites(verbose=args.verbose)
    elif args.component is not None:
        run_component(args.component, question=args.question, verbose=args.verbose)
    else:
        interactive_menu(verbose=args.verbose)
