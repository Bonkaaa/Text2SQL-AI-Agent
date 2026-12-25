"""Helper chuẩn hóa lắp ráp QueryResponse từ kết quả của Deep Agent Supervisor.

Tái sử dụng chung giữa FastAPI Gateway (/api/v1/query/ask) và CLI Runner (scripts/test_agent.py)
nhằm bảo đảm đồng nhất 100% Output Schema và lưu vết đầy đủ vào tệp trace `query_response.json`.
"""

import json
import re
from typing import Any

from src.agents.supervisor import extract_message_text
from src.models.api_schemas import QueryResponse
from src.models.rbac import UserContext


def _field(obj: Any, key: str) -> Any:
    """Read a field from a dict or model without truthiness fallback."""
    if isinstance(obj, dict):
        return obj.get(key)
    return getattr(obj, key, None)


def assemble_query_response(
    result: dict[str, Any],
    question: str,
    session_id: str,
    elapsed_ms: float,
    user_context: UserContext | None = None,
    session_token: str | None = None,
    pending_since: float | None = None,
) -> QueryResponse:
    """Lắp ráp kết quả của Deep Agent Supervisor thành schema QueryResponse chuẩn.

    Tự động trích xuất các trường:
    - sql (từ result, artifacts hoặc messages)
    - data & columns (từ result, artifacts hoặc messages)
    - recharts_config (từ visualization, artifacts hoặc JSON Markdown block)
    - response_package & output_artifacts (nếu có)
    - pre-flight safety & clarification
    """
    raw_status = str(result.get("status", "COMPLETED")).upper()
    status_str = raw_status

    final_answer = result.get("final_answer")
    if final_answer is not None:
        final_answer = extract_message_text(final_answer)

    messages = result.get("messages", [])
    if not final_answer and messages:
        final_answer = extract_message_text(
            getattr(messages[-1], "content", messages[-1])
        )

    sql = result.get("sql")
    data = result.get("data")
    data_selected = data is not None
    columns = result.get("columns")
    data_schema_version = result.get("data_schema_version") if data_selected else None
    data_encoding = result.get("data_encoding") if data_selected else None
    raw_top_types = result.get("column_types") if data_selected else None
    column_types = (
        dict(raw_top_types)
        if isinstance(raw_top_types, dict)
        and (raw_top_types or data_schema_version is not None)
        else None
    )
    recharts_config = result.get("visualization")
    response_package = result.get("response_package")
    output_artifacts = result.get("output_artifacts")
    artifacts = result.get("artifacts")

    # 1. ƯU TIÊN CAO NHẤT: Trích xuất trực tiếp từ ResponsePackage (Single Source of Truth)
    if response_package:
        pkg_obj = response_package
        if hasattr(pkg_obj, "model_dump"):
            pkg_artifacts = getattr(pkg_obj, "artifacts", [])
            pkg_queries = getattr(pkg_obj, "executed_queries", [])
            pkg_answer = getattr(pkg_obj, "direct_answer", None)
        elif isinstance(pkg_obj, dict):
            pkg_artifacts = pkg_obj.get("artifacts", [])
            pkg_queries = pkg_obj.get("executed_queries", [])
            pkg_answer = pkg_obj.get("direct_answer")
        else:
            pkg_artifacts, pkg_queries, pkg_answer = [], [], None

        if pkg_answer:
            final_answer = pkg_answer

        # Lấy SQL từ executed_queries trong package
        if not sql and pkg_queries and isinstance(pkg_queries, list):
            first_q = pkg_queries[0]
            sql = (
                first_q.get("sql")
                if isinstance(first_q, dict)
                else getattr(first_q, "sql", None)
            )

        # Lấy Chart / Table adapter từ artifacts trong package
        for item in pkg_artifacts:
            item_type = (
                item.get("type")
                if isinstance(item, dict)
                else getattr(item, "type", None)
            )
            if item_type == "chart" and not recharts_config:
                if isinstance(item, dict):
                    recharts_config = {
                        "chart_type": item.get("chart_type", "bar"),
                        "title": item.get("title"),
                        "x_key": item.get("x_key"),
                        "y_keys": item.get("y_keys", []),
                        "series_labels": item.get("series_labels", {}),
                    }
                else:
                    recharts_config = {
                        "chart_type": getattr(item, "chart_type", "bar"),
                        "title": getattr(item, "title", None),
                        "x_key": getattr(item, "x_key", None),
                        "y_keys": getattr(item, "y_keys", []),
                        "series_labels": getattr(item, "series_labels", {}),
                    }
            elif item_type == "table" and not data_selected:
                table_rows = _field(item, "rows")
                if table_rows is not None:
                    data = table_rows
                    columns = _field(item, "columns")
                    data_schema_version = _field(item, "data_schema_version")
                    data_encoding = _field(item, "data_encoding")
                    raw_types = _field(item, "column_types")
                    column_types = (
                        dict(raw_types)
                        if isinstance(raw_types, dict)
                        and (raw_types or data_schema_version is not None)
                        else None
                    )
                    data_selected = True

    # 2. ƯU TIÊN THỨ HAI: Trích xuất từ QueryArtifacts list
    if artifacts and isinstance(artifacts, list):
        ordered_artifacts = [
            *[
                art
                for art in artifacts
                if _field(art, "status") in (None, "SUCCESS")
            ],
            *[
                art
                for art in artifacts
                if _field(art, "status") not in (None, "SUCCESS")
            ],
        ]
        for art in ordered_artifacts:
            if not sql:
                sql = _field(art, "sql")
            if not data_selected:
                art_data = _field(art, "data")
                if art_data is not None:
                    data = art_data
                    columns = _field(art, "columns")
                    data_schema_version = _field(art, "data_schema_version")
                    data_encoding = _field(art, "data_encoding")
                    art_types = _field(art, "column_types")
                    column_types = (
                        dict(art_types)
                        if isinstance(art_types, dict)
                        and (art_types or data_schema_version is not None)
                        else None
                    )
                    data_selected = True
                elif not columns:
                    columns = _field(art, "columns")
            if sql and data_selected:
                break

    # 3. FALLBACK CỐI CÙNG (Chỉ kích hoạt khi không có ResponsePackage và không có QueryArtifacts)
    if not recharts_config and final_answer:
        json_matches = re.findall(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", final_answer)
        for jm in json_matches:
            try:
                pj = json.loads(jm)
                if isinstance(pj, dict):
                    if "recharts_config" in pj and isinstance(
                        pj["recharts_config"], dict
                    ):
                        recharts_config = pj["recharts_config"]
                        if "chart_type" in pj and "chart_type" not in recharts_config:
                            recharts_config["chart_type"] = pj["chart_type"]
                        break
                    elif "chart_type" in pj or "x_key" in pj:
                        recharts_config = pj
                        break
            except (json.JSONDecodeError, ValueError):
                continue

    if not sql and messages:
        for msg in reversed(messages):
            c_text = str(getattr(msg, "content", ""))
            sql_match = re.search(
                r"-\s*Câu lệnh đã chạy:\s*(SELECT[\s\S]+?)(?:\n-|\Z)",
                c_text,
                re.IGNORECASE,
            )
            if sql_match:
                sql = sql_match.group(1).strip()
                break
            sql_block = re.search(
                r"```sql\s*(SELECT[\s\S]+?)\s*```", c_text, re.IGNORECASE
            )
            if sql_block:
                sql = sql_block.group(1).strip()
                break

    if not data_selected and messages:
        for msg in reversed(messages):
            c_text = str(getattr(msg, "content", ""))
            data_match = re.search(r"-\s*Dữ liệu mẫu thực tế:\s*(\[[\s\S]+?\])", c_text)
            if data_match:
                try:
                    parsed_sample = json.loads(data_match.group(1))
                    if isinstance(parsed_sample, list) and parsed_sample:
                        data = parsed_sample
                        if not columns and isinstance(data[0], dict):
                            columns = list(data[0].keys())
                    break
                except (json.JSONDecodeError, ValueError):
                    pass

    # 5. Kiểm tra trạng thái tạm dừng chờ duyệt HITL (PendingApprovalStore)
    from src.agents.control_pipeline.pending_store import get_pending_approval

    pending_app = (
        get_pending_approval(session_id)
        if pending_since is None
        else (get_pending_approval(session_id, status="PENDING"))
    )
    if (
        pending_app
        and pending_since is not None
        and pending_app.created_at < pending_since
    ):
        pending_app = None
    requires_hitl = (
        (status_str == "PENDING_APPROVAL")
        or bool(result.get("hitl_required", False))
        or (pending_app is not None)
    )
    estimated_cost_bytes = result.get("estimated_cost_bytes")
    if pending_app:
        status_str = "PENDING_APPROVAL"
        if not estimated_cost_bytes:
            estimated_cost_bytes = pending_app.estimated_bytes
        if not sql:
            sql = pending_app.sql

    if not requires_hitl and messages and pending_since is None:
        for msg in reversed(messages):
            c_text = str(getattr(msg, "content", ""))
            if (
                "BLOCKED_HITL" in c_text
                or "HITL Required" in c_text
                or "TẠM DỪNG CHỜ PHÊ DUYỆT" in c_text
            ):
                requires_hitl = True
                status_str = "PENDING_APPROVAL"
                cost_m = re.search(r"Dung lượng quét ước tính:\s*(\d+)", c_text)
                if cost_m:
                    estimated_cost_bytes = int(cost_m.group(1))
                sql_m = re.search(
                    r"-\s*Câu lệnh:\s*(SELECT[\s\S]+?)(?:\n-|\Z)", c_text, re.IGNORECASE
                )
                if sql_m and not sql:
                    sql = sql_m.group(1).strip()
                break

    # 6. Serialize ResponsePackage và AnalysisPlan tasks
    pkg_dump = None
    if response_package:
        if hasattr(response_package, "model_dump"):
            pkg_dump = response_package.model_dump()
        elif isinstance(response_package, dict):
            pkg_dump = response_package

    if not output_artifacts and pkg_dump and "artifacts" in pkg_dump:
        output_artifacts = pkg_dump["artifacts"]

    plan = result.get("plan")
    tasks_dump = None
    if plan and hasattr(plan, "tasks"):
        tasks_dump = [
            {
                "task_id": t.task_id,
                "description": t.description,
                "status": t.status,
            }
            for t in plan.tasks
        ]
    elif result.get("tasks"):
        tasks_dump = result.get("tasks")

    # 7. An ninh và Hardcoded Refusal
    is_safe = result.get("is_safe", True)
    safety_category = result.get("safety_category")
    refusal_reason = result.get("refusal_reason")
    if status_str == "SECURITY_BLOCKED":
        is_safe = False
        if not final_answer:
            final_answer = refusal_reason

    if pkg_dump and status_str in {"COMPLETED", "SUCCESS", "PARTIAL", "FAILED"}:
        status_str = pkg_dump.get("status", status_str)

    if status_str == "TIMEOUT":
        has_success = isinstance(artifacts, list) and any(
            (
                item.get("status")
                if isinstance(item, dict)
                else getattr(item, "status", None)
            )
            == "SUCCESS"
            for item in artifacts
        )
        status_str = "PARTIAL" if has_success else "ERROR"

    # Đảm bảo status_str thuộc đúng enum Literal của QueryResponse
    allowed_statuses = {
        "COMPLETED",
        "PARTIAL",
        "SUCCESS",
        "CLARIFICATION_REQUIRED",
        "SECURITY_BLOCKED",
        "PENDING_APPROVAL",
        "ERROR",
    }
    if status_str not in allowed_statuses:
        status_str = (
            "ERROR"
            if "ERROR" in status_str
            or "FAILED" in status_str
            or status_str
            in {
                "BLOCKED_COST",
                "BLOCKED_AST",
                "BLOCKED_RBAC",
                "DB_ERROR",
                "CANCELLED",
                "EXPIRED",
            }
            else "COMPLETED"
        )

    turn_resolution = result.get("turn_resolution")
    raw_analysis_ctx = result.get("analysis_context")
    if hasattr(raw_analysis_ctx, "model_dump"):
        ctx_dump: dict[str, Any] | None = raw_analysis_ctx.model_dump(mode="json")
    elif isinstance(raw_analysis_ctx, dict):
        ctx_dump = dict(raw_analysis_ctx)
    else:
        ctx_dump = None

    raw_requirements = result.get("requirements")
    reqs_dump: list[dict[str, Any]] | None = None
    if isinstance(raw_requirements, list):
        reqs_dump = [
            item.model_dump(mode="json") if hasattr(item, "model_dump") else dict(item)
            for item in raw_requirements
            if isinstance(item, dict) or hasattr(item, "model_dump")
        ]
    elif ctx_dump and isinstance(ctx_dump.get("requirements"), list):
        reqs_dump = list(ctx_dump["requirements"])

    assumptions: list[str] = []
    if ctx_dump is not None:
        for item in ctx_dump.get("assumptions") or []:
            if isinstance(item, dict):
                if (item.get("field") == "date_role" and item.get("source") == "catalog_default"
                        and item.get("message") == "Áp dụng vai trò ngày mặc định 'snapshot' theo catalog."):
                    continue
                msg = item.get("message")
                if isinstance(msg, str) and msg.strip():
                    assumptions.append(msg.strip())
            elif isinstance(item, str) and item.strip():
                assumptions.append(item.strip())
        notice = ctx_dump.get("dropped_reference_notice")
        if isinstance(notice, str) and notice.strip() and notice.strip() not in assumptions:
            assumptions.append(notice.strip())
    elif isinstance(turn_resolution, dict) and isinstance(
        turn_resolution.get("assumptions", []), list
    ):
        assumptions = [
            item.strip()
            for item in turn_resolution.get("assumptions", [])
            if isinstance(item, str) and item.strip()
        ]
    if assumptions and status_str in {"COMPLETED", "SUCCESS", "PARTIAL"}:
        readable = [
            "Thời gian được tính theo ngày đặt hàng."
            if assumption == "Áp dụng vai trò ngày mặc định 'order_date' theo catalog." else assumption
            for assumption in assumptions
        ]
        disclosure = "Ghi chú: " + " ".join(readable)
        if disclosure not in (final_answer or ""):
            final_answer = f"{final_answer or ''}\n\n{disclosure}".strip()
        if isinstance(pkg_dump, dict):
            direct_ans = pkg_dump.get("direct_answer")
            if isinstance(direct_ans, str) and disclosure not in direct_ans:
                pkg_dump["direct_answer"] = f"{direct_ans}\n\n{disclosure}".strip()

    req_ref = result.get("requested_reference_turn_id")
    if req_ref is None and isinstance(turn_resolution, dict):
        req_ref = turn_resolution.get("requested_reference_turn_id")
    res_ref = result.get("resolved_reference_turn_id")
    if res_ref is None and isinstance(turn_resolution, dict):
        res_ref = turn_resolution.get("resolved_reference_turn_id")
    if res_ref is None and ctx_dump is not None:
        res_ref = ctx_dump.get("reference_turn_id")

    budget_summary: dict[str, Any] | None = None
    raw_budget = result.get("query_budget")
    if raw_budget is not None:
        from src.agents.analytics.query_budget import summarize_query_budget
        from src.models.analysis import AnalysisQueryBudget

        if isinstance(raw_budget, AnalysisQueryBudget):
            budget_summary = summarize_query_budget(raw_budget)
        elif isinstance(raw_budget, dict):
            if "counters" in raw_budget and "timing" in raw_budget:
                budget_summary = raw_budget
            elif "budget_version" in raw_budget:
                try:
                    budget_summary = summarize_query_budget(
                        AnalysisQueryBudget.model_validate(raw_budget)
                    )
                except Exception:  # noqa: BLE001
                    budget_summary = None

    actual_query_count = (
        budget_summary["counters"]["sql_dispatched_count"]
        if isinstance(budget_summary, dict)
        and isinstance(budget_summary.get("counters"), dict)
        and budget_summary["counters"].get("sql_dispatched_count") is not None
        else (len(artifacts) if isinstance(artifacts, list) else 0)
    )
    raw_verification = result.get("verification")
    if hasattr(raw_verification, "model_dump"):
        ver_dump: dict[str, Any] | None = raw_verification.model_dump(mode="json")
    elif isinstance(raw_verification, dict):
        ver_dump = dict(raw_verification)
    elif isinstance(pkg_dump, dict) and isinstance(pkg_dump.get("verification"), dict):
        ver_dump = dict(pkg_dump["verification"])
    else:
        ver_dump = None

    response_type = result.get("response_type") or (
        ver_dump.get("response_type") if isinstance(ver_dump, dict) else None
    ) or (
        pkg_dump.get("response_type") if isinstance(pkg_dump, dict) else None
    )
    if response_type is None:
        if status_str == "SECURITY_BLOCKED":
            response_type = "blocked"
        elif status_str == "CLARIFICATION_REQUIRED":
            response_type = "clarify"
        elif status_str == "PARTIAL":
            response_type = (
                "insufficient_data"
                if isinstance(ver_dump, dict) and ver_dump.get("overall_verdict") == "insufficient_data"
                else "partial"
            )
        elif status_str in {"ERROR", "FAILED"}:
            response_type = "error"
        elif status_str in {"COMPLETED", "SUCCESS"}:
            response_type = "answer"

    meta_out: dict[str, Any] = {
        "query_count": actual_query_count,
        "execution_time_ms": elapsed_ms,
        "turn_resolution": turn_resolution,
        "requested_reference_turn_id": req_ref,
        "resolved_reference_turn_id": res_ref,
    }
    raw_metadata = result.get("metadata")
    scope_decision = raw_metadata.get("scope_decision") if isinstance(raw_metadata, dict) else None
    if not isinstance(scope_decision, dict) and isinstance(turn_resolution, dict):
        scope_decision = turn_resolution.get("scope_decision")
    if isinstance(scope_decision, dict):
        meta_out["scope_decision"] = scope_decision
    if response_type is not None:
        meta_out["response_type"] = response_type
    if ver_dump is not None:
        meta_out["verification"] = ver_dump
    if budget_summary is not None:
        meta_out["query_budget"] = budget_summary
        term_reason = (
            result.get("budget_terminal_reason")
            or budget_summary.get("terminal_reason")
            or budget_summary.get("stopped_reason")
        )
        if term_reason:
            meta_out["budget_terminal_reason"] = term_reason
    elif result.get("budget_terminal_reason"):
        meta_out["budget_terminal_reason"] = result["budget_terminal_reason"]
    if ctx_dump is not None:
        meta_out["analysis_context"] = ctx_dump
        if ctx_dump.get("context_hash"):
            meta_out["context_hash"] = ctx_dump["context_hash"]
    if reqs_dump is not None:
        meta_out["requirements"] = reqs_dump
    for clock_key in ("business_reference_date", "analytics_timezone"):
        val = result.get(clock_key) or (ctx_dump.get(clock_key) if ctx_dump else None)
        if val is not None:
            meta_out[clock_key] = val

    return QueryResponse(
        session_id=session_id,
        session_token=session_token,
        is_partial=(status_str == "PARTIAL"),
        status=status_str,
        question=result.get("original_question") or question,
        is_safe=is_safe,
        safety_category=safety_category,
        refusal_reason=refusal_reason,
        is_ambiguous=result.get("is_ambiguous", False),
        clarification_question=result.get("clarification_question"),
        suggested_options=result.get("suggested_options", []),
        final_answer=final_answer,
        sql=sql,
        data=[dict(row) for row in data] if isinstance(data, list) else data,
        columns=columns,
        data_schema_version=data_schema_version,
        data_encoding=data_encoding,
        column_types=dict(column_types) if isinstance(column_types, dict) else None,
        recharts_config=recharts_config,
        intent=result.get("intent"),
        tasks=tasks_dump,
        artifacts=artifacts if artifacts else None,
        response_package=pkg_dump,
        output_artifacts=output_artifacts,
        insight=result.get("insight") or final_answer,
        visualization=result.get("visualization") or recharts_config,
        metadata=meta_out,
        analysis_context=ctx_dump,
        response_type=response_type,
        verification=ver_dump,
        requires_hitl=requires_hitl,
        estimated_cost_bytes=estimated_cost_bytes,
        execution_time_ms=elapsed_ms,
        error=result.get("error"),
    )
