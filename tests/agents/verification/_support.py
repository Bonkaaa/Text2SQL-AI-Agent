"""Comprehensive Gate 4 Verification, Fact Provenance, Shared Completion & Narrative Tests."""

# Imports are re-exported through __all__ for behavior-group test modules.
# ruff: noqa: F401
from __future__ import annotations

import uuid
from datetime import date
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import ValidationError

from src.agents.analytics.graph import classify_analysis_mode
from src.agents.analytics.intent import (
    build_default_resolver_catalog,
    resolve_analysis_intent,
)
from src.agents.analytics.planner import build_bounded_replan, generate_analysis_plan
from src.agents.analytics.query_budget import (
    commit_sql_dispatch,
    complete_sql_attempt,
    create_query_budget,
    reserve_sql_attempt,
)
from src.agents.analytics.response_synthesizer import ResponseSynthesizer
from src.agents.analytics.verification import (
    evaluate_completion,
    select_verified_fact,
    validate_and_reconcile_narrative,
    verify_post_execution,
    verify_post_execution_sync,
    verify_sql_pre_execution,
)
from src.agents.analytics.verification_core.narrative import (
    _render_fact_headline_summary,
)
from src.agents.control_pipeline.pending_store import PendingApproval
from src.api.resource_approval import turn_response
from src.models.analysis import (
    AnalysisIntentDraft,
    AnalysisRequirement,
    AnalysisVerification,
    BaselineDraft,
    FilterDraft,
    MetricDraft,
    ObjectiveDraft,
    PeriodDraft,
    PlanDraft,
    PlanTaskDraft,
    SampleFloorDraft,
    SortDraft,
    VerifiedFact,
)
from src.models.artifacts import (
    AnalysisPlan,
    AnalysisTask,
    ArtifactSpec,
    CalloutArtifact,
    PreflightDecision,
    QueryArtifact,
    ResponsePackage,
    SynthesisDecision,
)
from src.models.rbac import UserContext, UserRole
from src.utils.response_assembler import assemble_query_response
from src.utils.response_projection import project_stored_payload_for_user


def _resolve_scope(
    question: str,
    draft: AnalysisIntentDraft,
    *,
    role: UserRole = UserRole.ANALYST,
):
    denied = (
        frozenset({"c_phone", "c_address", "c_acctbal", "s_phone", "s_address", "s_acctbal"})
        if role == UserRole.ANALYST
        else frozenset()
    )
    return resolve_analysis_intent(
        question,
        draft,
        catalog=build_default_resolver_catalog(),
        denied_columns=denied,
        business_reference_date=date(1995, 7, 1),
    )

def _complete_budget_attempt(budget, *, task_id: str, plan_id: str | None, sql: str):
    att, deny = reserve_sql_attempt(
        budget, plan_id=plan_id, task_id=task_id, kind="primary", sql=sql
    )
    assert att is not None, deny
    commit_sql_dispatch(budget, att.attempt_id, sanitized_sql=sql)
    complete_sql_attempt(budget, att.attempt_id, status="completed", duration_ms=10.0)
    return att

def _setup_duckdb_tpch_mini():
    import duckdb

    conn = duckdb.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE customer (c_custkey INTEGER, c_mktsegment VARCHAR, c_nationkey INTEGER);
        CREATE TABLE orders (o_orderkey INTEGER, o_custkey INTEGER, o_orderdate DATE, o_totalprice DECIMAL(15,2));
        CREATE TABLE supplier (s_suppkey INTEGER, s_name VARCHAR, s_nationkey INTEGER);
        CREATE TABLE lineitem (
            l_orderkey INTEGER, l_linenumber INTEGER, l_partkey INTEGER, l_suppkey INTEGER,
            l_quantity DECIMAL(15,2), l_extendedprice DECIMAL(15,2), l_discount DECIMAL(15,2), l_tax DECIMAL(15,2),
            l_returnflag VARCHAR, l_shipdate DATE, l_commitdate DATE, l_receiptdate DATE
        );
        INSERT INTO customer VALUES
            (1, 'AUTOMOBILE', 1),
            (2, 'BUILDING', 1),
            (3, NULL, 1);
        INSERT INTO orders VALUES
            (10, 1, DATE '1994-06-15', 1000.00),
            (11, 1, DATE '1995-02-10', 2000.00),
            (12, 2, DATE '1994-08-20', 3000.00),
            (13, 2, DATE '1995-05-12', 4000.00),
            (14, 3, DATE '1995-07-01', 500.00);
        INSERT INTO supplier VALUES (100, 'Supplier#000000100', 1);
        INSERT INTO lineitem VALUES
            (10, 1, 1, 100, 2.00, 100.00, 0.10, 0.05, 'N', DATE '1994-06-16', DATE '1994-06-20', DATE '1994-06-18'),
            (11, 1, 1, 100, 3.00, 200.00, 0.10, 0.05, 'N', DATE '1995-02-11', DATE '1995-02-15', DATE '1995-02-20'),
            (12, 1, 1, 100, 1.00, 150.00, 0.20, 0.08, 'R', DATE '1994-08-21', DATE '1994-08-25', DATE '1994-08-22'),
            (13, 1, 1, 100, 4.00, 300.00, 0.10, 0.05, 'N', DATE '1995-05-13', DATE '1995-05-16', DATE '1995-05-22'),
            (14, 1, 1, 100, 1.00,  50.00, 0.00, 0.05, 'N', DATE '1995-07-02', DATE '1995-07-10', DATE '1995-07-05');
        """
    )
    return conn

def _run_duckdb_artifact(
    conn,
    sql: str,
    *,
    task_id: str = "task_1",
    attempt_id: str | None = None,
) -> QueryArtifact:
    from decimal import Decimal as _Dec

    from src.utils.numeric_values import parse_duckdb_type

    rel = conn.execute(sql)
    desc = rel.description
    raw_rows = rel.fetchall()
    cols = [d[0] for d in desc]
    col_types: dict[str, dict] = {}
    rows: list[dict] = []
    for d in desc:
        col_types[d[0]] = parse_duckdb_type(str(d[1]))
    for r in raw_rows:
        row_dict: dict = {}
        for c, val in zip(cols, r):
            if isinstance(val, _Dec):
                row_dict[c] = str(val)
            else:
                row_dict[c] = val
        rows.append(row_dict)
    return QueryArtifact(
        task_id=task_id,
        attempt_id=attempt_id,
        sql=sql,
        status="SUCCESS",
        columns=cols,
        data=rows,
        row_count=len(rows),
        data_schema_version=1,
        data_encoding="typed-v1",
        column_types=col_types,
    )

def _setup_r3_duckdb_fixture():
    """Create exact Codex Round-3 fixture in DuckDB :memory: (Jan 1995 = 270.0000, Feb = 270.0000, nullable segment)."""
    import duckdb

    conn = duckdb.connect(":memory:")
    conn.execute(
        """
        CREATE VIEW orders AS SELECT * FROM (
            VALUES
                (1, 10, DATE '1995-01-10', 90.00::DECIMAL(12,2)),
                (2, 20, DATE '1995-01-11', 180.00::DECIMAL(12,2)),
                (3, 10, DATE '1995-02-10', 270.00::DECIMAL(12,2))
        ) AS t(o_orderkey, o_custkey, o_orderdate, o_totalprice);
        CREATE VIEW lineitem AS SELECT * FROM (
            VALUES
                (1, 100, 1000, 1, 100.00::DECIMAL(12,2), 0.10::DECIMAL(12,2), 0.05::DECIMAL(12,2), 'N', DATE '1995-01-10', DATE '1995-01-15', DATE '1995-01-12'),
                (2, 100, 1000, 1, 200.00::DECIMAL(12,2), 0.10::DECIMAL(12,2), 0.05::DECIMAL(12,2), 'N', DATE '1995-01-11', DATE '1995-01-16', DATE '1995-01-14'),
                (3, 100, 1000, 1, 300.00::DECIMAL(12,2), 0.10::DECIMAL(12,2), 0.05::DECIMAL(12,2), 'N', DATE '1995-02-10', DATE '1995-02-16', DATE '1995-02-12')
        ) AS t(l_orderkey, l_partkey, l_suppkey, l_linenumber, l_extendedprice, l_discount, l_tax, l_returnflag, l_shipdate, l_commitdate, l_receiptdate);
        CREATE VIEW customer AS SELECT * FROM (
            VALUES
                (10, 'AUTOMOBILE'),
                (20, CAST(NULL AS VARCHAR))
        ) AS t(c_custkey, c_mktsegment);
        """
    )
    return conn

__all__ = [name for name in globals() if not name.startswith("__")]