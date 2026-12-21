"""Completeness contracts, with models mocked only at their invocation boundary."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from langchain_core.messages import AIMessage

from src.agents.analytics.evidence_analyzer import analyze_collected_evidence
from src.agents.analytics.graph import build_analytics_graph
from src.agents.analytics.response_synthesizer import ResponseSynthesizer
from src.agents.supervisor import arun_supervisor, run_supervisor
from src.models.analysis import (
    AnalysisContext,
    AnalysisIntentDraft,
    ResolvedMetricRef,
    ResolvedPeriod,
)
from src.models.artifacts import (
    AnalysisPlan,
    AnalysisTask,
    EvidenceEvaluation,
    InputPreflightEvaluation,
    PreflightDecision,
    QueryArtifact,
    ResponsePackage,
    SynthesisDecision,
)
from src.models.rbac import UserContext, UserRole
from src.utils.response_assembler import assemble_query_response
from src.utils.session_context import get_session_analytics, save_session_analytics
from src.utils.session_tracer import SessionTracer


def model_returning(value: object) -> MagicMock:
    model = MagicMock()
    model.with_structured_output.return_value.ainvoke = AsyncMock(return_value=value)
    return model


def successful_artifact(task_id: str = "task_1") -> QueryArtifact:
    return QueryArtifact(
        task_id=task_id,
        sql="SELECT 42 AS revenue",
        status="SUCCESS",
        columns=["revenue"],
        data=[{"revenue": 42}],
        row_count=1,
    )


@pytest.mark.asyncio
async def test_code_overrides_model_stop_reason_and_invalid_output() -> None:
    plan = AnalysisPlan(
        goal="Revenue", tasks=[AnalysisTask(task_id="task_1", description="Revenue")]
    )
    result = await analyze_collected_evidence(
        "Revenue",
        plan,
        [successful_artifact()],
        model_returning(
            EvidenceEvaluation(
                has_enough_evidence=True,
                stop_reason="CONTINUE",
                findings_summary="Enough",
            )
        ),
    )
    assert result.stop_reason == "ENOUGH_EVIDENCE"
    result = await analyze_collected_evidence(
        "Revenue", plan, [successful_artifact()], model_returning({})
    )
    assert result.stop_reason == "EVALUATION_ERROR"
    assert not result.has_enough_evidence


def test_failed_package_maps_to_error_but_pending_approval_has_precedence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from types import SimpleNamespace

    package = ResponsePackage(
        session_id="failed", status="FAILED", direct_answer="Không có kết quả."
    )
    monkeypatch.setattr(
        "src.agents.control_pipeline.pending_store.get_pending_approval",
        lambda *a, **kw: None,
    )
    result = {"status": "COMPLETED", "response_package": package}
    assert assemble_query_response(result, "Revenue", "failed", 0).status == "ERROR"
    monkeypatch.setattr(
        "src.agents.control_pipeline.pending_store.get_pending_approval",
        lambda *a, **kw: SimpleNamespace(estimated_bytes=100, sql="SELECT 1"),
    )
    assert (
        assemble_query_response(result, "Revenue", "failed", 0).status
        == "PENDING_APPROVAL"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid", [None, "duplicate", "empty"])
async def test_invalid_next_task_stops_without_claiming_sufficiency(
    invalid: str | None,
) -> None:
    plan = AnalysisPlan(
        goal="Revenue", tasks=[AnalysisTask(task_id="task_1", description="Revenue")]
    )
    task = (
        None
        if invalid is None
        else AnalysisTask(
            task_id="task_1", description="Revenue" if invalid == "duplicate" else "  "
        )
    )
    result = await analyze_collected_evidence(
        "Revenue",
        plan,
        [successful_artifact()],
        model_returning(
            EvidenceEvaluation(
                has_enough_evidence=False,
                findings_summary="Missing country",
                next_task=task,
            )
        ),
    )
    assert result.stop_reason == "NO_NEXT_TASK"
    assert not result.has_enough_evidence
    assert result.next_task is None
    assert result.missing_information


@pytest.mark.asyncio
async def test_final_budget_slot_executes_once_then_evaluates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plan = AnalysisPlan(
        goal="Revenue by country",
        tasks=[
            AnalysisTask(task_id=f"task_{i}", description=f"Initial {i}")
            for i in (1, 2)
        ],
    )
    evaluator = model_returning(None)
    evaluator.with_structured_output.return_value.ainvoke.side_effect = [
        EvidenceEvaluation(
            has_enough_evidence=False,
            findings_summary="Missing country",
            next_task=AnalysisTask(
                task_id="task_1", description="Country breakdown", status="COMPLETED"
            ),
        ),
        EvidenceEvaluation(
            has_enough_evidence=False,
            findings_summary="Missing supplier",
            missing_information=["Thiếu số liệu nhà cung cấp."],
            next_task=AnalysisTask(task_id="task_4", description="Supplier breakdown"),
        ),
    ]
    monkeypatch.setattr(
        "src.agents.analytics.nodes.generate_analysis_plan",
        AsyncMock(return_value=plan),
    )
    executor = AsyncMock(
        side_effect=[successful_artifact(f"task_{i}") for i in (1, 2, 3)]
    )
    monkeypatch.setattr("src.agents.analytics.nodes.aexecute_analysis_task", executor)
    monkeypatch.setattr(
        "src.agents.analytics.evidence_analyzer.get_chat_model", lambda *a: evaluator
    )
    presentation = model_returning(SynthesisDecision(direct_answer="Doanh thu là 42."))
    monkeypatch.setattr(ResponseSynthesizer, "_get_model", lambda self: presentation)
    result = await build_analytics_graph().ainvoke(
        {
            "question": "Phân tích doanh thu",
            "analysis_mode": "MULTI_STEP",
            "user_context": UserContext(
                user_id="test", session_id="last-slot", role=UserRole.ANALYST
            ),
            "session_id": "last-slot",
            "artifacts": [],
        }
    )
    assert executor.await_count == 3
    assert [call.kwargs["task"].task_id for call in executor.await_args_list] == [
        "task_1",
        "task_2",
        "task_3",
    ]
    assert len(result["plan"].tasks) == 3
    assert evaluator.with_structured_output.return_value.ainvoke.await_count == 2
    assert result["current_evaluation"].stop_reason == "BUDGET_EXHAUSTED"
    assert result["status"] == "PARTIAL"
    assert "Thiếu số liệu nhà cung cấp" in result["response_package"].direct_answer
    assert result["response_package"].artifacts[0].variant == "warning"
    prompt = presentation.with_structured_output.return_value.ainvoke.call_args.args[0]
    assert "BUDGET_EXHAUSTED" in str(prompt)


@pytest.mark.asyncio
@pytest.mark.parametrize("fallback", [False, True])
async def test_partial_package_keeps_warning_and_real_rows(fallback: bool) -> None:
    artifact = successful_artifact()
    model = model_returning(SynthesisDecision(direct_answer="Đã truy vấn."))
    if fallback:
        model.with_structured_output.return_value.ainvoke.side_effect = RuntimeError(
            "offline"
        )
    package = await ResponseSynthesizer(model=model).asynthesize(
        "Revenue",
        [artifact],
        evaluation=EvidenceEvaluation(
            has_enough_evidence=False,
            findings_summary="Missing country",
            stop_reason="EVALUATION_ERROR",
            missing_information=["Thiếu quốc gia."],
        ),
    )
    assert package.status == "PARTIAL"
    assert package.artifacts[0].variant == "warning"
    assert "Thiếu quốc gia" in package.direct_answer
    table = next(a for a in package.artifacts if a.type == "table")
    assert table.rows == artifact.data


@pytest.mark.asyncio
async def test_direct_and_valid_empty_results_need_no_evidence() -> None:
    artifact = successful_artifact()
    artifact.data = []
    artifact.row_count = 0
    model = model_returning(None)
    package = await ResponseSynthesizer(model=model).synthesize("No data", [artifact])
    assert package.status == "COMPLETED"
    assert package.artifacts[0].variant == "no_data"
    model.with_structured_output.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_partial_survives_supervisor_and_next_turn_is_clean(
    asynchronous: bool,
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = f"partial-supervisor-{asynchronous}"
    package = ResponsePackage(
        session_id=session, status="PARTIAL", direct_answer="Thiếu quốc gia."
    )
    agent = MagicMock()

    def invocation(*args: object, **kwargs: object) -> dict:
        save_session_analytics(
            session, {"status": "PARTIAL", "response_package": package.model_dump()}
        )
        return {
            "messages": [AIMessage(content="Supervisor answer")],
            "status": "COMPLETED",
        }

    agent.invoke.side_effect = invocation
    agent.ainvoke = AsyncMock(side_effect=invocation)
    kwargs = {
        "question": "Revenue",
        "session_id": session,
        "agent": agent,
        "bound_context": AnalysisContext(
            context_id="ctx_completeness_test",
            context_hash="a" * 64,
            original_question="Revenue",
            metrics=[ResolvedMetricRef(metric_id="net_revenue", definition_source="catalog")],
            period=ResolvedPeriod(kind="all_available"),
        ),
        "tracer": SessionTracer(session_id=session, base_dir=tmp_path),
    }
    result = (
        await arun_supervisor(**kwargs) if asynchronous else run_supervisor(**kwargs)
    )
    response = assemble_query_response(result, "Revenue", session, 1)
    assert result["status"] == response.status == "PARTIAL"
    assert response.final_answer == "Thiếu quốc gia."
    agent.invoke.side_effect = lambda *a, **kw: {
        "messages": [AIMessage(content="Hello")]
    }
    agent.ainvoke = AsyncMock(return_value={"messages": [AIMessage(content="Hello")]})
    greet_draft = AnalysisIntentDraft(interaction_kind="greeting")
    monkeypatch.setattr(
        "src.agents.supervisor.evaluate_input_preflight",
        lambda **_kw: PreflightDecision(
            decision="ALLOWED",
            is_safe=True,
            evaluation=InputPreflightEvaluation(
                is_safe=True,
                needs_clarification=False,
                interaction_kind="greeting",
                intent_draft=greet_draft,
            ),
            intent_draft=greet_draft,
        ),
    )
    greeting_kwargs = {**kwargs, "question": "Xin chào", "bound_context": None}
    result = (
        await arun_supervisor(**greeting_kwargs)
        if asynchronous
        else run_supervisor(**greeting_kwargs)
    )
    assert result["status"] == "COMPLETED"
    assert result["response_package"] is None
    assert get_session_analytics(session) is None


@pytest.mark.asyncio
async def test_partial_survives_api_and_persisted_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from httpx import ASGITransport, AsyncClient
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from src.api.dependencies import get_current_user_context
    from src.api.main import app
    from src.database.models import Base, User

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    monkeypatch.setattr("src.database.session._async_engine", engine)
    monkeypatch.setattr(
        "src.database.session._async_session_factory",
        async_sessionmaker(engine, expire_on_commit=False),
    )
    monkeypatch.setattr(
        "src.agents.control_pipeline.pending_store.get_pending_approval",
        lambda *a, **kw: None,
    )
    context = UserContext(
        user_id="partial-test", session_id="partial-api", role=UserRole.ANALYST
    )
    async with async_sessionmaker(engine)() as db:
        db.add(
            User(
                id=context.user_id,
                email="partial@example.com",
                full_name="Partial Test",
                hashed_password="unused",
            )
        )
        await db.commit()
    package = ResponsePackage(
            session_id=context.session_id,
            status="PARTIAL",
            response_type="insufficient_data",
            direct_answer="Thiếu quốc gia.",
    )
    monkeypatch.setattr(
        "src.api.routes.query.arun_supervisor",
        AsyncMock(
            return_value={
                "status": "PARTIAL",
                    "response_type": "insufficient_data",
                "response_package": package,
            }
        ),
    )
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_current_user_context] = lambda: context
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            from uuid import uuid4

            created = await client.post("/api/v1/conversations", json={})
            session_id = created.json()["id"]
            response = await client.post(
                "/api/v1/query/ask",
                json={
                    "question": "Revenue",
                    "session_id": session_id,
                    "turn_id": str(uuid4()),
                },
            )
            assert response.status_code == 200
            assert response.json()["status"] == "PARTIAL"
            history = await client.get(f"/api/v1/conversations/{session_id}")
            assert history.status_code == 200
            saved = history.json()["messages"][-1]
            assert saved["status"] == saved["metadata_json"]["status"] == "PARTIAL"
            assert saved["metadata_json"]["response_package"]["status"] == "PARTIAL"
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)
        await engine.dispose()
