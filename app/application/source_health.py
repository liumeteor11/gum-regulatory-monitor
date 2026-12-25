"""Source health view: latest run, stored counts and latest publication per regulator."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.application.ports import AnnouncementRepository
from app.domain.models import Source, SourceRun, SourceRunStatus
from app.domain.timeutil import format_datetime_hkt


@dataclass(frozen=True)
class SourceInfo:
    source: Source
    name: str
    full_name: str
    kind: str
    watch_url: str


SOURCE_CATALOG: tuple[SourceInfo, ...] = (
    SourceInfo(
        source=Source.IA,
        name="IA",
        full_name="Insurance Authority (HKIA)",
        kind="Official RSS · headline-only (+ discovery CLI)",
        watch_url="https://www.ia.org.hk/en/rss/rss_news_en.xml",
    ),
    SourceInfo(
        source=Source.MPFA,
        name="MPFA",
        full_name="Mandatory Provident Fund Schemes Authority",
        kind="Official APIs · circulars/press/guidelines + PDF",
        watch_url="https://www.mpfa.org.hk/en/supervision/mpf-intermediaries/circulars",
    ),
    SourceInfo(
        source=Source.SFC,
        name="SFC",
        full_name="Securities and Futures Commission",
        kind="e-Distribution JSON API + detail",
        watch_url="https://www.sfc.hk/en/News-and-announcements/News/All-news",
    ),
    SourceInfo(
        source=Source.AMCM,
        name="AMCM",
        full_name="Monetary Authority of Macao",
        kind="News JSON API (Chinese content)",
        watch_url="https://www.amcm.gov.mo/en/news",
    ),
)


@dataclass
class SourceHealthItem:
    info: SourceInfo
    latest_run: SourceRun | None
    latest_published_at: datetime | None
    card_count: int

    @property
    def source(self) -> Source:
        return self.info.source

    @property
    def status(self) -> str:
        if self.latest_run is None:
            return "never"
        if self.latest_run.status == SourceRunStatus.OK and self.latest_run.fetched_count > 0:
            return "ok"
        return "error"

    @property
    def status_label(self) -> str:
        return {"ok": "Healthy", "error": "Error", "never": "Never run"}[self.status]


@dataclass
class SourcesView:
    items: list[SourceHealthItem]
    recent_runs: list[SourceRun]
    last_run: SourceRun | None
    healthy_count: int
    total_sources: int

    @property
    def summary_text(self) -> str:
        if self.last_run is None:
            return "No collection has run yet."
        return (
            f"Last collection: {format_datetime_hkt(self.last_run.started_at)} · "
            f"{self.healthy_count} of {self.total_sources} sources healthy"
        )


class SourceHealthService:
    def __init__(self, repository: AnnouncementRepository) -> None:
        self.repository = repository

    def build_view(self) -> SourcesView:
        cards = self.repository.list_cards()
        by_source: dict[Source, list] = {info.source: [] for info in SOURCE_CATALOG}
        for card in cards:
            by_source.setdefault(card.announcement.source, []).append(card)

        items: list[SourceHealthItem] = []
        for info in SOURCE_CATALOG:
            source_cards = by_source.get(info.source, [])
            latest_published = max(
                (
                    card.announcement.published_at or card.announcement.first_seen_at
                    for card in source_cards
                ),
                default=None,
            )
            items.append(
                SourceHealthItem(
                    info=info,
                    latest_run=self.repository.latest_source_run(info.source),
                    latest_published_at=latest_published,
                    card_count=len(source_cards),
                )
            )
        recent_runs = self.repository.list_source_runs(limit=20)
        return SourcesView(
            items=items,
            recent_runs=recent_runs,
            last_run=recent_runs[0] if recent_runs else None,
            healthy_count=sum(1 for item in items if item.status == "ok"),
            total_sources=len(items),
        )
