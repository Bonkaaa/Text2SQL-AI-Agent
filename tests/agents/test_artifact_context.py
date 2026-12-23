"""Whole-result coverage and size limits for model context."""

import copy
import json
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.agents.analytics.artifact_context import format_artifact_context
from src.agents.analytics.evidence_analyzer import analyze_collected_evidence
from src.agents.analytics.response_synthesizer import ResponseSynthesizer
from src.models.artifacts import (
    AnalysisPlan,
    AnalysisTask,
    ArtifactSpec,
    EvidenceEvaluation,
    QueryArtifact,
    SynthesisDecision,
)


def make_artifact() -> QueryArtifact:
    rows = [
        {"country": f"Country {i}", "revenue": i, "note": "x" * 80} for i in range(100)
    ]
    rows[57]["revenue"] = 99999
    return QueryArtifact(
        task_id="task_1",
        sql="SELECT country, revenue, note FROM result",
        status="SUCCESS",
        columns=["country", "revenue", "note"],
        data=rows,
        row_count=len(rows),
    )


def test_small_result_keeps_every_row_without_mutating_source() -> None:
    artifact = make_artifact()
    artifact.data = artifact.data[:2]
    original = copy.deepcopy(artifact)
    record = json.loads(format_artifact_context([artifact]))["artifacts"][0]
    assert record["rows"] == artifact.data
    assert record["returned_rows"] == record["included_rows"] == 2
    assert not record["truncated"]
    assert artifact == original


def test_uneven_artifacts_are_complete_when_combined_context_fits() -> None:
    large, small = make_artifact(), make_artifact()
    large.data = large.data[:60]
    small.task_id = "task_2"
    small.data = small.data[:1]
    result = json.loads(format_artifact_context([large, small]))
    assert all(not record["truncated"] for record in result["artifacts"])
    assert result["artifacts"][0]["included_rows"] == 60


def test_large_result_includes_extrema_beyond_first_five_rows() -> None:
    artifact = make_artifact()
    original = copy.deepcopy(artifact)
    context = format_artifact_context([artifact], max_chars=1800)
    record = json.loads(context)["artifacts"][0]
    assert len(context) <= 1800
    assert record["numeric_summary"]["revenue"] == {"min": 0, "max": 99999}
    assert any(row["country"] == "Country 57" for row in record["rows"])
    assert record["rows"][0]["country"] == "Country 0"
    assert record["omitted_rows"] == 100 - record["included_rows"]
    assert record["truncated"]
    assert not record["metadata_truncated"]
    assert artifact == original


@pytest.mark.parametrize("limit", [2, 64, 256, 1000, 16000])
def test_oversized_metadata_and_cells_never_break_json_or_budget(limit: int) -> None:
    artifacts = []
    for index in range(3):
        artifact = make_artifact()
        artifact.task_id = f"task_{index}"
        artifact.sql = "SELECT " + "x" * 30000
        artifact.error_message = "Error " + "界" * 30000
        artifact.data[0]["note"] = '"\\\n界' * 10000
        artifacts.append(artifact)
    text = format_artifact_context(artifacts, limit)
    assert len(text) <= limit
    result = json.loads(text)
    if limit == 16000:
        assert len(result["artifacts"]) == 3
        assert all(a["metadata_truncated"] for a in result["artifacts"])
        assert all(
            {"task_id", "sql", "status", "error", "columns", "returned_rows"} <= set(a)
            for a in result["artifacts"]
        )


def test_statistics_ignore_boolean_null_and_nonfinite_numbers() -> None:
    artifact = make_artifact()
    artifact.columns = ["metric", "flag", "note"]
    artifact.data = [
        {"metric": value, "flag": True, "note": "x" * 2000}
        for value in [
            Decimal("2.5"),
            -4,
            None,
            float("nan"),
            float("inf"),
            Decimal("NaN"),
        ]
    ]
    context = format_artifact_context([artifact], 2000)
    record = json.loads(context)["artifacts"][0]
    assert record["numeric_summary"] == {"metric": {"min": -4, "max": "2.5"}}
    assert "NaN" not in record["numeric_summary"]
    # Nonfinite floats in small results must also produce standards-compliant JSON.
    artifact.data = [{"metric": float("nan")}]
    assert json.loads(
        format_artifact_context([artifact]),
        parse_constant=lambda value: pytest.fail(value),
    )


@pytest.mark.asyncio
async def test_both_models_receive_shared_context_and_table_keeps_all_rows() -> None:
    artifact = make_artifact()
    artifact.data[0]["note"] *= 500
    original = copy.deepcopy(artifact.data)
    model = MagicMock()
    model.with_structured_output.return_value.ainvoke = AsyncMock(
        return_value=EvidenceEvaluation(
            has_enough_evidence=True,
            findings_summary="Revenue peak is 99999",
        )
    )
    plan = AnalysisPlan(
        goal="Revenue", tasks=[AnalysisTask(task_id="task_1", description="Revenue")]
    )
    evaluation = await analyze_collected_evidence("Revenue", plan, [artifact], model)
    evidence_context = model.with_structured_output.return_value.ainvoke.call_args.args[
        0
    ][1].content
    model.with_structured_output.return_value.ainvoke.return_value = SynthesisDecision(
        direct_answer="Revenue peak is 99999",
        selected_artifacts=[
            ArtifactSpec(artifact_type="table", target_task_id="task_1")
        ],
    )
    package = await ResponseSynthesizer(model=model).synthesize(
        "Revenue", [artifact], evaluation=evaluation
    )
    synthesis_context = (
        model.with_structured_output.return_value.ainvoke.call_args.args[0][1].content
    )
    shared = format_artifact_context([artifact])
    assert shared in evidence_context and shared in synthesis_context
    assert package.artifacts[0].rows == original
    assert artifact.data == original
