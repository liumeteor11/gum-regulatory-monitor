"""OpenAI-compatible connection tester and error mapping."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import httpx
import openai

from app.domain.models import EffectiveLLMConfig, LLMProvider
from app.infrastructure.llm_tester import OpenAICompatibleTester, friendly_connection_error


def make_config(
    provider: LLMProvider = LLMProvider.DEEPSEEK,
    *,
    base_url: str = "https://api.deepseek.com/v1",
    model: str = "deepseek-chat",
    api_key: str = "sk-secret-test-key",
) -> EffectiveLLMConfig:
    return EffectiveLLMConfig(
        provider=provider,
        base_url=base_url,
        model=model,
        api_key=api_key,
        source="test",
    )


class FakeCompletions:
    def __init__(self, response: Any = None, error: Exception | None = None) -> None:
        self.response = response
        self.error = error
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        return self.response


def make_fake_client(response: Any = None, error: Exception | None = None) -> Any:
    completions = FakeCompletions(response=response, error=error)
    return SimpleNamespace(chat=SimpleNamespace(completions=completions), completions=completions)


def _response_with_choices() -> Any:
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="OK"))])


def test_successful_test_sends_tiny_chat_completion() -> None:
    client = make_fake_client(response=_response_with_choices())
    tester = OpenAICompatibleTester(client_factory=lambda config: client)
    config = make_config()
    result = tester.test(config)
    assert result.ok is True
    assert "Connection successful" in result.message
    assert "deepseek-chat" in result.message
    assert result.model == "deepseek-chat"
    assert result.latency_ms is not None and result.latency_ms >= 0
    assert len(client.completions.calls) == 1
    call = client.completions.calls[0]
    assert call["model"] == "deepseek-chat"
    assert call["max_tokens"] == 16
    assert "sk-secret-test-key" not in str(call)


def test_empty_choices_is_reported_as_failure() -> None:
    client = make_fake_client(response=SimpleNamespace(choices=[]))
    tester = OpenAICompatibleTester(client_factory=lambda config: client)
    result = tester.test(make_config())
    assert result.ok is False
    assert "empty response" in result.message


def _request() -> httpx.Request:
    return httpx.Request("POST", "https://api.deepseek.com/v1/chat/completions")


def _error(cls: type[Exception], status: int, message: str = "provider error") -> Exception:
    return cls(message, response=httpx.Response(status, request=_request()), body=None)


def test_error_mapping_uses_clear_messages_without_secret() -> None:
    secret = "sk-secret-should-not-leak"
    config = make_config(api_key=secret)
    cases = [
        (_error(openai.AuthenticationError, 401, f"bad key {secret}"), "Authentication failed"),
        (_error(openai.PermissionDeniedError, 403), "Access denied"),
        (_error(openai.NotFoundError, 404), "not found"),
        (_error(openai.RateLimitError, 429), "Rate limit or quota"),
        (_error(openai.BadRequestError, 400), "rejected the request"),
        (_error(openai.InternalServerError, 500), "HTTP 500"),
        (openai.APITimeoutError(request=_request()), "did not respond in time"),
        (openai.APIConnectionError(request=_request()), "Could not connect"),
        (ValueError(f"unexpected {secret}"), "Connection test failed"),
    ]
    for exc, expected in cases:
        message = friendly_connection_error(exc, config)
        assert expected in message, (type(exc).__name__, message)
        assert secret not in message
        assert "401" in message or not isinstance(exc, openai.AuthenticationError)


def test_not_found_includes_provider_specific_hints() -> None:
    deepseek = friendly_connection_error(
        _error(openai.NotFoundError, 404),
        make_config(LLMProvider.DEEPSEEK),
    )
    assert "api.deepseek.com/v1" in deepseek
    assert "deepseek-flash" in deepseek

    openai_msg = friendly_connection_error(
        _error(openai.NotFoundError, 404),
        make_config(LLMProvider.OPENAI, base_url="https://api.openai.com/v1", model="gpt-4o-mini"),
    )
    assert "api.openai.com/v1" in openai_msg
    assert "DeepSeek" not in openai_msg


def test_tester_catches_errors_from_client_factory_and_calls() -> None:
    def broken_factory(config: EffectiveLLMConfig) -> Any:
        raise openai.AuthenticationError(
            "bad key", response=httpx.Response(401, request=_request()), body=None
        )

    tester = OpenAICompatibleTester(client_factory=broken_factory)
    result = tester.test(make_config(api_key="sk-secret"))
    assert result.ok is False
    assert "Authentication failed" in result.message
    assert "sk-secret" not in result.message

    client = make_fake_client(error=openai.APIConnectionError(request=_request()))
    tester2 = OpenAICompatibleTester(client_factory=lambda config: client)
    result2 = tester2.test(make_config())
    assert result2.ok is False
    assert "Could not connect" in result2.message
