"""ArchiveService filters, ignored visibility and pagination."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.application.archive import ArchiveService, is_ignored_card
from app.domain.models import (
    BusinessLine,
    Impact,
    Regulator,
    ReviewDecision,
    ReviewEvent,
    Source,
)
from app.infrastructure.db import Database
from app.infrastructure.repositories import SqliteRepository
from tests.factories import make_analysis_record, make_announcement

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=UTC)


def seed(repo: SqliteRepository) -> dict[str, str]:
    ids: dict[str, str] = {}
    specs = [
        ("high", Source.MPFA, "MPF conduct circular", 1, Impact.HIGH, [BusinessLine.MPF], True),
        ("orso", Source.MPFA, "ORSO guidance note", 2, Impact.MEDIUM, [BusinessLine.ORSO], True),
        (
            "rejected",
            Source.SFC,
            "Rejected insurance item",
            3,
            Impact.LOW,
            [BusinessLine.INSURANCE_BENEFITS],
            True,
        ),
        ("macau", Source.AMCM, "Macau notice", 4, Impact.UNRATED, [], True),
        ("ignored", Source.SFC, "Ignored speech", 5, Impact.IGNORE, [], False),
    ]
    for key, source, title, days_ago, impact, lines, relevant in specs:
        published = NOW - timedelta(days=days_ago)
        announcement = make_announcement(
            source=source,
            external_id=f"{key}-1",
            title=title,
            published_at=published,
            first_seen_at=published,
        )
        _, stored = repo.upsert_announcement(announcement)
        repo.add_analysis(
            make_analysis_record(
                stored.id,
                created_at=published + timedelta(minutes=5),
                relevant=relevant,
                impact=impact,
                impact_reason=f"{impact.value} — test.",
                business_lines=lines,
                regulators=(
                    []
                    if not relevant
                    else [Regulator.AMCM if key == "macau" else Regulator(source.value)]
                ),
                what_changed=["Change."] if relevant else [],
                evidence_quotes=(
                    ["registered intermediaries must review access controls"] if relevant else []
                ),
                tldr=f"Summary for {title}.",
                why_it_matters="Test why.",
            )
        )
        ids[key] = stored.id
    repo.add_review(
        ReviewEvent(
            announcement_id=ids["orso"],
            action=ReviewDecision.APPROVE,
            reviewer="Demo",
            note="ok",
            created_at=NOW,
        )
    )
    repo.add_review(
        ReviewEvent(
            announcement_id=ids["rejected"],
            action=ReviewDecision.REJECT,
            reviewer="Demo",
            note="no",
            created_at=NOW,
        )
    )
    return ids


def test_archive_includes_ignored_by_default_and_can_hide(tmp_path: Path) -> None:
    db = Database(tmp_path / "archive.db")
    db.initialize()
    repo = SqliteRepository(db)
    ids = seed(repo)
    service = ArchiveService(repo)

    view = service.build_view()
    assert view.total == 5
    assert {row.announcement.id for row in view.rows} == set(ids.values())
    assert any(is_ignored_card(row) for row in view.rows)

    hidden = service.build_view(hide_ignored=True)
    assert hidden.total == 4
    assert ids["ignored"] not in {row.announcement.id for row in hidden.rows}


def test_archive_filters_by_source_tag_impact_status_and_query(tmp_path: Path) -> None:
    db = Database(tmp_path / "archive.db")
    db.initialize()
    repo = SqliteRepository(db)
    seed(repo)
    service = ArchiveService(repo)

    assert service.build_view(source="SFC").total == 2
    assert service.build_view(source="AMCM").total == 1
    assert service.build_view(tag="AMCM").total == 1
    assert service.build_view(impact="Ignore").total == 1
    assert service.build_view(status="ignored").total == 1
    assert service.build_view(status="approved").total == 1
    assert service.build_view(status="rejected").total == 1
    assert service.build_view(status="pending").total == 2  # high + macau (ignored excluded)
    assert service.build_view(q="ORSO guidance").total == 1
    assert service.build_view(q="mpf conduct").total == 1
    assert service.build_view(q="MPFA").total == 2  # regulator tag is searchable
    assert service.build_view(q="no-such-text").total == 0

    invalid = service.build_view(source="BOGUS", tag="BOGUS", impact="BOGUS", status="bogus")
    assert invalid.total == 5
    assert invalid.filters.source is None and invalid.filters.status is None


def test_archive_pagination(tmp_path: Path) -> None:
    db = Database(tmp_path / "archive.db")
    db.initialize()
    repo = SqliteRepository(db)
    seed(repo)
    service = ArchiveService(repo)

    page1 = service.build_view(per_page=2, page=1)
    assert page1.total == 5
    assert page1.total_pages == 3
    assert len(page1.rows) == 2
    page3 = service.build_view(per_page=2, page=3)
    assert len(page3.rows) == 1
    clamped = service.build_view(per_page=2, page=99)
    assert clamped.page == 3
    assert len(clamped.rows) == 1


def test_archive_shows_unanalysed_items(tmp_path: Path) -> None:
    db = Database(tmp_path / "archive.db")
    db.initialize()
    repo = SqliteRepository(db)
    raw = make_announcement(external_id="raw-1")
    repo.upsert_announcement(raw)
    view = ArchiveService(repo).build_view()
    assert view.total == 1
    assert view.rows[0].analysis is None
    assert view.has_any is True
