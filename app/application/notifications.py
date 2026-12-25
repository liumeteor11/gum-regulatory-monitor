"""In-app notification service for newly collected relevant content."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from app.application.ports import NotificationRepository
from app.domain.models import AnalysisRecord, Announcement, Impact, Notification
from app.domain.timeutil import utc_now


class NotificationService:
    """Create and manage in-app notifications without blocking collection."""

    def __init__(
        self,
        repository: NotificationRepository,
        *,
        now_fn: Callable[[], datetime] = utc_now,
    ) -> None:
        self.repository = repository
        self.now_fn = now_fn

    def notify_analysis(
        self, announcement: Announcement, analysis: AnalysisRecord
    ) -> Notification | None:
        """Create one notification for a new relevant analysis; ignore items stay silent."""
        if not analysis.relevant or analysis.impact == Impact.IGNORE:
            return None
        if analysis.id is None:
            return None
        notification = Notification(
            announcement_id=announcement.id,
            analysis_id=analysis.id,
            source=announcement.source,
            title=analysis.title_en or announcement.title,
            impact=analysis.impact,
            message=analysis.tldr,
            created_at=self.now_fn(),
        )
        return self.repository.add_notification(notification)

    def list_notifications(
        self, *, limit: int = 100, unread_only: bool = False
    ) -> list[Notification]:
        return self.repository.list_notifications(limit=limit, unread_only=unread_only)

    def unread_count(self) -> int:
        return self.repository.unread_notification_count()

    def mark_read(self, notification_id: int) -> Notification | None:
        existing = self.repository.get_notification(notification_id)
        if existing is None:
            return None
        if existing.read_at is None:
            self.repository.mark_notification_read(notification_id, self.now_fn())
        return self.repository.get_notification(notification_id)

    def mark_all_read(self) -> int:
        return self.repository.mark_all_notifications_read(self.now_fn())
