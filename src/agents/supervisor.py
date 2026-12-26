"""Deep Agent Supervisor (Component 4.3) cho Hệ Thống Text-to-SQL Analytics.

Kiến trúc lai (Hybrid Architecture) kết hợp:
1. Tầng suy luận (Reasoning Layer - DeepAgents Framework):
   - create_deep_agent từ thư viện deepagents chuẩn LangChain.
   - Pure Orchestration: Ủy quyền trực tiếp cho SubAgents chuyên trách qua công cụ task.
   - Domain Knowledge thông qua Skills:
     * skills/analytics-orchestrator: Chuẩn hóa SOP điều phối, phân luồng Pure Orchestrator.
     * skills/tpch-analytics: Từ điển dữ liệu TPC-H 8 bảng, dbt metrics, categorical mappings, Supply Chain schema.
   - Operating Memory: Quy chuẩn vận hành từ AGENTS.md.
   - Phân quyền & RBAC: context_schema=UserContext.
   - Cách ly phiên: Virtual Filesystem (StateBackend) và SessionTracer ghi vết.

2. Tầng thực thi Subagents (Context Quarantine & Delegated Execution):
   - schema-retriever: Cách ly ngữ cảnh thô, tra cứu lược đồ DDL và categorical values.
   - sql-generator: Chuyên gia sinh SQL chuẩn dialect theo schema context và retry feedback.
   - control-pipeline: Hàng rào kiểm soát an toàn tất định (AST, RBAC, Cost, HITL, Warehouse)
     đóng gói dưới dạng CompiledSubAgent.
   - response-synthesizer: Trực quan hóa dữ liệu (Recharts) và diễn giải business insight.

3. Pre-flight Decision Gatekeeper:
   - Tích hợp check_clarification_needed (Component 4.1) xử lý Fast-path khi câu hỏi mơ hồ.
"""

import asyncio
import logging
import re
import sqlite3
import uuid
from collections.abc import Awaitable, Callable, Sequence
from datetime import date
from pathlib import Path
from typing import Any, Final, Literal

from deepagents import CompiledSubAgent, SubAgent, create_deep_agent
from deepagents.backends import StateBackend
from langchain.agents.middleware import (
    AgentMiddleware,
    ModelCallLimitMiddleware,
    SummarizationMiddleware,
    ToolCallLimitMiddleware,
    before_model,
)
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.graph.state import CompiledStateGraph
from langgraph.runtime import Runtime

from src.agents.supervisor_shared import (
    _build_preflight_context_hints,
    _build_supervisor_message_content,
    extract_message_text,
    format_failed_query_fallback_response,
    verify_pipeline_execution_integrity,
)
from src.agents.supervisor_shared import (
    check_hitl_pending as _check_hitl_pending,
)

# Singleton Persistent Checkpointer lưu trữ trạng thái phiên làm việc bền vững trên đĩa
_shared_supervisor_checkpointer: BaseCheckpointSaver | None = None
_shared_async_checkpointer: BaseCheckpointSaver | None = None
_shared_supervisor_agent: CompiledStateGraph | None = None


def set_shared_async_checkpointer(checkpointer: BaseCheckpointSaver | None) -> None:
    """Thiết lập Checkpointer async chung (từ FastAPI Lifespan hoặc test)."""
    global _shared_async_checkpointer, _shared_supervisor_agent
    _shared_async_checkpointer = checkpointer
    _shared_supervisor_agent = None


def get_shared_async_checkpointer() -> BaseCheckpointSaver | None:
    """Lấy checkpointer async chung hiện tại nếu có."""
    return _shared_async_checkpointer


def get_supervisor_agent_singleton(
    checkpointer: BaseCheckpointSaver | None = None,
) -> CompiledStateGraph:
    """Lấy hoặc khởi tạo singleton Supervisor Agent Graph đã biên dịch.

    Đảm bảo đồ thị chỉ được biên dịch 1 lần duy nhất trong toàn bộ vòng đời ứng dụng.
    Nếu caller truyền một checkpointer override riêng biệt (khác checkpointer hệ thống),
    sẽ trả về graph riêng cho caller đó mà không làm ô nhiễm singleton dùng chung.
    """
    global _shared_supervisor_agent

    # Nếu caller truyền checkpointer override riêng biệt (khác với checkpointer hệ thống)
    if checkpointer is not None and checkpointer is not _shared_async_checkpointer:
        return create_text2sql_supervisor(checkpointer=checkpointer)

    target_cp = _shared_async_checkpointer or get_default_checkpointer()

    if (
        _shared_supervisor_agent is None
        or getattr(_shared_supervisor_agent, "checkpointer", None) != target_cp
    ):
        _shared_supervisor_agent = create_text2sql_supervisor(checkpointer=target_cp)

    return _shared_supervisor_agent


def reset_supervisor_agent_singleton() -> None:
    """Reset singleton phục vụ cho unit testing."""
    global _shared_supervisor_agent, _shared_async_checkpointer
    _shared_supervisor_agent = None
    _shared_async_checkpointer = None


def get_default_checkpointer() -> BaseCheckpointSaver:
    """Singleton getter cung cấp Persistent SqliteSaver cho toàn bộ Agent Supervisor."""
    global _shared_supervisor_checkpointer
    if _shared_supervisor_checkpointer is None:
        settings = get_settings()
        db_path = Path(settings.checkpoints_db_path).resolve()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path), check_same_thread=False, timeout=30.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=30000;")
        saver = SqliteSaver(conn)
        saver.setup()
        _shared_supervisor_checkpointer = saver
    return _shared_supervisor_checkpointer


def reset_default_checkpointer() -> None:
    """Close the owned SQLite connection and reset the test singleton."""
    global _shared_supervisor_checkpointer
    saver = _shared_supervisor_checkpointer
    _shared_supervisor_checkpointer = None
    if isinstance(saver, SqliteSaver):
        saver.conn.close()


from src.agents.analytics import get_analytics_subagent
from src.agents.analytics.query_budget import (
    MIN_EXECUTION_HEADROOM_SECONDS,
    BudgetExhaustedError,
    arun_with_budget_deadline,
    bind_query_budget,
    close_query_budget,
    create_query_budget,
    get_active_query_budget,
    is_execution_cancelled,
    remaining_active_seconds,
    reset_query_budget,
    run_with_budget_deadline_sync,
)
from src.agents.consultation import get_consultation_subagent
from src.agents.control_pipeline import get_control_pipeline_subagent
from src.agents.preflight_gatekeeper import (
    evaluate_input_preflight,
    evaluate_input_preflight_regex,
)
from src.agents.prompts import SUPERVISOR_SYSTEM_PROMPT
from src.agents.schema_retriever import get_schema_retriever_subagent
from src.agents.sql_generator import get_sql_generator_subagent
from src.config import get_settings, resolve_business_reference_clock
from src.models.analysis import AnalysisContext
from src.models.artifacts import PreflightDecision, PreflightDecisionType
from src.models.rbac import UserContext, UserRole
from src.services import get_chat_model
from src.utils.session_context import (
    TurnScopeBinding,
    activate_session_execution,
    bind_turn_scope,
    current_analysis_mode,
    current_original_question,
    current_resolution,
    current_resolved_question,
    get_session_analytics,
    reset_current_session_id,
    reset_turn_scope,
    set_current_session_id,
)
from src.utils.session_tracer import SessionTracer

logger = logging.getLogger(__name__)

# Danh sách kỹ năng nghiệp vụ mặc định nạp cho Deep Agent Supervisor (Pure Orchestrator)
DEFAULT_SUPERVISOR_SKILLS: Final[list[str]] = [
    "skills/analytics-orchestrator",
    "skills/tpch-analytics",
]

# Danh sách tài liệu bộ nhớ vận hành hệ thống
DEFAULT_SUPERVISOR_MEMORY: Final[list[str]] = [
    "AGENTS.md",
]


# ==============================================================================
# 1. HÀM KHỞI TẠO SUBAGENTS CỐT LÕI
# ==============================================================================


def get_supervisor_subagents(
    tier1_model: str | BaseChatModel | None = None,
    tier2_model: str | BaseChatModel | None = None,
    control_graph: CompiledStateGraph | None = None,
    analytics_graph: CompiledStateGraph | None = None,
    include_legacy_subagents: bool = False,
) -> list[SubAgent | CompiledSubAgent]:
    """Tạo và cấu hình danh sách Subagents chuyên biệt cho Deep Agent Supervisor (Pure Orchestrator).

    Kiến trúc v4.0 Pure Orchestrator:
    Chỉ duy trì 2 Subagents chính cho 2 nhánh ý định (Intent Routes):
    1. consultation-agent: Tiếp nhận câu hỏi xã giao và tra cứu metadata TPC-H 8 bảng (CONVERSATION/METADATA).
    2. analytics-subagent: Đóng gói toàn bộ quy trình phân tích dữ liệu đa nhiệm qua LangGraph (ANALYTICS).

    Các subagent cũ (schema-retriever, sql-generator, control-pipeline, response-synthesizer)
    đã được đóng gói hoàn toàn bên trong analytics-subagent và không còn trực tiếp gắn vào Supervisor
    để đảm bảo nguyên tắc Context Quarantine và Pure Orchestration.

    Args:
        tier1_model: Model chỉ định cho SQL Generator (khi include_legacy_subagents=True).
        tier2_model: Model chỉ định cho Consultation Agent & Analytics Subagent.
        control_graph: LangGraph CompiledStateGraph tùy chọn cho Control Pipeline cũ.
        analytics_graph: LangGraph CompiledStateGraph tùy chọn cho Analytics Subgraph.
        include_legacy_subagents: Cờ cho phép nạp 4 subagents cũ phục vụ kiểm thử tương thích ngược.

    Returns:
        Danh sách subagent specifications theo đúng chuẩn deepagents (mặc định 2 subagents).
    """
    settings = get_settings()
    active_tier2 = tier2_model or settings.tier2_model

    subagents: list[SubAgent | CompiledSubAgent] = [
        get_consultation_subagent(model=active_tier2),
        get_analytics_subagent(graph=analytics_graph),
    ]

    if include_legacy_subagents:
        from src.agents.synthesizer import get_synthesizer_subagent

        active_tier1 = tier1_model or settings.tier1_model
        subagents.extend(
            [
                get_schema_retriever_subagent(model=active_tier2),
                get_sql_generator_subagent(model=active_tier1),
                get_control_pipeline_subagent(graph=control_graph),
                get_synthesizer_subagent(model=active_tier2),
            ]
        )

    return subagents


# ==============================================================================
# 2. FACTORY FUNCTION: TẠO DEEP AGENT SUPERVISOR
# ==============================================================================


@before_model(can_jump_to=["end"])
async def stop_for_resource_confirmation(
    state: dict[str, Any], runtime: Runtime[UserContext]
) -> dict[str, Any] | None:
    from src.agents.control_pipeline.pending_store import get_pending_store

    context = runtime.context
    if (
        isinstance(context, UserContext)
        and context.turn_id
        and get_pending_store().chat_pending(context.session_id, context.turn_id)
    ):
        return {
            "jump_to": "end",
            "messages": [AIMessage(content="Truy vấn cần xác nhận tài nguyên.")],
        }
    return None


def _budget_exhausted_middleware_jump() -> dict[str, Any] | None:
    budget = get_active_query_budget()
    if budget is not None and (
        is_execution_cancelled(budget)
        or remaining_active_seconds(budget) <= MIN_EXECUTION_HEADROOM_SECONDS
    ):
        return {
            "jump_to": "end",
            "messages": [
                AIMessage(
                    content="Đã dừng điều phối do hết ngân sách thực thi phân tích."
                )
            ],
        }
    return None


@before_model(can_jump_to=["end"])
def stop_when_budget_exhausted_sync(
    state: dict[str, Any], runtime: Runtime[UserContext]
) -> dict[str, Any] | None:
    return _budget_exhausted_middleware_jump()


@before_model(can_jump_to=["end"])
async def stop_when_budget_exhausted_async(
    state: dict[str, Any], runtime: Runtime[UserContext]
) -> dict[str, Any] | None:
    return _budget_exhausted_middleware_jump()


def create_text2sql_supervisor(
    model: str | BaseChatModel | None = None,
    tools: list[Any] | None = None,
    subagents: Sequence[SubAgent | CompiledSubAgent] | None = None,
    skills: Sequence[str | Path] | None = None,
    memory: Sequence[str | Path] | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    backend: Any | None = None,
    context_schema: type[Any] | None = UserContext,
    name: str = "text2sql-deep-supervisor",
    system_prompt: str = SUPERVISOR_SYSTEM_PROMPT,
    middleware: Sequence[AgentMiddleware[Any, Any, Any]] | None = None,
    **kwargs: Any,
) -> CompiledStateGraph:
    """Khởi tạo Deep Agent Supervisor theo chuẩn deepagents framework.

    Thiết lập toàn diện:
    - Model: Tier 1 Reasoning Model (OpenAI gpt-4o / Google gemini-2.5-pro / Anthropic sonnet-3-5).
    - Pure Orchestrator: Ủy quyền trực tiếp qua công cụ `task` mà không cần vòng lặp TodoList thừa thãi.
    - Subagents: 4 Subagents chuyên biệt giao tiếp qua công cụ `task`.
    - Skills: Nạp tri thức miền TPC-DS và quy chuẩn điều phối Orchestrator.
    - Operating Memory: Nạp cẩm nang quy ước kỹ thuật AGENTS.md.
    - RBAC & Context: Ràng buộc context_schema với UserContext.
    - Filesystem: StateBackend ảo cô lập trạng thái theo phiên.
    - Checkpointer: MemorySaver lưu trữ lịch sử hội thoại và trạng thái theo thread_id.

    Args:
        model: Chat model instance hoặc model name string. Nếu None sẽ dùng cấu hình Tier 1.
        tools: Danh sách công cụ bổ sung cho Supervisor (nếu có).
        subagents: Danh sách subagents ủy quyền (mặc định lấy 4 subagents cốt lõi).
        skills: Danh sách đường dẫn thư mục skills (mặc định DEFAULT_SUPERVISOR_SKILLS).
        memory: Danh sách file tài liệu bộ nhớ (mặc định DEFAULT_SUPERVISOR_MEMORY).
        checkpointer: LangGraph Checkpointer (mặc định MemorySaver).
        backend: DeepAgents filesystem backend (mặc định StateBackend).
        context_schema: Schema dữ liệu ngữ cảnh truyền vào graph (mặc định UserContext).
        name: Tên định danh của agent.
        system_prompt: Lời nhắc hệ thống hướng dẫn tư duy phân rã và điều phối.
        middleware: Danh sách middleware bổ sung.
        **kwargs: Các tham số bổ sung chuyển tiếp cho deepagents.create_deep_agent.

    Returns:
        CompiledStateGraph: Đồ thị trạng thái đã biên dịch, sẵn sàng invoke/ainvoke.
    """
    settings = get_settings()

    # 1. Xác định Active Model
    active_model: str | BaseChatModel
    if model is not None:
        active_model = model
    else:
        # Thử lấy instance ChatModel từ service, nếu chưa cấu hình thì dùng model name string
        resolved_llm = get_chat_model(tier="tier1")
        active_model = (
            resolved_llm if resolved_llm is not None else settings.tier1_model
        )

    # 2. Xác định Middleware Stack (ToolCallLimit, ModelCallLimit)
    active_middleware: list[AgentMiddleware[Any, Any, Any]] = [
        ToolCallLimitMiddleware(
            run_limit=settings.supervisor_tool_call_limit,
            thread_limit=settings.supervisor_tool_call_thread_limit,
            exit_behavior="continue",
        ),
        ModelCallLimitMiddleware(
            run_limit=settings.supervisor_model_call_limit,
            thread_limit=settings.supervisor_model_call_thread_limit,
            exit_behavior="end",
        ),
    ]
    # Chat requests use the async Supervisor. Keep the sync graph callable.
    if isinstance(checkpointer, AsyncSqliteSaver):
        active_middleware.append(stop_for_resource_confirmation)
        active_middleware.append(stop_when_budget_exhausted_async)
    else:
        active_middleware.append(stop_when_budget_exhausted_sync)

    # Context Window Guardrail: Tự động tóm tắt tin nhắn cũ khi vượt ngưỡng
    if settings.enable_context_summarization:
        summary_model = get_chat_model(tier="tier2") or (
            active_model if isinstance(active_model, BaseChatModel) else None
        )
        if summary_model is not None:
            active_middleware.append(
                SummarizationMiddleware(
                    model=summary_model,
                    trigger=("messages", settings.max_conversation_history_messages),
                    keep=("messages", settings.keep_recent_messages),
                )
            )

    if middleware:
        for m in middleware:
            if not isinstance(
                m,
                (
                    ToolCallLimitMiddleware,
                    ModelCallLimitMiddleware,
                    SummarizationMiddleware,
                ),
            ):
                active_middleware.append(m)

    # 3. Xác định Subagents (Truyền active_model làm fallback cho declarative subagents)
    active_subagents: Sequence[SubAgent | CompiledSubAgent]
    if subagents is not None:
        active_subagents = subagents
    else:
        active_subagents = get_supervisor_subagents(
            tier1_model=active_model,
            tier2_model=active_model
            if isinstance(active_model, BaseChatModel)
            else None,
        )

    # 4. Xác định Skills & Memory (Cho phép truyền [] để tắt hoàn toàn)
    active_skills = DEFAULT_SUPERVISOR_SKILLS if skills is None else skills
    active_memory = DEFAULT_SUPERVISOR_MEMORY if memory is None else memory

    # 5. Khởi tạo Backend và Checkpointer (Dùng checkpointer truyền vào hoặc Singleton mặc định)
    active_backend = backend or StateBackend()
    active_checkpointer = checkpointer or get_default_checkpointer()

    # 6. Xác định Tools (Pure Orchestrator: Mặc định không ôm công cụ nghiệp vụ, ủy quyền qua task)
    active_tools = list(tools) if tools is not None else []

    # 7. Tạo Deep Agent qua harness chính thức
    return create_deep_agent(
        model=active_model,
        tools=active_tools,
        system_prompt=system_prompt,
        middleware=active_middleware,
        subagents=list(active_subagents),
        skills=list(active_skills) if active_skills else None,
        memory=list(active_memory) if active_memory else None,
        context_schema=context_schema,
        backend=active_backend,
        checkpointer=active_checkpointer,
        name=name,
        **kwargs,
    )


# ==============================================================================
# 3. HÀM THỰC THI TOÀN TRÌNH: RUN & ARUN SUPERVISOR
# ==============================================================================


def check_hitl_pending(
    messages: list[Any],
) -> tuple[bool, str | None, str | None, int | None]:
    """Keep the Supervisor facade's message-extractor patch point."""
    return _check_hitl_pending(messages, text_extractor=extract_message_text)


def _safe_current_source_identity() -> Any:
    try:
        from src.utils.db_connector import get_current_source_identity

        return get_current_source_identity()
    except Exception:  # noqa: BLE001
        return None


def _process_preflight_and_resolve_scope(
    *,
    question: str,
    preflight: PreflightDecision,
    active_user_context: UserContext,
    active_session_id: str,
    active_tracer: SessionTracer,
    scope_state: Any,
    requested_reference_turn_id: str | None,
    business_reference_date: Any,
    analytics_timezone: str,
    conversation_history: list[dict[str, Any]] | None,
    conversation_history_truncated: bool,
    clarification_context: tuple[str, str] | None,
    clarification_turn_id: str | None,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Shared deterministic routing/resolution after Tier 1+2 preflight (zero sync/async duplication)."""
    from src.api.analysis_context import (
        ConversationScopeState,
        PendingClarificationState,
        ScopeHeadCandidate,
        resolve_turn_scope,
    )
    from src.utils.turn_trace import emit_trace_event

    active_tracer.log_artifact("01_preflight_decision.json", preflight.model_dump())
    active_tracer.log_artifact(
        "01_conversation_history.json",
        {
            "turn_ids": [item.get("turn_id") for item in conversation_history or []],
            "truncated": conversation_history_truncated,
        },
    )
    active_tracer.log_artifact(
        "01_clarification.json",
        {
            "needs_clarification": preflight.needs_clarification,
            "clarification_question": preflight.clarification_question,
            "suggested_options": preflight.suggested_options,
        },
    )

    if (
        preflight.decision == PreflightDecisionType.ERROR
        or preflight.tier == "fallback"
    ):
        err_code = preflight.error_code or "PREFLIGHT_ERROR"
        err_stage = preflight.error_stage or "preflight_tier2"
        err_class = preflight.error_class or "PreflightError"
        err_msg = (
            preflight.error_message
            or "Không thể đánh giá ngữ cảnh phân tích do sự cố kỹ thuật; vui lòng thử lại."
        )
        if active_user_context.turn_id:
            emit_trace_event(
                active_session_id,
                active_user_context.turn_id,
                stage=err_stage,
                status="failed",
                message=f"Lỗi kỹ thuật ở bước kiểm duyệt ({err_code}: {err_class}).",
            )
        active_tracer.log_summary(
            status="ERROR",
            question=question,
            error=f"{err_code}:{err_class}",
        )
        return (
            {
                "status": "ERROR",
                "question": question,
                "session_id": active_session_id,
                "error": err_msg,
                "error_code": err_code,
                "error_stage": err_stage,
                "error_class": err_class,
                "tracer": active_tracer,
            },
            {},
        )

    if preflight.decision == PreflightDecisionType.SECURITY_BLOCKED:
        logger.warning(
            "Phát hiện vi phạm an ninh. Kích hoạt Hardcoded Refusal: %s",
            preflight.safety_category,
        )
        active_tracer.log_summary(
            status="SECURITY_BLOCKED",
            question=question,
            extra={"violation_type": preflight.safety_category},
        )
        return (
            {
                "status": "SECURITY_BLOCKED",
                "question": question,
                "session_id": active_session_id,
                "is_safe": False,
                "safety_category": preflight.safety_category,
                "refusal_reason": preflight.refusal_message,
                "messages": [
                    AIMessage(
                        content=preflight.refusal_message
                        or "Yêu cầu của bạn bị từ chối do vi phạm quy tắc an toàn thông tin."
                    )
                ],
                "data": None,
                "columns": None,
                "sql": None,
                "recharts_config": None,
                "tracer": active_tracer,
            },
            {},
        )

    evaluation = preflight.evaluation
    draft = preflight.intent_draft or (evaluation.intent_draft if evaluation else None)
    if draft is None:
        if preflight.decision == PreflightDecisionType.CLARIFICATION_REQUIRED:
            clarify_q = (
                preflight.clarification_question
                or "Câu hỏi của bạn chưa đủ thông tin rõ ràng. Vui lòng chọn một trong các gợi ý bên dưới."
            )
            active_tracer.log_summary(
                status="CLARIFICATION_REQUIRED", question=question
            )
            return (
                {
                    "status": "CLARIFICATION_REQUIRED",
                    "question": question,
                    "session_id": active_session_id,
                    "is_safe": True,
                    "is_ambiguous": True,
                    "clarification_question": clarify_q,
                    "suggested_options": preflight.suggested_options or [],
                    "ambiguity_type": (
                        evaluation.clarification_reason
                        if evaluation and evaluation.clarification_reason
                        else "AMBIGUOUS_QUESTION"
                    ),
                    "messages": [AIMessage(content=clarify_q)],
                    "data": None,
                    "columns": None,
                    "sql": None,
                    "recharts_config": None,
                    "tracer": active_tracer,
                },
                {},
            )
        return (
            {
                "status": "ERROR",
                "question": question,
                "session_id": active_session_id,
                "error": "Thiếu cấu trúc ý định phân tích (intent_draft). Vui lòng thử lại.",
                "error_code": "PREFLIGHT_SCHEMA_INVALID",
                "error_stage": "preflight_tier2",
                "error_class": "MissingIntentDraft",
                "tracer": active_tracer,
            },
            {},
        )

    effective_scope_state = scope_state
    if effective_scope_state is None:
        # Build minimal ConversationScopeState if caller only provided legacy history/clarification args
        heads: dict[str, ScopeHeadCandidate] = {}
        pending_obj: PendingClarificationState | None = None
        if clarification_context and clarification_turn_id:
            pending_obj = PendingClarificationState(
                turn_id=clarification_turn_id,
                original_question=str(clarification_context[0]),
                clarification_question=str(clarification_context[1]),
                draft=None,
            )
        effective_scope_state = ConversationScopeState(
            eligible_heads=list(heads.values()),
            all_reusable_turns=heads,
            pending_clarification=pending_obj,
            has_any_prior_turns=bool(conversation_history or clarification_context),
        )

    source_identity = _safe_current_source_identity()
    scope_outcome = resolve_turn_scope(
        question=question,
        draft=draft,
        scope_state=effective_scope_state,
        user_context=active_user_context,
        source_identity=source_identity,
        business_reference_date=business_reference_date,
        analytics_timezone=analytics_timezone,
        requested_reference_turn_id=requested_reference_turn_id,
        source_turn_ids=(
            list(preflight.evaluation.source_turn_ids) if preflight.evaluation else None
        ),
    )
    scope_decision = {
            "turn_id": active_user_context.turn_id,
            "stage": "scope_resolution",
            "status": scope_outcome.status,
            "reason": scope_outcome.reason_code or scope_outcome.unavailable_reason,
            "requested_reference_turn_id": scope_outcome.requested_reference_turn_id,
            "resolved_reference_turn_id": scope_outcome.resolved_reference_turn_id,
            "requested_reference_analysis_id": scope_outcome.requested_reference_analysis_id,
            "resolved_reference_analysis_id": scope_outcome.resolved_reference_analysis_id,
            "missing_fields": scope_outcome.missing_fields,
            "missing_fields_before": list(draft.missing_user_inputs),
            "missing_fields_after": list(scope_outcome.missing_fields),
            "source_notice": scope_outcome.source_notice,
            "assumptions": [a.message for a in scope_outcome.context.assumptions]
            if scope_outcome.context else [],
            "context_hash": scope_outcome.context.context_hash
            if scope_outcome.context
            else None,
        }
    active_tracer.log_artifact("01_scope_resolution.json", scope_decision)
    if active_user_context.turn_id:
        emit_trace_event(
            active_session_id, active_user_context.turn_id,
            stage="scope_resolution",
            status="completed" if scope_outcome.status in {"ready", "non_sql"} else "blocked"
            if scope_outcome.status == "blocked_rbac" else "waiting"
            if scope_outcome.status == "clarification_required" else "failed",
            message="Đã xác định trạng thái phạm vi phân tích.",
            terminal_reason=scope_outcome.reason_code or scope_outcome.unavailable_reason,
        )

    if scope_outcome.status == "blocked_rbac":
        from src.utils.audit_logger import AuditEvent, log_audit_event

        log_audit_event(AuditEvent(
            session_id=active_session_id, turn_id=active_user_context.turn_id,
            user_id=active_user_context.user_id, role=active_user_context.role.value,
            question="", sql="", status="BLOCKED_RBAC",
            error_message="scope_authorization_denied",
        ))
        msg = scope_outcome.clarification_question or "Bạn không có quyền truy cập dữ liệu cần thiết."
        active_tracer.log_summary(status="SECURITY_BLOCKED", question=question,
                                  extra={"reason": "access_denied"})
        return ({
            "status": "SECURITY_BLOCKED", "error_code": "BLOCKED_RBAC",
            "question": question, "session_id": active_session_id,
            "is_safe": False, "refusal_reason": msg,
            "messages": [AIMessage(content=msg)],
            "metadata": {"scope_decision": scope_decision}, "tracer": active_tracer,
        }, {})

    if scope_outcome.status == "error":
        msg = scope_outcome.clarification_question or "Không thể xử lý phạm vi phân tích. Vui lòng thử lại."
        active_tracer.log_summary(status="ERROR", question=question,
                                  error="SCOPE_RESOLUTION_ERROR")
        return ({
            "status": "ERROR", "error_code": "SCOPE_RESOLUTION_ERROR",
            "error_stage": "scope_resolution", "error": msg,
            "question": question, "session_id": active_session_id,
            "messages": [AIMessage(content=msg)],
            "metadata": {"scope_decision": scope_decision}, "tracer": active_tracer,
        }, {})

    if (
        scope_outcome.status == "unavailable"
        and scope_outcome.unavailable_reason in {"missing_source", "out_of_domain"}
    ):
        from src.agents.analytics.verification import evaluate_completion
        from src.models.analysis import AnalysisVerification
        from src.models.artifacts import CalloutArtifact, ResponsePackage

        msg = (
            scope_outcome.clarification_question
            or "Kho dữ liệu TPC-H hiện không có dữ liệu nguồn phù hợp để trả lời yêu cầu này."
        )
        ver_init = AnalysisVerification(
            missing_sources=list(scope_outcome.missing_sources or []),
            limitations=[msg],
        )
        comp_st, resp_type, ver_done = evaluate_completion(
            requirements=[
                r.model_dump(mode="json") for r in (scope_outcome.requirements or [])
            ]
            if scope_outcome.requirements
            else None,
            verification=ver_init,
        )
        ver_dump = ver_done.model_dump(mode="json")
        pkg = ResponsePackage(
            status="PARTIAL",
            response_type=resp_type,
            session_id=active_session_id,
            direct_answer=msg,
            detailed_insight=[msg],
            artifacts=[CalloutArtifact(variant="warning", message=msg)],
            executed_queries=[],
            verification=ver_dump,
        ).model_dump(mode="json")
        active_tracer.log_summary(
            status="PARTIAL",
            question=question,
            extra={
                "response_type": resp_type,
                "missing_sources": scope_outcome.missing_sources,
            },
        )
        return (
            {
                "status": comp_st,
                "response_type": resp_type,
                "verification": ver_dump,
                "question": question,
                "original_question": question,
                "session_id": active_session_id,
                "is_safe": True,
                "is_ambiguous": False,
                "messages": [AIMessage(content=msg)],
                "final_answer": msg,
                "response_package": pkg,
                "output_artifacts": pkg["artifacts"],
                "data": None,
                "columns": None,
                "sql": None,
                "recharts_config": None,
                "requirements": [
                    r.model_dump(mode="json")
                    for r in (scope_outcome.requirements or [])
                ],
                "metadata": {"scope_decision": scope_decision},
                "tracer": active_tracer,
            },
            {},
        )

    if scope_outcome.status in {"clarification_required", "unavailable"}:
        clarification_text = preflight.clarification_question or ""
        asks_period = bool(re.search(
            r"\b(?:năm|tháng|quý|kỳ|giai đoạn|thời gian)\s+nào\b|\bwhich\s+(?:year|month|period|quarter)\b",
            clarification_text, re.IGNORECASE,
        ))
        asks_metric = bool(re.search(
            r"\b(?:kpi|chỉ số|thước đo)\s+nào\b|\bwhich\s+(?:metric|kpi)\b",
            clarification_text, re.IGNORECASE,
        ))
        missing_fields = set(scope_outcome.missing_fields)
        use_preflight_question = (
            scope_outcome.status == "clarification_required"
            and preflight.is_safe
            and preflight.decision == PreflightDecisionType.CLARIFICATION_REQUIRED
            and bool(scope_outcome.missing_fields)
            and missing_fields.issubset(draft.missing_user_inputs)
            and not (asks_period and "period" not in missing_fields)
            and not (asks_metric and "metrics" not in missing_fields)
            and bool(preflight.clarification_question)
        )
        clarify_q = (
            (preflight.clarification_question if use_preflight_question else None)
            or scope_outcome.clarification_question
            or "Vui lòng làm rõ thêm chỉ số hoặc khoảng thời gian bạn muốn phân tích."
        )
        opts = (preflight.suggested_options if use_preflight_question else scope_outcome.suggested_options) or []
        pending_payload = scope_outcome.pending_clarification_payload
        if use_preflight_question and pending_payload:
            pending_payload = {**pending_payload, "clarification_question": clarify_q}
        active_tracer.log_summary(
            status="CLARIFICATION_REQUIRED",
            question=question,
            extra={"missing_fields": scope_outcome.missing_fields},
        )
        return (
            {
                "status": "CLARIFICATION_REQUIRED",
                "question": question,
                "session_id": active_session_id,
                "is_safe": True,
                "is_ambiguous": True,
                "clarification_question": clarify_q,
                "suggested_options": opts,
                "ambiguity_type": (
                    ",".join(scope_outcome.missing_fields)
                    if scope_outcome.missing_fields
                    else (
                        evaluation.clarification_reason
                        if evaluation and evaluation.clarification_reason
                        else "AMBIGUOUS_SCOPE"
                    )
                ),
                "missing_fields": scope_outcome.missing_fields,
                "source_notice": scope_outcome.source_notice,
                "metadata": {"scope_decision": scope_decision},
                "pending_clarification": pending_payload,
                "messages": [AIMessage(content=clarify_q)],
                "data": None,
                "columns": None,
                "sql": None,
                "recharts_config": None,
                "tracer": active_tracer,
            },
            {},
        )

    if scope_outcome.status == "non_sql":
        return (
            None,
            {
                "resolved_question": question,
                "original_question": question,
                "analysis_context": None,
                "requirements": [],
                "analysis_mode": None,
                "interaction_kind": scope_outcome.interaction_kind,
                "requested_reference_turn_id": scope_outcome.requested_reference_turn_id,
                "resolved_reference_turn_id": None,
                "business_reference_date": business_reference_date.isoformat(),
                "analytics_timezone": analytics_timezone,
                "resolution": None,
                "binding_payload": None,
            },
        )

    assert scope_outcome.context is not None
    ctx = scope_outcome.context
    # Secondary regex check on derived/merged effective question
    resolved_guard = evaluate_input_preflight_regex(scope_outcome.effective_question)
    if resolved_guard is not None:
        active_tracer.log_artifact(
            "01_resolved_question_guard.json", resolved_guard.model_dump()
        )
        return (
            {
                "status": "SECURITY_BLOCKED",
                "question": question,
                "session_id": active_session_id,
                "is_safe": False,
                "safety_category": resolved_guard.safety_category,
                "refusal_reason": resolved_guard.refusal_message,
                "tracer": active_tracer,
            },
            {},
        )

    from src.agents.analytics.graph import classify_analysis_mode

    inferred_mode = classify_analysis_mode(
        scope_outcome.effective_question,
        analysis_context=ctx,
        requirements=scope_outcome.requirements,
    )
    if ctx.baseline is not None and bool(ctx.dimensions) and len(ctx.metrics) == 1:
        analysis_mode = "DIRECT"
    elif evaluation and evaluation.analysis_mode in {"DIRECT", "MULTI_STEP"}:
        analysis_mode = evaluation.analysis_mode
    else:
        analysis_mode = inferred_mode
    assumptions_text = [a.message for a in ctx.assumptions]
    if ctx.dropped_reference_notice:
        assumptions_text.append(ctx.dropped_reference_notice)
    comparison_record = (
        {
            "kind": ctx.baseline.kind,
            "source": ctx.baseline.source,
            "focal_start": ctx.period.start.isoformat()
            if ctx.period and ctx.period.start
            else None,
            "focal_end_exclusive": ctx.period.end_exclusive.isoformat()
            if ctx.period and ctx.period.end_exclusive
            else None,
            "grain": ctx.baseline.grain,
            "comparison_start": ctx.baseline.start.isoformat(),
            "comparison_end_exclusive": ctx.baseline.end_exclusive.isoformat(),
        }
        if ctx.baseline is not None
        else None
    )
    resolved_date_iso = (
        ctx.business_reference_date.isoformat()
        if ctx.business_reference_date is not None
        else business_reference_date.isoformat()
    )
    resolved_tz = ctx.analytics_timezone or analytics_timezone
    resolution_record = {
        "schema_version": 1,
        "original_question": question,
        "resolved_question": scope_outcome.effective_question,
        "source_turn_ids": (
            [scope_outcome.resolved_reference_turn_id]
            if scope_outcome.resolved_reference_turn_id
            else []
        ),
        "resolution_origin": (
            "persisted"
            if (
                scope_outcome.resolved_reference_turn_id
                or scope_outcome.resolved_reference_analysis_id
            )
            else "standalone"
        ),
        "analysis_mode": analysis_mode,
        "assumptions": assumptions_text,
        "comparison": comparison_record,
        "context_hash": ctx.context_hash,
        "scope_decision": scope_decision,
        "requested_reference_turn_id": scope_outcome.requested_reference_turn_id,
        "resolved_reference_turn_id": scope_outcome.resolved_reference_turn_id,
        "requested_reference_analysis_id": scope_outcome.requested_reference_analysis_id,
        "resolved_reference_analysis_id": scope_outcome.resolved_reference_analysis_id,
        "business_reference_date": resolved_date_iso,
        "analytics_timezone": resolved_tz,
    }
    ctx_dict = ctx.model_dump(mode="json")
    req_dicts = [r.model_dump(mode="json") for r in scope_outcome.requirements]
    binding_payload = {
        **resolution_record,
        "analysis_context": ctx_dict,
        "requirements": req_dicts,
        "_resolution": resolution_record,
    }
    return (
        None,
        {
            "resolved_question": scope_outcome.effective_question,
            "original_question": question,
            "analysis_context": ctx_dict,
            "requirements": req_dicts,
            "analysis_mode": analysis_mode,
            "interaction_kind": "data_analysis",
            "requested_reference_turn_id": scope_outcome.requested_reference_turn_id,
            "resolved_reference_turn_id": scope_outcome.resolved_reference_turn_id,
            "requested_reference_analysis_id": scope_outcome.requested_reference_analysis_id,
            "resolved_reference_analysis_id": scope_outcome.resolved_reference_analysis_id,
            "business_reference_date": resolved_date_iso,
            "analytics_timezone": resolved_tz,
            "resolution": resolution_record,
            "binding_payload": binding_payload,
        },
    )


def _finalize_supervisor_budget(
    result: dict[str, Any], active_budget: Any
) -> dict[str, Any]:
    if active_budget is None:
        return result
    status = str(result.get("status") or "")
    if (
        status != "PENDING_APPROVAL"
        and not active_budget.is_terminal
        and not active_budget.is_paused_waiting_approval
    ):
        terminal_reason = None
        if status == "SECURITY_BLOCKED":
            terminal_reason = "safety_policy_blocked"
        elif status == "ERROR":
            terminal_reason = active_budget.stopped_reason or "technical_failure"
        elif status in {"PARTIAL", "EXECUTION_FAILED", "TIMEOUT"}:
            terminal_reason = active_budget.stopped_reason
        close_query_budget(active_budget, terminal_reason=terminal_reason)
    result["query_budget"] = active_budget
    result["budget_terminal_reason"] = (
        active_budget.terminal_reason or active_budget.stopped_reason
    )
    return result


def _budget_exhausted_supervisor_result(
    *,
    question: str,
    active_session_id: str,
    active_tracer: SessionTracer,
    active_budget: Any,
    exc: BudgetExhaustedError,
    resolution: dict[str, Any] | None = None,
    ctx_dict: dict[str, Any] | None = None,
    req_dicts: list[dict[str, Any]] | None = None,
    requested_ref: str | None = None,
    resolved_ref: str | None = None,
    eff_date: Any = None,
    eff_tz: str | None = None,
) -> dict[str, Any]:
    from src.models.artifacts import AnalysisPlan, CalloutArtifact, TableArtifact

    analytics_res = (
        get_session_analytics(
            active_session_id,
            execution_id=getattr(active_budget, "execution_id", None),
        )
        or {}
    )
    artifacts = list(analytics_res.get("artifacts") or [])
    executed = [
        item for item in artifacts if getattr(item, "status", None) == "SUCCESS"
    ]
    plan = analytics_res.get("plan")
    package = analytics_res.get("response_package")
    output_artifacts = analytics_res.get("output_artifacts")
    primary_sql = analytics_res.get("sql")
    primary_data = analytics_res.get("data")
    primary_columns = analytics_res.get("columns")

    if executed:
        status = "PARTIAL"
        if isinstance(plan, AnalysisPlan):
            for t in plan.tasks:
                if t.status in {"PLANNED", "EXECUTING"}:
                    t.status = "SKIPPED"
                    t.skip_reason = f"Dừng do giới hạn ngân sách ({exc.reason})."
        primary = executed[0]
        if primary_sql is None:
            primary_sql = getattr(primary, "sql", None)
        if primary_data is None:
            raw_rows = getattr(primary, "data", None)
            primary_data = [dict(r) for r in raw_rows] if raw_rows is not None else None
        if primary_columns is None:
            raw_cols = getattr(primary, "columns", None)
            primary_columns = list(raw_cols) if raw_cols is not None else None

        notice = (
            f"Kết quả một phần (lý do dừng: {exc.reason}). "
            f"Đã giữ lại {len(executed)} kết quả hợp lệ trước khi hết ngân sách thực thi."
        )
        if package is None:
            built_items: list[dict[str, Any]] = [
                CalloutArtifact(variant="warning", message=notice).model_dump(
                    mode="json"
                )
            ]
            for art in executed:
                art_data = getattr(art, "data", None) or []
                art_cols = getattr(art, "columns", None) or (
                    list(art_data[0].keys()) if art_data else []
                )
                built_items.append(
                    TableArtifact(
                        task_id=getattr(art, "task_id", "task_1"),
                        title=f"Kết quả {getattr(art, 'task_id', 'task_1')}",
                        columns=art_cols,
                        rows=[dict(r) for r in art_data],
                        total_row_count=len(art_data),
                        data_schema_version=getattr(art, "data_schema_version", None),
                        data_encoding=getattr(art, "data_encoding", None),
                        column_types=dict(getattr(art, "column_types", None) or {}),
                    ).model_dump(mode="json")
                )
            output_artifacts = built_items
            package = {
                "status": "PARTIAL",
                "direct_answer": notice,
                "detailed_insight": [],
                "artifacts": built_items,
                "executed_queries": [
                    {
                        "task_id": getattr(art, "task_id", "task_1"),
                        "sql": getattr(art, "sql", ""),
                    }
                    for art in executed
                ],
            }
            final_answer = notice
        else:
            if isinstance(package, dict):
                package = {**package, "status": "PARTIAL"}
                final_answer = package.get("direct_answer") or notice
            else:
                final_answer = getattr(package, "direct_answer", None) or notice
    else:
        status = (
            "TIMEOUT" if exc.reason == "active_time_exhausted" else "EXECUTION_FAILED"
        )
        final_answer = f"Quá trình phân tích đã dừng sớm do giới hạn ngân sách thực thi ({exc.reason})."
    pkg_data_out = (
        package
        if isinstance(package, dict)
        else (
            package.model_dump(mode="json")
            if package is not None and hasattr(package, "model_dump")
            else None
        )
    )
    ver_dump = analytics_res.get("verification") or (
        pkg_data_out.get("verification") if isinstance(pkg_data_out, dict) else None
    )
    resp_type = analytics_res.get("response_type") or (
        pkg_data_out.get("response_type") if isinstance(pkg_data_out, dict) else None
    )
    if ver_dump is None and executed:
        from src.agents.analytics.verification import (
            evaluate_completion,
            verify_post_execution_sync,
        )

        ver_obj, _dt, _ex = verify_post_execution_sync(
            executed,
            analysis_context=ctx_dict,
            requirements=req_dicts,
            plan=plan,
            query_budget=active_budget,
            require_attempt_lineage=False,
            allow_verification_query=False,
        )
        comp_st, r_type, ver_obj = evaluate_completion(
            analysis_context=ctx_dict,
            requirements=req_dicts,
            verification=ver_obj,
            plan=plan,
            artifacts=artifacts,
            budget_stopped_reason=exc.reason,
            finalize_next_checks=True,
        )
        ver_dump = ver_obj.model_dump(mode="json")
        resp_type = r_type
        status = comp_st
    active_tracer.log_summary(
        status=status,
        question=question,
        error=exc.detail,
        extra={"budget_terminal_reason": exc.reason},
    )
    return {
        "status": status,
        "response_type": resp_type or ("partial" if executed else "error"),
        "verification": ver_dump,
        "question": question,
        "original_question": question,
        "session_id": active_session_id,
        "is_ambiguous": False,
        "error": exc.detail,
        "messages": [AIMessage(content=final_answer)],
        "final_answer": final_answer,
        "tracer": active_tracer,
        "response_package": package,
        "output_artifacts": output_artifacts,
        "artifacts": artifacts or None,
        "plan": plan,
        "sql": primary_sql,
        "data": primary_data,
        "columns": primary_columns,
        "visualization": analytics_res.get("visualization"),
        "turn_resolution": resolution,
        "analysis_context": ctx_dict,
        "requirements": req_dicts or [],
        "requested_reference_turn_id": requested_ref,
        "resolved_reference_turn_id": resolved_ref,
        "business_reference_date": eff_date.isoformat() if eff_date else None,
        "analytics_timezone": eff_tz,
        "query_budget": active_budget,
        "budget_terminal_reason": exc.reason,
    }


def _reconcile_supervisor_verification_payload(
    *,
    status: str,
    final_answer: str,
    package: Any,
    analytics_res: dict[str, Any],
    output_state: dict[str, Any],
    ctx_dict: dict[str, Any] | None,
    req_dicts: list[dict[str, Any]],
    active_budget: Any,
    interaction_kind: str = "data_analysis",
) -> tuple[str, str | None, dict[str, Any] | None, Any, str]:
    pkg_dict = (
        package
        if isinstance(package, dict)
        else (
            package.model_dump(mode="json")
            if package is not None and hasattr(package, "model_dump")
            else None
        )
    )
    ver_dump = (
        analytics_res.get("verification")
        or output_state.get("verification")
        or (pkg_dict.get("verification") if isinstance(pkg_dict, dict) else None)
    )
    resp_type = (
        analytics_res.get("response_type")
        or output_state.get("response_type")
        or (pkg_dict.get("response_type") if isinstance(pkg_dict, dict) else None)
    )
    artifacts = analytics_res.get("artifacts") or output_state.get("artifacts") or []
    plan = output_state.get("plan") or analytics_res.get("plan")
    if ver_dump is None and ctx_dict is not None and artifacts:
        from src.agents.analytics.verification import (
            evaluate_completion,
            verify_post_execution_sync,
        )
        from src.agents.analytics.verification_core.finalization import (
            reconcile_response_package,
        )
        from src.models.artifacts import QueryArtifact, ResponsePackage

        coerced_arts = [
            a if isinstance(a, QueryArtifact) else QueryArtifact.model_validate(a)
            for a in artifacts
            if isinstance(a, (dict, QueryArtifact))
        ]
        if coerced_arts:
            ver_obj, _dt, _ex = verify_post_execution_sync(
                coerced_arts,
                analysis_context=ctx_dict,
                requirements=req_dicts,
                plan=plan,
                query_budget=active_budget,
                require_attempt_lineage=False,
                allow_verification_query=False,
            )
            pkg_obj = (
                ResponsePackage.model_validate(
                    {
                        "session_id": output_state.get("session_id") or "default",
                        **pkg_dict,
                    }
                )
                if isinstance(pkg_dict, dict)
                else ResponsePackage(
                    session_id=str(output_state.get("session_id") or "default"),
                    status=status,
                    direct_answer=final_answer or "",
                )
            )
            finalization = reconcile_response_package(
                package=pkg_obj,
                verification=ver_obj,
                analysis_context=ctx_dict,
                requirements=req_dicts,
                plan=plan,
                artifacts=coerced_arts,
                evaluation=None,
                selected_fact_refs=None,
                llm_next_checks=None,
                terminal_error_status=None,
                budget_stopped_reason=None,
                finalize_next_checks=True,
                validate_narrative=True,
            )
            pkg_obj = finalization.package
            ver_obj = finalization.verification
            comp_st = finalization.completion_status
            r_type = finalization.response_type
            final_answer = pkg_obj.direct_answer or final_answer
            ver_dump = ver_obj.model_dump(mode="json")
            resp_type = r_type
            if comp_st in {"COMPLETED", "PARTIAL"} and status not in {
                "ERROR",
                "FAILED",
                "EXECUTION_FAILED",
                "TIMEOUT",
            }:
                status = comp_st
                pkg_dict = {
                    **pkg_obj.model_dump(mode="json"),
                    "status": comp_st,
                    "response_type": r_type,
                    "verification": ver_dump,
                }
                package = pkg_dict
    elif (
        ver_dump is None
        and ctx_dict is not None
        and not artifacts
        and interaction_kind == "data_analysis"
        and (ctx_dict.get("metrics") or req_dicts or ctx_dict.get("unavailable_reason"))
        and status
        not in {
            "CLARIFICATION_REQUIRED",
            "SECURITY_BLOCKED",
            "PENDING_APPROVAL",
            "ERROR",
            "FAILED",
            "EXECUTION_FAILED",
            "TIMEOUT",
            "CANCELLED",
        }
    ):
        from src.agents.analytics.verification import evaluate_completion
        from src.models.analysis import VerificationFinding

        comp_st, r_type, ver_obj = evaluate_completion(
            analysis_context=ctx_dict,
            requirements=req_dicts,
            verification=None,
            plan=plan,
            artifacts=[],
            finalize_next_checks=True,
        )
        if not ver_obj.missing_sources:
            ver_obj.findings.append(
                VerificationFinding(
                    code="MISSING_ANALYTICS_EXECUTION",
                    stage="completion",
                    severity="error",
                    proof_level="proven_contradiction",
                    message="Lượt phân tích dữ liệu kết thúc mà chưa có kết quả thực thi đã đối soát từ analytics_subagent.",
                )
            )
            ver_obj.overall_verdict = "contradicted"
            comp_st = "PARTIAL"
            r_type = "partial"
            ver_obj.response_type = r_type
        ver_dump = ver_obj.model_dump(mode="json")
        resp_type = r_type
        status = comp_st
        if isinstance(pkg_dict, dict):
            pkg_dict = {
                **pkg_dict,
                "status": comp_st,
                "response_type": r_type,
                "verification": ver_dump,
            }
            package = pkg_dict
    elif isinstance(ver_dump, dict) and ctx_dict is not None:
        from src.agents.analytics.verification import (
            evaluate_completion,
            verify_post_execution_sync,
        )
        from src.agents.analytics.verification_core.finalization import (
            reconcile_response_package,
        )
        from src.models.analysis import AnalysisVerification
        from src.models.artifacts import QueryArtifact, ResponsePackage

        coerced_arts = [
            a if isinstance(a, QueryArtifact) else QueryArtifact.model_validate(a)
            for a in artifacts
            if isinstance(a, (dict, QueryArtifact))
        ]
        ver_obj: AnalysisVerification | None
        try:
            ver_obj = AnalysisVerification.model_validate(ver_dump)
        except Exception:  # noqa: BLE001
            ver_obj = (
                verify_post_execution_sync(
                    coerced_arts,
                    analysis_context=ctx_dict,
                    requirements=req_dicts,
                    plan=plan,
                    query_budget=active_budget,
                    require_attempt_lineage=False,
                    allow_verification_query=False,
                )[0]
                if coerced_arts
                else None
            )
        pkg_direct = (
            pkg_dict.get("direct_answer") if isinstance(pkg_dict, dict) else None
        )
        if ver_obj is not None and (
            not ver_obj.narrative_checked
            or (final_answer and pkg_direct and final_answer != pkg_direct)
        ):
            pkg_obj = (
                ResponsePackage.model_validate(
                    {
                        "session_id": output_state.get("session_id") or "default",
                        **pkg_dict,
                        "direct_answer": final_answer
                        or pkg_dict.get("direct_answer", ""),
                    }
                )
                if isinstance(pkg_dict, dict)
                else ResponsePackage(
                    session_id=str(output_state.get("session_id") or "default"),
                    status=status,
                    direct_answer=final_answer or "",
                )
            )
            finalization = reconcile_response_package(
                package=pkg_obj,
                verification=ver_obj,
                analysis_context=ctx_dict,
                requirements=req_dicts,
                plan=plan,
                artifacts=coerced_arts,
                evaluation=None,
                selected_fact_refs=None,
                llm_next_checks=None,
                terminal_error_status=None,
                budget_stopped_reason=None,
                finalize_next_checks=True,
                validate_narrative=True,
            )
            pkg_obj = finalization.package
            ver_obj = finalization.verification
            comp_st = finalization.completion_status
            r_type = finalization.response_type
            final_answer = pkg_obj.direct_answer or final_answer
            ver_dump = ver_obj.model_dump(mode="json")
            resp_type = r_type
            if comp_st in {"COMPLETED", "PARTIAL"} and status not in {
                "ERROR",
                "FAILED",
                "EXECUTION_FAILED",
                "TIMEOUT",
            }:
                status = comp_st
            if isinstance(pkg_dict, dict):
                pkg_dict = {
                    **pkg_obj.model_dump(mode="json"),
                    "status": status,
                    "response_type": r_type,
                    "verification": ver_dump,
                }
                package = pkg_dict
    return status, resp_type, ver_dump, package, final_answer


def _recover_completed_supervisor_result(
    *,
    exc: Exception,
    question: str,
    active_session_id: str,
    active_tracer: SessionTracer,
    active_budget: Any,
    resolution: dict[str, Any] | None,
    ctx_dict: dict[str, Any] | None,
    req_dicts: list[dict[str, Any]],
    interaction_kind: str,
    requested_ref: str | None,
    resolved_ref: str | None,
    eff_date: date,
    eff_tz: str,
) -> dict[str, Any] | None:
    """Recover verified analytics saved in the same execution_id if only the outer Supervisor prose step failed."""
    exec_id = getattr(active_budget, "execution_id", None)
    analytics_res = get_session_analytics(active_session_id, execution_id=exec_id) or {}
    if not (
        isinstance(analytics_res, dict)
        and analytics_res.get("artifacts")
        and isinstance(analytics_res.get("verification"), dict)
        and analytics_res.get("status") in {"COMPLETED", "PARTIAL"}
    ):
        return None
        logger.warning(
            "Supervisor outer LLM gặp lỗi (%s) sau khi analytics_subagent đã hoàn tất execution_id=%s; khôi phục kết quả đã đối soát.",
            type(exc).__name__,
            exec_id,
        )
    package = analytics_res.get("response_package")
    pkg_dict = (
        package
        if isinstance(package, dict)
        else (package.model_dump() if hasattr(package, "model_dump") else None)
    )
    status = analytics_res.get("status") or (
        pkg_dict.get("status") if isinstance(pkg_dict, dict) else "COMPLETED"
    )
    final_answer = (
        (pkg_dict.get("direct_answer") if isinstance(pkg_dict, dict) else None)
        or analytics_res.get("insight")
        or ""
    )
    status, resp_type, ver_dump, package, final_answer = (
        _reconcile_supervisor_verification_payload(
            status=status,
            final_answer=final_answer,
            package=package,
            analytics_res=analytics_res,
            output_state={},
            ctx_dict=ctx_dict,
            req_dicts=req_dicts,
            active_budget=active_budget,
            interaction_kind=interaction_kind,
        )
    )
    active_tracer.log_summary(status=status, question=question)
    return {
        "status": status,
        "response_type": resp_type,
        "verification": ver_dump,
        "question": question,
        "original_question": question,
        "session_id": active_session_id,
        "intent": "CONVERSATION"
        if interaction_kind in {"greeting", "metadata_question"}
        else None,
        "interaction_kind": interaction_kind,
        "is_ambiguous": False,
        "messages": [AIMessage(content=final_answer)] if final_answer else [],
        "final_answer": final_answer,
        "files": {},
        "tracer": active_tracer,
        "response_package": package,
        "output_artifacts": analytics_res.get("output_artifacts"),
        "artifacts": analytics_res.get("artifacts"),
        "plan": analytics_res.get("plan"),
        "sql": analytics_res.get("sql"),
        "data": analytics_res.get("data"),
        "columns": analytics_res.get("columns"),
        "visualization": analytics_res.get("visualization"),
        "turn_resolution": resolution,
        "analysis_context": ctx_dict,
        "requirements": req_dicts,
        "requested_reference_turn_id": requested_ref,
        "resolved_reference_turn_id": resolved_ref,
        "business_reference_date": eff_date.isoformat(),
        "analytics_timezone": eff_tz,
    }


async def _ainvoke_supervisor_with_transient_backoff(
    active_agent: Any,
    input_state: dict[str, Any],
    *,
    config: dict[str, Any],
    user_context: UserContext,
    active_budget: Any,
) -> Any:
    """Retry transient Gemini 429/503 blips up to 2 times ONLY before any SQL dispatch."""
    from src.agents.analytics.query_budget import (
        dispatched_sql_count,
        remaining_active_seconds,
    )

    for attempt_idx in range(3):
        try:
            return await arun_with_budget_deadline(
                active_budget,
                stage="supervisor_invoke",
                coro_factory=lambda: active_agent.ainvoke(
                    input_state,
                    config=config,
                    context=user_context,
                ),
                is_remote_provider=True,
            )
        except Exception as exc:
            err_name = type(exc).__name__
            if err_name == "BudgetExhaustedError" or attempt_idx >= 2:
                raise
            if active_budget is not None and (
                dispatched_sql_count(active_budget) > 0
                or remaining_active_seconds(active_budget) <= 20.0
            ):
                raise
            err_text = str(exc).upper()
            is_transient = err_name in {
                "GoogleRateLimitError",
                "GoogleAPIError",
                "ResourceExhausted",
                "ServiceUnavailable",
            } or any(
                tok in err_text
                for tok in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE")
            )
            if not is_transient:
                raise
            delay_s = 4.0 * (attempt_idx + 1)
            logger.warning(
                "[Async] Supervisor hit transient provider error (%s); retrying in %.1fs",
                err_name,
                delay_s,
            )
            await asyncio.sleep(delay_s)
    raise RuntimeError("Unreachable retry exit")


def run_supervisor(
    question: str,
    user_context: UserContext | None = None,
    session_id: str | None = None,
    agent: CompiledStateGraph | None = None,
    tracer: SessionTracer | None = None,
    thread_id: str | None = None,
    clarification_llm: BaseChatModel | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    conversation_history: list[dict[str, Any]] | None = None,
    conversation_history_truncated: bool = False,
    clarification_context: tuple[str, str] | None = None,
    clarification_turn_id: str | None = None,
    requested_reference_turn_id: str | None = None,
    scope_state: Any = None,
    bound_context: AnalysisContext | dict[str, Any] | None = None,
    business_reference_date: Any = None,
    analytics_timezone: str | None = None,
    query_budget: Any = None,
    execution_scope: Literal["chat_turn", "cli_turn", "standalone"] = "standalone",
) -> dict[str, Any]:
    """Thực thi câu hỏi phân tích của người dùng qua Deep Agent Supervisor (Đồng bộ)."""
    # 1. Chuẩn hóa Ngữ cảnh & Phiên
    active_user_context = user_context or UserContext(
        user_id="anonymous",
        session_id=session_id or f"sess_{uuid.uuid4().hex[:8]}",
        role=UserRole.ANALYST,
    )
    active_session_id = session_id or active_user_context.session_id
    active_thread_id = thread_id or active_session_id
    active_tracer = tracer or SessionTracer(session_id=active_session_id)
    role_val = (
        active_user_context.role.value
        if hasattr(active_user_context.role, "value")
        else str(active_user_context.role)
    )
    active_budget = query_budget or create_query_budget(
        session_id=active_session_id,
        turn_id=getattr(active_user_context, "turn_id", None),
        owner_user_id=active_user_context.user_id,
        execution_scope=execution_scope,
        role=role_val,
        policy_max_bytes=active_user_context.max_cost_bytes,
    )
    session_token = set_current_session_id(active_session_id)
    budget_token = bind_query_budget(active_budget)
    activate_session_execution(active_session_id, active_budget.execution_id)
    try:
        result = _run_supervisor_impl(
            question=question,
            active_user_context=active_user_context,
            active_session_id=active_session_id,
            active_thread_id=active_thread_id,
            active_tracer=active_tracer,
            agent=agent,
            clarification_llm=clarification_llm,
            checkpointer=checkpointer,
            conversation_history=conversation_history,
            conversation_history_truncated=conversation_history_truncated,
            clarification_context=clarification_context,
            clarification_turn_id=clarification_turn_id,
            requested_reference_turn_id=requested_reference_turn_id,
            scope_state=scope_state,
            bound_context=bound_context,
            business_reference_date=business_reference_date,
            analytics_timezone=analytics_timezone,
            active_budget=active_budget,
        )
        return _finalize_supervisor_budget(result, active_budget)
    finally:
        reset_query_budget(budget_token)
        reset_current_session_id(session_token)


def _run_supervisor_impl(
    *,
    question: str,
    active_user_context: UserContext,
    active_session_id: str,
    active_thread_id: str,
    active_tracer: SessionTracer,
    agent: CompiledStateGraph | None = None,
    clarification_llm: BaseChatModel | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    conversation_history: list[dict[str, Any]] | None = None,
    conversation_history_truncated: bool = False,
    clarification_context: tuple[str, str] | None = None,
    clarification_turn_id: str | None = None,
    requested_reference_turn_id: str | None = None,
    scope_state: Any = None,
    bound_context: AnalysisContext | dict[str, Any] | None = None,
    business_reference_date: Any = None,
    analytics_timezone: str | None = None,
    active_budget: Any = None,
) -> dict[str, Any]:
    logger.info(
        "Khởi chạy Deep Agent Supervisor cho session: %s, user: %s",
        active_session_id,
        active_user_context.user_id,
    )
    active_tracer.log_artifact(
        "00_question.json",
        {
            "question": question,
            "user_id": active_user_context.user_id,
            "role": active_user_context.role.value
            if hasattr(active_user_context.role, "value")
            else str(active_user_context.role),
        },
    )

    # 2. Tier 1 Regex Safety ALWAYS runs on raw `question`
    tier1_block = evaluate_input_preflight_regex(question)
    if tier1_block is not None:
        active_tracer.log_artifact(
            "01_preflight_decision.json", tier1_block.model_dump()
        )
        active_tracer.log_summary(
            status="SECURITY_BLOCKED",
            question=question,
            extra={"violation_type": tier1_block.safety_category},
        )
        return {
            "status": "SECURITY_BLOCKED",
            "question": question,
            "session_id": active_session_id,
            "is_safe": False,
            "safety_category": tier1_block.safety_category,
            "refusal_reason": tier1_block.refusal_message,
            "messages": [
                AIMessage(
                    content=tier1_block.refusal_message
                    or "Yêu cầu của bạn bị từ chối do vi phạm quy tắc an toàn thông tin."
                )
            ],
            "data": None,
            "columns": None,
            "sql": None,
            "recharts_config": None,
            "tracer": active_tracer,
        }

    default_date, default_tz = resolve_business_reference_clock()
    eff_date = business_reference_date or default_date
    eff_tz = analytics_timezone or default_tz

    resolved_question = question
    resolution: dict[str, Any] | None = None
    analysis_mode: str | None = None
    ctx_dict: dict[str, Any] | None = None
    req_dicts: list[dict[str, Any]] = []
    interaction_kind: str = "data_analysis"
    resolved_ref: str | None = None
    requested_ref: str | None = requested_reference_turn_id

    if bound_context is not None:
        bound_obj = (
            bound_context
            if isinstance(bound_context, AnalysisContext)
            else AnalysisContext.model_validate(bound_context)
        )
        ctx_dict = bound_obj.model_dump(mode="json")
        req_dicts = [r.model_dump(mode="json") for r in bound_obj.requirements]
        resolved_question = bound_obj.original_question
        resolved_ref = bound_obj.reference_turn_id
        eff_date = bound_obj.business_reference_date or eff_date
        eff_tz = bound_obj.analytics_timezone or eff_tz
    else:
        (
            heads_summary,
            pending_summary,
            explicit_summary,
            filtered_history,
            filtered_clarification,
            filtered_clarify_tid,
        ) = _build_preflight_context_hints(
            scope_state,
            requested_reference_turn_id,
            clarification_context,
            clarification_turn_id,
            user_context=active_user_context,
            source_identity=_safe_current_source_identity(),
            conversation_history=conversation_history,
        )
        try:
            preflight = run_with_budget_deadline_sync(
                active_budget,
                stage="preflight_tier2",
                sync_fn=lambda: evaluate_input_preflight(
                    question=question,
                    llm=clarification_llm,
                    conversation_history=filtered_history,
                    conversation_history_truncated=conversation_history_truncated
                    or bool(
                        conversation_history
                        and filtered_history is not None
                        and len(filtered_history) < len(conversation_history)
                    ),
                    clarification_context=filtered_clarification,
                    clarification_turn_id=filtered_clarify_tid,
                    eligible_heads_summary=heads_summary,
                    pending_clarification_summary=pending_summary,
                    explicit_reference_summary=explicit_summary,
                    business_reference_date=eff_date,
                    analytics_timezone=eff_tz,
                    require_intent_draft=True,
                ),
                is_remote_provider=clarification_llm is None,
            )
        except BudgetExhaustedError as exc:
            return _budget_exhausted_supervisor_result(
                question=question,
                active_session_id=active_session_id,
                active_tracer=active_tracer,
                active_budget=active_budget,
                exc=exc,
                eff_date=eff_date,
                eff_tz=eff_tz,
            )
        early_return, scope_info = _process_preflight_and_resolve_scope(
            question=question,
            preflight=preflight,
            active_user_context=active_user_context,
            active_session_id=active_session_id,
            active_tracer=active_tracer,
            scope_state=scope_state,
            requested_reference_turn_id=requested_reference_turn_id,
            business_reference_date=eff_date,
            analytics_timezone=eff_tz,
            conversation_history=conversation_history,
            conversation_history_truncated=conversation_history_truncated,
            clarification_context=clarification_context,
            clarification_turn_id=clarification_turn_id,
        )
        if early_return is not None:
            return early_return
        resolved_question = scope_info["resolved_question"]
        ctx_dict = scope_info["analysis_context"]
        req_dicts = scope_info["requirements"]
        analysis_mode = scope_info["analysis_mode"]
        interaction_kind = scope_info["interaction_kind"]
        resolved_ref = scope_info["resolved_reference_turn_id"]
        requested_ref = scope_info["requested_reference_turn_id"]
        resolution = scope_info["resolution"]
        if scope_info.get("business_reference_date"):
            eff_date = date.fromisoformat(str(scope_info["business_reference_date"]))
        if scope_info.get("analytics_timezone"):
            eff_tz = str(scope_info["analytics_timezone"])

    # 3. Stage 2: Thực thi Deep Agent Supervisor
    active_checkpointer = checkpointer or get_default_checkpointer()
    active_agent = agent or create_text2sql_supervisor(checkpointer=active_checkpointer)
    config = {"configurable": {"thread_id": active_thread_id}}
    supervisor_message_text = _build_supervisor_message_content(
        resolved_question,
        ctx_dict,
        req_dicts,
        interaction_kind,
        original_question=question,
    )
    input_state = {
        "messages": [HumanMessage(content=supervisor_message_text)],
        "user_context": active_user_context,
        "session_id": active_session_id,
        "original_question": question,
        "analysis_context": ctx_dict,
        "requirements": req_dicts,
        "business_reference_date": eff_date.isoformat(),
        "analytics_timezone": eff_tz,
    }

    resolution_token = current_resolved_question.set(
        resolved_question if resolved_question != question else None
    )
    original_token = current_original_question.set(question)
    structured_resolution_token = current_resolution.set(resolution)
    analysis_mode_token = current_analysis_mode.set(analysis_mode)
    scope_token = bind_turn_scope(
        TurnScopeBinding(
            user_id=active_user_context.user_id,
            session_id=active_session_id,
            turn_id=active_user_context.turn_id,
            original_question=question,
            analysis_context=ctx_dict,
            requirements=req_dicts,
            business_reference_date=eff_date.isoformat(),
            analytics_timezone=eff_tz,
            requested_reference_turn_id=requested_ref,
            resolved_reference_turn_id=resolved_ref,
        )
    )
    try:
        output_state = run_with_budget_deadline_sync(
            active_budget,
            stage="supervisor_invoke",
            sync_fn=lambda: active_agent.invoke(
                input_state,
                config=config,
                context=active_user_context,
            ),
            is_remote_provider=agent is None,
        )

        messages = output_state.get("messages", [])
        final_answer = extract_message_text(messages[-1].content) if messages else ""
        files = output_state.get("files", {})

        if isinstance(files, dict):
            for fname, fcontent in files.items():
                active_tracer.log_artifact(fname, fcontent)

        is_hitl, hitl_reason, hitl_sql, hitl_bytes = check_hitl_pending(messages)
        if is_hitl:
            logger.info(
                "Phát hiện yêu cầu HITL phê duyệt truy vấn cho session: %s. Lý do: %s",
                active_session_id,
                hitl_reason,
            )
            hitl_answer = (
                f"⚠️ **Truy vấn yêu cầu phê duyệt từ quản trị viên (Human-in-the-loop - HITL)**\n\n"
                f"- **Lý do rủi ro**: {hitl_reason}\n"
                f"- **Dung lượng quét ước tính**: {hitl_bytes or 0:,} bytes\n"
                f"- **Câu lệnh SQL đề xuất**:\n```sql\n{hitl_sql or ''}\n```\n\n"
                f"Vui lòng nhấn **Phê duyệt** để cho phép thực thi hoặc **Từ chối** để hủy bỏ."
            )
            active_tracer.log_summary(
                status="PENDING_APPROVAL",
                question=question,
                extra={"hitl_reason": hitl_reason},
            )
            return {
                "status": "PENDING_APPROVAL",
                "question": question,
                "original_question": question,
                "session_id": active_session_id,
                "is_ambiguous": False,
                "requires_hitl": True,
                "hitl_reason": hitl_reason,
                "sql": hitl_sql,
                "estimated_cost_bytes": hitl_bytes,
                "messages": messages,
                "final_answer": hitl_answer,
                "files": files,
                "tracer": active_tracer,
                "turn_resolution": resolution,
                "analysis_context": ctx_dict,
                "requirements": req_dicts,
                "requested_reference_turn_id": requested_ref,
                "resolved_reference_turn_id": resolved_ref,
                "business_reference_date": eff_date.isoformat(),
                "analytics_timezone": eff_tz,
            }

        is_compromised, last_error = verify_pipeline_execution_integrity(messages)
        if is_compromised:
            logger.warning(
                "Phát hiện truy vấn SQL thất bại toàn bộ nhưng Supervisor cố gắng trả lời. Lỗi: %s",
                last_error,
            )
            final_answer = format_failed_query_fallback_response(
                question=question,
                last_error_message=last_error,
            )
            active_tracer.log_summary(
                status="EXECUTION_FAILED",
                question=question,
                error=last_error,
            )
            return {
                "status": "EXECUTION_FAILED",
                "question": question,
                "original_question": question,
                "session_id": active_session_id,
                "is_ambiguous": False,
                "error": last_error,
                "messages": messages,
                "final_answer": final_answer,
                "files": files,
                "tracer": active_tracer,
                "turn_resolution": resolution,
                "analysis_context": ctx_dict,
                "requirements": req_dicts,
                "requested_reference_turn_id": requested_ref,
                "resolved_reference_turn_id": resolved_ref,
                "business_reference_date": eff_date.isoformat(),
                "analytics_timezone": eff_tz,
            }

        analytics_res = (
            get_session_analytics(
                active_session_id,
                execution_id=getattr(active_budget, "execution_id", None),
            )
            or {}
        )
        package = analytics_res.get("response_package") or output_state.get(
            "response_package"
        )
        if package:
            package_data = (
                package if isinstance(package, dict) else package.model_dump()
            )
            status = package_data.get("status", "COMPLETED")
            final_answer = package_data.get("direct_answer") or final_answer
        else:
            status = analytics_res.get(
                "status", output_state.get("status", "COMPLETED")
            )
        if analytics_res.get("status") == "PARTIAL" and status == "FAILED":
            status = "PARTIAL"
        status, resp_type, ver_dump, package, final_answer = (
            _reconcile_supervisor_verification_payload(
                status=status,
                final_answer=final_answer,
                package=package,
                analytics_res=analytics_res,
                output_state=output_state,
                ctx_dict=ctx_dict,
                req_dicts=req_dicts,
                active_budget=active_budget,
                interaction_kind=interaction_kind,
            )
        )
        active_tracer.log_summary(status=status, question=question)

        return {
            "status": status,
            "response_type": resp_type,
            "verification": ver_dump,
            "question": question,
            "original_question": question,
            "session_id": active_session_id,
            "intent": "CONVERSATION"
            if interaction_kind in {"greeting", "metadata_question"}
            else None,
            "interaction_kind": interaction_kind,
            "is_ambiguous": False,
            "messages": messages,
            "final_answer": final_answer,
            "files": files,
            "tracer": active_tracer,
            "response_package": package,
            "output_artifacts": analytics_res.get("output_artifacts")
            or output_state.get("output_artifacts"),
            "artifacts": analytics_res.get("artifacts")
            or output_state.get("artifacts"),
            "plan": output_state.get("plan") or analytics_res.get("plan"),
            "sql": output_state.get("sql") or analytics_res.get("sql"),
            "data": output_state.get("data") or analytics_res.get("data"),
            "columns": output_state.get("columns") or analytics_res.get("columns"),
            "visualization": output_state.get("visualization")
            or analytics_res.get("visualization"),
            "turn_resolution": resolution,
            "analysis_context": ctx_dict,
            "requirements": req_dicts,
            "requested_reference_turn_id": requested_ref,
            "resolved_reference_turn_id": resolved_ref,
            "business_reference_date": eff_date.isoformat(),
            "analytics_timezone": eff_tz,
        }

    except BudgetExhaustedError as exc:
        return _budget_exhausted_supervisor_result(
            question=question,
            active_session_id=active_session_id,
            active_tracer=active_tracer,
            active_budget=active_budget,
            exc=exc,
            resolution=resolution,
            ctx_dict=ctx_dict,
            req_dicts=req_dicts,
            requested_ref=requested_ref,
            resolved_ref=resolved_ref,
            eff_date=eff_date,
            eff_tz=eff_tz,
        )
    except Exception as exc:
        recovered = _recover_completed_supervisor_result(
            exc=exc,
            question=question,
            active_session_id=active_session_id,
            active_tracer=active_tracer,
            active_budget=active_budget,
            resolution=resolution,
            ctx_dict=ctx_dict,
            req_dicts=req_dicts,
            interaction_kind=interaction_kind,
            requested_ref=requested_ref,
            resolved_ref=resolved_ref,
            eff_date=eff_date,
            eff_tz=eff_tz,
        )
        if recovered is not None:
            return recovered
        logger.exception("Lỗi khi thực thi Deep Agent Supervisor")
        active_tracer.log_summary(
            status="ERROR",
            question=question,
            error=str(exc),
        )
        return {
            "status": "ERROR",
            "question": question,
            "session_id": active_session_id,
            "is_ambiguous": False,
            "error": str(exc),
            "messages": [
                AIMessage(content=f"Đã xảy ra lỗi trong quá trình xử lý: {exc}")
            ],
            "tracer": active_tracer,
        }
    finally:
        reset_turn_scope(scope_token)
        current_analysis_mode.reset(analysis_mode_token)
        current_resolution.reset(structured_resolution_token)
        current_original_question.reset(original_token)
        current_resolved_question.reset(resolution_token)


async def arun_supervisor(
    question: str,
    user_context: UserContext | None = None,
    session_id: str | None = None,
    agent: CompiledStateGraph | None = None,
    tracer: SessionTracer | None = None,
    thread_id: str | None = None,
    clarification_llm: BaseChatModel | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    clarification_context: tuple[str, str] | None = None,
    conversation_history: list[dict[str, Any]] | None = None,
    conversation_history_truncated: bool = False,
    clarification_turn_id: str | None = None,
    bind_resolution: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    requested_reference_turn_id: str | None = None,
    scope_state: Any = None,
    bound_context: AnalysisContext | dict[str, Any] | None = None,
    business_reference_date: Any = None,
    analytics_timezone: str | None = None,
    query_budget: Any = None,
    execution_scope: Literal["chat_turn", "cli_turn", "standalone"] = "standalone",
) -> dict[str, Any]:
    """Thực thi câu hỏi phân tích qua Deep Agent Supervisor (Bất đồng bộ - Async)."""
    active_user_context = user_context or UserContext(
        user_id="anonymous",
        session_id=session_id or f"sess_{uuid.uuid4().hex[:8]}",
        role=UserRole.ANALYST,
    )
    active_session_id = session_id or active_user_context.session_id
    active_thread_id = thread_id or active_session_id
    active_tracer = tracer or SessionTracer(session_id=active_session_id)
    role_val = (
        active_user_context.role.value
        if hasattr(active_user_context.role, "value")
        else str(active_user_context.role)
    )
    active_budget = query_budget or create_query_budget(
        session_id=active_session_id,
        turn_id=getattr(active_user_context, "turn_id", None),
        owner_user_id=active_user_context.user_id,
        execution_scope=execution_scope,
        role=role_val,
        policy_max_bytes=active_user_context.max_cost_bytes,
    )
    session_token = set_current_session_id(active_session_id)
    budget_token = bind_query_budget(active_budget)
    activate_session_execution(active_session_id, active_budget.execution_id)
    try:
        result = await _arun_supervisor_impl(
            question=question,
            active_user_context=active_user_context,
            active_session_id=active_session_id,
            active_thread_id=active_thread_id,
            active_tracer=active_tracer,
            agent=agent,
            clarification_llm=clarification_llm,
            checkpointer=checkpointer,
            clarification_context=clarification_context,
            conversation_history=conversation_history,
            conversation_history_truncated=conversation_history_truncated,
            clarification_turn_id=clarification_turn_id,
            bind_resolution=bind_resolution,
            requested_reference_turn_id=requested_reference_turn_id,
            scope_state=scope_state,
            bound_context=bound_context,
            business_reference_date=business_reference_date,
            analytics_timezone=analytics_timezone,
            active_budget=active_budget,
        )
        return _finalize_supervisor_budget(result, active_budget)
    finally:
        reset_query_budget(budget_token)
        reset_current_session_id(session_token)


async def _arun_supervisor_impl(
    *,
    question: str,
    active_user_context: UserContext,
    active_session_id: str,
    active_thread_id: str,
    active_tracer: SessionTracer,
    agent: CompiledStateGraph | None = None,
    clarification_llm: BaseChatModel | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    clarification_context: tuple[str, str] | None = None,
    conversation_history: list[dict[str, Any]] | None = None,
    conversation_history_truncated: bool = False,
    clarification_turn_id: str | None = None,
    bind_resolution: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    requested_reference_turn_id: str | None = None,
    scope_state: Any = None,
    bound_context: AnalysisContext | dict[str, Any] | None = None,
    business_reference_date: Any = None,
    analytics_timezone: str | None = None,
    active_budget: Any = None,
) -> dict[str, Any]:
    logger.info(
        "[Async] Khởi chạy Deep Agent Supervisor cho session: %s", active_session_id
    )
    active_tracer.log_artifact(
        "00_question.json",
        {
            "question": question,
            "user_id": active_user_context.user_id,
            "role": active_user_context.role.value
            if hasattr(active_user_context.role, "value")
            else str(active_user_context.role),
        },
    )

    # 1. Tier 1 Regex Safety ALWAYS runs on raw `question`
    tier1_block = evaluate_input_preflight_regex(question)
    if tier1_block is not None:
        active_tracer.log_artifact(
            "01_preflight_decision.json", tier1_block.model_dump()
        )
        active_tracer.log_summary(
            status="SECURITY_BLOCKED",
            question=question,
            extra={"violation_type": tier1_block.safety_category},
        )
        return {
            "status": "SECURITY_BLOCKED",
            "question": question,
            "session_id": active_session_id,
            "is_safe": False,
            "safety_category": tier1_block.safety_category,
            "refusal_reason": tier1_block.refusal_message,
            "messages": [
                AIMessage(
                    content=tier1_block.refusal_message
                    or "Yêu cầu của bạn bị từ chối do vi phạm quy tắc an toàn thông tin."
                )
            ],
            "data": None,
            "columns": None,
            "sql": None,
            "recharts_config": None,
            "tracer": active_tracer,
        }

    default_date, default_tz = resolve_business_reference_clock()
    eff_date = business_reference_date or default_date
    eff_tz = analytics_timezone or default_tz

    resolved_question = question
    resolution: dict[str, Any] | None = None
    analysis_mode: str | None = None
    ctx_dict: dict[str, Any] | None = None
    req_dicts: list[dict[str, Any]] = []
    interaction_kind: str = "data_analysis"
    resolved_ref: str | None = None
    requested_ref: str | None = requested_reference_turn_id

    if bound_context is not None:
        bound_obj = (
            bound_context
            if isinstance(bound_context, AnalysisContext)
            else AnalysisContext.model_validate(bound_context)
        )
        ctx_dict = bound_obj.model_dump(mode="json")
        req_dicts = [r.model_dump(mode="json") for r in bound_obj.requirements]
        resolved_question = bound_obj.original_question
        resolved_ref = bound_obj.reference_turn_id
        eff_date = bound_obj.business_reference_date or eff_date
        eff_tz = bound_obj.analytics_timezone or eff_tz
    else:
        (
            heads_summary,
            pending_summary,
            explicit_summary,
            filtered_history,
            filtered_clarification,
            filtered_clarify_tid,
        ) = _build_preflight_context_hints(
            scope_state,
            requested_reference_turn_id,
            clarification_context,
            clarification_turn_id,
            user_context=active_user_context,
            source_identity=_safe_current_source_identity(),
            conversation_history=conversation_history,
        )
        try:
            preflight = await arun_with_budget_deadline(
                active_budget,
                stage="preflight_tier2",
                sync_fn=lambda: evaluate_input_preflight(
                    question=question,
                    llm=clarification_llm,
                    conversation_history=filtered_history,
                    conversation_history_truncated=conversation_history_truncated
                    or bool(
                        conversation_history
                        and filtered_history is not None
                        and len(filtered_history) < len(conversation_history)
                    ),
                    clarification_context=filtered_clarification,
                    clarification_turn_id=filtered_clarify_tid,
                    eligible_heads_summary=heads_summary,
                    pending_clarification_summary=pending_summary,
                    explicit_reference_summary=explicit_summary,
                    business_reference_date=eff_date,
                    analytics_timezone=eff_tz,
                    require_intent_draft=True,
                ),
                is_remote_provider=clarification_llm is None,
            )
        except BudgetExhaustedError as exc:
            return _budget_exhausted_supervisor_result(
                question=question,
                active_session_id=active_session_id,
                active_tracer=active_tracer,
                active_budget=active_budget,
                exc=exc,
                eff_date=eff_date,
                eff_tz=eff_tz,
            )
        early_return, scope_info = _process_preflight_and_resolve_scope(
            question=question,
            preflight=preflight,
            active_user_context=active_user_context,
            active_session_id=active_session_id,
            active_tracer=active_tracer,
            scope_state=scope_state,
            requested_reference_turn_id=requested_reference_turn_id,
            business_reference_date=eff_date,
            analytics_timezone=eff_tz,
            conversation_history=conversation_history,
            conversation_history_truncated=conversation_history_truncated,
            clarification_context=clarification_context,
            clarification_turn_id=clarification_turn_id,
        )
        if early_return is not None:
            return early_return
        resolved_question = scope_info["resolved_question"]
        ctx_dict = scope_info["analysis_context"]
        req_dicts = scope_info["requirements"]
        analysis_mode = scope_info["analysis_mode"]
        interaction_kind = scope_info["interaction_kind"]
        resolved_ref = scope_info["resolved_reference_turn_id"]
        requested_ref = scope_info["requested_reference_turn_id"]
        resolution = scope_info["resolution"]
        if scope_info.get("business_reference_date"):
            eff_date = date.fromisoformat(str(scope_info["business_reference_date"]))
        if scope_info.get("analytics_timezone"):
            eff_tz = str(scope_info["analytics_timezone"])
        if (
            bind_resolution is not None
            and scope_info.get("binding_payload") is not None
        ):
            await bind_resolution(scope_info["binding_payload"])

    # 2. Invoke Agent bất đồng bộ qua ainvoke (sau khi đã CAS-bind context)
    config = {"configurable": {"thread_id": active_thread_id}}
    supervisor_message_text = _build_supervisor_message_content(
        resolved_question,
        ctx_dict,
        req_dicts,
        interaction_kind,
        original_question=question,
    )
    current_message = HumanMessage(content=supervisor_message_text, id=uuid.uuid4().hex)
    input_state = {
        "messages": [current_message],
        "user_context": active_user_context,
        "session_id": active_session_id,
        "original_question": question,
        "analysis_context": ctx_dict,
        "requirements": req_dicts,
        "business_reference_date": eff_date.isoformat(),
        "analytics_timezone": eff_tz,
    }

    resolution_token = current_resolved_question.set(
        resolved_question if resolved_question != question else None
    )
    original_token = current_original_question.set(question)
    structured_resolution_token = current_resolution.set(resolution)
    analysis_mode_token = current_analysis_mode.set(analysis_mode)
    scope_token = bind_turn_scope(
        TurnScopeBinding(
            user_id=active_user_context.user_id,
            session_id=active_session_id,
            turn_id=active_user_context.turn_id,
            original_question=question,
            analysis_context=ctx_dict,
            requirements=req_dicts,
            business_reference_date=eff_date.isoformat(),
            analytics_timezone=eff_tz,
            requested_reference_turn_id=requested_ref,
            resolved_reference_turn_id=resolved_ref,
        )
    )
    try:
        if agent is not None:
            if isinstance(getattr(agent, "checkpointer", None), SqliteSaver):
                raise ValueError(
                    "Agent được truyền vào arun_supervisor đang sử dụng SqliteSaver đồng bộ. "
                    "Vui lòng biên dịch agent với AsyncSqliteSaver hoặc MemorySaver, "
                    "hoặc không truyền tham số agent để arun_supervisor tự động quản lý async checkpointer."
                )
            output_state = await arun_with_budget_deadline(
                active_budget,
                stage="supervisor_invoke",
                coro_factory=lambda: agent.ainvoke(
                    input_state,
                    config=config,
                    context=active_user_context,
                ),
                is_remote_provider=False,
            )
        elif checkpointer is not None:
            if isinstance(checkpointer, SqliteSaver):
                raise ValueError(
                    "Checkpointer được truyền vào arun_supervisor là SqliteSaver đồng bộ. "
                    "Vui lòng sử dụng AsyncSqliteSaver hoặc MemorySaver."
                )
            active_agent = (
                create_text2sql_supervisor(checkpointer=checkpointer)
                if active_budget is not None
                else get_supervisor_agent_singleton(checkpointer=checkpointer)
            )
            output_state = await _ainvoke_supervisor_with_transient_backoff(
                active_agent,
                input_state,
                config=config,
                user_context=active_user_context,
                active_budget=active_budget,
            )
        elif _shared_async_checkpointer is not None:
            active_agent = (
                create_text2sql_supervisor(checkpointer=_shared_async_checkpointer)
                if active_budget is not None
                else get_supervisor_agent_singleton()
            )
            output_state = await _ainvoke_supervisor_with_transient_backoff(
                active_agent,
                input_state,
                config=config,
                user_context=active_user_context,
                active_budget=active_budget,
            )
        else:
            settings = get_settings()
            db_path = Path(settings.checkpoints_db_path).resolve()
            db_path.parent.mkdir(parents=True, exist_ok=True)
            async with AsyncSqliteSaver.from_conn_string(str(db_path)) as async_saver:
                await async_saver.setup()
                active_agent = create_text2sql_supervisor(checkpointer=async_saver)
                output_state = await _ainvoke_supervisor_with_transient_backoff(
                    active_agent,
                    input_state,
                    config=config,
                    user_context=active_user_context,
                    active_budget=active_budget,
                )

        messages = output_state.get("messages", [])
        final_answer = extract_message_text(messages[-1].content) if messages else ""
        files = output_state.get("files", {})

        if isinstance(files, dict):
            for fname, fcontent in files.items():
                active_tracer.log_artifact(fname, fcontent)

        current_index = next(
            (
                index
                for index, message in enumerate(messages)
                if getattr(message, "id", None) == current_message.id
            ),
            next(
                (
                    index
                    for index in range(len(messages) - 1, -1, -1)
                    if isinstance(messages[index], HumanMessage)
                    and messages[index].content == question
                ),
                len(messages),
            ),
        )
        messages = messages[current_index:]
        is_hitl, hitl_reason, hitl_sql, hitl_bytes = check_hitl_pending(messages)
        if is_hitl:
            logger.info(
                "[Async] Phát hiện yêu cầu HITL phê duyệt truy vấn cho session: %s. Lý do: %s",
                active_session_id,
                hitl_reason,
            )
            hitl_answer = (
                f"⚠️ **Truy vấn yêu cầu phê duyệt từ quản trị viên (Human-in-the-loop - HITL)**\n\n"
                f"- **Lý do rủi ro**: {hitl_reason}\n"
                f"- **Dung lượng quét ước tính**: {hitl_bytes or 0:,} bytes\n"
                f"- **Câu lệnh SQL đề xuất**:\n```sql\n{hitl_sql or ''}\n```\n\n"
                f"Vui lòng nhấn **Phê duyệt** để cho phép thực thi hoặc **Từ chối** để hủy bỏ."
            )
            active_tracer.log_summary(
                status="PENDING_APPROVAL",
                question=question,
                extra={"hitl_reason": hitl_reason},
            )
            return {
                "status": "PENDING_APPROVAL",
                "question": question,
                "original_question": question,
                "session_id": active_session_id,
                "is_ambiguous": False,
                "requires_hitl": True,
                "hitl_reason": hitl_reason,
                "sql": hitl_sql,
                "estimated_cost_bytes": hitl_bytes,
                "messages": messages,
                "final_answer": hitl_answer,
                "files": files,
                "tracer": active_tracer,
                "turn_resolution": resolution,
                "analysis_context": ctx_dict,
                "requirements": req_dicts,
                "requested_reference_turn_id": requested_ref,
                "resolved_reference_turn_id": resolved_ref,
                "business_reference_date": eff_date.isoformat(),
                "analytics_timezone": eff_tz,
            }

        is_compromised, last_error = verify_pipeline_execution_integrity(messages)
        if is_compromised:
            logger.warning(
                "[Async] Phát hiện truy vấn SQL thất bại toàn bộ nhưng Supervisor cố gắng trả lời. Lỗi: %s",
                last_error,
            )
            final_answer = format_failed_query_fallback_response(
                question=question,
                last_error_message=last_error,
            )
            active_tracer.log_summary(
                status="EXECUTION_FAILED",
                question=question,
                error=last_error,
            )
            return {
                "status": "EXECUTION_FAILED",
                "question": question,
                "original_question": question,
                "session_id": active_session_id,
                "is_ambiguous": False,
                "error": last_error,
                "messages": messages,
                "final_answer": final_answer,
                "files": files,
                "tracer": active_tracer,
                "turn_resolution": resolution,
                "analysis_context": ctx_dict,
                "requirements": req_dicts,
                "requested_reference_turn_id": requested_ref,
                "resolved_reference_turn_id": resolved_ref,
                "business_reference_date": eff_date.isoformat(),
                "analytics_timezone": eff_tz,
            }

        analytics_res = (
            get_session_analytics(
                active_session_id,
                execution_id=getattr(active_budget, "execution_id", None),
            )
            or {}
        )
        package = analytics_res.get("response_package") or output_state.get(
            "response_package"
        )
        if package:
            package_data = (
                package if isinstance(package, dict) else package.model_dump()
            )
            status = package_data.get("status", "COMPLETED")
            final_answer = package_data.get("direct_answer") or final_answer
        else:
            status = analytics_res.get(
                "status", output_state.get("status", "COMPLETED")
            )
        if analytics_res.get("status") == "PARTIAL" and status == "FAILED":
            status = "PARTIAL"
        status, resp_type, ver_dump, package, final_answer = (
            _reconcile_supervisor_verification_payload(
                status=status,
                final_answer=final_answer,
                package=package,
                analytics_res=analytics_res,
                output_state=output_state,
                ctx_dict=ctx_dict,
                req_dicts=req_dicts,
                active_budget=active_budget,
                interaction_kind=interaction_kind,
            )
        )
        active_tracer.log_summary(status=status, question=question)

        return {
            "status": status,
            "response_type": resp_type,
            "verification": ver_dump,
            "question": question,
            "original_question": question,
            "session_id": active_session_id,
            "intent": "CONVERSATION"
            if interaction_kind in {"greeting", "metadata_question"}
            else None,
            "interaction_kind": interaction_kind,
            "is_ambiguous": False,
            "messages": messages,
            "final_answer": final_answer,
            "files": files,
            "tracer": active_tracer,
            "response_package": package,
            "output_artifacts": analytics_res.get("output_artifacts")
            or output_state.get("output_artifacts"),
            "artifacts": analytics_res.get("artifacts")
            or output_state.get("artifacts"),
            "plan": output_state.get("plan") or analytics_res.get("plan"),
            "sql": output_state.get("sql") or analytics_res.get("sql"),
            "data": output_state.get("data") or analytics_res.get("data"),
            "columns": output_state.get("columns") or analytics_res.get("columns"),
            "visualization": output_state.get("visualization")
            or analytics_res.get("visualization"),
            "turn_resolution": resolution,
            "analysis_context": ctx_dict,
            "requirements": req_dicts,
            "requested_reference_turn_id": requested_ref,
            "resolved_reference_turn_id": resolved_ref,
            "business_reference_date": eff_date.isoformat(),
            "analytics_timezone": eff_tz,
        }

    except BudgetExhaustedError as exc:
        return _budget_exhausted_supervisor_result(
            question=question,
            active_session_id=active_session_id,
            active_tracer=active_tracer,
            active_budget=active_budget,
            exc=exc,
            resolution=resolution,
            ctx_dict=ctx_dict,
            req_dicts=req_dicts,
            requested_ref=requested_ref,
            resolved_ref=resolved_ref,
            eff_date=eff_date,
            eff_tz=eff_tz,
        )
    except Exception as exc:
        recovered = _recover_completed_supervisor_result(
            exc=exc,
            question=question,
            active_session_id=active_session_id,
            active_tracer=active_tracer,
            active_budget=active_budget,
            resolution=resolution,
            ctx_dict=ctx_dict,
            req_dicts=req_dicts,
            interaction_kind=interaction_kind,
            requested_ref=requested_ref,
            resolved_ref=resolved_ref,
            eff_date=eff_date,
            eff_tz=eff_tz,
        )
        if recovered is not None:
            return recovered
        logger.exception("[Async] Lỗi thực thi Deep Agent Supervisor")
        active_tracer.log_summary(
            status="ERROR",
            question=question,
            error=str(exc),
        )
        return {
            "status": "ERROR",
            "question": question,
            "session_id": active_session_id,
            "is_ambiguous": False,
            "error": str(exc),
            "messages": [
                AIMessage(content=f"Đã xảy ra lỗi trong quá trình xử lý: {exc}")
            ],
            "tracer": active_tracer,
        }
    finally:
        reset_turn_scope(scope_token)
        current_resolution.reset(structured_resolution_token)
        current_original_question.reset(original_token)
        current_resolved_question.reset(resolution_token)
        current_analysis_mode.reset(analysis_mode_token)


__all__ = [
    "DEFAULT_SUPERVISOR_MEMORY",
    "DEFAULT_SUPERVISOR_SKILLS",
    "arun_supervisor",
    "check_hitl_pending",
    "create_text2sql_supervisor",
    "extract_message_text",
    "format_failed_query_fallback_response",
    "get_default_checkpointer",
    "get_shared_async_checkpointer",
    "get_supervisor_agent_singleton",
    "get_supervisor_subagents",
    "reset_default_checkpointer",
    "reset_supervisor_agent_singleton",
    "run_supervisor",
    "set_shared_async_checkpointer",
    "verify_pipeline_execution_integrity",
]
