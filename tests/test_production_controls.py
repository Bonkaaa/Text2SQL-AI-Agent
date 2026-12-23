from uuid import uuid4

import httpx
import pytest
from sqlalchemy import select

from scripts.provision_user import provision
from src.api import usage_limits
from src.api.main import app
from src.config import Settings, get_settings
from src.database.models import Message, User
from src.database.session import get_session_factory
from src.models.rbac import UserRole
from src.services.auth_service import decode_access_token


def test_production_settings_are_closed_by_default() -> None:
    settings = Settings(app_env="production", jwt_secret_key="x" * 40, _env_file=None)
    assert settings.allowed_cors_origins == []
    assert not settings.registration_enabled
    assert settings.enforce_rate_limits
    with pytest.raises(ValueError):
        Settings(app_env="production", jwt_secret_key="x" * 40, cors_origins=["*"])
    with pytest.raises(ValueError):
        Settings(
            app_env="production",
            jwt_secret_key="x" * 40,
            cors_origins=["http://example.com"],
        )


def test_limiter_atomic_windows_and_capacity() -> None:
    now = [10.0]
    limiter = usage_limits.SlidingWindowLimiter(clock=lambda: now[0])
    assert limiter.consume([("ip", 2, 10), ("account", 1, 10)], 2) is None
    assert limiter.consume([("ip", 2, 10), ("account", 1, 10)], 2) == 10
    assert len(limiter.windows["ip"].events) == 1
    assert limiter.consume([("other", 1, 10)], 2) == 1
    now[0] = 20.0
    assert limiter.consume([("other", 1, 10)], 2) is None


@pytest.mark.asyncio
async def test_auth_limits_and_closed_registration(
    api_db: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "public_registration_enabled", False)
    monkeypatch.setattr(settings, "rate_limits_enabled", True)
    monkeypatch.setattr(settings, "login_account_limit", 2)
    monkeypatch.setattr(usage_limits, "_limiter", usage_limits.SlidingWindowLimiter())
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "new@example.com",
                "password": "test-password-123",
                "full_name": "Test User",
            },
        )
        assert response.status_code == 403
        assert (await client.get("/api/v1/auth/options")).json() == {
            "registration_enabled": False
        }
        for _ in range(2):
            assert (
                await client.post(
                    "/api/v1/auth/login",
                    json={"email": "missing@example.com", "password": "wrong"},
                )
            ).status_code == 401
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "MISSING@example.com", "password": "wrong"},
        )
        assert response.status_code == 429
        assert int(response.headers["Retry-After"]) > 0


@pytest.mark.asyncio
async def test_provision_is_idempotent_and_never_promotes(api_db: None) -> None:
    email = "operator@example.com"
    assert (
        await provision(email, "Operator", "test-password-123", UserRole.ADMIN)
        == "Account created."
    )
    assert "already exists" in await provision(
        email, "Operator", "another-password-123", UserRole.ADMIN
    )
    with pytest.raises(ValueError, match="different role"):
        await provision(email, "Operator", "test-password-123", UserRole.ANALYST)
    async with get_session_factory()() as db:
        user = await db.scalar(select(User).where(User.email == email))
        assert user is not None and user.role == "Admin"


@pytest.mark.asyncio
async def test_ai_quota_is_per_account_and_rejects_before_persistence(
    api_headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = await api_headers("Analyst")
    other = await api_headers("Analyst")
    claims = decode_access_token(headers["Authorization"].removeprefix("Bearer "))
    other_claims = decode_access_token(other["Authorization"].removeprefix("Bearer "))
    assert claims and other_claims
    monkeypatch.setattr(get_settings(), "rate_limits_enabled", True)
    monkeypatch.setattr(get_settings(), "ai_turn_limit", 1)
    monkeypatch.setattr(usage_limits, "_limiter", usage_limits.SlidingWindowLimiter())
    usage_limits.limit_ai_turn(claims["sub"])
    usage_limits.limit_ai_turn(other_claims["sub"])
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        conversation = await client.post(
            "/api/v1/conversations", headers=headers, json={}
        )
        session_id = conversation.json()["id"]
        response = await client.post(
            "/api/v1/query/ask",
            headers=headers,
            json={
                "session_id": session_id,
                "turn_id": str(uuid4()),
                "question": "Tổng doanh thu",
            },
        )
        assert response.status_code == 429
    async with get_session_factory()() as db:
        messages = (
            await db.scalars(
                select(Message).where(Message.conversation_id == session_id)
            )
        ).all()
        assert not messages


@pytest.mark.asyncio
async def test_untrusted_cors_preflight_is_rejected() -> None:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.options(
            "/health",
            headers={
                "Origin": "https://untrusted.example",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert response.status_code == 400
        assert "access-control-allow-origin" not in response.headers
        allowed = await client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
