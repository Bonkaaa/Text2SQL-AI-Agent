from src.agents.schema_retriever import retrieve_schema_context


def test_auto_bridge_tables_via_bfs():
    """When query requires customer and part, BFS should automatically include orders and lineitem."""
    question = "Khách hàng mua phụ tùng gì?"
    res = retrieve_schema_context(question, selected_tables=["customer", "part"])
    tables = res.selected_tables
    assert "customer" in tables
    assert "part" in tables
    # Must automatically find bridge tables connecting customer and part
    assert "orders" in tables, f"Expected 'orders' in tables, got {tables}"
    assert "lineitem" in tables, f"Expected 'lineitem' in tables, got {tables}"


def test_schema_profiling_bounds_in_context():
    """Schema context markdown must contain TPC-H date coverage and metrics."""
    res = retrieve_schema_context(
        "Doanh thu năm 1995", selected_tables=["orders", "lineitem"]
    )
    ctx = res.context_markdown
    assert "1992" in ctx, "Schema context should mention 1992 start date"
    assert "1998" in ctx, "Schema context should mention 1998 end date"
    assert "l_extendedprice * (1 - l_discount)" in ctx, (
        "Schema context should include net revenue metric"
    )
