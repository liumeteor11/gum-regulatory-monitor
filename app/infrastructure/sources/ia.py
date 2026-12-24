"""Insurance Authority (HKIA) adapter: official RSS, headline-only.

The IA website sits behind Cloudflare for plain HTTP clients (HTTP 403), so the
prototype deliberately uses only the public RSS feed and never attempts a bypass.
"""

from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET
from datetime import datetime

from app.domain.models import DocType, RawAnnouncement, Source
from app.infrastructure.http import HttpClient, SourceError
from app.infrastructure.sources.base import filter_and_limit, parse_local_datetime


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _child_text(element: ET.Element, name: str) -> str:
    child = element.find(name)
    if child is None:
        for candidate in element:
            if _local_name(candidate.tag) == name:
                child = candidate
                break
    return (child.text or "").strip() if child is not None else ""


class IAAdapter:
    source = Source.IA
    watch_url = "https://www.ia.org.hk/en/rss/rss_news_en.xml"
    allowed_hosts = ("www.ia.org.hk",)

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    def fetch(self, limit: int, days: int, now: datetime | None = None) -> list[RawAnnouncement]:
        xml_text = self.http.get_text(self.watch_url)
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as exc:
            raise SourceError(f"IA RSS could not be parsed: {exc}") from exc

        channel = root.find("channel")
        if channel is None:
            channel = root
        parsed: list[RawAnnouncement] = []
        for element in channel.findall("item"):
            title = _child_text(element, "title")
            link = _child_text(element, "link")
            if not title or not link:
                continue
            guid = _child_text(element, "guid")
            external_id = guid or hashlib.sha1(link.encode("utf-8")).hexdigest()
            parsed.append(
                RawAnnouncement(
                    source=self.source,
                    external_id=external_id,
                    url=link,
                    title=title,
                    published_at=parse_local_datetime(_child_text(element, "pubDate")),
                    language="en",
                    doc_type=DocType.NEWS,
                    content="",
                    metadata={"headline_only": True, "feed_url": self.watch_url},
                )
            )
        return filter_and_limit(parsed, limit=limit, days=days, now=now)
