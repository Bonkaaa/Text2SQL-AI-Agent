"""Independent execution and comparison of eval oracle results."""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation, localcontext
from itertools import pairwise
from typing import Any, Literal

import duckdb

from evals.self_service_contracts import (
    ColumnAlias,
    EvalInputError,
    OracleColumn,
    OracleQuery,
    _column_alias_entries,
    _oracle_alias_index,
    validate_select,
)

UNIT_LABELS: dict[str, Literal["ratio", "percent"]] = {
    "percent": "percent",
    "percentage": "percent",
    "pct": "percent",
    "ratio": "ratio",
    "proportion": "ratio",
}


def _normalize_unit_label(value: Any) -> Literal["ratio", "percent"] | None:
    if isinstance(value, dict):
        raw = value.get("unit") or value.get("format")
    else:
        raw = value
    if not isinstance(raw, str):
        return None
    return UNIT_LABELS.get(raw.strip().lower())


def _typed_decimal(value: Any) -> Decimal:
    if isinstance(value, dict) and value.get("$type") == "decimal":
        value = value["value"]
    if isinstance(value, bool):
        raise TypeError(f"Expected a decimal value, got {value!r}")
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Expected a decimal value, got {value!r}") from exc
    if not number.is_finite():
        raise ValueError(f"Expected a finite decimal value, got {value!r}")
    return number


def _parse_decimal_with_unit(
    value: Any, *, allow_percent_suffix: bool
) -> tuple[Decimal, Literal["percent"] | None]:
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.endswith("%"):
            if not allow_percent_suffix:
                raise ValueError(f"Unexpected percent suffix in {value!r}")
            return _typed_decimal(stripped[:-1].strip()), "percent"
    return _typed_decimal(value), None


def _convert_decimal_unit(
    value: Decimal,
    from_unit: Literal["ratio", "percent"] | None,
    to_unit: Literal["ratio", "percent"] | None,
) -> Decimal:
    if from_unit == to_unit or from_unit is None or to_unit is None:
        return value
    prec = max(64, len(value.as_tuple().digits) + 16)
    with localcontext() as ctx:
        ctx.prec = prec
        if from_unit == "ratio" and to_unit == "percent":
            return value * Decimal(100)
        if from_unit == "percent" and to_unit == "ratio":
            return value / Decimal(100)
    raise ValueError(f"Unsupported unit conversion {from_unit!r} -> {to_unit!r}")


def _map_column_names(
    keys: list[str],
    oracle: OracleQuery,
    alias_index: dict[str, tuple[OracleColumn, ColumnAlias | None]],
) -> tuple[dict[str, tuple[str, ColumnAlias | None]] | None, dict[str, Any] | None]:
    by_lower: dict[str, list[str]] = defaultdict(list)
    for key in keys:
        by_lower[key.lower()].append(key)
    duplicate_keys = {
        lowered: sorted(names) for lowered, names in by_lower.items() if len(names) > 1
    }
    if duplicate_keys:
        return None, {
            "verdict": "not_assessed",
            "reason": "ambiguous_column_alias",
            "details": {
                "duplicate_actual_keys": duplicate_keys,
                "actual_columns": sorted(keys),
            },
        }
    matched_by_column: dict[str, list[tuple[str, ColumnAlias | None]]] = defaultdict(
        list
    )
    for key in keys:
        hit = alias_index.get(key.lower())
        if hit is not None:
            column, spec = hit
            matched_by_column[column.name].append((key, spec))
    ambiguous_columns = {
        column.name: sorted(key for key, _ in matched_by_column[column.name])
        for column in oracle.columns
        if len(matched_by_column[column.name]) > 1
    }
    if ambiguous_columns:
        return None, {
            "verdict": "not_assessed",
            "reason": "ambiguous_column_alias",
            "details": {
                "ambiguous_columns": ambiguous_columns,
                "actual_columns": sorted(keys),
            },
        }
    missing_columns = [
        column.name for column in oracle.columns if not matched_by_column[column.name]
    ]
    if missing_columns:
        return None, {
            "verdict": "not_assessed",
            "reason": "result_columns_not_mappable",
            "details": {
                "unmapped_columns": missing_columns,
                "actual_columns": sorted(keys),
            },
        }
    return (
        {column.name: matched_by_column[column.name][0] for column in oracle.columns},
        None,
    )


def _raw_column_value(row: dict[str, Any], oracle: OracleQuery, name: str) -> Any:
    column = next(column for column in oracle.columns if column.name == name)
    alias_names = {entry[0] for entry in _column_alias_entries(column)}
    matches = [key for key in row if key.lower() in alias_names]
    if len(matches) != 1:
        raise ValueError(f"Cannot map ranking input {name}")
    return row[matches[0]]


def _exact_rank_value(
    row: dict[str, Any],
    oracle: OracleQuery,
    *,
    actual_unit: Literal["ratio", "percent"] | None = None,
) -> Decimal:
    if oracle.rank_by is None:
        raise ValueError("Ranking column is not configured")
    ratio = next(
        (value for value in oracle.derived_ratios if value.name == oracle.rank_by),
        None,
    )
    if ratio:
        numerator = _typed_decimal(_raw_column_value(row, oracle, ratio.numerator))
        denominator = _typed_decimal(_raw_column_value(row, oracle, ratio.denominator))
        if denominator == 0:
            raise ValueError("Ranking ratio denominator is zero")
        prec = max(
            64,
            len(numerator.as_tuple().digits) + len(denominator.as_tuple().digits) + 16,
        )
        with localcontext() as ctx:
            ctx.prec = prec
            return numerator / denominator
    rank_column = next(
        column for column in oracle.columns if column.name == oracle.rank_by
    )
    raw_value = _raw_column_value(row, oracle, oracle.rank_by)
    value, suffix_unit = _parse_decimal_with_unit(
        raw_value, allow_percent_suffix=(rank_column.unit is not None)
    )
    source_unit = suffix_unit or actual_unit or rank_column.unit
    return _convert_decimal_unit(value, source_unit, rank_column.unit)


def _normalize(
    value: Any,
    column: OracleColumn,
    *,
    scale_override: int | None = None,
    allow_percent_suffix: bool = False,
) -> Any:
    if value is None:
        return None
    if column.type == "decimal":
        number, _ = _parse_decimal_with_unit(
            value, allow_percent_suffix=allow_percent_suffix
        )
        scale = column.scale if scale_override is None else scale_override
        if scale is not None:
            quantum = Decimal(1).scaleb(-scale)
            number = number.quantize(quantum, rounding=ROUND_HALF_UP)
        return number
    if column.type == "integer":
        number = _typed_decimal(value)
        if number != number.to_integral_value():
            raise ValueError(f"Expected an integer, got {value!r}")
        return int(number)
    if column.type == "date":
        return date.fromisoformat(str(value)[:10])
    if column.type == "string":
        return str(value)
    if column.type == "boolean":
        return bool(value)
    if column.type == "float":
        return float(value)
    return value


def _resolve_decimal_comparisons(
    oracle: OracleQuery,
    actual: list[dict[str, Any]],
    actual_mappings: list[dict[str, tuple[str, ColumnAlias | None]]],
    column_units: dict[str, Any] | None,
) -> tuple[
    dict[str, tuple[Literal["ratio", "percent"] | None, int | None]] | None,
    dict[str, Any] | None,
]:
    normalized_units = {
        str(key).lower(): _normalize_unit_label(value)
        for key, value in (column_units or {}).items()
    }
    specs: dict[str, tuple[Literal["ratio", "percent"] | None, int | None]] = {}
    for column in oracle.columns:
        if column.type != "decimal":
            continue
        effective_units: set[Literal["ratio", "percent"] | None] = set()
        alias_scales: set[int] = set()
        alias_declared_units: set[Literal["ratio", "percent"]] = set()
        saw_percent_suffix = False
        saw_bare_value = False
        for row, mapping in zip(actual, actual_mappings, strict=True):
            actual_key, alias_spec = mapping[column.name]
            alias_unit = alias_spec.unit if alias_spec else None
            if alias_unit is not None:
                alias_declared_units.add(alias_unit)
            if alias_spec is not None and alias_spec.scale is not None:
                alias_scales.add(alias_spec.scale)
            artifact_unit = normalized_units.get(actual_key.lower())
            if (
                alias_unit is not None
                and artifact_unit is not None
                and alias_unit != artifact_unit
            ):
                return None, {
                    "verdict": "fail",
                    "reason": "unit_mismatch",
                    "details": {
                        "column": column.name,
                        "actual_column": actual_key,
                        "alias_unit": alias_unit,
                        "artifact_unit": artifact_unit,
                    },
                }
            declared_unit = alias_unit or artifact_unit
            raw_value = row[actual_key]
            value_unit: Literal["percent"] | None = None
            if raw_value is not None:
                if isinstance(raw_value, str) and raw_value.strip().endswith("%"):
                    if column.unit is None:
                        return None, {
                            "verdict": "fail",
                            "reason": "actual_value_invalid",
                        }
                    if declared_unit == "ratio":
                        return None, {
                            "verdict": "fail",
                            "reason": "unit_mismatch",
                            "details": {
                                "column": column.name,
                                "actual_column": actual_key,
                                "declared_unit": "ratio",
                                "value_unit": "percent",
                            },
                        }
                    value_unit = "percent"
                    saw_percent_suffix = True
                else:
                    saw_bare_value = True
            effective_units.add(declared_unit or value_unit or column.unit)
        if (
            saw_percent_suffix
            and saw_bare_value
            and "percent" not in alias_declared_units
        ):
            artifact_all_percent = bool(actual) and all(
                normalized_units.get(mapping[column.name][0].lower()) == "percent"
                for mapping in actual_mappings
            )
            if not artifact_all_percent:
                return None, {
                    "verdict": "fail",
                    "reason": "unit_mismatch",
                    "details": {
                        "column": column.name,
                        "issue": "mixed_percent_and_bare_values",
                    },
                }
        if len(effective_units) > 1:
            return None, {
                "verdict": "fail",
                "reason": "unit_mismatch",
                "details": {
                    "column": column.name,
                    "observed_units": sorted(str(unit) for unit in effective_units),
                },
            }
        effective_unit = next(iter(effective_units), column.unit)
        if effective_unit == column.unit:
            if len(alias_scales) > 1:
                return None, {
                    "verdict": "fail",
                    "reason": "unit_mismatch",
                    "details": {
                        "column": column.name,
                        "observed_scales": sorted(alias_scales),
                    },
                }
            comparison_scale = next(iter(alias_scales), column.scale)
            specs[column.name] = (column.unit, comparison_scale)
            continue
        allowed_conversion = column.unit is not None and (
            effective_unit in alias_declared_units
            or column.display_unit == effective_unit
        )
        if not allowed_conversion:
            return None, {
                "verdict": "fail",
                "reason": "unit_mismatch",
                "details": {
                    "column": column.name,
                    "expected_unit": column.unit,
                    "actual_unit": effective_unit,
                },
            }
        if len(alias_scales) > 1:
            return None, {
                "verdict": "fail",
                "reason": "unit_mismatch",
                "details": {
                    "column": column.name,
                    "observed_scales": sorted(alias_scales),
                },
            }
        comparison_scale = (
            next(iter(alias_scales))
            if alias_scales
            else (
                column.display_scale if column.display_unit == effective_unit else None
            )
        )
        if comparison_scale is None:
            return None, {
                "verdict": "fail",
                "reason": "unit_precision_undeclared",
                "details": {"column": column.name, "actual_unit": effective_unit},
            }
        specs[column.name] = (effective_unit, comparison_scale)
    return specs, None


def compare_rows(
    oracle: OracleQuery,
    expected: list[dict[str, Any]],
    actual: list[dict[str, Any]],
    *,
    column_units: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if oracle.max_rows is not None and len(actual) > oracle.max_rows:
        return {"verdict": "fail", "reason": "row_limit_exceeded"}
    alias_index, oracle_ambiguous = _oracle_alias_index(oracle)
    if oracle_ambiguous:
        return {
            "verdict": "not_assessed",
            "reason": "ambiguous_column_alias",
            "details": {"ambiguous_aliases": oracle_ambiguous},
        }
    expected_mappings: list[dict[str, tuple[str, ColumnAlias | None]]] = []
    for row in expected:
        mapped, mapping_error = _map_column_names(list(row.keys()), oracle, alias_index)
        if mapping_error is not None or mapped is None:
            return mapping_error or {
                "verdict": "not_assessed",
                "reason": "result_columns_not_mappable",
            }
        expected_mappings.append(mapped)
    actual_mappings: list[dict[str, tuple[str, ColumnAlias | None]]] = []
    for row in actual:
        mapped, mapping_error = _map_column_names(list(row.keys()), oracle, alias_index)
        if mapping_error is not None or mapped is None:
            return mapping_error or {
                "verdict": "not_assessed",
                "reason": "result_columns_not_mappable",
            }
        actual_mappings.append(mapped)
    decimal_specs, unit_error = _resolve_decimal_comparisons(
        oracle, actual, actual_mappings, column_units
    )
    if unit_error is not None or decimal_specs is None:
        return unit_error or {"verdict": "fail", "reason": "unit_mismatch"}

    ratios_by_name = {ratio.name: ratio for ratio in oracle.derived_ratios}

    def normalize_expected_row(
        row: dict[str, Any], mapping: dict[str, tuple[str, ColumnAlias | None]]
    ) -> dict[str, Any]:
        normalized: dict[str, Any] = {}
        for column in oracle.columns:
            raw_key, _ = mapping[column.name]
            raw_value = row[raw_key]
            if column.type == "decimal" and raw_value is not None:
                comparison_unit, comparison_scale = decimal_specs[column.name]
                ratio = ratios_by_name.get(column.name)
                if ratio is not None:
                    num_key, _ = mapping[ratio.numerator]
                    den_key, _ = mapping[ratio.denominator]
                    denominator = _typed_decimal(row[den_key])
                    if denominator == 0:
                        raise ValueError("Expected derived ratio denominator is zero")
                    number = _typed_decimal(row[num_key]) / denominator
                    source_unit: Literal["ratio", "percent"] | None = "ratio"
                    if ratio.unit == "percent":
                        number = number * Decimal(100)
                        source_unit = "percent"
                else:
                    number = _typed_decimal(raw_value)
                    source_unit = column.unit
                number = _convert_decimal_unit(number, source_unit, comparison_unit)
                if comparison_scale is not None:
                    quantum = Decimal(1).scaleb(-comparison_scale)
                    number = number.quantize(quantum, rounding=ROUND_HALF_UP)
                normalized[column.name] = number
            else:
                normalized[column.name] = _normalize(raw_value, column)
        return normalized

    def normalize_actual_row(
        row: dict[str, Any], mapping: dict[str, tuple[str, ColumnAlias | None]]
    ) -> dict[str, Any]:
        normalized: dict[str, Any] = {}
        for column in oracle.columns:
            raw_key, _ = mapping[column.name]
            raw_value = row[raw_key]
            if column.type == "decimal":
                comparison_unit, comparison_scale = decimal_specs[column.name]
                normalized[column.name] = _normalize(
                    raw_value,
                    column,
                    scale_override=comparison_scale,
                    allow_percent_suffix=(
                        comparison_unit == "percent" and column.unit is not None
                    ),
                )
            else:
                normalized[column.name] = _normalize(raw_value, column)
        return normalized

    try:
        expected_values = [
            normalize_expected_row(row, mapping)
            for row, mapping in zip(expected, expected_mappings, strict=True)
        ]
    except (InvalidOperation, OverflowError, TypeError, ValueError) as exc:
        raise EvalInputError(
            f"Oracle {oracle.id} expected rows do not match the declared column types"
        ) from exc
    try:
        actual_values = [
            normalize_actual_row(row, mapping)
            for row, mapping in zip(actual, actual_mappings, strict=True)
        ]
    except (InvalidOperation, OverflowError, TypeError, ValueError):
        return {
            "verdict": "fail",
            "reason": "actual_value_invalid",
        }
    if oracle.rank_by:
        try:
            reverse = oracle.rank_direction == "desc"

            def out_of_order(ranks: list[Decimal]) -> bool:
                return any(
                    (left < right if reverse else left > right)
                    for left, right in pairwise(ranks)
                )

            actual_rank_unit = (
                decimal_specs[oracle.rank_by][0]
                if oracle.rank_by in decimal_specs
                else None
            )
            actual_ranks = [
                _exact_rank_value(row, oracle, actual_unit=actual_rank_unit)
                for row in actual
            ]
            if out_of_order(actual_ranks):
                return {"verdict": "fail", "reason": "ranking_order_mismatch"}

            oracle_ranks_by_key: dict[tuple[Any, ...], Decimal] = {}
            for raw_row, normalized_row in zip(expected, expected_values, strict=True):
                key = tuple(normalized_row[name] for name in oracle.key_columns)
                if key in oracle_ranks_by_key:
                    raise ValueError("Oracle ranking keys are not unique")
                oracle_ranks_by_key[key] = _exact_rank_value(raw_row, oracle)
            actual_keys = [
                tuple(row[name] for name in oracle.key_columns) for row in actual_values
            ]
            if any(key not in oracle_ranks_by_key for key in actual_keys):
                return {"verdict": "fail", "reason": "result_values_mismatch"}
            actual_oracle_ranks = [oracle_ranks_by_key[key] for key in actual_keys]
            if out_of_order(actual_oracle_ranks):
                return {"verdict": "fail", "reason": "ranking_order_mismatch"}
        except (TypeError, ValueError):
            return {"verdict": "not_assessed", "reason": "ranking_column_invalid"}

    def row_key(row: dict[str, Any]) -> tuple[Any, ...]:
        return tuple(row[name] for name in oracle.key_columns)

    if oracle.comparison == "ordered" and not oracle.rank_by:
        paired = zip(expected_values, actual_values, strict=False)
        matched = len(expected_values) == len(actual_values) and all(
            expected_row == actual_row for expected_row, actual_row in paired
        )
    else:
        if oracle.key_columns:
            expected_values.sort(key=row_key)
            actual_values.sort(key=row_key)
        else:
            expected_values.sort(key=lambda row: repr(sorted(row.items())))
            actual_values.sort(key=lambda row: repr(sorted(row.items())))
        matched = expected_values == actual_values
    return {
        "verdict": "pass" if matched else "fail",
        "reason": None if matched else "result_values_mismatch",
        "expected_rows": len(expected_values),
        "actual_rows": len(actual_values),
    }


def _oracle_rows(
    connection: duckdb.DuckDBPyConnection, query: OracleQuery
) -> list[dict[str, Any]]:
    validate_select(query.sql)
    cursor = connection.execute(query.sql)
    names = [item[0] for item in cursor.description or []]
    derived_names = {ratio.name.lower() for ratio in query.derived_ratios}
    output_columns = [
        column for column in query.columns if column.name.lower() not in derived_names
    ]
    if [name.lower() for name in names] != [
        column.name.lower() for column in output_columns
    ]:
        raise EvalInputError(
            f"Oracle {query.id} output columns do not match its schema"
        )
    rows = cursor.fetchmany(query.max_result_rows + 1)
    if len(rows) > query.max_result_rows:
        raise EvalInputError(f"Oracle {query.id} exceeds its result row cap")
    result = [dict(zip(names, row, strict=True)) for row in rows]
    columns_by_name = {column.name.lower(): column for column in output_columns}
    for item in result:
        for name, value in item.items():
            column = columns_by_name[name.lower()]
            valid_type = (
                value is None
                or column.type == "any"
                or (
                    column.type == "decimal"
                    and isinstance(value, (Decimal, int))
                    and not isinstance(value, bool)
                    and _typed_decimal(value).is_finite()
                )
                or (
                    column.type == "integer"
                    and isinstance(value, int)
                    and not isinstance(value, bool)
                )
                or (column.type == "string" and isinstance(value, str))
                or (column.type == "date" and isinstance(value, date))
                or (column.type == "boolean" and isinstance(value, bool))
                or (
                    column.type == "float"
                    and isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and math.isfinite(float(value))
                )
            )
            if not valid_type:
                raise EvalInputError(
                    f"Oracle {query.id} column {column.name} has a value incompatible "
                    f"with declared type {column.type}"
                )
    for item in result:
        for ratio in query.derived_ratios:
            denominator = Decimal(str(item[ratio.denominator]))
            if denominator == 0:
                raise EvalInputError(f"Oracle {query.id} has a zero ratio denominator")
            value = Decimal(str(item[ratio.numerator])) / denominator
            if ratio.unit == "percent":
                value = value * Decimal(100)
            quantum = Decimal(1).scaleb(-ratio.scale)
            item[ratio.name] = value.quantize(quantum, rounding=ROUND_HALF_UP)
    return result
