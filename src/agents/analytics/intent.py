"""Pure deterministic backend resolver for G1-T3 intent drafts.

Converts an untrusted ``AnalysisIntentDraft`` into a validated ``ContextResolution``
using an injected ``ResolverCatalog`` and optional RBAC constraints. Performs zero
database, warehouse, filesystem, or LLM calls and contains no BA/Phase dispatch.
"""

from __future__ import annotations

import logging
import re
from datetime import date
from typing import Any

import sqlglot
from sqlglot import exp

logger = logging.getLogger(__name__)

from src.agents.analytics.intent_resolution._common import (  # noqa: F401
    BUILTIN_SAMPLE_COUNTERS,
    LINE_COUNTER_ALIASES,
    NON_TEMPORAL_DATE_ROLES,
    SAFE_EXPRESSION_NODES,
    _ResolutionError,
)
from src.agents.analytics.intent_resolution.catalog import (  # noqa: F401
    _column_owner_map,
    _dimension_path_signature,
    _extract_expression_tables,
    _find_canonical_join_steps,
    _has_competing_parent,
    _has_non_default_join_path,
    _is_many_to_one_edge,
    _is_strict_many_to_one_edge,
    _multi_role_dimension_columns,
    _pick_primary_anchor,
    _reaches_many_to_one,
    _resolve_dimension_join_path,
    _resolve_dimension_or_column,
    _resolve_schema_column,
    _validate_adhoc_expression,
    _validate_dimension_spec_rbac,
    _validate_explicit_path_rbac,
    _validate_join_edge_rbac,
    _validate_table_connection_rbac,
    build_default_resolver_catalog,
    canonicalize_filter_column_key,
)
from src.agents.analytics.intent_resolution.filters import (
    _check_patch_conflicts,
    _resolve_sort,
    _validate_filter,
)
from src.agents.analytics.intent_resolution.metrics import (  # noqa: F401
    _catalog_metric_ref,
    _match_scope_metric_id,
    _resolve_metric_draft,
    _validate_catalog_metric_rbac,
)
from src.agents.analytics.intent_resolution.period_baseline import (  # noqa: F401
    _derive_previous_baseline,
    _parse_iso_date,
    _resolve_period,
    _resolve_relative_period,
    choose_default_period,
    focal_period_text,
    has_time_anchor,
    requested_time_grain,
)
from src.agents.analytics.intent_resolution.requirements import _build_requirements
from src.agents.analytics.intent_resolution.source import (  # noqa: F401
    SourceVersionCheckResult,
    _collect_metric_anchor_tables,
    _context_digest,
    _format_reuse_notice,
    _revalidate_inherited_context,
    _scope_ref_endpoint,
    _validate_date_role_rbac,
    _validate_scope_dependencies,
    validate_approval_resume_source,
    validate_context_source_versions,
    validate_source_and_metric_versions,
)
from src.models.analysis import (
    AnalysisContext,
    AnalysisIntentDraft,
    AnalysisRequirement,
    ContextResolution,
    FieldProvenanceSource,
    ResolvedBaseline,
    ResolvedFilter,
    ResolvedMetricRef,
    ResolvedPeriod,
    ResolvedSampleFloor,
    ResolverCatalog,
    ScopeAssumption,
    SourceIdentity,
)

MISSING_SOURCE_CONCEPTS: dict[str, tuple[str, tuple[str, ...], tuple[str, ...]]] = {
    "sales_target": (
        "chỉ tiêu doanh thu theo kỳ và khu vực khách hàng để so với doanh thu thực tế",
        (
            "sales target",
            "sales quota",
            "chỉ tiêu doanh",
            "chi tieu doanh",
            "mục tiêu doanh",
            "muc tieu doanh",
            "target doanh",
            "kế hoạch doanh",
            "chỉ tiêu bán hàng",
        ),
        ("sales_target", "target", "quota", "revenue_target", "kpi_target", "chi_tieu"),
    ),
    "promotion_campaign": (
        "dữ liệu chiến dịch và nhóm đối chứng để xác định tác động tăng thêm của khuyến mãi",
        (
            "promotion campaign",
            "chiến dịch khuyến mãi",
            "chien dich khuyen mai",
            "chương trình khuyến mãi",
            "khuyến mãi",
            "khuyen mai",
            "voucher",
            "coupon",
            "mã giảm giá",
        ),
        (
            "promotion",
            "promo",
            "campaign",
            "promotion_campaign",
            "promotion_impact",
            "promotion_lift",
            "khuyen_mai",
        ),
    ),
    "return_event_timestamp": (
        "mốc thời gian/ngày trả hàng thực tế (return event timestamp; TPC-H chỉ có cờ l_returnflag)",
        (
            "return timestamp",
            "returned_at",
            "return date",
            "ngày trả hàng",
            "ngay tra hang",
            "thời điểm trả",
            "thoi diem tra",
            "thời gian trả hàng",
            "ngày hoàn hàng",
            "ngày hoàn trả",
        ),
        (
            "return_timestamp",
            "return_date",
            "returned_at",
            "return_event_timestamp",
            "return_lead_time",
        ),
    ),
    "historical_inventory_snapshot": (
        "lịch sử tồn kho theo thời gian (historical inventory snapshots; TPC-H partsupp chỉ lưu trạng thái tồn kho hiện hành)",
        (
            "historical inventory",
            "inventory history",
            "tồn kho lịch sử",
            "ton kho lich su",
            "lịch sử tồn kho",
            "lich su ton kho",
            "biến động tồn kho",
            "tồn kho qua các tháng",
            "tồn kho theo tháng",
            "tồn kho theo quý",
        ),
        (
            "historical_inventory",
            "inventory_history",
            "inventory_trend",
            "historical_inventory_snapshot",
        ),
    ),
    "on_time_in_full": (
        "số lượng yêu cầu và số lượng thực nhận theo đơn hoặc dòng để xác định giao đủ",
        ("otif", "vừa đúng hẹn vừa đủ số lượng", "on time in full", "on-time-in-full"),
        ("otif", "on_time_in_full"),
    ),
    "stockout_lost_sales": (
        "lịch sử hết hàng theo SKU và dữ liệu nhu cầu không được đáp ứng để ước tính doanh số mất",
        ("doanh số mất", "doanh thu mất", "lost sales", "lost demand", "stockout"),
        ("lost_sales", "lost_demand", "stockout"),
    ),
}


def detect_missing_source_concepts(
    question: str,
    draft: AnalysisIntentDraft | None = None,
) -> list[str]:
    """Detect references to business concepts absent from the 8-table TPC-H warehouse."""
    q_norm = f" {question.strip().lower()} "
    detected: list[str] = []
    metric_refs_norm = (
        [
            (m.metric_ref or "").strip().lower()
            for m in (draft.metrics or [])
            if draft is not None and m.metric_ref
        ]
        if draft is not None
        else []
    )
    for concept_id, (_desc, text_tokens, ref_tokens) in MISSING_SOURCE_CONCEPTS.items():
        if concept_id not in detected and (
            any(tok in q_norm for tok in text_tokens)
            or any(mref in ref_tokens for mref in metric_refs_norm)
        ):
            detected.append(concept_id)
    return detected


def _metric_ref_matches_missing_source(raw_ref: str) -> str | None:
    norm = raw_ref.strip().lower()
    if not norm:
        return None
    for concept_id, (_desc, text_tokens, ref_tokens) in MISSING_SOURCE_CONCEPTS.items():
        if norm in ref_tokens or any(tok in norm for tok in text_tokens):
            return concept_id
    return None


def _bind_explicit_metric_grain(question: str, draft: AnalysisIntentDraft) -> AnalysisIntentDraft:
    """Resolve a small set of explicit entity counts and per-entity prices.

    A draft can describe a rate for a requested count or aggregate a price
    before ranking individual entities. Only rewrite when both the request
    and the draft establish the relevant grain.
    """
    if not draft.metrics or len(draft.metrics) != 1:
        return draft
    metric = draft.metrics[0]
    q = question.casefold()
    ref = (metric.metric_ref or "").casefold().strip()
    expr = (metric.expression or "").strip()
    try:
        parsed = sqlglot.parse_one(expr, read="duckdb") if expr else None
    except sqlglot.errors.ParseError:
        return draft
    replacement: str | None = None
    count_orders = re.search(r"\b(?:số(?:\s+lượng)?\s+đơn(?:\s+hàng)?|(?:number|count)\s+of\s+(?:late\s+)?orders)\b", q)
    late = re.search(r"\b(?:trễ|muộn|late|delayed)\b", q)
    rate = re.search(r"\b(?:tỷ\s+lệ|rate|percentage|percent)\b", q)
    if ref == "late_delivery_rate" and count_orders and late and not rate:
        replacement = "late_order_count"
    elif (
        ref in {"gross_revenue", "net_revenue", "order_total_amount"}
        and not re.search(r"\b(?:doanh\s+thu\s+thuần|net\s+revenue)\b", q)
        and re.search(
            r"\b(?:totalprice|total\s+price|tổng\s+giá\s+trị\s+(?:của\s+)?(?:các\s+)?đơn(?:\s+hàng)?|"
            r"đơn\s+hàng\s+(?:có\s+)?tổng\s+giá\s+trị|chi\s+tiêu\s+đơn\s+hàng|total\s+order\s+(?:price|value))\b", q,
        )
    ):
        replacement = "order_total_amount"
    elif (
        isinstance(parsed, exp.Count) and isinstance(parsed.this, exp.Star)
        and re.search(r"\b(?:số(?:\s+lượng)?\s+dòng|(?:number|count)\s+of\s+(?:line\s+items|lines))\b", q)
    ):
        replacement = "line_count"
    elif (
        draft.top_n is not None
        and re.search(rf"\btop\s+{draft.top_n}\s+(?:linh\s+kiện|parts)\b", q)
        and re.search(r"\b(?:giá\s+bán\s+lẻ|retail\s+price)\b", q)
        and (
            isinstance(parsed, exp.Column) and parsed.name.lower() == "p_retailprice"
            or isinstance(parsed, exp.Max) and isinstance(parsed.this, exp.Column)
            and parsed.this.name.lower() == "p_retailprice"
        )
    ):
        replacement = "part_retail_price"
    if replacement is None:
        return draft
    objectives = [
        objective.model_copy(update={"metric_refs": [
            replacement if ref and objective_ref.strip().casefold() == ref else objective_ref
            for objective_ref in objective.metric_refs
        ]})
        for objective in draft.objectives
    ]
    sort = draft.sort
    if sort is not None and ref and sort.by.strip().casefold() == ref:
        sort = sort.model_copy(update={"by": replacement})
    return draft.model_copy(update={
        "metrics": [metric.model_copy(update={"metric_ref": replacement, "expression": None})],
        "objectives": objectives,
        "sort": sort,
    })


def _requests_order_value_decomposition(question: str) -> bool:
    """Recognize a request to separate order volume and value per order."""
    count = re.search(r"\b(?:số|ít|nhiều)\s+đơn\b|\b(?:order count|number of orders|order volume)\b", question, re.IGNORECASE)
    value = re.search(
        r"\bgiá\s+trị\s+(?:bình\s+quân|trung\s+bình)\s+(?:mỗi|một)\s+đơn\b|"
        r"\b(?:average order value|AOV)\b", question, re.IGNORECASE,
    )
    causal = re.search(r"\b(?:do|vì|bởi|phân\s+rã|driven|due\s+to|attribut\w*)\b", question, re.IGNORECASE)
    return bool(count and value and causal)


def resolve_analysis_intent(
    original_question: str,
    draft: AnalysisIntentDraft,
    *,
    catalog: ResolverCatalog,
    allowed_tables: set[str] | None = None,
    denied_columns: set[str] | None = None,
    inherited_context: AnalysisContext | None = None,
    reference_turn_id: str | None = None,
    source_id: str | None = None,
    source_snapshot: str | None = None,
    source_identity: SourceIdentity | None = None,
    business_reference_date: date | None = None,
    analytics_timezone: str = "UTC",
) -> ContextResolution:
    """Resolve an untrusted AnalysisIntentDraft into a normalized AnalysisContext."""
    eff_source_id = (
        source_identity.source_id if source_identity is not None else source_id
    )
    eff_source_trusted = (
        source_identity.is_trusted if source_identity is not None else True
    )
    eff_untrusted_reason = (
        source_identity.untrusted_reason if source_identity is not None else None
    )
    eff_source_snapshot = (
        source_identity.snapshot_fingerprint
        if (source_identity is not None and source_identity.is_trusted)
        else (None if source_identity is not None else source_snapshot)
    )
    eff_source_generation = (
        source_identity.connector_generation if source_identity is not None else None
    )
    curr_metric_versions: dict[str, str] = {
        mid: info.version for mid, info in catalog.metrics.items()
    }
    if source_identity is not None and source_identity.metric_catalog_versions:
        curr_metric_versions.update(source_identity.metric_catalog_versions)

    untrusted_notice = (
        f"Nguồn dữ liệu hiện tại chưa ổn định/không đáng tin cậy ({eff_untrusted_reason or 'unstable_source'}); "
        "không gắn nhãn snapshot đáng tin cậy và từ chối tái sử dụng ngữ cảnh cũ phụ thuộc snapshot."
        if not eff_source_trusted
        else None
    )

    question = original_question.strip()
    if not question:
        return ContextResolution(
            status="invalid_draft",
            validation_errors=["original_question must not be blank"],
        )
    draft = _bind_explicit_metric_grain(question, draft)

    if draft.interaction_kind == "out_of_domain":
        return ContextResolution(
            status="unavailable",
            validation_errors=["Question is outside the supported analytics domain"],
            unavailable_reason="out_of_domain",
        )

    if draft.interaction_kind in {"greeting", "metadata_question"}:
        digest = _context_digest(
            {"interaction_kind": draft.interaction_kind, "question": question}
        )
        return ContextResolution(
            status="resolved",
            context=AnalysisContext(
                context_id=f"ctx_{digest[:16]}",
                context_hash=digest,
                original_question=question,
                source_id=eff_source_id,
                source_snapshot=eff_source_snapshot,
                source_generation=eff_source_generation,
                source_trusted=eff_source_trusted
                if source_identity is not None
                else None,
                source_untrusted_reason=eff_untrusted_reason,
                business_reference_date=business_reference_date,
                analytics_timezone=analytics_timezone,
            ),
            source_notice=untrusted_notice,
        )

    try:
        conflicts = _check_patch_conflicts(
            draft,
            catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )
        if conflicts:
            return ContextResolution(
                status="invalid_draft",
                conflicting_fields=conflicts,
                validation_errors=[
                    f"Draft both sets and clears the same field(s): {', '.join(conflicts)}"
                ],
            )

        reuse_rejected_reason: str | None = None
        reuse_rejected_detail: str | None = None
        if draft.scope_action == "inherit" and inherited_context is None:
            return ContextResolution(
                status="clarification_required",
                reuse_rejected_reason="inherited_context_missing",
                source_notice=untrusted_notice,
                clarification_question=(
                    "Không tìm thấy ngữ cảnh tham chiếu trước đó để kế thừa; "
                    "vui lòng xác nhận phạm vi phân tích mới hoặc chỉ rõ lượt cần tham chiếu."
                ),
            )
        can_inherit = inherited_context is not None and draft.scope_action != "reset"
        if can_inherit and inherited_context is not None:
            version_check = (
                validate_context_source_versions(
                    inherited_context,
                    current_identity=source_identity,
                    catalog=catalog,
                )
                if source_identity is not None
                else validate_source_and_metric_versions(
                    previous_source_id=inherited_context.source_id,
                    previous_source_snapshot=inherited_context.source_snapshot,
                    previous_source_generation=inherited_context.source_generation,
                    previous_source_trusted=inherited_context.source_trusted,
                    previous_metric_versions={
                        **{
                            m.metric_id: m.version
                            for m in inherited_context.metrics
                            if m.definition_source == "catalog"
                        },
                        **inherited_context.metric_catalog_versions,
                    },
                    current_source_id=eff_source_id,
                    current_source_snapshot=eff_source_snapshot,
                    current_source_generation=eff_source_generation,
                    current_source_trusted=eff_source_trusted,
                    current_source_untrusted_reason=eff_untrusted_reason,
                    current_metric_versions=curr_metric_versions,
                )
            )
            if not version_check.is_compatible:
                can_inherit = False
                reuse_rejected_reason = version_check.reason
                reuse_rejected_detail = version_check.detail
            else:
                reuse_rejected_reason, reuse_rejected_detail = (
                    _revalidate_inherited_context(
                        inherited_context,
                        catalog,
                        allowed_tables=allowed_tables,
                        denied_columns=denied_columns,
                    )
                )
                if reuse_rejected_reason is not None:
                    can_inherit = False

        if reuse_rejected_reason == "inherited_scope_access_denied":
            return ContextResolution(
                status="unavailable",
                reuse_rejected_reason=reuse_rejected_reason,
                source_notice=untrusted_notice,
                validation_errors=[
                    reuse_rejected_detail
                    or "Inherited scope references columns or tables not permitted under current RBAC"
                ],
            )
        if reuse_rejected_reason == "inherited_scope_stale":
            return ContextResolution(
                status="clarification_required",
                reuse_rejected_reason=reuse_rejected_reason,
                source_notice=untrusted_notice,
                validation_errors=(
                    [reuse_rejected_detail] if reuse_rejected_detail else []
                ),
                clarification_question=(
                    "Ngữ cảnh kế thừa chứa tham chiếu không còn hợp lệ trong lược đồ hiện tại; "
                    "vui lòng xác nhận lại phạm vi phân tích."
                ),
            )
        if reuse_rejected_reason and draft.scope_action == "inherit":
            notice = _format_reuse_notice(reuse_rejected_reason, reuse_rejected_detail)
            return ContextResolution(
                status="clarification_required",
                reuse_rejected_reason=reuse_rejected_reason,
                source_notice=notice,
                clarification_question=(
                    "Ngữ cảnh trước đó không còn tương thích với phiên bản nguồn/chỉ số hiện tại; "
                    "không tự động thay thế tham chiếu rõ ràng — vui lòng xác nhận phạm vi phân tích mới."
                ),
            )

        assumptions: list[ScopeAssumption] = []
        provenance: dict[str, FieldProvenanceSource] = {}
        clear_set = set(draft.clear_fields)
        used_inheritance = False

        # 1. Metrics & missing warehouse source detection
        text_missing_sources = detect_missing_source_concepts(question, draft)
        missing_source_concepts: list[str] = list(text_missing_sources)
        if re.search(
            r"làm\s+tốt\s+nhất|hiệu\s+quả\s+nhất|best\s+perform",
            question,
            re.IGNORECASE,
        ) and not re.search(
            r"doanh\s+thu|lợi\s+nhuận|số\s+đơn|giá\s+trị|tỷ\s+lệ|revenue|profit|order\s+count",
            question,
            re.IGNORECASE,
        ):
            raise _ResolutionError(
                "clarification_required",
                "Bạn muốn đánh giá theo chỉ số nào?",
                missing_fields=["metrics"],
            )
        if "metrics" in clear_set:
            metrics: list[ResolvedMetricRef] = []
        elif draft.metrics is not None:
            # A quantity column explicitly named by the user can disambiguate a
            # conflicting inventory-value catalog guess in the same draft.
            corrected_refs: set[str] = set()
            normalized_items = []
            for item in draft.metrics:
                if item.metric_ref == "inventory_value" and item.expression:
                    try:
                        quantity = sqlglot.parse_one(item.expression, read="duckdb")
                    except sqlglot.errors.ParseError:
                        quantity = None
                    if (
                        isinstance(quantity, exp.Sum)
                        and isinstance(quantity.this, exp.Column)
                        and quantity.this.name.lower() == "ps_availqty"
                        and re.search(
                            r"\b(?:ps_availqty|availqty)\b", question, re.IGNORECASE
                        )
                        and re.search(
                            r"số\s+lượng|quantity|units", question, re.IGNORECASE
                        )
                        and not re.search(
                            r"giá\s+trị|value|cost", question, re.IGNORECASE
                        )
                    ):
                        corrected_refs.add(item.metric_ref)
                        item = item.model_copy(update={"metric_ref": None})
                normalized_items.append(item)
            if corrected_refs:
                draft = draft.model_copy(
                    update={
                        "metrics": normalized_items,
                        "objectives": [
                            obj.model_copy(
                                update={
                                    "metric_refs": [
                                        ref
                                        for ref in obj.metric_refs
                                        if ref not in corrected_refs
                                    ]
                                }
                            )
                            for obj in draft.objectives
                        ],
                    }
                )
                assumptions.append(
                    ScopeAssumption(
                        field="metrics",
                        source="derived",
                        message="Dùng số lượng có sẵn từ cột availqty theo yêu cầu đã nêu.",
                    )
                )
            # First pass: collect anchor tables from resolvable catalog metrics / column expressions
            # so COUNT(*) paired with another metric (e.g. late_delivery_rate + total COUNT(*)) resolves cleanly.
            hint_anchor_tables: list[str] = []
            exact_by_lower = {
                mid.lower(): info for mid, info in catalog.metrics.items()
            }
            for item in draft.metrics:
                if item.metric_ref and item.metric_ref.strip():
                    m_norm = item.metric_ref.strip().lower()
                    hit = exact_by_lower.get(m_norm)
                    if hit is None:
                        hits = [
                            info
                            for info in catalog.metrics.values()
                            if any(a.strip().lower() == m_norm for a in info.aliases)
                            or any(
                                t.strip().lower() == m_norm
                                for t in info.default_for_terms
                            )
                        ]
                        if len(hits) == 1:
                            hit = hits[0]
                    if hit is not None:
                        for tbl in hit.required_tables:
                            if tbl.lower() not in hint_anchor_tables:
                                hint_anchor_tables.append(tbl.lower())
                elif item.expression and item.expression.strip():
                    try:
                        parsed_hint = sqlglot.parse_one(
                            item.expression.strip(), read="duckdb"
                        )
                        col_owners = _column_owner_map(catalog)
                        for col in parsed_hint.find_all(exp.Column):
                            if col.table:
                                tl = col.table.lower()
                                if tl not in hint_anchor_tables:
                                    hint_anchor_tables.append(tl)
                            elif len(col_owners.get(col.name.lower(), ())) == 1:
                                tl = next(iter(col_owners[col.name.lower()]))
                                if tl not in hint_anchor_tables:
                                    hint_anchor_tables.append(tl)
                    except Exception as exc:  # noqa: BLE001
                        logger.debug(
                            "Ignoring malformed filter SQL expression: %s", exc
                        )
            allow_key_count = (
                not draft.dimensions and not draft.filters and not can_inherit
            )
            if not hint_anchor_tables and allow_key_count and len(draft.metrics) == 1:
                count_item = draft.metrics[0]
                if count_item.expression and count_item.expression.strip():
                    try:
                        count_expr = sqlglot.parse_one(
                            count_item.expression.strip(), read="duckdb"
                        )
                    except sqlglot.errors.ParseError:
                        count_expr = None
                    if (
                        isinstance(count_expr, exp.Count)
                        and isinstance(count_expr.this, exp.Star)
                        and count_expr.args.get("filter") is None
                    ):
                        question_lower = question.casefold()
                        count_anchors = [
                            table
                            for table, cues in (
                                (
                                    "customer",
                                    ("customer", "khách hàng", "khach hang"),
                                ),
                                (
                                    "supplier",
                                    (
                                        "supplier",
                                        "nhà cung cấp",
                                        "nha cung cap",
                                    ),
                                ),
                            )
                            if any(cue in question_lower for cue in cues)
                        ]
                        if len(count_anchors) == 1:
                            hint_anchor_tables.append(count_anchors[0])

            if not hint_anchor_tables and draft.dimensions:
                for d in draft.dimensions:
                    dspec = catalog.dimension_specs.get(d.strip().lower())
                    if dspec and dspec.table.lower() not in hint_anchor_tables:
                        hint_anchor_tables.append(dspec.table.lower())
            if not hint_anchor_tables and draft.filters:
                for flt in draft.filters:
                    try:
                        column = _resolve_schema_column(
                            flt.column,
                            catalog,
                            allowed_tables=allowed_tables,
                            denied_columns=denied_columns,
                        )
                    except _ResolutionError as exc:
                        if exc.is_access_denied:
                            raise
                        continue  # The filter validator reports the original error below.
                    table = column.split(".", 1)[0]
                    if table not in hint_anchor_tables:
                        hint_anchor_tables.append(table)
            fallback_anchor = (
                _pick_primary_anchor(hint_anchor_tables, catalog)
                if hint_anchor_tables
                else None
            )

            metrics = []
            deferred_errors: list[_ResolutionError] = []
            for item in draft.metrics:
                try:
                    resolved_metric, metric_assumptions = _resolve_metric_draft(
                        item,
                        catalog,
                        allowed_tables=allowed_tables,
                        denied_columns=denied_columns,
                        fallback_anchor_table=fallback_anchor,
                        allow_key_count=allow_key_count,
                    )
                    metrics.append(resolved_metric)
                    assumptions.extend(metric_assumptions)
                except _ResolutionError as exc:
                    if (
                        not exc.is_access_denied
                        and item.metric_ref
                    ):
                        matched_missing = _metric_ref_matches_missing_source(
                            item.metric_ref
                        )
                        if matched_missing is not None:
                            if matched_missing not in missing_source_concepts:
                                missing_source_concepts.append(matched_missing)
                            continue
                    deferred_errors.append(exc)
            # TPC-H can answer timeliness, but has no received quantity.
            if (
                not metrics and "on_time_in_full" in missing_source_concepts
                and "on_time_line_rate" in catalog.metrics
            ):
                metrics.append(_catalog_metric_ref(
                    catalog.metrics["on_time_line_rate"], catalog,
                    allowed_tables=allowed_tables, denied_columns=denied_columns,
                ))
            if (
                not metrics and "sales_target" in missing_source_concepts
                and re.search(r"\b(?:doanh\s+thu\s+thuần|net\s+revenue)\b", question, re.IGNORECASE)
                and re.search(
                    r"\b(?:thực\s+tế|actual|đạt|hụt|so\s+với|tỷ\s+lệ|"
                    r"phần\s+trăm|achiev\w*|against|versus|shortfall|percentage)\b|%",
                    question, re.IGNORECASE,
                )
                and "net_revenue" in catalog.metrics
            ):
                metrics.append(_catalog_metric_ref(
                    catalog.metrics["net_revenue"], catalog,
                    allowed_tables=allowed_tables, denied_columns=denied_columns,
                ))
            if deferred_errors:
                raise deferred_errors[0]
            if not metrics and missing_source_concepts:
                descs = [
                    MISSING_SOURCE_CONCEPTS[cid][0]
                    for cid in missing_source_concepts
                    if cid in MISSING_SOURCE_CONCEPTS
                ]
                raise _ResolutionError(
                    "unavailable",
                    "Kho dữ liệu TPC-H hiện không có dữ liệu nguồn cần thiết: "
                    + "; ".join(descs or missing_source_concepts)
                    + ".",
                    unavailable_reason="missing_source",
                    missing_sources=missing_source_concepts,
                )
            provenance["metrics"] = (
                "catalog_default"
                if any(a.field == "metrics" for a in assumptions)
                else "explicit"
            )
        elif (
            can_inherit and inherited_context is not None and inherited_context.metrics
        ):
            metrics = [m.model_copy(deep=True) for m in inherited_context.metrics]
            provenance["metrics"] = "inherited"
            used_inheritance = True
        else:
            metrics = []
            if missing_source_concepts:
                descs = [
                    MISSING_SOURCE_CONCEPTS[cid][0]
                    for cid in missing_source_concepts
                    if cid in MISSING_SOURCE_CONCEPTS
                ]
                raise _ResolutionError(
                    "unavailable",
                    "Kho dữ liệu TPC-H hiện không có dữ liệu nguồn cần thiết: "
                    + "; ".join(descs or missing_source_concepts)
                    + ".",
                    unavailable_reason="missing_source",
                    missing_sources=missing_source_concepts,
                )

        decomposition_requested = (
            _requests_order_value_decomposition(question)
            and "net_revenue" in {m.metric_id for m in metrics}
            and "baseline" not in clear_set
            and (
                draft.baseline is not None and draft.baseline.kind != "none"
                or draft.baseline is None and can_inherit
                and inherited_context is not None and inherited_context.baseline is not None
            )
        )
        late_contribution_requested = (
            {m.metric_id for m in metrics} == {"late_delivery_rate"}
            and draft.sample_floor is None
            and "baseline" not in clear_set
            and bool(re.search(r"\b(?:đóng\s+góp|contribution|contributes?)\b", question, re.IGNORECASE))
            and bool(re.search(r"\b(?:dòng\s+(?:hàng\s+)?(?:trễ|muộn)|late\s+lines?)\b", question, re.IGNORECASE))
            and (draft.baseline is not None and draft.baseline.kind != "none"
                 or draft.baseline is None and can_inherit and inherited_context is not None
                 and inherited_context.baseline is not None)
        )
        if decomposition_requested:
            for metric_id in ("order_count", "average_order_value"):
                if metric_id not in {m.metric_id for m in metrics}:
                    metrics.append(_catalog_metric_ref(
                        catalog.metrics[metric_id], catalog,
                        allowed_tables=allowed_tables, denied_columns=denied_columns,
                    ))
            provenance["metrics"] = "derived"

        scope_anchor_tables = (
            _collect_metric_anchor_tables(
                metrics,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
            if metrics
            else []
        )
        catalog_infos = [
            catalog.metrics[m.metric_id]
            for m in metrics
            if m.definition_source == "catalog" and m.metric_id in catalog.metrics
        ]
        has_adhoc_metric = any(m.definition_source != "catalog" for m in metrics)
        all_snapshot = (
            bool(metrics)
            and not has_adhoc_metric
            and len(catalog_infos) == len(metrics)
            and all(info.is_snapshot for info in catalog_infos)
        )
        all_entity_snapshot = (
            bool(metrics)
            and has_adhoc_metric
            and not any(not info.is_snapshot for info in catalog_infos)
            and bool(scope_anchor_tables)
            and set(scope_anchor_tables).isdisjoint({"orders", "lineitem"})
        )
        any_snapshot = any(info.is_snapshot for info in catalog_infos)
        active_metric_ids = {m.metric_id for m in metrics}
        inherited_metric_ids = (
            {m.metric_id for m in inherited_context.metrics}
            if inherited_context is not None
            else set()
        )

        # 2. Period
        period_changed = False
        if "period" in clear_set:
            period: ResolvedPeriod | None = None
            period_changed = True
        elif (
            draft.period is not None
            and draft.period.kind == "all_available"
            and has_time_anchor(question)
        ):
            period = None
        elif draft.period is not None:
            period = _resolve_period(draft.period, business_reference_date)
            provenance["period"] = "explicit"
            if (
                draft.period.kind == "relative"
                and period.start
                and period.end_exclusive
                and business_reference_date is not None
            ):
                assumptions.append(
                    ScopeAssumption(
                        field="period",
                        source="derived",
                        message=(
                            f"Kỳ tương đối quy đổi theo mốc {business_reference_date.isoformat()} "
                            f"({analytics_timezone}): {period.start.isoformat()} đến trước {period.end_exclusive.isoformat()}."
                        ),
                    )
                )
            period_changed = (
                inherited_context is not None and inherited_context.period != period
            )
        elif (
            can_inherit
            and inherited_context is not None
            and inherited_context.period is not None
            and not has_time_anchor(
                focal_period_text(question)
                if draft.baseline is not None and draft.baseline.kind != "none"
                else question
            )
        ):
            period = inherited_context.period.model_copy(deep=True)
            provenance["period"] = "inherited"
            used_inheritance = True
        else:
            period = None

        time_grain = (
            None if "time_grain" in clear_set else requested_time_grain(question)
        )
        if (
            time_grain is None
            and can_inherit
            and inherited_context is not None
            and "time_grain" not in clear_set
        ):
            time_grain = inherited_context.time_grain
            if time_grain:
                provenance["time_grain"] = "inherited"
                used_inheritance = True
        elif time_grain:
            provenance["time_grain"] = "explicit"
        if period is None and "period" not in clear_set:
            comparison_requested = (
                (draft.baseline is not None and draft.baseline.kind != "none")
                or bool(
                    re.search(
                        r"kỳ\s+trước|cùng\s+kỳ|previous\s+period|"
                        r"biến\s+động|tụt|sụt|(?:tăng|giảm)\s+(?:bao\s+nhiêu|mạnh|thế\s+nào)",
                        question,
                        re.IGNORECASE,
                    )
                )
                or (
                    can_inherit
                    and inherited_context is not None
                    and inherited_context.baseline is not None
                )
            )
            period = choose_default_period(
                question,
                has_metrics=bool(metrics),
                snapshot=any_snapshot or all_entity_snapshot,
                comparison_requested=comparison_requested,
                missing_fields=draft.missing_user_inputs,
            )
            if period is not None:
                provenance["period"] = "derived"
                assumptions.append(
                    ScopeAssumption(
                        field="period",
                        source="derived",
                        message="Tính trên dữ liệu hiện có vì câu hỏi không nêu kỳ thời gian.",
                    )
                )
        if time_grain and any_snapshot:
            raise _ResolutionError(
                "unavailable",
                "Nguồn chỉ lưu trạng thái hiện tại và không có lịch sử theo kỳ.",
                unavailable_reason="missing_source",
                missing_sources=["historical_inventory_snapshot"]
                if "inventory_value" in active_metric_ids
                else [],
            )

        # 3. Date role
        from src.utils.date_role_evidence import (
            explicit_period_cues,
            has_grounded_date_role,
        )

        if (
            draft.date_role is None
            and period is not None
            and period.kind == "range"
            and (not can_inherit or inherited_context is None)
        ):
            cues = explicit_period_cues(question)
            excluded = explicit_period_cues(question, negated=True)
            defaults = {info.default_date_role for info in catalog_infos}
            if not cues and excluded.keys() & defaults:
                raise _ResolutionError(
                    "clarification_required",
                    "Vai trò ngày mặc định đã bị loại trừ. Vui lòng xác nhận ngày dùng cho kỳ.",
                    missing_fields=["date_role"],
                )
            if len(cues) == 1:
                role, evidence = next(iter(cues.items()))
                draft = draft.model_copy(
                    update={"date_role": role, "date_role_evidence": evidence}
                )
            elif len(cues) > 1:
                raise _ResolutionError(
                    "clarification_required",
                    "Cần xác nhận vai trò ngày khi câu hỏi nhắc đến nhiều sự kiện.",
                    missing_fields=["date_role"],
                )

        if ("date_role" in draft.missing_user_inputs and draft.date_role is None) or (
            draft.date_role_evidence is not None
            and not has_grounded_date_role(
                question, draft.date_role, draft.date_role_evidence
            )
        ):
            raise _ResolutionError(
                "clarification_required",
                "Cần xác nhận loại ngày dùng để lọc kỳ phân tích.",
                missing_fields=["date_role"],
            )
        if "date_role" in clear_set:
            date_role: str | None = None
        elif draft.date_role is not None:
            role_norm = draft.date_role.strip().lower()
            if role_norm not in catalog.date_roles:
                raise _ResolutionError(
                    "invalid_draft", f"Unsupported date_role '{draft.date_role}'"
                )
            for info in catalog_infos:
                if info.allowed_date_roles and role_norm not in info.allowed_date_roles:
                    raise _ResolutionError(
                        "invalid_draft",
                        f"date_role '{role_norm}' is not allowed for metric '{info.metric_id}'",
                    )
            explicit_date_tbl = _validate_date_role_rbac(
                role_norm,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
            if (
                explicit_date_tbl is not None
                and scope_anchor_tables
                and catalog.join_edges
            ):
                _validate_table_connection_rbac(
                    _pick_primary_anchor(scope_anchor_tables, catalog),
                    explicit_date_tbl,
                    catalog,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                )
            date_role = role_norm
            provenance["date_role"] = "explicit"
        elif (
            can_inherit
            and inherited_context is not None
            and inherited_context.date_role is not None
        ):
            inherited_role = inherited_context.date_role.strip().lower()
            inherited_role_prov = inherited_context.field_provenance.get("date_role")
            metrics_replaced = draft.metrics is not None and (
                active_metric_ids != inherited_metric_ids
            )
            if inherited_role not in catalog.date_roles:
                raise _ResolutionError(
                    "clarification_required",
                    f"Inherited date_role '{inherited_context.date_role}' is not supported by current catalog",
                    missing_fields=["date_role"],
                )
            if (metrics_replaced and inherited_role_prov == "catalog_default") or (
                any_snapshot and inherited_role != "snapshot"
            ):
                date_role = None
            else:
                compatible = all(
                    not info.allowed_date_roles
                    or inherited_role in info.allowed_date_roles
                    for info in catalog_infos
                ) and not (
                    period is not None
                    and period.kind == "range"
                    and has_adhoc_metric
                    and inherited_role in NON_TEMPORAL_DATE_ROLES
                )
                if compatible:
                    date_role = inherited_role
                    provenance["date_role"] = "inherited"
                    used_inheritance = True
                elif metrics_replaced and inherited_role_prov in {
                    "explicit",
                    "inherited",
                }:
                    raise _ResolutionError(
                        "clarification_required",
                        f"Inherited explicit date_role '{inherited_role}' is incompatible with the updated metric(s)",
                        missing_fields=["date_role"],
                    )
                else:
                    date_role = None
        else:
            date_role = None

        has_active_baseline = "baseline" not in clear_set and (
            (draft.baseline is not None and draft.baseline.kind != "none")
            or (
                draft.baseline is None
                and can_inherit
                and inherited_context is not None
                and inherited_context.baseline is not None
            )
        )
        if date_role is None and catalog_infos:
            if (
                period is not None
                and period.kind == "all_available"
                and not all_snapshot
                and not has_active_baseline
                and time_grain is None
            ):
                date_role = "not_applicable"
                provenance["date_role"] = "derived"
            else:
                defaults = {info.default_date_role for info in catalog_infos}
                if len(defaults) == 1:
                    default_role = next(iter(defaults))
                    if not (
                        period is not None
                        and period.kind == "range"
                        and has_adhoc_metric
                        and default_role in NON_TEMPORAL_DATE_ROLES
                    ):
                        date_role = default_role
                        provenance["date_role"] = "catalog_default"
                        assumptions.append(
                            ScopeAssumption(
                                field="date_role",
                                source="catalog_default",
                                message=f"Áp dụng vai trò ngày mặc định '{default_role}' theo catalog.",
                            )
                        )
                else:
                    raise _ResolutionError(
                        "clarification_required",
                        f"Metrics disagree on default date_role: {sorted(defaults)}",
                        missing_fields=["date_role"],
                    )
        if (
            date_role is None
            and time_grain
            and "order_date" in catalog.date_roles
            and set(scope_anchor_tables) & {"orders", "lineitem"}
        ):
            date_role = "order_date"
            provenance["date_role"] = "derived"

        # 4. Baseline
        def _derive_baseline_preserving_missing() -> tuple[
            ResolvedBaseline | None, bool
        ]:
            if any_snapshot:
                raise _ResolutionError(
                    "unavailable",
                    "Cannot apply historical comparison baseline for snapshot-only metric",
                )
            if period is None:
                return None, False
            try:
                derived_base, base_assumption = _derive_previous_baseline(
                    period, has_snapshot_metric=any_snapshot
                )
            except _ResolutionError as exc:
                if exc.status == "clarification_required":
                    merged = list(
                        dict.fromkeys([*draft.missing_user_inputs, *exc.missing_fields])
                    )
                    raise _ResolutionError(
                        exc.status,
                        exc.message,
                        missing_fields=merged,
                    ) from exc
                raise
            provenance["baseline"] = "derived"
            assumptions.append(base_assumption)
            return derived_base, True

        if "baseline" in clear_set:
            baseline: ResolvedBaseline | None = None
        elif draft.baseline is not None:
            if draft.baseline.kind == "none":
                baseline = None
            elif draft.baseline.kind == "explicit":
                b_start = _parse_iso_date(draft.baseline.start, "baseline.start")
                b_end = _parse_iso_date(
                    draft.baseline.end_exclusive, "baseline.end_exclusive"
                )
                if b_start >= b_end:
                    raise _ResolutionError(
                        "invalid_draft",
                        "baseline.start must be strictly before baseline.end_exclusive",
                    )
                baseline = ResolvedBaseline(
                    kind="explicit",
                    source="explicit",
                    start=b_start,
                    end_exclusive=b_end,
                    grain=draft.baseline.grain,
                )
                provenance["baseline"] = "explicit"
            else:
                baseline, _ = _derive_baseline_preserving_missing()
        elif (
            can_inherit
            and inherited_context is not None
            and inherited_context.baseline is not None
            and not (any_snapshot and inherited_context.baseline.source != "explicit")
        ):
            if period_changed and inherited_context.baseline.kind == "previous_period":
                baseline, _ = _derive_baseline_preserving_missing()
            else:
                baseline = inherited_context.baseline.model_copy(deep=True)
                provenance["baseline"] = "inherited"
                used_inheritance = True
        else:
            baseline = None

        if baseline is not None and any_snapshot:
            raise _ResolutionError(
                "unavailable",
                "Cannot apply historical comparison baseline for snapshot-only metric",
            )

        # A named entity immediately following Top N determines the ranked grain.
        # Additional grouping phrases require the draft's full dimension scope.
        top_entity = None
        if draft.top_n is not None:
            from src.utils.date_role_evidence import is_negated_at

            entity_keys = {
                "khách hàng": "customer.c_custkey",
                "customers": "customer.c_custkey",
                "nhà cung cấp": "supplier.s_suppkey",
                "suppliers": "supplier.s_suppkey",
                "linh kiện": "part.p_partkey",
                "parts": "part.p_partkey",
                "đơn hàng": "orders.o_orderkey",
                "orders": "orders.o_orderkey",
            }
            for phrase, key in entity_keys.items():
                if any(
                    not is_negated_at(question.casefold(), match.start())
                    for match in re.finditer(
                        rf"\btop\s+{draft.top_n}\s+{re.escape(phrase)}\b",
                        question,
                        re.IGNORECASE,
                    )
                ):
                    if top_entity and top_entity != key:
                        top_entity = None
                        break
                    grouping_text = re.sub(
                        r"\btheo\s+(?:doanh\s+thu|số\s+lượng|giá|tổng\s+tiền)\b|\bby\s+(?:revenue|quantity|price|count)\b",
                        " ",
                        question,
                        flags=re.IGNORECASE,
                    )
                    if not re.search(
                        r"\b(?:theo|mỗi|từng|by|per|each)\b",
                        grouping_text,
                        re.IGNORECASE,
                    ):
                        top_entity = key

        # 5. Dimensions
        if "dimensions" in clear_set:
            dimensions: list[str] = []
        elif (
            top_entity
            or draft.dimensions is not None
            or re.search(
                r"(?:theo\s+(?:từng\s+)?(?:khu\s+vực|vùng)|by\s+(?:the\s+)?region)\b",
                question,
                re.IGNORECASE,
            )
        ):
            from src.agents.analytics.intent_resolution.catalog import (
                _question_geographic_dimension,
            )

            dimension_drafts = (
                [top_entity]
                if top_entity
                else list(draft.dimensions)
                if draft.dimensions is not None
                else ["region"]
            )
            if top_entity:
                # Validate the original draft before replacing its ranked grain.
                for raw_dim in draft.dimensions or []:
                    _resolve_dimension_or_column(
                        _question_geographic_dimension(raw_dim, catalog, question),
                        catalog,
                        allowed_tables=allowed_tables,
                        denied_columns=denied_columns,
                        anchor_tables=scope_anchor_tables,
                    )
            geographic = [
                i
                for i, dim in enumerate(dimension_drafts)
                if dim.casefold()
                in {
                    "customer_region",
                    "supplier_region",
                    "region",
                    "r_name",
                    "region.r_name",
                }
            ]
            if geographic:
                from src.utils.date_role_evidence import is_negated_at

                def stated_role(pattern: str) -> bool:
                    return any(
                        not is_negated_at(question.casefold(), m.start())
                        for m in re.finditer(pattern, question, re.IGNORECASE)
                    )

                customer = stated_role(
                    r"(?:khu\s+vực|vùng|region)\s+(?:của\s+)?(?:khách\s+hàng|customer|buyer)|\b(?:customer|buyer)\s+region\b"
                )
                supplier = stated_role(
                    r"(?:khu\s+vực|vùng|region)\s+(?:của\s+)?(?:nhà\s+cung\s+cấp|supplier|vendor)|\b(?:supplier|vendor)\s+region\b"
                )
                if not customer and not supplier and len(metrics) == 1:
                    # Counting one entity identifies its own geography.
                    expression = metrics[0].expression
                    if expression:
                        try:
                            count = sqlglot.parse_one(expression, read="duckdb")
                        except sqlglot.errors.ParseError:
                            count = None
                        if isinstance(count, exp.Count):
                            owners = {
                                c.table.lower() for c in count.find_all(exp.Column)
                            }
                            customer = (
                                owners == {"customer"}
                                and "khách hàng" in question.casefold()
                            )
                            supplier = (
                                owners == {"supplier"}
                                and "nhà cung cấp" in question.casefold()
                            )
                if not customer and not supplier:
                    raise _ResolutionError(
                        "clarification_required",
                        "Bạn muốn phân theo khu vực của khách hàng hay của nhà cung cấp?",
                        missing_fields=["region_role"],
                    )
                if customer != supplier:
                    for i in geographic:
                        dimension_drafts[i] = (
                            "customer_region" if customer else "supplier_region"
                        )
            dimensions = [
                _resolve_dimension_or_column(
                    _question_geographic_dimension(dim, catalog, question),
                    catalog,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                    anchor_tables=scope_anchor_tables,
                )
                for dim in dimension_drafts
            ]
            provenance["dimensions"] = "explicit"
        elif (
            can_inherit
            and inherited_context is not None
            and inherited_context.dimensions
        ):
            dimensions = list(inherited_context.dimensions)
            provenance["dimensions"] = "inherited"
            used_inheritance = True
        else:
            dimensions = []

        # A follow-up asking for the overall change uses the inherited filters
        # and periods. An earlier breakdown is only retained when requested again.
        if decomposition_requested and provenance.get("dimensions") == "inherited":
            dimensions = []
            provenance["dimensions"] = "derived"
        if (
            decomposition_requested and not dimensions
            and provenance.get("time_grain") == "inherited"
        ):
            time_grain = None
            provenance["time_grain"] = "derived"

        # 6. Filters (column-scoped set/clear semantics; multi-predicate conjunction per column)
        if "filters" in clear_set:
            filters: list[ResolvedFilter] = []
        else:
            filters_by_col: dict[str, list[ResolvedFilter]] = {}
            inherited_filter_cols: set[str] = set()
            if can_inherit and inherited_context is not None:
                for flt in inherited_context.filters:
                    filters_by_col.setdefault(flt.column, []).append(
                        flt.model_copy(deep=True)
                    )
                    inherited_filter_cols.add(flt.column)
            for raw_col in draft.clear_filter_columns:
                target_col = _resolve_dimension_or_column(
                    raw_col,
                    catalog,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                    anchor_tables=scope_anchor_tables,
                )
                filters_by_col.pop(target_col, None)
                inherited_filter_cols.discard(target_col)
            if draft.filters is not None:
                draft_by_col: dict[str, list[ResolvedFilter]] = {}
                for item in draft.filters:
                    resolved_flt = _validate_filter(
                        item,
                        catalog,
                        allowed_tables=allowed_tables,
                        denied_columns=denied_columns,
                        anchor_tables=scope_anchor_tables,
                        question=question,
                    )
                    draft_by_col.setdefault(resolved_flt.column, []).append(
                        resolved_flt
                    )
                for col, col_filters in draft_by_col.items():
                    filters_by_col[col] = col_filters
                    inherited_filter_cols.discard(col)
                provenance["filters"] = "explicit"
            elif inherited_filter_cols:
                provenance["filters"] = "inherited"
            if inherited_filter_cols:
                used_inheritance = True
            filters = [
                flt for col_filters in filters_by_col.values() for flt in col_filters
            ]

        # A single equality filter on a named location does not request a
        # separate grouping of that location.
        if (
            not can_inherit
            and len(dimensions) == 1
            and any(f.column == dimensions[0] and f.operator == "eq" for f in filters)
            and re.search(
                r"\b(?:ở|tại|in|from)\s+(?:quốc\s+gia|nước|country|nation)\b",
                question,
                re.IGNORECASE,
            )
            and not re.search(
                r"\b(?:theo|mỗi|từng|by|per|each|top)\b", question, re.IGNORECASE
            )
        ):
            dimensions = []
            provenance["dimensions"] = "derived"

        # 7. Sort, top_n, sample_floor
        overall_decomposition = decomposition_requested and not dimensions and not time_grain
        incompatible_inherited_fields: list[str] = []
        incompatible_inherited_msgs: list[str] = []

        sort_spec, sort_source, sort_conflict = _resolve_sort(
            None if late_contribution_requested else draft.sort,
            clear_sort=("sort" in clear_set or late_contribution_requested
                        or (overall_decomposition and draft.sort is None)),
            metrics=metrics,
            dimensions=dimensions,
            catalog=catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
            anchor_tables=scope_anchor_tables,
            filters=filters,
            can_inherit=can_inherit and not late_contribution_requested,
            inherited_context=inherited_context,
            inherited_metric_ids=inherited_metric_ids,
            dimensions_replaced=draft.dimensions is not None,
        )
        if sort_source is not None:
            provenance["sort"] = sort_source
            used_inheritance = used_inheritance or sort_source == "inherited"
        if sort_conflict is not None:
            incompatible_inherited_fields.append("sort")
            incompatible_inherited_msgs.append(sort_conflict)

        if ("top_n" in clear_set or late_contribution_requested
                or (overall_decomposition and draft.top_n is None)):
            top_n: int | None = None
        elif draft.top_n is not None:
            if draft.top_n < 1:
                raise _ResolutionError("invalid_draft", "top_n must be >= 1")
            top_n = draft.top_n
            provenance["top_n"] = "explicit"
        elif (
            can_inherit
            and inherited_context is not None
            and inherited_context.top_n is not None
        ):
            top_n = inherited_context.top_n
            provenance["top_n"] = "inherited"
            used_inheritance = True
        else:
            top_n = None

        if ("sample_floor" in clear_set
                or ((late_contribution_requested or overall_decomposition) and draft.sample_floor is None)):
            sample_floor: ResolvedSampleFloor | None = None
        elif draft.sample_floor is not None:
            if draft.sample_floor.min_count < 1:
                raise _ResolutionError(
                    "invalid_draft", "sample_floor.min_count must be >= 1"
                )
            floor_target = draft.sample_floor.metric_or_column.strip()
            floor_target = LINE_COUNTER_ALIASES.get(floor_target.lower(), floor_target)
            matched_floor = _match_scope_metric_id(
                floor_target,
                metrics,
                catalog,
                allowed_tables=allowed_tables,
                denied_columns=denied_columns,
            )
            if matched_floor is not None:
                floor_target = matched_floor
            elif floor_target.lower() in BUILTIN_SAMPLE_COUNTERS:
                if (
                    floor_target.lower() == "line_count"
                    and allowed_tables is not None
                    and "lineitem" not in allowed_tables
                ):
                    raise _ResolutionError(
                        "invalid_draft",
                        "Sample floor 'line_count' requires access to table 'lineitem'",
                    )
            else:
                floor_target = _resolve_dimension_or_column(
                    floor_target,
                    catalog,
                    allowed_tables=allowed_tables,
                    denied_columns=denied_columns,
                    anchor_tables=scope_anchor_tables,
                )
            sample_floor = ResolvedSampleFloor(
                metric_or_column=floor_target,
                operator=draft.sample_floor.operator,
                min_count=draft.sample_floor.min_count,
            )
            provenance["sample_floor"] = "explicit"
        elif (
            can_inherit
            and inherited_context is not None
            and inherited_context.sample_floor is not None
        ):
            inherited_floor_target = (
                inherited_context.sample_floor.metric_or_column.strip()
            )
            inherited_floor_lower = inherited_floor_target.lower()
            metrics_replaced = draft.metrics is not None and (
                active_metric_ids != inherited_metric_ids
            )
            builtin_compatible = inherited_floor_lower in BUILTIN_SAMPLE_COUNTERS and (
                not metrics_replaced
                or "lineitem" in scope_anchor_tables
                or inherited_floor_lower != "line_count"
            )
            floor_compatible = (
                builtin_compatible
                or inherited_floor_target in active_metric_ids
                or (
                    inherited_floor_target not in inherited_metric_ids
                    and inherited_floor_lower not in BUILTIN_SAMPLE_COUNTERS
                )
            )
            if floor_compatible:
                sample_floor = inherited_context.sample_floor.model_copy(deep=True)
                provenance["sample_floor"] = "inherited"
                used_inheritance = True
            else:
                sample_floor = None
                incompatible_inherited_fields.append("sample_floor")
                incompatible_inherited_msgs.append(
                    f"Inherited sample_floor target '{inherited_floor_target}' is no longer compatible with the updated metrics; please confirm sample_floor or clear it"
                )
        else:
            sample_floor = None

        if (
            all_snapshot
            and period is not None
            and provenance.get("period") == "inherited"
        ):
            raise _ResolutionError(
                "clarification_required",
                "Chỉ số snapshot không dùng khoảng thời gian lịch sử kế thừa; vui lòng bỏ kỳ thời gian (period) để xem trạng thái hiện tại.",
                missing_fields=["period"],
            )

        if incompatible_inherited_fields:
            raise _ResolutionError(
                "clarification_required",
                "; ".join(incompatible_inherited_msgs),
                missing_fields=list(
                    dict.fromkeys(
                        [*draft.missing_user_inputs, *incompatible_inherited_fields]
                    )
                ),
            )

        # 8. Missing essential scope -> clarification_required
        if (
            period is not None
            and period.kind == "range"
            and has_adhoc_metric
            and date_role in NON_TEMPORAL_DATE_ROLES
        ):
            raise _ResolutionError(
                "invalid_draft",
                f"date_role '{date_role}' cannot be applied to a range period for ad-hoc metrics",
            )
        optional_breakdown_tokens = {
            "dimensions",
            "dimension",
            "segment",
            "customer_segment",
            "region",
            "geography",
            "breakdown",
        }
        missing_fields = [
            item
            for item in dict.fromkeys(draft.missing_user_inputs)
            if not (metrics and item.strip().lower() in optional_breakdown_tokens)
            and not (
                (period is not None or all_snapshot or all_entity_snapshot)
                and item.strip().lower() == "period"
            )
        ]
        if not metrics and "metrics" not in missing_fields:
            missing_fields.append("metrics")
        if not metrics and "period" in missing_fields:
            missing_fields.remove("period")
        if (
            period is None
            and metrics
            and not all_snapshot
            and not all_entity_snapshot
            and "period" not in missing_fields
        ):
            missing_fields.append("period")
        if all_entity_snapshot and period is None and date_role is None:
            date_role = "snapshot"
            provenance["date_role"] = "derived"
        if (
            period is not None
            and period.kind == "range"
            and date_role is None
            and "date_role" not in missing_fields
        ):
            missing_fields.append("date_role")
        if missing_fields:
            notice = (
                _format_reuse_notice(reuse_rejected_reason, reuse_rejected_detail)
                if reuse_rejected_reason
                else untrusted_notice
            )
            prompts = {
                "metrics": "Bạn muốn phân tích theo chỉ số nào?",
                "period": "Bạn muốn dùng kỳ thời gian nào cho phân tích?",
                "date_role": "Bạn muốn lọc theo ngày đặt, ngày giao hay ngày nhận hàng?",
                "baseline": "Bạn muốn so sánh với kỳ nào?",
                "reference_turn_id": "Bạn muốn tham chiếu lượt phân tích nào?",
            }
            return ContextResolution(
                status="clarification_required",
                missing_fields=missing_fields,
                reuse_rejected_reason=reuse_rejected_reason,
                source_notice=notice,
                clarification_question=" ".join(
                    prompts.get(
                        field, "Bạn có thể làm rõ phạm vi phân tích cần dùng không?"
                    )
                    for field in missing_fields
                ),
            )
        if (
            period is not None
            and period.kind == "all_available"
            and any_snapshot
            and active_metric_ids <= {"customer_count", "supplier_count"}
        ):
            period = None
            provenance["period"] = "snapshot"
        if period is not None and any_snapshot:
            if provenance.get("period") == "inherited":
                raise _ResolutionError(
                    "clarification_required",
                    "Chỉ số snapshot không dùng khoảng thời gian lịch sử kế thừa; vui lòng bỏ kỳ thời gian (period) để xem trạng thái hiện tại.",
                    missing_fields=["period"],
                )
            raise _ResolutionError(
                "unavailable",
                "Nguồn chỉ lưu trạng thái hiện tại của đối tượng snapshot nên không thể tính cho kỳ lịch sử.",
                unavailable_reason="missing_source",
                missing_sources=["historical_inventory_snapshot"]
                if "inventory_value" in active_metric_ids
                else [],
            )

        _validate_scope_dependencies(
            metrics=metrics,
            date_role=date_role,
            dimensions=dimensions,
            filters=filters,
            sort_spec=sort_spec,
            sample_floor=sample_floor,
            catalog=catalog,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )

        requirements = _build_requirements(
            draft,
            metrics,
            dimensions,
            period,
            baseline,
            catalog,
            time_grain=time_grain,
            allowed_tables=allowed_tables,
            denied_columns=denied_columns,
        )
        if decomposition_requested and baseline is not None:
            requirements.append(AnalysisRequirement(
                requirement_id="req_order_value_decomposition",
                objective_kind="contribution",
                description="Phân rã đối xứng thay đổi doanh thu thuần theo số đơn và giá trị trung bình mỗi đơn.",
                metric_refs=["net_revenue", "order_count", "average_order_value"],
                scope_refs=["period", "baseline"],
                notes="order_value_decomposition",
            ))
        if (
            late_contribution_requested and baseline is not None
            and dimensions == ["lineitem.l_shipmode"] and sample_floor is None
        ):
            requirements.append(AnalysisRequirement(
                requirement_id="req_late_line_contribution", objective_kind="contribution",
                description="So sánh tỷ lệ trễ toàn nguồn và đóng góp của từng phương thức vào thay đổi số dòng trễ.",
                metric_refs=["late_delivery_rate"], scope_refs=["period", "baseline", "dimensions"],
                notes="late_line_contribution",
            ))
        for idx_ms, ms_concept in enumerate(missing_source_concepts, start=1):
            ms_desc = MISSING_SOURCE_CONCEPTS.get(ms_concept, (ms_concept,))[0]
            requirements.append(
                AnalysisRequirement(
                    requirement_id=f"req_missing_{idx_ms}",
                    objective_kind="missing_source",
                    description=f"Không thể xác minh vì kho TPC-H thiếu nguồn dữ liệu: {ms_desc}",
                    metric_refs=[],
                    scope_refs=[ms_concept],
                    evidence_status="unverifiable",
                    notes=f"missing_source:{ms_concept}",
                )
            )
        resolved_metric_versions = {
            m.metric_id: m.version
            for m in metrics
            if m.definition_source == "catalog" and m.version is not None
        }
        dropped_notice = (
            _format_reuse_notice(reuse_rejected_reason, reuse_rejected_detail)
            if reuse_rejected_reason and not used_inheritance
            else None
        )
        final_source_notice = dropped_notice or untrusted_notice
        if "average_order_value" in active_metric_ids and (
            bool(dimensions) or bool(filters)
        ):
            assumptions.append(
                ScopeAssumption(
                    field="metrics",
                    source="catalog_default",
                    message=(
                        "Giá trị đơn hàng trung bình (AOV) trong phạm vi lọc/nhóm "
                        "được tính bằng tổng doanh thu thuần của các dòng thỏa điều kiện "
                        "chia cho số đơn hàng phân biệt (COUNT DISTINCT o_orderkey) trong phạm vi đó."
                    ),
                )
            )

        provenance_sources: dict[str, str] = {}
        for field_key, prov_val in provenance.items():
            if prov_val == "explicit":
                provenance_sources[field_key] = "user_input"
            elif prov_val == "inherited":
                provenance_sources[field_key] = (
                    f"turn:{reference_turn_id}"
                    if reference_turn_id
                    else "inherited_context"
                )
            elif prov_val == "catalog_default":
                provenance_sources[field_key] = "semantic_catalog"
            elif prov_val == "derived":
                provenance_sources[field_key] = (
                    "policy:previous_calendar_period_v1"
                    if field_key == "baseline"
                    else "policy:all_available_v1"
                    if field_key == "period"
                    and period
                    and period.kind == "all_available"
                    else "business_reference_clock"
                    if field_key == "period"
                    else "semantic_catalog"
                )

        scope_payload = {
            "metrics": [m.model_dump(mode="json") for m in metrics],
            "period": period.model_dump(mode="json") if period else None,
            "time_grain": time_grain,
            "baseline": baseline.model_dump(mode="json") if baseline else None,
            "date_role": date_role,
            "dimensions": dimensions,
            "filters": [f.model_dump(mode="json") for f in filters],
            "sort": sort_spec.model_dump(mode="json") if sort_spec else None,
            "top_n": top_n,
            "sample_floor": (
                sample_floor.model_dump(mode="json") if sample_floor else None
            ),
            "source_snapshot": eff_source_snapshot,
            "source_generation": eff_source_generation,
        }
        digest = _context_digest(scope_payload)
        context = AnalysisContext(
            context_id=f"ctx_{digest[:16]}",
            context_hash=digest,
            original_question=question,
            metrics=metrics,
            period=period,
            time_grain=time_grain,
            baseline=baseline,
            date_role=date_role,
            dimensions=dimensions,
            filters=filters,
            sort=sort_spec,
            top_n=top_n,
            sample_floor=sample_floor,
            requirements=requirements,
            assumptions=assumptions,
            field_provenance=provenance,
            provenance_sources=provenance_sources,
            reference_turn_id=reference_turn_id if used_inheritance else None,
            source_id=eff_source_id,
            source_snapshot=eff_source_snapshot,
            source_generation=eff_source_generation,
            source_trusted=eff_source_trusted if source_identity is not None else None,
            source_untrusted_reason=eff_untrusted_reason,
            metric_catalog_versions=resolved_metric_versions,
            dropped_reference_notice=dropped_notice,
            business_reference_date=business_reference_date,
            analytics_timezone=analytics_timezone,
            baseline_policy_version=(
                "previous_calendar_period_v1"
                if baseline is not None and baseline.source == "derived"
                else None
            ),
            baseline_calendar=(
                "gregorian"
                if baseline is not None and baseline.source == "derived"
                else None
            ),
            baseline_reason=(
                "open_comparative_investigation_without_explicit_baseline"
                if baseline is not None and baseline.source == "derived"
                else None
            ),
            missing_sources=missing_source_concepts,
        )
        return ContextResolution(
            status="resolved",
            context=context,
            reuse_rejected_reason=reuse_rejected_reason,
            source_notice=final_source_notice,
            missing_sources=missing_source_concepts,
        )
    except _ResolutionError as exc:
        return ContextResolution(
            status=exc.status,
            missing_fields=exc.missing_fields,
            conflicting_fields=exc.conflicting_fields,
            validation_errors=[exc.message],
            reuse_rejected_reason=exc.reuse_rejected_reason,
            clarification_question=(
                exc.message if exc.status == "clarification_required" else None
            ),
            unavailable_reason=exc.unavailable_reason,
            missing_sources=exc.missing_sources,
        )


_MONTH_SLUGS: tuple[str, ...] = (
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
)


def _period_column_slug(start: date, grain: str | None) -> str:
    if grain == "quarter":
        quarter_num = ((start.month - 1) // 3) + 1
        return f"q{quarter_num}"
    if grain == "month":
        return _MONTH_SLUGS[start.month - 1]
    if grain == "year":
        return f"y{start.year}"
    return start.isoformat().replace("-", "_")


def format_canonical_scope_prompt_block(
    analysis_context: AnalysisContext | dict[str, Any] | None,
    requirements: list[Any] | None = None,
) -> str:
    """Render backend-validated AnalysisContext and requirements for Planner / SQL / Synthesizer."""
    if not analysis_context:
        return ""
    ctx = (
        analysis_context
        if isinstance(analysis_context, AnalysisContext)
        else AnalysisContext.model_validate(analysis_context)
    )
    from src.utils.schema_context import (
        TPCH_DATE_ROLES,
        get_dimensions,
        get_semantic_metrics,
    )

    semantic_metrics = get_semantic_metrics()
    dims_catalog = get_dimensions()

    lines: list[str] = [
        "=== CANONICAL BACKEND ANALYSIS SCOPE (AUTHORITATIVE) ===",
        f"context_hash: {ctx.context_hash}",
        f"original_question: {ctx.original_question}",
    ]
    if ctx.business_reference_date is not None:
        lines.append(
            f"business_reference_clock: {ctx.business_reference_date.isoformat()} ({ctx.analytics_timezone})"
        )

    if ctx.metrics:
        lines.append("metrics:")
        for m in ctx.metrics:
            spec = semantic_metrics.get(m.metric_id)
            if spec is not None:
                lines.append(
                    f"  - {m.metric_id} ({spec.vietnamese_name}): SQL `{spec.formula}` | tables={list(spec.required_tables)}"
                )
            else:
                lines.append(
                    f"  - {m.metric_id} ({m.label or 'custom'}): SQL `{m.expression}`"
                )

    date_col = None
    if ctx.date_role and ctx.date_role in TPCH_DATE_ROLES:
        role_spec = TPCH_DATE_ROLES[ctx.date_role]
        date_col = f"{role_spec.table}.{role_spec.column}"
    lines.append(
        f"date_role: {ctx.date_role or 'not_applicable'}"
        + (f" (column={date_col})" if date_col else "")
    )

    if ctx.period is not None:
        if ctx.period.kind == "all_available":
            lines.append("period: all_available (NO date WHERE restriction)")
        elif ctx.period.start and ctx.period.end_exclusive:
            col_hint = date_col or "orders.o_orderdate"
            lines.append(
                f"period: [{ctx.period.start.isoformat()}, {ctx.period.end_exclusive.isoformat()}) "
                f"-> SQL `{col_hint} >= DATE '{ctx.period.start.isoformat()}' AND {col_hint} < DATE '{ctx.period.end_exclusive.isoformat()}'`"
            )
    elif ctx.date_role == "snapshot":
        lines.append("period: snapshot_current_state (NO historical date filter)")
    if ctx.time_grain:
        lines.append(
            f"time_grain: GROUP BY calendar {ctx.time_grain} of the resolved date_role"
        )

    if ctx.baseline is not None:
        col_hint = date_col or "orders.o_orderdate"
        lines.append(
            f"baseline ({ctx.baseline.kind}, source={ctx.baseline.source}): "
            f"[{ctx.baseline.start.isoformat()}, {ctx.baseline.end_exclusive.isoformat()}) "
            f"-> SQL `{col_hint} >= DATE '{ctx.baseline.start.isoformat()}' AND {col_hint} < DATE '{ctx.baseline.end_exclusive.isoformat()}'`"
        )
        if len(ctx.metrics) == 1:
            m_id = ctx.metrics[0].metric_id
            b_slug = _period_column_slug(ctx.baseline.start, ctx.baseline.grain)
            f_slug = (
                _period_column_slug(
                    ctx.period.start, ctx.period.grain or ctx.baseline.grain
                )
                if ctx.period and ctx.period.start
                else "focal"
            )
            delta_alias = "revenue_delta" if "revenue" in m_id else f"{m_id}_delta"
            q_low = ctx.original_question.lower()
            prefers_drop = any(
                w in q_low for w in ("giảm", "tụt", "sụt", "drop", "declin", "loss")
            )
            order_dir = "ASC" if prefers_drop else "DESC"
            lines.append(
                f"comparison_projection_hint: Use unrounded conditional aggregation `SUM(CASE WHEN ... THEN ... ELSE 0 END)` or `FILTER (WHERE ...)` "
                f"with aliases `{b_slug}_{m_id}`, `{f_slug}_{m_id}`, and `{delta_alias}` = `{f_slug}_{m_id} - {b_slug}_{m_id}`"
                + (
                    f"; if overall change is unclear or drop investigation, check sign / ORDER BY `{delta_alias}` {order_dir}."
                    if ctx.sort is None
                    else "."
                )
            )

    if ctx.dimensions:
        dim_parts = []
        entity_key_hints: list[str] = []
        for d in ctx.dimensions:
            dspec = dims_catalog.get(d)
            dim_parts.append(f"{d} -> {dspec.table}.{dspec.column}" if dspec else d)
            if d in {"supplier.s_name", "supplier"}:
                entity_key_hints.append(
                    "SELECT and GROUP BY both `supplier.s_suppkey AS supplier_id, supplier.s_name AS supplier_name`"
                )
            elif d in {"customer.c_name", "customer"}:
                entity_key_hints.append(
                    "SELECT and GROUP BY both `customer.c_custkey AS customer_id, customer.c_name AS customer_name`"
                )
            elif d in {"part.p_name", "part"}:
                entity_key_hints.append(
                    "SELECT and GROUP BY both `part.p_partkey AS part_id, part.p_name AS part_name`"
                )
        lines.append(f"dimensions (GROUP BY): {', '.join(dim_parts)}")
        for kh in entity_key_hints:
            lines.append(f"entity_grain_hint: {kh}")
    else:
        lines.append(
            "dimensions (GROUP BY): [] (none — aggregate total unless objective/comparison requires)"
        )

    if ctx.filters:
        lines.append(
            "filters (apply ONLY these exact WHERE predicates; do NOT retain removed filters):"
        )
        for flt in ctx.filters:
            val_repr = flt.values if flt.values else flt.value
            lines.append(f"  - {flt.column} {flt.operator} {val_repr!r}")
    else:
        lines.append("filters: [] (none)")

    has_rate_metric = any(
        m.metric_id
        in {"late_delivery_rate", "returned_line_rate", "average_order_value"}
        for m in ctx.metrics
    )
    if has_rate_metric:
        lines.append(
            "rate_precision_hint: Project integer numerator and denominator columns explicitly (e.g., `late_lines`, `total_lines`), protect division with `NULLIF(..., 0)` (NEVER wrap division in COALESCE(..., 0)), sort by unrounded exact ratio `CAST(numerator AS DOUBLE) / NULLIF(denominator, 0)` + deterministic tie-breaker (`s_name ASC` / entity key), NEVER sort by `ROUND(..., 2)`."
        )
    if ctx.sort is not None:
        tie_str = (
            f", tie_breaker={ctx.sort.tie_breaker}" if ctx.sort.tie_breaker else ""
        )
        lines.append(
            f"sort: ORDER BY {ctx.sort.by} {ctx.sort.direction.upper()}{tie_str}"
        )
    if ctx.top_n is not None:
        lines.append(f"top_n: LIMIT {ctx.top_n}")
    elif ctx.dimensions:
        lines.append(
            "row_limit_hint: No top_n requested — do NOT add an arbitrary small LIMIT (keep full grouped cohort)."
        )
    if ctx.sample_floor is not None:
        lines.append(
            f"sample_floor: HAVING {ctx.sample_floor.metric_or_column} {ctx.sample_floor.operator} {ctx.sample_floor.min_count}"
        )

    reqs = requirements if requirements is not None else ctx.requirements
    if reqs:
        lines.append("requirements:")
        for req in reqs:
            if isinstance(req, dict):
                lines.append(
                    f"  - [{req.get('requirement_id')}] ({req.get('objective_kind')}): {req.get('description')}"
                )
            else:
                lines.append(
                    f"  - [{req.requirement_id}] ({req.objective_kind}): {req.description}"
                )

    if ctx.assumptions:
        lines.append("assumptions:")
        for a in ctx.assumptions:
            lines.append(f"  - [{a.field}/{a.source}] {a.message}")

    lines.append(
        "CRITICAL: Never remap relative dates outside warehouse coverage to historical demo years (e.g. 1995/1996); execute against the exact normalized dates above."
    )
    lines.append("=== END CANONICAL ANALYSIS SCOPE ===")
    return "\n".join(lines)
