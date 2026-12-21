"""Source identity, inherited scope and version compatibility checks."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from src.agents.analytics.intent_resolution._common import (
    BUILTIN_SAMPLE_COUNTERS,
    LINE_COUNTER_ALIASES,
    NON_TEMPORAL_DATE_ROLES,
    _ResolutionError,
)
from src.agents.analytics.intent_resolution.catalog import (
    _extract_expression_tables,
    _has_non_default_join_path,
    _pick_primary_anchor,
    _resolve_dimension_or_column,
    _resolve_schema_column,
    _validate_adhoc_expression,
    _validate_dimension_spec_rbac,
    _validate_table_connection_rbac,
    build_default_resolver_catalog,
)
from src.agents.analytics.intent_resolution.metrics import _validate_catalog_metric_rbac
from src.models.analysis import (
    AnalysisContext,
    ResolvedFilter,
    ResolvedMetricRef,
    ResolvedSampleFloor,
    ResolvedSort,
    ResolverCatalog,
    SourceIdentity,
)


def _context_digest(payload: dict[str, Any]) -> str:
    canonical = json.dumps(
        payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _validate_date_role_rbac(
    date_role: str | None,
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> str | None:
    if date_role is None:
        return None
    role_norm = date_role.strip().lower()
    if role_norm in NON_TEMPORAL_DATE_ROLES or not catalog.date_role_columns:
        return None
    col_ref = {k.lower(): v for k, v in catalog.date_role_columns.items()}.get(
        role_norm
    )
    if col_ref is None:
        raise _ResolutionError(
            "unavailable",
            f"Date role '{date_role}' has no mapped schema column in catalog",
        )
    canonical = _resolve_schema_column(
        col_ref,
        catalog,
        allowed_tables=allowed_tables,
        denied_columns=denied_columns,
    )
    return canonical.split(".", 1)[0]


def _collect_metric_anchor_tables(
    metrics: Sequence[ResolvedMetricRef],
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> list[str]:
    anchor_tables: list[str] = []
    for metric in metrics:
        if metric.definition_source == "catalog":
            info = catalog.metrics.get(metric.metric_id)
            if info is None:
                raise _ResolutionError(
                    "unavailable",
                    f"Unknown metric '{metric.metric_id}' is not registered in the semantic catalog",
                )
            _validate_catalog_metric_rbac(
                info,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
            for tbl in info.required_tables:
                tbl_l = tbl.lower()
                if tbl_l not in anchor_tables:
                    anchor_tables.append(tbl_l)
        else:
            if not metric.expression or not metric.expression.strip():
                raise _ResolutionError(
                    "invalid_draft",
                    f"Non-catalog metric '{metric.metric_id}' is missing its expression",
                )
            normalized_sql = _validate_adhoc_expression(
                metric.expression,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
            for tbl_l in _extract_expression_tables(normalized_sql):
                if tbl_l not in anchor_tables:
                    anchor_tables.append(tbl_l)
    return anchor_tables


def _scope_ref_endpoint(
    raw_ref: str,
    catalog: ResolverCatalog,
    *,
    anchor_tables: Sequence[str] = (),
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> str:
    token_l = raw_ref.strip().lower()
    specs_by_id = {k.lower(): v for k, v in catalog.dimension_specs.items()}
    spec = specs_by_id.get(token_l)
    canonical: str | None = None
    if spec is None:
        canonical = _resolve_dimension_or_column(
            raw_ref,
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
            anchor_tables=anchor_tables,
        )
        spec = specs_by_id.get(canonical.lower())
        if spec is None and "." in canonical:
            tbl_part, col_part = canonical.split(".", 1)
            matches = [
                candidate
                for candidate in catalog.dimension_specs.values()
                if candidate.table.lower() == tbl_part
                and candidate.column.lower() == col_part
                and not _has_non_default_join_path(candidate, catalog)
            ]
            if len(matches) == 1:
                spec = matches[0]
    if spec is not None:
        req_path = _validate_dimension_spec_rbac(
            spec,
            catalog,
            anchor_tables=anchor_tables,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )
        return req_path[0]
    assert canonical is not None
    return canonical.split(".", 1)[0]


def _validate_scope_dependencies(
    *,
    metrics: Sequence[ResolvedMetricRef],
    date_role: str | None,
    dimensions: Sequence[str],
    filters: Sequence[ResolvedFilter],
    sort_spec: ResolvedSort | None,
    sample_floor: ResolvedSampleFloor | None,
    catalog: ResolverCatalog,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> None:
    """Validate all RBAC table, column, date-role, and canonical join dependencies for a scope."""
    metric_anchor_tables = _collect_metric_anchor_tables(
        metrics,
        catalog,
        allowed_tables=allowed_tables,
        denied_columns=denied_columns,
    )
    active_metric_ids = {m.metric_id for m in metrics}
    endpoint_tables: list[str] = []

    def _add_endpoint(tbl: str | None) -> None:
        if tbl and tbl not in endpoint_tables:
            endpoint_tables.append(tbl)

    _add_endpoint(
        _validate_date_role_rbac(
            date_role,
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )
    )
    for dim in dimensions:
        _add_endpoint(
            _scope_ref_endpoint(
                dim,
                catalog,
                anchor_tables=metric_anchor_tables,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
        )
    for flt in filters:
        _add_endpoint(
            _scope_ref_endpoint(
                flt.column,
                catalog,
                anchor_tables=metric_anchor_tables,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
        )
    if sort_spec is not None:
        if sort_spec.by not in active_metric_ids:
            _add_endpoint(
                _scope_ref_endpoint(
                    sort_spec.by,
                    catalog,
                    anchor_tables=metric_anchor_tables,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                )
            )
        if sort_spec.tie_breaker and sort_spec.tie_breaker not in active_metric_ids:
            _add_endpoint(
                _scope_ref_endpoint(
                    sort_spec.tie_breaker,
                    catalog,
                    anchor_tables=metric_anchor_tables,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                )
            )
    if sample_floor is not None:
        target = LINE_COUNTER_ALIASES.get(
            sample_floor.metric_or_column.strip().lower(),
            sample_floor.metric_or_column.strip(),
        )
        if (
            target.lower() not in BUILTIN_SAMPLE_COUNTERS
            and target not in active_metric_ids
        ):
            _add_endpoint(
                _scope_ref_endpoint(
                    target,
                    catalog,
                    anchor_tables=metric_anchor_tables,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                )
            )

    if metric_anchor_tables and catalog.join_edges:
        primary_anchor = _pick_primary_anchor(metric_anchor_tables, catalog)
        for tbl in [*metric_anchor_tables, *endpoint_tables]:
            _validate_table_connection_rbac(
                primary_anchor,
                tbl,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )


def _revalidate_inherited_context(
    inherited_context: AnalysisContext,
    catalog: ResolverCatalog,
    *,
    allowed_tables: set[str] | None,
    denied_columns: set[str] | None,
) -> tuple[str | None, str | None]:
    """Revalidate inherited scope references against the current catalog and RBAC."""
    try:
        missing_catalog_metric: str | None = None
        for old_metric in inherited_context.metrics:
            if old_metric.definition_source == "catalog":
                if catalog.metrics.get(old_metric.metric_id) is None:
                    missing_catalog_metric = old_metric.metric_id
                    break
            else:
                if not old_metric.expression or not old_metric.expression.strip():
                    return (
                        "inherited_scope_stale",
                        f"Inherited non-catalog metric '{old_metric.metric_id}' is missing its expression",
                    )

        # Check non-metric scope RBAC dependencies even if a catalog metric was removed,
        # and run full dependency RBAC BEFORE checking catalog metric version drift so an
        # RBAC denial always takes precedence over metric_version_mismatch.
        if missing_catalog_metric is not None:
            present_metrics = [
                m
                for m in inherited_context.metrics
                if m.definition_source != "catalog"
                or catalog.metrics.get(m.metric_id) is not None
            ]
            _validate_scope_dependencies(
                metrics=present_metrics,
                date_role=inherited_context.date_role,
                dimensions=inherited_context.dimensions,
                filters=inherited_context.filters,
                sort_spec=inherited_context.sort,
                sample_floor=inherited_context.sample_floor,
                catalog=catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
            return (
                "metric_version_mismatch",
                f"Inherited metric '{missing_catalog_metric}' version is incompatible with current catalog",
            )

        _validate_scope_dependencies(
            metrics=inherited_context.metrics,
            date_role=inherited_context.date_role,
            dimensions=inherited_context.dimensions,
            filters=inherited_context.filters,
            sort_spec=inherited_context.sort,
            sample_floor=inherited_context.sample_floor,
            catalog=catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )

        for old_metric in inherited_context.metrics:
            if old_metric.definition_source == "catalog":
                cat_metric = catalog.metrics.get(old_metric.metric_id)
                if cat_metric is None or cat_metric.version != old_metric.version:
                    return (
                        "metric_version_mismatch",
                        f"Inherited metric '{old_metric.metric_id}' version is incompatible with current catalog",
                    )
        if inherited_context.date_role is not None:
            inherited_role = inherited_context.date_role.strip().lower()
            if inherited_role not in catalog.date_roles:
                return (
                    "inherited_scope_stale",
                    f"Inherited date_role '{inherited_context.date_role}' is no longer in current catalog.date_roles",
                )
            is_valid_all_available_role = (
                inherited_role == "not_applicable"
                and inherited_context.period is not None
                and inherited_context.period.kind == "all_available"
            )
            if not is_valid_all_available_role:
                for old_metric in inherited_context.metrics:
                    if old_metric.definition_source == "catalog":
                        cat_metric = catalog.metrics.get(old_metric.metric_id)
                        if (
                            cat_metric is not None
                            and cat_metric.allowed_date_roles
                            and inherited_role not in cat_metric.allowed_date_roles
                        ):
                            return (
                                "inherited_scope_stale",
                                f"Inherited date_role '{inherited_role}' is no longer allowed for metric '{cat_metric.metric_id}'",
                            )
    except _ResolutionError as exc:
        reason = (
            "inherited_scope_access_denied"
            if exc.is_access_denied
            else "inherited_scope_stale"
        )
        return reason, exc.message
    return None, None


@dataclass(frozen=True)
class SourceVersionCheckResult:
    """Unified result of comparing stored context/snapshot identity against current source & catalog versions."""

    is_compatible: bool
    reason: str | None = None
    detail: str | None = None


def validate_source_and_metric_versions(
    *,
    previous_source_id: str | None,
    previous_source_snapshot: str | None,
    previous_source_generation: int | None = None,
    previous_source_trusted: bool | None = None,
    previous_metric_versions: Mapping[str, str | None] | None = None,
    current_source_id: str | None = None,
    current_source_snapshot: str | None = None,
    current_source_generation: int | None = None,
    current_source_trusted: bool = True,
    current_source_untrusted_reason: str | None = None,
    current_metric_versions: Mapping[str, str] | None = None,
) -> SourceVersionCheckResult:
    """Single reusable comparison and invalidation check for source identity and metric catalog versions.

    Fail-closed on untrusted/unstable sources, missing or mismatched source ID/snapshot/generation,
    or changed semantic metric catalog versions.
    """
    if not current_source_trusted:
        reason_detail = current_source_untrusted_reason or "unstable_source"
        return SourceVersionCheckResult(
            is_compatible=False,
            reason="source_untrusted",
            detail=(
                f"Current warehouse source snapshot is untrusted ({reason_detail}); "
                "prior snapshot-dependent scope cannot be reused."
            ),
        )
    if previous_source_trusted is False:
        return SourceVersionCheckResult(
            is_compatible=False,
            reason="previous_source_untrusted",
            detail="Prior context was recorded against an untrusted source snapshot and cannot be reused.",
        )

    curr_source_id = (
        current_source_id.strip()
        if isinstance(current_source_id, str) and current_source_id.strip()
        else None
    )
    prev_source_id = (
        previous_source_id.strip()
        if isinstance(previous_source_id, str) and previous_source_id.strip()
        else None
    )
    if curr_source_id is None or prev_source_id is None:
        return SourceVersionCheckResult(
            is_compatible=False,
            reason="source_id_missing",
            detail="Source ID is required to reuse a previous context.",
        )
    if curr_source_id != prev_source_id:
        return SourceVersionCheckResult(
            is_compatible=False,
            reason="source_id_mismatch",
            detail="Active warehouse source_id differs from the previous context.",
        )

    curr_snapshot = (
        current_source_snapshot.strip()
        if isinstance(current_source_snapshot, str) and current_source_snapshot.strip()
        else None
    )
    prev_snapshot = (
        previous_source_snapshot.strip()
        if isinstance(previous_source_snapshot, str)
        and previous_source_snapshot.strip()
        else None
    )
    if curr_snapshot is None or prev_snapshot is None:
        return SourceVersionCheckResult(
            is_compatible=False,
            reason="source_snapshot_missing",
            detail="Source snapshot fingerprint is required to reuse a previous context.",
        )
    if curr_snapshot != prev_snapshot:
        return SourceVersionCheckResult(
            is_compatible=False,
            reason="source_snapshot_mismatch",
            detail="Warehouse source content or WAL snapshot changed since the previous context.",
        )

    if (
        previous_source_generation is not None or current_source_generation is not None
    ) and previous_source_generation != current_source_generation:
        return SourceVersionCheckResult(
            is_compatible=False,
            reason="source_generation_mismatch",
            detail="Warehouse connector generation changed (reconnect or source reload detected).",
        )

    curr_versions = current_metric_versions or {}
    for metric_id, prev_ver in (previous_metric_versions or {}).items():
        curr_ver = curr_versions.get(metric_id)
        if curr_ver is None or prev_ver != curr_ver:
            return SourceVersionCheckResult(
                is_compatible=False,
                reason="metric_version_mismatch",
                detail=(
                    f"Metric '{metric_id}' catalog version changed "
                    f"({prev_ver!r} -> {curr_ver!r})."
                ),
            )

    return SourceVersionCheckResult(is_compatible=True)


def validate_context_source_versions(
    ctx: AnalysisContext,
    *,
    current_identity: SourceIdentity,
    catalog: ResolverCatalog | None = None,
) -> SourceVersionCheckResult:
    """Validate persisted `AnalysisContext` source identity and metric catalog versions against live source."""
    prev_metric_versions: dict[str, str | None] = {
        m.metric_id: m.version for m in ctx.metrics if m.definition_source == "catalog"
    }
    for mid, ver in ctx.metric_catalog_versions.items():
        prev_metric_versions.setdefault(mid, ver)
    eff_catalog = catalog or build_default_resolver_catalog()
    curr_metric_versions: dict[str, str] = {
        mid: info.version for mid, info in eff_catalog.metrics.items()
    }
    curr_metric_versions.update(current_identity.metric_catalog_versions)
    return validate_source_and_metric_versions(
        previous_source_id=ctx.source_id,
        previous_source_snapshot=ctx.source_snapshot,
        previous_source_generation=ctx.source_generation,
        previous_source_trusted=ctx.source_trusted,
        previous_metric_versions=prev_metric_versions,
        current_source_id=current_identity.source_id,
        current_source_snapshot=current_identity.snapshot_fingerprint,
        current_source_generation=current_identity.connector_generation,
        current_source_trusted=current_identity.is_trusted,
        current_source_untrusted_reason=current_identity.untrusted_reason,
        current_metric_versions=curr_metric_versions,
    )


def validate_approval_resume_source(
    stored_source_identity: Mapping[str, Any] | SourceIdentity | None,
    *,
    snapshot: Mapping[str, Any] | None = None,
    current_identity: SourceIdentity | None = None,
) -> SourceVersionCheckResult:
    """Fail-closed provenance and metric-version validator before approval resume."""
    if isinstance(snapshot, Mapping) and snapshot.get("__corrupted_snapshot__"):
        return SourceVersionCheckResult(
            is_compatible=False,
            reason="approval_snapshot_invalid",
            detail="Stored approval snapshot JSON is corrupted.",
        )
    snap_identity = (
        snapshot.get("source_identity") if isinstance(snapshot, Mapping) else None
    )
    parsed_stored: SourceIdentity | None = None
    parsed_snap: SourceIdentity | None = None
    if stored_source_identity is not None:
        try:
            parsed_stored = (
                stored_source_identity
                if isinstance(stored_source_identity, SourceIdentity)
                else SourceIdentity.model_validate(stored_source_identity)
            )
        except (ValidationError, TypeError, ValueError) as exc:
            return SourceVersionCheckResult(
                is_compatible=False,
                reason="approval_source_provenance_invalid",
                detail=f"Stored approval source_identity is invalid: {exc}",
            )
    if snap_identity is not None:
        try:
            parsed_snap = (
                snap_identity
                if isinstance(snap_identity, SourceIdentity)
                else SourceIdentity.model_validate(snap_identity)
            )
        except (ValidationError, TypeError, ValueError) as exc:
            return SourceVersionCheckResult(
                is_compatible=False,
                reason="approval_source_provenance_invalid",
                detail=f"Snapshot source_identity is invalid: {exc}",
            )

    if (
        parsed_stored is not None
        and parsed_snap is not None
        and parsed_stored != parsed_snap
    ):
        return SourceVersionCheckResult(
            is_compatible=False,
            reason="approval_source_provenance_conflict",
            detail="Stored approval source_identity conflicts with snapshot source_identity.",
        )

    prev = parsed_stored if parsed_stored is not None else parsed_snap
    if prev is None:
        return SourceVersionCheckResult(
            is_compatible=False,
            reason="approval_source_provenance_missing",
            detail="Pending approval lacks source provenance metadata (fail-closed).",
        )
    if prev.is_trusted is not True:
        return SourceVersionCheckResult(
            is_compatible=False,
            reason="previous_source_untrusted",
            detail="Pending approval was recorded against an untrusted source snapshot.",
        )
    if not prev.metric_catalog_versions:
        return SourceVersionCheckResult(
            is_compatible=False,
            reason="metric_versions_missing",
            detail="Pending approval lacks semantic metric catalog version provenance.",
        )

    if current_identity is None:
        from src.utils.db_connector import get_current_source_identity

        curr = get_current_source_identity()
    else:
        curr = current_identity

    check = validate_source_and_metric_versions(
        previous_source_id=prev.source_id,
        previous_source_snapshot=prev.snapshot_fingerprint,
        previous_source_generation=prev.connector_generation,
        previous_source_trusted=prev.is_trusted,
        previous_metric_versions=prev.metric_catalog_versions,
        current_source_id=curr.source_id,
        current_source_snapshot=curr.snapshot_fingerprint,
        current_source_generation=curr.connector_generation,
        current_source_trusted=curr.is_trusted,
        current_source_untrusted_reason=curr.untrusted_reason,
        current_metric_versions=curr.metric_catalog_versions,
    )
    if not check.is_compatible:
        return check

    if isinstance(snapshot, Mapping) and snapshot.get("analysis_context") is not None:
        try:
            ctx = AnalysisContext.model_validate(snapshot["analysis_context"])
        except (ValidationError, TypeError, ValueError) as exc:
            return SourceVersionCheckResult(
                is_compatible=False,
                reason="approval_context_invalid",
                detail=f"Snapshot analysis_context is invalid: {exc}",
            )
        if ctx.source_trusted is not True:
            return SourceVersionCheckResult(
                is_compatible=False,
                reason="previous_source_untrusted",
                detail="Snapshot analysis_context was not bound to a trusted source snapshot.",
            )
        ctx_metric_versions: dict[str, str | None] = {
            m.metric_id: m.version
            for m in ctx.metrics
            if m.definition_source == "catalog"
        }
        for mid, ver in ctx.metric_catalog_versions.items():
            ctx_metric_versions.setdefault(mid, ver)
        ctx_check = validate_source_and_metric_versions(
            previous_source_id=ctx.source_id,
            previous_source_snapshot=ctx.source_snapshot,
            previous_source_generation=ctx.source_generation,
            previous_source_trusted=ctx.source_trusted,
            previous_metric_versions=ctx_metric_versions,
            current_source_id=curr.source_id,
            current_source_snapshot=curr.snapshot_fingerprint,
            current_source_generation=curr.connector_generation,
            current_source_trusted=curr.is_trusted,
            current_source_untrusted_reason=curr.untrusted_reason,
            current_metric_versions=curr.metric_catalog_versions,
        )
        if not ctx_check.is_compatible:
            return ctx_check

    return SourceVersionCheckResult(is_compatible=True)


def _format_reuse_notice(reason: str, detail: str | None = None) -> str:
    base = f"Đã bỏ tham chiếu ngữ cảnh trước đó do không tương thích nguồn/phiên bản ({reason})."
    return f"{base} {detail}" if detail else base
