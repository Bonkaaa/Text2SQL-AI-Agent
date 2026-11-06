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
    db_connector: Any | None = None,
) -> SemanticValidationResult:
    """Xác minh ngữ nghĩa kết quả thực thi SQL bằng các quy tắc tất định kết hợp AST.

    Args:
        sql: Câu lệnh SQL đã thực thi.
        data: Dữ liệu kết quả từ database.
        columns: Danh sách tên cột kết quả.
        row_count: Số lượng dòng trả về.
        question: Câu hỏi ban đầu của người dùng (tùy chọn).
        db_connector: Warehouse connector để chạy probe check khi cần (tùy chọn).

    Returns:
        SemanticValidationResult với is_valid=True nếu hợp lệ, False kèm feedback nếu có lỗi ngữ nghĩa.
    """
    clean_sql = sql.strip() if sql else ""
    if not clean_sql:
        return SemanticValidationResult(is_valid=True)

    # Phân tích AST của câu lệnh SQL bằng sqlglot dialect duckdb
    parsed_ast: exp.Expression | None = None
    is_scalar_agg = False
    filtering_nodes: list[exp.Expression] = []

    try:
        parsed_ast = sqlglot.parse_one(clean_sql, read="duckdb")
        if parsed_ast:
            # Thu thập toàn bộ mệnh đề lọc trên cây AST (bao gồm cả root, CTEs và Subqueries - ISSUE-03)
            filtering_nodes = list(parsed_ast.find_all(exp.Where)) + list(
                parsed_ast.find_all(exp.Having)
            )

            has_group = bool(parsed_ast.find(exp.Group))
            has_select_aggs = any(
                s.find(exp.AggFunc)
                for s in (parsed_ast.selects if hasattr(parsed_ast, "selects") else [])
            )
            is_scalar_agg = has_select_aggs and not has_group
    except Exception as exc:  # noqa: BLE001
        logger.debug("Không thể parse AST trong semantic_validator: %s", exc)

    # =========================================================================
    # Quy tắc 1: Kiểm tra NULL trên các cột hàm tổng hợp (SUM, AVG, MIN, MAX)
    # =========================================================================
    all_aggs_null = False
    has_zero_count = False
    all_metrics_null = False

    if data and row_count > 0:
        agg_col_names: set[str] = set()
        count_col_names: set[str] = set()

        if parsed_ast and hasattr(parsed_ast, "selects"):
            for idx, s in enumerate(parsed_ast.selects):
                if s.find(exp.AggFunc):
                    # ISSUE-04: Khớp alias, tên cột theo vị trí projection và chuỗi SQL biểu thức
                    if s.alias_or_name:
                        agg_col_names.add(s.alias_or_name.lower())
                    if columns and idx < len(columns):
                        agg_col_names.add(columns[idx].lower())
                    agg_col_names.add(s.sql().lower())

                    if s.find(exp.Count):
                        if s.alias_or_name:
                            count_col_names.add(s.alias_or_name.lower())
                        if columns and idx < len(columns):
                            count_col_names.add(columns[idx].lower())
                        count_col_names.add(s.sql().lower())
        else:
            # Fallback nếu AST parse không được
            agg_fallback_kw = (
                "sum",
                "avg",
                "total",
                "revenue",
                "min",
                "max",
                "count",
            )
            agg_col_names = {
                c.lower()
                for c in (columns or list(data[0].keys()))
                if any(kw in c.lower() for kw in agg_fallback_kw)
            }
            count_col_names = {
                c.lower()
                for c in (columns or list(data[0].keys()))
                if "count" in c.lower()
            }

        cols_to_check = [
            c for c in (columns or list(data[0].keys())) if c.lower() in agg_col_names
        ]
        count_cols = [c for c in cols_to_check if c.lower() in count_col_names]
        metric_cols = [c for c in cols_to_check if c.lower() not in count_col_names]

        # ISSUE-05: Kiểm tra xem có cột count nào = 0 không
        has_zero_count = bool(
            count_cols
            and any(any(row.get(col) == 0 for col in count_cols) for row in data)
        )

        all_metrics_null = bool(
            metric_cols
            and all(all(row.get(col) is None for row in data) for col in metric_cols)
        )

        if cols_to_check and all(
            all(row.get(col) is None for row in data) for col in cols_to_check
        ):
            all_aggs_null = True

        has_filter = bool(filtering_nodes)
        if all_aggs_null or (has_zero_count and all_metrics_null):
            if is_scalar_agg and has_filter:
                # Trong SQL chuẩn (DuckDB), scalar aggregate không có GROUP BY trên tập lọc rỗng
                # trả về đúng 1 dòng với giá trị NULL cho SUM/AVG/MIN/MAX (hoặc 0 cho COUNT).
                # Đây là ứng viên kết quả rỗng hợp lệ (tương đương row_count == 0).
                # Tiếp tục chuyển xuống Quy tắc 2 để kiểm tra xem rỗng do date hay categorical typo.
                pass
            elif not has_zero_count:
                col_err = cols_to_check[0] if cols_to_check else "aggregate"
                return SemanticValidationResult(
                    is_valid=False,
                    error_type="SEMANTIC_NULL_AGGREGATE",
                    actionable_feedback=(
                        f"Cột tổng hợp '{col_err}' bị giá trị NULL trên toàn bộ các dòng kết quả. "
                        "Hãy kiểm tra lại phép toán tổng hợp hoặc thêm hàm COALESCE/NULLIF xử lý giá trị rỗng."
                    ),
                )

    # =========================================================================
    # Quy tắc 2: Phân tích nguyên nhân khi kết quả rỗng (row_count == 0 hoặc scalar aggregate rỗng)
    # =========================================================================
    # ISSUE-05: Khi COUNT(*) = 0 thì row_count == 1 nhưng input thực sự là rỗng!
    is_empty_result = (
        (row_count == 0)
        or (
            is_scalar_agg
            and (
                all_aggs_null or has_zero_count or (has_zero_count and all_metrics_null)
            )
        )
        or (has_zero_count and all_metrics_null)
    )
    if is_empty_result:
        # 2A. Kiểm tra năm vượt ngoài biên dữ liệu TPC-H (1992 - 1998)
        years_found: set[int] = set()

        if filtering_nodes:
            # Ưu tiên trích xuất từ các predicate trong WHERE / HAVING thông qua AST
            for fnode in filtering_nodes:
                for lit in fnode.find_all(exp.Literal):
                    val = str(lit.this)
                    m = re.search(r"\b(19\d\d|20\d\d)\b", val)
                    if m:
                        y = int(m.group(1))
                        # Kiểm tra xem literal này có thuộc biểu thức ngày tháng không
                        ancestor = lit.parent
                        while (
                            ancestor
                            and ancestor != fnode
                            and not isinstance(
                                ancestor,
                                (exp.Predicate, exp.Binary, exp.Between, exp.In),
                            )
                        ):
                            ancestor = ancestor.parent
                        if ancestor:
                            expr_sql = ancestor.sql().lower()
                            if any(
                                k in expr_sql
                                for k in [
                                    "date",
                                    "year",
                                    "shipdate",
                                    "orderdate",
                                    "commitdate",
                                    "receiptdate",
                                ]
                            ):
                                years_found.add(y)
        else:
            # Fallback regex nếu AST parse không thành công
            for y_str in re.findall(r"['\"](19\d\d|20\d\d)-\d{2}-\d{2}", clean_sql):
                years_found.add(int(y_str))

            for y_str in re.findall(
                r"(?:extract\s*\(\s*year\s+from\s+[^)]+\)|year\s*\([^)]+\))\s*(?:=|<|>|<=|>=|!=|\bin\b|\bbetween\b)\s*['\"]?(19\d\d|20\d\d)\b",
                clean_sql,
                re.IGNORECASE,
            ):
                years_found.add(int(y_str))

            for y_str in re.findall(
                r"(?:\w*date\b)\s*(?:=|<|>|<=|>=|!=|\bbetween\b|\bin\b)\s*['\"]?(?:date\s*)?['\"]?(19\d\d|20\d\d)\b",
                clean_sql,
                re.IGNORECASE,
            ):
                years_found.add(int(y_str))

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

        # 2B. Kiểm tra giá trị danh mục (Categorical) sai chính tả hoặc dùng alias trên mệnh đề lọc (WHERE / HAVING)
        def _extract_col_name(expr: exp.Expression) -> str | None:
            if isinstance(expr, exp.Column):
                return expr.name
            inner = expr.find(exp.Column)
            return inner.name if inner else None

        predicates: list[tuple[str, str]] = []  # (column_name, literal_value)
        if filtering_nodes:
            # Duyệt các điều kiện lọc trong WHERE / HAVING, bỏ qua hoàn toàn SELECT / CASE WHEN
            for fnode in filtering_nodes:
                for eq in fnode.find_all(exp.EQ):
                    col_name, lit_val = None, None
                    if isinstance(eq.right, exp.Literal):
                        col_name = _extract_col_name(eq.left)
                        lit_val = eq.right.this
                    elif isinstance(eq.left, exp.Literal):
                        col_name = _extract_col_name(eq.right)
                        lit_val = eq.left.this
                    if col_name and lit_val and isinstance(lit_val, str):
                        predicates.append((col_name.lower(), lit_val))

                for in_expr in fnode.find_all(exp.In):
                    col_name = _extract_col_name(in_expr.this)
                    if col_name:
                        c_lower = col_name.lower()
                        for exp_arg in in_expr.expressions:
                            if isinstance(exp_arg, exp.Literal) and isinstance(
                                exp_arg.this, str
                            ):
                                predicates.append((c_lower, exp_arg.this))
        elif not parsed_ast:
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

        # 2C. Nếu là scalar aggregation trả về NULL trên tập rỗng và không có lỗi date / categorical
        if is_scalar_agg and (all_aggs_null or has_zero_count):
            # Nếu COUNT(*) == 0, ta có chứng cứ xác thực 100% không có bản ghi nào khớp bộ lọc
            if has_zero_count:
                return SemanticValidationResult(
                    is_valid=True,
                    error_type=None,
                    actionable_feedback="Không có bản ghi phù hợp thỏa mãn điều kiện lọc.",
                )

            # ISSUE-06: Nếu không có cột COUNT để chứng minh tập rỗng, kiểm tra xem có dòng khớp thực tế trong DB không
            active_connector = db_connector
            if active_connector is None:
                try:
                    from src.utils.db_connector import get_duckdb_connector

                    active_connector = get_duckdb_connector()
                except Exception:  # noqa: BLE001
                    active_connector = None

            if active_connector and parsed_ast and hasattr(parsed_ast, "copy"):
                try:
                    probe_ast = parsed_ast.copy()
                    probe_ast.set("expressions", [exp.Literal.number(1)])
                    probe_ast.set("limit", exp.Limit(expression=exp.Literal.number(1)))
                    probe_sql = probe_ast.sql("duckdb")
                    probe_res = active_connector.execute_query(
                        probe_sql, timeout_seconds=3.0
                    )
                    if probe_res.success and probe_res.data:
                        # Dữ liệu thực sự tồn tại bản ghi khớp WHERE, nhưng aggregate ra NULL -> Lỗi công thức tính toán!
                        return SemanticValidationResult(
                            is_valid=False,
                            error_type="SEMANTIC_NULL_AGGREGATE",
                            actionable_feedback=(
                                "Có dữ liệu phù hợp với điều kiện lọc nhưng công thức tổng hợp trả về NULL. "
                                "Hãy kiểm tra lại biểu thức tính toán hoặc tránh triệt tiêu giá trị qua hàm NULLIF."
                            ),
                        )
                except Exception as probe_err:  # noqa: BLE001
                    logger.debug(
                        "Không thể thực thi probe check trong semantic_validator: %s",
                        probe_err,
                    )

            return SemanticValidationResult(
                is_valid=True,
                error_type=None,
                actionable_feedback="Không có bản ghi phù hợp thỏa mãn điều kiện lọc.",
            )

    # Kết quả hợp lệ
    return SemanticValidationResult(is_valid=True)
