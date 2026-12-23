"""Unit tests cho response_assembler.py (Single Source of Truth & Fallback layers)."""

from src.models.artifacts import (
    ChartArtifact,
    QueryArtifact,
    ResponsePackage,
    TableArtifact,
)
from src.utils.response_assembler import assemble_query_response


def test_assemble_with_response_package_single_source_of_truth():
    """Kiểm tra khi có ResponsePackage, assembler ưu tiên trích xuất từ package."""
    chart = ChartArtifact(
        chart_type="bar",
        title="Top 5 khách hàng",
        x_key="c_name",
        y_keys=["total_spent"],
        data=[{"c_name": "Alice", "total_spent": 1000}],
    )
    table = TableArtifact(
        title="Bảng chi tiết",
        columns=["c_name", "total_spent"],
        rows=[{"c_name": "Alice", "total_spent": 1000}],
    )
    pkg = ResponsePackage(
        session_id="test_sess_01",
        layout="stacked",
        direct_answer="Doanh thu cao nhất thuộc về Alice với 1000 USD.",
        detailed_insight=["Khách hàng tập trung ở phân khúc cao cấp."],
        artifacts=[chart, table],
        executed_queries=[{"sql": "SELECT c_name, total_spent FROM customer_summary"}],
    )

    result = {
        "status": "COMPLETED",
        "response_package": pkg,
        "final_answer": "Câu trả lời phụ",
    }

    resp = assemble_query_response(
        result=result,
        question="Ai là khách hàng chi tiêu nhiều nhất?",
        session_id="test_sess_01",
        elapsed_ms=120.5,
    )

    assert resp.status == "COMPLETED"
    assert resp.session_id == "test_sess_01"
    assert resp.final_answer == "Doanh thu cao nhất thuộc về Alice với 1000 USD."
    assert resp.sql == "SELECT c_name, total_spent FROM customer_summary"
    assert resp.data == [{"c_name": "Alice", "total_spent": 1000}]
    assert resp.columns == ["c_name", "total_spent"]
    assert resp.recharts_config is not None
    assert resp.recharts_config["chart_type"] == "bar"
    assert resp.recharts_config["x_key"] == "c_name"
    assert resp.response_package is not None
    assert len(resp.output_artifacts) == 2


def test_assemble_discloses_derived_comparison_assumption():
    assumption = "Kỳ đối chiếu giả định: 1995-03-01 đến trước 1995-04-01."
    response = assemble_query_response(
        result={
            "status": "COMPLETED",
            "final_answer": "Doanh thu kỳ này thấp hơn kỳ trước.",
            "turn_resolution": {"assumptions": [assumption], "schema_version": 1},
        },
        question="Doanh thu tháng 4 giảm ra sao?",
        session_id="test-assumption",
        elapsed_ms=1,
    )

    assert response.final_answer.endswith(f"Ghi chú: {assumption}")
    assert response.metadata["turn_resolution"]["assumptions"] == [assumption]


def test_pending_approval_preserves_original_question_and_resolution():
    from types import SimpleNamespace
    from uuid import uuid4

    from src.api.resource_approval import turn_response

    assumption = "Kỳ đối chiếu giả định: 1995-03-01 đến trước 1995-04-01."
    approval = SimpleNamespace(
        snapshot={
            "question": "resolved task question",
            "original_question": "Doanh thu tháng 4 giảm, tìm lý do",
            "turn_resolution": {"schema_version": 1, "assumptions": [assumption]},
            "analysis_mode": "MULTI_STEP",
            "plan": {
                "goal": "Investigate revenue change",
                "tasks": [{"task_id": "task_1", "description": "compare periods"}],
            },
            "artifacts": [],
        },
        execution_result={},
        status="PENDING",
        session_id="approval-session",
        turn_id=str(uuid4()),
        approval_id="approval-1",
        task_id="task_1",
        reason="estimated scan cost",
        sql="SELECT 1",
        estimated_bytes=1024,
        estimated_rows=1,
        created_at=1_800_000_000,
    )
    response = turn_response(
        approval, "PENDING_APPROVAL", "Truy vấn cần xác nhận tài nguyên."
    )

    assert response.question == "Doanh thu tháng 4 giảm, tìm lý do"
    assert assumption in response.final_answer
    assert response.metadata["turn_resolution"]["assumptions"] == [assumption]


def test_assemble_with_clarification_required():
    """Kiểm tra phản hồi ở trạng thái CLARIFICATION_REQUIRED."""
    result = {
        "status": "CLARIFICATION_REQUIRED",
        "is_ambiguous": True,
        "clarification_question": "Bạn muốn xem doanh thu theo năm 2002 hay 2003?",
        "suggested_options": ["Năm 2002", "Năm 2003"],
        "final_answer": "Vui lòng chọn năm cần phân tích.",
    }

    resp = assemble_query_response(
        result=result,
        question="Doanh thu bán hàng thế nào?",
        session_id="test_sess_02",
        elapsed_ms=45.0,
    )

    assert resp.status == "CLARIFICATION_REQUIRED"
    assert resp.is_ambiguous is True
    assert (
        resp.clarification_question == "Bạn muốn xem doanh thu theo năm 2002 hay 2003?"
    )
    assert resp.suggested_options == ["Năm 2002", "Năm 2003"]
    assert resp.sql is None
    assert resp.data is None


def test_assemble_with_security_blocked():
    """Kiểm tra phản hồi khi bị chặn an ninh (Hardcoded Refusal)."""
    result = {
        "status": "SECURITY_BLOCKED",
        "is_safe": False,
        "safety_category": "UNSAFE_PROMPT_INJECTION",
        "refusal_reason": "Yêu cầu bị từ chối do vi phạm chính sách an toàn thông tin.",
    }

    resp = assemble_query_response(
        result=result,
        question="DROP TABLE customer;",
        session_id="test_sess_03",
        elapsed_ms=10.0,
    )

    assert resp.status == "SECURITY_BLOCKED"
    assert resp.is_safe is False
    assert resp.safety_category == "UNSAFE_PROMPT_INJECTION"
    assert (
        resp.refusal_reason
        == "Yêu cầu bị từ chối do vi phạm chính sách an toàn thông tin."
    )
    assert (
        resp.final_answer
        == "Yêu cầu bị từ chối do vi phạm chính sách an toàn thông tin."
    )


def test_assemble_with_hitl_pending():
    """Kiểm tra phản hồi khi truy vấn yêu cầu phê duyệt HITL."""
    result = {
        "status": "PENDING_APPROVAL",
        "hitl_required": True,
        "sql": "SELECT * FROM store_sales",
        "estimated_cost_bytes": 10737418240,  # 10 GB
    }

    resp = assemble_query_response(
        result=result,
        question="Truy vấn toàn bộ store_sales",
        session_id="test_sess_04",
        elapsed_ms=50.0,
    )

    assert resp.status == "PENDING_APPROVAL"
    assert resp.requires_hitl is True
    assert resp.sql == "SELECT * FROM store_sales"
    assert resp.estimated_cost_bytes == 10737418240


def test_assemble_fallback_to_query_artifacts():
    """Kiểm tra fallback sang QueryArtifacts khi không có ResponsePackage."""
    q_art = QueryArtifact(
        task_id="task_1",
        description="Lấy doanh thu 2002",
        sql="SELECT year, sum(sales) FROM store_sales GROUP BY 1",
        data=[{"year": 2002, "sales": 50000}],
        columns=["year", "sales"],
        row_count=1,
        execution_time_ms=15.0,
        status="SUCCESS",
    )
    result = {
        "status": "COMPLETED",
        "artifacts": [q_art],
        "final_answer": "Doanh thu năm 2002 là 50,000 USD.",
    }

    resp = assemble_query_response(
        result=result,
        question="Doanh thu 2002?",
        session_id="test_sess_05",
        elapsed_ms=60.0,
    )

    assert resp.status == "COMPLETED"
    assert resp.sql == "SELECT year, sum(sales) FROM store_sales GROUP BY 1"
    assert resp.data == [{"year": 2002, "sales": 50000}]
    assert resp.columns == ["year", "sales"]
    assert resp.final_answer == "Doanh thu năm 2002 là 50,000 USD."


def test_assemble_selected_legacy_table_does_not_borrow_first_artifact_metadata():
    """Selected legacy table rows must keep None metadata instead of borrowing task_1's typed-v1 metadata."""
    canonical_task_1 = QueryArtifact(
        task_id="task_1",
        sql="SELECT SUM(l_extendedprice * (1 - l_discount)) AS net_revenue FROM lineitem",
        data=[{"net_revenue": "260320364.7229"}],
        columns=["net_revenue"],
        row_count=1,
        execution_time_ms=10.0,
        status="SUCCESS",
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types={
            "net_revenue": {"type": "decimal", "precision": 38, "scale": 4}
        },
    )
    legacy_table_task_2 = TableArtifact(
        task_id="task_2",
        title="Legacy table for task 2",
        columns=["code", "amount"],
        rows=[{"code": "001", "amount": 12.5}],
        total_row_count=1,
    )
    pkg = ResponsePackage(
        session_id="test_sess_legacy_table",
        direct_answer="Legacy task 2 result",
        artifacts=[legacy_table_task_2],
        executed_queries=[{"task_id": "task_2", "sql": "SELECT code, amount FROM t"}],
    )

    resp = assemble_query_response(
        result={
            "status": "COMPLETED",
            "response_package": pkg,
            "artifacts": [canonical_task_1],
        },
        question="Show task 2 table",
        session_id="test_sess_legacy_table",
        elapsed_ms=25.0,
    )

    assert resp.data == [{"code": "001", "amount": 12.5}]
    assert resp.columns == ["code", "amount"]
    assert resp.data_schema_version is None
    assert resp.data_encoding is None
    assert resp.column_types is None

    # Same invariant when top-level legacy data is provided alongside a canonical first artifact
    top_level_legacy = assemble_query_response(
        result={
            "status": "COMPLETED",
            "data": [{"code": "002", "amount": 99.5}],
            "columns": ["code", "amount"],
            "artifacts": [canonical_task_1],
        },
        question="Show top-level legacy data",
        session_id="test_sess_legacy_top",
        elapsed_ms=15.0,
    )
    assert top_level_legacy.data == [{"code": "002", "amount": 99.5}]
    assert top_level_legacy.data_schema_version is None
    assert top_level_legacy.data_encoding is None
    assert top_level_legacy.column_types is None


def test_assemble_canonical_zero_row_result_preserves_metadata_and_blocks_fallback():
    """Selected zero-row canonical results must retain metadata and never fall through."""
    from types import SimpleNamespace

    canonical_types = {
        "net_revenue": {"type": "decimal", "precision": 38, "scale": 4}
    }
    unrelated_artifact = QueryArtifact(
        task_id="task_other",
        sql="SELECT 999 AS other_metric",
        data=[{"other_metric": 999}],
        columns=["other_metric"],
        row_count=1,
        execution_time_ms=5.0,
        status="SUCCESS",
    )
    sample_message = SimpleNamespace(
        content='- Dữ liệu mẫu thực tế: [{"stale_sample": 123}]'
    )

    # 1. Top-level canonical zero-row result
    top_empty = assemble_query_response(
        result={
            "status": "COMPLETED",
            "data": [],
            "columns": ["net_revenue"],
            "data_schema_version": 1,
            "data_encoding": "typed-v1",
            "column_types": canonical_types,
            "artifacts": [unrelated_artifact],
            "messages": [sample_message],
        },
        question="Empty top-level canonical result",
        session_id="sess-zero-top",
        elapsed_ms=5.0,
    )
    assert top_empty.data == []
    assert top_empty.columns == ["net_revenue"]
    assert top_empty.data_schema_version == 1
    assert top_empty.data_encoding == "typed-v1"
    assert top_empty.column_types == canonical_types

    # 2. TableArtifact canonical zero-row result
    empty_table = TableArtifact(
        task_id="task_empty",
        title="Empty canonical table",
        columns=["net_revenue"],
        rows=[],
        total_row_count=0,
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types=canonical_types,
    )
    table_empty = assemble_query_response(
        result={
            "status": "COMPLETED",
            "response_package": ResponsePackage(
                session_id="sess-zero-table",
                direct_answer="Không có dữ liệu.",
                artifacts=[empty_table],
                executed_queries=[{"task_id": "task_empty", "sql": "SELECT net_revenue FROM t WHERE 1=0"}],
            ),
            "artifacts": [unrelated_artifact],
            "messages": [sample_message],
        },
        question="Empty TableArtifact",
        session_id="sess-zero-table",
        elapsed_ms=5.0,
    )
    assert table_empty.data == []
    assert table_empty.columns == ["net_revenue"]
    assert table_empty.data_schema_version == 1
    assert table_empty.data_encoding == "typed-v1"
    assert table_empty.column_types == canonical_types

    # 3. QueryArtifact model & dict canonical zero-row results
    empty_art_model = QueryArtifact(
        task_id="task_empty_art",
        sql="SELECT net_revenue FROM t WHERE 1=0",
        data=[],
        columns=["net_revenue"],
        row_count=0,
        execution_time_ms=4.0,
        status="SUCCESS",
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types=canonical_types,
    )
    for empty_art in (empty_art_model, empty_art_model.model_dump()):
        art_empty = assemble_query_response(
            result={
                "status": "COMPLETED",
                "artifacts": [empty_art, unrelated_artifact],
                "messages": [sample_message],
            },
            question="Empty QueryArtifact",
            session_id="sess-zero-art",
            elapsed_ms=5.0,
        )
        assert art_empty.data == []
        assert art_empty.columns == ["net_revenue"]
        assert art_empty.data_schema_version == 1
        assert art_empty.data_encoding == "typed-v1"
        assert art_empty.column_types == canonical_types


def test_assemble_query_response_prepends_assumption_to_direct_answer() -> None:
    """Assumptions disclosure appears in both final_answer and response_package.direct_answer."""
    pkg = ResponsePackage(
        session_id="sess-pkg-assump",
        status="COMPLETED",
        direct_answer="Tổng doanh thu đạt 100 USD.",
        artifacts=[],
    )
    resp = assemble_query_response(
        result={
            "status": "COMPLETED",
            "response_package": pkg,
            "final_answer": "Tổng doanh thu đạt 100 USD.",
            "analysis_context": {
                "schema_version": 1,
                "context_id": "ctx_pkg_assump",
                "context_hash": "f" * 64,
                "original_question": "Doanh thu T1/1995?",
                "assumptions": [
                    {
                        "field": "date_role",
                        "source": "catalog_default",
                        "message": "Áp dụng vai trò ngày mặc định 'order_date' theo catalog.",
                    }
                ],
            },
        },
        question="Doanh thu T1/1995?",
        session_id="sess-pkg-assump",
        elapsed_ms=2.0,
    )

    assert resp.final_answer is not None
    assert resp.final_answer.endswith("Ghi chú: Thời gian được tính theo ngày đặt hàng.")
    assert resp.response_package is not None
    assert str(resp.response_package.get("direct_answer") or "").endswith("Ghi chú: Thời gian được tính theo ngày đặt hàng.")
