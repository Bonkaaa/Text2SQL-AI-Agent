"""Deterministic Semantic Result Validator (Layer 3 - Phase 3).

Kiểm tra tính đúng đắn ngữ nghĩa của kết quả truy vấn SQL sau khi thực thi trên DuckDB:
1. Kiểm tra NULL trên các cột hàm tổng hợp (SUM, AVG, MIN, MAX).
2. Phát hiện các lỗi silent execution failure khi row_count == 0:
   - Điều kiện thời gian nằm ngoài khoảng dữ liệu TPC-H (1992 - 1998).
   - Giá trị danh mục bị sai chính tả hoặc dùng từ viết tắt (ví dụ: 'AUTO' thay vì 'AUTOMOBILE').
3. Hoạt động 100% bằng quy tắc Python thuần, không tốn LLM call và latency < 1ms khi kết quả hợp lệ.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Final

from src.utils.categorical_search import CATEGORICAL_REGISTRY

# Phạm vi thời gian chuẩn của TPC-H benchmark (Orders & Lineitem)
TPCH_MIN_YEAR: Final[int] = 1992
TPCH_MAX_YEAR: Final[int] = 1998


@dataclass
class SemanticValidationResult:
    """Kết quả xác minh ngữ nghĩa sau thực thi."""

    is_valid: bool
    error_type: str | None = None
    actionable_feedback: str | None = None


def validate_execution_semantics(
    sql: str,
    data: list[dict[str, Any]] | None,
    columns: list[str] | None,
    row_count: int,
    question: str = "",
) -> SemanticValidationResult:
    """Xác minh ngữ nghĩa kết quả thực thi SQL bằng các quy tắc tất định.

    Args:
        sql: Câu lệnh SQL đã thực thi.
        data: Dữ liệu kết quả từ database.
        columns: Danh sách tên cột kết quả.
        row_count: Số lượng dòng trả về.
        question: Câu hỏi ban đầu của người dùng (tùy chọn).

    Returns:
        SemanticValidationResult với is_valid=True nếu hợp lệ, False kèm feedback nếu có lỗi ngữ nghĩa.
    """
    clean_sql = sql.strip() if sql else ""

    # =========================================================================
    # Quy tắc 1: Kiểm tra NULL trên các cột tổng hợp khi có dữ liệu
    # =========================================================================
    if data and row_count > 0:
        agg_keywords = (
            "sum",
            "avg",
            "total",
            "revenue",
            "bal",
            "cost",
            "price",
            "amount",
        )
        cols_to_check = [
            c
            for c in (columns or list(data[0].keys()))
            if any(kw in c.lower() for kw in agg_keywords)
        ]
        for col in cols_to_check:
            # Nếu tất cả các dòng đều có giá trị col là None
            if all(row.get(col) is None for row in data):
                return SemanticValidationResult(
                    is_valid=False,
                    error_type="SEMANTIC_NULL_AGGREGATE",
                    actionable_feedback=(
                        f"Cột tổng hợp '{col}' bị giá trị NULL trên toàn bộ các dòng kết quả. "
                        "Hãy kiểm tra lại phép toán tổng hợp hoặc thêm hàm COALESCE/NULLIF xử lý giá trị rỗng."
                    ),
                )

    # =========================================================================
    # Quy tắc 2: Phân tích nguyên nhân khi kết quả rỗng (row_count == 0)
    # =========================================================================
    if row_count == 0:
        # 2A. Kiểm tra năm vượt ngoài biên dữ liệu TPC-H (1992 - 1998)
        # Chỉ trích xuất số năm trong ngữ cảnh ngày tháng hợp lệ, tránh bắt nhầm LIMIT 2000 hay ID số
        years_found: set[int] = set()

        # Định dạng chuỗi ngày YYYY-MM-DD
        for y_str in re.findall(r"['\"](19\d\d|20\d\d)-\d{2}-\d{2}", clean_sql):
            years_found.add(int(y_str))

        # Hàm extract(year from ...) hoặc year(...)
        for y_str in re.findall(
            r"(?:extract\s*\(\s*year\s+from\s+[^)]+\)|year\s*\([^)]+\))\s*(?:=|<|>|<=|>=|!=|\bin\b)\s*['\"]?(19\d\d|20\d\d)\b",
            clean_sql,
            re.IGNORECASE,
        ):
            years_found.add(int(y_str))

        # Cột ngày tháng (o_orderdate, l_shipdate, l_commitdate, l_receiptdate hoặc tên kết thúc _date)
        for y_str in re.findall(
            r"(?:\w*date\b)\s*(?:=|<|>|<=|>=|!=|\bbetween\b|\bin\b)\s*['\"]?(?:date\s*)?['\"]?(19\d\d|20\d\d)\b",
            clean_sql,
            re.IGNORECASE,
        ):
            years_found.add(int(y_str))

        # Cú pháp BETWEEN 'YYYY' AND 'YYYY' trong bối cảnh ngày
        for y_pair in re.findall(
            r"\bbetween\s+['\"](19\d\d|20\d\d)[^'\"]*['\"]\s+and\s+['\"](19\d\d|20\d\d)[^'\"]*['\"]",
            clean_sql,
            re.IGNORECASE,
        ):
            for single_y in y_pair:
                years_found.add(int(single_y))

        for year_val in sorted(years_found):
            if year_val < TPCH_MIN_YEAR or year_val > TPCH_MAX_YEAR:
                return SemanticValidationResult(
                    is_valid=False,
                    error_type="SEMANTIC_OUT_OF_BOUNDS_DATE",
                    actionable_feedback=(
                        f"Truy vấn trả về 0 dòng do điều kiện năm '{year_val}' nằm ngoài phạm vi dữ liệu TPC-H "
                        f"({TPCH_MIN_YEAR} đến {TPCH_MAX_YEAR}). "
                        f"Vui lòng điều chỉnh điều kiện lọc thời gian trong khoảng {TPCH_MIN_YEAR} - {TPCH_MAX_YEAR}."
                    ),
                )

        # 2B. Kiểm tra giá trị chuỗi lọc WHERE có phải là alias/từ viết tắt sai danh mục chuẩn không
        str_literals = re.findall(r"'([^']+)'", clean_sql)
        for lit in str_literals:
            upper_lit = lit.strip().upper()
            for entry in CATEGORICAL_REGISTRY:
                canonical = entry.value.upper()
                if upper_lit == canonical:
                    continue
                # So khớp nếu literal trùng với alias hoặc là prefix/viết tắt của canonical
                aliases_upper = [a.upper() for a in entry.aliases]
                if upper_lit in aliases_upper or (
                    len(upper_lit) >= 3 and canonical.startswith(upper_lit)
                ):
                    return SemanticValidationResult(
                        is_valid=False,
                        error_type="SEMANTIC_INVALID_CATEGORICAL",
                        actionable_feedback=(
                            f"Điều kiện lọc '{lit}' trên bảng '{entry.table}.{entry.column}' trả về 0 dòng "
                            f"do sai giá trị phân loại chuẩn. "
                            f"Trong TPC-H, giá trị chính xác là '{entry.value}' (thay vì '{lit}'). "
                            f"Hãy sửa lại: {entry.column} = '{entry.value}'."
                        ),
                    )

    # Kết quả hợp lệ
    return SemanticValidationResult(is_valid=True)
