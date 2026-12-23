"""Evidence Analyzer Node (Component 2.4).

Đánh giá tính đầy đủ của các bằng chứng (QueryArtifact) thu thập được so với
câu hỏi người dùng và mục tiêu kế hoạch (AnalysisPlan). Quyết định xem đã đủ dữ liệu
để tổng hợp câu trả lời hay cần sinh thêm nhiệm vụ điều tra sâu hơn (drill-down).
"""

from __future__ import annotations

import logging
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel

from src.agents.analytics.artifact_context import format_artifact_context
from src.agents.analytics.query_budget import BudgetExhaustedError
from src.agents.prompts import EVIDENCE_ANALYZER_PROMPT
from src.config import get_settings
from src.models.artifacts import (
    AnalysisPlan,
    EvidenceEvaluation,
    QueryArtifact,
)
from src.services import get_chat_model

logger = logging.getLogger(__name__)

__all__ = ["EvidenceEvaluation", "analyze_collected_evidence"]


async def analyze_collected_evidence(
    question: str,
    plan: AnalysisPlan,
    artifacts: list[QueryArtifact],
    model: BaseChatModel | None = None,
) -> EvidenceEvaluation:
    """Đánh giá tính đầy đủ của bằng chứng thu thập được so với câu hỏi và mục tiêu kế hoạch.

    Args:
        question: Câu hỏi phân tích ban đầu của người dùng.
        plan: Kế hoạch phân tích hiện tại (AnalysisPlan).
        artifacts: Danh sách kết quả truy vấn đã thực thi (QueryArtifact).
        model: LLM ChatModel chỉ định (mặc định Tier 2).

    Returns:
        Instance EvidenceEvaluation.
    """
    if not any(a.status == "SUCCESS" for a in artifacts):
        return EvidenceEvaluation(
            has_enough_evidence=False,
            stop_reason="NO_SUCCESSFUL_QUERIES",
            findings_summary="Không có truy vấn thành công để thu thập bằng chứng.",
            missing_information=["Chưa thu thập được kết quả truy vấn hợp lệ."],
        )

    # 3. Chuẩn bị gọi LLM để đánh giá dữ liệu
    settings = get_settings()

    artifacts_context = format_artifact_context(artifacts)

    remaining_budget = max(0, plan.max_tasks - len(plan.tasks))
    messages = EVIDENCE_ANALYZER_PROMPT.format_messages(
        question=question,
        goal=plan.goal,
        remaining_budget=remaining_budget,
        artifacts_context=artifacts_context,
    )

    try:
        active_model = model or get_chat_model(settings.tier2_model)
        structured_llm = active_model.with_structured_output(EvidenceEvaluation)
        eval_result: Any = await structured_llm.ainvoke(messages)

        if not isinstance(eval_result, EvidenceEvaluation):
            raise TypeError("Invalid EvidenceEvaluation from model")

        # The LLM judges sufficiency; code owns continuation and the task budget.
        task = eval_result.next_task
        if eval_result.has_enough_evidence:
            eval_result.stop_reason = "ENOUGH_EVIDENCE"
            eval_result.next_task = None
            eval_result.missing_information = []
        elif remaining_budget == 0:
            eval_result.stop_reason = "BUDGET_EXHAUSTED"
            eval_result.next_task = None
        elif (
            task is None
            or not task.description.strip()
            or any(
                task.description.strip().casefold() == t.description.strip().casefold()
                for t in plan.tasks
            )
        ):
            eval_result.stop_reason = "NO_NEXT_TASK"
            eval_result.next_task = None
        else:
            used_ids = {t.task_id for t in plan.tasks}
            index = len(plan.tasks) + 1
            while f"task_{index}" in used_ids:
                index += 1
            task.task_id = f"task_{index}"
            task.plan_id = plan.plan_id
            task.status = "PLANNED"
            task.depends_on = [t for t in task.depends_on if t in used_ids]
            task.query_artifact = None
            task.retry_count = 0
            eval_result.stop_reason = "CONTINUE"
        if not eval_result.has_enough_evidence and not eval_result.missing_information:
            eval_result.missing_information = [
                "Chưa đủ bằng chứng trả lời toàn bộ yêu cầu."
            ]
        return eval_result

    except BudgetExhaustedError:
        raise
    except Exception:
        logger.exception("Lỗi khi đánh giá bằng chứng qua LLM")
        return EvidenceEvaluation(
            has_enough_evidence=False,
            stop_reason="EVALUATION_ERROR",
            missing_information=["Chưa đánh giá được mức độ đầy đủ của bằng chứng."],
            findings_summary="Không thể đánh giá thêm bằng chứng do lỗi hệ thống. Tiến hành tổng hợp dữ liệu sẵn có.",
            next_task=None,
            reasoning="Evidence evaluation failed.",
        )
