"""Cấu hình và fixtures dùng chung cho toàn bộ test suites."""

import uuid
from collections.abc import AsyncIterator, Awaitable, Callable, Generator
from pathlib import Path

import pytest

from src.agents.control_pipeline.pending_store import PendingApproval
from src.models.rbac import UserContext, UserRole
from src.utils.audit_logger import AuditLogger
from src.utils.db_connector import DuckDBConnector
from src.utils.tpch_seeder import seed_tpch_data


@pytest.fixture(scope="session")
def shared_tpcds_connector() -> Generator[DuckDBConnector]:
    """Fixture DuckDB in-memory tương thích ngược trỏ về 8 bảng TPC-H."""
    conn = seed_tpch_data(db_path=":memory:", scale_factor=0.01)
    connector = DuckDBConnector(connection=conn)
    yield connector
    conn.close()


@pytest.fixture(scope="session")
def shared_tpch_connector() -> Generator[DuckDBConnector]:
    """Fixture DuckDB in-memory với 8 bảng TPC-H dùng chung (cho các test chưa chuyển đổi)."""
    conn = seed_tpch_data(db_path=":memory:", scale_factor=0.01)
    connector = DuckDBConnector(connection=conn)
    yield connector
    conn.close()


@pytest.fixture
def default_user_context() -> UserContext:
    """Fixture cung cấp UserContext chuẩn cho vai trò Analyst."""
    return UserContext(
        user_id="analyst_test",
        session_id="session_test_default",
        role=UserRole.ANALYST,
    )


@pytest.fixture
def admin_user_context() -> UserContext:
    """Fixture cung cấp UserContext chuẩn cho vai trò Admin."""
    return UserContext(
        user_id="admin_test",
        session_id="session_admin_default",
        role=UserRole.ADMIN,
    )


@pytest.fixture
def temp_audit_logger(tmp_path: Path) -> AuditLogger:
    """Fixture cung cấp AuditLogger ghi ra file JSONL tạm thời."""
    log_file = tmp_path / "test_audit.jsonl"
    return AuditLogger(log_file_path=str(log_file))


@pytest.fixture
async def api_db(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncIterator[None]:
    """Cô lập Application DB của test API, kể cả khi checkout có .env."""
    from src.config import get_settings
    from src.database import session

    monkeypatch.setattr(
        get_settings(),
        "database_url",
        f"sqlite+aiosqlite:///{(tmp_path / 'app.db').as_posix()}",
    )
    monkeypatch.setattr(session, "_async_engine", None)
    monkeypatch.setattr(session, "_async_session_factory", None)
    await session.init_db()
    try:
        yield
    finally:
        await session.get_engine().dispose()


@pytest.fixture
def api_headers(api_db: None) -> Callable[[str], Awaitable[dict[str, str]]]:
    """Tạo tài khoản trong DB thử và phát JWT bằng dịch vụ của ứng dụng."""
    from src.database.models import User
    from src.database.session import get_session_factory
    from src.services.auth_service import create_access_token

    async def create(role: str = "Analyst") -> dict[str, str]:
        async with get_session_factory()() as db:
            email = f"test-{uuid.uuid4().hex}@example.com"
            user = User(
                email=email,
                full_name="API Test",
                role=role,
                hashed_password="unused",
            )
            db.add(user)
            await db.commit()
            token = create_access_token(user.id, email, role)
        return {"Authorization": f"Bearer {token}"}

    return create


@pytest.fixture
def bind_pending_turn(
    api_db: None,
) -> Callable[[PendingApproval], Awaitable[dict[str, str]]]:
    """Seed the saved conversation and turn for a pending-store execution test."""
    from src.agents.control_pipeline.pending_store import get_pending_store
    from src.database.models import Conversation, Message, User
    from src.database.session import get_session_factory
    from src.models.api_schemas import QueryResponse
    from src.models.artifacts import AnalysisPlan, AnalysisTask
    from src.models.rbac import UserContext
    from src.services.auth_service import create_access_token

    async def bind(pending: PendingApproval) -> dict[str, str]:
        from src.agents.analytics.query_budget import (
            create_query_budget,
            mark_attempt_waiting_approval,
            pause_for_approval,
            reserve_sql_attempt,
            sha256_sql,
        )
        from src.utils.db_connector import get_current_source_identity

        turn_id = uuid.uuid4()
        pending.turn_id = str(turn_id)
        pending.task_id = pending.task_id or "task_1"
        pending.plan_id = pending.plan_id or f"plan_{uuid.uuid4().hex}"
        if pending.user_context is None:
            pending.user_context = UserContext(
                user_id=uuid.uuid4().hex, session_id=pending.session_id
            )
        pending.user_context = pending.user_context.model_copy(
            update={"session_id": pending.session_id, "turn_id": str(turn_id)}
        )
        if pending.source_identity is None:
            pending.source_identity = get_current_source_identity().model_dump(
                mode="json"
            )
        if pending.snapshot is None:
            plan_obj = AnalysisPlan(
                plan_id=pending.plan_id,
                goal="Câu hỏi thử",
                tasks=[
                    AnalysisTask(
                        task_id=pending.task_id,
                        plan_id=pending.plan_id,
                        description="Câu hỏi thử",
                        status="BLOCKED_HITL",
                    )
                ],
            )
            role_val = (
                pending.user_context.role.value
                if pending.user_context and hasattr(pending.user_context.role, "value")
                else "analyst"
            )
            budget = create_query_budget(
                session_id=pending.session_id,
                turn_id=str(turn_id),
                owner_user_id=pending.user_context.user_id
                if pending.user_context
                else None,
                execution_scope="chat_turn",
                role=role_val,
                policy_max_bytes=pending.user_context.max_cost_bytes
                if pending.user_context
                else None,
            )
            attempt, _ = reserve_sql_attempt(
                budget,
                plan_id=pending.plan_id,
                task_id=pending.task_id,
                kind="primary",
                sql=pending.sql,
            )
            assert attempt is not None
            mark_attempt_waiting_approval(
                budget,
                attempt.attempt_id,
                approval_id=pending.approval_id,
                sanitized_sql=pending.sql,
            )
            pause_for_approval(
                budget,
                approval_id=pending.approval_id,
                approved_sql=pending.sql,
                source_identity=pending.source_identity,
            )
            pending.snapshot = {
                "snapshot_version": 1,
                "question": "Câu hỏi thử",
                "analysis_mode": "DIRECT",
                "source_identity": pending.source_identity,
                "reserved_attempt_id": attempt.attempt_id,
                "approved_sql_hash": sha256_sql(pending.sql),
                "query_budget": budget.model_dump(mode="json"),
                "plan": plan_obj.model_dump(mode="json"),
                "artifacts": [],
            }
        response = QueryResponse(
            session_id=pending.session_id,
            turn_id=turn_id,
            approval_id=pending.approval_id,
            question="Câu hỏi thử",
            status="PENDING_APPROVAL",
            requires_hitl=True,
            sql=pending.sql,
        )
        async with get_session_factory()() as db:
            user = User(
                id=pending.user_context.user_id
                if pending.user_context
                else uuid.uuid4().hex,
                email=f"{uuid.uuid4().hex}@example.com",
                full_name="Test",
                role="Analyst",
                hashed_password="unused",
            )
            db.add(user)
            if pending.user_context is None:
                pending.user_context = UserContext(
                    user_id=user.id, session_id=pending.session_id
                )
            get_pending_store().save(pending)
            await db.flush()
            db.add(Conversation(id=pending.session_id, user_id=user.id))
            await db.flush()
            db.add_all(
                [
                    Message(
                        conversation_id=pending.session_id,
                        sender="user",
                        turn_id=str(turn_id),
                        content=response.question,
                    ),
                    Message(
                        conversation_id=pending.session_id,
                        sender="assistant",
                        turn_id=str(turn_id),
                        content="Chờ duyệt",
                        status=response.status,
                        metadata_json={
                            **response.model_dump(mode="json"),
                            "_approval_id": pending.approval_id,
                        },
                    ),
                ]
            )
            await db.commit()
            return {
                "Authorization": f"Bearer {create_access_token(user.id, user.email, user.role)}"
            }

    return bind
