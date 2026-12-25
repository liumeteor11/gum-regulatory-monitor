"""Web tests for the LLM Settings page: test-connection auto-save and failures."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from app.application.llm_config import LLMConfigError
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
            message="Connection successful — deepseek-flash responded in 42 ms.",
            latency_ms=42,
            model="deepseek-flash",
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
                "llm_model": "deepseek-flash",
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


def payload(**overrides: str) -> dict[str, str]:
    data = {
        "provider": "deepseek",
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-flash",
        "api_key": "sk-test-key",
    }
    data.update(overrides)
    return data


def test_settings_page_defaults_and_single_action(tmp_path: Path) -> None:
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
    assert "deepseek-flash" in text
    assert 'action="/settings/test"' in text
    assert "Save settings" not in text
    assert "Test connection" in text
    assert "A successful connection test saves these settings automatically" in text


def test_successful_test_auto_saves_encrypted_config_and_invalidates_service(
    tmp_path: Path,
) -> None:
    client, app, repo, settings, tester = make_env(tmp_path)
    app.state.collect_service = object()
    secret = "sk-deepseek-secret-123456"
    response = client.post(
        "/settings/test",
        data=payload(api_key=secret, base_url="https://api.deepseek.com/v1/"),
        follow_redirects=False,
    )
    assert response.status_code == 303
    location = response.headers["location"]
    assert location.startswith("/settings?")
    assert "flash_type=success" in location

    followed = client.get(location)
    assert followed.status_code == 200
    text = followed.text
    assert "Connection test passed" in text
    assert "deepseek-flash responded in 42 ms" in text
    assert "Settings saved (encrypted)" in text
    assert "LLM analysis" in text
    assert "Saved in app (encrypted)" in text
    assert "DeepSeek" in text
    assert secret not in text
    assert app.state.collect_service is None
    assert len(tester.calls) == 1
    assert tester.calls[0].api_key == secret
    assert tester.calls[0].provider == LLMProvider.DEEPSEEK

    stored = repo.get_llm_config()
    assert stored is not None
    assert stored.provider == LLMProvider.DEEPSEEK
    assert stored.base_url == "https://api.deepseek.com/v1"
    assert stored.model == "deepseek-flash"
    assert stored.api_key_encrypted != secret
    assert secret not in stored.api_key_encrypted
    box = FernetSecretBox.from_settings(settings)
    assert box.decrypt(stored.api_key_encrypted) == secret

    digest = client.get("/")
    assert "LLM analysis" in digest.text
    assert "Keyword-based fallback is active" not in digest.text


def test_failed_test_shows_reason_and_does_not_save(tmp_path: Path) -> None:
    failure = ConnectionTestResult(
        ok=False,
        message="Authentication failed for DeepSeek (HTTP 401): the API key was rejected.",
    )
    client, app, repo, _, tester = make_env(tmp_path, tester=FakeTester(result=failure))
    sentinel = object()
    app.state.collect_service = sentinel
    secret = "sk-bad-key-never-shown"
    response = client.post("/settings/test", data=payload(api_key=secret))
    assert response.status_code == 200
    text = response.text
    assert "Connection test failed" in text
    assert "Authentication failed for DeepSeek (HTTP 401)" in text
    assert "Settings were not saved." in text
    assert secret not in text
    assert repo.get_llm_config() is None
    assert app.state.collect_service is sentinel  # failure does not touch runtime/cache
    assert len(tester.calls) == 1
    assert "Heuristic mode" in text


def test_failed_test_does_not_overwrite_existing_saved_config(tmp_path: Path) -> None:
    tester = FakeTester()
    client, _, repo, settings, _ = make_env(tmp_path, tester=tester)
    saved = client.post(
        "/settings/test",
        data=payload(api_key="sk-first-working-key"),
        follow_redirects=True,
    )
    assert saved.status_code == 200
    assert "Settings saved (encrypted)" in saved.text
    first = repo.get_llm_config()
    assert first is not None
    first_cipher = first.api_key_encrypted

    tester.result = ConnectionTestResult(
        ok=False,
        message="Rate limit or quota exceeded for DeepSeek (HTTP 429): try again later.",
    )
    failed = client.post(
        "/settings/test",
        data=payload(
            api_key="sk-new-failed-key",
            model="deepseek-v4-pro",
            base_url="https://api.deepseek.com/v1",
        ),
    )
    assert failed.status_code == 200
    text = failed.text
    assert "Connection test failed" in text
    assert "Rate limit or quota exceeded" in text
    assert "Settings were not saved." in text
    assert "sk-new-failed-key" not in text
    assert "deepseek-flash" in text  # current saved config still shown
    stored = repo.get_llm_config()
    assert stored is not None
    assert stored.model == "deepseek-flash"
    assert stored.api_key_encrypted == first_cipher
    box = FernetSecretBox.from_settings(settings)
    assert box.decrypt(stored.api_key_encrypted) == "sk-first-working-key"


def test_blank_key_requires_first_save_then_uses_saved_key_for_auto_save(tmp_path: Path) -> None:
    tester = FakeTester()
    client, _, repo, settings, _ = make_env(tmp_path, tester=tester)
    first = client.post("/settings/test", data=payload(api_key=""))
    assert first.status_code == 200
    assert "API key is required to test the connection." in first.text
    assert repo.get_llm_config() is None
    assert tester.calls == []

    saved = client.post(
        "/settings/test",
        data=payload(api_key="sk-saved-key"),
        follow_redirects=True,
    )
    assert "Settings saved (encrypted)" in saved.text
    first_cipher = repo.get_llm_config().api_key_encrypted  # type: ignore[union-attr]

    # Changing only the model with a blank key tests with the saved key and re-saves.
    updated = client.post(
        "/settings/test",
        data=payload(api_key="", model="deepseek-v4-pro"),
        follow_redirects=True,
    )
    assert updated.status_code == 200
    assert "Connection test passed" in updated.text
    assert "deepseek-v4-pro" in updated.text
    assert tester.calls[-1].api_key == "sk-saved-key"
    stored = repo.get_llm_config()
    assert stored is not None
    assert stored.model == "deepseek-v4-pro"
    assert stored.api_key_encrypted == first_cipher
    assert "sk-saved-key" not in updated.text


def test_validation_errors_show_reason_and_do_not_echo_or_store_key(tmp_path: Path) -> None:
    client, _, repo, _, tester = make_env(tmp_path)
    secret = "sk-secret-never-echo"
    cases = [
        (
            payload(provider="bogus", api_key=secret),
            "Choose a provider",
        ),
        (
            payload(provider="custom", base_url="ftp://example.org", model="m", api_key=secret),
            "must start with https",
        ),
        (
            payload(provider="custom", base_url="http://example.org/v1", model="m", api_key=secret),
            "must use https",
        ),
        (
            payload(
                provider="custom", base_url="https://llm.example.org/v1", model=" ", api_key=secret
            ),
            "Model is required",
        ),
    ]
    for data, message in cases:
        response = client.post("/settings/test", data=data)
        assert response.status_code == 200
        assert "Connection test failed" in response.text
        assert message in response.text
        assert "Settings were not saved." in response.text
        assert secret not in response.text
    assert repo.get_llm_config() is None
    assert tester.calls == []


def test_save_failure_after_successful_test_reports_error(tmp_path: Path, monkeypatch: Any) -> None:
    client, app, repo, _, _ = make_env(tmp_path)
    service = app.state.llm_config_service

    def broken_save(**kwargs: Any) -> Any:
        raise LLMConfigError("Encryption key unavailable.")

    monkeypatch.setattr(service, "save", broken_save)
    response = client.post(
        "/settings/test",
        data=payload(api_key="sk-test-key"),
    )
    assert response.status_code == 200
    text = response.text
    assert "Connection test failed" in text
    assert (
        "Connection test passed, but saving the settings failed: Encryption key unavailable."
        in text
    )
    assert "sk-test-key" not in text
    assert repo.get_llm_config() is None
    assert "Heuristic mode" in text


def test_remove_saved_settings_restores_heuristic_mode(tmp_path: Path) -> None:
    client, app, repo, _, _ = make_env(tmp_path)
    client.post(
        "/settings/test",
        data=payload(api_key="sk-remove-me"),
        follow_redirects=True,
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
    assert "deepseek-flash" in page.text

    saved = client.post(
        "/settings/test",
        data=payload(
            provider="openai",
            base_url="https://api.openai.com/v1",
            model="gpt-4o-mini",
            api_key="sk-saved-wins",
        ),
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
    client, app, repo, _, tester = make_env(tmp_path)
    wrong_cipher = FernetSecretBox.from_key(Fernet.generate_key())
    repo.save_llm_config(
        StoredLLMConfig(
            provider=LLMProvider.DEEPSEEK,
            base_url="https://api.deepseek.com/v1",
            model="deepseek-flash",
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
        data=payload(api_key=""),
    )
    assert failed_test.status_code == 200
    assert "Connection test failed" in failed_test.text
    assert "cannot be decrypted" in failed_test.text
    assert tester.calls == []

    repaired = client.post(
        "/settings/test",
        data=payload(api_key="sk-new-working-key"),
        follow_redirects=True,
    )
    assert repaired.status_code == 200
    assert "Connection test passed" in repaired.text
    assert "LLM analysis" in repaired.text
    assert "Saved settings need attention" not in repaired.text
    stored = repo.get_llm_config()
    assert stored is not None
    assert (
        FernetSecretBox.from_settings(
            Settings(database_path=tmp_path / "app.db", secret_key_path=tmp_path / ".secret_key")
        ).decrypt(stored.api_key_encrypted)
        == "sk-new-working-key"
    )
