"""Dependency wiring shared by the web app and CLI."""

from __future__ import annotations

import logging

from app.application.collect import CollectService
from app.application.digest import DigestService
from app.application.llm_config import (
    LLMConfigError,
    LLMConfigService,
    infer_provider,
    normalise_base_url,
)
from app.application.notifications import NotificationService
from app.application.ports import (
    Analyzer,
    AnnouncementRepository,
    LLMConnectionTester,
    SourceAdapter,
)
from app.config import Settings
from app.domain.models import EffectiveLLMConfig
from app.infrastructure.analyzers import LLMAnalyzer
from app.infrastructure.analyzers.heuristic import HeuristicAnalyzer
from app.infrastructure.attachments import AttachmentStore
from app.infrastructure.db import Database
from app.infrastructure.http import HttpClient
from app.infrastructure.llm_tester import OpenAICompatibleTester
from app.infrastructure.repositories import SqliteRepository
from app.infrastructure.secrets import FernetSecretBox
from app.infrastructure.sources.amcm import AMCMAdapter
from app.infrastructure.sources.ia import IAAdapter
from app.infrastructure.sources.mpfa import MPFAAdapter
from app.infrastructure.sources.sfc import SFCAdapter

logger = logging.getLogger(__name__)


def build_repository(settings: Settings) -> SqliteRepository:
    database = Database(settings.database_path)
    database.initialize()
    return SqliteRepository(database)


def build_adapters() -> list[SourceAdapter]:
    return [
        IAAdapter(HttpClient(IAAdapter.allowed_hosts)),
        MPFAAdapter(HttpClient(MPFAAdapter.allowed_hosts)),
        SFCAdapter(HttpClient(SFCAdapter.allowed_hosts)),
        AMCMAdapter(HttpClient(AMCMAdapter.allowed_hosts)),
    ]


def build_env_llm_config(settings: Settings) -> EffectiveLLMConfig | None:
    """Environment fallback used when no settings are saved in the app."""
    if not settings.llm_enabled or not settings.llm_api_key:
        return None
    try:
        base_url = normalise_base_url(settings.llm_base_url)
    except LLMConfigError as exc:
        logger.warning("Ignoring invalid LLM_BASE_URL from environment: %s", exc)
        return None
    return EffectiveLLMConfig(
        provider=infer_provider(base_url),
        base_url=base_url,
        model=settings.llm_model,
        api_key=settings.llm_api_key,
        source="environment",
    )


def build_llm_config_service(
    settings: Settings,
    repository: SqliteRepository,
    *,
    tester: LLMConnectionTester | None = None,
) -> LLMConfigService:
    cipher: FernetSecretBox | None = None
    cipher_error: str | None = None
    try:
        cipher = FernetSecretBox.from_settings(settings)
    except Exception as exc:
        cipher_error = str(exc)
        logger.warning("LLM key encryption unavailable: %s", cipher_error)
    return LLMConfigService(
        repository,
        cipher,
        env_config=build_env_llm_config(settings),
        tester=tester or OpenAICompatibleTester(),
        cipher_error=cipher_error,
    )


def resolve_runtime_llm_config(
    settings: Settings, repository: SqliteRepository
) -> tuple[EffectiveLLMConfig | None, str | None]:
    """Use saved settings first; fall back to environment on unreadable saved config."""
    service = build_llm_config_service(settings, repository)
    try:
        return service.effective(), None
    except LLMConfigError as exc:
        return build_env_llm_config(settings), str(exc)
    except Exception as exc:
        return build_env_llm_config(settings), (
            f"LLM configuration could not be loaded ({type(exc).__name__})."
        )


def build_runtime_analyzer(settings: Settings, repository: SqliteRepository) -> Analyzer:
    effective, error = resolve_runtime_llm_config(settings, repository)
    if error:
        logger.warning("LLM settings error; falling back where possible: %s", error)
    if effective is None:
        return HeuristicAnalyzer()
    return LLMAnalyzer(
        api_key=effective.api_key,
        base_url=effective.base_url,
        model=effective.model,
        timeout_seconds=settings.llm_timeout_seconds,
    )


def build_collect_service(
    settings: Settings,
    *,
    repository: SqliteRepository | None = None,
    adapters: list[SourceAdapter] | None = None,
    analyzer: Analyzer | None = None,
    notification_service: NotificationService | None = None,
) -> CollectService:
    repo = repository or build_repository(settings)
    resolved_analyzer = analyzer or build_runtime_analyzer(settings, repo)
    notifications = notification_service or NotificationService(repo)
    return CollectService(
        repository=repo,
        adapters=adapters if adapters is not None else build_adapters(),
        analyzer=resolved_analyzer,
        attachments=AttachmentStore(settings.attachments_dir),
        on_new_analysis=notifications.notify_analysis,
    )


def build_digest_service(
    settings: Settings,
    *,
    repository: AnnouncementRepository | None = None,
) -> DigestService:
    repo = repository or build_repository(settings)
    return DigestService(repo)
