"""Web tests for archive, sources, run button and review actions (T6)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.application.collect import CollectionSummary, SourceOutcome
from app.config import Settings
from app.domain.models import (
    BusinessLine,
    DocType,
    Impact,
    Regulator,
    ReviewDecision,
    ReviewEvent,
    Source,
    SourceRun,
    SourceRunStatus,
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
            impact_reason=f"{impact.value} — test reason.",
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


def seed(repo: SqliteRepository) -> dict[str, str]:
    ids: dict[str, str] = {}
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
    repo.add_review(
        ReviewEvent(
            announcement_id=ids["medium"],
            action=ReviewDecision.APPROVE,
            reviewer="Seed reviewer",
            note="Already checked",
            created_at=NOW - timedelta(hours=3),
        )
    )
    ids["rejected"] = add_card(
        repo,
        external_id="rejected-1",
        source=Source.SFC,
        title="Rejected insurance item",
        days_ago=3,
        impact=Impact.LOW,
        lines=[BusinessLine.INSURANCE_BENEFITS],
    )
    repo.add_review(
        ReviewEvent(
            announcement_id=ids["rejected"],
            action=ReviewDecision.REJECT,
            reviewer="Seed reviewer",
            note="Not relevant",
            created_at=NOW - timedelta(hours=2),
        )
    )
    ids["ignored"] = add_card(
        repo,
        external_id="ignored-1",
        source=Source.SFC,
        title="Ignored speech",
        days_ago=4,
        impact=Impact.IGNORE,
        lines=[],
        regulators=[],
        relevant=False,
    )
    ids["macau"] = add_card(
        repo,
        external_id="macau-1",
        source=Source.AMCM,
        title="Macau notice needing review",
        days_ago=5,
        impact=Impact.UNRATED,
        lines=[],
        regulators=[Regulator.AMCM],
    )
    return ids


def seed_runs(repo: SqliteRepository) -> None:
    repo.add_source_run(
        SourceRun(
            source=Source.IA,
            started_at=NOW - timedelta(hours=3),
            finished_at=NOW - timedelta(hours=3) + timedelta(seconds=2),
            status=SourceRunStatus.OK,
            fetched_count=3,
            new_count=3,
            duration_ms=2000,
        )
    )
    repo.add_source_run(
        SourceRun(
            source=Source.MPFA,
            started_at=NOW - timedelta(hours=2),
            finished_at=NOW - timedelta(hours=2) + timedelta(seconds=1),
            status=SourceRunStatus.OK,
            fetched_count=1,
            new_count=1,
            duration_ms=1000,
        )
    )
    repo.add_source_run(
        SourceRun(
            source=Source.SFC,
            started_at=NOW - timedelta(hours=1),
            finished_at=NOW - timedelta(hours=1) + timedelta(seconds=1),
            status=SourceRunStatus.ERROR,
            fetched_count=0,
            new_count=0,
            error_message="connection reset by peer",
            duration_ms=1000,
        )
    )


class FakeCollectService:
    def __init__(self, summary: CollectionSummary | None = None, error: Exception | None = None):
        self.summary = summary
        self.error = error
        self.calls: list[dict[str, int]] = []

    def run(self, **kwargs: int) -> CollectionSummary:
        self.calls.append(dict(kwargs))
        if self.error is not None:
            raise self.error
        assert self.summary is not None
        return self.summary


def ok_summary() -> CollectionSummary:
    outcomes = [
        SourceOutcome(
            source=Source.MPFA,
            status=SourceRunStatus.OK,
            fetched_count=5,
            new_count=3,
            updated_count=0,
            analyzed_count=3,
            duration_ms=1200,
        ),
        SourceOutcome(
            source=Source.SFC,
            status=SourceRunStatus.OK,
            fetched_count=2,
            new_count=0,
            updated_count=0,
            analyzed_count=0,
            duration_ms=800,
        ),
    ]
    return CollectionSummary(outcomes=outcomes, started_at=NOW, finished_at=NOW)


@pytest.fixture
def env(
    tmp_path: Path,
) -> tuple[TestClient, dict[str, str], SqliteRepository, FakeCollectService]:
    db = Database(tmp_path / "web6.db")
    db.initialize()
    repo = SqliteRepository(db)
    ids = seed(repo)
    seed_runs(repo)
    fake = FakeCollectService(summary=ok_summary())
    app = create_app(
        Settings(database_path=tmp_path / "web6.db"),
        repository=repo,
        collect_service=fake,  # type: ignore[arg-type]
        now_fn=lambda: NOW,
    )
    return TestClient(app), ids, repo, fake


def test_archive_page_shows_all_items_and_ignored_reason(
    env: tuple[TestClient, dict[str, str], SqliteRepository, FakeCollectService],
) -> None:
    client, _, _, _ = env
    response = client.get("/archive")
    assert response.status_code == 200
    text = response.text
    assert "Archive" in text
    assert "MPF conduct circular" in text
    assert "Rejected insurance item" in text
    assert "Ignored speech" in text
    assert "Ignored:" in text
    assert "Ignored speech" in text and "outside GUM" not in text  # reason from analysis
    assert "Macau notice needing review" in text
    assert "5 collected in total" in text


def test_archive_filters(
    env: tuple[TestClient, dict[str, str], SqliteRepository, FakeCollectService],
) -> None:
    client, _, _, _ = env

    sfc = client.get("/archive?source=SFC")
    assert "Ignored speech" in sfc.text
    assert "Rejected insurance item" in sfc.text
    assert "MPF conduct circular" not in sfc.text

    macau = client.get("/archive?tag=AMCM")
    assert "Macau notice needing review" in macau.text
    assert "MPF conduct circular" not in macau.text

    ignored = client.get("/archive?impact=Ignore")
    assert "Ignored speech" in ignored.text
    assert "MPF conduct circular" not in ignored.text

    rejected = client.get("/archive?status=rejected")
    assert "Rejected insurance item" in rejected.text
    assert "MPF conduct circular" not in rejected.text

    hidden = client.get("/archive?hide_ignored=1")
    assert "Ignored speech" not in hidden.text
    assert "MPF conduct circular" in hidden.text

    search = client.get("/archive?q=ORSO")
    assert "ORSO guidance note" in search.text
    assert "MPF conduct circular" not in search.text

    none = client.get("/archive?q=no-such-thing")
    assert "No items match these filters." in none.text


def test_archive_empty_state(tmp_path: Path) -> None:
    db = Database(tmp_path / "empty-archive.db")
    db.initialize()
    repo = SqliteRepository(db)
    app = create_app(
        Settings(database_path=tmp_path / "empty-archive.db"),
        repository=repo,
        now_fn=lambda: NOW,
    )
    with TestClient(app) as client:
        response = client.get("/archive")
    assert response.status_code == 200
    assert "No announcements collected yet." in response.text


def test_sources_page_health_recent_runs_and_legend(
    env: tuple[TestClient, dict[str, str], SqliteRepository, FakeCollectService],
) -> None:
    client, _, _, _ = env
    response = client.get("/sources")
    assert response.status_code == 200
    text = response.text
    assert "Sources &amp; runs" in text or "Sources & runs" in text
    for name in ["IA", "MPFA", "SFC", "AMCM"]:
        assert name in text
    assert "2 of 4 sources healthy" in text
    assert "connection reset by peer" in text
    assert "Never run" in text
    assert "How impact is rated" in text
    assert "Needs review" in text
    assert "Recent runs" in text
    assert "OK" in text and "Error" in text


def test_run_button_calls_service_and_redirects_with_flash(
    env: tuple[TestClient, dict[str, str], SqliteRepository, FakeCollectService],
) -> None:
    client, _, _, fake = env
    response = client.post("/run", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"].startswith("/sources?")
    assert fake.calls == [{"days": 90, "limit": 8}]

    followed = client.post("/run", follow_redirects=True)
    assert followed.status_code == 200
    assert "Collection finished: 2/2 sources healthy, 3 new item(s), 3 analysed." in followed.text
    assert "flash-success" in followed.text


def test_run_partial_and_unexpected_failure_flash(tmp_path: Path) -> None:
    db = Database(tmp_path / "run.db")
    db.initialize()
    repo = SqliteRepository(db)
    partial = CollectionSummary(
        outcomes=[
            SourceOutcome(
                source=Source.MPFA,
                status=SourceRunStatus.OK,
                fetched_count=2,
                new_count=1,
                updated_count=0,
                analyzed_count=1,
                duration_ms=500,
            ),
            SourceOutcome(
                source=Source.SFC,
                status=SourceRunStatus.ERROR,
                fetched_count=0,
                new_count=0,
                updated_count=0,
                analyzed_count=0,
                duration_ms=500,
                error="down",
            ),
        ],
        started_at=NOW,
        finished_at=NOW,
    )
    fake = FakeCollectService(summary=partial)
    app = create_app(
        Settings(database_path=tmp_path / "run.db"),
        repository=repo,
        collect_service=fake,  # type: ignore[arg-type]
        now_fn=lambda: NOW,
    )
    with TestClient(app) as client:
        response = client.post("/run", follow_redirects=True)
    assert response.status_code == 200
    assert "Collection finished with errors: 1/2 sources healthy" in response.text
    assert "flash-error" in response.text

    db2 = Database(tmp_path / "run2.db")
    db2.initialize()
    repo2 = SqliteRepository(db2)
    failing = FakeCollectService(error=RuntimeError("boom"))
    app2 = create_app(
        Settings(database_path=tmp_path / "run2.db"),
        repository=repo2,
        collect_service=failing,  # type: ignore[arg-type]
        now_fn=lambda: NOW,
    )
    with TestClient(app2) as client2:
        response2 = client2.post("/run", follow_redirects=True)
    assert response2.status_code == 200
    assert "Collection failed before completing" in response2.text
    assert "flash-error" in response2.text


def test_approve_review_flow_persists_and_shows_history(
    env: tuple[TestClient, dict[str, str], SqliteRepository, FakeCollectService],
) -> None:
    client, ids, repo, _ = env
    response = client.post(
        f"/announcements/{ids['high']}/review",
        data={"action": "approve", "reviewer": "Alice", "note": "Verified against the PDF."},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert f"/announcements/{ids['high']}" in response.headers["location"]

    followed = client.get(response.headers["location"])
    assert followed.status_code == 200
    assert "Review recorded: Approve by Alice." in followed.text
    assert "Approved" in followed.text
    assert "Review history" in followed.text
    assert "Alice" in followed.text
    assert "Verified against the PDF." in followed.text
    card = repo.get_card(ids["high"])
    assert card is not None and card.latest_review is not None
    assert card.latest_review.reviewer == "Alice"


def test_reject_requires_note_then_removes_from_digest(
    env: tuple[TestClient, dict[str, str], SqliteRepository, FakeCollectService],
) -> None:
    client, ids, repo, _ = env

    missing_note = client.post(
        f"/announcements/{ids['high']}/review",
        data={"action": "reject", "reviewer": "Alice", "note": ""},
    )
    assert missing_note.status_code == 422
    assert "A rejection note is required." in missing_note.text
    assert 'value="Alice"' in missing_note.text
    assert repo.list_reviews(ids["high"]) == []

    rejected = client.post(
        f"/announcements/{ids['high']}/review",
        data={"action": "reject", "reviewer": "Alice", "note": "Not a new obligation."},
        follow_redirects=True,
    )
    assert rejected.status_code == 200
    assert "Review recorded: Reject by Alice." in rejected.text
    assert "Rejected" in rejected.text

    digest = client.get("/")
    assert "MPF conduct circular" not in digest.text
    archive = client.get("/archive?status=rejected")
    assert "MPF conduct circular" in archive.text
    card = repo.get_card(ids["high"])
    assert card is not None and card.review_status.value == "rejected"


def test_reopen_restores_pending_and_digest_visibility(
    env: tuple[TestClient, dict[str, str], SqliteRepository, FakeCollectService],
) -> None:
    client, ids, repo, _ = env
    client.post(
        f"/announcements/{ids['high']}/review",
        data={"action": "reject", "reviewer": "Alice", "note": "Needs a second look."},
    )
    reopened = client.post(
        f"/announcements/{ids['high']}/review",
        data={"action": "reopen", "reviewer": "Alice", "note": "Reconsidering."},
        follow_redirects=True,
    )
    assert reopened.status_code == 200
    assert "Review recorded: Reopen by Alice." in reopened.text
    assert "Pending review" in reopened.text
    digest = client.get("/")
    assert "MPF conduct circular" in digest.text
    card = repo.get_card(ids["high"])
    assert card is not None and card.review_status.value == "pending"
    assert len(repo.list_reviews(ids["high"])) == 2


def test_invalid_review_action_ignored_item_and_unknown_id(
    env: tuple[TestClient, dict[str, str], SqliteRepository, FakeCollectService],
) -> None:
    client, ids, _, _ = env
    invalid = client.post(
        f"/announcements/{ids['high']}/review",
        data={"action": "delete", "reviewer": "Alice"},
    )
    assert invalid.status_code == 422
    assert "Choose Approve, Reject or Reopen." in invalid.text

    ignored = client.post(
        f"/announcements/{ids['ignored']}/review",
        data={"action": "approve", "reviewer": "Alice"},
    )
    assert ignored.status_code == 422
    assert "Ignored items cannot be reviewed." in ignored.text

    missing = client.post(
        "/announcements/does-not-exist/review",
        data={"action": "approve", "reviewer": "Alice"},
    )
    assert missing.status_code == 404


def test_detail_review_panel_absent_for_ignored_item(
    env: tuple[TestClient, dict[str, str], SqliteRepository, FakeCollectService],
) -> None:
    client, ids, _, _ = env
    high = client.get(f"/announcements/{ids['high']}")
    assert "Prototype review (no authentication)" in high.text
    assert f'action="/announcements/{ids["high"]}/review"' in high.text
    ignored = client.get(f"/announcements/{ids['ignored']}")
    assert "Ignored." in ignored.text
    assert "Prototype review (no authentication)" not in ignored.text
    assert f'action="/announcements/{ids["ignored"]}/review"' not in ignored.text
