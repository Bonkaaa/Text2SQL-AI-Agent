"""Từ điển lược đồ dữ liệu ngữ nghĩa & tầng chỉ số nghiệp vụ TPC-H (Semantic Schema & Metric Layer).

Component 2.1:
- Định nghĩa DDL chi tiết 8 bảng TPC-H có kèm chú thích tiếng Việt cho từng cột.
- Từ điển vai trò cột ngày chuẩn (Date Roles), chiều phân tích chuẩn (Dimensions), và quan hệ JOIN chuẩn.
- Định nghĩa 11 chỉ số nghiệp vụ nền chuẩn hóa (dbt Semantic Metrics Layer) kèm version, nguồn, grain, aggregation/additivity, đơn vị (currency chưa xác định), precision/rounding/tolerance, công thức tử/mẫu, giới hạn và tính mơ hồ.
- Hàm kiểm định tất định `validate_schema_registry` xác thực bảng, cột, date role, dimension, JOIN (khớp chính xác đẳng thức và chặn db/catalog qualifier) và công thức metric/tử/mẫu.
- Hàm kết xuất Markdown Schema Context từ một canonical registry duy nhất (không hardcode phạm vi ngày dữ liệu).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Final

import sqlglot
from sqlglot import exp

TPCH_CATALOG_VERSION: Final[str] = "1.0.0"

# Danh sách 8 bảng nghiệp vụ TPC-H (Chuỗi cung ứng & Bán lẻ)
TPCH_TABLE_NAMES: Final[list[str]] = [
    "region",
    "nation",
    "supplier",
    "customer",
    "part",
    "partsupp",
    "orders",
    "lineitem",
]


@dataclass(frozen=True)
class DateRole:
    """Vai trò cột ngày chuẩn trong lược đồ TPC-H."""

    role_id: str
    table: str
    column: str
    vietnamese_name: str
    description: str
    aliases: tuple[str, ...] = ()
    period_cues: tuple[str, ...] = ()


@dataclass(frozen=True)
class DimensionSpec:
    """Đặc tả chiều phân tích chuẩn trong lược đồ TPC-H."""

    dimension_id: str
    vietnamese_name: str
    table: str
    column: str
    entity_role: str
    join_path: tuple[str, ...]
    table_aliases: tuple[tuple[str, str], ...] = ()
    description: str = ""
    filter_cues: tuple[str, ...] = ()


@dataclass(frozen=True)
class JoinRelationship:
    """Mô tả quan hệ JOIN chuẩn giữa hai bảng trong TPC-H."""

    from_table: str
    to_table: str
    condition: str
    join_type: str = "INNER"
    description: str = ""
    join_keys: tuple[tuple[str, str], ...] = ()
    cardinality: str = ""
    role: str = ""
    from_alias: str = ""
    to_alias: str = ""


@dataclass(frozen=True)
class SemanticMetric:
    """Định nghĩa chỉ số nghiệp vụ chuẩn (dbt Semantic Metric)."""

    metric_id: str
    vietnamese_name: str
    formula: str
    description: str
    required_tables: list[str]
    required_columns: tuple[str, ...] = ()
    version: str = TPCH_CATALOG_VERSION
    definition_source: str = "catalog"
    grain: str = ""
    aggregation: str = ""
    additivity: str = ""
    fanout_guard: str = ""
    unit: str = ""
    currency: str | None = None
    precision: int | None = None  # Display precision, never a SQL rounding instruction.
    rounding: str = ""
    tolerance: str = ""
    default_date_role: str | None = None
    allowed_date_roles: tuple[str, ...] = ()
    date_semantics: str = "event"
    date_role_ambiguity: str = ""
    numerator_formula: str | None = None
    denominator_formula: str | None = None
    base_condition: str = ""
    zero_denominator_policy: str = ""
    limitations: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()


# ==============================================================================
# 1. DDL CHI TIẾT 8 BẢNG TPC-H KÈM CHÚ THÍCH TIẾNG VIỆT
# ==============================================================================

TPCH_TABLE_SCHEMAS: Final[dict[str, str]] = {
    "region": """\
-- BẢNG: region (Châu lục / Khu vực kinh tế)
CREATE TABLE region (
    r_regionkey INTEGER PRIMARY KEY,    -- Mã khu vực địa lý (0: AFRICA, 1: AMERICA, 2: ASIA, 3: EUROPE, 4: MIDDLE EAST)
    r_name VARCHAR(25) NOT NULL,        -- Tên châu lục (AFRICA, AMERICA, ASIA, EUROPE, MIDDLE EAST)
    r_comment VARCHAR(152)             -- Ghi chú/mô tả khu vực
);""",
    "nation": """\
-- BẢNG: nation (Quốc gia thành viên)
CREATE TABLE nation (
    n_nationkey INTEGER PRIMARY KEY,    -- Mã quốc gia (0-24)
    n_name VARCHAR(25) NOT NULL,        -- Tên quốc gia (VIETNAM, JAPAN, CHINA, UNITED STATES, GERMANY...)
    n_regionkey INTEGER NOT NULL,       -- Khóa ngoại tham chiếu region(r_regionkey)
    n_comment VARCHAR(152)             -- Ghi chú quốc gia
);""",
    "supplier": """\
-- BẢNG: supplier (Nhà cung cấp hàng hóa)
CREATE TABLE supplier (
    s_suppkey INTEGER PRIMARY KEY,      -- Mã nhà cung cấp
    s_name VARCHAR(25) NOT NULL,        -- Tên nhà cung cấp (Supplier#000000001)
    s_address VARCHAR(40) NOT NULL,     -- Địa chỉ trụ sở/kho (PII - CẤM Analyst)
    s_nationkey INTEGER NOT NULL,       -- Khóa ngoại tham chiếu nation(n_nationkey)
    s_phone VARCHAR(15) NOT NULL,       -- Số điện thoại (PII - CẤM Analyst)
    s_acctbal DECIMAL(15, 2) NOT NULL,  -- Số dư tài khoản đối tác (Tài chính - CẤM Analyst)
    s_comment VARCHAR(101)             -- Đánh giá/khiếu nại nhà cung cấp
);""",
    "customer": """\
-- BẢNG: customer (Khách hàng)
CREATE TABLE customer (
    c_custkey INTEGER PRIMARY KEY,      -- Mã khách hàng
    c_name VARCHAR(25) NOT NULL,        -- Tên khách hàng (Customer#000000001)
    c_address VARCHAR(40) NOT NULL,     -- Địa chỉ cá nhân (PII - CẤM Analyst)
    c_nationkey INTEGER NOT NULL,       -- Khóa ngoại tham chiếu nation(n_nationkey)
    c_phone VARCHAR(15) NOT NULL,       -- Số điện thoại (PII - CẤM Analyst)
    c_acctbal DECIMAL(15, 2) NOT NULL,  -- Số dư tài khoản khách hàng (Tài chính - CẤM Analyst)
    c_mktsegment VARCHAR(10) NOT NULL,  -- Phân khúc thị trường (AUTOMOBILE, BUILDING, FURNITURE, HOUSEHOLD, MACHINERY)
    c_comment VARCHAR(117)             -- Ghi chú khách hàng
);""",
    "part": """\
-- BẢNG: part (Danh mục linh kiện / mặt hàng)
CREATE TABLE part (
    p_partkey INTEGER PRIMARY KEY,      -- Mã mặt hàng/linh kiện
    p_name VARCHAR(55) NOT NULL,        -- Tên mặt hàng
    p_mfgr VARCHAR(25) NOT NULL,        -- Nhà sản xuất (Manufacturer#1...)
    p_brand VARCHAR(10) NOT NULL,       -- Thương hiệu (Brand#11...)
    p_type VARCHAR(25) NOT NULL,        -- Loại linh kiện (ECONOMY ANODIZED STEEL, PROMO POLISHED BRASS...)
    p_size INTEGER NOT NULL,            -- Kích cỡ linh kiện (1-50)
    p_container VARCHAR(10) NOT NULL,   -- Quy cách đóng gói (SM CASE, JUMBO BOX, MED BAG...)
    p_retailprice DECIMAL(15, 2) NOT NULL, -- Giá bán lẻ niêm yết (đơn vị tiền tệ chưa xác định trong nguồn)
    p_comment VARCHAR(23)              -- Mô tả chi tiết
);""",
    "partsupp": """\
-- BẢNG: partsupp (Mối quan hệ cung ứng - Tồn kho mặt hàng từ nhà cung cấp)
CREATE TABLE partsupp (
    ps_partkey INTEGER NOT NULL,        -- Khóa ngoại tham chiếu part(p_partkey)
    ps_suppkey INTEGER NOT NULL,        -- Khóa ngoại tham chiếu supplier(s_suppkey)
    ps_availqty INTEGER NOT NULL,       -- Số lượng tồn kho sẵn sàng cung cấp
    ps_supplycost DECIMAL(15, 2) NOT NULL, -- Đơn giá chi phí nhập hàng từ nhà cung cấp
    ps_comment VARCHAR(199),           -- Ghi chú tồn kho
    PRIMARY KEY (ps_partkey, ps_suppkey)
);""",
    "orders": """\
-- BẢNG: orders (Đơn đặt hàng)
CREATE TABLE orders (
    o_orderkey INTEGER PRIMARY KEY,     -- Mã đơn đặt hàng
    o_custkey INTEGER NOT NULL,         -- Khóa ngoại tham chiếu customer(c_custkey)
    o_orderstatus VARCHAR(1) NOT NULL,  -- Trạng thái đơn (O: Đang xử lý, F: Đã hoàn tất, P: Chờ duyệt)
    o_totalprice DECIMAL(15, 2) NOT NULL, -- Tổng tiền đơn hàng
    o_orderdate DATE NOT NULL,          -- Ngày đặt hàng (Định dạng: YYYY-MM-DD - Cột ngày tự nhiên)
    o_orderpriority VARCHAR(15) NOT NULL, -- Mức độ ưu tiên (1-URGENT, 2-HIGH, 3-MEDIUM, 4-NOT SPECIFIED, 5-LOW)
    o_clerk VARCHAR(15) NOT NULL,       -- Nhân viên phụ trách (Clerk#000000001)
    o_shippriority INTEGER NOT NULL,    -- Thứ tự ưu tiên vận chuyển
    o_comment VARCHAR(79)              -- Ghi chú đơn hàng
);""",
    "lineitem": """\
-- BẢNG: lineitem (Chi tiết từng dòng sản phẩm trong đơn hàng - Bảng sự kiện chính)
CREATE TABLE lineitem (
    l_orderkey INTEGER NOT NULL,        -- Khóa ngoại tham chiếu orders(o_orderkey)
    l_partkey INTEGER NOT NULL,         -- Khóa ngoại tham chiếu part(p_partkey)
    l_suppkey INTEGER NOT NULL,         -- Khóa ngoại tham chiếu supplier(s_suppkey)
    l_linenumber INTEGER NOT NULL,      -- Số thứ tự dòng hàng trong đơn
    l_quantity DECIMAL(15, 2) NOT NULL, -- Số lượng đặt mua
    l_extendedprice DECIMAL(15, 2) NOT NULL, -- Giá gốc = l_quantity * p_retailprice
    l_discount DECIMAL(15, 2) NOT NULL, -- Tỷ lệ chiết khấu (0.00 đến 0.10, tức 0% - 10%)
    l_tax DECIMAL(15, 2) NOT NULL,      -- Tỷ lệ thuế theo dữ liệu (0.00 đến 0.08, tức 0% - 8%)
    l_returnflag VARCHAR(1) NOT NULL,   -- Cờ hoàn trả (R: Hoàn hàng, A: Chấp nhận, N: Chưa xử lý)
    l_linestatus VARCHAR(1) NOT NULL,   -- Trạng thái dòng hàng (O: Mở, F: Đã xuất xong)
    l_shipdate DATE NOT NULL,           -- Ngày giao hàng xuất kho (Định dạng DATE tự nhiên)
    l_commitdate DATE NOT NULL,         -- Ngày cam kết giao cho khách
    l_receiptdate DATE NOT NULL,        -- Ngày khách thực nhận hàng
    l_shipinstruct VARCHAR(25) NOT NULL, -- Hướng dẫn giao (DELIVER IN PERSON, TAKE BACK RETURN, NONE)
    l_shipmode VARCHAR(10) NOT NULL,    -- Phương thức vận chuyển (AIR, FOB, MAIL, RAIL, REG AIR, SHIP, TRUCK)
    l_comment VARCHAR(44),             -- Ghi chú dòng hàng
    PRIMARY KEY (l_orderkey, l_linenumber)
);""",
}

# Danh sách cột tương ứng từng bảng phục vụ kiểm tra RBAC Wildcard & xác thực registry
TPCH_TABLE_COLUMNS: Final[dict[str, list[str]]] = {
    "region": ["r_regionkey", "r_name", "r_comment"],
    "nation": ["n_nationkey", "n_name", "n_regionkey", "n_comment"],
    "supplier": [
        "s_suppkey",
        "s_name",
        "s_address",
        "s_nationkey",
        "s_phone",
        "s_acctbal",
        "s_comment",
    ],
    "customer": [
        "c_custkey",
        "c_name",
        "c_address",
        "c_nationkey",
        "c_phone",
        "c_acctbal",
        "c_mktsegment",
        "c_comment",
    ],
    "part": [
        "p_partkey",
        "p_name",
        "p_mfgr",
        "p_brand",
        "p_type",
        "p_size",
        "p_container",
        "p_retailprice",
        "p_comment",
    ],
    "partsupp": [
        "ps_partkey",
        "ps_suppkey",
        "ps_availqty",
        "ps_supplycost",
        "ps_comment",
    ],
    "orders": [
        "o_orderkey",
        "o_custkey",
        "o_orderstatus",
        "o_totalprice",
        "o_orderdate",
        "o_orderpriority",
        "o_clerk",
        "o_shippriority",
        "o_comment",
    ],
    "lineitem": [
        "l_orderkey",
        "l_partkey",
        "l_suppkey",
        "l_linenumber",
        "l_quantity",
        "l_extendedprice",
        "l_discount",
        "l_tax",
        "l_returnflag",
        "l_linestatus",
        "l_shipdate",
        "l_commitdate",
        "l_receiptdate",
        "l_shipinstruct",
        "l_shipmode",
        "l_comment",
    ],
}

# ==============================================================================
# 1B. VAI TRÒ CỘT NGÀY CHUẨN (CANONICAL DATE ROLES)
# ==============================================================================

TPCH_DATE_ROLES: Final[dict[str, DateRole]] = {
    "order_date": DateRole(
        role_id="order_date",
        table="orders",
        column="o_orderdate",
        vietnamese_name="Ngày đặt hàng",
        description="Thời điểm khách hàng đặt đơn hàng trên bảng orders.",
        aliases=("ngày đặt", "đặt hàng", "đặt đơn", "đơn đặt", "đơn hàng đặt", "order date", "orders placed", "ordered", "order placement"),
        period_cues=("ngày đặt", "đơn đặt", "order date", "orders placed"),
    ),
    "ship_date": DateRole(
        role_id="ship_date",
        table="lineitem",
        column="l_shipdate",
        vietnamese_name="Ngày xuất kho / giao hàng",
        description="Thời điểm dòng hàng được xuất kho vận chuyển trên bảng lineitem.",
        aliases=("xuất kho", "xuất hàng", "hàng xuất", "hàng được xuất", "ngày xuất", "ngày giao", "giao hàng", "ngày vận chuyển", "ship date", "shipped", "shipping date", "dispatch date", "dispatched"),
        period_cues=("hàng xuất", "hàng được xuất", "ngày xuất", "ship date", "shipping date", "shipped in"),
    ),
    "commit_date": DateRole(
        role_id="commit_date",
        table="lineitem",
        column="l_commitdate",
        vietnamese_name="Ngày cam kết giao hàng",
        description="Mốc thời gian cam kết giao hàng cho khách trên bảng lineitem.",
        aliases=("cam kết giao hàng", "cam kết", "hứa giao", "commit date", "committed", "promised delivery", "promised"),
    ),
    "receipt_date": DateRole(
        role_id="receipt_date",
        table="lineitem",
        column="l_receiptdate",
        vietnamese_name="Ngày khách thực nhận hàng",
        description="Thời điểm khách hàng thực sự nhận được dòng hàng trên bảng lineitem.",
        period_cues=("ngày nhận hàng", "ngày thực nhận", "receipt date"),
        aliases=("nhận hàng", "nhận", "thực nhận", "receipt date", "received", "delivery receipt"),
    ),
}


# ==============================================================================
# 2. QUAN HỆ JOIN CHUẨN GIỮA CÁC BẢNG (STAR / SNOWFLAKE SCHEMA)
# ==============================================================================

TPCH_JOIN_RELATIONSHIPS: Final[list[JoinRelationship]] = [
    JoinRelationship(
        from_table="orders",
        to_table="customer",
        condition="orders.o_custkey = customer.c_custkey",
        join_type="INNER",
        description="Nối đơn hàng với khách hàng đặt đơn",
        join_keys=(("o_custkey", "c_custkey"),),
        cardinality="many_to_one",
        role="order_customer",
        from_alias="o",
        to_alias="c",
    ),
    JoinRelationship(
        from_table="lineitem",
        to_table="orders",
        condition="lineitem.l_orderkey = orders.o_orderkey",
        join_type="INNER",
        description="Nối chi tiết dòng sản phẩm với đơn hàng tổng thể",
        join_keys=(("l_orderkey", "o_orderkey"),),
        cardinality="many_to_one",
        role="lineitem_order",
        from_alias="l",
        to_alias="o",
    ),
    JoinRelationship(
        from_table="lineitem",
        to_table="part",
        condition="lineitem.l_partkey = part.p_partkey",
        join_type="INNER",
        description="Nối chi tiết đơn hàng với danh mục linh kiện/mặt hàng",
        join_keys=(("l_partkey", "p_partkey"),),
        cardinality="many_to_one",
        role="lineitem_part",
        from_alias="l",
        to_alias="p",
    ),
    JoinRelationship(
        from_table="lineitem",
        to_table="supplier",
        condition="lineitem.l_suppkey = supplier.s_suppkey",
        join_type="INNER",
        description="Nối chi tiết đơn hàng với nhà cung cấp linh kiện",
        join_keys=(("l_suppkey", "s_suppkey"),),
        cardinality="many_to_one",
        role="lineitem_supplier",
        from_alias="l",
        to_alias="s",
    ),
    JoinRelationship(
        from_table="partsupp",
        to_table="part",
        condition="partsupp.ps_partkey = part.p_partkey",
        join_type="INNER",
        description="Nối tồn kho nhà cung cấp với linh kiện",
        join_keys=(("ps_partkey", "p_partkey"),),
        cardinality="many_to_one",
        role="partsupp_part",
        from_alias="ps",
        to_alias="p",
    ),
    JoinRelationship(
        from_table="partsupp",
        to_table="supplier",
        condition="partsupp.ps_suppkey = supplier.s_suppkey",
        join_type="INNER",
        description="Nối tồn kho nhà cung cấp với thông tin nhà cung cấp",
        join_keys=(("ps_suppkey", "s_suppkey"),),
        cardinality="many_to_one",
        role="partsupp_supplier",
        from_alias="ps",
        to_alias="s",
    ),
    JoinRelationship(
        from_table="lineitem",
        to_table="partsupp",
        condition="lineitem.l_partkey = partsupp.ps_partkey AND lineitem.l_suppkey = partsupp.ps_suppkey",
        join_type="INNER",
        description="Nối chi tiết dòng hàng với tồn kho và chi phí nhập kho theo khóa kép",
        join_keys=(("l_partkey", "ps_partkey"), ("l_suppkey", "ps_suppkey")),
        cardinality="many_to_one",
        role="lineitem_partsupp",
        from_alias="l",
        to_alias="ps",
    ),
    JoinRelationship(
        from_table="customer",
        to_table="nation",
        condition="customer.c_nationkey = nation.n_nationkey",
        join_type="INNER",
        description="Nối khách hàng với quốc gia cư trú (vai trò địa lý khách hàng)",
        join_keys=(("c_nationkey", "n_nationkey"),),
        cardinality="many_to_one",
        role="customer_geography",
        from_alias="c",
        to_alias="cn",
    ),
    JoinRelationship(
        from_table="supplier",
        to_table="nation",
        condition="supplier.s_nationkey = nation.n_nationkey",
        join_type="INNER",
        description="Nối nhà cung cấp với quốc gia đặt trụ sở (vai trò địa lý nhà cung cấp)",
        join_keys=(("s_nationkey", "n_nationkey"),),
        cardinality="many_to_one",
        role="supplier_geography",
        from_alias="s",
        to_alias="sn",
    ),
    JoinRelationship(
        from_table="nation",
        to_table="region",
        condition="nation.n_regionkey = region.r_regionkey",
        join_type="INNER",
        description="Nối quốc gia với khu vực/châu lục (tách alias cr/sr khi cần cả địa lý khách hàng và nhà cung cấp)",
        join_keys=(("n_regionkey", "r_regionkey"),),
        cardinality="many_to_one",
        role="geography_hierarchy",
        from_alias="n",
        to_alias="r",
    ),
]


# ==============================================================================
# 2B. CHIỀU PHÂN TÍCH CHUẨN (CANONICAL DIMENSIONS)
# ==============================================================================

TPCH_DIMENSIONS: Final[dict[str, DimensionSpec]] = {
    "customer_segment": DimensionSpec(
        dimension_id="customer_segment",
        vietnamese_name="Phân khúc khách hàng",
        table="customer",
        column="c_mktsegment",
        entity_role="customer",
        join_path=("lineitem", "orders", "customer"),
        table_aliases=(("orders", "o"), ("customer", "c")),
        description="Phân khúc thị trường của khách hàng đặt đơn.",
    ),
    "customer_nation": DimensionSpec(
        dimension_id="customer_nation",
        vietnamese_name="Quốc gia khách hàng",
        table="nation",
        column="n_name",
        entity_role="customer_geography",
        join_path=("lineitem", "orders", "customer", "nation"),
        table_aliases=(("customer", "c"), ("nation", "customer_nation")),
        description="Quốc gia của khách hàng (đi qua orders -> customer -> nation, dùng alias riêng khi kết hợp địa lý nhà cung cấp).",
    ),
    "customer_region": DimensionSpec(
        dimension_id="customer_region",
        vietnamese_name="Khu vực khách hàng",
        table="region",
        column="r_name",
        entity_role="customer_geography",
        join_path=("lineitem", "orders", "customer", "nation", "region"),
        table_aliases=(
            ("customer", "c"),
            ("nation", "customer_nation"),
            ("region", "customer_region"),
        ),
        description="Khu vực của khách hàng (đi qua orders -> customer -> nation -> region).",
    ),
    "supplier_nation": DimensionSpec(
        dimension_id="supplier_nation",
        vietnamese_name="Quốc gia nhà cung cấp",
        table="nation",
        column="n_name",
        entity_role="supplier_geography",
        join_path=("lineitem", "supplier", "nation"),
        table_aliases=(("supplier", "s"), ("nation", "supplier_nation")),
        description="Quốc gia của nhà cung cấp (đi qua lineitem -> supplier -> nation, tách biệt khỏi địa lý khách hàng).",
    ),
    "supplier_region": DimensionSpec(
        dimension_id="supplier_region",
        vietnamese_name="Khu vực nhà cung cấp",
        table="region",
        column="r_name",
        entity_role="supplier_geography",
        join_path=("lineitem", "supplier", "nation", "region"),
        table_aliases=(
            ("supplier", "s"),
            ("nation", "supplier_nation"),
            ("region", "supplier_region"),
        ),
        description="Khu vực của nhà cung cấp (đi qua lineitem -> supplier -> nation -> region).",
    ),
    "supplier": DimensionSpec(
        dimension_id="supplier",
        vietnamese_name="Nhà cung cấp",
        table="supplier",
        column="s_name",
        entity_role="supplier",
        join_path=("lineitem", "supplier"),
        table_aliases=(("supplier", "s"),),
        description="Tên nhà cung cấp gắn với dòng hàng hoặc tồn kho.",
    ),
    "ship_mode": DimensionSpec(
        dimension_id="ship_mode",
        vietnamese_name="Phương thức vận chuyển",
        table="lineitem",
        column="l_shipmode",
        entity_role="lineitem",
        join_path=("lineitem",),
        description="Phương thức vận chuyển của dòng hàng trên bảng lineitem.",
    ),
    "order_priority": DimensionSpec(
        dimension_id="order_priority",
        vietnamese_name="Mức ưu tiên đơn hàng",
        table="orders",
        column="o_orderpriority",
        entity_role="order",
        join_path=("lineitem", "orders"),
        table_aliases=(("orders", "o"),),
        description="Mức độ ưu tiên của đơn hàng trên bảng orders.",
    ),
    "order_status": DimensionSpec(
        dimension_id="order_status",
        vietnamese_name="Trạng thái đơn hàng",
        table="orders",
        column="o_orderstatus",
        entity_role="order",
        join_path=("lineitem", "orders"),
        table_aliases=(("orders", "o"),),
        description="Trạng thái xử lý của đơn hàng trên bảng orders.",
    ),
    "return_flag": DimensionSpec(
        dimension_id="return_flag",
        vietnamese_name="Cờ hoàn trả dòng hàng",
        table="lineitem",
        column="l_returnflag",
        entity_role="lineitem",
        join_path=("lineitem",),
        description="Cờ trạng thái hoàn trả/chấp nhận của dòng hàng trên lineitem.",
    ),
    "part_brand": DimensionSpec(
        dimension_id="part_brand",
        vietnamese_name="Thương hiệu mặt hàng",
        table="part",
        column="p_brand",
        entity_role="part",
        join_path=("lineitem", "part"),
        table_aliases=(("part", "p"),),
        description="Thương hiệu linh kiện/mặt hàng trên bảng part.",
    ),
    "part_type": DimensionSpec(
        dimension_id="part_type",
        vietnamese_name="Loại mặt hàng",
        table="part",
        column="p_type",
        entity_role="part",
        join_path=("lineitem", "part"),
        table_aliases=(("part", "p"),),
        description="Phân loại linh kiện/mặt hàng trên bảng part.",
        filter_cues=("loại", "loại mặt hàng", "loại sản phẩm", "loại linh kiện", "part type", "product type"),
    ),
}


# ==============================================================================
# 3. CHỈ SỐ NGHIỆP VỤ CHUẨN (dbt SEMANTIC METRICS LAYER - 11 METRICS NỀN)
# ==============================================================================

TPCH_SEMANTIC_METRICS: Final[dict[str, SemanticMetric]] = {
    **{
        metric_id: SemanticMetric(
            metric_id=metric_id,
            vietnamese_name=label,
            formula=f"COUNT(DISTINCT {key})",
            description=f"Số lượng đối tượng duy nhất trong bảng {table}.",
            required_tables=[table],
            required_columns=(key,),
            grain=f"{table} ({key})",
            aggregation="count_distinct",
            additivity="non_additive",
            unit=f"count ({table})",
            precision=0,
            rounding="exact",
            tolerance="0",
            date_semantics="snapshot",
            date_role_ambiguity="Chỉ đếm đối tượng hiện có trong bảng, không có lịch sử thay đổi.",
            limitations=("Không suy ra số lượng tại một thời điểm trong quá khứ.",),
            aliases=aliases,
        )
        for metric_id, table, key, label, aliases in (
            ("customer_count", "customer", "c_custkey", "Số lượng khách hàng",
             ("customer count", "số lượng khách hàng", "số khách hàng")),
            ("supplier_count", "supplier", "s_suppkey", "Số lượng nhà cung cấp",
             ("supplier count", "số lượng nhà cung cấp", "số nhà cung cấp")),
        )
    },
    "order_total_amount": SemanticMetric(
        metric_id="order_total_amount",
        vietnamese_name="Tổng giá trị đơn hàng",
        formula="SUM(o_totalprice)",
        description="Tổng giá trị ghi trên orders, mỗi đơn được tính một lần.",
        required_tables=["orders"],
        required_columns=("o_totalprice",),
        grain="orders (o_orderkey)",
        aggregation="sum",
        additivity="additive",
        fanout_guard="Tổng hợp ở cấp đơn, không cộng lại giá trị đơn sau khi nối nhiều dòng hàng.",
        unit="money (currency: unknown)",
        currency="unknown",
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        default_date_role="order_date",
        allowed_date_roles=("order_date",),
        date_semantics="event",
        date_role_ambiguity="Kỳ của giá trị đơn được lọc theo ngày đặt hàng.",
        limitations=("Giá trị ghi trên orders khác với doanh thu thuần của các dòng hàng.",),
        aliases=("order total amount", "tổng giá trị đơn ghi nhận"),
    ),
    "line_count": SemanticMetric(
        metric_id="line_count",
        vietnamese_name="Số dòng hàng",
        formula="COUNT(*)",
        description="Số dòng lineitem trong phạm vi lọc, mỗi dòng được tính một lần.",
        required_tables=["lineitem"],
        required_columns=("l_orderkey", "l_linenumber"),
        grain="lineitem (l_orderkey, l_linenumber)",
        aggregation="count",
        additivity="additive",
        fanout_guard="Giữ một dòng cho mỗi khóa dòng hàng khi JOIN.",
        unit="count (lineitem)",
        precision=0,
        rounding="exact",
        tolerance="0",
        default_date_role="order_date",
        allowed_date_roles=("order_date", "ship_date", "receipt_date"),
        date_semantics="event",
        date_role_ambiguity="Mặc định theo ngày đặt, có thể chọn ngày xuất hoặc nhận.",
        limitations=("Đếm dòng hàng, không đếm số đơn hay số lượng đơn vị sản phẩm.",),
        aliases=("line count", "số lượng dòng hàng", "số dòng mặt hàng"),
    ),
    "late_order_count": SemanticMetric(
        metric_id="late_order_count",
        vietnamese_name="Số đơn hàng giao trễ",
        formula="COUNT(DISTINCT CASE WHEN l_receiptdate > l_commitdate THEN l_orderkey END)",
        description="Đếm mỗi đơn một lần nếu có ít nhất một dòng nhận sau ngày cam kết.",
        required_tables=["lineitem"],
        required_columns=("l_orderkey", "l_receiptdate", "l_commitdate"),
        grain="orders (distinct l_orderkey with a late line)",
        aggregation="count_distinct",
        additivity="non_additive",
        fanout_guard="Đếm khóa đơn phân biệt sau khi lọc dòng trễ.",
        unit="count (orders)",
        precision=0,
        rounding="exact",
        tolerance="0",
        default_date_role="receipt_date",
        allowed_date_roles=("receipt_date", "order_date", "ship_date"),
        date_semantics="event",
        date_role_ambiguity="Mặc định theo ngày nhận, có thể chọn ngày đặt hoặc xuất.",
        limitations=("Một đơn có nhiều dòng trễ vẫn chỉ được đếm một lần.",),
        aliases=("late order count", "số đơn giao trễ", "số đơn hàng bị trễ hạn giao"),
    ),
    "on_time_line_rate": SemanticMetric(
        metric_id="on_time_line_rate",
        vietnamese_name="Tỷ lệ dòng giao đúng hẹn",
        formula="COUNT(CASE WHEN l_receiptdate <= l_commitdate THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0)",
        description="Tỷ lệ dòng nhận không muộn hơn ngày cam kết trên tất cả dòng trong phạm vi.",
        required_tables=["lineitem"],
        required_columns=("l_receiptdate", "l_commitdate"),
        grain="lineitem (tỷ lệ dòng nhận đúng hẹn)",
        aggregation="ratio",
        additivity="non_additive",
        fanout_guard="Tử số và mẫu số đếm cùng tập dòng hàng.",
        unit="percentage (0-100; equivalent canonical ratio 0-1)",
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        default_date_role="receipt_date",
        allowed_date_roles=("receipt_date", "order_date", "ship_date"),
        date_semantics="event",
        date_role_ambiguity="Mặc định theo ngày nhận, có thể chọn ngày đặt hoặc xuất.",
        numerator_formula="COUNT(CASE WHEN l_receiptdate <= l_commitdate THEN 1 END)",
        denominator_formula="COUNT(*)",
        base_condition="Tất cả dòng hàng trong phạm vi lọc.",
        zero_denominator_policy="NULL khi không có dòng hàng.",
        limitations=("Không đo đủ số lượng thực nhận và không thay thế OTIF.",),
        aliases=("on-time line rate", "tỷ lệ dòng nhận đúng hẹn"),
    ),
    "part_retail_price": SemanticMetric(
        metric_id="part_retail_price",
        vietnamese_name="Giá bán lẻ linh kiện",
        formula="p_retailprice",
        description="Giá bán lẻ của từng linh kiện, giữ khóa p_partkey khi xếp hạng.",
        required_tables=["part"],
        required_columns=("p_retailprice", "p_partkey"),
        grain="part (p_partkey)",
        aggregation="none",
        additivity="non_additive",
        unit="money (currency: unknown, per part)",
        currency="unknown",
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        date_semantics="snapshot",
        date_role_ambiguity="Giá hiện tại của linh kiện không có lịch sử ngày trong bảng part.",
        limitations=("Giá bán lẻ không phải giá trị bán thực tế hoặc tổng doanh thu.",),
        aliases=("part retail price", "retail_price", "giá bán lẻ linh kiện"),
    ),
    "net_revenue": SemanticMetric(
        metric_id="net_revenue",
        vietnamese_name="Doanh thu thuần",
        formula="SUM(l_extendedprice * (1 - l_discount))",
        description="Doanh thu thực tế sau khi trừ chiết khấu, trước thuế",
        required_tables=["lineitem"],
        required_columns=("l_extendedprice", "l_discount"),
        version=TPCH_CATALOG_VERSION,
        definition_source="catalog",
        grain="lineitem (l_orderkey, l_linenumber)",
        aggregation="sum",
        additivity="additive",
        fanout_guard="Giữ grain lineitem; khi JOIN partsupp bắt buộc đủ khóa kép (l_partkey = ps_partkey AND l_suppkey = ps_suppkey).",
        unit="money (currency: unknown, pre-tax)",
        currency="unknown",
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        default_date_role="order_date",
        allowed_date_roles=("order_date", "ship_date", "receipt_date"),
        date_semantics="event",
        date_role_ambiguity=(
            "Mặc định lọc theo orders.o_orderdate qua l_orderkey = o_orderkey; "
            "cũng có thể dùng l_shipdate hoặc l_receiptdate — cần nêu rõ vai trò ngày đã chọn."
        ),
        limitations=(
            "Đơn vị tiền tệ chưa xác định trong metadata nguồn (không tự gán loại tiền).",
            "Chưa bao gồm thuế (l_tax) và bao gồm mọi l_returnflag trừ khi câu hỏi lọc riêng.",
        ),
        aliases=(
            "net revenue",
            "doanh thu thực tế",
            "doanh thu sau chiết khấu",
        ),
    ),
    "gross_revenue": SemanticMetric(
        metric_id="gross_revenue",
        vietnamese_name="Giá trị theo giá niêm yết (Doanh thu gộp)",
        formula="SUM(l_extendedprice)",
        description="Giá trị theo giá niêm yết chưa trừ chiết khấu và chưa cộng thuế (giữ ID legacy gross_revenue)",
        required_tables=["lineitem"],
        required_columns=("l_extendedprice",),
        version=TPCH_CATALOG_VERSION,
        definition_source="catalog",
        grain="lineitem (l_orderkey, l_linenumber)",
        aggregation="sum",
        additivity="additive",
        fanout_guard="Giữ grain lineitem; không nhân bản dòng khi JOIN bảng nhiều dòng.",
        unit="money (currency: unknown, list price before discount and tax)",
        currency="unknown",
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        default_date_role="order_date",
        allowed_date_roles=("order_date", "ship_date", "receipt_date"),
        date_semantics="event",
        date_role_ambiguity=(
            "Mặc định lọc theo orders.o_orderdate qua l_orderkey = o_orderkey; "
            "cũng có thể dùng l_shipdate hoặc l_receiptdate — cần nêu rõ vai trò ngày đã chọn."
        ),
        limitations=(
            "Giữ nguyên công thức legacy SUM(l_extendedprice); không đổi ngầm sang doanh thu sau thuế (dùng revenue_with_tax nếu cần sau thuế).",
            "Đơn vị tiền tệ chưa xác định trong metadata nguồn; khác với o_totalprice ở mức bảng orders.",
        ),
        aliases=(
            "gross revenue",
            "doanh thu gộp",
            "giá trị theo giá niêm yết",
            "doanh thu niêm yết",
            "doanh thu trước chiết khấu",
        ),
    ),
    "total_discount": SemanticMetric(
        metric_id="total_discount",
        vietnamese_name="Tổng tiền chiết khấu",
        formula="SUM(l_extendedprice * l_discount)",
        description="Tổng giá trị chiết khấu tính từ l_extendedprice * l_discount",
        required_tables=["lineitem"],
        required_columns=("l_extendedprice", "l_discount"),
        version=TPCH_CATALOG_VERSION,
        definition_source="catalog",
        grain="lineitem (l_orderkey, l_linenumber)",
        aggregation="sum",
        additivity="additive",
        fanout_guard="Giữ grain lineitem; không nhân bản dòng khi JOIN.",
        unit="money (currency: unknown)",
        currency="unknown",
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        default_date_role="order_date",
        allowed_date_roles=("order_date", "ship_date", "receipt_date"),
        date_semantics="event",
        date_role_ambiguity=(
            "Mặc định lọc theo orders.o_orderdate qua l_orderkey = o_orderkey; "
            "cũng có thể dùng l_shipdate hoặc l_receiptdate — cần nêu rõ vai trò ngày đã chọn."
        ),
        limitations=(
            "Biểu diễn tổng giá trị chiết khấu tuyệt đối (đơn vị tiền tệ chưa xác định), không phải tỷ lệ chiết khấu trung bình.",
        ),
        aliases=("total discount", "tổng chiết khấu", "tiền chiết khấu"),
    ),
    "total_tax": SemanticMetric(
        metric_id="total_tax",
        vietnamese_name="Tổng thuế",
        formula="SUM(l_extendedprice * (1 - l_discount) * l_tax)",
        description="Tổng giá trị thuế theo cột l_tax trên giá trị sau chiết khấu trong dữ liệu",
        required_tables=["lineitem"],
        required_columns=("l_extendedprice", "l_discount", "l_tax"),
        version=TPCH_CATALOG_VERSION,
        definition_source="catalog",
        grain="lineitem (l_orderkey, l_linenumber)",
        aggregation="sum",
        additivity="additive",
        fanout_guard="Giữ grain lineitem; không nhân bản dòng khi JOIN.",
        unit="money (currency: unknown)",
        currency="unknown",
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        default_date_role="order_date",
        allowed_date_roles=("order_date", "ship_date", "receipt_date"),
        date_semantics="event",
        date_role_ambiguity=(
            "Mặc định lọc theo orders.o_orderdate qua l_orderkey = o_orderkey; "
            "cũng có thể dùng l_shipdate hoặc l_receiptdate — cần nêu rõ vai trò ngày đã chọn."
        ),
        limitations=(
            "Chỉ phản ánh giá trị thuế theo cột l_tax có trong dữ liệu; không suy diễn chính sách thuế hoặc đơn vị tiền tệ.",
        ),
        aliases=("total tax", "tổng thuế thu được", "tiền thuế", "giá trị thuế"),
    ),
    "inventory_value": SemanticMetric(
        metric_id="inventory_value",
        vietnamese_name="Giá trị tồn kho",
        formula="SUM(ps_availqty * ps_supplycost)",
        description="Tổng giá trị tồn kho sẵn sàng cung ứng tính theo chi phí cung ứng hiện tại",
        required_tables=["partsupp"],
        required_columns=("ps_availqty", "ps_supplycost"),
        version=TPCH_CATALOG_VERSION,
        definition_source="catalog",
        grain="partsupp (ps_partkey, ps_suppkey)",
        aggregation="sum",
        additivity="semi_additive",
        fanout_guard="Chỉ tổng hợp trên grain (ps_partkey, ps_suppkey); tuyệt đối không JOIN trực tiếp sang lineitem rồi SUM vì sẽ nhân bản tồn kho theo số dòng bán.",
        unit="money (currency: unknown)",
        currency="unknown",
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        default_date_role=None,
        allowed_date_roles=(),
        date_semantics="snapshot",
        date_role_ambiguity=(
            "Không áp dụng vai trò ngày (snapshot); partsupp là ảnh chụp tồn kho sẵn sàng cung ứng hiện tại và không có cột ngày."
        ),
        limitations=(
            "Snapshot sẵn sàng cung ứng, không có chuỗi tồn kho lịch sử theo ngày/tháng/năm.",
            "Tính theo ps_supplycost (đơn vị tiền tệ chưa xác định), không phải giá bán lẻ p_retailprice.",
        ),
        aliases=("inventory value", "tồn kho", "giá trị hàng tồn kho"),
    ),
    "gross_profit": SemanticMetric(
        metric_id="gross_profit",
        vietnamese_name="Lợi nhuận gộp ước tính",
        formula="SUM(l_extendedprice * (1 - l_discount) - ps_supplycost * l_quantity)",
        description="Proxy lợi nhuận gộp bằng doanh thu thuần trừ chi phí cung ứng hiện tại (ps_supplycost * l_quantity)",
        required_tables=["lineitem", "partsupp"],
        required_columns=(
            "l_extendedprice",
            "l_discount",
            "ps_supplycost",
            "l_quantity",
        ),
        version=TPCH_CATALOG_VERSION,
        definition_source="catalog",
        grain="lineitem (l_orderkey, l_linenumber) nối partsupp theo khóa kép (ps_partkey, ps_suppkey)",
        aggregation="sum",
        additivity="additive",
        fanout_guard="Bắt buộc JOIN partsupp đủ cả hai khóa l_partkey = ps_partkey AND l_suppkey = ps_suppkey để giữ đúng grain lineitem.",
        unit="money (currency: unknown, pre-tax proxy)",
        currency="unknown",
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        default_date_role="order_date",
        allowed_date_roles=("order_date", "ship_date", "receipt_date"),
        date_semantics="event",
        date_role_ambiguity=(
            "Mặc định lọc theo orders.o_orderdate qua l_orderkey = o_orderkey; "
            "cũng có thể dùng l_shipdate hoặc l_receiptdate — cần nêu rõ vai trò ngày đã chọn."
        ),
        limitations=(
            "Proxy theo ps_supplycost snapshot hiện tại trong partsupp, chưa phải COGS lịch sử tại thời điểm giao dịch.",
            "Đơn vị tiền tệ chưa xác định; chưa trừ chi phí vận hành và thuế.",
        ),
        aliases=("gross profit", "lợi nhuận", "lợi nhuận gộp"),
    ),
    "late_delivery_rate": SemanticMetric(
        metric_id="late_delivery_rate",
        vietnamese_name="Tỷ lệ trễ hạn giao hàng",
        formula="COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0)",
        description="Tỷ lệ phần trăm dòng giao hàng có ngày nhận sau ngày cam kết (l_receiptdate > l_commitdate)",
        required_tables=["lineitem"],
        required_columns=("l_receiptdate", "l_commitdate"),
        version=TPCH_CATALOG_VERSION,
        definition_source="catalog",
        grain="lineitem (tỷ lệ trên số dòng hàng, không phải tỷ lệ đơn hàng trễ)",
        aggregation="ratio",
        additivity="non_additive",
        fanout_guard="Tử số và mẫu số phải đếm trên cùng grain lineitem; không lấy trung bình cộng tỷ lệ giữa các nhóm.",
        unit="percentage (0-100; equivalent canonical ratio 0-1)",
        currency=None,
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        default_date_role="receipt_date",
        allowed_date_roles=("receipt_date", "order_date", "ship_date"),
        date_semantics="event",
        date_role_ambiguity=(
            "Định nghĩa giao trễ cố định là l_receiptdate > l_commitdate; "
            "mặc định phạm vi kỳ tính trên các dòng nhận trong kỳ (l_receiptdate), "
            "cũng có thể lọc theo o_orderdate hoặc l_shipdate nếu nêu rõ vai trò ngày."
        ),
        numerator_formula="COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END)",
        denominator_formula="COUNT(*)",
        base_condition="Tất cả dòng lineitem thuộc phạm vi lọc kỳ và phân nhóm (đếm dòng hàng, không đếm đơn hàng).",
        zero_denominator_policy="NULL / undefined kèm lý do mẫu số bằng 0; không hiển thị thành 0%.",
        limitations=(
            "Tính trên dòng lineitem — không gọi là tỷ lệ đơn hàng trễ.",
            "Không cộng dồn trực tiếp (non-additive); khi tổng hợp lại phải tính từ tử số và mẫu số gốc.",
            "Khi mẫu số bằng 0 trả NULL/undefined có lý do, không trả 0%.",
        ),
        aliases=("late delivery rate", "tỷ lệ giao trễ", "tỷ lệ trễ hạn", "giao hàng trễ"),
    ),
    "order_count": SemanticMetric(
        metric_id="order_count",
        vietnamese_name="Số lượng đơn hàng",
        formula="COUNT(DISTINCT o_orderkey)",
        description="Số lượng đơn hàng duy nhất (bắt buộc COUNT(DISTINCT o_orderkey) khi phạm vi có lineitem)",
        required_tables=["orders"],
        required_columns=("o_orderkey",),
        version=TPCH_CATALOG_VERSION,
        definition_source="catalog",
        grain="orders (o_orderkey)",
        aggregation="count_distinct",
        additivity="semi_additive",
        fanout_guard="Luôn dùng COUNT(DISTINCT o_orderkey) khi JOIN lineitem; tuyệt đối không dùng COUNT(*) sau JOIN nhiều dòng.",
        unit="count (orders)",
        currency=None,
        precision=0,
        rounding="exact",
        tolerance="0",
        default_date_role="order_date",
        allowed_date_roles=("order_date", "ship_date", "receipt_date"),
        date_semantics="event",
        date_role_ambiguity=(
            "Mặc định lọc theo orders.o_orderdate; nếu lọc theo l_shipdate hoặc l_receiptdate cần JOIN lineitem và giữ COUNT(DISTINCT o_orderkey)."
        ),
        limitations=(
            "Khi phân nhóm theo thuộc tính mức lineitem (supplier, part, ship_mode), một đơn hàng có thể thuộc nhiều nhóm nên tổng các nhóm có thể lớn hơn tổng số đơn duy nhất.",
        ),
        aliases=("order count", "số đơn hàng", "số lượng đơn", "tổng số đơn hàng"),
    ),
    "average_order_value": SemanticMetric(
        metric_id="average_order_value",
        vietnamese_name="Giá trị đơn hàng trung bình (AOV)",
        formula="SUM(l_extendedprice * (1 - l_discount)) / NULLIF(COUNT(DISTINCT l_orderkey), 0)",
        description="Doanh thu thuần chia số đơn hàng duy nhất trên cùng tập dòng đã lọc",
        required_tables=["lineitem"],
        required_columns=("l_extendedprice", "l_discount", "l_orderkey"),
        version=TPCH_CATALOG_VERSION,
        definition_source="catalog",
        grain="orders (tỷ số net_revenue / distinct orders trên cùng tập lọc lineitem)",
        aggregation="ratio",
        additivity="non_additive",
        fanout_guard="Tử số tính ở grain lineitem và mẫu số dùng COUNT(DISTINCT l_orderkey) trên đúng cùng tập lọc; tránh nhân bản dòng khi JOIN.",
        unit="money (currency: unknown, per order)",
        currency="unknown",
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        default_date_role="order_date",
        allowed_date_roles=("order_date", "ship_date", "receipt_date"),
        date_semantics="event",
        date_role_ambiguity=(
            "Mặc định lọc theo orders.o_orderdate qua l_orderkey = o_orderkey; "
            "cũng có thể dùng l_shipdate hoặc l_receiptdate — cần nêu rõ vai trò ngày đã chọn."
        ),
        numerator_formula="SUM(l_extendedprice * (1 - l_discount))",
        denominator_formula="COUNT(DISTINCT l_orderkey)",
        base_condition="Cùng tập lọc cho tử số (net_revenue trên lineitem) và mẫu số (số đơn hàng duy nhất chứa các dòng thuộc tập lọc đó).",
        zero_denominator_policy="NULL / undefined kèm lý do mẫu số bằng 0; không hiển thị thành 0.",
        limitations=(
            "Khi lọc hoặc nhóm theo thuộc tính mức dòng (ship_mode, supplier, part), tử số chỉ gồm các dòng thuộc nhóm đó trên các đơn có mặt trong nhóm — phải công khai ngữ nghĩa này.",
            "Non-additive; đơn vị tiền tệ chưa xác định; mẫu số 0 trả NULL/undefined.",
        ),
        aliases=(
            "average order value",
            "aov",
            "giá trị đơn hàng trung bình",
            "giá trị trung bình mỗi đơn",
            "giá trị đơn trung bình",
        ),
    ),
    "returned_line_rate": SemanticMetric(
        metric_id="returned_line_rate",
        vietnamese_name="Tỷ lệ dòng hàng có cờ hoàn trả",
        formula="COUNT(CASE WHEN l_returnflag = 'R' THEN 1 END) * 100.0 / NULLIF(COUNT(*), 0)",
        description="Tỷ lệ phần trăm dòng hàng mang cờ l_returnflag = 'R' trên tổng số dòng trong tập nền",
        required_tables=["lineitem"],
        required_columns=("l_returnflag",),
        version=TPCH_CATALOG_VERSION,
        definition_source="catalog",
        grain="lineitem (tỷ lệ số dòng có l_returnflag = 'R' trên tập nền)",
        aggregation="ratio",
        additivity="non_additive",
        fanout_guard="Tử số và mẫu số cùng đếm ở grain lineitem; không cộng dồn trực tiếp tỷ lệ giữa các nhóm.",
        unit="percentage (0-100; equivalent canonical ratio 0-1)",
        currency=None,
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        default_date_role="order_date",
        allowed_date_roles=("order_date", "ship_date", "receipt_date"),
        date_semantics="event",
        date_role_ambiguity=(
            "TPC-H không có cột ngày phát sinh trả hàng; phạm vi kỳ lọc theo o_orderdate (mặc định), "
            "l_shipdate hoặc l_receiptdate và phản ánh cờ l_returnflag = 'R' của tập dòng đó."
        ),
        numerator_formula="COUNT(CASE WHEN l_returnflag = 'R' THEN 1 END)",
        denominator_formula="COUNT(*)",
        base_condition="Tất cả dòng lineitem thuộc phạm vi lọc kỳ và phân nhóm.",
        zero_denominator_policy="NULL / undefined kèm lý do mẫu số bằng 0; không hiển thị thành 0%.",
        limitations=(
            "Phản ánh tỷ lệ dòng mang cờ l_returnflag = 'R' trong tập nền, KHÔNG phải sự kiện trả hàng phát sinh trong kỳ (không có return_date trong schema).",
            "Non-additive; khi mẫu số bằng 0 trả NULL/undefined có lý do, không trả 0%.",
        ),
        aliases=(
            "returned line rate",
            "return rate",
            "tỷ lệ hoàn hàng",
            "tỷ lệ trả hàng",
            "tỷ lệ dòng hoàn trả",
        ),
    ),
    "revenue_with_tax": SemanticMetric(
        metric_id="revenue_with_tax",
        vietnamese_name="Doanh thu sau thuế",
        formula="SUM(l_extendedprice * (1 - l_discount) * (1 + l_tax))",
        description="Doanh thu sau chiết khấu và sau thuế theo cột l_tax (ID riêng, không thay công thức gross_revenue)",
        required_tables=["lineitem"],
        required_columns=("l_extendedprice", "l_discount", "l_tax"),
        version=TPCH_CATALOG_VERSION,
        definition_source="catalog",
        grain="lineitem (l_orderkey, l_linenumber)",
        aggregation="sum",
        additivity="additive",
        fanout_guard="Giữ grain lineitem; không nhân bản dòng khi JOIN.",
        unit="money (currency: unknown, post-discount and post-tax)",
        currency="unknown",
        precision=2,
        rounding="HALF_UP",
        tolerance="0.00",
        default_date_role="order_date",
        allowed_date_roles=("order_date", "ship_date", "receipt_date"),
        date_semantics="event",
        date_role_ambiguity=(
            "Mặc định lọc theo orders.o_orderdate qua l_orderkey = o_orderkey; "
            "cũng có thể dùng l_shipdate hoặc l_receiptdate — cần nêu rõ vai trò ngày đã chọn."
        ),
        limitations=(
            "ID tách biệt hoàn toàn với gross_revenue (giá trị theo giá niêm yết).",
            "Tính thuế theo hệ số (1 + l_tax) trong dữ liệu; không suy diễn chính sách thuế hay đơn vị tiền tệ.",
        ),
        aliases=(
            "revenue with tax",
            "gross revenue with tax",
            "doanh thu gồm thuế",
            "doanh thu bao gồm thuế",
            "doanh thu đã gồm thuế",
        ),
    ),
}

# Shims tương thích ngược tạm thời cho các module/agents đang chờ chuyển đổi ở Phase 2
TPCDS_TABLE_NAMES: Final[list[str]] = TPCH_TABLE_NAMES
TPCDS_TABLE_SCHEMAS: Final[dict[str, str]] = TPCH_TABLE_SCHEMAS
TPCDS_TABLE_COLUMNS: Final[dict[str, list[str]]] = TPCH_TABLE_COLUMNS
TPCDS_JOIN_RELATIONSHIPS: Final[list[JoinRelationship]] = TPCH_JOIN_RELATIONSHIPS
TPCDS_SEMANTIC_METRICS: Final[dict[str, SemanticMetric]] = TPCH_SEMANTIC_METRICS


# ==============================================================================
# 3B. KIỂM ĐỊNH TẤT ĐỊNH CANONICAL REGISTRY (FORMULA, COMPONENT & JOIN VALIDATION)
# ==============================================================================


def _extract_join_equalities(rel: JoinRelationship) -> list[tuple[str, str]]:
    """Trích xuất chính xác các cặp bằng nhau (from_col, to_col) từ mệnh đề JOIN."""
    try:
        expr = sqlglot.parse_one(rel.condition, read="duckdb")
    except sqlglot.errors.ParseError as exc:
        raise ValueError(
            f"Join {rel.from_table} -> {rel.to_table} has invalid SQL condition: {exc}"
        ) from exc

    conjuncts: list[exp.Expression] = []

    def _collect(node: exp.Expression) -> None:
        if isinstance(node, exp.Paren):
            _collect(node.this)
        elif isinstance(node, exp.And):
            _collect(node.this)
            _collect(node.expression)
        else:
            conjuncts.append(node)

    _collect(expr)
    if not conjuncts:
        raise ValueError(
            f"Join {rel.from_table} -> {rel.to_table} condition contains no equality predicates"
        )

    from_tbl = rel.from_table.lower()
    to_tbl = rel.to_table.lower()
    extracted: list[tuple[str, str]] = []
    for item in conjuncts:
        is_equality = isinstance(item, exp.EQ)
        if not is_equality:
            raise ValueError(
                f"Join {rel.from_table} -> {rel.to_table} condition must contain only "
                f"AND-joined column equalities, got: {item.sql(dialect='duckdb')}"
            )
        left, right = item.this, item.expression
        both_columns = isinstance(left, exp.Column) and isinstance(right, exp.Column)
        if not both_columns:
            raise ValueError(
                f"Join {rel.from_table} -> {rel.to_table} equality must compare two qualified columns: "
                f"{item.sql(dialect='duckdb')}"
            )
        if left.db or left.catalog or right.db or right.catalog:
            raise ValueError(
                f"Join {rel.from_table} -> {rel.to_table} must not use database/catalog-qualified columns: "
                f"{item.sql(dialect='duckdb')}"
            )
        left_tbl, left_col = left.table.lower(), left.name.lower()
        right_tbl, right_col = right.table.lower(), right.name.lower()
        if not left_tbl or not right_tbl:
            raise ValueError(
                f"Join {rel.from_table} -> {rel.to_table} equality must use table-qualified columns: "
                f"{item.sql(dialect='duckdb')}"
            )
        if left_tbl == from_tbl and right_tbl == to_tbl:
            extracted.append((left_col, right_col))
        elif left_tbl == to_tbl and right_tbl == from_tbl:
            extracted.append((right_col, left_col))
        else:
            raise ValueError(
                f"Join {rel.from_table} -> {rel.to_table} equality references unexpected tables "
                f"({left_tbl}, {right_tbl}): {item.sql(dialect='duckdb')}"
            )
    return extracted


def _extract_formula_columns(
    metric_id: str, formula_label: str, formula_sql: str
) -> list[tuple[str, str]]:
    """Trích xuất toàn bộ định danh cột (table, column) tham chiếu trong biểu thức công thức."""
    if not formula_sql or not formula_sql.strip():
        raise ValueError(f"Metric '{metric_id}' {formula_label} must not be blank")
    try:
        tree = sqlglot.parse_one(formula_sql, read="duckdb")
    except sqlglot.errors.ParseError as exc:
        raise ValueError(
            f"Metric '{metric_id}' {formula_label} cannot be parsed: {exc}"
        ) from exc

    forbidden = (exp.DML, exp.DDL, exp.Command)
    if any(isinstance(node, forbidden) for node in tree.walk()):
        raise ValueError(
            f"Metric '{metric_id}' {formula_label} contains forbidden SQL statement nodes"
        )

    for ident in tree.find_all(exp.Identifier):
        is_column_ident = isinstance(ident.parent, exp.Column)
        if not is_column_ident:
            raise ValueError(
                f"Metric '{metric_id}' {formula_label} contains non-column identifier '{ident.name}'"
            )

    extracted: list[tuple[str, str]] = []
    for col in tree.find_all(exp.Column):
        if col.db or col.catalog:
            raise ValueError(
                f"Metric '{metric_id}' {formula_label} must not use database/catalog-qualified column "
                f"'{col.sql(dialect='duckdb')}'"
            )
        extracted.append((col.table.lower(), col.name.lower()))
    return extracted


def validate_schema_registry(
    *,
    table_columns: Mapping[str, Sequence[str]] | None = None,
    join_relationships: Sequence[JoinRelationship] | None = None,
    semantic_metrics: Mapping[str, SemanticMetric] | None = None,
    date_roles: Mapping[str, DateRole] | None = None,
    dimensions: Mapping[str, DimensionSpec] | None = None,
) -> None:
    """Kiểm định tính toàn vẹn của canonical registry (bảng, cột, date role, JOIN, dimension, metric)."""
    raw_tables = TPCH_TABLE_COLUMNS if table_columns is None else table_columns
    joins = TPCH_JOIN_RELATIONSHIPS if join_relationships is None else join_relationships
    metrics = TPCH_SEMANTIC_METRICS if semantic_metrics is None else semantic_metrics
    roles = TPCH_DATE_ROLES if date_roles is None else date_roles
    dims = TPCH_DIMENSIONS if dimensions is None else dimensions

    normalized_tables: dict[str, set[str]] = {
        tbl.lower(): {col.lower() for col in cols} for tbl, cols in raw_tables.items()
    }

    # 1. Xác thực Date Roles
    for role_key, role in roles.items():
        if role_key != role.role_id:
            raise ValueError(
                f"DateRole key '{role_key}' does not match role_id '{role.role_id}'"
            )
        tbl = role.table.lower()
        col = role.column.lower()
        if tbl not in normalized_tables or col not in normalized_tables[tbl]:
            raise ValueError(
                f"DateRole '{role.role_id}' references unknown column '{role.table}.{role.column}'"
            )

    # 2. Xác thực Join Relationships: từng cặp khóa khai báo khớp chính xác đẳng thức trong condition
    valid_join_edges: set[tuple[str, str]] = set()
    valid_cardinalities = {"many_to_one", "one_to_many", "one_to_one", "many_to_many"}
    for rel in joins:
        from_tbl = rel.from_table.lower()
        to_tbl = rel.to_table.lower()
        if from_tbl not in normalized_tables or to_tbl not in normalized_tables:
            raise ValueError(
                f"Join references unknown table(s): {rel.from_table} -> {rel.to_table}"
            )
        if not rel.join_keys:
            raise ValueError(
                f"Join {rel.from_table} -> {rel.to_table} must declare non-empty join_keys"
            )
        if rel.cardinality not in valid_cardinalities:
            raise ValueError(
                f"Join {rel.from_table} -> {rel.to_table} has invalid cardinality '{rel.cardinality}'"
            )
        declared_keys = [(fc.lower(), tc.lower()) for fc, tc in rel.join_keys]
        if len(set(declared_keys)) != len(declared_keys):
            raise ValueError(
                f"Join {rel.from_table} -> {rel.to_table} declares duplicate join_keys"
            )
        for from_col, to_col in declared_keys:
            if from_col not in normalized_tables[from_tbl]:
                raise ValueError(
                    f"Join {rel.from_table} -> {rel.to_table} declares unknown column "
                    f"'{from_col}' on '{from_tbl}'"
                )
            if to_col not in normalized_tables[to_tbl]:
                raise ValueError(
                    f"Join {rel.from_table} -> {rel.to_table} declares unknown column "
                    f"'{to_col}' on '{to_tbl}'"
                )
        extracted_keys = _extract_join_equalities(rel)
        if len(set(extracted_keys)) != len(extracted_keys):
            raise ValueError(
                f"Join {rel.from_table} -> {rel.to_table} condition contains duplicate equalities"
            )
        if set(extracted_keys) != set(declared_keys):
            raise ValueError(
                f"Join {rel.from_table} -> {rel.to_table} declared join_keys {declared_keys} "
                f"do not match exact equalities in condition {extracted_keys}"
            )
        valid_join_edges.add((from_tbl, to_tbl))
        valid_join_edges.add((to_tbl, from_tbl))

    # 3. Xác thực Dimensions (chỉ khi dùng default joins hoặc joins đủ cạnh cho dims)
    for dim_key, dim in dims.items():
        if dim_key != dim.dimension_id:
            raise ValueError(
                f"Dimension key '{dim_key}' does not match dimension_id '{dim.dimension_id}'"
            )
        tbl = dim.table.lower()
        col = dim.column.lower()
        if tbl not in normalized_tables or col not in normalized_tables[tbl]:
            raise ValueError(
                f"Dimension '{dim.dimension_id}' references unknown column '{dim.table}.{dim.column}'"
            )
        if not dim.entity_role.strip():
            raise ValueError(
                f"Dimension '{dim.dimension_id}' must declare entity_role"
            )
        if not dim.join_path or dim.join_path[-1].lower() != tbl:
            raise ValueError(
                f"Dimension '{dim.dimension_id}' join_path must end at '{tbl}'"
            )
        path_tables = [t.lower() for t in dim.join_path]
        for pt in path_tables:
            if pt not in normalized_tables:
                raise ValueError(
                    f"Dimension '{dim.dimension_id}' join_path references unknown table '{pt}'"
                )
        if join_relationships is None or dimensions is not None:
            for a, b in pairwise(path_tables):
                if (a, b) not in valid_join_edges:
                    raise ValueError(
                        f"Dimension '{dim.dimension_id}' join_path edge '{a} -> {b}' "
                        f"is not declared in join_relationships"
                    )

    # 4. Xác thực Semantic Metrics: công thức chính + tử/mẫu, metadata và alias không mơ hồ
    valid_role_ids = set(roles)
    seen_aliases: dict[str, str] = {}
    for metric_key, metric in metrics.items():
        if metric_key != metric.metric_id:
            raise ValueError(
                f"Metric key '{metric_key}' does not match metric_id '{metric.metric_id}'"
            )
        if not metric.version.strip():
            raise ValueError(f"Metric '{metric.metric_id}' must declare version")
        if not metric.definition_source.strip():
            raise ValueError(
                f"Metric '{metric.metric_id}' must declare definition_source"
            )
        if not metric.required_tables:
            raise ValueError(
                f"Metric '{metric.metric_id}' must declare at least one required table"
            )
        req_tables = [tbl.lower() for tbl in metric.required_tables]
        unknown_tables = [tbl for tbl in req_tables if tbl not in normalized_tables]
        if unknown_tables:
            raise ValueError(
                f"Metric '{metric.metric_id}' references unknown required_tables: {unknown_tables}"
            )
        if not metric.required_columns:
            raise ValueError(
                f"Metric '{metric.metric_id}' must declare non-empty required_columns"
            )
        if not metric.grain.strip():
            raise ValueError(f"Metric '{metric.metric_id}' must declare grain")
        if not metric.unit.strip():
            raise ValueError(f"Metric '{metric.metric_id}' must declare unit")
        if not metric.aggregation.strip():
            raise ValueError(f"Metric '{metric.metric_id}' must declare aggregation")
        if not metric.additivity.strip():
            raise ValueError(f"Metric '{metric.metric_id}' must declare additivity")

        # Kiểm tra alias duy nhất giữa các metric
        for label in (metric.metric_id, metric.vietnamese_name, *metric.aliases):
            norm_label = label.lower().strip()
            if not norm_label:
                raise ValueError(
                    f"Metric '{metric.metric_id}' has an empty alias or label"
                )
            owner = seen_aliases.get(norm_label)
            if owner is not None and owner != metric.metric_id:
                raise ValueError(
                    f"Ambiguous alias '{label}' shared by metrics '{owner}' and '{metric.metric_id}'"
                )
            seen_aliases[norm_label] = metric.metric_id

        allowed_columns_by_table = {
            tbl: normalized_tables[tbl] for tbl in req_tables
        }
        all_allowed_columns = set().union(*allowed_columns_by_table.values())

        normalized_req_cols: list[str] = []
        declared_col_names: set[str] = set()
        declared_qualified: set[tuple[str, str]] = set()
        for raw_col in metric.required_columns:
            item = raw_col.lower().strip()
            if item.count(".") > 1:
                raise ValueError(
                    f"Metric '{metric.metric_id}' required_column '{raw_col}' "
                    f"must not use database/catalog qualification"
                )
            if "." in item:
                tbl_part, col_part = item.split(".", 1)
                if (
                    tbl_part not in allowed_columns_by_table
                    or col_part not in allowed_columns_by_table[tbl_part]
                ):
                    raise ValueError(
                        f"Metric '{metric.metric_id}' required_column '{raw_col}' "
                        f"is not valid for required_tables {req_tables}"
                    )
                normalized_req_cols.append(item)
                declared_col_names.add(col_part)
                declared_qualified.add((tbl_part, col_part))
            else:
                if item not in all_allowed_columns:
                    raise ValueError(
                        f"Metric '{metric.metric_id}' required_column '{raw_col}' "
                        f"does not belong to required_tables {req_tables}"
                    )
                normalized_req_cols.append(item)
                declared_col_names.add(item)

        if len(set(normalized_req_cols)) != len(normalized_req_cols):
            raise ValueError(
                f"Metric '{metric.metric_id}' has duplicate entries in required_columns"
            )

        # Kiểm tra toàn bộ công thức: formula chính + numerator_formula + denominator_formula
        formula_components: list[tuple[str, str]] = [("formula", metric.formula)]
        if metric.numerator_formula is not None:
            formula_components.append(("numerator_formula", metric.numerator_formula))
        if metric.denominator_formula is not None:
            formula_components.append(("denominator_formula", metric.denominator_formula))

        if metric.aggregation == "ratio" and (
            not metric.numerator_formula
            or not metric.denominator_formula
            or not metric.base_condition.strip()
            or not metric.zero_denominator_policy.strip()
        ):
            raise ValueError(
                f"Ratio metric '{metric.metric_id}' must declare numerator_formula, "
                f"denominator_formula, base_condition, and zero_denominator_policy"
            )

        for formula_label, formula_sql in formula_components:
            formula_columns = _extract_formula_columns(
                metric.metric_id, formula_label, formula_sql
            )
            missing_from_required: list[str] = []
            for col_table, col_name in formula_columns:
                if col_table:
                    if (
                        col_table not in allowed_columns_by_table
                        or col_name not in allowed_columns_by_table[col_table]
                    ):
                        raise ValueError(
                            f"Metric '{metric.metric_id}' {formula_label} references invalid column "
                            f"'{col_table}.{col_name}' outside required_tables {req_tables}"
                        )
                    if (
                        (col_table, col_name) not in declared_qualified
                        and col_name not in declared_col_names
                    ):
                        missing_from_required.append(f"{col_table}.{col_name}")
                else:
                    if col_name not in all_allowed_columns:
                        raise ValueError(
                            f"Metric '{metric.metric_id}' {formula_label} references unknown column "
                            f"'{col_name}' outside required_tables {req_tables}"
                        )
                    if col_name not in declared_col_names:
                        missing_from_required.append(col_name)

            if missing_from_required:
                raise ValueError(
                    f"Metric '{metric.metric_id}' {formula_label} references column identifier(s) "
                    f"not declared in required_columns: {sorted(set(missing_from_required))}"
                )

        invalid_roles = [
            role_id
            for role_id in metric.allowed_date_roles
            if role_id not in valid_role_ids
        ]
        if invalid_roles:
            raise ValueError(
                f"Metric '{metric.metric_id}' declares unknown allowed_date_roles: {invalid_roles}"
            )
        if metric.default_date_role is not None:
            if metric.default_date_role not in valid_role_ids:
                raise ValueError(
                    f"Metric '{metric.metric_id}' declares unknown default_date_role: "
                    f"'{metric.default_date_role}'"
                )
            if metric.default_date_role not in metric.allowed_date_roles:
                raise ValueError(
                    f"Metric '{metric.metric_id}' default_date_role '{metric.default_date_role}' "
                    f"must be listed in allowed_date_roles"
                )


# Tự kiểm định canonical registry ngay khi import module
validate_schema_registry()


# ==============================================================================
# 4. CÁC HÀM TIỆN ÍCH TRUY XUẤT VÀ RENDER SCHEMA CONTEXT
# ==============================================================================


def get_table_schema(table_name: str) -> str | None:
    """Lấy định nghĩa DDL kèm chú thích tiếng Việt cho một bảng cụ thể."""
    return TPCH_TABLE_SCHEMAS.get(table_name.lower())


def get_all_table_schemas() -> dict[str, str]:
    """Lấy từ điển DDL của toàn bộ 8 bảng TPC-H."""
    return dict(TPCH_TABLE_SCHEMAS)


def get_join_relationships() -> list[JoinRelationship]:
    """Lấy danh sách tất cả các quan hệ JOIN chuẩn trong TPC-H."""
    return list(TPCH_JOIN_RELATIONSHIPS)


def get_semantic_metrics() -> dict[str, SemanticMetric]:
    """Lấy từ điển tất cả các chỉ số nghiệp vụ chuẩn (Semantic Metrics)."""
    return dict(TPCH_SEMANTIC_METRICS)


def get_date_roles() -> dict[str, DateRole]:
    """Lấy từ điển các vai trò cột ngày chuẩn trong TPC-H."""
    return dict(TPCH_DATE_ROLES)


def get_dimensions() -> dict[str, DimensionSpec]:
    """Lấy từ điển các chiều phân tích chuẩn trong TPC-H."""
    return dict(TPCH_DIMENSIONS)


def render_schema_context(selected_tables: list[str] | None = None) -> str:
    """Kết xuất ngữ cảnh lược đồ dữ liệu (Markdown) đưa vào prompt cho SQL Generator.

    Args:
        selected_tables: Danh sách bảng liên quan cần trích xuất (None = toàn bộ 8 bảng).

    Returns:
        Chuỗi Markdown chứa DDL, các điều kiện JOIN chuẩn, chiều phân tích và công thức tính toán
        kèm version, grain, aggregation/additivity, đơn vị, vai trò ngày, giới hạn và lưu ý mơ hồ.
    """
    tables_to_render = (
        [t.lower() for t in selected_tables if t.lower() in TPCH_TABLE_SCHEMAS]
        if selected_tables
        else TPCH_TABLE_NAMES
    )

    date_role_summary = "; ".join(
        f"`{role.role_id}` = `{role.table}.{role.column}` ({role.vietnamese_name})"
        for role in TPCH_DATE_ROLES.values()
    )
    lines: list[str] = [
        f"### NGỮ CẢNH LƯỢC ĐỒ CƠ SỞ DỮ LIỆU TPC-H (8 BẢNG, catalog v{TPCH_CATALOG_VERSION}):",
        "> QUY TẮC CỘT NGÀY TỰ NHIÊN: Lọc thời gian trực tiếp trên trường DATE (không cần join bảng thời gian trung gian).",
        f"> VAI TRÒ CỘT NGÀY CHUẨN (DATE ROLES): {date_role_summary}.",
        "> LƯU Ý PHẠM VI NGÀY & TÍNH MƠ HỒ: Phạm vi ngày thực tế chưa biết nếu chưa có provenance nguồn; không giả định cứng biên ngày (MIN/MAX cũng không chứng minh kỳ đầy đủ) và luôn nêu rõ vai trò cột ngày đã chọn.",
        "> QUY TẮC ĐỊA LÝ: Địa lý khách hàng đi qua orders -> customer -> nation -> region; địa lý nhà cung cấp đi qua lineitem -> supplier -> nation -> region (dùng alias nation/region riêng khi cần cả hai).",
        "> QUY TẮC DOANH THU THUẦN: Mặc định cho từ 'doanh thu' không qualifier là `net_revenue` = SUM(l_extendedprice * (1 - l_discount)) (nguồn `catalog_default`, công khai giả định).",
        "",
    ]

    # 1. DDL các bảng
    lines.append("#### 1. CẤU TRÚC CÁC BẢNG (DDL):")
    for tbl in tables_to_render:
        schema = TPCH_TABLE_SCHEMAS.get(tbl)
        if schema:
            lines.append(f"```sql\n{schema}\n```\n")

    # 2. Điều kiện JOIN chuẩn giữa các bảng được chọn
    table_set = set(tables_to_render)
    relevant_joins = [
        j
        for j in TPCH_JOIN_RELATIONSHIPS
        if j.from_table in table_set and j.to_table in table_set
    ]

    lines.append("#### 2. QUAN HỆ JOIN CHUẨN GIỮA CÁC BẢNG:")
    joins_to_show = (
        relevant_joins
        if relevant_joins
        else [
            j
            for j in TPCH_JOIN_RELATIONSHIPS
            if j.from_table in table_set or j.to_table in table_set
        ]
    )
    for j in joins_to_show:
        meta_parts = [p for p in (j.cardinality, f"role={j.role}" if j.role else "") if p]
        if j.from_alias and j.to_alias:
            meta_parts.append(f"aliases={j.from_alias}->{j.to_alias}")
        meta_suffix = f" [{', '.join(meta_parts)}]" if meta_parts else ""
        lines.append(
            f"- **{j.from_table} JOIN {j.to_table}**{meta_suffix}: `{j.condition}` ({j.description})"
        )
    lines.append("")

    # 3. Chiều phân tích chuẩn (Dimensions) liên quan
    relevant_dims = [
        dim
        for dim in TPCH_DIMENSIONS.values()
        if dim.table in table_set or any(t in table_set for t in dim.join_path)
    ]
    if relevant_dims:
        lines.append("#### 3. CHIỀU PHÂN TÍCH CHUẨN (DIMENSIONS):")
        for dim in relevant_dims:
            alias_text = (
                f", aliases={', '.join(f'{t} AS {a}' for t, a in dim.table_aliases)}"
                if dim.table_aliases
                else ""
            )
            lines.append(
                f"- **{dim.vietnamese_name}** (`{dim.dimension_id}`): `{dim.table}.{dim.column}` "
                f"[role={dim.entity_role}, path={' -> '.join(dim.join_path)}{alias_text}]"
            )
        lines.append("")

    # 4. Chỉ số nghiệp vụ chuẩn (dbt Semantic Metrics)
    lines.append(
        "#### 4. CÔNG THỨC CHUẨN NGHIỆP VỤ CHUỖI CUNG ỨNG (dbt SEMANTIC METRICS):"
    )
    for metric in TPCH_SEMANTIC_METRICS.values():
        date_roles_label = (
            ", ".join(metric.allowed_date_roles)
            if metric.allowed_date_roles
            else f"none ({metric.date_semantics}, không có cột ngày)"
        )
        default_role_label = metric.default_date_role or f"none ({metric.date_semantics})"
        limitations_label = (
            " | ".join(metric.limitations) if metric.limitations else "Không có"
        )
        metric_lines = [
            f"- **{metric.vietnamese_name}** (`{metric.metric_id}`, v{metric.version}, source=`{metric.definition_source}`): `{metric.formula}` — {metric.description}",
            f"  - Grain: {metric.grain} | Aggregation: {metric.aggregation} ({metric.additivity}) | Unit: {metric.unit} (display_precision={metric.precision}, display_rounding={metric.rounding}, tolerance={metric.tolerance}) | SQL precision=full calculation",
            f"  - Required tables/columns: {', '.join(metric.required_tables)} ({', '.join(metric.required_columns)})",
            f"  - Date roles: default=`{default_role_label}`, allowed=[{date_roles_label}] — {metric.date_role_ambiguity}",
        ]
        if metric.numerator_formula and metric.denominator_formula:
            metric_lines.append(
                f"  - Ratio components: numerator=`{metric.numerator_formula}`, denominator=`{metric.denominator_formula}` | zero_denominator={metric.zero_denominator_policy}"
            )
        metric_lines.append(f"  - Limitations: {limitations_label}")
        lines.append("\n".join(metric_lines))

    return "\n".join(lines)


__all__ = [
    "TPCDS_JOIN_RELATIONSHIPS",
    "TPCDS_SEMANTIC_METRICS",
    "TPCDS_TABLE_COLUMNS",
    "TPCDS_TABLE_NAMES",
    "TPCDS_TABLE_SCHEMAS",
    "TPCH_CATALOG_VERSION",
    "TPCH_DATE_ROLES",
    "TPCH_DIMENSIONS",
    "TPCH_JOIN_RELATIONSHIPS",
    "TPCH_SEMANTIC_METRICS",
    "TPCH_TABLE_COLUMNS",
    "TPCH_TABLE_NAMES",
    "TPCH_TABLE_SCHEMAS",
    "DateRole",
    "DimensionSpec",
    "JoinRelationship",
    "SemanticMetric",
    "get_all_table_schemas",
    "get_date_roles",
    "get_dimensions",
    "get_join_relationships",
    "get_semantic_metrics",
    "get_table_schema",
    "render_schema_context",
    "validate_schema_registry",
]
