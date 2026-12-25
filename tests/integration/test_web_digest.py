"""Web tests for the digest, card detail and Markdown export (T5)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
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
from app.main import create_app
from tests.factories import make_analysis_record, make_announcement

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=UTC)


def add_card(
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
    evidence_quotes: list[str] | None = None,
    title_en: str | None = None,
    model_name: str = "test-model",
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
    quotes = (
        evidence_quotes
        if evidence_quotes is not None
        else (["registered intermediaries must review access controls"] if relevant else [])
    )
    repo.add_analysis(
        make_analysis_record(
            stored.id,
            created_at=published + timedelta(minutes=5),
            relevant=relevant,
            title_en=title_en or title,
            impact=impact,
            impact_reason=f"{impact.value} — test reason for {title}.",
            business_lines=lines,
            regulators=(
                regulators
                if regulators is not None
                else ([Regulator(source.value)] if relevant else [])
            ),
            what_changed=["Test change."] if relevant else [],
            evidence_quotes=quotes,
            tldr=f"Summary for {title}.",
            why_it_matters=f"Relevant to GUM because {title}.",
            model_name=model_name,
        )
    )
    return stored.id


def add_review(repo: SqliteRepository, announcement_id: str, action: ReviewDecision) -> None:
    repo.add_review(
        ReviewEvent(
            announcement_id=announcement_id,
            action=action,
            reviewer="Demo reviewer",
            note="test note",
            created_at=NOW - timedelta(hours=1),
        )
    )


def seed(repo: SqliteRepository) -> dict[str, str]:
    ids = {}
    ids["high"] = add_card(
        repo,
        external_id="high-1",
        source=Source.MPFA,
        title="MPF conduct circular",
        days_ago=1,
        impact=Impact.HIGH,
        lines=[BusinessLine.MPF],
    )
    ids["medium"] = add_card(
        repo,
        external_id="med-1",
        source=Source.MPFA,
        title="ORSO guidance note",
        days_ago=2,
        impact=Impact.MEDIUM,
        lines=[BusinessLine.ORSO],
    )
    add_review(repo, ids["medium"], ReviewDecision.APPROVE)
    ids["rejected"] = add_card(
        repo,
        external_id="rejected-1",
        source=Source.SFC,
        title="Rejected insurance item",
        days_ago=3,
        impact=Impact.LOW,
        lines=[BusinessLine.INSURANCE_BENEFITS],
    )
    add_review(repo, ids["rejected"], ReviewDecision.REJECT)
    ids["unrated"] = add_card(
        repo,
        external_id="unrated-1",
        source=Source.AMCM,
        title="Macau notice needing review",
        days_ago=4,
        impact=Impact.UNRATED,
        lines=[],
        regulators=[Regulator.AMCM],
        evidence_quotes=["澳門金融管理局發布新規定"],
    )
    ids["ignored"] = add_card(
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
    ids["old"] = add_card(
        repo,
        external_id="old-high",
        source=Source.IA,
        title="Old high outside 30 days",
        days_ago=45,
        impact=Impact.HIGH,
        lines=[BusinessLine.INSURANCE_BENEFITS],
    )
    return ids


@pytest.fixture
def client_and_ids(tmp_path: Path) -> tuple[TestClient, dict[str, str], SqliteRepository]:
    db = Database(tmp_path / "web.db")
    db.initialize()
    repo = SqliteRepository(db)
    ids = seed(repo)
    settings = Settings(database_path=tmp_path / "web.db")
    app = create_app(settings, repository=repo, now_fn=lambda: NOW)
    return TestClient(app), ids, repo


def test_digest_renders_groups_counts_and_excludes_ignored(
    client_and_ids: tuple[TestClient, dict[str, str], SqliteRepository],
) -> None:
    client, _, _ = client_and_ids
    response = client.get("/")
    assert response.status_code == 200
    text = response.text
    assert "What changed for GUM" in text
    assert "Heuristic mode" in text
    assert "Download .md" in text
    assert "MPF conduct circular" in text
    assert "ORSO guidance note" in text
    assert "Macau notice needing review" in text
    assert "Approved" in text
    assert "Needs review" in text
    assert "Rejected insurance item" not in text
    assert "Ignored speech" not in text
    assert "Old high outside 30 days" not in text
    assert text.index("MPF conduct circular") < text.index("ORSO guidance note")
    assert "2 pending review" in text  # High + Unrated are still pending


def test_digest_filters_and_empty_filter_state(
    client_and_ids: tuple[TestClient, dict[str, str], SqliteRepository],
) -> None:
    client, _, _ = client_and_ids

    high = client.get("/?impact=High")
    assert "MPF conduct circular" in high.text
    assert "ORSO guidance note" not in high.text

    macau = client.get("/?tag=AMCM")
    assert "Macau notice needing review" in macau.text
    assert "MPF conduct circular" not in macau.text

    search = client.get("/?q=ORSO")
    assert "ORSO guidance note" in search.text
    assert "MPF conduct circular" not in search.text

    none = client.get("/?q=no-such-term")
    assert "No cards match these filters." in none.text
    assert "Clear filters" in none.text

    wider = client.get("/?days=90")
    assert "Old high outside 30 days" in wider.text

    invalid = client.get("/?days=abc&impact=Bogus&tag=Bogus")
    assert invalid.status_code == 200
    assert "MPF conduct circular" in invalid.text


def test_digest_empty_database_state(tmp_path: Path) -> None:
    db = Database(tmp_path / "empty.db")
    db.initialize()
    repo = SqliteRepository(db)
    app = create_app(
        Settings(database_path=tmp_path / "empty.db"), repository=repo, now_fn=lambda: NOW
    )
    with TestClient(app) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert "No announcements collected yet." in response.text
    assert "Check source status" in response.text


def test_markdown_endpoint_matches_digest(
    client_and_ids: tuple[TestClient, dict[str, str], SqliteRepository],
) -> None:
    client, _, _ = client_and_ids
    response = client.get("/digest.md?days=30")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/markdown")
    assert "gum-regulatory-digest.md" in response.headers["content-disposition"]
    body = response.text
    assert "**Subject:** GUM Regulatory Update Digest" in body
    assert "MPF conduct circular" in body
    assert "ORSO guidance note" in body
    assert "Rejected insurance item" not in body
    assert "Ignored speech" not in body
    assert "Old high outside 30 days" not in body


def test_detail_shows_fixed_sections_evidence_and_provenance(
    client_and_ids: tuple[TestClient, dict[str, str], SqliteRepository],
) -> None:
    client, ids, _ = client_and_ids
    response = client.get(f"/announcements/{ids['high']}")
    assert response.status_code == 200
    text = response.text
    for label in [
        "TL;DR",
        "What changed",
        "Why it matters to GUM",
        "Recommended action",
        "Key dates",
        "Evidence",
        "Saved original files",
        "Full extracted text",
        "Triage",
    ]:
        assert label in text
    assert "MPF conduct circular" in text
    assert "Verbatim from source text" in text
    assert "registered intermediaries must review access controls" in text
    assert "llm · test-model" in text
    assert "Pending review" in text
    assert "https://example.org/announcements/high-1" in text


def test_detail_ignored_item_shows_banner(
    client_and_ids: tuple[TestClient, dict[str, str], SqliteRepository],
) -> None:
    client, ids, _ = client_and_ids
    response = client.get(f"/announcements/{ids['ignored']}")
    assert response.status_code == 200
    assert "Ignored." in response.text
    assert "excluded from the digest" in response.text


def test_detail_unknown_id_returns_404(
    client_and_ids: tuple[TestClient, dict[str, str], SqliteRepository],
) -> None:
    client, _, _ = client_and_ids
    response = client.get("/announcements/does-not-exist")
    assert response.status_code == 404
    assert "This page is not in the record." in response.text


def test_untrusted_html_is_escaped(
    client_and_ids: tuple[TestClient, dict[str, str], SqliteRepository],
) -> None:
    client, _, repo = client_and_ids
    malicious_id = add_card(
        repo,
        external_id="xss-1",
        source=Source.SFC,
        title="<script>alert('title')</script>",
        title_en="<script>alert('en')</script>",
        days_ago=1,
        impact=Impact.LOW,
        lines=[BusinessLine.MPF],
    )
    detail = client.get(f"/announcements/{malicious_id}")
    assert "<script>alert" not in detail.text
    assert "&lt;script&gt;alert" in detail.text
    digest = client.get("/")
    assert "<script>alert" not in digest.text
    assert "&lt;script&gt;alert" in digest.text
