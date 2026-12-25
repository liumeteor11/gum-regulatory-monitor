"""Digest view builder, Markdown export and card detail lookup."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from app.application.ports import AnnouncementRepository
from app.domain.models import (
    AttachmentRecord,
    CardView,
    Impact,
    ReviewEvent,
    ReviewStatus,
)
from app.domain.timeutil import ensure_utc, format_date, format_datetime_hkt, utc_now

ALLOWED_TAGS = ("MPF", "ORSO", "Insurance & Benefits", "MPFA", "IA", "SFC", "AMCM")
IMPACT_GROUPS: tuple[tuple[Impact, str], ...] = (
    (Impact.HIGH, "High"),
    (Impact.MEDIUM, "Medium"),
    (Impact.LOW, "Low"),
    (Impact.UNRATED, "Needs review"),
)
_IMPACT_BY_VALUE = {impact.value: impact for impact, _ in IMPACT_GROUPS}


@dataclass
class DigestCounts:
    high: int = 0
    medium: int = 0
    low: int = 0
    unrated: int = 0
    pending: int = 0
    ignored: int = 0

    @property
    def total_relevant(self) -> int:
        return self.high + self.medium + self.low + self.unrated


@dataclass
class DigestGroup:
    impact: Impact
    title: str
    cards: list[CardView] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.cards)


@dataclass
class DigestView:
    days: int
    window_start: datetime
    window_end: datetime
    groups: list[DigestGroup]
    counts: DigestCounts
    total_announcements: int
    ignored_in_window: int
    selected_impact: str | None
    selected_tag: str | None
    query: str

    @property
    def visible_count(self) -> int:
        return sum(group.count for group in self.groups)

    @property
    def filters_active(self) -> bool:
        return bool(self.selected_impact or self.selected_tag or self.query)

    @property
    def relevant_in_window(self) -> int:
        return self.counts.total_relevant


@dataclass
class CardDetailView:
    card: CardView
    reviews: list[ReviewEvent]
    attachments: list[AttachmentRecord] = field(default_factory=list)


def _card_when(card: CardView) -> datetime:
    return ensure_utc(card.announcement.published_at or card.announcement.first_seen_at)


def _matches_query(card: CardView, query: str) -> bool:
    analysis = card.analysis
    if analysis is None:
        return False
    fields = [
        card.announcement.title,
        analysis.title_en,
        analysis.tldr,
        analysis.why_it_matters,
        analysis.recommended_action,
        analysis.impact_reason,
        " ".join(analysis.tags),
    ]
    return query in " ".join(fields).casefold()


class DigestService:
    def __init__(
        self,
        repository: AnnouncementRepository,
        *,
        now_fn: Callable[[], datetime] = utc_now,
    ) -> None:
        self.repository = repository
        self.now_fn = now_fn

    def build_view(
        self,
        *,
        days: int = 30,
        impact: str | None = None,
        tag: str | None = None,
        query: str = "",
    ) -> DigestView:
        now = ensure_utc(self.now_fn())
        days = max(1, min(days, 365))
        window_start = now - timedelta(days=days)
        cards = self.repository.list_cards()

        relevant_cards: list[CardView] = []
        ignored_in_window = 0
        for card in cards:
            analysis = card.analysis
            if analysis is None:
                continue
            when = _card_when(card)
            if not (window_start <= when <= now):
                continue
            if not analysis.relevant or analysis.impact == Impact.IGNORE:
                ignored_in_window += 1
                continue
            if card.review_status == ReviewStatus.REJECTED:
                continue
            relevant_cards.append(card)

        relevant_cards.sort(key=_card_when, reverse=True)
        counts = DigestCounts(ignored=ignored_in_window)
        for card in relevant_cards:
            analysis = card.analysis
            assert analysis is not None
            if analysis.impact == Impact.HIGH:
                counts.high += 1
            elif analysis.impact == Impact.MEDIUM:
                counts.medium += 1
            elif analysis.impact == Impact.LOW:
                counts.low += 1
            else:
                counts.unrated += 1
            if card.review_status == ReviewStatus.PENDING:
                counts.pending += 1

        selected_impact = (impact or "").strip() or None
        if selected_impact not in _IMPACT_BY_VALUE:
            selected_impact = None
        selected_tag = (tag or "").strip() or None
        if selected_tag not in ALLOWED_TAGS:
            selected_tag = None
        clean_query = query.strip()

        filtered = relevant_cards
        if selected_impact is not None:
            wanted = _IMPACT_BY_VALUE[selected_impact]
            filtered = [
                card
                for card in filtered
                if card.analysis is not None and card.analysis.impact == wanted
            ]
        if selected_tag is not None:
            filtered = [
                card
                for card in filtered
                if card.analysis is not None and selected_tag in card.analysis.tags
            ]
        if clean_query:
            query_cf = clean_query.casefold()
            filtered = [card for card in filtered if _matches_query(card, query_cf)]

        groups: list[DigestGroup] = []
        for wanted_impact, title in IMPACT_GROUPS:
            group_cards = [
                card
                for card in filtered
                if card.analysis is not None and card.analysis.impact == wanted_impact
            ]
            if group_cards:
                groups.append(DigestGroup(impact=wanted_impact, title=title, cards=group_cards))

        return DigestView(
            days=days,
            window_start=window_start,
            window_end=now,
            groups=groups,
            counts=counts,
            total_announcements=len(cards),
            ignored_in_window=ignored_in_window,
            selected_impact=selected_impact,
            selected_tag=selected_tag,
            query=clean_query,
        )

    def get_detail(self, announcement_id: str) -> CardDetailView | None:
        card = self.repository.get_card(announcement_id)
        if card is None:
            return None
        return CardDetailView(
            card=card,
            reviews=self.repository.list_reviews(announcement_id),
            attachments=self.repository.list_attachments(announcement_id),
        )


def render_markdown(view: DigestView) -> str:
    """Render an email/Teams-ready digest; matches the on-screen digest groups."""
    window = f"{format_date(view.window_start)} – {format_date(view.window_end)}"
    lines: list[str] = [
        f"**Subject:** GUM Regulatory Update Digest — {window}",
        "",
        f"**Window:** {window}  ",
        f"**Generated:** {format_datetime_hkt(view.window_end)}  ",
        (
            f"**Counts:** {view.counts.high} High · {view.counts.medium} Medium · "
            f"{view.counts.low} Low · {view.counts.unrated} Needs review · "
            f"{view.counts.pending} pending review"
        ),
        "",
        (
            "AI-drafted summaries. Pending items are not verified; human review is "
            "required before action."
        ),
        "",
    ]
    if not view.groups:
        lines.append("_No relevant updates match this digest window or filter._")
        lines.append("")
    for group in view.groups:
        lines.append(f"## {group.title.upper()} ({group.count})")
        lines.append("")
        for card in group.cards:
            analysis = card.analysis
            if analysis is None:
                continue
            announcement = card.announcement
            status = card.review_status.value.capitalize()
            lines.extend(
                [
                    f"### {analysis.title_en}",
                    "",
                    (
                        f"- **Source:** {announcement.source.value} · "
                        f"{format_date(announcement.published_at)} · {status}"
                    ),
                    f"- **Tags:** {', '.join(analysis.tags) or '—'}",
                    f"- **Impact:** {analysis.impact_reason}",
                    f"- **TL;DR:** {analysis.tldr}",
                    f"- **Why it matters:** {analysis.why_it_matters}",
                    f"- **Recommended action:** {analysis.recommended_action}",
                    f"- **Source link:** {announcement.url}",
                    "",
                ]
            )
    return "\n".join(lines).rstrip() + "\n"
