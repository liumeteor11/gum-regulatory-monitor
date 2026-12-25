"""Shared helpers for regulator source adapters."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from bs4 import BeautifulSoup

from app.domain.models import RawAnnouncement
from app.domain.text import collapse_whitespace
from app.domain.timeutil import HKT, ensure_utc

MAX_SOURCE_TEXT = 200_000


def strip_html(html: str) -> str:
    """Convert untrusted HTML to plain text; scripts/styles are dropped, never executed."""
    if not html or not html.strip():
        return ""
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "template", "svg"]):
        tag.decompose()
    return collapse_whitespace(soup.get_text(" ", strip=True))


def truncate_text(text: str, limit: int = MAX_SOURCE_TEXT) -> str:
    clean = collapse_whitespace(text)
    if len(clean) <= limit:
        return clean
    return clean[:limit].rstrip()


def parse_local_datetime(value: str | None) -> datetime | None:
    """Parse a source-local timestamp (Hong Kong/Macau, UTC+8) into UTC.

    Accepts ISO-like values with or without a timezone; naive values are local time.
    Date-only values are treated as local start of day. Returns None if unparseable.
    """
    if not value:
        return None
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=HKT)
    return ensure_utc(parsed)


def parse_mpfa_date(value: str) -> datetime | None:
    """Parse DD/MM/YYYY at Hong Kong start of day into UTC."""
    try:
        parsed = datetime.strptime(value.strip(), "%d/%m/%Y").replace(tzinfo=HKT)
    except ValueError:
        return None
    return ensure_utc(parsed)


def filter_and_limit(
    items: list[RawAnnouncement],
    *,
    limit: int,
    days: int,
    now: datetime | None = None,
) -> list[RawAnnouncement]:
    """Deduplicate by external id, drop items older than the window, sort newest first, cap."""
    if limit <= 0:
        return []
    unique: list[RawAnnouncement] = []
    seen: set[str] = set()
    for item in items:
        key = f"{item.source.value}:{item.external_id}"
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)

    cutoff: datetime | None = None
    if days > 0:
        reference = ensure_utc(now) if now is not None else datetime.now(UTC)
        cutoff = reference - timedelta(days=days)

    filtered = [
        item
        for item in unique
        if cutoff is None or item.published_at is None or ensure_utc(item.published_at) >= cutoff
    ]

    epoch = datetime.min.replace(tzinfo=UTC)

    def sort_key(item: RawAnnouncement) -> tuple[int, datetime]:
        if item.published_at is None:
            return (0, epoch)
        return (1, ensure_utc(item.published_at))

    filtered.sort(key=sort_key, reverse=True)
    return filtered[:limit]
