"""Unit tests cho bộ 4 Strategic Metadata Tools (Component 2.3.1 - TDD).

Kiểm tra:
- search_tables_and_columns: Tra cứu DDL và cấu trúc bảng theo từ khóa.
- get_column_samples_and_values: Lấy giá trị phân loại (categorical values) và dữ liệu mẫu.
- find_join_path: Tìm đường đi ngắn nhất (BFS) và điều kiện JOIN giữa 2 bảng.
- search_business_definition: Tra cứu công thức chuẩn dbt Semantic Metrics.
"""

from src.agents.tools.metadata_tools import (
    find_join_path,
    get_column_samples_and_values,
    search_business_definition,
    search_tables_and_columns,
)


def test_search_tables_and_columns_found():
    """Kiểm tra tìm kiếm bảng và DDL khi có từ khóa liên quan."""
    res = search_tables_and_columns(query="doanh thu đơn hàng", top_k=3)
    assert isinstance(res, list)
    assert len(res) > 0

    tables = [r["table"] for r in res]
    assert "lineitem" in tables or "orders" in tables
    assert "schema_ddl" in res[0]
    assert "CREATE TABLE" in res[0]["schema_ddl"]


def test_search_tables_and_columns_fallback():
    """Kiểm tra fallback khi từ khóa không khớp bảng nào vẫn trả về top bảng cốt lõi."""
    res = search_tables_and_columns(query="từ khóa ngẫu nhiên xyz123", top_k=2)
    assert len(res) <= 2
    assert "table" in res[0]


def test_get_column_samples_and_values_categorical():
    """Kiểm tra lấy danh mục giá trị chuẩn cho c_mktsegment và o_orderstatus."""
    res_segment = get_column_samples_and_values(table="customer", column="c_mktsegment")
    assert res_segment["status"] == "SUCCESS"
    assert "AUTOMOBILE" in res_segment["values"]
    assert "BUILDING" in res_segment["values"]
    assert "MACHINERY" in res_segment["values"]

    res_status = get_column_samples_and_values(table="orders", column="o_orderstatus")
    assert res_status["status"] == "SUCCESS"
    assert "O" in res_status["values"]
    assert "F" in res_status["values"]


def test_get_column_samples_and_values_with_query_filter():
    """Kiểm tra lọc giá trị khi truyền query cụ thể."""
    res = get_column_samples_and_values(
        table="region", column="r_name", query="châu á asia"
    )
    assert res["status"] == "SUCCESS"
    assert any("ASIA" in val for val in res["values"])


def test_get_column_samples_and_values_unknown_column():
    """Kiểm tra phản hồi khi cột hoặc bảng không tồn tại."""
    res = get_column_samples_and_values(table="customer", column="cot_khong_ton_tai")
    assert res["status"] == "NOT_FOUND" or res["values"] == []


def test_find_join_path_direct_connection():
    """Kiểm tra tìm đường nối trực tiếp giữa 2 bảng có khóa ngoại liền kề."""
    res = find_join_path(table_a="orders", table_b="customer")
    assert res["found"] is True
    assert len(res["tables_chain"]) == 2
    assert res["tables_chain"] == ["orders", "customer"]
    assert len(res["join_conditions"]) == 1
    assert "orders.o_custkey = customer.c_custkey" in res["join_conditions"][0]
    assert res["bridge_tables_needed"] == []


def test_find_join_path_multi_hop_customer_to_part():
    """Kiểm tra tìm đường nối đa chặng: customer -> orders -> lineitem -> part."""
    res = find_join_path(table_a="customer", table_b="part")
    assert res["found"] is True
    assert res["tables_chain"] == ["customer", "orders", "lineitem", "part"]
    assert len(res["join_conditions"]) == 3
    assert res["bridge_tables_needed"] == ["orders", "lineitem"]
    conditions_str = " ".join(res["join_conditions"])
    assert "c_custkey" in conditions_str and "o_custkey" in conditions_str
    assert "l_partkey = part.p_partkey" in conditions_str


def test_find_join_path_multi_hop_customer_to_region():
    """Kiểm tra tìm đường nối: customer -> nation -> region."""
    res = find_join_path(table_a="customer", table_b="region")
    assert res["found"] is True
    assert res["tables_chain"] == ["customer", "nation", "region"]
    assert res["bridge_tables_needed"] == ["nation"]


def test_find_join_path_same_table():
    """Kiểm tra khi table_a trùng table_b."""
    res = find_join_path(table_a="lineitem", table_b="lineitem")
    assert res["found"] is True
    assert res["tables_chain"] == ["lineitem"]
    assert res["join_conditions"] == []


def test_find_join_path_invalid_table():
    """Kiểm tra khi truyền tên bảng không hợp lệ."""
    res = find_join_path(table_a="customer", table_b="bang_ao")
    assert res["found"] is False
    assert "error" in res


def test_search_business_definition_found():
    """Kiểm tra tìm kiếm công thức chỉ số doanh thu thuần dbt semantic metric."""
    res = search_business_definition(query="doanh thu thuần")
    assert res["found"] is True
    assert res["metric_id"] == "net_revenue"
    assert "SUM(l_extendedprice * (1 - l_discount))" in res["formula"]
    assert "lineitem" in res["required_tables"]


def test_search_business_definition_gross_profit():
    """Kiểm tra tìm kiếm công thức lợi nhuận gộp."""
    res = search_business_definition(query="lợi nhuận")
    assert res["found"] is True
    assert res["metric_id"] == "gross_profit"
    assert "partsupp" in res["required_tables"]


def test_search_business_definition_not_found():
    """Kiểm tra khi không tìm thấy chỉ số phù hợp."""
    res = search_business_definition(query="chỉ số kì lạ không tồn tại 12345")
    assert res["found"] is False
    assert "available_metrics" in res


def test_find_join_path_tpch_direct_lineitem_to_supplier():
    """Kiểm tra tìm đường nối trực tiếp TPC-H giữa lineitem và supplier."""
    res = find_join_path(table_a="lineitem", table_b="supplier")
    assert res["found"] is True
    assert res["tables_chain"] == ["lineitem", "supplier"]
    assert len(res["join_conditions"]) == 1
    assert "lineitem.l_suppkey = supplier.s_suppkey" in res["join_conditions"][0]
    assert res["bridge_tables_needed"] == []


def test_find_join_path_tpch_direct_partsupp_to_part():
    """Kiểm tra tìm đường nối trực tiếp TPC-H giữa partsupp và part."""
    res = find_join_path(table_a="partsupp", table_b="part")
    assert res["found"] is True
    assert res["tables_chain"] == ["partsupp", "part"]
    assert len(res["join_conditions"]) == 1
    assert "partsupp.ps_partkey = part.p_partkey" in res["join_conditions"][0]


def test_find_join_path_tpch_multi_hop_supplier_to_region():
    """Kiểm tra tìm đường nối đa chặng TPC-H: supplier -> nation -> region."""
    res = find_join_path(table_a="supplier", table_b="region")
    assert res["found"] is True
    assert res["tables_chain"] == ["supplier", "nation", "region"]
    assert len(res["join_conditions"]) == 2
    assert res["bridge_tables_needed"] == ["nation"]
    conditions_str = " ".join(res["join_conditions"])
    assert "s_nationkey = nation.n_nationkey" in conditions_str
    assert "n_regionkey = region.r_regionkey" in conditions_str


def test_search_business_definition_tpch_inventory_value():
    """Kiểm tra tra cứu chỉ số dbt TPC-H inventory_value."""
    res = search_business_definition(query="giá trị tồn kho")
    assert res["found"] is True
    assert res["metric_id"] == "inventory_value"
    assert "SUM(ps_availqty * ps_supplycost)" in res["formula"]
    assert "partsupp" in res["required_tables"]


def test_search_business_definition_tpch_late_delivery_rate():
    """Kiểm tra tra cứu chỉ số dbt TPC-H late_delivery_rate."""
    res = search_business_definition(query="tỷ lệ trễ hạn giao hàng")
    assert res["found"] is True
    assert res["metric_id"] == "late_delivery_rate"
    assert "l_receiptdate > l_commitdate" in res["formula"]
    assert "lineitem" in res["required_tables"]


def test_get_column_samples_and_values_tpch_shipmode():
    """Kiểm tra lấy giá trị danh mục TPC-H cho cột l_shipmode trong bảng lineitem."""
    res = get_column_samples_and_values(table="lineitem", column="l_shipmode")
    assert res["status"] == "SUCCESS"
    assert "AIR" in res["values"]
    assert "SHIP" in res["values"]
    assert "TRUCK" in res["values"]


def test_search_business_definition_exposes_grain_unit_date_roles_and_limitations():
    """search_business_definition trả đủ version, aggregation/additivity, unit/currency, precision, date roles, ratio components và limitations."""
    net_rev = search_business_definition(query="doanh thu thuần")
    assert net_rev["found"] is True
    assert net_rev["ambiguous"] is False
    assert net_rev["version"] == "1.0.0"
    assert net_rev["definition_source"] == "catalog"
    assert net_rev["required_columns"] == ["l_extendedprice", "l_discount"]
    assert "lineitem" in net_rev["grain"]
    assert net_rev["aggregation"] == "sum"
    assert net_rev["additivity"] == "additive"
    assert net_rev["currency"] == "unknown"
    assert "USD" not in net_rev["unit"]
    assert net_rev["precision"] == 2
    assert net_rev["rounding"] == "HALF_UP"
    assert net_rev["tolerance"] == "0.00"
    assert net_rev["default_date_role"] == "order_date"
    assert set(net_rev["allowed_date_roles"]) == {"order_date", "ship_date", "receipt_date"}
    assert net_rev["date_role_ambiguity"]
    assert net_rev["limitations"]

    inv = search_business_definition(query="giá trị tồn kho")
    assert inv["found"] is True
    assert inv["ambiguous"] is False
    assert inv["default_date_role"] is None
    assert inv["allowed_date_roles"] == []
    assert inv["date_semantics"] == "snapshot"
    assert inv["currency"] == "unknown"
    assert "partsupp" in inv["grain"]
    assert inv["limitations"]

    late = search_business_definition(query="tỷ lệ trễ hạn giao hàng")
    assert late["found"] is True
    assert late["ambiguous"] is False
    assert late["default_date_role"] == "receipt_date"
    assert set(late["allowed_date_roles"]) == {"receipt_date", "order_date", "ship_date"}
    assert "percentage" in late["unit"]
    assert late["numerator_formula"] == "COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END)"
    assert late["denominator_formula"] == "COUNT(*)"
    assert late["base_condition"]
    assert late["zero_denominator_policy"]
    assert late["date_role_ambiguity"]
    assert late["limitations"]

    for query, expected_id in (
        ("số lượng đơn hàng", "order_count"),
        ("aov", "average_order_value"),
        ("tỷ lệ hoàn hàng", "returned_line_rate"),
        ("doanh thu sau thuế", "revenue_with_tax"),
    ):
        res = search_business_definition(query=query)
        assert res["found"] is True
        assert res["ambiguous"] is False
        assert res["metric_id"] == expected_id


def test_search_business_definition_flags_ambiguous_metric_query():
    """Truy vấn mơ hồ như 'doanh thu' hoặc 'revenue' phải đánh dấu ambiguous và liệt kê đủ ứng viên."""
    for query in ("doanh thu", "revenue"):
        res = search_business_definition(query=query)
        assert res["found"] is True
        assert res["ambiguous"] is True
        assert res["ambiguity_reason"] == "multiple_matching_metrics"
        assert res["default_metric_id"] == "net_revenue"
        assert res["default_source"] == "catalog_default"
        candidate_ids = {item["metric_id"] for item in res["candidates"]}
        assert candidate_ids == {"net_revenue", "gross_revenue", "revenue_with_tax"}
        for candidate in res["candidates"]:
            assert candidate["grain"]
            assert candidate["unit"]
            assert candidate["limitations"]


def test_search_business_definition_returns_all_explicitly_named_candidates_independent_of_score():
    """Truy vấn nêu nhiều alias/ID khác độ dài phải trả đủ mọi chỉ số được nêu, không bị mất vì lệch điểm."""
    res_pair = search_business_definition(query="doanh thu thuần và doanh thu sau thuế")
    assert res_pair["found"] is True
    assert res_pair["ambiguous"] is True
    assert res_pair["ambiguity_reason"] == "multiple_named_metrics"
    assert [c["metric_id"] for c in res_pair["candidates"]] == [
        "net_revenue",
        "revenue_with_tax",
    ]

    res_triple = search_business_definition(
        query="so sánh net_revenue với giá trị đơn hàng trung bình và tỷ lệ hoàn hàng"
    )
    assert res_triple["found"] is True
    assert res_triple["ambiguous"] is True
    assert res_triple["ambiguity_reason"] == "multiple_named_metrics"
    assert [c["metric_id"] for c in res_triple["candidates"]] == [
        "net_revenue",
        "average_order_value",
        "returned_line_rate",
    ]


def test_find_join_path_exposes_canonical_composite_join_keys():
    """find_join_path trả về join_steps gồm cặp khóa kép, role, alias và chiều thuận."""
    res = find_join_path(table_a="lineitem", table_b="partsupp")
    assert res["found"] is True
    assert len(res["join_steps"]) == 1
    step = res["join_steps"][0]
    assert step["from_table"] == "lineitem"
    assert step["to_table"] == "partsupp"
    assert step["direction"] == "forward"
    assert step["role"] == "lineitem_partsupp"
    assert step["from_alias"] == "l"
    assert step["to_alias"] == "ps"
    assert step["join_keys"] == [
        ["l_partkey", "ps_partkey"],
        ["l_suppkey", "ps_suppkey"],
    ]
    assert step["cardinality"] == "many_to_one"


def test_find_join_path_reverse_steps_report_traversal_direction_and_inverted_cardinality():
    """Bước JOIN đi ngược phải đảo from/to, join_keys, alias và cardinality (many_to_one -> one_to_many)."""
    rev_single = find_join_path(table_a="customer", table_b="orders")
    assert rev_single["found"] is True
    step = rev_single["join_steps"][0]
    assert step["from_table"] == "customer"
    assert step["to_table"] == "orders"
    assert step["direction"] == "reverse"
    assert step["cardinality"] == "one_to_many"
    assert step["join_keys"] == [["c_custkey", "o_custkey"]]
    assert step["from_alias"] == "c"
    assert step["to_alias"] == "o"
    assert step["role"] == "order_customer"

    rev_comp = find_join_path(table_a="partsupp", table_b="lineitem")
    assert rev_comp["found"] is True
    comp_step = rev_comp["join_steps"][0]
    assert comp_step["from_table"] == "partsupp"
    assert comp_step["to_table"] == "lineitem"
    assert comp_step["direction"] == "reverse"
    assert comp_step["cardinality"] == "one_to_many"
    assert comp_step["join_keys"] == [
        ["ps_partkey", "l_partkey"],
        ["ps_suppkey", "l_suppkey"],
    ]

    multi = find_join_path(table_a="customer", table_b="part")
    assert [(s["from_table"], s["to_table"], s["direction"], s["cardinality"]) for s in multi["join_steps"]] == [
        ("customer", "orders", "reverse", "one_to_many"),
        ("orders", "lineitem", "reverse", "one_to_many"),
        ("lineitem", "part", "forward", "many_to_one"),
    ]


def test_find_join_path_geography_aliases_are_continuous_for_forward_and_reverse_paths():
    """Các đường JOIN địa lý (customer vs supplier, thuận và ngược) phải liên tục alias và giữ đúng role/cardinality."""
    cust_fwd = find_join_path(table_a="customer", table_b="region")
    assert [
        (s["from_table"], s["to_table"], s["from_alias"], s["to_alias"], s["role"], s["direction"], s["cardinality"])
        for s in cust_fwd["join_steps"]
    ] == [
        ("customer", "nation", "c", "cn", "customer_geography", "forward", "many_to_one"),
        ("nation", "region", "cn", "cr", "customer_geography", "forward", "many_to_one"),
    ]

    cust_rev = find_join_path(table_a="region", table_b="customer")
    assert [
        (s["from_table"], s["to_table"], s["from_alias"], s["to_alias"], s["role"], s["direction"], s["cardinality"])
        for s in cust_rev["join_steps"]
    ] == [
        ("region", "nation", "cr", "cn", "customer_geography", "reverse", "one_to_many"),
        ("nation", "customer", "cn", "c", "customer_geography", "reverse", "one_to_many"),
    ]

    supp_fwd = find_join_path(table_a="supplier", table_b="region")
    assert [
        (s["from_table"], s["to_table"], s["from_alias"], s["to_alias"], s["role"], s["direction"], s["cardinality"])
        for s in supp_fwd["join_steps"]
    ] == [
        ("supplier", "nation", "s", "sn", "supplier_geography", "forward", "many_to_one"),
        ("nation", "region", "sn", "sr", "supplier_geography", "forward", "many_to_one"),
    ]

    supp_rev = find_join_path(table_a="region", table_b="supplier")
    assert [
        (s["from_table"], s["to_table"], s["from_alias"], s["to_alias"], s["role"], s["direction"], s["cardinality"])
        for s in supp_rev["join_steps"]
    ] == [
        ("region", "nation", "sr", "sn", "supplier_geography", "reverse", "one_to_many"),
        ("nation", "supplier", "sn", "s", "supplier_geography", "reverse", "one_to_many"),
    ]

    # Đường đi nối customer <-> supplier qua chung một nation cũng liên tục alias (n -> n)
    shared = find_join_path(table_a="customer", table_b="supplier")
    assert shared["tables_chain"] == ["customer", "nation", "supplier"]
    assert shared["join_steps"][0]["to_alias"] == shared["join_steps"][1]["from_alias"] == "n"
