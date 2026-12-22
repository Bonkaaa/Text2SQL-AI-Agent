from unittest.mock import AsyncMock, Mock

import httpx
import pytest

import src.api.main as api
from src.config import Settings
from src.services.llm_service import llm_configuration_ready


def make_settings(provider: str = "openai", **overrides: object) -> Settings:
    values = {
        "app_env": "production",
        "jwt_secret_key": "x" * 40,
        "llm_provider": provider,
        "openai_api_key": None,
        "gemini_api_key": None,
        "deepseek_api_key": None,
        "mistral_api_key": None,
        "tier1_model": "test-large",
        "tier2_model": "test-small",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


@pytest.mark.parametrize("provider", ["openai", "gemini", "deepseek", "mistral"])
def test_only_selected_provider_key_is_required(provider: str) -> None:
    config = make_settings(provider)
    assert not llm_configuration_ready(config)
    setattr(config, f"{provider}_api_key", "test-credential")
    assert llm_configuration_ready(config)
    setattr(config, f"{provider}_api_key", "   ")
    assert not llm_configuration_ready(config)


def test_placeholder_and_missing_model_are_unavailable() -> None:
    assert not llm_configuration_ready(make_settings(openai_api_key="sk-your-openai-key"))
    config = make_settings(openai_api_key="test-credential")
    config.tier2_model = "  "
    assert not llm_configuration_ready(config)


def test_other_provider_credentials_do_not_enable_selected_provider() -> None:
    assert not llm_configuration_ready(make_settings("openai", gemini_api_key="test-credential"))


@pytest.mark.asyncio
async def test_development_readiness_does_not_require_llm(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(api, "settings", make_settings(app_env="development"))
    monkeypatch.setattr(api, "_application_database_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_warehouse_ready", lambda: True)
    monkeypatch.setattr(api, "_checkpointer_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_pending_store_ready", lambda: True)
    response = await api.readiness_check()
    assert response.status_code == 200


@pytest.mark.asyncio
@pytest.mark.parametrize("configured", [False, True])
async def test_production_readiness_checks_configuration_without_provider_call(
    monkeypatch: pytest.MonkeyPatch, configured: bool
) -> None:
    config = make_settings(openai_api_key="test-credential" if configured else None)
    monkeypatch.setattr(api, "settings", config)
    monkeypatch.setattr(api, "_application_database_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_warehouse_ready", lambda: True)
    monkeypatch.setattr(api, "_checkpointer_ready", AsyncMock(return_value=True))
    monkeypatch.setattr(api, "_pending_store_ready", lambda: True)
    provider_init = Mock(side_effect=AssertionError("Readiness must not initialize an LLM"))
    monkeypatch.setattr("src.services.llm_service.init_chat_model", provider_init)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api.app), base_url="http://test"
    ) as client:
        for path in ("/ready", "/api/v1/ready"):
            response = await client.get(path)
            assert response.status_code == (200 if configured else 503)
            assert response.json()["checks"]["llm_configuration"] == (
                "ready" if configured else "unavailable"
            )
            assert "test-credential" not in response.text
        assert (await client.get("/health")).status_code == 200
    provider_init.assert_not_called()
