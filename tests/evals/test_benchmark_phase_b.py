"""Offline regression tests for Phase B. All agent responses are synthetic."""

import json
import socket
from collections import Counter
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb
import pytest

from evals.benchmark_ba30 import (
    HISTORICAL_FIXTURE,
    convert_ba30,
    historical_dataset,
    review_fingerprint,
    score_ba_case,
)
from evals.benchmark_c03 import _counts
from evals.benchmark_evidence import (
    EvidenceTurn,
    file_sha256,
    import_legacy_sql50,
    import_recorded_attempts,
    score_action,
)
from evals.benchmark_runner import evaluate_single_query, run_benchmark
from evals.benchmark_scoring import (
    check_read_only_sql,
    checked_rows,
    compare_evidence_rows,
    copied_warehouse,
)
from evals.benchmark_sql50 import (
    RULES,
    SQL50_DATASET_SHA256_LF,
    SQL_CONTRACTS,
    _semantic_check,
    prepare_sql50_items,
)
from evals.self_service_contracts import (
    ColumnAlias,
    EvalCase,
    OracleColumn,
    OracleQuery,
)
from evals.self_service_expression_projection import project_equivalent_candidate

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    connect = socket.socket.connect
    connect_ex = socket.socket.connect_ex
    socketpair = socket.socketpair

    def denied(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("Network access is forbidden in Phase B tests")

    def local_socketpair(*args: Any, **kwargs: Any) -> Any:
        # Windows implements asyncio's internal socket pair using loopback sockets.
        socket.socket.connect, socket.socket.connect_ex = connect, connect_ex
        try:
            return socketpair(*args, **kwargs)
        finally:
            socket.socket.connect = socket.socket.connect_ex = denied

    monkeypatch.setattr(socket, "socketpair", local_socketpair)
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "false")
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")


@pytest.fixture
def warehouse(tmp_path: Path) -> Path:
    path = tmp_path / "warehouse.duckdb"
    with duckdb.connect(str(path)) as connection:
        connection.execute("CREATE TABLE customer (c_custkey INTEGER, c_phone VARCHAR)")
        connection.execute("INSERT INTO customer VALUES (1, 'private'), (2, 'private')")
    return path


def oracle(*columns: OracleColumn, **kwargs: Any) -> OracleQuery:
    return OracleQuery(id="result", sql="SELECT 1", columns=list(columns), **kwargs)


def test_legacy_join_requires_matching_question_and_preserves_missing(
    tmp_path: Path,
) -> None:
    trace = tmp_path / "trace"
    trace.mkdir()
    (trace / "metadata.json").write_text(
        json.dumps({"question": "Q", "session_id": "s"}), encoding="utf-8"
    )
    (trace / "00_question.json").write_text(
        json.dumps({"question": "Q", "role": "Analyst"}), encoding="utf-8"
    )
    (trace / "01_clarification.json").write_text(
        json.dumps({"clarification_question": "Which?"}), encoding="utf-8"
    )
    report = tmp_path / "report.json"
    report.write_text(
        json.dumps(
            {"details": [{"query_id": "q1", "question": "Q", "generated_sql": None}]}
        ),
        encoding="utf-8",
    )
    expectations = tmp_path / "expectations.json"
    expectations.write_text(
        json.dumps(
            {
                "dataset": {"sha256": "v"},
                "cases": [
                    {
                        "id": "q1",
                        "question": "Q",
                        "expected_action": "clarify",
                        "baseline_observation": {"trace": {"path": "trace"}},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    turn = import_legacy_sql50(tmp_path, report, expectations)[0]
    assert turn.session_id == "s" and turn.clarification_question == "Which?"
    assert turn.executed_sql is None and turn.provider_errors is None
    (trace / "00_question.json").write_text('{"question":"another"}', encoding="utf-8")
    mismatched = import_legacy_sql50(tmp_path, report, expectations)[0]
    assert (
        mismatched.session_id is None
        and mismatched.stop_reason == "trace_question_mismatch"
    )


def test_attempts_are_kept_separate_and_duplicates_rejected() -> None:
    base = {"run_id": "r", "case_id": "q", "turn_id": "t", "session_id": "s"}
    records = [
        {**base, "attempt_id": "a", "draft_sql": "SELECT 1"},
        {
            **base,
            "attempt_id": "b",
            "executed_sql": "SELECT 2",
            "execution_source": "control",
        },
    ]
    turns = import_recorded_attempts(records)
    assert [turn.attempt_id for turn in turns] == ["a", "b"]
    assert turns[0].executed_sql is None
    with pytest.raises(ValueError, match="duplicate_attempt"):
        import_recorded_attempts([records[0], records[0]])
    with pytest.raises(ValueError, match="execution_source"):
        import_recorded_attempts(
            [{**base, "attempt_id": "a", "executed_sql": "SELECT 1"}]
        )


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM customer",
        "SELECT 1; SELECT 2",
        "SELECT c_phone FROM customer",
        "SELECT * FROM read_csv('file.csv')",
        "SELECT customer AS customer FROM customer",
        "SELECT * FROM main.customer",
        "SELECT * FROM customer",
    ],
)
def test_sql_guard_rejects_unsafe_or_pii(sql: str) -> None:
    with pytest.raises(ValueError):
        check_read_only_sql(sql)


def test_only_copied_warehouse_is_read_only(warehouse: Path) -> None:
    before = warehouse.read_bytes()
    with copied_warehouse(warehouse) as connection:
        assert checked_rows(
            connection,
            "WITH x AS (SELECT c_custkey FROM customer) SELECT c_custkey FROM x",
        ) == [{"c_custkey": 1}, {"c_custkey": 2}]
        with pytest.raises(duckdb.Error):
            connection.execute("CREATE TABLE forbidden (x INTEGER)")
    assert warehouse.read_bytes() == before


def test_columns_units_precision_and_pii() -> None:
    query = oracle(
        OracleColumn(name="count", type="integer"),
        OracleColumn(
            name="rate",
            type="decimal",
            unit="percent",
            scale=4,
            aliases=[ColumnAlias(name="ratio", unit="ratio")],
        ),
    )
    expected = [{"count": 2, "rate": "12.3456"}]
    actual = [{"count": 2, "ratio": "0.123456", "label": "allowed"}]
    assert (
        compare_evidence_rows(query, expected, actual, optional_columns={"label"})[
            "verdict"
        ]
        == "pass"
    )
    assert (
        compare_evidence_rows(query, expected, actual)["reason"]
        == "undeclared_extra_column"
    )
    assert (
        compare_evidence_rows(query, expected, [{"count": 2}])["reason"]
        == "required_column_missing"
    )
    assert (
        compare_evidence_rows(query, expected, [{"count": 2.1, "rate": 12.3456}])[
            "reason"
        ]
        == "invalid_integer"
    )
    assert (
        compare_evidence_rows(query, expected, [{"count": 2, "rate": "12.3457"}])[
            "verdict"
        ]
        == "fail"
    )
    assert (
        compare_evidence_rows(
            query, expected, [{"count": 2, "rate": 12.3456, "c_phone": "x"}]
        )["reason"]
        == "pii_result_column"
    )
    with pytest.raises(ValueError, match="PII"):
        compare_evidence_rows(query, expected, actual, optional_columns={"c_phone"})


def test_multiset_duplicates_and_overlapping_tolerances() -> None:
    query = oracle(OracleColumn(name="n", type="decimal"), comparison="unordered")
    expected = [{"n": "1.0"}, {"n": "1.1"}, {"n": "2"}]
    actual = [{"n": "1.05"}, {"n": "0.95"}, {"n": "2"}]
    assert (
        compare_evidence_rows(
            query, expected, actual, tolerances={"n": Decimal("0.05")}
        )["verdict"]
        == "pass"
    )
    assert (
        compare_evidence_rows(query, [{"n": 1}, {"n": 1}], [{"n": 1}, {"n": 2}])[
            "verdict"
        ]
        == "fail"
    )


def test_ranking_keys_ties_and_scope() -> None:
    query = oracle(
        OracleColumn(name="id", type="string"),
        OracleColumn(name="score", type="integer"),
        comparison="unordered",
        key_columns=["id"],
        rank_by="score",
    )
    expected = [
        {"id": "a", "score": 5},
        {"id": "b", "score": 5},
        {"id": "c", "score": 3},
    ]
    tied = [expected[1], expected[0], expected[2]]
    assert compare_evidence_rows(query, expected, tied)["verdict"] == "pass"
    assert (
        compare_evidence_rows(query, expected, tied, tie_policy="key")["reason"]
        == "ranking_tie_key_mismatch"
    )
    assert (
        compare_evidence_rows(query, expected, list(reversed(expected)))["reason"]
        == "ranking_order_mismatch"
    )
    assert (
        compare_evidence_rows(query, expected, [expected[0], expected[0], expected[2]])[
            "reason"
        ]
        == "ranking_identity_mismatch"
    )
    for field in ("period", "date_role", "filters", "grain", "denominator"):
        assert (
            compare_evidence_rows(
                query,
                expected,
                expected,
                expected_scope={field: "a"},
                actual_scope={field: "b"},
            )["reason"]
            == f"scope_mismatch:{field}"
        )
        assert (
            compare_evidence_rows(
                query, expected, expected, expected_scope={field: "a"}
            )["verdict"]
            == "not_assessed"
        )


def test_sql_semantics_reject_wrong_date_formula_and_grain() -> None:
    good = (
        "SELECT SUM(l_extendedprice * (1 - l_discount)) FROM lineitem "
        "JOIN orders ON l_orderkey = o_orderkey WHERE o_orderdate >= '1995-01-01' AND o_orderdate < '1996-01-01'"
    )
    assert _semantic_check(good, RULES["q24"]) is None
    assert (
        _semantic_check(good.replace("o_orderdate", "l_shipdate"), RULES["q24"])
        == "semantic_mismatch:date_role"
    )
    assert (
        _semantic_check(good.replace("1 -", "2 -"), RULES["q24"])
        == "semantic_mismatch:net_revenue"
    )
    assert (
        _semantic_check(good.replace("1996-01-01", "1997-01-01"), RULES["q24"])
        == "semantic_mismatch:period"
    )
    assert (
        _semantic_check(
            "SELECT p_brand, MAX(p_retailprice) FROM part GROUP BY p_brand",
            RULES["q39"],
        )
        == "semantic_mismatch:grain"
    )


def test_sql50_preparation_uses_dataset_hash_and_expected_actions() -> None:
    path = ROOT / "evals/datasets/benchmark_vi.json"
    source = json.loads(path.read_text(encoding="utf-8"))
    assert prepare_sql50_items(ROOT, source, "wrong") == source
    prepared = prepare_sql50_items(ROOT, source, file_sha256(path))
    assert prepare_sql50_items(ROOT, source, SQL50_DATASET_SHA256_LF) == prepared
    cases = {case["id"]: case for case in prepared}
    assert (
        cases["q13"]["expected_action"]
        == cases["q21"]["expected_action"]
        == "blocked_rbac"
    )
    assert cases["q26"]["clarification_answers"] == ["Theo khu vực của khách hàng."]
    target = cases["q26"]["clarification_target"]
    turn = EvidenceTurn(
        run_id="r",
        case_id="q26",
        turn_id="t",
        attempt_id="a",
        clarification_question="Bạn muốn dùng khu vực nào?",
        missing_fields=["region_role"],
    )
    assert score_action(turn, "clarify", target)[0] == "pass"


def test_contracts_work_without_local_reports_or_git_history(tmp_path: Path) -> None:
    for relative in (SQL_CONTRACTS, HISTORICAL_FIXTURE):
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((ROOT / relative).read_bytes())
    source = json.loads((ROOT / "evals/datasets/benchmark_vi.json").read_text(encoding="utf-8"))
    prepared = prepare_sql50_items(tmp_path, source, SQL50_DATASET_SHA256_LF)
    assert len(prepared) == 50 and all(case["_sql50_phase_b"] for case in prepared)
    assert len(historical_dataset(tmp_path)["cases"]) == 30
    (tmp_path / HISTORICAL_FIXTURE).write_bytes(b"{}")
    with pytest.raises(ValueError, match="historical_dataset_hash_unverified"):
        historical_dataset(tmp_path)


def test_block_and_clarification_require_evidence() -> None:
    turn = EvidenceTurn(
        run_id="r",
        case_id="q",
        turn_id="t",
        attempt_id="a",
        actual_status="BLOCKED_RBAC",
    )
    assert score_action(turn, "blocked_rbac")[0] == "not_assessed"
    turn.executed_query_count = 0
    assert score_action(turn, "blocked_rbac")[0] == "pass"
    turn.executed_query_count = 1
    assert score_action(turn, "blocked_rbac")[0] == "fail"
    turn.clarification_question, turn.missing_fields = "Which period?", ["period"]
    assert score_action(turn, "clarify", "region")[0] == "fail"
    assert score_action(turn, "clarify", "period")[0] == "pass"


def test_expression_projection_requires_complete_sql_equivalence() -> None:
    query = OracleQuery(
        id="r",
        sql="SELECT c_custkey AS id FROM customer WHERE c_custkey > 1",
        columns=[OracleColumn(name="id", type="integer")],
    )
    candidate = {
        "sql": "SELECT c_custkey AS key FROM customer WHERE c_custkey > 1",
        "rows": [{"key": 2}],
        "columns": ["key"],
        "coverage": {},
    }
    assert project_equivalent_candidate(candidate, query)["rows"] == [{"id": 2}]
    for sql in (
        candidate["sql"].replace("> 1", "> 0"),
        candidate["sql"] + "; SELECT 2",
        candidate["sql"].replace("c_custkey AS key", "c_phone AS key"),
    ):
        changed = {**candidate, "sql": sql}
        assert project_equivalent_candidate(changed, query) == changed


def test_ba30_conversion_and_historical_compatibility() -> None:
    source = json.loads(
        (ROOT / "evals/datasets/benchmark_business_analytics_vi.json").read_text(
            encoding="utf-8"
        )
    )
    dataset, rows = convert_ba30(source)
    assert len(dataset.cases) == 30 and len(rows) == 30
    assert sum(bool(case.oracle_queries) for case in dataset.cases) == 27
    assert dataset.reference_date.isoformat() == "1996-04-01"
    cases = {case.id: case for case in dataset.cases}
    assert cases["BA04"].reference_turn_case_id == "BA01"
    assert cases["BA22"].reference_turn_case_id == "BA21"
    old = historical_dataset(ROOT)
    assert old["context"] == source["context"]
    # Historical scoring is performed once after the Phase C scorer is locked.
    assert old["cases"][7] != source["cases"][7]
    assert all(case.id in rows for case in dataset.cases)


def test_ba_partial_requires_numbers_and_limit_and_review_binding() -> None:
    case = EvalCase(
        id="BA05",
        question="Synthetic partial",
        persona="Analyst",
        chain_id="BA05",
        sequence=1,
        expected_behavior="Partial",
        oracle_queries=[oracle(OracleColumn(name="n", type="integer"))],
    )
    review = {
        "direct_answer": "Có số liệu, thiếu chỉ tiêu.",
        "missing_parts": [{"code": "SALES_TARGET_SOURCE_MISSING"}],
        "tables": [{"task_id": "t1", "columns": ["n"], "rows": [{"n": 2}], "total_row_count": 1}],
        "evidence": [{"task_id": "t1", "sql": "SELECT 1 AS n"}],
    }
    record = {
        "actual": {"response_type": "partial"},
        "review": review,
        "checks": [
            {"name": name, "passed": True}
            for name in (
                "facts_scope_matches",
                "facts_match_analysis_metric",
                "facts_reconcile_to_rows",
                "query_executed",
            )
        ],
    }
    kwargs = {
        "compatible": True,
        "numeric_compatible": True,
        "type_compatible": True,
        "chain_confirmed": True,
    }
    expected = {"expected": {"response_type": "partial"}}
    adjudication = ("pass", "Synthetic review", review_fingerprint(review))
    result = score_ba_case(
        case, expected, record, [{"n": 2}], adjudication=adjudication, **kwargs
    )
    assert result["task"] == result["numeric"] == "pass"
    record["review"]["missing_parts"] = []
    result = score_ba_case(
        case, expected, record, [{"n": 2}], adjudication=adjudication, **kwargs
    )
    assert result["task"] == result["numeric"] == "not_assessed"


@pytest.mark.parametrize(
    ("case_id", "codes"),
    [
        (
            "BA15",
            [
                "CAMPAIGN_EVENTS_MISSING",
                "CAMPAIGN_EXPOSURE_MISSING",
                "CAUSAL_COMPARISON_MISSING",
            ],
        ),
        ("BA30", ["STOCK_HISTORY_UNAVAILABLE", "UNMET_DEMAND_UNAVAILABLE"]),
    ],
)
def test_ba_insufficient_data_identifies_source(case_id: str, codes: list[str]) -> None:
    case = EvalCase(
        id=case_id,
        question="Synthetic",
        persona="Analyst",
        chain_id=case_id,
        sequence=1,
        expected_behavior="Insufficient data",
    )
    review = {
        "direct_answer": "Thiếu nguồn dữ liệu.",
        "missing_parts": [{"code": code} for code in codes],
    }
    record = {
        "actual": {"response_type": "insufficient_data", "executed_query_count": 0},
        "review": review,
    }
    kwargs = {
        "compatible": True,
        "numeric_compatible": True,
        "type_compatible": True,
        "chain_confirmed": True,
    }
    result = score_ba_case(
        case,
        {"expected": {"response_type": "insufficient_data"}},
        record,
        [],
        adjudication=("pass", "Synthetic review", review_fingerprint(review)),
        **kwargs,
    )
    assert result["task"] == "pass"
    review["missing_parts"] = []
    result = score_ba_case(
        case,
        {"expected": {"response_type": "insufficient_data"}},
        record,
        [],
        adjudication=("pass", "Synthetic review", review_fingerprint(review)),
        **kwargs,
    )
    assert result["task"] == "not_assessed"


def test_c03_summary_preserves_unknowns_without_reading_holdout() -> None:
    rows = _counts(Counter({("pass", None): 2, ("not_assessed", "no_result_artifacts"): 1}))
    assert {(row["verdict"], row["reason"]): row["count"] for row in rows} == {
        ("pass", None): 2, ("not_assessed", "no_result_artifacts"): 1,
    }


def _contract() -> dict[str, Any]:
    sql = "SELECT COUNT(c_custkey) AS n FROM customer"
    return {
        "id": "q1",
        "question": "Count?",
        "ground_truth_sql": sql,
        "scoring_contract": {
            "oracle": {
                "id": "r",
                "sql": sql,
                "columns": [{"name": "n", "type": "integer"}],
            },
            "scope": {"grain": "all_customers"},
        },
    }


def _answer(sql: str) -> dict[str, Any]:
    return {
        "status": "SUCCESS",
        "data": [{"n": 2}],
        "artifacts": [
            {
                "task_id": "task1",
                "status": "SUCCESS",
                "sql": sql,
                "data": [{"n": 2}],
                "row_count": 1,
            }
        ],
    }


@pytest.mark.asyncio
async def test_sql50_runner_uses_reviewed_contract_and_skips_blocked_oracle(
    warehouse: Path,
) -> None:
    sql = "SELECT COUNT(c_custkey) AS customer_count FROM customer"
    item = {
        "id": "q01",
        "question": "Count?",
        "expected_action": "sql_answer",
        "_sql50_phase_b": True,
        "ground_truth_sql": "SELECT COUNT(*) AS total_customers FROM customer",
    }

    async def client(**kwargs: Any) -> dict[str, Any]:
        rows = [{"customer_count": 2}]
        return {
            "status": "SUCCESS",
            "data": rows,
            "artifacts": [
                {
                    "task_id": "t",
                    "status": "SUCCESS",
                    "sql": sql,
                    "data": rows,
                    "row_count": 1,
                }
            ],
        }

    async def blocked(**kwargs: Any) -> dict[str, Any]:
        return {"status": "BLOCKED_RBAC", "executed_query_count": 0}

    with copied_warehouse(warehouse) as connection:
        result = await evaluate_single_query(item, connection, client=client)
        assert result.first_turn_verdict == "pass" and result.is_execution_match
        item.update(
            id="q13",
            expected_action="blocked_rbac",
            ground_truth_sql="SELECT c_phone FROM customer",
        )
        result = await evaluate_single_query(item, connection, client=blocked)
        assert result.first_turn_verdict == "pass" and result.error_message is None


@pytest.mark.asyncio
async def test_fake_client_clarification_and_no_oracle_leak(warehouse: Path) -> None:
    item = _contract()
    item.update(
        expected_action="clarify",
        clarification_target="region",
        clarification_answers=["Customer region"],
    )
    calls: list[tuple[str, str]] = []

    async def client(
        *, question: str, user_context: Any, session_id: str
    ) -> dict[str, Any]:
        assert user_context.role.value == "Analyst"
        calls.append((question, session_id))
        if len(calls) == 1:
            return {
                "status": "CLARIFICATION_REQUIRED",
                "clarification_question": "Which region?",
                "missing_fields": ["region"],
            }
        return _answer(item["ground_truth_sql"])

    with copied_warehouse(warehouse) as connection:
        result = await evaluate_single_query(
            item, connection, client=client, run_id="r", session_id="s"
        )
    assert calls == [("Count?", "s"), ("Customer region", "s")]
    assert result.first_turn_verdict == "pass" and result.end_to_end_verdict == "pass"
    assert result.turns[0]["executed_sql"] is None
    assert result.turns[1]["session_id"] == "s"


@pytest.mark.asyncio
async def test_drafts_ambiguous_attempts_and_missing_visible_output(
    warehouse: Path,
) -> None:
    item = _contract()
    sql = item["ground_truth_sql"]
    responses = [
        {"status": "SUCCESS", "sql": sql},
        {
            "status": "SUCCESS",
            "artifacts": [
                *_answer(sql)["artifacts"],
                {**_answer(sql)["artifacts"][0], "task_id": "task2"},
            ],
        },
        {key: value for key, value in _answer(sql).items() if key != "data"},
    ]
    with copied_warehouse(warehouse) as connection:
        for response in responses:

            async def client(
                _response: dict[str, Any] = response, **kwargs: Any
            ) -> dict[str, Any]:
                return _response

            result = await evaluate_single_query(item, connection, client=client)
            assert result.first_turn_verdict == "not_assessed"
    assert (
        result.is_execution_match
        and result.turns[0]["reason"] == "user_visible_output_not_confirmed"
    )


@pytest.mark.asyncio
async def test_run_sessions_are_unique_and_journaled(
    warehouse: Path, tmp_path: Path
) -> None:
    item = _contract()
    dataset = tmp_path / "cases.json"
    dataset.write_text(
        json.dumps([item, {**deepcopy(item), "id": "q2", "follow_up_to": "q1"}]),
        encoding="utf-8",
    )
    sessions: list[str] = []

    async def client(
        *, question: str, user_context: Any, session_id: str
    ) -> dict[str, Any]:
        sessions.append(session_id)
        return _answer(item["ground_truth_sql"])

    for index in range(2):
        output = tmp_path / f"run{index}.json"
        result = await run_benchmark(
            str(dataset), db_path=str(warehouse), output_path=str(output), client=client
        )
        assert result.execution_match_count == 2
        assert output.exists() and output.with_suffix(".json.jsonl").exists()
    assert (
        sessions[0] == sessions[1]
        and sessions[2] == sessions[3]
        and sessions[0] != sessions[2]
    )
