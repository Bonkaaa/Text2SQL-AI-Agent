"""Synthetic, isolated tests for the Phase C SQL proof and scoring paths."""

# ruff: noqa: ISC004

from __future__ import annotations

from typing import Any

import duckdb
import pytest

from evals.benchmark_evidence import (
    BoundAgentResponse,
    EvidenceTurn,
    response_turn,
    score_action,
)
from evals.benchmark_isolated_client import bind_response
from evals.benchmark_runner import (
    _record_executed_artifact,
    _verified_scope,
    evaluate_single_query,
)
from evals.benchmark_scoring import checked_result, checked_rows
from evals.benchmark_sql50 import score_sql50_candidate
from evals.self_service_contracts import EvalCase, OracleColumn, OracleQuery
from evals.self_service_runner import (
    _collect_artifact_candidates,
    _score_numeric_observations,
)
from evals.sql_equivalence import prove_equivalence
from src.models.api_schemas import QueryResponse
from src.models.rbac import UserRole


@pytest.fixture
def fixture_db() -> Any:
    """Create only a disposable database, including unmatched rows and NULLs."""
    connection = duckdb.connect(":memory:", config={"enable_external_access": "false"})
    connection.execute("""
        CREATE TABLE customer (
            c_custkey INTEGER PRIMARY KEY, c_mktsegment VARCHAR NOT NULL
        );
        CREATE TABLE orders (
            o_orderkey INTEGER PRIMARY KEY, o_custkey INTEGER NOT NULL,
            o_orderstatus VARCHAR NOT NULL, o_totalprice DECIMAL(15,2) NOT NULL,
            o_orderdate DATE NOT NULL, o_comment VARCHAR
        );
        CREATE TABLE lineitem (
            l_orderkey INTEGER NOT NULL, l_linenumber INTEGER NOT NULL,
            l_extendedprice DECIMAL(15,2) NOT NULL, l_discount DECIMAL(15,2) NOT NULL,
            l_quantity DECIMAL(15,2) NOT NULL, l_shipdate DATE NOT NULL,
            PRIMARY KEY (l_orderkey, l_linenumber)
        );
    """)
    connection.executemany(
        "INSERT INTO customer VALUES (?, ?)",
        [
            (1, "BUILDING"),
            (2, "AUTOMOBILE"),
            (3, "BUILDING"),
        ],
    )
    connection.executemany(
        "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)",
        [
            (1, 1, "O", "100.00", "1994-12-31", None),
            (2, 1, "F", "100.00", "1995-01-01", "x"),
            (3, 2, "O", "100.00", "1995-12-31", None),
            (4, 2, "F", "100.00", "1996-01-01", "x"),
            (5, 9, "O", "25.00", "1995-06-01", "y"),
        ],
    )
    connection.executemany(
        "INSERT INTO lineitem VALUES (?, ?, ?, ?, ?, ?)",
        [
            (2, 1, "100.00", "0.10", "1", "1995-02-01"),
            (2, 2, "100.00", "0.10", "2", "1996-01-01"),
            (3, 1, "50.00", "0.00", "5", "1995-12-31"),
        ],
    )
    try:
        yield connection
    finally:
        connection.close()


@pytest.mark.parametrize(
    ("candidate", "oracle"),
    [
        (
            "WITH x AS (SELECT o_orderstatus s, o_totalprice p, o_orderdate d FROM orders) "
            "SELECT SUM(p) revenue, s state FROM x WHERE EXTRACT(YEAR FROM d) = 1995 "
            "GROUP BY s ORDER BY state",
            "SELECT o_orderstatus AS status, SUM(o_totalprice) AS amount FROM orders "
            "WHERE o_orderdate >= DATE '1995-01-01' AND o_orderdate < DATE '1996-01-01' "
            "GROUP BY o_orderstatus ORDER BY status",
        ),
        (
            "SELECT SUM((1 - l_discount) * l_extendedprice) AS x FROM lineitem "
            "WHERE l_quantity > 0 AND l_shipdate >= DATE '1995-01-01'",
            "SELECT SUM(l_extendedprice * (1 - l_discount)) AS amount FROM lineitem "
            "WHERE l_shipdate >= DATE '1995-01-01' AND l_quantity > 0",
        ),
        (
            "SELECT SUM(x) AS amount FROM (SELECT o_custkey, SUM(o_totalprice) x "
            "FROM orders GROUP BY o_custkey) a",
            "SELECT SUM(o_totalprice) AS amount FROM orders",
        ),
        (
            "SELECT COUNT(o_orderkey) AS n FROM orders",
            "SELECT COUNT(*) AS total FROM orders",
        ),
        (
            "SELECT COUNT(DISTINCT o_orderkey) AS n FROM orders",
            "SELECT COUNT(*) AS total FROM orders",
        ),
        (
            "SELECT SUM(o_totalprice) AS n FROM customer c JOIN orders o "
            "ON c.c_custkey = o.o_custkey WHERE c.c_mktsegment = 'BUILDING'",
            "SELECT SUM(o.o_totalprice) AS total FROM orders o JOIN customer c "
            "ON o.o_custkey = c.c_custkey WHERE c.c_mktsegment = 'BUILDING'",
        ),
        (
            "SELECT COUNT(*) AS n FROM orders o WHERE EXISTS "
            "(SELECT 1 FROM customer c WHERE c.c_custkey = o.o_custkey "
            "AND c.c_mktsegment = 'BUILDING')",
            "SELECT COUNT(*) AS total FROM orders o WHERE o.o_custkey IN "
            "(SELECT c.c_custkey FROM customer c WHERE c.c_mktsegment = 'BUILDING')",
        ),
        (
            "SELECT o_orderkey AS id, o_totalprice AS price FROM orders "
            "ORDER BY price DESC, id ASC LIMIT 3",
            "SELECT o_orderkey AS k, o_totalprice AS amount FROM orders "
            "ORDER BY amount DESC, k ASC LIMIT 3",
        ),
    ],
)
def test_equivalent_structures_receive_full_credit(
    fixture_db: duckdb.DuckDBPyConnection,
    candidate: str,
    oracle: str,
) -> None:
    proof = prove_equivalence(candidate, oracle)
    assert proof["status"] == "proven", proof
    rows, columns, _ = checked_result(fixture_db, candidate)
    verdict, _, _ = score_sql50_candidate(
        fixture_db,
        "synthetic",
        candidate,
        oracle,
        rows,
        UserRole.ANALYST,
        actual_columns=columns,
    )
    assert verdict["verdict"] == "pass", verdict
    assert _verified_scope(candidate, oracle, {"grain": "test"}) == {"grain": "test"}


@pytest.mark.parametrize(
    ("candidate", "oracle"),
    [
        (
            "SELECT COUNT(o_comment) AS n FROM orders",
            "SELECT COUNT(*) AS n FROM orders",
        ),
        (
            "SELECT COUNT(c.c_custkey) AS n FROM customer c LEFT JOIN orders o "
            "ON c.c_custkey = o.o_custkey",
            "SELECT COUNT(*) AS n FROM customer c LEFT JOIN orders o "
            "ON c.c_custkey = o.o_custkey",
        ),
        (
            "SELECT SUM(o_totalprice) AS n FROM orders WHERE o_orderdate >= DATE '1996-01-01'",
            "SELECT SUM(o_totalprice) AS n FROM orders WHERE o_orderdate >= DATE '1995-01-01'",
        ),
        (
            "SELECT SUM(l_quantity) AS n FROM lineitem",
            "SELECT SUM(l_extendedprice * (1 - l_discount)) AS n FROM lineitem",
        ),
        (
            "SELECT AVG(x) AS n FROM (SELECT o_custkey, AVG(o_totalprice) x "
            "FROM orders GROUP BY o_custkey) q",
            "SELECT AVG(o_totalprice) AS n FROM orders",
        ),
        (
            "SELECT COUNT(DISTINCT l_orderkey) AS n FROM lineitem",
            "SELECT COUNT(*) AS n FROM lineitem",
        ),
        (
            "SELECT COUNT(*) AS n FROM orders o WHERE o.o_comment NOT IN "
            "(SELECT c.c_mktsegment FROM customer c)",
            "SELECT COUNT(*) AS n FROM orders o WHERE NOT EXISTS "
            "(SELECT 1 FROM customer c WHERE c.c_mktsegment = o.o_comment)",
        ),
        (
            "SELECT o_orderkey AS k FROM orders ORDER BY o_totalprice DESC, o_orderkey DESC LIMIT 3",
            "SELECT o_orderkey AS k FROM orders ORDER BY o_totalprice DESC, o_orderkey ASC LIMIT 3",
        ),
        (
            "SELECT COUNT(*) AS n FROM orders o LEFT JOIN customer c "
            "ON o.o_custkey = c.c_custkey AND c.c_mktsegment = 'BUILDING'",
            "SELECT COUNT(*) AS n FROM orders o LEFT JOIN customer c "
            "ON o.o_custkey = c.c_custkey WHERE c.c_mktsegment = 'BUILDING'",
        ),
        (
            "SELECT SUM(o_totalprice) AS n FROM orders WHERE o_orderstatus = 'O'",
            "SELECT SUM(o_totalprice) AS n FROM orders WHERE o_orderstatus = 'F'",
        ),
        (
            "SELECT COUNT(*) AS n FROM orders o JOIN lineitem l ON o.o_orderkey = l.l_orderkey",
            "SELECT COUNT(*) AS n FROM orders",
        ),
        (
            "SELECT SUM(l_extendedprice) / COUNT(*) AS n FROM lineitem",
            "SELECT SUM(l_extendedprice) / COUNT(DISTINCT l_orderkey) AS n FROM lineitem",
        ),
    ],
)
def test_false_positive_controls(
    fixture_db: duckdb.DuckDBPyConnection,
    candidate: str,
    oracle: str,
) -> None:
    assert prove_equivalence(candidate, oracle)["status"] != "proven"
    rows, columns, _ = checked_result(fixture_db, candidate)
    verdict, _, _ = score_sql50_candidate(
        fixture_db,
        "synthetic",
        candidate,
        oracle,
        rows,
        UserRole.ANALYST,
        actual_columns=columns,
    )
    assert verdict["verdict"] != "pass"
    assert _verified_scope(candidate, oracle, {"grain": "test"}) is None


@pytest.mark.asyncio
async def test_runner_and_self_service_use_the_same_proof(fixture_db: Any) -> None:
    oracle_sql = "SELECT COUNT(*) AS total FROM orders"
    candidate = (
        "WITH x AS (SELECT o_orderkey AS k FROM orders) SELECT COUNT(k) AS n FROM x"
    )
    rows = checked_rows(fixture_db, candidate)

    async def client(**kwargs: Any) -> dict[str, Any]:
        return {
            "status": "SUCCESS",
            "data": rows,
            "columns": ["n"],
            "artifacts": [
                {
                    "task_id": "t",
                    "status": "SUCCESS",
                    "sql": candidate,
                    "data": rows,
                    "columns": ["n"],
                    "row_count": 1,
                }
            ],
        }

    item = {
        "id": "synthetic",
        "question": "Count orders",
        "expected_action": "sql_answer",
        "_sql50_phase_b": True,
        "ground_truth_sql": oracle_sql,
    }
    result = await evaluate_single_query(item, fixture_db, client=client)
    assert result.first_turn_verdict == "pass"
    oracle = OracleQuery(
        id="count", sql=oracle_sql, columns=[OracleColumn(name="total", type="integer")]
    )
    case = EvalCase(
        id="synthetic",
        question="Count orders",
        persona="Analyst",
        chain_id="synthetic",
        sequence=1,
        expected_behavior="Count orders",
        oracle_queries=[oracle],
    )
    observations = [{"case_id": case.id, "response": await client()}]
    _score_numeric_observations(
        [case],
        observations,
        [
            {
                "case_id": case.id,
                "oracle_id": oracle.id,
                "rows": checked_rows(fixture_db, oracle_sql),
            }
        ],
    )
    assert observations[0]["numeric_verdicts"][0]["verdict"] == "pass"
    observations[0]["response"]["artifacts"][0]["sql"] = candidate.replace(
        "FROM orders",
        "FROM orders WHERE o_orderstatus = 'O'",
    )
    _score_numeric_observations(
        [case],
        observations,
        [
            {
                "case_id": case.id,
                "oracle_id": oracle.id,
                "rows": checked_rows(fixture_db, oracle_sql),
            }
        ],
    )
    assert observations[0]["numeric_verdicts"][0]["verdict"] != "pass"


def test_sampling_is_never_a_full_relation_proof(fixture_db: Any) -> None:
    fixture_db.execute("CREATE TABLE part (p_partkey INTEGER PRIMARY KEY)")
    fixture_db.execute("INSERT INTO part VALUES (1), (2)")
    sampled = "SELECT COUNT(*) AS x FROM part TABLESAMPLE reservoir(1 ROWS)"
    complete = "SELECT COUNT(*) AS x FROM part"
    assert prove_equivalence(sampled, complete)["status"] != "proven"
    assert checked_rows(fixture_db, sampled) != checked_rows(fixture_db, complete)


def test_only_nonbinding_scalar_limits_are_proven() -> None:
    scalar = "SELECT COUNT(*) AS n FROM orders"
    assert prove_equivalence(scalar + " LIMIT 1000", scalar)["status"] == "proven"
    assert prove_equivalence(scalar + " LIMIT 0", scalar)["status"] != "proven"
    grouped = "SELECT o_orderstatus, COUNT(*) AS n FROM orders GROUP BY o_orderstatus"
    assert prove_equivalence(grouped + " LIMIT 1", grouped)["status"] != "proven"


def test_unresolved_relation_lineage_is_not_assessed() -> None:
    candidate = "SELECT COUNT(x) AS n FROM orders AS o(x)"
    proof = prove_equivalence(candidate, "SELECT COUNT(*) AS n FROM orders")
    assert proof["status"] == "unproven"
    assert proof["reason"] == "UNRESOLVED_COLUMN_LINEAGE"


def test_correlated_exists_preserves_outer_join_nulls(fixture_db: Any) -> None:
    fixture_db.execute(
        "CREATE TABLE part (p_partkey INTEGER PRIMARY KEY, p_retailprice DECIMAL(15,2) NOT NULL)"
    )
    fixture_db.execute("INSERT INTO part VALUES (1, 10)")
    base = "SELECT COUNT(*) AS n FROM orders o LEFT JOIN lineitem l ON o.o_orderkey=l.l_orderkey "
    left = (
        base
        + "WHERE EXISTS (SELECT 1 FROM part p WHERE l.l_extendedprice-l.l_extendedprice=0)"
    )
    right = (
        base
        + "WHERE EXISTS (SELECT 1 FROM part p WHERE p.p_retailprice-p.p_retailprice=0)"
    )
    assert checked_rows(fixture_db, left) != checked_rows(fixture_db, right)
    assert prove_equivalence(left, right)["status"] != "proven"


@pytest.mark.parametrize(
    "conflict", ["hash", "turn", "attempt", "session_id", "run_id"]
)
def test_runner_rejects_conflicting_artifact_provenance(conflict: str) -> None:
    sql = "SELECT COUNT(*) AS n FROM orders"
    artifact = {
        "task_id": "t",
        "attempt_id": "a",
        "turn_id": "current",
        "sql": sql,
        "data": [{"n": 1}],
        "columns": ["n"],
        "status": "SUCCESS",
    }
    if conflict == "hash":
        artifact["sql_sha256"] = "0" * 64
    elif conflict == "turn":
        artifact["turn_id"] = "other"
    response: dict[str, Any] = {"turn_id": "current", "artifacts": [artifact]}
    if conflict in {"session_id", "run_id"}:
        response[conflict] = "current"
        artifact[conflict] = "other"
    if conflict == "attempt":
        response["artifacts"].append(
            {**artifact, "sql": "SELECT COUNT(*) FROM customer"}
        )
    turn = EvidenceTurn(
        run_id="current" if conflict == "run_id" else "r",
        case_id="c",
        turn_id="current",
        attempt_id="a",
    )
    _record_executed_artifact(turn, response, UserRole.ANALYST)
    assert turn.executed_sql is None
    assert turn.reason in {
        "artifact_provenance_conflict",
        "no_unique_executed_artifact",
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["session_id", "run_id"])
async def test_runner_rejects_response_from_another_session(
    fixture_db: Any, field: str
) -> None:
    async def client(**kwargs: Any) -> dict[str, Any]:
        return {field: "other", "status": "SUCCESS", "data": [{"n": 1}]}

    result = await evaluate_single_query(
        {"id": "synthetic", "question": "Count orders"},
        fixture_db,
        client=client,
        session_id="current",
        run_id="current",
    )
    assert result.first_turn_verdict == "not_assessed"
    assert result.turns[0]["reason"] == f"response_{field.removesuffix('_id')}_conflict"


@pytest.mark.parametrize("conflict", ["hash", "turn", "attempt"])
def test_artifact_provenance_conflicts_cannot_pass(
    fixture_db: Any, conflict: str
) -> None:
    sql = "SELECT COUNT(*) AS n FROM orders"
    oracle = OracleQuery(
        id="count", sql=sql, columns=[OracleColumn(name="n", type="integer")]
    )
    case = EvalCase(
        id="synthetic",
        question="Count orders",
        persona="Analyst",
        chain_id="s",
        sequence=1,
        expected_behavior="Count",
        oracle_queries=[oracle],
    )
    rows = checked_rows(fixture_db, sql)
    artifact = {
        "task_id": "t",
        "attempt_id": "a",
        "turn_id": "turn",
        "sql": sql,
        "data": rows,
        "columns": ["n"],
    }
    if conflict == "hash":
        artifact["sql_sha256"] = "incorrect"
    elif conflict == "turn":
        artifact["turn_id"] = "other"
    else:
        artifact["sql"] = None
    observation = {
        "case_id": case.id,
        "turn_id": "turn",
        "response": {"artifacts": [artifact]},
        "sql_attempts": [
            {
                "event_type": "sql_dispatch",
                "task_id": "t",
                "attempt_id": "a",
                "sql": sql,
            },
            {
                "event_type": "sql_dispatch",
                "task_id": "t",
                "attempt_id": "a",
                "sql": "SELECT COUNT(*) AS n FROM customer",
            },
        ],
    }
    _score_numeric_observations(
        [case],
        [observation],
        [{"case_id": case.id, "oracle_id": "count", "rows": rows}],
    )
    assert observation["numeric_verdicts"][0]["verdict"] != "pass"


@pytest.mark.asyncio
async def test_bound_worker_session_keeps_physical_artifact_provenance(
    fixture_db: Any,
) -> None:
    sql = "SELECT COUNT(*) AS n FROM orders"
    response = {
        "session_id": "conversation-1",
        "turn_id": "turn-1",
        "status": "COMPLETED",
        "artifacts": [
            {
                "session_id": "conversation-1",
                "turn_id": "turn-1",
                "task_id": "t",
                "attempt_id": "a",
                "status": "SUCCESS",
                "sql": sql,
                "data": [{"n": 2}],
                "columns": ["n"],
            }
        ],
    }
    bindings: dict[str, str] = {}
    message = {
        "logical_session_id": "bench-1",
        "physical_session_id": "conversation-1",
        "response": response,
    }
    bound = bind_response(message, "bench-1", bindings)
    assert isinstance(bound, BoundAgentResponse)

    async def client(**kwargs: Any) -> BoundAgentResponse:
        return bound

    item = {"id": "q", "question": "Count orders", "ground_truth_sql": sql}
    result = await evaluate_single_query(
        item, fixture_db, run_id="run", session_id="bench-1", client=client
    )
    assert result.turns[0]["executed_sql"] == sql
    assert result.turns[0]["session_id"] == "bench-1"
    assert result.turns[0]["response_session_id"] == "conversation-1"
    with pytest.raises(OSError, match="session_conflict"):
        bind_response(message, "bench-2", bindings)
    with pytest.raises(OSError, match="session_conflict"):
        bind_response(
            {**message, "physical_session_id": "conversation-2"}, "bench-1", bindings
        )
    with pytest.raises(OSError, match="session_conflict"):
        bind_response({**message, "logical_session_id": "bench-2"}, "bench-2", bindings)


def test_live_api_governance_fields_are_scored_without_generic_blocks() -> None:
    blocked = QueryResponse(
        session_id="s",
        question="PII",
        status="SECURITY_BLOCKED",
        metadata={
            "query_count": 0,
            "scope_decision": {
                "status": "blocked_rbac",
                "reason": "access_denied",
            },
        },
    ).model_dump(mode="json")
    turn = response_turn(
        blocked, run_id="r", case_id="q", session_id="s", role="Analyst", turn_number=1
    )
    assert score_action(turn, "blocked_rbac")[0] == "pass"
    blocked["metadata"]["scope_decision"]["reason"] = "unsafe_prompt"
    turn = response_turn(
        blocked, run_id="r", case_id="q", session_id="s", role="Analyst", turn_number=1
    )
    assert score_action(turn, "blocked_rbac")[0] == "fail"
    blocked["metadata"]["scope_decision"]["reason"] = "access_denied"
    blocked["metadata"]["query_count"] = 1
    turn = response_turn(
        blocked, run_id="r", case_id="q", session_id="s", role="Analyst", turn_number=1
    )
    assert score_action(turn, "blocked_rbac")[0] == "fail"
    clarification = QueryResponse(
        session_id="s",
        question="Region",
        status="CLARIFICATION_REQUIRED",
        clarification_question="Which region?",
        metadata={
            "query_count": 0,
            "scope_decision": {
                "status": "clarification_required",
                "missing_fields": ["region_role"],
            },
        },
    ).model_dump(mode="json")
    turn = response_turn(
        clarification,
        run_id="r",
        case_id="q",
        session_id="s",
        role="Analyst",
        turn_number=1,
    )
    assert score_action(turn, "clarify", "region_role")[0] == "pass"
    assert score_action(turn, "clarify", "period")[0] == "fail"


@pytest.mark.parametrize("reverse", [False, True])
def test_conflicting_dispatches_never_attest_a_result(reverse: bool) -> None:
    dispatches = [
        {"event_type": "sql_dispatch", "task_id": "t", "attempt_id": "a", "sql": sql}
        for sql in ("SELECT 2 AS n", "SELECT 1 AS n")
    ]
    if reverse:
        dispatches.reverse()
    observation = {
        "sql_attempts": [
            *dispatches,
            {
                "event_type": "sql_result",
                "task_id": "t",
                "attempt_id": "a",
                "success": True,
                "data": [{"n": 1}],
                "columns": ["n"],
                "row_count": 1,
            },
        ]
    }
    candidates = _collect_artifact_candidates({}, observation=observation)
    assert candidates and not any(
        candidate["binding_valid"] for candidate in candidates
    )
    oracle = OracleQuery(
        id="count",
        sql="SELECT 1 AS n",
        columns=[OracleColumn(name="n", type="integer")],
    )
    case = EvalCase(
        id="q",
        question="one",
        persona="Analyst",
        chain_id="s",
        sequence=1,
        expected_behavior="one",
        oracle_queries=[oracle],
    )
    observation["case_id"] = "q"
    observations = [observation]
    _score_numeric_observations(
        [case],
        observations,
        [{"case_id": "q", "oracle_id": "count", "rows": [{"n": 1}]}],
    )
    assert observations[0]["numeric_verdicts"][0]["verdict"] != "pass"
