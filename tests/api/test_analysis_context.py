"""End-to-end Gate 2 test matrix covering context loading, merge, CAS binding, replay, HITL & RBAC projection."""

from __future__ import annotations

import asyncio
import sqlite3
import uuid
from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pytest
from httpx import ASGITransport, AsyncClient
from langchain_core.messages import AIMessage
from pydantic import ValidationError
from sqlalchemy import select, update

from src.agents import supervisor as supervisor_mod
from src.agents.analytics.intent import (
    build_default_resolver_catalog,
)
from src.agents.analytics.response_synthesizer import ResponseSynthesizer
from src.agents.control_pipeline import pending_store as pending_store_mod
from src.agents.control_pipeline import run_control_pipeline
from src.agents.control_pipeline.pending_store import (
    PendingApproval,
    SQLitePendingApprovalStore,
)
from src.agents.preflight_gatekeeper import evaluate_input_preflight
from src.api.main import app
from src.api.routes import query as query_route
from src.config import Settings, get_settings
from src.database.models import Message, User
from src.database.session import get_session_factory
from src.models.analysis import (
    AnalysisContext,
    AnalysisIntentDraft,
    BaselineDraft,
    FilterDraft,
    MetricDraft,
    PeriodDraft,
    SampleFloorDraft,
    SortDraft,
)
from src.models.artifacts import (
    AnalysisPlan,
    AnalysisTask,
    ArtifactSpec,
    InputPreflightEvaluation,
    PreflightDecision,
    PreflightDecisionType,
    QueryArtifact,
    SafetyCategory,
    SynthesisDecision,
)
from src.models.rbac import UserContext, UserRole
from src.services.auth_service import create_access_token
from src.utils import audit_logger as audit_logger_mod
from src.utils import db_connector
from src.utils.audit_logger import AuditLogger
from src.utils.db_connector import DuckDBConnector
from src.utils.numeric_values import DATA_ENCODING_TYPED_V1
from src.utils.response_projection import RESTRICTED_PROJECTION_MESSAGE
from src.utils.session_context import (
    clear_session_analytics,
    get_bound_turn_scope,
    save_session_analytics,
)
from src.utils.tpch_seeder import seed_tpch_data

_DATE_COL_BY_ROLE = {
    "order_date": "o_orderdate",
    "ship_date": "l_shipdate",
    "commit_date": "l_commitdate",
    "receipt_date": "l_receiptdate",
}

_METRIC_EXPR_BY_ID = {
    "net_revenue": ("SUM(l_extendedprice * (1 - l_discount))", "net_revenue"),
    "gross_revenue": (
        "SUM(l_extendedprice * (1 - l_discount) * (1 + l_tax))",
        "gross_revenue",
    ),
    "order_count": ("COUNT(DISTINCT o_orderkey)", "order_count"),
    "customer_count": ("COUNT(DISTINCT c_custkey)", "customer_count"),
    "supplier_count": ("COUNT(DISTINCT s_suppkey)", "supplier_count"),
    "average_order_value": (
        "SUM(l_extendedprice * (1 - l_discount)) / NULLIF(COUNT(DISTINCT o_orderkey), 0)",
        "average_order_value",
    ),
    "late_delivery_rate": (
        "CAST(SUM(CASE WHEN l_receiptdate > l_commitdate THEN 1 ELSE 0 END) AS DOUBLE) / NULLIF(COUNT(*), 0)",
        "late_delivery_rate",
    ),
    "inventory_value": ("SUM(ps_availqty * ps_supplycost)", "inventory_value"),
}


def _make_preflight_decision(
    draft: AnalysisIntentDraft | None,
    *,
    needs_clarification: bool = False,
    clarification_question: str | None = None,
    suggested_options: list[str] | None = None,
    clarification_reason: str | None = None,
    analysis_mode: str | None = "DIRECT",
    decision: PreflightDecisionType | None = None,
    error_code: str | None = None,
    error_stage: str | None = None,
    error_class: str | None = None,
    error_message: str | None = None,
) -> PreflightDecision:
    eff_decision = decision or (
        PreflightDecisionType.CLARIFICATION_REQUIRED
        if needs_clarification
        else PreflightDecisionType.ALLOWED
    )
    if eff_decision == PreflightDecisionType.ERROR:
        return PreflightDecision(
            decision=PreflightDecisionType.ERROR,
            is_safe=True,
            safety_category="SAFE",
            needs_clarification=False,
            tier="tier2_llm",
            error_code=error_code or "PROVIDER_TIMEOUT",
            error_stage=error_stage or "preflight_tier2",
            error_class=error_class or "TimeoutError",
            error_message=error_message or "Model preflight timed out.",
        )
    return PreflightDecision(
        decision=eff_decision,
        is_safe=True,
        safety_category="SAFE",
        needs_clarification=needs_clarification,
        clarification_question=clarification_question,
        suggested_options=suggested_options or [],
        tier="tier2_llm",
        evaluation=InputPreflightEvaluation(
            is_safe=True,
            safety_category=SafetyCategory.SAFE,
            needs_clarification=needs_clarification,
            clarification_reason=clarification_reason,
            clarification_question=clarification_question,
            suggested_options=suggested_options or [],
            analysis_mode=analysis_mode,
            intent_draft=draft,
        ),
        intent_draft=draft,
    )


def _build_sql_from_context(ctx: AnalysisContext) -> str:
    """Construct an executable TPC-H DuckDB SQL query strictly from normalized `AnalysisContext`."""
    if (
        ctx.baseline is not None
        and ctx.period is not None
        and ctx.period.kind == "range"
        and ctx.period.start is not None
        and ctx.period.end_exclusive is not None
        and not ctx.dimensions
        and ctx.sort is None
        and ctx.top_n is None
        and len(ctx.metrics) == 1
        and ctx.metrics[0].metric_id == "net_revenue"
    ):
        date_col = _DATE_COL_BY_ROLE.get(ctx.date_role or "order_date", "o_orderdate")
        b_s = ctx.baseline.start.isoformat()
        b_e = ctx.baseline.end_exclusive.isoformat()
        f_s = ctx.period.start.isoformat()
        f_e = ctx.period.end_exclusive.isoformat()
        extra_filters = []
        for flt in ctx.filters:
            col = flt.column.split(".")[-1]
            if flt.operator == "eq":
                extra_filters.append(f"{col} = '{flt.value}'")
            elif flt.operator == "in":
                vals = ", ".join(f"'{v}'" for v in flt.values)
                extra_filters.append(f"{col} IN ({vals})")
        extra_where = (" AND " + " AND ".join(extra_filters)) if extra_filters else ""
        return (
            "SELECT c.c_mktsegment AS segment, "
            f"SUM(CASE WHEN {date_col} >= DATE '{b_s}' AND {date_col} < DATE '{b_e}' "
            "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS baseline_net_revenue, "
            f"SUM(CASE WHEN {date_col} >= DATE '{f_s}' AND {date_col} < DATE '{f_e}' "
            "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS focal_net_revenue, "
            f"SUM(CASE WHEN {date_col} >= DATE '{f_s}' AND {date_col} < DATE '{f_e}' "
            "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) - "
            f"SUM(CASE WHEN {date_col} >= DATE '{b_s}' AND {date_col} < DATE '{b_e}' "
            "THEN l.l_extendedprice * (1 - l.l_discount) ELSE 0 END) AS revenue_delta "
            "FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey "
            "JOIN customer c ON o.o_custkey = c.c_custkey "
            f"WHERE (({date_col} >= DATE '{b_s}' AND {date_col} < DATE '{b_e}') "
            f"OR ({date_col} >= DATE '{f_s}' AND {date_col} < DATE '{f_e}')){extra_where} "
            "GROUP BY c.c_mktsegment ORDER BY revenue_delta DESC"
        )

    tables: set[str] = set()
    select_parts: list[str] = []
    group_cols: list[str] = []

    for dim in ctx.dimensions:
        col_short = dim.split(".")[-1]
        select_parts.append(col_short)
        group_cols.append(col_short)
        tables.add(dim.split(".")[0])

    for metric in ctx.metrics:
        if metric.metric_id in _METRIC_EXPR_BY_ID:
            expr, alias = _METRIC_EXPR_BY_ID[metric.metric_id]
        else:
            expr, alias = metric.expression or metric.metric_id, metric.metric_id
        select_parts.append(f"{expr} AS {alias}")
        if metric.metric_id in {"net_revenue", "gross_revenue", "average_order_value"}:
            tables.update({"orders", "lineitem"})
        elif metric.metric_id == "order_count":
            tables.add("orders")
        elif metric.metric_id == "customer_count":
            tables.add("customer")
        elif metric.metric_id == "supplier_count":
            tables.add("supplier")
        elif metric.metric_id == "late_delivery_rate":
            tables.add("lineitem")
        elif metric.metric_id == "inventory_value":
            tables.add("partsupp")
        else:
            if "s_suppkey" in expr:
                tables.add("supplier")
            if "c_custkey" in expr or "c_acctbal" in expr or "c_phone" in expr:
                tables.add("customer")
            if "l_extendedprice" in expr:
                tables.add("lineitem")
            if not tables:
                tables.add("orders")

    for flt in ctx.filters:
        if "." in flt.column:
            tables.add(flt.column.split(".")[0])

    if ctx.period is not None and ctx.period.kind == "range":
        date_col = _DATE_COL_BY_ROLE.get(ctx.date_role or "order_date", "o_orderdate")
        if date_col.startswith("o_"):
            tables.add("orders")
        elif date_col.startswith("l_"):
            tables.add("lineitem")

    if "customer" in tables and "orders" not in tables and "lineitem" in tables:
        tables.add("orders")
    if "nation" in tables and "customer" not in tables and "supplier" not in tables:
        tables.add("customer")
    if "region" in tables:
        tables.add("nation")
        if "customer" not in tables and "supplier" not in tables:
            tables.add("customer")
    if "lineitem" in tables and ("orders" in tables or "customer" in tables):
        tables.add("orders")

    if "lineitem" in tables:
        from_clause = "lineitem"
        if "orders" in tables:
            from_clause += " JOIN orders ON lineitem.l_orderkey = orders.o_orderkey"
        if "customer" in tables:
            from_clause += " JOIN customer ON orders.o_custkey = customer.c_custkey"
        if "supplier" in tables:
            from_clause += " JOIN supplier ON lineitem.l_suppkey = supplier.s_suppkey"
    elif "orders" in tables:
        from_clause = "orders"
        if "customer" in tables:
            from_clause += " JOIN customer ON orders.o_custkey = customer.c_custkey"
    elif "partsupp" in tables:
        from_clause = "partsupp"
        if "supplier" in tables:
            from_clause += " JOIN supplier ON partsupp.ps_suppkey = supplier.s_suppkey"
    elif "supplier" in tables:
        from_clause = "supplier"
    else:
        from_clause = min(tables)

    where_parts: list[str] = []
    if (
        ctx.period is not None
        and ctx.period.kind == "range"
        and ctx.period.start is not None
        and ctx.period.end_exclusive is not None
    ):
        date_col = _DATE_COL_BY_ROLE.get(ctx.date_role or "order_date", "o_orderdate")
        where_parts.append(
            f"{date_col} >= DATE '{ctx.period.start.isoformat()}' "
            f"AND {date_col} < DATE '{ctx.period.end_exclusive.isoformat()}'"
        )

    for flt in ctx.filters:
        col = flt.column.split(".")[-1]
        if flt.operator == "eq":
            where_parts.append(f"{col} = '{flt.value}'")
        elif flt.operator == "in":
            vals = ", ".join(f"'{v}'" for v in flt.values)
            where_parts.append(f"{col} IN ({vals})")

    sql = f"SELECT {', '.join(select_parts)} FROM {from_clause}"
    if where_parts:
        sql += " WHERE " + " AND ".join(where_parts)
    if group_cols:
        sql += " GROUP BY " + ", ".join(group_cols)
    if ctx.sample_floor is not None and group_cols:
        op_sql = {"gte": ">=", "gt": ">", "lte": "<=", "lt": "<", "eq": "="}.get(
            ctx.sample_floor.operator, ">="
        )
        if ctx.sample_floor.metric_or_column == "line_count":
            sql += f" HAVING COUNT(*) {op_sql} {ctx.sample_floor.min_count}"
        else:
            sql += (
                f" HAVING COUNT(DISTINCT o_orderkey) {op_sql} "
                f"{ctx.sample_floor.min_count}"
            )
    if ctx.sort is not None:
        target = ctx.sort.by.split(".")[-1]
        order = f"{target} {ctx.sort.direction.upper()}"
        if ctx.sort.tie_breaker:
            order += f", {ctx.sort.tie_breaker.split('.')[-1]} ASC"
        sql += f" ORDER BY {order}"
    elif group_cols:
        sql += f" ORDER BY {group_cols[0]} ASC"
    if ctx.top_n is not None:
        sql += f" LIMIT {ctx.top_n}"
    return sql


@dataclass
class _HarnessRecorder:
    executed_sqls: list[str]
    preflight_calls: int = 0
    supervisor_calls: int = 0
    seen_original_questions: list[str] = None  # type: ignore[assignment]
    seen_bound_hashes: list[str | None] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.seen_original_questions is None:
            self.seen_original_questions = []
        if self.seen_bound_hashes is None:
            self.seen_bound_hashes = []


@pytest.fixture
def g2_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, api_db: None
) -> Iterator[SimpleNamespace]:
    """Isolated Gate 2 environment with real SQLite app DB, file-backed DuckDB, pending store & trace."""
    db_path = tmp_path / "warehouse.duckdb"
    seeded = seed_tpch_data(db_path=str(db_path), scale_factor=0.01)
    seeded.close()

    opened: list[DuckDBConnector] = []
    connector = DuckDBConnector(db_path=str(db_path), read_only=True)
    opened.append(connector)

    store = SQLitePendingApprovalStore(db_path=tmp_path / "pending.sqlite")
    audit = AuditLogger(log_file_path=str(tmp_path / "audit.jsonl"))
    settings = get_settings()
    monkeypatch.setattr(settings, "duckdb_path", str(db_path))
    monkeypatch.setattr(settings, "pending_approvals_db_path", str(tmp_path / "pending.sqlite"))
    monkeypatch.setattr(settings, "checkpoints_db_path", str(tmp_path / "checkpoints.sqlite"))
    monkeypatch.setattr(settings, "trace_output_dir", str(tmp_path / "trace"))
    monkeypatch.setattr(settings, "analytics_reference_date", date(1995, 7, 1))
    monkeypatch.setattr(settings, "analytics_timezone", "UTC")
    monkeypatch.setattr(settings, "hitl_rows_threshold", 500000)

    monkeypatch.setattr(pending_store_mod, "_DEFAULT_STORE", store)
    monkeypatch.setattr(audit_logger_mod, "_default_audit_logger", audit)
    monkeypatch.setattr(db_connector, "_default_duckdb_connector", connector)
    monkeypatch.setattr(db_connector, "_last_reconnect_at", 0.0)
    monkeypatch.setattr(db_connector, "_last_reconnect_result", None)
    monkeypatch.setattr(
        "src.agents.control_pipeline.nodes.get_duckdb_connector",
        lambda: db_connector.get_duckdb_connector(),
    )

    recorder = _HarnessRecorder(executed_sqls=[])
    orig_exec = DuckDBConnector.execute_query

    def tracked_exec(self: DuckDBConnector, sql: str, timeout_seconds: int = 30):
        recorder.executed_sqls.append(sql)
        return orig_exec(self, sql, timeout_seconds=timeout_seconds)

    monkeypatch.setattr(DuckDBConnector, "execute_query", tracked_exec)

    try:
        yield SimpleNamespace(
            tmp_path=tmp_path,
            db_path=db_path,
            wal_path=Path(f"{db_path}.wal"),
            connector=connector,
            store=store,
            audit=audit,
            recorder=recorder,
            settings=settings,
        )
    finally:
        current = db_connector._default_duckdb_connector
        if current is not None and current not in opened:
            opened.append(current)
        for conn in opened:
            conn.close()
        db_connector._default_duckdb_connector = None


def _install_context_executing_agent(
    monkeypatch: pytest.MonkeyPatch,
    env: SimpleNamespace,
    preflight_handler: Callable[[str, dict[str, Any]], PreflightDecision],
) -> None:
    """Mock ONLY the LLM model boundaries; run real scope resolver, CAS binding & DuckDB execution."""

    def fake_preflight(question: str, **_kwargs: Any) -> PreflightDecision:
        env.recorder.preflight_calls += 1
        return preflight_handler(question, _kwargs)

    class _FakeAgent:
        async def ainvoke(self, input_state: dict[str, Any], config: Any = None, context: Any = None):
            env.recorder.supervisor_calls += 1
            session_id = input_state["session_id"]
            turn_id = context.turn_id if context else None
            bound = get_bound_turn_scope(session_id=session_id, turn_id=turn_id)
            env.recorder.seen_original_questions.append(
                (bound.original_question if bound else input_state.get("original_question")) or ""
            )
            raw_ctx = (
                bound.analysis_context if bound else None
            ) or input_state.get("analysis_context")
            env.recorder.seen_bound_hashes.append(
                raw_ctx.get("context_hash") if isinstance(raw_ctx, dict) else None
            )

            if raw_ctx is None:
                return {
                    "messages": [
                        AIMessage(
                            content="Xin chào! Tôi hỗ trợ phân tích 8 bảng TPC-H (orders, lineitem, customer, supplier, part, partsupp, nation, region)."
                        )
                    ]
                }

            ctx = AnalysisContext.model_validate(raw_ctx)
            sql = _build_sql_from_context(ctx)
            pipe = run_control_pipeline(
                sql=sql,
                user_context=context,
                session_id=session_id,
                question=ctx.original_question,
            )
            if pipe["status"] == "BLOCKED_HITL":
                from src.agents.analytics.query_budget import (
                    create_query_budget,
                    mark_attempt_waiting_approval,
                    pause_for_approval,
                    reserve_sql_attempt,
                    sha256_sql,
                )

                plan = AnalysisPlan(
                    plan_id="plan_1",
                    goal=ctx.original_question,
                    tasks=[
                        AnalysisTask(
                            task_id="task_1",
                            plan_id="plan_1",
                            description=ctx.original_question,
                            status="BLOCKED_HITL",
                        )
                    ],
                )
                pending_sql = pipe.get("sanitized_sql") or sql
                app_id = str(uuid.uuid4())
                turn_budget = input_state.get("query_budget") or create_query_budget(
                    session_id=session_id,
                    turn_id=turn_id,
                    owner_user_id=context.user_id,
                    execution_scope="chat_turn",
                    role=context.role.value,
                    policy_max_bytes=context.max_cost_bytes,
                )
                att, _ = reserve_sql_attempt(
                    turn_budget,
                    plan_id="plan_1",
                    task_id="task_1",
                    kind="primary",
                    sql=pending_sql,
                )
                assert att is not None
                mark_attempt_waiting_approval(
                    turn_budget,
                    att.attempt_id,
                    approval_id=app_id,
                    sanitized_sql=pending_sql,
                )
                pause_for_approval(
                    turn_budget,
                    approval_id=app_id,
                    approved_sql=pending_sql,
                    source_identity=db_connector.get_current_source_identity().model_dump(mode="json"),
                    context_hash=ctx.context_hash,
                )
                pending = PendingApproval(
                    approval_id=app_id,
                    session_id=session_id,
                    turn_id=turn_id,
                    task_id="task_1",
                    plan_id="plan_1",
                    sql=pending_sql,
                    reason=pipe.get("hitl_reason"),
                    estimated_bytes=pipe.get("bytes_scanned", 0),
                    estimated_rows=pipe.get("estimated_rows"),
                    tables_used=pipe.get("tables_used", []),
                    user_context=context,
                    source_identity=db_connector.get_current_source_identity().model_dump(mode="json"),
                    snapshot={
                        "snapshot_version": 1,
                        "question": input_state.get("question", ctx.original_question),
                        "original_question": ctx.original_question,
                        "analysis_context": raw_ctx,
                        "requirements": input_state.get("requirements") or [],
                        "context_hash": ctx.context_hash,
                        "source_identity": db_connector.get_current_source_identity().model_dump(mode="json"),
                        "business_reference_date": (
                            bound.business_reference_date if bound else None
                        ),
                        "analytics_timezone": (
                            bound.analytics_timezone if bound else "UTC"
                        ),
                        "requested_reference_turn_id": (
                            bound.requested_reference_turn_id if bound else None
                        ),
                        "resolved_reference_turn_id": (
                            bound.resolved_reference_turn_id if bound else None
                        ),
                        "analysis_mode": "DIRECT",
                        "reserved_attempt_id": att.attempt_id,
                        "approved_sql_hash": sha256_sql(pending_sql),
                        "query_budget": turn_budget.model_dump(mode="json"),
                        "plan": plan.model_dump(mode="json"),
                        "artifacts": [],
                    },
                )
                env.store.save(pending)
                return {
                    "messages": [
                        AIMessage(
                            content=(
                                f"⚠️ HITL Required\n- Lý do: {pipe.get('hitl_reason')}\n"
                                f"- Dung lượng quét ước tính: {pipe.get('bytes_scanned', 0)}\n"
                                f"- Câu lệnh: {pending.sql}"
                            )
                        )
                    ]
                }

            from src.agents.analytics.query_budget import (
                commit_sql_dispatch,
                complete_sql_attempt,
                create_query_budget,
                reserve_sql_attempt,
            )

            executed_sql = pipe.get("sanitized_sql") or sql
            turn_budget = input_state.get("query_budget") or create_query_budget(
                session_id=session_id,
                turn_id=turn_id,
                owner_user_id=context.user_id,
                execution_scope="chat_turn",
            )
            attempt, reason = reserve_sql_attempt(
                turn_budget, plan_id="plan_1", task_id="task_1", kind="primary", sql=executed_sql
            )
            assert attempt is not None, reason
            dispatched, reason = commit_sql_dispatch(
                turn_budget, attempt.attempt_id, sanitized_sql=executed_sql
            )
            assert dispatched, reason
            assert complete_sql_attempt(
                turn_budget, attempt.attempt_id,
                status="completed" if pipe["status"] == "SUCCESS" else "failed", duration_ms=0,
            )
            artifact = QueryArtifact(
                task_id="task_1",
                attempt_id=attempt.attempt_id,
                sql=executed_sql,
                status=pipe["status"],
                data=pipe.get("data") or [],
                columns=pipe.get("columns") or [],
                row_count=pipe.get("row_count", 0),
                execution_time_ms=pipe.get("execution_time_ms", 0.0),
                tables_used=pipe.get("tables_used", []),
                columns_used=pipe.get("columns_used", []),
                data_schema_version=pipe.get("data_schema_version"),
                data_encoding=pipe.get("data_encoding"),
                column_types=pipe.get("column_types") or {},
                error_message=pipe.get("error_message"),
            )
            direct = (
                f"Đã hoàn tất truy vấn ({len(artifact.data)} dòng)."
                if pipe["status"] == "SUCCESS"
                else (pipe.get("error_message") or "Truy vấn không thành công.")
            )
            pkg = {
                "status": "COMPLETED" if pipe["status"] == "SUCCESS" else "FAILED",
                "direct_answer": direct,
                "artifacts": [
                    {
                        "type": "table",
                        "task_id": "task_1",
                        "title": "Kết quả phân tích",
                        "columns": artifact.columns,
                        "rows": artifact.data,
                        "total_row_count": artifact.row_count,
                        "data_schema_version": artifact.data_schema_version,
                        "data_encoding": artifact.data_encoding,
                        "column_types": dict(artifact.column_types),
                    }
                ],
                "executed_queries": [{"task_id": "task_1", "sql": artifact.sql}],
            }
            save_session_analytics(
                session_id,
                {
                    "response_package": pkg,
                    "artifacts": [artifact],
                    "status": pkg["status"],
                    "sql": artifact.sql,
                    "data": artifact.data,
                    "columns": artifact.columns,
                    "data_schema_version": artifact.data_schema_version,
                    "data_encoding": artifact.data_encoding,
                    "column_types": dict(artifact.column_types),
                },
            )
            return {
                "messages": [AIMessage(content=direct)],
                "response_package": pkg,
                "artifacts": [artifact],
            }

    class _SynthRunner:
        async def ainvoke(self, *_args: Any, **_kwargs: Any) -> SynthesisDecision:
            return SynthesisDecision(
                direct_answer="Đã hoàn tất truy vấn sau phê duyệt.",
                detailed_insight=[],
                selected_artifacts=[
                    ArtifactSpec(
                        artifact_type="table",
                        target_task_id="task_1",
                        table_title="Kết quả phê duyệt",
                    )
                ],
            )

    class _SynthModel:
        def with_structured_output(self, _schema: Any) -> _SynthRunner:
            return _SynthRunner()

    fake_agent = _FakeAgent()
    monkeypatch.setattr(supervisor_mod, "evaluate_input_preflight", fake_preflight)
    monkeypatch.setattr(
        supervisor_mod, "get_supervisor_agent_singleton", lambda checkpointer=None: fake_agent
    )
    monkeypatch.setattr(
        supervisor_mod, "create_text2sql_supervisor", lambda checkpointer=None, **kw: fake_agent
    )
    monkeypatch.setattr(ResponseSynthesizer, "_get_model", lambda self: _SynthModel())


async def _create_conv(client: AsyncClient, headers: dict[str, str]) -> str:
    resp = await client.post("/api/v1/conversations", json={}, headers=headers)
    assert resp.status_code == 201
    return resp.json()["id"]


async def _ask(
    client: AsyncClient,
    headers: dict[str, str],
    session_id: str,
    question: str,
    *,
    turn_id: str | None = None,
    reference_turn_id: str | None = "__omit__",
) -> Any:
    payload: dict[str, Any] = {
        "session_id": session_id,
        "turn_id": turn_id or str(uuid.uuid4()),
        "question": question,
    }
    if reference_turn_id != "__omit__":
        payload["reference_turn_id"] = reference_turn_id
    return await client.post("/api/v1/query/ask", json=payload, headers=headers)


@pytest.mark.asyncio
async def test_grouped_revenue_followup_retains_scope_after_api_reload(
    g2_env: SimpleNamespace,
    api_headers: Callable[[str], Awaitable[dict[str, str]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The persisted regional breakdown must not restrict an overall decomposition."""
    original_sql_builder = _build_sql_from_context

    def fixture_sql(ctx: AnalysisContext) -> str:
        if ctx.dimensions != ["customer_region"]:
            return original_sql_builder(ctx)
        return """
            SELECT r.r_name, o.o_orderdate,
              SUM(l.l_extendedprice * (1 - l.l_discount)) AS net_revenue
            FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey
            JOIN customer c ON o.o_custkey = c.c_custkey
            JOIN nation n ON c.c_nationkey = n.n_nationkey
            JOIN region r ON n.n_regionkey = r.r_regionkey
            WHERE o.o_orderdate >= DATE '1995-04-01' AND o.o_orderdate < DATE '1995-05-01'
              AND c.c_mktsegment = 'BUILDING'
            GROUP BY r.r_name, o.o_orderdate
        """

    monkeypatch.setitem(globals(), "_build_sql_from_context", fixture_sql)

    def preflight(q: str, _kwargs: dict[str, Any]) -> PreflightDecision:
        if "khu vực khách hàng" in q:
            return _make_preflight_decision(AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="net_revenue")], dimensions=["customer_region"],
                filters=[FilterDraft(column="customer_segment", value="BUILDING")],
                period=PeriodDraft(start="1995-04-01", end_exclusive="1995-05-01", grain="month"),
                baseline=BaselineDraft(kind="previous_period"), date_role="order_date",
            ))
        return _make_preflight_decision(AnalysisIntentDraft(scope_action="inherit"))

    _install_context_executing_agent(monkeypatch, g2_env, preflight)
    headers = await api_headers("Analyst")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        session = await _create_conv(client, headers)
        first = await _ask(
            client, headers, session,
            "So doanh thu tháng 4/1995 với tháng 3/1995 theo khu vực khách hàng và bình quân ngày",
        )
        assert first.status_code == 200
        prior = first.json()
        assert prior["status"] == "COMPLETED", prior
        assert prior["analysis_context"]["dimensions"] == ["customer_region"]
        clear_session_analytics(session)
        assert (await client.get(f"/api/v1/conversations/{session}", headers=headers)).status_code == 200
        second = await _ask(client, headers, session, "Mức thay đổi do số đơn hay giá trị bình quân mỗi đơn?")
        assert second.status_code == 200
        result = second.json()
        assert result["status"] == "COMPLETED", result
        context = result["analysis_context"]
        assert result["metadata"]["resolved_reference_turn_id"] == prior["turn_id"]
        assert context["dimensions"] == [] and context["time_grain"] is None
        assert context["filters"] == prior["analysis_context"]["filters"]
        assert context["period"] == prior["analysis_context"]["period"]
        assert context["baseline"] == prior["analysis_context"]["baseline"]
        assert {m["metric_id"] for m in context["metrics"]} == {
            "net_revenue", "order_count", "average_order_value",
        }


# ---------------------------------------------------------------------------
# 1. End-to-end API chain + reload + DuckDB numeric semantics
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_g2_api_chain_reload_machinery_february_clear_executes_duckdb(
    g2_env: SimpleNamespace,
    api_headers: Callable[[str], Awaitable[dict[str, str]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _preflight(q: str, _kw: dict[str, Any]) -> PreflightDecision:
        if "1/1995" in q:
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    metrics=[MetricDraft(metric_ref="net_revenue")],
                    period=PeriodDraft(
                        kind="range",
                        start="1995-01-01",
                        end_exclusive="1995-02-01",
                        grain="month",
                    ),
                )
            )
        if "MACHINERY" in q:
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    scope_action="inherit",
                    filters=[
                        FilterDraft(
                            column="customer_segment", operator="eq", value="MACHINERY"
                        )
                    ],
                )
            )
        if "2/1995" in q:
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    scope_action="inherit",
                    period=PeriodDraft(
                        kind="range",
                        start="1995-02-01",
                        end_exclusive="1995-03-01",
                        grain="month",
                    ),
                )
            )
        return _make_preflight_decision(
            AnalysisIntentDraft(
                scope_action="inherit",
                clear_filter_columns=["customer_segment"],
            )
        )

    _install_context_executing_agent(monkeypatch, g2_env, _preflight)
    headers = await api_headers("Analyst")

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        conv_id = await _create_conv(client, headers)

        # Turn 1: January 1995 net revenue
        r1 = await _ask(client, headers, conv_id, "Doanh thu thuần tháng 1/1995 là bao nhiêu?")
        assert r1.status_code == 200
        p1 = r1.json()
        assert p1["status"] == "COMPLETED"
        assert not (p1.get("metadata") or {}).get("projection_restricted"), p1.get("metadata")
        assert p1["analysis_context"]["period"]["start"] == "1995-01-01"
        assert p1["metadata"]["requested_reference_turn_id"] is None
        assert p1["metadata"]["resolved_reference_turn_id"] is None
        assert "1995-01-01" in p1["sql"] and "1995-02-01" in p1["sql"]
        assert "MACHINERY" not in p1["sql"]
        jan_val = Decimal(str(p1["data"][0]["net_revenue"]))

        # Simulate reload + clearing in-memory analytics cache
        clear_session_analytics(conv_id)
        reloaded = await client.get(f"/api/v1/conversations/{conv_id}", headers=headers)
        assert reloaded.status_code == 200
        turn1_uuid = p1["turn_id"]

        # Turn 2: Implicit follow-up filtering MACHINERY (never adding c_mktsegment to GROUP BY)
        r2 = await _ask(client, headers, conv_id, "Vẫn kỳ đó, chỉ lọc MACHINERY")
        assert r2.status_code == 200
        p2 = r2.json()
        assert p2["status"] == "COMPLETED"
        assert p2["metadata"]["requested_reference_turn_id"] is None
        assert p2["metadata"]["resolved_reference_turn_id"] == turn1_uuid
        assert p2["analysis_context"]["dimensions"] == []
        assert "1995-01-01" in p2["sql"] and "c_mktsegment = 'MACHINERY'" in p2["sql"]
        assert "GROUP BY" not in p2["sql"].upper()
        jan_mach_val = Decimal(str(p2["data"][0]["net_revenue"]))
        assert jan_mach_val > Decimal(0) and jan_mach_val < jan_val

        # Turn 3: Override period -> Feb 1995, retain net_revenue + MACHINERY
        r3 = await _ask(client, headers, conv_id, "Đổi sang tháng 2/1995")
        assert r3.status_code == 200
        p3 = r3.json()
        assert p3["metadata"]["resolved_reference_turn_id"] == p2["turn_id"]
        assert "1995-02-01" in p3["sql"] and "1995-03-01" in p3["sql"]
        assert "c_mktsegment = 'MACHINERY'" in p3["sql"]
        feb_mach_val = Decimal(str(p3["data"][0]["net_revenue"]))

        # Turn 4: Clear segment filter, keep Feb 1995
        r4 = await _ask(client, headers, conv_id, "Bỏ bộ lọc phân khúc")
        assert r4.status_code == 200
        p4 = r4.json()
        assert p4["metadata"]["resolved_reference_turn_id"] == p3["turn_id"]
        assert "1995-02-01" in p4["sql"] and "c_mktsegment" not in p4["sql"]
        feb_full_val = Decimal(str(p4["data"][0]["net_revenue"]))
        assert feb_full_val > feb_mach_val


# ---------------------------------------------------------------------------
# 2. Eligible chain heads, explicit ancestor ref, two heads, ERROR non-supersession & invalid ref
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_g2_chain_heads_supersession_explicit_ancestor_and_invalid_reference_fails_closed(
    g2_env: SimpleNamespace,
    api_headers: Callable[[str], Awaitable[dict[str, str]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _preflight(q: str, _kw: dict[str, Any]) -> PreflightDecision:
        if q.startswith("S1:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    metrics=[MetricDraft(metric_ref="net_revenue")],
                    period=PeriodDraft(
                        kind="range",
                        start="1995-01-01",
                        end_exclusive="1995-02-01",
                        grain="month",
                    ),
                )
            )
        if q.startswith("S2:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    scope_action="inherit",
                    period=PeriodDraft(
                        kind="range",
                        start="1995-02-01",
                        end_exclusive="1995-03-01",
                        grain="month",
                    ),
                )
            )
        if q.startswith("ERR:"):
            return _make_preflight_decision(
                None, decision=PreflightDecisionType.ERROR, error_code="PROVIDER_TIMEOUT"
            )
        if q.startswith("ANC:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    scope_action="inherit",
                    filters=[
                        FilterDraft(column="customer_segment", operator="eq", value="AUTOMOBILE")
                    ],
                )
            )
        if q.startswith("AMBIG:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    scope_action="inherit",
                    filters=[
                        FilterDraft(column="customer_segment", operator="eq", value="BUILDING")
                    ],
                )
            )
        # Standalone self-contained question ignores competing multi-head history
        return _make_preflight_decision(
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="order_count")],
                period=PeriodDraft(
                    kind="range",
                    start="1995-03-01",
                    end_exclusive="1995-04-01",
                    grain="month",
                ),
            )
        )

    _install_context_executing_agent(monkeypatch, g2_env, _preflight)
    headers_a = await api_headers("Analyst")
    headers_b = await api_headers("Analyst")

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        conv_a = await _create_conv(client, headers_a)
        conv_other = await _create_conv(client, headers_a)
        conv_b = await _create_conv(client, headers_b)

        t1 = (await _ask(client, headers_a, conv_a, "S1: Doanh thu T1/1995")).json()["turn_id"]
        t2 = (await _ask(client, headers_a, conv_a, "S2: Sang T2/1995")).json()["turn_id"]

        # Error turn must NOT supersede valid head T2
        err_resp = await _ask(client, headers_a, conv_a, "ERR: provider fails")
        assert err_resp.status_code == 200 and err_resp.json()["status"] == "ERROR"
        t_err = err_resp.json()["turn_id"]

        # Explicit ancestor T1 still allowed after revalidation, creates second head (T2 & T5)
        r_anc = await _ask(
            client, headers_a, conv_a, "ANC: Nhánh từ T1 lọc AUTOMOBILE", reference_turn_id=t1
        )
        assert r_anc.status_code == 200
        p_anc = r_anc.json()
        assert p_anc["status"] == "COMPLETED"
        assert p_anc["metadata"]["requested_reference_turn_id"] == t1
        assert p_anc["metadata"]["resolved_reference_turn_id"] == t1
        assert "1995-01-01" in p_anc["sql"] and "AUTOMOBILE" in p_anc["sql"]

        # Two independent chain heads (Feb head t2 vs Jan/AUTOMOBILE head t5) -> clarification with 0 SQL
        sql_before_ambig = len(g2_env.recorder.executed_sqls)
        r_ambig = await _ask(client, headers_a, conv_a, "AMBIG: Còn phân khúc BUILDING?")
        assert r_ambig.status_code == 200
        p_ambig = r_ambig.json()
        assert p_ambig["status"] == "CLARIFICATION_REQUIRED"
        assert p_ambig["metadata"].get("resolved_reference_turn_id") is None
        assert len(p_ambig["suggested_options"]) == 2
        assert len(g2_env.recorder.executed_sqls) == sql_before_ambig

        # Standalone self-contained turn succeeds independently without being blocked by 2 heads!
        r_solo = await _ask(client, headers_a, conv_a, "SOLO: Tổng số đơn tháng 3/1995")
        assert r_solo.status_code == 200
        assert r_solo.json()["status"] == "COMPLETED"
        assert r_solo.json()["metadata"]["resolved_reference_turn_id"] is None
        assert "1995-03-01" in r_solo.json()["sql"]

        # Invalid explicit references: unknown UUID, ERROR turn, cross-chat, cross-owner -> no fallback, 0 SQL
        sql_before_invalid = len(g2_env.recorder.executed_sqls)
        r_unknown = await _ask(
            client, headers_a, conv_a, "S2: Sang T2", reference_turn_id=str(uuid.uuid4())
        )
        r_err_ref = await _ask(client, headers_a, conv_a, "S2: Sang T2", reference_turn_id=t_err)
        r_cross_chat = await _ask(
            client, headers_a, conv_other, "S2: Sang T2", reference_turn_id=t2
        )
        r_cross_owner = await _ask(
            client, headers_b, conv_b, "S2: Sang T2", reference_turn_id=t2
        )
        assert r_unknown.status_code == 422
        assert r_err_ref.status_code == 422
        assert r_cross_chat.status_code == 422
        assert r_cross_owner.status_code == 422
        assert len(g2_env.recorder.executed_sqls) == sql_before_invalid


# ---------------------------------------------------------------------------
# 3. §2.2 Merge matrix, §2.3.1 open comparative investigation, & clarification resume
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_g2_merge_matrix_dimensions_metrics_snapshot_baseline_sort_reset_set_clear(
    g2_env: SimpleNamespace,
    api_headers: Callable[[str], Awaitable[dict[str, str]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _preflight(q: str, _kw: dict[str, Any]) -> PreflightDecision:
        if q.startswith("BASE_SUPPLIER:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    metrics=[MetricDraft(metric_ref="net_revenue")],
                    period=PeriodDraft(
                        kind="range",
                        start="1995-01-01",
                        end_exclusive="1995-02-01",
                        grain="month",
                    ),
                    dimensions=["supplier"],
                    sort=SortDraft(by="net_revenue", direction="desc", tie_breaker="supplier"),
                    top_n=5,
                )
            )
        if q.startswith("SWAP_DIM:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    scope_action="inherit",
                    dimensions=["ship_mode"],
                )
            )
        if q.startswith("FLIP_ASC:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    scope_action="inherit",
                    sort=SortDraft(by="net_revenue", direction="asc"),
                )
            )
        if q.startswith("COMPARE_PREV:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    scope_action="inherit",
                    baseline=BaselineDraft(kind="previous_period"),
                ),
                analysis_mode="MULTI_STEP",
            )
        if q.startswith("SNAPSHOT_HIST:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    scope_action="inherit",
                    metrics=[MetricDraft(metric_ref="inventory_value")],
                )
            )
        if q.startswith("LATE_EXPLICIT_SHIP:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    metrics=[MetricDraft(metric_ref="late_delivery_rate")],
                    period=PeriodDraft(
                        kind="range",
                        start="1995-01-01",
                        end_exclusive="1995-04-01",
                        grain="quarter",
                    ),
                    date_role="ship_date",
                    dimensions=["supplier"],
                    sample_floor=SampleFloorDraft(
                        metric_or_column="line_count", operator="gte", min_count=5
                    ),
                )
            )
        if q.startswith("SWAP_TO_ORDERS:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    scope_action="inherit",
                    metrics=[MetricDraft(metric_ref="order_count")],
                )
            )
        if q.startswith("AOV_FILTERED:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    metrics=[MetricDraft(metric_ref="average_order_value")],
                    period=PeriodDraft(
                        kind="range",
                        start="1995-01-01",
                        end_exclusive="1995-02-01",
                        grain="month",
                    ),
                    dimensions=["customer_segment"],
                )
            )
        if q.startswith("SET_AND_CLEAR:"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    metrics=[MetricDraft(metric_ref="net_revenue")],
                    period=PeriodDraft(
                        kind="range",
                        start="1995-01-01",
                        end_exclusive="1995-02-01",
                        grain="month",
                    ),
                    clear_fields=["period"],
                )
            )
        # RESET_NEW_MISSING
        return _make_preflight_decision(
            AnalysisIntentDraft(
                scope_action="reset",
                metrics=[MetricDraft(metric_ref="order_count")],
                missing_user_inputs=["period"],
            )
        )

    _install_context_executing_agent(monkeypatch, g2_env, _preflight)
    headers = await api_headers("Analyst")

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        # Chain A: supplier top 5 -> swap to ship_mode (drops supplier tie_breaker) -> flip ASC -> snapshot ask (0 SQL) -> reset missing period
        conv_a = await _create_conv(client, headers)
        r1 = await _ask(client, headers, conv_a, "BASE_SUPPLIER: Top 5 doanh thu cao nhất theo nhà cung cấp T1/1995")
        assert r1.status_code == 200 and r1.json()["analysis_context"]["sort"]["tie_breaker"] == "supplier.s_name"

        r2 = await _ask(client, headers, conv_a, "SWAP_DIM: Theo phương thức vận chuyển thay vì nhà cung cấp")
        p2 = r2.json()
        assert p2["status"] == "COMPLETED"
        assert p2["analysis_context"]["dimensions"] == ["lineitem.l_shipmode"]
        assert p2["analysis_context"]["sort"]["tie_breaker"] is None
        assert p2["analysis_context"]["top_n"] == 5
        assert "l_shipmode" in p2["sql"] and "LIMIT 5" in p2["sql"]

        r3 = await _ask(client, headers, conv_a, "FLIP_ASC: Cho thấp nhất")
        p3 = r3.json()
        assert p3["analysis_context"]["sort"]["direction"] == "asc"
        assert p3["analysis_context"]["top_n"] == 5
        assert "ASC LIMIT 5" in p3["sql"]

        r4 = await _ask(client, headers, conv_a, "COMPARE_PREV: So với tháng trước")
        p4 = r4.json()
        assert p4["analysis_context"]["baseline"]["kind"] == "previous_period"
        assert p4["analysis_context"]["baseline"]["start"] == "1994-12-01"
        assert "Ghi chú:" in p4["final_answer"]

        sql_count = len(g2_env.recorder.executed_sqls)
        r5 = await _ask(client, headers, conv_a, "SNAPSHOT_HIST: Tồn kho ở thời điểm đó")
        assert r5.json()["status"] == "CLARIFICATION_REQUIRED"
        assert "snapshot" in (r5.json()["clarification_question"] or "").lower()
        assert len(g2_env.recorder.executed_sqls) == sql_count

        r_reset = await _ask(client, headers, conv_a, "RESET_NEW_MISSING: Bắt đầu phân tích khác: tính số đơn")
        assert r_reset.json()["status"] == "COMPLETED"

        # Chain B: explicit date_role + line_count floor -> swap to order_count blocks incompatible line_count floor (0 SQL)
        conv_b = await _create_conv(client, headers)
        rb1 = await _ask(client, headers, conv_b, "LATE_EXPLICIT_SHIP: Tỷ lệ giao trễ Q1/1995 theo ship date >= 100 dòng")
        rb1_j = rb1.json()
        assert rb1_j["analysis_context"] is not None, f"{rb1_j.get('status')} | {rb1_j.get('error')} | {rb1_j.get('clarification_question')}"
        assert rb1_j["analysis_context"]["date_role"] == "ship_date"
        assert rb1.json()["analysis_context"]["field_provenance"]["date_role"] == "explicit"
        assert "l_shipdate" in rb1.json()["sql"]

        sql_count_b = len(g2_env.recorder.executed_sqls)
        rb2 = await _ask(client, headers, conv_b, "SWAP_TO_ORDERS: Tính số đơn thay vì tỷ lệ giao trễ")
        assert rb2.json()["status"] == "CLARIFICATION_REQUIRED"
        assert len(g2_env.recorder.executed_sqls) == sql_count_b

        # Chain C: AOV assumption disclosed before conclusion + set/clear conflict 0 SQL
        conv_c = await _create_conv(client, headers)
        rc1 = await _ask(client, headers, conv_c, "AOV_FILTERED: Giá trị đơn hàng TB theo phân khúc T1/1995")
        assert "Ghi chú:" in rc1.json()["final_answer"]
        assert any(
            a["field"] == "metrics" and "AOV" in a["message"]
            for a in rc1.json()["analysis_context"]["assumptions"]
        )
        sql_before_sc = len(g2_env.recorder.executed_sqls)
        rc_err = await _ask(client, headers, conv_c, "SET_AND_CLEAR: test")
        assert rc_err.json()["status"] == "ERROR"
        assert len(g2_env.recorder.executed_sqls) == sql_before_sc


@pytest.mark.asyncio
async def test_g2_clarification_pending_draft_and_open_comparative_investigation(
    g2_env: SimpleNamespace,
    api_headers: Callable[[str], Awaitable[dict[str, str]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _preflight(q: str, _kw: dict[str, Any]) -> PreflightDecision:
        if q == "Doanh thu tụt, xem giúp tôi":
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    metrics=[MetricDraft(metric_ref="net_revenue")],
                    missing_user_inputs=["period"],
                ),
                needs_clarification=True,
                clarification_question="Bạn muốn phân tích doanh thu trong tháng/quý/năm nào?",
            )
        if q == "Tháng 1/1995":
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    period=PeriodDraft(
                        kind="range",
                        start="1995-01-01",
                        end_exclusive="1995-02-01",
                        grain="month",
                    ),
                )
            )
        # LLM flags needs_clarification=True for missing dimension, but backend resolves open investigation cleanly
        return _make_preflight_decision(
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=PeriodDraft(
                    kind="range",
                    start="1995-04-01",
                    end_exclusive="1995-05-01",
                    grain="month",
                ),
                baseline=BaselineDraft(kind="previous_period"),
                missing_user_inputs=["dimensions"],
            ),
            needs_clarification=True,
            clarification_question="Bạn muốn xem theo chiều nào?",
            analysis_mode="MULTI_STEP",
        )

    _install_context_executing_agent(monkeypatch, g2_env, _preflight)
    headers = await api_headers("Analyst")

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        conv_1 = await _create_conv(client, headers)
        r_miss = await _ask(client, headers, conv_1, "Doanh thu tụt, xem giúp tôi")
        assert r_miss.json()["status"] == "CLARIFICATION_REQUIRED"
        assert len(g2_env.recorder.executed_sqls) == 0

        r_reply = await _ask(client, headers, conv_1, "Tháng 1/1995")
        p_reply = r_reply.json()
        assert p_reply["status"] == "COMPLETED"
        assert p_reply["analysis_context"]["metrics"][0]["metric_id"] == "net_revenue"
        assert "1995-01-01" in p_reply["sql"]

        # Open comparative investigation must NOT be blocked merely because dimension is omitted
        conv_2 = await _create_conv(client, headers)
        r_open = await _ask(client, headers, conv_2, "Tháng 4/1995 doanh thu thuần giảm, tìm nguyên nhân")
        p_open = r_open.json()
        assert p_open["status"] == "COMPLETED"
        assert p_open["analysis_context"]["baseline"]["kind"] == "previous_period"
        assert p_open["analysis_context"]["baseline"]["start"] == "1995-03-01"
        assert p_open["analysis_context"]["baseline_reason"]
        assert "Ghi chú:" in p_open["final_answer"]


# ---------------------------------------------------------------------------
# 4. Non-SQL greeting / metadata, all_available, entity snapshot, clock, leap year & source WAL
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_g2_non_sql_all_history_entity_snapshot_clock_timezone_and_wal_invalidation(
    g2_env: SimpleNamespace,
    api_headers: Callable[[str], Awaitable[dict[str, str]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Settings timezone fail-fast check
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            analytics_timezone="Mars/Olympus_Mons",
        )
    # Non-UTC ZoneInfo either validates (when tzdata is present) or fails fast clearly (when tzdata is absent on Windows)
    try:
        ZoneInfo("Asia/Ho_Chi_Minh")
        expected_tz = "Asia/Ho_Chi_Minh"
        assert Settings(_env_file=None, analytics_timezone="Asia/Ho_Chi_Minh").analytics_timezone == "Asia/Ho_Chi_Minh"
    except ZoneInfoNotFoundError:
        with pytest.raises(ValidationError):
            Settings(_env_file=None, analytics_timezone="Asia/Ho_Chi_Minh")
        expected_tz = "UTC"

    monkeypatch.setattr(g2_env.settings, "analytics_reference_date", date(2026, 6, 15))
    monkeypatch.setattr(g2_env.settings, "analytics_timezone", expected_tz)

    def _preflight(q: str, _kw: dict[str, Any]) -> PreflightDecision:
        if q == "Xin chào":
            return _make_preflight_decision(
                AnalysisIntentDraft(interaction_kind="greeting")
            )
        if q == "Toàn bộ lịch sử":
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    metrics=[MetricDraft(metric_ref="net_revenue")],
                    period=PeriodDraft(kind="all_available"),
                )
            )
        if q == "Có bao nhiêu nhà cung cấp?":
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    metrics=[
                        MetricDraft(
                            expression="COUNT(DISTINCT s_suppkey)",
                            label="supplier_count",
                        )
                    ],
                )
            )
        if q == "Tháng này doanh thu bao nhiêu?":
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    metrics=[MetricDraft(metric_ref="net_revenue")],
                    period=PeriodDraft(
                        kind="relative", relative_unit="month", relative_offset=0
                    ),
                )
            )
        return _make_preflight_decision(
            AnalysisIntentDraft(
                scope_action="inherit",
                filters=[FilterDraft(column="customer_segment", operator="eq", value="FURNITURE")],
            )
        )

    _install_context_executing_agent(monkeypatch, g2_env, _preflight)
    headers = await api_headers("Analyst")

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        conv = await _create_conv(client, headers)

        r_greet = await _ask(client, headers, conv, "Xin chào")
        assert r_greet.json()["status"] == "COMPLETED"
        assert len(g2_env.recorder.executed_sqls) == 0

        r_all = await _ask(client, headers, conv, "Toàn bộ lịch sử")
        assert r_all.json()["analysis_context"]["period"]["kind"] == "all_available"
        assert "WHERE" not in r_all.json()["sql"]

        r_cnt = await _ask(client, headers, conv, "Có bao nhiêu nhà cung cấp?")
        assert r_cnt.json()["analysis_context"]["date_role"] == "snapshot"
        assert r_cnt.json()["analysis_context"]["period"] is None
        assert "s_suppkey" in r_cnt.json()["sql"]
        assert Decimal(str(next(iter(r_cnt.json()["data"][0].values())))) > Decimal(0)

        # Relative date uses analytics_reference_date 2026-06-15 -> NEVER mapped to 1995!
        r_rel = await _ask(client, headers, conv, "Tháng này doanh thu bao nhiêu?")
        p_rel = r_rel.json()
        assert p_rel["status"] == "COMPLETED", f"{p_rel.get('status')} | {p_rel.get('error')} | {p_rel.get('clarification_question')}"
        assert p_rel["analysis_context"]["period"]["start"] == "2026-06-01"
        assert p_rel["analysis_context"]["period"]["end_exclusive"] == "2026-07-01"
        assert p_rel["metadata"]["analytics_timezone"] == expected_tz
        assert "2026-06-01" in p_rel["sql"] and "1995" not in p_rel["sql"]

        # Non-empty DuckDB WAL file invalidates subsequent implicit/explicit reuse
        g2_env.wal_path.write_bytes(b"active-wal-bytes")
        sql_before_wal = len(g2_env.recorder.executed_sqls)
        r_after_wal = await _ask(
            client, headers, conv, "Lọc FURNITURE", reference_turn_id=p_rel["turn_id"]
        )
        assert r_after_wal.status_code == 200, r_after_wal.text
        assert r_after_wal.json()["status"] == "CLARIFICATION_REQUIRED"
        assert len(g2_env.recorder.executed_sqls) == sql_before_wal
        g2_env.wal_path.unlink(missing_ok=True)


# ---------------------------------------------------------------------------
# 5. Replay, 409 TURN_ID_CONFLICT, CAS bind failure, concurrency, HITL & RBAC projection
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_g2_replay_409_conflict_cas_failure_and_concurrent_sessions(
    g2_env: SimpleNamespace,
    api_headers: Callable[[str], Awaitable[dict[str, str]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _preflight(q: str, _kw: dict[str, Any]) -> PreflightDecision:
        seg = "MACHINERY" if "MACHINERY" in q else "BUILDING"
        return _make_preflight_decision(
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=PeriodDraft(
                    kind="range",
                    start="1995-01-01",
                    end_exclusive="1995-02-01",
                    grain="month",
                ),
                filters=[FilterDraft(column="customer_segment", operator="eq", value=seg)],
            )
        )

    _install_context_executing_agent(monkeypatch, g2_env, _preflight)
    headers_1 = await api_headers("Analyst")
    headers_2 = await api_headers("Analyst")

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        conv1 = await _create_conv(client, headers_1)
        conv2 = await _create_conv(client, headers_2)

        turn1_id = str(uuid.uuid4())
        r1 = await _ask(client, headers_1, conv1, "Doanh thu MACHINERY T1/1995", turn_id=turn1_id)
        assert r1.status_code == 200
        calls_after_r1 = (g2_env.recorder.preflight_calls, len(g2_env.recorder.executed_sqls))

        # Identical replay with omitted reference_turn_id (normalized to None) or explicit None -> cached 0 LLM/SQL
        r1_replay = await _ask(
            client,
            headers_1,
            conv1,
            "Doanh thu MACHINERY T1/1995",
            turn_id=turn1_id,
            reference_turn_id=None,
        )
        assert r1_replay.status_code == 200
        assert (
            g2_env.recorder.preflight_calls,
            len(g2_env.recorder.executed_sqls),
        ) == calls_after_r1

        # Same turn_id with changed reference_turn_id -> 409 TURN_ID_CONFLICT before model/SQL
        r1_conflict = await _ask(
            client,
            headers_1,
            conv1,
            "Doanh thu MACHINERY T1/1995",
            turn_id=turn1_id,
            reference_turn_id=turn1_id,
        )
        assert r1_conflict.status_code == 409
        assert r1_conflict.json()["detail"]["code"] == "TURN_ID_CONFLICT"
        assert (
            g2_env.recorder.preflight_calls,
            len(g2_env.recorder.executed_sqls),
        ) == calls_after_r1

        # Concurrent two-session isolation (distinct ContextVar/TurnScopeBinding per coroutine)
        res_pair = await asyncio.gather(
            _ask(client, headers_1, conv1, "Doanh thu MACHINERY T1/1995"),
            _ask(client, headers_2, conv2, "Doanh thu BUILDING T1/1995"),
        )
        assert res_pair[0].status_code == 200 and res_pair[1].status_code == 200
        assert "MACHINERY" in res_pair[0].json()["sql"]
        assert "BUILDING" in res_pair[1].json()["sql"]
        assert res_pair[0].json()["data"] != res_pair[1].json()["data"]

        # Simulated CAS bind commit failure -> 503 and ZERO SQL dispatched
        sql_before_cas = len(g2_env.recorder.executed_sqls)
        orig_factory = get_session_factory

        def _failing_on_bind():
            real_factory = orig_factory()

            class _Proxy:
                def __init__(self) -> None:
                    self._ctx = None

                async def __aenter__(self):
                    self._ctx = real_factory()
                    sess = await self._ctx.__aenter__()
                    orig_commit = sess.commit

                    async def _maybe_fail():
                        # Trigger failure only if assistant row already carries _resolution in this session
                        if any("_resolution" in (getattr(obj, "metadata_json", {}) or {}) for obj in sess.dirty):
                            raise sqlite3.OperationalError("simulated CAS bind failure")
                        return await orig_commit()

                    monkeypatch.setattr(sess, "commit", _maybe_fail)
                    return sess

                async def __aexit__(self, exc_type, exc, tb):
                    return await self._ctx.__aexit__(exc_type, exc, tb)

            return lambda: _Proxy()

        monkeypatch.setattr(query_route, "get_session_factory", _failing_on_bind)
        r_cas = await _ask(client, headers_1, conv1, "Doanh thu BUILDING T1/1995")
        monkeypatch.setattr(query_route, "get_session_factory", orig_factory)
        assert r_cas.status_code == 503
        assert len(g2_env.recorder.executed_sqls) == sql_before_cas


@pytest.mark.asyncio
async def test_g2_hitl_invalidation_discard_checkpoint_and_downgraded_projection(
    g2_env: SimpleNamespace,
    api_headers: Callable[[str], Awaitable[dict[str, str]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _preflight(q: str, _kw: dict[str, Any]) -> PreflightDecision:
        if "PII" in q:
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    metrics=[
                        MetricDraft(
                            expression="MAX(c_acctbal)",
                            label="max_acctbal",
                        )
                    ],
                    date_role="order_date",
                    period=PeriodDraft(
                        kind="range",
                        start="1995-01-01",
                        end_exclusive="1995-02-01",
                        grain="month",
                    ),
                )
            )
        if q.startswith("FOLLOW_AFTER_CANCEL"):
            return _make_preflight_decision(
                AnalysisIntentDraft(
                    scope_action="inherit",
                    filters=[FilterDraft(column="customer_segment", operator="eq", value="MACHINERY")],
                )
            )
        return _make_preflight_decision(
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=PeriodDraft(
                    kind="range",
                    start="1995-01-01",
                    end_exclusive="1995-02-01",
                    grain="month",
                ),
            )
        )

    _install_context_executing_agent(monkeypatch, g2_env, _preflight)
    headers_admin = await api_headers("Admin")

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        # 1. Valid HITL execution: executes once + preserves context & typed-v1
        g2_env.settings.hitl_rows_threshold = 0
        conv = await _create_conv(client, headers_admin)
        r1 = await _ask(client, headers_admin, conv, "Doanh thu T1/1995")
        p1 = r1.json()
        assert p1["status"] == "PENDING_APPROVAL"
        app1 = g2_env.store.get(approval_id=p1["approval_id"])
        assert app1 is not None and app1.snapshot["context_hash"]
        assert len(g2_env.recorder.executed_sqls) == 0

        res_app1 = await client.post(
            "/api/v1/query/approve",
            json={
                "session_id": conv,
                "approval_id": p1["approval_id"],
                "turn_id": p1["turn_id"],
                "approved": True,
            },
            headers=headers_admin,
        )
        assert res_app1.status_code == 200
        turn_done = res_app1.json()["turn"]
        assert turn_done["status"] == "COMPLETED"
        assert turn_done["data_encoding"] == DATA_ENCODING_TYPED_V1
        assert len(g2_env.recorder.executed_sqls) == 1

        # 2. Create rejected/cancelled turn + interrupted checkpoint, verify next turn cleans checkpoint & does not delete turn1 Message
        r2 = await _ask(client, headers_admin, conv, "Doanh thu PII")
        p2 = r2.json()
        assert p2["status"] == "PENDING_APPROVAL"

        # Seed a synthetic interrupted checkpoint state on session thread and verify cleanup runs safely
        monkeypatch.setattr(
            query_route,
            "interrupted_checkpoint",
            AsyncMock(return_value=True),
        )
        deleted_threads: list[str] = []
        fake_saver = MagicMock()
        fake_saver.adelete_thread = AsyncMock(side_effect=lambda tid: deleted_threads.append(tid))
        monkeypatch.setattr(supervisor_mod, "get_shared_async_checkpointer", lambda: fake_saver)

        # Downgrade the account from Admin to Analyst BEFORE approving turn 2 -> approval invalidated with 0 SQL!
        async with get_session_factory()() as db:
            await db.execute(update(User).values(role="Analyst"))
            await db.commit()
            user_row = await db.scalar(select(User))
            analyst_headers = {
                "Authorization": f"Bearer {create_access_token(user_row.id, user_row.email, 'Analyst')}"
            }

        sql_before_downgraded_approve = len(g2_env.recorder.executed_sqls)
        res_app2 = await client.post(
            "/api/v1/query/approve",
            json={
                "session_id": conv,
                "approval_id": p2["approval_id"],
                "turn_id": p2["turn_id"],
                "approved": True,
            },
            headers=analyst_headers,
        )
        assert res_app2.status_code == 200
        assert res_app2.json()["approved"] is False
        assert res_app2.json()["status"] == "FAILED"
        assert len(g2_env.recorder.executed_sqls) == sql_before_downgraded_approve

        # Explicitly select turn 1 after turn 2 failed, while cleaning the interrupted checkpoint.
        g2_env.settings.hitl_rows_threshold = 500000
        r3 = await _ask(
            client, analyst_headers, conv, "FOLLOW_AFTER_CANCEL: lọc MACHINERY",
            reference_turn_id=p1["turn_id"],
        )
        assert r3.status_code == 200 and r3.json()["status"] == "COMPLETED"
        assert conv in deleted_threads
        assert "MACHINERY" in r3.json()["sql"]

        # 3. Verify read projection hides PII turn created earlier if Admin created one and user was later downgraded
        async with get_session_factory()() as db:
            msg = await db.scalar(
                select(Message).where(
                    Message.conversation_id == conv,
                    Message.turn_id == p1["turn_id"],
                    Message.sender == "assistant",
                )
            )
            tampered = dict(msg.metadata_json)
            tampered["sql"] = "SELECT c_phone FROM customer LIMIT 1"
            tampered["data"] = [{"c_phone": "123-456"}]
            tampered["final_answer"] = "Secret phone: 123-456"
            msg.metadata_json = tampered
            await db.commit()

        conv_detail = await client.get(f"/api/v1/conversations/{conv}", headers=analyst_headers)
        assert conv_detail.status_code == 200
        t1_msg = next(
            m
            for m in conv_detail.json()["messages"]
            if m["turn_id"] == p1["turn_id"] and m["sender"] == "assistant"
        )
        assert t1_msg["content"] == RESTRICTED_PROJECTION_MESSAGE
        assert t1_msg["metadata_json"]["sql"] is None
        assert t1_msg["metadata_json"]["data"] is None


@pytest.mark.asyncio
async def test_g2_provider_error_and_missing_draft_fail_closed(
    g2_env: SimpleNamespace,
    api_headers: Callable[[str], Awaitable[dict[str, str]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _preflight(q: str, _kw: dict[str, Any]) -> PreflightDecision:
        if "TIMEOUT" in q:
            return _make_preflight_decision(
                None,
                decision=PreflightDecisionType.ERROR,
                error_code="PROVIDER_TIMEOUT",
                error_class="TimeoutError",
            )
        return _make_preflight_decision(None)

    _install_context_executing_agent(monkeypatch, g2_env, _preflight)
    headers = await api_headers("Analyst")

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        conv = await _create_conv(client, headers)
        r_err1 = await _ask(client, headers, conv, "TIMEOUT query")
        r_err2 = await _ask(client, headers, conv, "ALLOWED but missing draft")
        assert r_err1.json()["status"] == "ERROR"
        assert r_err2.json()["status"] == "ERROR"
        assert len(g2_env.recorder.executed_sqls) == 0


def test_g2_direct_cli_no_skip_clarification_and_tier1_raw_safety() -> None:
    """CLI `run_supervisor` & Tier 1 regex never expose skip_clarification bypasses."""
    import inspect

    from scripts.test_agent import main as _cli_main  # noqa: F401
    from src.agents.supervisor import arun_supervisor, run_supervisor

    assert "skip_clarification" not in inspect.signature(run_supervisor).parameters
    assert "skip_clarification" not in inspect.signature(arun_supervisor).parameters

    block = run_supervisor(
        question="DROP TABLE orders; SELECT 1",
        user_context=UserContext(
            user_id="cli_u", session_id="cli_s", role=UserRole.ANALYST
        ),
    )
    assert block["status"] == "SECURITY_BLOCKED"

    # Preflight gatekeeper fails closed (ERROR, never ALLOWED) when provider throws
    class _BrokenModel:
        def with_structured_output(self, _schema):
            raise RuntimeError("provider unavailable")

    res = evaluate_input_preflight(
        "Doanh thu tháng 1/1995 là bao nhiêu?",
        llm=_BrokenModel(),
        require_intent_draft=True,
    )
    assert res.decision == PreflightDecisionType.ERROR


def test_g2_clarification_reply_with_inherit_action_resolves_pending_draft() -> None:
    """Clarification reply with scope_action='inherit' and base_reference_turn_id=None merges cleanly."""
    from src.api.analysis_context import (
        ConversationScopeState,
        PendingClarificationState,
        resolve_turn_scope,
    )
    from src.models.analysis import AnalysisIntentDraft, MetricDraft, PeriodDraft

    state = ConversationScopeState(
        eligible_heads=[],
        all_reusable_turns={},
        pending_clarification=PendingClarificationState(
            turn_id=str(uuid.uuid4()),
            original_question="Phân tích số lượng đơn hàng theo phân khúc khách hàng.",
            clarification_question="Bạn muốn xem mốc thời gian nào?",
            draft=AnalysisIntentDraft(
                interaction_kind="data_analysis",
                scope_action="auto",
                metrics=[MetricDraft(metric_ref="order_count")],
                dimensions=["customer_segment"],
            ),
            missing_fields=["period"],
            base_reference_turn_id=None,
            business_reference_date=date(1995, 7, 1),
            analytics_timezone="UTC",
        ),
        has_any_prior_turns=True,
    )
    followup_draft = AnalysisIntentDraft(
        interaction_kind="data_analysis",
        scope_action="inherit",
        period=PeriodDraft(
            kind="range",
            start="1995-01-01",
            end_exclusive="1995-04-01",
            grain="quarter",
        ),
    )

    outcome = resolve_turn_scope(
        question="Trong quý 1 năm 1995.",
        draft=followup_draft,
        scope_state=state,
        user_context=UserContext(
            user_id="u_clarify",
            session_id="s_clarify",
            role=UserRole.ANALYST,
        ),
        source_identity=None,
        catalog=build_default_resolver_catalog(),
        business_reference_date=date(1995, 7, 1),
        analytics_timezone="UTC",
    )

    assert outcome.status == "ready"
    assert outcome.context is not None
    assert [m.metric_id for m in outcome.context.metrics] == ["order_count"]
    assert outcome.context.dimensions == ["customer.c_mktsegment"]
    assert outcome.context.period is not None
    assert outcome.context.period.start == date(1995, 1, 1)
    assert outcome.context.period.end_exclusive == date(1995, 4, 1)


def test_g2_multi_head_disambiguation_reply_via_source_turn_ids() -> None:
    """Clarification reply choosing one ambiguous head via source_turn_ids inherits that head."""
    from src.agents.analytics.intent import resolve_analysis_intent
    from src.api.analysis_context import (
        ConversationScopeState,
        PendingClarificationState,
        ScopeHeadCandidate,
        resolve_turn_scope,
    )
    from src.models.analysis import (
        AnalysisIntentDraft,
        MetricDraft,
        PeriodDraft,
        SourceIdentity,
    )

    catalog = build_default_resolver_catalog()
    src_id = SourceIdentity(
        source_kind="duckdb",
        source_id="duckdb:test_src",
        snapshot_fingerprint="sha256:snap1",
        connector_generation=1,
        is_trusted=True,
    )
    head1_id = str(uuid.uuid4())
    head2_id = str(uuid.uuid4())
    ctx1 = resolve_analysis_intent(
        "Doanh thu Q1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
        ),
        catalog=catalog,
        source_identity=src_id,
    ).context
    ctx2 = resolve_analysis_intent(
        "Số đơn hàng Q1/1995",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-04-01", grain="quarter"),
        ),
        catalog=catalog,
        source_identity=src_id,
    ).context
    assert ctx1 is not None and ctx2 is not None
    c1 = ScopeHeadCandidate(
        turn_id=head1_id,
        status="COMPLETED",
        question="Doanh thu Q1/1995",
        analysis_context=ctx1,
        resolved_reference_turn_id=None,
        summary_for_llm={},
    )
    c2 = ScopeHeadCandidate(
        turn_id=head2_id,
        status="COMPLETED",
        question="Số đơn hàng Q1/1995",
        analysis_context=ctx2,
        resolved_reference_turn_id=None,
        summary_for_llm={},
    )

    state = ConversationScopeState(
        eligible_heads=[c1, c2],
        all_reusable_turns={head1_id: c1, head2_id: c2},
        pending_clarification=PendingClarificationState(
            turn_id=str(uuid.uuid4()),
            original_question="Đổi sang năm 1994.",
            clarification_question="Bạn muốn tiếp tục từ phạm vi nào?",
            draft=AnalysisIntentDraft(
                interaction_kind="data_analysis",
                scope_action="inherit",
                period=PeriodDraft(kind="range", start="1994-01-01", end_exclusive="1995-01-01", grain="year"),
            ),
            missing_fields=["reference_turn_id"],
            base_reference_turn_id=None,
        ),
        has_any_prior_turns=True,
    )

    outcome = resolve_turn_scope(
        question="Lượt đầu (Doanh thu)",
        draft=AnalysisIntentDraft(interaction_kind="data_analysis", scope_action="inherit"),
        scope_state=state,
        user_context=UserContext(user_id="u1", session_id="s1", role=UserRole.ANALYST),
        source_identity=src_id,
        catalog=catalog,
        business_reference_date=date(1995, 7, 1),
        analytics_timezone="UTC",
        source_turn_ids=[head1_id],
    )
    assert outcome.status == "ready"
    assert outcome.resolved_reference_turn_id == head1_id
    assert outcome.context is not None
    assert [m.metric_id for m in outcome.context.metrics] == ["net_revenue"]
    assert outcome.context.period is not None
    assert outcome.context.period.start == date(1994, 1, 1)


@pytest.mark.asyncio
async def test_g2_continue_approval_binds_turn_scope_and_authorizes_year_span(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """continue_approval binds TurnScopeBinding & full year span and preserves PARTIAL assumptions."""
    from src.agents.analytics.intent import SourceVersionCheckResult
    from src.agents.analytics.semantic_validator import validate_execution_semantics
    from src.api import resource_approval as resource_approval_mod
    from src.models.analysis import (
        AnalysisContext,
        ResolvedMetricRef,
        ResolvedPeriod,
    )
    from src.models.artifacts import AnalysisPlan, AnalysisTask
    from src.utils import session_context as session_ctx_mod

    store = SQLitePendingApprovalStore(db_path=str(tmp_path / "pending.db"))
    turn_id = str(uuid.uuid4())
    session_id = "sess-approve-scope"
    catalog_default = build_default_resolver_catalog()
    ctx = AnalysisContext(
        context_id="ctx_app_span",
        context_hash="a" * 64,
        original_question="Doanh thu năm nay",
        metrics=[
            ResolvedMetricRef(
                metric_id="net_revenue",
                version=catalog_default.metrics["net_revenue"].version,
                definition_source="catalog",
            )
        ],
        period=ResolvedPeriod(
            kind="range",
            start=date(2024, 1, 1),
            end_exclusive=date(2026, 6, 1),
            grain="year",
        ),
        date_role="order_date",
        assumptions=[],
    )
    from src.agents.analytics.intent_resolution.source import _context_digest

    scope = ctx.model_dump(mode="json")
    ctx.context_hash = _context_digest({key: scope[key] for key in (
        "metrics", "period", "baseline", "date_role", "dimensions", "filters",
        "sort", "top_n", "sample_floor", "source_snapshot", "source_generation",
    )})
    plan = AnalysisPlan(
        goal="Multi-step test",
        tasks=[
            AnalysisTask(task_id="t1", description="Task 1", status="BLOCKED_HITL"),
            AnalysisTask(task_id="t2", description="Task 2", status="PLANNED"),
        ],
    )
    for task in plan.tasks:
        task.plan_id = plan.plan_id
    sql = "SELECT SUM(l_extendedprice * (1 - l_discount)) AS net_revenue FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey WHERE o.o_orderdate >= CAST('2025-01-01' AS DATE) AND o.o_orderdate < CAST('2025-02-01' AS DATE) LIMIT 10"
    ctx_dump = ctx.model_dump(mode="json")
    ctx_dump["assumptions"] = [
        {"field": "date_role", "source": "catalog_default", "message": "Áp dụng order_date."}
    ]
    user_ctx = UserContext(
        user_id="u_app", session_id=session_id, turn_id=turn_id, role=UserRole.ADMIN
    )
    source = {
        "source_id": "fixture-source",
        "snapshot_fingerprint": "fixture-snapshot",
        "connector_generation": 1,
        "is_trusted": True,
    }
    from src.agents.analytics.query_budget import (
        create_query_budget,
        mark_attempt_waiting_approval,
        pause_for_approval,
        reserve_sql_attempt,
        sha256_sql,
    )

    t_budget = create_query_budget(
        session_id=session_id,
        turn_id=turn_id,
        owner_user_id="u_app",
        execution_scope="chat_turn",
        role=user_ctx.role.value,
        policy_max_bytes=user_ctx.max_cost_bytes,
    )
    t_att, _ = reserve_sql_attempt(
        t_budget, plan_id=plan.plan_id, task_id="t1", kind="primary", sql=sql
    )
    assert t_att is not None
    t_app_id = str(uuid.uuid4())
    mark_attempt_waiting_approval(
        t_budget, t_att.attempt_id, approval_id=t_app_id, sanitized_sql=sql
    )
    pause_for_approval(
        t_budget, approval_id=t_app_id, approved_sql=sql,
        source_identity=source, context_hash=ctx.context_hash,
    )
    pending = PendingApproval(
        approval_id=t_app_id,
        session_id=session_id,
        turn_id=turn_id,
        task_id="t1",
        plan_id=plan.plan_id,
        sql=sql,
        reason="High scan cost",
        estimated_bytes=1024,
        tables_used=["orders", "lineitem"],
        user_context=user_ctx,
        source_identity=source,
        snapshot={
            "snapshot_version": 1,
            "question": "Doanh thu năm nay",
            "original_question": "Doanh thu năm nay",
            "analysis_mode": "MULTI_STEP",
            "analysis_context": ctx_dump,
            "context_hash": ctx.context_hash,
            "source_identity": source,
            "requirements": [],
            "business_reference_date": "2026-06-15",
            "analytics_timezone": "UTC",
            "requested_reference_turn_id": None,
            "resolved_reference_turn_id": None,
            "reserved_attempt_id": t_att.attempt_id,
            "approved_sql_hash": sha256_sql(sql),
            "query_budget": t_budget.model_dump(mode="json"),
            "plan": plan.model_dump(mode="json"),
            "artifacts": [],
        },
    )
    store.save(pending)
    store.transition_chat(pending, "PROCESSING")

    captured: dict[str, Any] = {}

    class _FakeGraph:
        async def ainvoke(self, state: dict[str, Any]) -> dict[str, Any]:
            captured["session_id"] = session_ctx_mod.get_current_session_id()
            captured["bound"] = session_ctx_mod.get_bound_turn_scope(session_id=session_id)
            sem = validate_execution_semantics(
                sql="SELECT COUNT(*) AS cnt FROM orders WHERE o_orderdate >= CAST('2025-05-01' AS DATE) AND o_orderdate < CAST('2026-06-01' AS DATE)",
                data=[],
                columns=["cnt"],
                row_count=0,
                question="Doanh thu năm nay",
            )
            captured["semantic_ok"] = sem.is_valid
            return {
                **state,
                "status": "COMPLETED",
                "final_answer": "Done",
                "artifacts": state.get("artifacts", []),
            }

    monkeypatch.setattr(resource_approval_mod, "get_pending_store", lambda: store)
    monkeypatch.setattr(
        resource_approval_mod,
        "validate_approval_resume_source",
        lambda *_a, **_k: SourceVersionCheckResult(is_compatible=True),
    )
    monkeypatch.setattr(
        resource_approval_mod,
        "get_current_source_identity",
        lambda: None,
    )
    monkeypatch.setattr(
        "src.agents.control_pipeline.run_control_pipeline",
        lambda **_k: {"status": "SUCCESS", "sanitized_sql": sql, "bytes_scanned": 1024},
    )
    monkeypatch.setattr(
        "src.agents.analytics.graph.build_analytics_graph",
        lambda: _FakeGraph(),
    )

    saved = store.get(approval_id=pending.approval_id)
    assert saved is not None
    await resource_approval_mod.continue_approval(saved, user_ctx)

    assert captured["session_id"] == session_id
    assert captured["bound"] is not None
    assert captured["bound"].turn_id == turn_id
    assert captured["semantic_ok"] is True
    assert session_ctx_mod.get_bound_turn_scope(session_id=session_id) is None

    partial_resp = resource_approval_mod.turn_response(
        saved,
        "PARTIAL",
        "Partial continuation failed.",
    )
    assert partial_resp.final_answer is not None
    assert partial_resp.final_answer.startswith("Giả định:")


@pytest.mark.asyncio
async def test_g2_r03_preflight_excludes_unauthorized_and_stale_contexts_before_llm_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """G2-R03: Protected Admin/stale history, explicit ref, and pending drafts must not enter Tier 2 LLM hints."""
    import json

    from src.agents.analytics.intent import resolve_analysis_intent
    from src.api.analysis_context import (
        ConversationScopeState,
        PendingClarificationState,
        ScopeHeadCandidate,
        resolve_turn_scope,
        summarize_context_for_llm,
    )
    from src.models.analysis import SourceIdentity

    catalog = build_default_resolver_catalog()
    source = SourceIdentity(
        source_kind="duckdb",
        source_id="duckdb:r03_probe",
        snapshot_fingerprint="sha256:r03_v1",
        connector_generation=1,
        is_trusted=True,
    )
    stale_source = SourceIdentity(
        source_kind="duckdb",
        source_id="duckdb:r03_probe",
        snapshot_fingerprint="sha256:r03_v2",
        connector_generation=2,
        is_trusted=True,
    )
    tid = "a0a13768-1964-47f0-996d-a311f7e3ff87"
    pending_tid = "b1b24879-2075-47f0-996d-b422f8e4aa98"
    marker = "private-phone-probe-44123"
    pending_marker = "pending-phone-secret-9988"
    q = f"Revenue for customer phone {marker} in 2020"
    admin = UserContext(user_id="same-owner", session_id="sess-r03", role=UserRole.ADMIN)
    analyst = UserContext(user_id="same-owner", session_id="sess-r03", role=UserRole.ANALYST)

    resolved = resolve_analysis_intent(
        q,
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range", start="2020-01-01", end_exclusive="2021-01-01", grain="year"
            ),
            filters=[FilterDraft(column="c_phone", operator="eq", value=marker)],
        ),
        catalog=catalog,
        source_identity=source,
        allowed_tables=admin.allowed_tables,
        denied_columns=admin.denied_columns,
    )
    assert resolved.context is not None
    head = ScopeHeadCandidate(
        tid, q, "COMPLETED", None, resolved.context, summarize_context_for_llm(tid, q, resolved.context)
    )
    pending_state = PendingClarificationState(
        turn_id=pending_tid,
        original_question=f"Filter phone {pending_marker}",
        clarification_question="Which period?",
        draft=AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            filters=[FilterDraft(column="c_phone", operator="eq", value=pending_marker)],
        ),
        missing_fields=["period"],
        base_reference_turn_id=tid,
    )
    state = ConversationScopeState(
        eligible_heads=[head],
        all_reusable_turns={tid: head},
        pending_clarification=pending_state,
        has_any_prior_turns=True,
    )
    raw_history = [
        {"turn_id": tid, "question": q, "resolved_question": q},
    ]
    monkeypatch.setattr(supervisor_mod, "_safe_current_source_identity", lambda: source)

    class _StopBeforeProvider(RuntimeError):
        pass

    async def _capture(user: UserContext, current_question: str, current_state: ConversationScopeState) -> str:
        captured: list[dict[str, Any]] = []

        def _spy(**kwargs: Any) -> Any:
            captured.append(kwargs)
            raise _StopBeforeProvider("stop")

        monkeypatch.setattr(supervisor_mod, "evaluate_input_preflight", _spy)
        with pytest.raises(_StopBeforeProvider):
            await supervisor_mod.arun_supervisor(
                current_question,
                user_context=user,
                session_id=user.session_id,
                scope_state=current_state,
                conversation_history=raw_history,
                clarification_context=(pending_state.original_question, pending_state.clarification_question),
                clarification_turn_id=pending_tid,
                requested_reference_turn_id=tid,
                business_reference_date=date(2024, 3, 15),
                tracer=MagicMock(),
            )
        assert len(captured) == 1
        return json.dumps(captured[0], default=str)

    followup_payload = await _capture(analyst, "Vẫn kỳ đó.", state)
    assert marker not in followup_payload
    assert pending_marker not in followup_payload

    standalone_payload = await _capture(analyst, "Doanh thu năm 2021.", state)
    assert marker not in standalone_payload
    assert pending_marker not in standalone_payload

    # Stale source snapshot must also be filtered from Tier 2 prompt hints even for Admin
    monkeypatch.setattr(supervisor_mod, "_safe_current_source_identity", lambda: stale_source)
    stale_payload = await _capture(admin, "Doanh thu năm 2021.", state)
    assert marker not in stale_payload
    monkeypatch.setattr(supervisor_mod, "_safe_current_source_identity", lambda: source)

    # Admin with matching source still receives authorized history
    admin_payload = await _capture(admin, "Vẫn kỳ đó.", state)
    assert marker in admin_payload

    # Downstream deterministic resolver still rejects Analyst reuse of protected turn
    denied = resolve_turn_scope(
        question="Vẫn kỳ đó.",
        draft=AnalysisIntentDraft(scope_action="inherit"),
        scope_state=state,
        user_context=analyst,
        source_identity=source,
        business_reference_date=date(2024, 3, 15),
        requested_reference_turn_id=tid,
    )
    assert denied.status != "ready"


def test_g2_r06_r07_r08_r09_scope_merge_aliases_snapshots_and_clock() -> None:
    """G2-R06..R09: Cumulative clears, canonical filter aliases, catalog snapshots, and pending clock preservation."""
    from dataclasses import replace

    import duckdb

    from src.api.analysis_context import (
        ConversationScopeState,
        PendingClarificationState,
        ScopeHeadCandidate,
        resolve_turn_scope,
        summarize_context_for_llm,
    )
    from src.models.analysis import SourceIdentity

    catalog = build_default_resolver_catalog()
    user = UserContext(user_id="r-user", session_id="r-sess", role=UserRole.ANALYST)
    identity = SourceIdentity(
        source_id="src-g2-remediation",
        source_kind="duckdb",
        connector_generation=1,
        snapshot_fingerprint="sha256:g2_stable",
        is_trusted=True,
    )
    jan_period = PeriodDraft(
        kind="range", start="2032-01-01", end_exclusive="2032-02-01", grain="month"
    )

    def _state_from_pending(out: Any, heads: dict[str, ScopeHeadCandidate]) -> ConversationScopeState:
        p = out.pending_clarification_payload
        assert isinstance(p, dict)
        return ConversationScopeState(
            eligible_heads=list(heads.values()),
            all_reusable_turns=heads,
            pending_clarification=PendingClarificationState(
                turn_id="pending-turn",
                original_question=p["original_question"],
                clarification_question=p["clarification_question"],
                draft=AnalysisIntentDraft.model_validate(p["draft"]),
                missing_fields=p["missing_fields"],
                base_reference_turn_id=p["base_reference_turn_id"],
                business_reference_date=date.fromisoformat(p["business_reference_date"]),
                analytics_timezone=p["analytics_timezone"],
            ),
        )

    # G2-R06: Multi-step clarification preserves prior clear_filter_columns
    base = resolve_turn_scope(
        question="Revenue by segment in Jan 2032",
        draft=AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=jan_period,
            dimensions=["customer_segment"],
            filters=[FilterDraft(column="customer_segment", value="BUILDING")],
            sort=SortDraft(by="net_revenue"),
        ),
        scope_state=ConversationScopeState(),
        user_context=user,
        source_identity=identity,
        business_reference_date=date(2032, 7, 15),
        catalog=catalog,
    )
    assert base.status == "ready" and base.context is not None
    head = ScopeHeadCandidate(
        "base-turn",
        "Revenue by segment in Jan 2032",
        "COMPLETED",
        None,
        base.context,
        summarize_context_for_llm("base-turn", "Revenue by segment in Jan 2032", base.context),
    )
    heads = {"base-turn": head}
    base_state = ConversationScopeState(eligible_heads=[head], all_reusable_turns=heads)

    first = resolve_turn_scope(
        question="Use order count and remove segment filter",
        draft=AnalysisIntentDraft(
            scope_action="inherit",
            metrics=[MetricDraft(metric_ref="order_count")],
            clear_filter_columns=["customer_segment"],
        ),
        scope_state=base_state,
        user_context=user,
        source_identity=identity,
        business_reference_date=date(2032, 7, 15),
        catalog=catalog,
    )
    assert first.status == "clarification_required" and "sort" in first.missing_fields
    p_state = _state_from_pending(first, heads)

    second = resolve_turn_scope(
        question="Clear sort",
        draft=AnalysisIntentDraft(scope_action="inherit", clear_fields=["sort"]),
        scope_state=p_state,
        user_context=user,
        source_identity=identity,
        business_reference_date=date(2032, 7, 15),
        catalog=catalog,
    )
    assert second.status == "ready" and second.context is not None
    assert second.context.filters == []

    con = duckdb.connect(
        ":memory:",
        config={"autoinstall_known_extensions": "false", "autoload_known_extensions": "false"},
    )
    try:
        clauses = ["segment = '" + (f.value or "") + "'" for f in second.context.filters]
        sql = "SELECT COUNT(*) FROM (VALUES ('BUILDING'), ('AUTOMOBILE')) t(segment)" + (
            " WHERE " + " AND ".join(clauses) if clauses else ""
        )
        assert con.execute(sql).fetchone()[0] == 2
    finally:
        con.close()

    # G2-R07: Pending filter override using different canonical spelling replaces instead of ANDing
    first_alias = resolve_turn_scope(
        question="Order count for BUILDING compared to previous period",
        draft=AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="order_count")],
            baseline=BaselineDraft(kind="previous_period"),
            filters=[FilterDraft(column="customer_segment", value="BUILDING")],
        ),
        scope_state=ConversationScopeState(),
        user_context=user,
        source_identity=identity,
        business_reference_date=date(2032, 7, 15),
        catalog=catalog,
    )
    assert first_alias.status == "clarification_required"
    alias_state = _state_from_pending(first_alias, {})
    alias_reply = resolve_turn_scope(
        question="Jan 2032, only AUTOMOBILE",
        draft=AnalysisIntentDraft(
            period=jan_period,
            filters=[FilterDraft(column="customer.c_mktsegment", value="AUTOMOBILE")],
        ),
        scope_state=alias_state,
        user_context=user,
        source_identity=identity,
        business_reference_date=date(2032, 7, 15),
        catalog=catalog,
    )
    assert alias_reply.status == "ready" and alias_reply.context is not None
    assert [(f.column, f.value) for f in alias_reply.context.filters] == [
        ("customer.c_mktsegment", "AUTOMOBILE")
    ]

    # G2-R08: Catalog aliases & custom snapshot metadata stand alone without inheriting transactional history
    for metric_ref in ("inventory_value", *catalog.metrics["inventory_value"].aliases):
        snap_res = resolve_turn_scope(
            question="Current inventory",
            draft=AnalysisIntentDraft(metrics=[MetricDraft(metric_ref=metric_ref)]),
            scope_state=base_state,
            user_context=user,
            source_identity=identity,
            business_reference_date=date(2032, 7, 15),
            catalog=catalog,
        )
        assert snap_res.status == "ready" and snap_res.context is not None
        assert snap_res.resolved_reference_turn_id is None
        assert snap_res.context.filters == []

    stock_info = replace(
        catalog.metrics["inventory_value"],
        metric_id="stock_asset_position",
        aliases=("stock assets",),
    )
    brand_info = replace(
        catalog.dimension_specs["part_brand"],
        dimension_id="warehouse_brand",
        entity_role="stock_part_entity",
        aliases=("warehouse brand",),
    )
    vendor_info = replace(
        catalog.dimension_specs["supplier"],
        dimension_id="vendor_label",
        entity_role="vendor_entity",
        aliases=("vendor display",),
    )
    custom_catalog = replace(
        catalog,
        metrics={**catalog.metrics, "stock_asset_position": stock_info},
        dimensions={
            **catalog.dimensions,
            "warehouse_brand": "part.p_brand",
            "warehouse brand": "part.p_brand",
            "vendor_label": "supplier.s_name",
            "vendor display": "supplier.s_name",
        },
        dimension_specs={
            **catalog.dimension_specs,
            "warehouse_brand": brand_info,
            "vendor_label": vendor_info,
        },
    )
    for mref in ("stock_asset_position", "stock assets"):
        custom_res = resolve_turn_scope(
            question="Current stock assets by warehouse brand",
            draft=AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref=mref)], dimensions=["warehouse_brand"]
            ),
            scope_state=base_state,
            user_context=user,
            source_identity=identity,
            business_reference_date=date(2032, 7, 15),
            catalog=custom_catalog,
        )
        assert custom_res.status == "ready" and custom_res.context is not None
        assert custom_res.context.dimensions == ["warehouse_brand"]

    adhoc_res = resolve_turn_scope(
        question="Count vendors by vendor display",
        draft=AnalysisIntentDraft(
            metrics=[
                MetricDraft(expression="COUNT(DISTINCT supplier.s_suppkey)", label="vendor count")
            ],
            dimensions=["vendor_label"],
        ),
        scope_state=base_state,
        user_context=user,
        source_identity=identity,
        business_reference_date=date(2032, 7, 15),
        catalog=custom_catalog,
    )
    assert adhoc_res.status == "ready" and adhoc_res.context is not None
    assert adhoc_res.context.dimensions == ["vendor_label"]
    assert adhoc_res.context.reference_turn_id is None
    assert adhoc_res.context.filters == []

    # G2-R09: Relative pending period stays pinned to pending clock when reply only adds metric
    first_clock = resolve_turn_scope(
        question="Show this month",
        draft=AnalysisIntentDraft(
            period=PeriodDraft(kind="relative", relative_unit="month", relative_offset=0)
        ),
        scope_state=ConversationScopeState(),
        user_context=user,
        source_identity=identity,
        business_reference_date=date(2032, 3, 31),
        catalog=catalog,
    )
    assert first_clock.status == "clarification_required"
    clock_state = _state_from_pending(first_clock, {})

    preserved_reply = resolve_turn_scope(
        question="Net revenue",
        draft=AnalysisIntentDraft(metrics=[MetricDraft(metric_ref="net_revenue")]),
        scope_state=clock_state,
        user_context=user,
        source_identity=identity,
        business_reference_date=date(2032, 4, 1),
        catalog=catalog,
    )
    assert preserved_reply.status == "ready" and preserved_reply.context is not None
    assert preserved_reply.context.period is not None
    assert preserved_reply.context.period.start == date(2032, 3, 1)
    assert preserved_reply.context.period.end_exclusive == date(2032, 4, 1)
    assert preserved_reply.context.business_reference_date == date(2032, 3, 31)

    explicit_new_reply = resolve_turn_scope(
        question="Net revenue for this month",
        draft=AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="relative", relative_unit="month", relative_offset=0),
        ),
        scope_state=clock_state,
        user_context=user,
        source_identity=identity,
        business_reference_date=date(2032, 4, 1),
        catalog=catalog,
    )
    assert explicit_new_reply.status == "ready" and explicit_new_reply.context is not None
    assert explicit_new_reply.context.period is not None
    assert explicit_new_reply.context.period.start == date(2032, 4, 1)
    assert explicit_new_reply.context.period.end_exclusive == date(2032, 5, 1)


@pytest.mark.asyncio
async def test_g2_r10_context_rbac_projection_and_resume_enforce_denial_tuple(
    g2_env: SimpleNamespace,
    api_headers: Callable[[str], Awaitable[dict[str, str]]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """G2-R10: `_validate_analysis_context_rbac` enforces `_revalidate_inherited_context` denials everywhere."""
    from dataclasses import replace

    from src.agents.analytics.intent import resolve_analysis_intent
    from src.api import resource_approval as resource_approval_mod
    from src.models.analysis import SourceIdentity
    from src.models.api_schemas import ApprovalResponse, QueryResponse
    from src.utils import schema_context as schema_ctx_mod
    from src.utils.db_connector import get_current_source_identity
    from src.utils.response_projection import (
        _effective_user_context,
        project_approval_response_for_user,
        project_query_response_for_user,
    )

    catalog = build_default_resolver_catalog()
    admin_user = UserContext(user_id="r10_admin", session_id="s_r10", role=UserRole.ADMIN)
    analyst_user = UserContext(user_id="r10_analyst", session_id="s_r10", role=UserRole.ANALYST)
    admin_eff = _effective_user_context(admin_user)
    analyst_eff = _effective_user_context(analyst_user)
    src_id = SourceIdentity(
        source_id="src_r10",
        source_kind="duckdb",
        connector_generation=1,
        snapshot_fingerprint="sha256:r10",
        is_trusted=True,
        metric_catalog_versions={k: v.version for k, v in catalog.metrics.items()},
    )

    restricted_drafts = [
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
            filters=[FilterDraft(column="customer.c_phone", operator="eq", value="15-999-0000")],
        ),
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
            dimensions=["customer.c_address"],
        ),
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
            dimensions=["supplier"],
            sort=SortDraft(by="net_revenue", direction="desc", tie_breaker="supplier.s_acctbal"),
            top_n=5,
        ),
        AnalysisIntentDraft(
            metrics=[MetricDraft(expression="SUM(c_acctbal)", label="acctbal_total")],
            period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
            date_role="order_date",
        ),
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(kind="all_available"),
            filters=[FilterDraft(column="customer.c_phone", operator="eq", value="15-999-1111")],
        ),
    ]

    # 1. Direct projection helper check across all restricted scope slots even when SQL itself is safe
    for idx, draft in enumerate(restricted_drafts):
        resolved = resolve_analysis_intent(
            f"Admin query #{idx}",
            draft,
            catalog=catalog,
            allowed_tables=admin_eff.allowed_tables,
            denied_columns=admin_eff.denied_columns,
            source_id=src_id.source_id,
            source_snapshot=src_id.snapshot_fingerprint,
        )
        assert resolved.status == "resolved" and resolved.context is not None
        private_marker = f"PRIVATE-R10-MARKER-{idx}"
        resp = QueryResponse(
            session_id="s_r10",
            turn_id=uuid.uuid4(),
            question=f"Admin query #{idx}",
            status="COMPLETED",
            sql="SELECT COUNT(*) AS cnt FROM orders",
            data=[{"cnt": 42}],
            columns=["cnt"],
            final_answer=f"Summary with {private_marker}",
            analysis_context=resolved.context.model_dump(mode="json"),
            metadata={
                "analysis_context": resolved.context.model_dump(mode="json"),
                "created_by_role": "Admin",
            },
        )
        as_analyst = project_query_response_for_user(resp, analyst_user)
        assert as_analyst.final_answer == RESTRICTED_PROJECTION_MESSAGE
        assert as_analyst.analysis_context is None
        assert as_analyst.data is None
        assert as_analyst.sql is None
        assert as_analyst.metadata is not None
        assert as_analyst.metadata.get("projection_restricted") is True
        assert as_analyst.metadata.get("projection_reason") == "UNAUTHORIZED_ACCESS"
        assert private_marker not in as_analyst.model_dump_json()

        # Positive control: Admin still views unredacted context & narrative
        as_admin = project_query_response_for_user(resp, admin_user)
        assert as_admin.final_answer == f"Summary with {private_marker}"
        assert as_admin.analysis_context is not None
        assert as_admin.data == [{"cnt": 42}]

        # ApprovalResponse projection also redacts when turn/snapshot contains restricted context
        app_resp = ApprovalResponse(
            session_id="s_r10",
            approval_id=f"app_r10_{idx}",
            status="SUCCESS",
            approved=True,
            message=f"Executed {private_marker}",
            data=[{"cnt": 42}],
            columns=["cnt"],
            turn=resp,
        )
        app_analyst = project_approval_response_for_user(app_resp, analyst_user)
        assert app_analyst.message == RESTRICTED_PROJECTION_MESSAGE
        assert app_analyst.data is None
        assert app_analyst.columns is None
        assert app_analyst.turn is not None
        assert app_analyst.turn.analysis_context is None

    # 2. Even if net_revenue metric version bumps simultaneously, RBAC denial wins over version drift
    orig_get_metrics = schema_ctx_mod.get_semantic_metrics

    def _bumped_metrics():
        metrics = orig_get_metrics()
        metrics["net_revenue"] = replace(metrics["net_revenue"], version="99.0.0")
        return metrics

    with monkeypatch.context() as m_ctx:
        c_phone_ctx = resolve_analysis_intent(
            "Admin phone filter before bump",
            restricted_drafts[0],
            catalog=catalog,
            allowed_tables=admin_eff.allowed_tables,
            denied_columns=admin_eff.denied_columns,
            source_id=src_id.source_id,
            source_snapshot=src_id.snapshot_fingerprint,
        ).context
        assert c_phone_ctx is not None
        m_ctx.setattr(schema_ctx_mod, "get_semantic_metrics", _bumped_metrics)
        bumped_resp = QueryResponse(
            session_id="s_r10",
            turn_id=uuid.uuid4(),
            question="Admin phone filter before bump",
            status="COMPLETED",
            sql="SELECT COUNT(*) AS cnt FROM orders",
            data=[{"cnt": 1}],
            columns=["cnt"],
            final_answer="Sensitive narrative",
            analysis_context=c_phone_ctx.model_dump(mode="json"),
        )
        bumped_analyst = project_query_response_for_user(bumped_resp, analyst_user)
        assert bumped_analyst.metadata is not None
        assert bumped_analyst.metadata.get("projection_restricted") is True
        assert bumped_analyst.metadata.get("projection_reason") == "UNAUTHORIZED_ACCESS"

    # 3. Positive controls: non-PII Analyst contexts (ranged + all_available) remain unredacted with safe SQL
    for safe_question, safe_draft in (
        (
            "Revenue for BUILDING in Jan 1995",
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
                filters=[FilterDraft(column="customer_segment", operator="eq", value="BUILDING")],
            ),
        ),
        (
            "Revenue across all history for BUILDING",
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=PeriodDraft(kind="all_available"),
                filters=[FilterDraft(column="customer_segment", operator="eq", value="BUILDING")],
            ),
        ),
    ):
        safe_resolved = resolve_analysis_intent(
            safe_question,
            safe_draft,
            catalog=catalog,
            allowed_tables=analyst_eff.allowed_tables,
            denied_columns=analyst_eff.denied_columns,
            source_id=src_id.source_id,
            source_snapshot=src_id.snapshot_fingerprint,
        )
        assert safe_resolved.context is not None
        safe_resp = QueryResponse(
            session_id="s_r10",
            turn_id=uuid.uuid4(),
            question=safe_question,
            status="COMPLETED",
            sql="SELECT COUNT(*) AS cnt FROM orders",
            data=[{"cnt": 10}],
            columns=["cnt"],
            final_answer="Safe summary",
            analysis_context=safe_resolved.context.model_dump(mode="json"),
        )
        safe_projected = project_query_response_for_user(safe_resp, analyst_user)
        assert safe_projected.final_answer == "Safe summary"
        assert safe_projected.analysis_context is not None
        assert safe_projected.data == [{"cnt": 10}]

    # 4. End-to-end DB + API read/replay: Admin turn with safe SQL + c_phone AnalysisContext downgraded -> Analyst sees redaction
    def _preflight(q: str, _kw: dict[str, Any]) -> PreflightDecision:
        if "C_PHONE" in q:
            return _make_preflight_decision(restricted_drafts[0])
        return _make_preflight_decision(
            AnalysisIntentDraft(
                metrics=[MetricDraft(metric_ref="net_revenue")],
                period=PeriodDraft(kind="range", start="1995-01-01", end_exclusive="1995-02-01", grain="month"),
                filters=[FilterDraft(column="customer_segment", operator="eq", value="BUILDING")],
            )
        )

    _install_context_executing_agent(monkeypatch, g2_env, _preflight)
    headers_admin = await api_headers("Admin")
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        conv = await _create_conv(client, headers_admin)
        safe_turn_uuid = str(uuid.uuid4())
        r_safe_hist = await _ask(
            client, headers_admin, conv, "Doanh thu T1/1995 BUILDING", turn_id=safe_turn_uuid
        )
        assert r_safe_hist.status_code == 200
        assert r_safe_hist.json()["status"] == "COMPLETED"

        turn_uuid = str(uuid.uuid4())
        r_admin = await _ask(
            client, headers_admin, conv, "C_PHONE safe-sql turn", turn_id=turn_uuid
        )
        assert r_admin.status_code == 200
        assert r_admin.json()["status"] == "COMPLETED"
        admin_ctx_json = r_admin.json()["analysis_context"]
        assert admin_ctx_json is not None

        # Simulate safe SQL stored alongside restricted AnalysisContext & private narrative, plus WAL drift for §2.4 check
        g2_env.wal_path.write_bytes(b"wal-drift-bytes")
        try:
            async with get_session_factory()() as db:
                msg = await db.scalar(
                    select(Message).where(
                        Message.conversation_id == conv,
                        Message.turn_id == turn_uuid,
                        Message.sender == "assistant",
                    )
                )
                assert msg is not None
                patched = dict(msg.metadata_json)
                patched["sql"] = "SELECT COUNT(*) AS cnt FROM orders"
                patched["data"] = [{"cnt": 7}]
                patched["columns"] = ["cnt"]
                patched["final_answer"] = "DO-NOT-LEAK-R10-NARRATIVE"
                patched["analysis_context"] = admin_ctx_json
                if isinstance(patched.get("metadata"), dict):
                    patched["metadata"] = {
                        **patched["metadata"],
                        "analysis_context": admin_ctx_json,
                    }
                msg.metadata_json = patched
                msg.content = "DO-NOT-LEAK-R10-NARRATIVE"
                await db.execute(update(User).values(role="Analyst"))
                await db.commit()
                user_row = await db.scalar(select(User))
                analyst_headers = {
                    "Authorization": f"Bearer {create_access_token(user_row.id, user_row.email, 'Analyst')}"
                }

            conv_resp = await client.get(f"/api/v1/conversations/{conv}", headers=analyst_headers)
            assert conv_resp.status_code == 200
            safe_hist_msg = next(
                m for m in conv_resp.json()["messages"]
                if m["turn_id"] == safe_turn_uuid and m["sender"] == "assistant"
            )
            assert safe_hist_msg["metadata_json"]["analysis_context"] is not None
            assert safe_hist_msg["metadata_json"].get("metadata", {}).get("projection_restricted") is not True

            asst_msg = next(
                m for m in conv_resp.json()["messages"]
                if m["turn_id"] == turn_uuid and m["sender"] == "assistant"
            )
            assert asst_msg["content"] == RESTRICTED_PROJECTION_MESSAGE
            assert asst_msg["metadata_json"]["analysis_context"] is None
            assert asst_msg["metadata_json"]["data"] is None
            assert asst_msg["metadata_json"]["metadata"]["projection_restricted"] is True
            assert asst_msg["metadata_json"]["metadata"]["projection_reason"] == "UNAUTHORIZED_ACCESS"
            assert "DO-NOT-LEAK-R10-NARRATIVE" not in conv_resp.text

            replay_resp = await _ask(
                client, analyst_headers, conv, "C_PHONE safe-sql turn", turn_id=turn_uuid
            )
            assert replay_resp.status_code == 200
            replay_json = replay_resp.json()
            assert replay_json["final_answer"] == RESTRICTED_PROJECTION_MESSAGE
            assert replay_json["analysis_context"] is None
            assert replay_json["data"] is None
            assert "DO-NOT-LEAK-R10-NARRATIVE" not in replay_resp.text
        finally:
            g2_env.wal_path.unlink(missing_ok=True)

    # 5. `continue_approval` with safe pending.sql but restricted snapshot analysis_context fails closed (0 SQL)
    real_src = get_current_source_identity()
    restricted_ctx = resolve_analysis_intent(
        "Admin pending c_phone scope",
        restricted_drafts[0],
        catalog=catalog,
        allowed_tables=admin_eff.allowed_tables,
        denied_columns=admin_eff.denied_columns,
        source_id=real_src.source_id,
        source_snapshot=real_src.snapshot_fingerprint,
    ).context
    assert restricted_ctx is not None
    pending_r10 = PendingApproval(
        session_id=f"r10-resume-{uuid.uuid4().hex[:8]}",
        turn_id=str(uuid.uuid4()),
        task_id="task_1",
        sql="SELECT n_name FROM nation LIMIT 5",
        user_context=analyst_user,
        source_identity=real_src.model_dump(mode="json"),
        snapshot={
            "question": "Admin pending c_phone scope",
            "analysis_mode": "DIRECT",
            "analysis_context": restricted_ctx.model_dump(mode="json"),
            "context_hash": restricted_ctx.context_hash,
            "source_identity": real_src.model_dump(mode="json"),
            "plan": AnalysisPlan(
                goal="Check R10 resume",
                tasks=[
                    AnalysisTask(
                        task_id="task_1",
                        description="Safe SQL task",
                        status="BLOCKED_HITL",
                    )
                ],
            ).model_dump(mode="json"),
            "artifacts": [],
        },
    )
    g2_env.store.save(pending_r10)
    sql_before_resume = len(g2_env.recorder.executed_sqls)
    await resource_approval_mod.continue_approval(pending_r10, analyst_user)
    assert len(g2_env.recorder.executed_sqls) == sql_before_resume
    saved_after = g2_env.store.get(approval_id=pending_r10.approval_id)
    assert saved_after is not None and saved_after.status == "FAILED"
    assert saved_after.execution_result is not None
    assert saved_after.execution_result["invalidation_reason"] == "UNAUTHORIZED_ACCESS"
