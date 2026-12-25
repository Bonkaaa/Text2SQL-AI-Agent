"""Compare resolved scope fields to reference SQL without inventing agent SQL."""

from __future__ import annotations

import hashlib
import json
from typing import Any

import sqlglot
from sqlglot import exp
from sqlglot.errors import OptimizeError, ParseError

from evals.sql_equivalence import (
    PRIMARY_KEYS,
    UnsupportedSQL,
    _conjuncts,
    _date_ranges,
    _expr,
    _qualified,
    schema_metadata,
)


def _filter_key(
    column: str, operator: str, value: Any, values: list[Any]
) -> tuple[str, str, str]:
    digest = hashlib.sha256(
        json.dumps(
            [None if value is None else str(value), [str(v) for v in values]],
            sort_keys=True,
            default=str,
        ).encode()
    ).hexdigest()
    return column.lower(), operator, digest


def _metric_expression(sql: str) -> exp.Expression:
    tree = sqlglot.parse_one(sql, read="duckdb")
    types, _ = schema_metadata()

    def qualify_column(node: exp.Expression) -> exp.Expression:
        if isinstance(node, exp.Column) and not node.table:
            owners = [
                table
                for table, columns in types.items()
                if node.name.lower() in columns
            ]
            if len(owners) != 1:
                raise UnsupportedSQL("ambiguous_metric_column")
            return exp.column(node.name, table=owners[0])
        return node

    return tree.transform(qualify_column)


def review_scope(
    context: Any, case: dict[str, Any], oracle_sql: str, catalog: Any
) -> dict[str, Any]:
    """Check independent scope fields, keeping uncertain comparisons explicit.

    This is a scope review, not proof of generated SQL or a measured execution score.
    """
    from src.agents.analytics.intent_resolution.period_baseline import (
        requested_time_grain,
    )
    from src.utils.schema_context import get_semantic_metrics

    checks: dict[str, str] = {}
    notes: list[str] = []
    policy = case["scope"]["period_policy"]
    role = case["scope"]["date_role"]
    if policy == "snapshot":
        checks["period"] = (
            "match"
            if context.period is None and context.date_role == "snapshot"
            else "mismatch"
        )
    elif policy.startswith("all_observed"):
        checks["period"] = (
            "match"
            if context.period is None or context.period.kind == "all_available"
            else "mismatch"
        )
    else:
        checks["period"] = "unverified"
    checks["date_role"] = (
        "match"
        if role == "none" or role == context.date_role
        else "unverified"
        if " " in role
        else "mismatch"
    )
    requested_grain = requested_time_grain(case["question"])
    if requested_grain or context.time_grain:
        checks["time_grain"] = (
            "match" if context.time_grain == requested_grain else "mismatch"
        )
    try:
        tree = _qualified(oracle_sql)
        tables = {t.name.lower() for t in tree.find_all(exp.Table)}
        bindings = {
            t.alias_or_name.lower(): t.name.lower() for t in tree.find_all(exp.Table)
        }
        bindings.update({t: t for t in tables})
        predicates = _conjuncts(
            tree.args["where"].this if tree.args.get("where") else None
        )
        predicates += [
            p
            for j in tree.args.get("joins") or []
            for p in _conjuncts(j.args.get("on"))
        ]

        def signature(node: exp.Expression) -> Any:
            try:
                return _expr(
                    node,
                    bindings,
                    tables=tables,
                    predicates=predicates,
                    nullable_join=False,
                )
            except (UnsupportedSQL, KeyError, TypeError, ValueError):
                return None

        reference = [signature(e) for e in tree.expressions]
        metrics = get_semantic_metrics()
        metric_checks = []
        for metric in context.metrics:
            formula = (
                metrics[metric.metric_id].formula
                if metric.definition_source == "catalog" and metric.metric_id in metrics
                else metric.expression
            )
            if not formula:
                metric_checks.append("unverified")
                continue
            value = signature(_metric_expression(formula))
            metric_checks.append(
                "match" if value is not None and value in reference else "review"
            )
        checks["metric"] = (
            "match"
            if metric_checks and all(v == "match" for v in metric_checks)
            else "review"
        )

        expected_filters: set[tuple[str, str, str]] = set()
        operators = {
            exp.EQ: "eq",
            exp.NEQ: "neq",
            exp.GT: "gt",
            exp.GTE: "gte",
            exp.LT: "lt",
            exp.LTE: "lte",
        }
        date_columns = {"o_orderdate", "l_shipdate", "l_commitdate", "l_receiptdate"}
        complex_filter = False
        for p in _conjuncts(
            tree.args["where"].this if tree.args.get("where") else None
        ):
            if _date_ranges(p, bindings):
                continue
            op = operators.get(type(p))
            if (
                op
                and isinstance(p.this, exp.Column)
                and isinstance(p.expression, exp.Literal)
            ):
                col = p.this
                if col.name.lower() not in date_columns:
                    expected_filters.add(
                        _filter_key(
                            f"{bindings[col.table.lower()]}.{col.name.lower()}",
                            op,
                            p.expression.this,
                            [],
                        )
                    )
            elif isinstance(p, exp.EQ) and all(
                isinstance(v, exp.Column) for v in (p.this, p.expression)
            ):
                continue
            elif p is not None:
                complex_filter = True

        def physical_column(name: str) -> str:
            spec = catalog.dimension_specs.get(name)
            return f"{spec.table}.{spec.column}".lower() if spec else name.lower()

        actual_filters = {
            _filter_key(physical_column(f.column), f.operator, f.value, f.values)
            for f in context.filters
        }
        checks["filters"] = (
            "mismatch"
            if expected_filters != actual_filters and not complex_filter
            else "review"
            if complex_filter
            else "match"
        )
        if policy == "specified_period":
            ranges = [
                _date_ranges(p, bindings)
                for p in _conjuncts(
                    tree.args["where"].this if tree.args.get("where") else None
                )
            ]
            ranges = [r for r in ranges if r]
            if ranges and context.period and context.period.kind == "range":
                start, end = (
                    context.period.start.toordinal(),
                    context.period.end_exclusive.toordinal(),
                )
                spans = [(1, 3652060)]
                for _, bounds in ranges:
                    spans = [
                        (max(a, c), min(b, d))
                        for a, b in spans
                        for c, d in bounds
                        if max(a, c) < min(b, d)
                    ]
                checks["period"] = "match" if spans == [(start, end)] else "mismatch"
        group = tree.args.get("group")
        expected_groups = {
            f"{bindings[g.table.lower()]}.{g.name.lower()}"
            for g in (group.expressions if group else [])
            if isinstance(g, exp.Column)
        }
        actual_groups = set()
        for dim in context.dimensions:
            actual_groups.add(physical_column(dim))
        if group and any(not isinstance(g, exp.Column) for g in group.expressions):
            checks["dimensions"] = "review"
        else:
            # A ranked entity key and its display name can describe the same
            # entity. Name uniqueness and projection still need SQL evidence.
            ranked_keys = bool(actual_groups) and all(
                "." in col
                and col.split(".", 1)[1] in PRIMARY_KEYS.get(col.split(".", 1)[0], ())
                for col in actual_groups
            )
            reference_tables = {col.split(".", 1)[0] for col in expected_groups}
            if not group:
                reference_tables.update(
                    bindings[c.table.lower()]
                    for c in tree.find_all(exp.Column)
                    if c.table.lower() in bindings
                )
            same_entity = (
                ranked_keys
                and context.top_n is not None
                and all(
                    col.split(".", 1)[0] in reference_tables for col in actual_groups
                )
            )
            checks["dimensions"] = (
                "match"
                if expected_groups == actual_groups
                else "review"
                if case["oracle"].get("review_required") or same_entity
                else "mismatch"
            )
        limit = tree.args.get("limit")
        expected_limit = (
            int(limit.expression.this)
            if limit and isinstance(limit.expression, exp.Literal)
            else None
        )
        if case["oracle"].get("assessment") == "incomplete_oracle":
            checks["top_n"] = "match" if context.top_n is None else "mismatch"
            notes.append("Giới hạn theo đề xuất A yêu cầu trả mọi nhóm.")
        else:
            checks["top_n"] = "match" if expected_limit == context.top_n else "mismatch"
        order = tree.args.get("order")
        if order and context.sort:
            checks["sort_direction"] = (
                "match"
                if bool(order.expressions[0].args.get("desc"))
                == (context.sort.direction == "desc")
                else "mismatch"
            )
            first = order.expressions[0].this
            aliases = {
                e.alias.lower(): e.unalias() for e in tree.expressions if e.alias
            }
            if (
                isinstance(first, exp.Column)
                and not first.table
                and first.name.lower() in aliases
            ):
                first = aliases[first.name.lower()]
            target = signature(first)
            selected_metric = next(
                (m for m in context.metrics if m.metric_id == context.sort.by), None
            )
            if selected_metric:
                formula = (
                    metrics[selected_metric.metric_id].formula
                    if selected_metric.metric_id in metrics
                    else selected_metric.expression
                )
                actual_sort = (
                    signature(_metric_expression(formula)) if formula else None
                )
            else:
                parts = physical_column(context.sort.by).rsplit(".", 1)
                actual_sort = ("column", *parts) if len(parts) == 2 else None
            checks["sort_key"] = (
                "match" if target is not None and target == actual_sort else "review"
            )
            if len(order.expressions) > 1 and not context.sort.tie_breaker:
                checks["ties"] = "review"
        elif order or context.sort:
            checks["sort_direction"] = "review"
    except (
        UnsupportedSQL,
        OptimizeError,
        ParseError,
        KeyError,
        TypeError,
        ValueError,
        AttributeError,
    ):
        notes.append("Một hoặc nhiều biểu thức nguồn cần kiểm tra thủ công.")
    return {
        "checks": checks,
        "notes": notes,
        "status": (
            "mismatch"
            if "mismatch" in checks.values()
            else "review"
            if notes or "review" in checks.values() or "unverified" in checks.values()
            else "field_checks_match"
        ),
    }
