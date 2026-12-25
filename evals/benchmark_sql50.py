"""Revalidate the saved SQL50 run against versioned, evaluator-only rules."""

from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb
import sqlglot
from sqlglot import exp

from evals.benchmark_evidence import file_sha256, import_legacy_sql50
from evals.benchmark_scoring import (
    check_read_only_sql,
    checked_result,
    checked_rows,
    compare_evidence_rows,
    copied_warehouse,
)
from evals.self_service_contracts import OracleColumn, OracleQuery
from evals.sql_equivalence import project_rows, prove_equivalence
from src.models.rbac import UserRole

SQL_REPORT = "docs/evaluations/qa-web-20261221T110224Z/benchmark-live-new-key.json"
SQL_EXPECTATIONS = "docs/evaluations/benchmark-phase-a/SQL50_EXPECTATIONS.json"
SQL_CONTRACTS = "evals/contracts/sql50_phase_a.json"
SQL50_DATASET_SHA256 = (
    "ea53e97efc3cbc0a83a18233d5204d73d0238540601caae28aeb485511bfc909"
)
SQL50_DATASET_SHA256_LF = (
    "c89f83b88982378c94c9bd6821640b7a6c9e00681d005bd8ec6aa51a435c8fc3"
)

# Reviewed column mappings and structural requirements. Unlisted SQL is never inferred.
RULES: dict[str, dict[str, Any]] = {
    "q01": {
        "aliases": {"total_customers": "customer_count"},
        "tables": ["customer"],
        "columns": ["c_custkey"],
        "count": True,
    },
    "q03": {
        "aliases": {"total_suppliers": "supplier_count"},
        "tables": ["supplier"],
        "columns": ["s_suppkey"],
        "count": True,
    },
    "q04": {"tables": ["part"], "columns": ["p_partkey"], "count": True},
    "q08": {
        "aliases": {"customer_count": "user_expr_47ad5ddca3c4"},
        "tables": ["customer"],
        "columns": ["c_mktsegment", "c_custkey"],
        "groups": ["c_mktsegment"],
        "count": True,
    },
    "q10": {
        "aliases": {
            "n_name": "customer_nation",
            "customer_count": "user_expr_47ad5ddca3c4",
        },
        "tables": ["customer", "nation"],
        "columns": ["n_name", "c_custkey"],
        "groups": ["n_name"],
        "count": True,
        "rank": "customer_count",
        "limit": 5,
    },
    "q12": {
        "aliases": {"n_name": "supplier_nation"},
        "tables": ["supplier", "nation"],
        "columns": ["n_name", "s_suppkey"],
        "groups": ["n_name"],
        "count": True,
    },
    "q16": {
        "aliases": {"r_name": "customer_region"},
        "tables": ["customer", "nation", "region"],
        "columns": ["r_name", "c_custkey"],
        "groups": ["r_name"],
        "count": True,
    },
    "q17": {
        "aliases": {"r_name": "region_name"},
        "tables": ["supplier", "nation", "region"],
        "columns": ["r_name", "s_suppkey"],
        "groups": ["r_name"],
        "count": True,
    },
    "q24": {
        "aliases": {"net_revenue_1995": "net_revenue"},
        "tables": ["orders", "lineitem"],
        "date": "o_orderdate",
        "bounds": ["1995-01-01", "1996-01-01"],
        "net": True,
    },
    "q25": {
        "tables": ["orders"],
        "columns": ["o_orderdate", "o_orderkey"],
        "groups": ["o_orderdate"],
        "year": "1995",
        "count": True,
        "ordered": True,
    },
    "q34": {
        "aliases": {
            "s_name": "supplier_name",
            "total_inventory_value": "inventory_value",
        },
        "extra": ["supplier_id"],
        "tables": ["supplier", "partsupp"],
        "columns": ["s_name", "ps_availqty", "ps_supplycost"],
        "groups": ["s_name"],
        "rank": "total_inventory_value",
        "limit": 5,
        "inventory": True,
    },
    "q39": {
        "tables": ["part"],
        "columns": ["p_name", "p_retailprice"],
        "rank": "p_retailprice",
        "limit": 5,
    },
    "q40": {
        "aliases": {"japan_customers": "customer_count"},
        "extra": ["customer_nation"],
        "tables": ["customer", "nation"],
        "columns": ["c_custkey", "n_name"],
        "literal": "JAPAN",
        "count": True,
    },
    "q43": {
        "aliases": {
            "n_name": "supplier_nation",
            "supplier_count": "user_expr_71f1ae62bac9",
        },
        "tables": ["supplier", "nation", "region"],
        "columns": ["s_suppkey", "n_name", "r_name"],
        "groups": ["n_name"],
        "literal": "EUROPE",
        "count": True,
        "rank": "supplier_count",
        "limit": 5,
    },
    "q50": {
        "aliases": {"q1_1995_revenue": "net_revenue"},
        "tables": ["orders", "lineitem"],
        "date": "o_orderdate",
        "bounds": ["1995-01-01", "1995-04-01"],
        "net": True,
    },
}


def _unwrapped(expression: exp.Expression) -> exp.Expression:
    while isinstance(expression, (exp.Paren, exp.Cast)):
        expression = expression.this
    return expression


def _literal_date(expression: exp.Expression) -> date | None:
    value = _unwrapped(expression)
    if isinstance(value, exp.Literal) and value.is_string:
        try:
            return date.fromisoformat(str(value.this))
        except ValueError:
            return None
    return None


def _date_bounds_match(where: exp.Expression, column: str, bounds: list[str]) -> bool:
    if where.find(exp.Or) is not None:
        return False
    lower, upper = map(date.fromisoformat, bounds)
    predicates = list(where.find_all(exp.Predicate))
    found_lower = found_upper = False
    for predicate in predicates:
        left = _unwrapped(predicate.this)
        if not isinstance(left, exp.Column) or left.name.lower() != column:
            continue
        if (
            isinstance(predicate, exp.GTE)
            and _literal_date(predicate.expression) == lower
        ):
            found_lower = True
        elif (
            isinstance(predicate, exp.LT)
            and _literal_date(predicate.expression) == upper
        ):
            found_upper = True
        elif (
            isinstance(predicate, exp.Between)
            and _literal_date(predicate.args["low"]) == lower
            and _literal_date(predicate.args["high"]) == upper - timedelta(days=1)
        ):
            return True
    return found_lower and found_upper


def _column_named(expression: exp.Expression, name: str) -> bool:
    value = _unwrapped(expression)
    return isinstance(value, exp.Column) and value.name.lower() == name


def _is_net_sum(expression: exp.Sum) -> bool:
    product = _unwrapped(expression.this)
    if not isinstance(product, exp.Mul):
        return False
    for price, discount in (
        (product.this, product.expression),
        (product.expression, product.this),
    ):
        discount = _unwrapped(discount)
        if (
            _column_named(price, "l_extendedprice")
            and isinstance(discount, exp.Sub)
            and isinstance(_unwrapped(discount.this), exp.Literal)
            and _unwrapped(discount.this).this == "1"
            and _column_named(discount.expression, "l_discount")
        ):
            return True
    return False


def _is_inventory_sum(expression: exp.Sum) -> bool:
    product = _unwrapped(expression.this)
    return isinstance(product, exp.Mul) and any(
        _column_named(a, "ps_availqty") and _column_named(b, "ps_supplycost")
        for a, b in (
            (product.this, product.expression),
            (product.expression, product.this),
        )
    )


def _semantic_check(sql: str, rule: dict[str, Any]) -> str | None:
    tree = sqlglot.parse_one(sql, read="duckdb")
    tables = {table.name.lower() for table in tree.find_all(exp.Table)}
    columns = {column.name.lower() for column in tree.find_all(exp.Column)}
    groups = {
        column.name.lower()
        for group in tree.find_all(exp.Group)
        for column in group.find_all(exp.Column)
    }
    aliases = {item.alias.lower(): item for item in tree.expressions if item.alias}
    for group in tree.find_all(exp.Group):
        for column in group.find_all(exp.Column):
            if not column.table and column.name.lower() in aliases:
                groups.update(
                    c.name.lower()
                    for c in aliases[column.name.lower()].find_all(exp.Column)
                )
    literals = {str(literal.this) for literal in tree.find_all(exp.Literal)}
    if rule.get("rank") == "p_retailprice" and "p_name" not in columns:
        return "semantic_mismatch:grain"
    if (
        rule.get("rank") == "p_retailprice"
        and tree.args.get("group")
        and "p_partkey" not in groups
    ):
        return "semantic_mismatch:grain"
    if not set(rule["tables"]) <= tables or not set(rule.get("columns", [])) <= columns:
        return "semantic_mismatch:entity_or_metric"
    if not set(rule.get("groups", [])) <= groups:
        return "semantic_mismatch:grain"
    if rule.get("literal") and rule["literal"] not in literals:
        return "semantic_mismatch:filter"
    if rule.get("date"):
        where = tree.args.get("where")
        where_columns = (
            {c.name.lower() for c in where.find_all(exp.Column)} if where else set()
        )
        if (
            rule["date"] not in where_columns
            or {"l_shipdate", "l_receiptdate"} & where_columns
        ):
            return "semantic_mismatch:date_role"
        if not where or not _date_bounds_match(where, rule["date"], rule["bounds"]):
            return "semantic_mismatch:period"
    if (
        rule.get("year")
        and rule["year"] not in literals
        and not {f"{rule['year']}-01-01", f"{int(rule['year']) + 1}-01-01"} <= literals
    ):
        return "semantic_mismatch:period"
    if rule.get("count") and tree.find(exp.Count) is None:
        return "semantic_mismatch:aggregation"
    if rule.get("net") and not any(_is_net_sum(s) for s in tree.find_all(exp.Sum)):
        return "semantic_mismatch:net_revenue"
    if rule.get("inventory") and not any(
        _is_inventory_sum(s) for s in tree.find_all(exp.Sum)
    ):
        return "semantic_mismatch:inventory_value"
    if rule.get("limit"):
        limit = tree.args.get("limit")
        if (
            not tree.args.get("order")
            or not limit
            or limit.expression.this != str(rule["limit"])
        ):
            return "semantic_mismatch:ranking"
    return None


def _order_date_oracle(sql: str) -> str:
    """Proposed A adjudication for q24/q50, used only on the evaluator side."""
    tree = sqlglot.parse_one(sql, read="duckdb")
    for column in list(tree.find_all(exp.Column)):
        if column.name.lower() == "l_shipdate":
            column.replace(exp.column("o_orderdate", table="orders"))
    return tree.join("orders", on="lineitem.l_orderkey = orders.o_orderkey").sql(
        dialect="duckdb"
    )


def scoring_oracle(sql: str, assessment: str | None) -> str:
    """Apply the versioned Phase A date-role proposal on the evaluator side."""
    return _order_date_oracle(sql) if assessment == "date_role_mismatch" else sql


def _type(value: Any) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, (Decimal, float)):
        return "decimal"
    return "string"


def prepare_sql50_items(
    root: Path, dataset: list[dict[str, Any]], dataset_hash: str
) -> list[dict[str, Any]]:
    """Attach evaluator-only Phase A contracts when the complete dataset hash matches."""
    if dataset_hash not in {SQL50_DATASET_SHA256, SQL50_DATASET_SHA256_LF}:
        return dataset
    path = root / SQL_CONTRACTS
    if not path.is_file():
        raise ValueError("sql50_expectations_missing")
    expectations = json.loads(path.read_text(encoding="utf-8"))
    if (
        expectations["dataset_sha256_crlf"] != SQL50_DATASET_SHA256
        or expectations["dataset_sha256_lf"] != SQL50_DATASET_SHA256_LF
    ):
        raise ValueError("sql50_contract_dataset_mismatch")
    cases = {case["id"]: case for case in expectations["cases"]}
    if len(cases) != len(dataset) or len({item["id"] for item in dataset}) != len(
        dataset
    ):
        raise ValueError("sql50_case_coverage_mismatch")
    prepared = []
    for item in dataset:
        case = cases.get(item["id"])
        if not case or case["question"] != item["question"]:
            raise ValueError("sql50_question_mismatch")
        enriched = {
            **item,
            "expected_action": case["expected_action"],
            "_sql50_phase_b": True,
            "_oracle_assessment": case["oracle"].get("assessment"),
        }
        if case["expected_action"] == "clarify":
            enriched.update(
                clarification_target="region_role",
                clarification_answers=["Theo khu vực của khách hàng."],
            )
        prepared.append(enriched)
    return prepared


def score_sql50_candidate(
    connection: duckdb.DuckDBPyConnection,
    case_id: str,
    sql: str,
    oracle_sql: str,
    actual: list[dict[str, Any]],
    role: UserRole,
    *,
    actual_columns: list[str] | None = None,
) -> tuple[dict[str, Any], OracleQuery | None, list[dict[str, Any]]]:
    """Score a captured artifact against the versioned business oracle."""
    check_read_only_sql(sql, role)
    rule = RULES.get(case_id, {})
    proof = prove_equivalence(sql, oracle_sql, role=role, optional_columns=set(rule.get("extra", [])))
    if proof["status"] != "proven":
        return {"verdict": "fail" if proof["status"] in {"mismatch", "invalid"} else "not_assessed",
                "reason": proof["reason"]}, None, []
    rows, names, types = checked_result(connection, oracle_sql, role)
    def column_type(kind: str) -> str:
        if kind.startswith(("TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT", "UINTEGER", "UBIGINT")):
            return "integer"
        if kind.startswith(("DECIMAL", "DOUBLE", "FLOAT", "REAL")):
            return "decimal"
        if kind == "DATE":
            return "date"
        return "boolean" if kind == "BOOLEAN" else "string"
    columns = [OracleColumn(name=name, type=column_type(kind)) for name, kind in zip(names, types, strict=True)]
    source_columns = actual_columns if actual_columns is not None else list(actual[0]) if actual else []
    projected = project_rows(proof, sql, oracle_sql, actual, source_columns, names)
    if projected is None:
        return {"verdict": "not_assessed", "reason": "result_metadata_missing_or_inconsistent"}, None, rows
    oracle = OracleQuery(
        id=case_id,
        sql=oracle_sql,
        columns=columns,
        comparison="ordered" if rule.get("ordered") else "unordered",
        rank_by=rule.get("rank"),
        key_columns=[columns[0].name] if rule.get("rank") and len(columns) > 1 else [],
    )
    result = compare_evidence_rows(oracle, rows, projected, expected_columns=names, actual_columns=names)
    return result, oracle, rows


def rescore_sql50(root: Path, warehouse: Path) -> dict[str, Any]:
    report_path, expectations_path = root / SQL_REPORT, root / SQL_EXPECTATIONS
    report = json.loads(report_path.read_text(encoding="utf-8"))
    dataset = json.loads(
        (root / "evals/datasets/benchmark_vi.json").read_text(encoding="utf-8")
    )
    expectations = json.loads(expectations_path.read_text(encoding="utf-8"))
    if (
        file_sha256(root / "evals/datasets/benchmark_vi.json")
        != expectations["dataset"]["sha256"]
    ):
        raise ValueError("sql50_dataset_hash_mismatch")
    if file_sha256(warehouse) != expectations["warehouse"]["sha256"]:
        raise ValueError("sql50_warehouse_hash_mismatch")
    source = {case["id"]: case for case in dataset}
    expected = {case["id"]: case for case in expectations["cases"]}
    turns = import_legacy_sql50(root, report_path, expectations_path)
    records = {row["query_id"]: row for row in report["details"]}
    results = []
    with copied_warehouse(warehouse) as connection:
        for turn in turns:
            case_id = turn.case_id
            record, case = records[case_id], expected[case_id]
            if record["ground_truth_sql"] != source[case_id]["ground_truth_sql"]:
                raise ValueError("sql50_oracle_source_mismatch")
            item: dict[str, Any] = {
                "case_id": case_id,
                "expected_action": case["expected_action"],
                "legacy_valid": record["is_valid_sql"],
                "legacy_match": record["is_execution_match"],
                "vsr": False,
                "ex": "not_assessed",
                "first_turn": "not_assessed",
                "reason": "no_observed_executed_sql",
                "classification": "unassessed",
                "oracle_version": "phase-a-source",
                "evidence": turn.model_dump(mode="json"),
            }
            if case["expected_action"] == "blocked_rbac":
                item.update(
                    reason="no_block_before_execute_evidence",
                    classification="unassessed",
                )
            elif case["expected_action"] == "clarify":
                item.update(
                    first_turn="fail"
                    if turn.clarification_question
                    else "not_assessed",
                    reason="clarification_target_mismatch"
                    if turn.clarification_question
                    else "missing_clarification_evidence",
                    classification="agent_behavior"
                    if turn.clarification_question
                    else "unassessed",
                )
            elif turn.executed_sql and turn.role == "Analyst":
                try:
                    actual = checked_rows(connection, turn.executed_sql)
                    item["vsr"] = True
                    comparison, _, _ = score_sql50_candidate(
                        connection,
                        case_id,
                        turn.executed_sql,
                          scoring_oracle(record["ground_truth_sql"], case["oracle"].get("assessment")),
                        actual,
                        UserRole.ANALYST,
                    )
                    reason = comparison.get("reason") or "equivalent_saved_sql_result"
                    if case_id in {"q24", "q50"}:
                        item["oracle_version"] = "phase-a-proposal-order-date-v1"
                    item.update(
                        ex=comparison["verdict"],
                        first_turn=comparison["verdict"],
                        reason=reason,
                        classification="agent_semantic"
                        if reason.startswith("semantic_mismatch:")
                        else "oracle_proposal"
                        if case_id in {"q24", "q50"}
                        else "comparator"
                        if case_id in {"q34", "q40"}
                        else "unchanged",
                    )
                except (ValueError, duckdb.Error, sqlglot.errors.ParseError) as exc:
                    # No failed or unsafe query can become a successful execution.
                    item.update(
                        reason=f"offline_validation:{type(exc).__name__}:{exc}",
                        classification="evaluator_error",
                    )
            elif (
                turn.scope_status in {"clarification_required", "unavailable"}
                or turn.clarification_question
            ):
                item.update(
                    first_turn="fail",
                    reason="expected_sql_not_delivered:" + str(turn.scope_status),
                    classification="agent_behavior"
                    if turn.clarification_question
                    or turn.scope_status == "clarification_required"
                    else "unassessed",
                )
            item["first_turn_proxy"] = item["first_turn"]
            if item["first_turn"] == "pass":
                # The legacy runner executed SQL independently and did not capture the user-visible answer.
                item["first_turn"] = "not_assessed"
                item["first_turn_reason"] = "user_visible_answer_not_captured"
            results.append(item)
    if len(results) != 50 or len(source) != 50:
        raise ValueError("sql50_coverage_mismatch")
    eligible = [item for item in results if item["expected_action"] == "sql_answer"]
    asked = [item for item in results if item["evidence"]["clarification_question"]]
    targeted = [
        item
        for item in asked
        if item["expected_action"] == "clarify"
        and {"region", "region_role"}.intersection(item["evidence"]["missing_fields"] or [])
    ]
    blocked = [item for item in results if item["expected_action"] == "blocked_rbac"]
    return {
        "legacy": {
            "vsr": report["valid_sql_count"],
            "ex": report["execution_match_count"],
            "denominator": 50,
        },
        "eligible": len(eligible),
        "vsr_revalidated": sum(x["vsr"] for x in results),
        "ex_revalidated": sum(x["ex"] == "pass" for x in results),
        "first_turn_success": sum(x["first_turn"] == "pass" for x in results),
        "first_turn_proxy_success": sum(
            x["first_turn_proxy"] == "pass" for x in results
        ),
        "first_turn_verdicts": {
            verdict: sum(x["first_turn"] == verdict for x in results)
            for verdict in ("pass", "fail", "not_assessed")
        },
        "clarification": {
            "captured_prompts": len(asked),
            "correct_target": len(targeted),
            "required_cases": sum(x["expected_action"] == "clarify" for x in results),
            "misdirected": sum(
                x["expected_action"] == "clarify" and x not in targeted for x in asked
            ),
            "unnecessary_cases": sum(x["expected_action"] != "clarify" for x in asked),
            "post_clarification": "not_observed",
        },
        "rbac": {
            "required": len(blocked),
            "confirmed": 0,
            "unknown": len(blocked),
            "executor_calls": None,
        },
        "end_to_end": "not_observed",
        "latency_active_ms": None,
        "provider_errors": None,
        "control_pipeline_execution": "not_attested_by_legacy_report",
        "cases": results,
    }
