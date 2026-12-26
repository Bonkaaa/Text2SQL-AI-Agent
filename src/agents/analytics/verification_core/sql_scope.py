"""SQL predicate scope, three-valued logic, date coverage, and NULL evidence."""

from __future__ import annotations

import calendar
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Literal

from sqlglot import exp

from src.models.analysis import AnalysisContext
from src.utils.schema_context import (
    TPCH_DATE_ROLES,
    TPCH_JOIN_RELATIONSHIPS,
    TPCH_TABLE_COLUMNS,
    TPCH_TABLE_SCHEMAS,
    get_dimensions,
    get_join_relationships,
)

from .sql_expression import (
    _DATE_COLUMN_TO_ROLE,
    _TPCH_DECLARED_JOIN_KEY_PAIRS,
    _canonical_num_str,
    _collect_cte_info,
    _CteMeta,
    _date_col_from_expr,
    _eval_in_list_operands,
    _eval_proven_scalar_const,
    _expand_cte_expr,
    _extract_numeric_literal,
    _find_unnegated_conjunctive,
    _flatten_or_branches,
    _invalid_tpch_eq_pair_reason,
    _is_lossless_total_cast,
    _outer_columns_of_expr,
    _split_effective_conjuncts,
    _tpch_table_for_col,
    _unwrap_expr,
    _unwrap_lossless_expr,
)


@dataclass(frozen=True)
class _ColConjunctEval:
    kind: Literal[
        "pos_set",
        "neg_set",
        "not_null_guard",
        "always_empty",
        "is_null_only",
        "tautology_always",
        "tautology_nonnull",
        "widening_disjunct",
        "partial_pos",
        "partial_neg",
        "unverifiable",
    ]
    const_kind: Literal["str", "num"] | None = None
    vals: frozenset[str] = frozenset()
    only_null_extra: bool = False


@dataclass(frozen=True)
class _PredicateConjunctEvidence:
    expression: exp.Expression
    outer_columns: frozenset[str]
    referenced_columns: frozenset[str]
    referenced_tables: frozenset[str]
    has_cross_source_column_reference: bool
    has_opaque_operand: bool
    tautology_always: bool
    single_column_filter: _ColConjunctEval | None


def _column_source_identity(node: exp.Expression | None) -> tuple[str, str, str, str] | None:
    column = _unwrap_lossless_expr(node)
    if not isinstance(column, exp.Column) or not column.name:
        return None
    return (
        (column.catalog or "").lower(),
        (column.db or "").lower(),
        (column.table or "").lower(),
        column.name.lower(),
    )


def _in_list_has_cross_source_reference(in_node: exp.In, col_short: str) -> bool:
    lhs_identity = _column_source_identity(in_node.this)
    if lhs_identity is None or lhs_identity[-1] != col_short:
        return False
    for operand in in_node.expressions:
        kind, value = _eval_proven_scalar_const(operand)
        if kind == "column" and value == col_short and _column_source_identity(operand) != lhs_identity:
            return True
    return False


def _has_cross_source_column_reference(expression: exp.Expression) -> bool:
    identities_by_name: dict[str, set[tuple[str, str, str, str]]] = {}
    stack = [expression]
    while stack:
        current = stack.pop()
        if isinstance(current, exp.Subquery):
            continue
        if isinstance(current, exp.Column):
            identity = _column_source_identity(current)
            if identity is not None:
                identities_by_name.setdefault(identity[-1], set()).add(identity)
            continue
        for value in current.args.values():
            if isinstance(value, exp.Expression):
                stack.append(value)
            elif isinstance(value, list):
                stack.extend(item for item in value if isinstance(item, exp.Expression))
    return any(len(identities) > 1 for identities in identities_by_name.values())


def _classify_col_filter_conjunct(clause: exp.Expression, col_short: str) -> _ColConjunctEval:
    """Classify one normalized single-column boolean conjunct on `col_short` cleanly in 3VL."""
    if _is_tautology_always_expr(clause):
        return _ColConjunctEval("tautology_always")
    if _is_contradiction_always_expr(clause):
        return _ColConjunctEval("always_empty")
    parts = _split_effective_conjuncts(clause)
    if len(parts) != 1:
        return _ColConjunctEval("unverifiable")
    cu = parts[0]
    if _is_tautology_always_expr(cu):
        return _ColConjunctEval("tautology_always")
    if _is_contradiction_always_expr(cu):
        return _ColConjunctEval("always_empty")

    if isinstance(cu, exp.Is):
        rhs = _unwrap_expr(cu.expression)
        if (
            isinstance(rhs, exp.Null)
            and isinstance((tu := _unwrap_lossless_expr(cu.this)), exp.Column)
            and (tu.name or "").lower() == col_short
        ):
            return _ColConjunctEval("is_null_only")
        return _ColConjunctEval("unverifiable")

    if isinstance(cu, exp.Not):
        inner_u = _unwrap_lossless_expr(cu.this)
        if isinstance(inner_u, exp.Is):
            rhs = _unwrap_expr(inner_u.expression)
            if (
                isinstance(rhs, exp.Null)
                and isinstance((tu := _unwrap_lossless_expr(inner_u.this)), exp.Column)
                and (tu.name or "").lower() == col_short
            ):
                return _ColConjunctEval("not_null_guard")
            return _ColConjunctEval("unverifiable")
        if (
            isinstance(inner_u, exp.In)
            and isinstance((lhs_n := _unwrap_lossless_expr(inner_u.this)), exp.Column)
            and (lhs_n.name or "").lower() == col_short
        ):
            if _in_list_has_cross_source_reference(inner_u, col_short):
                return _ColConjunctEval("unverifiable")
            ev = _eval_in_list_operands(inner_u, col_short)
            if ev.has_same_col or ev.has_null:
                return _ColConjunctEval("always_empty")
            if ev.is_pure_str_consts:
                return _ColConjunctEval("neg_set", "str", ev.str_vals)
            if ev.is_pure_num_consts:
                return _ColConjunctEval("neg_set", "num", ev.num_vals)
            if ev.str_vals and not ev.num_vals:
                return _ColConjunctEval("partial_neg", "str", ev.str_vals)
            if ev.num_vals and not ev.str_vals:
                return _ColConjunctEval("partial_neg", "num", ev.num_vals)
            return _ColConjunctEval("unverifiable")
        if isinstance(inner_u, exp.And) and inner_u.left is not None and inner_u.right is not None:
            dm_or = exp.Or(
                this=exp.Not(this=inner_u.left.copy()),
                expression=exp.Not(this=inner_u.right.copy()),
            )
            return _classify_col_filter_conjunct(dm_or, col_short)
        return _ColConjunctEval("unverifiable")

    if isinstance(cu, exp.EQ):
        kl, vl = _eval_proven_scalar_const(cu.left)
        kr, vr = _eval_proven_scalar_const(cu.right)
        if (kl, vl) == ("column", col_short) and (kr, vr) == ("column", col_short):
            if _column_source_identity(cu.left) == _column_source_identity(cu.right):
                return _ColConjunctEval("tautology_nonnull")
            return _ColConjunctEval("unverifiable")
        other: tuple[str, str | None] | None = None
        if (kl, vl) == ("column", col_short):
            other = (kr, vr)
        elif (kr, vr) == ("column", col_short):
            other = (kl, vl)
        if other is None:
            return _ColConjunctEval("unverifiable")
        ko, vo = other
        if ko == "str_const" and vo is not None:
            return _ColConjunctEval("pos_set", "str", frozenset({vo}))
        if ko == "num_const" and vo is not None:
            return _ColConjunctEval("pos_set", "num", frozenset({vo}))
        if ko == "null":
            return _ColConjunctEval("always_empty")
        return _ColConjunctEval("unverifiable")

    if isinstance(cu, exp.NEQ):
        kl, vl = _eval_proven_scalar_const(cu.left)
        kr, vr = _eval_proven_scalar_const(cu.right)
        if (kl, vl) == ("column", col_short) and (kr, vr) == ("column", col_short):
            if _column_source_identity(cu.left) == _column_source_identity(cu.right):
                return _ColConjunctEval("always_empty")
            return _ColConjunctEval("unverifiable")
        other_neq: tuple[str, str | None] | None = None
        if (kl, vl) == ("column", col_short):
            other_neq = (kr, vr)
        elif (kr, vr) == ("column", col_short):
            other_neq = (kl, vl)
        if other_neq is None:
            return _ColConjunctEval("unverifiable")
        ko, vo = other_neq
        if ko == "str_const" and vo is not None:
            return _ColConjunctEval("neg_set", "str", frozenset({vo}))
        if ko == "num_const" and vo is not None:
            return _ColConjunctEval("neg_set", "num", frozenset({vo}))
        if ko == "null":
            return _ColConjunctEval("always_empty")
        return _ColConjunctEval("unverifiable")

    if isinstance(cu, exp.In):
        lhs = _unwrap_lossless_expr(cu.this)
        if isinstance(lhs, exp.Column) and (lhs.name or "").lower() == col_short:
            if _in_list_has_cross_source_reference(cu, col_short):
                return _ColConjunctEval("unverifiable")
            ev = _eval_in_list_operands(cu, col_short)
            if ev.has_same_col:
                return _ColConjunctEval("tautology_nonnull")
            if ev.is_pure_str_consts:
                return _ColConjunctEval("pos_set", "str", ev.str_vals)
            if ev.is_pure_num_consts:
                return _ColConjunctEval("pos_set", "num", ev.num_vals)
            if not ev.str_vals and not ev.num_vals and ev.has_null and not ev.has_unverifiable:
                return _ColConjunctEval("always_empty")
            if ev.str_vals and not ev.num_vals:
                return _ColConjunctEval(
                    "partial_pos",
                    "str",
                    ev.str_vals,
                    only_null_extra=(ev.has_null and not ev.has_unverifiable),
                )
            if ev.num_vals and not ev.str_vals:
                return _ColConjunctEval(
                    "partial_pos",
                    "num",
                    ev.num_vals,
                    only_null_extra=(ev.has_null and not ev.has_unverifiable),
                )
        return _ColConjunctEval("unverifiable")

    if isinstance(cu, exp.Or):
        branches = _flatten_or_branches(cu)
        br_evals: list[_ColConjunctEval] = []
        has_widening = False
        for br in branches:
            if _is_tautology_always_expr(br):
                return _ColConjunctEval("tautology_always")
            if (_outer_columns_of_expr(br) - {col_short}):
                if not any(isinstance(n, (exp.Subquery, exp.Exists, exp.Anonymous)) for n in br.walk()):
                    has_widening = True
                    continue
                return _ColConjunctEval("unverifiable")
            if len(_split_effective_conjuncts(br)) != 1:
                return _ColConjunctEval("unverifiable")
            bev = _classify_col_filter_conjunct(br, col_short)
            if bev.kind == "tautology_always":
                return _ColConjunctEval("tautology_always")
            if bev.kind == "widening_disjunct":
                has_widening = True
                continue
            if bev.kind != "always_empty":
                br_evals.append(bev)
        if has_widening:
            return _ColConjunctEval("widening_disjunct")
        if not br_evals:
            return _ColConjunctEval("always_empty")
        has_is_null = any(b.kind == "is_null_only" for b in br_evals)
        non_null_brs = [b for b in br_evals if b.kind != "is_null_only"]
        if not non_null_brs:
            return _ColConjunctEval("is_null_only")
        kinds_present = {b.kind for b in non_null_brs}
        if any(b.kind in {"tautology_nonnull", "not_null_guard"} for b in non_null_brs):
            if has_is_null:
                return _ColConjunctEval("tautology_always")
            if kinds_present <= {"tautology_nonnull", "not_null_guard", "pos_set", "neg_set", "partial_pos", "partial_neg"}:
                return _ColConjunctEval("tautology_nonnull")
            return _ColConjunctEval("unverifiable")
        ckinds = {b.const_kind for b in non_null_brs if b.const_kind is not None}
        if kinds_present <= {"pos_set", "neg_set"} and len(ckinds) == 1:
            ck = next(iter(ckinds))
            pos_union: frozenset[str] = frozenset().union(*(b.vals for b in non_null_brs if b.kind == "pos_set"))
            neg_list = [b.vals for b in non_null_brs if b.kind == "neg_set"]
            if not neg_list:
                return _ColConjunctEval("unverifiable") if has_is_null else _ColConjunctEval("pos_set", ck, pos_union)
            eff_excl = frozenset.intersection(*neg_list) - pos_union
            if not eff_excl:
                return _ColConjunctEval("tautology_always") if has_is_null else _ColConjunctEval("tautology_nonnull")
            return _ColConjunctEval("unverifiable") if has_is_null else _ColConjunctEval("neg_set", ck, eff_excl)
        if not has_is_null and kinds_present <= {"pos_set", "partial_pos"} and len(ckinds) == 1:
            ck = next(iter(ckinds))
            pos_part_union: frozenset[str] = frozenset().union(*(b.vals for b in non_null_brs))
            return _ColConjunctEval("partial_pos", ck, pos_part_union, only_null_extra=False)
        return _ColConjunctEval("unverifiable")

    return _ColConjunctEval("unverifiable")


def _predicate_conjunct_evidence(
    predicate: exp.Expression | None,
) -> tuple[_PredicateConjunctEvidence, ...]:
    """Normalize effective conjuncts once and record only reusable syntactic evidence."""
    evidence: list[_PredicateConjunctEvidence] = []
    for raw_clause in _split_effective_conjuncts(predicate):
        clause = _unwrap_lossless_expr(raw_clause)
        if clause is None:
            continue
        columns = frozenset(_outer_columns_of_expr(clause))
        evidence.append(
            _PredicateConjunctEvidence(
                expression=clause,
                outer_columns=columns,
                referenced_columns=frozenset(
                    (column.name or "").lower() for column in clause.find_all(exp.Column) if column.name
                ),
                referenced_tables=frozenset(
                    (column.table or "").lower() for column in clause.find_all(exp.Column)
                ),
                has_cross_source_column_reference=_has_cross_source_column_reference(clause),
                has_opaque_operand=any(
                    isinstance(node, (exp.Anonymous, exp.Subquery, exp.Exists)) for node in clause.walk()
                ),
                tautology_always=_is_tautology_always_expr(clause),
                single_column_filter=(
                    _classify_col_filter_conjunct(clause, next(iter(columns))) if len(columns) == 1 else None
                ),
            )
        )
    return tuple(evidence)


def _effective_value_filters_by_col(
    ctx: AnalysisContext | None,
) -> list[tuple[str, str, str, list[str]]]:
    """Consolidate equality/negation `ctx.filters` per `col_short` using exact positive/negative set algebra."""
    if ctx is None or not ctx.filters:
        return []
    grouped: dict[str, list[tuple[str, str, list[str]]]] = {}
    for f in ctx.filters:
        cshort = (f.column or "").split(".")[-1].lower()
        if not cshort:
            continue
        op_low = (f.operator or "eq").strip().lower()
        if op_low not in {"eq", "in", "neq", "not_eq", "!=", "<>", "not_in", "notin"}:
            continue
        vals = [
            str(v)
            for v in (f.values if f.values else ([f.value] if f.value is not None else []))
            if v is not None and str(v) != ""
        ]
        if not vals:
            continue
        grouped.setdefault(cshort, []).append((f.column, op_low, vals))

    out: list[tuple[str, str, str, list[str]]] = []
    for cshort, items in grouped.items():
        pos_sets = [set(vs) for _rc, op, vs in items if op in {"eq", "in"}]
        neg_union: set[str] = set().union(*(set(vs) for _rc, op, vs in items if op not in {"eq", "in"}))
        raw_col = items[-1][0]
        if pos_sets:
            surviving = sorted(set.intersection(*pos_sets) - neg_union)
            eff_op = "eq" if len(surviving) == 1 else "in"
            out.append((cshort, raw_col, eff_op, surviving))
        else:
            excl = sorted(neg_union)
            eff_op = "neq" if len(excl) == 1 else "not_in"
            out.append((cshort, raw_col, eff_op, excl))
    return out


def _bind_geographic_filter_columns(
    parsed: exp.Expression, ctx: AnalysisContext
) -> tuple[AnalysisContext, bool]:
    """Bind role-specific geography only through a complete, unambiguous catalog path."""
    dimensions = get_dimensions()
    specs = {
        f.column: dimensions[f.column]
        for f in ctx.filters
        if f.column in {"customer_nation", "customer_region", "supplier_nation", "supplier_region"}
        and f.column in dimensions
    }
    if not specs:
        return ctx, True
    if (
        not isinstance(parsed, exp.Select)
        or len(list(parsed.find_all(exp.Select))) != 1
        or parsed.args.get("with_")
        or parsed.find(exp.Subquery)
        or len({(s.table, s.column) for s in specs.values()}) != len(specs)
    ):
        return ctx, False

    frm = parsed.args.get("from_")
    tables = [frm.this] if frm and frm.this else []
    joins = parsed.args.get("joins") or []
    tables.extend(join.this for join in joins)
    if len(tables) != len(joins) + 1 or any(
        not isinstance(table, exp.Table)
        or table.db
        or table.catalog
        or (table.args.get("alias") and table.args["alias"].args.get("columns"))
        for table in tables
    ):
        return ctx, False
    aliases = {(table.alias_or_name or "").casefold(): table.name.casefold() for table in tables}
    if len(aliases) != len(tables) or len(set(aliases.values())) != len(tables):
        return ctx, False

    def column_owner(column: exp.Column) -> tuple[str, str] | None:
        if column.db or column.catalog:
            return None
        name = column.name.casefold()
        qualifier = (column.table or "").casefold()
        owners = [table for table in aliases.values() if name in TPCH_TABLE_COLUMNS.get(table, ())]
        if len(owners) != 1:
            return None
        owner = owners[0]
        if qualifier and aliases.get(qualifier) != owner:
            return None
        return owner, name

    edges = [
        rel for rel in get_join_relationships()
        if rel.cardinality == "many_to_one" and rel.join_keys
    ]
    parents: dict[str, str] = {}
    seen = {tables[0].alias_or_name.casefold()}
    for join in joins:
        if (join.side or "").upper() or (join.kind or "").upper() not in {"", "INNER"}:
            return ctx, False
        new_alias = join.this.alias_or_name.casefold()
        new_table = aliases[new_alias]
        pairs: list[frozenset[tuple[str, str]]] = []
        for condition in _split_top_level_and(join.args.get("on")):
            condition = _unwrap_lossless_expr(condition)
            if not isinstance(condition, exp.EQ):
                return ctx, False
            left, right = _unwrap_lossless_expr(condition.left), _unwrap_lossless_expr(condition.right)
            if not isinstance(left, exp.Column) or not isinstance(right, exp.Column):
                return ctx, False
            a, b = column_owner(left), column_owner(right)
            if not a or not b or new_table not in {a[0], b[0]} or a[0] == b[0]:
                return ctx, False
            old_table = b[0] if a[0] == new_table else a[0]
            if old_table not in {aliases[alias] for alias in seen}:
                return ctx, False
            pairs.append(frozenset((a, b)))
        matching = [
            rel for rel in edges
            if len(pairs) == len(rel.join_keys)
            and set(pairs) == {
                frozenset(((rel.from_table, a), (rel.to_table, b))) for a, b in rel.join_keys
            }
        ]
        if len(matching) != 1:
            return ctx, False
        rel = matching[0]
        if rel.to_table in parents:
            return ctx, False
        parents[rel.to_table] = rel.from_table
        seen.add(new_alias)

    for spec in specs.values():
        path = [spec.table.casefold()]
        while path[-1] in parents and parents[path[-1]] not in path:
            path.append(parents[path[-1]])
        canonical_path = tuple(table.casefold() for table in spec.join_path)
        actual_path = tuple(reversed(path))
        paths = [canonical_path]
        if spec.entity_role == "supplier_geography" and canonical_path[0] == "lineitem":
            paths.append(("partsupp", *canonical_path[1:]))
        # Each edge has already been checked against the catalog join keys.
        # SQL may start at a dimension and join back to its fact table.
        # The validated directed edges establish the semantic root independently
        # of the textual FROM order.
        if not any(actual_path == path_[-len(actual_path):] for path_ in paths):
            return ctx, False
        if any(
            column_owner(col) != (spec.table.casefold(), spec.column.casefold())
            for col in parsed.find_all(exp.Column)
            if col.name.casefold() == spec.column.casefold()
        ):
            return ctx, False
    filters = [
        f.model_copy(update={"column": f"{specs[f.column].table}.{specs[f.column].column}"})
        if f.column in specs else f
        for f in ctx.filters
    ]
    return ctx.model_copy(update={"filters": filters}), True


def _match_ctx_filter_signature(
    clause: exp.Expression,
    ctx: AnalysisContext | None,
) -> tuple[str, frozenset[str]] | None:
    """Return `(col_short_or_not_col, frozenset(values))` iff `clause` exactly matches a `ctx.filters` constraint."""
    if ctx is None or not ctx.filters:
        return None
    ocols = _outer_columns_of_expr(clause)
    if len(ocols) != 1:
        return None
    cname = next(iter(ocols))
    for cshort, _raw_col, eff_op, eff_vals in _effective_value_filters_by_col(ctx):
        if cshort != cname:
            continue
        if not eff_vals:
            return None
        f_status, _ = _verify_conjunctive_scope_filter(cname, eff_op, eff_vals, [clause])
        if f_status == "matched":
            tag = f"not:{cname}" if eff_op in {"neq", "not_in"} else cname
            return tag, frozenset(eff_vals)
        return None
    return None


def _predicate_matches_ctx_filter(clause: exp.Expression, ctx: AnalysisContext | None) -> bool:
    return _match_ctx_filter_signature(clause, ctx) is not None


_TPCH_REQUIRED_NONNULL_COLS: frozenset[str] = frozenset(
    {
        "o_orderkey",
        "o_custkey",
        "o_orderdate",
        "o_totalprice",
        "l_orderkey",
        "l_partkey",
        "l_suppkey",
        "l_linenumber",
        "l_quantity",
        "l_extendedprice",
        "l_discount",
        "l_tax",
        "l_shipdate",
        "l_commitdate",
        "l_receiptdate",
        "c_custkey",
        "c_nationkey",
        "s_suppkey",
        "s_nationkey",
        "p_partkey",
        "ps_partkey",
        "ps_suppkey",
        "ps_availqty",
        "ps_supplycost",
        "n_nationkey",
        "n_regionkey",
        "r_regionkey",
    }
)


def _strict_total_nonnull_domain(expr: exp.Expression | None) -> tuple[bool, set[tuple[str, str]]]:
    """Return `(is_total, cols)` iff `expr` can never produce NULL when all `cols` are non-NULL."""
    cur = _unwrap_lossless_expr(expr)
    if cur is None or isinstance(cur, exp.Null):
        return False, set()
    if isinstance(cur, exp.Column):
        cname = (cur.name or "").lower()
        tname = (cur.table or "").lower()
        return (True, {(tname, cname)}) if cname else (False, set())
    if isinstance(cur, exp.Literal):
        return (False, set()) if isinstance(cur, exp.Null) else (True, set())
    if isinstance(cur, (exp.Paren, exp.Neg)):
        return _strict_total_nonnull_domain(cur.this)
    if isinstance(cur, (exp.Add, exp.Sub, exp.Mul)):
        ok_l, cols_l = _strict_total_nonnull_domain(cur.left)
        ok_r, cols_r = _strict_total_nonnull_domain(cur.right)
        return (ok_l and ok_r, (cols_l | cols_r) if (ok_l and ok_r) else set())
    if isinstance(cur, exp.Div):
        # Division is only guaranteed non-NULL when divisor is a provably non-zero numeric literal
        den_lit = _extract_numeric_literal(cur.right)
        if den_lit is not None and den_lit != Decimal(0):
            return _strict_total_nonnull_domain(cur.left)
        return False, set()
    return False, set()


def _negate_predicate_ast(cond: exp.Expression | None) -> exp.Expression | None:
    cu = _unwrap_expr(cond)
    if cu is None:
        return None
    if isinstance(cu, exp.Not):
        return _unwrap_expr(cu.this)
    return exp.Not(this=cu.copy())


def _active_cohort_nonnull_cols(
    outer_select: exp.Select | None,
    cte_info: Mapping[str, _CteMeta],
    ctx: AnalysisContext | None,
    active_where_nodes: Sequence[exp.Expression],
) -> set[str]:
    """Collect columns proven non-NULL on the active cohort rows before ratio numerator/denominator evaluation."""
    if outer_select is not None and any(
        (alias := table.args.get("alias")) is not None and alias.args.get("columns")
        for table in outer_select.find_all(exp.Table)
    ):
        # Table column alias lists remap physical names; no binding proof exists yet.
        return set()
    if outer_select is not None and any(
        (j.side or "").upper() in {"LEFT", "RIGHT", "FULL"}
        for j in outer_select.find_all(exp.Join)
    ):
        sources = _source_alias_map_for_select(outer_select)
        if not sources or any(rel not in TPCH_TABLE_SCHEMAS or rel in cte_info for _, rel, _ in sources.values()):
            return set()
        preserved = set(sources)
        previous: set[str] = set()
        frm = outer_select.args.get("from_")
        base = _source_entry_key(frm.this if frm is not None else None)
        if base:
            previous.add(base[0])
        for join in outer_select.args.get("joins") or []:
            entry = _source_entry_key(join.this)
            if entry is None:
                return set()
            alias, _, _ = entry
            side = (join.side or "").upper()
            if side == "LEFT":
                preserved.discard(alias)
            elif side == "RIGHT":
                preserved.difference_update(previous)
            elif side == "FULL":
                preserved.difference_update(previous | {alias})
            previous.add(alias)

        def unique_alias(cname: str) -> str | None:
            relation = _tpch_table_for_col(cname)
            matches = [alias for alias, (_, rel, _) in sources.items() if rel == relation]
            return matches[0] if len(matches) == 1 else None

        where = outer_select.args.get("where")
        if where is not None and where.this is not None:
            conjuncts = _split_effective_conjuncts(where.this)
            for alias, relation, _ in sources.values():
                if any(
                    _clause_rejects_null_for_source(clause, alias, relation, list(sources.values()))
                    for clause in conjuncts
                ):
                    preserved.add(alias)
        proven = {
            cname for cname in _TPCH_REQUIRED_NONNULL_COLS
            if unique_alias(cname) in preserved
        }
        where = outer_select.args.get("where")
        if where is not None and where.this is not None:
            for clause in _split_effective_conjuncts(where.this):
                cols = list(clause.find_all(exp.Column))
                if not cols:
                    continue
                names = {(c.name or "").lower() for c in cols}
                if len(names) != 1:
                    continue
                cname = next(iter(names))
                alias = unique_alias(cname)
                if alias is None or any(c.table and c.table.lower() != alias for c in cols):
                    continue
                ev = _classify_col_filter_conjunct(clause, cname)
                strict_comparison = isinstance(
                    clause, (exp.GT, exp.GTE, exp.LT, exp.LTE, exp.Between, exp.Like, exp.ILike)
                ) and any(
                    isinstance(_unwrap_lossless_expr(arg), exp.Column)
                    and (_unwrap_lossless_expr(arg).name or "").lower() == cname
                    for arg in (clause.this, clause.args.get("expression"))
                )
                if ev.kind in {"pos_set", "neg_set", "not_null_guard", "tautology_nonnull"} or strict_comparison:
                    proven.add(cname)
        return proven
    nonnull: set[str] = set()
    if (
        outer_select is not None
        and not cte_info
        and not outer_select.find(exp.Subquery)
    ):
        nonnull.update(_TPCH_REQUIRED_NONNULL_COLS)
    for wroot in active_where_nodes:
        for clause in _split_effective_conjuncts(wroot):
            _dc, lo, hi = _extract_interval_from_predicate(clause)
            if _dc and lo is not None and hi is not None and lo < hi:
                nonnull.add(_dc)
            ocols = _outer_columns_of_expr(clause)
            if len(ocols) == 1:
                cname = next(iter(ocols))
                ev = _classify_col_filter_conjunct(clause, cname)
                if ev.kind in {"pos_set", "neg_set", "not_null_guard", "tautology_nonnull"} or isinstance(
                    clause, (exp.GT, exp.GTE, exp.LT, exp.LTE, exp.Between, exp.Like, exp.ILike)
                ):
                    nonnull.add(cname)
    if outer_select is None and not active_where_nodes and ctx is not None:
        for flt in ctx.filters:
            if flt.column:
                nonnull.add(flt.column.split(".")[-1].lower())
    _ = cte_info
    return nonnull


def _check_cohort_nonnull_expr(
    expr: exp.Expression | None,
    nonnull_cols: set[str],
) -> Literal["nonnull", "always_null", "nullable_or_unknown"]:
    """Classify NULLness of `COUNT(<expr>)` argument on active cohort rows."""
    if expr is None:
        return "always_null"
    if any(isinstance(n, exp.Cast) and not _is_lossless_total_cast(n) for n in expr.walk()):
        return "nullable_or_unknown"
    u = _unwrap_lossless_expr(expr)
    if u is None or isinstance(u, exp.Null):
        return "always_null"
    if isinstance(u, (exp.Star, exp.Literal, exp.Boolean)):
        return "nonnull"
    is_total, cols_q = _strict_total_nonnull_domain(u)
    if is_total and cols_q and {c for _t, c in cols_q} <= nonnull_cols:
        return "nonnull"
    return "nullable_or_unknown"


def _single_period_windows_from_ctx(
    ctx: AnalysisContext | None,
) -> tuple[set[tuple[date, date]], str | None]:
    """Return allowed single-period windows (excluding 2-period comparison unions)."""
    if ctx is None:
        return set(), None
    expected_date_col = (
        TPCH_DATE_ROLES[ctx.date_role].column.lower()
        if ctx.date_role and ctx.date_role in TPCH_DATE_ROLES
        else None
    )
    allowed: set[tuple[date, date]] = set()
    if ctx.period is not None and ctx.period.start and ctx.period.end_exclusive:
        allowed.add((ctx.period.start, ctx.period.end_exclusive))
    if ctx.baseline is not None and ctx.baseline.start and ctx.baseline.end_exclusive:
        allowed.add((ctx.baseline.start, ctx.baseline.end_exclusive))
    return allowed, expected_date_col


def _verify_cohort_only_predicate(
    pred: exp.Expression | None,
    ctx: AnalysisContext | None,
    expected_date_col: str | None,
    nonnull_cols: set[str],
    *,
    active_where_nodes: Sequence[exp.Expression] = (),
) -> tuple[
    Literal["match", "contradiction", "unverifiable"],
    tuple[str | None, date, date] | None,
    set[tuple[str, frozenset[str]]],
]:
    """Positively prove every conjunct in `pred` matches the locked cohort/period/scope (no extra subsetting)."""
    def _has_unproven_cast(expr_n: exp.Expression | None) -> bool:
        return expr_n is not None and any(
            isinstance(n, exp.Cast) and not _is_lossless_total_cast(n)
            for n in expr_n.walk()
        )

    cu = _unwrap_lossless_expr(pred)
    if isinstance(cu, exp.Is) and isinstance(_unwrap_expr(cu.expression), exp.Boolean) and bool(_unwrap_expr(cu.expression).this):
        cu = _unwrap_lossless_expr(cu.this)
    if cu is None:
        return "contradiction", None, set()
    if _is_tautology_always_expr(cu):
        return "match", None, set()
    if _has_unproven_cast(cu):
        return "unverifiable", None, set()

    single_windows, _ = _single_period_windows_from_ctx(ctx)
    date_clauses: list[exp.Expression] = []
    other_clauses: list[_PredicateConjunctEvidence] = []
    filter_sigs: set[tuple[str, frozenset[str]]] = set()
    saw_unverifiable = False

    for clause_evidence in _predicate_conjunct_evidence(cu):
        sub_u = clause_evidence.expression
        if isinstance(sub_u, exp.Is) and isinstance(_unwrap_expr(sub_u.expression), exp.Boolean) and bool(_unwrap_expr(sub_u.expression).this):
            sub_u = _unwrap_lossless_expr(sub_u.this)
        if sub_u is None or clause_evidence.tautology_always:
            continue
        if clause_evidence.has_cross_source_column_reference:
            saw_unverifiable = True
            continue
        if isinstance(sub_u, exp.Is):
            rhs = _unwrap_expr(sub_u.expression)
            if isinstance(rhs, exp.Null):
                if _check_cohort_nonnull_expr(sub_u.this, nonnull_cols) == "nonnull":
                    return "contradiction", None, set()
                saw_unverifiable = True
                continue
            saw_unverifiable = True
            continue
        if isinstance(sub_u, exp.Not) and isinstance(_unwrap_expr(sub_u.this), exp.Is):
            is_n = _unwrap_expr(sub_u.this)
            assert isinstance(is_n, exp.Is)
            rhs = _unwrap_expr(is_n.expression)
            if isinstance(rhs, exp.Null):
                if _check_cohort_nonnull_expr(is_n.this, nonnull_cols) == "nonnull":
                    continue
                saw_unverifiable = True
                continue
            saw_unverifiable = True
            continue

        clause_cols = clause_evidence.outer_columns
        if len(clause_cols) == 1:
            cname = next(iter(clause_cols))
            if cname in _DATE_COLUMN_TO_ROLE:
                ev = clause_evidence.single_column_filter
                refs = clause_evidence.referenced_tables
                if ev is not None and ev.kind == "tautology_nonnull" and len(refs) != 1:
                    saw_unverifiable = True
                    continue
                if ev is not None and ev.kind == "tautology_nonnull" and len(refs) == 1:
                    if cname not in nonnull_cols:
                        saw_unverifiable = True
                    continue
        if (
            clause_cols
            and clause_cols <= set(_DATE_COLUMN_TO_ROLE)
            and not isinstance(sub_u, exp.Or)
            and not any(isinstance(n, (exp.Subquery, exp.Exists)) for n in sub_u.walk())
        ):
            date_clauses.append(sub_u)
        else:
            other_clauses.append(clause_evidence)

    win_sig: tuple[str | None, date, date] | None = None
    if date_clauses:
        all_dcols = {
            dc
            for dc_cl in date_clauses
            for cname in _outer_columns_of_expr(dc_cl)
            for dc in (_DATE_COLUMN_TO_ROLE.get(cname),)
            if dc is not None
        }
        if len(all_dcols) > 1:
            return "contradiction", None, set()
        d_comb: exp.Expression = date_clauses[0]
        for nxt in date_clauses[1:]:
            d_comb = exp.And(this=d_comb, expression=nxt)
        if any(isinstance(n, exp.Cast) and not _is_lossless_total_cast(n) for n in d_comb.walk()):
            saw_unverifiable = True
        else:
            dcol, lo, hi = _extract_interval_from_predicate(d_comb)
            if lo is None or hi is None:
                if any(isinstance(n, (exp.Anonymous, exp.Subquery, exp.Exists)) for n in d_comb.walk()):
                    saw_unverifiable = True
                else:
                    return "contradiction", None, set()
            elif (
                lo >= hi
                or (expected_date_col and dcol and dcol != expected_date_col)
                or (ctx is not None and ctx.period is not None and ctx.period.kind == "all_available")
                or (single_windows and (lo, hi) not in single_windows)
            ):
                return "contradiction", None, set()
            else:
                scope_match = _period_predicate_matches_window(
                    d_comb,
                    (lo, hi),
                    expected_date_column=expected_date_col,
                )
                if scope_match is False:
                    return "contradiction", None, set()
                if scope_match is None:
                    saw_unverifiable = True
                else:
                    win_sig = (dcol or expected_date_col, lo, hi)

    val_flt_map = {
        cs: (eop, evals)
        for cs, _rc, eop, evals in _effective_value_filters_by_col(ctx)
        if evals
    }
    range_flt_cols = {
        (f.column or "").split(".")[-1].lower()
        for f in (ctx.filters if ctx is not None else ())
        if (f.operator or "").strip().lower() in {"gt", "gte", "lt", "lte"}
    }
    clauses_by_col: dict[str, list[exp.Expression]] = {}
    for clause_evidence in other_clauses:
        sub_u = clause_evidence.expression
        ocols = clause_evidence.outer_columns
        has_opaque = clause_evidence.has_opaque_operand
        if len(ocols) == 1:
            cname = next(iter(ocols))
            if cname in val_flt_map:
                clauses_by_col.setdefault(cname, []).append(sub_u)
                continue
            ev_single = clause_evidence.single_column_filter
            if ev_single is None:
                saw_unverifiable = True
                continue
            if ev_single.kind == "tautology_always":
                continue
            if ev_single.kind == "tautology_nonnull":
                if cname not in nonnull_cols:
                    saw_unverifiable = True
                continue
            if cname in range_flt_cols or has_opaque:
                saw_unverifiable = True
                continue
            return "contradiction", None, set()
        if clause_evidence.tautology_always:
            continue
        if has_opaque:
            saw_unverifiable = True
            continue
        return "contradiction", None, set()

    for cname, c_list in clauses_by_col.items():
        eop, evals = val_flt_map[cname]
        comb_col = c_list[0]
        for nxt in c_list[1:]:
            comb_col = exp.And(this=comb_col, expression=nxt)
        f_st, _ = _verify_conjunctive_scope_filter(cname, eop, evals, [comb_col])
        if f_st == "matched":
            tag = f"not:{cname}" if eop in {"neq", "not_in"} else cname
            filter_sigs.add((tag, frozenset(evals)))
            continue
        if active_where_nodes:
            outer_st, _ = _verify_conjunctive_scope_filter(cname, eop, evals, active_where_nodes)
            if outer_st in {"matched", "unverifiable"}:
                eff_st, _ = _verify_conjunctive_scope_filter(
                    cname, eop, evals, [*active_where_nodes, comb_col]
                )
                if eff_st == "matched":
                    continue
                if eff_st == "unverifiable":
                    saw_unverifiable = True
                    continue
                return "contradiction", None, set()
        if f_st == "unverifiable":
            saw_unverifiable = True
        else:
            return "contradiction", None, set()

    if saw_unverifiable:
        return "unverifiable", None, set()
    return "match", win_sig, filter_sigs


def _add_month(d: date, months: int) -> date:
    m_total = (d.year * 12 + (d.month - 1)) + months
    year, month_idx = divmod(m_total, 12)
    month = month_idx + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _extract_date_literal(node: exp.Expression | None) -> date | None:
    cur = _unwrap_lossless_expr(node)
    if cur is None:
        return None
    if isinstance(cur, exp.Literal) and cur.is_string:
        raw = str(cur.this).strip()
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
            try:
                return date.fromisoformat(raw)
            except ValueError:
                return None
    if isinstance(cur, exp.Anonymous) and (cur.name or "").lower() == "date" and cur.expressions:
        return _extract_date_literal(cur.expressions[0])
    return None


def _extract_interval_from_predicate(pred: exp.Expression) -> tuple[str | None, date | None, date | None]:
    """Extract `(date_col, inclusive_start, exclusive_end)` from active positive DuckDB date predicates."""
    scan_root = pred
    if isinstance(pred, exp.If):
        if pred.this is None:
            return None, None, None
        scan_root = pred.this
    elif isinstance(pred, exp.Filter):
        cond_n = pred.args.get("expression")
        if cond_n is None:
            return None, None, None
        scan_root = cond_n

    low_bound: date | None = None
    high_excl: date | None = None
    col_found: str | None = None

    for between in _find_unnegated_conjunctive(scan_root, exp.Between):
        c = _date_col_from_expr(between.this)
        lo = _extract_date_literal(between.args.get("low"))
        hi = _extract_date_literal(between.args.get("high"))
        if c and lo and hi:
            col_found = c
            cand_hi = date.fromordinal(hi.toordinal() + 1)
            low_bound = max(low_bound, lo) if low_bound else lo
            high_excl = min(high_excl, cand_hi) if high_excl else cand_hi

    for comp in _find_unnegated_conjunctive(scan_root, (exp.GTE, exp.GT, exp.LTE, exp.LT, exp.EQ)):
        c_left = _date_col_from_expr(comp.left)
        c_right = _date_col_from_expr(comp.right)
        d_right = _extract_date_literal(comp.right)
        d_left = _extract_date_literal(comp.left)
        if c_left and d_right:
            col_found = c_left
            if isinstance(comp, exp.GTE):
                low_bound = max(low_bound, d_right) if low_bound else d_right
            elif isinstance(comp, exp.GT):
                nxt = date.fromordinal(d_right.toordinal() + 1)
                low_bound = max(low_bound, nxt) if low_bound else nxt
            elif isinstance(comp, exp.LT):
                high_excl = min(high_excl, d_right) if high_excl else d_right
            elif isinstance(comp, exp.LTE):
                nxt = date.fromordinal(d_right.toordinal() + 1)
                high_excl = min(high_excl, nxt) if high_excl else nxt
            elif isinstance(comp, exp.EQ):
                low_bound = max(low_bound, d_right) if low_bound else d_right
                nxt = date.fromordinal(d_right.toordinal() + 1)
                high_excl = min(high_excl, nxt) if high_excl else nxt
        elif c_right and d_left:
            col_found = c_right
            if isinstance(comp, exp.LTE):
                low_bound = max(low_bound, d_left) if low_bound else d_left
            elif isinstance(comp, exp.LT):
                nxt = date.fromordinal(d_left.toordinal() + 1)
                low_bound = max(low_bound, nxt) if low_bound else nxt
            elif isinstance(comp, exp.GT):
                high_excl = min(high_excl, d_left) if high_excl else d_left
            elif isinstance(comp, exp.GTE):
                nxt = date.fromordinal(d_left.toordinal() + 1)
                high_excl = min(high_excl, nxt) if high_excl else nxt

    # EXTRACT(year/quarter/month FROM col) = N
    year_val: int | None = None
    quarter_val: int | None = None
    month_val: int | None = None
    ext_col: str | None = None
    for eq in _find_unnegated_conjunctive(scan_root, exp.EQ):
        for side_a, side_b in ((eq.left, eq.right), (eq.right, eq.left)):
            if isinstance(side_a, exp.Extract):
                part = (side_a.name or "").lower()
                dc = _date_col_from_expr(side_a.expression)
                lit = _extract_numeric_literal(side_b)
                if dc and lit is not None:
                    ext_col = dc
                    iv = int(lit)
                    if part == "year":
                        year_val = iv
                    elif part == "quarter":
                        quarter_val = iv
                    elif part == "month":
                        month_val = iv
    if ext_col and year_val is not None:
        col_found = col_found or ext_col
        if quarter_val is not None and 1 <= quarter_val <= 4:
            start_m = (quarter_val - 1) * 3 + 1
            qs = date(year_val, start_m, 1)
            qe = _add_month(qs, 3)
            low_bound = max(low_bound, qs) if low_bound else qs
            high_excl = min(high_excl, qe) if high_excl else qe
        elif month_val is not None and 1 <= month_val <= 12:
            ms = date(year_val, month_val, 1)
            me = _add_month(ms, 1)
            low_bound = max(low_bound, ms) if low_bound else ms
            high_excl = min(high_excl, me) if high_excl else me
        elif low_bound is None and high_excl is None:
            ys = date(year_val, 1, 1)
            ye = date(year_val + 1, 1, 1)
            low_bound, high_excl = ys, ye

    # DATE_TRUNC('year'|'quarter'|'month', col) = DATE 'YYYY-MM-DD'
    if low_bound is None and high_excl is None:
        for eq in _find_unnegated_conjunctive(scan_root, exp.EQ):
            for side_a, side_b in ((eq.left, eq.right), (eq.right, eq.left)):
                sa = _unwrap_lossless_expr(side_a)
                lit_d = _extract_date_literal(side_b)
                if lit_d is None or not isinstance(sa, (exp.DateTrunc, exp.TimestampTrunc)):
                    continue
                unit_raw = sa.args.get("unit")
                unit_str = (
                    unit_raw.name
                    if isinstance(unit_raw, exp.Var)
                    else (
                        str(unit_raw.this)
                        if isinstance(unit_raw, exp.Literal)
                        else str(unit_raw or "")
                    )
                ).strip().lower()
                col_expr = sa.this if sa.this is not None else sa.expression
                dc = _date_col_from_expr(col_expr)
                if not dc:
                    continue
                if unit_str == "year" and lit_d.month == 1 and lit_d.day == 1:
                    col_found = col_found or dc
                    low_bound, high_excl = lit_d, date(lit_d.year + 1, 1, 1)
                elif unit_str == "quarter" and lit_d.month in {1, 4, 7, 10} and lit_d.day == 1:
                    col_found = col_found or dc
                    low_bound, high_excl = lit_d, _add_month(lit_d, 3)
                elif unit_str == "month" and lit_d.day == 1:
                    col_found = col_found or dc
                    low_bound, high_excl = lit_d, _add_month(lit_d, 1)

    return col_found, low_bound, high_excl


def _split_top_level_and(expr: exp.Expression | None) -> list[exp.Expression]:
    """Flatten top-level conjunctive `AND` clauses (unwrapping outer parentheses)."""
    cur = _unwrap_expr(expr)
    if cur is None:
        return []
    if isinstance(cur, exp.And):
        return _split_top_level_and(cur.left) + _split_top_level_and(cur.right)
    return [cur]


def _is_tautology_expr(expr: exp.Expression | None) -> bool:
    """Detect constant-true tautological SQL boolean expressions (`TRUE`, `1=1`, `'a'='a'`, `NOT FALSE`)."""
    cur = _unwrap_expr(expr)
    if cur is None:
        return False
    if isinstance(cur, exp.Boolean):
        return bool(cur.this)
    if isinstance(cur, exp.Not):
        inner = _unwrap_expr(cur.this)
        return isinstance(inner, exp.Boolean) and not bool(inner.this)
    if isinstance(cur, exp.EQ):
        nl = _extract_numeric_literal(cur.left)
        nr = _extract_numeric_literal(cur.right)
        if nl is not None and nr is not None:
            return nl == nr
        ul = _unwrap_lossless_expr(cur.left)
        ur = _unwrap_lossless_expr(cur.right)
        if (
            isinstance(ul, exp.Literal)
            and isinstance(ur, exp.Literal)
            and ul.is_string
            and ur.is_string
            and str(ul.this) == str(ur.this)
        ):
            return True
    if isinstance(cur, exp.NEQ):
        nl = _extract_numeric_literal(cur.left)
        nr = _extract_numeric_literal(cur.right)
        if nl is not None and nr is not None:
            return nl != nr
    return False


def _has_tautological_or(expr: exp.Expression | None) -> bool:
    """Return True if an `exp.Or` sub-tree contains a tautological constant-true branch (`OR TRUE`, `OR 1=1`)."""
    cur = _unwrap_expr(expr)
    if cur is None:
        return False
    for or_n in ([cur] if isinstance(cur, exp.Or) else []) + list(cur.find_all(exp.Or)):
        if _is_tautology_expr(or_n.left) or _is_tautology_expr(or_n.right):
            return True
    return False


def _is_contradiction_always_expr(expr: exp.Expression | None) -> bool:
    """Detect constant-false SQL boolean expressions (`FALSE`, `NOT TRUE`, `1=2`, `1<>1`, `'a'='b'`)."""
    cur = _unwrap_expr(expr)
    if cur is None:
        return False
    if isinstance(cur, exp.Boolean):
        return not bool(cur.this)
    if isinstance(cur, exp.Not):
        return _is_tautology_always_expr(cur.this)
    if isinstance(cur, exp.And):
        return _is_contradiction_always_expr(cur.left) or _is_contradiction_always_expr(cur.right)
    if isinstance(cur, exp.Or):
        return _is_contradiction_always_expr(cur.left) and _is_contradiction_always_expr(cur.right)
    if isinstance(cur, exp.EQ):
        nl = _extract_numeric_literal(cur.left)
        nr = _extract_numeric_literal(cur.right)
        if nl is not None and nr is not None:
            return nl != nr
        ul = _unwrap_lossless_expr(cur.left)
        ur = _unwrap_lossless_expr(cur.right)
        if (
            isinstance(ul, exp.Literal)
            and isinstance(ur, exp.Literal)
            and ul.is_string
            and ur.is_string
        ):
            return str(ul.this) != str(ur.this)
    if isinstance(cur, exp.NEQ):
        nl = _extract_numeric_literal(cur.left)
        nr = _extract_numeric_literal(cur.right)
        if nl is not None and nr is not None:
            return nl == nr
        ul = _unwrap_lossless_expr(cur.left)
        ur = _unwrap_lossless_expr(cur.right)
        if (
            isinstance(ul, exp.Literal)
            and isinstance(ur, exp.Literal)
            and ul.is_string
            and ur.is_string
        ):
            return str(ul.this) == str(ur.this)
    return False


def _is_tautology_always_expr(expr: exp.Expression | None) -> bool:
    """Detect SQL boolean expressions that evaluate to `TRUE` unconditionally on all rows (even NULLs)."""
    cur = _unwrap_expr(expr)
    if cur is None:
        return False
    if _is_tautology_expr(cur):
        return True
    if (
        isinstance(cur, exp.Is)
        and isinstance(_unwrap_expr(cur.expression), exp.Boolean)
        and bool(_unwrap_expr(cur.expression).this)
    ):
        return _is_tautology_always_expr(cur.this)
    if isinstance(cur, exp.Not):
        return _is_contradiction_always_expr(cur.this)
    if isinstance(cur, exp.Or):
        return any(_is_tautology_always_expr(br) for br in _flatten_or_branches(cur))
    if isinstance(cur, exp.And):
        parts = _split_top_level_and(cur)
        return bool(parts) and all(_is_tautology_always_expr(p) for p in parts)
    return False


def _source_alias_map_for_select(
    sel: exp.Select,
) -> dict[str, tuple[str, str, exp.Select | None]]:
    """Map FROM/JOIN source alias_key -> `(alias_key, rel_name, inline_sub_sel)` cleanly."""
    out: dict[str, tuple[str, str, exp.Select | None]] = {}
    sources: list[exp.Expression] = []
    frm = sel.args.get("from_")
    if frm is not None and frm.this is not None:
        sources.append(frm.this)
    for j in sel.args.get("joins") or []:
        if j.this is not None:
            sources.append(j.this)
    for src in sources:
        if isinstance(src, exp.Table):
            tname = (src.name or "").lower()
            ak = (src.alias_or_name or tname).lower()
            if ak:
                out[ak] = (ak, tname, None)
        elif isinstance(src, exp.Subquery):
            ak = (src.alias_or_name or "").lower()
            sub_sel = src.this if isinstance(src.this, exp.Select) else None
            if ak:
                out[ak] = (ak, "__subquery__", sub_sel)
    return out


def _source_entry_key(src: exp.Expression | None) -> tuple[str, str, exp.Select | None] | None:
    if isinstance(src, exp.Table):
        tname = (src.name or "").lower()
        ak = (src.alias_or_name or tname).lower()
        return (ak, tname, None) if ak else None
    if isinstance(src, exp.Subquery):
        ak = (src.alias_or_name or "").lower()
        sub_sel = src.this if isinstance(src.this, exp.Select) else None
        return (ak, "__subquery__", sub_sel) if ak else None
    return None


def _col_belongs_to_source(
    col: exp.Column,
    alias_key: str,
    rel_name: str,
    all_sources: Sequence[tuple[str, str, exp.Select | None]],
) -> bool:
    """Return True if `col` belongs to `alias_key` (explicitly or unambiguously via TPC-H prefix)."""
    c_tbl = (col.table or "").lower()
    c_name = (col.name or "").lower()
    if c_tbl:
        return c_tbl == alias_key or (c_tbl == rel_name and sum(1 for _a, rn, _s in all_sources if rn == rel_name) == 1)
    if c_name:
        inferred_tbl = _tpch_table_for_col(c_name)
        return bool(inferred_tbl and inferred_tbl == rel_name and sum(1 for _a, rn, _s in all_sources if rn == rel_name) == 1)
    return False


def _clause_references_source(
    clause: exp.Expression,
    alias_key: str,
    rel_name: str,
    all_sources: Sequence[tuple[str, str, exp.Select | None]],
) -> bool:
    """Return True if `clause` references `alias_key` (explicitly or unambiguously via TPC-H prefix)."""
    return any(
        _col_belongs_to_source(col, alias_key, rel_name, all_sources)
        for col in clause.find_all(exp.Column)
    )


def _expr_is_null_when_source_null(
    expr: exp.Expression | None,
    alias_key: str,
    rel_name: str,
    all_sources: Sequence[tuple[str, str, exp.Select | None]],
) -> bool:
    """Return True iff evaluating `expr` on a NULL-extended row from `alias_key` strictly yields NULL."""
    cur = _unwrap_expr(expr)
    if cur is None:
        return False
    if isinstance(cur, exp.Column):
        return _col_belongs_to_source(cur, alias_key, rel_name, all_sources)
    if isinstance(cur, (exp.Neg, exp.Cast, exp.TryCast, exp.DateTrunc, exp.TimestampTrunc)):
        return _expr_is_null_when_source_null(cur.this, alias_key, rel_name, all_sources)
    if isinstance(cur, exp.Extract):
        return _expr_is_null_when_source_null(cur.expression, alias_key, rel_name, all_sources)
    if isinstance(cur, (exp.Add, exp.Sub, exp.Mul, exp.Div)):
        return (
            _expr_is_null_when_source_null(cur.left, alias_key, rel_name, all_sources)
            or _expr_is_null_when_source_null(cur.right, alias_key, rel_name, all_sources)
        )
    if isinstance(cur, exp.Nullif):
        # Only arg0 propagates NULL unconditionally; NULLIF(a, b) with b=NULL returns a!
        return _expr_is_null_when_source_null(cur.this, alias_key, rel_name, all_sources)
    return False


def _clause_rejects_null_for_source(
    clause: exp.Expression,
    alias_key: str,
    rel_name: str,
    all_sources: Sequence[tuple[str, str, exp.Select | None]],
) -> bool:
    """Return True iff `clause` strictly evaluates to FALSE/UNKNOWN when all cols of `alias_key` are NULL."""
    cu = _unwrap_expr(clause)
    if cu is None or _is_tautology_always_expr(cu):
        return False
    if isinstance(cu, exp.And):
        return (
            _clause_rejects_null_for_source(cu.left, alias_key, rel_name, all_sources)
            or _clause_rejects_null_for_source(cu.right, alias_key, rel_name, all_sources)
        )
    if isinstance(cu, exp.Or):
        return (
            _clause_rejects_null_for_source(cu.left, alias_key, rel_name, all_sources)
            and _clause_rejects_null_for_source(cu.right, alias_key, rel_name, all_sources)
        )
    if isinstance(cu, exp.Not):
        inner = _unwrap_expr(cu.this)
        if inner is None:
            return False
        if isinstance(inner, exp.Not) and inner.this is not None:
            return _clause_rejects_null_for_source(inner.this, alias_key, rel_name, all_sources)
        if isinstance(inner, exp.And) and inner.left is not None and inner.right is not None:
            return (
                _clause_rejects_null_for_source(
                    exp.Not(this=inner.left.copy()), alias_key, rel_name, all_sources
                )
                and _clause_rejects_null_for_source(
                    exp.Not(this=inner.right.copy()), alias_key, rel_name, all_sources
                )
            )
        if isinstance(inner, exp.Or) and inner.left is not None and inner.right is not None:
            return (
                _clause_rejects_null_for_source(
                    exp.Not(this=inner.left.copy()), alias_key, rel_name, all_sources
                )
                or _clause_rejects_null_for_source(
                    exp.Not(this=inner.right.copy()), alias_key, rel_name, all_sources
                )
            )
        if isinstance(inner, exp.Is) and isinstance(_unwrap_expr(inner.expression), exp.Null) and inner.this is not None:
            return _expr_is_null_when_source_null(inner.this, alias_key, rel_name, all_sources)
        if isinstance(inner, (exp.EQ, exp.NEQ, exp.GT, exp.GTE, exp.LT, exp.LTE, exp.Like, exp.ILike)):
            return (
                _expr_is_null_when_source_null(inner.left, alias_key, rel_name, all_sources)
                or _expr_is_null_when_source_null(inner.right, alias_key, rel_name, all_sources)
            )
        if (
            isinstance(inner, exp.In)
            and inner.expressions
            and not any(v is not None for k, v in inner.args.items() if k not in {"this", "expressions"})
        ):
            # Only non-empty expression-list NOT IN strictly rejects NULL on LHS; empty subquery NOT IN can return TRUE
            return _expr_is_null_when_source_null(inner.this, alias_key, rel_name, all_sources)
        return False
    if isinstance(cu, (exp.Is, exp.NullSafeEQ, exp.NullSafeNEQ)):
        return False
    if isinstance(cu, (exp.EQ, exp.NEQ, exp.GT, exp.GTE, exp.LT, exp.LTE, exp.Like, exp.ILike)):
        return (
            _expr_is_null_when_source_null(cu.left, alias_key, rel_name, all_sources)
            or _expr_is_null_when_source_null(cu.right, alias_key, rel_name, all_sources)
        )
    if isinstance(cu, exp.Between):
        return any(
            _expr_is_null_when_source_null(part, alias_key, rel_name, all_sources)
            for part in (cu.this, cu.args.get("low"), cu.args.get("high"))
            if part is not None
        )
    if isinstance(cu, exp.In):
        return _expr_is_null_when_source_null(cu.this, alias_key, rel_name, all_sources)
    return False


def _non_equi_filter_conjuncts(on_expr: exp.Expression | None) -> list[exp.Expression]:
    """Extract non-equi-join filter predicates from an active INNER JOIN ON clause."""
    out: list[exp.Expression] = []
    for cl in _split_top_level_and(on_expr):
        cu = _unwrap_expr(cl)
        if cu is None or _is_tautology_expr(cu):
            continue
        if isinstance(cu, exp.EQ):
            ul = _unwrap_lossless_expr(cu.left)
            ur = _unwrap_lossless_expr(cu.right)
            if isinstance(ul, exp.Column) and isinstance(ur, exp.Column):
                continue
        out.append(cu)
    return out


def _collect_active_where_nodes(
    outer_select: exp.Select | None,
    cte_info: Mapping[str, _CteMeta],
    *,
    unproven_outer_joins_out: set[str] | None = None,
) -> list[exp.Expression]:
    """Collect active WHERE/INNER-ON predicates strictly along non-optional (preserved/inner) relation lineage."""
    out: list[exp.Expression] = []
    if outer_select is None:
        return out

    visited_selects: set[int] = set()
    stack: list[exp.Select] = [outer_select]
    while stack:
        cur = stack.pop()
        if id(cur) in visited_selects:
            continue
        visited_selects.add(id(cur))

        frm = cur.args.get("from_")
        base_entry = _source_entry_key(frm.this if frm is not None else None)
        sources_ordered: list[tuple[str, str, exp.Select | None]] = []
        active_aliases: set[str] = set()
        optional_aliases: set[str] = set()
        inner_on_exprs: list[exp.Expression] = []
        outer_join_on_by_alias: dict[str, list[exp.Expression]] = {}
        left_join_aliases: set[str] = set()
        full_outer_seen = False

        if base_entry is not None:
            sources_ordered.append(base_entry)
            active_aliases.add(base_entry[0])

        for jnode in cur.args.get("joins") or []:
            j_entry = _source_entry_key(jnode.this)
            j_side = (jnode.side or "").upper()
            j_kind = (jnode.kind or "").upper()
            on_e = jnode.args.get("on")
            if j_entry is None:
                continue
            j_ak, _j_rn, _j_ss = j_entry
            sources_ordered.append(j_entry)
            if j_side == "LEFT":
                optional_aliases.add(j_ak)
                left_join_aliases.add(j_ak)
                if on_e is not None:
                    outer_join_on_by_alias.setdefault(j_ak, []).append(on_e)
            elif j_side == "RIGHT":
                optional_aliases.update(active_aliases)
                inner_on_exprs.clear()
                if on_e is not None:
                    for pa in active_aliases:
                        outer_join_on_by_alias.setdefault(pa, []).append(on_e)
            elif j_side == "FULL":
                full_outer_seen = True
                optional_aliases.update(active_aliases)
                optional_aliases.add(j_ak)
                inner_on_exprs.clear()
                if on_e is not None:
                    for pa in active_aliases:
                        outer_join_on_by_alias.setdefault(pa, []).append(on_e)
                    outer_join_on_by_alias.setdefault(j_ak, []).append(on_e)
            elif j_kind != "CROSS" and on_e is not None:
                inner_on_exprs.append(on_e)
                # Subsequent INNER JOIN rejects NULL on an optional alias ONLY if proven by strict 3VL semantics
                on_conjuncts = _split_top_level_and(on_e)
                for ak, rn, _ss in sources_ordered:
                    if ak in optional_aliases and any(
                        _clause_rejects_null_for_source(cl, ak, rn, sources_ordered)
                        for cl in on_conjuncts
                    ):
                        optional_aliases.discard(ak)
            active_aliases.add(j_ak)

        # Promote optional aliases if outer WHERE strictly rejects NULL on them, then keep only active conjuncts
        w = cur.args.get("where")
        where_conjuncts = _split_top_level_and(w.this) if (w is not None and w.this is not None) else []
        if where_conjuncts:
            for ak, rn, _ss in sources_ordered:
                if ak in optional_aliases and any(
                    _clause_rejects_null_for_source(cl, ak, rn, sources_ordered)
                    for cl in where_conjuncts
                ):
                    optional_aliases.discard(ak)

        # Transitive promotion across promoted LEFT JOIN chains
        changed = True
        while changed and optional_aliases:
            changed = False
            for src_ak in list(left_join_aliases):
                if src_ak in optional_aliases:
                    continue
                for oe in outer_join_on_by_alias.get(src_ak, []):
                    for o_cl in _split_top_level_and(oe):
                        for ak, rn, _ss in sources_ordered:
                            if ak in optional_aliases and _clause_rejects_null_for_source(o_cl, ak, rn, sources_ordered):
                                optional_aliases.discard(ak)
                                changed = True

        if w is not None and w.this is not None:
            if not optional_aliases:
                out.append(w.this)
            else:
                kept_cl = [
                    cl
                    for cl in where_conjuncts
                    if not (
                        (ref_aliases := {
                            ak
                            for ak, rn, _ss in sources_ordered
                            if _clause_references_source(cl, ak, rn, sources_ordered)
                        })
                        and ref_aliases <= optional_aliases
                    )
                ]
                if kept_cl:
                    combined = kept_cl[0]
                    for nxt in kept_cl[1:]:
                        combined = exp.And(this=combined, expression=nxt)
                    out.append(combined)

        for on_e in inner_on_exprs:
            ne = [
                cl
                for cl in _non_equi_filter_conjuncts(on_e)
                if not (
                    optional_aliases
                    and (ref_aliases := {
                        ak
                        for ak, rn, _ss in sources_ordered
                        if _clause_references_source(cl, ak, rn, sources_ordered)
                    })
                    and ref_aliases <= optional_aliases
                )
            ]
            if ne:
                combined_on = ne[0]
                for nxt in ne[1:]:
                    combined_on = exp.And(this=combined_on, expression=nxt)
                out.append(combined_on)
        for ak, rn, ss in sources_ordered:
            if ak in optional_aliases:
                opt_ons = outer_join_on_by_alias.get(ak, [])
                if unproven_outer_joins_out is not None and (
                    full_outer_seen or any(_non_equi_filter_conjuncts(oe) for oe in opt_ons)
                ):
                    unproven_outer_joins_out.add("unproven_outer_join")
                continue
            for oe in outer_join_on_by_alias.get(ak, []):
                ne_o = _non_equi_filter_conjuncts(oe)
                if ne_o:
                    combined_oe = ne_o[0]
                    for nxt in ne_o[1:]:
                        combined_oe = exp.And(this=combined_oe, expression=nxt)
                    out.append(combined_oe)
            if rn == "__subquery__" and ss is not None:
                stack.append(ss)
            elif rn in cte_info and cte_info[rn].select_node is not None:
                stack.append(cte_info[rn].select_node)

    return out


def _expand_active_scope_predicate_root(
    predicate: exp.Expression,
    cte_info: Mapping[str, _CteMeta],
    fallback_select: exp.Select | None,
) -> exp.Expression:
    root = predicate.this if isinstance(predicate, exp.Where) else predicate
    if root is None:
        return predicate
    source_select = predicate.find_ancestor(exp.Select) or fallback_select
    if source_select is None or not cte_info:
        return root
    expanded = _expand_cte_expr(root, source_select, cte_info)
    return expanded if expanded is not None else root


def _collect_effective_date_coverage(
    outer_select: exp.Select | None,
    cte_info: Mapping[str, _CteMeta],
    *,
    bound_metric_exprs: Sequence[tuple[exp.Expression, exp.Expression | None]] = (),
    active_where_nodes: Sequence[exp.Expression] | None = None,
) -> tuple[set[str], list[tuple[str | None, date, date]], bool, bool, bool]:
    """Collect active conjunctive/branch date bounds scoped strictly to active WHERE or bound metric branches."""
    where_roots = (
        list(active_where_nodes)
        if active_where_nodes is not None
        else _collect_active_where_nodes(outer_select, cte_info)
    )
    saw_tautological_or = False
    active_date_cols: set[str] = set()
    active_intervals: list[tuple[str | None, date, date]] = []
    seen_iv: set[tuple[str | None, date, date]] = set()
    has_unparsed_date_pred = False
    has_negated_date_pred = False

    def _record_iv(item: tuple[str | None, date, date]) -> None:
        if item not in seen_iv:
            seen_iv.add(item)
            active_intervals.append(item)

    for wroot in where_roots:
        root_conjunct_intervals: set[tuple[str | None, date, date]] = set()
        expanded_root = _expand_active_scope_predicate_root(wroot, cte_info, outer_select)
        for clause in _split_top_level_and(expanded_root):
            cu = _unwrap_expr(clause)
            if cu is None or _is_tautology_always_expr(cu):
                if cu is not None and (isinstance(cu, exp.Or) or _has_tautological_or(cu)):
                    saw_tautological_or = True
                continue
            if isinstance(cu, exp.Not):
                nd_col, n_lo, n_hi = _extract_interval_from_predicate(cu.this) if cu.this else (None, None, None)
                if n_lo is not None and n_hi is not None:
                    has_negated_date_pred = True
                    if nd_col:
                        active_date_cols.add(nd_col)
                else:
                    n_dates = {
                        dc for dc in (_date_col_from_expr(col) for col in cu.find_all(exp.Column)) if dc is not None
                    }
                    if n_dates:
                        active_date_cols.update(n_dates)
                        has_unparsed_date_pred = True
                continue
            if isinstance(cu, exp.Or):
                branches = _flatten_or_branches(cu)
                branch_ivs: list[tuple[str | None, date, date]] = []
                branch_date_cols = {
                    dc
                    for branch in branches
                    for dc in (
                        _date_col_from_expr(column)
                        for column in branch.find_all(exp.Column)
                    )
                    if dc is not None
                }
                branch_unproven = False
                for br in branches:
                    branch_parts = _split_top_level_and(br)
                    date_parts = [
                        part
                        for part in branch_parts
                        if any(
                            _date_col_from_expr(column) is not None
                            for column in part.find_all(exp.Column)
                        )
                    ]
                    non_date_parts = [
                        part
                        for part in branch_parts
                        if not any(
                            _date_col_from_expr(column) is not None
                            for column in part.find_all(exp.Column)
                        )
                    ]
                    if branch_date_cols and any(
                        not _is_tautology_always_expr(part) for part in non_date_parts
                    ):
                        branch_unproven = True
                    if not date_parts:
                        branch_unproven = branch_unproven or bool(branch_date_cols)
                        continue
                    date_predicate = date_parts[0]
                    for part in date_parts[1:]:
                        date_predicate = exp.And(this=date_predicate, expression=part)
                    dcol, lo, hi = _extract_interval_from_predicate(date_predicate)
                    if dcol:
                        active_date_cols.add(dcol)
                    if dcol is None or lo is None or hi is None or lo >= hi:
                        branch_unproven = True
                        continue
                    scope_match = _period_predicate_matches_window(
                        date_predicate,
                        (lo, hi),
                        expected_date_column=dcol,
                    )
                    if scope_match is None:
                        branch_unproven = True
                    elif scope_match:
                        branch_ivs.append((dcol, lo, hi))
                if branch_unproven:
                    active_date_cols.update(branch_date_cols)
                    has_unparsed_date_pred = True
                elif not branch_ivs and branch_date_cols:
                    # A completely empty disjunction is still a resolved no-row scope.
                    active_date_cols.update(branch_date_cols)
                    has_unparsed_date_pred = True
                else:
                    for iv in branch_ivs:
                        _record_iv(iv)
                continue

            c_dates = {
                dc for dc in (_date_col_from_expr(col) for col in cu.find_all(exp.Column)) if dc is not None
            }
            if c_dates:
                dcol, lo, hi = _extract_interval_from_predicate(cu)
                if lo is not None and hi is not None and lo < hi:
                    if dcol:
                        active_date_cols.add(dcol)
                    item = (dcol, lo, hi)
                    root_conjunct_intervals.add(item)
                    _record_iv(item)
                elif any(isinstance(n, (exp.Between, exp.GTE, exp.GT, exp.LTE, exp.LT, exp.EQ, exp.Anonymous, exp.Subquery, exp.Extract, exp.DateTrunc, exp.TimestampTrunc)) for n in cu.walk()):
                    active_date_cols.update(c_dates)
                    has_unparsed_date_pred = True

        safe_clauses = [
            c for c in _split_top_level_and(wroot)
            if not _is_tautology_always_expr(c) and not isinstance(_unwrap_expr(c), (exp.Or, exp.Not))
        ]
        lo_cand: date | None = None
        hi_cand: date | None = None
        col_cand: str | None = None
        for sc in safe_clauses:
            dc, lo, hi = _extract_interval_from_predicate(sc)
            if dc:
                col_cand = col_cand or dc
            if lo is not None:
                lo_cand = max(lo_cand, lo) if lo_cand else lo
            if hi is not None:
                hi_cand = min(hi_cand, hi) if hi_cand else hi
        if lo_cand is not None and hi_cand is not None and lo_cand < hi_cand:
            active_intervals = [
                iv
                for iv in active_intervals
                if not (iv in root_conjunct_intervals and iv[0] == col_cand)
            ]
            seen_iv = set(active_intervals)
            _record_iv((col_cand, lo_cand, hi_cand))

    # Harvest conditional projection date intervals ONLY from bound metric projections (not auxiliary columns like `cnt`)
    where_has_intervals = bool(active_intervals)
    per_metric_ivs: list[list[tuple[str | None, date, date]]] = []
    for raw_m, exp_m in bound_metric_exprs:
        m_ivs: list[tuple[str | None, date, date]] = []
        for root_m in (raw_m, exp_m):
            if root_m is None:
                continue
            for bn in root_m.find_all((exp.If, exp.Filter)):
                dcol, lo, hi = _extract_interval_from_predicate(bn)
                if lo is not None and hi is not None and lo < hi:
                    iv = (dcol, lo, hi)
                    if iv not in m_ivs:
                        m_ivs.append(iv)
        per_metric_ivs.append(m_ivs)
    if per_metric_ivs and (where_has_intervals or all(bool(m) for m in per_metric_ivs)):
        for m_ivs in per_metric_ivs:
            for dcol, lo, hi in m_ivs:
                if dcol:
                    active_date_cols.add(dcol)
                _record_iv((dcol, lo, hi))

    has_tautology = saw_tautological_or and not active_intervals
    return active_date_cols, active_intervals, has_tautology, has_unparsed_date_pred, has_negated_date_pred


def _verify_conjunctive_scope_filter(
    col_short: str,
    operator: str,
    expected_vals: list[str],
    where_roots: Sequence[exp.Expression],
) -> tuple[Literal["matched", "contradicted_wrong", "contradicted_disjunct", "missing", "unverifiable"], str | None]:
    """Check whether `col_short` is actively and conjunctively constrained to `expected_vals` with 3VL set-algebra proof."""
    op_norm = (operator or "eq").strip().lower()
    is_value_op = op_norm in {"eq", "in", "neq", "not_eq", "!=", "<>", "not_in", "notin"}
    is_neg_target = op_norm in {"neq", "not_eq", "!=", "<>", "not_in", "notin"}

    predicate_evidence = tuple(
        clause_evidence
        for where_root in where_roots
        for clause_evidence in _predicate_conjunct_evidence(where_root)
    )

    if not is_value_op:
        saw_outer_ref = False
        saw_any_ref = False
        saw_tautology_always = False
        for clause_evidence in predicate_evidence:
            if col_short in clause_evidence.outer_columns:
                if clause_evidence.tautology_always:
                    saw_tautology_always = True
                else:
                    saw_outer_ref = True
            if col_short in clause_evidence.referenced_columns:
                saw_any_ref = True
        if saw_outer_ref or saw_any_ref:
            return "unverifiable", None
        if saw_tautology_always:
            return "contradicted_disjunct", f"Bộ lọc `{col_short}` bị mở rộng bằng phép `OR` hoặc giá trị dư ngoài phạm vi."
        return "missing", f"Thiếu bộ lọc phạm vi `{col_short}`."

    if not expected_vals:
        return "contradicted_wrong", f"Bộ lọc `{col_short}` sai giá trị hoặc đảo dấu so với phạm vi `{expected_vals}`."

    exp_str_set = frozenset(expected_vals)
    exp_num_set: frozenset[str] | None = None
    tmp_nums: set[str] = set()
    num_ok = True
    for ev_raw in expected_vals:
        try:
            tmp_nums.add(_canonical_num_str(Decimal(ev_raw.strip())))
        except InvalidOperation:
            num_ok = False
            break
    if num_ok and tmp_nums:
        exp_num_set = frozenset(tmp_nums)

    saw_tautology_always = False
    saw_tautology_nonnull = False
    saw_widening_disjunct = False
    saw_wrong = False
    saw_unverifiable = False
    outer_col_clauses: list[_PredicateConjunctEvidence] = []
    cross_col_ors: list[exp.Expression] = []

    for clause_evidence in predicate_evidence:
        cu = clause_evidence.expression
        ocols = clause_evidence.outer_columns
        if col_short not in ocols:
            continue
        if clause_evidence.tautology_always:
            saw_tautology_always = True
            continue
        if clause_evidence.has_cross_source_column_reference:
            saw_unverifiable = True
            continue
        other_cols = ocols - {col_short}
        if other_cols:
            if isinstance(cu, exp.Or) and not clause_evidence.has_opaque_operand:
                cross_col_ors.append(cu)
            else:
                saw_unverifiable = True
        else:
            outer_col_clauses.append(clause_evidence)

    has_nested_col_ref = any(col_short in evidence.referenced_columns for evidence in predicate_evidence)

    pos_sets: list[frozenset[str]] = []
    neg_sets: list[frozenset[str]] = []
    partial_pos_evals: list[_ColConjunctEval] = []
    const_kinds: set[Literal["str", "num"]] = set()

    def _tgt_for(ck: Literal["str", "num"] | None) -> frozenset[str] | None:
        if ck == "str":
            return exp_str_set
        if ck == "num":
            return exp_num_set
        return None

    for clause_evidence in outer_col_clauses:
        ev = clause_evidence.single_column_filter
        if ev is None:
            saw_unverifiable = True
            continue
        if ev.kind == "tautology_always":
            saw_tautology_always = True
        elif ev.kind == "tautology_nonnull":
            saw_tautology_nonnull = True
        elif ev.kind == "widening_disjunct":
            saw_widening_disjunct = True
        elif ev.kind in {"always_empty", "is_null_only"}:
            saw_wrong = True
        elif ev.kind == "not_null_guard":
            continue
        elif ev.kind == "pos_set" and ev.const_kind is not None:
            const_kinds.add(ev.const_kind)
            pos_sets.append(ev.vals)
        elif ev.kind == "neg_set" and ev.const_kind is not None:
            const_kinds.add(ev.const_kind)
            neg_sets.append(ev.vals)
        elif ev.kind == "partial_pos":
            tgt = _tgt_for(ev.const_kind)
            if tgt is None:
                saw_unverifiable = True
            elif not is_neg_target:
                if ev.vals - tgt:
                    partial_pos_evals.append(ev)
                else:
                    saw_unverifiable = True
            elif ev.vals & tgt or ev.only_null_extra:
                saw_wrong = True
            else:
                saw_unverifiable = True
        elif ev.kind == "partial_neg":
            tgt = _tgt_for(ev.const_kind)
            if tgt is None:
                saw_unverifiable = True
            elif not is_neg_target:
                if ev.vals & tgt:
                    saw_wrong = True
                else:
                    saw_unverifiable = True
            elif ev.vals - tgt:
                saw_wrong = True
            else:
                saw_unverifiable = True
        else:
            saw_unverifiable = True

    if saw_wrong:
        return "contradicted_wrong", f"Bộ lọc `{col_short}` sai giá trị hoặc đảo dấu so với phạm vi `{expected_vals}`."
    if len(const_kinds) > 1:
        return "unverifiable", None

    def _cross_or_implied_by_domain(
        or_expr: exp.Expression,
        *,
        pos_surv: frozenset[str] | None = None,
        neg_excl: frozenset[str] | None = None,
    ) -> bool:
        for br in _flatten_or_branches(or_expr):
            if _is_tautology_always_expr(br):
                return True
            if _outer_columns_of_expr(br) - {col_short}:
                continue
            bev = _classify_col_filter_conjunct(br, col_short)
            if bev.kind in {"tautology_always", "tautology_nonnull", "not_null_guard"}:
                return True
            if pos_surv is not None:
                if bev.kind == "pos_set" and pos_surv <= bev.vals:
                    return True
                if bev.kind == "neg_set" and not (pos_surv & bev.vals):
                    return True
            if neg_excl is not None and bev.kind == "neg_set" and bev.vals <= neg_excl:
                return True
        return False

    only_ck: Literal["str", "num"] | None = next(iter(const_kinds), None)
    tgt = _tgt_for(only_ck)

    if pos_sets:
        if tgt is None or is_neg_target:
            return "contradicted_wrong", f"Bộ lọc `{col_short}` sai giá trị hoặc đảo dấu so với phạm vi `{expected_vals}`."
        excl_union: frozenset[str] = frozenset().union(*neg_sets) if neg_sets else frozenset()
        surviving = frozenset.intersection(*pos_sets) - excl_union
        if not surviving:
            return "contradicted_wrong", f"Bộ lọc `{col_short}` sai giá trị hoặc đảo dấu so với phạm vi `{expected_vals}`."
        # Positively constrained column is guaranteed non-NULL, so tautology_always / tautology_nonnull are 3VL-redundant.
        if saw_widening_disjunct:
            saw_unverifiable = True
        for cor in cross_col_ors:
            if not _cross_or_implied_by_domain(cor, pos_surv=surviving):
                saw_unverifiable = True
        for pev in partial_pos_evals:
            if not (surviving <= pev.vals):
                saw_unverifiable = True
        if surviving == tgt:
            return ("unverifiable", None) if saw_unverifiable else ("matched", None)
        if (surviving & tgt) and (surviving > tgt):
            if saw_unverifiable:
                return "unverifiable", None
            return "contradicted_disjunct", f"Bộ lọc `{col_short}` bị mở rộng bằng phép `OR` hoặc giá trị dư ngoài phạm vi."
        return "contradicted_wrong", f"Bộ lọc `{col_short}` sai giá trị hoặc đảo dấu so với phạm vi `{expected_vals}`."

    if neg_sets:
        if tgt is None:
            return "contradicted_wrong", f"Bộ lọc `{col_short}` sai giá trị hoặc đảo dấu so với phạm vi `{expected_vals}`."
        excl_union = frozenset().union(*neg_sets)
        if not is_neg_target:
            if (excl_union & tgt) or not saw_unverifiable:
                return "contradicted_wrong", f"Bộ lọc `{col_short}` sai giá trị hoặc đảo dấu so với phạm vi `{expected_vals}`."
            return "unverifiable", None
        # Negatively constrained column is guaranteed non-NULL, so tautology_always / tautology_nonnull are 3VL-redundant.
        if saw_widening_disjunct:
            saw_unverifiable = True
        for cor in cross_col_ors:
            if not _cross_or_implied_by_domain(cor, neg_excl=excl_union):
                saw_unverifiable = True
        if partial_pos_evals:
            saw_unverifiable = True
        if excl_union == tgt:
            return ("unverifiable", None) if saw_unverifiable else ("matched", None)
        if excl_union - tgt:
            return "contradicted_wrong", f"Bộ lọc `{col_short}` sai giá trị hoặc đảo dấu so với phạm vi `{expected_vals}`."
        if saw_unverifiable:
            return "unverifiable", None
        return "contradicted_disjunct", f"Bộ lọc `{col_short}` bị mở rộng bằng phép `OR` hoặc giá trị dư ngoài phạm vi."

    if saw_unverifiable or (
        not outer_col_clauses
        and not cross_col_ors
        and has_nested_col_ref
        and not saw_tautology_always
    ):
        return "unverifiable", None
    if (
        saw_tautology_always
        or saw_tautology_nonnull
        or saw_widening_disjunct
        or cross_col_ors
        or partial_pos_evals
    ):
        return "contradicted_disjunct", f"Bộ lọc `{col_short}` bị mở rộng bằng phép `OR` hoặc giá trị dư ngoài phạm vi."
    return "missing", f"Thiếu bộ lọc phạm vi `{col_short}`."


def _collect_date_intervals_and_roles(
    tree: exp.Expression,
) -> tuple[set[str], list[tuple[str | None, date, date]], bool]:
    """Collect date columns used in literal range filters, extracted intervals, and mixed-role ORs."""
    literal_date_cols: set[str] = set()
    mixed_date_or = False
    intervals: list[tuple[str | None, date, date]] = []

    for or_node in tree.find_all(exp.Or):
        left_cols = {
            c
            for c in (_date_col_from_expr(col) for col in or_node.left.find_all(exp.Column))
            if c is not None
        }
        right_cols = {
            c
            for c in (_date_col_from_expr(col) for col in or_node.right.find_all(exp.Column))
            if c is not None
        }
        # Only flag mixed date columns when comparing dates against literals (not e.g. column checks)
        if (
            left_cols
            and right_cols
            and left_cols != right_cols
            and (
                any(_extract_date_literal(lit) is not None for lit in or_node.find_all(exp.Literal))
                or any(isinstance(n, exp.Extract) for n in or_node.walk())
            )
        ):
            mixed_date_or = True

    for pred in tree.find_all((exp.Between, exp.GTE, exp.GT, exp.LTE, exp.LT, exp.EQ)):
        c_names = {
            dc
            for dc in (_date_col_from_expr(c) for c in pred.find_all(exp.Column))
            if dc is not None
        }
        has_date_lit = any(_extract_date_literal(n) is not None for n in pred.walk()) or any(
            isinstance(n, exp.Extract) for n in pred.walk()
        )
        if c_names and has_date_lit:
            literal_date_cols.update(c_names)

    # Check CASE/IF/FILTER branches separately for per-period comparisons, plus WHERE clauses
    branch_preds: list[exp.Expression] = list(tree.find_all((exp.If, exp.Filter, exp.Where)))
    seen_intervals: set[tuple[str | None, date, date]] = set()
    for bp in branch_preds:
        dcol, lo, hi = _extract_interval_from_predicate(bp)
        if lo is not None and hi is not None and lo < hi:
            item = (dcol, lo, hi)
            if item not in seen_intervals:
                seen_intervals.add(item)
                intervals.append(item)

    if not intervals:
        dcol, lo, hi = _extract_interval_from_predicate(tree)
        if lo is not None and hi is not None and lo < hi:
            intervals.append((dcol, lo, hi))

    return literal_date_cols, intervals, mixed_date_or


def _extract_non_date_eq_filters(pred: exp.Expression) -> set[tuple[str, str]]:
    root_p: exp.Expression | None = pred
    if isinstance(root_p, (exp.Filter, exp.If)):
        cond_raw = root_p.args.get("expression") if isinstance(root_p, exp.Filter) else root_p.this
        if isinstance(cond_raw, exp.Where):
            cond_raw = cond_raw.this
        root_p = cond_raw
    if root_p is None:
        return set()
    eff_parts = [c for c in _split_effective_conjuncts(root_p) if not _is_tautology_always_expr(c)]
    out: set[tuple[str, str]] = set()
    for part in eff_parts:
        for eq in part.find_all(exp.EQ):
            kl, vl = _eval_proven_scalar_const(eq.left)
            kr, vr = _eval_proven_scalar_const(eq.right)
            if kl == "column" and vl and vl not in _DATE_COLUMN_TO_ROLE and kr in {"str_const", "num_const"} and vr is not None:
                out.add((vl, vr))
            elif kr == "column" and vr and vr not in _DATE_COLUMN_TO_ROLE and kl in {"str_const", "num_const"} and vl is not None:
                out.add((vr, vl))
        for neq in part.find_all(exp.NEQ):
            kl, vl = _eval_proven_scalar_const(neq.left)
            kr, vr = _eval_proven_scalar_const(neq.right)
            if kl == "column" and vl and vl not in _DATE_COLUMN_TO_ROLE and kr in {"str_const", "num_const"} and vr is not None:
                out.add((f"not:{vl}", vr))
            elif kr == "column" and vr and vr not in _DATE_COLUMN_TO_ROLE and kl in {"str_const", "num_const"} and vl is not None:
                out.add((f"not:{vr}", vl))
        for in_node in part.find_all(exp.In):
            lhs = _unwrap_lossless_expr(in_node.this)
            if not isinstance(lhs, exp.Column):
                continue
            cname = (lhs.name or "").lower()
            if not cname or cname in _DATE_COLUMN_TO_ROLE:
                continue
            par = in_node.parent
            while isinstance(par, exp.Paren):
                par = par.parent
            key_name = f"not:{cname}" if isinstance(par, exp.Not) else cname
            ev = _eval_in_list_operands(in_node, cname)
            if ev.is_pure_str_consts:
                for v in ev.str_vals:
                    out.add((key_name, v))
            elif ev.is_pure_num_consts:
                for v in ev.num_vals:
                    out.add((key_name, v))
            else:
                out.add((key_name, f"__unproven__:{in_node.sql(dialect='duckdb')}"))
    return out


def _active_where_date_predicates_match_extracted_scope(
    where_nodes: Sequence[exp.Expression],
    expected_date_column: str | None,
    *,
    cte_info: Mapping[str, _CteMeta] | None = None,
    fallback_select: exp.Select | None = None,
) -> bool | None:
    """Prove each effective WHERE date scope, including every supported OR branch."""
    if expected_date_column is None:
        return False
    saw_date_predicate = False

    def _date_only_predicate(predicate: exp.Expression) -> exp.Expression | None:
        root = predicate.this if isinstance(predicate, exp.Where) else predicate
        if root is None:
            return None
        date_clauses = [
            clause
            for clause in _split_top_level_and(root)
            if any(
                _date_col_from_expr(column) is not None
                for column in clause.find_all(exp.Column)
            )
        ]
        if not date_clauses:
            return None
        combined = date_clauses[0]
        for clause in date_clauses[1:]:
            combined = exp.And(this=combined, expression=clause)
        return combined

    def _branch_scope_is_proven(predicate: exp.Expression) -> bool | None:
        root = predicate.this if isinstance(predicate, exp.Where) else predicate
        if root is None:
            return False
        if _is_tautology_always_expr(root):
            return None
        if isinstance(root, exp.Or):
            branches = _flatten_or_branches(root)
            saw_nonempty_branch = False
            for branch in branches:
                branch_parts = _split_top_level_and(branch)
                non_date_parts = [
                    part
                    for part in branch_parts
                    if not any(
                        _date_col_from_expr(column) is not None
                        for column in part.find_all(exp.Column)
                    )
                ]
                if any(not _is_tautology_always_expr(part) for part in non_date_parts):
                    return False
                date_predicate = _date_only_predicate(branch)
                if date_predicate is None:
                    return False
                date_column, lower, upper = _extract_interval_from_predicate(date_predicate)
                if date_column is None or lower is None or upper is None or lower >= upper:
                    return False
                match = _period_predicate_matches_window(
                    date_predicate,
                    (lower, upper),
                    expected_date_column=expected_date_column,
                )
                if match is None:
                    return False
                if match:
                    saw_nonempty_branch = True
            return True if saw_nonempty_branch else None

        date_predicate = _date_only_predicate(root)
        if date_predicate is None:
            return False
        date_column, lower, upper = _extract_interval_from_predicate(date_predicate)
        if date_column is None or lower is None or upper is None or lower >= upper:
            return False
        return _period_predicate_matches_window(
            date_predicate,
            (lower, upper),
            expected_date_column=expected_date_column,
        )

    for raw_root in where_nodes:
        root = _expand_active_scope_predicate_root(raw_root, cte_info or {}, fallback_select)
        if root is None:
            return False
        date_clauses = [
            clause
            for clause in _split_top_level_and(root)
            if any(
                _date_col_from_expr(column) is not None
                for column in clause.find_all(exp.Column)
            )
        ]
        if not date_clauses:
            continue
        saw_date_predicate = True
        combined = date_clauses[0]
        for clause in date_clauses[1:]:
            combined = exp.And(this=combined, expression=clause)
        if _branch_scope_is_proven(combined) is not True:
            return False
    return True if saw_date_predicate else None


def _active_scope_predicate_status(
    where_nodes: Sequence[exp.Expression],
    parsed: exp.Expression,
    expected_filter_columns: set[str],
) -> Literal["proven_match", "unverifiable", "proven_contradiction"]:
    """Reject false active scopes and withhold proof for unrequested restrictive predicates."""
    cte_info = _collect_cte_info(parsed)

    def _declared_join_key_pair(
        select: exp.Select,
        expression: exp.Expression,
    ) -> frozenset[tuple[str, str]] | None:
        current = _unwrap_lossless_expr(expression)
        if not isinstance(current, exp.EQ):
            return None
        left = _unwrap_lossless_expr(
            _expand_cte_expr(current.left, select, cte_info)
        )
        right = _unwrap_lossless_expr(
            _expand_cte_expr(current.right, select, cte_info)
        )
        if not isinstance(left, exp.Column) or not isinstance(right, exp.Column):
            return None
        left_name = (left.name or "").casefold()
        right_name = (right.name or "").casefold()
        left_table = _tpch_table_for_col(left_name) or (left.table or "").casefold()
        right_table = _tpch_table_for_col(right_name) or (right.table or "").casefold()
        pair = frozenset(((left_table, left_name), (right_table, right_name)))
        return pair if pair in _TPCH_DECLARED_JOIN_KEY_PAIRS else None

    def _is_column_equality(expression: exp.Expression) -> bool:
        current = _unwrap_lossless_expr(expression)
        return bool(
            isinstance(current, exp.EQ)
            and isinstance(_unwrap_lossless_expr(current.left), exp.Column)
            and isinstance(_unwrap_lossless_expr(current.right), exp.Column)
        )

    join_keys_by_select: dict[int, set[frozenset[tuple[str, str]]]] = {}
    join_keys_by_join: dict[int, set[frozenset[tuple[str, str]]]] = {}
    for select in parsed.find_all(exp.Select):
        strict_select_join_keys: set[frozenset[tuple[str, str]]] = set()
        for join in select.args.get("joins") or []:
            join_keys: set[frozenset[tuple[str, str]]] = set()
            on_expr = join.args.get("on")
            for conjunct in _split_top_level_and(on_expr):
                pair = _declared_join_key_pair(select, conjunct)
                if pair is not None:
                    join_keys.add(pair)
            join_keys_by_join[id(join)] = join_keys
            if (join.side or "").upper() not in {"LEFT", "RIGHT", "FULL"}:
                strict_select_join_keys.update(join_keys)
        join_keys_by_select[id(select)] = strict_select_join_keys

    has_unmodeled_restriction = False
    for root in where_nodes:
        source_select = root.find_ancestor(exp.Select) or (
            parsed if isinstance(parsed, exp.Select) else None
        )
        expanded_root = _expand_active_scope_predicate_root(root, cte_info, source_select)
        for conjunct in _split_effective_conjuncts(expanded_root):
            current = _unwrap_expr(conjunct)
            if _is_tautology_always_expr(current):
                continue
            if isinstance(current, exp.Null) or _is_contradiction_always_expr(current):
                return "proven_contradiction"

            columns = list(conjunct.find_all(exp.Column))
            if not columns:
                has_unmodeled_restriction = True
                continue
            date_columns = [column for column in columns if _date_col_from_expr(column) is not None]
            non_date_columns = [column for column in columns if _date_col_from_expr(column) is None]
            if date_columns:
                if non_date_columns:
                    has_unmodeled_restriction = True
                continue

            join_pair = (
                _declared_join_key_pair(source_select, conjunct)
                if source_select is not None
                else None
            )
            if join_pair is not None and join_pair in join_keys_by_select.get(
                id(source_select), set()
            ):
                continue
            if _is_column_equality(conjunct):
                column_names = {(column.name or "").casefold() for column in columns}
                if len(column_names) == 1:
                    column_name = next(iter(column_names))
                    if column_name in expected_filter_columns and (
                        _classify_col_filter_conjunct(conjunct, column_name).kind
                        == "tautology_nonnull"
                    ):
                        continue
                has_unmodeled_restriction = True
                continue

            column_names = {(column.name or "").casefold() for column in columns}
            if column_names and column_names <= expected_filter_columns:
                continue
            has_unmodeled_restriction = True

    for select in parsed.find_all(exp.Select):
        for join in select.args.get("joins") or []:
            declared_join_keys = join_keys_by_join.get(id(join), set())
            on_expr = join.args.get("on")
            for conjunct in _split_top_level_and(on_expr):
                if not _is_column_equality(conjunct):
                    continue
                pair = _declared_join_key_pair(select, conjunct)
                if pair is not None and pair in declared_join_keys:
                    continue
                columns = list(conjunct.find_all(exp.Column))
                has_unmodeled_restriction = True

    return "unverifiable" if has_unmodeled_restriction else "proven_match"


def _period_predicate_matches_window(
    predicate: exp.Expression,
    window: tuple[date, date],
    *,
    expected_date_column: str | None,
) -> bool | None:
    """Return whether a simple date predicate covers, excludes, or only overlaps a period."""
    scan_root = predicate
    if isinstance(predicate, exp.If):
        scan_root = predicate.this
    elif isinstance(predicate, exp.Filter):
        scan_root = predicate.args.get("expression")
    if isinstance(scan_root, exp.Where):
        scan_root = scan_root.this
    if scan_root is None:
        return None
    if _is_tautology_always_expr(scan_root):
        return True
    date_columns = {_date_col_from_expr(column) for column in scan_root.find_all(exp.Column)}
    if (
        expected_date_column is None
        or date_columns != {expected_date_column}
    ):
        return None

    clauses = _split_top_level_and(scan_root)

    def _date_expr_column(node: exp.Expression | None) -> str | None:
        unwrapped = _unwrap_lossless_expr(node)
        if isinstance(unwrapped, exp.Extract):
            return _date_col_from_expr(unwrapped.expression)
        if isinstance(unwrapped, (exp.DateTrunc, exp.TimestampTrunc)):
            date_expr = unwrapped.this if unwrapped.this is not None else unwrapped.expression
            return _date_col_from_expr(date_expr)
        return _date_col_from_expr(unwrapped)

    def _true_clause_proves_nonnull_date(clause: exp.Expression) -> bool:
        if isinstance(clause, exp.Between):
            return _date_expr_column(clause.this) == expected_date_column
        if isinstance(clause, exp.Not) and isinstance(_unwrap_expr(clause.this), exp.Is):
            is_expr = _unwrap_expr(clause.this)
            assert isinstance(is_expr, exp.Is)
            return (
                isinstance(_unwrap_expr(is_expr.expression), exp.Null)
                and _date_expr_column(is_expr.this) == expected_date_column
            )
        if isinstance(clause, (exp.Or, exp.Not, exp.Subquery, exp.Exists)):
            return False
        if isinstance(clause, exp.In):
            return _date_expr_column(clause.this) == expected_date_column
        if isinstance(clause, (exp.EQ, exp.NEQ, exp.GT, exp.GTE, exp.LT, exp.LTE)):
            return any(
                _date_expr_column(side) == expected_date_column
                for side in (clause.left, clause.right)
            )
        return False

    nonnull_guard = any(_true_clause_proves_nonnull_date(c) for c in clauses)
    unknown_clause = False
    for raw_clause in clauses:
        clause = _unwrap_expr(raw_clause)
        if clause is None or _is_tautology_always_expr(clause):
            continue
        clause_eval = _classify_col_filter_conjunct(clause, expected_date_column)
        if clause_eval.kind == "always_empty" or clause_eval.kind == "is_null_only":
            return False
        if clause_eval.kind == "tautology_nonnull":
            if nonnull_guard:
                continue
            return None
        if isinstance(clause, (exp.Or, exp.Not)):
            return None
        if (
            isinstance(clause, exp.Is)
            and isinstance(_unwrap_expr(clause.expression), exp.Null)
            and _date_expr_column(clause.this) == expected_date_column
        ):
            return False
        matches = _period_date_clause_matches_window(clause, window, expected_date_column)
        if matches is False:
            return False
        unknown_clause = unknown_clause or matches is None
    return None if unknown_clause else True


def _period_interval_matches_window(
    interval: tuple[date, date],
    window: tuple[date, date],
) -> bool | None:
    overlap_start = max(interval[0], window[0])
    overlap_end = min(interval[1], window[1])
    if overlap_start >= overlap_end:
        return False
    if overlap_start == window[0] and overlap_end == window[1]:
        return True
    return None


def _period_extract_matches_window(
    part: str,
    value: int,
    window: tuple[date, date],
) -> bool | None:
    start, end = window
    if part == "year":
        if not 1 <= value <= 9998:
            return False
        return _period_interval_matches_window((date(value, 1, 1), date(value + 1, 1, 1)), window)
    if part == "quarter":
        if not 1 <= value <= 4:
            return False
        start_month, month_count = (value - 1) * 3 + 1, 3
    elif part == "month":
        if not 1 <= value <= 12:
            return False
        start_month, month_count = value, 1
    else:
        return None

    covered_days = 0
    for year in range(start.year, end.year + 1):
        try:
            unit_start = date(year, start_month, 1)
            unit_end = _add_month(unit_start, month_count)
        except ValueError:
            return None
        overlap_start = max(start, unit_start)
        overlap_end = min(end, unit_end)
        if overlap_start < overlap_end:
            covered_days += (overlap_end - overlap_start).days
    if covered_days == 0:
        return False
    if covered_days == (end - start).days:
        return True
    return None


def _period_date_clause_matches_window(
    clause: exp.Expression,
    window: tuple[date, date],
    expected_date_column: str,
) -> bool | None:
    """Evaluate one supported date conjunct against the whole requested window."""
    if isinstance(clause, exp.Not) and isinstance(_unwrap_expr(clause.this), exp.Is):
        is_expr = _unwrap_expr(clause.this)
        assert isinstance(is_expr, exp.Is)
        if (
            isinstance(_unwrap_expr(is_expr.expression), exp.Null)
            and _date_col_from_expr(is_expr.this) == expected_date_column
        ):
            return True
    if isinstance(clause, exp.EQ):
        for date_side, literal_side in ((clause.left, clause.right), (clause.right, clause.left)):
            if isinstance(date_side, exp.Extract):
                part = (date_side.name or "").casefold()
                number = _extract_numeric_literal(literal_side)
                if (
                    part not in {"year", "quarter", "month"}
                    or _date_col_from_expr(date_side.expression) != expected_date_column
                    or number is None
                ):
                    continue
                if number != number.to_integral_value():
                    return False
                return _period_extract_matches_window(part, int(number), window)

            trunc = _unwrap_lossless_expr(date_side)
            if isinstance(trunc, (exp.DateTrunc, exp.TimestampTrunc)):
                date_expr = trunc.this if trunc.this is not None else trunc.expression
                literal_date = _extract_date_literal(literal_side)
                if _date_col_from_expr(date_expr) != expected_date_column or literal_date is None:
                    continue
                unit_raw = trunc.args.get("unit")
                unit = (
                    unit_raw.name
                    if isinstance(unit_raw, exp.Var)
                    else str(unit_raw.this) if isinstance(unit_raw, exp.Literal) else str(unit_raw or "")
                ).strip().casefold()
                if unit == "year":
                    if (literal_date.month, literal_date.day) != (1, 1) or literal_date.year >= 9999:
                        return False
                    interval = (literal_date, date(literal_date.year + 1, 1, 1))
                elif unit == "quarter":
                    if literal_date.month not in {1, 4, 7, 10} or literal_date.day != 1:
                        return False
                    interval = (literal_date, _add_month(literal_date, 3))
                elif unit == "month":
                    if literal_date.day != 1:
                        return False
                    interval = (literal_date, _add_month(literal_date, 1))
                else:
                    return None
                return _period_interval_matches_window(interval, window)

    if isinstance(clause, exp.Between):
        if _date_col_from_expr(clause.this) != expected_date_column:
            return None
    elif isinstance(clause, (exp.EQ, exp.GTE, exp.GT, exp.LTE, exp.LT)):
        if not any(
            _date_col_from_expr(date_side) == expected_date_column
            and _extract_date_literal(literal_side) is not None
            for date_side, literal_side in ((clause.left, clause.right), (clause.right, clause.left))
        ):
            return None
    else:
        return None

    date_column, lower, upper = _extract_interval_from_predicate(clause)
    if date_column != expected_date_column or (lower is None and upper is None):
        return None
    return _period_interval_matches_window(
        (lower or date.min, upper or date.max),
        window,
    )

def _collect_all_where_nodes_raw(parsed: exp.Expression) -> list[exp.Expression]:
    """Collect every WHERE predicate root in `parsed` for join-key sanity verification."""
    roots: list[exp.Expression] = []
    for sel in parsed.find_all(exp.Select):
        w = sel.args.get("where")
        if w is not None and w.this is not None:
            roots.append(w.this)
    return roots


def _collect_join_safety_violations(
    parsed: exp.Expression,
    active_where_nodes: Sequence[exp.Expression] = (),
) -> list[tuple[str, str, str]]:
    """Detect unbounded joins (`CROSS`, `ON TRUE`/`1=1`, keyless `ON`) and mismatched TPC-H FK=PK join keys."""
    violations: list[tuple[str, str, str]] = []
    seen_msgs: set[str] = set()

    def _rec(code: str, msg: str, hint: str) -> None:
        if msg not in seen_msgs:
            seen_msgs.add(msg)
            violations.append((code, msg, hint))

    for sel in parsed.find_all(exp.Select):
        for jnode in sel.args.get("joins") or []:
            if (jnode.kind or "").upper() == "CROSS" or (
                not jnode.args.get("on") and not jnode.args.get("using")
            ):
                _rec(
                    "UNBOUNDED_CROSS_JOIN",
                    "Phát hiện CROSS JOIN không có điều kiện nối khóa.",
                    "Thay CROSS JOIN bằng JOIN kèm điều kiện khóa ngoại chính xác.",
                )
                continue
            on_expr = jnode.args.get("on")
            if on_expr is not None:
                if _is_tautology_always_expr(on_expr):
                    _rec(
                        "UNBOUNDED_CROSS_JOIN",
                        "Điều kiện JOIN là hằng đúng (`ON TRUE` / `ON 1=1`), gây nhân chéo dòng.",
                        "Thay điều kiện JOIN bằng biểu thức nối khóa ngoại/khóa chính chính xác.",
                    )
                    continue
                eq_nodes = _find_unnegated_conjunctive(on_expr, exp.EQ)
                has_col_eq = False
                for eq_n in eq_nodes:
                    ul = _unwrap_lossless_expr(eq_n.left)
                    ur = _unwrap_lossless_expr(eq_n.right)
                    if isinstance(ul, exp.Column) and isinstance(ur, exp.Column):
                        has_col_eq = True
                        bad_pair = _invalid_tpch_eq_pair_reason(ul.name or "", ur.name or "")
                        if bad_pair is not None:
                            _rec(
                                "INVALID_JOIN_KEY",
                                f"Điều kiện JOIN {bad_pair} nối sai cặp khóa ngoại/khóa chính TPC-H.",
                                "Sửa điều kiện JOIN dùng đúng cặp khóa ngoại/khóa chính TPC-H (ví dụ `o_orderkey = l_orderkey`, `o_custkey = c_custkey`).",
                            )
                if not has_col_eq:
                    _rec(
                        "UNBOUNDED_CROSS_JOIN",
                        "Mệnh đề JOIN không có điều kiện nối bằng (`=`) giữa hai cột khóa bảng.",
                        "Bổ sung điều kiện nối khóa ngoại/khóa chính dạng `lhs.key = rhs.key` trong `ON`.",
                    )

    for wroot in active_where_nodes:
        for clause in _split_top_level_and(wroot):
            cu = _unwrap_expr(clause)
            if isinstance(cu, exp.Not):
                continue
            for eq_n in _find_unnegated_conjunctive(cu, exp.EQ):
                ul = _unwrap_lossless_expr(eq_n.left)
                ur = _unwrap_lossless_expr(eq_n.right)
                if isinstance(ul, exp.Column) and isinstance(ur, exp.Column):
                    bad_pair = _invalid_tpch_eq_pair_reason(ul.name or "", ur.name or "")
                    if bad_pair is not None:
                        _rec(
                            "INVALID_JOIN_KEY",
                            f"Điều kiện nối {bad_pair} sai cặp khóa ngoại/khóa chính TPC-H.",
                            "Sửa điều kiện nối dùng đúng cặp khóa ngoại/khóa chính TPC-H.",
                        )
    return violations


_TPCH_PRIMARY_KEYS: dict[str, tuple[str, ...]] = {
    "region": ("r_regionkey",), "nation": ("n_nationkey",),
    "customer": ("c_custkey",), "supplier": ("s_suppkey",),
    "part": ("p_partkey",), "orders": ("o_orderkey",),
    "partsupp": ("ps_partkey", "ps_suppkey"),
    "lineitem": ("l_orderkey", "l_linenumber"),
}


def _simple_physical_source(
    source: exp.Expression, ctes: Mapping[str, _CteMeta], root: exp.Expression
) -> tuple[str, dict[str, str]] | None:
    """Map a row-preserving projection to its source columns for grain checks."""
    if isinstance(source, exp.Table):
        meta = ctes.get(source.name.lower())
        if meta and meta.is_values and source.name.lower() in _TPCH_PRIMARY_KEYS:
            table = source.name.lower()
            cte = next((c for c in root.find_all(exp.CTE) if c.alias_or_name.lower() == table), None)
            values = cte.this.find(exp.Values) if cte else None
            columns = meta.values_cols
            if not values or not set(_TPCH_PRIMARY_KEYS[table]) <= set(columns):
                return None
            positions = [columns.index(key) for key in _TPCH_PRIMARY_KEYS[table]]
            seen: set[tuple[int, ...]] = set()
            for row in values.expressions:
                cells = list(row.expressions)
                if len(cells) != len(columns) or any(
                    not isinstance(cells[i], exp.Literal) or not cells[i].is_int for i in positions
                ):
                    return None
                key = tuple(int(cells[i].this) for i in positions)
                if key in seen:
                    return None
                seen.add(key)
            if not seen or not set(columns) <= set(TPCH_TABLE_COLUMNS[table]):
                return None
            return table, {col: col for col in columns}
        if meta is None or meta.select_node is None or meta.is_values:
            return None
        query, projections = meta.select_node, meta.col_map
    elif isinstance(source, exp.Subquery) and isinstance(source.this, exp.Select):
        if source.args.get("alias") and source.args["alias"].columns:
            return None
        query = source.this
        projections = {
            p.alias_or_name.lower(): p.this if isinstance(p, exp.Alias) else p
            for p in query.expressions if p.alias_or_name
        }
    else:
        return None
    if any(query.args.get(key) for key in (
        "group", "distinct", "joins", "laterals", "qualify", "sample", "limit", "offset"
    )):
        return None
    frm = query.args.get("from_")
    if (frm is None or not isinstance(frm.this, exp.Table) or frm.this.db or frm.this.catalog
            or frm.this.name.lower() not in TPCH_TABLE_COLUMNS or frm.this.name.lower() in ctes):
        return None
    table = frm.this.name.lower()
    alias = frm.this.alias_or_name.lower()
    if len(query.expressions) == 1 and isinstance(query.expressions[0], exp.Star):
        if len(projections) != 1 or "*" not in projections:
            return None
        return table, {col: col for col in TPCH_TABLE_COLUMNS[table]}
    if len(projections) != len(query.expressions):
        return None
    mapping: dict[str, str] = {}
    for name, value in projections.items():
        if (not isinstance(value, exp.Column) or (value.table and value.table.lower() != alias)
                or value.name.lower() not in TPCH_TABLE_COLUMNS[table]):
            return None
        mapping[name] = value.name.lower()
    return (table, mapping) if mapping else None


def _flatten_simple_join_sources(
    select: exp.Select, ctes: Mapping[str, _CteMeta]
) -> exp.Select | None:
    sources = [select.args.get("from_"), *(select.args.get("joins") or [])]
    mappings: dict[str, tuple[str, dict[str, str]]] = {}
    changed = False
    for source in sources:
        if source is None or source.this is None:
            return None
        node = source.this
        alias = node.alias_or_name.lower()
        if not alias or alias in mappings:
            return None
        if (isinstance(node, exp.Table) and not node.db and not node.catalog
                and node.name.lower() in TPCH_TABLE_COLUMNS and node.name.lower() not in ctes):
            table = node.name.lower()
            mappings[alias] = table, {col: col for col in TPCH_TABLE_COLUMNS[table]}
        else:
            resolved = _simple_physical_source(node, ctes, select.root())
            if resolved is None:
                return None
            mappings[alias] = resolved
            changed = True
    if not changed:
        return None
    flattened = select.copy()
    flattened.set("with_", None)
    for column in flattened.find_all(exp.Column):
        if column.find_ancestor(exp.Select) is not flattened:
            continue
        name = column.name.lower()
        alias = column.table.lower()
        if not alias:
            candidates = [key for key, (_, cols) in mappings.items() if name in cols]
            alias = candidates[0] if len(candidates) == 1 else ""
        if alias in mappings and name in mappings[alias][1]:
            column.set("this", exp.to_identifier(mappings[alias][1][name]))
            column.set("table", exp.to_identifier(alias))
    for source in [flattened.args.get("from_"), *(flattened.args.get("joins") or [])]:
        if source is not None:
            alias = source.this.alias_or_name.lower()
            source.set("this", exp.to_table(mappings[alias][0]).as_(alias))
    return flattened


def _derived_relation(
    source: exp.Expression, ctes: Mapping[str, _CteMeta]
) -> tuple[exp.Select, dict[str, exp.Expression]] | None:
    if isinstance(source, exp.Table):
        meta = ctes.get(source.name.lower())
        if meta is None or meta.select_node is None or meta.has_grouping_sets:
            return None
        query = meta.select_node
        projections = meta.col_map
    elif isinstance(source, exp.Subquery) and isinstance(source.this, exp.Select):
        if source.args.get("alias") and source.args["alias"].columns:
            return None
        query = source.this
        projections = {
            p.alias_or_name.lower(): p.this if isinstance(p, exp.Alias) else p
            for p in query.expressions if p.alias_or_name and not isinstance(p, exp.Star)
        }
    else:
        return None
    if not projections or len(projections) != len(query.expressions):
        return None
    return query, projections


def _unique_derived_join_keys(
    source: exp.Expression, ctes: Mapping[str, _CteMeta]
) -> set[str] | None:
    """Return a proven unique output key for a grouped or distinct relation."""
    relation = _derived_relation(source, ctes)
    if relation is None:
        return None
    query, projections = relation
    group = query.args.get("group")
    if group is not None:
        if any(group.args.get(key) for key in ("rollup", "cube", "grouping_sets", "all")):
            return None
        keys = list(group.expressions)
        if not keys or any(not isinstance(key, exp.Column) for key in keys):
            return None
        # Only ordinary scalar aggregates and grouping columns preserve this key.
        if any(value not in keys and not isinstance(value, exp.AggFunc) for value in projections.values()):
            return None
        outputs = {key: name for name, value in projections.items() for key in keys if value == key}
        if len(outputs) != len(keys):
            return None
        return {outputs[key] for key in keys}
    distinct = query.args.get("distinct")
    if distinct is not None and not distinct.args.get("on"):
        return set(projections)
    return None


def _derived_join_covers_source(
    join: exp.Join, ctes: Mapping[str, _CteMeta], prior_tables: Mapping[str, str]
) -> bool:
    """Prove an inner join cannot remove rows from a physical source."""
    relation = _derived_relation(join.this, ctes)
    if relation is None:
        return False
    query, projections = relation
    if any(query.args.get(key) for key in (
        "where", "having", "limit", "offset", "qualify", "joins", "laterals", "sample"
    )):
        return False
    source = query.args.get("from_")
    if (
        source is None or not isinstance(source.this, exp.Table)
        or source.this.db or source.this.catalog
        or source.this.name.lower() not in TPCH_TABLE_COLUMNS
        or source.this.name.lower() in ctes
    ):
        return False
    table = source.this.name.lower()
    inner_alias = source.this.alias_or_name.lower()
    joined_alias = join.this.alias_or_name.lower()
    on = join.args.get("on")
    if on is None:
        return False
    pairs: set[tuple[str, str]] = set()
    prior_aliases: set[str] = set()
    for predicate in _split_top_level_and(on):
        predicate = _unwrap_expr(predicate)
        if not isinstance(predicate, exp.EQ):
            return False
        left, right = predicate.left, predicate.right
        if not isinstance(left, exp.Column) or not isinstance(right, exp.Column):
            return False
        if right.table.lower() == joined_alias:
            left, right = right, left
        origin = projections.get(left.name.lower())
        if (
            left.table.lower() != joined_alias or not isinstance(origin, exp.Column)
            or (origin.table and origin.table.lower() != inner_alias)
            or origin.name.lower() not in TPCH_TABLE_COLUMNS[table]
            or right.table.lower() not in prior_tables
        ):
            return False
        prior_aliases.add(right.table.lower())
        pairs.add((right.name.lower(), origin.name.lower()))
    if len(prior_aliases) != 1:
        return False
    prior_table = prior_tables[next(iter(prior_aliases))]
    if prior_table == table and all(left == right for left, right in pairs):
        return True
    return any(
        rel.from_table == prior_table and rel.to_table == table
        and rel.cardinality in {"many_to_one", "one_to_one"}
        and pairs == set(rel.join_keys)
        for rel in TPCH_JOIN_RELATIONSHIPS
    )


def _has_measure_fanout(select: exp.Select, measure_table: str) -> bool:
    """Check direct table joins preserve the measure's declared row grain.

    A valid FK equality alone does not establish cardinality. In particular,
    joining back from orders to another lineitem alias multiplies each line.
    Derived relations must establish uniqueness on the actual join columns.
    """
    sources = [select.args.get("from_"), *(select.args.get("joins") or [])]
    if len(sources) < 2:
        return False
    ctes = _collect_cte_info(select.root())

    def physical(source: exp.Expression | None) -> bool:
        return bool(
            source is not None and isinstance(source.this, exp.Table)
            and not source.this.db and not source.this.catalog
            and source.this.name.lower() in TPCH_TABLE_COLUMNS
            and source.this.name.lower() not in ctes
        )

    if not all(physical(source) for source in sources):
        cte_names = [(cte.alias_or_name or "").lower() for cte in select.root().find_all(exp.CTE)]
        if len(cte_names) != len(set(cte_names)):
            return True
        flattened = _flatten_simple_join_sources(select, ctes)
        if flattened is not None:
            return _has_measure_fanout(flattened, measure_table)
        # Prove each joined derived relation is unique on the equality keys.
        # Derived measures joined to other sources need a separate grain proof.
        if not physical(sources[0]):
            return True
        prior = {sources[0].this.alias_or_name.lower()}
        prior_tables = {sources[0].this.alias_or_name.lower(): sources[0].this.name.lower()}
        derived_aliases: set[str] = set()
        derived_columns: set[str] = set()
        physical_joins: list[exp.Join] = []
        for join in select.args.get("joins") or []:
            alias = join.this.alias_or_name.lower()
            if (not alias or alias in prior or (join.side or "").upper() in {"RIGHT", "FULL"}
                    or (join.kind or "").upper() not in {"", "INNER", "OUTER"}):
                return True
            if physical(join):
                if any(col.table.lower() in derived_aliases for col in join.find_all(exp.Column)):
                    return True
                physical_joins.append(join)
                prior_tables[alias] = join.this.name.lower()
            else:
                keys = _unique_derived_join_keys(join.this, ctes)
                on = join.args.get("on")
                joined_keys: set[str] = set()
                if keys is None or on is None:
                    return True
                if (join.side or "").upper() != "LEFT" and not _derived_join_covers_source(
                    join, ctes, prior_tables
                ):
                    return True
                for predicate in _split_top_level_and(on):
                    predicate = _unwrap_expr(predicate)
                    if not isinstance(predicate, exp.EQ):
                        continue
                    left, right = predicate.left, predicate.right
                    if not isinstance(left, exp.Column) or not isinstance(right, exp.Column):
                        continue
                    if left.table.lower() == alias and right.table.lower() in prior:
                        joined_keys.add(left.name.lower())
                    if right.table.lower() == alias and left.table.lower() in prior:
                        joined_keys.add(right.name.lower())
                if not keys <= joined_keys:
                    return True
                derived_aliases.add(alias)
                relation = _derived_relation(join.this, ctes)
                if relation:
                    derived_columns.update(relation[1])
            prior.add(alias)
        if any(
            not col.table or col.table.lower() in derived_aliases
            for projection in select.expressions for col in projection.find_all(exp.Column)
            if col.find_ancestor(exp.Select) is select
        ):
            return True
        for clause in ("where", "having", "qualify"):
            node = select.args.get(clause)
            if node and any(
                col.table.lower() in derived_aliases
                or (not col.table and col.name.lower() in derived_columns)
                for col in node.find_all(exp.Column) if col.find_ancestor(exp.Select) is select
            ):
                return True
        physical_select = select.copy()
        physical_select.set("joins", [join.copy() for join in physical_joins])
        return _has_measure_fanout(physical_select, measure_table)
    tables = {
        source.this.alias_or_name.lower(): source.this.name.lower()
        for source in sources if source is not None
    }
    if len(tables) != len(sources):
        return True

    def resolve(column: exp.Expression | None) -> tuple[str, str] | None:
        column = _unwrap_lossless_expr(column)
        if not isinstance(column, exp.Column):
            return None
        name = column.name.lower()
        if column.table:
            alias = column.table.lower()
            return (alias, name) if alias in tables and name in TPCH_TABLE_COLUMNS[tables[alias]] else None
        candidates = [alias for alias, table in tables.items() if name in TPCH_TABLE_COLUMNS[table]]
        return (candidates[0], name) if len(candidates) == 1 else None

    # Include projected rows in a CTE. An outer SUM can otherwise hide
    # multiplication that happened before the aggregate.
    base_aliases: set[str] = set()
    for projection in select.expressions:
        for column in projection.find_all(exp.Column):
            if column.find_ancestor(exp.Select) is not select:
                continue
            resolved = resolve(column)
            if resolved and tables[resolved[0]] == measure_table:
                base_aliases.add(resolved[0])
        if isinstance(projection, exp.Star):
            base_aliases.update(alias for alias, table in tables.items() if table == measure_table)
        for aggregate in projection.find_all(exp.AggFunc):
            if aggregate.find_ancestor(exp.Select) is not select:
                continue
            for column in aggregate.find_all(exp.Column):
                resolved = resolve(column)
                if resolved and tables[resolved[0]] == measure_table:
                    base_aliases.add(resolved[0])
            if isinstance(aggregate, exp.Count) and isinstance(aggregate.this, exp.Star):
                base_aliases.update(alias for alias, table in tables.items() if table == measure_table)
    if not base_aliases:
        return False

    equalities: set[frozenset[tuple[str, str]]] = set()
    prior_aliases = {sources[0].this.alias_or_name.lower()}
    for join in select.args.get("joins") or []:
        # A left join preserves the measure when it is already on the
        # preserved side. Right/full joins can introduce rows without it.
        side = (join.side or "").upper()
        if side in {"RIGHT", "FULL"} or (side == "LEFT" and not base_aliases <= prior_aliases):
            return True
        on = join.args.get("on")
        if on is not None:
            for predicate in _split_top_level_and(on):
                predicate = _unwrap_expr(predicate)
                if isinstance(predicate, exp.EQ):
                    left, right = resolve(predicate.left), resolve(predicate.right)
                    if left and right and left[0] != right[0]:
                        equalities.add(frozenset((left, right)))
        if isinstance(join.this, exp.Table):
            prior_aliases.add(join.this.alias_or_name.lower())

    edges: dict[str, set[str]] = {alias: set() for alias in tables}
    for left_alias, left_table in tables.items():
        for right_alias, right_table in tables.items():
            if left_alias == right_alias:
                continue
            for relation in TPCH_JOIN_RELATIONSHIPS:
                if relation.from_table != left_table or relation.to_table != right_table:
                    continue
                if all(
                    frozenset(((left_alias, left_key), (right_alias, right_key))) in equalities
                    for left_key, right_key in relation.join_keys
                ):
                    if relation.cardinality in {"many_to_one", "one_to_one"}:
                        edges[left_alias].add(right_alias)
                    if relation.cardinality in {"one_to_many", "one_to_one"}:
                        edges[right_alias].add(left_alias)
    for base in base_aliases:
        reached = {base}
        pending = [base]
        while pending:
            for target in edges[pending.pop()] - reached:
                reached.add(target)
                pending.append(target)
        if reached != set(tables):
            return True
    return False
