"""Gate 3 unit and real-DuckDB integration tests for shared execution budgets."""

from __future__ import annotations

import asyncio
import json
import threading
import time
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.agents.analytics import nodes as analytics_nodes
from src.agents.analytics import task_executor
from src.agents.analytics.query_budget import (
    HARD_MAX_ACTIVE_SECONDS,
    HARD_MAX_RETRIES_PER_TASK,
    HARD_MAX_SQL_DISPATCHES,
    HARD_MAX_TASKS,
    BudgetClock,
    BudgetExhaustedError,
    aexecute_budgeted_verification_query,
    arun_with_budget_deadline,
    bind_budget_clock,
    can_run_explain_probe,
    close_query_budget,
    commit_sql_dispatch,
    create_query_budget,
    current_elapsed_active_seconds,
    dispatched_sql_count,
    execute_budgeted_verification_query,
    mark_attempt_waiting_approval,
    occupied_sql_slots,
    pause_for_approval,
    record_explain_probe,
    remaining_active_seconds,
    reserve_sql_attempt,
    reserve_task,
    reset_budget_clock,
    resume_from_approval,
)
from src.agents.analytics.semantic_validator import SemanticValidationResult
from src.agents.control_pipeline import (
    build_control_pipeline_graph,
    run_control_pipeline,
)
from src.config import get_settings
from src.models.analysis import (
    AnalysisContext,
    AnalysisQueryBudget,
    ResolvedMetricRef,
    ResolvedPeriod,
)
from src.models.artifacts import AnalysisPlan, AnalysisTask, QueryArtifact
from src.models.rbac import UserContext, UserRole
from src.models.state import SQLGenerationResult
from src.utils import db_connector
from src.utils.db_connector import DuckDBConnector, reconnect_duckdb_connector
from src.utils.response_assembler import assemble_query_response
from src.utils.tpch_seeder import seed_tpch_data


def _analyst_ctx(session_id: str = "sess_g3", turn_id: str = "turn_g3") -> UserContext:
    return UserContext(
        user_id="user_g3",
        session_id=session_id,
        turn_id=turn_id,
        role=UserRole.ANALYST,
    )


def _setup_temp_warehouse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, scale_factor: float = 0.01
) -> DuckDBConnector:
    db_path = tmp_path / "tpch_g3.duckdb"
    seeded = seed_tpch_data(db_path=str(db_path), scale_factor=scale_factor)
    seeded.close()
    connector = DuckDBConnector(db_path=str(db_path), read_only=True)
    settings = get_settings()
    monkeypatch.setattr(settings, "duckdb_path", str(db_path))
    monkeypatch.setattr(db_connector, "_default_duckdb_connector", connector)
    monkeypatch.setattr(
        "src.agents.control_pipeline.nodes.get_duckdb_connector",
        lambda: db_connector.get_duckdb_connector(),
    )
    monkeypatch.setattr(db_connector, "_last_reconnect_at", 0.0)
    monkeypatch.setattr(db_connector, "_last_reconnect_result", None)
    return connector


def test_fake_clock_hitl_wait_excluded_and_restart_never_resets_120s():
    mono = [10.0]
    wall = [1000.0]
    proc = ["proc_1"]
    clock = BudgetClock(
        monotonic=lambda: mono[0],
        wall_time=lambda: wall[0],
        process_id=lambda: proc[0],
    )
    ctok = bind_budget_clock(clock)
    try:
        budget = create_query_budget(
            session_id="sess_clock",
            turn_id="turn_clock",
            owner_user_id="user_g3",
            execution_scope="chat_turn",
            clock=clock,
        )
        assert (budget.max_tasks, budget.max_sql_dispatches, budget.max_active_seconds, budget.max_retries_per_task) == (
            HARD_MAX_TASKS,
            HARD_MAX_SQL_DISPATCHES,
            HARD_MAX_ACTIVE_SECONDS,
            HARD_MAX_RETRIES_PER_TASK,
        )

        # Spend 12s active, then reserve HITL slot without incrementing dispatched counter.
        mono[0] = 22.0
        att, deny = reserve_sql_attempt(
            budget, plan_id="p1", task_id="t1", kind="primary", sql="SELECT 1", clock=clock
        )
        assert att is not None and deny is None
        assert occupied_sql_slots(budget) == 1
        assert dispatched_sql_count(budget) == 0

        assert mark_attempt_waiting_approval(
            budget, att.attempt_id, approval_id="app_1", sanitized_sql="SELECT 1"
        )
        pause_for_approval(budget, approval_id="app_1", approved_sql="SELECT 1", clock=clock)

        # Pending sits for 180s (>120s active cap!) across process restart.
        wall[0] = 1180.0
        proc[0] = "proc_2"
        mono[0] = 5.0  # fresh process monotonic clock!

        ok, reason, _ = resume_from_approval(budget, clock=clock)
        assert ok is True and reason is None
        assert pytest.approx(budget.waiting_approval_seconds, abs=1e-6) == 180.0
        assert pytest.approx(current_elapsed_active_seconds(budget, clock=clock), abs=1e-6) == 12.0
        assert pytest.approx(remaining_active_seconds(budget, clock=clock), abs=1e-6) == 108.0
        assert dispatched_sql_count(budget) == 0

        ok_disp, disp_err = commit_sql_dispatch(
            budget, att.attempt_id, sanitized_sql="SELECT 1", approval_id="app_1", clock=clock
        )
        assert ok_disp is True and disp_err is None
        assert dispatched_sql_count(budget) == 1

        # Simulated crash leaving active monotonic segment open from proc_2 -> proc_3 fails closed.
        proc[0] = "proc_3"
        mono[0] = 1.0
        assert remaining_active_seconds(budget, clock=clock) == 0.0
        assert budget.terminal_reason == "recovery_budget_unavailable"

        # Cannot resume an unpaused/corrupt or crashed budget after restart.
        unpaused = create_query_budget(session_id="sess_unpaused", clock=clock)
        ok_unp, r_unp, _ = resume_from_approval(unpaused, clock=clock)
        assert ok_unp is False
        assert r_unp == "recovery_budget_unavailable"
    finally:
        reset_budget_clock(ctok)


def test_shared_sql_cap_blocks_sixth_sql_and_supports_g4_verification_stub(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    connector = _setup_temp_warehouse(tmp_path, monkeypatch)
    executed_sqls: list[str] = []
    orig_exec = DuckDBConnector.execute_query

    def spy_execute(self: DuckDBConnector, sql: str, timeout_seconds: int = 30):
        executed_sqls.append(sql)
        return orig_exec(self, sql, timeout_seconds=timeout_seconds)

    monkeypatch.setattr(DuckDBConnector, "execute_query", spy_execute)

    ctx = _analyst_ctx()
    budget = create_query_budget(
        session_id=ctx.session_id,
        turn_id=ctx.turn_id,
        owner_user_id=ctx.user_id,
        execution_scope="chat_turn",
        role=UserRole.ANALYST.value,
    )
    graph = build_control_pipeline_graph(db_connector=connector)

    # EXPLAIN probe is tracked separately and must not consume a data SQL dispatch slot.
    ok_exp, _ = can_run_explain_probe(budget)
    assert ok_exp is True
    record_explain_probe(
        budget,
        task_id="task_1",
        attempt_id=None,
        sql="SELECT COUNT(*) FROM region",
        status="completed",
        estimated_bytes=128,
        estimated_rows=5,
        estimate_source="duckdb_explain",
        duration_ms=1.2,
    )
    assert dispatched_sql_count(budget) == 0

    # Primary (1) + retry (2) + probe (3) inside pipeline
    for idx, kind in enumerate(("primary", "retry", "probe"), start=1):
        sql = f"SELECT r_regionkey, r_name FROM region LIMIT {idx}"
        att, _ = reserve_sql_attempt(
            budget, plan_id="plan_1", task_id="task_1", kind=kind, sql=sql
        )
        assert att is not None
        out = run_control_pipeline(
            graph=graph,
            sql=sql,
            user_context=ctx,
            session_id=ctx.session_id,
            defer_hitl=True,
            skip_diagnostics=True,
            query_budget=budget,
            attempt_id=att.attempt_id,
            analysis_plan_id="plan_1",
            analysis_task_id="task_1",
        )
        assert out["status"] == "SUCCESS"

    # G4 verification caller uses slots 4 and 5; slot 6 must be blocked before warehouse.
    g4_first = execute_budgeted_verification_query(
        budget,
        sql="SELECT COUNT(*) AS cnt FROM nation",
        user_context=ctx,
        task_id="task_1",
        plan_id="plan_1",
        kind="verification",
        control_graph=graph,
    )
    g4_second = asyncio.run(
        aexecute_budgeted_verification_query(
            budget,
            sql="SELECT COUNT(*) AS cnt FROM region",
            user_context=ctx,
            task_id="task_1",
            plan_id="plan_1",
            kind="verification",
            control_graph=graph,
        )
    )
    g4_sixth = execute_budgeted_verification_query(
        budget,
        sql="SELECT COUNT(*) AS cnt FROM supplier",
        user_context=ctx,
        task_id="task_1",
        plan_id="plan_1",
        kind="verification",
        control_graph=graph,
    )
    assert g4_first["status"] == "SUCCESS"
    assert g4_second["status"] == "SUCCESS"
    assert g4_sixth["status"] == "BLOCKED_COST"
    assert g4_sixth["budget_terminal_reason"] == "sql_budget_exhausted"
    assert dispatched_sql_count(budget) == 5
    assert len(executed_sqls) == 5


@pytest.mark.asyncio
async def test_pre_dispatch_parse_failures_exhaust_retries_with_zero_dispatches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _setup_temp_warehouse(tmp_path, monkeypatch)
    gen_calls = 0

    async def always_invalid_ast(**_kwargs) -> SQLGenerationResult:
        nonlocal gen_calls
        gen_calls += 1
        # Syntax parse error caught before dispatch consumes retry cap without warehouse dispatch.
        return SQLGenerationResult(
            sql="SELEC r_name FROM region", dialect="duckdb", explanation="bad syntax"
        )

    def fake_schema(*_args, **_kwargs):
        return SimpleNamespace(
            context_markdown="CREATE TABLE region (r_regionkey INT, r_name TEXT);",
            tables_found=["region"],
            retrieval_mode="test",
        )

    monkeypatch.setattr(task_executor, "retrieve_schema_context", fake_schema)
    monkeypatch.setattr(task_executor, "agenerate_sql_direct", always_invalid_ast)
    monkeypatch.setattr(task_executor, "agenerate_sql", always_invalid_ast)

    ctx = _analyst_ctx("sess_predispatch", "turn_predispatch")
    budget = create_query_budget(
        session_id=ctx.session_id,
        turn_id=ctx.turn_id,
        owner_user_id=ctx.user_id,
        execution_scope="chat_turn",
        role=UserRole.ANALYST.value,
    )
    task = AnalysisTask(task_id="task_parse", description="Doanh thu năm 1995")
    artifact = await task_executor.aexecute_analysis_task(
        task=task,
        user_context=ctx,
        mode="DIRECT",
        query_budget=budget,
    )

    # Initial attempt + 3 retries = 4 generations, 0 SQL dispatches, 4th retry blocked!
    assert gen_calls == 4
    assert budget.task_retry_counts["task_parse"] == HARD_MAX_RETRIES_PER_TASK
    assert dispatched_sql_count(budget) == 0
    assert artifact.status != "SUCCESS"


@pytest.mark.asyncio
async def test_rbac_and_safety_policy_violations_halt_without_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _setup_temp_warehouse(tmp_path, monkeypatch)
    gen_calls = 0

    async def pii_query(**_kwargs) -> SQLGenerationResult:
        nonlocal gen_calls
        gen_calls += 1
        return SQLGenerationResult(
            sql="SELECT c_phone FROM customer LIMIT 5",
            dialect="duckdb",
            explanation="PII access",
        )

    def fake_schema(*_args, **_kwargs):
        return SimpleNamespace(
            context_markdown="CREATE TABLE customer (c_custkey INT, c_phone TEXT);",
            tables_found=["customer"],
            retrieval_mode="test",
        )

    monkeypatch.setattr(task_executor, "retrieve_schema_context", fake_schema)
    monkeypatch.setattr(task_executor, "agenerate_sql_direct", pii_query)

    ctx = _analyst_ctx("sess_rbac_halt", "turn_rbac_halt")
    budget = create_query_budget(
        session_id=ctx.session_id,
        turn_id=ctx.turn_id,
        owner_user_id=ctx.user_id,
        execution_scope="chat_turn",
        role=UserRole.ANALYST.value,
    )
    task = AnalysisTask(task_id="task_pii", description="Số điện thoại khách hàng")
    artifact = await task_executor.aexecute_analysis_task(
        task=task,
        user_context=ctx,
        mode="DIRECT",
        query_budget=budget,
    )

    assert gen_calls == 1
    assert budget.task_retry_counts.get("task_pii", 0) == 0
    assert dispatched_sql_count(budget) == 0
    assert artifact.status == "BLOCKED_RBAC"

    # Multi-statement injection attempt also halts immediately with 0 retries.
    inj_calls = 0

    async def multi_stmt_query(**_kwargs) -> SQLGenerationResult:
        nonlocal inj_calls
        inj_calls += 1
        return SQLGenerationResult(
            sql="SELECT 1; DROP TABLE region",
            dialect="duckdb",
            explanation="multi-stmt",
        )

    monkeypatch.setattr(task_executor, "agenerate_sql_direct", multi_stmt_query)
    inj_budget = create_query_budget(
        session_id="sess_inj_halt",
        turn_id="turn_inj_halt",
        owner_user_id=ctx.user_id,
        execution_scope="chat_turn",
        role=UserRole.ANALYST.value,
    )
    inj_art = await task_executor.aexecute_analysis_task(
        task=AnalysisTask(task_id="task_inj", description="Multi statement check"),
        user_context=UserContext(
            user_id=ctx.user_id,
            session_id="sess_inj_halt",
            turn_id="turn_inj_halt",
            role=UserRole.ANALYST,
        ),
        mode="DIRECT",
        query_budget=inj_budget,
    )
    assert inj_calls == 1
    assert inj_budget.task_retry_counts.get("task_inj", 0) == 0
    assert dispatched_sql_count(inj_budget) == 0
    assert inj_budget.stopped_reason == "safety_policy_blocked"
    assert inj_art.status in {"BLOCKED_AST", "DB_ERROR"}


@pytest.mark.asyncio
async def test_fourth_task_blocked_and_partial_preserved_without_verified_label(
    monkeypatch: pytest.MonkeyPatch,
):
    ctx = _analyst_ctx("sess_4tasks", "turn_4tasks")
    budget = create_query_budget(
        session_id=ctx.session_id,
        turn_id=ctx.turn_id,
        owner_user_id=ctx.user_id,
        execution_scope="chat_turn",
    )
    executed_tasks: list[str] = []

    async def fake_exec_task(
        *,
        task: AnalysisTask,
        user_context: UserContext,
        query_budget: AnalysisQueryBudget | None = None,
        **_kwargs,
    ) -> QueryArtifact:
        ok, stop = reserve_task(query_budget, task.task_id)
        assert ok is True and stop is None
        executed_tasks.append(task.task_id)
        return QueryArtifact(
            task_id=task.task_id,
            sql="SELECT r_name FROM region LIMIT 5",
            status="SUCCESS",
            columns=["r_name"],
            data=[{"r_name": "AFRICA"}],
            row_count=1,
            tables_used=["region"],
            columns_used=["r_name"],
        )

    monkeypatch.setattr(analytics_nodes, "aexecute_analysis_task", fake_exec_task)

    plan = AnalysisPlan(
        goal="Phân tích 4 nhiệm vụ",
        max_tasks=4,
        tasks=[
            AnalysisTask(task_id=f"task_{i}", description=f"Nhiệm vụ {i}")
            for i in range(1, 5)
        ],
    )
    out = await analytics_nodes.executor_node(
        {
            "question": "Phân tích đa bước",
            "plan": plan,
            "artifacts": [],
            "user_context": ctx,
            "session_id": ctx.session_id,
            "analysis_mode": "MULTI_STEP",
            "query_budget": budget,
        }
    )

    assert executed_tasks == ["task_1", "task_2", "task_3"]
    assert plan.tasks[3].status == "SKIPPED"
    assert out["budget_terminal_reason"] == "task_budget_exhausted"
    assert len(out["artifacts"]) == 3

    close_query_budget(budget, terminal_reason="task_budget_exhausted")
    resp = assemble_query_response(
        result={
            "status": "PARTIAL",
            "plan": plan,
            "artifacts": out["artifacts"],
            "query_budget": budget,
            "budget_terminal_reason": "task_budget_exhausted",
            "final_answer": "Đã giữ lại 3/4 phần kết quả hợp lệ.",
        },
        question="Phân tích đa bước",
        session_id=ctx.session_id,
        elapsed_ms=25.0,
        user_context=ctx,
    )
    assert resp.status == "PARTIAL"
    assert resp.is_partial is True
    assert resp.metadata["budget_terminal_reason"] == "task_budget_exhausted"
    assert "verified" not in json.dumps(resp.model_dump(mode="json")).lower()


@pytest.mark.asyncio
async def test_tight_deadline_cancels_slow_worker_and_discards_late_callback():
    mono = [0.0]
    clock = BudgetClock(monotonic=lambda: mono[0], wall_time=lambda: 100.0, process_id=lambda: "p")
    ctok = bind_budget_clock(clock)
    try:
        budget = create_query_budget(session_id="sess_late", clock=clock)
        # Only ~40ms real wall timeout for asyncio.wait_for, while active budget remaining tracks mono.
        budget.max_active_seconds = 0.04
        dispatched_after_deadline = False

        def slow_provider_call() -> str:
            time.sleep(0.20)
            nonlocal dispatched_after_deadline
            dispatched_after_deadline = True
            return "SELECT 1"

        with pytest.raises(BudgetExhaustedError) as exc_info:
            await arun_with_budget_deadline(
                budget,
                stage="slow_llm_backoff",
                sync_fn=slow_provider_call,
                is_remote_provider=True,
                clock=clock,
            )
        assert exc_info.value.reason == "active_time_exhausted"
        assert dispatched_after_deadline is False
        assert budget.is_terminal is True
        assert any(
            ev.client_state == "stopped_waiting"
            and ev.remote_compute_state == "remote_cancellation_unknown"
            for ev in budget.cancellation_events
        )

        # Wait for the slow worker to finish and ensure it discards its late result cleanly.
        await asyncio.sleep(0.25)
        assert budget.late_results_discarded >= 1
        assert budget.terminal_reason == "active_time_exhausted"
        assert dispatched_sql_count(budget) == 0
    finally:
        reset_budget_clock(ctok)


def test_real_duckdb_worker_timeout_interrupt_and_quarantine_and_reconnect(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    connector = _setup_temp_warehouse(tmp_path, monkeypatch)

    # Part A: Real slow DuckDB query is interrupted cleanly inside cleanup grace -> NOT quarantined.
    heavy_sql = (
        "SELECT SUM(a.range + b.range) AS total "
        "FROM range(30000000) a CROSS JOIN range(8) b"
    )
    deadline_tok = db_connector.set_warehouse_call_deadlines(cleanup_grace_seconds=3.0)
    try:
        res = connector.execute_query(heavy_sql, timeout_seconds=0.05)
    finally:
        db_connector.reset_warehouse_call_deadlines(deadline_tok)
    assert res.success is False
    assert res.timed_out is True
    assert res.worker_state == "stopped"
    assert res.connector_quarantined is False
    assert connector.is_quarantined is False

    # Part B: Real worker thread refuses to finish past cleanup_grace -> connector quarantined!
    release_stuck_worker = threading.Event()
    orig_conn = connector._conn

    class _StuckCursor:
        def __init__(self, inner) -> None:
            self._inner = inner

        def __getattr__(self, name: str):
            return getattr(self._inner, name)

        def execute(self, sql: str):
            release_stuck_worker.wait(timeout=2.5)
            return self._inner.execute(sql)

        def interrupt(self) -> None:
            # Simulates native driver ignoring interrupt briefly past grace.
            return None

        def close(self) -> None:
            self._inner.close()

    class _StuckConnProxy:
        def __init__(self, inner) -> None:
            self._inner = inner

        def __getattr__(self, name: str):
            return getattr(self._inner, name)

        def cursor(self):
            return _StuckCursor(self._inner.cursor())

        def interrupt(self) -> None:
            return None

    monkeypatch.setattr(connector, "_conn", _StuckConnProxy(orig_conn))
    deadline_tok2 = db_connector.set_warehouse_call_deadlines(cleanup_grace_seconds=0.05)
    try:
        q_res = connector.execute_query("SELECT 1 AS ok", timeout_seconds=0.05)
    finally:
        db_connector.reset_warehouse_call_deadlines(deadline_tok2)

    assert q_res.success is False
    assert q_res.timed_out is True
    assert q_res.worker_state == "cleanup_incomplete"
    assert q_res.connector_quarantined is True
    assert connector.is_quarantined is True

    # Any other session/caller touching the quarantined connector is fail-closed blocked.
    other_session_out = run_control_pipeline(
        sql="SELECT COUNT(*) FROM region",
        user_context=_analyst_ctx("other_session_quarantined", "other_turn"),
        session_id="other_session_quarantined",
        defer_hitl=True,
        skip_diagnostics=True,
    )
    assert other_session_out["status"] == "DB_ERROR"
    assert other_session_out["connector_quarantined"] is True
    assert other_session_out["error_type"] in {
        "CONNECTOR_QUARANTINED",
        "DB_UNHEALTHY_OR_UNINITIALIZED",
    }

    # Release stuck worker and reconnect safely -> fresh healthy connector!
    release_stuck_worker.set()
    time.sleep(0.05)
    assert reconnect_duckdb_connector() is True
    new_conn = db_connector.get_duckdb_connector()
    try:
        assert new_conn is not connector
        assert new_conn.is_quarantined is False
        assert db_connector.check_duckdb_connection() is True
    finally:
        new_conn.close()


def test_g2_context_g3_reservation_g4_stub_to_partial_reload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    connector = _setup_temp_warehouse(tmp_path, monkeypatch)
    g2_ctx = AnalysisContext(
        context_id="ctx_chain",
        context_hash="hash_chain_g2",
        original_question="Doanh thu thuần năm 1995 theo vùng",
        metrics=[ResolvedMetricRef(metric_id="net_revenue", definition_source="catalog")],
        period=ResolvedPeriod(
            kind="range",
            start=date(1995, 1, 1),
            end_exclusive=date(1996, 1, 1),
            grain="year",
        ),
        business_reference_date=date(1996, 1, 1),
    )
    budget = create_query_budget(
        session_id="sess_chain",
        turn_id="turn_chain",
        owner_user_id="user_g3",
        execution_scope="chat_turn",
        role=UserRole.ANALYST.value,
    )
    budget.binding.context_hash = g2_ctx.context_hash

    ctx = _analyst_ctx("sess_chain", "turn_chain")
    graph = build_control_pipeline_graph(db_connector=connector)

    # Run 2 tasks inside G3 + 3 verification queries from G4 stub = 5 dispatches; 6th blocked.
    artifacts: list[QueryArtifact] = []
    for idx in (1, 2):
        ok_t, _ = reserve_task(budget, f"task_{idx}")
        assert ok_t is True
        sql = f"SELECT r_name FROM region LIMIT {idx}"
        att, _ = reserve_sql_attempt(
            budget, plan_id="p_chain", task_id=f"task_{idx}", kind="primary", sql=sql
        )
        assert att is not None
        out = run_control_pipeline(
            graph=graph,
            sql=sql,
            user_context=ctx,
            session_id="sess_chain",
            defer_hitl=True,
            skip_diagnostics=True,
            query_budget=budget,
            attempt_id=att.attempt_id,
            analysis_plan_id="p_chain",
            analysis_task_id=f"task_{idx}",
        )
        assert out["status"] == "SUCCESS"
        artifacts.append(
            QueryArtifact(
                task_id=f"task_{idx}",
                attempt_id=att.attempt_id,
                sql=sql,
                status="SUCCESS",
                columns=out["columns"] or [],
                data=out["data"] or [],
                row_count=out["row_count"],
            )
        )

    for v_idx in (1, 2, 3, 4):
        v_res = execute_budgeted_verification_query(
            budget,
            sql=f"SELECT COUNT(*) FROM region WHERE r_regionkey >= {v_idx - 1}",
            user_context=ctx,
            task_id="task_2",
            plan_id="p_chain",
            kind="verification",
            control_graph=graph,
        )
        if v_idx <= 3:
            assert v_res["status"] == "SUCCESS"
        else:
            assert v_res["status"] == "BLOCKED_COST"
            assert v_res["budget_terminal_reason"] == "sql_budget_exhausted"

    close_query_budget(budget, terminal_reason="sql_budget_exhausted")
    response = assemble_query_response(
        result={
            "status": "PARTIAL",
            "analysis_context": g2_ctx,
            "artifacts": artifacts,
            "query_budget": budget,
            "budget_terminal_reason": "sql_budget_exhausted",
            "final_answer": "Giữ 2 kết quả chính; xác minh thứ 4 dừng do chạm trần 5 SQL.",
        },
        question=g2_ctx.original_question,
        session_id="sess_chain",
        elapsed_ms=55.0,
        user_context=ctx,
    )
    reloaded = type(response).model_validate_json(response.model_dump_json())
    assert reloaded.status == "PARTIAL"
    assert reloaded.is_partial is True
    assert reloaded.metadata["context_hash"] == g2_ctx.context_hash
    assert reloaded.metadata["query_count"] == 5
    assert reloaded.metadata["budget_terminal_reason"] == "sql_budget_exhausted"
    assert reloaded.metadata["query_budget"]["counters"]["sql_dispatched_count"] == 5
    assert reloaded.metadata["query_budget"]["binding"]["context_hash"] == g2_ctx.context_hash
    rebuilt_budget = AnalysisQueryBudget.model_validate(budget.model_dump(mode="json"))
    assert rebuilt_budget.sql_dispatched_count == 5


@pytest.mark.asyncio
async def test_supervisor_budget_middleware_hooks_sync_and_async():
    from src.agents.analytics.query_budget import (
        bind_query_budget,
        cancel_execution,
        reset_query_budget,
    )
    from src.agents.supervisor import (
        stop_when_budget_exhausted_async,
        stop_when_budget_exhausted_sync,
    )

    budget = create_query_budget(session_id="sess_mw", execution_scope="chat_turn")
    btok = bind_query_budget(budget)
    try:
        assert stop_when_budget_exhausted_sync.before_model({}, None) is None  # type: ignore[arg-type]
        assert await stop_when_budget_exhausted_async.abefore_model({}, None) is None  # type: ignore[arg-type]
        cancel_execution(budget, "active_time_exhausted", "done")
        sync_jump = stop_when_budget_exhausted_sync.before_model({}, None)  # type: ignore[arg-type]
        async_jump = await stop_when_budget_exhausted_async.abefore_model({}, None)  # type: ignore[arg-type]
        assert sync_jump is not None and sync_jump["jump_to"] == "end"
        assert async_jump is not None and async_jump["jump_to"] == "end"
    finally:
        reset_query_budget(btok)


@pytest.mark.asyncio
async def test_task_executor_preserves_quarantine_without_false_timeout(
    monkeypatch,
):
    from src.agents.analytics.query_budget import (
        bind_query_budget,
        reset_query_budget,
    )

    class _SlowNonInterruptibleCursor:
        def __init__(self) -> None:
            self.description = [("val",)]

        def execute(self, sql: str):
            time.sleep(0.25)
            return self

        def fetchall(self):
            return [(1,)]

        def interrupt(self):
            # Simulate a DuckDB call that refuses to interrupt within grace.
            pass

        def close(self):
            pass

    class _FakeSlowConn:
        def cursor(self):
            return _SlowNonInterruptibleCursor()

        def close(self):
            pass

    conn = seed_tpch_data(":memory:", scale_factor=0.01)
    connector = DuckDBConnector(connection=conn)
    monkeypatch.setattr(
        connector,
        "estimate_query_cost",
        lambda sql, max_budget_bytes=1024: db_connector.CostEstimateResult(
            estimated_bytes=128,
            estimated_rows=1,
            is_within_budget=True,
            max_budget_bytes=max_budget_bytes,
            estimate_unit="bytes",
            estimate_source="explain_test",
            explain_latency_ms=1.0,
            explanation="test",
        ),
    )
    monkeypatch.setattr(connector, "_conn", _FakeSlowConn())

    def _quarantine_bounded(
        sql: str,
        *,
        timeout_seconds: float,
        cleanup_grace_seconds: float,
        fetch_description: bool,
    ):
        return DuckDBConnector._run_cursor_bounded(
            connector,
            sql,
            timeout_seconds=0.03,
            cleanup_grace_seconds=0.02,
            fetch_description=fetch_description,
        )

    monkeypatch.setattr(connector, "_run_cursor_bounded", _quarantine_bounded)
    graph = build_control_pipeline_graph(db_connector=connector)
    monkeypatch.setattr(
        "src.agents.control_pipeline.get_control_pipeline_graph_singleton",
        lambda: graph,
    )
    monkeypatch.setattr(
        task_executor,
        "get_control_pipeline_graph_singleton",
        lambda: graph,
    )
    async def _slow_sql(**_kwargs) -> SQLGenerationResult:
        return SQLGenerationResult(
            sql="SELECT 1 AS val",
            dialect="duckdb",
            explanation="test query",
        )

    monkeypatch.setattr(task_executor, "agenerate_sql_direct", _slow_sql)
    monkeypatch.setattr(task_executor, "agenerate_sql", _slow_sql)
    monkeypatch.setattr(
        task_executor,
        "retrieve_schema_context",
        lambda *_a, **_kw: SimpleNamespace(
            context_markdown="CREATE TABLE orders (o_orderkey INT);",
            tables_found=["orders"],
            retrieval_mode="test",
        ),
    )
    monkeypatch.setattr(
        "src.agents.analytics.semantic_validator.validate_execution_semantics",
        lambda **kwargs: SemanticValidationResult(
            is_valid=True,
            error_type=None,
            actionable_feedback="",
        ),
    )

    budget = create_query_budget(session_id="sess_quar_exec", execution_scope="chat_turn")
    btok = bind_query_budget(budget)
    user = _analyst_ctx(session_id="sess_quar_exec", turn_id="turn_quar_exec")
    task = AnalysisTask(task_id="t1", plan_id="p1", description="Slow query test")
    try:
        artifact = await task_executor.aexecute_analysis_task(task, user, mode="DIRECT")
    finally:
        reset_query_budget(btok)
        conn.close()

    assert artifact.status == "DB_ERROR"
    assert connector.is_quarantined is True
    assert budget.terminal_reason == "cleanup_incomplete"
    assert budget.late_results_discarded == 0
    assert artifact.error_message is not None


def test_execute_node_preserves_quarantine_from_semantic_probe(monkeypatch):
    from src.agents.control_pipeline.nodes import execute_node

    conn = seed_tpch_data(":memory:", scale_factor=0.01)
    connector = DuckDBConnector(connection=conn)
    orig_exec = connector.execute_query

    def _exec_with_probe_quarantine(sql: str, timeout_seconds: int = 30):
        if "SELECT 1 AS probe" in sql:
            connector._mark_quarantined("probe_cleanup_incomplete")
            return db_connector.QueryResult(
                success=False,
                error_message="Connector quarantined during probe.",
                execution_time_ms=25.0,
                timed_out=True,
                worker_state="cleanup_incomplete",
                connector_quarantined=True,
            )
        return orig_exec(sql, timeout_seconds=timeout_seconds)

    monkeypatch.setattr(connector, "execute_query", _exec_with_probe_quarantine)
    monkeypatch.setattr(
        "src.agents.control_pipeline.nodes.get_duckdb_connector",
        lambda: connector,
    )

    def _fake_validate(*, probe_executor=None, **kwargs):
        assert probe_executor is not None
        probe_executor("SELECT 1 AS probe")
        return SemanticValidationResult(
            is_valid=False,
            error_type="SEMANTIC_EMPTY",
            actionable_feedback="Should not mask quarantine.",
        )

    monkeypatch.setattr(
        "src.agents.analytics.semantic_validator.validate_execution_semantics",
        _fake_validate,
    )

    budget = create_query_budget(session_id="sess_probe_q", execution_scope="chat_turn")
    user = _analyst_ctx(session_id="sess_probe_q")
    att, _ = reserve_sql_attempt(
        budget,
        plan_id="p1",
        task_id="t1",
        kind="primary",
        sql="SELECT 1 AS ok",
    )
    assert att is not None
    state = {
        "sql": "SELECT 1 AS ok",
        "question": "Check",
        "user_context": user,
        "session_id": "sess_probe_q",
        "query_budget": budget,
        "attempt_id": att.attempt_id,
        "analysis_plan_id": "p1",
        "analysis_task_id": "t1",
        "estimated_bytes": 16,
        "estimated_rows": 1,
        "tables_used": ["orders"],
        "columns_used": ["o_orderkey"],
    }
    try:
        out = execute_node(state, db_connector=connector)
    finally:
        conn.close()

    assert out["status"] == "DB_ERROR"
    assert out["error_type"] == "CLEANUP_INCOMPLETE_QUARANTINED"
    assert out["connector_quarantined"] is True
    assert out["budget_terminal_reason"] == "cleanup_incomplete"
    assert budget.terminal_reason == "cleanup_incomplete"


def test_self_correction_and_runnable_enforce_standalone_budget(monkeypatch):
    from src.agents.analytics.query_budget import get_active_query_budget
    from src.agents.control_pipeline import create_control_pipeline_runnable
    from src.agents.self_correction import run_self_correction_loop

    user = _analyst_ctx(session_id="sess_sc_standalone")
    gen_calls = 0

    def _fake_gen(**kwargs):
        nonlocal gen_calls
        gen_calls += 1
        return SQLGenerationResult(sql="SELECT o_orderkey FROM orders LIMIT 1", explanation="ok")

    seen_budgets: list[AnalysisQueryBudget] = []

    def _fake_pipeline(graph, input_data):
        b = input_data.get("query_budget")
        assert isinstance(b, AnalysisQueryBudget)
        seen_budgets.append(b)
        return {
            "is_valid": False,
            "status": "DB_ERROR",
            "error_type": "SYNTAX_ERROR",
            "error_message": "syntax error",
            "actionable_feedback": "fix syntax",
            "diagnostic_result": None,
            "execution_time_ms": 1.0,
            "bytes_scanned": 0,
        }

    monkeypatch.setattr("src.agents.self_correction.generate_sql", _fake_gen)
    monkeypatch.setattr("src.agents.self_correction.run_control_pipeline", _fake_pipeline)
    res = run_self_correction_loop(
        question="test",
        schema_context="orders",
        user_context=user,
        session_id="sess_sc_standalone",
        max_retries=10,  # Exceeds hard cap of 3
    )
    assert res.success is False
    assert res.retry_count == HARD_MAX_RETRIES_PER_TASK
    assert gen_calls == HARD_MAX_RETRIES_PER_TASK + 1
    assert len(seen_budgets) == HARD_MAX_RETRIES_PER_TASK + 1
    assert seen_budgets[0].execution_scope == "standalone"
    assert seen_budgets[0].is_terminal is True
    assert get_active_query_budget(session_id="sess_sc_standalone") is None

    conn = seed_tpch_data(":memory:", scale_factor=0.01)
    connector = DuckDBConnector(connection=conn)
    monkeypatch.setattr(
        "src.agents.analytics.semantic_validator.validate_execution_semantics",
        lambda **kwargs: SemanticValidationResult(
            is_valid=True,
            error_type=None,
            actionable_feedback="",
        ),
    )
    runnable = create_control_pipeline_runnable(
        graph=build_control_pipeline_graph(db_connector=connector)
    )
    try:
        out_state = runnable.invoke(
            {
                "sql": "SELECT 1 AS ok",
                "session_id": "sess_runnable_standalone",
                "user_context": _analyst_ctx(session_id="sess_runnable_standalone"),
            }
        )
    finally:
        conn.close()

    assert out_state["is_valid"] is True
    assert out_state["execution_result"]["status"] == "SUCCESS"
    assert get_active_query_budget(session_id="sess_runnable_standalone") is None


@pytest.mark.asyncio
async def test_verification_query_binding_and_evidence_budget_propagation(monkeypatch):
    from src.agents.analytics.evidence_analyzer import analyze_collected_evidence
    from src.agents.analytics.query_budget import (
        bind_query_budget,
        reset_query_budget,
    )
    from src.models.artifacts import AnalysisPlan

    mono = [10.0]
    wall = [1000.0]
    fake_clock = BudgetClock(
        monotonic=lambda: mono[0],
        wall_time=lambda: wall[0],
        process_id=lambda: "proc_verif",
    )
    ctok = bind_budget_clock(fake_clock)
    budget = create_query_budget(
        session_id="sess_verif_bind",
        owner_user_id="user_a",
        execution_scope="chat_turn",
        role="Analyst",
        clock=fake_clock,
    )
    try:
        # Session mismatch -> fail-closed binding_invalidated
        with pytest.raises(BudgetExhaustedError) as exc_sess:
            execute_budgeted_verification_query(
                sql="SELECT 1",
                user_context=UserContext(
                    user_id="user_a", session_id="wrong_sess", role=UserRole.ANALYST
                ),
                budget=budget,
                task_id="t1",
            )
        assert exc_sess.value.reason == "binding_invalidated"

        # Owner mismatch -> fail-closed binding_invalidated
        with pytest.raises(BudgetExhaustedError) as exc_owner:
            execute_budgeted_verification_query(
                sql="SELECT 1",
                user_context=UserContext(
                    user_id="user_b", session_id="sess_verif_bind", role=UserRole.ANALYST
                ),
                budget=budget,
                task_id="t1",
            )
        assert exc_owner.value.reason == "binding_invalidated"

        # Role escalation mismatch -> fail-closed binding_invalidated
        with pytest.raises(BudgetExhaustedError) as exc_role:
            await aexecute_budgeted_verification_query(
                sql="SELECT 1",
                user_context=UserContext(
                    user_id="user_a", session_id="sess_verif_bind", role=UserRole.ADMIN
                ),
                budget=budget,
                task_id="t1",
            )
        assert exc_role.value.reason == "binding_invalidated"

        # Evidence analyzer propagates BudgetExhaustedError when get_chat_model hits exhausted budget
        btok = bind_query_budget(budget)
        try:
            mono[0] += HARD_MAX_ACTIVE_SECONDS + 1.0
            plan = AnalysisPlan(
                plan_id="p_ev",
                goal="test",
                tasks=[AnalysisTask(task_id="t1", plan_id="p_ev", description="q", status="COMPLETED")],
            )
            artifacts = [
                QueryArtifact(
                    task_id="t1",
                    sql="SELECT 1",
                    status="SUCCESS",
                    data=[{"ok": 1}],
                    columns=["ok"],
                    row_count=1,
                )
            ]
            with pytest.raises(BudgetExhaustedError):
                await analyze_collected_evidence("q", plan, artifacts)

            node_res = await analytics_nodes.evidence_node(
                {
                    "question": "q",
                    "plan": plan,
                    "artifacts": artifacts,
                    "query_budget": budget,
                    "session_id": "sess_verif_bind",
                    "user_context": UserContext(
                        user_id="user_a", session_id="sess_verif_bind", role=UserRole.ANALYST
                    ),
                }
            )
            assert node_res["budget_terminal_reason"] == "active_time_exhausted"
            assert node_res["current_evaluation"].stop_reason == "BUDGET_EXHAUSTED"
        finally:
            reset_query_budget(btok)
    finally:
        reset_budget_clock(ctok)


def test_g3_cr01_sync_supervisor_enforces_deadline_and_discards_late_answer(
    monkeypatch: pytest.MonkeyPatch,
):
    from langchain_core.messages import AIMessage

    from src.agents import supervisor as sup_mod
    from src.models.state import ClarificationResult

    mono = [0.0]
    clock = BudgetClock(
        monotonic=lambda: mono[0],
        wall_time=lambda: 1000.0 + mono[0],
        process_id=lambda: "proc_cr01",
    )
    ctok = bind_budget_clock(clock)
    try:
        # 1. Agent overrun under fake monotonic clock discards late answer and closes as TIMEOUT.
        budget = create_query_budget(
            session_id="sess_cr01_fake",
            execution_scope="standalone",
            clock=clock,
        )
        ctx = UserContext(
            user_id="user_cr01",
            session_id="sess_cr01_fake",
            role=UserRole.ANALYST,
        )
        monkeypatch.setattr(
            sup_mod,
            "evaluate_input_preflight",
            lambda **kwargs: ClarificationResult(
                needs_clarification=False,
                reason="ok",
            ),
        )
        monkeypatch.setattr(
            sup_mod,
            "_process_preflight_and_resolve_scope",
            lambda **kwargs: (
                None,
                {
                    "resolved_question": kwargs["question"],
                    "analysis_context": None,
                    "requirements": [],
                    "analysis_mode": "DIRECT",
                    "interaction_kind": "data_analysis",
                    "resolved_reference_turn_id": None,
                    "requested_reference_turn_id": None,
                    "resolution": None,
                },
            ),
        )

        class _OverrunningSyncAgent:
            def invoke(self, *args, **kwargs):
                mono[0] += HARD_MAX_ACTIVE_SECONDS + 1.0
                return {"messages": [AIMessage(content="late answer")]}

        res = sup_mod.run_supervisor(
            question="Doanh thu năm 1995",
            user_context=ctx,
            session_id="sess_cr01_fake",
            agent=_OverrunningSyncAgent(),  # type: ignore[arg-type]
            query_budget=budget,
            execution_scope="standalone",
        )
        assert res["status"] == "TIMEOUT"
        assert res["budget_terminal_reason"] == "active_time_exhausted"
        assert budget.terminal_reason == "active_time_exhausted"
        assert budget.elapsed_active_seconds <= HARD_MAX_ACTIVE_SECONDS + 1.5
        assert budget.late_results_discarded >= 1
        assert "late answer" not in str(res.get("final_answer") or "")

        # 2. Sync preflight overrun also closes cleanly as TIMEOUT without reaching agent.
        mono[0] = 0.0
        preflight_budget = create_query_budget(
            session_id="sess_cr01_preflight",
            execution_scope="standalone",
            clock=clock,
        )

        def _slow_preflight(**kwargs):
            mono[0] += HARD_MAX_ACTIVE_SECONDS + 2.0
            return ClarificationResult(
                needs_clarification=False,
                reason="late",
            )

        monkeypatch.setattr(sup_mod, "evaluate_input_preflight", _slow_preflight)
        res_pf = sup_mod.run_supervisor(
            question="Doanh thu năm 1995",
            user_context=UserContext(
                user_id="user_cr01",
                session_id="sess_cr01_preflight",
                role=UserRole.ANALYST,
            ),
            session_id="sess_cr01_preflight",
            agent=_OverrunningSyncAgent(),  # type: ignore[arg-type]
            query_budget=preflight_budget,
            execution_scope="standalone",
        )
        assert res_pf["status"] == "TIMEOUT"
        assert preflight_budget.terminal_reason == "active_time_exhausted"
        assert preflight_budget.late_results_discarded >= 1
    finally:
        reset_budget_clock(ctok)


@pytest.mark.asyncio
async def test_g3_cr02_multiple_direct_plans_enforce_three_task_cap_and_single_initial_gen(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    from src.agents.analytics.graph import create_analytics_subagent_runnable
    from src.agents.analytics.query_budget import (
        begin_sql_generation,
        bind_query_budget,
        reset_query_budget,
    )

    _setup_temp_warehouse(tmp_path, monkeypatch)
    gen_calls = 0

    async def _gen_direct(**kwargs) -> SQLGenerationResult:
        nonlocal gen_calls
        gen_calls += 1
        return SQLGenerationResult(
            sql="SELECT r_regionkey, r_name FROM region ORDER BY r_regionkey LIMIT 2",
            dialect="duckdb",
            explanation="Region list",
        )

    monkeypatch.setattr(task_executor, "agenerate_sql_direct", _gen_direct)
    monkeypatch.setattr(task_executor, "agenerate_sql", _gen_direct)
    monkeypatch.setattr(
        task_executor,
        "retrieve_schema_context",
        lambda *_a, **_kw: SimpleNamespace(
            context_markdown="CREATE TABLE region (r_regionkey INT, r_name TEXT);",
            tables_found=["region"],
            retrieval_mode="test",
        ),
    )

    class _FakePresentationRunner:
        async def ainvoke(self, *_a, **_kw):
            from src.models.artifacts import ArtifactSpec, SynthesisDecision

            return SynthesisDecision(
                direct_answer="OK",
                detailed_insight=[],
                selected_artifacts=[
                    ArtifactSpec(
                        artifact_type="table",
                        target_task_id="task_1",
                        table_title="Region",
                    )
                ],
            )

    class _FakePresentationModel:
        def with_structured_output(self, _schema):
            return _FakePresentationRunner()

    monkeypatch.setattr(
        "src.agents.analytics.response_synthesizer.ResponseSynthesizer._get_model",
        lambda self: _FakePresentationModel(),
    )

    user = _analyst_ctx(session_id="sess_cr02", turn_id="turn_cr02")
    budget = create_query_budget(
        session_id=user.session_id,
        turn_id=user.turn_id,
        owner_user_id=user.user_id,
        execution_scope="chat_turn",
        role="Analyst",
    )
    runnable = create_analytics_subagent_runnable()
    statuses: list[str] = []
    plan_ids: set[str] = set()
    fourth_out = {}

    btok = bind_query_budget(budget)
    try:
        for idx in range(4):
            out = await runnable.ainvoke(
                {
                    "question": f"Liệt kê vùng câu hỏi {idx + 1}",
                    "user_context": user,
                    "session_id": user.session_id,
                    "analysis_mode": "DIRECT",
                }
            )
            statuses.append(str(out.get("status")))
            if out.get("plan") is not None:
                plan_ids.add(out["plan"].plan_id)
            if idx == 3:
                fourth_out = out
    finally:
        reset_query_budget(btok)

    assert len(plan_ids) == 4
    assert statuses[:3] == ["COMPLETED", "COMPLETED", "COMPLETED"]
    assert statuses[3] == "PARTIAL"
    assert fourth_out["plan"].tasks[0].status == "SKIPPED"
    assert len(fourth_out["artifacts"]) == HARD_MAX_TASKS
    assert len(budget.task_ids) == HARD_MAX_TASKS
    assert dispatched_sql_count(budget) == HARD_MAX_TASKS
    assert gen_calls == HARD_MAX_TASKS
    assert budget.stopped_reason == "task_budget_exhausted"

    # Also verify same (plan_id, task_id) cannot take a 2nd uncounted initial generation.
    first_plan_id = next(iter(plan_ids))
    b2 = create_query_budget(session_id="sess_cr02_retry", execution_scope="chat_turn")
    assert begin_sql_generation(b2, "task_1", is_retry=False, plan_id=first_plan_id) == (
        True,
        None,
    )
    assert begin_sql_generation(b2, "task_1", is_retry=False, plan_id=first_plan_id) == (
        True,
        None,
    )
    key = f"{first_plan_id}:task_1"
    assert b2.task_retry_counts[key] == 1
    assert b2.task_generation_counts[key] == 2


@pytest.mark.asyncio
async def test_g3_cr03_async_supervisor_timeout_mid_second_task_preserves_first_task_partial(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    from langchain_core.messages import AIMessage

    from src.agents import supervisor as sup_mod
    from src.agents.analytics.graph import create_analytics_subagent_runnable
    from src.models.artifacts import AnalysisTask as _Task
    from src.models.state import ClarificationResult
    from src.utils.response_assembler import assemble_query_response

    _setup_temp_warehouse(tmp_path, monkeypatch)
    analytics_runnable = create_analytics_subagent_runnable()

    async def _gen_for_cr03(**kwargs) -> SQLGenerationResult:
        return SQLGenerationResult(
            sql="SELECT r_regionkey, r_name FROM region ORDER BY r_regionkey LIMIT 2",
            dialect="duckdb",
            explanation="Region query",
        )

    monkeypatch.setattr(task_executor, "agenerate_sql_direct", _gen_for_cr03)
    monkeypatch.setattr(task_executor, "agenerate_sql", _gen_for_cr03)
    monkeypatch.setattr(
        task_executor,
        "retrieve_schema_context",
        lambda *_a, **_kw: SimpleNamespace(
            context_markdown="CREATE TABLE region (r_regionkey INT, r_name TEXT);",
            tables_found=["region"],
            retrieval_mode="test",
        ),
    )

    monkeypatch.setattr(
        sup_mod,
        "evaluate_input_preflight",
        lambda **kwargs: ClarificationResult(
            needs_clarification=False,
            reason="ok",
        ),
    )
    monkeypatch.setattr(
        sup_mod,
        "_process_preflight_and_resolve_scope",
        lambda **kwargs: (
            None,
            {
                "resolved_question": kwargs["question"],
                "analysis_context": None,
                "requirements": [],
                "analysis_mode": "DIRECT",
                "interaction_kind": "data_analysis",
                "resolved_reference_turn_id": None,
                "requested_reference_turn_id": None,
                "resolution": None,
            },
        ),
    )

    async def _fake_pres_synth(self, **kwargs):
        from src.models.artifacts import ResponsePackage, TableArtifact

        arts = [a for a in (kwargs.get("artifacts") or []) if a.status == "SUCCESS"]
        return ResponsePackage(
            session_id=kwargs.get("session_id") or "sess_cr03",
            status="COMPLETED",
            direct_answer="Hoàn tất bước 1.",
            detailed_insight=[],
            artifacts=[
                TableArtifact(
                    task_id=arts[0].task_id,
                    title="Kết quả",
                    columns=arts[0].columns,
                    rows=arts[0].data,
                    total_row_count=arts[0].row_count,
                )
            ]
            if arts
            else [],
        )

    monkeypatch.setattr(
        "src.agents.analytics.response_synthesizer.ResponseSynthesizer.synthesize",
        _fake_pres_synth,
    )

    orig_exec_task = analytics_nodes.aexecute_analysis_task

    async def _wrapped_exec_task(*, task: _Task, **kwargs):
        if task.task_id == "task_slow_2":
            await asyncio.sleep(3.5)
        return await orig_exec_task(task=task, **kwargs)

    monkeypatch.setattr(analytics_nodes, "aexecute_analysis_task", _wrapped_exec_task)

    user = UserContext(
        user_id="user_cr03",
        session_id="sess_cr03",
        turn_id="turn_cr03",
        role=UserRole.ANALYST,
    )
    budget = create_query_budget(
        session_id=user.session_id,
        turn_id=user.turn_id,
        owner_user_id=user.user_id,
        execution_scope="chat_turn",
        role="Analyst",
    )
    # Give enough active window for Task 1 real DuckDB execution, expire inside Task 2.
    budget.max_active_seconds = 2.5

    class _TwoStepAsyncAgent:
        async def ainvoke(self, input_state, **kwargs):
            # Step 1 completes real analytics task_1 and checkpoints it in session_context.
            await analytics_runnable.ainvoke(
                {
                    **input_state,
                    "question": "Bước 1 lấy danh sách region",
                }
            )
            # Step 2 starts inside executor_node and blocks past active deadline.
            plan_2 = AnalysisPlan(
                goal="Bước 2 chậm",
                tasks=[_Task(task_id="task_slow_2", description="Chậm quá hạn")],
                max_tasks=2,
            )
            await analytics_nodes.executor_node(
                {
                    "question": "Bước 2",
                    "plan": plan_2,
                    "artifacts": [],
                    "user_context": user,
                    "session_id": user.session_id,
                    "analysis_mode": "DIRECT",
                    "query_budget": budget,
                }
            )
            return {"messages": [AIMessage(content="unreachable late answer")]}

    sup_res = await sup_mod.arun_supervisor(
        question="Phân tích đa bước",
        user_context=user,
        session_id=user.session_id,
        agent=_TwoStepAsyncAgent(),  # type: ignore[arg-type]
        query_budget=budget,
        execution_scope="chat_turn",
    )
    resp = assemble_query_response(
        result=sup_res,
        question="Phân tích đa bước",
        session_id=user.session_id,
        elapsed_ms=250.0,
        user_context=user,
    )

    assert dispatched_sql_count(budget) == 1
    assert sup_res["status"] == "PARTIAL"
    assert resp.status == "PARTIAL"
    assert resp.is_partial is True
    assert resp.artifacts is not None and len(resp.artifacts) >= 1
    assert resp.artifacts[0].status == "SUCCESS"
    assert resp.data is not None and len(resp.data) >= 1
    assert resp.metadata["budget_terminal_reason"] == "active_time_exhausted"


@pytest.mark.asyncio
async def test_g3_cr02_multistep_backend_mints_plan_ids_dedupes_tasks_and_preserves_resume(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    from src.agents.analytics import nodes as analytics_nodes
    from src.agents.analytics import planner as planner_mod
    from src.agents.analytics.graph import create_analytics_subagent_runnable
    from src.agents.analytics.query_budget import (
        bind_query_budget,
        reset_query_budget,
    )
    from src.models.artifacts import AnalysisTask as _Task

    _setup_temp_warehouse(tmp_path, monkeypatch)
    gen_calls = 0

    async def _gen_multi(**kwargs) -> SQLGenerationResult:
        nonlocal gen_calls
        gen_calls += 1
        return SQLGenerationResult(
            sql="SELECT r_regionkey, r_name FROM region ORDER BY r_regionkey LIMIT 2",
            dialect="duckdb",
            explanation="Region query",
        )

    monkeypatch.setattr(task_executor, "agenerate_sql_direct", _gen_multi)
    monkeypatch.setattr(task_executor, "agenerate_sql", _gen_multi)
    monkeypatch.setattr(
        task_executor,
        "retrieve_schema_context",
        lambda *_a, **_kw: SimpleNamespace(
            context_markdown="CREATE TABLE region (r_regionkey INT, r_name TEXT);",
            tables_found=["region"],
            retrieval_mode="test",
        ),
    )

    class _FakeEvidenceRunner:
        async def ainvoke(self, *_a, **_kw):
            from src.models.artifacts import EvidenceEvaluation

            return EvidenceEvaluation(
                has_enough_evidence=True,
                findings_summary="Đủ dữ liệu cho bước hiện tại.",
            )

    class _FakePresentationRunner:
        async def ainvoke(self, *_a, **_kw):
            from src.models.artifacts import ArtifactSpec, SynthesisDecision

            return SynthesisDecision(
                direct_answer="OK",
                detailed_insight=[],
                selected_artifacts=[
                    ArtifactSpec(
                        artifact_type="table",
                        target_task_id="task_1",
                        table_title="Region",
                    )
                ],
            )

    class _FakeEvidenceModel:
        def with_structured_output(self, _schema):
            return _FakeEvidenceRunner()

    class _FakePresentationModel:
        def with_structured_output(self, _schema):
            return _FakePresentationRunner()

    monkeypatch.setattr(
        "src.agents.analytics.evidence_analyzer.get_chat_model",
        lambda *_a, **_kw: _FakeEvidenceModel(),
    )
    monkeypatch.setattr(
        "src.agents.analytics.response_synthesizer.ResponseSynthesizer._get_model",
        lambda self: _FakePresentationModel(),
    )

    plan_counter = 0

    class _CollidingPlannerRunner:
        async def ainvoke(self, *_a, **_kw):
            nonlocal plan_counter
            plan_counter += 1
            return AnalysisPlan(
                plan_id="plan_1",
                goal=f"Analysis {plan_counter}",
                tasks=[
                    _Task(
                        task_id="task_1",
                        description=f"Phân tích độc lập số {plan_counter}",
                    )
                ],
                max_tasks=3,
            )

    class _CollidingPlannerModel:
        def with_structured_output(self, _schema):
            return _CollidingPlannerRunner()

    monkeypatch.setattr(
        planner_mod,
        "get_chat_model",
        lambda *_a, **_kw: _CollidingPlannerModel(),
    )

    user = _analyst_ctx(session_id="sess_cr02_multi", turn_id="turn_cr02_multi")
    budget = create_query_budget(
        session_id=user.session_id,
        turn_id=user.turn_id,
        owner_user_id=user.user_id,
        execution_scope="chat_turn",
        role="Analyst",
    )
    runnable = create_analytics_subagent_runnable()
    statuses: list[str] = []
    minted_plan_ids: list[str] = []
    fourth_out: dict = {}

    btok = bind_query_budget(budget)
    try:
        for idx in range(4):
            out = await runnable.ainvoke(
                {
                    "question": f"Phân tích đa bước lần {idx + 1}",
                    "user_context": user,
                    "session_id": user.session_id,
                    "analysis_mode": "MULTI_STEP",
                }
            )
            statuses.append(str(out.get("status")))
            p = out.get("plan")
            assert p is not None
            minted_plan_ids.append(p.plan_id)
            if idx == 3:
                fourth_out = out
    finally:
        reset_query_budget(btok)

    assert len(set(minted_plan_ids)) == 4
    assert all(pid != "plan_1" for pid in minted_plan_ids)
    assert statuses[:3] == ["COMPLETED", "COMPLETED", "COMPLETED"]
    assert statuses[3] == "PARTIAL"
    assert fourth_out["plan"].tasks[0].status == "SKIPPED"
    assert gen_calls == HARD_MAX_TASKS
    assert dispatched_sql_count(budget) == HARD_MAX_TASKS
    assert len(budget.task_ids) == HARD_MAX_TASKS
    assert budget.stopped_reason == "task_budget_exhausted"

    # Part B: duplicate / non-standard task IDs inside a single plan are normalized deterministically,
    # keeping valid dependency links and isolating 3 distinct task slots in the budget.
    class _DupTasksRunner:
        async def ainvoke(self, *_a, **_kw):
            return AnalysisPlan(
                plan_id="model_fixed_id",
                goal="Kế hoạch 3 bước trùng ID",
                tasks=[
                    _Task(task_id="task_1", description="Bước 1"),
                    _Task(task_id="task_1", description="Bước 2 trùng ID", depends_on=["task_1"]),
                    _Task(task_id="step_c", description="Bước 3 tên lạ", depends_on=["task_1"]),
                ],
                max_tasks=3,
            )

    class _DupTasksModel:
        def with_structured_output(self, _schema):
            return _DupTasksRunner()

    deduped_plan = await planner_mod.generate_analysis_plan(
        question="Kế hoạch 3 bước",
        model=_DupTasksModel(),  # type: ignore[arg-type]
        max_tasks=3,
    )
    assert deduped_plan.plan_id != "model_fixed_id"
    assert [t.task_id for t in deduped_plan.tasks] == ["task_1", "task_2", "task_3"]
    assert all(t.plan_id == deduped_plan.plan_id for t in deduped_plan.tasks)
    assert deduped_plan.tasks[0].depends_on == []
    assert deduped_plan.tasks[1].depends_on == ["task_1"]
    assert deduped_plan.tasks[2].depends_on == ["task_1"]

    # Part C: resuming an already-minted plan with remaining PLANNED tasks keeps the same plan_id
    # and completed task identity (does not mint a new task slot or double-count task_1).
    resumed_plan = deduped_plan.model_copy(deep=True)
    resumed_plan.tasks[0].status = "COMPLETED"
    resumed_plan.tasks[2].status = "SKIPPED"
    b_resume = create_query_budget(
        session_id="sess_resume_plan",
        turn_id="turn_resume_plan",
        owner_user_id=user.user_id,
        execution_scope="chat_turn",
        role="Analyst",
    )
    resumed_user = _analyst_ctx(session_id="sess_resume_plan", turn_id="turn_resume_plan")
    p_res = await analytics_nodes.planner_node(
        {
            "question": "Tiếp tục",
            "plan": resumed_plan,
            "user_context": resumed_user,
            "session_id": resumed_user.session_id,
            "query_budget": b_resume,
        }
    )
    assert p_res["query_budget"] is b_resume
    assert resumed_plan.plan_id == deduped_plan.plan_id
    exec_res = await analytics_nodes.executor_node(
        {
            "question": "Tiếp tục",
            "plan": resumed_plan,
            "artifacts": [],
            "user_context": resumed_user,
            "session_id": resumed_user.session_id,
            "analysis_mode": "MULTI_STEP",
            "query_budget": b_resume,
        }
    )
    assert exec_res["plan"].plan_id == deduped_plan.plan_id
    assert len(b_resume.task_ids) == 1
    assert b_resume.task_ids == [f"{deduped_plan.plan_id}:task_2"]
    assert b_resume.task_generation_counts[f"{deduped_plan.plan_id}:task_2"] == 1


@pytest.mark.asyncio
async def test_g3_cr05_detached_old_worker_cannot_overwrite_new_execution_progress(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    import threading

    from src.agents import supervisor as sup_mod
    from src.agents.analytics import nodes as analytics_nodes
    from src.agents.analytics.query_budget import (
        BudgetExhaustedError,
        run_with_budget_deadline_sync,
    )
    from src.models.artifacts import AnalysisTask as _Task
    from src.utils.session_context import (
        activate_session_execution,
        checkpoint_session_analytics_progress,
        clear_session_analytics,
        get_late_checkpoint_discard_count,
        get_session_analytics,
        mark_execution_detached,
    )
    from src.utils.session_tracer import SessionTracer

    session_id = f"review-late-{tmp_path.name}"
    clear_session_analytics(session_id)

    old_budget = create_query_budget(
        session_id=session_id,
        turn_id="old-turn",
        owner_user_id="user_g3",
        execution_scope="chat_turn",
        role="Analyst",
    )
    old_budget.max_active_seconds = 0.1

    new_budget = create_query_budget(
        session_id=session_id,
        turn_id="new-turn",
        owner_user_id="user_g3",
        execution_scope="chat_turn",
        role="Analyst",
    )

    gate = threading.Event()
    worker_finished = threading.Event()

    async def _slow_old_task(**_kw) -> QueryArtifact:
        gate.wait(timeout=3.0)
        return QueryArtifact(
            task_id="task_1",
            sql="SELECT 1 AS n",
            status="TIMEOUT",
            error_message="Simulated slow worker finishing late.",
        )

    def _old_sync_entrypoint() -> dict:
        activate_session_execution(session_id, old_budget.execution_id)
        old_plan = AnalysisPlan(
            goal="Old turn",
            tasks=[_Task(task_id="task_1", description="Old slow task")],
        )
        old_user = _analyst_ctx(session_id=session_id, turn_id="old-turn")
        try:
            return asyncio.run(
                analytics_nodes.executor_node(
                    {
                        "question": "Old turn",
                        "plan": old_plan,
                        "artifacts": [],
                        "user_context": old_user,
                        "session_id": session_id,
                        "analysis_mode": "DIRECT",
                        "query_budget": old_budget,
                    }
                )
            )
        finally:
            worker_finished.set()

    monkeypatch.setattr(analytics_nodes, "aexecute_analysis_task", _slow_old_task)

    # 1. Execution A starts and exceeds its 0.1s active deadline while worker blocks on Event.
    with pytest.raises(BudgetExhaustedError) as exc_info:
        run_with_budget_deadline_sync(
            old_budget,
            stage="supervisor_invoke",
            sync_fn=_old_sync_entrypoint,
            is_remote_provider=False,
        )
    assert exc_info.value.reason == "active_time_exhausted"
    assert old_budget.is_terminal is True

    # 2. Execution B in the SAME session completes task 1 and checkpoints {"n": 2}.
    activate_session_execution(session_id, new_budget.execution_id)
    new_art = QueryArtifact(
        task_id="task_1",
        sql="SELECT 2 AS n",
        status="SUCCESS",
        columns=["n"],
        data=[{"n": 2}],
        row_count=1,
    )
    new_plan = AnalysisPlan(
        goal="New turn",
        tasks=[
            _Task(task_id="task_1", description="Step 1", status="COMPLETED", query_artifact=new_art),
            _Task(task_id="task_2", description="Step 2", status="PLANNED"),
        ],
    )
    checkpoint_session_analytics_progress(
        session_id,
        execution_id=new_budget.execution_id,
        turn_id="new-turn",
        plan=new_plan,
        artifacts=[new_art],
        query_budget=new_budget,
        status="PARTIAL",
    )
    before = get_session_analytics(session_id, execution_id=new_budget.execution_id)
    assert before is not None and before["data"] == [{"n": 2}]

    # 3. Release detached Worker A so its executor_node exit checkpoint (with TIMEOUT artifact) runs,
    # and also send an explicit late checkpoint attempt by A.
    gate.set()
    assert worker_finished.wait(timeout=3.0)
    await asyncio.sleep(0.02)
    checkpoint_session_analytics_progress(
        session_id,
        execution_id=old_budget.execution_id,
        turn_id="old-turn",
        artifacts=[
            QueryArtifact(task_id="task_1", sql="SELECT 999 AS n", status="TIMEOUT")
        ],
        query_budget=old_budget,
        budget_terminal_reason="active_time_exhausted",
        status="FAILED",
    )

    # 4. Execution B's progress must be completely untouched, while A's late write was discarded.
    after_scoped = get_session_analytics(session_id, execution_id=new_budget.execution_id)
    after_active = get_session_analytics(session_id)
    assert after_scoped is not None and after_scoped["data"] == [{"n": 2}]
    assert after_active is not None and after_active["data"] == [{"n": 2}]
    assert get_late_checkpoint_discard_count(session_id, old_budget.execution_id) >= 1
    assert old_budget.late_results_discarded >= 1

    # 5. If Execution B subsequently times out before presentation completes,
    # its timeout handler preserves [{"n": 2}] under PARTIAL.
    b_timeout = sup_mod._budget_exhausted_supervisor_result(
        question="New turn",
        active_session_id=session_id,
        active_tracer=SessionTracer(session_id=session_id, base_dir=tmp_path),
        active_budget=new_budget,
        exc=BudgetExhaustedError("active_time_exhausted", "B timed out during step 2."),
    )
    assert b_timeout["status"] == "PARTIAL"
    assert b_timeout["data"] == [{"n": 2}]

    # 6. Pre-timeout valid evidence belonging to a detached execution itself remains readable by its own
    # timeout handler and cannot be wiped by a later detached checkpoint from that same execution.
    self_exec = create_query_budget(
        session_id=f"{session_id}-self",
        turn_id="self-turn",
        owner_user_id="user_g3",
        execution_scope="chat_turn",
        role="Analyst",
    )
    self_art = QueryArtifact(
        task_id="task_1",
        sql="SELECT 1 AS a",
        status="SUCCESS",
        columns=["a"],
        data=[{"a": 1}],
        row_count=1,
    )
    checkpoint_session_analytics_progress(
        self_exec.session_id,
        execution_id=self_exec.execution_id,
        turn_id="self-turn",
        artifacts=[self_art],
        query_budget=self_exec,
        status="PARTIAL",
    )
    mark_execution_detached(self_exec.session_id, self_exec.execution_id, reason="execution_detached")
    checkpoint_session_analytics_progress(
        self_exec.session_id,
        execution_id=self_exec.execution_id,
        turn_id="self-turn",
        artifacts=[QueryArtifact(task_id="task_2", sql="SELECT 2", status="TIMEOUT")],
        query_budget=self_exec,
        status="FAILED",
    )
    own_saved = get_session_analytics(self_exec.session_id, execution_id=self_exec.execution_id)
    assert own_saved is not None
    assert own_saved["data"] == [{"a": 1}]
    assert own_saved["status"] == "PARTIAL"
    clear_session_analytics(self_exec.session_id)
    clear_session_analytics(session_id)
