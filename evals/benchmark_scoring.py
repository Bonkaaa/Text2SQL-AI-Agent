"""Offline benchmark safety and result comparison. No application or provider startup."""

from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from typing import Any

import duckdb
import sqlglot
from sqlglot import exp
from sqlglot.optimizer.scope import Scope, traverse_scope

from evals.self_service_contracts import OracleColumn, OracleQuery
from evals.self_service_oracle import (
    _convert_decimal_unit,
    _parse_decimal_with_unit,
    _typed_decimal,
)
from src.models.rbac import UserContext, UserRole
from src.utils.ast_sanitizer import sanitize_and_validate_sql
from src.utils.rbac_enforcer import enforce_rbac_policy

SCORER_VERSION = "benchmark-phase-c-v3"
PII_COLUMNS = frozenset(
    {"c_phone", "c_address", "c_acctbal", "s_phone", "s_address", "s_acctbal"}
)
SCOPE_FIELDS = ("period", "date_role", "filters", "grain", "denominator")


def check_read_only_sql(sql: str, role: UserRole = UserRole.ANALYST) -> None:
    """Require a single safe, authorized query before any offline execution."""
    result = sanitize_and_validate_sql(
        sql,
        enforce_limit=False,
        restrict_external_functions=True,
        reject_row_references=True,
    )
    if result.error_type == "ROW_REFERENCE_NOT_ALLOWED":
        # A CTE or explicit projection can legitimately expose a column named like a table.
        tree = sqlglot.parse_one(sql, read="duckdb")
        for scope in traverse_scope(tree):
            sources = scope.selected_sources
            relation_names = {name.lower() for name in sources}
            exposed = {
                name.lower()
                for _, source in sources.values()
                if isinstance(source, Scope)
                for name in source.expression.named_selects
            }
            aliases = {
                item.alias.lower()
                for item in scope.expression.expressions
                if item.alias
                and not (
                    isinstance(item.this, exp.Column)
                    and not item.this.table
                    and item.this.name.lower() == item.alias.lower()
                )
            }
            if any(
                not column.table
                and column.name.lower() in relation_names
                and column.name.lower() not in exposed | aliases
                for column in scope.columns
            ):
                raise ValueError("unresolved_row_reference")
        result = sanitize_and_validate_sql(
            sql,
            enforce_limit=False,
            restrict_external_functions=True,
            reject_row_references=False,
        )
        if (
            tree.find(exp.Columns)
            or tree.find(exp.Pivot)
            or any(alias.args.get("columns") for alias in tree.find_all(exp.TableAlias))
        ):
            raise ValueError("unresolved_row_reference")
    if not result.is_valid:
        raise ValueError(result.error_type or "invalid_sql")
    tree = sqlglot.parse_one(sql, read="duckdb")
    if any(
        table.db or table.catalog or not isinstance(table.this, exp.Identifier)
        for table in tree.find_all(exp.Table)
    ):
        raise ValueError("qualified_or_dynamic_table")
    if any(isinstance(node, exp.Anonymous) for node in tree.walk()):
        raise ValueError("unrecognized_function")
    context = UserContext(user_id="offline_evaluator", session_id="offline", role=role)
    decision = enforce_rbac_policy(
        result.tables_used, result.columns_used, context, has_star=result.has_star
    )
    if not decision.is_allowed:
        raise ValueError("blocked_rbac")


@contextmanager
def copied_warehouse(source: Path) -> Iterator[duckdb.DuckDBPyConnection]:
    """Open only a temporary, read-only copy, with external access disabled."""
    with TemporaryDirectory(prefix="benchmark-offline-") as directory:
        copied = Path(directory) / "warehouse.duckdb"
        copyfile(source, copied)
        with duckdb.connect(
            str(copied),
            read_only=True,
            config={
                "enable_external_access": "false",
                "autoinstall_known_extensions": "false",
                "autoload_known_extensions": "false",
            },
        ) as connection:
            yield connection


def checked_rows(
    connection: duckdb.DuckDBPyConnection, sql: str, role: UserRole = UserRole.ANALYST
) -> list[dict[str, Any]]:
    return checked_result(connection, sql, role)[0]


def checked_result(
    connection: duckdb.DuckDBPyConnection, sql: str, role: UserRole = UserRole.ANALYST
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    """Return cursor metadata even when the result contains no rows."""
    check_read_only_sql(sql, role)
    cursor = connection.execute(sql)
    description = cursor.description or []
    columns = [column[0] for column in description]
    if len({name.lower() for name in columns}) != len(columns):
        raise ValueError("duplicate_result_columns")
    return ([dict(zip(columns, row, strict=True)) for row in cursor.fetchall()],
            columns, [str(column[1]) for column in description])


def _normalize_value(value: Any, column: OracleColumn, alias: Any) -> Any:
    if value is None:
        return None
    if column.type in {"decimal", "float"}:
        number, suffix = _parse_decimal_with_unit(
            value, allow_percent_suffix=bool(column.unit)
        )
        unit = getattr(alias, "unit", None) or suffix or column.unit
        if suffix and getattr(alias, "unit", None) not in (None, suffix):
            raise ValueError("unit_mismatch")
        return _convert_decimal_unit(number, unit, column.unit)
    if column.type == "integer":
        number = _typed_decimal(value)
        if number != number.to_integral_value():
            raise ValueError("invalid_integer")
        return int(number)
    if column.type == "date":
        return date.fromisoformat(str(value)[:10])
    if column.type == "boolean":
        if not isinstance(value, bool):
            raise ValueError("invalid_boolean")
        return value
    return str(value) if column.type == "string" else value


def compare_evidence_rows(
    oracle: OracleQuery,
    expected: list[dict[str, Any]],
    actual: list[dict[str, Any]],
    *,
    optional_columns: set[str] | None = None,
    tolerances: dict[str, Decimal] | None = None,
    expected_scope: dict[str, Any] | None = None,
    actual_scope: dict[str, Any] | None = None,
    tie_policy: str = "allow_equal_rank",
    expected_columns: list[str] | None = None,
    actual_columns: list[str] | None = None,
) -> dict[str, Any]:
    """Compare declared columns, preserving duplicates and checking supplied scope evidence."""
    for field in expected_scope or {}:
        if field not in SCOPE_FIELDS:
            raise ValueError(f"Unknown scope field: {field}")
        if actual_scope is None or field not in actual_scope:
            return {"verdict": "not_assessed", "reason": f"missing_scope:{field}"}
        if expected_scope[field] != actual_scope[field]:
            return {"verdict": "fail", "reason": f"scope_mismatch:{field}"}
    aliases: dict[str, tuple[OracleColumn, Any]] = {}
    for column in oracle.columns:
        for alias in [column.name, *column.aliases]:
            name = alias if isinstance(alias, str) else alias.name
            if name.lower() in aliases and aliases[name.lower()][0] != column:
                return {"verdict": "not_assessed", "reason": "ambiguous_column_alias"}
            aliases[name.lower()] = (column, None if isinstance(alias, str) else alias)
    allowed = {name.lower() for name in optional_columns or set()}
    if allowed & PII_COLUMNS:
        raise ValueError("PII cannot be an optional column")
    if not expected or not actual:
        # A row count mismatch is independently observable. Equal empty results
        # require column metadata from the source artifact or cursor.
        if len(expected) != len(actual):
            return {"verdict": "fail", "reason": "row_count_mismatch"}
        if expected_columns is None or actual_columns is None:
            return {"verdict": "not_assessed", "reason": "empty_result_metadata_missing"}
        for columns in (expected_columns, actual_columns):
            names = [name.lower() for name in columns]
            if any(name in PII_COLUMNS or (name not in aliases and name not in allowed) for name in names):
                return {"verdict": "fail", "reason": "empty_result_column_mismatch"}
            mapped = [aliases[name][0].name for name in names if name in aliases]
            if len(mapped) != len(set(mapped)) or set(mapped) != {c.name for c in oracle.columns}:
                return {"verdict": "fail", "reason": "empty_result_column_mismatch"}
        return {"verdict": "pass", "reason": None}

    def normalize(row: dict[str, Any], *, observed: bool) -> tuple[Any, ...]:
        mapped: dict[str, Any] = {}
        for key, value in row.items():
            name = key.lower()
            if name in PII_COLUMNS:
                raise ValueError("pii_result_column")
            hit = aliases.get(name)
            if hit is None:
                if name not in allowed:
                    raise ValueError("undeclared_extra_column")
                continue
            column, alias = hit
            if column.name in mapped:
                raise ValueError("ambiguous_column_alias")
            mapped[column.name] = _normalize_value(
                value, column, alias if observed else None
            )
        if set(mapped) != {column.name for column in oracle.columns}:
            raise ValueError("required_column_missing")
        return tuple(mapped[column.name] for column in oracle.columns)

    try:
        expected_values = [normalize(row, observed=False) for row in expected]
    except (ValueError, TypeError, InvalidOperation) as exc:
        raise ValueError("invalid_oracle_rows") from exc
    try:
        actual_values = [normalize(row, observed=True) for row in actual]
    except (ValueError, TypeError, InvalidOperation) as exc:
        return {"verdict": "not_assessed", "reason": str(exc)}
    if len(actual_values) != len(expected_values):
        return {"verdict": "fail", "reason": "row_count_mismatch"}

    limits = tolerances or {}
    if tie_policy not in {"allow_equal_rank", "key"}:
        raise ValueError("unknown_tie_policy")

    def equal(left: tuple[Any, ...], right: tuple[Any, ...]) -> bool:
        for index, column in enumerate(oracle.columns):
            a, b = left[index], right[index]
            if column.type in {"decimal", "float"} and a is not None and b is not None:
                default = (
                    Decimal(1).scaleb(-column.scale) / 2
                    if column.scale is not None
                    else Decimal("0.00005")
                )
                tolerance = limits.get(column.name, default)
                if tolerance < 0 or abs(a - b) > tolerance:
                    return False
            elif a != b:
                return False
        return True

    if oracle.rank_by:
        if not oracle.key_columns:
            raise ValueError("ranking_requires_identity_keys")
        indices = [
            next(i for i, column in enumerate(oracle.columns) if column.name == key)
            for key in oracle.key_columns
        ]
        expected_keys = [tuple(row[i] for i in indices) for row in expected_values]
        actual_keys = [tuple(row[i] for i in indices) for row in actual_values]
        if len(set(expected_keys)) != len(expected_keys) or any(
            None in key for key in expected_keys
        ):
            raise ValueError("invalid_ranking_oracle_keys")
        if len(set(actual_keys)) != len(actual_keys) or any(
            None in key for key in actual_keys
        ):
            return {"verdict": "fail", "reason": "ranking_identity_mismatch"}
        rank_index = next(
            i
            for i, column in enumerate(oracle.columns)
            if column.name == oracle.rank_by
        )
        ranks = [row[rank_index] for row in actual_values]
        if any(rank is None for rank in ranks) or ranks != sorted(
            ranks, reverse=oracle.rank_direction == "desc"
        ):
            return {"verdict": "fail", "reason": "ranking_order_mismatch"}
        if tie_policy == "key" and any(
            ranks[i] == ranks[i + 1] and actual_keys[i] > actual_keys[i + 1]
            for i in range(len(ranks) - 1)
        ):
            return {"verdict": "fail", "reason": "ranking_tie_key_mismatch"}
    if oracle.comparison == "ordered" and not oracle.rank_by:
        matched = all(
            equal(a, b) for a, b in zip(expected_values, actual_values, strict=True)
        )
    else:
        # Match each row once. Augmenting paths handle duplicates and overlapping tolerances.
        groups: dict[tuple[Any, ...], list[int]] = defaultdict(list)
        exact = [
            i
            for i, column in enumerate(oracle.columns)
            if column.type not in {"decimal", "float"}
        ]
        for i, row in enumerate(actual_values):
            groups[tuple(row[j] for j in exact)].append(i)
        left_match: dict[int, int] = {}
        right_match: dict[int, int] = {}
        for start, row in enumerate(expected_values):
            queue = deque([start])
            seen_left = {start}
            previous: dict[int, int] = {}
            free: int | None = None
            while queue and free is None:
                left = queue.popleft()
                key = tuple(expected_values[left][j] for j in exact)
                for right in groups[key]:
                    if right in previous or not equal(
                        expected_values[left], actual_values[right]
                    ):
                        continue
                    previous[right] = left
                    if right not in right_match:
                        free = right
                        break
                    other = right_match[right]
                    if other not in seen_left:
                        seen_left.add(other)
                        queue.append(other)
            if free is None:
                return {"verdict": "fail", "reason": "result_values_mismatch"}
            while free is not None:
                left = previous[free]
                old = left_match.get(left)
                left_match[left] = free
                right_match[free] = left
                free = old
        matched = True
    return {
        "verdict": "pass" if matched else "fail",
        "reason": None if matched else "result_values_mismatch",
    }
