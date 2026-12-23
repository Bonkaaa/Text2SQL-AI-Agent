"""Focused tests for G1-T5 canonical numeric transport, consumers, and persistence."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import duckdb
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.agents.analytics.artifact_context import format_artifact_context
from src.agents.analytics.response_synthesizer import ResponseSynthesizer
from src.agents.analytics.semantic_validator import validate_execution_semantics
from src.agents.control_pipeline.pending_store import (
    PendingApproval,
    SQLitePendingApprovalStore,
)
from src.api.conversation_turns import save_response
from src.api.resource_approval import turn_response
from src.database.models import Base, Conversation, Message, SQLRun, User
from src.database.session import upgrade_sql_run_schema
from src.models.api_schemas import QueryResponse
from src.models.artifacts import (
    ArtifactSpec,
    ChartArtifact,
    KpiArtifact,
    QueryArtifact,
    ResponsePackage,
    SynthesisDecision,
    TableArtifact,
)
from src.models.rbac import UserContext, UserRole
from src.utils.db_connector import DuckDBConnector
from src.utils.numeric_values import (
    DATA_ENCODING_TYPED_V1,
    DATA_SCHEMA_VERSION,
    infer_column_type_from_values,
    is_canonical_typed_payload,
    parse_typed_number,
    project_rows_for_legacy_json,
    serialize_canonical_json,
)
from src.utils.response_assembler import assemble_query_response


def test_duckdb_connector_emits_canonical_decimal_types_and_preserves_varchar() -> None:
    conn = duckdb.connect(":memory:")
    try:
        connector = DuckDBConnector(db_path=":memory:", connection=conn)
        result = connector.execute_query(
            """
            SELECT
                CAST(12345678901234567890.1234 AS DECIMAL(38, 4)) AS net_revenue,
                CAST(260320364.7229 AS DECIMAL(38, 4)) AS quarter_rev,
                42 AS order_count,
                CAST(0.737864 AS DOUBLE) AS approx_rate,
                '12345.67' AS numeric_looking_code,
                DATE '1995-01-15' AS order_date,
                TRUE AS is_active,
                CAST(NULL AS DECIMAL(18, 2)) AS empty_money
            """
        )
    finally:
        conn.close()

    assert result.success is True
    assert result.data_schema_version == DATA_SCHEMA_VERSION
    assert result.data_encoding == DATA_ENCODING_TYPED_V1
    assert is_canonical_typed_payload(
        result.data_schema_version, result.data_encoding, result.column_types
    )

    assert result.column_types["net_revenue"] == {
        "type": "decimal",
        "precision": 38,
        "scale": 4,
    }
    assert result.column_types["order_count"] == {"type": "integer"}
    assert result.column_types["approx_rate"] == {"type": "double"}
    assert result.column_types["numeric_looking_code"] == {"type": "string"}
    assert result.column_types["order_date"] == {"type": "date"}
    assert result.column_types["is_active"] == {"type": "boolean"}
    assert result.column_types["empty_money"] == {
        "type": "decimal",
        "precision": 18,
        "scale": 2,
    }

    row = result.data[0]
    # Exact Decimal string survives values that IEEE-754 float would corrupt
    assert row["net_revenue"] == "12345678901234567890.1234"
    assert row["quarter_rev"] == "260320364.7229"
    assert row["order_count"] == 42 and isinstance(row["order_count"], int)
    assert isinstance(row["approx_rate"], float)
    assert row["numeric_looking_code"] == "12345.67"
    assert row["order_date"] == "1995-01-15"
    assert row["is_active"] is True
    assert row["empty_money"] is None

    # parse_typed_number returns exact Decimal for decimal, None for numeric-looking VARCHAR
    assert parse_typed_number(
        row["net_revenue"], result.column_types["net_revenue"]
    ) == Decimal("12345678901234567890.1234")
    assert (
        parse_typed_number(
            row["numeric_looking_code"], result.column_types["numeric_looking_code"]
        )
        is None
    )


def test_legacy_projection_never_mutates_or_upgrades_legacy() -> None:
    # Legacy untyped payload is never upgraded to canonical version 1
    assert is_canonical_typed_payload(None, None, {}) is False
    assert parse_typed_number("12345.67", None) is None

    canonical_rows = [
        {"net_revenue": "12345678901234567890.1234", "code": "00123.45", "cnt": 5}
    ]
    col_types = {
        "net_revenue": {"type": "decimal", "precision": 38, "scale": 4},
        "code": {"type": "string"},
        "cnt": {"type": "integer"},
    }
    legacy_copy = project_rows_for_legacy_json(canonical_rows, col_types)

    assert isinstance(legacy_copy[0]["net_revenue"], float)
    assert legacy_copy[0]["code"] == "00123.45"
    assert legacy_copy[0]["cnt"] == 5
    # Original canonical rows remain untouched
    assert canonical_rows[0]["net_revenue"] == "12345678901234567890.1234"

    # serialize_canonical_json rejects unknown objects instead of silent default=str
    assert serialize_canonical_json(
        {"d": Decimal("10.50"), "dt": date(1995, 1, 1)}
    ) == {"d": "10.50", "dt": "1995-01-01"}
    with pytest.raises(TypeError):
        serialize_canonical_json({"bad": object()})


def test_infer_column_type_from_values_computes_sufficient_decimal_precision() -> None:
    # 999.9 (3 int digits, scale 1) + 0.00001 (0 int digits, scale 5) requires precision 8, scale 5
    mixed_scale = infer_column_type_from_values(
        [Decimal("999.9"), Decimal("0.00001")]
    )
    assert mixed_scale == {"type": "decimal", "precision": 8, "scale": 5}

    # Positive exponent: 1E+5 == 100000 requires 6 integer digits, scale 0
    pos_exp = infer_column_type_from_values([Decimal("1E+5")])
    assert pos_exp == {"type": "decimal", "precision": 6, "scale": 0}

    # Positive exponent combined with fractional value: 1E+5 + 0.01 -> precision 8, scale 2
    pos_and_frac = infer_column_type_from_values([Decimal("1E+5"), Decimal("0.01")])
    assert pos_and_frac == {"type": "decimal", "precision": 8, "scale": 2}

    # Leading zeros and exact zeros
    assert infer_column_type_from_values([Decimal("000.5")]) == {
        "type": "decimal",
        "precision": 1,
        "scale": 1,
    }
    assert infer_column_type_from_values([Decimal(0)]) == {
        "type": "decimal",
        "precision": 1,
        "scale": 0,
    }
    assert infer_column_type_from_values([Decimal("0.00")]) == {
        "type": "decimal",
        "precision": 2,
        "scale": 2,
    }

    # Non-finite Decimal omits precision/scale rather than claiming invalid fixed precision
    assert infer_column_type_from_values([Decimal("10.5"), Decimal("NaN")]) == {
        "type": "decimal"
    }


def test_consumers_read_canonical_decimal_without_mutating_artifacts() -> None:
    col_types = {
        "segment": {"type": "string"},
        "net_revenue": {"type": "decimal", "precision": 38, "scale": 4},
        "code": {"type": "string"},
    }
    rows = [
        {
            "segment": "AUTOMOBILE",
            "net_revenue": "260320364.7229",
            "code": "999999.99",
        },
        {
            "segment": "BUILDING",
            "net_revenue": "12345678901234567890.1234",
            "code": "111111.11",
        },
    ]
    artifact = QueryArtifact(
        task_id="task_1",
        sql="SELECT segment, SUM(x) AS net_revenue, code FROM t GROUP BY 1, 3",
        status="SUCCESS",
        data=rows,
        columns=["segment", "net_revenue", "code"],
        row_count=2,
        data_schema_version=DATA_SCHEMA_VERSION,
        data_encoding=DATA_ENCODING_TYPED_V1,
        column_types=col_types,
    )

    # 1. Semantic validator accepts canonical decimal strings and typed integer counts
    sem_ok = validate_execution_semantics(
        sql="SELECT COUNT(*) AS cnt, SUM(l_extendedprice) AS net_revenue FROM lineitem",
        data=[{"cnt": 2, "net_revenue": "260320364.7229"}],
        columns=["cnt", "net_revenue"],
        row_count=1,
        column_types={
            "cnt": {"type": "integer"},
            "net_revenue": {"type": "decimal", "precision": 38, "scale": 4},
        },
    )
    assert sem_ok.is_valid is True

    # 2. Artifact context summarizes canonical decimal exact min/max while ignoring VARCHAR
    many_rows = [
        *rows,
        *[
            {
                "segment": f"SEG_{i}",
                "net_revenue": f"{300000000 + i}.5000",
                "code": f"88888{i}.99",
            }
            for i in range(15)
        ],
    ]
    large_artifact = artifact.model_copy(
        update={"data": many_rows, "row_count": len(many_rows)}
    )
    truncated_json = format_artifact_context([large_artifact], max_chars=1200)
    parsed_ctx = json.loads(truncated_json)
    art_rec = parsed_ctx["artifacts"][0]
    assert art_rec["truncated"] is True
    assert art_rec["numeric_summary"]["net_revenue"] == {
        "min": "260320364.7229",
        "max": "12345678901234567890.1234",
    }
    assert "code" not in art_rec["numeric_summary"]

    # 3. Synthesizer hydrator: KPI (1-row scalar, no K01 multi-row fallback) & Table stay canonical; Chart gets non-mutating float copy
    kpi_artifact = artifact.model_copy(
        update={
            "task_id": "task_kpi",
            "sql": "SELECT SUM(x) AS net_revenue FROM t",
            "data": [{"net_revenue": "260320364.7229"}],
            "columns": ["net_revenue"],
            "row_count": 1,
            "column_types": {"net_revenue": col_types["net_revenue"]},
        }
    )
    synth = ResponseSynthesizer()
    hydrated = synth._hydrate_artifacts(
        specs=[
            ArtifactSpec(
                artifact_type="kpi",
                target_task_id="task_kpi",
                kpi_metric_column="net_revenue",
            ),
            ArtifactSpec(
                artifact_type="chart",
                target_task_id="task_1",
                chart_type="bar",
                x_axis_column="segment",
                y_axis_columns=["net_revenue"],
            ),
            ArtifactSpec(artifact_type="table", target_task_id="task_1"),
        ],
        artifacts=[artifact, kpi_artifact],
    )
    kpi = next(item for item in hydrated if isinstance(item, KpiArtifact))
    chart = next(item for item in hydrated if isinstance(item, ChartArtifact))
    table = next(item for item in hydrated if isinstance(item, TableArtifact))

    assert kpi.value == "260320364.7229"
    assert isinstance(chart.data[0]["net_revenue"], float)
    assert chart.data[0]["code"] == "999999.99"
    assert table.rows[1]["net_revenue"] == "12345678901234567890.1234"
    assert table.data_schema_version == DATA_SCHEMA_VERSION
    assert table.data_encoding == DATA_ENCODING_TYPED_V1
    assert table.column_types["net_revenue"]["scale"] == 4
    # Canonical artifact was never mutated
    assert artifact.data[1]["net_revenue"] == "12345678901234567890.1234"

    # 4. Response assembler preserves canonical metadata; legacy projection copies without mutation
    pkg = ResponsePackage(
        session_id="sess-t5",
        direct_answer="Done",
        artifacts=hydrated,
        executed_queries=[{"task_id": "task_1", "sql": artifact.sql}],
    )
    assembled = assemble_query_response(
        result={
            "status": "COMPLETED",
            "response_package": pkg,
            "artifacts": [artifact],
        },
        question="Doanh thu",
        session_id="sess-t5",
        elapsed_ms=10.0,
    )
    assert assembled.data_schema_version == DATA_SCHEMA_VERSION
    assert assembled.data_encoding == DATA_ENCODING_TYPED_V1
    assert assembled.data is not None
    assert assembled.data[1]["net_revenue"] == "12345678901234567890.1234"
    assert assembled.column_types == col_types


@pytest.mark.asyncio
async def test_canonical_roundtrip_across_message_pending_and_sqlrun_persistence(
    tmp_path: Path,
) -> None:
    exact_val = "12345678901234567890.1234"
    col_types = {
        "net_revenue": {"type": "decimal", "precision": 38, "scale": 4},
        "code": {"type": "string"},
    }
    artifact = QueryArtifact(
        task_id="task_1",
        sql="SELECT net_revenue, code FROM sales",
        status="SUCCESS",
        data=[{"net_revenue": exact_val, "code": "0042"}],
        columns=["net_revenue", "code"],
        row_count=1,
        data_schema_version=DATA_SCHEMA_VERSION,
        data_encoding=DATA_ENCODING_TYPED_V1,
        column_types=col_types,
    )

    # 1. PendingApproval SQLite round-trip + turn_response reconstruction
    pending_db = tmp_path / "pending.sqlite"
    store = SQLitePendingApprovalStore(db_path=pending_db)
    turn_id = str(uuid4())
    approval = PendingApproval(
        session_id="sess-1",
        turn_id=turn_id,
        task_id="task_1",
        sql=artifact.sql,
        user_context=UserContext(
            user_id="u1", role=UserRole.ADMIN, session_id="sess-1", turn_id=turn_id
        ),
        snapshot={
            "question": "Doanh thu",
            "original_question": "Doanh thu",
            "analysis_mode": "DIRECT",
            "plan": {
                "goal": "Doanh thu",
                "tasks": [{"task_id": "task_1", "description": "Doanh thu"}],
            },
            "artifacts": [artifact.model_dump(mode="json")],
        },
        execution_result={"artifact": artifact.model_dump(mode="json")},
    )
    store.save(approval)
    reloaded_approval = store.get(approval_id=approval.approval_id)
    assert reloaded_approval is not None
    reconstructed = turn_response(reloaded_approval, "COMPLETED", "OK")
    assert reconstructed.data is not None
    assert reconstructed.data[0]["net_revenue"] == exact_val
    assert reconstructed.data_schema_version == DATA_SCHEMA_VERSION
    assert reconstructed.data_encoding == DATA_ENCODING_TYPED_V1
    assert reconstructed.column_types == col_types

    # 2. Message + SQLRun SQLite round-trip (plus fail-closed save_response guard)
    app_db = tmp_path / "app.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{app_db.as_posix()}")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await conn.run_sync(upgrade_sql_run_schema)

        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        async with session_factory() as db:
            user = User(
                id="u1",
                email="u1@example.com",
                hashed_password="hash",
                full_name="User One",
                role="Admin",
            )
            conv = Conversation(id="sess-1", user_id="u1", title="Test")
            msg = Message(
                id="m1",
                conversation_id="sess-1",
                turn_id=turn_id,
                sender="assistant",
                content="",
                status="RUNNING",
                metadata_json={"question": "Doanh thu"},
            )
            db.add_all([user, conv, msg])

            # save_response MUST reject a float-downgraded decimal claiming typed-v1
            downgraded = reconstructed.model_copy(
                update={"data": [{"net_revenue": 1.23e19, "code": "0042"}]}
            )
            with pytest.raises(ValueError, match="cannot be persisted as float"):
                save_response(db, conv, msg, downgraded)

            # Persisting canonical response and reloading preserves exact value
            save_response(db, conv, msg, reconstructed)

            sql_run = SQLRun(
                id="sql_1",
                user_id="u1",
                request_id=str(uuid4()),
                submitted_sql=artifact.sql,
                sql=artifact.sql,
                status="SUCCESS",
                result_json=serialize_canonical_json(artifact.data),
                columns_json=artifact.columns,
                data_schema_version=artifact.data_schema_version,
                data_encoding=artifact.data_encoding,
                column_types_json=artifact.column_types,
                row_count=1,
            )
            legacy_run = SQLRun(
                id="sql_legacy",
                user_id="u1",
                request_id=str(uuid4()),
                submitted_sql="SELECT 1.5 AS v",
                sql="SELECT 1.5 AS v",
                status="SUCCESS",
                result_json=[{"v": 1.5}],
                columns_json=["v"],
                row_count=1,
            )
            db.add_all([sql_run, legacy_run])
            await db.commit()

        async with session_factory() as db:
            reloaded_msg = await db.scalar(select(Message).where(Message.id == "m1"))
            assert reloaded_msg is not None and reloaded_msg.metadata_json is not None
            reloaded_resp = QueryResponse.model_validate(reloaded_msg.metadata_json)
            assert reloaded_resp.data is not None
            assert reloaded_resp.data[0]["net_revenue"] == exact_val
            assert reloaded_resp.data_schema_version == DATA_SCHEMA_VERSION
            assert reloaded_resp.column_types == col_types

            reloaded_run = await db.scalar(select(SQLRun).where(SQLRun.id == "sql_1"))
            assert reloaded_run is not None
            assert reloaded_run.result_json == [{"net_revenue": exact_val, "code": "0042"}]
            assert reloaded_run.data_schema_version == DATA_SCHEMA_VERSION
            assert reloaded_run.data_encoding == DATA_ENCODING_TYPED_V1
            assert reloaded_run.column_types_json == col_types

            reloaded_legacy = await db.scalar(
                select(SQLRun).where(SQLRun.id == "sql_legacy")
            )
            assert reloaded_legacy is not None
            assert reloaded_legacy.data_schema_version is None
            assert reloaded_legacy.data_encoding is None
            assert reloaded_legacy.column_types_json is None
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_response_synthesizer_empty_selection_and_save_response_guard_preserve_typed_v1(
    tmp_path: Path,
) -> None:
    exact_val = "12345678901234567890.1234"
    col_types = {"net_revenue": {"type": "decimal", "precision": 38, "scale": 4}}
    artifact = QueryArtifact(
        task_id="t1",
        sql="SELECT CAST('12345678901234567890.1234' AS DECIMAL(38,4)) AS net_revenue",
        status="SUCCESS",
        data=[{"net_revenue": exact_val}],
        columns=["net_revenue"],
        row_count=1,
        data_schema_version=DATA_SCHEMA_VERSION,
        data_encoding=DATA_ENCODING_TYPED_V1,
        column_types=col_types,
    )

    class _EmptySelectRunner:
        async def ainvoke(self, *_args, **_kwargs) -> SynthesisDecision:
            return SynthesisDecision(
                direct_answer="Kết quả tổng hợp",
                detailed_insight=[],
                selected_artifacts=[],
            )

    class _FakeModel:
        def with_structured_output(self, _schema):
            return _EmptySelectRunner()

    synthesizer = ResponseSynthesizer(model=_FakeModel())  # type: ignore[arg-type]
    pkg = await synthesizer.synthesize(
        question="Doanh thu",
        artifacts=[artifact],
        session_id="sess-synth",
    )
    assembled = assemble_query_response(
        result={
            "status": "COMPLETED",
            "response_package": pkg,
            "artifacts": [artifact],
        },
        question="Doanh thu",
        session_id="sess-synth",
        elapsed_ms=1.0,
    )
    assert assembled.data == [{"net_revenue": exact_val}]
    assert assembled.data_schema_version == DATA_SCHEMA_VERSION
    assert assembled.data_encoding == DATA_ENCODING_TYPED_V1
    assert assembled.column_types == col_types

    app_db = tmp_path / "app_pkg_guard.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{app_db.as_posix()}")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        conv = Conversation(id="sess-pkg", user_id="u1", title="Test")
        msg = Message(
            id="m-pkg",
            conversation_id="sess-pkg",
            turn_id=str(uuid4()),
            sender="assistant",
            content="",
            status="RUNNING",
            metadata_json={"question": "Doanh thu"},
        )
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        async with session_factory() as db:
            bad_pkg = {
                "artifacts": [
                    {
                        "type": "table",
                        "title": "Downgraded",
                        "columns": ["net_revenue"],
                        "rows": [{"net_revenue": 1.23e19}],
                        "total_row_count": 1,
                        "data_schema_version": DATA_SCHEMA_VERSION,
                        "data_encoding": DATA_ENCODING_TYPED_V1,
                        "column_types": col_types,
                    }
                ]
            }
            bad_resp = assembled.model_copy(
                update={"response_package": bad_pkg, "output_artifacts": bad_pkg["artifacts"]}
            )
            with pytest.raises(ValueError, match="cannot be persisted as float"):
                save_response(db, conv, msg, bad_resp)
    finally:
        await engine.dispose()
