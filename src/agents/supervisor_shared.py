"""Pure message, preflight-hint and response preparation helpers for Supervisor."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from src.models.rbac import UserContext


def extract_message_text(content: Any) -> str:
    """Trích xuất chuỗi văn bản sạch từ message content (hỗ trợ cả str, list[dict] của Gemini)."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        text_parts: list[str] = []
        for part in content:
            if isinstance(part, str):
                text_parts.append(part)
            elif isinstance(part, dict) and "text" in part:
                text_parts.append(str(part["text"]))
        return "\n".join(text_parts).strip()
    return str(content) if content is not None else ""


def format_failed_query_fallback_response(
    question: str,
    last_error_message: str | None = None,
) -> str:
    """Tạo thông báo phản hồi chuẩn mực (Deterministic Fallback) khi truy vấn SQL thất bại."""
    err_detail = (
        f"\n- **Chi tiết kỹ thuật**: {last_error_message}" if last_error_message else ""
    )
    return (
        f'Rất tiếc, hệ thống không thể thực thi thành công câu truy vấn dữ liệu cho câu hỏi: *"{question}"*.\n\n'
        f"### ⚠️ Thông báo an toàn dữ liệu\n"
        f"Câu lệnh SQL đã không vượt qua được hàng rào kiểm duyệt hoặc gặp lỗi thực thi trong cơ sở dữ liệu. "
        f"Để đảm bảo tính chính xác tuyệt đối và tránh giả lập số liệu không có thực (Zero Hallucination), "
        f"hệ thống đã dừng quá trình phân tích.{err_detail}\n\n"
        f"### 💡 Gợi ý:\n"
        f"- Bạn vui lòng kiểm tra lại câu hỏi hoặc cung cấp thêm tiêu chí cụ thể hơn (ví dụ: khoảng thời gian, nhóm trạng thái, mã định danh).\n"
        f"- Nếu cần xem thông tin tổng quan, bạn có thể thử các mẫu câu hỏi đơn giản hơn."
    )


def verify_pipeline_execution_integrity(
    messages: list[Any],
) -> tuple[bool, str | None]:
    """Kiểm tra xem control-pipeline có được gọi và có lượt gọi nào thành công không.

    Returns:
        tuple[is_compromised, last_error]:
        - is_compromised = True nếu control-pipeline được gọi nhưng TẤT CẢ các lần gọi đều THẤT BẠI.
        - last_error = Nội dung lỗi kỹ thuật cuối cùng ghi nhận được.
    """
    control_calls = 0
    control_successes = 0
    last_error: str | None = None

    for msg in messages:
        content = str(getattr(msg, "content", ""))
        if "Truy vấn SQL thực thi THÀNH CÔNG" in content:
            control_calls += 1
            control_successes += 1
        elif "Truy vấn SQL THẤT BẠI" in content:
            control_calls += 1
            lines = content.strip().split("\n")
            last_error = lines[0] if lines else content

    is_compromised = control_calls > 0 and control_successes == 0
    return is_compromised, last_error


def check_hitl_pending(
    messages: list[Any],
    *,
    text_extractor: Callable[[Any], str] = extract_message_text,
) -> tuple[bool, str | None, str | None, int | None]:
    """Kiểm tra xem trong chuỗi tin nhắn có sự kiện BLOCKED_HITL từ control-pipeline hay không.

    Returns:
        tuple[is_hitl, hitl_reason, sql, estimated_cost_bytes]:
        - is_hitl: True nếu phát hiện yêu cầu duyệt HITL
        - hitl_reason: Lý do rủi ro cần duyệt
        - sql: Câu lệnh SQL đề xuất
        - estimated_cost_bytes: Dung lượng quét ước tính
    """
    for msg in reversed(messages):
        content = text_extractor(getattr(msg, "content", msg))
        if (
            "BLOCKED_HITL" in content
            or "HITL Required" in content
            or "TẠM DỪNG CHỜ PHÊ DUYỆT" in content
        ):
            sql_m = re.search(
                r"-\s*Câu lệnh:\s*(SELECT[\s\S]+?)(?:\n-|\Z)", content, re.IGNORECASE
            )
            sql = sql_m.group(1).strip() if sql_m else None

            bytes_m = re.search(r"Dung lượng quét ước tính:\s*(\d+)", content)
            est_bytes = int(bytes_m.group(1)) if bytes_m else None

            reason_m = re.search(r"-\s*Lý do rủi ro:\s*(.+?)(?:\n-|\Z)", content)
            reason = (
                reason_m.group(1).strip()
                if reason_m
                else "Truy vấn có mức độ rủi ro cao hoặc chi phí lớn, cần người quản trị phê duyệt."
            )

            return True, reason, sql, est_bytes

    return False, None, None, None


def _build_preflight_context_hints(
    scope_state: Any,
    requested_reference_turn_id: str | None,
    clarification_context: tuple[str, str] | None,
    clarification_turn_id: str | None,
    *,
    user_context: UserContext,
    source_identity: Any,
    conversation_history: list[dict[str, Any]] | None = None,
) -> tuple[
    list[dict[str, Any]] | None,
    dict[str, Any] | None,
    dict[str, Any] | None,
    list[dict[str, Any]] | None,
    tuple[str, str] | None,
    str | None,
]:
    from src.api.analysis_context import (
        is_candidate_allowed_for_preflight,
        is_pending_draft_allowed_for_preflight,
        normalize_requested_reference,
    )

    heads_summary: list[dict[str, Any]] | None = None
    pending_summary: dict[str, Any] | None = None
    explicit_summary: dict[str, Any] | None = None
    filtered_clarification = clarification_context
    filtered_clarify_tid = clarification_turn_id
    denied_turn_ids: set[str] = set()

    if scope_state is not None:
        all_reusable = getattr(scope_state, "all_reusable_turns", {}) or {}
        allowed_cache: dict[str, bool] = {}

        def _cand_allowed(cand: Any) -> bool:
            tid_norm = str(cand.turn_id).strip().lower()
            if tid_norm not in allowed_cache:
                allowed_cache[tid_norm] = is_candidate_allowed_for_preflight(
                    cand.analysis_context,
                    user_context=user_context,
                    source_identity=source_identity,
                )
            return allowed_cache[tid_norm]

        for legacy_tid in (
            getattr(scope_state, "legacy_unverified_turn_ids", set()) or ()
        ):
            denied_turn_ids.add(str(legacy_tid).strip().lower())
        for tid_key, cand in all_reusable.items():
            if not _cand_allowed(cand):
                denied_turn_ids.add(str(tid_key).strip().lower())

        allowed_heads = [
            h.summary_for_llm
            for h in (getattr(scope_state, "eligible_heads", None) or [])
            if _cand_allowed(h)
        ]
        if allowed_heads:
            heads_summary = allowed_heads

        norm_req = normalize_requested_reference(requested_reference_turn_id)
        if norm_req and norm_req in all_reusable:
            explicit_cand = all_reusable[norm_req]
            if _cand_allowed(explicit_cand):
                explicit_summary = explicit_cand.summary_for_llm

        pending = getattr(scope_state, "pending_clarification", None)
        if pending is not None:
            if is_pending_draft_allowed_for_preflight(
                pending,
                all_reusable_turns=all_reusable,
                user_context=user_context,
                source_identity=source_identity,
            ):
                pending_summary = {
                    "turn_id": pending.turn_id,
                    "original_question": pending.original_question[:300],
                    "clarification_question": pending.clarification_question[:300],
                    "missing_fields": list(pending.missing_fields),
                    "draft": pending.draft.model_dump(mode="json")
                    if pending.draft
                    else None,
                }
            else:
                denied_turn_ids.add(str(pending.turn_id).strip().lower())
                filtered_clarification = None
                filtered_clarify_tid = None

    if (
        filtered_clarify_tid
        and str(filtered_clarify_tid).strip().lower() in denied_turn_ids
    ):
        filtered_clarification = None
        filtered_clarify_tid = None

    if pending_summary is None and filtered_clarification:
        orig, follow = filtered_clarification
        pending_summary = {
            "turn_id": filtered_clarify_tid,
            "original_question": str(orig)[:300],
            "clarification_question": str(follow)[:300],
            "missing_fields": [],
            "draft": None,
        }

    filtered_history = conversation_history
    if conversation_history and denied_turn_ids:
        filtered_history = [
            item
            for item in conversation_history
            if str(item.get("turn_id") or "").strip().lower() not in denied_turn_ids
        ]
    return (
        heads_summary,
        pending_summary,
        explicit_summary,
        filtered_history,
        filtered_clarification,
        filtered_clarify_tid,
    )


def _build_supervisor_message_content(
    resolved_question: str,
    ctx_dict: dict[str, Any] | None,
    req_dicts: list[dict[str, Any]] | None,
    interaction_kind: str,
    *,
    original_question: str | None = None,
) -> str:
    """Attach canonical bound scope for inherited or clarification-merged turns."""
    if (
        interaction_kind != "data_analysis"
        or not ctx_dict
        or not ctx_dict.get("metrics")
    ):
        return resolved_question
    is_contextual_followup = bool(ctx_dict.get("reference_turn_id")) or (
        original_question is not None and resolved_question != original_question
    )
    if not is_contextual_followup:
        return resolved_question
    from src.agents.analytics.intent import format_canonical_scope_prompt_block

    scope_block = format_canonical_scope_prompt_block(ctx_dict, req_dicts or [])
    if not scope_block:
        return resolved_question
    return (
        f"{resolved_question}\n\n"
        f"{scope_block}\n\n"
        "(Hệ thống đã xác nhận phạm vi phân tích hợp lệ ở trên; hãy thực thi truy vấn SQL tương ứng.)"
    )
