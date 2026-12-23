"""Fail-closed RBAC projection for persisted analysis results and replay paths."""

from __future__ import annotations

import copy
from typing import Any
from uuid import UUID

from pydantic import ValidationError

from src.agents.analytics.query_budget import sha256_sql
from src.models.analysis import AnalysisContext, AnalysisIntentDraft
from src.models.api_schemas import ApprovalResponse, QueryResponse
from src.models.rbac import (
    DEFAULT_DENIED_COLUMNS,
    UserContext,
    UserRole,
    get_role_permissions,
)
from src.utils.ast_sanitizer import sanitize_and_validate_sql
from src.utils.rbac_enforcer import enforce_rbac_policy
from src.utils.verification_provenance import (
    derived_period_table_is_bound,
    verification_facts_are_bound,
)

RESTRICTED_PROJECTION_MESSAGE = (
    "Kết quả của lượt phân tích này chứa thông tin vượt quyền truy cập hiện tại "
    "của bạn và đã được ẩn theo chính sách phân quyền."
)
SAFE_RESTRICTED_FAILURE_MESSAGE = "Lỗi khi thực thi truy vấn sau xác nhận."
_SAFE_INVALIDATION_REASONS = frozenset(
    {
        "APPROVAL_OWNER_MISMATCH",
        "APPROVED_SQL_CHANGED",
        "APPROVAL_SNAPSHOT_INVALID",
        "AST_VALIDATION_ERROR",
        "ATTEMPT_RESERVATION_INVALID",
        "BLOCKED_RBAC",
        "CONTEXT_HASH_MISMATCH",
        "CONTEXT_RBAC_DENIED",
        "CONTEXT_SNAPSHOT_INVALID",
        "LEGACY_BUDGET_UNVERIFIED",
        "PRIOR_ARTIFACT_PROVENANCE_MISSING",
        "ROLE_RBAC_CHANGED",
        "approval_context_invalid",
        "approval_snapshot_invalid",
        "approval_source_provenance_conflict",
        "approval_source_provenance_invalid",
        "approval_source_provenance_missing",
        "metric_version_mismatch",
        "metric_versions_missing",
        "previous_source_untrusted",
        "source_file_identity_unverified",
        "source_file_replaced",
        "source_generation_mismatch",
        "source_id_missing",
        "source_id_mismatch",
        "source_snapshot_mismatch",
        "source_snapshot_missing",
        "source_unreadable",
        "source_untrusted",
    }
)


def strip_internal_metadata(metadata: dict[str, Any] | None) -> dict[str, Any] | None:
    """Remove private internal keys (`_*`) and `session_token` from metadata."""
    if metadata is None:
        return None
    cleaned: dict[str, Any] = {}
    for key, value in metadata.items():
        if key == "session_token" or str(key).startswith("_"):
            continue
        if key == "metadata" and isinstance(value, dict):
            cleaned[key] = strip_internal_metadata(value)
        elif key == "analysis_context" and isinstance(value, dict):
            cleaned[key] = copy.deepcopy(value)
        else:
            cleaned[key] = copy.deepcopy(value)
    return cleaned


def _effective_user_context(user_context: UserContext) -> UserContext:
    default_tables, default_denied = get_role_permissions(user_context.role)
    allowed_tables = (
        set(user_context.allowed_tables)
        if user_context.allowed_tables
        else default_tables
    )
    if user_context.role == UserRole.ADMIN:
        denied_columns = set(user_context.denied_columns)
    else:
        denied_columns = set(user_context.denied_columns) or set(
            DEFAULT_DENIED_COLUMNS.get(user_context.role, default_denied)
        )
    return user_context.model_copy(
        update={"allowed_tables": allowed_tables, "denied_columns": denied_columns}
    )


def _extract_sql_candidates(payload: dict[str, Any]) -> list[str]:
    sqls: list[str] = []
    seen: set[str] = set()

    def _add(candidate: Any) -> None:
        if isinstance(candidate, str) and candidate.strip():
            norm = candidate.strip()
            if norm not in seen:
                seen.add(norm)
                sqls.append(norm)

    _add(payload.get("sql"))
    approval = payload.get("approval")
    if isinstance(approval, dict):
        _add(approval.get("sql_preview"))
        _add(approval.get("sql"))
    pkg = payload.get("response_package")
    if isinstance(pkg, dict):
        for bucket in ("executed_queries", "artifacts"):
            for item in pkg.get(bucket) or []:
                if isinstance(item, dict):
                    _add(item.get("sql"))
                    _add(item.get("supporting_sql"))
    bundle = payload.get("artifact_bundle")
    if isinstance(bundle, dict):
        for item in bundle.get("executed_artifacts") or []:
            if isinstance(item, dict):
                _add(item.get("sql"))
    for bucket in ("artifacts", "output_artifacts", "tasks"):
        for item in payload.get(bucket) or []:
            if isinstance(item, dict):
                _add(item.get("sql"))
                _add(item.get("supporting_sql"))
                nested = item.get("query_artifact")
                if isinstance(nested, dict):
                    _add(nested.get("sql"))
    return sqls


def _extract_analysis_context_candidates(payload: dict[str, Any]) -> list[Any]:
    """Collect every non-None analysis_context entry from top-level and nested metadata."""
    candidates: list[Any] = []
    if payload.get("analysis_context") is not None:
        candidates.append(payload.get("analysis_context"))
    nested_meta = payload.get("metadata")
    if (
        isinstance(nested_meta, dict)
        and nested_meta.get("analysis_context") is not None
    ):
        candidates.append(nested_meta.get("analysis_context"))
    return candidates


def _extract_pending_clarification_candidates(payload: dict[str, Any]) -> list[Any]:
    candidates: list[Any] = []
    if payload.get("_pending_clarification") is not None:
        candidates.append(payload.get("_pending_clarification"))
    nested_meta = payload.get("metadata")
    if (
        isinstance(nested_meta, dict)
        and nested_meta.get("_pending_clarification") is not None
    ):
        candidates.append(nested_meta.get("_pending_clarification"))
    return candidates


def _validate_analysis_context_rbac(
    ctx_dict: dict[str, Any],
    effective_ctx: UserContext,
) -> tuple[bool, str | None]:
    from src.agents.analytics.intent import (
        _revalidate_inherited_context,
        build_default_resolver_catalog,
    )

    try:
        ctx = AnalysisContext.model_validate(ctx_dict)
    except ValidationError:
        return False, "INVALID_ANALYSIS_CONTEXT"

    reason, detail = _revalidate_inherited_context(
        ctx,
        build_default_resolver_catalog(),
        allowed_tables=effective_ctx.allowed_tables,
        denied_columns=effective_ctx.denied_columns,
    )
    if reason is not None:
        detail_lower = (detail or "").lower()
        if (
            reason == "inherited_scope_access_denied"
            or "permission" in detail_lower
            or "denied" in detail_lower
        ):
            return False, "UNAUTHORIZED_ACCESS"
        return False, reason
    return True, None


def _validate_pending_clarification_rbac(
    raw_pc: Any,
    effective_ctx: UserContext,
) -> tuple[bool, str | None]:
    from src.api.analysis_context import (
        PendingClarificationState,
        is_pending_draft_allowed_for_preflight,
    )

    if not isinstance(raw_pc, dict):
        return False, "INVALID_PENDING_CLARIFICATION"
    raw_draft = raw_pc.get("draft")
    if raw_draft is None:
        return True, None
    if not isinstance(raw_draft, dict):
        return False, "INVALID_PENDING_CLARIFICATION"
    try:
        draft = AnalysisIntentDraft.model_validate(raw_draft)
    except ValidationError:
        return False, "INVALID_PENDING_CLARIFICATION"

    pc_state = PendingClarificationState(
        turn_id=str(raw_pc.get("turn_id") or "pending"),
        original_question=str(raw_pc.get("original_question") or ""),
        clarification_question=str(raw_pc.get("clarification_question") or ""),
        draft=draft,
    )
    if not is_pending_draft_allowed_for_preflight(
        pc_state,
        all_reusable_turns={},
        user_context=effective_ctx,
        source_identity=None,
    ):
        return False, "UNAUTHORIZED_ACCESS"
    return True, None


def _has_warehouse_data_fields(payload: dict[str, Any]) -> bool:
    if payload.get("data") is not None:
        return True
    if payload.get("columns"):
        return True
    for key in ("recharts_config", "visualization", "approval"):
        if payload.get(key) not in (None, [], {}, False):
            return True
    if payload.get("artifact_bundle") is not None:
        return True
    if payload.get("estimated_cost_bytes") is not None:
        return True
    for art in payload.get("artifacts") or []:
        if isinstance(art, dict) and (art.get("data") is not None or art.get("sql")):
            return True
    for item in payload.get("output_artifacts") or []:
        if isinstance(item, dict) and (
            item.get("type") in {"kpi", "table", "chart"}
            or item.get("rows") is not None
            or item.get("data") is not None
        ):
            return True
    pkg = payload.get("response_package")
    if isinstance(pkg, dict):
        if pkg.get("executed_queries"):
            return True
        for item in pkg.get("artifacts") or []:
            if isinstance(item, dict) and item.get("type") in {"kpi", "table", "chart"}:
                return True
    return False


def _dict_items(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _result_query_map(payload: dict[str, Any]) -> dict[str, set[str]]:
    """Map server-issued task IDs to the SQL that produced their result."""
    result: dict[str, set[str]] = {}

    def _add(item: Any, *, package_query: bool = False) -> None:
        if not isinstance(item, dict):
            return
        task_id = item.get("task_id")
        sql = item.get("sql")
        status = str(item.get("status") or "").upper()
        if (
            isinstance(task_id, str)
            and task_id
            and isinstance(sql, str)
            and sql.strip()
            and (package_query or status in {"", "SUCCESS"})
        ):
            result.setdefault(task_id, set()).add(sql.strip())

    pkg = payload.get("response_package")
    if isinstance(pkg, dict):
        for query in _dict_items(pkg.get("executed_queries")):
            _add(query, package_query=True)
    for query in _dict_items(payload.get("artifacts")):
        _add(query)
    return result


def _verification_fact_map(payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
    candidates: list[Any] = [payload.get("verification")]
    nested_meta = payload.get("metadata")
    if isinstance(nested_meta, dict):
        candidates.append(nested_meta.get("verification"))
    pkg = payload.get("response_package")
    if isinstance(pkg, dict):
        candidates.append(pkg.get("verification"))
    facts: dict[str, dict[str, Any]] = {}
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        for fact in _dict_items(candidate.get("facts")):
            fact_id = fact.get("fact_id")
            if isinstance(fact_id, str) and fact_id:
                facts[fact_id] = fact
    return facts


def _verification_has_unbound_facts(payload: dict[str, Any]) -> bool:
    metadata = payload.get("metadata")
    package = payload.get("response_package")
    candidates = [
        payload.get("verification"),
        metadata.get("verification") if isinstance(metadata, dict) else None,
        package.get("verification") if isinstance(package, dict) else None,
    ]
    return any(
        not verification_facts_are_bound(candidate, payload.get("artifacts"))
        for candidate in candidates
    )


def _artifact_has_query_provenance(
    artifact: dict[str, Any],
    query_map: dict[str, set[str]],
    fact_map: dict[str, dict[str, Any]],
) -> bool:
    if artifact.get("derivation_proof") is not None:
        return (
            artifact.get("type") == "table"
            and derived_period_table_is_bound(artifact, query_map, fact_map)
        )
    task_id = artifact.get("task_id")
    if isinstance(task_id, str) and task_id in query_map:
        return True

    if str(artifact.get("type") or "").lower() == "kpi":
        fact_id = artifact.get("fact_id")
        fact = fact_map.get(str(fact_id)) if fact_id is not None else None
        if fact and str(fact.get("verdict") or "").lower() == "verified":
            fact_task_id = fact.get("task_id")
            if isinstance(fact_task_id, str) and fact_task_id in query_map:
                return True
    if str(artifact.get("type") or "").lower() == "evidence":
        supporting_sql = artifact.get("supporting_sql")
        if isinstance(supporting_sql, str) and supporting_sql.strip():
            if isinstance(task_id, str):
                return supporting_sql.strip() in query_map.get(task_id, set())
            return False
    return False


def _has_result_content(value: Any) -> bool:
    return value is not None and (not isinstance(value, (dict, list, tuple, str)) or bool(value))


def _has_unbound_result_artifacts(payload: dict[str, Any]) -> bool:
    """Reject result data that is not tied to the SQL task that produced it."""
    # ArtifactBundle predates task-level result bindings. Treat its hydrated rows as
    # protected for non-admin reads, even if another safe SQL happens to be present.
    if payload.get("artifact_bundle") is not None:
        return True
    nested_meta = payload.get("metadata")
    if isinstance(nested_meta, dict) and any(
        nested_meta.get(key) is not None
        for key in (
            "artifact_bundle",
            "response_package",
            "output_artifacts",
            "artifacts",
            "data",
        )
    ):
        return True

    if payload.get("data") is not None and not (
        isinstance(payload.get("sql"), str) and payload["sql"].strip()
    ):
        return True

    for artifact in _dict_items(payload.get("artifacts")):
        has_result = any(
            _has_result_content(artifact.get(key))
            for key in ("data", "rows", "sample_values")
        )
        if has_result and not (
            isinstance(artifact.get("sql"), str) and artifact["sql"].strip()
        ):
            return True
        if has_result and str(artifact.get("status") or "").upper() not in {
            "",
            "SUCCESS",
        }:
            return True

    for task in _dict_items(payload.get("tasks")):
        has_result = any(
            _has_result_content(task.get(key))
            for key in ("data", "rows", "sample_values")
        )
        if has_result and not (
            isinstance(task.get("sql"), str) and task["sql"].strip()
        ):
            return True
        nested = task.get("query_artifact")
        if nested is not None:
            if not isinstance(nested, dict) or nested.get("task_id") != task.get("task_id"):
                return True
            matches = [item for item in _dict_items(payload.get("artifacts")) if item == nested]
            if len(matches) != 1 or not isinstance(nested.get("sql"), str) or not nested["sql"].strip():
                return True
            if "sql_hash" in nested and nested["sql_hash"] != sha256_sql(nested["sql"]):
                return True
            if any(_has_result_content(nested.get(key)) for key in ("data", "rows", "sample_values")) and (
                nested.get("status") != "SUCCESS" or not nested.get("attempt_id")
            ):
                return True

    query_map = _result_query_map(payload)
    fact_map = _verification_fact_map(payload)
    pkg = payload.get("response_package")
    package_artifacts = (
        _dict_items(pkg.get("artifacts")) if isinstance(pkg, dict) else []
    )
    output_artifacts = _dict_items(payload.get("output_artifacts"))
    for artifact in [*package_artifacts, *output_artifacts]:
        artifact_type = str(artifact.get("type") or "").lower()
        has_result = (
            artifact_type in {"kpi", "table", "chart", "file"}
            or artifact.get("rows") is not None
            or artifact.get("data") is not None
            or artifact.get("sample_values") is not None
        )
        if has_result and not _artifact_has_query_provenance(
            artifact, query_map, fact_map
        ):
            return True
    return False


def _is_explicit_non_sql_turn(
    payload: dict[str, Any], *, status: str | None = None
) -> bool:
    if payload.get("intent") == "CONVERSATION":
        return True
    effective_status = str(status or payload.get("status") or "").upper()
    response_type = str(payload.get("response_type") or "").lower()
    if (
        effective_status == "CLARIFICATION_REQUIRED"
        and response_type == "clarify"
        and (payload.get("clarification_question") or payload.get("is_ambiguous"))
    ):
        return True
    if response_type == "blocked" and (
        payload.get("safety_category") or payload.get("refusal_reason")
    ):
        return True
    if effective_status == "PARTIAL" and response_type == "insufficient_data":
        return True
    nested_meta = payload.get("metadata")
    if isinstance(nested_meta, dict) and nested_meta.get("interaction_kind") in {
        "greeting",
        "metadata_question",
    }:
        return True
    if (
        isinstance(nested_meta, dict)
        and str(nested_meta.get("response_type") or "").lower() == "insufficient_data"
    ):
        return True
    if (
        isinstance(nested_meta, dict)
        and str(nested_meta.get("response_type") or "").lower() == "clarify"
        and (
            nested_meta.get("clarification_question") or nested_meta.get("is_ambiguous")
        )
    ):
        return True
    return payload.get("interaction_kind") in {"greeting", "metadata_question"}


def _has_trace_events(payload: dict[str, Any]) -> bool:
    events = payload.get("trace_events")
    return isinstance(events, list) and bool(events)


def _verification_references_denied_column(
    payload: dict[str, Any],
    denied_columns: set[str],
) -> bool:
    denied_lower = {c.strip().lower() for c in denied_columns}
    denied_short = {c.split(".")[-1] for c in denied_lower}
    nested_meta = payload.get("metadata")
    candidates = [
        payload.get("verification"),
        nested_meta.get("verification") if isinstance(nested_meta, dict) else None,
        (payload.get("response_package") or {}).get("verification")
        if isinstance(payload.get("response_package"), dict)
        else None,
    ]
    for ver in candidates:
        if not isinstance(ver, dict):
            continue
        for fact in ver.get("facts") or []:
            if not isinstance(fact, dict):
                continue
            measure = str(fact.get("metric_or_measure") or "").strip().lower()
            if measure in denied_lower or measure in denied_short:
                return True
            ek = fact.get("entity_key")
            if isinstance(ek, dict):
                for key, val in ek.items():
                    kl = str(key).strip().lower()
                    if (
                        kl in denied_lower
                        or kl in denied_short
                        or kl.split(".")[-1] in denied_short
                    ):
                        return True
                    if isinstance(val, str):
                        vl = val.strip().lower()
                        if (
                            vl in denied_lower
                            or vl in denied_short
                            or vl.split(".")[-1] in denied_short
                        ):
                            return True
    return False


def check_payload_projection_access(
    payload: dict[str, Any],
    user_context: UserContext,
    *,
    status: str | None = None,
) -> tuple[bool, str | None]:
    """Return `(is_allowed, deny_reason)` for viewing a stored turn payload."""
    effective_ctx = _effective_user_context(user_context)
    if effective_ctx.role == UserRole.ADMIN and not effective_ctx.denied_columns:
        return True, None

    effective_status = str(status or payload.get("status") or "").upper()
    ctx_candidates = _extract_analysis_context_candidates(payload)
    for raw_ctx in ctx_candidates:
        if not isinstance(raw_ctx, dict):
            return False, "INVALID_ANALYSIS_CONTEXT"
        ctx_ok, ctx_reason = _validate_analysis_context_rbac(raw_ctx, effective_ctx)
        if not ctx_ok:
            return False, ctx_reason

    if effective_ctx.denied_columns and _verification_references_denied_column(
        payload, effective_ctx.denied_columns
    ):
        return False, "UNAUTHORIZED_ACCESS"

    for raw_pc in _extract_pending_clarification_candidates(payload):
        pc_ok, pc_reason = _validate_pending_clarification_rbac(raw_pc, effective_ctx)
        if not pc_ok:
            return False, pc_reason

    sqls = _extract_sql_candidates(payload)
    has_data = _has_warehouse_data_fields(payload)

    has_trace = _has_trace_events(payload)
    explicit_non_sql = _is_explicit_non_sql_turn(payload, status=effective_status)
    if _has_unbound_result_artifacts(payload) or _verification_has_unbound_facts(payload):
        return False, "UNVERIFIED_ARTIFACT_PROVENANCE"
    if explicit_non_sql and not sqls and not has_data and not has_trace:
        return True, None
    for sql in sqls:
        ast_res = sanitize_and_validate_sql(sql)
        if not ast_res.is_valid:
            return False, ast_res.error_type or "AST_VALIDATION_ERROR"
        rbac_res = enforce_rbac_policy(
            tables_used=ast_res.tables_used,
            columns_used=ast_res.columns_used,
            user_context=effective_ctx,
            has_star=ast_res.has_star,
        )
        if not rbac_res.is_allowed:
            return False, rbac_res.error_type or "UNAUTHORIZED_ACCESS"

    if not sqls:
        return False, "LEGACY_UNVERIFIED_PROVENANCE"

    return True, None


def _created_by_privileged_role(payload: dict[str, Any]) -> bool:
    if str(payload.get("created_by_role") or "").lower() == "admin":
        return True
    nested_meta = payload.get("metadata")
    if (
        isinstance(nested_meta, dict)
        and str(nested_meta.get("created_by_role") or "").lower() == "admin"
    ):
        return True
    return bool(payload.get("_legacy_protected"))


def redact_restricted_payload(payload: dict[str, Any], reason: str) -> dict[str, Any]:
    """Return a fail-closed copy of a persisted payload with protected content removed."""
    # Turn identity is part of the response envelope, including on restricted
    # reads. Only retain a UUID, never arbitrary text from legacy metadata.
    raw_turn_id = payload.get("turn_id")
    try:
        turn_id = str(UUID(raw_turn_id)) if isinstance(raw_turn_id, str) else None
    except ValueError:
        turn_id = None
    status_value = payload.get("status")
    raw_metadata = payload.get("metadata")
    invalidation_reason = (
        raw_metadata.get("invalidation_reason")
        if isinstance(raw_metadata, dict)
        else None
    )
    safe_invalidation_reason = (
        invalidation_reason
        if isinstance(invalidation_reason, str)
        and invalidation_reason in _SAFE_INVALIDATION_REASONS
        else None
    )
    safe_statuses = {
        "COMPLETED",
        "PARTIAL",
        "SUCCESS",
        "CLARIFICATION_REQUIRED",
        "SECURITY_BLOCKED",
        "PENDING_APPROVAL",
        "PROCESSING_APPROVAL",
        "CANCELLED",
        "EXPIRED",
        "ERROR",
    }
    return {
        "session_id": payload.get("session_id")
        if isinstance(payload.get("session_id"), str)
        else "",
        "turn_id": turn_id,
        "status": (
            status_value
            if isinstance(status_value, str) and status_value in safe_statuses
            else "SECURITY_BLOCKED"
        ),
        "question": RESTRICTED_PROJECTION_MESSAGE,
        "final_answer": RESTRICTED_PROJECTION_MESSAGE,
        "row_count": None,
        "sql": None,
        "data": None,
        "columns": None,
        "data_schema_version": None,
        "data_encoding": None,
        "column_types": None,
        "recharts_config": None,
        "insight": None,
        "visualization": None,
        "artifact_bundle": None,
        "response_package": None,
        "output_artifacts": [],
        "artifacts": None,
        "tasks": None,
        "approval": None,
        "approval_id": None,
        "requires_hitl": False,
        "estimated_cost_bytes": None,
        "error": (
            SAFE_RESTRICTED_FAILURE_MESSAGE
            if status_value in {"ERROR", "FAILED"}
            else None
        ),
        "analysis_context": None,
        "verification": None,
        "response_type": "blocked",
        "clarification_question": None,
        "suggested_options": [],
        "trace_events": [],
        "is_safe": False,
        "metadata": {
            "projection_restricted": True,
            "projection_reason": reason,
            **(
                {"invalidation_reason": safe_invalidation_reason}
                if safe_invalidation_reason is not None
                else {}
            ),
        },
    }


def project_stored_payload_for_user(
    payload: dict[str, Any] | None,
    user_context: UserContext,
    *,
    sender: str = "assistant",
    status: str | None = None,
) -> tuple[dict[str, Any] | None, bool]:
    """Project `Message.metadata_json` for `user_context`, returning `(projected, restricted)`."""
    if payload is None:
        if sender != "assistant":
            return None, False
        effective_status = str(status or "").upper()
        return (
            redact_restricted_payload(
                {"status": effective_status}, "LEGACY_UNVERIFIED_PROVENANCE"
            ),
            True,
        )
    if sender != "assistant":
        return strip_internal_metadata(payload), False

    effective_ctx = _effective_user_context(user_context)
    projected_payload = payload
    if effective_ctx.role != UserRole.ADMIN or effective_ctx.denied_columns:
        effective_status = str(status or payload.get("status") or "").upper()
        meta = payload.get("metadata")
        reason = meta.get("invalidation_reason") if isinstance(meta, dict) else None
        if not isinstance(reason, str):
            reason = None
        safe_terminal = (
            effective_status == "EXPIRED"
            or (effective_status == "ERROR" and reason in _SAFE_INVALIDATION_REASONS)
            or (
                effective_status == "ERROR"
                and not _extract_sql_candidates(payload)
                and not _has_warehouse_data_fields(payload)
            )
        )
        if (
            safe_terminal
            and not _extract_sql_candidates(payload)
            and not _has_warehouse_data_fields(payload)
            and not _has_unbound_result_artifacts(payload)
            and not _verification_has_unbound_facts(payload)
        ):
            # Revalidate inherited scope before returning a minimal terminal message.
            # Traces and arbitrary narrative/metadata may contain protected data.
            candidate = {**payload, "intent": "CONVERSATION", "trace_events": []}
            allowed, deny_reason = check_payload_projection_access(
                candidate, user_context, status=effective_status
            )
            if not allowed:
                return redact_restricted_payload(payload, deny_reason or "UNAUTHORIZED_ACCESS"), True
            message = (
                "Cảnh báo đã hết hạn."
                if effective_status == "EXPIRED"
                else "Lượt phân tích chưa hoàn tất. Vui lòng thử lại."
            )
            return {
                **{key: payload[key] for key in ("session_id", "turn_id", "question")
                   if isinstance(payload.get(key), str)},
                "status": effective_status,
                "final_answer": message,
                "error": message if effective_status == "ERROR" else None,
                "metadata": {"invalidation_reason": reason}
                if reason in _SAFE_INVALIDATION_REASONS else {},
            }, False
        if (
            _is_explicit_non_sql_turn(payload, status=effective_status)
            and not _extract_sql_candidates(payload)
            and not _has_warehouse_data_fields(payload)
        ):
            projected_payload = copy.deepcopy(payload)
            projected_payload["trace_events"] = []
            nested_meta = projected_payload.get("metadata")
            if isinstance(nested_meta, dict) and "trace_events" in nested_meta:
                nested_meta["trace_events"] = []

    allowed, reason = check_payload_projection_access(
        projected_payload, user_context, status=status
    )
    if not allowed:
        return redact_restricted_payload(payload, reason or "UNAUTHORIZED_ACCESS"), True
    return strip_internal_metadata(projected_payload), False


def project_query_response_for_user(
    response: QueryResponse,
    user_context: UserContext,
) -> QueryResponse:
    """Apply fail-closed current-role read projection to a `QueryResponse`."""
    dumped = response.model_dump(mode="json", exclude={"session_token"})
    projected, _ = project_stored_payload_for_user(
        dumped,
        user_context,
        sender="assistant",
        status=response.status,
    )
    if projected is None:
        projected = redact_restricted_payload(dumped, "UNAUTHORIZED_ACCESS")
    return QueryResponse.model_validate(projected)


def project_approval_response_for_user(
    response: ApprovalResponse,
    user_context: UserContext,
    *,
    approval: Any | None = None,
) -> ApprovalResponse:
    """Apply fail-closed current-role read projection to an `ApprovalResponse` and its nested `turn`."""
    projected_turn = (
        project_query_response_for_user(response.turn, user_context)
        if response.turn is not None
        else None
    )
    turn_restricted = bool(
        projected_turn is not None
        and isinstance(projected_turn.metadata, dict)
        and projected_turn.metadata.get("projection_restricted")
    )

    synth_payload: dict[str, Any] = {
        "status": projected_turn.status
        if projected_turn is not None
        else response.status,
        "sql": getattr(approval, "sql", None) if approval is not None else None,
        "data": response.data,
        "columns": response.columns,
    }
    snap = getattr(approval, "snapshot", None) if approval is not None else None
    exec_res = (
        getattr(approval, "execution_result", None) if approval is not None else None
    )
    if isinstance(snap, dict):
        if snap.get("analysis_context") is not None:
            synth_payload["analysis_context"] = snap["analysis_context"]
        if isinstance(snap.get("artifacts"), list):
            synth_payload["artifacts"] = list(snap["artifacts"])
    if isinstance(exec_res, dict) and isinstance(exec_res.get("artifact"), dict):
        synth_payload["artifacts"] = [
            *(synth_payload.get("artifacts") or []),
            exec_res["artifact"],
        ]
    if response.turn is not None:
        raw_turn_dump = response.turn.model_dump(mode="json", exclude={"session_token"})
        if not synth_payload.get("sql"):
            synth_payload["sql"] = raw_turn_dump.get("sql")
        if (
            synth_payload.get("analysis_context") is None
            and raw_turn_dump.get("analysis_context") is not None
        ):
            synth_payload["analysis_context"] = raw_turn_dump.get("analysis_context")
        if raw_turn_dump.get("response_package") is not None:
            synth_payload["response_package"] = raw_turn_dump.get("response_package")
        if raw_turn_dump.get("output_artifacts"):
            synth_payload["output_artifacts"] = raw_turn_dump.get("output_artifacts")
        if not synth_payload.get("artifacts") and raw_turn_dump.get("artifacts"):
            synth_payload["artifacts"] = raw_turn_dump.get("artifacts")

    allowed, deny_reason = check_payload_projection_access(
        synth_payload,
        user_context,
        status=str(synth_payload.get("status") or response.status),
    )
    if turn_restricted or not allowed:
        if projected_turn is not None and not turn_restricted:
            projected_turn = QueryResponse.model_validate(
                redact_restricted_payload(
                    projected_turn.model_dump(mode="json", exclude={"session_token"}),
                    deny_reason or "UNAUTHORIZED_ACCESS",
                )
            )
        safe_failure_message = (
            SAFE_RESTRICTED_FAILURE_MESSAGE
            if turn_restricted
            and projected_turn is not None
            and projected_turn.status == "ERROR"
            else RESTRICTED_PROJECTION_MESSAGE
        )
        return response.model_copy(
            update={
                "turn": projected_turn,
                "data": None,
                "columns": None,
                "message": safe_failure_message,
            }
        )
    return response.model_copy(update={"turn": projected_turn})
