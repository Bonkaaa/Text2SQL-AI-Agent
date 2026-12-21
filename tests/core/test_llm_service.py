from unittest.mock import patch

from src.config import Settings
from src.services.llm_service import get_chat_model


def test_get_chat_model_missing_keys():
    """Kiểm tra khi chưa cấu hình API Key thì trả về None mà không crash."""
    with patch("src.services.llm_service.get_settings") as mock_get_settings:
        mock_get_settings.return_value = Settings(
            _env_file=None,
            llm_provider="openai",
            openai_api_key=None,
        )
        model = get_chat_model()
        assert model is None


def test_get_chat_model_supported_providers():
    """Kiểm tra gọi init_chat_model đúng tham số cho cả 4 nhà cung cấp."""
    with patch("src.services.llm_service.init_chat_model") as mock_init:
        # 1. OpenAI
        with patch("src.services.llm_service.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                _env_file=None,
                llm_provider="openai",
                openai_api_key="sk-test-openai",
                tier1_model="gpt-4o",
                tier2_model="gpt-4o-mini",
            )
            get_chat_model(tier="tier1")
            mock_init.assert_called_with(
                model="gpt-4o",
                model_provider="openai",
                api_key="sk-test-openai",
                temperature=0.0,
                max_tokens=2048,
            )

        # 2. Gemini
        with patch("src.services.llm_service.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                _env_file=None,
                llm_provider="gemini",
                gemini_api_key="gemini-key",
                tier2_model="gemini-1.5-flash",
            )
            get_chat_model(tier="tier2")
            mock_init.assert_called_with(
                model="gemini-1.5-flash",
                model_provider="google_genai",
                api_key="gemini-key",
                temperature=0.0,
                max_tokens=2048,
            )

        # 3. DeepSeek
        with patch("src.services.llm_service.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                _env_file=None,
                llm_provider="deepseek",
                deepseek_api_key="deepseek-key",
                tier1_model="deepseek-chat",
            )
            get_chat_model(tier="tier1")
            mock_init.assert_called_with(
                model="deepseek-chat",
                model_provider="deepseek",
                api_key="deepseek-key",
                temperature=0.0,
                max_tokens=2048,
            )

        # 4. Mistral
        with patch("src.services.llm_service.get_settings") as mock_settings:
            mock_settings.return_value = Settings(
                _env_file=None,
                llm_provider="mistral",
                mistral_api_key="mistral-key",
                tier2_model="mistral-small-latest",
            )
            get_chat_model(tier="tier2")
            mock_init.assert_called_with(
                model="mistral-small-latest",
                model_provider="mistralai",
                api_key="mistral-key",
                temperature=0.0,
                max_tokens=2048,
            )


def test_get_chat_model_per_call_budget_timeout_without_mutating_settings():
    """Active budget injects per-call timeout & max_retries without mutating shared Settings."""
    import asyncio

    import pytest

    from src.agents.analytics.query_budget import (
        BudgetClock,
        BudgetExhaustedError,
        bind_budget_clock,
        bind_query_budget,
        create_query_budget,
        reset_budget_clock,
        reset_query_budget,
    )

    now = [100.0]
    clock = BudgetClock(monotonic=lambda: now[0], wall_time=lambda: 1000.0, process_id=lambda: "p1")
    ctok = bind_budget_clock(clock)
    try:
        budget_gemini_tight = create_query_budget(session_id="s-gem", clock=clock)
        now[0] = 219.5  # 0.5s remaining -> must disable Gemini retry & floor >= 0.001s
        shared_settings = Settings(
            _env_file=None,
            llm_provider="gemini",
            gemini_api_key="gem-key",
            tier2_model="gemini-2.5-flash",
        )
        with patch("src.services.llm_service.get_settings", return_value=shared_settings), patch(
            "src.services.llm_service.init_chat_model"
        ) as mock_init:
            btok = bind_query_budget(budget_gemini_tight)
            try:
                get_chat_model(tier="tier2")
            finally:
                reset_query_budget(btok)
            _, kwargs = mock_init.call_args
            assert kwargs["timeout"] >= 0.001
            assert kwargs["timeout"] <= 0.5
            assert kwargs["max_retries"] == 1
            assert shared_settings.llm_call_timeout_seconds == 45.0

        # Sub-headroom deadline fails fast before init_chat_model so 0ms never maps to None.
        now[0] = 219.99
        with patch("src.services.llm_service.get_settings", return_value=shared_settings), patch(
            "src.services.llm_service.init_chat_model"
        ) as mock_init:
            btok = bind_query_budget(budget_gemini_tight)
            try:
                with pytest.raises(BudgetExhaustedError):
                    get_chat_model(tier="tier2")
            finally:
                reset_query_budget(btok)
            mock_init.assert_not_called()

        # Two concurrent sessions preserve independent OpenAI per-call timeouts.
        now_a = [10.0]
        now_b = [10.0]
        clock_a = BudgetClock(monotonic=lambda: now_a[0], wall_time=lambda: 1000.0, process_id=lambda: "p1")
        clock_b = BudgetClock(monotonic=lambda: now_b[0], wall_time=lambda: 1000.0, process_id=lambda: "p1")
        budget_a = create_query_budget(session_id="sess-a", clock=clock_a)
        budget_b = create_query_budget(session_id="sess-b", clock=clock_b)
        now_a[0] = 129.0  # 1.0s remaining
        now_b[0] = 10.0   # 120.0s remaining
        openai_settings = Settings(
            _env_file=None,
            llm_provider="openai",
            openai_api_key="sk-test",
            tier1_model="gpt-4o",
        )
        seen_timeouts: dict[str, tuple[float, int]] = {}

        async def _check_two() -> None:
            async def _one(name: str, bdg, clk) -> None:
                c_tok = bind_budget_clock(clk)
                b_tok = bind_query_budget(bdg)
                try:
                    await asyncio.sleep(0.01)
                    get_chat_model(tier="tier1")
                    _, kw = mock_init.call_args
                    seen_timeouts[name] = (kw["timeout"], kw["max_retries"])
                finally:
                    reset_query_budget(b_tok)
                    reset_budget_clock(c_tok)

            await asyncio.gather(
                _one("a", budget_a, clock_a),
                _one("b", budget_b, clock_b),
            )

        with patch("src.services.llm_service.get_settings", return_value=openai_settings), patch(
            "src.services.llm_service.init_chat_model"
        ) as mock_init:
            asyncio.run(_check_two())
        assert seen_timeouts["a"] == (1.0, 0)
        assert seen_timeouts["b"][0] > 10.0
        assert seen_timeouts["b"][1] == 1
    finally:
        reset_budget_clock(ctok)
