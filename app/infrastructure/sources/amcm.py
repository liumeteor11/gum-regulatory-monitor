"""AMCM adapter: public news JSON API (Chinese content, Macau geography)."""

from __future__ import annotations

from datetime import datetime

from app.domain.models import DocType, RawAnnouncement, Source
from app.domain.text import collapse_whitespace
from app.infrastructure.http import HttpClient, SourceError
from app.infrastructure.sources.base import (
    filter_and_limit,
    parse_local_datetime,
    strip_html,
    truncate_text,
)


def _doc_type_for_category(slug: str) -> DocType:
    if slug.startswith("gap"):
        return DocType.PRESS_RELEASE
    if slug.startswith("notice") or slug.startswith("violation-notice"):
        return DocType.NOTICE
    return DocType.OTHER


class AMCMAdapter:
    source = Source.AMCM
    watch_url = "https://www.amcm.gov.mo/en/news"
    endpoint = "https://www.amcm.gov.mo/api/v1.0/news/home_news?lang=en"
    allowed_hosts = ("www.amcm.gov.mo",)

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    def fetch(self, limit: int, days: int, now: datetime | None = None) -> list[RawAnnouncement]:
        data = self.http.get_json(self.endpoint)
        code = data.get("code")
        if code not in (0, "0", None):
            raise SourceError(f"AMCM API returned code {code!r}")
        payload = data.get("data")
        categories = payload.get("items") if isinstance(payload, dict) else None
        if not isinstance(categories, list):
            raise SourceError("AMCM API response has no data.items list")

        candidates: list[RawAnnouncement] = []
        for category in categories:
            if not isinstance(category, dict):
                continue
            category_slug = str(category.get("slug") or "").strip()
            category_title = str(category.get("title") or "").strip()
            rows = category.get("data")
            if not isinstance(rows, list):
                continue
            for row in rows:
                if not isinstance(row, dict):
                    continue
                item_id = row.get("id") if row.get("id") is not None else row.get("slug")
                title = collapse_whitespace(str(row.get("title") or ""))
                if item_id is None or not title:
                    continue
                content_html = row.get("content")
                content = truncate_text(
                    strip_html(content_html if isinstance(content_html, str) else "")
                )
                candidates.append(
                    RawAnnouncement(
                        source=self.source,
                        external_id=str(item_id),
                        url=self.watch_url,
                        title=title,
                        published_at=parse_local_datetime(
                            str(row.get("date")) if row.get("date") else None
                        ),
                        language="zh-MO",
                        doc_type=_doc_type_for_category(category_slug),
                        content=content,
                        metadata={
                            "category_slug": category_slug,
                            "category_title": category_title,
                            "item_slug": row.get("slug"),
                            "geography": "Macau",
                        },
                    )
                )
        return filter_and_limit(candidates, limit=limit, days=days, now=now)
