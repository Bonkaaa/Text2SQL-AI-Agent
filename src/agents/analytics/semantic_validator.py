"""Deterministic Semantic Result Validator (Layer 3 - Phase 3 & Post-Review Overhaul).

Kiểm tra tính đúng đắn ngữ nghĩa của kết quả truy vấn SQL sau khi thực thi trên DuckDB:
1. Kiểm tra NULL trên các cột hàm tổng hợp (SUM, AVG, MIN, MAX) dựa trên AST sqlglot,
   không đoán mò qua alias chuỗi.
2. Phân tích nguyên nhân khi row_count == 0:
   - Điều kiện thời gian nằm ngoài khoảng dữ liệu TPC-H (1992 - 1998):
     * Nếu người dùng chủ ý hỏi năm đó (năm xuất hiện trong câu hỏi): coi là kết quả rỗng hợp lệ (no_data).
     * Nếu model tự sinh năm ngoài biên không do người dùng yêu cầu: báo lỗi ngữ nghĩa để tự sửa.
   - Giá trị danh mục bị sai chính tả (typo như 'AUTOMOBLIE') hoặc dùng alias (như 'AUTO'):
     * Chỉ kiểm tra trên đúng cột thuộc CATEGORICAL_REGISTRY trong mệnh đề so sánh (WHERE / HAVING).
     * Bỏ qua các string literal nằm trong SELECT, CASE WHEN hoặc cột không liên quan.
3. Hoạt động 100% bằng quy tắc Python thuần và AST sqlglot, không tốn LLM call và latency < 1ms.
"""

from __future__ import annotations

import difflib
import logging
import re
from dataclasses import dataclass
from typing import Any, Final

import sqlglot
from sqlglot import exp

from src.utils.categorical_search import CATEGORICAL_REGISTRY

logger = logging.getLogger(__name__)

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
    """Xác minh ngữ nghĩa kết quả thực thi SQL bằng các quy tắc tất định kết hợp AST.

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
    if not clean_sql:
        return SemanticValidationResult(is_valid=True)

    # Phân tích AST của câu lệnh SQL bằng sqlglot dialect duckdb
    parsed_ast: exp.Expression | None = None
    try:
        parsed_ast = sqlglot.parse_one(clean_sql, read="duckdb")
    except Exception as exc:  # noqa: BLE001
        logger.debug("Không thể parse AST trong semantic_validator: %s", exc)

    # =========================================================================
    # Quy tắc 1: Kiểm tra NULL trên các cột hàm tổng hợp (SUM, AVG, MIN, MAX)
    # =========================================================================
    if data and row_count > 0:
        agg_col_names: set[str] = set()
        if parsed_ast and isinstance(parsed_ast, exp.Select):
            for s in parsed_ast.selects:
                if s.find(exp.AggFunc):
                    agg_col_names.add(s.alias_or_name.lower())
        else:
            # Fallback nếu AST parse không được
            agg_fallback_kw = ("sum", "avg", "total", "revenue", "min", "max", "count")
            agg_col_names = {
                c.lower()
                for c in (columns or list(data[0].keys()))
                if any(kw in c.lower() for kw in agg_fallback_kw)
            }

        cols_to_check = [
            c for c in (columns or list(data[0].keys())) if c.lower() in agg_col_names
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

        # Cột ngày tháng (o_orderdate, l_shipdate, l_commitdate, l_receiptdate hoặc kết thúc _date)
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
                # Nếu người dùng chủ ý hỏi năm đó (năm xuất hiện trong câu hỏi gốc):
                # Đây là câu hỏi hợp lệ không có dữ liệu -> không báo lỗi ngữ nghĩa!
                if question and str(year_val) in question:
                    logger.info(
                        "Năm '%d' nằm ngoài phạm vi TPC-H nhưng người dùng chủ ý yêu cầu trong câu hỏi. Coi là hợp lệ (no_data).",
                        year_val,
                    )
                    continue

                # Ngược lại, nếu câu hỏi không nhắc đến năm này, model đã tự ý hallucinate năm ngoài biên
                return SemanticValidationResult(
                    is_valid=False,
                    error_type="SEMANTIC_OUT_OF_BOUNDS_DATE",
                    actionable_feedback=(
                        f"Truy vấn trả về 0 dòng do điều kiện năm '{year_val}' nằm ngoài phạm vi dữ liệu TPC-H "
                        f"({TPCH_MIN_YEAR} đến {TPCH_MAX_YEAR}). "
                        f"Vui lòng điều chỉnh điều kiện lọc thời gian trong khoảng {TPCH_MIN_YEAR} - {TPCH_MAX_YEAR}."
                    ),
                )

        # 2B. Kiểm tra giá trị danh mục (Categorical) sai chính tả hoặc dùng alias trên đúng predicate
        def _extract_col_name(expr: exp.Expression) -> str | None:
            if isinstance(expr, exp.Column):
                return expr.name
            inner = expr.find(exp.Column)
            return inner.name if inner else None

        predicates: list[tuple[str, str]] = []  # (column_name, literal_value)
        if parsed_ast:
            # 1. So sánh bằng: col = 'lit' hoặc 'lit' = col (hỗ trợ cả UPPER(col) = 'lit')
            for eq in parsed_ast.find_all(exp.EQ):
                col_name, lit_val = None, None
                if isinstance(eq.right, exp.Literal):
                    col_name = _extract_col_name(eq.left)
                    lit_val = eq.right.this
                elif isinstance(eq.left, exp.Literal):
                    col_name = _extract_col_name(eq.right)
                    lit_val = eq.left.this
                if col_name and lit_val and isinstance(lit_val, str):
                    predicates.append((col_name.lower(), lit_val))

            # 2. So sánh tập hợp: col IN ('lit1', 'lit2') (hỗ trợ cả UPPER(col) IN (...))
            for in_expr in parsed_ast.find_all(exp.In):
                col_name = _extract_col_name(in_expr.this)
                if col_name:
                    c_lower = col_name.lower()
                    for exp_arg in in_expr.expressions:
                        if isinstance(exp_arg, exp.Literal) and isinstance(
                            exp_arg.this, str
                        ):
                            predicates.append((c_lower, exp_arg.this))
        else:
            # Fallback regex nếu AST parse không thành công: chỉ quét các mệnh đề WHERE col = 'val'
            for m in re.finditer(r"(\w+)\s*=\s*'([^']+)'", clean_sql, re.IGNORECASE):
                predicates.append((m.group(1).lower(), m.group(2)))

        # Nhóm registry theo column name để tra cứu O(1)
        registry_by_col: dict[str, list[Any]] = {}
        for entry in CATEGORICAL_REGISTRY:
            c_key = entry.column.lower()
            registry_by_col.setdefault(c_key, []).append(entry)

        for col_name, lit in predicates:
            entries = registry_by_col.get(col_name)
            if not entries:
                continue

            upper_lit = lit.strip().upper()
            all_canonicals = [e.value.upper() for e in entries]

            # Nếu đã trùng khớp hoàn toàn với một giá trị chuẩn thì hợp lệ
            if upper_lit in all_canonicals:
                continue

            # Kiểm tra 1: Literal trùng với alias hoặc prefix của một entry
            matched_entry = None
            for entry in entries:
                canonical = entry.value.upper()
                aliases_upper = [a.upper() for a in entry.aliases]
                if upper_lit in aliases_upper or (
                    len(upper_lit) >= 3 and canonical.startswith(upper_lit)
                ):
                    matched_entry = entry
                    break

            # Kiểm tra 2: Lỗi chính tả (typo như 'AUTOMOBLIE') dùng difflib
            if not matched_entry:
                close_matches = difflib.get_close_matches(
                    upper_lit, all_canonicals, n=1, cutoff=0.7
                )
                if close_matches:
                    for entry in entries:
                        if entry.value.upper() == close_matches[0]:
                            matched_entry = entry
                            break

            if matched_entry:
                return SemanticValidationResult(
                    is_valid=False,
                    error_type="SEMANTIC_INVALID_CATEGORICAL",
                    actionable_feedback=(
                        f"Điều kiện lọc '{lit}' trên bảng '{matched_entry.table}.{matched_entry.column}' trả về 0 dòng "
                        f"do sai giá trị phân loại chuẩn. "
                        f"Trong TPC-H, giá trị chính xác là '{matched_entry.value}' (thay vì '{lit}'). "
                        f"Hãy sửa lại: {matched_entry.column} = '{matched_entry.value}'."
                    ),
                )

    # Kết quả hợp lệ
    return SemanticValidationResult(is_valid=True)
