"""G2 context loader, eligible chain-head selector, clarification state, and fingerprint helpers.

Separates pure scope-selection/validation logic from SQLAlchemy session access.
`Message.metadata_json` is the sole durable business-context store; graph
checkpoints hold execution/interrupt state only.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.agents.analytics.intent import (
    _format_reuse_notice,
    _ResolutionError,
    _resolve_dimension_or_column,
    _resolve_metric_draft,
    _revalidate_inherited_context,
    build_default_resolver_catalog,
    canonicalize_filter_column_key,
    resolve_analysis_intent,
    validate_context_source_versions,
)
from src.api.analysis_context_messages import (  # noqa: F401 - compatibility re-exports
    REUSABLE_SCOPE_STATUSES,
    TERMINAL_NON_REUSABLE_STATUSES,
    ConversationScopeState,
    PendingClarificationState,
    ScopeHeadCandidate,
    _extract_raw_analysis_context,
    _extract_resolved_reference_id,
    build_turn_request_fingerprint,
    extract_scope_state_from_messages,
    extract_stored_requested_reference,
    matches_turn_request_fingerprint,
    normalize_requested_reference,
    summarize_context_for_llm,
)
from src.api.conversation_turns import turn_error
from src.database.models import Message
from src.models.analysis import (
    AnalysisContext,
    AnalysisIntentDraft,
    AnalysisRequirement,
    ClearableScopeField,
    ContextResolution,
    MetricDraft,
    ResolverCatalog,
    SourceIdentity,
)
from src.models.rbac import UserContext, get_role_permissions
from src.utils.response_projection import strip_internal_metadata


def format_scope_label(ctx: AnalysisContext) -> str:
    """Render a short human-readable Vietnamese label for candidate disambiguation."""
    metrics_part = ", ".join(m.label or m.metric_id for m in ctx.metrics) or "chỉ số"
    if ctx.period is None:
        period_part = "snapshot" if ctx.date_role == "snapshot" else "chưa rõ kỳ"
    elif ctx.period.kind == "all_available":
        period_part = "toàn bộ lịch sử"
    else:
        period_part = f"{ctx.period.start} đến trước {ctx.period.end_exclusive}"
    extras: list[str] = []
    if ctx.dimensions:
        extras.append(f"nhóm {', '.join(ctx.dimensions)}")
    if ctx.filters:
        flt_desc = ", ".join(
            f"{f.column}={f.value or '/'.join(f.values)}" for f in ctx.filters
        )
        extras.append(f"lọc {flt_desc}")
    suffix = f" ({'; '.join(extras)})" if extras else ""
    return f"{metrics_part} [{period_part}]{suffix}"


async def load_conversation_scope_state(
    db: AsyncSession,
    conversation_id: str,
) -> ConversationScopeState:
    """Load persisted messages for one already-locked owner conversation."""
    rows = await db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
    )
    return extract_scope_state_from_messages(list(rows))


def validate_explicit_reference_turn(
    scope_state: ConversationScopeState,
    requested_reference_turn_id: UUID | str | None,
    *,
    current_turn_id: str,
) -> str | None:
    """Fail closed if an explicit `reference_turn_id` is missing, cross-chat, cross-owner, or non-reusable."""
    norm = normalize_requested_reference(requested_reference_turn_id)
    if norm is None:
        return None
    if (
        norm not in scope_state.all_reusable_turns
        and norm not in scope_state.legacy_unverified_turn_ids
    ):
        raise turn_error(
            422,
            "INVALID_REFERENCE_TURN",
            "Lượt tham chiếu không tồn tại hoặc không khả dụng trong cuộc trò chuyện này.",
            current_turn_id,
        )
    return norm


def build_pending_clarification_payload(
    *,
    original_question: str,
    clarification_question: str,
    draft: AnalysisIntentDraft | None,
    missing_fields: list[str],
    base_reference_turn_id: str | None = None,
    business_reference_date: date | None = None,
    analytics_timezone: str = "UTC",
) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "original_question": original_question,
        "clarification_question": clarification_question,
        "draft": draft.model_dump(mode="json") if draft is not None else None,
        "missing_fields": list(missing_fields),
        "base_reference_turn_id": base_reference_turn_id,
        "business_reference_date": (
            business_reference_date.isoformat()
            if business_reference_date is not None
            else None
        ),
        "analytics_timezone": analytics_timezone,
    }


def _draft_metric_identities(
    metrics: list[MetricDraft] | None,
    catalog: ResolverCatalog,
) -> set[str]:
    identities: set[str] = set()
    for item in metrics or ():
        if item.metric_ref and item.metric_ref.strip():
            try:
                resolved, _ = _resolve_metric_draft(
                    item, catalog, allowed_tables=None, denied_columns=None
                )
                identities.add(resolved.metric_id.lower())
            except _ResolutionError:
                identities.add(item.metric_ref.strip().lower())
        elif item.expression and item.expression.strip():
            identities.add(item.expression.strip().lower())
    return identities


def should_continue_pending_clarification(
    pending: PendingClarificationState,
    followup: AnalysisIntentDraft,
    *,
    catalog: ResolverCatalog | None = None,
    question: str = "",
) -> bool:
    """Decide whether a new message answers the pending clarification rather than starting a new topic."""
    if pending.draft is None:
        return False
    if followup.scope_action == "reset":
        return False
    if followup.interaction_kind in {"greeting", "metadata_question", "out_of_domain"}:
        return False
    if followup.scope_action == "inherit":
        return True
    if followup.clear_fields or followup.clear_filter_columns:
        return True
    if followup.metrics and re.match(
        r"\s*(?:đếm|tính|liệt kê|cho tôi|bắt đầu|count|calculate|show|list)\b",
        question, re.IGNORECASE,
    ):
        return False

    eff_catalog = catalog or build_default_resolver_catalog()
    has_complete_standalone = _is_standalone_self_contained(followup, eff_catalog)
    if not has_complete_standalone:
        return True

    # Complete standalone scope on the reply: only merge if it specifically fills the pending missing fields
    # without introducing conflicting new metrics.
    missing = set(pending.missing_fields)
    pending_metric_refs = _draft_metric_identities(pending.draft.metrics, eff_catalog)
    followup_metric_refs = _draft_metric_identities(followup.metrics, eff_catalog)
    return bool(
        missing
        and ("metrics" in missing or followup_metric_refs == pending_metric_refs)
    )


def merge_clarification_drafts(
    base: AnalysisIntentDraft,
    patch: AnalysisIntentDraft,
    *,
    catalog: ResolverCatalog | None = None,
    inherited_context: AnalysisContext | None = None,
) -> AnalysisIntentDraft:
    """Merge a clarification follow-up reply onto the pending `AnalysisIntentDraft`."""
    eff_catalog = catalog or build_default_resolver_catalog()
    data = base.model_copy(deep=True)
    clear_set = set(patch.clear_fields)
    for field_name in clear_set:
        if field_name == "filters":
            data.filters = None
        elif field_name == "dimensions":
            data.dimensions = None
        elif field_name == "metrics":
            data.metrics = None
        elif field_name == "period":
            data.period = None
        elif field_name == "baseline":
            data.baseline = None
        elif field_name == "date_role":
            data.date_role = None
            data.date_role_evidence = None
        elif field_name == "sort":
            data.sort = None
        elif field_name == "top_n":
            data.top_n = None
        elif field_name == "sample_floor":
            data.sample_floor = None
        elif field_name == "time_grain":
            data.time_grain = None

    if patch.metrics is not None:
        data.metrics = [m.model_copy(deep=True) for m in patch.metrics]
    if patch.period is not None:
        data.period = patch.period.model_copy(deep=True)
    if patch.time_grain is not None:
        data.time_grain = patch.time_grain
    if patch.baseline is not None:
        data.baseline = patch.baseline.model_copy(deep=True)
    if patch.date_role is not None:
        data.date_role = patch.date_role
        data.date_role_evidence = patch.date_role_evidence
    if patch.dimensions is not None:
        data.dimensions = list(patch.dimensions)
    if patch.sort is not None:
        data.sort = patch.sort.model_copy(deep=True)
    if patch.top_n is not None:
        data.top_n = patch.top_n
    if patch.sample_floor is not None:
        data.sample_floor = patch.sample_floor.model_copy(deep=True)
    if patch.objectives:
        data.objectives = [obj.model_copy(deep=True) for obj in patch.objectives]

    def _canon_col(raw: str) -> str:
        return canonicalize_filter_column_key(raw, eff_catalog)

    patch_clear_cols_by_key: dict[str, str] = {}
    for col in patch.clear_filter_columns:
        key = _canon_col(col)
        if key and key not in patch_clear_cols_by_key:
            patch_clear_cols_by_key[key] = col
    patch_set_col_keys = {
        _canon_col(flt.column) for flt in (patch.filters or ()) if flt.column.strip()
    }

    if "filters" not in clear_set:
        merged_filters = [
            flt.model_copy(deep=True)
            for flt in (data.filters or [])
            if _canon_col(flt.column) not in patch_clear_cols_by_key
            and _canon_col(flt.column) not in patch_set_col_keys
        ]
        if patch.filters is not None:
            merged_filters.extend(flt.model_copy(deep=True) for flt in patch.filters)
        data.filters = merged_filters or None
    else:
        data.filters = (
            [flt.model_copy(deep=True) for flt in patch.filters]
            if patch.filters
            else None
        )

    patch_field_set: dict[str, bool] = {
        "metrics": patch.metrics is not None,
        "period": patch.period is not None,
        "baseline": patch.baseline is not None,
        "date_role": patch.date_role is not None,
        "dimensions": patch.dimensions is not None,
        "filters": patch.filters is not None,
        "sort": patch.sort is not None,
        "top_n": patch.top_n is not None,
        "sample_floor": patch.sample_floor is not None,
        "time_grain": patch.time_grain is not None,
    }
    accum_clear_fields: list[ClearableScopeField] = []
    promoted_clear_cols: dict[str, str] = {}
    for field_name in base.clear_fields:
        if field_name == "filters" and patch_field_set["filters"]:
            if inherited_context is not None:
                for flt in inherited_context.filters:
                    key = _canon_col(flt.column)
                    if key and key not in patch_set_col_keys:
                        promoted_clear_cols.setdefault(key, flt.column)
            continue
        if (
            not patch_field_set.get(field_name, False)
            and field_name not in accum_clear_fields
        ):
            accum_clear_fields.append(field_name)
    for field_name in patch.clear_fields:
        if field_name not in accum_clear_fields:
            accum_clear_fields.append(field_name)

    accum_clear_cols: dict[str, str] = {}
    if "filters" not in accum_clear_fields:
        for col in [*base.clear_filter_columns, *promoted_clear_cols.values()]:
            key = _canon_col(col)
            if key and key not in patch_set_col_keys and key not in accum_clear_cols:
                accum_clear_cols[key] = col
    for key, raw_col in patch_clear_cols_by_key.items():
        if key not in accum_clear_cols:
            accum_clear_cols[key] = raw_col

    data.clear_fields = accum_clear_fields
    data.clear_filter_columns = list(accum_clear_cols.values())
    data.missing_user_inputs = list(patch.missing_user_inputs)
    if (
        "date_role" in base.missing_user_inputs
        and patch.date_role is None
        and "date_role" not in patch.clear_fields
        and patch.scope_action != "reset"
        and "date_role" not in data.missing_user_inputs
    ):
        data.missing_user_inputs.append("date_role")
    if base.scope_action == "inherit" and patch.scope_action == "auto":
        data.scope_action = "inherit"
    else:
        data.scope_action = patch.scope_action
    data.interaction_kind = patch.interaction_kind
    return data


def _effective_rbac(user_context: UserContext) -> tuple[set[str], set[str]]:
    default_tables, default_denied = get_role_permissions(user_context.role)
    allowed_tables = (
        set(user_context.allowed_tables)
        if user_context.allowed_tables
        else default_tables
    )
    denied_columns = (
        set(user_context.denied_columns)
        if user_context.role.value == "Admin"
        else (set(user_context.denied_columns) or default_denied)
    )
    return allowed_tables, denied_columns


def _column_denied_by_rbac(
    raw_col: str,
    denied_columns: set[str],
    catalog: ResolverCatalog | None = None,
) -> bool:
    if not denied_columns or not raw_col or not raw_col.strip():
        return False
    denied_lower = {c.strip().lower() for c in denied_columns}
    token = raw_col.strip().lower()
    short = token.split(".", 1)[1] if "." in token else token
    if token in denied_lower or short in denied_lower:
        return True
    if catalog and catalog.dimension_specs:
        for spec in catalog.dimension_specs.values():
            if spec.dimension_id.lower() == token or any(
                alias.strip().lower() == token for alias in spec.aliases
            ):
                spec_col = spec.column.lower()
                spec_full = f"{spec.table.lower()}.{spec_col}"
                if spec_col in denied_lower or spec_full in denied_lower:
                    return True
    return False


def is_candidate_allowed_for_preflight(
    ctx: AnalysisContext,
    *,
    user_context: UserContext,
    source_identity: SourceIdentity | None,
    catalog: ResolverCatalog | None = None,
) -> bool:
    """Return True only if persisted context passes source/version and current-role RBAC checks."""
    eff_catalog = catalog or build_default_resolver_catalog()
    if (
        source_identity is not None
        and not validate_context_source_versions(
            ctx,
            current_identity=source_identity,
            catalog=eff_catalog,
        ).is_compatible
    ):
        return False
    allowed_tables, denied_columns = _effective_rbac(user_context)
    reason, _ = _revalidate_inherited_context(
        ctx,
        eff_catalog,
        allowed_tables=allowed_tables,
        denied_columns=denied_columns,
    )
    return reason is None


def is_pending_draft_allowed_for_preflight(
    pending: PendingClarificationState,
    *,
    all_reusable_turns: Mapping[str, ScopeHeadCandidate],
    user_context: UserContext,
    source_identity: SourceIdentity | None,
    catalog: ResolverCatalog | None = None,
) -> bool:
    """Return True only if pending clarification base and draft fields respect current RBAC/source."""
    eff_catalog = catalog or build_default_resolver_catalog()
    allowed_tables, denied_columns = _effective_rbac(user_context)
    if pending.base_reference_turn_id:
        base_cand = all_reusable_turns.get(pending.base_reference_turn_id)
        if base_cand is None or not is_candidate_allowed_for_preflight(
            base_cand.analysis_context,
            user_context=user_context,
            source_identity=source_identity,
            catalog=eff_catalog,
        ):
            return False
    if pending.draft is None:
        return True
    draft = pending.draft
    try:
        anchor_tables: list[str] = []
        if draft.metrics:
            for item in draft.metrics:
                resolved_metric, _ = _resolve_metric_draft(
                    item,
                    eff_catalog,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                )
                if (
                    resolved_metric.definition_source == "catalog"
                    and resolved_metric.metric_id in eff_catalog.metrics
                ):
                    anchor_tables.extend(
                        eff_catalog.metrics[resolved_metric.metric_id].required_tables
                    )
        for dim in draft.dimensions or ():
            if _column_denied_by_rbac(dim, denied_columns, eff_catalog):
                return False
            _resolve_dimension_or_column(
                dim,
                eff_catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
                anchor_tables=anchor_tables,
            )
        for flt in draft.filters or ():
            if _column_denied_by_rbac(flt.column, denied_columns, eff_catalog):
                return False
            _resolve_dimension_or_column(
                flt.column,
                eff_catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
                anchor_tables=anchor_tables,
            )
        for col in draft.clear_filter_columns:
            if _column_denied_by_rbac(col, denied_columns, eff_catalog):
                return False
            _resolve_dimension_or_column(
                col,
                eff_catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
                anchor_tables=anchor_tables,
            )
        if draft.sort is not None:
            for raw_target in (draft.sort.by, draft.sort.tie_breaker):
                if not raw_target:
                    continue
                if _column_denied_by_rbac(raw_target, denied_columns, eff_catalog):
                    return False
                try:
                    _resolve_dimension_or_column(
                        raw_target,
                        eff_catalog,
                        allowed_tables=allowed_tables,
                        denied_columns=denied_columns,
                        anchor_tables=anchor_tables,
                    )
                except _ResolutionError as exc:
                    if exc.is_access_denied:
                        return False
        if draft.sample_floor is not None and _column_denied_by_rbac(
            draft.sample_floor.metric_or_column, denied_columns, eff_catalog
        ):
            return False
    except _ResolutionError as exc:
        if exc.is_access_denied:
            return False
    return True


def _metric_draft_is_snapshot_or_entity_standalone(
    item: MetricDraft,
    catalog: ResolverCatalog,
) -> bool:
    if item.metric_ref and item.metric_ref.strip():
        try:
            resolved, _ = _resolve_metric_draft(
                item,
                catalog,
                allowed_tables=None,
                denied_columns=None,
            )
        except _ResolutionError:
            return False
        info = catalog.metrics.get(resolved.metric_id)
        return bool(
            info is not None
            and (info.is_snapshot or info.default_date_role == "snapshot")
        )
    if item.expression and item.expression.strip():
        from src.agents.analytics.intent import (
            _extract_expression_tables,
            _validate_adhoc_expression,
        )

        try:
            canonical_expr = _validate_adhoc_expression(
                item.expression,
                catalog,
                allowed_tables=None,
                denied_columns=None,
            )
        except Exception:  # noqa: BLE001
            canonical_expr = item.expression
        expr_tables = set(_extract_expression_tables(canonical_expr))
        return bool(expr_tables and expr_tables.isdisjoint({"orders", "lineitem"}))
    return False


def _is_standalone_self_contained(
    draft: AnalysisIntentDraft,
    catalog: ResolverCatalog | None = None,
) -> bool:
    if draft.scope_action == "reset":
        return True
    if draft.scope_action == "inherit":
        return False
    if draft.clear_fields or draft.clear_filter_columns:
        return False
    if not draft.metrics:
        return False
    if draft.period is not None:
        return True
    if draft.scope_action == "auto" and not (
        set(draft.missing_user_inputs) - {"period", "dimensions", "region"}
    ):
        return True
    eff_catalog = catalog or build_default_resolver_catalog()
    return all(
        _metric_draft_is_snapshot_or_entity_standalone(m, eff_catalog)
        for m in draft.metrics
    )


@dataclass
class TurnScopeResolutionOutcome:
    status: (
        str  # "ready" | "non_sql" | "clarification_required" | "unavailable" | "error"
    )
    requested_reference_turn_id: str | None = None
    resolved_reference_turn_id: str | None = None
    requested_reference_analysis_id: str | None = None
    resolved_reference_analysis_id: str | None = None
    effective_question: str = ""
    context: AnalysisContext | None = None
    requirements: list[AnalysisRequirement] = field(default_factory=list)
    clarification_question: str | None = None
    suggested_options: list[str] = field(default_factory=list)
    missing_fields: list[str] = field(default_factory=list)
    source_notice: str | None = None
    pending_clarification_payload: dict[str, Any] | None = None
    interaction_kind: str = "data_analysis"
    unavailable_reason: str | None = None
    reason_code: str | None = None
    missing_sources: list[str] = field(default_factory=list)


def _resolution_to_outcome(
    res: ContextResolution,
    *,
    requested_ref: str | None,
    resolved_ref: str | None,
    effective_question: str,
    draft_for_pending: AnalysisIntentDraft | None,
    business_reference_date: date,
    analytics_timezone: str,
    base_ref_for_pending: str | None = None,
    extra_notice: str | None = None,
    suggested_options: list[str] | None = None,
) -> TurnScopeResolutionOutcome:
    notice = extra_notice or res.source_notice
    if res.status == "resolved" and res.context is not None:
        ctx = res.context
        if notice and not ctx.dropped_reference_notice:
            ctx = ctx.model_copy(update={"dropped_reference_notice": notice})
        return TurnScopeResolutionOutcome(
            status="ready",
            requested_reference_turn_id=requested_ref,
            resolved_reference_turn_id=resolved_ref if ctx.reference_turn_id else None,
            effective_question=effective_question,
            context=ctx,
            requirements=list(ctx.requirements),
            source_notice=notice,
        )

    if res.status == "clarification_required":
        q_text = res.clarification_question or (
            f"Cần làm rõ thêm thông tin: {', '.join(res.missing_fields)}."
        )
        if notice and notice not in q_text:
            q_text = f"{notice} {q_text}"
        if "region_role" in res.missing_fields:
            opts = ["Khu vực của khách hàng", "Khu vực của nhà cung cấp"]
        elif "metrics" in res.missing_fields:
            opts = ["Doanh thu thuần", "Số đơn hàng", "Giá trị đơn hàng trung bình"]
        else:
            opts = []
        if (
            not opts
            and "period" in res.missing_fields
            and any(
                (m.metric_ref or "").strip().lower()
                in {"inventory_value", "tồn kho", "giá trị tồn kho"}
                for m in (draft_for_pending.metrics or [])
            )
            if draft_for_pending and draft_for_pending.metrics
            else False
        ):
            opts = ["Xem giá trị tồn kho hiện tại"]
        return TurnScopeResolutionOutcome(
            status="clarification_required",
            requested_reference_turn_id=requested_ref,
            resolved_reference_turn_id=None,
            effective_question=effective_question,
            clarification_question=q_text,
            suggested_options=opts,
            missing_fields=list(res.missing_fields),
            source_notice=notice,
            reason_code="clarification_required",
            pending_clarification_payload=build_pending_clarification_payload(
                original_question=effective_question,
                clarification_question=q_text,
                draft=draft_for_pending,
                missing_fields=list(res.missing_fields),
                base_reference_turn_id=base_ref_for_pending,
                business_reference_date=business_reference_date,
                analytics_timezone=analytics_timezone,
            ),
        )

    reason = res.unavailable_reason or ("invalid_draft" if res.status == "invalid_draft" else "unavailable")
    if res.reuse_rejected_reason == "inherited_scope_access_denied":
        return TurnScopeResolutionOutcome(
            status="clarification_required", requested_reference_turn_id=requested_ref,
            effective_question=effective_question, reason_code="inherited_scope_access_denied",
            source_notice="Ngữ cảnh tham chiếu không còn thuộc phạm vi được phép.",
            clarification_question="Vui lòng nêu phạm vi phân tích mới được phép truy cập.",
            missing_fields=["reference_turn_id"],
        )
    messages = {
        "access_denied": "Bạn không có quyền truy cập dữ liệu cần thiết cho yêu cầu này.",
        "invalid_draft": "Không thể xác định phạm vi phân tích do lỗi kỹ thuật. Vui lòng thử lại.",
        "missing_source": (res.clarification_question or "Nguồn dữ liệu hiện tại chưa hỗ trợ yêu cầu này."),
        "out_of_domain": "Yêu cầu nằm ngoài phạm vi dữ liệu TPC-H hiện có.",
    }
    return TurnScopeResolutionOutcome(
        status="blocked_rbac" if reason == "access_denied" else "error" if reason == "invalid_draft" else "unavailable",
        requested_reference_turn_id=requested_ref,
        resolved_reference_turn_id=None,
        effective_question=effective_question,
        clarification_question=messages.get(reason, "Không thể xử lý phạm vi phân tích hiện tại."),
        source_notice=notice,
        unavailable_reason=reason,
        reason_code=reason,
        missing_sources=list(res.missing_sources or []),
    )


def resolve_turn_scope(
    *,
    question: str,
    draft: AnalysisIntentDraft,
    scope_state: ConversationScopeState,
    user_context: UserContext,
    source_identity: SourceIdentity | None,
    business_reference_date: date,
    analytics_timezone: str = "UTC",
    requested_reference_turn_id: UUID | str | None = None,
    source_turn_ids: list[str] | None = None,
    catalog: ResolverCatalog | None = None,
) -> TurnScopeResolutionOutcome:
    """Pure G2 orchestration resolving draft + eligible heads + pending clarification."""
    requested_ref = normalize_requested_reference(requested_reference_turn_id)
    effective_catalog = catalog or build_default_resolver_catalog()
    allowed_tables, denied_columns = _effective_rbac(user_context)

    def _call_resolver(
        q: str,
        d: AnalysisIntentDraft,
        inherited: AnalysisContext | None,
        ref_id: str | None,
        *,
        clock: date | None = None,
        tz: str | None = None,
    ) -> ContextResolution:
        return resolve_analysis_intent(
            q,
            d,
            catalog=effective_catalog,
            inherited_context=inherited,
            reference_turn_id=ref_id,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
            source_identity=source_identity,
            business_reference_date=clock or business_reference_date,
            analytics_timezone=tz or analytics_timezone,
        )

    # 1. Non-SQL consultation or schema metadata turns
    if draft.interaction_kind in {"greeting", "metadata_question"}:
        return TurnScopeResolutionOutcome(
            status="non_sql",
            requested_reference_turn_id=requested_ref,
            requested_reference_analysis_id=scope_state.reference_analysis_id,
            resolved_reference_turn_id=None,
            effective_question=question,
            interaction_kind=draft.interaction_kind,
        )

    if draft.interaction_kind == "out_of_domain":
        return TurnScopeResolutionOutcome(
            status="unavailable",
            requested_reference_turn_id=requested_ref,
            requested_reference_analysis_id=scope_state.reference_analysis_id,
            effective_question=question,
            interaction_kind="out_of_domain",
            unavailable_reason="out_of_domain",
            clarification_question=(
                "Yêu cầu nằm ngoài phạm vi dữ liệu TPC-H hiện có (orders, lineitem, "
                "customer, supplier, part, partsupp, nation, region)."
            ),
        )

    # A saved analysis supplies validated scope only. Its saved result rows are never
    # injected into the new turn as evidence or as an implicit turn reference.
    if scope_state.reference_analysis_context is not None:
        saved_context = scope_state.reference_analysis_context
        res = _call_resolver(question, draft, saved_context, None)
        if res.reuse_rejected_reason is not None:
            notice = res.source_notice or _format_reuse_notice(
                res.reuse_rejected_reason, None
            )
            missing = list(res.missing_fields or ["scope"])
            clarification = (
                f"{notice} Không thể kế thừa phạm vi đã lưu; vui lòng xác nhận lại chỉ số và kỳ phân tích."
            )
            return TurnScopeResolutionOutcome(
                status="clarification_required",
                requested_reference_analysis_id=scope_state.reference_analysis_id,
                effective_question=question,
                clarification_question=clarification,
                missing_fields=missing,
                source_notice=notice,
            )
        outcome = _resolution_to_outcome(
            res,
            requested_ref=None,
            resolved_ref=None,
            effective_question=question,
            draft_for_pending=draft,
            business_reference_date=business_reference_date,
            analytics_timezone=analytics_timezone,
        )
        outcome.requested_reference_analysis_id = scope_state.reference_analysis_id
        if outcome.context is not None:
            outcome.resolved_reference_analysis_id = scope_state.reference_analysis_id
        return outcome

    # 2. Explicit reference_turn_id (never falls back to another turn or drops silently)
    if requested_ref is not None:
        if requested_ref in scope_state.legacy_unverified_turn_ids:
            q_msg = (
                "Lượt tham chiếu được chọn chưa có ngữ cảnh kiểm duyệt chuẩn để kế thừa an toàn; "
                "vui lòng nêu lại chỉ số và khoảng thời gian bạn muốn chạy mới."
            )
            return TurnScopeResolutionOutcome(
                status="clarification_required",
                requested_reference_turn_id=requested_ref,
                effective_question=question,
                clarification_question=q_msg,
                missing_fields=["metrics", "period"],
                source_notice=q_msg,
                pending_clarification_payload=build_pending_clarification_payload(
                    original_question=question,
                    clarification_question=q_msg,
                    draft=draft,
                    missing_fields=["metrics", "period"],
                    business_reference_date=business_reference_date,
                    analytics_timezone=analytics_timezone,
                ),
            )
        explicit_cand = scope_state.all_reusable_turns.get(requested_ref)
        if explicit_cand is None:
            raise HTTPException(
                422,
                detail={
                    "code": "INVALID_REFERENCE_TURN",
                    "message": "Lượt tham chiếu không tồn tại hoặc không khả dụng.",
                },
            )
        res = _call_resolver(
            question, draft, explicit_cand.analysis_context, explicit_cand.turn_id
        )
        if res.reuse_rejected_reason is not None:
            notice = res.source_notice or _format_reuse_notice(
                res.reuse_rejected_reason, None
            )
            q_msg = (
                f"{notice} Không thể kế thừa lượt tham chiếu đã chọn; "
                "vui lòng xác nhận lại chỉ số và khoảng thời gian để tạo phân tích mới."
            )
            return TurnScopeResolutionOutcome(
                status="clarification_required",
                requested_reference_turn_id=requested_ref,
                effective_question=question,
                clarification_question=q_msg,
                missing_fields=list(res.missing_fields or ["scope"]),
                source_notice=notice,
                pending_clarification_payload=build_pending_clarification_payload(
                    original_question=question,
                    clarification_question=q_msg,
                    draft=draft,
                    missing_fields=list(res.missing_fields or ["scope"]),
                    business_reference_date=business_reference_date,
                    analytics_timezone=analytics_timezone,
                ),
            )
        return _resolution_to_outcome(
            res,
            requested_ref=requested_ref,
            resolved_ref=explicit_cand.turn_id,
            effective_question=question,
            draft_for_pending=draft,
            business_reference_date=business_reference_date,
            analytics_timezone=analytics_timezone,
            base_ref_for_pending=explicit_cand.turn_id,
        )

    # A failed turn must not be bypassed by a model-selected older scope,
    # including through the pending-clarification path.
    if scope_state.implicit_scope_blocked and not _is_standalone_self_contained(
        draft, effective_catalog
    ):
        q_msg = (
            "Lượt phân tích trước chưa hoàn tất nên chưa thể kế thừa phạm vi. "
            "Vui lòng thử lại lượt đó, chọn lượt tham chiếu hoặc nêu rõ phạm vi mới."
        )
        return TurnScopeResolutionOutcome(
            status="clarification_required",
            requested_reference_turn_id=None,
            effective_question=question,
            clarification_question=q_msg,
            missing_fields=["reference_turn_id"],
            pending_clarification_payload=build_pending_clarification_payload(
                original_question=question,
                clarification_question=q_msg,
                draft=draft,
                missing_fields=["reference_turn_id"],
                business_reference_date=business_reference_date,
                analytics_timezone=analytics_timezone,
            ),
        )

    # 3. Continue active pending clarification if present and applicable
    pending = scope_state.pending_clarification
    if (
        not scope_state.implicit_scope_blocked
        and pending is not None
        and should_continue_pending_clarification(pending, draft, catalog=effective_catalog, question=question)
    ):
        base_ctx: AnalysisContext | None = None
        base_ref: str | None = None
        if pending.base_reference_turn_id:
            cand = scope_state.all_reusable_turns.get(pending.base_reference_turn_id)
            if cand is not None:
                base_ctx = cand.analysis_context
                base_ref = cand.turn_id
        elif "reference_turn_id" in (pending.missing_fields or []) and source_turn_ids:
            head_by_id = {
                head.turn_id.lower(): head for head in scope_state.eligible_heads
            }
            matched_heads = [
                head_by_id[str(tid).strip().lower()]
                for tid in source_turn_ids
                if str(tid).strip().lower() in head_by_id
            ]
            if len(matched_heads) == 1:
                base_ctx = matched_heads[0].analysis_context
                base_ref = matched_heads[0].turn_id
        merged_draft = merge_clarification_drafts(
            pending.draft,  # type: ignore[arg-type]
            draft,
            catalog=effective_catalog,
            inherited_context=base_ctx,
        )
        merged_question = (
            f"{pending.original_question} ({question})"
            if pending.original_question and pending.original_question != question
            else question
        )
        use_pending_clock = (
            draft.period is None
            and "period" not in (draft.clear_fields or [])
            and pending.draft is not None
            and pending.draft.period is not None
            and pending.business_reference_date is not None
        )
        effective_clock = (
            pending.business_reference_date
            if use_pending_clock and pending.business_reference_date is not None
            else business_reference_date
        )
        effective_tz = (
            pending.analytics_timezone
            if use_pending_clock and pending.analytics_timezone
            else analytics_timezone
        )
        # Strip clear_fields and reset inherit scope_action when there is no completed
        # base_ctx underneath so resolver accepts the merged clarification draft cleanly.
        resolver_draft = (
            merged_draft
            if base_ctx is not None
            else merged_draft.model_copy(
                update={
                    "scope_action": "auto",
                    "clear_fields": [],
                    "clear_filter_columns": [],
                }
            )
        )
        res = _call_resolver(
            merged_question,
            resolver_draft,
            base_ctx,
            base_ref,
            clock=effective_clock,
            tz=effective_tz,
        )
        if res.reuse_rejected_reason is not None and base_ctx is not None:
            rejected_notice = res.source_notice or _format_reuse_notice(
                res.reuse_rejected_reason, None
            )
            # Retry without stale base_ctx only if merged_draft is standalone complete; otherwise ask again with disclosure
            if _is_standalone_self_contained(resolver_draft, effective_catalog):
                res = _call_resolver(
                    merged_question,
                    resolver_draft,
                    None,
                    None,
                    clock=effective_clock,
                    tz=effective_tz,
                )
                return _resolution_to_outcome(
                    res,
                    requested_ref=None,
                    resolved_ref=None,
                    effective_question=merged_question,
                    draft_for_pending=resolver_draft,
                    business_reference_date=effective_clock,
                    analytics_timezone=effective_tz,
                    extra_notice=rejected_notice,
                )
            res = ContextResolution(
                status="clarification_required",
                missing_fields=(
                    ["period"] if resolver_draft.period is None else ["scope"]
                ),
                reuse_rejected_reason=res.reuse_rejected_reason,
                source_notice=rejected_notice,
                clarification_question=(
                    f"{rejected_notice} Vui lòng xác nhận lại đầy đủ phạm vi và kỳ thời gian để tạo phân tích mới."
                ),
            )
        return _resolution_to_outcome(
            res,
            requested_ref=None,
            resolved_ref=base_ref,
            effective_question=merged_question,
            draft_for_pending=resolver_draft,
            business_reference_date=effective_clock,
            analytics_timezone=effective_tz,
            base_ref_for_pending=base_ref,
        )

    # 4. Standalone self-contained question resolves independently regardless of stale/multi-head history
    if _is_standalone_self_contained(draft, effective_catalog):
        stale_history_notice: str | None = None
        if (
            source_identity is not None
            and scope_state.eligible_heads
            and any(
                not validate_context_source_versions(
                    head.analysis_context,
                    current_identity=source_identity,
                    catalog=effective_catalog,
                ).is_compatible
                for head in scope_state.eligible_heads
            )
        ):
            stale_history_notice = (
                "Ngữ cảnh trước không còn khớp nguồn hoặc phiên bản chỉ số hiện tại "
                "nên câu hỏi này được giải quyết độc lập theo phạm vi mới."
            )
        res = _call_resolver(question, draft, None, None)
        return _resolution_to_outcome(
            res,
            requested_ref=None,
            resolved_ref=None,
            effective_question=question,
            draft_for_pending=draft,
            business_reference_date=business_reference_date,
            analytics_timezone=analytics_timezone,
            extra_notice=stale_history_notice,
        )

    # 5. Implicit head selection over eligible chain heads
    compatible: list[tuple[ScopeHeadCandidate, ContextResolution]] = []
    rejected_notices: list[str] = []
    clarify_candidates: list[tuple[ScopeHeadCandidate, ContextResolution]] = []

    for head in scope_state.eligible_heads:
        candidate_res = _call_resolver(
            question, draft, head.analysis_context, head.turn_id
        )
        if candidate_res.reuse_rejected_reason is not None:
            rejected_notices.append(
                candidate_res.source_notice
                or _format_reuse_notice(candidate_res.reuse_rejected_reason, None)
            )
            continue
        if candidate_res.status == "resolved":
            compatible.append((head, candidate_res))
        elif candidate_res.status == "clarification_required":
            clarify_candidates.append((head, candidate_res))

    if len(compatible) == 1:
        chosen_head, chosen_res = compatible[0]
        return _resolution_to_outcome(
            chosen_res,
            requested_ref=None,
            resolved_ref=chosen_head.turn_id,
            effective_question=question,
            draft_for_pending=draft,
            business_reference_date=business_reference_date,
            analytics_timezone=analytics_timezone,
            base_ref_for_pending=chosen_head.turn_id,
        )

    if len(compatible) > 1:
        options = [format_scope_label(head.analysis_context) for head, _ in compatible]
        q_msg = (
            "Cuộc trò chuyện đang có nhiều ngữ cảnh phân tích độc lập cùng phù hợp. "
            "Bạn muốn tiếp tục từ phạm vi nào sau đây?\n"
            + "\n".join(f"- {opt}" for opt in options)
        )
        return TurnScopeResolutionOutcome(
            status="clarification_required",
            requested_reference_turn_id=None,
            effective_question=question,
            clarification_question=q_msg,
            suggested_options=options,
            missing_fields=["reference_turn_id"],
            pending_clarification_payload=build_pending_clarification_payload(
                original_question=question,
                clarification_question=q_msg,
                draft=draft,
                missing_fields=["reference_turn_id"],
                business_reference_date=business_reference_date,
                analytics_timezone=analytics_timezone,
            ),
        )

    if len(clarify_candidates) == 1 and not rejected_notices:
        chosen_head, chosen_res = clarify_candidates[0]
        return _resolution_to_outcome(
            chosen_res,
            requested_ref=None,
            resolved_ref=chosen_head.turn_id,
            effective_question=question,
            draft_for_pending=draft,
            business_reference_date=business_reference_date,
            analytics_timezone=analytics_timezone,
            base_ref_for_pending=chosen_head.turn_id,
        )

    if len(clarify_candidates) > 1:
        options = [
            format_scope_label(head.analysis_context) for head, _ in clarify_candidates
        ]
        q_msg = (
            "Không thể xác định duy nhất ngữ cảnh trước đó để kế thừa. "
            "Vui lòng chọn phạm vi bạn muốn tiếp tục hoặc nêu rõ chỉ số và kỳ thời gian."
        )
        return TurnScopeResolutionOutcome(
            status="clarification_required",
            requested_reference_turn_id=None,
            effective_question=question,
            clarification_question=q_msg,
            suggested_options=options,
            missing_fields=["reference_turn_id"],
            pending_clarification_payload=build_pending_clarification_payload(
                original_question=question,
                clarification_question=q_msg,
                draft=draft,
                missing_fields=["reference_turn_id"],
                business_reference_date=business_reference_date,
                analytics_timezone=analytics_timezone,
            ),
        )

    # 0 compatible heads: resolve standalone to produce clean missing-field clarification,
    # carrying any source/RBAC rejection notice if eligible heads were blocked.
    fallback_res = _call_resolver(question, draft, None, None)
    combined_notice = rejected_notices[0] if rejected_notices else None
    if fallback_res.status == "resolved" and combined_notice:
        fallback_res = ContextResolution(
            status="clarification_required",
            missing_fields=["period"] if draft.period is None else ["scope"],
            source_notice=combined_notice,
            clarification_question=(
                f"{combined_notice} Vui lòng xác nhận lại đầy đủ phạm vi và kỳ thời gian để tạo phân tích mới."
            ),
        )
    return _resolution_to_outcome(
        fallback_res,
        requested_ref=None,
        resolved_ref=None,
        effective_question=question,
        draft_for_pending=draft,
        business_reference_date=business_reference_date,
        analytics_timezone=analytics_timezone,
        extra_notice=combined_notice,
    )


def build_public_metadata_payload(
    *,
    requested_reference_turn_id: str | None,
    resolved_reference_turn_id: str | None,
    analysis_context: AnalysisContext | None,
    requirements: list[AnalysisRequirement],
    business_reference_date: date | None,
    analytics_timezone: str | None,
    extra_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Attach canonical G2 context fields into response metadata cleanly."""
    merged = dict(strip_internal_metadata(extra_metadata) or {})
    merged["requested_reference_turn_id"] = requested_reference_turn_id
    merged["resolved_reference_turn_id"] = resolved_reference_turn_id
    if business_reference_date is not None:
        merged["business_reference_date"] = business_reference_date.isoformat()
    if analytics_timezone:
        merged["analytics_timezone"] = analytics_timezone
    if analysis_context is not None:
        merged["analysis_context"] = analysis_context.model_dump(mode="json")
        merged["context_hash"] = analysis_context.context_hash
    if requirements:
        merged["requirements"] = [req.model_dump(mode="json") for req in requirements]
    return merged
