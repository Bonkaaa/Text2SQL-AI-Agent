"""Unit tests cho Component 2.1: Semantic Schema & Metric Layer Dictionary (TPC-H 8 bảng).

Kiểm tra:
- Khai báo DDL chi tiết 8 bảng TPC-H kèm chú thích tiếng Việt cho từng cột.
- Danh bạ các quan hệ Foreign Key / JOIN chuẩn giữa các bảng TPC-H.
- Định nghĩa công thức nghiệp vụ chuỗi cung ứng chuẩn hóa (dbt Semantic Metrics).
- Hàm render_schema_context kết xuất Markdown context cho LLM Prompt với ngày tự nhiên.
"""

import pytest

from src.utils.schema_context import (
    TPCH_CATALOG_VERSION,
    TPCH_TABLE_NAMES,
    JoinRelationship,
    SemanticMetric,
    get_all_table_schemas,
    get_date_roles,
    get_dimensions,
    get_join_relationships,
    get_semantic_metrics,
    get_table_schema,
    render_schema_context,
    validate_schema_registry,
)


def test_tpch_table_names():
    """Kiểm tra đầy đủ đúng 8 bảng nghiệp vụ TPC-H."""
    expected_tables = {
        "region",
        "nation",
        "supplier",
        "customer",
        "part",
        "partsupp",
        "orders",
        "lineitem",
    }
    assert len(TPCH_TABLE_NAMES) == 8
    assert set(TPCH_TABLE_NAMES) == expected_tables


def test_get_table_schema():
    """Kiểm tra trích xuất schema DDL của từng bảng có chứa cột và comment tiếng Việt."""
    # 1. Bảng lineitem
    lineitem_schema = get_table_schema("lineitem")
    assert lineitem_schema is not None
    assert "l_orderkey" in lineitem_schema
    assert "l_extendedprice" in lineitem_schema
    assert "l_discount" in lineitem_schema
    assert "l_shipdate" in lineitem_schema

    # 2. Bảng orders
    orders_schema = get_table_schema("orders")
    assert orders_schema is not None
    assert "o_orderkey" in orders_schema
    assert "o_custkey" in orders_schema
    assert "o_orderdate" in orders_schema
    assert "o_orderstatus" in orders_schema

    # 3. Bảng customer
    customer_schema = get_table_schema("customer")
    assert customer_schema is not None
    assert "c_custkey" in customer_schema
    assert "c_mktsegment" in customer_schema

    # 4. Bảng part & partsupp
    part_schema = get_table_schema("part")
    assert part_schema is not None
    assert "p_partkey" in part_schema

    partsupp_schema = get_table_schema("partsupp")
    assert partsupp_schema is not None
    assert "ps_availqty" in partsupp_schema
    assert "ps_supplycost" in partsupp_schema

    # 5. Clean-cut: date_dim và store_sales không được tồn tại
    assert get_table_schema("date_dim") is None
    assert get_table_schema("store_sales") is None
    assert get_table_schema("non_existent_table") is None


def test_get_all_table_schemas():
    """Kiểm tra hàm lấy tất cả 8 schemas của TPC-H."""
    all_schemas = get_all_table_schemas()
    assert len(all_schemas) == 8
    for table_name in TPCH_TABLE_NAMES:
        assert table_name in all_schemas
        assert len(all_schemas[table_name]) > 0


def test_join_relationships():
    """Kiểm tra danh bạ các quan hệ JOIN chuẩn giữa các bảng TPC-H."""
    joins = get_join_relationships()
    assert len(joins) >= 8

    join_pairs = {(j.from_table, j.to_table) for j in joins}

    # customer nối orders
    assert ("orders", "customer") in join_pairs or ("customer", "orders") in join_pairs
    # orders nối lineitem
    assert ("lineitem", "orders") in join_pairs or ("orders", "lineitem") in join_pairs
    # part/supplier nối partsupp
    assert ("partsupp", "part") in join_pairs or ("part", "partsupp") in join_pairs
    assert ("partsupp", "supplier") in join_pairs or (
        "supplier",
        "partsupp",
    ) in join_pairs
    # geography
    assert ("customer", "nation") in join_pairs or ("nation", "customer") in join_pairs
    assert ("nation", "region") in join_pairs or ("region", "nation") in join_pairs

    # Kiểm tra cấu trúc JoinRelationship dataclass
    sample_join = next(
        j
        for j in joins
        if (j.from_table == "orders" and j.to_table == "customer")
        or (j.from_table == "customer" and j.to_table == "orders")
    )
    assert isinstance(sample_join, JoinRelationship)
    assert "custkey" in sample_join.condition


def test_semantic_metrics():
    """Kiểm tra từ điển công thức tính toán chuẩn chuỗi cung ứng TPC-H (dbt Semantic Metrics)."""
    metrics = get_semantic_metrics()
    assert len(metrics) >= 4

    # 1. Doanh thu thuần (net_revenue)
    net_rev = metrics.get("net_revenue")
    assert net_rev is not None
    assert isinstance(net_rev, SemanticMetric)
    assert "l_extendedprice * (1 - l_discount)" in net_rev.formula

    # 2. Doanh thu gộp (gross_revenue)
    gross_rev = metrics.get("gross_revenue")
    assert gross_rev is not None
    assert "l_extendedprice" in gross_rev.formula

    # 3. Giá trị tồn kho (inventory_value)
    inv_val = metrics.get("inventory_value")
    assert inv_val is not None
    assert "ps_availqty * ps_supplycost" in inv_val.formula

    # 4. Tỷ lệ trễ hạn giao (late_delivery_rate)
    late_del = metrics.get("late_delivery_rate")
    assert late_del is not None
    assert "l_receiptdate > l_commitdate" in late_del.formula


def test_render_schema_context_all():
    """Kiểm tra render toàn bộ schema context ra Markdown."""
    context = render_schema_context()
    assert isinstance(context, str)

    # Phải chứa DDL các bảng TPC-H chính
    assert "lineitem" in context
    assert "orders" in context
    assert "customer" in context

    # Không được chứa date_dim hay store_sales
    assert "date_dim" not in context
    assert "store_sales" not in context

    # Phải chứa phần JOIN chuẩn và Metrics
    assert "QUAN HỆ JOIN CHUẨN" in context or "JOIN" in context
    assert "l_extendedprice" in context


def test_render_schema_context_filtered():
    """Kiểm tra render schema context có chọn lọc bảng liên quan."""
    context = render_schema_context(selected_tables=["customer", "orders"])
    assert "customer" in context
    assert "orders" in context
    # Không render DDL chi tiết của partsupp nếu không được chọn
    assert "CREATE TABLE partsupp" not in context


def test_canonical_registry_validation_and_metadata_completeness():
    """Kiểm tra metric, dimensions, date roles và đơn vị trong canonical registry."""
    validate_schema_registry()

    roles = get_date_roles()
    assert set(roles) == {"order_date", "ship_date", "commit_date", "receipt_date"}

    metrics = get_semantic_metrics()
    expected_metric_ids = {
        "net_revenue",
        "gross_revenue",
        "total_discount",
        "total_tax",
        "inventory_value",
        "gross_profit",
        "late_delivery_rate",
        "order_count",
        "customer_count",
        "supplier_count",
        "average_order_value",
        "returned_line_rate",
        "revenue_with_tax",
        "order_total_amount",
        "line_count",
        "late_order_count",
        "part_retail_price",
        "on_time_line_rate",
    }
    assert set(metrics) == expected_metric_ids
    assert metrics["gross_revenue"].formula == "SUM(l_extendedprice)"
    assert metrics["late_delivery_rate"].default_date_role == "receipt_date"
    assert metrics["inventory_value"].date_semantics == "snapshot"
    assert metrics["inventory_value"].default_date_role is None

    for rel in get_join_relationships():
        assert rel.join_keys
        assert rel.cardinality == "many_to_one"
        assert rel.role
        assert rel.from_alias and rel.to_alias

    for metric in metrics.values():
        assert metric.version == TPCH_CATALOG_VERSION
        assert metric.definition_source == "catalog"
        assert metric.required_columns
        assert metric.grain
        assert metric.aggregation
        assert metric.additivity
        assert metric.unit
        assert metric.rounding
        assert metric.tolerance
        assert metric.date_role_ambiguity
        assert metric.limitations
        if "money" in metric.unit:
            assert metric.currency == "unknown"
        if metric.aggregation == "ratio":
            assert metric.numerator_formula
            assert metric.denominator_formula
            assert metric.base_condition
            assert metric.zero_denominator_policy

    # Không tự suy diễn USD hoặc VAT ở schema, metrics hay markdown render
    rendered = render_schema_context()
    assert "USD" not in rendered
    assert "VAT" not in rendered
    for ddl in get_all_table_schemas().values():
        assert "USD" not in ddl
        assert "VAT" not in ddl

    # Dimensions phân biệt rõ địa lý khách hàng vs nhà cung cấp
    dims = get_dimensions()
    assert dims["customer_nation"].entity_role == "customer_geography"
    assert dims["customer_region"].entity_role == "customer_geography"
    assert dims["supplier_nation"].entity_role == "supplier_geography"
    assert dims["supplier_region"].entity_role == "supplier_geography"
    assert dims["customer_nation"].join_path == ("lineitem", "orders", "customer", "nation")
    assert dims["supplier_nation"].join_path == ("lineitem", "supplier", "nation")


@pytest.mark.parametrize(
    ("formula", "required_tables", "required_columns", "match"),
    [
        (
            "SUM(l_extendedprice * (1 - l_discount))",
            ["lineitem"],
            ("l_extendedprice",),
            "required_columns",
        ),
        (
            "SUM(l_extendedprice + o_totalprice)",
            ["lineitem"],
            ("l_extendedprice",),
            "outside required_tables",
        ),
        (
            "SUM(l_extendedprice) AS rev",
            ["lineitem"],
            ("l_extendedprice",),
            "non-column identifier",
        ),
        (
            "SUM(main.lineitem.l_extendedprice)",
            ["lineitem"],
            ("l_extendedprice",),
            "database/catalog-qualified",
        ),
        (
            "SUM(tpch.main.lineitem.l_extendedprice)",
            ["lineitem"],
            ("l_extendedprice",),
            "database/catalog-qualified",
        ),
    ],
)
def test_validate_schema_registry_rejects_untracked_formula_identifiers(
    formula: str,
    required_tables: list[str],
    required_columns: tuple[str, ...],
    match: str,
):
    """Mọi định danh cột trong công thức metric phải nằm trong required_columns và không gắn db/catalog."""
    broken_metric = SemanticMetric(
        metric_id="broken_metric",
        vietnamese_name="Chỉ số lỗi",
        formula=formula,
        description="Test invalid formula identifier coverage",
        required_tables=required_tables,
        required_columns=required_columns,
        grain="lineitem",
        aggregation="sum",
        additivity="additive",
        unit="money (currency: unknown)",
        rounding="HALF_UP",
        tolerance="0.00",
    )
    with pytest.raises(ValueError, match=match):
        validate_schema_registry(semantic_metrics={"broken_metric": broken_metric})


@pytest.mark.parametrize(
    ("numerator", "denominator", "match"),
    [
        (
            "COUNT(CASE WHEN l_receiptdate > l_commitdate AND l_discount > 0 THEN 1 END)",
            "COUNT(*)",
            "numerator_formula",
        ),
        (
            "COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END)",
            "COUNT(DISTINCT l_orderkey)",
            "denominator_formula",
        ),
        (
            "COUNT(CASE WHEN main.lineitem.l_receiptdate > l_commitdate THEN 1 END)",
            "COUNT(*)",
            "database/catalog-qualified",
        ),
    ],
)
def test_validate_schema_registry_validates_ratio_component_formulas(
    numerator: str, denominator: str, match: str
):
    """Validator phải kiểm cả numerator_formula và denominator_formula theo cùng quy tắc required_columns/qualifier."""
    broken_ratio = SemanticMetric(
        metric_id="broken_ratio",
        vietnamese_name="Tỷ lệ lỗi",
        formula="COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0)",
        description="Test component formula validation",
        required_tables=["lineitem"],
        required_columns=("l_receiptdate", "l_commitdate"),
        grain="lineitem",
        aggregation="ratio",
        additivity="non_additive",
        unit="percentage (0-100)",
        rounding="HALF_UP",
        tolerance="0.00",
        numerator_formula=numerator,
        denominator_formula=denominator,
        base_condition="lineitem rows",
        zero_denominator_policy="NULL",
    )
    with pytest.raises(ValueError, match=match):
        validate_schema_registry(semantic_metrics={"broken_ratio": broken_ratio})


@pytest.mark.parametrize(
    ("condition", "join_keys"),
    [
        # Swapped composite key pair
        (
            "lineitem.l_partkey = partsupp.ps_suppkey AND lineitem.l_suppkey = partsupp.ps_partkey",
            (("l_partkey", "ps_partkey"), ("l_suppkey", "ps_suppkey")),
        ),
        # OR instead of AND
        (
            "lineitem.l_partkey = partsupp.ps_partkey OR lineitem.l_suppkey = partsupp.ps_suppkey",
            (("l_partkey", "ps_partkey"), ("l_suppkey", "ps_suppkey")),
        ),
        # Non-equality operator
        (
            "lineitem.l_partkey != partsupp.ps_partkey AND lineitem.l_suppkey = partsupp.ps_suppkey",
            (("l_partkey", "ps_partkey"), ("l_suppkey", "ps_suppkey")),
        ),
        # Missing second equality in condition
        (
            "lineitem.l_partkey = partsupp.ps_partkey",
            (("l_partkey", "ps_partkey"), ("l_suppkey", "ps_suppkey")),
        ),
        # Extra predicate in condition
        (
            "lineitem.l_partkey = partsupp.ps_partkey AND lineitem.l_suppkey = partsupp.ps_suppkey AND lineitem.l_quantity > 0",
            (("l_partkey", "ps_partkey"), ("l_suppkey", "ps_suppkey")),
        ),
        # Unqualified column names
        (
            "l_partkey = ps_partkey AND l_suppkey = ps_suppkey",
            (("l_partkey", "ps_partkey"), ("l_suppkey", "ps_suppkey")),
        ),
        # Database-qualified column
        (
            "main.lineitem.l_partkey = partsupp.ps_partkey AND lineitem.l_suppkey = partsupp.ps_suppkey",
            (("l_partkey", "ps_partkey"), ("l_suppkey", "ps_suppkey")),
        ),
        # Catalog-qualified column
        (
            "tpch.main.lineitem.l_partkey = partsupp.ps_partkey AND lineitem.l_suppkey = partsupp.ps_suppkey",
            (("l_partkey", "ps_partkey"), ("l_suppkey", "ps_suppkey")),
        ),
    ],
)
def test_validate_schema_registry_rejects_join_key_equality_mismatch(
    condition: str, join_keys: tuple[tuple[str, str], ...]
):
    """Mỗi cặp khóa JOIN khai báo phải khớp chính xác đẳng thức trong condition và không dùng db/catalog qualifier."""
    broken_join = JoinRelationship(
        from_table="lineitem",
        to_table="partsupp",
        condition=condition,
        join_keys=join_keys,
        cardinality="many_to_one",
    )
    with pytest.raises(ValueError):
        validate_schema_registry(join_relationships=[broken_join])


def test_validate_schema_registry_accepts_reversed_equality_sides():
    """Đẳng thức JOIN đối xứng (to_table.col = from_table.col) khớp cặp khóa khai báo được chấp nhận."""
    symmetric_join = JoinRelationship(
        from_table="orders",
        to_table="customer",
        condition="customer.c_custkey = orders.o_custkey",
        join_keys=(("o_custkey", "c_custkey"),),
        cardinality="many_to_one",
    )
    validate_schema_registry(join_relationships=[symmetric_join])


def test_render_schema_context_removes_hardcoded_date_coverage_and_exposes_metadata():
    """render_schema_context không hardcode mốc ngày 1992-1998 và hiển thị đầy đủ dimensions, JOIN role/alias và metadata."""
    context = render_schema_context(selected_tables=["orders", "lineitem", "customer", "supplier", "nation", "region"])

    for forbidden in ("1992-01-01", "1998-08-02", "1992-01-02", "1998-12-01", "1992 - 1998", "USD", "VAT"):
        assert forbidden not in context

    assert "order_date" in context
    assert "ship_date" in context
    assert "receipt_date" in context
    assert "customer_geography" in context
    assert "supplier_geography" in context
    assert "Grain:" in context
    assert "Aggregation:" in context
    assert "Unit:" in context
    assert "Date roles:" in context
    assert "Ratio components:" in context
    assert "Limitations:" in context
