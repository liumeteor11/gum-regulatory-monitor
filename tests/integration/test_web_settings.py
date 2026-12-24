"""Web tests for the LLM Settings page: save, test, encryption, errors and mode."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app.bootstrap import build_llm_config_service
from app.config import Settings
from app.domain.models import (
    ConnectionTestResult,
    EffectiveLLMConfig,
    LLMProvider,
    StoredLLMConfig,
)
from app.infrastructure.db import Database
from app.infrastructure.repositories import SqliteRepository
from app.infrastructure.secrets import FernetSecretBox
from app.main import create_app

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=UTC)


class FakeTester:
    def __init__(self, result: ConnectionTestResult | None = None) -> None:
        self.result = result or ConnectionTestResult(
            ok=True,
            message="Connection successful — deepseek-chat responded in 42 ms.",
            latency_ms=42,
            model="deepseek-chat",
        )
        self.calls: list[EffectiveLLMConfig] = []

    def test(self, config: EffectiveLLMConfig) -> ConnectionTestResult:
        self.calls.append(config)
        return self.result


def make_env(
    tmp_path: Path,
    *,
    tester: FakeTester | None = None,
    env_llm: bool = False,
) -> tuple[TestClient, Any, SqliteRepository, Settings, FakeTester]:
    tester = tester or FakeTester()
    settings = Settings(
        database_path=tmp_path / "app.db",
        secret_key_path=tmp_path / ".secret_key",
        **(
            {
                "llm_api_key": "sk-env-key",
                "llm_base_url": "https://api.deepseek.com/v1",
                "llm_model": "deepseek-chat",
            }
            if env_llm
            else {}
        ),
    )
    db = Database(settings.database_path)
    db.initialize()
    repo = SqliteRepository(db)
    service = build_llm_config_service(settings, repo, tester=tester)
    app = create_app(
        settings,
        repository=repo,
        llm_config_service=service,
        now_fn=lambda: NOW,
    )
    return TestClient(app), app, repo, settings, tester


def test_settings_page_defaults(tmp_path: Path) -> None:
    client, _, _, _, _ = make_env(tmp_path)
    response = client.get("/settings")
    assert response.status_code == 200
    text = response.text
    assert "LLM settings" in text
    assert "ChatGPT / OpenAI" in text
    assert "DeepSeek" in text
    assert "Custom (OpenAI-compatible)" in text
    assert 'value="https://api.openai.com/v1"' in text
    assert 'value="gpt-4o-mini"' in text
    assert "Heuristic mode" in text
    assert "No LLM configured" in text
    assert 'type="password"' in text
    assert 'data-base-url="https://api.deepseek.com/v1"' in text
    assert "active" in text  # active nav class exists


def test_save_encrypts_key_activates_llm_mode_and_invalidates_service(tmp_path: Path) -> None:
    client, app, repo, settings, _ = make_env(tmp_path)
    app.state.collect_service = object()
    secret = "sk-deepseek-secret-123456"
    response = client.post(
        "/settings",
        data={
            "provider": "deepseek",
            "base_url": "https://api.deepseek.com/v1/",
            "model": "deepseek-chat",
            "api_key": secret,
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    text = response.text
    assert "LLM settings saved." in text
    assert "LLM analysis" in text
    assert "Saved in app (encrypted)" in text
    assert "DeepSeek" in text
    assert "Saved (encrypted)" in text
    assert secret not in text
    assert app.state.collect_service is None

    stored = repo.get_llm_config()
    assert stored is not None
    assert stored.provider == LLMProvider.DEEPSEEK
    assert stored.base_url == "https://api.deepseek.com/v1"
    assert stored.model == "deepseek-chat"
    assert stored.api_key_encrypted != secret
    assert secret not in stored.api_key_encrypted
    box = FernetSecretBox.from_settings(settings)
    assert box.decrypt(stored.api_key_encrypted) == secret

    # The digest should now reflect LLM mode and stop showing the fallback note.
    digest = client.get("/")
    assert "LLM analysis" in digest.text
    assert "Keyword-based fallback is active" not in digest.text


def test_blank_key_keeps_saved_key_and_first_save_requires_key(tmp_path: Path) -> None:
    client, _, repo, _, _ = make_env(tmp_path)
    missing = client.post(
        "/settings",
        data={
            "provider": "openai",
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "api_key": "",
        },
    )
    assert missing.status_code == 422
    assert "API key is required for the first save." in missing.text
    assert repo.get_llm_config() is None

    client.post(
        "/settings",
        data={
            "provider": "openai",
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "api_key": "sk-first-key",
        },
    )
    first_cipher = repo.get_llm_config().api_key_encrypted  # type: ignore[union-attr]
    updated = client.post(
        "/settings",
        data={
            "provider": "openai",
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4.1-mini",
            "api_key": "",
        },
        follow_redirects=True,
    )
    assert updated.status_code == 200
    assert "LLM settings saved." in updated.text
    stored = repo.get_llm_config()
    assert stored is not None
    assert stored.model == "gpt-4.1-mini"
    assert stored.api_key_encrypted == first_cipher


def test_save_validation_errors_do_not_echo_or_store_key(tmp_path: Path) -> None:
    client, _, repo, _, _ = make_env(tmp_path)
    secret = "sk-secret-never-echo"
    cases = [
        (
            {"provider": "bogus", "base_url": "https://api.openai.com/v1", "model": "m"},
            "Choose a provider",
        ),
        (
            {"provider": "custom", "base_url": "ftp://example.org", "model": "m"},
            "must start with https",
        ),
        (
            {"provider": "custom", "base_url": "http://example.org/v1", "model": "m"},
            "must use https",
        ),
        (
            {"provider": "custom", "base_url": "https://llm.example.org/v1", "model": " "},
            "Model is required",
        ),
    ]
    for payload, message in cases:
        response = client.post("/settings", data={**payload, "api_key": secret})
        assert response.status_code == 422
        assert message in response.text
        assert secret not in response.text
    assert repo.get_llm_config() is None


def test_test_connection_success_does_not_save_key_and_clears_field(tmp_path: Path) -> None:
    tester = FakeTester()
    client, _, repo, _, _ = make_env(tmp_path, tester=tester)
    secret = "sk-test-only-key"
    response = client.post(
        "/settings/test",
        data={
            "provider": "deepseek",
            "base_url": "https://api.deepseek.com/v1",
            "model": "deepseek-chat",
            "api_key": secret,
        },
    )
    assert response.status_code == 200
    text = response.text
    assert "Connection test passed" in text
    assert "Connection successful" in text
    assert secret not in text
    assert 'value="https://api.deepseek.com/v1"' in text
    assert 'value="deepseek-chat"' in text
    assert repo.get_llm_config() is None
    assert "Heuristic mode" in text
    assert len(tester.calls) == 1
    call = tester.calls[0]
    assert call.api_key == secret
    assert call.provider == LLMProvider.DEEPSEEK
    assert call.base_url == "https://api.deepseek.com/v1"
    assert call.model == "deepseek-chat"


def test_test_connection_failure_message_and_validation(tmp_path: Path) -> None:
    failure = ConnectionTestResult(
        ok=False,
        message="Authentication failed for DeepSeek (HTTP 401): the API key was rejected.",
    )
    client, _, repo, _, tester = make_env(tmp_path, tester=FakeTester(result=failure))
    response = client.post(
        "/settings/test",
        data={
            "provider": "deepseek",
            "base_url": "https://api.deepseek.com/v1",
            "model": "deepseek-chat",
            "api_key": "sk-bad-key",
        },
    )
    assert response.status_code == 200
    text = response.text
    assert "Connection test failed" in text
    assert "Authentication failed for DeepSeek (HTTP 401)" in text
    assert "Settings were not changed." in text
    assert "sk-bad-key" not in text
    assert repo.get_llm_config() is None

    no_key = client.post(
        "/settings/test",
        data={
            "provider": "openai",
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "api_key": "",
        },
    )
    assert no_key.status_code == 200
    assert "API key is required to test the connection." in no_key.text

    bad_url = client.post(
        "/settings/test",
        data={
            "provider": "openai",
            "base_url": "http://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "api_key": "sk-x",
        },
    )
    assert bad_url.status_code == 200
    assert "must use https" in bad_url.text
    assert len(tester.calls) == 1  # only the first call reached the tester


def test_test_connection_uses_saved_key_when_blank(tmp_path: Path) -> None:
    tester = FakeTester()
    client, _, _, _, _ = make_env(tmp_path, tester=tester)
    client.post(
        "/settings",
        data={
            "provider": "deepseek",
            "base_url": "https://api.deepseek.com/v1",
            "model": "deepseek-chat",
            "api_key": "sk-saved-key",
        },
    )
    response = client.post(
        "/settings/test",
        data={
            "provider": "deepseek",
            "base_url": "https://api.deepseek.com/v1",
            "model": "deepseek-chat",
            "api_key": "",
        },
    )
    assert response.status_code == 200
    assert "Connection test passed" in response.text
    assert tester.calls[-1].api_key == "sk-saved-key"
    assert "sk-saved-key" not in response.text


def test_remove_saved_settings_restores_heuristic_mode(tmp_path: Path) -> None:
    client, app, repo, _, _ = make_env(tmp_path)
    client.post(
        "/settings",
        data={
            "provider": "openai",
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "api_key": "sk-remove-me",
        },
    )
    app.state.collect_service = object()
    response = client.post("/settings/delete", follow_redirects=True)
    assert response.status_code == 200
    assert "Saved LLM settings removed." in response.text
    assert "Heuristic mode" in response.text
    assert repo.get_llm_config() is None
    assert app.state.collect_service is None


def test_env_config_is_shown_and_saved_settings_override_it(tmp_path: Path) -> None:
    client, _, repo, _, _ = make_env(tmp_path, env_llm=True)
    page = client.get("/settings")
    assert page.status_code == 200
    assert "Environment (.env)" in page.text
    assert "LLM analysis" in page.text
    assert "deepseek-chat" in page.text

    saved = client.post(
        "/settings",
        data={
            "provider": "openai",
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "api_key": "sk-saved-wins",
        },
        follow_redirects=True,
    )
    assert "Saved in app (encrypted)" in saved.text
    assert "Fallback" in saved.text
    assert "Environment (.env)" in saved.text

    client.post("/settings/delete", follow_redirects=True)
    after = client.get("/settings")
    assert "Environment (.env)" in after.text
    assert "no settings saved in the app" in after.text
    assert repo.get_llm_config() is None


def test_corrupt_saved_config_shows_error_and_recovers(tmp_path: Path) -> None:
    client, _, repo, _, _ = make_env(tmp_path)
    wrong_cipher = FernetSecretBox.from_key(Fernet.generate_key())
    repo.save_llm_config(
        StoredLLMConfig(
            provider=LLMProvider.DEEPSEEK,
            base_url="https://api.deepseek.com/v1",
            model="deepseek-chat",
            api_key_encrypted=wrong_cipher.encrypt("sk-unreadable"),
            updated_at=NOW,
        )
    )
    page = client.get("/settings")
    assert page.status_code == 200
    assert "Saved settings need attention" in page.text
    assert "cannot be decrypted" in page.text
    assert "Heuristic mode" in page.text

    digest = client.get("/")
    assert "Saved LLM settings could not be decrypted" in digest.text

    failed_test = client.post(
        "/settings/test",
        data={
            "provider": "deepseek",
            "base_url": "https://api.deepseek.com/v1",
            "model": "deepseek-chat",
            "api_key": "",
        },
    )
    assert "Connection test failed" in failed_test.text
    assert "cannot be decrypted" in failed_test.text

    repaired = client.post(
        "/settings",
        data={
            "provider": "deepseek",
            "base_url": "https://api.deepseek.com/v1",
            "model": "deepseek-chat",
            "api_key": "sk-new-working-key",
        },
        follow_redirects=True,
    )
    assert repaired.status_code == 200
    assert "LLM settings saved." in repaired.text
    assert "LLM analysis" in repaired.text
    assert "Saved settings need attention" not in repaired.text
