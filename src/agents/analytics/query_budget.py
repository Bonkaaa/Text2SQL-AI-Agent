"""Shared backend-issued execution budget, active-time clock, and reservation guards (G3)."""

from __future__ import annotations

import asyncio
import concurrent.futures
import contextvars
import hashlib
import logging
import threading
import time
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Literal, TypeVar

from src.config import get_settings
from src.models.analysis import (
    AnalysisQueryBudget,
    AnalysisSQLAttempt,
    BudgetBinding,
    BudgetTerminalReason,
    CancellationDiagnostic,
    ExplainProbeRecord,
    SQLAttemptKind,
)
from src.models.rbac import UserContext

logger = logging.getLogger(__name__)

T = TypeVar("T")

HARD_MAX_TASKS = 3
HARD_MAX_SQL_DISPATCHES = 5
HARD_MAX_ACTIVE_SECONDS = 120.0
HARD_MAX_RETRIES_PER_TASK = 3
HARD_MAX_EXPLAIN_PROBES = 16
MIN_EXECUTION_HEADROOM_SECONDS = 0.02

OCCUPIED_SLOT_STATUSES = frozenset(
    {"reserved", "waiting_approval", "dispatched", "completed", "failed", "timed_out"}
)
DISPATCHED_STATUSES = frozenset({"dispatched", "completed", "failed", "timed_out"})
NON_RETRYABLE_POLICY_STATUSES = frozenset({"BLOCKED_RBAC", "SECURITY_BLOCKED"})
NON_RETRYABLE_ERROR_TYPES = frozenset(
    {
        "UNAUTHORIZED_COLUMN",
        "UNAUTHORIZED_TABLE",
        "MISSING_USER_CONTEXT",
        "FORBIDDEN_STATEMENT",
        "MULTIPLE_STATEMENTS",
        "RESTRICTED_FUNCTION",
        "EXTERNAL_ACCESS_VIOLATION",
        "APPROVED_SQL_CHANGED",
        "ROLE_RBAC_CHANGED",
    }
)

_PROCESS_BOOT_ID = uuid.uuid4().hex
_BUDGET_REGISTRY_LOCK = threading.Lock()
_BUDGET_LOCKS: dict[str, threading.RLock] = {}
_CANCELLATION_TOKENS: dict[str, ExecutionCancellationToken] = {}
_MAX_REGISTRY_ENTRIES = 2048


class BudgetExhaustedError(RuntimeError):
    """Raised when an operation cannot run or finish within its remaining budget."""

    def __init__(self, reason: BudgetTerminalReason, detail: str | None = None) -> None:
        self.reason = reason
        self.detail = detail or f"Execution budget exhausted ({reason})."
        super().__init__(self.detail)


@dataclass(frozen=True)
class BudgetClock:
    """Injectable clock for deterministic active/waiting time measurements."""

    monotonic: Callable[[], float] = time.monotonic
    wall_time: Callable[[], float] = time.time
    process_id: Callable[[], str] = lambda: _PROCESS_BOOT_ID


class ExecutionCancellationToken:
    """Thread-safe cancellation signal bound to one execution_id."""

    def __init__(self, execution_id: str) -> None:
        self.execution_id = execution_id
        self.cancelled_event = threading.Event()
        self._lock = threading.Lock()
        self.reason: str | None = None

    def cancel(self, reason: str) -> None:
        with self._lock:
            if not self.cancelled_event.is_set():
                self.reason = reason
                self.cancelled_event.set()

    @property
    def is_cancelled(self) -> bool:
        return self.cancelled_event.is_set()


_DEFAULT_CLOCK = BudgetClock()
_current_budget_clock: contextvars.ContextVar[BudgetClock | None] = (
    contextvars.ContextVar("current_budget_clock", default=None)
)
_current_query_budget: contextvars.ContextVar[AnalysisQueryBudget | None] = (
    contextvars.ContextVar("current_query_budget", default=None)
)


def _clock(clock: BudgetClock | None = None) -> BudgetClock:
    return clock or _current_budget_clock.get() or _DEFAULT_CLOCK


def bind_budget_clock(
    clock: BudgetClock | None,
) -> contextvars.Token[BudgetClock | None]:
    return _current_budget_clock.set(clock)


def reset_budget_clock(token: contextvars.Token[BudgetClock | None]) -> None:
    _current_budget_clock.reset(token)


def bind_query_budget(
    budget: AnalysisQueryBudget | None,
) -> contextvars.Token[AnalysisQueryBudget | None]:
    return _current_query_budget.set(budget)


def reset_query_budget(token: contextvars.Token[AnalysisQueryBudget | None]) -> None:
    _current_query_budget.reset(token)


def get_active_query_budget(
    *,
    session_id: str | None = None,
    turn_id: str | None = None,
    owner_user_id: str | None = None,
) -> AnalysisQueryBudget | None:
    budget = _current_query_budget.get()
    if budget is None:
        return None
    if session_id is not None and budget.session_id != session_id:
        return None
    if turn_id is not None and budget.turn_id is not None and budget.turn_id != turn_id:
        return None
    if (
        owner_user_id is not None
        and budget.owner_user_id is not None
        and budget.owner_user_id != owner_user_id
    ):
        return None
    return budget


def _budget_lock(execution_id: str) -> threading.RLock:
    with _BUDGET_REGISTRY_LOCK:
        if len(_BUDGET_LOCKS) >= _MAX_REGISTRY_ENTRIES:
            # ponytail: bounded registry avoids unbounded memory growth across long processes.
            for old_key in list(_BUDGET_LOCKS.keys())[: _MAX_REGISTRY_ENTRIES // 4]:
                _BUDGET_LOCKS.pop(old_key, None)
        return _BUDGET_LOCKS.setdefault(execution_id, threading.RLock())


def get_cancellation_token(execution_id: str) -> ExecutionCancellationToken:
    with _BUDGET_REGISTRY_LOCK:
        if len(_CANCELLATION_TOKENS) >= _MAX_REGISTRY_ENTRIES:
            for old_key in list(_CANCELLATION_TOKENS.keys())[
                : _MAX_REGISTRY_ENTRIES // 4
            ]:
                _CANCELLATION_TOKENS.pop(old_key, None)
        return _CANCELLATION_TOKENS.setdefault(
            execution_id, ExecutionCancellationToken(execution_id)
        )


def _mark_detached_session_execution(
    budget: AnalysisQueryBudget, reason: str
) -> None:
    try:
        from src.utils.session_context import mark_execution_detached

        mark_execution_detached(budget.session_id, budget.execution_id, reason=reason)
    except Exception:
        logger.debug("Failed to mark execution detached (%s)", reason, exc_info=True)


def cancel_execution(
    budget: AnalysisQueryBudget,
    reason: BudgetTerminalReason = "cancelled",
    detail: str | None = None,
    *,
    clock: BudgetClock | None = None,
) -> None:
    with _budget_lock(budget.execution_id):
        _close_active_segment_locked(budget, clock)
        budget.is_terminal = True
        if budget.terminal_reason is None:
            budget.terminal_reason = reason
        if budget.stopped_reason is None:
            budget.stopped_reason = reason
        if detail and not budget.terminal_detail:
            budget.terminal_detail = detail
    _mark_detached_session_execution(budget, "execution_closed")
    get_cancellation_token(budget.execution_id).cancel(reason)


def is_execution_cancelled(budget: AnalysisQueryBudget) -> bool:
    return budget.is_terminal or get_cancellation_token(budget.execution_id).is_cancelled


def sha256_sql(sql: str) -> str:
    raw = (sql or "").strip()
    if raw:
        try:
            from src.utils.ast_sanitizer import sanitize_and_validate_sql

            parsed = sanitize_and_validate_sql(
                sql=raw,
                default_limit=get_settings().default_row_limit,
            )
            if parsed.is_valid and parsed.sanitized_sql:
                raw = parsed.sanitized_sql
        except Exception:
            logger.debug("Canonical SQL normalization skipped in sha256_sql", exc_info=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _clamp_limits(
    max_tasks: int | None = None,
    max_sql_dispatches: int | None = None,
    max_active_seconds: float | None = None,
    max_retries_per_task: int | None = None,
) -> tuple[int, int, float, int]:
    settings = get_settings()
    t_cap = min(
        HARD_MAX_TASKS,
        int(settings.max_analysis_tasks),
        int(max_tasks) if max_tasks is not None else HARD_MAX_TASKS,
    )
    q_cap = min(
        HARD_MAX_SQL_DISPATCHES,
        int(settings.max_analysis_queries),
        int(max_sql_dispatches)
        if max_sql_dispatches is not None
        else HARD_MAX_SQL_DISPATCHES,
    )
    s_cap = min(
        HARD_MAX_ACTIVE_SECONDS,
        float(settings.max_analysis_runtime_seconds),
        float(max_active_seconds)
        if max_active_seconds is not None
        else HARD_MAX_ACTIVE_SECONDS,
    )
    r_cap = min(
        HARD_MAX_RETRIES_PER_TASK,
        int(settings.max_retries),
        int(max_retries_per_task)
        if max_retries_per_task is not None
        else HARD_MAX_RETRIES_PER_TASK,
    )
    return max(1, t_cap), max(1, q_cap), max(0.1, s_cap), max(0, r_cap)


def create_query_budget(
    *,
    session_id: str,
    turn_id: str | None = None,
    owner_user_id: str | None = None,
    execution_scope: Literal["chat_turn", "cli_turn", "standalone", "sql_run"] = "chat_turn",
    sql_run_id: str | None = None,
    execution_id: str | None = None,
    role: str | None = None,
    policy_max_bytes: int | None = None,
    clock: BudgetClock | None = None,
) -> AnalysisQueryBudget:
    """Issue a fresh backend-owned budget immediately after request admission."""
    c = _clock(clock)
    settings = get_settings()
    if execution_scope == "sql_run":
        sqlrun_seconds = min(
            HARD_MAX_ACTIVE_SECONDS,
            float(
                settings.query_timeout_seconds
                + getattr(settings, "warehouse_cleanup_grace_seconds", 2.0)
                + getattr(settings, "warehouse_explain_timeout_seconds", 5.0)
                + 5.0
            ),
        )
        t_cap, q_cap, s_cap, r_cap = (1, 1, sqlrun_seconds, 0)
    else:
        t_cap, q_cap, s_cap, r_cap = _clamp_limits()

    eid = execution_id or (
        f"sqlrun:{sql_run_id}"
        if sql_run_id
        else f"{execution_scope}:{session_id}:{turn_id or uuid.uuid4().hex}"
    )
    return AnalysisQueryBudget(
        budget_version=1,
        execution_id=eid,
        execution_scope=execution_scope,
        owner_user_id=owner_user_id,
        session_id=session_id,
        turn_id=turn_id,
        sql_run_id=sql_run_id,
        max_tasks=t_cap,
        max_sql_dispatches=q_cap,
        max_active_seconds=s_cap,
        max_retries_per_task=r_cap,
        max_explain_probes=HARD_MAX_EXPLAIN_PROBES,
        active_segment_process_id=c.process_id(),
        active_segment_started_mono=c.monotonic(),
        binding=BudgetBinding(role=role, policy_max_bytes=policy_max_bytes),
    )


def _close_active_segment_locked(
    budget: AnalysisQueryBudget, clock: BudgetClock | None = None
) -> bool:
    c = _clock(clock)
    if budget.active_segment_started_mono is None:
        return True
    if budget.active_segment_process_id != c.process_id():
        budget.active_segment_started_mono = None
        budget.active_segment_process_id = None
        budget.is_terminal = True
        budget.terminal_reason = "recovery_budget_unavailable"
        budget.stopped_reason = "recovery_budget_unavailable"
        budget.terminal_detail = (
            "Unclosed active-time monotonic segment belonged to a previous process."
        )
        return False
    delta = max(0.0, c.monotonic() - budget.active_segment_started_mono)
    budget.elapsed_active_seconds += delta
    budget.active_segment_started_mono = None
    budget.active_segment_process_id = None
    return True


def current_elapsed_active_seconds(
    budget: AnalysisQueryBudget, *, clock: BudgetClock | None = None
) -> float:
    c = _clock(clock)
    with _budget_lock(budget.execution_id):
        if budget.active_segment_started_mono is not None:
            if budget.active_segment_process_id != c.process_id():
                budget.is_terminal = True
                budget.terminal_reason = "recovery_budget_unavailable"
                budget.stopped_reason = "recovery_budget_unavailable"
                budget.terminal_detail = (
                    "Active monotonic segment process mismatch during recovery."
                )
                get_cancellation_token(budget.execution_id).cancel(
                    "recovery_budget_unavailable"
                )
                return budget.max_active_seconds
            return budget.elapsed_active_seconds + max(
                0.0, c.monotonic() - budget.active_segment_started_mono
            )
        return budget.elapsed_active_seconds


def remaining_active_seconds(
    budget: AnalysisQueryBudget, *, clock: BudgetClock | None = None
) -> float:
    with _budget_lock(budget.execution_id):
        if budget.is_terminal and budget.terminal_reason in {
            "active_time_exhausted",
            "cancelled",
            "cleanup_incomplete",
            "recovery_budget_unavailable",
            "binding_invalidated",
        }:
            return 0.0
        elapsed = current_elapsed_active_seconds(budget, clock=clock)
        rem = max(0.0, budget.max_active_seconds - elapsed)
        if rem <= 0.0:
            _close_active_segment_locked(budget, clock)
            budget.is_terminal = True
            if budget.terminal_reason is None:
                budget.terminal_reason = "active_time_exhausted"
            if budget.stopped_reason is None:
                budget.stopped_reason = "active_time_exhausted"
            get_cancellation_token(budget.execution_id).cancel("active_time_exhausted")
            return 0.0
        return rem


def pause_for_approval(
    budget: AnalysisQueryBudget,
    *,
    approval_id: str,
    approved_sql: str,
    source_identity: dict[str, Any] | None = None,
    context_hash: str | None = None,
    clock: BudgetClock | None = None,
) -> None:
    c = _clock(clock)
    with _budget_lock(budget.execution_id):
        _close_active_segment_locked(budget, c)
        budget.is_paused_waiting_approval = True
        budget.paused_at_wall_epoch = c.wall_time()
        budget.binding.approval_id = approval_id
        matches = [
            a for a in budget.attempts
            if a.status == "waiting_approval" and a.approval_id == approval_id
            and a.sql_hash == sha256_sql(approved_sql)
        ]
        budget.binding.reserved_attempt_id = matches[0].attempt_id if len(matches) == 1 else None
        budget.binding.approved_sql_hash = sha256_sql(approved_sql)
        budget.binding.context_hash = context_hash
        if source_identity is not None:
            budget.binding.source_id = source_identity.get("source_id")
            budget.binding.source_snapshot = source_identity.get("snapshot_fingerprint")
            budget.binding.source_generation = source_identity.get("connector_generation")


def approval_binding_matches(
    budget: AnalysisQueryBudget,
    *,
    scope: Literal["chat_turn", "sql_run"],
    owner: str,
    session: str,
    turn: str | None,
    sql_run: str | None,
    plan: str | None,
    task: str | None,
    attempt: str | None,
    approval: str,
    sql: str,
    source: dict[str, Any] | None,
    context_hash: str | None = None,
) -> bool:
    """Require every durable approval binding before a claim can be made."""
    if not all((owner, session, turn, plan, task, attempt, approval, sql, source)):
        return False
    assert source is not None
    binding = budget.binding
    if (
        budget.execution_scope != scope
        or budget.execution_id != (
            f"sqlrun:{sql_run}" if scope == "sql_run" else f"chat_turn:{session}:{turn}"
        )
        or budget.owner_user_id != owner
        or budget.session_id != session
        or budget.turn_id != turn
        or budget.sql_run_id != sql_run
        or binding.approval_id != approval
        or binding.reserved_attempt_id != attempt
        or sum(a.status == "waiting_approval" for a in budget.attempts) != 1
        or binding.approved_sql_hash != sha256_sql(sql)
        or binding.context_hash != context_hash
        or not binding.role
        or binding.policy_max_bytes is None
        or source.get("is_trusted") is not True
        or not source.get("source_id")
        or not source.get("snapshot_fingerprint")
        or type(source.get("connector_generation")) is not int
        or source["connector_generation"] < 1
        or binding.source_id != source.get("source_id")
        or binding.source_snapshot != source.get("snapshot_fingerprint")
        or binding.source_generation != source.get("connector_generation")
        or not budget.is_paused_waiting_approval
        or budget.is_terminal
    ):
        return False
    matches = [item for item in budget.attempts if item.attempt_id == attempt]
    return len(matches) == 1 and (
        matches[0].plan_id == plan
        and matches[0].task_id == task
        and matches[0].approval_id == approval
        and matches[0].sql_hash == sha256_sql(sql)
        and matches[0].status == "waiting_approval"
    )


def resume_from_approval(
    budget: AnalysisQueryBudget,
    *,
    clock: BudgetClock | None = None,
) -> tuple[bool, BudgetTerminalReason | None, str | None]:
    c = _clock(clock)
    with _budget_lock(budget.execution_id):
        if budget.budget_version != 1 or budget.elapsed_active_seconds < 0:
            cancel_execution(budget, "recovery_budget_unavailable", clock=c)
            return (
                False,
                "recovery_budget_unavailable",
                "Persisted budget version or elapsed active time is invalid.",
            )
        if not budget.is_paused_waiting_approval or budget.active_segment_started_mono is not None:
            cancel_execution(budget, "recovery_budget_unavailable", clock=c)
            return (
                False,
                "recovery_budget_unavailable",
                "Budget was not cleanly paused prior to resume; refusing to reset active timer.",
            )
        if budget.paused_at_wall_epoch is None:
            cancel_execution(budget, "recovery_budget_unavailable", clock=c)
            return (
                False,
                "recovery_budget_unavailable",
                "Persisted approval pause timestamp missing.",
            )

        wait_delta = max(0.0, c.wall_time() - budget.paused_at_wall_epoch)
        budget.waiting_approval_seconds += wait_delta
        budget.is_paused_waiting_approval = False
        budget.paused_at_wall_epoch = None

        t_cap, q_cap, s_cap, r_cap = _clamp_limits(
            budget.max_tasks,
            budget.max_sql_dispatches,
            budget.max_active_seconds,
            budget.max_retries_per_task,
        )
        budget.max_tasks = t_cap
        budget.max_sql_dispatches = q_cap
        budget.max_active_seconds = s_cap
        budget.max_retries_per_task = r_cap

        if budget.is_terminal:
            reason = budget.terminal_reason or "cancelled"
            return False, reason, budget.terminal_detail or f"Budget already terminal ({reason})."

        if budget.elapsed_active_seconds >= budget.max_active_seconds - MIN_EXECUTION_HEADROOM_SECONDS:
            cancel_execution(
                budget,
                "active_time_exhausted",
                "Active runtime budget exhausted prior to resume.",
                clock=c,
            )
            return False, "active_time_exhausted", budget.terminal_detail

        budget.active_segment_process_id = c.process_id()
        budget.active_segment_started_mono = c.monotonic()
        return True, None, None


def close_query_budget(
    budget: AnalysisQueryBudget,
    *,
    terminal_reason: BudgetTerminalReason | None = None,
    detail: str | None = None,
    clock: BudgetClock | None = None,
) -> None:
    c = _clock(clock)
    with _budget_lock(budget.execution_id):
        if budget.is_paused_waiting_approval and budget.paused_at_wall_epoch is not None:
            budget.waiting_approval_seconds += max(
                0.0, c.wall_time() - budget.paused_at_wall_epoch
            )
            budget.is_paused_waiting_approval = False
            budget.paused_at_wall_epoch = None
        _close_active_segment_locked(budget, c)
        budget.is_terminal = True
        if terminal_reason is not None and budget.terminal_reason is None:
            budget.terminal_reason = terminal_reason
            if budget.stopped_reason is None:
                budget.stopped_reason = terminal_reason
        if detail and not budget.terminal_detail:
            budget.terminal_detail = detail
    _mark_detached_session_execution(budget, "execution_closed")


def occupied_sql_slots(budget: AnalysisQueryBudget) -> int:
    with _budget_lock(budget.execution_id):
        return sum(1 for a in budget.attempts if a.status in OCCUPIED_SLOT_STATUSES)


def dispatched_sql_count(budget: AnalysisQueryBudget) -> int:
    with _budget_lock(budget.execution_id):
        return budget.sql_dispatched_count


def is_non_retryable_policy_violation(
    status: str | None, error_type: str | None
) -> bool:
    s_norm = (status or "").strip().upper()
    e_norm = (error_type or "").strip().upper()
    return s_norm in NON_RETRYABLE_POLICY_STATUSES or e_norm in NON_RETRYABLE_ERROR_TYPES


def extract_user_budget_binding(
    user_context: Any,
    settings: Any = None,
) -> tuple[str, int]:
    """Return normalized (role_str, policy_max_bytes) from UserContext/Settings."""
    raw_role = getattr(user_context, "role", None) if user_context is not None else None
    if raw_role is None:
        role_str = "Analyst"
    elif hasattr(raw_role, "value"):
        role_str = str(raw_role.value)
    else:
        role_str = str(raw_role)

    raw_bytes = (
        getattr(user_context, "max_cost_bytes", None)
        if user_context is not None
        else None
    )
    if raw_bytes is None:
        active_settings = settings or get_settings()
        raw_bytes = getattr(active_settings, "max_bytes_scanned", 1_073_741_824)
    return role_str, max(1, int(raw_bytes))


def canonical_budget_task_key(task_id: str, plan_id: str | None = None) -> str:
    """Scope a logical task identifier by plan_id when present."""
    clean_task = str(task_id or "").strip() or "task"
    clean_plan = str(plan_id or "").strip()
    if clean_plan and not clean_task.startswith(f"{clean_plan}:"):
        return f"{clean_plan}:{clean_task}"
    return clean_task


def reserve_task(
    budget: AnalysisQueryBudget,
    task_id: str,
    *,
    plan_id: str | None = None,
    clock: BudgetClock | None = None,
) -> tuple[bool, BudgetTerminalReason | None]:
    with _budget_lock(budget.execution_id):
        if remaining_active_seconds(budget, clock=clock) <= MIN_EXECUTION_HEADROOM_SECONDS:
            return False, budget.terminal_reason or "active_time_exhausted"
        if is_execution_cancelled(budget):
            return False, budget.terminal_reason or "cancelled"
        key = canonical_budget_task_key(task_id, plan_id)
        if key in budget.task_ids:
            return True, None
        max_tasks = min(budget.max_tasks, HARD_MAX_TASKS)
        if len(budget.task_ids) >= max_tasks:
            budget.stopped_reason = budget.stopped_reason or "task_budget_exhausted"
            return False, "task_budget_exhausted"
        budget.task_ids.append(key)
        return True, None


def begin_sql_generation(
    budget: AnalysisQueryBudget,
    task_id: str,
    *,
    is_retry: bool,
    plan_id: str | None = None,
    clock: BudgetClock | None = None,
) -> tuple[bool, BudgetTerminalReason | None]:
    """Check deadlines/ceilings and increment task retry count BEFORE invoking generator."""
    with _budget_lock(budget.execution_id):
        if is_execution_cancelled(budget):
            return False, budget.terminal_reason or "cancelled"
        if remaining_active_seconds(budget, clock=clock) <= MIN_EXECUTION_HEADROOM_SECONDS:
            return False, budget.terminal_reason or "active_time_exhausted"
        key = canonical_budget_task_key(task_id, plan_id)
        if key not in budget.task_ids:
            max_tasks = min(budget.max_tasks, HARD_MAX_TASKS)
            if len(budget.task_ids) >= max_tasks:
                budget.stopped_reason = budget.stopped_reason or "task_budget_exhausted"
                return False, "task_budget_exhausted"
            budget.task_ids.append(key)
        max_sql = min(budget.max_sql_dispatches, HARD_MAX_SQL_DISPATCHES)
        if occupied_sql_slots(budget) >= max_sql:
            budget.stopped_reason = budget.stopped_reason or "sql_budget_exhausted"
            return False, "sql_budget_exhausted"
        prior_gens = budget.task_generation_counts.get(key, 0)
        effective_is_retry = is_retry or prior_gens > 0
        if not effective_is_retry:
            budget.task_generation_counts[key] = 1
            budget.task_retry_counts.setdefault(key, 0)
            return True, None

        current_retries = budget.task_retry_counts.get(key, 0)
        max_retries = min(budget.max_retries_per_task, HARD_MAX_RETRIES_PER_TASK)
        if current_retries >= max_retries:
            budget.stopped_reason = budget.stopped_reason or "retry_budget_exhausted"
            return False, "retry_budget_exhausted"
        budget.task_retry_counts[key] = current_retries + 1
        budget.task_generation_counts[key] = prior_gens + 1
        return True, None


def record_pre_dispatch_rejection(
    budget: AnalysisQueryBudget,
    *,
    plan_id: str | None,
    task_id: str,
    kind: SQLAttemptKind,
    sql: str,
    reason: str,
) -> AnalysisSQLAttempt:
    """Record a rejected attempt before slot reservation/dispatch without consuming SQL slots."""
    with _budget_lock(budget.execution_id):
        attempt = AnalysisSQLAttempt(
            attempt_id=f"att_{uuid.uuid4().hex[:12]}",
            plan_id=plan_id,
            task_id=task_id,
            kind=kind,
            sql_hash=sha256_sql(sql),
            status="rejected_before_dispatch",
            reserved_at_utc=_utc_now_iso(),
            finished_at_utc=_utc_now_iso(),
            rejection_reason=reason,
            worker_state="not_started",
        )
        budget.attempts.append(attempt)
        return attempt


def reserve_sql_attempt(
    budget: AnalysisQueryBudget,
    *,
    plan_id: str | None,
    task_id: str,
    kind: SQLAttemptKind,
    sql: str,
    clock: BudgetClock | None = None,
) -> tuple[AnalysisSQLAttempt | None, BudgetTerminalReason | None]:
    """Reserve a slot from the shared 5-SQL ceiling before dispatch."""
    with _budget_lock(budget.execution_id):
        if is_execution_cancelled(budget):
            return None, budget.terminal_reason or "cancelled"
        if remaining_active_seconds(budget, clock=clock) <= MIN_EXECUTION_HEADROOM_SECONDS:
            return None, budget.terminal_reason or "active_time_exhausted"
        max_sql = min(budget.max_sql_dispatches, HARD_MAX_SQL_DISPATCHES)
        if occupied_sql_slots(budget) >= max_sql:
            budget.stopped_reason = budget.stopped_reason or "sql_budget_exhausted"
            return None, "sql_budget_exhausted"
        attempt = AnalysisSQLAttempt(
            attempt_id=f"att_{uuid.uuid4().hex[:12]}",
            plan_id=plan_id,
            task_id=task_id,
            kind=kind,
            sql_hash=sha256_sql(sql),
            status="reserved",
            reserved_at_utc=_utc_now_iso(),
            worker_state="not_started",
        )
        budget.attempts.append(attempt)
        return attempt, None


def mark_attempt_waiting_approval(
    budget: AnalysisQueryBudget,
    attempt_id: str,
    *,
    approval_id: str,
    sanitized_sql: str,
) -> bool:
    """Keep reserved slot occupied while paused for HITL without incrementing sql_dispatched_count."""
    with _budget_lock(budget.execution_id):
        for attempt in budget.attempts:
            if attempt.attempt_id == attempt_id and attempt.status == "reserved":
                attempt.status = "waiting_approval"
                attempt.approval_id = approval_id
                attempt.sql_hash = sha256_sql(sanitized_sql)
                return True
        return False


def release_sql_attempt(
    budget: AnalysisQueryBudget,
    attempt_id: str,
    *,
    reason: str,
    rejected_before_dispatch: bool = False,
) -> bool:
    """Release an undispatched reservation (or reject before dispatch) while preserving audit."""
    with _budget_lock(budget.execution_id):
        for attempt in budget.attempts:
            if attempt.attempt_id == attempt_id and attempt.status in {
                "reserved",
                "waiting_approval",
            }:
                attempt.status = (
                    "rejected_before_dispatch" if rejected_before_dispatch else "released"
                )
                attempt.rejection_reason = reason
                attempt.finished_at_utc = _utc_now_iso()
                attempt.worker_state = "not_started"
                return True
        return False


def commit_sql_dispatch(
    budget: AnalysisQueryBudget,
    attempt_id: str,
    *,
    sanitized_sql: str,
    dispatch_id: str | None = None,
    approval_id: str | None = None,
    clock: BudgetClock | None = None,
) -> tuple[bool, str | None]:
    """Atomically recheck ceilings, binding, and status right before warehouse execution."""
    with _budget_lock(budget.execution_id):
        if is_execution_cancelled(budget):
            return False, budget.terminal_reason or "cancelled"
        if remaining_active_seconds(budget, clock=clock) <= MIN_EXECUTION_HEADROOM_SECONDS:
            return False, budget.terminal_reason or "active_time_exhausted"
        target: AnalysisSQLAttempt | None = None
        for attempt in budget.attempts:
            if attempt.attempt_id == attempt_id:
                target = attempt
                break
        if target is None:
            return False, "ATTEMPT_RESERVATION_MISSING"
        if target.status not in {"reserved", "waiting_approval"}:
            return False, f"ATTEMPT_NOT_DISPATCHABLE:{target.status}"

        sql_digest = sha256_sql(sanitized_sql)
        if target.status == "waiting_approval":
            if budget.binding.reserved_attempt_id != attempt_id:
                return False, "APPROVAL_ATTEMPT_MISMATCH"
            if approval_id is None or target.approval_id != approval_id:
                return False, "APPROVAL_ID_MISMATCH"
            if (
                budget.binding.approval_id is not None
                and budget.binding.approval_id != approval_id
            ):
                return False, "BUDGET_APPROVAL_MISMATCH"
            if (
                budget.binding.approved_sql_hash is not None
                and budget.binding.approved_sql_hash != sql_digest
            ) or target.sql_hash != sql_digest:
                return False, "APPROVED_SQL_CHANGED"

        max_sql = min(budget.max_sql_dispatches, HARD_MAX_SQL_DISPATCHES)
        actual_dispatched = sum(
            1 for a in budget.attempts if a.status in DISPATCHED_STATUSES
        )
        if budget.sql_dispatched_count >= max_sql or actual_dispatched >= max_sql:
            budget.stopped_reason = budget.stopped_reason or "sql_budget_exhausted"
            return False, "sql_budget_exhausted"

        target.status = "dispatched"
        target.sql_hash = sql_digest
        target.dispatch_id = dispatch_id or f"dsp_{uuid.uuid4().hex[:12]}"
        target.dispatched_at_utc = _utc_now_iso()
        target.worker_state = "running"
        budget.sql_dispatched_count += 1
        return True, None


def complete_sql_attempt(
    budget: AnalysisQueryBudget,
    attempt_id: str,
    *,
    status: Literal["completed", "failed", "timed_out"],
    duration_ms: float,
    worker_state: Literal[
        "not_started", "running", "stopped", "cleanup_incomplete", "unknown"
    ] = "stopped",
    error_reason: str | None = None,
) -> bool:
    with _budget_lock(budget.execution_id):
        for attempt in budget.attempts:
            if attempt.attempt_id == attempt_id:
                attempt.status = status
                attempt.duration_ms = round(max(0.0, float(duration_ms)), 2)
                attempt.finished_at_utc = _utc_now_iso()
                attempt.worker_state = worker_state
                if error_reason:
                    attempt.rejection_reason = error_reason
                return True
        return False


def can_run_explain_probe(
    budget: AnalysisQueryBudget, *, clock: BudgetClock | None = None
) -> tuple[bool, str | None]:
    with _budget_lock(budget.execution_id):
        if is_execution_cancelled(budget):
            return False, budget.terminal_reason or "cancelled"
        if remaining_active_seconds(budget, clock=clock) <= MIN_EXECUTION_HEADROOM_SECONDS:
            return False, budget.terminal_reason or "active_time_exhausted"
        if len(budget.explain_probes) >= budget.max_explain_probes:
            return False, "explain_probe_limit_exceeded"
        return True, None


def record_explain_probe(
    budget: AnalysisQueryBudget,
    *,
    task_id: str | None,
    attempt_id: str | None,
    sql: str,
    status: Literal["completed", "failed", "timed_out", "blocked_budget"],
    estimated_bytes: int | None = None,
    estimated_rows: int | None = None,
    estimate_source: str | None = None,
    duration_ms: float = 0.0,
    error_reason: str | None = None,
) -> ExplainProbeRecord:
    with _budget_lock(budget.execution_id):
        probe = ExplainProbeRecord(
            probe_id=f"exp_{uuid.uuid4().hex[:12]}",
            task_id=task_id,
            attempt_id=attempt_id,
            sql_hash=sha256_sql(sql),
            status=status,
            estimated_bytes=estimated_bytes,
            estimated_rows=estimated_rows,
            estimate_source=estimate_source,
            duration_ms=round(max(0.0, float(duration_ms)), 2),
            created_at_utc=_utc_now_iso(),
            error_reason=error_reason,
        )
        budget.explain_probes.append(probe)
        return probe


def record_cancellation_event(
    budget: AnalysisQueryBudget,
    *,
    stage: str,
    target: Literal["llm_provider", "sync_worker", "warehouse"],
    local_worker_state: Literal[
        "stopped", "still_running_detached", "cleanup_incomplete", "not_applicable"
    ],
    remote_compute_state: Literal["remote_cancellation_unknown", "not_applicable"] = (
        "not_applicable"
    ),
    connector_quarantined: bool = False,
    detail: str | None = None,
) -> CancellationDiagnostic:
    with _budget_lock(budget.execution_id):
        diag = CancellationDiagnostic(
            stage=stage,
            target=target,
            client_state="stopped_waiting",
            local_worker_state=local_worker_state,
            remote_compute_state=remote_compute_state,
            connector_quarantined=connector_quarantined,
            detail=detail,
            recorded_at_utc=_utc_now_iso(),
        )
        budget.cancellation_events.append(diag)
        return diag


def record_late_result_discarded(budget: AnalysisQueryBudget) -> None:
    with _budget_lock(budget.execution_id):
        budget.late_results_discarded += 1


def compute_warehouse_query_timeout(
    budget: AnalysisQueryBudget,
    *,
    max_query_timeout: float | None = None,
    cleanup_grace_seconds: float | None = None,
    lease_remaining_seconds: float | None = None,
    clock: BudgetClock | None = None,
) -> tuple[float, float]:
    """Compute (query_timeout, cleanup_grace) strictly smaller than remaining active time."""
    settings = get_settings()
    rem = remaining_active_seconds(budget, clock=clock)
    if rem <= 0.25:
        return 0.0, 0.0
    configured_q = (
        float(max_query_timeout)
        if max_query_timeout is not None
        else float(settings.query_timeout_seconds)
    )
    configured_grace = (
        float(cleanup_grace_seconds)
        if cleanup_grace_seconds is not None
        else float(getattr(settings, "warehouse_cleanup_grace_seconds", 2.0))
    )
    effective_grace = min(configured_grace, max(0.2, rem * 0.25))
    available = rem - effective_grace
    if lease_remaining_seconds is not None:
        available = min(available, float(lease_remaining_seconds) - effective_grace)
    if available <= 0.05:
        return 0.0, effective_grace
    return round(min(configured_q, available), 3), round(effective_grace, 3)


def compute_provider_call_params(
    budget: AnalysisQueryBudget | None,
    *,
    provider: str,
    explicit_timeout: float | None = None,
    explicit_max_retries: int | None = None,
    clock: BudgetClock | None = None,
) -> tuple[float | None, int | None]:
    """Derive per-call timeout and retry count without mutating shared settings."""
    settings = get_settings()
    max_call_cap = float(getattr(settings, "llm_call_timeout_seconds", 45.0))
    if budget is None and explicit_timeout is None and explicit_max_retries is None:
        return None, None

    if budget is not None:
        rem = remaining_active_seconds(budget, clock=clock)
        if rem <= MIN_EXECUTION_HEADROOM_SECONDS:
            raise BudgetExhaustedError(
                budget.terminal_reason or "active_time_exhausted",
                "Active budget exhausted before provider call.",
            )
        call_deadline = min(max_call_cap, rem)
        if explicit_timeout is not None:
            call_deadline = min(call_deadline, float(explicit_timeout))
    else:
        call_deadline = float(explicit_timeout) if explicit_timeout is not None else max_call_cap

    call_deadline = max(0.001, call_deadline)
    if explicit_max_retries is not None:
        if provider == "gemini":
            return round(call_deadline, 3), max(1, int(explicit_max_retries))
        return round(call_deadline, 3), max(0, int(explicit_max_retries))

    if call_deadline < 4.0:
        # Under tight deadline, disable SDK retries so backoff cannot overrun turn budget.
        return round(call_deadline, 3), (1 if provider == "gemini" else 0)

    per_attempt = max(0.001, round(call_deadline / 2.2, 3))
    return per_attempt, (2 if provider == "gemini" else 1)


def _raise_if_overrun_or_late(
    budget: AnalysisQueryBudget,
    *,
    stage: str,
    is_remote_provider: bool,
    clock: BudgetClock | None,
) -> None:
    """Cancel and discard completion if active time reached zero (e.g., slow/fake clock)."""
    if (
        not budget.is_paused_waiting_approval
        and budget.terminal_reason != "cleanup_incomplete"
        and remaining_active_seconds(budget, clock=clock) <= 0.0
    ):
        cancel_execution(
            budget,
            "active_time_exhausted",
            f"Stage '{stage}' exceeded active budget on completion.",
            clock=clock,
        )
        record_cancellation_event(
            budget,
            stage=stage,
            target="llm_provider" if is_remote_provider else "sync_worker",
            local_worker_state="stopped",
            remote_compute_state=(
                "remote_cancellation_unknown" if is_remote_provider else "not_applicable"
            ),
            detail="Stage completed after active-time budget exhausted.",
        )
        record_late_result_discarded(budget)
        raise BudgetExhaustedError(
            "active_time_exhausted",
            f"Discarded late result from stage '{stage}' after active budget exhausted.",
        )


def run_with_budget_deadline_sync(
    budget: AnalysisQueryBudget | None,
    *,
    stage: str,
    sync_fn: Callable[[], T],
    is_remote_provider: bool = False,
    clock: BudgetClock | None = None,
) -> T:
    """Execute synchronous stage under strict budget deadline & late-result discard."""
    if budget is None:
        return sync_fn()

    rem = remaining_active_seconds(budget, clock=clock)
    if rem <= MIN_EXECUTION_HEADROOM_SECONDS or is_execution_cancelled(budget):
        raise BudgetExhaustedError(
            budget.terminal_reason or "active_time_exhausted",
            f"Budget exhausted before stage '{stage}'.",
        )

    worker_done = threading.Event()
    token = get_cancellation_token(budget.execution_id)
    timed_out_here = False

    def _guarded_sync() -> T:
        try:
            res = sync_fn()
            if timed_out_here or (
                (token.is_cancelled or budget.is_terminal)
                and budget.terminal_reason != "cleanup_incomplete"
            ):
                record_late_result_discarded(budget)
                raise BudgetExhaustedError(
                    budget.terminal_reason or "active_time_exhausted",
                    f"Discarded late sync result from stage '{stage}'.",
                )
            _raise_if_overrun_or_late(
                budget,
                stage=stage,
                is_remote_provider=is_remote_provider,
                clock=clock,
            )
            return res
        finally:
            worker_done.set()

    ctx = contextvars.copy_context()
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    future = executor.submit(ctx.run, _guarded_sync)
    try:
        result = future.result(timeout=rem)
    except concurrent.futures.TimeoutError as exc:
        timed_out_here = True
        executor.shutdown(wait=False, cancel_futures=True)
        _mark_detached_session_execution(budget, "execution_detached")
        cancel_execution(
            budget,
            "active_time_exhausted",
            f"Sync stage '{stage}' exceeded remaining active budget ({rem:.3f}s).",
            clock=clock,
        )
        record_cancellation_event(
            budget,
            stage=stage,
            target="llm_provider" if is_remote_provider else "sync_worker",
            local_worker_state=(
                "stopped" if worker_done.is_set() else "still_running_detached"
            ),
            remote_compute_state=(
                "remote_cancellation_unknown"
                if is_remote_provider
                else "not_applicable"
            ),
            detail=f"Client stopped waiting after {rem:.3f}s.",
        )
        raise BudgetExhaustedError(
            "active_time_exhausted",
            f"Sync stage '{stage}' stopped waiting after remaining active budget ({rem:.3f}s).",
        ) from exc
    else:
        executor.shutdown(wait=True)

    if timed_out_here or (
        is_execution_cancelled(budget)
        and budget.terminal_reason in {"active_time_exhausted", "cancelled"}
    ):
        record_late_result_discarded(budget)
        raise BudgetExhaustedError(
            budget.terminal_reason or "active_time_exhausted",
            f"Discarded late result after terminal state in '{stage}'.",
        )
    _raise_if_overrun_or_late(
        budget,
        stage=stage,
        is_remote_provider=is_remote_provider,
        clock=clock,
    )
    return result


async def arun_with_budget_deadline(
    budget: AnalysisQueryBudget | None,
    *,
    stage: str,
    coro_factory: Callable[[], Awaitable[T]] | None = None,
    sync_fn: Callable[[], T] | None = None,
    is_remote_provider: bool = False,
    clock: BudgetClock | None = None,
) -> T:
    """Execute async coroutine or threaded sync call under strict budget deadline & late-discard."""
    if budget is None:
        if coro_factory is not None:
            return await coro_factory()
        assert sync_fn is not None
        return await asyncio.to_thread(sync_fn)

    rem = remaining_active_seconds(budget, clock=clock)
    if rem <= MIN_EXECUTION_HEADROOM_SECONDS or is_execution_cancelled(budget):
        raise BudgetExhaustedError(
            budget.terminal_reason or "active_time_exhausted",
            f"Budget exhausted before stage '{stage}'.",
        )

    if sync_fn is not None:
        worker_done = threading.Event()
        token = get_cancellation_token(budget.execution_id)
        timed_out_here = False

        def _guarded_sync() -> T:
            try:
                res = sync_fn()
                if timed_out_here or (
                    (token.is_cancelled or budget.is_terminal)
                    and budget.terminal_reason != "cleanup_incomplete"
                ):
                    record_late_result_discarded(budget)
                    raise BudgetExhaustedError(
                        budget.terminal_reason or "active_time_exhausted",
                        f"Discarded late sync result from stage '{stage}'.",
                    )
                _raise_if_overrun_or_late(
                    budget,
                    stage=stage,
                    is_remote_provider=is_remote_provider,
                    clock=clock,
                )
                return res
            finally:
                worker_done.set()

        task: asyncio.Task[T] = asyncio.create_task(asyncio.to_thread(_guarded_sync))
        task.add_done_callback(
            lambda done_t: done_t.exception() if not done_t.cancelled() else None
        )
        try:
            result = await asyncio.wait_for(asyncio.shield(task), timeout=rem)
        except TimeoutError as exc:
            timed_out_here = True
            _mark_detached_session_execution(budget, "execution_detached")
            cancel_execution(
                budget,
                "active_time_exhausted",
                f"Stage '{stage}' exceeded remaining active budget ({rem:.3f}s).",
                clock=clock,
            )
            record_cancellation_event(
                budget,
                stage=stage,
                target="llm_provider" if is_remote_provider else "sync_worker",
                local_worker_state=(
                    "stopped" if worker_done.is_set() else "still_running_detached"
                ),
                remote_compute_state=(
                    "remote_cancellation_unknown"
                    if is_remote_provider
                    else "not_applicable"
                ),
                detail=f"Client stopped waiting after {rem:.3f}s.",
            )
            raise BudgetExhaustedError(
                "active_time_exhausted",
                f"Stage '{stage}' stopped waiting after remaining active budget ({rem:.3f}s).",
            ) from exc
        if timed_out_here or (
            is_execution_cancelled(budget)
            and budget.terminal_reason in {"active_time_exhausted", "cancelled"}
        ):
            record_late_result_discarded(budget)
            raise BudgetExhaustedError(
                budget.terminal_reason or "active_time_exhausted",
                f"Discarded late result after terminal state in '{stage}'.",
            )
        _raise_if_overrun_or_late(
            budget,
            stage=stage,
            is_remote_provider=is_remote_provider,
            clock=clock,
        )
        return result

    assert coro_factory is not None
    try:
        result = await asyncio.wait_for(coro_factory(), timeout=rem)
    except TimeoutError as exc:
        cancel_execution(
            budget,
            "active_time_exhausted",
            f"Async stage '{stage}' exceeded remaining active budget ({rem:.3f}s).",
            clock=clock,
        )
        record_cancellation_event(
            budget,
            stage=stage,
            target="llm_provider" if is_remote_provider else "sync_worker",
            local_worker_state="stopped",
            remote_compute_state=(
                "remote_cancellation_unknown" if is_remote_provider else "not_applicable"
            ),
            detail=f"Asyncio client stopped waiting after {rem:.3f}s.",
        )
        raise BudgetExhaustedError(
            "active_time_exhausted",
            f"Async stage '{stage}' exceeded remaining active budget.",
        ) from exc
    if is_execution_cancelled(budget) and budget.terminal_reason in {
        "active_time_exhausted",
        "cancelled",
        "cleanup_incomplete",
    }:
        record_late_result_discarded(budget)
        raise BudgetExhaustedError(
            budget.terminal_reason or "active_time_exhausted",
            f"Discarded late async result in '{stage}'.",
        )
    _raise_if_overrun_or_late(
        budget,
        stage=stage,
        is_remote_provider=is_remote_provider,
        clock=clock,
    )
    return result


def summarize_query_budget(budget: AnalysisQueryBudget | None) -> dict[str, Any] | None:
    """Produce a safe, JSON-serializable summary for trace/metadata persistence (no raw SQL)."""
    if budget is None:
        return None
    with _budget_lock(budget.execution_id):
        elapsed = current_elapsed_active_seconds(budget)
        waiting = budget.waiting_approval_seconds
        if budget.is_paused_waiting_approval and budget.paused_at_wall_epoch is not None:
            waiting += max(0.0, _clock().wall_time() - budget.paused_at_wall_epoch)
        return {
            "budget_version": budget.budget_version,
            "execution_id": budget.execution_id,
            "execution_scope": budget.execution_scope,
            "session_id": budget.session_id,
            "turn_id": budget.turn_id,
            "sql_run_id": budget.sql_run_id,
            "limits": {
                "max_tasks": budget.max_tasks,
                "max_sql_dispatches": budget.max_sql_dispatches,
                "max_active_seconds": budget.max_active_seconds,
                "max_retries_per_task": budget.max_retries_per_task,
            },
            "counters": {
                "tasks_used": len(budget.task_ids),
                "sql_dispatched_count": budget.sql_dispatched_count,
                "occupied_sql_slots": occupied_sql_slots(budget),
                "task_generation_counts": dict(budget.task_generation_counts),
                "task_retry_counts": dict(budget.task_retry_counts),
                "explain_probe_count": len(budget.explain_probes),
                "late_results_discarded": budget.late_results_discarded,
            },
            "timing": {
                "elapsed_active_ms": round(elapsed * 1000.0, 2),
                "waiting_approval_ms": round(waiting * 1000.0, 2),
                "remaining_active_ms": round(
                    max(0.0, budget.max_active_seconds - elapsed) * 1000.0, 2
                ),
                "is_paused_waiting_approval": budget.is_paused_waiting_approval,
            },
            "binding": budget.binding.model_dump(mode="json"),
            "attempts": [a.model_dump(mode="json") for a in budget.attempts],
            "explain_probes": [p.model_dump(mode="json") for p in budget.explain_probes],
            "cancellation_events": [
                e.model_dump(mode="json") for e in budget.cancellation_events
            ],
            "is_terminal": budget.is_terminal,
            "terminal_reason": budget.terminal_reason,
            "stopped_reason": budget.stopped_reason,
            "terminal_detail": budget.terminal_detail,
        }


def execute_budgeted_verification_query(
    budget: AnalysisQueryBudget,
    *,
    sql: str,
    user_context: UserContext,
    task_id: str,
    plan_id: str | None = None,
    question: str | None = None,
    kind: Literal["verification", "probe"] = "verification",
    expected_source_identity: dict[str, Any] | None = None,
    expected_snapshot: dict[str, Any] | None = None,
    control_graph: Any | None = None,
) -> dict[str, Any]:
    """G4 Handoff API: dispatch a verification/probe SQL query inside the turn's shared budget."""
    if budget is None or not isinstance(budget, AnalysisQueryBudget):
        raise ValueError("G4 verification caller must pass an active AnalysisQueryBudget.")
    if budget.session_id != user_context.session_id or (
        budget.owner_user_id is not None and budget.owner_user_id != user_context.user_id
    ):
        raise BudgetExhaustedError(
            "binding_invalidated",
            "Verification caller identity does not match budget owner/session.",
        )
    role_val = (
        user_context.role.value
        if hasattr(user_context.role, "value")
        else str(user_context.role)
    )
    if budget.binding.role is not None and budget.binding.role != role_val:
        raise BudgetExhaustedError(
            "binding_invalidated",
            "Current user role does not match budget binding.",
        )

    attempt, deny_reason = reserve_sql_attempt(
        budget,
        plan_id=plan_id,
        task_id=task_id,
        kind=kind,
        sql=sql,
    )
    if attempt is None:
        return {
            "is_valid": False,
            "status": "TIMEOUT" if deny_reason == "active_time_exhausted" else "BLOCKED_COST",
            "error_type": (deny_reason or "sql_budget_exhausted").upper(),
            "error_message": f"Không thể thực thi truy vấn xác minh do giới hạn ngân sách ({deny_reason}).",
            "budget_terminal_reason": deny_reason,
            "attempt_id": None,
            "data": None,
            "columns": None,
            "row_count": 0,
            "tables_used": [],
            "columns_used": [],
            "bytes_scanned": 0,
            "execution_time_ms": 0.0,
        }

    from src.agents.control_pipeline import run_control_pipeline

    output = run_control_pipeline(
        graph=control_graph,
        sql=sql,
        user_context=user_context,
        session_id=user_context.session_id,
        thread_id=f"{user_context.session_id}:{kind}:{attempt.attempt_id}",
        question=question,
        defer_hitl=True,
        skip_diagnostics=True,
        expected_source_identity=expected_source_identity,
        expected_snapshot=expected_snapshot,
        query_budget=budget,
        attempt_id=attempt.attempt_id,
        analysis_plan_id=plan_id,
        analysis_task_id=task_id,
        skip_semantic_validation=True,
    )
    if attempt.status == "reserved":
        release_sql_attempt(
            budget,
            attempt.attempt_id,
            reason=str(output.get("error_type") or output.get("status") or "not_dispatched"),
            rejected_before_dispatch=True,
        )
    return {**output, "attempt_id": attempt.attempt_id}


async def aexecute_budgeted_verification_query(
    budget: AnalysisQueryBudget,
    **kwargs: Any,
) -> dict[str, Any]:
    """Async G4 Handoff API sharing the exact turn budget and deadline."""
    return await arun_with_budget_deadline(
        budget,
        stage=f"g4_{kwargs.get('kind', 'verification')}",
        sync_fn=lambda: execute_budgeted_verification_query(budget, **kwargs),
    )


__all__ = [
    "HARD_MAX_ACTIVE_SECONDS",
    "HARD_MAX_RETRIES_PER_TASK",
    "HARD_MAX_SQL_DISPATCHES",
    "HARD_MAX_TASKS",
    "BudgetClock",
    "BudgetExhaustedError",
    "ExecutionCancellationToken",
    "aexecute_budgeted_verification_query",
    "arun_with_budget_deadline",
    "begin_sql_generation",
    "bind_budget_clock",
    "bind_query_budget",
    "can_run_explain_probe",
    "cancel_execution",
    "close_query_budget",
    "commit_sql_dispatch",
    "complete_sql_attempt",
    "compute_provider_call_params",
    "compute_warehouse_query_timeout",
    "create_query_budget",
    "current_elapsed_active_seconds",
    "dispatched_sql_count",
    "execute_budgeted_verification_query",
    "get_active_query_budget",
    "get_cancellation_token",
    "is_execution_cancelled",
    "is_non_retryable_policy_violation",
    "mark_attempt_waiting_approval",
    "occupied_sql_slots",
    "pause_for_approval",
    "record_cancellation_event",
    "record_explain_probe",
    "record_late_result_discarded",
    "record_pre_dispatch_rejection",
    "release_sql_attempt",
    "remaining_active_seconds",
    "reserve_sql_attempt",
    "reserve_task",
    "reset_budget_clock",
    "reset_query_budget",
    "resume_from_approval",
    "sha256_sql",
    "summarize_query_budget",
]
