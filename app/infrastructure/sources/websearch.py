"""Web-search discovery fallback via public Google News RSS.

This layer is intentionally discovery-only: it surfaces candidate titles/dates/links
for an operator when an official site blocks plain HTTP (e.g. IA) or when a new
section may be missing from an adapter. It never treats search results as full
regulatory text and never bypasses a site's access controls.
"""

from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import quote

from app.infrastructure.http import HttpClient, SourceError
from app.infrastructure.sources.base import MAX_SOURCE_TEXT, truncate_text

_SEARCH_BASE = "https://news.google.com/rss/search"


@dataclass(frozen=True)
class DiscoveryCandidate:
    source: str
    query: str
    title: str
    published_at: datetime
    search_url: str
    external_id: str

    def as_dict(self) -> dict[str, str]:
        payload = asdict(self)
        payload["published_at"] = self.published_at.isoformat()
        return payload


@dataclass(frozen=True)
class DiscoveryQuery:
    source: str
    query: str


DISCOVERY_QUERIES: dict[str, tuple[str, ...]] = {
    "IA": (
        "site:ia.org.hk circular",
        "site:ia.org.hk guideline",
        "site:ia.org.hk consultation",
        'site:ia.org.hk "Conduct in Focus"',
        "site:ia.org.hk cybersecurity",
    ),
    "MPFA": ('site:mpfa.org.hk (circular OR guideline OR consultation OR "press releases")',),
    "SFC": ('site:sfc.hk (circular OR consultation OR "policy statement" OR MPF OR pension)',),
    "AMCM": ("site:amcm.gov.mo (insurance OR pension OR 保險 OR 退休)",),
}


class GoogleNewsRSSDiscovery:
    """Fetch recent Google News RSS search results as discovery candidates."""

    allowed_hosts = ("news.google.com",)

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    @staticmethod
    def search_url(query: str) -> str:
        return f"{_SEARCH_BASE}?q={quote(query)}&hl=en-HK&gl=HK&ceid=HK:en"

    def search(
        self,
        *,
        source: str,
        query: str,
        days: int,
        limit: int = 30,
        now: datetime | None = None,
    ) -> list[DiscoveryCandidate]:
        if limit <= 0:
            return []
        reference = now or datetime.now(UTC)
        cutoff = reference - timedelta(days=days) if days > 0 else None
        url = self.search_url(query)
        xml_text = truncate_text(self.http.get_text(url), limit=MAX_SOURCE_TEXT)
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as exc:
            raise SourceError(f"Google News RSS could not be parsed: {exc}") from exc
        channel = root.find("channel")
        if channel is None:
            channel = root
        candidates: list[DiscoveryCandidate] = []
        seen: set[str] = set()
        for item in channel.findall("item"):
            title = " ".join((item.findtext("title") or "").split())
            link = (item.findtext("link") or "").strip()
            raw_date = (item.findtext("pubDate") or "").strip()
            if not title or not link:
                continue
            try:
                published = parsedate_to_datetime(raw_date)
            except (TypeError, ValueError):
                continue
            if published.tzinfo is None:
                published = published.replace(tzinfo=UTC)
            published = published.astimezone(UTC)
            if cutoff is not None and published < cutoff:
                continue
            external_id = (
                "search:" + hashlib.sha1(f"{source}:{title.casefold()}".encode()).hexdigest()
            )
            if external_id in seen:
                continue
            seen.add(external_id)
            candidates.append(
                DiscoveryCandidate(
                    source=source,
                    query=query,
                    title=title,
                    published_at=published,
                    search_url=link,
                    external_id=external_id,
                )
            )
        candidates.sort(key=lambda item: item.published_at, reverse=True)
        return candidates[:limit]


def render_discovery_markdown(candidates: list[DiscoveryCandidate], *, title: str) -> str:
    lines = [
        f"# {title}",
        "",
        "> Discovery-only fallback (Google News RSS): verify each link on the official "
        "regulator site before relying on it. Search results are not full regulatory text.",
        "",
    ]
    if not candidates:
        lines.append("No recent candidates found.")
        return "\n".join(lines) + "\n"
    lines += ["| Date | Source | Title | Link |", "|---|---|---|---|"]
    for item in candidates:
        lines.append(
            f"| {item.published_at.date().isoformat()} | {item.source} | "
            f"{item.title.replace('|', '\\|')} | {item.search_url} |"
        )
    return "\n".join(lines) + "\n"
