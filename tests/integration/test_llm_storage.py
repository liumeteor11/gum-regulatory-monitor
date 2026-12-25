"""Schema v2 migration, encrypted storage and runtime analyzer resolution."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet

from app.application.llm_config import LLMConfigService
from app.bootstrap import (
    build_collect_service,
    build_llm_config_service,
    build_runtime_analyzer,
    resolve_runtime_llm_config,
)
from app.config import Settings
from app.domain.models import LLMProvider, Regulator, StoredLLMConfig
from app.infrastructure.analyzers.heuristic import HeuristicAnalyzer
from app.infrastructure.db import MIGRATION_1, SCHEMA_VERSION, Database
from app.infrastructure.repositories import SqliteRepository
from app.infrastructure.secrets import FernetSecretBox

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=UTC)


def make_settings(tmp_path: Path, **overrides: Any) -> Settings:
    return Settings(
        database_path=tmp_path / "app.db",
        secret_key_path=tmp_path / ".secret_key",
        **overrides,
    )


def make_repo(tmp_path: Path) -> tuple[SqliteRepository, Database]:
    db = Database(tmp_path / "app.db")
    db.initialize()
    return SqliteRepository(db), db


def test_schema_v5_creates_config_attachments_and_notifications_tables(tmp_path: Path) -> None:
    _, db = make_repo(tmp_path)
    with db.connection() as conn:
        version = conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()[
            "value"
        ]
        tables = {
            row["name"]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
    assert int(version) == SCHEMA_VERSION == 5
    assert "llm_config" in tables
    assert "attachments" in tables
    assert "notifications" in tables


def test_v1_database_migrates_to_v2_preserving_data(tmp_path: Path) -> None:
    path = tmp_path / "legacy.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    for statement in MIGRATION_1:
        conn.execute(statement)
    conn.execute("INSERT INTO meta(key, value) VALUES('schema_version', '1')")
    conn.execute(
        """
        INSERT INTO announcements (
            id, source, external_id, url, title, published_at, first_seen_at, language,
            doc_type, raw_content, content_hash, snapshot_hash, metadata_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "legacy-id",
            "MPFA",
            "legacy-ext",
            "https://example.org/legacy",
            "Legacy circular",
            None,
            NOW.isoformat(),
            "en",
            "circular",
            "Legacy body",
            "hash-content",
            "hash-snapshot",
            "{}",
        ),
    )
    conn.execute(
        """
        INSERT INTO analyses (
            announcement_id, relevant, relevance_reason, title_en, tldr,
            what_changed_json, why_it_matters, recommended_action, key_dates_json,
            business_lines_json, geography, impact, impact_reason, confidence,
            evidence_quotes_json, evidence_basis, model_name, prompt_version,
            analysis_method, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "legacy-id",
            1,
            "Legacy analysis.",
            "Legacy circular",
            "Legacy summary.",
            '["Legacy change."]',
            "Legacy why.",
            "Legacy action.",
            "[]",
            '["MPF"]',
            "Hong Kong",
            "Medium",
            "Medium — legacy row.",
            0.8,
            '["Legacy body"]',
            "content",
            "legacy-model",
            "analysis-v1",
            "llm",
            NOW.isoformat(),
        ),
    )
    conn.commit()
    conn.close()

    db = Database(path)
    db.initialize()
    repo = SqliteRepository(db)
    card = repo.get_card("legacy-id")
    assert card is not None
    assert card.announcement.title == "Legacy circular"
    assert card.analysis is not None
    assert card.analysis.regulators == [Regulator.MPFA]
    assert card.analysis.tags == ["MPF", "MPFA"]
    with db.connection() as conn2:
        version = conn2.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()[
            "value"
        ]
        tables = {
            row["name"]
            for row in conn2.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
    assert int(version) == 5
    assert "llm_config" in tables
    assert "attachments" in tables
    assert "notifications" in tables


def test_repository_llm_config_crud(tmp_path: Path) -> None:
    repo, _ = make_repo(tmp_path)
    assert repo.get_llm_config() is None
    first = StoredLLMConfig(
        provider=LLMProvider.DEEPSEEK,
        base_url="https://api.deepseek.com/v1",
        model="deepseek-chat",
        api_key_encrypted="cipher-1",
        updated_at=NOW,
    )
    repo.save_llm_config(first)
    loaded = repo.get_llm_config()
    assert loaded is not None
    assert loaded.provider == LLMProvider.DEEPSEEK
    assert loaded.api_key_encrypted == "cipher-1"
    assert loaded.updated_at == NOW

    second = first.model_copy(
        update={
            "provider": LLMProvider.OPENAI,
            "base_url": "https://api.openai.com/v1",
            "model": "gpt-4o-mini",
            "api_key_encrypted": "cipher-2",
        }
    )
    repo.save_llm_config(second)
    updated = repo.get_llm_config()
    assert updated is not None
    assert updated.provider == LLMProvider.OPENAI
    assert updated.api_key_encrypted == "cipher-2"

    repo.delete_llm_config()
    assert repo.get_llm_config() is None


def test_runtime_resolution_prefers_saved_over_env(tmp_path: Path) -> None:
    repo, _ = make_repo(tmp_path)
    settings = make_settings(
        tmp_path,
        llm_api_key="sk-env-key",
        llm_base_url="https://api.deepseek.com/v1",
        llm_model="deepseek-chat",
    )
    effective, error = resolve_runtime_llm_config(settings, repo)
    assert error is None
    assert effective is not None
    assert effective.source == "environment"
    assert effective.provider == LLMProvider.DEEPSEEK
    assert effective.api_key == "sk-env-key"

    service = build_llm_config_service(settings, repo)
    service.save(
        provider="openai",
        base_url="https://api.openai.com/v1",
        model="gpt-4o-mini",
        api_key="sk-saved-key",
    )
    effective2, error2 = resolve_runtime_llm_config(settings, repo)
    assert error2 is None
    assert effective2 is not None
    assert effective2.source == "settings"
    assert effective2.provider == LLMProvider.OPENAI
    assert effective2.api_key == "sk-saved-key"


def test_runtime_resolution_falls_back_to_env_on_corrupt_saved_config(tmp_path: Path) -> None:
    repo, _ = make_repo(tmp_path)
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
    settings_env = make_settings(
        tmp_path,
        llm_api_key="sk-env-key",
        llm_base_url="https://api.deepseek.com/v1",
        llm_model="deepseek-chat",
    )
    effective, error = resolve_runtime_llm_config(settings_env, repo)
    assert effective is not None and effective.source == "environment"
    assert error is not None and "cannot be decrypted" in error

    settings_no_env = make_settings(tmp_path)
    effective2, error2 = resolve_runtime_llm_config(settings_no_env, repo)
    assert effective2 is None
    assert error2 is not None and "cannot be decrypted" in error2


def test_build_runtime_analyzer_uses_decrypted_saved_config(
    tmp_path: Path, monkeypatch: Any
) -> None:
    repo, _ = make_repo(tmp_path)
    settings = make_settings(tmp_path)
    captured: dict[str, Any] = {}

    class DummyLLM:
        mode = "llm"

        def __init__(self, **kwargs: Any) -> None:
            captured.update(kwargs)

    monkeypatch.setattr("app.bootstrap.LLMAnalyzer", DummyLLM)
    service = build_llm_config_service(settings, repo)
    service.save(
        provider="deepseek",
        base_url="https://api.deepseek.com/v1",
        model="deepseek-chat",
        api_key="sk-saved-key",
    )
    analyzer = build_runtime_analyzer(settings, repo)
    assert analyzer.mode == "llm"
    assert captured == {
        "api_key": "sk-saved-key",
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",
        "timeout_seconds": 60,
    }

    collect_service = build_collect_service(settings, repository=repo, adapters=[])
    assert collect_service.analyzer is analyzer or collect_service.analyzer.mode == "llm"


def test_build_runtime_analyzer_uses_heuristic_without_config(
    tmp_path: Path, monkeypatch: Any
) -> None:
    repo, _ = make_repo(tmp_path)
    settings = make_settings(tmp_path)

    def fail_if_called(**kwargs: Any) -> Any:
        raise AssertionError("LLMAnalyzer should not be constructed")

    monkeypatch.setattr("app.bootstrap.LLMAnalyzer", fail_if_called)
    analyzer = build_runtime_analyzer(settings, repo)
    assert isinstance(analyzer, HeuristicAnalyzer)


def test_service_saved_key_can_be_decrypted_from_key_file(tmp_path: Path) -> None:
    repo, _ = make_repo(tmp_path)
    settings = make_settings(tmp_path)
    service = LLMConfigService(
        repo,
        FernetSecretBox.from_settings(settings),
    )
    service.save(
        provider="openai",
        base_url="https://api.openai.com/v1",
        model="gpt-4o-mini",
        api_key="sk-roundtrip",
    )
    assert settings.secret_key_path.exists()
    reopened = LLMConfigService(repo, FernetSecretBox.from_settings(settings))
    effective = reopened.effective()
    assert effective is not None and effective.api_key == "sk-roundtrip"
