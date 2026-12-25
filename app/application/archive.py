"""Searchable archive over every collected announcement, including ignored/rejected."""

from __future__ import annotations

from dataclasses import dataclass

from app.application.ports import AnnouncementRepository
from app.domain.models import CardView, Impact

SOURCE_VALUES = ("IA", "MPFA", "SFC", "AMCM")
TAG_VALUES = ("MPF", "ORSO", "Insurance & Benefits", "MPFA", "IA", "SFC", "AMCM")
IMPACT_VALUES = ("High", "Medium", "Low", "Unrated", "Ignore")
STATUS_VALUES = ("pending", "approved", "rejected", "ignored")


@dataclass(frozen=True)
class ArchiveFilters:
    q: str = ""
    source: str | None = None
    tag: str | None = None
    impact: str | None = None
    status: str | None = None
    hide_ignored: bool = False

    @property
    def active(self) -> bool:
        return bool(
            self.q or self.source or self.tag or self.impact or self.status or self.hide_ignored
        )


@dataclass
class ArchiveView:
    rows: list[CardView]
    total: int
    page: int
    per_page: int
    total_pages: int
    filters: ArchiveFilters
    total_announcements: int

    @property
    def has_any(self) -> bool:
        return self.total_announcements > 0

    @property
    def has_rows(self) -> bool:
        return bool(self.rows)


def is_ignored_card(card: CardView) -> bool:
    analysis = card.analysis
    return bool(analysis and (not analysis.relevant or analysis.impact == Impact.IGNORE))


def _matches(card: CardView, query: str) -> bool:
    analysis = card.analysis
    fields = [
        card.announcement.title,
        analysis.title_en if analysis else "",
        analysis.tldr if analysis else "",
        analysis.why_it_matters if analysis else "",
        " ".join(analysis.tags) if analysis else "",
    ]
    return query in " ".join(fields).casefold()


class ArchiveService:
    def __init__(self, repository: AnnouncementRepository) -> None:
        self.repository = repository

    def build_view(
        self,
        *,
        q: str = "",
        source: str | None = None,
        tag: str | None = None,
        impact: str | None = None,
        status: str | None = None,
        hide_ignored: bool = False,
        page: int = 1,
        per_page: int = 50,
    ) -> ArchiveView:
        cards = self.repository.list_cards()
        clean_q = q.strip()
        clean_source = source if source in SOURCE_VALUES else None
        clean_tag = tag if tag in TAG_VALUES else None
        clean_impact = impact if impact in IMPACT_VALUES else None
        clean_status = status if status in STATUS_VALUES else None
        filters = ArchiveFilters(
            q=clean_q,
            source=clean_source,
            tag=clean_tag,
            impact=clean_impact,
            status=clean_status,
            hide_ignored=hide_ignored,
        )

        query_cf = clean_q.casefold()
        matched: list[CardView] = []
        for card in cards:
            analysis = card.analysis
            ignored = is_ignored_card(card)
            if hide_ignored and ignored:
                continue
            if clean_source and card.announcement.source.value != clean_source:
                continue
            if clean_tag and (analysis is None or clean_tag not in analysis.tags):
                continue
            if clean_impact and (analysis is None or analysis.impact.value != clean_impact):
                continue
            if clean_status:
                if clean_status == "ignored":
                    if not ignored:
                        continue
                elif ignored or card.review_status.value != clean_status:
                    continue
            if clean_q and not _matches(card, query_cf):
                continue
            matched.append(card)

        total = len(matched)
        total_pages = max(1, (total + per_page - 1) // per_page)
        safe_page = max(1, min(page, total_pages))
        start = (safe_page - 1) * per_page
        rows = matched[start : start + per_page]
        return ArchiveView(
            rows=rows,
            total=total,
            page=safe_page,
            per_page=per_page,
            total_pages=total_pages,
            filters=filters,
            total_announcements=len(cards),
        )
