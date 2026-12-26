"""Analytics Planner Node (Component 2.2 + Gate 4 Draft Planner).

Provider chỉ nhận `PlanDraft` nhỏ (goal, hypotheses, task descriptions, expected outputs,
requirement references, depends_on_indices). Backend cấp UUID `plan_id`/`task_id`, kiểm tra
tham chiếu requirement & dependency, bảo toàn identity khi resume/checkpoint, và xử lý fallback
hoặc bounded replan minh bạch.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel

from src.agents.analytics.query_budget import BudgetExhaustedError
from src.agents.prompts import ANALYTICS_PLANNER_PROMPT
from src.config import get_settings
from src.models.analysis import AnalysisContext, AnalysisRequirement, PlanDraft
from src.models.artifacts import AnalysisPlan, AnalysisTask
from src.services import get_chat_model

logger = logging.getLogger(__name__)


def _coerce_context(
    analysis_context: dict[str, Any] | AnalysisContext | None,
) -> AnalysisContext | None:
    if analysis_context is None:
        return None
    if isinstance(analysis_context, AnalysisContext):
        return analysis_context
    try:
        return AnalysisContext.model_validate(analysis_context)
    except Exception:  # noqa: BLE001
        return None


def _coerce_requirements(
    requirements: list[Any] | None,
    ctx: AnalysisContext | None,
) -> list[AnalysisRequirement]:
    raw_list = requirements if requirements is not None else (ctx.requirements if ctx else [])
    coerced: list[AnalysisRequirement] = []
    for item in raw_list or []:
        if isinstance(item, AnalysisRequirement):
            coerced.append(item)
        elif isinstance(item, dict):
            try:
                coerced.append(AnalysisRequirement.model_validate(item))
            except Exception as exc:  # noqa: BLE001
                logger.debug("Skipping unvalidatable requirement entry: %s", exc)
    return coerced


def _answerable_req_ids(reqs: list[AnalysisRequirement]) -> list[str]:
    return [
        r.requirement_id
        for r in reqs
        if not (r.notes and str(r.notes).startswith("missing_source:"))
        and r.objective_kind != "missing_source"
    ]


def _default_open_investigation_dims(ctx: AnalysisContext) -> list[tuple[str, str]]:
    """Select up to 2 orthogonal low-cardinality TPC-H dimensions from catalog anchor metadata."""
    from src.utils.schema_context import get_dimensions, get_semantic_metrics

    metrics = get_semantic_metrics()
    dims = get_dimensions()
    anchor_tables: set[str] = set()
    for m in ctx.metrics:
        spec = metrics.get(m.metric_id)
        if spec:
            anchor_tables.update(spec.required_tables)
        else:
            anchor_tables.update({"orders", "lineitem"})

    # Prefer customer market segment + customer region when reachable from orders/lineitem;
    # fall back cleanly to any catalog dimension reachable from the anchor tables.
    preferred_order = [
        "customer_segment",
        "customer_region",
        "ship_mode",
        "order_priority",
        "supplier_region",
    ]
    chosen: list[tuple[str, str]] = []
    for dim_key in preferred_order:
        dspec = dims.get(dim_key)
        if dspec is None:
            continue
        if anchor_tables & {"orders", "lineitem"} or not anchor_tables:
            chosen.append((dim_key, f"{dspec.vietnamese_name} ({dspec.table}.{dspec.column})"))
        if len(chosen) >= 2:
            break
    return chosen


def _period_comparison_tasks(
    ctx: AnalysisContext | None,
    requirement_ids: list[str],
    max_tasks: int,
    start_index: int,
    plan_id: str | None = None,
) -> list[AnalysisTask] | None:
    """Plan separately scoped inputs for verified comparisons."""
    if (
        not ctx or not ctx.period or not ctx.period.start or not ctx.period.end_exclusive
        or not ctx.baseline or max_tasks < 2
    ):
        return None
    notes = {r.notes for r in ctx.requirements}
    if "order_value_decomposition" in notes and not ctx.dimensions:
        measures = "doanh thu thuần, số đơn phân biệt và giá trị trung bình mỗi đơn"
        grouping = ""
    elif "late_line_contribution" in notes and ctx.dimensions == ["lineitem.l_shipmode"]:
        measures = "số dòng đã nhận, số dòng nhận trễ và tỷ lệ trễ"
        grouping = " Phân nhóm đầy đủ theo phương thức vận chuyển."
    else:
        return None
    periods = (
        (ctx.baseline.start, ctx.baseline.end_exclusive),
        (ctx.period.start, ctx.period.end_exclusive),
    )
    return [
        AnalysisTask(
            task_id=f"task_{start_index + index}", plan_id=plan_id,
            description=(
                f"Tính {measures} "
                f"chỉ trong kỳ [{start.isoformat()}, {end.isoformat()}) theo vai trò ngày "
                f"{ctx.date_role}. Giữ nguyên các bộ lọc phạm vi.{grouping}"
            ),
            expected_output=f"Kết quả đầy đủ gồm {measures}.",
            requirement_refs=list(requirement_ids), status="PLANNED",
        )
        for index, (start, end) in enumerate(periods)
    ]


def _build_fallback_tasks(
    question: str,
    *,
    ctx: AnalysisContext | None,
    answerable_reqs: list[str],
    max_tasks: int,
    start_index: int = 1,
) -> list[AnalysisTask]:
    comparison_tasks = _period_comparison_tasks(
        ctx, answerable_reqs, max_tasks, start_index,
    )
    if comparison_tasks is not None:
        return comparison_tasks
    if (
        ctx is not None
        and ctx.baseline is not None
        and not ctx.dimensions
        and ctx.period is not None
        and ctx.period.start is not None
        and ctx.period.end_exclusive is not None
        and max_tasks >= 2
    ):
        metric_desc = ", ".join(m.metric_id for m in ctx.metrics) or "chỉ số chính"
        b_range = f"[{ctx.baseline.start.isoformat()}, {ctx.baseline.end_exclusive.isoformat()})"
        p_range = f"[{ctx.period.start.isoformat()}, {ctx.period.end_exclusive.isoformat()})"
        t1_id = f"task_{start_index}"
        tasks: list[AnalysisTask] = [
            AnalysisTask(
                task_id=t1_id,
                description=(
                    f"Kiểm chứng tổng {metric_desc} giữa kỳ đối chiếu {b_range} và kỳ trọng tâm {p_range}, "
                    "tính chênh lệch tuyệt đối (delta) và % thay đổi."
                ),
                expected_output="Bảng tổng hai kỳ, delta và phần trăm biến động.",
                requirement_refs=list(answerable_reqs),
                status="PLANNED",
            )
        ]
        dim_candidates = _default_open_investigation_dims(ctx)
        for offset, (dim_id, dim_label) in enumerate(dim_candidates, start=1):
            if len(tasks) >= max_tasks:
                break
            tasks.append(
                AnalysisTask(
                    task_id=f"task_{start_index + offset}",
                    description=(
                        f"Phân rã {metric_desc} theo chiều {dim_label} giữa {b_range} và {p_range}, "
                        "tính mức thay đổi tuyệt đối của từng nhóm (KHÔNG dùng LIMIT) để kiểm chứng đóng góp."
                    ),
                    expected_output=f"Bảng phân rã đầy đủ các nhóm {dim_id} gồm 2 kỳ và cột chênh lệch.",
                    requirement_refs=list(answerable_reqs),
                    depends_on=[t1_id],
                    status="PLANNED",
                )
            )
        return tasks

    return [
        AnalysisTask(
            task_id=f"task_{start_index}",
            description=f"Truy vấn số liệu phục vụ trả lời: {question}",
            expected_output="Dữ liệu tổng hợp đúng công thức, vai trò ngày và bộ lọc phạm vi.",
            requirement_refs=list(answerable_reqs),
            status="PLANNED",
        )
    ]


def _create_fallback_plan(
    question: str,
    max_tasks: int = 3,
    *,
    planner_status: str = "fallback_provider_error",
    planner_error: str | None = None,
    ctx: AnalysisContext | None = None,
    answerable_reqs: list[str] | None = None,
    plan_id: str | None = None,
    replan_count: int = 0,
) -> AnalysisPlan:
    """Tạo kế hoạch phân tích dự phòng minh bạch khi provider/schema draft gặp sự cố."""
    logger.warning(
        "Kích hoạt kế hoạch dự phòng (%s) cho câu hỏi: %s | error=%s",
        planner_status,
        question,
        planner_error,
    )
    resolved_plan_id = plan_id or f"plan_{uuid.uuid4().hex[:12]}"
    tasks = _build_fallback_tasks(
        question,
        ctx=ctx,
        answerable_reqs=list(answerable_reqs or []),
        max_tasks=max_tasks,
    )
    return AnalysisPlan(
        plan_id=resolved_plan_id,
        goal=question,
        hypotheses=[],
        tasks=tasks,
        max_tasks=max_tasks,
        planner_status=planner_status,
        planner_error=planner_error,
        replan_count=replan_count,
    )


def _is_valid_task_id(raw: str) -> bool:
    return raw.startswith("task_") and len(raw) > 5


def _normalize_generated_plan_tasks(
    plan: AnalysisPlan,
    *,
    answerable_reqs: list[str] | None = None,
) -> None:
    """Assign unique sequential task_* IDs, stamp backend plan_id, validate req refs, and remap prior dependencies."""
    raw_ids = [str(task.task_id or "").strip() for task in plan.tasks]
    used_ids: set[str] = set()
    seen_raw_to_new: dict[str, str] = {}
    valid_req_set = set(answerable_reqs or [])

    for idx, task in enumerate(plan.tasks):
        raw_id = raw_ids[idx]
        remapped_deps: list[str] = []
        seen_deps: set[str] = set()
        for dep in task.depends_on or []:
            dep_clean = str(dep or "").strip()
            if not dep_clean:
                continue
            target_dep = seen_raw_to_new.get(dep_clean)
            if target_dep is None and dep_clean in used_ids:
                target_dep = dep_clean
            if target_dep is not None and target_dep not in seen_deps:
                remapped_deps.append(target_dep)
                seen_deps.add(target_dep)

        future_valid_distinct = {
            rid
            for rid in raw_ids[idx + 1 :]
            if _is_valid_task_id(rid) and rid not in used_ids and rid != raw_id
        }
        if _is_valid_task_id(raw_id) and raw_id not in used_ids:
            new_id = raw_id
        else:
            candidate_idx = 1
            while True:
                candidate = f"task_{candidate_idx}"
                if candidate not in used_ids and candidate not in future_valid_distinct:
                    new_id = candidate
                    break
                candidate_idx += 1

        used_ids.add(new_id)
        if raw_id and raw_id not in seen_raw_to_new:
            seen_raw_to_new[raw_id] = new_id

        task.task_id = new_id
        task.plan_id = plan.plan_id
        task.status = "PLANNED"
        task.depends_on = remapped_deps
        if valid_req_set:
            filtered_refs = [r for r in (task.requirement_refs or []) if r in valid_req_set]
            task.requirement_refs = filtered_refs or list(answerable_reqs or [])
        task.query_artifact = None
        task.retry_count = 0


def _compile_plan_from_draft(
    draft: PlanDraft,
    *,
    plan_id: str,
    max_tasks: int,
    answerable_reqs: list[str],
    ctx: AnalysisContext | None,
    requirements: list[AnalysisRequirement] | None = None,
    replan_count: int = 0,
    start_task_idx: int = 1,
) -> AnalysisPlan:
    comparison_tasks = _period_comparison_tasks(
        ctx, answerable_reqs, max_tasks, start_task_idx, plan_id,
    )
    if comparison_tasks is not None:
        return AnalysisPlan(
            plan_id=plan_id, goal=draft.goal, tasks=comparison_tasks,
            max_tasks=max_tasks, planner_status="ok", replan_count=replan_count,
        )
    raw_tasks = list(draft.tasks or [])[:max_tasks]
    assigned_ids = [f"task_{start_task_idx + i}" for i in range(len(raw_tasks))]
    valid_req_set = set(answerable_reqs)
    compiled_tasks: list[AnalysisTask] = []
    covered_reqs: set[str] = set()

    for idx, t_draft in enumerate(raw_tasks):
        deps: list[str] = []
        for dep_idx in t_draft.depends_on_indices or []:
            if 0 <= dep_idx < idx:
                dep_id = assigned_ids[dep_idx]
                if dep_id not in deps:
                    deps.append(dep_id)
        req_refs = (
            [r for r in (t_draft.requirement_refs or []) if r in valid_req_set]
            if valid_req_set
            else list(t_draft.requirement_refs or [])
        )
        covered_reqs.update(req_refs)
        compiled_tasks.append(
            AnalysisTask(
                task_id=assigned_ids[idx],
                plan_id=plan_id,
                description=t_draft.description.strip(),
                expected_output=(t_draft.expected_output or "").strip(),
                requirement_refs=req_refs,
                depends_on=deps,
                status="PLANNED",
            )
        )

    # A reference on an unrelated task does not make that task cover the
    # requirement. Give omitted objectives their own work within the task cap.
    uncovered = [rid for rid in answerable_reqs if rid not in covered_reqs]
    by_id = {r.requirement_id: r for r in (requirements or [])}
    available = max_tasks - len(compiled_tasks)
    if uncovered and available > 0:
        # The last available task may cover several related missing objectives.
        slots = min(available, len(uncovered))
        groups = [[rid] for rid in uncovered[:slots - 1]]
        groups.append(uncovered[slots - 1:])
        for refs in groups:
            descriptions = [
                by_id[rid].description if rid in by_id else rid for rid in refs
            ]
            compiled_tasks.append(AnalysisTask(
                task_id=f"task_{start_task_idx + len(compiled_tasks)}",
                plan_id=plan_id,
                description="Bổ sung bằng chứng cho các yêu cầu. " + "\n".join(descriptions),
                expected_output="Kết quả đáp ứng các yêu cầu còn thiếu.",
                requirement_refs=refs,
                status="PLANNED",
            ))

    # Open comparative investigation without explicit dimensions: ensure totals/premise + breakdown coverage
    if (
        ctx is not None
        and ctx.baseline is not None
        and not ctx.dimensions
        and len(compiled_tasks) == 1
        and max_tasks >= 2
    ):
        dim_candidates = _default_open_investigation_dims(ctx)
        if dim_candidates and ctx.period and ctx.period.start and ctx.period.end_exclusive:
            metric_desc = ", ".join(m.metric_id for m in ctx.metrics) or "chỉ số chính"
            b_range = f"[{ctx.baseline.start.isoformat()}, {ctx.baseline.end_exclusive.isoformat()})"
            p_range = f"[{ctx.period.start.isoformat()}, {ctx.period.end_exclusive.isoformat()})"
            for dim_id, dim_label in dim_candidates:
                if len(compiled_tasks) >= max_tasks:
                    break
                next_id = f"task_{start_task_idx + len(compiled_tasks)}"
                compiled_tasks.append(
                    AnalysisTask(
                        task_id=next_id,
                        plan_id=plan_id,
                        description=(
                            f"Phân rã {metric_desc} theo chiều {dim_label} giữa {b_range} và {p_range}, "
                            "tính mức thay đổi tuyệt đối của từng nhóm."
                        ),
                        expected_output=f"Bảng phân rã {dim_id} gồm 2 kỳ và delta.",
                        requirement_refs=list(answerable_reqs),
                        depends_on=[compiled_tasks[0].task_id],
                        status="PLANNED",
                    )
                )

    return AnalysisPlan(
        plan_id=plan_id,
        goal=draft.goal.strip(),
        hypotheses=[h.strip() for h in (draft.hypotheses or []) if h and h.strip()],
        tasks=compiled_tasks,
        max_tasks=max_tasks,
        planner_status="ok",
        planner_error=None,
        replan_count=replan_count,
    )


def build_bounded_replan(
    *,
    existing_plan: AnalysisPlan,
    missing_requirements: list[AnalysisRequirement],
    analysis_context: AnalysisContext | dict[str, Any] | None = None,
    max_total_tasks: int = 3,
) -> AnalysisPlan | None:
    """Append up to remaining task budget for unmet quantitative requirements without losing completed tasks."""
    if existing_plan.replan_count >= 1:
        return None
    remaining_slots = min(max_total_tasks, existing_plan.max_tasks) - len(existing_plan.tasks)
    if remaining_slots <= 0 or not missing_requirements:
        return None

    ctx = _coerce_context(analysis_context)
    answerable_missing = _answerable_req_ids(missing_requirements)
    if not answerable_missing:
        return None

    next_idx = len(existing_plan.tasks) + 1
    used_ids = {t.task_id for t in existing_plan.tasks}
    while f"task_{next_idx}" in used_ids:
        next_idx += 1

    missing_summary = "; ".join(
        f"{r.objective_kind}: {r.description}" for r in missing_requirements if r.requirement_id in answerable_missing
    )
    period_note = ""
    if ctx is not None and ctx.period is not None and ctx.period.start and ctx.period.end_exclusive:
        period_note = f" trong kỳ [{ctx.period.start.isoformat()}, {ctx.period.end_exclusive.isoformat()})"
        if ctx.baseline is not None:
            period_note += f" so với [{ctx.baseline.start.isoformat()}, {ctx.baseline.end_exclusive.isoformat()})"

    updated = existing_plan.model_copy(deep=True)
    updated.replan_count = existing_plan.replan_count + 1
    updated.needs_more_evidence = False
    new_task = AnalysisTask(
        task_id=f"task_{next_idx}",
        plan_id=updated.plan_id,
        description=f"Bổ sung truy vấn còn thiếu ({missing_summary}){period_note}.",
        expected_output=f"Dữ liệu định lượng đáp ứng {', '.join(answerable_missing)}.",
        requirement_refs=answerable_missing,
        depends_on=[t.task_id for t in updated.tasks if t.status == "COMPLETED"],
        status="PLANNED",
    )
    updated.tasks.append(new_task)
    return updated


async def generate_analysis_plan(
    question: str,
    schema_context: str | None = None,
    model: BaseChatModel | None = None,
    max_tasks: int | None = None,
    *,
    analysis_context: dict[str, Any] | AnalysisContext | None = None,
    requirements: list[Any] | None = None,
    existing_plan: AnalysisPlan | None = None,
) -> AnalysisPlan:
    """Sinh kế hoạch phân tích có cấu trúc từ provider PlanDraft + backend authority."""
    settings = get_settings()
    configured_max_tasks = (
        max_tasks
        if max_tasks is not None
        else getattr(settings, "max_analysis_tasks", 3)
    )
    if existing_plan is not None:
        preserved = existing_plan.model_copy(deep=True)
        preserved.max_tasks = min(preserved.max_tasks, configured_max_tasks)
        return preserved

    ctx = _coerce_context(analysis_context)
    coerced_reqs = _coerce_requirements(requirements, ctx)
    answerable_reqs = _answerable_req_ids(coerced_reqs)
    backend_plan_id = f"plan_{uuid.uuid4().hex[:12]}"

    scope_parts: list[str] = []
    if schema_context:
        scope_parts.append(schema_context)
    if ctx is not None:
        from src.agents.analytics.intent import format_canonical_scope_prompt_block

        scope_block = format_canonical_scope_prompt_block(ctx, coerced_reqs)
        if scope_block:
            scope_parts.append(scope_block)
    combined_context = "\n\n".join(scope_parts) or "Không có (sử dụng 8 bảng TPC-H mặc định)"

    active_model = model or get_chat_model(settings.tier2_model)
    messages = ANALYTICS_PLANNER_PROMPT.format_messages(
        max_tasks=configured_max_tasks,
        question=question,
        schema_context=combined_context,
    )

    try:
        structured_llm = active_model.with_structured_output(PlanDraft)
        raw_result: Any = await structured_llm.ainvoke(messages)

        # Backward compatibility for tests mocking generate_analysis_plan's LLM to return AnalysisPlan directly
        if isinstance(raw_result, AnalysisPlan) and raw_result.tasks:
            plan = raw_result.model_copy(deep=True)
            plan.plan_id = backend_plan_id
            if len(plan.tasks) > configured_max_tasks:
                plan.tasks = plan.tasks[:configured_max_tasks]
            plan.max_tasks = configured_max_tasks
            plan.planner_status = "ok"
            plan.planner_error = None
            _normalize_generated_plan_tasks(plan, answerable_reqs=answerable_reqs)
            return plan

        if not isinstance(raw_result, PlanDraft) or not raw_result.tasks:
            err_msg = "Planner provider returned empty or non-PlanDraft output."
            logger.warning("%s Using fallback plan.", err_msg)
            return _create_fallback_plan(
                question,
                max_tasks=configured_max_tasks,
                planner_status="fallback_invalid_draft",
                planner_error=err_msg,
                ctx=ctx,
                answerable_reqs=answerable_reqs,
                plan_id=backend_plan_id,
            )

        return _compile_plan_from_draft(
            raw_result,
            plan_id=backend_plan_id,
            max_tasks=configured_max_tasks,
            answerable_reqs=answerable_reqs,
            ctx=ctx,
            requirements=coerced_reqs,
        )

    except BudgetExhaustedError:
        raise
    except Exception as exc:
        err_msg = f"{type(exc).__name__}: {exc}"
        logger.exception("Lỗi khi gọi LLM sinh PlanDraft: %s", err_msg)
        return _create_fallback_plan(
            question,
            max_tasks=configured_max_tasks,
            planner_status="fallback_provider_error",
            planner_error=err_msg,
            ctx=ctx,
            answerable_reqs=answerable_reqs,
            plan_id=backend_plan_id,
        )
