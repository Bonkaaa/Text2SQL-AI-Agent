"""Project captured columns only after schema-bound SQL equivalence is proven."""

from __future__ import annotations

import hashlib
from typing import Any

from evals.self_service_contracts import OracleQuery
from evals.sql_equivalence import project_rows, prove_equivalence


def project_equivalent_candidate(
    candidate: dict[str, Any], oracle: OracleQuery
) -> dict[str, Any]:
    # Preserve declared display units on already mapped aliases for the row comparator.
    names = {c.name.lower() for c in oracle.columns}
    aliases = {
        str(a if isinstance(a, str) else a.name).lower(): c.name.lower()
        for c in oracle.columns
        for a in [c.name, *c.aliases]
    }
    observed = [str(c).lower() for c in candidate["columns"]]
    if (
        observed
        and all(c in aliases for c in observed)
        and {aliases[c] for c in observed} == names
    ):
        return candidate
    sql = candidate.get("sql")
    if not isinstance(sql, str) or not sql or oracle.derived_ratios:
        return candidate
    digest = hashlib.sha256(sql.encode()).hexdigest()
    if candidate["coverage"].get("sql_sha256") not in (None, digest):
        return candidate
    proof = prove_equivalence(sql, oracle.sql)
    names = [c.name for c in oracle.columns]
    rows = project_rows(
        proof, sql, oracle.sql, candidate["rows"], candidate["columns"], names
    )
    if rows is None:
        return candidate
    return {
        **candidate,
        "rows": rows,
        "columns": names,
        "coverage": {
            **candidate["coverage"],
            "expression_projection": {
                "version": proof["version"],
                "source_sql_sha256": digest,
                "oracle_sql_sha256": hashlib.sha256(oracle.sql.encode()).hexdigest(),
            },
        },
    }
