"""Quản lý bối cảnh phiên làm việc và chia sẻ dữ liệu phân tích giữa Deep Agent Supervisor và Subagents.

Sử dụng ContextVar chuẩn Python để bảo toàn session_id qua các coroutine asyncio,
đồng thời lưu trữ tạm thời ResponsePackage và Artifacts của subagent để Supervisor
có thể hợp nhất đầy đủ vào kết quả trả về cuối cùng.
"""

from __future__ import annotations

import contextvars
import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from src.models.rbac import UserContext

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class TurnScopeBinding:
    """Immutable per-turn scope binding carried across Supervisor/Subagent coroutines."""

    user_id: str | None
    session_id: str
    turn_id: str | None
    original_question: str
    analysis_context: dict[str, Any] | None = None
    requirements: list[dict[str, Any]] = field(default_factory=list)
    business_reference_date: str | None = None
    analytics_timezone: str = "UTC"
    requested_reference_turn_id: str | None = None
    resolved_reference_turn_id: str | None = None


_current_turn_scope: contextvars.ContextVar[TurnScopeBinding | None] = (
    contextvars.ContextVar("current_turn_scope", default=None)
)


def bind_turn_scope(binding: TurnScopeBinding) -> contextvars.Token[TurnScopeBinding | None]:
    """Bind immutable G2 turn scope to the current async/sync execution context."""
    return _current_turn_scope.set(binding)


def reset_turn_scope(token: contextvars.Token[TurnScopeBinding | None]) -> None:
    """Reset G2 turn scope binding inside a `finally` block."""
    _current_turn_scope.reset(token)


def get_bound_turn_scope(
    *,
    session_id: str | None = None,
    turn_id: str | None = None,
    user_id: str | None = None,
) -> TurnScopeBinding | None:
    """Return active turn binding only when session/turn/user match (prevents cross-session leakage)."""
    binding = _current_turn_scope.get()
    if binding is None:
        return None
    if session_id is not None and binding.session_id != session_id:
        return None
    if turn_id is not None and binding.turn_id is not None and binding.turn_id != turn_id:
        return None
    if user_id is not None and binding.user_id is not None and binding.user_id != user_id:
        return None
    return binding

# ContextVar lưu session_id của request hiện tại
_current_session_id: contextvars.ContextVar[str] = contextvars.ContextVar(
    "current_session_id", default=""
)
current_chat_user: contextvars.ContextVar[UserContext | None] = contextvars.ContextVar(
    "current_chat_user", default=None
)
current_resolved_question: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "current_resolved_question", default=None
)
current_original_question: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "current_original_question", default=None
)
current_resolution: contextvars.ContextVar[dict[str, Any] | None] = (
    contextvars.ContextVar("current_resolution", default=None)
)
current_analysis_mode: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "current_analysis_mode", default=None
)

# In-memory store lưu trữ kết quả phân tích theo (session_id, execution_id) (thread-safe)
_lock = threading.Lock()
_execution_store: dict[tuple[str, str], dict[str, Any]] = {}
_execution_timestamps: dict[tuple[str, str], float] = {}
_active_execution_by_session: dict[str, str] = {}
_closed_or_superseded_executions: dict[tuple[str, str], str] = {}
_closed_timestamps: dict[tuple[str, str], float] = {}
_late_checkpoint_discards: dict[tuple[str, str], int] = {}
_legacy_session_store: dict[str, dict[str, Any]] = {}
_store_timestamps: dict[str, float] = {}
TTL_SECONDS = 3600  # 1 giờ


def _record_late_budget_discard(query_budget: Any) -> None:
    if query_budget is None:
        return
    try:
        from src.agents.analytics.query_budget import record_late_result_discarded

        record_late_result_discarded(query_budget)
    except Exception:
        logger.debug("Failed to record late budget discard", exc_info=True)


def activate_session_execution(session_id: str, execution_id: str | None) -> None:
    """Register the current active execution owner for a session without deleting prior execution evidence."""
    if not session_id or not execution_id:
        return
    key = (session_id, execution_id)
    now = time.time()
    with _lock:
        if key in _closed_or_superseded_executions:
            return
        prev = _active_execution_by_session.get(session_id)
        if prev is not None and prev != execution_id:
            _closed_or_superseded_executions.setdefault(
                (session_id, prev), "execution_superseded"
            )
            _closed_timestamps.setdefault((session_id, prev), now)
        _active_execution_by_session[session_id] = execution_id
        _legacy_session_store.pop(session_id, None)
        _store_timestamps.pop(session_id, None)
        _evict_expired()


def mark_execution_detached(
    session_id: str | None,
    execution_id: str | None,
    *,
    reason: str = "execution_detached",
) -> None:
    """Block future checkpoint writes from a closed/timed-out execution while preserving its existing evidence."""
    if not session_id or not execution_id:
        return
    key = (session_id, execution_id)
    now = time.time()
    with _lock:
        _closed_or_superseded_executions[key] = reason
        _closed_timestamps[key] = now
        _evict_expired()


def get_late_checkpoint_discard_count(
    session_id: str,
    execution_id: str | None = None,
) -> int:
    """Return number of stale/late checkpoint writes rejected for a session or execution."""
    if not session_id:
        return 0
    with _lock:
        if execution_id is not None:
            return _late_checkpoint_discards.get((session_id, execution_id), 0)
        return sum(
            cnt
            for (sid, _eid), cnt in _late_checkpoint_discards.items()
            if sid == session_id
        )


def set_current_session_id(session_id: str) -> contextvars.Token[str]:
    """Thiết lập session_id cho ngữ cảnh async hiện tại."""
    return _current_session_id.set(session_id)


def reset_current_session_id(token: contextvars.Token[str]) -> None:
    """Khôi phục session_id về trạng thái trước đó."""
    _current_session_id.reset(token)


def get_current_session_id() -> str:
    """Lấy session_id của ngữ cảnh hiện tại."""
    return _current_session_id.get()


def save_session_analytics(session_id: str, data: dict[str, Any]) -> None:
    """Lưu trữ kết quả phân tích (ResponsePackage, Artifacts, SQL,...) của subagent theo session/execution."""
    if not session_id:
        return
    eid = data.get("execution_id")
    if eid is None:
        try:
            from src.agents.analytics.query_budget import get_active_query_budget

            active = get_active_query_budget(session_id=session_id)
            if active is not None and not getattr(active, "is_terminal", False):
                eid = active.execution_id
        except Exception:  # noqa: BLE001
            eid = None
    now = time.time()
    with _lock:
        if eid:
            key = (session_id, str(eid))
            if key in _closed_or_superseded_executions:
                _late_checkpoint_discards[key] = _late_checkpoint_discards.get(key, 0) + 1
                return
            current_owner = _active_execution_by_session.get(session_id)
            if current_owner is not None and current_owner != str(eid):
                _closed_or_superseded_executions.setdefault(
                    (session_id, current_owner), "execution_superseded"
                )
                _closed_timestamps.setdefault((session_id, current_owner), now)
            _active_execution_by_session[session_id] = str(eid)
            stored = dict(data)
            stored.setdefault("execution_id", str(eid))
            _execution_store[key] = stored
            _execution_timestamps[key] = now
        else:
            current_owner = _active_execution_by_session.get(session_id)
            if (
                current_owner is not None
                and (session_id, current_owner) in _closed_or_superseded_executions
            ):
                _active_execution_by_session.pop(session_id, None)
            _legacy_session_store[session_id] = data
            _store_timestamps[session_id] = now
        _evict_expired()


def get_session_analytics(
    session_id: str,
    *,
    execution_id: str | None = None,
) -> dict[str, Any] | None:
    """Lấy kết quả phân tích đã lưu theo session_id và execution_id (chống rò rỉ giữa các lượt)."""
    if not session_id:
        return None
    with _lock:
        if execution_id is not None:
            scoped = _execution_store.get((session_id, execution_id))
            if scoped is not None:
                return scoped
            legacy = _legacy_session_store.get(session_id)
            if legacy is not None and legacy.get("execution_id") in (None, execution_id):
                return legacy
            return None
        active_eid = _active_execution_by_session.get(session_id)
        if active_eid is not None:
            scoped = _execution_store.get((session_id, active_eid))
            if scoped is not None:
                return scoped
        return _legacy_session_store.get(session_id)


def _artifact_merge_key(item: Any) -> tuple[str, str]:
    attempt_id = (
        item.get("attempt_id")
        if isinstance(item, dict)
        else getattr(item, "attempt_id", None)
    )
    if attempt_id:
        return ("attempt", str(attempt_id))
    task_id = (
        item.get("task_id", "")
        if isinstance(item, dict)
        else getattr(item, "task_id", "")
    )
    sql = item.get("sql", "") if isinstance(item, dict) else getattr(item, "sql", "")
    return ("task_sql", f"{task_id}:{sql}")


def checkpoint_session_analytics_progress(
    session_id: str,
    *,
    execution_id: str | None = None,
    turn_id: str | None = None,
    plan: Any = None,
    artifacts: list[Any] | None = None,
    analysis_context: Any = None,
    requirements: Any = None,
    query_budget: Any = None,
    budget_terminal_reason: str | None = None,
    status: str = "PARTIAL",
    response_type: str | None = None,
    verification: dict[str, Any] | None = None,
    response_package: Any = None,
    output_artifacts: list[dict[str, Any]] | None = None,
    insight: str | None = None,
    visualization: Any = None,
) -> dict[str, Any]:
    """Incrementally checkpoint valid analytics artifacts scoped atomically by session & execution_id."""
    if not session_id:
        return {}
    incoming = [item for item in (artifacts or []) if item is not None]
    rejected_reason: str | None = None
    active_owner_snapshot: str | None = None
    preserved_existing: dict[str, Any] = {}
    payload: dict[str, Any] = {}

    with _lock:
        now = time.time()
        if execution_id is not None:
            key = (session_id, execution_id)
            active_owner_snapshot = _active_execution_by_session.get(session_id)
            rejected_reason = _closed_or_superseded_executions.get(key)
            if (
                rejected_reason is None
                and active_owner_snapshot is not None
                and active_owner_snapshot != execution_id
                and bool(
                    query_budget is not None
                    and getattr(query_budget, "is_terminal", False)
                )
            ):
                rejected_reason = "execution_superseded_after_terminal"
                _closed_or_superseded_executions[key] = rejected_reason
                _closed_timestamps[key] = now
            if rejected_reason is not None:
                _late_checkpoint_discards[key] = (
                    _late_checkpoint_discards.get(key, 0) + 1
                )
                preserved_existing = dict(_execution_store.get(key) or {})
                _evict_expired()
            else:
                if (
                    active_owner_snapshot is not None
                    and active_owner_snapshot != execution_id
                ):
                    _closed_or_superseded_executions.setdefault(
                        (session_id, active_owner_snapshot), "execution_superseded"
                    )
                    _closed_timestamps.setdefault(
                        (session_id, active_owner_snapshot), now
                    )
                _active_execution_by_session[session_id] = execution_id
                existing = _execution_store.get(key)
                same_execution = existing is not None
                discard_cnt = _late_checkpoint_discards.get(key, 0)
        else:
            existing = _legacy_session_store.get(session_id)
            same_execution = False
            discard_cnt = 0

        if rejected_reason is None:
            prior_artifacts = (
                list(existing.get("artifacts") or []) if same_execution and existing else []
            )
            merged_artifacts: list[Any] = []
            seen_keys: set[tuple[str, str]] = set()
            for item in prior_artifacts:
                mkey = _artifact_merge_key(item)
                item_status = (
                    item.get("status")
                    if isinstance(item, dict)
                    else getattr(item, "status", None)
                )
                if item_status == "SUCCESS" and mkey not in seen_keys:
                    merged_artifacts.append(item)
                    seen_keys.add(mkey)
            for item in incoming:
                mkey = _artifact_merge_key(item)
                if mkey in seen_keys:
                    for idx, prev in enumerate(merged_artifacts):
                        if _artifact_merge_key(prev) == mkey:
                            merged_artifacts[idx] = item
                            break
                else:
                    merged_artifacts.append(item)
                    seen_keys.add(mkey)

            success_items = [
                item
                for item in merged_artifacts
                if (
                    item.get("status")
                    if isinstance(item, dict)
                    else getattr(item, "status", None)
                )
                == "SUCCESS"
            ]
            primary = success_items[0] if success_items else None
            primary_sql = (
                (primary.get("sql") if isinstance(primary, dict) else getattr(primary, "sql", None))
                if primary is not None
                else None
            )
            primary_data = (
                (primary.get("data") if isinstance(primary, dict) else getattr(primary, "data", None))
                if primary is not None
                else None
            )
            primary_columns = (
                (
                    primary.get("columns")
                    if isinstance(primary, dict)
                    else getattr(primary, "columns", None)
                )
                if primary is not None
                else None
            )

            effective_status = status
            if effective_status == "FAILED" and success_items:
                effective_status = "PARTIAL"

            eff_package = response_package
            eff_output_artifacts = output_artifacts
            eff_insight = insight
            eff_viz = visualization
            if same_execution and status == "FAILED" and success_items:
                if existing and existing.get("response_package") and (
                    not isinstance(eff_package, dict)
                    or eff_package.get("status") in (None, "FAILED")
                ):
                    eff_package = existing.get("response_package")
                if existing and existing.get("output_artifacts") and not eff_output_artifacts:
                    eff_output_artifacts = existing.get("output_artifacts")
                if existing and existing.get("insight") and not eff_insight:
                    eff_insight = existing.get("insight")
                if existing and existing.get("visualization") and eff_viz is None:
                    eff_viz = existing.get("visualization")

            if isinstance(eff_package, dict) and effective_status == "PARTIAL":
                eff_package = {**eff_package, "status": "PARTIAL"}

            existing_ver = existing.get("verification") if same_execution and existing else None
            preserve_verified_ver = (
                isinstance(existing_ver, dict)
                and bool(existing_ver.get("facts"))
                and isinstance(verification, dict)
                and verification.get("overall_verdict") == "error"
                and not verification.get("facts")
                and not artifacts
            )
            eff_verification = existing_ver if preserve_verified_ver else (
                verification if verification is not None else existing_ver
            )
            eff_response_type = (
                existing.get("response_type")
                if preserve_verified_ver and existing
                else (
                    response_type
                    if response_type is not None
                    else (existing.get("response_type") if same_execution and existing else None)
                )
            )
            if preserve_verified_ver and existing and existing.get("status") in {"COMPLETED", "PARTIAL"}:
                effective_status = existing["status"]
            payload = {
                "execution_id": execution_id,
                "turn_id": turn_id,
                "response_package": eff_package,
                "output_artifacts": eff_output_artifacts or [],
                "artifacts": merged_artifacts,
                "plan": plan,
                "insight": eff_insight,
                "visualization": eff_viz,
                "sql": primary_sql,
                "data": primary_data,
                "columns": primary_columns,
                "status": effective_status,
                "response_type": eff_response_type,
                "verification": eff_verification,
                "analysis_context": analysis_context,
                "requirements": requirements,
                "query_budget": query_budget,
                "budget_terminal_reason": budget_terminal_reason,
                "late_checkpoint_discards": discard_cnt,
            }
            if execution_id is not None:
                _execution_store[(session_id, execution_id)] = payload
                _execution_timestamps[(session_id, execution_id)] = now
            else:
                _legacy_session_store[session_id] = payload
                _store_timestamps[session_id] = now
            _evict_expired()

    if rejected_reason is not None:
        _record_late_budget_discard(query_budget)
        logger.warning(
            "Rejected stale checkpoint update session=%s execution=%s active_execution=%s reason=%s",
            session_id,
            execution_id,
            active_owner_snapshot,
            rejected_reason,
        )
        return preserved_existing
    return payload


def clear_session_analytics(session_id: str) -> None:
    """Xóa dữ liệu phân tích của session_id sau khi đã tiêu thụ xong."""
    if not session_id:
        return
    now = time.time()
    with _lock:
        active_eid = _active_execution_by_session.pop(session_id, None)
        if active_eid is not None:
            _closed_or_superseded_executions.setdefault(
                (session_id, active_eid), "session_cleared"
            )
            _closed_timestamps.setdefault((session_id, active_eid), now)
        for key in [k for k in _execution_store if k[0] == session_id]:
            _execution_store.pop(key, None)
            _execution_timestamps.pop(key, None)
            _closed_or_superseded_executions.setdefault(key, "session_cleared")
            _closed_timestamps.setdefault(key, now)
        _legacy_session_store.pop(session_id, None)
        _store_timestamps.pop(session_id, None)


def _evict_expired() -> None:
    """Dọn dẹp các session/execution đã quá hạn TTL (gọi bên trong lock)."""
    now = time.time()
    expired_execs = [
        key for key, ts in _execution_timestamps.items() if now - ts > TTL_SECONDS
    ]
    for key in expired_execs:
        _execution_store.pop(key, None)
        _execution_timestamps.pop(key, None)
        _late_checkpoint_discards.pop(key, None)
        if _active_execution_by_session.get(key[0]) == key[1]:
            _active_execution_by_session.pop(key[0], None)
    expired_closed = [
        key for key, ts in _closed_timestamps.items() if now - ts > TTL_SECONDS
    ]
    for key in expired_closed:
        _closed_timestamps.pop(key, None)
        _closed_or_superseded_executions.pop(key, None)
        _late_checkpoint_discards.pop(key, None)
    expired = [sid for sid, ts in _store_timestamps.items() if now - ts > TTL_SECONDS]
    for sid in expired:
        _legacy_session_store.pop(sid, None)
        _store_timestamps.pop(sid, None)
