"""Metric resolution and metric catalog RBAC validation."""

from __future__ import annotations

import hashlib

import sqlglot
from sqlglot import exp

from src.agents.analytics.intent_resolution._common import _ResolutionError
from src.agents.analytics.intent_resolution.catalog import (
    _resolve_schema_column,
    _validate_adhoc_expression,
    _validate_table_connection_rbac,
)
from src.models.analysis import (
    CatalogMetricInfo,
    MetricDraft,
    ResolvedMetricRef,
    ResolverCatalog,
    ScopeAssumption,
)


def _resolve_metric_draft(
    item: MetricDraft,
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
    fallback_anchor_table: str | None = None,
    allow_key_count: bool = False,
) -> tuple[ResolvedMetricRef, list[ScopeAssumption]]:
    has_ref = bool(item.metric_ref and item.metric_ref.strip())
    has_expr = bool(item.expression and item.expression.strip())
    if has_ref == has_expr:
        raise _ResolutionError(
            "invalid_draft",
            "Each MetricDraft must provide exactly one of metric_ref or expression",
        )

    if has_expr:
        normalized_sql = _validate_adhoc_expression(
            item.expression or "",
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
            fallback_anchor_table=fallback_anchor_table,
        )
        # Bind registered primary-key counts. SQL scope is checked separately.
        parsed = sqlglot.parse_one(normalized_sql, read="duckdb")
        if (
            allow_key_count
            and isinstance(parsed, exp.Count)
            and parsed.args.get("filter") is None
        ):
            count_target = parsed.this
            if isinstance(count_target, exp.Star) and fallback_anchor_table:
                count_metric_by_table = {
                    "customer": "customer_count",
                    "supplier": "supplier_count",
                }
                metric_id = count_metric_by_table.get(
                    fallback_anchor_table.strip().lower()
                )
                if metric_id is not None and metric_id in catalog.metrics:
                    return _catalog_metric_ref(
                        catalog.metrics[metric_id],
                        catalog,
                        allowed_tables=allowed_tables,
                        denied_columns=denied_columns,
                    ), []
            args = (
                count_target.expressions
                if isinstance(count_target, exp.Distinct)
                else [count_target]
            )
            if len(args) == 1 and isinstance(args[0], exp.Column):
                column = args[0]
                for mid, table, key in (
                    ("customer_count", "customer", "c_custkey"),
                    ("supplier_count", "supplier", "s_suppkey"),
                ):
                    if (mid in catalog.metrics and column.name.lower() == key
                            and column.table.lower() == table):
                        return _catalog_metric_ref(
                            catalog.metrics[mid], catalog,
                            allowed_tables=allowed_tables, denied_columns=denied_columns,
                        ), []
        if isinstance(parsed, exp.Count) and isinstance(parsed.this, exp.Star) and fallback_anchor_table:
            keys = {
                "orders": "o_orderkey", "lineitem": "l_linenumber",
                "customer": "c_custkey", "supplier": "s_suppkey",
                "part": "p_partkey", "partsupp": "ps_partkey",
                "nation": "n_nationkey", "region": "r_regionkey",
            }
            table = fallback_anchor_table.lower()
            key = keys.get(table)
            if key and key in {c.lower() for c in catalog.tables.get(table, ())}:
                # These TPC-H columns are NOT NULL. The anchor is established
                # independently by the requested entity, dimension or filter.
                normalized_sql = _validate_adhoc_expression(
                    f"COUNT({table}.{key})", catalog,
                    allowed_tables=allowed_tables, denied_columns=denied_columns,
                )
        expr_hash = hashlib.sha256(normalized_sql.encode("utf-8")).hexdigest()[:12]
        return (
            ResolvedMetricRef(
                metric_id=f"user_expr_{expr_hash}",
                version=None,
                definition_source="user",
                expression=normalized_sql,
                label=item.label,
                verification_status="unverified_expression",
            ),
            [],
        )

    raw_ref = (item.metric_ref or "").strip()
    norm = raw_ref.lower()

    # 1. Exact catalog ID match (preserves legacy exact IDs without alias re-interpretation)
    exact_by_lower = {mid.lower(): info for mid, info in catalog.metrics.items()}
    if norm in exact_by_lower:
        info = exact_by_lower[norm]
        return (
            _catalog_metric_ref(
                info,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            ),
            [],
        )

    # 2. Unambiguous catalog alias match
    alias_hits = [
        info
        for info in catalog.metrics.values()
        if any(alias.strip().lower() == norm for alias in info.aliases)
    ]
    if len(alias_hits) == 1:
        return (
            _catalog_metric_ref(
                alias_hits[0],
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            ),
            [],
        )
    if len(alias_hits) > 1:
        ids = sorted(info.metric_id for info in alias_hits)
        raise _ResolutionError(
            "clarification_required",
            f"Ambiguous metric term '{raw_ref}' matches multiple metrics: {', '.join(ids)}",
            missing_fields=["metrics"],
        )

    # 3. Default term match with explicit catalog_default provenance
    default_hits = [
        info
        for info in catalog.metrics.values()
        if any(term.strip().lower() == norm for term in info.default_for_terms)
    ]
    if len(default_hits) == 1:
        info = default_hits[0]
        resolved = _catalog_metric_ref(
            info,
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )
        assumption = ScopeAssumption(
            field="metrics",
            source="catalog_default",
            message=(
                f"Mặc định ánh xạ '{raw_ref}' sang chỉ số '{info.metric_id}' "
                f"(nguồn: {info.default_source or 'catalog_default'})."
            ),
        )
        return resolved, [assumption]
    if len(default_hits) > 1:
        ids = sorted(info.metric_id for info in default_hits)
        raise _ResolutionError(
            "clarification_required",
            f"Ambiguous default metric term '{raw_ref}': {', '.join(ids)}",
            missing_fields=["metrics"],
        )

    raise _ResolutionError(
        "invalid_draft",
        f"Unknown metric '{raw_ref}' is not registered in the semantic catalog",
    )


def _validate_catalog_metric_rbac(
    info: CatalogMetricInfo,
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> None:
    """Enforce table and column RBAC dependencies declared on a catalog metric."""
    if allowed_tables is not None and info.required_tables:
        allowed_lower = {t.lower() for t in allowed_tables}
        for table_name in info.required_tables:
            if table_name.lower() not in allowed_lower:
                raise _ResolutionError(
                    "unavailable",
                    f"Access denied to table '{table_name}' referenced by metric '{info.metric_id}'",
                    is_access_denied=True,
                )

    tables_lower = {
        tbl.lower(): {c.lower() for c in cols} for tbl, cols in catalog.tables.items()
    }
    req_tables_lower = [t.lower() for t in info.required_tables]
    for raw_col in info.required_columns:
        col_token = raw_col.strip()
        if not col_token:
            continue
        if "." not in col_token:
            col_lower = col_token.lower()
            matching_req = [
                tbl
                for tbl in req_tables_lower
                if col_lower in tables_lower.get(tbl, set())
            ]
            if len(matching_req) == 1:
                col_token = f"{matching_req[0]}.{col_lower}"
            elif not tables_lower and len(req_tables_lower) == 1:
                tbl_only = req_tables_lower[0]
                if denied_columns is not None:
                    denied_lower = {c.strip().lower() for c in denied_columns}
                    if (
                        col_lower in denied_lower
                        or f"{tbl_only}.{col_lower}" in denied_lower
                    ):
                        raise _ResolutionError(
                            "unavailable",
                            f"Access denied to protected column '{tbl_only}.{col_lower}'",
                            is_access_denied=True,
                        )
                continue
        if not tables_lower:
            col_lower = col_token.lower()
            if denied_columns is not None:
                denied_lower = {c.strip().lower() for c in denied_columns}
                short_col = (
                    col_lower.split(".", 1)[1] if "." in col_lower else col_lower
                )
                if col_lower in denied_lower or short_col in denied_lower:
                    raise _ResolutionError(
                        "unavailable",
                        f"Access denied to protected column '{col_lower}'",
                        is_access_denied=True,
                    )
            continue
        _resolve_schema_column(
            col_token,
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )
    if len(req_tables_lower) > 1 and catalog.join_edges:
        for tbl in req_tables_lower[1:]:
            _validate_table_connection_rbac(
                req_tables_lower[0],
                tbl,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )


def _catalog_metric_ref(
    info: CatalogMetricInfo,
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> ResolvedMetricRef:
    _validate_catalog_metric_rbac(
        info,
        catalog,
        allowed_tables=allowed_tables,
        denied_columns=denied_columns,
    )
    return ResolvedMetricRef(
        metric_id=info.metric_id,
        version=info.version,
        definition_source="catalog",
        unit_kind=info.unit_kind,
        display_unit=info.display_unit,
        verification_status="catalog_defined",
    )


def _match_scope_metric_id(
    raw_token: str,
    metrics: list[ResolvedMetricRef],
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None = None,
    denied_columns: set[str] | None = None,
) -> str | None:
    """Resolve an active metric reference in scope by ID, ad-hoc label/expr, or catalog alias."""
    token = raw_token.strip()
    if not token:
        return None
    lowered = token.lower()
    active_by_lower = {m.metric_id.lower(): m.metric_id for m in metrics}
    if lowered in active_by_lower:
        return active_by_lower[lowered]

    label_hits = [
        m.metric_id for m in metrics if m.label and m.label.strip().lower() == lowered
    ]
    if len(label_hits) == 1:
        return label_hits[0]
    if len(label_hits) > 1:
        raise _ResolutionError(
            "clarification_required",
            f"Ambiguous metric reference '{raw_token}' matches multiple active metrics: {', '.join(sorted(label_hits))}",
            missing_fields=["metrics"],
        )

    expr_hits = [
        m.metric_id
        for m in metrics
        if m.expression and m.expression.strip().lower() == lowered
    ]
    if (
        not expr_hits
        and "(" in token
        and any(m.definition_source != "catalog" for m in metrics)
    ):
        try:
            normalized_expr = (
                _validate_adhoc_expression(
                    token,
                    catalog,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                )
                .strip()
                .lower()
            )
        except _ResolutionError:
            normalized_expr = ""
        if normalized_expr:
            expr_hits = [
                m.metric_id
                for m in metrics
                if m.expression and m.expression.strip().lower() == normalized_expr
            ]
    if len(expr_hits) == 1:
        return expr_hits[0]

    alias_hits = [
        info.metric_id
        for info in catalog.metrics.values()
        if any(alias.strip().lower() == lowered for alias in info.aliases)
    ]
    if len(alias_hits) == 1 and alias_hits[0].lower() in active_by_lower:
        return active_by_lower[alias_hits[0].lower()]
    if len(alias_hits) > 1:
        raise _ResolutionError(
            "clarification_required",
            f"Ambiguous metric term '{raw_token}' matches multiple metrics: {', '.join(sorted(alias_hits))}",
            missing_fields=["metrics"],
        )

    default_hits = [
        info.metric_id
        for info in catalog.metrics.values()
        if any(term.strip().lower() == lowered for term in info.default_for_terms)
    ]
    if len(default_hits) == 1 and default_hits[0].lower() in active_by_lower:
        return active_by_lower[default_hits[0].lower()]
    if len(default_hits) > 1:
        raise _ResolutionError(
            "clarification_required",
            f"Ambiguous default metric term '{raw_token}': {', '.join(sorted(default_hits))}",
            missing_fields=["metrics"],
        )
    return None
