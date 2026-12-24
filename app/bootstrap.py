"""Dependency wiring shared by the web app and CLI."""

from __future__ import annotations

from app.application.collect import CollectService
from app.application.digest import DigestService
from app.application.ports import Analyzer, AnnouncementRepository, SourceAdapter
from app.config import Settings
from app.infrastructure.analyzers import build_analyzer
from app.infrastructure.db import Database
from app.infrastructure.http import HttpClient
from app.infrastructure.repositories import SqliteRepository
from app.infrastructure.sources.amcm import AMCMAdapter
from app.infrastructure.sources.ia import IAAdapter
from app.infrastructure.sources.mpfa import MPFAAdapter
from app.infrastructure.sources.sfc import SFCAdapter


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


def build_collect_service(
    settings: Settings,
    *,
    repository: AnnouncementRepository | None = None,
    adapters: list[SourceAdapter] | None = None,
    analyzer: Analyzer | None = None,
) -> CollectService:
    repo = repository or build_repository(settings)
    return CollectService(
        repository=repo,
        adapters=adapters if adapters is not None else build_adapters(),
        analyzer=analyzer or build_analyzer(settings),
    )


def build_digest_service(
    settings: Settings,
    *,
    repository: AnnouncementRepository | None = None,
) -> DigestService:
    repo = repository or build_repository(settings)
    return DigestService(repo)
