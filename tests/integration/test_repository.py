"""SQLite repository contract, persistence and migration tests."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.domain.models import (
    Regulator,
    ReviewDecision,
    ReviewEvent,
    ReviewStatus,
    Source,
    SourceRun,
    SourceRunStatus,
    UpsertOutcome,
)
from app.infrastructure.db import Database, SchemaVersionError
from app.infrastructure.repositories import SqliteRepository
from tests.factories import make_analysis_record, make_announcement


@pytest.fixture
def db(tmp_path: Path) -> Database:
    database = Database(tmp_path / "app.db")
    database.initialize()
    return database


def test_upsert_creates_deduplicates_and_updates_snapshot(db: Database) -> None:
    repo = SqliteRepository(db)
    first = make_announcement(external_id="circ-1", content="Original body")
    outcome, stored = repo.upsert_announcement(first)
    assert outcome == UpsertOutcome.CREATED
    assert stored.id == first.id

    unchanged = make_announcement(external_id="circ-1", content="Original body")
    outcome, stored_again = repo.upsert_announcement(unchanged)
    assert outcome == UpsertOutcome.UNCHANGED
    assert stored_again.id == first.id
    assert stored_again.first_seen_at == first.first_seen_at

    changed = make_announcement(
        external_id="circ-1",
        content="Updated body",
        published_at=datetime(2026, 12, 1, 4, 0, tzinfo=UTC),
    )
    outcome, stored_changed = repo.upsert_announcement(changed)
    assert outcome == UpsertOutcome.UPDATED
    assert stored_changed.id == first.id
    assert stored_changed.raw_content == "Updated body"
    assert stored_changed.first_seen_at == first.first_seen_at
    assert stored_changed.content_hash != first.content_hash

    cards = repo.list_cards()
    assert len(cards) == 1
    assert cards[0].announcement.raw_content == "Updated body"


def test_analysis_versions_append_and_latest_wins(db: Database) -> None:
    repo = SqliteRepository(db)
    _, ann = repo.upsert_announcement(make_announcement(external_id="a-1"))
    first = repo.add_analysis(
        make_analysis_record(
            ann.id, created_at=datetime(2026, 12, 20, 9, 5, tzinfo=UTC), tldr="First"
        )
    )
    second = repo.add_analysis(
        make_analysis_record(
            ann.id,
            created_at=datetime(2026, 12, 20, 10, 5, tzinfo=UTC),
            tldr="Second",
            confidence=0.9,
        )
    )
    assert first.id is not None and second.id is not None
    latest = repo.get_latest_analysis(ann.id)
    assert latest is not None
    assert latest.id == second.id
    assert latest.tldr == "Second"

    card = repo.get_card(ann.id)
    assert card is not None
    assert card.analysis is not None
    assert card.analysis.id == second.id
    assert card.review_status == ReviewStatus.PENDING


def test_reviews_are_append_only_and_latest_sets_status(db: Database) -> None:
    repo = SqliteRepository(db)
    _, ann = repo.upsert_announcement(make_announcement(external_id="a-2"))
    repo.add_analysis(make_analysis_record(ann.id))

    approve = repo.add_review(
        ReviewEvent(
            announcement_id=ann.id,
            action=ReviewDecision.APPROVE,
            reviewer="Demo reviewer",
            note="Looks accurate.",
            created_at=datetime(2026, 12, 21, 9, 0, tzinfo=UTC),
        )
    )
    reject = repo.add_review(
        ReviewEvent(
            announcement_id=ann.id,
            action=ReviewDecision.REJECT,
            reviewer="Demo reviewer",
            note="Wrong business line.",
            created_at=datetime(2026, 12, 21, 9, 5, tzinfo=UTC),
        )
    )
    assert approve.id is not None and reject.id is not None

    history = repo.list_reviews(ann.id)
    assert [event.id for event in history] == [reject.id, approve.id]
    card = repo.get_card(ann.id)
    assert card is not None and card.latest_review is not None
    assert card.review_status == ReviewStatus.REJECTED


def test_reopen_returns_to_pending_status(db: Database) -> None:
    repo = SqliteRepository(db)
    _, ann = repo.upsert_announcement(make_announcement(external_id="a-3"))
    repo.add_review(
        ReviewEvent(
            announcement_id=ann.id,
            action=ReviewDecision.REJECT,
            reviewer="R",
            note="No",
            created_at=datetime(2026, 12, 21, 9, 0, tzinfo=UTC),
        )
    )
    repo.add_review(
        ReviewEvent(
            announcement_id=ann.id,
            action=ReviewDecision.REOPEN,
            reviewer="R",
            note="Reconsider",
            created_at=datetime(2026, 12, 21, 9, 1, tzinfo=UTC),
        )
    )
    card = repo.get_card(ann.id)
    assert card is not None
    assert card.review_status == ReviewStatus.PENDING


def test_source_runs_persist_and_latest_per_source(db: Database) -> None:
    repo = SqliteRepository(db)
    base = datetime(2026, 12, 22, 6, 0, tzinfo=UTC)
    run1 = repo.add_source_run(
        SourceRun(
            source=Source.SFC,
            started_at=base,
            finished_at=base + timedelta(seconds=2),
            status=SourceRunStatus.ERROR,
            fetched_count=0,
            new_count=0,
            error_message="Connection reset",
            duration_ms=2000,
        )
    )
    run2 = repo.add_source_run(
        SourceRun(
            source=Source.SFC,
            started_at=base + timedelta(minutes=30),
            finished_at=base + timedelta(minutes=30, seconds=1),
            status=SourceRunStatus.OK,
            fetched_count=8,
            new_count=3,
            duration_ms=1000,
        )
    )
    repo.add_source_run(
        SourceRun(
            source=Source.AMCM,
            started_at=base - timedelta(minutes=5),
            finished_at=base - timedelta(minutes=5) + timedelta(seconds=1),
            status=SourceRunStatus.OK,
            fetched_count=5,
            new_count=5,
            duration_ms=1000,
        )
    )
    assert run1.id is not None and run2.id is not None
    latest = repo.latest_source_run(Source.SFC)
    assert latest is not None and latest.id == run2.id
    assert latest.status == SourceRunStatus.OK
    all_runs = repo.list_source_runs(limit=10)
    assert len(all_runs) == 3
    assert [run.source for run in all_runs] == [Source.SFC, Source.SFC, Source.AMCM]


def test_data_survives_reopen(tmp_path: Path) -> None:
    path = tmp_path / "persist.db"
    first_db = Database(path)
    first_db.initialize()
    first_db.initialize()  # idempotent migrations
    repo = SqliteRepository(first_db)
    _, ann = repo.upsert_announcement(make_announcement(external_id="persist-1"))
    repo.add_analysis(make_analysis_record(ann.id))

    second_db = Database(path)
    second_db.initialize()
    reopened = SqliteRepository(second_db)
    card = reopened.get_card(ann.id)
    assert card is not None
    assert card.analysis is not None
    assert card.analysis.relevant is True


def test_newer_schema_version_fails_fast(tmp_path: Path) -> None:
    path = tmp_path / "future.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    conn.execute("INSERT INTO meta(key, value) VALUES('schema_version', '99')")
    conn.commit()
    conn.close()
    with pytest.raises(SchemaVersionError, match="newer than supported"):
        Database(path).initialize()


def test_unicodedata_and_metadata_round_trip(db: Database) -> None:
    repo = SqliteRepository(db)
    ann = make_announcement(
        source=Source.AMCM,
        external_id="amcm-1",
        title="強積金新規定",
        content="澳門金融管理局發布新規定。",
        language="zh-MO",
        metadata={"category": "notice", "extraction_failed": False},
    )
    _, stored = repo.upsert_announcement(ann)
    repo.add_analysis(
        make_analysis_record(
            stored.id,
            business_lines=[],
            regulators=[Regulator.AMCM],
            evidence_quotes=["澳門金融管理局發布新規定"],
            what_changed=["新規定要求匯報。"],
            tldr="AMCM issued a new rule.",
        )
    )
    card = repo.get_card(stored.id)
    assert card is not None
    assert card.announcement.title == "強積金新規定"
    assert card.announcement.metadata["category"] == "notice"
    assert card.analysis is not None
    assert card.analysis.tags == ["AMCM"]
    assert card.analysis.evidence_quotes == ["澳門金融管理局發布新規定"]
