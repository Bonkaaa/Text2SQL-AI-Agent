"""SQL expression normalization, safe casts, and source/CTE binding helpers."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Literal

import sqlglot
from sqlglot import exp

from src.models.analysis import AnalysisContext
from src.utils.schema_context import (
    TPCH_DATE_ROLES,
    TPCH_JOIN_RELATIONSHIPS,
    TPCH_TABLE_SCHEMAS,
)

from .common import _scale_of_decimal

logger = logging.getLogger(__name__)

_DATE_COLUMN_TO_ROLE: dict[str, str] = {
    spec.column.lower(): role_id for role_id, spec in TPCH_DATE_ROLES.items()
}


_TPCH_DECLARED_JOIN_KEY_PAIRS: frozenset[frozenset[tuple[str, str]]] = frozenset(
    frozenset(
        (
            (relationship.from_table.casefold(), from_column.casefold()),
            (relationship.to_table.casefold(), to_column.casefold()),
        )
    )
    for relationship in TPCH_JOIN_RELATIONSHIPS
    for from_column, to_column in relationship.join_keys
)


_DOUBLE_ABS_TOL = Decimal("1e-8")


_DOUBLE_REL_TOL = Decimal("1e-9")


def _build_tpch_col_type_specs() -> dict[str, tuple[str, int | None, int]]:
    """Parse canonical column types from `TPCH_TABLE_SCHEMAS` for metadata-backed cast safety."""
    specs: dict[str, tuple[str, int | None, int]] = {}
    for ddl in TPCH_TABLE_SCHEMAS.values():
        try:
            parsed_ddl = sqlglot.parse_one(ddl, read="duckdb")
        except sqlglot.errors.ParseError as exc:
            logger.debug("Skipping DDL parse in _build_tpch_col_type_specs: %s", exc)
            continue
        for coldef in parsed_ddl.find_all(exp.ColumnDef):
            cname = (coldef.name or "").lower()
            kind = coldef.kind
            if not cname or kind is None:
                continue
            dt_sql = kind.sql(dialect="duckdb").upper()
            if "DATE" == dt_sql:
                specs[cname] = ("date", 0, 0)
            elif "INT" in dt_sql:
                specs[cname] = ("int", 10, 0)
            elif any(tok in dt_sql for tok in ("DECIMAL", "NUMERIC", "DEC")):
                params = kind.expressions or []
                try:
                    p = int(str(params[0].this)) if len(params) >= 1 else 18
                    s = int(str(params[1].this)) if len(params) >= 2 else 0
                except (ValueError, AttributeError):
                    continue
                if p >= s >= 0:
                    specs[cname] = ("decimal", p - s, s)
            elif any(tok in dt_sql for tok in ("TEXT", "VARCHAR", "CHAR", "STRING")):
                m_len = re.search(rf"\b{re.escape(cname)}\s+(?:VAR)?CHAR\s*\(\s*(\d+)\s*\)", ddl, flags=re.IGNORECASE)
                vlen = int(m_len.group(1)) if m_len else None
                specs[cname] = ("varchar", vlen, 0)
    return specs


_TPCH_COL_TYPE_SPECS: dict[str, tuple[str, int | None, int]] = _build_tpch_col_type_specs()


def _unwrap_expr(node: exp.Expression | None) -> exp.Expression | None:
    """Strip ONLY syntactic wrappers (`Paren`, `Alias`), never value/NULL-changing casts."""
    cur = node
    while cur is not None:
        if isinstance(cur, (exp.Paren, exp.Alias)):
            cur = cur.this
        else:
            break
    return cur


_EXACT_INT_CAST_BOUNDS: dict[str, tuple[int, Decimal, Decimal]] = {
    "TINYINT": (2, Decimal(-128), Decimal(127)),
    "UTINYINT": (2, Decimal(0), Decimal(255)),
    "INT1": (2, Decimal(-128), Decimal(127)),
    "SMALLINT": (4, Decimal(-32768), Decimal(32767)),
    "USMALLINT": (4, Decimal(0), Decimal(65535)),
    "INT2": (4, Decimal(-32768), Decimal(32767)),
    "INT": (10, Decimal(-2147483648), Decimal(2147483647)),
    "INTEGER": (10, Decimal(-2147483648), Decimal(2147483647)),
    "INT4": (10, Decimal(-2147483648), Decimal(2147483647)),
    "UINT": (10, Decimal(0), Decimal(4294967295)),
    "UINTEGER": (10, Decimal(0), Decimal(4294967295)),
    "BIGINT": (19, Decimal(-9223372036854775808), Decimal(9223372036854775807)),
    "INT8": (19, Decimal(-9223372036854775808), Decimal(9223372036854775807)),
    "UBIGINT": (20, Decimal(0), Decimal(18446744073709551615)),
    "HUGEINT": (38, -(Decimal(2) ** 127), Decimal(2) ** 127 - 1),
    "INT128": (38, -(Decimal(2) ** 127), Decimal(2) ** 127 - 1),
}


def _parse_target_numeric_bounds(
    to_type: exp.Expression | None,
) -> tuple[str, int, int, Decimal, Decimal] | None:
    """Return `(kind, int_digits, scale, min_val, max_val)` for exact SQL integer/decimal types."""
    if not isinstance(to_type, exp.DataType):
        return None
    tname = to_type.this.name.upper() if hasattr(to_type.this, "name") else str(to_type.this).upper()
    if tname in _EXACT_INT_CAST_BOUNDS:
        idig, lo, hi = _EXACT_INT_CAST_BOUNDS[tname]
        return ("int", idig, 0, lo, hi)
    if tname in {"DECIMAL", "NUMERIC", "DEC"}:
        params = to_type.expressions or []
        try:
            if len(params) >= 2:
                p, s = int(str(params[0].this)), int(str(params[1].this))
            elif len(params) == 1:
                p, s = int(str(params[0].this)), 0
            else:
                p, s = 18, 3
        except (ValueError, AttributeError):
            return None
        if p < 1 or s < 0 or s > p or p > 38:
            return None
        step = Decimal(1) if s == 0 else Decimal(10) ** (-s)
        hi = Decimal(10) ** (p - s) - step
        return ("decimal", p - s, s, -hi, hi)
    return None


def _infer_exact_decimal_domain(
    expr: exp.Expression | None,
) -> tuple[int, int, Decimal, Decimal] | None:
    """Infer `(max_int_digits, scale, min_val, max_val)` from TPC-H schema metadata and literals."""
    cur = _unwrap_expr(expr)
    if cur is None or isinstance(cur, exp.Null):
        return None
    if isinstance(cur, exp.Literal) and cur.is_number:
        try:
            v = Decimal(str(cur.this))
            if not v.is_finite():
                return None
            iv = int(abs(v))
            idig = len(str(iv)) if iv > 0 else 0
            return (idig, _scale_of_decimal(v), v, v)
        except InvalidOperation:
            return None
    if isinstance(cur, exp.Neg):
        inner = _infer_exact_decimal_domain(cur.this)
        if inner is None:
            return None
        return (inner[0], inner[1], -inner[3], -inner[2])
    if isinstance(cur, exp.Column):
        spec = _TPCH_COL_TYPE_SPECS.get((cur.name or "").lower())
        if spec is None:
            return None
        kind, idig_or_len, sc = spec
        if kind == "int":
            _, lo, hi = _EXACT_INT_CAST_BOUNDS["INT"]
            return (10, 0, lo, hi)
        if kind == "decimal" and idig_or_len is not None:
            step = Decimal(1) if sc == 0 else Decimal(10) ** (-sc)
            hi = Decimal(10) ** idig_or_len - step
            return (idig_or_len, sc, -hi, hi)
        return None
    if isinstance(cur, (exp.Add, exp.Sub)):
        dl = _infer_exact_decimal_domain(cur.left)
        dr = _infer_exact_decimal_domain(cur.right)
        if dl is None or dr is None:
            return None
        sc = max(dl[1], dr[1])
        lo = (dl[2] + dr[2]) if isinstance(cur, exp.Add) else (dl[2] - dr[3])
        hi = (dl[3] + dr[3]) if isinstance(cur, exp.Add) else (dl[3] - dr[2])
        iv = int(max(abs(lo), abs(hi)))
        idig = len(str(iv)) if iv > 0 else 0
        return (idig, sc, lo, hi) if idig + sc <= 38 else None
    if isinstance(cur, exp.Mul):
        dl = _infer_exact_decimal_domain(cur.left)
        dr = _infer_exact_decimal_domain(cur.right)
        if dl is None or dr is None:
            return None
        sc = dl[1] + dr[1]
        corners = [dl[2] * dr[2], dl[2] * dr[3], dl[3] * dr[2], dl[3] * dr[3]]
        lo, hi = min(corners), max(corners)
        iv = int(max(abs(lo), abs(hi)))
        idig = len(str(iv)) if iv > 0 else 0
        return (idig, sc, lo, hi) if idig + sc <= 38 else None
    if isinstance(cur, exp.Cast):
        return _infer_exact_decimal_domain(cur.this) if _is_lossless_total_cast(cur) else None
    return None


def _is_lossless_total_cast(cast_node: exp.Cast) -> bool:
    """Return True ONLY when `cast_node` (`CAST`/`TRY_CAST`) preserves value and NULLness across its entire input domain."""
    to_type = cast_node.to
    if not isinstance(to_type, exp.DataType):
        return False
    inner_u = _unwrap_lossless_expr(cast_node.this)
    if isinstance(inner_u, exp.Null):
        return True
    to_sql = to_type.sql(dialect="duckdb").upper()
    if to_sql == "DATE":
        if isinstance(inner_u, exp.Literal) and inner_u.is_string:
            raw = str(inner_u.this).strip()
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
                try:
                    date.fromisoformat(raw)
                    return True
                except ValueError:
                    return False
            return False
        if isinstance(inner_u, exp.Column):
            spec = _TPCH_COL_TYPE_SPECS.get((inner_u.name or "").lower())
            return bool(spec and spec[0] == "date")
        if isinstance(inner_u, exp.DateTrunc):
            col_expr = inner_u.this if inner_u.this is not None else inner_u.expression
            return _date_col_from_expr(col_expr) is not None
        return False
    tname = to_type.this.name.upper() if hasattr(to_type.this, "name") else str(to_type.this).upper()
    if tname in {"VARCHAR", "TEXT", "STRING", "CHAR"}:
        t_len: int | None = None
        if to_type.expressions:
            try:
                t_len = int(str(to_type.expressions[0].this))
            except (ValueError, AttributeError):
                return False
        if isinstance(inner_u, exp.Literal) and inner_u.is_string:
            return t_len is None or len(str(inner_u.this)) <= t_len
        if isinstance(inner_u, exp.Column):
            spec = _TPCH_COL_TYPE_SPECS.get((inner_u.name or "").lower())
            if spec and spec[0] == "varchar":
                return t_len is None or (spec[1] is not None and spec[1] <= t_len)
        return False
    t_bounds = _parse_target_numeric_bounds(to_type)
    if t_bounds is not None:
        _tk, _tidig, t_scale, t_lo, t_hi = t_bounds
        if isinstance(inner_u, exp.Literal) and inner_u.is_string:
            s_raw = str(inner_u.this).strip()
            if re.fullmatch(r"[-+]?\d+(?:\.\d+)?", s_raw):
                try:
                    v = Decimal(s_raw)
                    return _scale_of_decimal(v) <= t_scale and t_lo <= v <= t_hi
                except InvalidOperation:
                    return False
            return False
        dom = _infer_exact_decimal_domain(cast_node.this)
        if dom is None:
            return False
        return dom[1] <= t_scale and t_lo <= dom[2] and dom[3] <= t_hi
    return False


def _unwrap_lossless_expr(node: exp.Expression | None) -> exp.Expression | None:
    """Strip syntactic wrappers AND metadata-proven lossless/total casts (`Cast`/`TryCast`)."""
    cur = node
    while cur is not None:
        if isinstance(cur, (exp.Paren, exp.Alias)) or (
            isinstance(cur, exp.Cast) and _is_lossless_total_cast(cur)
        ):
            cur = cur.this
        else:
            break
    return cur


def _is_safe_rate_count_cast(cast_node: exp.Cast) -> bool:
    """Allow `CAST(COUNT(...) AS DOUBLE|BIGINT|DECIMAL(p>=10,s))` in rate numerators/denominators (never TRY_CAST)."""
    if isinstance(cast_node, exp.TryCast) or not isinstance(cast_node.to, exp.DataType):
        return False
    tname = cast_node.to.this.name.upper() if hasattr(cast_node.to.this, "name") else str(cast_node.to.this).upper()
    t_bounds = _parse_target_numeric_bounds(cast_node.to)
    safe_target = (
        tname in {"DOUBLE", "FLOAT", "REAL", "DOUBLE PRECISION"}
        or (t_bounds is not None and t_bounds[1] >= 10)
    )
    if not safe_target:
        return False
    inner = _unwrap_lossless_expr(cast_node.this)
    if isinstance(inner, exp.Nullif):
        inner = _unwrap_lossless_expr(inner.this)
    if isinstance(inner, exp.Filter) and isinstance(_unwrap_lossless_expr(inner.this), exp.Count):
        return True
    if isinstance(inner, exp.Count):
        return True
    if isinstance(inner, exp.Sum) and not inner.args.get("distinct"):
        s_arg = _unwrap_lossless_expr(inner.this)
        if isinstance(s_arg, (exp.Case, exp.If)):
            return True
    return False


def _is_safe_presentation_agg_cast(cast_node: exp.Cast) -> bool:
    """Allow widening `CAST(<aggregate_expr> AS DECIMAL(15+,2+))` on already-aggregated results (never TRY_CAST)."""
    if isinstance(cast_node, exp.TryCast) or not isinstance(cast_node.to, exp.DataType):
        return False
    t_bounds = _parse_target_numeric_bounds(cast_node.to)
    if t_bounds is None:
        return False
    inner = _unwrap_lossless_expr(cast_node.this)
    if inner is None:
        return False
    has_agg = any(isinstance(n, (exp.Sum, exp.Avg, exp.Count, exp.Round)) for n in inner.walk())
    if not has_agg:
        return False
    # Reject if any nested cast inside the aggregate payload is unsafe/lossy
    for sub_cast in inner.find_all(exp.Cast):
        if not (_is_lossless_total_cast(sub_cast) or _is_safe_rate_count_cast(sub_cast)):
            return False
    if t_bounds[0] == "decimal" and t_bounds[1] >= 15 and t_bounds[2] >= 2:
        return True
    return bool(t_bounds[0] == "int" and t_bounds[1] >= 10 and isinstance(inner, exp.Count))


def _extract_numeric_literal(node: exp.Expression | None) -> Decimal | None:
    cur = _unwrap_lossless_expr(node)
    if isinstance(cur, exp.Literal) and cur.is_number:
        try:
            return Decimal(str(cur.this))
        except InvalidOperation:
            return None
    if isinstance(cur, exp.Neg):
        inner_neg = _unwrap_lossless_expr(cur.this)
        if isinstance(inner_neg, exp.Literal) and inner_neg.is_number:
            try:
                return -Decimal(str(inner_neg.this))
            except InvalidOperation:
                return None
    return None


def _is_approx_equal_double(observed: Decimal, expected: Decimal) -> bool:
    diff = abs(observed - expected)
    tol = max(_DOUBLE_ABS_TOL, _DOUBLE_REL_TOL * abs(expected))
    return diff <= tol


def _build_cte_and_alias_maps(
    tree: exp.Expression,
) -> tuple[dict[str, exp.Expression], dict[str, str], dict[str, exp.Expression]]:
    cte_map: dict[str, exp.Expression] = {}
    for cte in tree.find_all(exp.CTE):
        alias_name = cte.alias_or_name
        if alias_name and cte.this is not None:
            cte_map[alias_name.lower()] = cte.this

    table_alias_map: dict[str, str] = {}
    for tbl in tree.find_all(exp.Table):
        tname = (tbl.name or "").lower()
        if not tname or tname in cte_map:
            continue
        table_alias_map[tname] = tname
        if tbl.alias:
            table_alias_map[tbl.alias.lower()] = tname

    select_alias_map: dict[str, exp.Expression] = {}
    outer_select = tree if isinstance(tree, exp.Select) else tree.find(exp.Select)
    if isinstance(outer_select, exp.Select):
        for proj in outer_select.expressions:
            alias = proj.alias_or_name
            if alias:
                select_alias_map[alias.lower()] = proj.this if isinstance(proj, exp.Alias) else proj
    return cte_map, table_alias_map, select_alias_map


_BASE_SYMBOL_ENV_1: dict[str, Decimal] = {
    "l_extendedprice": Decimal(101),
    "l_discount": Decimal("0.13"),
    "l_tax": Decimal("0.07"),
    "l_quantity": Decimal(17),
    "ps_availqty": Decimal(23),
    "ps_supplycost": Decimal("19.5"),
    "o_totalprice": Decimal(997),
    "l_orderkey": Decimal(1009),
    "o_orderkey": Decimal(1013),
}


_BASE_SYMBOL_ENV_2: dict[str, Decimal] = {
    "l_extendedprice": Decimal(211),
    "l_discount": Decimal("0.29"),
    "l_tax": Decimal("0.11"),
    "l_quantity": Decimal(31),
    "ps_availqty": Decimal(43),
    "ps_supplycost": Decimal("37.25"),
    "o_totalprice": Decimal(1993),
    "l_orderkey": Decimal(2003),
    "o_orderkey": Decimal(2011),
}




_TPCH_RELATION_NAMES: frozenset[str] = frozenset(
    {"orders", "lineitem", "customer", "supplier", "part", "partsupp", "nation", "region"}
)


_TPCH_PREFIX_TO_TABLE: tuple[tuple[str, str], ...] = (
    ("ps_", "partsupp"),
    ("o_", "orders"),
    ("l_", "lineitem"),
    ("c_", "customer"),
    ("s_", "supplier"),
    ("p_", "part"),
    ("n_", "nation"),
    ("r_", "region"),
)


_TPCH_COL_KEY_FAMILY: dict[str, str] = {
    "o_orderkey": "orderkey",
    "l_orderkey": "orderkey",
    "o_custkey": "custkey",
    "c_custkey": "custkey",
    "l_partkey": "partkey",
    "p_partkey": "partkey",
    "ps_partkey": "partkey",
    "l_suppkey": "suppkey",
    "s_suppkey": "suppkey",
    "ps_suppkey": "suppkey",
    "c_nationkey": "nationkey",
    "s_nationkey": "nationkey",
    "n_nationkey": "nationkey",
    "n_regionkey": "regionkey",
    "r_regionkey": "regionkey",
}


def _tpch_table_for_col(col_name: str) -> str | None:
    cl = col_name.lower()
    for pfx, tname in _TPCH_PREFIX_TO_TABLE:
        if cl.startswith(pfx):
            return tname
    return None


def _invalid_tpch_eq_pair_reason(col_left: str, col_right: str) -> str | None:
    """Return error reason if `col_left = col_right` compares mismatched TPC-H key columns across tables."""
    lc = col_left.lower()
    rc = col_right.lower()
    tl = _tpch_table_for_col(lc)
    tr = _tpch_table_for_col(rc)
    if tl is None or tr is None or tl == tr:
        return None
    is_key_involved = (
        lc in _TPCH_COL_KEY_FAMILY
        or rc in _TPCH_COL_KEY_FAMILY
        or lc.endswith("key")
        or rc.endswith("key")
        or "linenumber" in lc
        or "linenumber" in rc
    )
    if not is_key_involved:
        return None
    fam_l = _TPCH_COL_KEY_FAMILY.get(lc, lc)
    fam_r = _TPCH_COL_KEY_FAMILY.get(rc, rc)
    if fam_l != fam_r:
        return f"`{lc} = {rc}`"
    return None


@dataclass
class _CteMeta:
    name: str
    select_node: exp.Select | None
    col_map: dict[str, exp.Expression]
    has_having: bool = False
    is_distinct: bool = False
    group_cols: tuple[str, ...] = ()
    base_tables: tuple[str, ...] = ()
    is_values: bool = False
    values_cols: tuple[str, ...] = ()
    has_grouping_sets: bool = False
    has_limit: bool = False
    has_window_or_qualify: bool = False
    has_joins: bool = False
    has_group_by: bool = False


def _collect_cte_info(tree: exp.Expression) -> dict[str, _CteMeta]:
    """Build projection & structural metadata for all CTEs in top-level `WITH` clauses."""
    cte_info: dict[str, _CteMeta] = {}
    for cte in tree.find_all(exp.CTE):
        cname = (cte.alias_or_name or "").lower()
        if not cname or cte.this is None:
            continue
        header_cols: list[str] = []
        alias_obj = cte.args.get("alias")
        if alias_obj is not None and getattr(alias_obj, "columns", None):
            header_cols = [(c.name or "").lower() for c in alias_obj.columns]
        sel = cte.this if isinstance(cte.this, exp.Select) else None
        frm = sel.args.get("from_") if sel is not None else None
        is_star_values = bool(
            sel is not None
            and frm is not None
            and isinstance(frm.this, exp.Values)
            and not (sel.args.get("joins") or [])
            and len(sel.expressions) == 1
            and isinstance(sel.expressions[0], exp.Star)
        )
        if isinstance(cte.this, exp.Values) or is_star_values:
            cte_info[cname] = _CteMeta(
                name=cname,
                select_node=None,
                col_map={},
                is_values=True,
                values_cols=tuple(header_cols),
            )
            continue
        if sel is None or isinstance(cte.this, exp.Union):
            cte_info[cname] = _CteMeta(name=cname, select_node=None, col_map={})
            continue
        col_map: dict[str, exp.Expression] = {}
        for idx, proj in enumerate(sel.expressions):
            alias = (
                header_cols[idx]
                if idx < len(header_cols) and header_cols[idx]
                else (proj.alias_or_name or "").lower()
            )
            if alias:
                col_map[alias] = proj.this if isinstance(proj, exp.Alias) else proj
        grp = sel.args.get("group")
        gcols: list[str] = []
        has_grouping_sets = False
        if grp is not None:
            has_grouping_sets = bool(
                grp.args.get("rollup")
                or grp.args.get("cube")
                or grp.args.get("grouping_sets")
                or any(True for _ in grp.find_all((exp.Rollup, exp.Cube, exp.GroupingSets)))
                or any(
                    isinstance(ge, (exp.Rollup, exp.Cube, exp.GroupingSets))
                    for ge in (grp.expressions or [])
                )
            )
            for ge in grp.expressions or []:
                ug = _unwrap_lossless_expr(ge)
                if isinstance(ug, exp.Column):
                    gcols.append((ug.name or "").lower())
        btables: list[str] = []
        for tbl in sel.find_all(exp.Table):
            tname = (tbl.name or "").lower()
            if tname:
                btables.append(tname)
        cte_info[cname] = _CteMeta(
            name=cname,
            select_node=sel,
            col_map=col_map,
            has_having=sel.args.get("having") is not None,
            is_distinct=bool(sel.args.get("distinct")),
            group_cols=tuple(gcols),
            base_tables=tuple(btables),
            has_grouping_sets=has_grouping_sets,
            has_limit=sel.args.get("limit") is not None,
            has_window_or_qualify=bool(
                sel.args.get("qualify") is not None
                or any(True for _ in sel.find_all((exp.Window, exp.Qualify)))
            ),
            has_joins=bool(sel.args.get("joins")),
            has_group_by=bool(grp is not None and (grp.expressions or has_grouping_sets)),
        )
    return cte_info


def _source_alias_to_relation(
    sel: exp.Select,
) -> dict[str, tuple[str, exp.Select | None]]:
    """Map FROM/JOIN source alias/table names inside `sel` to relation names (or inline Subquery SELECT)."""
    out: dict[str, tuple[str, exp.Select | None]] = {}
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
            if tname:
                out[tname] = (tname, None)
                if src.alias:
                    out[src.alias.lower()] = (tname, None)
        elif isinstance(src, exp.Subquery):
            salias = (src.alias_or_name or "").lower()
            sub_sel = src.this if isinstance(src.this, exp.Select) else None
            if salias:
                out[salias] = ("__subquery__", sub_sel)
    return out


def _collect_reachable_ctes(
    outer_select: exp.Select | None,
    cte_info: Mapping[str, _CteMeta],
) -> list[str]:
    """Return CTE names reachable from `outer_select` via FROM/JOIN in traversal order."""
    if outer_select is None or not cte_info:
        return []
    reachable: list[str] = []
    visited: set[str] = set()
    stack: list[exp.Select] = [outer_select]
    while stack:
        cur = stack.pop()
        for rel_name, sub_sel in _source_alias_to_relation(cur).values():
            if rel_name in cte_info and rel_name not in visited:
                visited.add(rel_name)
                reachable.append(rel_name)
                meta = cte_info[rel_name]
                if meta.select_node is not None:
                    stack.append(meta.select_node)
            elif sub_sel is not None:
                stack.append(sub_sel)
    return reachable


def _subquery_col_map(sub_sel: exp.Select) -> dict[str, exp.Expression]:
    out: dict[str, exp.Expression] = {}
    for proj in sub_sel.expressions:
        alias = (proj.alias_or_name or "").lower()
        if alias:
            out[alias] = proj.this if isinstance(proj, exp.Alias) else proj
    return out


def _resolve_col_from_select(
    cname: str,
    talias: str,
    cur_select: exp.Select | None,
    cte_info: Mapping[str, _CteMeta],
    depth: int = 0,
) -> tuple[exp.Select | None, exp.Expression | None, bool]:
    """Resolve column `(cname, talias)` across CTEs/subqueries/SELECT * -> `(target_sel, target_expr, is_base_col)`."""
    if cur_select is None or depth > 8:
        return None, None, False
    rels = _source_alias_to_relation(cur_select)

    def _from_rel(rname: str, sub_sel: exp.Select | None) -> tuple[exp.Select | None, exp.Expression | None, bool] | None:
        if rname == "__subquery__":
            if sub_sel is None:
                return None, None, False
            cmap = _subquery_col_map(sub_sel)
            if cname in cmap:
                return sub_sel, cmap[cname], False
            if any(isinstance(p, exp.Star) for p in sub_sel.expressions):
                return _resolve_col_from_select(cname, "", sub_sel, cte_info, depth + 1)
            return None
        if rname in cte_info:
            cmeta = cte_info[rname]
            if cmeta.is_values:
                if not cmeta.values_cols or cname in cmeta.values_cols:
                    return None, None, True
                return None, None, False
            if cmeta.select_node is None:
                return None, None, False
            if cname in cmeta.col_map:
                return cmeta.select_node, cmeta.col_map[cname], False
            if any(isinstance(p, exp.Star) for p in cmeta.select_node.expressions):
                return _resolve_col_from_select(cname, "", cmeta.select_node, cte_info, depth + 1)
            return None
        return None, None, True

    if talias and talias in rels:
        rname, sub_sel = rels[talias]
        hit = _from_rel(rname, sub_sel)
        return hit if hit is not None else (None, None, False)

    if not talias:
        has_star_passthrough = False
        for rname, sub_sel in rels.values():
            hit = _from_rel(rname, sub_sel)
            if hit is not None:
                _t_sel, t_expr, is_base = hit
                if t_expr is not None or (is_base and len(rels) == 1):
                    return hit
                if is_base:
                    has_star_passthrough = True
        if has_star_passthrough:
            return None, None, True
    return None, None, False


def _expand_cte_expr(
    node: exp.Expression | None,
    cur_select: exp.Select | None,
    cte_info: Mapping[str, _CteMeta],
    depth: int = 0,
) -> exp.Expression | None:
    """Recursively expand CTE & inline-subquery column aliases toward base TPC-H columns.

    Returns `None` when encountering opaque constructs (UNION/VALUES/non-passthrough SELECT *, depth>8).
    """
    if node is None or depth > 8:
        return None
    if isinstance(node, (exp.Window, exp.Qualify, exp.Union)):
        return None
    if isinstance(node, exp.Subquery):
        return node.copy()
    if isinstance(node, exp.Alias):
        return _expand_cte_expr(node.this, cur_select, cte_info, depth)
    if isinstance(node, exp.Paren):
        inner = _expand_cte_expr(node.this, cur_select, cte_info, depth)
        return exp.Paren(this=inner) if inner is not None else None

    if isinstance(node, exp.Column) and cur_select is not None:
        cname = (node.name or "").lower()
        talias = (node.table or "").lower()
        target_sel, target_expr, is_base_col = _resolve_col_from_select(
            cname, talias, cur_select, cte_info
        )
        if target_expr is not None and target_sel is not None:
            # Avoid infinite loop when inner column passes through same base column name
            inner_u = _unwrap_lossless_expr(target_expr)
            if (
                isinstance(inner_u, exp.Column)
                and (inner_u.name or "").lower() == cname
                and all(
                    (rn not in cte_info and rn != "__subquery__")
                    for rn, _ss in _source_alias_to_relation(target_sel).values()
                )
            ):
                return inner_u.copy()
            return _expand_cte_expr(target_expr, target_sel, cte_info, depth + 1)
        if is_base_col:
            return exp.Column(this=exp.Identifier(this=cname, quoted=False))
        rels = _source_alias_to_relation(cur_select)
        if (talias and talias in rels and rels[talias][0] in cte_info) or (
            not talias and any(rn in cte_info or rn == "__subquery__" for rn, _ in rels.values())
        ):
            return None
        return node.copy()

    # Recurse into children for compound expressions
    cloned = node.copy()
    for arg_key, arg_val in list(cloned.args.items()):
        if isinstance(arg_val, exp.Expression):
            expanded_child = _expand_cte_expr(arg_val, cur_select, cte_info, depth)
            if expanded_child is None:
                return None
            cloned.set(arg_key, expanded_child)
        elif isinstance(arg_val, list):
            new_list: list[Any] = []
            for item in arg_val:
                if isinstance(item, exp.Expression):
                    expanded_item = _expand_cte_expr(item, cur_select, cte_info, depth)
                    if expanded_item is None:
                        return None
                    new_list.append(expanded_item)
                else:
                    new_list.append(item)
            cloned.set(arg_key, new_list)
    return cloned


def _is_zero_or_null_ast(node: exp.Expression | None) -> bool:
    cur = _unwrap_lossless_expr(node)
    if cur is None or isinstance(cur, exp.Null):
        return True
    lit = _extract_numeric_literal(cur)
    return lit is not None and lit == Decimal(0)


def _symbol_value_for_col(col_name: str, point_idx: int) -> Decimal:
    env = _BASE_SYMBOL_ENV_1 if point_idx == 1 else _BASE_SYMBOL_ENV_2
    cname = col_name.lower()
    if cname in env:
        return env[cname]
    # Deterministic distinct prime per unseen column across point 1 and point 2
    base = sum((i + 1) * ord(ch) for i, ch in enumerate(cname)) % 400 + 307
    return Decimal(base if point_idx == 1 else base * 3 + 11)


def _eval_decimal_ast(node: exp.Expression | None, point_idx: int) -> Decimal | None:
    """Evaluate a pure algebraic row-level arithmetic AST expression at symbolic point `point_idx`."""
    cur = _unwrap_lossless_expr(node)
    if cur is None:
        return None
    if isinstance(cur, exp.Literal) and cur.is_number:
        try:
            return Decimal(str(cur.this))
        except InvalidOperation:
            return None
    if isinstance(cur, exp.Neg):
        inner = _eval_decimal_ast(cur.this, point_idx)
        return (-inner) if inner is not None else None
    if isinstance(cur, exp.Column):
        return _symbol_value_for_col(cur.name or "", point_idx)
    if isinstance(cur, exp.Coalesce):
        # COALESCE(col, 0) evaluates to col only when every fallback is explicitly numeric zero
        fbs = cur.expressions or []
        if cur.this is not None and fbs and all(_extract_numeric_literal(fb) == Decimal(0) for fb in fbs):
            return _eval_decimal_ast(cur.this, point_idx)
        return None
    if isinstance(cur, exp.Nullif):
        # Arbitrary NULLIF(expr, k) maps values matching k to NULL and cannot be proved equivalent by sampling
        return None
    if isinstance(cur, exp.Add):
        lv = _eval_decimal_ast(cur.left, point_idx)
        rv = _eval_decimal_ast(cur.right, point_idx)
        return (lv + rv) if (lv is not None and rv is not None) else None
    if isinstance(cur, exp.Sub):
        lv = _eval_decimal_ast(cur.left, point_idx)
        rv = _eval_decimal_ast(cur.right, point_idx)
        return (lv - rv) if (lv is not None and rv is not None) else None
    if isinstance(cur, exp.Mul):
        lv = _eval_decimal_ast(cur.left, point_idx)
        rv = _eval_decimal_ast(cur.right, point_idx)
        return (lv * rv) if (lv is not None and rv is not None) else None
    if isinstance(cur, exp.Div):
        lv = _eval_decimal_ast(cur.left, point_idx)
        r_unw = _unwrap_lossless_expr(cur.right)
        if (
            isinstance(r_unw, exp.Nullif)
            and r_unw.this is not None
            and _extract_numeric_literal(r_unw.expression) == Decimal(0)
        ):
            rv = _eval_decimal_ast(r_unw.this, point_idx)
        else:
            rv = _eval_decimal_ast(cur.right, point_idx)
        if lv is None or rv is None or rv == Decimal(0):
            return None
        return lv / rv
    return None


def _find_unnegated_conjunctive(
    root: exp.Expression | None,
    target_types: type[exp.Expression] | tuple[type[exp.Expression], ...],
) -> list[exp.Expression]:
    """Traverse `root` skipping negated/disjunctive/subquery/case islands to find active nodes."""
    if root is None:
        return []
    found: list[exp.Expression] = []
    stack: list[exp.Expression] = [root]
    while stack:
        cur = stack.pop()
        if isinstance(cur, (exp.Not, exp.Or, exp.Subquery, exp.Case)):
            continue
        if isinstance(cur, target_types):
            found.append(cur)
        for arg_val in cur.args.values():
            if isinstance(arg_val, exp.Expression):
                stack.append(arg_val)
            elif isinstance(arg_val, list):
                for item in arg_val:
                    if isinstance(item, exp.Expression):
                        stack.append(item)
    return found


def _allowed_windows_from_ctx(
    ctx: AnalysisContext | None,
) -> tuple[set[tuple[date, date]], str | None]:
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
            allowed.add(
                (
                    min(ctx.baseline.start, ctx.period.start),
                    max(ctx.baseline.end_exclusive, ctx.period.end_exclusive),
                )
            )
    return allowed, expected_date_col


def _canonical_num_str(dec: Decimal) -> str:
    if dec == 0:
        return "0"
    s = format(dec.normalize(), "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def _eval_proven_scalar_const(
    node: exp.Expression | None,
) -> tuple[
    Literal["str_const", "num_const", "null", "column", "unverifiable"],
    str | None,
]:
    """Prove whether `node` evaluates to an exact SQL constant, NULL, column ref, or is unverifiable."""
    if node is None or any(
        isinstance(n, exp.Cast) and not _is_lossless_total_cast(n)
        for n in node.walk()
    ):
        return "unverifiable", None

    cur = _unwrap_lossless_expr(node)
    if cur is None:
        return "unverifiable", None
    if isinstance(cur, exp.Null):
        return "null", None
    if isinstance(cur, exp.Column):
        cname = (cur.name or "").lower()
        return ("column", cname) if cname else ("unverifiable", None)
    if isinstance(cur, exp.Literal):
        if cur.is_string:
            return "str_const", str(cur.this)
        if cur.is_number:
            dec = _extract_numeric_literal(cur)
            return ("num_const", _canonical_num_str(dec)) if dec is not None else ("unverifiable", None)
        return "unverifiable", None
    if isinstance(cur, exp.Neg):
        dec = _extract_numeric_literal(cur)
        return ("num_const", _canonical_num_str(dec)) if dec is not None else ("unverifiable", None)
    if isinstance(cur, (exp.Upper, exp.Lower)) and cur.this is not None:
        k_arg, v_arg = _eval_proven_scalar_const(cur.this)
        if k_arg == "null":
            return "null", None
        if k_arg == "str_const" and v_arg is not None:
            return "str_const", (v_arg.upper() if isinstance(cur, exp.Upper) else v_arg.lower())
        return "unverifiable", None
    if isinstance(cur, exp.Trim) and cur.this is not None:
        if (
            cur.args.get("expression") is not None
            or cur.args.get("characters") is not None
            or cur.args.get("collation") is not None
        ):
            return "unverifiable", None
        pos = str(cur.args.get("position") or "BOTH").upper()
        if pos not in {"BOTH", "LEADING", "TRAILING"}:
            return "unverifiable", None
        k_arg, v_arg = _eval_proven_scalar_const(cur.this)
        if k_arg == "null":
            return "null", None
        if k_arg == "str_const" and v_arg is not None:
            if pos == "LEADING":
                return "str_const", v_arg.lstrip(" ")
            if pos == "TRAILING":
                return "str_const", v_arg.rstrip(" ")
            return "str_const", v_arg.strip(" ")
        return "unverifiable", None
    if isinstance(cur, exp.DPipe):
        kl, vl = _eval_proven_scalar_const(cur.this)
        kr, vr = _eval_proven_scalar_const(cur.expression)
        if kl in {"str_const", "null"} and kr in {"str_const", "null"}:
            if kl == "null" or kr == "null":
                return "null", None
            if vl is not None and vr is not None:
                return "str_const", vl + vr
        return "unverifiable", None
    if type(cur) is exp.Concat and cur.expressions:
        parts: list[str] = []
        for arg in cur.expressions:
            ka, va = _eval_proven_scalar_const(arg)
            if ka != "str_const" or va is None:
                return "unverifiable", None
            parts.append(va)
        return "str_const", "".join(parts)
    return "unverifiable", None


@dataclass(frozen=True)
class _InListEval:
    str_vals: frozenset[str]
    num_vals: frozenset[str]
    has_null: bool
    has_same_col: bool
    has_unverifiable: bool

    @property
    def is_pure_str_consts(self) -> bool:
        return (
            bool(self.str_vals)
            and not self.num_vals
            and not self.has_null
            and not self.has_same_col
            and not self.has_unverifiable
        )

    @property
    def is_pure_num_consts(self) -> bool:
        return (
            bool(self.num_vals)
            and not self.str_vals
            and not self.has_null
            and not self.has_same_col
            and not self.has_unverifiable
        )


def _eval_in_list_operands(
    in_node: exp.In,
    lhs_col_lower: str | None = None,
) -> _InListEval:
    """Evaluate every operand of an `exp.In` node without dropping non-literal elements."""
    if (
        any(v is not None for k, v in in_node.args.items() if k not in {"this", "expressions"})
        or not in_node.expressions
    ):
        return _InListEval(frozenset(), frozenset(), False, False, True)

    str_vals: set[str] = set()
    num_vals: set[str] = set()
    has_null = False
    has_same_col = False
    has_unverifiable = False

    for elem in in_node.expressions:
        kind, val = _eval_proven_scalar_const(elem)
        if kind == "str_const" and val is not None:
            str_vals.add(val)
        elif kind == "num_const" and val is not None:
            num_vals.add(val)
        elif kind == "null":
            has_null = True
        elif kind == "column" and lhs_col_lower and val == lhs_col_lower:
            has_same_col = True
        else:
            has_unverifiable = True

    return _InListEval(
        str_vals=frozenset(str_vals),
        num_vals=frozenset(num_vals),
        has_null=has_null,
        has_same_col=has_same_col,
        has_unverifiable=has_unverifiable,
    )


def _outer_columns_of_expr(node: exp.Expression | None) -> set[str]:
    """Collect lowercased `exp.Column.name`s outside nested subqueries."""
    if node is None:
        return set()
    cols: set[str] = set()
    stack: list[exp.Expression] = [node]
    while stack:
        cur = stack.pop()
        if isinstance(cur, exp.Subquery):
            continue
        if isinstance(cur, exp.Column):
            cname = (cur.name or "").lower()
            if cname:
                cols.add(cname)
            continue
        for arg_val in cur.args.values():
            if isinstance(arg_val, exp.Expression):
                stack.append(arg_val)
            elif isinstance(arg_val, list):
                for item in arg_val:
                    if isinstance(item, exp.Expression):
                        stack.append(item)
    return cols


def _split_effective_conjuncts(expr: exp.Expression | None) -> list[exp.Expression]:
    """Flatten top-level `AND` conjuncts using 3VL-exact double-negation, De Morgan on `NOT(OR)`, and negated-comparison normalization."""
    cur = _unwrap_lossless_expr(expr)
    if cur is None:
        return []
    if (
        isinstance(cur, exp.Is)
        and isinstance(_unwrap_expr(cur.expression), exp.Boolean)
        and bool(_unwrap_expr(cur.expression).this)
    ):
        return _split_effective_conjuncts(cur.this)
    if isinstance(cur, exp.And):
        return _split_effective_conjuncts(cur.left) + _split_effective_conjuncts(cur.right)
    if isinstance(cur, exp.Not):
        inner = _unwrap_lossless_expr(cur.this)
        if inner is None:
            return [cur]
        if isinstance(inner, exp.Not):
            return _split_effective_conjuncts(inner.this)
        if isinstance(inner, exp.Or):
            out: list[exp.Expression] = []
            for br in _flatten_or_branches(inner):
                out.extend(_split_effective_conjuncts(exp.Not(this=br.copy())))
            return out
        has_unproven = any(
            isinstance(n, exp.Cast) and not _is_lossless_total_cast(n)
            for n in inner.walk()
        )
        if not has_unproven:
            if isinstance(inner, exp.EQ) and inner.left is not None and inner.right is not None:
                return [exp.NEQ(this=inner.left.copy(), expression=inner.right.copy())]
            if isinstance(inner, exp.NEQ) and inner.left is not None and inner.right is not None:
                return [exp.EQ(this=inner.left.copy(), expression=inner.right.copy())]
            if isinstance(inner, exp.LT) and inner.left is not None and inner.right is not None:
                return [exp.GTE(this=inner.left.copy(), expression=inner.right.copy())]
            if isinstance(inner, exp.LTE) and inner.left is not None and inner.right is not None:
                return [exp.GT(this=inner.left.copy(), expression=inner.right.copy())]
            if isinstance(inner, exp.GT) and inner.left is not None and inner.right is not None:
                return [exp.LTE(this=inner.left.copy(), expression=inner.right.copy())]
            if isinstance(inner, exp.GTE) and inner.left is not None and inner.right is not None:
                return [exp.LT(this=inner.left.copy(), expression=inner.right.copy())]
    return [cur]


def _date_col_from_expr(node: exp.Expression | None) -> str | None:
    cur = _unwrap_lossless_expr(node)
    if isinstance(cur, exp.Column):
        cname = (cur.name or "").lower()
        if cname in _DATE_COLUMN_TO_ROLE:
            return cname
    return None


def _flatten_or_branches(expr: exp.Expression) -> list[exp.Expression]:
    cur = _unwrap_expr(expr)
    if isinstance(cur, exp.Or):
        return _flatten_or_branches(cur.left) + _flatten_or_branches(cur.right)
    return [cur] if cur is not None else []
