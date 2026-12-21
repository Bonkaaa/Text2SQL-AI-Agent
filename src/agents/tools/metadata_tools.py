"""Bộ 4 Strategic Metadata Tools cho SQL Generator và Direct Chat Node (Component 2.3.1).

Cung cấp các công cụ tra cứu siêu dữ liệu tất định và ngữ nghĩa nghiệp vụ chuẩn TPC-H (8 bảng):
1. search_tables_and_columns: Tra cứu DDL và cấu trúc bảng theo từ khóa
2. get_column_samples_and_values: Lấy danh mục giá trị thực tế của các cột phân loại
3. find_join_path: Tìm đường nối khóa ngoại ngắn nhất và bảng cầu nối qua thuật toán BFS
4. search_business_definition: Tra cứu công thức tính dbt Semantic Metrics chuẩn hóa
"""

from __future__ import annotations

import re
from collections import deque
from typing import Any

from langchain_core.tools import tool

from src.agents.schema_retriever import (
    search_tables_and_columns as _internal_search_tables,
)
from src.utils.categorical_search import find_matching_categorical_values
from src.utils.schema_context import (
    TPCH_JOIN_RELATIONSHIPS,
    TPCH_SEMANTIC_METRICS,
    TPCH_TABLE_NAMES,
    JoinRelationship,
    SemanticMetric,
)

# Từ điển giá trị danh mục phân loại chuẩn trong TPC-H Benchmark (8 bảng)
TPCH_CATEGORICAL_CATALOG: dict[str, dict[str, list[str]]] = {
    "customer": {
        "c_mktsegment": [
            "AUTOMOBILE",
            "BUILDING",
            "FURNITURE",
            "HOUSEHOLD",
            "MACHINERY",
        ],
    },
    "orders": {
        "o_orderstatus": ["O", "F", "P"],
        "o_orderpriority": [
            "1-URGENT",
            "2-HIGH",
            "3-MEDIUM",
            "4-NOT SPECIFIED",
            "5-LOW",
        ],
    },
    "lineitem": {
        "l_returnflag": ["R", "A", "N"],
        "l_linestatus": ["O", "F"],
        "l_shipmode": ["AIR", "FOB", "MAIL", "RAIL", "REG AIR", "SHIP", "TRUCK"],
        "l_shipinstruct": ["DELIVER IN PERSON", "TAKE BACK RETURN", "NONE"],
    },
    "region": {
        "r_name": ["AFRICA", "AMERICA", "ASIA", "EUROPE", "MIDDLE EAST"],
    },
    "nation": {
        "n_name": [
            "ALGERIA",
            "ARGENTINA",
            "BRAZIL",
            "CANADA",
            "EGYPT",
            "ETHIOPIA",
            "FRANCE",
            "GERMANY",
            "INDIA",
            "INDONESIA",
            "IRAN",
            "IRAQ",
            "JAPAN",
            "JORDAN",
            "KENYA",
            "MOROCCO",
            "MOZAMBIQUE",
            "PERU",
            "CHINA",
            "ROMANIA",
            "SAUDI ARABIA",
            "VIETNAM",
            "RUSSIA",
            "UNITED KINGDOM",
            "UNITED STATES",
        ]
    },
}

CATEGORICAL_CATALOG: dict[str, dict[str, list[str]]] = TPCH_CATEGORICAL_CATALOG


# ==============================================================================
# 1. SEARCH TABLES AND COLUMNS
# ==============================================================================


def search_tables_and_columns(query: str, top_k: int = 5) -> list[dict[str, Any]]:
    """Tra cứu DDL và cấu trúc các bảng, cột trong cơ sở dữ liệu TPC-H liên quan đến từ khóa.

    Args:
        query: Tên bảng, tên cột hoặc từ khóa nghiệp vụ cần tra cứu (ví dụ: 'lineitem', 'doanh thu đơn hàng').
        top_k: Số lượng bảng tối đa trả về (mặc định 5).

    Returns:
        Danh sách thông tin các bảng khớp kèm DDL và điểm tương quan.
    """
    return _internal_search_tables(query=query, top_k=top_k)


# ==============================================================================
# 2. GET COLUMN SAMPLES AND VALUES
# ==============================================================================


def get_column_samples_and_values(
    table: str, column: str, query: str = ""
) -> dict[str, Any]:
    """Tra cứu các giá trị danh mục thực tế (distinct categorical values) có trong cơ sở dữ liệu TPC-H.

    Sử dụng tool này khi cần viết mệnh đề WHERE lọc theo phân khúc, trạng thái, khu vực,
    phương thức vận chuyển để tránh tuyệt đối việc đoán mò giá trị literal.

    Args:
        table: Tên bảng cần tra cứu (ví dụ: 'customer', 'orders', 'lineitem', 'region').
        column: Tên cột cần tra cứu (ví dụ: 'c_mktsegment', 'o_orderstatus', 'l_shipmode', 'r_name').
        query: Từ khóa giá trị tùy chọn để lọc nhanh (ví dụ: 'automobile', 'air', 'asia').

    Returns:
        Dictionary chứa trạng thái, tên bảng, tên cột và danh sách giá trị thực tế.
    """
    tbl = table.lower().strip()
    col = column.lower().strip()

    # 1. Kiểm tra trong catalog danh mục có sẵn của TPC-H
    table_catalog = CATEGORICAL_CATALOG.get(tbl, {})
    if col in table_catalog:
        values = list(table_catalog[col])
        if query and query.strip():
            q_clean = query.lower().strip()
            # Lọc các giá trị khớp chuỗi hoặc từ khóa
            filtered = [v for v in values if q_clean in v.lower()]
            if not filtered:
                fuzzy_matches = find_matching_categorical_values(query, top_k=5)
                filtered = [
                    m.matched_value
                    for m in fuzzy_matches
                    if m.table == tbl and m.column == col
                ]
            values = filtered or values

        return {
            "status": "SUCCESS",
            "table": tbl,
            "column": col,
            "values": values,
            "description": f"Tìm thấy {len(values)} giá trị danh mục hợp lệ trong cột {col}.",
        }

    # 2. Thử tìm qua ChromaDB Fuzzy Categorical Search
    if query and query.strip():
        fuzzy_matches = find_matching_categorical_values(query, top_k=5)
        matched_values = [
            m.matched_value
            for m in fuzzy_matches
            if (not tbl or m.table == tbl) and (not col or m.column == col)
        ]
        if matched_values:
            return {
                "status": "SUCCESS",
                "table": tbl,
                "column": col,
                "values": matched_values,
                "description": f"Tìm thấy {len(matched_values)} giá trị qua Entity Linking.",
            }

    return {
        "status": "NOT_FOUND",
        "table": tbl,
        "column": col,
        "values": [],
        "description": f"Không tìm thấy danh mục giá trị chuẩn cho cột '{col}' trong bảng '{tbl}'.",
    }


# ==============================================================================
# 3. FIND JOIN PATH (BREADTH-FIRST SEARCH GRAPH)
# ==============================================================================


_INVERSE_CARDINALITY: dict[str, str] = {
    "many_to_one": "one_to_many",
    "one_to_many": "many_to_one",
    "one_to_one": "one_to_one",
    "many_to_many": "many_to_many",
}


def _invert_cardinality(cardinality: str) -> str:
    return _INVERSE_CARDINALITY.get(cardinality, cardinality)


def _resolve_path_aliases(
    path: list[str], rel_steps: list[tuple[JoinRelationship, bool]]
) -> tuple[dict[str, str], str | None]:
    """Resolve coherent table aliases across a join path, preserving customer vs supplier geography roles."""
    aliases: dict[str, str] = {}
    for rel, _ in rel_steps:
        if rel.from_alias:
            aliases.setdefault(rel.from_table, rel.from_alias)
        if rel.to_alias:
            aliases.setdefault(rel.to_table, rel.to_alias)

    has_customer = "customer" in path
    has_supplier = "supplier" in path
    geo_role: str | None = None
    if has_customer and not has_supplier:
        geo_role = "customer_geography"
        if "nation" in path:
            aliases["nation"] = "cn"
        if "region" in path:
            aliases["region"] = "cr"
    elif has_supplier and not has_customer:
        geo_role = "supplier_geography"
        if "nation" in path:
            aliases["nation"] = "sn"
        if "region" in path:
            aliases["region"] = "sr"
    else:
        if "nation" in path:
            aliases["nation"] = "n"
        if "region" in path:
            aliases["region"] = "r"

    return aliases, geo_role


def find_join_path(table_a: str, table_b: str) -> dict[str, Any]:
    """Tìm lộ trình JOIN ngắn nhất và điều kiện khóa ngoại chính xác giữa hai bảng trong TPC-H.

    Sử dụng tool này khi cần truy vấn kết hợp nhiều bảng mà chưa rõ các khóa ngoại
    hoặc cần xác định bảng cầu nối (Bridge Tables) trung gian trong chuỗi cung ứng TPC-H.

    Args:
        table_a: Tên bảng nguồn (ví dụ: 'customer' hoặc 'lineitem').
        table_b: Tên bảng đích (ví dụ: 'region' hoặc 'part').

    Returns:
        Dictionary chứa danh sách chuỗi bảng, các mệnh đề JOIN và các bước định hướng theo chiều đi.
    """
    tbl_a = table_a.lower().strip()
    tbl_b = table_b.lower().strip()

    valid_tables = set(TPCH_TABLE_NAMES)
    if tbl_a not in valid_tables or tbl_b not in valid_tables:
        return {
            "found": False,
            "error": f"Bảng '{table_a}' hoặc '{table_b}' không tồn tại trong danh mục bảng hợp lệ: {sorted(valid_tables)}",
        }

    if tbl_a == tbl_b:
        return {
            "found": True,
            "tables_chain": [tbl_a],
            "join_conditions": [],
            "join_steps": [],
            "bridge_tables_needed": [],
            "description": f"Hai bảng trùng nhau ({tbl_a}), không cần phép JOIN.",
        }

    # Xây dựng đồ thị vô hướng từ TPCH_JOIN_RELATIONSHIPS kèm cờ chiều đi (forward/reverse)
    graph: dict[str, list[tuple[str, JoinRelationship, bool]]] = {
        tbl: [] for tbl in valid_tables
    }
    for rel in TPCH_JOIN_RELATIONSHIPS:
        if rel.from_table in graph and rel.to_table in graph:
            graph[rel.from_table].append((rel.to_table, rel, False))
            graph[rel.to_table].append((rel.from_table, rel, True))

    # Chạy BFS để tìm đường đi ngắn nhất từ tbl_a đến tbl_b
    queue: deque[tuple[str, list[str], list[tuple[JoinRelationship, bool]]]] = deque(
        [(tbl_a, [tbl_a], [])]
    )
    visited = {tbl_a}

    while queue:
        current, path, rel_steps = queue.popleft()

        if current == tbl_b:
            bridge_tables = path[1:-1]
            conditions = [rel.condition for rel, _ in rel_steps]
            path_aliases, geo_role = _resolve_path_aliases(path, rel_steps)
            join_steps = []
            for rel, is_reverse in rel_steps:
                step_from = rel.to_table if is_reverse else rel.from_table
                step_to = rel.from_table if is_reverse else rel.to_table
                step_keys = (
                    [[tc, fc] for fc, tc in rel.join_keys]
                    if is_reverse
                    else [[fc, tc] for fc, tc in rel.join_keys]
                )
                step_role = (
                    geo_role
                    if rel.role == "geography_hierarchy" and geo_role is not None
                    else rel.role
                )
                join_steps.append(
                    {
                        "from_table": step_from,
                        "to_table": step_to,
                        "condition": rel.condition,
                        "join_keys": step_keys,
                        "cardinality": (
                            _invert_cardinality(rel.cardinality)
                            if is_reverse
                            else rel.cardinality
                        ),
                        "direction": "reverse" if is_reverse else "forward",
                        "role": step_role,
                        "from_alias": path_aliases.get(step_from, ""),
                        "to_alias": path_aliases.get(step_to, ""),
                        "description": rel.description,
                    }
                )
            return {
                "found": True,
                "tables_chain": path,
                "join_conditions": conditions,
                "join_steps": join_steps,
                "bridge_tables_needed": bridge_tables,
                "description": f"Tìm thấy lộ trình JOIN qua {len(path)} bảng: {' -> '.join(path)}.",
            }

        for neighbor, rel, is_reverse in graph.get(current, []):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(
                    (neighbor, path + [neighbor], [*rel_steps, (rel, is_reverse)])
                )

    return {
        "found": False,
        "error": f"Không tìm thấy lộ trình JOIN giữa bảng '{tbl_a}' và '{tbl_b}'.",
    }


# ==============================================================================
# 4. SEARCH BUSINESS DEFINITION (SEMANTIC METRICS LAYER)
# ==============================================================================


def _serialize_metric(metric: SemanticMetric) -> dict[str, Any]:
    """Chuẩn hóa toàn bộ siêu dữ liệu nghiệp vụ của một SemanticMetric từ canonical registry."""
    return {
        "metric_id": metric.metric_id,
        "version": metric.version,
        "definition_source": metric.definition_source,
        "vietnamese_name": metric.vietnamese_name,
        "formula": metric.formula,
        "required_tables": list(metric.required_tables),
        "required_columns": list(metric.required_columns),
        "grain": metric.grain,
        "aggregation": metric.aggregation,
        "additivity": metric.additivity,
        "fanout_guard": metric.fanout_guard,
        "unit": metric.unit,
        "currency": metric.currency,
        "precision": metric.precision,
        "rounding": metric.rounding,
        "tolerance": metric.tolerance,
        "default_date_role": metric.default_date_role,
        "allowed_date_roles": list(metric.allowed_date_roles),
        "date_semantics": metric.date_semantics,
        "date_role_ambiguity": metric.date_role_ambiguity,
        "numerator_formula": metric.numerator_formula,
        "denominator_formula": metric.denominator_formula,
        "base_condition": metric.base_condition,
        "zero_denominator_policy": metric.zero_denominator_policy,
        "limitations": list(metric.limitations),
        "description": metric.description,
    }


def _metric_explicit_phrases(metric: SemanticMetric) -> list[str]:
    phrases = [
        metric.metric_id.lower(),
        metric.metric_id.replace("_", " ").lower(),
        metric.vietnamese_name.lower(),
        *(alias.lower() for alias in metric.aliases),
    ]
    return list(dict.fromkeys(p for p in phrases if p))


def _find_explicit_named_metrics(
    q_norm: str, all_metrics: dict[str, SemanticMetric]
) -> list[SemanticMetric]:
    """Tìm mọi chỉ số được nêu đích danh bằng ID, tên hoặc alias (không phụ thuộc hòa điểm)."""
    raw_hits: list[tuple[int, int, str]] = []
    for metric_id, metric in all_metrics.items():
        for phrase in _metric_explicit_phrases(metric):
            pattern = rf"(?<!\w){re.escape(phrase)}(?!\w)"
            for match in re.finditer(pattern, q_norm):
                raw_hits.append((match.start(), match.end(), metric_id))

    # Loại bỏ các khớp ngắn nằm lọt hoàn toàn trong một khớp dài hơn của metric khác
    kept_hits: list[tuple[int, int, str]] = []
    for start, end, metric_id in raw_hits:
        subsumed = any(
            o_mid != metric_id
            and o_start <= start
            and o_end >= end
            and (o_end - o_start) > (end - start)
            for o_start, o_end, o_mid in raw_hits
        )
        if not subsumed:
            kept_hits.append((start, end, metric_id))

    kept_hits.sort(key=lambda item: (item[0], -(item[1] - item[0]), item[2]))
    ordered_ids = list(dict.fromkeys(mid for _, _, mid in kept_hits))
    return [all_metrics[mid] for mid in ordered_ids]


def search_business_definition(query: str) -> dict[str, Any]:
    """Tra cứu định nghĩa chỉ số nghiệp vụ chuẩn hóa (dbt Semantic Metrics) và công thức SQL TPC-H.

    Sử dụng tool này khi câu hỏi đề cập đến các chỉ số kinh doanh như doanh thu thuần,
    doanh thu sau thuế, giá trị tồn kho, lợi nhuận gộp, tỷ lệ giao hàng trễ, số đơn hàng, AOV...
    để lấy công thức chuẩn kèm version, grain, đơn vị, vai trò ngày, giới hạn và tính mơ hồ.

    Args:
        query: Tên chỉ số hoặc khái niệm kinh doanh (ví dụ: 'doanh thu thuần', 'tồn kho', 'trễ hạn').

    Returns:
        Dictionary chứa định nghĩa chỉ số chuẩn hoặc danh sách ứng viên khi truy vấn mơ hồ/nhiều chỉ số.
    """
    q_norm = query.lower().strip()
    stop_words = {
        "chỉ",
        "số",
        "các",
        "những",
        "của",
        "và",
        "trong",
        "cho",
        "được",
        "là",
        "theo",
        "tại",
    }

    all_metrics = TPCH_SEMANTIC_METRICS

    # 1. Khớp đích danh một chỉ số (exact ID / tên / alias)
    for metric in all_metrics.values():
        if q_norm in _metric_explicit_phrases(metric):
            return {
                "found": True,
                "ambiguous": False,
                **_serialize_metric(metric),
            }

    # 2. Tìm mọi chỉ số được nêu đích danh trong truy vấn nhiều alias (độc lập với điểm số)
    explicit_matches = _find_explicit_named_metrics(q_norm, all_metrics)
    if len(explicit_matches) > 1:
        return {
            "found": True,
            "ambiguous": True,
            "ambiguity_reason": "multiple_named_metrics",
            "message": (
                f"Truy vấn '{query}' nêu nhiều chỉ số nghiệp vụ chuẩn: "
                + ", ".join(
                    f"{m.vietnamese_name} ({m.metric_id})" for m in explicit_matches
                )
                + ". Trả đủ mọi ứng viên được nêu thay vì chỉ chọn một."
            ),
            "candidates": [_serialize_metric(m) for m in explicit_matches],
        }
    if len(explicit_matches) == 1:
        return {
            "found": True,
            "ambiguous": False,
            **_serialize_metric(explicit_matches[0]),
        }

    # 3. Fallback chấm điểm từ khóa trực tiếp trên canonical registry (không dùng từ điển song song)
    scored: list[tuple[int, SemanticMetric]] = []
    for metric_id, metric in all_metrics.items():
        score = 0
        phrases = _metric_explicit_phrases(metric)

        if any(q_norm in phrase for phrase in phrases):
            score += 15

        searchable_tokens = set(metric_id.split("_"))
        for phrase in phrases:
            searchable_tokens.update(phrase.split())
        for word in q_norm.split():
            if len(word) >= 3 and word not in stop_words and word in searchable_tokens:
                score += 5

        if score >= 10:
            scored.append((score, metric))

    if scored:
        best_score = max(score for score, _ in scored)
        top_matches = [metric for score, metric in scored if score == best_score]

        if len(top_matches) > 1:
            result: dict[str, Any] = {
                "found": True,
                "ambiguous": True,
                "ambiguity_reason": "multiple_matching_metrics",
                "message": (
                    f"Từ khóa '{query}' khớp nhiều chỉ số nghiệp vụ chuẩn: "
                    + ", ".join(
                        f"{m.vietnamese_name} ({m.metric_id})" for m in top_matches
                    )
                    + ". Cần làm rõ chỉ số mong muốn trước khi viết SQL."
                ),
                "candidates": [_serialize_metric(m) for m in top_matches],
            }
            if q_norm in {"doanh thu", "revenue"}:
                result["default_metric_id"] = "net_revenue"
                result["default_source"] = "catalog_default"
            return result

        best_metric = top_matches[0]
        return {
            "found": True,
            "ambiguous": False,
            **_serialize_metric(best_metric),
        }

    return {
        "found": False,
        "ambiguous": False,
        "message": f"Không tìm thấy định nghĩa chỉ số nghiệp vụ phù hợp cho từ khóa: '{query}'.",
        "available_metrics": [
            f"{m.vietnamese_name} ({m.metric_id}): {m.formula}"
            for m in all_metrics.values()
        ],
        "metric_catalog": [_serialize_metric(m) for m in all_metrics.values()],
    }


# ==============================================================================
# LANGCHAIN TOOL OBJECTS (DÙNG ĐỂ BIND_TOOLS CHO LLM AGENTS)
# ==============================================================================

search_tables_and_columns_tool = tool(search_tables_and_columns)
get_column_samples_and_values_tool = tool(get_column_samples_and_values)
find_join_path_tool = tool(find_join_path)
search_business_definition_tool = tool(search_business_definition)

# Bộ công cụ cho SQL Generator (cả 4 tools)
SQL_GENERATOR_TOOLS: list[Any] = [
    search_tables_and_columns_tool,
    get_column_samples_and_values_tool,
    find_join_path_tool,
    search_business_definition_tool,
]

# Bộ công cụ cho Direct Chat Node (tra cứu catalog/semantic không cần SQL)
DIRECT_CHAT_TOOLS: list[Any] = [
    search_tables_and_columns_tool,
    get_column_samples_and_values_tool,
    search_business_definition_tool,
]

__all__ = [
    "DIRECT_CHAT_TOOLS",
    "SQL_GENERATOR_TOOLS",
    "find_join_path",
    "find_join_path_tool",
    "get_column_samples_and_values",
    "get_column_samples_and_values_tool",
    "search_business_definition",
    "search_business_definition_tool",
    "search_tables_and_columns",
    "search_tables_and_columns_tool",
]
