"""Detect precision loss using exact source types and SQL expression structure."""

from __future__ import annotations

from sqlglot import exp

from .sql_expression import (
    _infer_exact_decimal_domain,
    _parse_target_numeric_bounds,
    _unwrap_expr,
)


def _exact_result_scale(expr: exp.Expression | None) -> int | None:
    node = _unwrap_expr(expr)
    if node is None:
        return None
    if isinstance(node, exp.Count):
        return 0
    if isinstance(
        node, (exp.Rank, exp.DenseRank, exp.RowNumber, exp.Year, exp.Month, exp.Day)
    ):
        return 0
    if isinstance(node, exp.Extract) and node.this.name.upper() in {
        "YEAR",
        "MONTH",
        "DAY",
        "QUARTER",
        "WEEK",
        "DOW",
        "DOY",
        "ISODOW",
        "ISOYEAR",
        "HOUR",
        "MINUTE",
        "SECOND",
        "MILLISECOND",
        "MICROSECOND",
        "CENTURY",
        "DECADE",
        "MILLENNIUM",
    }:
        return 0
    if isinstance(
        node, (exp.Sum, exp.Min, exp.Max, exp.Filter, exp.Window, exp.Neg, exp.Abs)
    ):
        return _exact_result_scale(node.this)
    if isinstance(node, (exp.Add, exp.Sub, exp.Mul)):
        left, right = _exact_result_scale(node.left), _exact_result_scale(node.right)
        if left is not None and right is not None:
            return left + right if isinstance(node, exp.Mul) else max(left, right)
        return None
    if isinstance(node, exp.Coalesce):
        scales = [
            _exact_result_scale(value)
            for value in [node.this, *node.expressions]
            if not isinstance(value, exp.Null)
        ]
        return (
            max(scales)
            if scales and all(value is not None for value in scales)
            else None
        )
    if isinstance(node, exp.If):
        scales = [
            _exact_result_scale(node.args.get(key))
            for key in ("true", "false")
            if node.args.get(key) is not None
            and not isinstance(node.args.get(key), exp.Null)
        ]
        return (
            max(scales)
            if scales and all(value is not None for value in scales)
            else None
        )
    if isinstance(node, exp.Case):
        values = [branch.args.get("true") for branch in node.args.get("ifs", [])]
        if node.args.get("default") is not None:
            values.append(node.args["default"])
        scales = [
            _exact_result_scale(value)
            for value in values
            if not isinstance(value, exp.Null)
        ]
        return (
            max(scales)
            if scales and all(value is not None for value in scales)
            else None
        )
    if isinstance(node, exp.Cast):
        bounds = _parse_target_numeric_bounds(node.to)
        return bounds[2] if bounds else None
    if isinstance(node, (exp.Round, exp.Trunc)):
        inner = _exact_result_scale(node.this)
        places = _places(node.args.get("decimals"))
        return min(inner, places) if inner is not None and places is not None else None
    domain = _infer_exact_decimal_domain(node)
    return domain[1] if domain else None


def _places(expr: exp.Expression | None) -> int | None:
    if expr is None:
        return 0
    node = _unwrap_expr(expr)
    if isinstance(node, exp.Neg):
        value = _places(node.this)
        return -value if value is not None else None
    if isinstance(node, exp.Literal) and node.is_number:
        try:
            return int(str(node.this))
        except ValueError:
            return None
    return None


def lossy_precision_operations(expr: exp.Expression) -> list[str]:
    """Return value-changing rounding/casts in expressions with known exact scale."""
    losses: list[str] = []
    for node in expr.walk():
        if not isinstance(node, (exp.Round, exp.Trunc, exp.Cast, exp.Floor, exp.Ceil)):
            continue
        scale = _exact_result_scale(node.this)
        if isinstance(node, (exp.Round, exp.Trunc)):
            places = _places(node.args.get("decimals"))
            lossy = scale is None or places is None or places < scale
        elif isinstance(node, (exp.Floor, exp.Ceil)):
            lossy = scale is None or scale > 0
        else:
            bounds = _parse_target_numeric_bounds(node.to)
            if scale is None:
                # Native division/AVG may use floating point. A DECIMAL cast can
                # discard digits even though no finite decimal scale is known.
                lossy = bounds is not None or (
                    isinstance(node.to, exp.DataType)
                    and node.to.this.name in {"FLOAT", "REAL"}
                )
            else:
                lossy = bounds[2] < scale if bounds else scale > 0
        if lossy:
            losses.append(node.sql(dialect="duckdb"))
    return losses
