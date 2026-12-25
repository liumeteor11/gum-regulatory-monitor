"""Digest service: window, grouping, filters, exclusions and Markdown export."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.application.digest import DigestService, render_markdown
from app.domain.models import (
    BusinessLine,
    DocType,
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


@pytest.fixture
def repo(tmp_path: Path) -> SqliteRepository:
    database = Database(tmp_path / "digest.db")
    database.initialize()
    return SqliteRepository(database)


def seed_card(
    repo: SqliteRepository,
    *,
    external_id: str,
    source: Source,
    title: str,
    days_ago: int,
    impact: Impact,
    lines: list[BusinessLine],
    regulators: list[Regulator] | None = None,
    relevant: bool = True,
) -> str:
    published = NOW - timedelta(days=days_ago)
    announcement = make_announcement(
        source=source,
        external_id=external_id,
        title=title,
        published_at=published,
        first_seen_at=published,
        doc_type=DocType.CIRCULAR,
    )
    _, stored = repo.upsert_announcement(announcement)
    repo.add_analysis(
        make_analysis_record(
            stored.id,
            created_at=published + timedelta(minutes=5),
            relevant=relevant,
            impact=impact,
            impact_reason=f"{impact.value} — test reason for {title}.",
            business_lines=lines,
            regulators=(
                regulators
                if regulators is not None
                else ([Regulator(source.value)] if relevant else [])
            ),
            what_changed=["Test change."] if relevant else [],
            evidence_quotes=(
                ["registered intermediaries must review access controls"] if relevant else []
            ),
            tldr=f"Summary for {title}.",
            why_it_matters=f"Relevant to GUM because {title}.",
        )
    )
    return stored.id


def review(
    repo: SqliteRepository, announcement_id: str, action: ReviewDecision, at: datetime
) -> None:
    repo.add_review(
        ReviewEvent(
            announcement_id=announcement_id,
            action=action,
            reviewer="Demo reviewer",
            note="test",
            created_at=at,
        )
    )


def seed_digest(repo: SqliteRepository) -> None:
    seed_card(
        repo,
        external_id="high-1",
        source=Source.MPFA,
        title="MPF conduct circular",
        days_ago=1,
        impact=Impact.HIGH,
        lines=[BusinessLine.MPF],
    )
    medium = seed_card(
        repo,
        external_id="med-1",
        source=Source.MPFA,
        title="ORSO guidance note",
        days_ago=2,
        impact=Impact.MEDIUM,
        lines=[BusinessLine.ORSO],
    )
    low = seed_card(
        repo,
        external_id="low-1",
        source=Source.SFC,
        title="Rejected insurance item",
        days_ago=3,
        impact=Impact.LOW,
        lines=[BusinessLine.INSURANCE_BENEFITS],
    )
    seed_card(
        repo,
        external_id="unrated-1",
        source=Source.AMCM,
        title="Macau notice needing review",
        days_ago=4,
        impact=Impact.UNRATED,
        lines=[],
        regulators=[Regulator.AMCM],
    )
    seed_card(
        repo,
        external_id="ignored-1",
        source=Source.SFC,
        title="Ignored speech",
        days_ago=5,
        impact=Impact.IGNORE,
        lines=[],
        regulators=[],
        relevant=False,
    )
    seed_card(
        repo,
        external_id="old-high",
        source=Source.IA,
        title="Old high outside 30 days",
        days_ago=45,
        impact=Impact.HIGH,
        lines=[BusinessLine.INSURANCE_BENEFITS],
    )
    review(repo, medium, ReviewDecision.APPROVE, NOW - timedelta(hours=2))
    review(repo, low, ReviewDecision.REJECT, NOW - timedelta(hours=1))


def test_digest_groups_counts_and_exclusions(repo: SqliteRepository) -> None:
    seed_digest(repo)
    service = DigestService(repo, now_fn=lambda: NOW)
    view = service.build_view(days=30)
    assert [group.title for group in view.groups] == ["High", "Medium", "Needs review"]
    assert [group.count for group in view.groups] == [1, 1, 1]
    assert view.counts.high == 1
    assert view.counts.medium == 1
    assert view.counts.low == 0  # rejected item excluded
    assert view.counts.unrated == 1
    assert view.counts.pending == 2
    assert view.counts.ignored == 1
    assert view.total_announcements == 6
    titles = [group.cards[0].announcement.title for group in view.groups]
    assert titles == ["MPF conduct circular", "ORSO guidance note", "Macau notice needing review"]
    # old high (45 days) is outside the 30-day window
    all_titles = [card.announcement.title for group in view.groups for card in group.cards]
    assert "Old high outside 30 days" not in all_titles
    assert "Ignored speech" not in all_titles

    wider = service.build_view(days=60)
    all_wide = [card.announcement.title for group in wider.groups for card in group.cards]
    assert "Old high outside 30 days" in all_wide
    assert wider.counts.high == 2


def test_digest_filters_by_impact_tag_and_query(repo: SqliteRepository) -> None:
    seed_digest(repo)
    service = DigestService(repo, now_fn=lambda: NOW)

    medium = service.build_view(days=30, impact="Medium")
    assert [g.title for g in medium.groups] == ["Medium"]
    assert medium.counts.medium == 1  # window totals unchanged by filter

    macau = service.build_view(days=30, tag="AMCM")
    assert [c.announcement.external_id for g in macau.groups for c in g.cards] == ["unrated-1"]

    found = service.build_view(days=30, query="ORSO guidance")
    assert [c.announcement.external_id for g in found.groups for c in g.cards] == ["med-1"]

    empty = service.build_view(days=30, query="no-such-term")
    assert empty.groups == []
    assert empty.filters_active is True
    assert empty.visible_count == 0

    invalid = service.build_view(days=30, impact="Bogus", tag="Bogus")
    assert invalid.selected_impact is None and invalid.selected_tag is None
    assert invalid.visible_count == 3


def test_markdown_export_matches_digest_items(repo: SqliteRepository) -> None:
    seed_digest(repo)
    service = DigestService(repo, now_fn=lambda: NOW)
    view = service.build_view(days=30)
    text = render_markdown(view)
    assert "**Subject:** GUM Regulatory Update Digest" in text
    assert "1 High · 1 Medium · 0 Low · 1 Needs review" in text
    assert "## HIGH (1)" in text
    assert "## MEDIUM (1)" in text
    assert "## NEEDS REVIEW (1)" in text
    assert "MPF conduct circular" in text
    assert "Pending" in text
    assert "Approved" in text
    assert "https://example.org/announcements/high-1" in text
    assert "Rejected insurance item" not in text
    assert "Ignored speech" not in text
    assert "Old high outside 30 days" not in text


def test_detail_returns_reviews_newest_first(repo: SqliteRepository) -> None:
    seed_digest(repo)
    service = DigestService(repo, now_fn=lambda: NOW)
    cards = repo.list_cards()
    medium = next(c for c in cards if c.announcement.external_id == "med-1")
    detail = service.get_detail(medium.announcement.id)
    assert detail is not None
    assert detail.card.analysis is not None
    assert [event.action for event in detail.reviews] == [ReviewDecision.APPROVE]
    assert service.get_detail("missing-id") is None
