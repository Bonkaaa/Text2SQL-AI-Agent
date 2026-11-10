"""Master Interactive CLI Runner for Sub-Component Testing Suite.
Allows running single sub-components, custom parameters, or full automated evaluation.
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

SUBCOMPONENT_MODULES: dict[int, str] = {
    1: "scripts.test_subcomponents.01_test_semantic_validator",
    2: "scripts.test_subcomponents.02_test_analysis_planner",
    3: "scripts.test_subcomponents.03_test_evidence_analyzer",
    4: "scripts.test_subcomponents.04_test_response_synthesizer",
    5: "scripts.test_subcomponents.05_test_error_diagnostic",
    6: "scripts.test_subcomponents.06_test_metadata_tools",
}

MENU_TEXT = f"""
{CYAN}{BOLD}======================================================================
  AI AGENT TEXT-TO-SQL V4.0 - SUB-COMPONENT TESTING CLI MENU
======================================================================{RESET}
  {BOLD}[1]{RESET} Sub-Component 1: Deterministic Semantic Result Validator (Layer 3)
  {BOLD}[2]{RESET} Sub-Component 2: Analysis Planner Standalone (Pydantic DAG)
  {BOLD}[3]{RESET} Sub-Component 3: Evidence Analyzer & Drilldown Evaluator
  {BOLD}[4]{RESET} Sub-Component 4: Response Synthesizer & Presentation Engine (Two-Beat)
  {BOLD}[5]{RESET} Sub-Component 5: Error Diagnostic Agent Standalone (Actionable Feedback)
  {BOLD}[6]{RESET} Sub-Component 6: Strategic Metadata Discovery Tools Standalone
  ----------------------------------------------------------------------
  {BOLD}[A]{RESET} Chạy toàn bộ Sub-Component Test Suites (1 -> 6) & Báo cáo tổng hợp
  {BOLD}[Q]{RESET} Thoát
{CYAN}{BOLD}======================================================================{RESET}
"""


def run_subcomponent(
    sub_num: int,
    param: str | None = None,
    verbose: bool = False,
) -> int:
    mod_name = SUBCOMPONENT_MODULES.get(sub_num)
    if not mod_name:
        print(f"{RED}Không tìm thấy Sub-Component {sub_num}!{RESET}")
        return 1

    mod = importlib.import_module(mod_name)

    if param:
        if sub_num == 1:
            mod.test_custom_sql(param, verbose=verbose)
        elif sub_num == 5:
            mod.test_custom_error(param, error_msg="Custom Syntax or Runtime Error", verbose=verbose)
        elif sub_num == 6:
            mod.test_custom_tool_query(query=param, verbose=verbose)
        else:
            mod.test_custom_question(param, verbose=verbose)
        return 0
    else:
        return mod.run_automated_suite(verbose=verbose)


def run_all_suites(verbose: bool = False) -> None:
    print_banner("CHẠY TOÀN BỘ TEST SUITE CÁC SUB-COMPONENTS (1 -> 6)")
    results: dict[str, str] = {}
    t_start = time.perf_counter()

    for i in range(1, 7):
        print(f"\n{BOLD}>>> Khởi chạy Sub-Component {i}...{RESET}")
        try:
            failed = run_subcomponent(i, verbose=verbose)
            results[f"Sub-Comp {i}"] = (
                f"{GREEN}PASS{RESET}" if not failed else f"{RED}FAIL{RESET}"
            )
        except Exception as e:
            results[f"Sub-Comp {i}"] = f"{RED}ERROR: {e}{RESET}"

    total_time = time.perf_counter() - t_start

    print_banner(f"BẢNG TỔNG HỢP KẾT QUẢ KIỂM THỬ SUB-COMPONENTS ({total_time:.2f}s)")
    for comp, status in results.items():
        print(f"  {comp:<18}: {status}")
    print()


def interactive_menu(verbose: bool = False) -> None:
    while True:
        try:
            print(MENU_TEXT)
            choice = input(
                f"{CYAN}Vui lòng chọn số (1..6), [A] để chạy tất cả, hoặc [Q] để thoát > {RESET}"
            ).strip()

            if choice.lower() in ("q", "quit", "exit"):
                print("Tạm biệt!")
                break
            elif choice.upper() == "A":
                run_all_suites(verbose=verbose)
            elif choice in [str(i) for i in range(1, 7)]:
                sub_num = int(choice)
                sub_choice = input(
                    "Nhập [T] để chạy Test Suite tự động, hoặc nhập câu hỏi/SQL riêng: "
                ).strip()
                if sub_choice.upper() == "T" or not sub_choice:
                    run_subcomponent(sub_num, verbose=verbose)
                else:
                    run_subcomponent(sub_num, param=sub_choice, verbose=verbose)
            else:
                print(f"{YELLOW}Lựa chọn không hợp lệ. Vui lòng thử lại.{RESET}")
        except (KeyboardInterrupt, EOFError):
            print("\nĐã ngắt thao tác.")
            break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Master Test Runner cho Sub-Components của AI Agent"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Chạy toàn bộ test suites từ Sub-Component 1 đến 6 tự động.",
    )
    parser.add_argument(
        "-s",
        "--subcomponent",
        type=int,
        choices=range(1, 7),
        default=None,
        help="Chỉ định số hiệu sub-component muốn chạy (1..6).",
    )
    parser.add_argument(
        "-p",
        "--param",
        type=str,
        default=None,
        help="Câu hỏi hoặc câu SQL tùy ý muốn truyền vào sub-component.",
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
    elif args.subcomponent is not None:
        run_subcomponent(args.subcomponent, param=args.param, verbose=args.verbose)
    else:
        interactive_menu(verbose=args.verbose)

