"""Ports (Protocols) between application services and infrastructure."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from app.domain.models import (
    AnalysisRecord,
    AnalysisResult,
    Announcement,
    AttachmentRecord,
    CardView,
    ConnectionTestResult,
    EffectiveLLMConfig,
    Notification,
    RawAnnouncement,
    RawAttachment,
    ReviewEvent,
    Source,
    SourceRun,
    StoredLLMConfig,
    UpsertOutcome,
)


class SourceAdapter(Protocol):
    source: Source
    watch_url: str

    def fetch(
        self, limit: int, days: int, now: datetime | None = None
    ) -> list[RawAnnouncement]: ...


class Analyzer(Protocol):
    mode: str

    def analyze(self, announcement: Announcement) -> AnalysisResult: ...


class AnnouncementRepository(Protocol):
    def upsert_announcement(
        self, announcement: Announcement
    ) -> tuple[UpsertOutcome, Announcement]: ...

    def add_analysis(self, record: AnalysisRecord) -> AnalysisRecord: ...

    def get_latest_analysis(self, announcement_id: str) -> AnalysisRecord | None: ...

    def add_review(self, event: ReviewEvent) -> ReviewEvent: ...

    def list_reviews(self, announcement_id: str) -> list[ReviewEvent]: ...

    def get_card(self, announcement_id: str) -> CardView | None: ...

    def list_cards(self) -> list[CardView]: ...

    def add_source_run(self, run: SourceRun) -> SourceRun: ...

    def list_source_runs(self, limit: int = 20) -> list[SourceRun]: ...

    def latest_source_run(self, source: Source) -> SourceRun | None: ...

    def add_attachment(self, record: AttachmentRecord) -> AttachmentRecord: ...

    def list_attachments(self, announcement_id: str) -> list[AttachmentRecord]: ...

    def get_attachment(self, attachment_id: int) -> AttachmentRecord | None: ...


class NotificationRepository(Protocol):
    def add_notification(self, notification: Notification) -> Notification: ...

    def get_notification(self, notification_id: int) -> Notification | None: ...

    def list_notifications(
        self, *, limit: int = 100, unread_only: bool = False
    ) -> list[Notification]: ...

    def unread_notification_count(self) -> int: ...

    def mark_notification_read(self, notification_id: int, read_at: datetime) -> bool: ...

    def mark_all_notifications_read(self, read_at: datetime) -> int: ...


class AttachmentSaver(Protocol):
    def save(
        self,
        announcement_id: str,
        attachment: RawAttachment,
        *,
        source_url: str,
        saved_at: datetime,
    ) -> AttachmentRecord: ...


class LLMConfigRepository(Protocol):
    def get_llm_config(self) -> StoredLLMConfig | None: ...

    def save_llm_config(self, config: StoredLLMConfig) -> StoredLLMConfig: ...

    def delete_llm_config(self) -> None: ...


class SecretCipher(Protocol):
    def encrypt(self, plaintext: str) -> str: ...

    def decrypt(self, token: str) -> str: ...


class LLMConnectionTester(Protocol):
    def test(self, config: EffectiveLLMConfig) -> ConnectionTestResult: ...
