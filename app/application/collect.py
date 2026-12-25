"""Collect-and-analyse pipeline with per-source failure isolation."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

from app.application.ports import (
    Analyzer,
    AnnouncementRepository,
    AttachmentSaver,
    SourceAdapter,
)
from app.domain.hashing import content_hash, snapshot_hash
from app.domain.models import (
    AnalysisRecord,
    Announcement,
    RawAnnouncement,
    Source,
    SourceRun,
    SourceRunStatus,
    UpsertOutcome,
)
from app.domain.timeutil import utc_now
from app.infrastructure.http import SourceError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SourceOutcome:
    source: Source
    status: SourceRunStatus
    fetched_count: int
    new_count: int
    updated_count: int
    analyzed_count: int
    duration_ms: int
    error: str | None = None

    @property
    def healthy(self) -> bool:
        return self.status == SourceRunStatus.OK and self.fetched_count > 0


@dataclass(frozen=True)
class CollectionSummary:
    outcomes: list[SourceOutcome]
    started_at: datetime
    finished_at: datetime

    @property
    def status(self) -> str:
        healthy = self.healthy_count
        if self.outcomes and healthy == len(self.outcomes):
            return "ok"
        if healthy > 0:
            return "partial"
        return "error"

    @property
    def healthy_count(self) -> int:
        return sum(1 for outcome in self.outcomes if outcome.healthy)

    @property
    def total_new(self) -> int:
        return sum(outcome.new_count for outcome in self.outcomes)

    @property
    def total_updated(self) -> int:
        return sum(outcome.updated_count for outcome in self.outcomes)

    @property
    def total_analyzed(self) -> int:
        return sum(outcome.analyzed_count for outcome in self.outcomes)

    def flash_message(self) -> str:
        total = len(self.outcomes)
        healthy = self.healthy_count
        if self.status == "ok":
            return (
                f"Collection finished: {healthy}/{total} sources healthy, "
                f"{self.total_new} new item(s), {self.total_analyzed} analysed."
            )
        if self.status == "partial":
            return (
                f"Collection finished with errors: {healthy}/{total} sources healthy, "
                f"{self.total_new} new item(s). Check the runs table for details."
            )
        return "Collection failed: no source returned data. Check the runs table and endpoints."


class CollectService:
    """Fetch every selected source, persist snapshots, analyse new or changed items."""

    def __init__(
        self,
        repository: AnnouncementRepository,
        adapters: Sequence[SourceAdapter],
        analyzer: Analyzer,
        *,
        attachments: AttachmentSaver | None = None,
        now_fn: Callable[[], datetime] = utc_now,
        on_new_analysis: Callable[[Announcement, AnalysisRecord], object] | None = None,
    ) -> None:
        self.repository = repository
        self.adapters = list(adapters)
        self.analyzer = analyzer
        self.attachments = attachments
        self.now_fn = now_fn
        self.on_new_analysis = on_new_analysis

    def run(
        self,
        *,
        sources: Sequence[Source] | None = None,
        days: int = 90,
        limit: int = 8,
        reanalyze: bool = False,
    ) -> CollectionSummary:
        selected = set(sources) if sources else None
        started = self.now_fn()
        outcomes: list[SourceOutcome] = []
        for adapter in self.adapters:
            if selected is not None and adapter.source not in selected:
                continue
            outcomes.append(self._run_one(adapter, days=days, limit=limit, reanalyze=reanalyze))
        return CollectionSummary(
            outcomes=outcomes,
            started_at=started,
            finished_at=self.now_fn(),
        )

    def _run_one(
        self,
        adapter: SourceAdapter,
        *,
        days: int,
        limit: int,
        reanalyze: bool,
    ) -> SourceOutcome:
        started_at = self.now_fn()
        started_clock = time.monotonic()
        fetched_count = 0
        new_count = 0
        updated_count = 0
        analyzed_count = 0
        try:
            raw_items = adapter.fetch(limit=limit, days=days)
            fetched_count = len(raw_items)
            if not raw_items:
                raise SourceError("0 items returned")

            for raw in raw_items:
                announcement = self._to_announcement(raw, first_seen_at=self.now_fn())
                outcome, stored = self.repository.upsert_announcement(announcement)
                if outcome == UpsertOutcome.CREATED:
                    new_count += 1
                elif outcome == UpsertOutcome.UPDATED:
                    updated_count += 1

                if self.attachments is not None and raw.attachments:
                    for attachment in raw.attachments:
                        try:
                            attachment_record = self.attachments.save(
                                stored.id,
                                attachment,
                                source_url=stored.url,
                                saved_at=self.now_fn(),
                            )
                            self.repository.add_attachment(attachment_record)
                        except Exception as exc:
                            logger.warning(
                                "Attachment save failed for %s (%s): %s",
                                stored.id,
                                attachment.filename,
                                type(exc).__name__,
                            )

                has_analysis = self.repository.get_latest_analysis(stored.id) is not None
                should_analyze = (
                    outcome in {UpsertOutcome.CREATED, UpsertOutcome.UPDATED}
                    or reanalyze
                    or not has_analysis
                )
                if not should_analyze:
                    continue
                result = self.analyzer.analyze(stored)
                analysis_record = AnalysisRecord(
                    **result.model_dump(),
                    announcement_id=stored.id,
                    created_at=self.now_fn(),
                )
                analysis_record = self.repository.add_analysis(analysis_record)
                analyzed_count += 1
                if self.on_new_analysis is not None and outcome in {
                    UpsertOutcome.CREATED,
                    UpsertOutcome.UPDATED,
                }:
                    try:
                        self.on_new_analysis(stored, analysis_record)
                    except Exception as exc:
                        logger.warning(
                            "Notification callback failed for %s (%s): %s",
                            stored.id,
                            type(exc).__name__,
                            str(exc)[:160],
                        )

            duration_ms = int((time.monotonic() - started_clock) * 1000)
            finished_at = self.now_fn()
            self.repository.add_source_run(
                SourceRun(
                    source=adapter.source,
                    started_at=started_at,
                    finished_at=finished_at,
                    status=SourceRunStatus.OK,
                    fetched_count=fetched_count,
                    new_count=new_count,
                    duration_ms=duration_ms,
                )
            )
            return SourceOutcome(
                source=adapter.source,
                status=SourceRunStatus.OK,
                fetched_count=fetched_count,
                new_count=new_count,
                updated_count=updated_count,
                analyzed_count=analyzed_count,
                duration_ms=duration_ms,
            )
        except Exception as exc:
            duration_ms = int((time.monotonic() - started_clock) * 1000)
            message = (str(exc) or type(exc).__name__)[:500]
            logger.warning("Source %s failed: %s", adapter.source.value, message)
            self.repository.add_source_run(
                SourceRun(
                    source=adapter.source,
                    started_at=started_at,
                    finished_at=self.now_fn(),
                    status=SourceRunStatus.ERROR,
                    fetched_count=fetched_count,
                    new_count=new_count,
                    error_message=message,
                    duration_ms=duration_ms,
                )
            )
            return SourceOutcome(
                source=adapter.source,
                status=SourceRunStatus.ERROR,
                fetched_count=fetched_count,
                new_count=new_count,
                updated_count=updated_count,
                analyzed_count=analyzed_count,
                duration_ms=duration_ms,
                error=message,
            )

    @staticmethod
    def _to_announcement(raw: RawAnnouncement, *, first_seen_at: datetime) -> Announcement:
        # Title-only feeds (IA RSS) use the headline as their hashable content, so a
        # changed headline is treated as a changed snapshot.
        effective_content = raw.content.strip() or raw.title.strip()
        return Announcement(
            id=uuid4().hex,
            source=raw.source,
            external_id=raw.external_id,
            url=raw.url,
            title=raw.title,
            published_at=raw.published_at,
            first_seen_at=first_seen_at,
            language=raw.language,
            doc_type=raw.doc_type,
            raw_content=raw.content,
            content_hash=content_hash(effective_content),
            snapshot_hash=snapshot_hash(raw.title, raw.content, raw.url),
            metadata=raw.metadata,
        )
