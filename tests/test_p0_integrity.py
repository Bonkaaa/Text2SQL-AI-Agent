import pytest

from src.agents.analytics.response_synthesizer import ResponseSynthesizer
from src.agents.control_pipeline import run_control_pipeline
from src.models.artifacts import QueryArtifact
from src.models.rbac import UserContext, UserRole
from src.utils.db_connector import DuckDBConnector
from src.utils.tpch_seeder import seed_tpch_data


@pytest.fixture(scope="module")
def tpch_conn():
    conn = seed_tpch_data(db_path=":memory:", scale_factor=0.01)
    connector = DuckDBConnector(connection=conn)
    yield connector
    conn.close()


def test_control_pipeline_output_contains_lineage_and_row_count(tpch_conn):
    """Test P0: ControlPipelineOutput must include row_count, tables_used, columns_used."""
    user_context = UserContext(
        user_id="test_user",
        session_id="test_session",
        role=UserRole.ADMIN,
    )
    sql = "SELECT c_custkey, c_name FROM customer LIMIT 5"
    output = run_control_pipeline(
        sql=sql,
        user_context=user_context,
        session_id="test_session",
    )

    assert output["is_valid"] is True
    assert output["status"] == "SUCCESS"
    # These 3 fields MUST be present and correctly populated:
    assert "row_count" in output, "ControlPipelineOutput must contain row_count"
    assert output["row_count"] == 5
    assert "tables_used" in output, "ControlPipelineOutput must contain tables_used"
    assert "customer" in output["tables_used"]
    assert "columns_used" in output, "ControlPipelineOutput must contain columns_used"
    assert "c_custkey" in output["columns_used"]


@pytest.mark.asyncio
async def test_response_synthesizer_handles_empty_data_success():
    """Test P0: Successful query with empty data must return 'no_data', NOT 'error'."""
    artifact = QueryArtifact(
        task_id="task_1",
        sql="SELECT c_custkey FROM customer WHERE c_mktsegment = 'NON_EXISTENT'",
        dialect="duckdb",
        status="SUCCESS",
        data=[],
        columns=["c_custkey"],
        row_count=0,
        execution_time_ms=5.0,
        tables_used=["customer"],
        columns_used=["c_custkey", "c_mktsegment"],
    )

    synthesizer = ResponseSynthesizer()
    pkg = await synthesizer.synthesize(
        question="Khách hàng thuộc phân khúc NON_EXISTENT?",
        artifacts=[artifact],
        session_id="test_empty",
    )

    assert pkg is not None
    # Must NOT report analysis failure when query execution was actually successful
    assert "thất bại" not in pkg.direct_answer.lower()
    assert len(pkg.artifacts) > 0
    first_artifact = pkg.artifacts[0]
    # Variant must be 'no_data', never 'error'
    assert getattr(first_artifact, "variant", "") == "no_data"
