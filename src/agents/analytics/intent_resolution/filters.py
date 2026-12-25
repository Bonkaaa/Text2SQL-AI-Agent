"""Filter, sort and patch-conflict resolution."""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any, Literal

from src.agents.analytics.intent_resolution._common import _ResolutionError
from src.agents.analytics.intent_resolution.catalog import (
    _question_geographic_dimension,
    _resolve_dimension_or_column,
)
from src.agents.analytics.intent_resolution.metrics import _match_scope_metric_id
from src.models.analysis import (
    AnalysisContext,
    AnalysisIntentDraft,
    FilterDraft,
    ResolvedFilter,
    ResolvedMetricRef,
    ResolvedSort,
    ResolverCatalog,
    SortDraft,
)
from src.utils.date_role_evidence import is_negated_at


def _validate_filter(
    item: FilterDraft,
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
    anchor_tables: Sequence[str] = (),
    question: str = "",
) -> ResolvedFilter:
    column = _resolve_dimension_or_column(
        _question_geographic_dimension(item.column, catalog, question),
        catalog,
        allowed_tables=allowed_tables,
        denied_columns=denied_columns,
        anchor_tables=anchor_tables,
    )
    # Resolve only exact catalog values mentioned in the current request.
    # Explicit column references and conflicting values require confirmation.
    values = item.values if item.operator in {"in", "not_in"} else [item.value]
    # A directly named dimension can disambiguate a free-text value even when
    # that value is absent from the categorical registry.
    if item.operator == "eq" and item.value:
        question_folded = question.casefold()
        current_spec = next(
            (s for s in catalog.dimension_specs.values() if s.dimension_id == column),
            None,
        )
        table = current_spec.table if current_spec else column.partition(".")[0]
        matches = [
            spec
            for spec in catalog.dimension_specs.values()
            if spec.table.casefold() == table.casefold()
            and any(
                not is_negated_at(question_folded, match.start())
                for cue in spec.filter_cues
                for match in re.finditer(
                    r"(?<!\w)" + re.escape(cue.casefold()) + r"\s+[\"'“‘]?"
                    + re.escape(item.value.strip().casefold()) + r"(?!\w)",
                    question_folded,
                )
            )
        ]
        if len(matches) > 1:
            raise _ResolutionError(
                "clarification_required",
                "Cần xác nhận chiều dữ liệu dùng để lọc.",
                missing_fields=["filters"],
            )
        if len(matches) == 1:
            spec = matches[0]
            current_column = current_spec.column if current_spec else column.split(".")[-1]
            if (
                current_column.casefold() != spec.column.casefold()
                and re.search(
                    r"(?<!\w)" + re.escape(current_column.casefold()) + r"(?!\w)",
                    question_folded,
                )
            ):
                raise _ResolutionError(
                    "clarification_required",
                    "Cột lọc được nêu rõ khác với chiều dữ liệu được mô tả.",
                    missing_fields=["filters"],
                )
            column = _resolve_dimension_or_column(
                f"{spec.table}.{spec.column}",
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
                anchor_tables=anchor_tables,
            )
    normalized = []
    for value in values:
        aliases = catalog.categorical_aliases.get(
            (value or "").strip().casefold(), frozenset()
        )
        normalized.append(
            next(iter(aliases)).casefold()
            if len(aliases) == 1
            else (value or "").strip().casefold()
        )
    candidate_sets = [
        catalog.categorical_values.get(v, frozenset()) for v in normalized
    ]
    if candidate_sets and not all(candidate_sets):
        for value, candidates in zip(normalized, candidate_sets, strict=True):
            if (
                candidates
                and column.lower() not in candidates
                and (
                    re.search(
                        r"(?<!\w)" + re.escape(value) + r"(?!\w)",
                        question,
                        re.IGNORECASE,
                    )
                    or any(
                        re.search(
                            r"(?<!\w)" + re.escape(alias) + r"(?!\w)",
                            question,
                            re.IGNORECASE,
                        )
                        for alias, canonical in catalog.categorical_aliases.items()
                        if value in {c.casefold() for c in canonical}
                    )
                )
            ):
                raise _ResolutionError(
                    "clarification_required",
                    "Một số giá trị lọc có thể thuộc chiều dữ liệu khác. Vui lòng xác nhận cột cần lọc.",
                    missing_fields=["filters"],
                )
    if candidate_sets and all(candidate_sets):
        common = set.intersection(*(set(c) for c in candidate_sets))
        # Compare catalog values with the physical column while retaining the
        # dimension ID, which carries the entity role and join path.
        spec = next(
            (s for s in catalog.dimension_specs.values() if s.dimension_id.lower() == column.lower()),
            None,
        )
        physical_column = f"{spec.table}.{spec.column}".lower() if spec else column.lower()
        mentioned = all(
            any(
                re.search(
                    r"(?<!\w)" + re.escape(alias) + r"(?!\w)", question, re.IGNORECASE
                )
                for alias, canonical in catalog.categorical_aliases.items()
                if v in {c.casefold() for c in canonical}
            )
            or re.search(r"(?<!\w)" + re.escape(v) + r"(?!\w)", question, re.IGNORECASE)
            for v in normalized
        )
        if mentioned and (physical_column not in common or len(common) > 1):
            aliases = [column, column.split(".")[-1], item.column]
            aliases.extend(
                k for k, v in catalog.dimensions.items() if v.lower() == column.lower()
            )
            explicit_column = any(
                re.search(
                    r"(?<!\w)" + re.escape(alias) + r"(?!\w)", question, re.IGNORECASE
                )
                for alias in aliases
                if alias
            )
            if explicit_column and physical_column in common:
                pass
            elif len(common) == 1 and not explicit_column:
                column = _resolve_dimension_or_column(
                    next(iter(common)),
                    catalog,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                    anchor_tables=anchor_tables,
                )
            else:
                raise _ResolutionError(
                    "clarification_required",
                    "Giá trị lọc có thể thuộc chiều dữ liệu khác. Vui lòng xác nhận cột cần lọc.",
                    missing_fields=["filters"],
                )
    canonical_values = []
    for value in values:
        matches = catalog.categorical_aliases.get(
            (value or "").strip().casefold(), frozenset()
        )
        canonical_values.append(next(iter(matches)) if len(matches) == 1 else value)
    item = item.model_copy(
        update=(
            {"values": canonical_values}
            if item.operator in {"in", "not_in"}
            else {"value": canonical_values[0]}
        )
    )
    if item.operator in {"in", "not_in"}:
        if not item.values or item.value is not None:
            raise _ResolutionError(
                "invalid_draft",
                f"Filter on '{item.column}' with operator '{item.operator}' requires non-empty values and no scalar value",
            )
        return ResolvedFilter(
            column=column, operator=item.operator, value=None, values=list(item.values)
        )
    if item.value is None or item.values:
        raise _ResolutionError(
            "invalid_draft",
            f"Filter on '{item.column}' with operator '{item.operator}' requires a scalar value and empty values list",
        )
    return ResolvedFilter(
        column=column, operator=item.operator, value=item.value, values=[]
    )


def _check_patch_conflicts(
    draft: AnalysisIntentDraft,
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> list[str]:
    conflicts: list[str] = []
    field_values: dict[str, Any] = {
        "metrics": draft.metrics,
        "period": draft.period,
        "time_grain": draft.time_grain,
        "baseline": draft.baseline,
        "date_role": draft.date_role,
        "dimensions": draft.dimensions,
        "filters": draft.filters,
        "sort": draft.sort,
        "top_n": draft.top_n,
        "sample_floor": draft.sample_floor,
    }
    for name in draft.clear_fields:
        if field_values[name] is not None:
            conflicts.append(name)

    if draft.clear_filter_columns and draft.filters:
        cleared_cols = {
            _resolve_dimension_or_column(
                col,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
            for col in draft.clear_filter_columns
        }
        for flt in draft.filters:
            resolved_col = _resolve_dimension_or_column(
                flt.column,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
            if resolved_col in cleared_cols:
                conflicts.append(f"filters:{resolved_col}")
    return sorted(set(conflicts))


def _resolve_sort(
    sort_draft: SortDraft | None,
    *,
    clear_sort: bool,
    metrics: list[ResolvedMetricRef],
    dimensions: list[str],
    catalog: ResolverCatalog,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
    anchor_tables: Sequence[str],
    filters: Sequence[ResolvedFilter],
    can_inherit: bool,
    inherited_context: AnalysisContext | None,
    inherited_metric_ids: set[str],
    dimensions_replaced: bool,
) -> tuple[ResolvedSort | None, Literal["explicit", "inherited"] | None, str | None]:
    valid_sort_targets = {metric.metric_id for metric in metrics} | set(dimensions)

    if clear_sort:
        return None, None, None

    if sort_draft is not None:
        raw_by = sort_draft.by.strip()
        matched_by = _match_scope_metric_id(
            raw_by,
            metrics,
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )
        if matched_by is None:
            label_hits = [
                metric.metric_id for metric in metrics
                if metric.label and metric.label.strip().casefold() == raw_by.casefold()
            ]
            if len(label_hits) == 1:
                matched_by = label_hits[0]
        if matched_by is not None:
            resolved_by = matched_by
        elif raw_by in valid_sort_targets:
            resolved_by = raw_by
        else:
            resolved_by = _resolve_dimension_or_column(
                raw_by,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
                anchor_tables=anchor_tables,
            )

        resolved_tie = None
        if sort_draft.tie_breaker:
            tie_raw = sort_draft.tie_breaker.strip()
            matched_tie = _match_scope_metric_id(
                tie_raw,
                metrics,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
            if matched_tie is not None:
                resolved_tie = matched_tie
            elif tie_raw in valid_sort_targets:
                resolved_tie = tie_raw
            else:
                resolved_tie = _resolve_dimension_or_column(
                    tie_raw,
                    catalog,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                    anchor_tables=anchor_tables,
                )
        return (
            ResolvedSort(
                by=resolved_by,
                direction=sort_draft.direction,
                tie_breaker=resolved_tie,
            ),
            "explicit",
            None,
        )

    if not can_inherit or inherited_context is None or inherited_context.sort is None:
        return None, None, None

    inherited_sort = inherited_context.sort
    inherited_by = inherited_sort.by
    inherited_tie = inherited_sort.tie_breaker
    removed_dim_cols = (
        set(inherited_context.dimensions) - set(dimensions)
        if dimensions_replaced
        else set()
    )
    retained_tables = (
        set(anchor_tables)
        | {dimension.split(".")[0] for dimension in dimensions if "." in dimension}
        | {flt.column.split(".")[0] for flt in filters if "." in flt.column}
    )
    removed_dim_tables = {
        column.split(".")[0] for column in removed_dim_cols if "." in column
    } - retained_tables

    def bound_to_removed_dimension(target: str | None) -> bool:
        if not dimensions_replaced or target is None:
            return False
        if target in removed_dim_cols:
            return True
        return "." in target and target.split(".")[0] in removed_dim_tables

    if bound_to_removed_dimension(inherited_by):
        return None, None, None

    by_compatible = (
        inherited_by in valid_sort_targets or inherited_by not in inherited_metric_ids
    )
    tie_compatible = (
        inherited_tie is None
        or bound_to_removed_dimension(inherited_tie)
        or inherited_tie in valid_sort_targets
        or inherited_tie not in inherited_metric_ids
    )
    if by_compatible and tie_compatible:
        cleaned_tie = (
            None if bound_to_removed_dimension(inherited_tie) else inherited_tie
        )
        return (
            inherited_sort.model_copy(deep=True, update={"tie_breaker": cleaned_tie}),
            "inherited",
            None,
        )

    return (
        None,
        None,
        f"Inherited sort target '{inherited_by}' is no longer compatible with the updated metrics; please confirm sort order or clear sort",
    )
