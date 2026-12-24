"""Human review actions with append-only audit events."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from app.application.ports import AnnouncementRepository
from app.domain.models import (
    Impact,
    ReviewDecision,
    ReviewEvent,
)
from app.domain.timeutil import utc_now


class ReviewError(ValueError):
    """The review submission is not valid for this card."""


class ReviewService:
    def __init__(
        self,
        repository: AnnouncementRepository,
        *,
        now_fn: Callable[[], datetime] = utc_now,
    ) -> None:
        self.repository = repository
        self.now_fn = now_fn

    def submit(
        self,
        announcement_id: str,
        *,
        action: str,
        reviewer: str = "",
        note: str = "",
    ) -> ReviewEvent:
        card = self.repository.get_card(announcement_id)
        if card is None:
            raise LookupError("Announcement not found")
        analysis = card.analysis
        if analysis is None:
            raise ReviewError("This card has not been analysed yet.")
        if not analysis.relevant or analysis.impact == Impact.IGNORE:
            raise ReviewError("Ignored items cannot be reviewed.")

        try:
            decision = ReviewDecision(action.strip().lower())
        except ValueError as exc:
            raise ReviewError("Choose Approve, Reject or Reopen.") from exc

        clean_reviewer = reviewer.strip()
        if not clean_reviewer:
            raise ReviewError("Reviewer name is required.")
        clean_note = note.strip()
        if decision == ReviewDecision.REJECT and not clean_note:
            raise ReviewError("A rejection note is required.")
        if decision == ReviewDecision.REOPEN and card.latest_review is None:
            raise ReviewError("There is no earlier decision to reopen.")

        event = ReviewEvent(
            announcement_id=announcement_id,
            action=decision,
            reviewer=clean_reviewer[:120],
            note=clean_note[:1000],
            created_at=self.now_fn(),
        )
        return self.repository.add_review(event)
