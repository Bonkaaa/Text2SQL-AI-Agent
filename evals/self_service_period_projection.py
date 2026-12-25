"""SQL-backed period projections for evaluation only; never infer labels from values."""

from __future__ import annotations

import hashlib
from datetime import date
from typing import Any

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from evals.self_service_contracts import OracleQuery
from evals.sql_equivalence import period_projection_shape_matches

Span = tuple[int, int]
_ALL: list[Span] = [(1, date.max.toordinal() + 1)]
_DATES = {"o_orderdate", "l_shipdate", "l_receiptdate", "l_commitdate"}


def _union(spans: list[Span]) -> list[Span]:
    result: list[Span] = []
    for low, high in sorted(spans):
        if low >= high:
            continue
        if result and low <= result[-1][1]:
            result[-1] = (result[-1][0], max(high, result[-1][1]))
        else:
            result.append((low, high))
    return result


def _intersect(left: list[Span], right: list[Span]) -> list[Span]:
    return _union([(max(a, c), min(b, d)) for a, b in left for c, d in right])


def _subtract(left: list[Span], right: list[Span]) -> list[Span]:
    result = left
    for low, high in right:
        next_result = []
        for start, end in result:
            next_result.extend([(start, min(end, low)), (max(start, high), end)])
        result = _union(next_result)
    return result


def _date_literal(node: exp.Expression) -> int | None:
    node = node.unnest()
    if isinstance(node, exp.Cast):
        if node.to.this != exp.DataType.Type.DATE:
            return None
        node = node.this
    if isinstance(node, exp.Literal) and node.is_string:
        try:
            return date.fromisoformat(node.this).toordinal()
        except ValueError:
            return None
    return None


def _spans(node: exp.Expression, column: str) -> list[Span] | None:
    node = node.unnest()
    if isinstance(node, (exp.And, exp.Or)):
        left, right = _spans(node.this, column), _spans(node.expression, column)
        if left is None or right is None:
            return None
        return _intersect(left, right) if isinstance(node, exp.And) else _union(left + right)
    if not isinstance(node, (exp.LT, exp.LTE, exp.GT, exp.GTE, exp.EQ)):
        return None
    left, right = node.this.unnest(), node.expression.unnest()
    reverse = False
    if not isinstance(left, exp.Column):
        left, right, reverse = right, left, True
    if not isinstance(left, exp.Column) or left.name.lower() != column:
        return None
    value = _date_literal(right)
    if value is None:
        return None
    kind = type(node)
    if reverse:
        kind = {exp.LT: exp.GT, exp.LTE: exp.GTE, exp.GT: exp.LT, exp.GTE: exp.LTE, exp.EQ: exp.EQ}[kind]
    return {
        exp.LT: [(1, value)], exp.LTE: [(1, value + 1)],
        exp.GT: [(value + 1, _ALL[0][1])], exp.GTE: [(value, _ALL[0][1])],
        exp.EQ: [(value, value + 1)],
    }[kind]


def _select(sql: str) -> exp.Select | None:
    try:
        statements = sqlglot.parse(sql, read="duckdb")
    except ParseError:
        return None
    if len(statements) != 1 or not isinstance(statements[0], exp.Select):
        return None
    tree = statements[0]
    if tree.args.get("into") or tree.args.get("with_") or any(
        tree.find(kind) is not None
        for kind in (exp.Subquery, exp.DML, exp.DDL, exp.Command, exp.Window)
    ):
        return None
    return tree


def _labels(case: exp.Case, domain: list[Span], column: str) -> dict[str, tuple[Span, ...]] | None:
    if case.this is not None:
        return None
    remaining = domain
    labels: dict[str, list[Span]] = {}
    for branch in case.args.get("ifs") or []:
        value = branch.args.get("true")
        spans = _spans(branch.this, column)
        if spans is None or not isinstance(value, exp.Literal) or not value.is_string:
            return None
        selected = _intersect(remaining, spans)
        labels.setdefault(value.this, []).extend(selected)
        remaining = _subtract(remaining, spans)
    default = case.args.get("default")
    if remaining:
        if not isinstance(default, exp.Literal) or not default.is_string:
            return None
        labels.setdefault(default.this, []).extend(remaining)
    return {label: tuple(_union(spans)) for label, spans in labels.items() if spans}


def _metric(node: exp.Expression, scale: int | None) -> exp.Expression | None:
    node = node.unnest()
    if isinstance(node, exp.Round):
        digits = node.args.get("decimals")
        if scale is None or not isinstance(digits, exp.Literal) or not digits.is_int or int(digits.this) < scale:
            return None
        node = node.this.unnest()
    return node


def _canonical(node: exp.Expression) -> str:
    copied = node.copy()
    for col in copied.find_all(exp.Column):
        for key in ("table", "db", "catalog"):
            col.set(key, None)
    return copied.sql(dialect="duckdb", normalize=True)


def project_period_candidate(candidate: dict[str, Any], oracle: OracleQuery) -> dict[str, Any]:
    """Return a new candidate only when SQL proves a unique period/metric mapping.

    Coverage, source identity, priority, precision and conflicting-candidate handling
    remain with the caller. Unsupported shapes retain their original verdict path.
    """
    if len(oracle.columns) != 2 or oracle.derived_ratios:
        return candidate
    sql = candidate.get("sql")
    if not isinstance(sql, str) or not sql:
        return candidate
    digest = hashlib.sha256(sql.encode()).hexdigest()
    if candidate["coverage"].get("sql_sha256") not in (None, digest):
        return candidate
    target, source = _select(oracle.sql), _select(sql)
    if target is None or source is None:
        return candidate
    string_columns = [c for c in oracle.columns if c.type == "string"]
    if len(string_columns) != 1:
        return candidate
    label_name = string_columns[0].name
    value_column = next(c for c in oracle.columns if c.name != label_name)
    label_expr = next((e.unalias() for e in target.expressions if e.alias_or_name == label_name), None)
    value_expr = next((e.unalias() for e in target.expressions if e.alias_or_name == value_column.name), None)
    if not isinstance(label_expr, exp.Case) or not isinstance(value_expr, exp.Sum):
        return candidate
    date_columns = {c.name.lower() for c in label_expr.find_all(exp.Column)}
    if len(date_columns) != 1 or not date_columns <= _DATES:
        return candidate
    column = next(iter(date_columns))
    where = target.args.get("where")
    source_where = source.args.get("where")
    if where is None or source_where is None:
        return candidate
    domain, source_domain = _spans(where.this, column), _spans(source_where.this, column)
    if domain is None or source_domain != domain or any(a == 1 or b == _ALL[0][1] for a, b in domain):
        return candidate
    expected = _labels(label_expr, domain, column)
    if not expected or len(set(expected.values())) != len(expected):
        return candidate
    by_span = {spans: label for label, spans in expected.items()}
    rows = candidate["rows"]
    normalized: list[dict[str, Any]] | None = None
    mode = ""
    # Long series: rename/relabel only from matching CASE date intervals and metric AST.
    label_projections = []
    for item in source.expressions:
        if isinstance(item.unalias(), exp.Case):
            spans = _labels(item.unalias(), domain, column)
            if spans and set(spans.values()) == set(expected.values()):
                label_projections.append((item.alias_or_name, spans))
    metric_projections = [item.alias_or_name for item in source.expressions if (
        (metric := _metric(item.unalias(), value_column.scale)) is not None
        and _canonical(metric) == _canonical(value_expr)
    )]
    if len(label_projections) == len(metric_projections) == 1:
        actual_name, actual_spans = label_projections[0]
        if not period_projection_shape_matches(sql, oracle.sql, label_name, actual_name):
            return candidate
        mapping = {label: by_span[span] for label, span in actual_spans.items()}
        if all(actual_name in row and row[actual_name] in mapping and metric_projections[0] in row for row in rows):
            normalized = [{label_name: mapping[row[actual_name]], value_column.name: row[metric_projections[0]]} for row in rows]
            mode = "case_date_label_projection"
    # Wide totals: never infer a grand total from grouped rows or add rounded values.
    if normalized is None and len(rows) == 1 and not any(
        source.args.get(key) for key in ("group", "having", "distinct", "qualify", "offset")
    ):
        if not period_projection_shape_matches(sql, oracle.sql, label_name, None):
            return candidate
        values: dict[tuple[Span, ...], str] = {}
        for item in source.expressions:
            metric = _metric(item.unalias(), value_column.scale)
            if not isinstance(metric, exp.Sum) or not isinstance(metric.this, exp.Case):
                continue
            case = metric.this
            branches = case.args.get("ifs") or []
            default = case.args.get("default")
            if case.this is not None or len(branches) != 1 or not isinstance(default, exp.Literal) or default.this != "0":
                continue
            condition = _spans(branches[0].this, column)
            if condition is None or _canonical(branches[0].args["true"]) != _canonical(value_expr.this):
                continue
            span = tuple(_intersect(domain, condition))
            if span in by_span:
                if span in values:
                    return candidate
                values[span] = item.alias_or_name
        if set(values) == set(by_span) and all(key in rows[0] for key in values.values()):
            normalized = [{label_name: label, value_column.name: rows[0][values[span]]} for span, label in by_span.items()]
            mode = "conditional_sum_wide_projection"
    if normalized is None:
        return candidate
    order = target.args.get("order")
    if order is not None:
        if len(order.expressions) != 1 or order.expressions[0].this.name != label_name:
            return candidate
        normalized.sort(key=lambda row: row[label_name], reverse=bool(order.expressions[0].args.get("desc")))
    proof = {"version": "sql-period-v1", "mode": mode, "date_column": column,
             "source_sql_sha256": digest, "oracle_sql_sha256": hashlib.sha256(oracle.sql.encode()).hexdigest(),
             "source_rows": len(rows), "projected_rows": len(normalized)}
    return {**candidate, "rows": normalized, "columns": [c.name for c in oracle.columns],
            "coverage": {**candidate["coverage"], "period_projection": proof}}
