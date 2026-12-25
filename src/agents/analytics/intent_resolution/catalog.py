"""Catalog, schema, dimension, join-path and expression resolution."""

from __future__ import annotations

import re
from collections import deque
from collections.abc import Mapping, Sequence
from itertools import pairwise
from typing import Any

import sqlglot
from sqlglot import exp

from src.agents.analytics.intent_resolution._common import (
    NON_TEMPORAL_DATE_ROLES,
    SAFE_EXPRESSION_NODES,
    _ResolutionError,
)
from src.models.analysis import (
    CatalogDimensionInfo,
    CatalogJoinEdge,
    CatalogMetricInfo,
    ResolverCatalog,
)


def _column_owner_map(catalog: ResolverCatalog) -> dict[str, set[str]]:
    owners: dict[str, set[str]] = {}
    for table, cols in catalog.tables.items():
        table_l = table.lower()
        for col in cols:
            owners.setdefault(col.lower(), set()).add(table_l)
    return owners


def _resolve_schema_column(
    raw: str,
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> str:
    token = raw.strip()
    if not token:
        raise _ResolutionError("invalid_draft", "Column reference must not be blank")
    lowered = token.lower()
    mapped = catalog.dimensions.get(lowered)
    if mapped is not None:
        token = mapped
        lowered = token.lower()

    tables_lower = {
        tbl.lower(): {c.lower() for c in cols} for tbl, cols in catalog.tables.items()
    }
    if "." in lowered:
        table_name, col_name = lowered.split(".", 1)
        if table_name not in tables_lower or col_name not in tables_lower[table_name]:
            raise _ResolutionError("invalid_draft", f"Unknown schema column '{raw}'")
    else:
        owners = _column_owner_map(catalog).get(lowered, set())
        if len(owners) == 1:
            table_name = next(iter(owners))
            col_name = lowered
        elif len(owners) > 1:
            raise _ResolutionError(
                "clarification_required",
                f"Ambiguous unqualified column '{raw}' across tables {sorted(owners)}",
                missing_fields=[f"column:{raw}"],
            )
        else:
            raise _ResolutionError("invalid_draft", f"Unknown schema column '{raw}'")

    if allowed_tables is not None and table_name not in {
        t.lower() for t in allowed_tables
    }:
        raise _ResolutionError(
            "unavailable",
            f"Access denied to table '{table_name}' referenced by '{raw}'",
            is_access_denied=True,
        )
    if denied_columns is not None:
        denied_lower = {c.strip().lower() for c in denied_columns}
        if col_name in denied_lower or f"{table_name}.{col_name}" in denied_lower:
            raise _ResolutionError(
                "unavailable",
                f"Access denied to protected column '{table_name}.{col_name}'",
                is_access_denied=True,
            )
    return f"{table_name}.{col_name}"


def _dimension_path_signature(
    spec: CatalogDimensionInfo,
) -> tuple[str, tuple[str, ...]]:
    return (
        spec.entity_role.lower(),
        tuple(t.lower() for t in spec.join_path if t and t.strip()),
    )


def _multi_role_dimension_columns(
    catalog: ResolverCatalog,
) -> dict[tuple[str, str], list[CatalogDimensionInfo]]:
    by_col: dict[tuple[str, str], list[CatalogDimensionInfo]] = {}
    for spec in catalog.dimension_specs.values():
        key = (spec.table.lower(), spec.column.lower())
        by_col.setdefault(key, []).append(spec)
    return {
        key: specs
        for key, specs in by_col.items()
        if len({_dimension_path_signature(spec) for spec in specs}) > 1
    }


def _is_many_to_one_edge(
    from_table: str,
    to_table: str,
    catalog: ResolverCatalog,
) -> bool:
    src = from_table.lower()
    dst = to_table.lower()
    for edge in catalog.join_edges:
        ft = edge.from_table.lower()
        tt = edge.to_table.lower()
        card = edge.cardinality.lower()
        if ft == src and tt == dst and card in {"many_to_one", "one_to_one"}:
            return True
        if tt == src and ft == dst and card in {"one_to_many", "one_to_one"}:
            return True
    return False


def _is_strict_many_to_one_edge(
    from_table: str,
    to_table: str,
    catalog: ResolverCatalog,
) -> bool:
    src = from_table.lower()
    dst = to_table.lower()
    for edge in catalog.join_edges:
        ft = edge.from_table.lower()
        tt = edge.to_table.lower()
        card = edge.cardinality.lower()
        if ft == src and tt == dst and card == "many_to_one":
            return True
        if tt == src and ft == dst and card == "one_to_many":
            return True
    return False


def _reaches_many_to_one(
    source_table: str,
    target_table: str,
    catalog: ResolverCatalog,
) -> bool:
    src = source_table.lower()
    dst = target_table.lower()
    if src == dst or not catalog.join_edges:
        return False
    visited = {src}
    queue: deque[str] = deque([src])
    while queue:
        curr = queue.popleft()
        for edge in catalog.join_edges:
            ft = edge.from_table.lower()
            tt = edge.to_table.lower()
            for candidate in (ft, tt):
                if (
                    candidate != curr
                    and candidate not in visited
                    and _is_many_to_one_edge(curr, candidate, catalog)
                ):
                    if candidate == dst:
                        return True
                    visited.add(candidate)
                    queue.append(candidate)
    return False


def _pick_primary_anchor(
    anchor_tables: Sequence[str],
    catalog: ResolverCatalog | None = None,
) -> str:
    lowered = [t.lower() for t in anchor_tables if t and t.strip()]
    if catalog is not None and catalog.join_edges and len(lowered) > 1:
        finest = [
            cand
            for cand in lowered
            if not any(
                _reaches_many_to_one(other, cand, catalog)
                for other in lowered
                if other != cand
            )
        ]
        if finest:
            if "lineitem" in finest:
                return "lineitem"
            if "orders" in finest:
                return "orders"
            return finest[0]
    if "lineitem" in lowered:
        return "lineitem"
    if "orders" in lowered:
        return "orders"
    return lowered[0]


def _has_competing_parent(
    from_table: str,
    to_table: str,
    catalog: ResolverCatalog,
) -> bool:
    src = from_table.lower()
    dst = to_table.lower()
    parents: set[str] = set()
    for edge in catalog.join_edges:
        ft = edge.from_table.lower()
        tt = edge.to_table.lower()
        card = edge.cardinality.lower()
        if tt == dst and card in {"many_to_one", "one_to_one"}:
            parents.add(ft)
        elif ft == dst and card in {"one_to_many", "one_to_one"}:
            parents.add(tt)
    return any(
        alt != src and not _reaches_many_to_one(src, alt, catalog) for alt in parents
    )


def _dimension_pivot_index(
    raw_path: Sequence[str],
    catalog: ResolverCatalog,
) -> int:
    pivot = 0
    for i in range(1, len(raw_path)):
        prev_t, curr_t = raw_path[i - 1], raw_path[i]
        if not _is_many_to_one_edge(prev_t, curr_t, catalog):
            break
        if _has_competing_parent(prev_t, curr_t, catalog):
            break
        try:
            canon = [
                raw_path[0],
                *(
                    step_to
                    for _, step_to, _ in _find_canonical_join_steps(
                        raw_path[0], curr_t, catalog
                    )
                ),
            ]
        except _ResolutionError:
            break
        if list(raw_path[: i + 1]) != canon:
            break
        pivot = i
    return pivot


def _has_non_default_join_path(
    spec: CatalogDimensionInfo,
    catalog: ResolverCatalog,
) -> bool:
    raw_path = [t.lower() for t in spec.join_path if t and t.strip()]
    if not raw_path or not catalog.join_edges:
        return False
    table_name = spec.table.lower()
    if raw_path[-1] != table_name:
        raw_path.append(table_name)
    if len(raw_path) < 2:
        return False
    return _dimension_pivot_index(raw_path, catalog) < len(raw_path) - 1


def _resolve_dimension_join_path(
    spec: CatalogDimensionInfo,
    catalog: ResolverCatalog,
    *,
    anchor_tables: Sequence[str] = (),
) -> list[str]:
    table_name = spec.table.lower()
    raw_path = [t.lower() for t in spec.join_path if t and t.strip()]
    if not raw_path:
        raw_path = [table_name]
    elif raw_path[-1] != table_name:
        raw_path.append(table_name)

    if not anchor_tables:
        return [table_name]

    anchor = _pick_primary_anchor(anchor_tables, catalog)
    if not catalog.join_edges:
        if anchor in raw_path:
            idx = max(i for i, tbl in enumerate(raw_path) if tbl == anchor)
            return raw_path[idx:]
        return [anchor, *raw_path]

    pivot_idx = _dimension_pivot_index(raw_path, catalog)
    role_tail = raw_path[pivot_idx:]
    if anchor in raw_path[: pivot_idx + 1]:
        idx = max(i for i, tbl in enumerate(raw_path[: pivot_idx + 1]) if tbl == anchor)
        return raw_path[idx:]
    if anchor in role_tail:
        tail_idx = role_tail.index(anchor)
        return [*reversed(role_tail[: tail_idx + 1]), *role_tail[1:]]

    prefix_steps = _find_canonical_join_steps(anchor, role_tail[0], catalog)
    return [anchor, *(step_to for _, step_to, _ in prefix_steps), *role_tail[1:]]


def _validate_dimension_spec_rbac(
    spec: CatalogDimensionInfo,
    catalog: ResolverCatalog,
    *,
    anchor_tables: Sequence[str] = (),
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> list[str]:
    _resolve_schema_column(
        f"{spec.table}.{spec.column}",
        catalog,
        allowed_tables=allowed_tables,
        denied_columns=denied_columns,
    )
    req_path = _resolve_dimension_join_path(
        spec,
        catalog,
        anchor_tables=anchor_tables,
    )
    _validate_explicit_path_rbac(
        req_path,
        catalog,
        allowed_tables=allowed_tables,
        denied_columns=denied_columns,
    )
    return req_path


def _question_geographic_dimension(
    raw: str, catalog: ResolverCatalog, question: str
) -> str:
    """Resolve a shared geographic column only when one entity role is named."""
    from src.utils.date_role_evidence import is_negated_at

    token = raw.strip().casefold()
    candidates = [
        spec
        for spec in catalog.dimension_specs.values()
        if token in {spec.column.casefold(), f"{spec.table}.{spec.column}".casefold()}
        and spec.entity_role in {"customer_geography", "supplier_geography"}
    ]
    if len(candidates) < 2:
        return raw
    cues = {
        "customer_geography": ("khách hàng", "khách", "customer", "buyer"),
        "supplier_geography": ("nhà cung cấp", "supplier", "vendor"),
    }
    text = question.casefold()
    mentioned = {
        role
        for role, phrases in cues.items()
        for phrase in phrases
        if re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text)
    }
    if len(mentioned) != 1:
        return raw
    roles = {
        role
        for role in mentioned
        for phrase in cues[role]
        for match in re.finditer(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text)
        if not is_negated_at(text, match.start())
    }
    selected = [spec for spec in candidates if spec.entity_role in roles]
    return selected[0].dimension_id if len(selected) == 1 else raw


def _resolve_dimension_or_column(
    raw: str,
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
    anchor_tables: Sequence[str] = (),
) -> str:
    token = raw.strip()
    if not token:
        raise _ResolutionError("invalid_draft", "Column reference must not be blank")
    lowered = token.lower()

    if catalog.dimension_specs:
        multi_role = _multi_role_dimension_columns(catalog)
        matched_spec: CatalogDimensionInfo | None = None
        for spec in catalog.dimension_specs.values():
            if spec.dimension_id.lower() == lowered:
                matched_spec = spec
                break
        if matched_spec is None:
            alias_matches = [
                spec
                for spec in catalog.dimension_specs.values()
                if any(alias.strip().lower() == lowered for alias in spec.aliases)
            ]
            if len(alias_matches) == 1:
                matched_spec = alias_matches[0]
            elif len(alias_matches) > 1:
                raise _ResolutionError(
                    "clarification_required",
                    f"Ambiguous dimension '{raw}' matches: {', '.join(sorted(s.dimension_id for s in alias_matches))}",
                    missing_fields=[f"dimension:{raw}"],
                )

        if matched_spec is not None:
            table_name = matched_spec.table.lower()
            col_name = matched_spec.column.lower()
            _validate_dimension_spec_rbac(
                matched_spec,
                catalog,
                anchor_tables=anchor_tables,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
            if (table_name, col_name) in multi_role or _has_non_default_join_path(
                matched_spec, catalog
            ):
                return matched_spec.dimension_id
            return f"{table_name}.{col_name}"

        candidate_col = _resolve_schema_column(
            token,
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )
        tbl_part, col_part = candidate_col.split(".", 1)
        if (tbl_part, col_part) in multi_role:
            options = sorted(
                spec.dimension_id for spec in multi_role[(tbl_part, col_part)]
            )
            raise _ResolutionError(
                "clarification_required",
                f"Ambiguous role for '{raw}': specify one of {', '.join(options)}",
                missing_fields=[f"dimension:{raw}"],
            )
    else:
        candidate_col = _resolve_schema_column(
            token,
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )
        tbl_part = candidate_col.split(".", 1)[0]

    if anchor_tables and catalog.join_edges:
        _validate_table_connection_rbac(
            _pick_primary_anchor(anchor_tables, catalog),
            tbl_part,
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )
    return candidate_col


def canonicalize_filter_column_key(
    raw: str,
    catalog: ResolverCatalog | None = None,
    *,
    allowed_tables: set[str] | None = None,
    denied_columns: set[str] | None = None,
) -> str:
    """Resolve a filter column or dimension alias to its canonical catalog key."""
    token = raw.strip()
    if not token:
        return ""
    eff_catalog = catalog or build_default_resolver_catalog()
    try:
        return _resolve_dimension_or_column(
            token,
            eff_catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        ).lower()
    except _ResolutionError:
        try:
            return _resolve_schema_column(
                token,
                eff_catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            ).lower()
        except _ResolutionError:
            return token.lower()


def _canonical_unit_fields(unit_text: str) -> tuple[str | None, str | None]:
    lowered = unit_text.strip().lower()
    if lowered.startswith("money"):
        return "money", "money"
    if lowered.startswith("percentage"):
        return "percentage", "percentage_0_100"
    if lowered.startswith("count"):
        return "count", "count"
    if lowered:
        return lowered, lowered
    return None, None


def build_default_resolver_catalog(
    *,
    custom_dimensions: Mapping[str, Any] | None = None,
) -> ResolverCatalog:
    """Build ResolverCatalog directly from the single canonical schema_context registry."""
    from src.utils.schema_context import (
        TPCH_DATE_ROLES,
        TPCH_TABLE_COLUMNS,
        get_dimensions,
        get_join_relationships,
        get_semantic_metrics,
    )

    tables = {tbl.lower(): frozenset(cols) for tbl, cols in TPCH_TABLE_COLUMNS.items()}
    date_roles = frozenset(TPCH_DATE_ROLES.keys()) | NON_TEMPORAL_DATE_ROLES
    date_role_columns = {
        role_id.lower(): f"{role.table.lower()}.{role.column.lower()}"
        for role_id, role in TPCH_DATE_ROLES.items()
    }
    join_edges = tuple(
        CatalogJoinEdge(
            from_table=rel.from_table.lower(),
            to_table=rel.to_table.lower(),
            join_keys=tuple((fc.lower(), tc.lower()) for fc, tc in rel.join_keys),
            role=rel.role,
            cardinality=rel.cardinality,
        )
        for rel in get_join_relationships()
    )

    metrics: dict[str, CatalogMetricInfo] = {}
    for metric_id, metric in get_semantic_metrics().items():
        is_snapshot = metric.date_semantics == "snapshot"
        default_role = (
            "snapshot"
            if is_snapshot
            else (metric.default_date_role or "not_applicable")
        )
        allowed_roles = (
            ("snapshot",)
            if is_snapshot
            else (metric.allowed_date_roles or ("not_applicable",))
        )
        unit_kind, display_unit = _canonical_unit_fields(metric.unit)
        aliases = tuple(dict.fromkeys((metric.vietnamese_name, *metric.aliases)))
        default_terms = ("doanh thu", "revenue") if metric_id == "net_revenue" else ()
        default_source = "catalog_default" if metric_id == "net_revenue" else None
        metrics[metric_id] = CatalogMetricInfo(
            metric_id=metric_id,
            version=metric.version,
            aliases=aliases,
            default_for_terms=default_terms,
            default_source=default_source,
            default_date_role=default_role,
            allowed_date_roles=allowed_roles,
            unit_kind=unit_kind,
            display_unit=display_unit,
            is_snapshot=is_snapshot,
            required_tables=tuple(metric.required_tables),
            required_columns=tuple(metric.required_columns),
        )

    raw_dims = get_dimensions() if custom_dimensions is None else custom_dimensions
    dim_specs: dict[str, CatalogDimensionInfo] = {}
    role_counts: dict[tuple[str, str], set[tuple[str, tuple[str, ...]]]] = {}
    for dim in raw_dims.values():
        key = (dim.table.lower(), dim.column.lower())
        spec_info = CatalogDimensionInfo(
            dimension_id=dim.dimension_id,
            table=dim.table,
            column=dim.column,
            entity_role=dim.entity_role,
            join_path=tuple(dim.join_path),
            aliases=(dim.vietnamese_name,),
            filter_cues=dim.filter_cues,
        )
        role_counts.setdefault(key, set()).add(_dimension_path_signature(spec_info))
        dim_specs[dim.dimension_id] = spec_info

    dimensions: dict[str, str] = {}
    for dim in raw_dims.values():
        key = (dim.table.lower(), dim.column.lower())
        if len(role_counts.get(key, set())) > 1:
            continue
        target = f"{dim.table.lower()}.{dim.column.lower()}"
        dimensions[dim.dimension_id.lower()] = target
        dimensions[dim.vietnamese_name.lower()] = target

    # Unambiguous schema aliases used for entity keys and common column names.
    for alias, target in {
        "orderkey": "orders.o_orderkey",
        "order_id": "orders.o_orderkey",
        "total_price": "orders.o_totalprice",
        "part_manufacturer": "part.p_mfgr",
        "part_container": "part.p_container",
        "customer": "customer.c_custkey",
        "supplier": "supplier.s_suppkey",
        "part": "part.p_partkey",
    }.items():
        table, column = target.split(".", 1)
        if column in {c.lower() for c in tables.get(table, ())}:
            dimensions.setdefault(alias, target)

    from src.utils.categorical_search import CATEGORICAL_REGISTRY

    categorical_values: dict[str, set[str]] = {}
    categorical_aliases: dict[str, set[str]] = {}
    for entry in CATEGORICAL_REGISTRY:
        for alias in (entry.value, *entry.aliases):
            categorical_aliases.setdefault(alias.strip().casefold(), set()).add(entry.value.strip())
        column = f"{entry.table}.{entry.column}".lower()
        categorical_values.setdefault(entry.value.strip().casefold(), set()).add(column)

    return ResolverCatalog(
        categorical_values={key: frozenset(cols) for key, cols in categorical_values.items()},
        categorical_aliases={key: frozenset(vals) for key, vals in categorical_aliases.items()},
        tables=tables,
        metrics=metrics,
        date_roles=date_roles,
        dimensions=dimensions,
        dimension_specs=dim_specs,
        date_role_columns=date_role_columns,
        join_edges=join_edges,
    )


def _find_canonical_join_steps(
    source_table: str,
    target_table: str,
    catalog: ResolverCatalog,
) -> list[tuple[str, str, CatalogJoinEdge]]:
    """Find shortest canonical join path without bypassing RBAC restrictions."""
    src = source_table.lower()
    dst = target_table.lower()
    if src == dst or not catalog.join_edges:
        return []

    valid_tables = {t.lower() for t in catalog.tables}
    graph: dict[str, list[tuple[str, CatalogJoinEdge]]] = {}
    for edge in catalog.join_edges:
        ft = edge.from_table.lower()
        tt = edge.to_table.lower()
        if valid_tables and (ft not in valid_tables or tt not in valid_tables):
            continue
        graph.setdefault(ft, []).append((tt, edge))
        graph.setdefault(tt, []).append((ft, edge))

    visited: set[tuple[str, str | None]] = {(src, None)}
    queue: deque[tuple[str, list[tuple[str, str, CatalogJoinEdge]]]] = deque(
        [(src, [])]
    )
    while queue:
        curr, steps = queue.popleft()
        if curr == dst:
            return steps
        prev = steps[-1][0] if steps else None
        seen_tables = {src, *(step_to for _, step_to, _ in steps)}
        for nbr, edge in graph.get(curr, ()):
            if nbr in seen_tables:
                continue
            # Guard against chasm-trap peaks (many_to_one up into a shared parent, then one_to_many down)
            if (
                prev is not None
                and _is_strict_many_to_one_edge(prev, curr, catalog)
                and _is_strict_many_to_one_edge(nbr, curr, catalog)
            ):
                continue
            state_key = (nbr, curr)
            if state_key not in visited:
                visited.add(state_key)
                queue.append((nbr, [*steps, (curr, nbr, edge)]))

    raise _ResolutionError(
        "unavailable",
        f"No canonical join path between '{source_table}' and '{target_table}'",
    )


def _validate_join_edge_rbac(
    step_from: str,
    step_to: str,
    edge: CatalogJoinEdge,
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> None:
    if allowed_tables is not None:
        allowed_lower = {t.lower() for t in allowed_tables}
        for tbl in (step_from.lower(), step_to.lower()):
            if tbl not in allowed_lower:
                raise _ResolutionError(
                    "unavailable",
                    f"Access denied to table '{tbl}' required for join '{step_from} -> {step_to}'",
                    is_access_denied=True,
                )
    for from_col, to_col in edge.join_keys:
        _resolve_schema_column(
            f"{edge.from_table}.{from_col}",
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )
        _resolve_schema_column(
            f"{edge.to_table}.{to_col}",
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )


def _validate_table_connection_rbac(
    source_table: str,
    target_table: str,
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> None:
    for step_from, step_to, edge in _find_canonical_join_steps(
        source_table, target_table, catalog
    ):
        _validate_join_edge_rbac(
            step_from,
            step_to,
            edge,
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )


def _validate_explicit_path_rbac(
    tables_path: Sequence[str],
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> None:
    path = [t.lower() for t in tables_path if t and t.strip()]
    if allowed_tables is not None:
        allowed_lower = {t.lower() for t in allowed_tables}
        for tbl in path:
            if tbl not in allowed_lower:
                raise _ResolutionError(
                    "unavailable",
                    f"Access denied to table '{tbl}' in required join path",
                    is_access_denied=True,
                )
    if not catalog.join_edges or len(path) < 2:
        return
    for tbl_a, tbl_b in pairwise(path):
        if tbl_a == tbl_b:
            continue
        direct = [
            edge
            for edge in catalog.join_edges
            if {edge.from_table.lower(), edge.to_table.lower()} == {tbl_a, tbl_b}
        ]
        if direct:
            for edge in direct:
                _validate_join_edge_rbac(
                    tbl_a,
                    tbl_b,
                    edge,
                    catalog,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                )
        else:
            _validate_table_connection_rbac(
                tbl_a,
                tbl_b,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )


def _extract_expression_tables(expression: str) -> list[str]:
    parsed = sqlglot.parse_one(expression, read="duckdb")
    seen: list[str] = []
    for col in parsed.find_all(exp.Column):
        if col.table:
            tbl = col.table.lower()
            if tbl not in seen:
                seen.append(tbl)
    return seen


def _validate_adhoc_expression(
    expression: str,
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
    fallback_anchor_table: str | None = None,
) -> str:
    stripped = expression.strip()
    if not stripped:
        raise _ResolutionError("invalid_draft", "Ad-hoc expression must not be blank")
    try:
        parsed = sqlglot.parse_one(stripped, read="duckdb")
    except sqlglot.errors.ParseError as exc:
        raise _ResolutionError(
            "invalid_draft", f"Invalid ad-hoc expression syntax: {exc}"
        ) from exc

    forbidden = (
        exp.DML,
        exp.DDL,
        exp.Command,
        exp.Select,
        exp.Subquery,
        exp.Union,
        exp.Star,
        exp.Anonymous,
    )
    for node in parsed.walk():
        if (
            isinstance(node, exp.Star)
            and isinstance(node.parent, exp.Count)
            and node.parent.this is node
            and not any(node.args.values())
        ):
            continue
        if isinstance(node, forbidden):
            raise _ResolutionError(
                "unavailable",
                f"Unsafe SQL construct '{type(node).__name__}' is forbidden in ad-hoc expressions",
                is_access_denied=True,
            )
        if not isinstance(node, SAFE_EXPRESSION_NODES):
            raise _ResolutionError(
                "unavailable",
                f"Unsupported expression node '{type(node).__name__}' in ad-hoc expression",
                is_access_denied=True,
            )

    columns = list(parsed.find_all(exp.Column))
    has_count_star = any(
        isinstance(node, exp.Count) and isinstance(node.this, exp.Star)
        for node in parsed.walk()
    )
    if not columns:
        if has_count_star and fallback_anchor_table:
            tbl_norm = fallback_anchor_table.strip().lower()
            if allowed_tables is not None and tbl_norm not in {
                t.lower() for t in allowed_tables
            }:
                raise _ResolutionError(
                    "unavailable",
                    f"Access denied to anchor table '{tbl_norm}' for COUNT(*)",
                    is_access_denied=True,
                )
            return parsed.sql(dialect="duckdb")
        raise _ResolutionError(
            "invalid_draft",
            "Ad-hoc expression must reference at least one valid schema column",
        )
    expr_tables: list[str] = []
    for col in columns:
        if (
            col.db
            or col.catalog
            or len(col.parts) > 2
            or not isinstance(col.this, exp.Identifier)
        ):
            raise _ResolutionError(
                "unavailable",
                f"Unsafe SQL qualified column '{col.sql(dialect='duckdb')}' is forbidden in ad-hoc expressions",
                is_access_denied=True,
            )
        ref = f"{col.table}.{col.name}" if col.table else col.name
        canonical = _resolve_schema_column(
            ref,
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )
        table_name, col_name = canonical.split(".", 1)
        if table_name not in expr_tables:
            expr_tables.append(table_name)
        col.set("this", exp.to_identifier(col_name))
        col.set("table", exp.to_identifier(table_name))
        col.set("db", None)
        col.set("catalog", None)
    if len(expr_tables) > 1 and catalog.join_edges:
        for tbl in expr_tables[1:]:
            _validate_table_connection_rbac(
                expr_tables[0],
                tbl,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
    return parsed.sql(dialect="duckdb")
