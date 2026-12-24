"""Source health view: statuses, latest publication, run ordering and summary."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.application.source_health import SourceHealthService
from app.domain.models import Source, SourceRun, SourceRunStatus
from app.infrastructure.db import Database
from app.infrastructure.repositories import SqliteRepository
from tests.factories import make_announcement

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=UTC)


def test_never_run_sources_show_never_status(tmp_path: Path) -> None:
    db = Database(tmp_path / "health.db")
    db.initialize()
    repo = SqliteRepository(db)
    view = SourceHealthService(repo).build_view()
    assert len(view.items) == 4
    assert {item.status for item in view.items} == {"never"}
    assert view.healthy_count == 0
    assert view.summary_text == "No collection has run yet."
    assert view.recent_runs == []


def test_latest_run_determines_health_and_counts(tmp_path: Path) -> None:
    db = Database(tmp_path / "health.db")
    db.initialize()
    repo = SqliteRepository(db)
    repo.add_source_run(
        SourceRun(
            source=Source.IA,
            started_at=NOW - timedelta(hours=2),
            finished_at=NOW - timedelta(hours=2) + timedelta(seconds=2),
            status=SourceRunStatus.OK,
            fetched_count=3,
            new_count=3,
            duration_ms=2000,
        )
    )
    repo.add_source_run(
        SourceRun(
            source=Source.MPFA,
            started_at=NOW - timedelta(hours=1),
            finished_at=NOW - timedelta(hours=1) + timedelta(seconds=1),
            status=SourceRunStatus.ERROR,
            fetched_count=0,
            new_count=0,
            error_message="connection reset",
            duration_ms=1000,
        )
    )
    repo.upsert_announcement(
        make_announcement(
            source=Source.IA,
            external_id="ia-1",
            published_at=NOW - timedelta(days=1),
        )
    )
    repo.add_source_run(
        SourceRun(
            source=Source.SFC,
            started_at=NOW - timedelta(minutes=30),
            finished_at=NOW - timedelta(minutes=30) + timedelta(seconds=1),
            status=SourceRunStatus.OK,
            fetched_count=8,
            new_count=0,
            duration_ms=1000,
        )
    )

    view = SourceHealthService(repo).build_view()
    by_source = {item.source: item for item in view.items}
    assert by_source[Source.IA].status == "ok"
    assert by_source[Source.IA].status_label == "Healthy"
    assert by_source[Source.MPFA].status == "error"
    assert by_source[Source.MPFA].latest_run is not None
    assert by_source[Source.MPFA].latest_run.error_message == "connection reset"
    assert by_source[Source.SFC].status == "ok"
    assert by_source[Source.AMCM].status == "never"
    assert view.healthy_count == 2
    assert "2 of 4 sources healthy" in view.summary_text
    assert by_source[Source.IA].card_count == 1
    assert by_source[Source.IA].latest_published_at == NOW - timedelta(days=1)
    assert view.last_run is not None and view.last_run.source == Source.SFC
    assert len(view.recent_runs) == 3
    assert [run.source for run in view.recent_runs] == [Source.SFC, Source.MPFA, Source.IA]


def test_ok_run_with_zero_fetched_is_not_healthy(tmp_path: Path) -> None:
    db = Database(tmp_path / "health.db")
    db.initialize()
    repo = SqliteRepository(db)
    repo.add_source_run(
        SourceRun(
            source=Source.SFC,
            started_at=NOW,
            finished_at=NOW,
            status=SourceRunStatus.OK,
            fetched_count=0,
            new_count=0,
            duration_ms=100,
        )
    )
    view = SourceHealthService(repo).build_view()
    sfc = next(item for item in view.items if item.source == Source.SFC)
    assert sfc.status == "error"
