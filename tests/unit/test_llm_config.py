"""LLMConfigService: presets, validation, encryption, env fallback and testing."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from cryptography.fernet import Fernet

from app.application.llm_config import (
    PROVIDER_LIST,
    PROVIDER_PRESETS,
    LLMConfigError,
    LLMConfigService,
    infer_provider,
    normalise_base_url,
    validate_provider,
)
from app.domain.models import (
    ConnectionTestResult,
    EffectiveLLMConfig,
    LLMProvider,
    StoredLLMConfig,
)
from app.infrastructure.secrets import FernetSecretBox

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=UTC)


class MemoryConfigRepo:
    def __init__(self) -> None:
        self.config: StoredLLMConfig | None = None

    def get_llm_config(self) -> StoredLLMConfig | None:
        return self.config

    def save_llm_config(self, config: StoredLLMConfig) -> StoredLLMConfig:
        self.config = config
        return config

    def delete_llm_config(self) -> None:
        self.config = None


class FakeTester:
    def __init__(self, result: ConnectionTestResult | None = None, error: Exception | None = None):
        self.result = result or ConnectionTestResult(
            ok=True, message="Connection successful", latency_ms=12
        )
        self.error = error
        self.calls: list[EffectiveLLMConfig] = []

    def test(self, config: EffectiveLLMConfig) -> ConnectionTestResult:
        self.calls.append(config)
        if self.error is not None:
            raise self.error
        return self.result


def make_service(
    *,
    repo: MemoryConfigRepo | None = None,
    cipher: FernetSecretBox | None = None,
    env_config: EffectiveLLMConfig | None = None,
    tester: FakeTester | None = None,
) -> tuple[LLMConfigService, MemoryConfigRepo, FakeTester]:
    repo = repo or MemoryConfigRepo()
    tester = tester or FakeTester()
    service = LLMConfigService(
        repo,
        cipher if cipher is not None else FernetSecretBox.from_key(Fernet.generate_key()),
        env_config=env_config,
        tester=tester,
        now_fn=lambda: NOW,
    )
    return service, repo, tester


def test_provider_presets_prioritise_chatgpt_and_deepseek() -> None:
    assert [p.provider for p in PROVIDER_LIST] == [
        LLMProvider.OPENAI,
        LLMProvider.DEEPSEEK,
        LLMProvider.CUSTOM,
    ]
    assert "ChatGPT" in PROVIDER_PRESETS[LLMProvider.OPENAI].label
    assert PROVIDER_PRESETS[LLMProvider.OPENAI].base_url == "https://api.openai.com/v1"
    assert "gpt-4o-mini" in PROVIDER_PRESETS[LLMProvider.OPENAI].models
    assert PROVIDER_PRESETS[LLMProvider.DEEPSEEK].base_url == "https://api.deepseek.com/v1"
    assert PROVIDER_PRESETS[LLMProvider.DEEPSEEK].default_model == "deepseek-flash"
    assert "deepseek-flash" in PROVIDER_PRESETS[LLMProvider.DEEPSEEK].models
    assert "deepseek-chat" in PROVIDER_PRESETS[LLMProvider.DEEPSEEK].models
    assert infer_provider("https://api.openai.com/v1") == LLMProvider.OPENAI
    assert infer_provider("https://api.deepseek.com/v1") == LLMProvider.DEEPSEEK
    assert infer_provider("https://llm.example.org/v1") == LLMProvider.CUSTOM


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("https://api.openai.com/v1/", "https://api.openai.com/v1"),
        ("https://api.deepseek.com/v1", "https://api.deepseek.com/v1"),
        ("http://localhost:11434/v1/", "http://localhost:11434/v1"),
        ("http://127.0.0.1:8000/v1", "http://127.0.0.1:8000/v1"),
    ],
)
def test_base_url_normalisation_accepts_valid_urls(raw: str, expected: str) -> None:
    assert normalise_base_url(raw) == expected


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        ("", "Base URL is required"),
        ("ftp://example.com/v1", "must start with https"),
        ("http://api.openai.com/v1", "must use https"),
        ("https://user:pass@api.openai.com/v1", "must not include a username"),
        ("https://api.openai.com/v1?x=1", "query string or fragment"),
        ("https://api.openai.com/v1#frag", "query string or fragment"),
        ("https:///v1", "host name"),
    ],
)
def test_base_url_validation_rejects_unsafe_values(raw: str, message: str) -> None:
    with pytest.raises(LLMConfigError, match=message):
        normalise_base_url(raw)


def test_invalid_provider_is_rejected() -> None:
    with pytest.raises(LLMConfigError, match="Choose a provider"):
        validate_provider("mistral")


def test_save_encrypts_key_and_view_never_exposes_it() -> None:
    service, repo, _ = make_service()
    secret = "sk-deepseek-super-secret-123456"
    view = service.save(
        provider="deepseek",
        base_url="https://api.deepseek.com/v1/",
        model="deepseek-chat",
        api_key=secret,
    )
    assert repo.config is not None
    assert repo.config.api_key_encrypted != secret
    assert secret not in repo.config.api_key_encrypted
    assert repo.config.updated_at == NOW
    assert view.mode_llm is True
    assert view.mode == "LLM analysis"
    assert view.source == "settings"
    assert view.has_saved_key is True
    assert view.saved_provider == "deepseek"
    assert view.saved_base_url == "https://api.deepseek.com/v1"
    assert view.saved_model == "deepseek-chat"
    assert view.key_error is None
    assert secret not in repr(view)

    effective = service.effective()
    assert effective is not None
    assert effective.api_key == secret
    assert effective.provider == LLMProvider.DEEPSEEK
    assert effective.source == "settings"
    assert secret not in repr(effective)


def test_blank_key_keeps_existing_ciphertext_and_first_save_requires_key() -> None:
    service, repo, _ = make_service()
    with pytest.raises(LLMConfigError, match="API key is required for the first save"):
        service.save(
            provider="openai",
            base_url="https://api.openai.com/v1",
            model="gpt-4o-mini",
            api_key="   ",
        )
    service.save(
        provider="openai",
        base_url="https://api.openai.com/v1",
        model="gpt-4o-mini",
        api_key="sk-first-key",
    )
    ciphertext = repo.config.api_key_encrypted if repo.config else None
    service.save(
        provider="openai",
        base_url="https://api.openai.com/v1",
        model="gpt-4.1-mini",
        api_key="",
    )
    assert repo.config is not None
    assert repo.config.api_key_encrypted == ciphertext
    assert repo.config.model == "gpt-4.1-mini"
    effective = service.effective()
    assert effective is not None and effective.api_key == "sk-first-key"


def test_save_validates_provider_url_and_model() -> None:
    service, repo, _ = make_service()
    cases = [
        (
            {
                "provider": "bogus",
                "base_url": "https://api.openai.com/v1",
                "model": "m",
                "api_key": "k",
            },
            "Choose a provider",
        ),
        (
            {"provider": "openai", "base_url": "ftp://x", "model": "m", "api_key": "k"},
            "must start with https",
        ),
        (
            {
                "provider": "custom",
                "base_url": "https://llm.example.org/v1",
                "model": "  ",
                "api_key": "k",
            },
            "Model is required",
        ),
    ]
    for payload, message in cases:
        with pytest.raises(LLMConfigError, match=message):
            service.save(**payload)
    assert repo.config is None


def test_environment_fallback_and_saved_precedence() -> None:
    env = EffectiveLLMConfig(
        provider=LLMProvider.DEEPSEEK,
        base_url="https://api.deepseek.com/v1",
        model="deepseek-chat",
        api_key="sk-env-key",
        source="environment",
    )
    service, _, _ = make_service(env_config=env)
    view = service.view()
    assert view.source == "environment"
    assert view.mode_llm is True
    assert view.has_saved_key is False
    assert view.form_provider == "deepseek"
    assert view.form_model == "deepseek-chat"
    effective = service.effective()
    assert effective is not None and effective.api_key == "sk-env-key"

    service.save(
        provider="openai",
        base_url="https://api.openai.com/v1",
        model="gpt-4o-mini",
        api_key="sk-saved-key",
    )
    saved = service.effective()
    assert saved is not None and saved.source == "settings" and saved.api_key == "sk-saved-key"
    assert service.view().source == "settings"

    service.clear()
    after_clear = service.effective()
    assert after_clear is not None and after_clear.source == "environment"
    assert service.view().source == "environment"


def test_no_config_defaults_to_openai_form_and_heuristic_mode() -> None:
    service, _, _ = make_service()
    view = service.view()
    assert view.source == "none"
    assert view.mode == "Heuristic mode"
    assert view.mode_llm is False
    assert view.form_provider == "openai"
    assert view.form_base_url == "https://api.openai.com/v1"
    assert view.form_model == "gpt-4o-mini"
    assert service.effective() is None


def test_unreadable_saved_key_is_reported_and_recoverable() -> None:
    repo = MemoryConfigRepo()
    other = FernetSecretBox.from_key(Fernet.generate_key())
    repo.config = StoredLLMConfig(
        provider=LLMProvider.DEEPSEEK,
        base_url="https://api.deepseek.com/v1",
        model="deepseek-chat",
        api_key_encrypted=other.encrypt("sk-old"),
        updated_at=NOW,
    )
    tester = FakeTester()
    service = LLMConfigService(
        repo,
        FernetSecretBox.from_key(Fernet.generate_key()),
        tester=tester,
    )
    view = service.view()
    assert view.source == "error"
    assert view.mode_llm is False
    assert view.key_error is not None and "cannot be decrypted" in view.key_error
    with pytest.raises(LLMConfigError, match="cannot be decrypted"):
        service.effective()

    failed_test = service.test(
        provider="deepseek",
        base_url="https://api.deepseek.com/v1",
        model="deepseek-chat",
        api_key="",
    )
    assert failed_test.ok is False
    assert "cannot be decrypted" in failed_test.message
    with pytest.raises(LLMConfigError, match="cannot be decrypted"):
        service.save(
            provider="deepseek",
            base_url="https://api.deepseek.com/v1",
            model="deepseek-chat",
            api_key="",
        )
    # Re-entering a new key repairs the configuration.
    service.save(
        provider="deepseek",
        base_url="https://api.deepseek.com/v1",
        model="deepseek-chat",
        api_key="sk-new-key",
    )
    assert service.view().key_error is None
    assert service.view().mode_llm is True


def test_active_mode_falls_back_to_env_when_saved_key_is_unreadable() -> None:
    repo = MemoryConfigRepo()
    other = FernetSecretBox.from_key(Fernet.generate_key())
    repo.config = StoredLLMConfig(
        provider=LLMProvider.OPENAI,
        base_url="https://api.openai.com/v1",
        model="gpt-4o-mini",
        api_key_encrypted=other.encrypt("sk-old"),
        updated_at=NOW,
    )
    env = EffectiveLLMConfig(
        provider=LLMProvider.DEEPSEEK,
        base_url="https://api.deepseek.com/v1",
        model="deepseek-chat",
        api_key="sk-env",
        source="environment",
    )
    service = LLMConfigService(
        repo,
        FernetSecretBox.from_key(Fernet.generate_key()),
        env_config=env,
        tester=FakeTester(),
    )
    view = service.view()
    assert view.source == "error"
    assert view.mode_llm is True
    assert "using environment" in view.source_label
    assert service.active_mode() == ("LLM analysis", True)


def test_test_connection_uses_submitted_key_without_saving() -> None:
    service, repo, tester = make_service()
    result = service.test(
        provider="openai",
        base_url="https://api.openai.com/v1/",
        model="gpt-4o-mini",
        api_key="sk-test-key",
    )
    assert result.ok is True
    assert len(tester.calls) == 1
    call = tester.calls[0]
    assert call.api_key == "sk-test-key"
    assert call.base_url == "https://api.openai.com/v1"
    assert call.provider == LLMProvider.OPENAI
    assert call.model == "gpt-4o-mini"
    assert repo.config is None


def test_test_connection_uses_saved_key_when_field_blank() -> None:
    service, _, tester = make_service()
    service.save(
        provider="deepseek",
        base_url="https://api.deepseek.com/v1",
        model="deepseek-chat",
        api_key="sk-saved-key",
    )
    result = service.test(
        provider="deepseek",
        base_url="https://api.deepseek.com/v1",
        model="deepseek-chat",
        api_key="",
    )
    assert result.ok is True
    assert tester.calls[-1].api_key == "sk-saved-key"


def test_test_connection_validation_and_tester_failure() -> None:
    service, _, tester = make_service()
    missing_key = service.test(
        provider="openai",
        base_url="https://api.openai.com/v1",
        model="gpt-4o-mini",
        api_key="",
    )
    assert missing_key.ok is False
    assert "API key is required to test" in missing_key.message
    assert tester.calls == []

    bad_url = service.test(
        provider="openai",
        base_url="http://api.openai.com/v1",
        model="gpt-4o-mini",
        api_key="sk-x",
    )
    assert bad_url.ok is False
    assert "must use https" in bad_url.message

    bad_model = service.test(
        provider="openai",
        base_url="https://api.openai.com/v1",
        model=" ",
        api_key="sk-x",
    )
    assert bad_model.ok is False
    assert "Model is required" in bad_model.message

    exploding = FakeTester(error=RuntimeError("boom"))
    service2, _, _ = make_service(tester=exploding)
    unexpected = service2.test(
        provider="openai",
        base_url="https://api.openai.com/v1",
        model="gpt-4o-mini",
        api_key="sk-x",
    )
    assert unexpected.ok is False
    assert "failed unexpectedly" in unexpected.message
    assert "boom" not in unexpected.message
