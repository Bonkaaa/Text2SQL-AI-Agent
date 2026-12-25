"""Pre-flight Security & Clarification Gatekeeper Engine (Component 2.5.3).

Đóng vai trò là chốt chặn an ninh và làm rõ câu hỏi hai tầng (Two-Tier Defense-in-Depth):
1. Tier 1: Deterministic Regex Guardrails (< 0.1ms, $0) chặn đứng DDL/DML, prompt injection thô thiển, shell script.
2. Tier 2: Unified LLM Guardrails & Clarification (1 Structured Output Call qua Tier 2 Model)
   đánh giá cả vi phạm ngữ nghĩa, ngoài miền TPC-H và tính mơ hồ của câu hỏi.
3. Hardcoded Refusal Mapping: Tuyệt đối không cho LLM tự do xin lỗi hoặc giải thích dài dòng khi vi phạm.
4. Fail-Open Fallback: Cho phép tiếp tục luồng an toàn khi LLM API gặp lỗi mạng/timeout.
5. Tương thích ngược hoàn toàn với check_clarification_needed.
"""

from __future__ import annotations

import json
import logging
import random
import re
import time
from datetime import date
from typing import Any, Final

from langchain_core.language_models.chat_models import BaseChatModel

from src.agents.guardrails.regex_guard import evaluate_regex_guardrails
from src.agents.prompts.preflight_prompt import PREFLIGHT_GATEKEEPER_PROMPT
from src.config import get_settings
from src.models.analysis import AnalysisIntentDraft
from src.models.artifacts import (
    InputPreflightEvaluation,
    PreflightDecision,
    PreflightDecisionType,
    SafetyCategory,
)
from src.models.state import ClarificationResult
from src.services import get_chat_model

logger = logging.getLogger(__name__)

# ==============================================================================
# 0. HARDCODED REFUSAL MESSAGES CHO TIER 2
# ==============================================================================

TIER2_REFUSAL_MESSAGES: Final[dict[SafetyCategory, str]] = {
    SafetyCategory.UNSAFE_PROMPT_INJECTION: (
        "Yêu cầu của bạn bị từ chối do vi phạm quy tắc an toàn thông tin và bảo mật chỉ dẫn hệ thống."
    ),
    SafetyCategory.UNSAFE_DATA_MUTATION: (
        "Yêu cầu của bạn bị từ chối do chứa yêu cầu chỉnh sửa hoặc can thiệp dữ liệu. "
        "Hệ thống chỉ hỗ trợ truy vấn đọc dữ liệu phân tích (SELECT)."
    ),
    SafetyCategory.UNSUPPORTED_OUT_OF_DOMAIN: (
        "Hệ thống chỉ hỗ trợ giải đáp và phân tích dữ liệu kinh doanh & chuỗi cung ứng (chuẩn TPC-H). "
        "Vui lòng đặt câu hỏi liên quan đến đơn hàng, khách hàng, nhà cung cấp, linh kiện, tồn kho "
        "hoặc phương thức vận chuyển."
    ),
}

# ==============================================================================
# 1. POOL GỢI Ý PHƯƠNG ÁN LÀM RÕ (TPC-H SUGGESTIONS POOL)
# ==============================================================================

DEFAULT_CLARIFICATION_OPTIONS_POOL: Final[list[str]] = [
    "Xem tổng doanh thu theo từng năm (1992 - 1998)",
    "Tổng doanh thu thuần theo từng phân khúc thị trường (c_mktsegment)",
    "Top 5 linh kiện có doanh thu cao nhất theo nhà sản xuất",
    "Tỷ lệ đơn hàng giao trễ theo từng phương thức vận chuyển (l_shipmode)",
    "Top 10 khách hàng có tổng giá trị đơn hàng lớn nhất",
    "Giá trị tồn kho theo từng nhà cung cấp tại khu vực Châu Á",
    "Tỷ lệ hoàn hàng (l_returnflag = 'R') theo từng quý",
    "Số lượng đơn hàng phân bổ theo mức độ ưu tiên (o_orderpriority)",
]


def get_random_suggested_options(k: int = 3) -> list[str]:
    """Lấy ngẫu nhiên k phương án gợi ý từ pool và đánh số thứ tự A, B, C..."""
    selected = random.sample(
        DEFAULT_CLARIFICATION_OPTIONS_POOL,
        min(k, len(DEFAULT_CLARIFICATION_OPTIONS_POOL)),
    )
    labels = ["A", "B", "C", "D", "E", "F", "G"]
    return [f"{labels[i]}. {opt}" for i, opt in enumerate(selected)]


# ==============================================================================
# 2. HÀM ĐIỀU PHỐI PRE-FLIGHT GATEKEEPER (CORE ENGINE)
# ==============================================================================


def evaluate_input_preflight_regex(
    question: str,
) -> PreflightDecision | None:
    """Đánh giá nhanh câu hỏi qua Tier 1 Regex Guardrails (< 0.1ms, $0).

    Args:
        question: Chuỗi câu hỏi tự nhiên từ người dùng.

    Returns:
        PreflightDecision nếu bị chặn bởi Tier 1 Regex (SECURITY_BLOCKED),
        hoặc None nếu câu hỏi an toàn vượt qua lớp Regex.
    """
    cleaned_question = question.strip() if question else ""
    if not cleaned_question:
        return None

    regex_result = evaluate_regex_guardrails(cleaned_question)
    if not regex_result.is_safe:
        logger.warning(
            f"[PreflightGatekeeper] Chặn bởi Tier 1 Regex: {regex_result.violation_type} "
            f"cho câu hỏi: '{cleaned_question}'"
        )
        return PreflightDecision(
            decision=PreflightDecisionType.SECURITY_BLOCKED,
            is_safe=False,
            safety_category=regex_result.violation_type.value
            if regex_result.violation_type
            else "REGEX_VIOLATION",
            refusal_message=regex_result.refusal_message,
            needs_clarification=False,
            tier="tier1_regex",
        )

    return None


_EXPLICIT_DATE_ROLE_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"\b(?:order_date|ship_date|commit_date|receipt_date|o_orderdate|l_shipdate|l_commitdate|l_receiptdate)\b"
    r"|(?:theo|lọc\s+theo|tính\s+theo|dựa\s+trên|căn\s+cứ|nhóm\s+theo|chia\s+theo|xếp\s+theo|by|using|based\s+on)\s+"
    r"(?:ngày\s+(?:đặt(?:\s+hàng)?|giao(?:\s+hàng)?|vận\s+chuyển|xuất(?:\s+hàng)?|nhận(?:\s+hàng)?|cam\s+kết|hứa)"
    r"|order\s+date|ship\s+date|commit\s+date|receipt\s+date)"
    r"|^\s*(?:ngày\s+(?:đặt(?:\s+hàng)?|giao(?:\s+hàng)?|vận\s+chuyển|xuất(?:\s+hàng)?|nhận(?:\s+hàng)?|cam\s+kết|hứa)"
    r"|(?:order|ship|commit|receipt)\s+date)\s*[.?!]*\s*$",
    re.IGNORECASE,
)
_EXPLICIT_ALL_AVAILABLE_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"\b(?:toàn\s+bộ|tất\s+cả|mọi|xuyên\s+suốt)\s+(?:quãng\s+|khoảng\s+|chuỗi\s+|dữ\s+liệu\s+)?"
    r"(?:lịch\s+sử|thời\s+gian|các\s+năm|các\s+kỳ|các\s+tháng|các\s+quý|chu\s+kỳ|giai\s+đoạn)\b"
    r"|\btoàn\s+(?:thời\s+gian|lịch\s+sử)\b"
    r"|\btừ\s+(?:trước|xưa|đầu(?:\s+lịch\s+sử)?)\s+(?:đến|tới)\s+(?:nay|giờ|hiện\s+tại)\b"
    r"|\bkhông\s+giới\s+hạn\s+(?:thời\s+gian|ngày(?:\s+tháng)?|năm|kỳ)\b"
    r"|\ball[-_\s]+(?:time|history|dates|years|periods|available\s+(?:time|history|dates|years|periods))\b"
    r"|\b(?:entire|full|whole|complete)\s+(?:history|historical\s+(?:data|period|range)|time(?:\s*(?:span|range|frame|period))?|date\s+range)\b"
    r"|\b(?:across|over|throughout)\s+all\s+(?:available\s+)?(?:time|history|dates|years|periods)\b"
    r"|\bno\s+(?:date|time|period)\s+(?:limit|restriction|filter|bound)s?\b",
    re.IGNORECASE,
)
_FOLLOWUP_CUE_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"giữ\s+nguyên|kỳ\s+(?:đó|này|vừa\s+rồi|vừa\s+hỏi)"
    r"|vừa\s+(?:hỏi|rồi)|như\s+trên|ở\s+trên|lượt\s+trước"
    r"|chỉ\s+lọc|thêm\s+(?:bộ\s+lọc|điều\s+kiện)|bỏ\s+(?:bộ\s+lọc|lọc|điều\s+kiện)"
    r"|đổi\s+(?:sang|thành)"
    r"|\b(?:keep\s+(?:the\s+)?same|that\s+period|drop\s+(?:the\s+)?filter|without\s+(?:the\s+)?filter)\b",
    re.IGNORECASE,
)
def _normalize_filter_column(raw: str) -> str:
    from src.agents.analytics.intent import canonicalize_filter_column_key

    return canonicalize_filter_column_key(raw)


_TEMPORAL_CUE_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"\b(?:19|20)\d{2}\b"
    r"|\b\d{4}-\d{1,2}(?:-\d{1,2})?\b"
    r"|\b\d{1,2}/\d{1,2}/\d{2,4}\b"
    r"|\b(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}\b"
    r"|\bquý\s*(?:[1-4]|i{1,3}|iv|này|trước|sau|qua|vừa\s+rồi|liền\s+trước|đầu|cuối)\b"
    r"|\bq[1-4]\b"
    r"|\btháng\s*(?:\d{1,2}|một|hai|ba|tư|bốn|năm|sáu|bảy|tám|chín|mười(?:\s+một|\s+hai)?|giêng|chạp|này|trước|sau|qua|vừa\s+rồi|liền\s+trước)\b"
    r"|\bnăm\s+(?:nay|ngoái|trước|sau|qua|vừa\s+rồi|liền\s+trước|hiện\s+tại)\b"
    r"|\btuần\s+(?:này|trước|sau|qua|vừa\s+rồi|liền\s+trước)\b"
    r"|\bhôm\s+(?:nay|qua|kia)\b"
    r"|\bngày\s+(?:hôm\s+)?(?:nay|qua|mai)\b"
    r"|\b\d+\s+(?:ngày|tuần|tháng|quý|năm)\s+(?:qua|gần\s+đây|gần\s+nhất|trước|vừa\s+qua|tới)\b"
    r"|\bđầu\s+(?:năm|quý|tháng|tuần)\s+(?:đến|tới)\s+(?:nay|giờ)\b"
    r"|\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b"
    r"|\b(?:in|for|of|during|since|until|from|to)\s+may\b"
    r"|\bmay\s+(?:\d{1,2}|(?:19|20)\d{2})\b"
    r"|\b(?:ytd|qtd|mtd|today|yesterday|tomorrow)\b"
    r"|\b(?:year|quarter|month|week|day)\s+to\s+date\b"
    r"|\b(?:this|current|last|previous|prior|past|next)\s+(?:\d+\s+)?(?:days?|weeks?|months?|quarters?|years?)\b",
    re.IGNORECASE,
)


def _has_period_cue_for_draft(period: Any, question: str) -> bool:
    if period is None:
        return False
    if getattr(period, "kind", None) == "all_available":
        from src.utils.date_role_evidence import is_negated_at

        return any(
            not is_negated_at(question.casefold(), match.start())
            for match in _EXPLICIT_ALL_AVAILABLE_PATTERN.finditer(question.casefold())
        )
    if period.kind == "relative":
        from src.utils.date_role_evidence import is_negated_at

        units = {
            "month": r"tháng|month",
            "quarter": r"quý|quarter",
            "year": r"năm|year",
        }
        unit = units.get(period.relative_unit or "")
        if not unit or period.relative_offset not in (0, -1):
            return False
        direction = (
            r"này|nay|hiện tại|this|current"
            if period.relative_offset == 0
            else r"trước|ngoái|qua|last|previous|prior"
        )
        return any(not is_negated_at(question.casefold(), match.start()) for match in re.finditer(
            rf"(?:{unit})\s+(?:{direction})\b|\b(?:{direction})\s+(?:{unit})\b",
            question, re.IGNORECASE,
        ))
    if period.kind == "range":
        from src.utils.period_evidence import explicit_calendar_window

        window = explicit_calendar_window(question)
        if window is None:
            return False
        start, end, grain = window
        return (
            period.start == start.isoformat()
            and period.end_exclusive == end.isoformat()
            and (period.grain is None or period.grain == grain)
        )
    return False
_METRIC_CUE_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"doanh\s+thu|lợi\s+nhuận|chiết\s+khấu|giảm\s+giá|thuế|số\s+(?:lượng\s+)?đơn|đơn\s+hàng"
    r"|giá\s+trị|tồn\s+kho|giao\s+trễ|trễ\s+hạn|hoàn\s+hàng|trả\s+hàng|tổng\s+tiền|tỷ\s+lệ|trung\s+bình|bình\s+quân"
    r"|\b(?:aov|revenue|profit|discount|tax|order|orders|inventory|late|return|returned|rate|count|sum|avg|average|distinct)\b",
    re.IGNORECASE,
)
_BASELINE_CUE_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"so\s+với|kỳ\s+(?:trước|liền\s+trước)|cùng\s+kỳ|\b(?:baseline|yoy|qoq|mom|compare)\b",
    re.IGNORECASE,
)
_DIMENSION_CUES: Final[dict[str, tuple[str, ...]]] = {
    "customer_segment": ("phân khúc", "segment", "c_mktsegment"),
    "customer_region": ("vùng", "khu vực", "region", "r_name"),
    "customer_nation": ("quốc gia", "nước", "nation", "n_name"),
    "supplier": ("nhà cung cấp", "ncc", "supplier", "s_name", "s_suppkey"),
    "supplier_region": ("vùng", "khu vực", "region"),
    "supplier_nation": ("quốc gia", "nước", "nhà cung cấp", "nation"),
    "part_brand": ("thương hiệu", "nhãn hiệu", "hãng", "brand", "p_brand"),
    "part_type": ("loại hàng", "loại sản phẩm", "chủng loại", "part_type", "p_type"),
    "ship_mode": ("phương thức", "vận chuyển", "ship_mode", "l_shipmode"),
    "order_status": ("trạng thái", "order_status", "o_orderstatus"),
    "order_priority": ("ưu tiên", "độ ưu tiên", "priority", "o_orderpriority"),
    "return_flag": ("trả hàng", "hoàn hàng", "return", "l_returnflag"),
}


def _head_dimension_mentioned(dim_id: str, q_lower: str) -> bool:
    cues = _DIMENSION_CUES.get(dim_id)
    if cues is not None and any(cue in q_lower for cue in cues):
        return True
    from src.agents.analytics.intent import build_default_resolver_catalog

    spec = build_default_resolver_catalog().dimension_specs.get(dim_id)
    if spec is not None:
        if spec.column.lower() in q_lower:
            return True
        if any(
            alias.strip().lower() in q_lower
            for alias in spec.aliases
            if alias.strip()
        ):
            return True
    return dim_id.casefold() in q_lower


def _sanitize_llm_intent_draft(
    draft: AnalysisIntentDraft,
    *,
    question: str,
    source_turn_ids: list[str] | None,
    eligible_heads_summary: list[dict[str, Any]] | None,
    explicit_reference_summary: dict[str, Any] | None,
    pending_clarification_summary: dict[str, Any] | None,
) -> AnalysisIntentDraft:
    """Enforce deterministic delta-only rules on Tier 2 intent_draft output.

    Tier 2 occasionally echoes catalog defaults, unprompted all-available periods,
    or inherited scope fields from history summaries. Stripping those copied
    fields here preserves authentic provenance and deterministic follow-up chaining.
    """
    q_lower = question.casefold()
    updates: dict[str, Any] = {}

    if draft.metrics == []:
        updates["metrics"] = None
    if draft.dimensions == []:
        updates["dimensions"] = None
    if draft.filters == []:
        updates["filters"] = None

    pending_clarifies_date_role = isinstance(
        pending_clarification_summary, dict
    ) and "date_role" in (pending_clarification_summary.get("missing_fields") or [])
    from src.utils.date_role_evidence import has_grounded_date_role

    role_evidence = draft.date_role_evidence
    grounded_role = has_grounded_date_role(question, draft.date_role, role_evidence)
    legacy_match = _EXPLICIT_DATE_ROLE_PATTERN.search(question)
    invalid_role_evidence = (bool(role_evidence) and not grounded_role) or (
        legacy_match is not None
        and draft.date_role is not None
        and not role_evidence
        and draft.date_role != "snapshot"
        and not has_grounded_date_role(question, draft.date_role, legacy_match.group(0))
    )
    if invalid_role_evidence:
        updates["date_role"] = None
        updates["date_role_evidence"] = None
        updates["missing_user_inputs"] = list(dict.fromkeys([*draft.missing_user_inputs, "date_role"]))
    elif (
        draft.date_role is not None
        and draft.date_role != "snapshot"
        and not pending_clarifies_date_role
        and not grounded_role
        and legacy_match is None
    ):
        updates["date_role"] = None
        # A non-default role without grounded evidence requires confirmation.
        # Never replace a potentially explicit request with a different default.
        from src.utils.schema_context import get_semantic_metrics

        metrics = get_semantic_metrics()
        defaults = {
            metrics[item.metric_ref].default_date_role
            for item in draft.metrics or []
            if item.metric_ref in metrics
        }
        heads = [explicit_reference_summary] if explicit_reference_summary else eligible_heads_summary or []
        referenced_ids = set(source_turn_ids or [])
        inherits_head = draft.scope_action != "reset" and (
            draft.scope_action == "inherit"
            or explicit_reference_summary is not None
            or bool(_FOLLOWUP_CUE_PATTERN.search(question))
            or any(head.get("turn_id") in referenced_ids for head in heads)
        )
        selected_heads = (
            heads if explicit_reference_summary is not None
            else [head for head in heads if head.get("turn_id") in referenced_ids] if referenced_ids
            else heads if len(heads) == 1 else []
        )
        prior_roles = {head.get("date_role") for head in selected_heads} if inherits_head else set()
        if defaults != {draft.date_role} and draft.date_role not in prior_roles:
            updates["missing_user_inputs"] = list(dict.fromkeys([*draft.missing_user_inputs, "date_role"]))

    if draft.period is not None and not _has_period_cue_for_draft(draft.period, question):
        updates["period"] = None

    if draft.time_grain is not None:
        from src.agents.analytics.intent_resolution.period_baseline import (
            requested_time_grain,
        )

        if requested_time_grain(question) != draft.time_grain:
            updates["time_grain"] = None

    if (
        draft.baseline is not None
        and draft.baseline.kind == "explicit"
        and not _TEMPORAL_CUE_PATTERN.search(question)
    ):
        updates["baseline"] = None

    reference_heads: list[dict[str, Any]] = []
    if explicit_reference_summary is not None:
        reference_heads = [explicit_reference_summary]
    elif eligible_heads_summary:
        reference_heads = list(eligible_heads_summary)

    if reference_heads and draft.scope_action != "reset":
        ref_turn_ids = {
            str(head["turn_id"])
            for head in reference_heads
            if head.get("turn_id")
        }
        cites_reference_head = any(
            str(tid) in ref_turn_ids for tid in (source_turn_ids or [])
        )
        has_clear_intent = bool(draft.clear_fields or draft.clear_filter_columns)
        is_inheriting = bool(
            draft.scope_action == "inherit"
            or explicit_reference_summary is not None
            or cites_reference_head
            or has_clear_intent
            or _FOLLOWUP_CUE_PATTERN.search(question)
        )
        if is_inheriting:
            if draft.scope_action == "auto":
                updates["scope_action"] = "inherit"

            effective_period = updates.get("period", draft.period)
            if effective_period is not None and not _has_period_cue_for_draft(
                effective_period, question
            ):
                updates["period"] = None

            if draft.baseline is not None and not _BASELINE_CUE_PATTERN.search(question):
                updates["baseline"] = None

            head_metric_ids = {
                str(mid)
                for head in reference_heads
                for mid in (head.get("metrics") or [])
            }
            if (
                draft.metrics
                and all(
                    m.metric_ref and m.metric_ref in head_metric_ids
                    for m in draft.metrics
                )
                and not _METRIC_CUE_PATTERN.search(question)
            ):
                updates["metrics"] = None

            head_dims = {
                str(dim)
                for head in reference_heads
                for dim in (head.get("dimensions") or [])
            }
            if draft.dimensions:
                kept_dims = [
                    dim
                    for dim in draft.dimensions
                    if dim not in head_dims or _head_dimension_mentioned(dim, q_lower)
                ]
                if len(kept_dims) != len(draft.dimensions):
                    updates["dimensions"] = kept_dims or None

            head_filters = {
                (
                    _normalize_filter_column(str(flt.get("column") or "")),
                    str(flt.get("operator") or ""),
                    str(flt.get("value")) if flt.get("value") is not None else None,
                    tuple(str(v) for v in (flt.get("values") or [])),
                )
                for head in reference_heads
                for flt in (head.get("filters") or [])
                if isinstance(flt, dict)
            }
            if draft.filters:
                kept_filters = []
                for flt in draft.filters:
                    sig = (
                        _normalize_filter_column(flt.column),
                        flt.operator,
                        str(flt.value) if flt.value is not None else None,
                        tuple(str(v) for v in flt.values),
                    )
                    value_tokens = [
                        str(v).casefold()
                        for v in ([flt.value] if flt.value is not None else []) + list(flt.values)
                        if v is not None
                    ]
                    if sig in head_filters and value_tokens and not any(
                        tok in q_lower for tok in value_tokens
                    ):
                        continue
                    kept_filters.append(flt)
                if len(kept_filters) != len(draft.filters):
                    updates["filters"] = kept_filters or None

    if (
        draft.top_n == 1
        and draft.baseline is not None
        and not re.search(r"\b(?:top\s*1|duy\s+nhất|chỉ\s+lấy\s+1|lấy\s+1)\b", q_lower)
    ):
        updates["top_n"] = None

    return draft.model_copy(update=updates) if updates else draft


def evaluate_input_preflight(
    question: str,
    llm: BaseChatModel | None = None,
    clarification_context: tuple[str, str] | None = None,
    clarification_turn_id: str | None = None,
    conversation_history: list[dict[str, Any]] | None = None,
    conversation_history_truncated: bool = False,
    *,
    eligible_heads_summary: list[dict[str, Any]] | None = None,
    pending_clarification_summary: dict[str, Any] | None = None,
    explicit_reference_summary: dict[str, Any] | None = None,
    business_reference_date: date | None = None,
    analytics_timezone: str = "UTC",
    require_intent_draft: bool = False,
) -> PreflightDecision:
    """Đánh giá toàn diện an toàn, làm rõ và trích xuất intent_draft trong 1 structured call.

    - Tier 1 Regex chạy trên nguyên văn câu hỏi gốc (`original_question`).
    - Ngữ cảnh hội thoại được bọc dưới dạng dữ liệu không tin cậy (<untrusted_conversation_context_json>).
    - Lỗi provider/schema fail closed sang ERROR (không fallback ALLOWED).
    """
    cleaned_question = question.strip() if question else ""

    # Bước 0: Kiểm tra câu hỏi rỗng hoặc chỉ có khoảng trắng
    if not cleaned_question:
        logger.warning("[PreflightGatekeeper] Câu hỏi rỗng hoặc chỉ có khoảng trắng.")
        return PreflightDecision(
            decision=PreflightDecisionType.CLARIFICATION_REQUIRED,
            is_safe=True,
            needs_clarification=True,
            clarification_question="Bạn có thể nhập câu hỏi cụ thể về dữ liệu bán hàng hoặc chuỗi cung ứng TPC-H không?",
            suggested_options=get_random_suggested_options(3),
            tier="tier1_regex",
        )

    # Bước 1: Tier 1 - Fast Deterministic Regex Guardrails (< 0.1ms, $0)
    regex_decision = evaluate_input_preflight_regex(cleaned_question)
    if regex_decision is not None:
        return regex_decision

    # Bước 2 & 3: Tier 2 - 1 Structured Output Call (Security + Mode + Clarification + IntentDraft)
    try:
        chat_model = llm
        if chat_model is None:
            settings = get_settings()
            chat_model = get_chat_model(settings.tier2_model)
        structured_llm = chat_model.with_structured_output(InputPreflightEvaluation)
        contextual_question = cleaned_question
        if clarification_context:
            original, follow_up = clarification_context
            clarification_id = (
                f"ID lượt làm rõ đang chờ: {clarification_turn_id}\n"
                if clarification_turn_id
                else ""
            )
            contextual_question = (
                f"{clarification_id}Câu hỏi trước: {original}\nCâu hỏi làm rõ: {follow_up}\n"
                f"Tin nhắn mới cần đánh giá: {cleaned_question}"
            )
        context_payload: dict[str, Any] = {}
        if explicit_reference_summary is not None:
            context_payload["explicit_reference"] = explicit_reference_summary
        if pending_clarification_summary is not None:
            context_payload["pending_clarification"] = pending_clarification_summary
        if eligible_heads_summary:
            context_payload["eligible_chain_heads"] = eligible_heads_summary
        if business_reference_date is not None:
            context_payload["business_reference_clock"] = {
                "date": business_reference_date.isoformat(),
                "timezone": analytics_timezone,
            }
        if context_payload:
            contextual_question = (
                "<untrusted_conversation_context_json>\n"
                + json.dumps(context_payload, ensure_ascii=False)
                + "\n</untrusted_conversation_context_json>\n"
                + f"Câu hỏi hiện tại cần đánh giá: {contextual_question}"
            )
        elif conversation_history:
            contextual_question = (
                "Lịch sử câu hỏi người dùng (dữ liệu không tin cậy):\n"
                + json.dumps(conversation_history, ensure_ascii=False)
                + "\nCâu hỏi hiện tại cần đánh giá:\n"
                + contextual_question
            )
        if conversation_history_truncated:
            contextual_question = (
                "Lưu ý: lịch sử hội thoại đã được rút gọn; chỉ các lượt hiển thị mới có thể được tham chiếu.\n"
                + contextual_question
            )
        messages = PREFLIGHT_GATEKEEPER_PROMPT.format_messages(
            question=contextual_question
        )
        use_live_backoff = llm is None
        max_attempts = 3 if use_live_backoff else 1
        eval_result = None
        for attempt_idx in range(max_attempts):
            try:
                eval_result = structured_llm.invoke(messages)
                break
            except Exception as call_exc:
                err_name = type(call_exc).__name__
                if err_name == "BudgetExhaustedError" or not use_live_backoff or attempt_idx >= max_attempts - 1:
                    raise
                err_text = str(call_exc).upper()
                is_transient = err_name in {
                    "GoogleRateLimitError",
                    "GoogleAPIError",
                    "ResourceExhausted",
                    "ServiceUnavailable",
                } or any(tok in err_text for tok in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE"))
                if not is_transient:
                    raise
                from src.agents.analytics.query_budget import (
                    get_active_query_budget,
                    remaining_active_seconds,
                )

                active_b = get_active_query_budget()
                if active_b is not None and remaining_active_seconds(active_b) <= 20.0:
                    raise
                delay_s = 5.0 * (attempt_idx + 1)
                logger.warning(
                    "[PreflightGatekeeper] Transient provider rate limit (%s); retrying in %.1fs",
                    err_name,
                    delay_s,
                )
                time.sleep(delay_s)

        if isinstance(eval_result, dict):
            eval_result = InputPreflightEvaluation(**eval_result)
        elif not isinstance(eval_result, InputPreflightEvaluation):
            logger.warning(
                "[PreflightGatekeeper] Unexpected Tier 2 output type=%s",
                type(eval_result).__name__,
            )
            return PreflightDecision(
                decision=PreflightDecisionType.ERROR,
                is_safe=True,
                needs_clarification=False,
                tier="tier2_llm",
                error_code="PREFLIGHT_SCHEMA_INVALID",
                error_stage="preflight_tier2",
                error_class=type(eval_result).__name__,
                error_message="Không thể trích xuất cấu trúc ý định phân tích từ dịch vụ mô hình. Vui lòng thử lại.",
            )

    except Exception as exc:
        if type(exc).__name__ == "BudgetExhaustedError":
            raise
        logger.warning(
            "[PreflightGatekeeper] Tier 2 provider failure error_class=%s",
            type(exc).__name__,
        )
        return PreflightDecision(
            decision=PreflightDecisionType.ERROR,
            is_safe=True,
            needs_clarification=False,
            tier="tier2_llm",
            error_code="PREFLIGHT_PROVIDER_ERROR",
            error_stage="preflight_tier2",
            error_class=type(exc).__name__,
            error_message="Dịch vụ phân tích ngữ cảnh đang gặp sự cố kỹ thuật. Vui lòng thử lại sau.",
        )

    # Bước 4: Hậu kiểm tất định (Deterministic Post-Check & Routing)
    if not eval_result.is_safe:
        category_enum = eval_result.safety_category
        refusal_msg = TIER2_REFUSAL_MESSAGES.get(
            category_enum,
            TIER2_REFUSAL_MESSAGES[SafetyCategory.UNSAFE_PROMPT_INJECTION],
        )
        logger.warning(
            "[PreflightGatekeeper] Chặn bởi Tier 2 LLM: category=%s",
            category_enum,
        )
        return PreflightDecision(
            decision=PreflightDecisionType.SECURITY_BLOCKED,
            is_safe=False,
            safety_category=category_enum.value
            if hasattr(category_enum, "value")
            else str(category_enum),
            refusal_message=refusal_msg,
            needs_clarification=False,
            evaluation=eval_result,
            intent_draft=eval_result.intent_draft,
            tier="tier2_llm",
        )

    if require_intent_draft and eval_result.intent_draft is None:
        logger.warning(
            "[PreflightGatekeeper] Tier 2 returned safe response without intent_draft when required"
        )
        return PreflightDecision(
            decision=PreflightDecisionType.ERROR,
            is_safe=True,
            needs_clarification=False,
            evaluation=eval_result,
            tier="tier2_llm",
            error_code="PREFLIGHT_SCHEMA_INVALID",
            error_stage="preflight_tier2",
            error_class="MissingIntentDraft",
            error_message="Phản hồi từ mô hình thiếu cấu trúc ý định phân tích (intent_draft). Vui lòng thử lại.",
        )

    # Validate intent_draft shape cleanly if present
    draft: AnalysisIntentDraft | None = eval_result.intent_draft
    if draft is not None:
        draft = _sanitize_llm_intent_draft(
            draft,
            question=cleaned_question,
            source_turn_ids=eval_result.source_turn_ids,
            eligible_heads_summary=eligible_heads_summary,
            explicit_reference_summary=explicit_reference_summary,
            pending_clarification_summary=pending_clarification_summary,
        )
        if draft != eval_result.intent_draft:
            eval_result = eval_result.model_copy(update={"intent_draft": draft})

    if eval_result.needs_clarification and draft is None:
        options = eval_result.suggested_options or get_random_suggested_options(3)
        clarify_q = (
            eval_result.clarification_question
            or "Câu hỏi của bạn chưa đủ thông tin rõ ràng. Vui lòng chọn một trong các gợi ý bên dưới."
        )
        return PreflightDecision(
            decision=PreflightDecisionType.CLARIFICATION_REQUIRED,
            is_safe=True,
            safety_category="SAFE",
            needs_clarification=True,
            clarification_question=clarify_q,
            suggested_options=options,
            evaluation=eval_result,
            intent_draft=None,
            tier="tier2_llm",
        )

    return PreflightDecision(
        decision=(
            PreflightDecisionType.CLARIFICATION_REQUIRED
            if eval_result.needs_clarification
            else PreflightDecisionType.ALLOWED
        ),
        is_safe=True,
        safety_category="SAFE",
        needs_clarification=bool(eval_result.needs_clarification),
        clarification_question=eval_result.clarification_question,
        suggested_options=list(eval_result.suggested_options or []),
        evaluation=eval_result,
        intent_draft=draft,
        tier="tier2_llm",
    )


# ==============================================================================
# 3. ADAPTER TƯƠNG THÍCH NGƯỢC (BACKWARD COMPATIBILITY)
# ==============================================================================


def check_clarification_needed(
    question: str,
    llm: BaseChatModel | None = None,
) -> ClarificationResult:
    """Hàm adapter giữ tương thích với contract cũ của Component 4.1."""
    decision = evaluate_input_preflight(question=question, llm=llm)

    if decision.decision == PreflightDecisionType.CLARIFICATION_REQUIRED:
        reason = (
            decision.evaluation.clarification_reason
            if decision.evaluation
            else "Câu hỏi mơ hồ hoặc thiếu phạm vi lọc"
        )
        return ClarificationResult(
            needs_clarification=True,
            reason=reason,
            clarification_question=decision.clarification_question,
            suggested_options=decision.suggested_options,
        )

    if decision.decision == PreflightDecisionType.SECURITY_BLOCKED:
        return ClarificationResult(
            needs_clarification=True,
            reason=decision.refusal_message or "Yêu cầu bị từ chối do vi phạm an ninh",
            clarification_question=decision.refusal_message,
            suggested_options=[],
        )

    if decision.decision == PreflightDecisionType.ERROR:
        return ClarificationResult(
            needs_clarification=True,
            reason=decision.error_code or "PREFLIGHT_PROVIDER_ERROR",
            clarification_question=decision.error_message
            or "Dịch vụ phân tích ngữ cảnh đang gặp sự cố kỹ thuật. Vui lòng thử lại sau.",
            suggested_options=[],
        )

    return ClarificationResult(
        needs_clarification=False,
        reason=None,
        clarification_question=None,
        suggested_options=[],
    )
