"""Conservative, schema-bound SQL equivalence for offline evaluation.

The proof covers a deliberately small relational subset. Unsupported constructs
remain unproven. Result equality is checked separately by the caller.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
from functools import lru_cache
from typing import Any

import sqlglot
from sqlglot import exp
from sqlglot.errors import OptimizeError, ParseError
from sqlglot.optimizer.merge_subqueries import merge_subqueries
from sqlglot.optimizer.qualify import qualify

from src.models.rbac import UserRole
from src.utils.schema_context import TPCH_TABLE_SCHEMAS

PROOF_VERSION = "tpch-relational-v3"
PRIMARY_KEYS = {
    "region": ("r_regionkey",),
    "nation": ("n_nationkey",),
    "supplier": ("s_suppkey",),
    "customer": ("c_custkey",),
    "part": ("p_partkey",),
    "partsupp": ("ps_partkey", "ps_suppkey"),
    "orders": ("o_orderkey",),
    "lineitem": ("l_orderkey", "l_linenumber"),
}


class UnsupportedSQL(ValueError):
    """The proof rules do not cover this query."""


@lru_cache
def schema_metadata() -> tuple[dict[str, dict[str, str]], set[tuple[str, str]]]:
    """Read types and nullability from the repository's canonical TPC-H DDL."""
    types: dict[str, dict[str, str]] = {}
    nonnull: set[tuple[str, str]] = set()
    for table, ddl in TPCH_TABLE_SCHEMAS.items():
        tree = sqlglot.parse_one(ddl, read="duckdb")
        columns = [c for c in tree.find_all(exp.ColumnDef)]
        types[table] = {
            c.name.lower(): c.args["kind"].sql(dialect="duckdb") for c in columns
        }
        for col in columns:
            if col.name.lower() in PRIMARY_KEYS[table] or any(
                isinstance(
                    n, (exp.NotNullColumnConstraint, exp.PrimaryKeyColumnConstraint)
                )
                for n in col.walk()
            ):
                nonnull.add((table, col.name.lower()))
    return types, nonnull


def _expand_ctes(tree: exp.Select) -> exp.Select:
    with_clause = tree.args.get("with_")
    if not with_clause:
        return tree
    if with_clause.args.get("recursive") or any(
        s.args.get("with_") for s in tree.find_all(exp.Select) if s is not tree
    ):
        raise UnsupportedSQL("recursive_or_nested_with")
    definitions: dict[str, exp.Expression] = {}

    def replace(node: exp.Expression) -> exp.Expression:
        if (
            isinstance(node, exp.Table)
            and not node.db
            and node.name.lower() in definitions
        ):
            alias = node.args.get("alias")
            alias = (
                alias.copy()
                if alias
                else exp.TableAlias(this=exp.to_identifier(node.name))
            )
            return exp.Subquery(this=definitions[node.name.lower()].copy(), alias=alias)
        return node

    for cte in with_clause.expressions:
        name = cte.alias.lower()
        if not name or name in definitions or not isinstance(cte.this, exp.Select):
            raise UnsupportedSQL("unsupported_cte")
        body = cte.this.copy().transform(replace)
        aliases = cte.args["alias"].args.get("columns") or []
        if aliases:
            if len(aliases) != len(body.expressions):
                raise UnsupportedSQL("cte_column_arity")
            body.set(
                "expressions",
                [
                    exp.alias_(e.unalias().copy(), a.name, copy=False)
                    for e, a in zip(body.expressions, aliases, strict=True)
                ],
            )
        definitions[name] = body
    tree = tree.copy()
    tree.set("with_", None)
    return tree.transform(replace)


def _qualified(sql: str) -> exp.Select:
    types, _ = schema_metadata()
    tree = sqlglot.parse_one(sql, read="duckdb")
    if not isinstance(tree, exp.Select):
        raise UnsupportedSQL("select_required")
    for table in tree.find_all(exp.Table):
        if any(
            value
            for key, value in table.args.items()
            if key not in {"this", "alias", "db", "catalog"}
        ):
            raise UnsupportedSQL("table_modifier")
    for select in tree.find_all(exp.Select):
        if select.args.get("sample"):
            raise UnsupportedSQL("sampling")
        limit = select.args.get("limit")
        if limit and (
            limit.args.get("limit_options") or not isinstance(limit, exp.Limit)
        ):
            raise UnsupportedSQL("extended_limit")
    tree = _expand_ctes(tree)
    return qualify(
        tree,
        dialect="duckdb",
        schema=types,
        infer_schema=False,
        quote_identifiers=False,
        identify=False,
    )


def _plain_projection(select: exp.Select) -> bool:
    return not any(
        select.args.get(k)
        for k in (
            "where",
            "group",
            "having",
            "distinct",
            "qualify",
            "joins",
            "offset",
            "limit",
            "order",
            "windows",
            "sample",
            "connect",
            "laterals",
        )
    ) and all(isinstance(e.unalias().unnest(), exp.Column) for e in select.expressions)


def _collapse_wrapper(tree: exp.Select) -> exp.Select:
    """Remove projection wrappers or roll up additive grouped aggregates safely."""
    source = tree.args.get("from_")
    sub = source.this if source else None
    if not isinstance(sub, exp.Subquery) or not isinstance(sub.this, exp.Select):
        return tree
    inner = sub.this
    if any(
        tree.args.get(k)
        for k in (
            "where",
            "having",
            "distinct",
            "qualify",
            "joins",
            "offset",
            "windows",
            "laterals",
        )
    ):
        return tree
    if any(
        inner.args.get(k)
        for k in (
            "limit",
            "offset",
            "order",
            "qualify",
            "windows",
            "distinct",
            "sample",
        )
    ):
        return tree
    alias = sub.alias
    mapping = {e.alias_or_name.lower(): e.unalias() for e in inner.expressions}
    if len(mapping) != len(inner.expressions):
        return tree

    def substitute(node: exp.Expression) -> exp.Expression:
        if isinstance(node, exp.Column) and node.table.lower() == alias.lower():
            if node.name.lower() not in mapping:
                raise UnsupportedSQL("unbound_derived_column")
            return mapping[node.name.lower()].copy()
        return node

    result = inner.copy()
    if _plain_projection(tree) or (
        not any(tree.args.get(k) for k in ("group", "distinct"))
        and all(isinstance(e.unalias().unnest(), exp.Column) for e in tree.expressions)
    ):
        result.set(
            "expressions", [e.copy().transform(substitute) for e in tree.expressions]
        )
    elif (
        tree.args.get("group") or any(e.find(exp.AggFunc) for e in tree.expressions)
    ) and (
        inner.args.get("group")
        and not any(inner.args.get(k) for k in ("having", "distinct"))
    ):
        inner_group = {
            g.sql(dialect="duckdb", normalize=True)
            for g in inner.args["group"].expressions
        }
        new_group = tree.args.get("group")
        if new_group:
            expanded = new_group.copy().transform(substitute)
            if not all(
                g.sql(dialect="duckdb", normalize=True) in inner_group
                for g in expanded.expressions
            ):
                return tree
        else:
            expanded = None
        projected = []
        for item in tree.expressions:
            expr = item.unalias().unnest()
            if isinstance(expr, (exp.Sum, exp.Min, exp.Max)) and isinstance(
                expr.this, exp.Column
            ):
                value = substitute(expr.this.copy())
                if not isinstance(value, type(expr)) or value.find(exp.Distinct):
                    return tree
            elif isinstance(expr, exp.Column):
                value = substitute(expr.copy())
                if value.sql(dialect="duckdb", normalize=True) not in inner_group:
                    return tree
            else:
                return tree
            projected.append(exp.alias_(value, item.alias_or_name, copy=False))
        result.set("expressions", projected)
        result.set("group", expanded)
    else:
        return tree
    for clause in ("order", "limit"):
        if tree.args.get(clause):
            result.set(clause, tree.args[clause].copy().transform(substitute))
    return result


def _flat(sql: str) -> exp.Select:
    tree = _qualified(sql)
    for _ in range(12):
        collapsed = _collapse_wrapper(tree)
        if collapsed is tree:
            break
        tree = collapsed
    nested = [s for s in tree.find_all(exp.Select) if s is not tree]
    if (
        nested
        and all(
            not any(
                s.args.get(k)
                for k in (
                    "group",
                    "having",
                    "distinct",
                    "limit",
                    "offset",
                    "order",
                    "qualify",
                    "windows",
                )
            )
            and not s.find(exp.AggFunc)
            and not s.find(exp.Window)
            and all(
                not j.args.get("side")
                and j.args.get("kind") in (None, "", "INNER", "CROSS")
                for j in s.args.get("joins") or []
            )
            for s in nested
        )
        and all(
            isinstance(s.parent, exp.Subquery)
            and isinstance(s.parent.parent, (exp.From, exp.Join))
            for s in nested
        )
    ):
        tree = merge_subqueries(tree)
    return tree


def _column(node: exp.Column, bindings: dict[str, str]) -> tuple[str, str]:
    table = bindings.get(node.table.lower())
    if table is None:
        raise UnsupportedSQL("unbound_column")
    return table, node.name.lower()


def _numeric(node: exp.Expression, bindings: dict[str, str]) -> bool:
    types, _ = schema_metadata()
    node = node.unnest()
    if isinstance(node, exp.Column):
        table, col = _column(node, bindings)
        return (
            types.get(table, {})
            .get(col, "")
            .startswith(("DECIMAL", "INT", "BIGINT", "SMALLINT"))
        )
    if isinstance(node, exp.Literal):
        return not node.is_string
    if isinstance(node, (exp.Add, exp.Sub, exp.Mul)):
        return _numeric(node.this, bindings) and _numeric(node.expression, bindings)
    return False


def _polynomial(
    node: exp.Expression, bindings: dict[str, str], *, nullable_join: bool
) -> Any | None:
    """Expand exact decimal arithmetic only when intermediate precision fits DuckDB.

    Retain nullable dependencies even when coefficients cancel. Floating point,
    division, casts and integer-column arithmetic are outside this rule.
    """
    types, nonnull = schema_metadata()

    def visit(
        n: exp.Expression,
    ) -> tuple[dict[tuple[Any, ...], Decimal], set[tuple[str, str]], int, int, bool]:
        n = n.unnest()
        if isinstance(n, exp.Column):
            key = _column(n, bindings)
            kind = types.get(key[0], {}).get(key[1], "")
            if not kind.startswith("DECIMAL"):
                raise UnsupportedSQL("non_decimal_arithmetic")
            dtype = exp.DataType.build(kind, dialect="duckdb")
            params = [int(v.this.this) for v in dtype.expressions]
            if len(params) != 2:
                raise UnsupportedSQL("unknown_decimal_precision")
            precision, scale = params
            return (
                {(key,): Decimal(1)},
                set() if key in nonnull and not nullable_join else {key},
                precision - scale,
                scale,
                True,
            )
        if (
            isinstance(n, exp.Literal)
            and not n.is_string
            and "e" not in str(n.this).lower()
        ):
            number = Decimal(str(n.this))
            if not number.is_finite():
                raise UnsupportedSQL("non_finite")
            scale = max(0, -number.as_tuple().exponent)
            digits = max(1, len(number.as_tuple().digits) - scale)
            return {(): number}, set(), digits, scale, False
        if not isinstance(n, (exp.Add, exp.Sub, exp.Mul)):
            raise UnsupportedSQL("non_decimal_arithmetic")
        a, an, ai, ass, ad = visit(n.this)
        b, bn, bi, bs, bd = visit(n.expression)
        if isinstance(n, exp.Mul):
            integer, scale = ai + bi, ass + bs
            terms: dict[tuple[Any, ...], Decimal] = {}
            for ka, va in a.items():
                for kb, vb in b.items():
                    key = tuple(sorted((*ka, *kb)))
                    terms[key] = terms.get(key, Decimal(0)) + va * vb
        else:
            integer, scale = max(ai, bi) + 1, max(ass, bs)
            terms = dict(a)
            sign = -1 if isinstance(n, exp.Sub) else 1
            for key, value in b.items():
                terms[key] = terms.get(key, Decimal(0)) + sign * value
        if integer + scale > 38 or len(terms) > 64:
            raise UnsupportedSQL("decimal_precision_bound")
        return terms, an | bn, integer, scale, ad or bd

    try:
        with localcontext() as context:
            context.prec = 100
            terms, nullable, _, _, decimal_column = visit(node)
    except (UnsupportedSQL, InvalidOperation, ValueError, TypeError):
        return None
    if not decimal_column:
        return None
    return (
        "decimal_polynomial",
        tuple(sorted((k, v) for k, v in terms.items() if v)),
        tuple(sorted(nullable)),
    )


def _unique_column(
    column: tuple[str, str],
    tables: set[str],
    predicates: list[exp.Expression],
    bindings: dict[str, str],
) -> bool:
    """Prove a key remains unique through a many-to-one inner join tree."""
    table, name = column
    if PRIMARY_KEYS.get(table) != (name,):
        return False
    reached = {table}
    edges: list[tuple[tuple[str, str], tuple[str, str]]] = []
    for p in predicates:
        if (
            isinstance(p, exp.EQ)
            and isinstance(p.this, exp.Column)
            and isinstance(p.expression, exp.Column)
        ):
            edges.append((_column(p.this, bindings), _column(p.expression, bindings)))
    while True:
        before = len(reached)
        for a, b in edges:
            for left, right in ((a, b), (b, a)):
                if left[0] in reached and PRIMARY_KEYS.get(right[0]) == (right[1],):
                    reached.add(right[0])
        if len(reached) == before:
            return tables <= reached


def _expr(
    node: exp.Expression,
    bindings: dict[str, str],
    *,
    tables: set[str],
    predicates: list[exp.Expression],
    nullable_join: bool,
) -> Any:
    node = node.unalias().unnest()
    if isinstance(node, exp.Column):
        return ("column", *_column(node, bindings))
    if isinstance(node, exp.Literal):
        return ("string" if node.is_string else "number", str(node.this))
    if isinstance(node, (exp.Add, exp.Sub, exp.Mul)):
        polynomial = _polynomial(node, bindings, nullable_join=nullable_join)
        if polynomial is not None:
            return polynomial
    if isinstance(node, exp.Count):
        value = node.this.unnest()
        if node.args.get("filter"):
            raise UnsupportedSQL("filtered_count")
        if isinstance(value, exp.Star):
            return ("count_rows",)
        if isinstance(value, exp.Column) and not nullable_join:
            col = _column(value, bindings)
            if col in schema_metadata()[1]:
                return ("count_rows",)
        if (
            isinstance(value, exp.Distinct)
            and len(value.expressions) == 1
            and not nullable_join
        ):
            col = value.expressions[0]
            if isinstance(col, exp.Column) and _unique_column(
                _column(col, bindings), tables, predicates, bindings
            ):
                return ("count_rows",)
    if (
        isinstance(node, (exp.Add, exp.Mul))
        and _numeric(node.this, bindings)
        and _numeric(node.expression, bindings)
    ):
        values = [
            _expr(
                n,
                bindings,
                tables=tables,
                predicates=predicates,
                nullable_join=nullable_join,
            )
            for n in (node.this, node.expression)
        ]
        return (node.key, *sorted(values, key=repr))
    if isinstance(node, (exp.EQ, exp.NEQ)):
        values = [
            _expr(
                n,
                bindings,
                tables=tables,
                predicates=predicates,
                nullable_join=nullable_join,
            )
            for n in (node.this, node.expression)
        ]
        return (node.key, *sorted(values, key=repr))
    if isinstance(
        node, (exp.Subquery, exp.Select, exp.Exists, exp.Window, exp.Anonymous)
    ):
        raise UnsupportedSQL("subquery_window_or_function")
    if isinstance(node, exp.Func) and not isinstance(
        node,
        (
            exp.AggFunc,
            exp.Cast,
            exp.Case,
            exp.If,
            exp.Extract,
            exp.Coalesce,
            exp.Nullif,
            exp.Round,
            exp.Abs,
            exp.DateTrunc,
            exp.TimeToStr,
            exp.Binary,
            exp.Unary,
        ),
    ):
        raise UnsupportedSQL("function:" + node.key)
    # Preserve every argument, including casts, DISTINCT, CASE and NULL handling.
    supported = (
        exp.AggFunc,
        exp.Binary,
        exp.Unary,
        exp.Func,
        exp.Star,
        exp.Null,
        exp.Boolean,
        exp.Identifier,
        exp.Var,
        exp.DataType,
        exp.DataTypeParam,
        exp.Distinct,
        exp.If,
        exp.When,
    )
    if not isinstance(node, supported):
        raise UnsupportedSQL("expression:" + node.key)

    def value(arg: Any) -> Any:
        if isinstance(arg, exp.Expression):
            return _expr(
                arg,
                bindings,
                tables=tables,
                predicates=predicates,
                nullable_join=nullable_join,
            )
        if isinstance(arg, list):
            return tuple(value(v) for v in arg)
        return arg

    return (
        node.key,
        tuple(
            (k, value(v))
            for k, v in sorted(node.args.items())
            if v is not None and v != []
        ),
    )


def _conjuncts(node: exp.Expression | None) -> list[exp.Expression]:
    if node is None:
        return []
    node = node.unnest()
    if isinstance(node, exp.And):
        return _conjuncts(node.this) + _conjuncts(node.expression)
    return [node]


def _date_value(node: exp.Expression) -> date | None:
    node = node.unnest()
    if isinstance(node, exp.Cast) and node.to.this == exp.DataType.Type.DATE:
        node = node.this
    if isinstance(node, exp.Literal) and node.is_string:
        try:
            return date.fromisoformat(node.this)
        except ValueError:
            pass
    return None


def _date_constraint(
    node: exp.Expression, bindings: dict[str, str]
) -> tuple[tuple[str, str], int, int] | None:
    types, _ = schema_metadata()
    low, high = 1, date.max.toordinal() + 1
    col: exp.Expression | None = None
    if (
        isinstance(node, exp.EQ)
        and isinstance(node.this, exp.Extract)
        and str(node.this.this).upper() == "YEAR"
    ):
        col = node.this.expression
        if not isinstance(node.expression, exp.Literal) or not node.expression.is_int:
            return None
        year = int(node.expression.this)
        if not 1 <= year < 9999:
            return None
        low, high = date(year, 1, 1).toordinal(), date(year + 1, 1, 1).toordinal()
    elif isinstance(node, exp.Between):
        col = node.this
        a, b = _date_value(node.args["low"]), _date_value(node.args["high"])
        if a is None or b is None:
            return None
        low, high = a.toordinal(), b.toordinal() + 1
    elif isinstance(node, (exp.GTE, exp.GT, exp.LT, exp.LTE, exp.EQ)):
        col, literal = node.this, node.expression
        kind = type(node)
        if not isinstance(col, exp.Column):
            col, literal = literal, col
            kind = {
                exp.GTE: exp.LTE,
                exp.GT: exp.LT,
                exp.LT: exp.GT,
                exp.LTE: exp.GTE,
                exp.EQ: exp.EQ,
            }[kind]
        value = _date_value(literal)
        if value is None:
            return None
        n = value.toordinal()
        low, high = {
            exp.GTE: (n, high),
            exp.GT: (n + 1, high),
            exp.LT: (low, n),
            exp.LTE: (low, n + 1),
            exp.EQ: (n, n + 1),
        }[kind]
    if not isinstance(col, exp.Column):
        return None
    key = _column(col, bindings)
    # Inclusive day conversion is valid only for DATE, never TIMESTAMP.
    return (key, low, high) if types.get(key[0], {}).get(key[1]) == "DATE" else None


def _merge_spans(spans: list[tuple[int, int]]) -> tuple[tuple[int, int], ...]:
    merged: list[tuple[int, int]] = []
    for low, high in sorted(spans):
        if low >= high:
            continue
        if merged and low <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(high, merged[-1][1]))
        else:
            merged.append((low, high))
    return tuple(merged)


def _date_ranges(
    node: exp.Expression,
    bindings: dict[str, str],
) -> tuple[tuple[str, str], tuple[tuple[int, int], ...]] | None:
    """Normalize Boolean combinations of bounds on one DATE column."""
    node = node.unnest()
    if isinstance(node, (exp.And, exp.Or)):
        left, right = (
            _date_ranges(node.this, bindings),
            _date_ranges(node.expression, bindings),
        )
        if not left or not right or left[0] != right[0]:
            return None
        spans = (
            list(left[1]) + list(right[1])
            if isinstance(node, exp.Or)
            else [(max(a, c), min(b, d)) for a, b in left[1] for c, d in right[1]]
        )
        return left[0], _merge_spans(spans)
    bound = _date_constraint(node, bindings)
    return (bound[0], ((bound[1], bound[2]),)) if bound else None


def _semi(
    node: exp.Expression, bindings: dict[str, str], *, nullable_join: bool
) -> Any | None:
    negative = isinstance(node, exp.Not)
    inner = node.this.unnest() if negative else node.unnest()
    if isinstance(inner, exp.Exists):
        query = inner.this
        outer_col = None
    elif isinstance(inner, exp.In) and inner.args.get("query"):
        query = inner.args["query"].this
        outer_col = inner.this
    else:
        return None
    if (
        not isinstance(query, exp.Select)
        or any(
            query.args.get(k)
            for k in (
                "joins",
                "group",
                "having",
                "limit",
                "offset",
                "qualify",
                "windows",
                "order",
                "sample",
                "laterals",
                "connect",
                "distinct",
            )
        )
        or query.find(exp.AggFunc)
    ):
        raise UnsupportedSQL("complex_semijoin")
    if not all(
        isinstance(e.unalias().unnest(), (exp.Column, exp.Literal))
        for e in query.expressions
    ):
        raise UnsupportedSQL("row_changing_semijoin_projection")
    source = query.args.get("from_")
    table = source.this if source else None
    if not isinstance(table, exp.Table) or table.name.lower() in bindings.values():
        raise UnsupportedSQL("complex_semijoin_source")
    local = {**bindings, table.alias_or_name.lower(): table.name.lower()}
    conditions = _conjuncts(
        query.args["where"].this if query.args.get("where") else None
    )
    if outer_col is not None:
        if len(query.expressions) != 1 or not isinstance(
            query.expressions[0].unalias(), exp.Column
        ):
            raise UnsupportedSQL("semijoin_projection")
        conditions.append(
            exp.EQ(
                this=outer_col.copy(), expression=query.expressions[0].unalias().copy()
            )
        )
    ts = set(local.values())
    terms = [
        _expr(c, local, tables=ts, predicates=conditions, nullable_join=nullable_join)
        for c in conditions
    ]
    # NOT IN can differ from NOT EXISTS in the presence of NULL.
    kind = "exists"
    if negative:
        kind = "not_in" if outer_col is not None else "not_exists"
    return (kind, table.name.lower(), tuple(sorted(terms, key=repr)))


@dataclass
class _Plan:
    relation: Any
    groups: Any
    aggregate: bool
    having: Any
    distinct: Any
    order: Any
    limit: Any
    offset: Any
    projections: dict[str, Any]


def _plan(sql: str) -> _Plan:
    tree = _flat(sql)
    source = tree.args.get("from_")
    items = [source.this] if source else []
    joins = tree.args.get("joins") or []
    items.extend(j.this for j in joins)
    if not all(isinstance(t, exp.Table) for t in items) or (not items and joins):
        raise UnsupportedSQL("derived_relation")
    bindings = {t.alias_or_name.lower(): t.name.lower() for t in items}
    tables = set(bindings.values())
    if len(tables) != len(items) or not tables <= set(PRIMARY_KEYS):
        raise UnsupportedSQL("self_join_or_unknown_table")
    if any(
        tree.args.get(k)
        for k in ("qualify", "windows", "sample", "laterals", "connect", "locks")
    ):
        raise UnsupportedSQL("unsupported_select_clause")
    outer = any(
        j.args.get("side") or j.args.get("kind") not in (None, "", "INNER", "CROSS")
        for j in joins
    )
    where = _conjuncts(tree.args["where"].this if tree.args.get("where") else None)
    join_predicates = [p for j in joins for p in _conjuncts(j.args.get("on"))]
    if any(j.args.get("using") or j.args.get("method") for j in joins):
        raise UnsupportedSQL("join_using_or_natural")
    predicates = where + join_predicates

    def expr(n: exp.Expression) -> Any:
        return _expr(
            n, bindings, tables=tables, predicates=predicates, nullable_join=outer
        )

    ranges: dict[tuple[str, str], tuple[tuple[int, int], ...]] = {}
    terms = []
    for p in where + ([] if outer else join_predicates):
        semi = _semi(p, bindings, nullable_join=outer)
        if semi is not None:
            terms.append(semi)
            continue
        bound = _date_ranges(p, bindings)
        if bound:
            key, spans = bound
            old = ranges.get(key, ((1, date.max.toordinal() + 1),))
            ranges[key] = _merge_spans(
                [(max(a, c), min(b, d)) for a, b in old for c, d in spans]
            )
        else:
            terms.append(expr(p))
    terms.extend(("date_range", key, spans) for key, spans in ranges.items())
    if outer:
        join_sig = tuple(
            (
                j.args.get("side"),
                j.args.get("kind"),
                bindings[j.this.alias_or_name.lower()],
                tuple(
                    sorted((expr(p) for p in _conjuncts(j.args.get("on"))), key=repr)
                ),
            )
            for j in joins
        )
        relation = (
            "outer",
            bindings[items[0].alias_or_name.lower()],
            join_sig,
            tuple(sorted(terms, key=repr)),
        )
    else:
        relation = ("inner", tuple(sorted(tables)), tuple(sorted(terms, key=repr)))
    group = tree.args.get("group")
    if group and any(v for k, v in group.args.items() if k != "expressions"):
        raise UnsupportedSQL("advanced_grouping")
    groups = (
        tuple(sorted((expr(g) for g in group.expressions), key=repr)) if group else ()
    )
    having = expr(tree.args["having"].this) if tree.args.get("having") else None
    if tree.args.get("distinct") and tree.args["distinct"].args.get("on"):
        raise UnsupportedSQL("distinct_on")
    distinct = expr(tree.args["distinct"]) if tree.args.get("distinct") else None
    projections = {e.alias_or_name.lower(): expr(e) for e in tree.expressions}
    if len(projections) != len(tree.expressions):
        raise UnsupportedSQL("duplicate_projection_names")
    order = []
    for item in tree.args.get("order").expressions if tree.args.get("order") else []:
        value = item.this
        key = (
            value.name.lower()
            if isinstance(value, exp.Column) and not value.table
            else ""
        )
        order.append(
            (
                projections[key] if key in projections else expr(value),
                bool(item.args.get("desc")),
                item.args.get("nulls_first"),
            )
        )

    def clause(name: str) -> Any:
        value = tree.args.get(name)
        return expr(value.expression) if value else None

    aggregate = bool(group) or any(e.find(exp.AggFunc) for e in tree.expressions)
    limit, offset = clause("limit"), clause("offset")
    # A scalar aggregate without an offset returns at most one row.
    if (
        aggregate
        and not groups
        and offset is None
        and isinstance(limit, tuple)
        and limit[0] == "number"
        and str(limit[1]).isdigit()
        and int(limit[1]) >= 1
    ):
        limit = None
    return _Plan(
        relation,
        groups,
        aggregate,
        having,
        distinct,
        tuple(order),
        limit,
        offset,
        projections,
    )


def period_projection_shape_matches(
    candidate: str,
    oracle: str,
    target_label: str,
    source_label: str | None,
) -> bool:
    """Verify identical input rows and exactly the grouping used by a period projection."""
    from evals.benchmark_scoring import check_read_only_sql

    try:
        check_read_only_sql(candidate)
        check_read_only_sql(oracle)
        actual, expected = _plan(candidate), _plan(oracle)
        if actual.relation != expected.relation:
            return False
        if any(
            (
                actual.having,
                actual.distinct,
                actual.limit,
                actual.offset,
                expected.having,
                expected.distinct,
                expected.limit,
                expected.offset,
            )
        ):
            return False
        expected_label = expected.projections.get(target_label.lower())
        if expected_label is None or expected.groups != (expected_label,):
            return False
        if source_label is None:
            return actual.aggregate and not actual.groups
        actual_label = actual.projections.get(source_label.lower())
        return actual_label is not None and actual.groups == (actual_label,)
    except (ValueError, UnsupportedSQL, OptimizeError, ParseError, KeyError, TypeError):
        return False


def prove_equivalence(
    candidate: str,
    oracle: str,
    *,
    role: UserRole = UserRole.ANALYST,
    optional_columns: set[str] | None = None,
) -> dict[str, Any]:
    """Prove a mapping by relational semantics, independently of result values."""
    from evals.benchmark_scoring import check_read_only_sql

    try:
        check_read_only_sql(candidate, role)
        check_read_only_sql(oracle, role)
    except (ValueError, ParseError) as exc:
        reason = str(exc).split(":")[0]
        return {
            "status": "unproven" if reason == "UNRESOLVED_COLUMN_LINEAGE" else "invalid",
            "reason": reason,
            "version": PROOF_VERSION,
        }
    try:
        actual, expected = _plan(candidate), _plan(oracle)
    except (
        UnsupportedSQL,
        OptimizeError,
        ParseError,
        KeyError,
        TypeError,
        ValueError,
    ) as exc:
        return {
            "status": "unproven",
            "reason": "unsupported:" + type(exc).__name__,
            "version": PROOF_VERSION,
        }
    for field in (
        "relation",
        "groups",
        "aggregate",
        "having",
        "distinct",
        "limit",
        "offset",
    ):
        if getattr(actual, field) != getattr(expected, field):
            if (
                field == "limit"
                and expected.limit is None
                and isinstance(actual.limit, tuple)
                and actual.limit[0] == "number"
                and str(actual.limit[1]).isdigit()
                and int(actual.limit[1]) > 0
            ):
                return {
                    "status": "unproven",
                    "reason": "limit_cardinality_unproven",
                    "version": PROOF_VERSION,
                }
            return {
                "status": "mismatch",
                "reason": "semantic_mismatch:" + field,
                "version": PROOF_VERSION,
            }
    if (
        expected.order or expected.limit or actual.limit
    ) and actual.order != expected.order:
        return {
            "status": "mismatch",
            "reason": "semantic_mismatch:order",
            "version": PROOF_VERSION,
        }
    mapping: dict[str, str] = {}
    for name, expression in expected.projections.items():
        matches = [
            key for key, value in actual.projections.items() if value == expression
        ]
        if len(matches) != 1:
            return {
                "status": "mismatch" if not matches else "unproven",
                "reason": "semantic_mismatch:projection",
                "version": PROOF_VERSION,
            }
        mapping[name] = matches[0]
    extras = set(actual.projections) - set(mapping.values())
    if extras and actual.distinct is not None:
        return {
            "status": "mismatch",
            "reason": "semantic_mismatch:distinct_projection",
            "version": PROOF_VERSION,
        }
    if extras - {c.lower() for c in optional_columns or set()}:
        return {
            "status": "mismatch",
            "reason": "semantic_mismatch:extra_columns",
            "version": PROOF_VERSION,
        }
    return {
        "status": "proven",
        "reason": None,
        "version": PROOF_VERSION,
        "columns": mapping,
        "source_order": list(actual.projections),
        "target_order": list(expected.projections),
    }


def project_rows(
    proof: dict[str, Any],
    candidate_sql: str,
    oracle_sql: str,
    rows: list[dict[str, Any]],
    source_columns: list[str],
    target_columns: list[str],
) -> list[dict[str, Any]] | None:
    """Apply proven expression lineage to the artifact's ordered column metadata.

    An unnamed SQL expression may use the engine's generated column label.
    Position is used only to bind that label to the already proven expression.
    """
    if proof.get("status") != "proven" or not source_columns:
        return None
    source_tree = sqlglot.parse_one(candidate_sql, read="duckdb")
    target_tree = sqlglot.parse_one(oracle_sql, read="duckdb")
    if not isinstance(source_tree, exp.Select) or not isinstance(
        target_tree, exp.Select
    ):
        return None
    source_order, target_order = proof["source_order"], proof["target_order"]
    if len(source_columns) != len(source_order) or len(target_columns) != len(
        target_order
    ):
        return None
    source_names = {c.lower(): c for c in source_columns}
    if len(source_names) != len(source_columns):
        return None
    mapping: dict[str, str] = {}
    for index, target in enumerate(target_columns):
        target_key = target.lower()
        if target_key not in proof["columns"]:
            if target_tree.expressions[index].alias:
                return None
            target_key = target_order[index]
        source_key = proof["columns"].get(target_key)
        if source_key is None:
            return None
        source_name = source_names.get(source_key)
        if source_name is None:
            pos = source_order.index(source_key)
            if source_tree.expressions[pos].alias:
                return None
            source_name = source_columns[pos]
        mapping[target] = source_name
    projected = []
    for row in rows:
        lowered = {key.lower(): value for key, value in row.items()}
        if any(name.lower() not in lowered for name in mapping.values()):
            return None
        projected.append(
            {target: lowered[source.lower()] for target, source in mapping.items()}
        )
    return projected
