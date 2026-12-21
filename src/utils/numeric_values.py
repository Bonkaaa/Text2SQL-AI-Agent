"""Canonical numeric transport, typed serialization, and legacy projection helpers (G1-T5).

Uses Python stdlib Decimal and DuckDB cursor column metadata so exact decimal values
never pass through float before persistence, while legacy API/chart callers receive
non-mutating copies.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from typing import Any, Final

DATA_SCHEMA_VERSION: Final[int] = 1
DATA_ENCODING_TYPED_V1: Final[str] = "typed-v1"

_DECIMAL_TYPE_RE: Final[re.Pattern[str]] = re.compile(
    r"^(?:DECIMAL|NUMERIC)\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)$",
    re.IGNORECASE,
)
_INTEGER_TYPES: Final[frozenset[str]] = frozenset(
    {
        "TINYINT",
        "SMALLINT",
        "INTEGER",
        "INT",
        "INT1",
        "INT2",
        "INT4",
        "INT8",
        "BIGINT",
        "HUGEINT",
        "UTINYINT",
        "USMALLINT",
        "UINTEGER",
        "UBIGINT",
        "UHUGEINT",
        "SHORT",
        "LONG",
        "SIGNED",
    }
)
_DOUBLE_TYPES: Final[frozenset[str]] = frozenset(
    {"DOUBLE", "FLOAT", "FLOAT4", "FLOAT8", "REAL"}
)
_STRING_TYPES: Final[frozenset[str]] = frozenset(
    {"VARCHAR", "TEXT", "STRING", "CHAR", "BPCHAR", "UUID"}
)


def parse_duckdb_type(type_obj: Any) -> dict[str, Any]:
    """Parse a DuckDB cursor type descriptor into canonical column type metadata."""
    if type_obj is None:
        return {"type": "unknown"}
    raw = str(type_obj).strip()
    if not raw:
        return {"type": "unknown"}

    dec_match = _DECIMAL_TYPE_RE.match(raw)
    if dec_match:
        return {
            "type": "decimal",
            "precision": int(dec_match.group(1)),
            "scale": int(dec_match.group(2)),
        }

    upper = raw.upper()
    if upper in {"DECIMAL", "NUMERIC"}:
        return {"type": "decimal"}
    if upper in _INTEGER_TYPES:
        return {"type": "integer"}
    if upper in _DOUBLE_TYPES:
        return {"type": "double"}
    if upper in {"BOOLEAN", "BOOL"}:
        return {"type": "boolean"}
    if upper == "DATE":
        return {"type": "date"}
    if upper.startswith("TIMESTAMP"):
        return {"type": "timestamp"}
    if upper.startswith("TIME"):
        return {"type": "time"}
    if upper in _STRING_TYPES or upper.startswith("VARCHAR"):
        return {"type": "string"}
    return {"type": "unknown", "raw_type": raw}


def infer_column_type_from_values(values: Sequence[Any]) -> dict[str, Any]:
    """Infer canonical column metadata from Python runtime values when cursor metadata is absent.

    Never guesses numeric types from VARCHAR strings or column alias names.
    """
    non_null = [v for v in values if v is not None]
    if not non_null:
        return {"type": "unknown"}

    if all(isinstance(v, bool) for v in non_null):
        return {"type": "boolean"}
    if all(isinstance(v, Decimal) for v in non_null):
        meta: dict[str, Any] = {"type": "decimal"}
        if not all(v.is_finite() for v in non_null):
            return meta
        max_int_digits = 0
        max_scale = 0
        for v in non_null:
            tup = v.as_tuple()
            exp = tup.exponent
            if not isinstance(exp, int):
                return meta
            leading_zeros = 0
            for digit in tup.digits:
                if digit != 0:
                    break
                leading_zeros += 1
            sig_digits = len(tup.digits) - leading_zeros
            scale = max(0, -exp)
            int_digits = (
                (0 if scale > 0 else 1) if sig_digits == 0 else max(0, sig_digits + exp)
            )
            max_int_digits = max(max_int_digits, int_digits)
            max_scale = max(max_scale, scale)
        precision = max(1, max_int_digits + max_scale)
        meta["precision"] = precision
        meta["scale"] = max_scale
        return meta
    if all(isinstance(v, int) and not isinstance(v, bool) for v in non_null):
        return {"type": "integer"}
    if all(
        isinstance(v, (int, float)) and not isinstance(v, bool) for v in non_null
    ):
        return {"type": "double"}
    if all(isinstance(v, datetime) for v in non_null):
        return {"type": "timestamp"}
    if all(isinstance(v, date) and not isinstance(v, datetime) for v in non_null):
        return {"type": "date"}
    if all(isinstance(v, time) for v in non_null):
        return {"type": "time"}
    if all(isinstance(v, str) for v in non_null):
        return {"type": "string"}
    return {"type": "unknown"}


def format_canonical_decimal(value: Decimal) -> str:
    """Serialize Decimal as an exact fixed-point string without scientific notation."""
    if not value.is_finite():
        return str(value)
    return format(value, "f")


def canonicalize_cell(value: Any, col_type: Mapping[str, Any] | None = None) -> Any:
    """Convert one cell value to its canonical typed-v1 JSON-safe representation."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, Decimal):
        return format_canonical_decimal(value)
    if isinstance(value, int):
        if col_type and col_type.get("type") == "decimal":
            return format_canonical_decimal(Decimal(value))
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, str):
        return value
    if isinstance(value, bytes):
        return value.hex()
    return str(value)


def canonicalize_rows(
    columns: Sequence[str],
    rows: Sequence[Sequence[Any]] | Sequence[Mapping[str, Any]],
    cursor_description: Sequence[Any] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Canonicalize warehouse result rows and derive exact column_types metadata."""
    col_list = list(columns)
    column_types: dict[str, dict[str, Any]] = {}

    if cursor_description and len(cursor_description) == len(col_list):
        for col_name, desc in zip(col_list, cursor_description, strict=True):
            type_obj = desc[1] if len(desc) > 1 else None
            column_types[col_name] = parse_duckdb_type(type_obj)

    if not col_list and rows:
        first = rows[0]
        if isinstance(first, Mapping):
            col_list = [str(k) for k in first]

    # Fill any missing/unknown types strictly from actual Python values (never column names).
    if rows:
        for idx, col_name in enumerate(col_list):
            if col_name not in column_types or column_types[col_name].get("type") == "unknown":
                col_values = [
                    row.get(col_name)
                    if isinstance(row, Mapping)
                    else (row[idx] if idx < len(row) else None)
                    for row in rows
                ]
                inferred = infer_column_type_from_values(col_values)
                if inferred.get("type") != "unknown" or col_name not in column_types:
                    column_types[col_name] = inferred
    else:
        for col_name in col_list:
            column_types.setdefault(col_name, {"type": "unknown"})

    canonical_data: list[dict[str, Any]] = []
    for row in rows:
        row_dict: dict[str, Any] = {}
        if isinstance(row, Mapping):
            for col_name in col_list:
                row_dict[col_name] = canonicalize_cell(
                    row.get(col_name), column_types.get(col_name)
                )
        else:
            for col_name, val in zip(col_list, row, strict=False):
                row_dict[col_name] = canonicalize_cell(val, column_types.get(col_name))
        canonical_data.append(row_dict)

    return canonical_data, column_types


def is_canonical_typed_payload(
    data_schema_version: Any,
    data_encoding: Any,
    column_types: Any,
) -> bool:
    """Return True only when explicit canonical typed-v1 metadata is present."""
    return (
        data_schema_version == DATA_SCHEMA_VERSION
        and data_encoding == DATA_ENCODING_TYPED_V1
        and isinstance(column_types, Mapping)
    )


def parse_typed_number(
    value: Any,
    col_type: Mapping[str, Any] | None = None,
) -> Decimal | int | float | None:
    """Read a numeric value using explicit column type metadata without guessing strings."""
    if value is None or isinstance(value, bool):
        return None

    declared = col_type.get("type") if isinstance(col_type, Mapping) else None
    if declared in {"string", "date", "timestamp", "time", "boolean"}:
        return None

    if declared == "decimal":
        if isinstance(value, Decimal):
            return value if value.is_finite() else None
        if isinstance(value, int):
            return Decimal(value)
        if isinstance(value, str):
            try:
                parsed = Decimal(value.strip())
            except InvalidOperation:
                return None
            return parsed if parsed.is_finite() else None
        return None

    if declared == "integer":
        if isinstance(value, int):
            return value
        if isinstance(value, Decimal) and value.is_finite() and value == int(value):
            return int(value)
        return None

    if declared == "double":
        if isinstance(value, (int, float)):
            fval = float(value)
            return fval if math.isfinite(fval) else None
        if isinstance(value, Decimal) and value.is_finite():
            return float(value)
        return None

    # Legacy / untyped payload: accept only native Python numbers; never parse strings.
    if isinstance(value, Decimal):
        return value if value.is_finite() else None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return None


def project_rows_for_legacy_json(
    rows: Sequence[Mapping[str, Any]],
    column_types: Mapping[str, Mapping[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Return a non-mutating copy of rows with typed decimal strings projected to float for legacy UI/charts.

    VARCHAR columns remain untouched even if they look numeric.
    """
    projected: list[dict[str, Any]] = []
    for row in rows:
        copy_row: dict[str, Any] = {}
        for col, val in row.items():
            col_meta = column_types.get(col) if column_types else None
            declared = col_meta.get("type") if isinstance(col_meta, Mapping) else None
            if declared == "decimal" and isinstance(val, str):
                try:
                    copy_row[col] = float(Decimal(val.strip()))
                except InvalidOperation:
                    copy_row[col] = val
            elif isinstance(val, Decimal):
                copy_row[col] = float(val) if val.is_finite() else str(val)
            else:
                copy_row[col] = val
        projected.append(copy_row)
    return projected


def assert_canonical_rows_not_downgraded(
    rows: Sequence[Mapping[str, Any]] | None,
    data_schema_version: Any,
    data_encoding: Any,
    column_types: Mapping[str, Mapping[str, Any]] | None,
) -> None:
    """Fail closed if a canonical typed-v1 payload has float-downgraded decimal columns."""
    if not rows or not is_canonical_typed_payload(
        data_schema_version, data_encoding, column_types
    ):
        return
    assert column_types is not None
    decimal_cols = {
        col
        for col, meta in column_types.items()
        if isinstance(meta, Mapping) and meta.get("type") == "decimal"
    }
    if not decimal_cols:
        return
    for row in rows:
        for col in decimal_cols:
            if col in row and isinstance(row[col], float):
                raise ValueError(
                    f"Canonical typed-v1 decimal column '{col}' cannot be persisted as float"
                )


def serialize_canonical_json(value: Any) -> Any:
    """Explicit canonical JSON serializer without blanket default=str masking type bugs."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, Decimal):
        return format_canonical_decimal(value)
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, Mapping):
        return {str(k): serialize_canonical_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [serialize_canonical_json(item) for item in value]
    raise TypeError(
        f"Unsupported value type '{type(value).__name__}' in canonical JSON serialization"
    )


__all__ = [
    "DATA_ENCODING_TYPED_V1",
    "DATA_SCHEMA_VERSION",
    "assert_canonical_rows_not_downgraded",
    "canonicalize_cell",
    "canonicalize_rows",
    "format_canonical_decimal",
    "infer_column_type_from_values",
    "is_canonical_typed_payload",
    "parse_duckdb_type",
    "parse_typed_number",
    "project_rows_for_legacy_json",
    "serialize_canonical_json",
]
