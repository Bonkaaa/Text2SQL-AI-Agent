"""Validate the query and lineage supporting stored verification facts."""

import calendar
import re
from decimal import Decimal, InvalidOperation
from typing import Any

from pydantic import ValidationError

from src.agents.analytics.query_budget import sha256_sql
from src.models.analysis import VerifiedFact


def derived_period_table_is_bound(
    table: dict[str, Any],
    query_map: dict[str, set[str]],
    facts: dict[str, dict[str, Any]],
) -> bool:
    """Bind a period rollup to verified source facts and their exact values."""
    proof = table.get("derivation_proof")
    if (
        not isinstance(proof, dict)
        or proof.get("method") != "additive_partition_rollup"
    ):
        return False
    task, attempt, sql_hash = (
        proof.get(key)
        for key in ("source_task_id", "source_attempt_id", "source_sql_hash")
    )
    metric, grain, ids = (
        proof.get(key) for key in ("metric_id", "period_grain", "source_fact_ids")
    )
    if (
        not isinstance(task, str)
        or not isinstance(attempt, str)
        or not attempt
        or not isinstance(sql_hash, str)
        or not any(sha256_sql(sql) == sql_hash for sql in query_map.get(task, set()))
        or table.get("task_id") != f"{task}_rollup"
        or not isinstance(metric, str)
        or not metric
        or grain not in {"quarter", "month", "year"}
        or not isinstance(ids, list)
        or len(ids) != 2
        or not all(isinstance(fid, str) for fid in ids)
        or ids[0] == ids[1]
    ):
        return False
    selected = [facts.get(fid) for fid in ids]
    if any(
        not isinstance(fact, dict)
        or fact.get("verdict") != "verified"
        or fact.get("proof_method") != "additive_partition_rollup"
        or (fact.get("task_id"), fact.get("attempt_id"), fact.get("sql_hash"))
        != (task, attempt, sql_hash)
        or (fact.get("normalized_scope") or {}).get("metric_id") != metric
        for fact in selected
    ):
        return False
    baseline, focal = selected
    if (
        not baseline
        or not focal
        or (baseline.get("metric_or_measure"), focal.get("metric_or_measure"))
        != ("baseline_total", "focal_total")
    ):
        return False
    labels = [fact.get("period_label") for fact in selected if fact]
    if not all(isinstance(label, str) for label in labels):
        return False
    patterns = {
        "quarter": r"Q([1-4])/(\d{4})",
        "month": r"T(\d{1,2})/(\d{4})",
        "year": r"(\d{4})",
    }
    matches = [re.fullmatch(patterns[grain], label) for label in labels]
    if not all(matches):
        return False
    parts = [match.groups() for match in matches if match]
    same_year = grain != "year" and parts[0][1] == parts[1][1]
    if grain == "quarter":
        period_col = "quarter"
        display = [f"Q{n}" if same_year else f"{y}-Q{n}" for n, y in parts]
    elif grain == "month":
        period_col = "month_name"
        if any(not 1 <= int(n) <= 12 for n, _ in parts):
            return False
        display = [calendar.month_name[int(n)] for n, _ in parts]
    else:
        period_col = "year"
        display = [int(part[0]) for part in parts]
    if len(set(display)) != 2:
        return False
    rows = table.get("rows")
    if not isinstance(rows, list) or len(rows) != 2:
        return False
    expected = dict(zip(display, selected, strict=True))
    seen: set[Any] = set()
    try:
        for row in rows:
            if not isinstance(row, dict) or set(row) != {period_col, metric}:
                return False
            label = row[period_col]
            if label not in expected or label in seen:
                return False
            seen.add(label)
            fact = expected[label]
            if not fact or Decimal(str(row[metric])) != Decimal(
                str(fact["canonical_value"])
            ):
                return False
    except (InvalidOperation, KeyError, TypeError, ValueError):
        return False
    return len(seen) == 2


def artifact_matches_lineage(artifact: dict[str, Any], line: dict[str, Any]) -> bool:
    """Check the complete identity of a successful query and its coverage record."""
    task_id, attempt_id, sql = (
        artifact.get(key) for key in ("task_id", "attempt_id", "sql")
    )
    if (
        artifact.get("status") != "SUCCESS"
        or artifact.get("invalidation_reason")
        or not isinstance(task_id, str)
        or not task_id
        or not isinstance(attempt_id, str)
        or not attempt_id
        or not isinstance(sql, str)
        or not sql.strip()
        or line.get("status") != "SUCCESS"
        or line.get("lineage_valid") is not True
        or line.get("lineage_reason") not in (None, "")
        or line.get("task_id") != task_id
        or line.get("attempt_id") != attempt_id
    ):
        return False
    sql_hash = sha256_sql(sql)
    keys = {f"{task_id}:{attempt_id}"}
    if isinstance(artifact.get("artifact_id"), str) and artifact["artifact_id"]:
        keys.add(artifact["artifact_id"])
    return (
        isinstance(line.get("artifact_key"), str)
        and line["artifact_key"] in keys
        and line.get("sql_hash") == sql_hash
        and ("sql_hash" not in artifact or artifact["sql_hash"] == sql_hash)
    )


def verification_facts_are_bound(verification: Any, artifacts: Any) -> bool:
    """Require each fact to reference a successful SQL attempt and valid lineage."""
    if verification is None:
        return True
    if not isinstance(verification, dict):
        return False
    if verification.get("facts") is None:
        return True
    facts = verification["facts"]
    if not isinstance(facts, list):
        return False
    if not facts:
        return True

    lines = verification.get("artifact_lineage")
    if not isinstance(lines, list) or not isinstance(artifacts, list):
        return False
    bound = [
        line
        for line in lines
        if isinstance(line, dict)
        and any(
            isinstance(item, dict) and artifact_matches_lineage(item, line)
            for item in artifacts
        )
    ]
    for raw_fact in facts:
        try:
            fact = VerifiedFact.model_validate(raw_fact)
        except ValidationError:
            return False
        if not fact.attempt_id or not any(
            (fact.task_id, fact.attempt_id, fact.artifact_key, fact.sql_hash)
            == tuple(
                line.get(key)
                for key in ("task_id", "attempt_id", "artifact_key", "sql_hash")
            )
            for line in bound
        ):
            return False
    return True
