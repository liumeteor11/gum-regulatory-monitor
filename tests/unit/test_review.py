"""ReviewService rules: approve/reject/reopen, notes, audit and ignored guards."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.application.review import ReviewError, ReviewService
from app.domain.models import (
    Impact,
    ReviewDecision,
    ReviewStatus,
)
from app.infrastructure.db import Database
from app.infrastructure.repositories import SqliteRepository
from tests.factories import make_analysis_record, make_announcement

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=UTC)


def make_repo(tmp_path: Path) -> tuple[SqliteRepository, str, str]:
    db = Database(tmp_path / "review.db")
    db.initialize()
    repo = SqliteRepository(db)
    _, normal = repo.upsert_announcement(make_announcement(external_id="normal-1"))
    repo.add_analysis(make_analysis_record(normal.id))
    _, ignored = repo.upsert_announcement(make_announcement(external_id="ignored-1"))
    repo.add_analysis(
        make_analysis_record(
            ignored.id,
            relevant=False,
            impact=Impact.IGNORE,
            business_lines=[],
            geography="Unknown",
            what_changed=[],
            evidence_quotes=[],
        )
    )
    _, raw = repo.upsert_announcement(make_announcement(external_id="raw-1"))
    return repo, normal.id, ignored.id


def test_approve_persists_and_sets_status(tmp_path: Path) -> None:
    repo, normal_id, _ = make_repo(tmp_path)
    service = ReviewService(repo, now_fn=lambda: NOW)
    event = service.submit(normal_id, action="approve", reviewer="Alice", note="Looks right.")
    assert event.action == ReviewDecision.APPROVE
    assert event.id is not None
    card = repo.get_card(normal_id)
    assert card is not None and card.review_status == ReviewStatus.APPROVED
    assert len(repo.list_reviews(normal_id)) == 1


def test_reject_requires_note(tmp_path: Path) -> None:
    repo, normal_id, _ = make_repo(tmp_path)
    service = ReviewService(repo, now_fn=lambda: NOW)
    with pytest.raises(ReviewError, match="rejection note is required"):
        service.submit(normal_id, action="reject", reviewer="Alice", note="   ")
    assert repo.list_reviews(normal_id) == []

    event = service.submit(normal_id, action="reject", reviewer="Alice", note="Wrong line.")
    assert event.note == "Wrong line."
    card = repo.get_card(normal_id)
    assert card is not None and card.review_status == ReviewStatus.REJECTED


def test_invalid_action_and_blank_reviewer_are_rejected(tmp_path: Path) -> None:
    repo, normal_id, _ = make_repo(tmp_path)
    service = ReviewService(repo, now_fn=lambda: NOW)
    with pytest.raises(ReviewError, match="Choose Approve, Reject or Reopen"):
        service.submit(normal_id, action="delete", reviewer="Alice")
    with pytest.raises(ReviewError, match="Reviewer name is required"):
        service.submit(normal_id, action="approve", reviewer="  ")


def test_ignored_and_unanalysed_cards_cannot_be_reviewed(tmp_path: Path) -> None:
    repo, _, ignored_id = make_repo(tmp_path)
    service = ReviewService(repo, now_fn=lambda: NOW)
    with pytest.raises(ReviewError, match="Ignored items cannot be reviewed"):
        service.submit(ignored_id, action="approve", reviewer="Alice")

    raw_card = next(c for c in repo.list_cards() if c.announcement.external_id == "raw-1")
    with pytest.raises(ReviewError, match="has not been analysed"):
        service.submit(raw_card.announcement.id, action="approve", reviewer="Alice")


def test_reopen_requires_prior_decision_and_returns_to_pending(tmp_path: Path) -> None:
    repo, normal_id, _ = make_repo(tmp_path)
    service = ReviewService(repo, now_fn=lambda: NOW)
    with pytest.raises(ReviewError, match="no earlier decision"):
        service.submit(normal_id, action="reopen", reviewer="Alice")

    service.submit(normal_id, action="reject", reviewer="Alice", note="No.")
    service.submit(normal_id, action="reopen", reviewer="Alice", note="Reconsider.")
    card = repo.get_card(normal_id)
    assert card is not None and card.review_status == ReviewStatus.PENDING
    history = repo.list_reviews(normal_id)
    assert [e.action for e in history] == [ReviewDecision.REOPEN, ReviewDecision.REJECT]


def test_unknown_announcement_raises_lookup_error(tmp_path: Path) -> None:
    repo, _, _ = make_repo(tmp_path)
    service = ReviewService(repo, now_fn=lambda: NOW)
    with pytest.raises(LookupError):
        service.submit("missing", action="approve", reviewer="Alice")


def test_history_is_append_only(tmp_path: Path) -> None:
    repo, normal_id, _ = make_repo(tmp_path)
    service = ReviewService(repo, now_fn=lambda: NOW)
    service.submit(normal_id, action="approve", reviewer="Alice", note="ok")
    service.submit(normal_id, action="reject", reviewer="Bob", note="second thoughts")
    events = repo.list_reviews(normal_id)
    assert len(events) == 2
    assert [e.reviewer for e in events] == ["Bob", "Alice"]
    assert all(e.id is not None for e in events)
