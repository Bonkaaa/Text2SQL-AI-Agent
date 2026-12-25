"""Period label mapping and SQL projection precision proofs."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal
from typing import Any, Literal

import sqlglot
from sqlglot import exp

from src.models.analysis import (
    AnalysisContext,
    ResolvedFilter,
)
from src.utils.schema_context import TPCH_TABLE_COLUMNS, get_dimensions

from .sql_expression import (
    _allowed_windows_from_ctx,
    _collect_cte_info,
    _date_col_from_expr,
    _expand_cte_expr,
    _is_lossless_total_cast,
    _unwrap_expr,
    _unwrap_lossless_expr,
)
from .sql_scope import (
    _period_predicate_matches_window,
)

_MONTH_NAMES: tuple[str, ...] = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)

_MONTH_SLUGS: tuple[str, ...] = tuple(m.lower() for m in _MONTH_NAMES)


_MONTH_SHORT_SLUGS: tuple[str, ...] = (
    "jan",
    "feb",
    "mar",
    "apr",
    "may",
    "jun",
    "jul",
    "aug",
    "sep",
    "oct",
    "nov",
    "dec",
)


def _period_slug_candidates(d: date, grain: str | None) -> tuple[str, ...]:
    g = (grain or "").lower()
    q_num = ((d.month - 1) // 3) + 1
    m_slug = _MONTH_SLUGS[d.month - 1]
    m_short = _MONTH_SHORT_SLUGS[d.month - 1]
    if g == "quarter":
        return (f"q{q_num}", f"{d.year}_q{q_num}", f"q{q_num}_{d.year}")
    if g == "month":
        extra = ("sept",) if d.month == 9 else ()
        return (
            m_slug,
            m_short,
            *extra,
            f"t{d.month}",
            f"m{d.month}",
            f"m{d.month:02d}",
            f"thang_{d.month}",
            f"thang{d.month}",
            f"{d.year}_{d.month:02d}",
        )
    if g == "year":
        return (str(d.year), f"y{d.year}")
    return (d.isoformat(),)


def _format_period_label(d: date, grain: str | None) -> str:
    g = (grain or "").lower()
    if g == "quarter":
        return f"Q{((d.month - 1) // 3) + 1}/{d.year}"
    if g == "month":
        return f"T{d.month}/{d.year}"
    if g == "year":
        return str(d.year)
    return d.isoformat()


def _format_period_range_label(period: Any) -> str:
    """Label multi-bucket totals using their actual exclusive bounds."""
    start, end, grain = period.start, period.end_exclusive, period.grain
    if start is None or end is None:
        return ""
    months = {"month": 1, "quarter": 3, "year": 12}.get(grain)
    aligned = (
        grain == "month"
        or (grain == "quarter" and start.month in (1, 4, 7, 10))
        or (grain == "year" and start.month == 1)
    )
    if months and start.day == 1 and aligned and start.year < 9999:
        month_index = start.year * 12 + start.month - 1 + months
        if end == date(month_index // 12, month_index % 12 + 1, 1):
            return _format_period_label(start, grain)
    return f"[{start.isoformat()}, {end.isoformat()})"


def _detect_period_columns(
    columns: Sequence[str],
    ctx: AnalysisContext,
    *,
    sql: str | None = None,
) -> tuple[str | None, str | None, str | None, str | None]:
    """Identify period projections only when SQL proves their date roles."""
    if ctx.baseline is None or ctx.period is None or ctx.period.start is None:
        return None, None, None, None

    delta_col: str | None = None
    pct_col: str | None = None

    for c in columns:
        cl = c.lower()
        if any(s in cl for s in ("pct", "percent", "ty_le", "growth")) and any(
            k in cl
            for k in ("change", "delta", "diff", "growth", "bien_dong", "tang_truong")
        ):
            pct_col = pct_col or c
            continue
        if any(k in cl for k in ("delta", "diff", "change", "chenh_lech", "bien_dong")):
            delta_col = delta_col or c
            continue

    baseline_col: str | None = None
    focal_col: str | None = None
    if sql and ctx.baseline.end_exclusive and ctx.period.end_exclusive:
        baseline_span = (ctx.baseline.start, ctx.baseline.end_exclusive)
        focal_span = (ctx.period.start, ctx.period.end_exclusive)
        _allowed, expected_date_column = _allowed_windows_from_ctx(ctx)
        if baseline_span != focal_span:
            baseline_candidates: list[str] = []
            focal_candidates: list[str] = []
            for column in columns:
                expression = _period_projection_expression(sql, column)
                if expression is None or not any(
                    isinstance(node, (exp.Sum, exp.Count, exp.Avg, exp.Min, exp.Max))
                    for node in expression.walk()
                ):
                    continue
                roles: set[str] = set()
                for predicate in expression.find_all((exp.If, exp.Filter)):
                    if (
                        _period_predicate_matches_window(
                            predicate,
                            baseline_span,
                            expected_date_column=expected_date_column,
                        )
                        is True
                    ):
                        roles.add("baseline")
                    if (
                        _period_predicate_matches_window(
                            predicate,
                            focal_span,
                            expected_date_column=expected_date_column,
                        )
                        is True
                    ):
                        roles.add("focal")
                if roles == {"baseline"}:
                    baseline_candidates.append(column)
                elif roles == {"focal"}:
                    focal_candidates.append(column)
            if (
                len(baseline_candidates) == 1
                and len(focal_candidates) == 1
                and baseline_candidates[0] != focal_candidates[0]
            ):
                baseline_col, focal_col = baseline_candidates[0], focal_candidates[0]
        if baseline_col is None and focal_col is None:
            try:
                parsed = sqlglot.parse_one(sql, read="duckdb")
            except sqlglot.errors.ParseError:
                parsed = None
            if isinstance(parsed, exp.Union):
                # UNION is pre-execution-unverifiable. Preserve aliases only so it can
                # emit an explicit unknown fact; aliases never establish verified roles.
                baseline_slugs = _period_slug_candidates(
                    ctx.baseline.start, ctx.baseline.grain
                )
                focal_slugs = _period_slug_candidates(
                    ctx.period.start, ctx.period.grain or ctx.baseline.grain
                )

                def _alias_mentions_period(column: str, slugs: Sequence[str]) -> bool:
                    lowered = column.casefold()
                    return any(
                        re.search(
                            rf"(?<![a-z0-9]){re.escape(slug.casefold())}(?![a-z0-9])",
                            lowered,
                        )
                        if len(slug) <= 3 or any(char.isdigit() for char in slug)
                        else slug.casefold() in lowered
                        for slug in slugs
                    )

                baseline_candidates = [
                    column
                    for column in columns
                    if _alias_mentions_period(column, baseline_slugs)
                    or any(token in column.casefold() for token in ("baseline", "prev"))
                ]
                focal_candidates = [
                    column
                    for column in columns
                    if _alias_mentions_period(column, focal_slugs)
                    or any(token in column.casefold() for token in ("focal", "curr"))
                ]
                if (
                    len(baseline_candidates) == 1
                    and len(focal_candidates) == 1
                    and baseline_candidates[0] != focal_candidates[0]
                ):
                    baseline_col, focal_col = (
                        baseline_candidates[0],
                        focal_candidates[0],
                    )

    return baseline_col, focal_col, delta_col, pct_col


def _period_projection_expression(
    sql: str | None, column: str | None
) -> exp.Expression | None:
    if not sql or not column:
        return None
    try:
        parsed = sqlglot.parse_one(sql, read="duckdb")
    except sqlglot.errors.ParseError:
        return None
    if not isinstance(parsed, exp.Select):
        return None
    outer = parsed
    target = column.casefold()
    cte_names = [
        (cte.alias_or_name or "").casefold()
        for cte in parsed.find_all(exp.CTE)
        if cte.alias_or_name
    ]
    if len(cte_names) != len(set(cte_names)):
        return None
    cte_info = _collect_cte_info(parsed)
    source_nodes: list[exp.Expression] = []
    from_node = outer.args.get("from_")
    if from_node is not None and from_node.this is not None:
        source_nodes.append(from_node.this)
    source_nodes.extend(
        join.this for join in outer.args.get("joins") or [] if join.this is not None
    )
    for projection in outer.expressions:
        if (projection.alias_or_name or "").casefold() == target:
            expression = (
                projection.this if isinstance(projection, exp.Alias) else projection
            )
            has_inline_source = any(
                isinstance(source, exp.Subquery) for source in source_nodes
            )
            if cte_info or has_inline_source:
                return _expand_cte_expr(expression, outer, cte_info)
            return expression
    return None


def _period_label_role_map(
    sql: str | None,
    period_column: str,
    ctx: AnalysisContext,
) -> dict[str, Literal["baseline", "focal"]]:
    """Map CASE output labels to comparison roles only when date predicates prove the mapping."""
    if (
        not sql
        or ctx.baseline is None
        or ctx.baseline.end_exclusive is None
        or ctx.period is None
        or ctx.period.start is None
        or ctx.period.end_exclusive is None
    ):
        return {}
    baseline_window = (ctx.baseline.start, ctx.baseline.end_exclusive)
    focal_window = (ctx.period.start, ctx.period.end_exclusive)
    if baseline_window == focal_window:
        return {}
    expression = _period_projection_expression(sql, period_column)
    if not isinstance(expression, exp.Case):
        return {}
    _allowed, expected_date_column = _allowed_windows_from_ctx(ctx)

    def _label_for_window(window: tuple[date, date]) -> str | None:
        for branch in expression.args.get("ifs") or []:
            condition = branch.this
            if condition is None:
                return None
            matches = _period_predicate_matches_window(
                condition, window, expected_date_column=expected_date_column
            )
            if matches is None:
                return None
            if matches:
                value = _unwrap_lossless_expr(branch.args.get("true"))
                return (
                    str(value.this).strip()
                    if isinstance(value, exp.Literal) and value.is_string
                    else None
                )
        default = _unwrap_lossless_expr(expression.args.get("default"))
        return (
            str(default.this).strip()
            if isinstance(default, exp.Literal) and default.is_string
            else None
        )

    baseline_label = _label_for_window(baseline_window)
    focal_label = _label_for_window(focal_window)
    if (
        not baseline_label
        or not focal_label
        or baseline_label.casefold() == focal_label.casefold()
    ):
        return {}
    return {
        baseline_label.casefold(): "baseline",
        focal_label.casefold(): "focal",
    }


def _is_period_label_projection_candidate(
    sql: str | None,
    column: str,
    rows: Sequence[Mapping[str, Any]],
    ctx: AnalysisContext,
) -> bool:
    """Recognize likely period dimensions without trusting them as a period mapping."""
    if column.casefold() in {"quarter", "month_name", "year", "period"}:
        return True
    if _period_label_role_map(sql, column, ctx):
        return True

    expression = _period_projection_expression(sql, column)
    if isinstance(expression, exp.Case) and any(
        _date_col_from_expr(date_column) is not None
        for branch in expression.args.get("ifs") or []
        if branch.this is not None
        for date_column in branch.this.find_all(exp.Column)
    ):
        return True

    if ctx.baseline is None or ctx.period is None:
        return False
    known_labels = {
        label.casefold()
        for start, grain in (
            (ctx.baseline.start, ctx.baseline.grain),
            (ctx.period.start, ctx.period.grain or ctx.baseline.grain),
        )
        if start is not None
        for label in (
            *_period_slug_candidates(start, grain),
            _format_period_label(start, grain),
            start.isoformat(),
        )
    }
    role_labels = {
        "baseline",
        "base",
        "previous",
        "prev",
        "prior",
        "focal",
        "current",
        "curr",
        "reference",
        "comparison",
        "kỳ gốc",
        "ky goc",
        "kỳ trước",
        "ky truoc",
        "kỳ hiện tại",
        "ky hien tai",
    }
    return any(
        str(row.get(column) or "").strip().casefold() in known_labels
        or str(row.get(column) or "").strip().casefold() in role_labels
        for row in rows
    )


def _strip_outer_period_rounding(expression: exp.Expression) -> exp.Expression:
    current = expression
    while isinstance(current, (exp.Paren, exp.Round)):
        current = current.this
    return current


def _period_projection_is_rounded(sql: str | None, column: str | None) -> bool:
    expression = _period_projection_expression(sql, column)
    return expression is not None and any(
        isinstance(node, exp.Round) for node in expression.walk()
    )


def _period_projection_is_exact(sql: str | None, column: str | None) -> bool:
    expression = _period_projection_expression(sql, column)
    return (
        expression is not None
        and _period_projection_precision_supported(sql, column)
        and not any(isinstance(node, exp.Round) for node in expression.walk())
    )


def _period_projection_round_scale(sql: str | None, column: str | None) -> int | None:
    expression = _period_projection_expression(sql, column)
    if expression is None:
        return None
    round_nodes = list(expression.find_all(exp.Round))
    if not isinstance(expression, exp.Round) or len(round_nodes) != 1:
        return None
    round_node = expression
    scale_expr = round_node.args.get("decimals")
    if not isinstance(scale_expr, exp.Literal) or scale_expr.is_string:
        return None
    try:
        scale = Decimal(str(scale_expr.this))
    except Exception:  # noqa: BLE001
        return None
    return int(scale) if scale == scale.to_integral_value() and scale >= 0 else None


def _period_expression_casts_supported(expression: exp.Expression) -> bool:
    for cast in expression.walk():
        if not isinstance(cast, (exp.Cast, exp.TryCast)):
            continue
        if _is_lossless_total_cast(cast):
            continue
        inner = _unwrap_expr(cast.this)
        target_name = (
            cast.to.this.name.upper()
            if isinstance(cast.to, exp.DataType) and hasattr(cast.to.this, "name")
            else ""
        )
        if not isinstance(inner, exp.Count) or target_name != "BIGINT":
            return False
    return True


def _period_projection_precision_supported(sql: str | None, column: str | None) -> bool:
    expression = _period_projection_expression(sql, column)
    if expression is None or not _period_expression_casts_supported(expression):
        return False
    if not any(isinstance(node, exp.Round) for node in expression.walk()):
        return True
    return _period_projection_round_scale(sql, column) is not None


def _period_projection_rounding_error(
    sql: str | None,
    column: str | None,
    *,
    projected_rows: int = 1,
) -> Decimal | None:
    expression = _period_projection_expression(sql, column)
    if expression is None or not _period_projection_precision_supported(sql, column):
        return None
    if not any(isinstance(node, exp.Round) for node in expression.walk()):
        return Decimal(0)
    scale = _period_projection_round_scale(sql, column)
    if scale is None or projected_rows < 1:
        return None
    return Decimal("0.5").scaleb(-scale) * projected_rows


def _period_delta_projection_relation(
    sql: str | None,
    baseline_col: str | None,
    focal_col: str | None,
    delta_col: str | None,
) -> Literal["forward", "reverse", "other"]:
    baseline_expr = _period_projection_expression(sql, baseline_col)
    focal_expr = _period_projection_expression(sql, focal_col)
    delta_expr = _period_projection_expression(sql, delta_col)
    if baseline_expr is None or focal_expr is None or delta_expr is None:
        return "other"
    delta_body = _strip_outer_period_rounding(delta_expr)
    if not isinstance(delta_body, exp.Sub):
        return "other"
    baseline_body = _strip_outer_period_rounding(baseline_expr)
    focal_body = _strip_outer_period_rounding(focal_expr)
    delta_left = delta_body.this.sql(dialect="duckdb", pretty=False)
    delta_right = delta_body.expression.sql(dialect="duckdb", pretty=False)
    baseline_sql = baseline_body.sql(dialect="duckdb", pretty=False)
    focal_sql = focal_body.sql(dialect="duckdb", pretty=False)
    if delta_left == focal_sql and delta_right == baseline_sql:
        return "forward"
    if delta_left == baseline_sql and delta_right == focal_sql:
        return "reverse"
    return "other"


def calendar_group_column(sql: str, ctx: AnalysisContext) -> str | None:
    """Prove a single calendar grouping on the requested date role."""
    from .sql_expression import _allowed_windows_from_ctx, _date_col_from_expr

    grain = ctx.time_grain or (ctx.period.grain if ctx.period else None)
    if not grain:
        return None
    _, expected_date = _allowed_windows_from_ctx(ctx)
    if not expected_date:
        return None
    try:
        parsed = sqlglot.parse_one(sql, read="duckdb")
    except sqlglot.errors.ParseError:
        return None
    if not isinstance(parsed, exp.Select):
        return None
    group = parsed.args.get("group")
    if not group or not group.expressions:
        return None
    def unwrap_calendar(node: exp.Expression) -> exp.Expression:
        if isinstance(node, exp.Cast) and node.to.this == exp.DataType.Type.DATE:
            return node.this
        return node

    matches: list[tuple[str, int, exp.Expression]] = []
    for index, projection in enumerate(parsed.expressions, 1):
        expr = unwrap_calendar(projection.unalias())
        if not isinstance(expr, exp.TimestampTrunc):
            continue
        if str(expr.args.get("unit")).lower() != grain:
            continue
        if _date_col_from_expr(expr.this) != expected_date:
            continue
        name = projection.alias_or_name
        matches.append((name, index, expr))
    if len(matches) != 1:
        return None
    name, _calendar_index, calendar_expr = matches[0]
    projections = parsed.expressions
    aliases = {p.alias: p.unalias() for p in projections if p.alias}
    tables = {t.alias_or_name.lower(): t.name.lower() for t in parsed.find_all(exp.Table)}

    def owner(col: exp.Column) -> tuple[str, str] | None:
        column = col.name.lower()
        if col.table:
            table = tables.get(col.table.lower())
            return (table, column) if table and column in TPCH_TABLE_COLUMNS.get(table, ()) else None
        owners = {t for t in tables.values() if column in TPCH_TABLE_COLUMNS.get(t, ())}
        return (next(iter(owners)), column) if len(owners) == 1 else None

    expected: set[tuple[str, str]] = set()
    dimensions = get_dimensions()
    geo_dims = [
        dim for dim in ctx.dimensions
        if dim in dimensions and dimensions[dim].entity_role in {"customer_geography", "supplier_geography"}
    ]
    if geo_dims:
        from .sql_scope import _bind_geographic_filter_columns

        # Physical nation/region columns can represent different entity roles.
        # Reuse the join-path proof before accepting their grouping columns.
        scope = ctx.model_copy(update={
            "filters": [ResolvedFilter(column=dim, operator="eq") for dim in geo_dims]
        })
        if not _bind_geographic_filter_columns(parsed, scope)[1]:
            return None
    for dim in ctx.dimensions:
        if dim in dimensions:
            spec = dimensions[dim]
            expected.add((spec.table.lower(), spec.column.lower()))
        elif "." in dim:
            table, column = dim.lower().split(".", 1)
            expected.add((table, column))
        else:
            resolved = owner(exp.column(dim))
            if resolved is None:
                return None
            expected.add(resolved)
    actual: set[tuple[str, str]] = set()
    calendar_count = 0
    for grouped in group.expressions:
        expr = grouped
        if isinstance(expr, exp.Literal) and expr.is_int:
            index = int(expr.this)
            if not 1 <= index <= len(projections):
                return None
            expr = projections[index - 1].unalias()
        elif isinstance(expr, exp.Column) and not expr.table and expr.name in aliases:
            expr = aliases[expr.name]
        if unwrap_calendar(expr) == calendar_expr:
            calendar_count += 1
        elif isinstance(expr, exp.Column) and (resolved := owner(expr)) is not None:
            actual.add(resolved)
        else:
            return None
    return name if calendar_count == 1 and actual == expected else None
