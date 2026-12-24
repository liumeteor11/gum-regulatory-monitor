"""Collect pipeline integration tests with fake adapters and analyzers."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.application.collect import CollectService
from app.application.ports import Analyzer
from app.domain.models import (
    AnalysisResult,
    DocType,
    RawAnnouncement,
    Source,
    SourceRunStatus,
)
from app.infrastructure.db import Database
from app.infrastructure.http import SourceError
from app.infrastructure.repositories import SqliteRepository
from tests.factories import DEFAULT_CONTENT, DEFAULT_TITLE, make_analysis_result

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=UTC)


class FakeAdapter:
    def __init__(
        self,
        source: Source,
        items: Sequence[RawAnnouncement] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.source = source
        self.watch_url = f"https://example.org/{source.value.lower()}"
        self.items = list(items or [])
        self.error = error
        self.calls = 0

    def fetch(self, limit: int, days: int, now: datetime | None = None) -> list[RawAnnouncement]:
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.items[:limit]


class FakeAnalyzer:
    mode = "fake"

    def __init__(self, error: Exception | None = None, tldr_prefix: str = "") -> None:
        self.error = error
        self.tldr_prefix = tldr_prefix
        self.calls: list[str] = []

    def analyze(self, announcement: object) -> AnalysisResult:
        from app.domain.models import Announcement

        assert isinstance(announcement, Announcement)
        self.calls.append(announcement.external_id)
        if self.error is not None:
            raise self.error
        overrides: dict[str, object] = {}
        if self.tldr_prefix:
            overrides["tldr"] = f"{self.tldr_prefix} {make_analysis_result().tldr}"
        return make_analysis_result(**overrides)


def raw_item(
    *,
    source: Source = Source.MPFA,
    external_id: str = "ext-1",
    title: str = DEFAULT_TITLE,
    content: str = DEFAULT_CONTENT,
) -> RawAnnouncement:
    return RawAnnouncement(
        source=source,
        external_id=external_id,
        url=f"https://example.org/{external_id}",
        title=title,
        published_at=datetime(2026, 12, 20, 4, 0, tzinfo=UTC),
        language="en",
        doc_type=DocType.CIRCULAR,
        content=content,
    )


@pytest.fixture
def db(tmp_path: Path) -> Database:
    database = Database(tmp_path / "pipeline.db")
    database.initialize()
    return database


@pytest.fixture
def repo(db: Database) -> SqliteRepository:
    return SqliteRepository(db)


def count_rows(db: Database, table: str) -> int:
    with db.connection() as conn:
        row = conn.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()
    assert row is not None
    return int(row["n"])


def make_service(
    repo: SqliteRepository,
    adapters: list[FakeAdapter],
    analyzer: Analyzer | None = None,
) -> CollectService:
    return CollectService(
        repository=repo,
        adapters=adapters,
        analyzer=analyzer or FakeAnalyzer(),
        now_fn=lambda: NOW,
    )


def test_first_run_persists_announcements_analyses_and_runs(
    db: Database, repo: SqliteRepository
) -> None:
    adapters = [
        FakeAdapter(Source.MPFA, [raw_item(external_id="mpfa-1")]),
        FakeAdapter(
            Source.SFC,
            [raw_item(source=Source.SFC, external_id="26PR1", title="SFC circular on MPF funds")],
        ),
    ]
    summary = make_service(repo, adapters).run(days=90, limit=8)
    assert summary.status == "ok"
    assert summary.healthy_count == 2
    assert summary.total_new == 2
    assert summary.total_analyzed == 2
    assert count_rows(db, "announcements") == 2
    assert count_rows(db, "analyses") == 2
    assert count_rows(db, "source_runs") == 2
    cards = repo.list_cards()
    assert len(cards) == 2
    assert all(card.analysis is not None for card in cards)


def test_second_run_is_idempotent(db: Database, repo: SqliteRepository) -> None:
    adapters = [FakeAdapter(Source.MPFA, [raw_item(external_id="mpfa-1")])]
    service = make_service(repo, adapters)
    first = service.run(days=90, limit=8)
    second = service.run(days=90, limit=8)
    assert first.total_new == 1
    assert second.status == "ok"
    assert second.total_new == 0
    assert second.total_analyzed == 0
    assert count_rows(db, "announcements") == 1
    assert count_rows(db, "analyses") == 1
    assert count_rows(db, "source_runs") == 2


def test_content_change_updates_snapshot_and_appends_analysis(
    db: Database, repo: SqliteRepository
) -> None:
    adapter = FakeAdapter(Source.MPFA, [raw_item(external_id="mpfa-1", content="Original body")])
    service = make_service(repo, [adapter])
    service.run(days=90, limit=8)
    original_card = repo.list_cards()[0]
    original_first_seen = original_card.announcement.first_seen_at

    adapter.items = [
        raw_item(
            external_id="mpfa-1",
            content="Updated body: registered intermediaries must report incidents.",
        )
    ]
    summary = service.run(days=90, limit=8)
    assert summary.total_new == 0
    outcome = summary.outcomes[0]
    assert outcome.updated_count == 1
    assert outcome.analyzed_count == 1
    assert count_rows(db, "announcements") == 1
    assert count_rows(db, "analyses") == 2
    card = repo.list_cards()[0]
    assert card.announcement.raw_content.startswith("Updated body")
    assert card.announcement.first_seen_at == original_first_seen
    assert card.analysis is not None
    assert card.analysis.id != original_card.analysis.id if original_card.analysis else True


def test_title_only_content_hash_detects_headline_change(
    db: Database, repo: SqliteRepository
) -> None:
    adapter = FakeAdapter(
        Source.IA,
        [raw_item(source=Source.IA, external_id="ia-1", title="First headline", content="")],
    )
    service = make_service(repo, [adapter])
    service.run(days=90, limit=8)
    adapter.items = [
        raw_item(source=Source.IA, external_id="ia-1", title="Second headline", content="")
    ]
    summary = service.run(days=90, limit=8)
    assert summary.outcomes[0].updated_count == 1
    assert count_rows(db, "analyses") == 2


def test_source_failure_is_isolated(db: Database, repo: SqliteRepository) -> None:
    adapters = [
        FakeAdapter(Source.SFC, error=SourceError("connection reset")),
        FakeAdapter(Source.AMCM, [raw_item(source=Source.AMCM, external_id="amcm-1")]),
    ]
    summary = make_service(repo, adapters).run(days=90, limit=8)
    assert summary.status == "partial"
    assert summary.healthy_count == 1
    by_source = {outcome.source: outcome for outcome in summary.outcomes}
    assert by_source[Source.SFC].status == SourceRunStatus.ERROR
    assert "connection reset" in (by_source[Source.SFC].error or "")
    assert by_source[Source.AMCM].status == SourceRunStatus.OK
    assert "with errors" in summary.flash_message()
    latest_sfc = repo.latest_source_run(Source.SFC)
    assert latest_sfc is not None and latest_sfc.status == SourceRunStatus.ERROR
    assert count_rows(db, "announcements") == 1


def test_all_sources_failing_is_error_summary(repo: SqliteRepository) -> None:
    adapters = [
        FakeAdapter(Source.SFC, error=SourceError("down")),
        FakeAdapter(Source.AMCM, error=SourceError("down too")),
    ]
    summary = make_service(repo, adapters).run(days=90, limit=8)
    assert summary.status == "error"
    assert summary.healthy_count == 0
    assert "Collection failed" in summary.flash_message()


def test_zero_items_is_recorded_as_error(db: Database, repo: SqliteRepository) -> None:
    summary = make_service(repo, [FakeAdapter(Source.MPFA, [])]).run(days=90, limit=8)
    assert summary.status == "error"
    outcome = summary.outcomes[0]
    assert outcome.status == SourceRunStatus.ERROR
    assert "0 items returned" in (outcome.error or "")
    run = repo.latest_source_run(Source.MPFA)
    assert run is not None and run.error_message == "0 items returned"


def test_reanalyze_appends_analysis_for_unchanged_item(
    db: Database, repo: SqliteRepository
) -> None:
    adapter = FakeAdapter(Source.MPFA, [raw_item(external_id="mpfa-1")])
    service = make_service(repo, [adapter])
    service.run(days=90, limit=8)
    summary = service.run(days=90, limit=8, reanalyze=True)
    assert summary.total_new == 0
    assert summary.outcomes[0].analyzed_count == 1
    assert count_rows(db, "analyses") == 2


def test_previously_unanalysed_item_is_recovered_on_next_run(
    db: Database, repo: SqliteRepository
) -> None:
    adapter = FakeAdapter(Source.MPFA, [raw_item(external_id="mpfa-1")])
    failing = FakeAnalyzer(error=RuntimeError("analyzer unavailable"))
    first = make_service(repo, [adapter], failing).run(days=90, limit=8)
    assert first.status == "error"
    assert count_rows(db, "announcements") == 1
    assert count_rows(db, "analyses") == 0

    summary = make_service(repo, [adapter], FakeAnalyzer()).run(days=90, limit=8)
    assert summary.status == "ok"
    assert summary.total_new == 0
    assert summary.outcomes[0].analyzed_count == 1
    assert count_rows(db, "analyses") == 1


def test_sources_filter_runs_only_selected_adapters(repo: SqliteRepository) -> None:
    mpfa = FakeAdapter(Source.MPFA, [raw_item(external_id="mpfa-1")])
    sfc = FakeAdapter(Source.SFC, [raw_item(source=Source.SFC, external_id="sfc-1")])
    summary = make_service(repo, [mpfa, sfc]).run(sources=[Source.MPFA], days=90, limit=8)
    assert [outcome.source for outcome in summary.outcomes] == [Source.MPFA]
    assert mpfa.calls == 1
    assert sfc.calls == 0
