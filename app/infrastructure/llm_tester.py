"""OpenAI-compatible connection test with user-facing error messages."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

import openai
from openai import OpenAI

from app.domain.models import ConnectionTestResult, EffectiveLLMConfig, LLMProvider


def _provider_name(provider: LLMProvider) -> str:
    if provider == LLMProvider.OPENAI:
        return "ChatGPT / OpenAI"
    if provider == LLMProvider.DEEPSEEK:
        return "DeepSeek"
    return "the custom endpoint"


def friendly_connection_error(exc: Exception, config: EffectiveLLMConfig) -> str:
    """Map SDK/network exceptions to concise messages that never include the API key."""
    provider = _provider_name(config.provider)
    if isinstance(exc, openai.AuthenticationError):
        return (
            f"Authentication failed for {provider} (HTTP 401): the API key was rejected. "
            "Check that the key is valid and active."
        )
    if isinstance(exc, openai.PermissionDeniedError):
        return (
            f"Access denied for {provider} (HTTP 403): this key cannot use the selected "
            "model or endpoint."
        )
    if isinstance(exc, openai.NotFoundError):
        hint = ""
        if config.provider == LLMProvider.DEEPSEEK:
            hint = (
                " For DeepSeek use https://api.deepseek.com/v1 and a model your key can "
                "access (e.g. deepseek-flash)."
            )
        elif config.provider == LLMProvider.OPENAI:
            hint = " For OpenAI use https://api.openai.com/v1 and a model your key can access."
        return (
            f"Endpoint or model not found for {provider} (HTTP 404): "
            f"check Base URL and model.{hint}"
        )
    if isinstance(exc, openai.RateLimitError):
        return (
            f"Rate limit or quota exceeded for {provider} (HTTP 429): check your plan, "
            "billing or usage limits and try again."
        )
    if isinstance(exc, openai.BadRequestError):
        return (
            f"{provider} rejected the request (HTTP 400): check the model name and that "
            "the endpoint supports chat completions."
        )
    if isinstance(exc, openai.APITimeoutError):
        return f"{provider} did not respond in time. Check the Base URL and network, or try again."
    if isinstance(exc, openai.APIConnectionError):
        return (
            f"Could not connect to {provider}. Check the Base URL, DNS, proxy or "
            "internet connection."
        )
    if isinstance(exc, openai.APIStatusError):
        status = getattr(exc, "status_code", None)
        return f"{provider} returned HTTP {status}. Check the API key, model and endpoint settings."
    return (
        f"Connection test failed for {provider} ({type(exc).__name__}). "
        "Check the Base URL, model and API key."
    )


class OpenAICompatibleTester:
    """Send a tiny chat completion to verify credentials, endpoint and model."""

    def __init__(
        self,
        *,
        client_factory: Callable[[EffectiveLLMConfig], Any] | None = None,
        timeout_seconds: float = 20.0,
        max_tokens: int = 16,
    ) -> None:
        self._client_factory = client_factory or self._default_client
        self.timeout_seconds = timeout_seconds
        self.max_tokens = max_tokens

    def _default_client(self, config: EffectiveLLMConfig) -> Any:
        return OpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
            timeout=self.timeout_seconds,
            max_retries=0,
        )

    def test(self, config: EffectiveLLMConfig) -> ConnectionTestResult:
        started = time.monotonic()
        try:
            client = self._client_factory(config)
            response = client.chat.completions.create(
                model=config.model,
                messages=[{"role": "user", "content": "Reply with the single word OK."}],
                max_tokens=self.max_tokens,
            )
            if not getattr(response, "choices", None):
                return ConnectionTestResult(
                    ok=False,
                    message=(
                        f"{_provider_name(config.provider)} returned an empty response; "
                        "check the model name."
                    ),
                    latency_ms=int((time.monotonic() - started) * 1000),
                    model=config.model,
                )
            latency_ms = int((time.monotonic() - started) * 1000)
            return ConnectionTestResult(
                ok=True,
                message=(f"Connection successful — {config.model} responded in {latency_ms} ms."),
                latency_ms=latency_ms,
                model=config.model,
            )
        except Exception as exc:
            return ConnectionTestResult(
                ok=False,
                message=friendly_connection_error(exc, config),
                latency_ms=int((time.monotonic() - started) * 1000),
                model=config.model,
            )
