from src.api.routes.analyses import _csv_export, _html_cell


def test_csv_localizes_labels_and_scope_without_changing_numeric_values() -> None:
    entry = {
        "title": "Revenue", "row_count": 1, "total_row_count": 1,
        "truncated": False, "sql_limit": 1000, "columns": ["revenue"],
        "column_types": {"revenue": {"type": "DECIMAL"}},
        "rows": [{"revenue": "1234567.8900"}],
    }
    payload = {"analysis_context": {"metrics": [{"label": "Revenue"}]}}
    vi = _csv_export(entry, {}, payload, "Report", "vi").decode("utf-8-sig")
    en = _csv_export(entry, {}, payload, "Report", "en").decode("utf-8-sig")
    assert "Phân tích đã lưu" in vi and "Chỉ số: Revenue" in vi
    assert "Đã cắt,không" in vi and "Giới hạn SQL,1000" in vi
    assert "Saved analysis" in en and "Scope,Metrics: Revenue" in en
    assert "1234567.8900" in vi and "1234567.8900" in en


def test_html_formats_only_typed_numbers_without_precision_loss() -> None:
    assert _html_cell("-1234567.8900", {"type": "DECIMAL"}, "vi") == "-1.234.567,8900"
    assert _html_cell("1234567.8900", {"type": "VARCHAR"}, "vi") == "1234567.8900"
    assert _html_cell("<script>", None, "vi") == "&lt;script&gt;"
