"""SFC adapter: e-Distribution JSON search API plus best-effort detail content."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any
from urllib.parse import quote

from app.domain.models import DocType, RawAnnouncement, Source
from app.domain.text import collapse_whitespace
from app.infrastructure.http import HttpClient, SourceError
from app.infrastructure.sources.base import (
    filter_and_limit,
    parse_local_datetime,
    strip_html,
    truncate_text,
)

logger = logging.getLogger(__name__)

_APP_BASE = "https://apps.sfc.hk/edistributionWeb"
_SEARCH_KINDS: tuple[tuple[str, DocType, str, str], ...] = (
    # kind, doc_type, ref field, date field
    ("news", DocType.NEWS, "newsRefNo", "issueDate"),
    ("circular", DocType.CIRCULAR, "refNo", "releasedDate"),
)


class SFCAdapter:
    source = Source.SFC
    watch_url = "https://www.sfc.hk/en/News-and-announcements/News/All-news"
    allowed_hosts = ("apps.sfc.hk",)

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    @staticmethod
    def _search_url(kind: str) -> str:
        return f"{_APP_BASE}/api/{kind}/search"

    @staticmethod
    def _content_url(kind: str, ref_no: str) -> str:
        return f"{_APP_BASE}/api/{kind}/content?refNo={quote(ref_no)}&lang=EN"

    @staticmethod
    def _doc_url(kind: str, ref_no: str) -> str:
        return f"{_APP_BASE}/gateway/EN/{kind}/doc?refNo={quote(ref_no)}"

    def _search(self, kind: str, limit: int) -> list[dict[str, Any]]:
        # The SFC API treats pageNo as zero-based; pageNo=1 skips the newest page.
        # For larger backtests page through in chunks of up to 50 rows.
        page_size = min(max(limit, 10), 50)
        max_rows = max(limit, page_size)
        rows: list[dict[str, Any]] = []
        page_no = 0
        while len(rows) < max_rows and page_no < 10:
            payload = {
                "pageNo": page_no,
                "pageSize": page_size,
                "lang": "EN",
                "sort": {"field": "issueDate", "order": "desc"},
            }
            data = self.http.post_json(self._search_url(kind), payload)
            items = data.get("items")
            if not isinstance(items, list):
                raise SourceError(f"SFC {kind} search response has no items list")
            page_items = [item for item in items if isinstance(item, dict)]
            if not page_items:
                break
            rows.extend(page_items)
            if len(page_items) < page_size:
                break
            page_no += 1
        return rows[:max_rows]

    def fetch(self, limit: int, days: int, now: datetime | None = None) -> list[RawAnnouncement]:
        errors: list[str] = []
        candidates: list[RawAnnouncement] = []
        for kind, doc_type, ref_field, date_field in _SEARCH_KINDS:
            try:
                rows = self._search(kind, limit)
            except SourceError as exc:
                errors.append(f"{kind}: {exc}")
                continue
            for row in rows:
                ref_no = str(row.get(ref_field) or "").strip()
                title = collapse_whitespace(str(row.get("title") or ""))
                if not ref_no or not title:
                    continue
                published_raw = str(row.get(date_field) or "").strip() or None
                candidates.append(
                    RawAnnouncement(
                        source=self.source,
                        external_id=ref_no,
                        url=self._doc_url(kind, ref_no),
                        title=title,
                        published_at=parse_local_datetime(published_raw),
                        language="en",
                        doc_type=doc_type,
                        content="",
                        metadata={
                            "kind": kind,
                            "newsType": row.get("newsType") or row.get("postDocType"),
                            "detail_fetched": False,
                            "detail_failed": False,
                        },
                    )
                )
        if errors and not candidates:
            raise SourceError("SFC search failed: " + "; ".join(errors))
        if errors:
            logger.warning("SFC partial search failure: %s", "; ".join(errors))

        selected = filter_and_limit(candidates, limit=limit, days=days, now=now)
        results: list[RawAnnouncement] = []
        for announcement in selected:
            kind = str(announcement.metadata.get("kind", "news"))
            metadata = dict(announcement.metadata)
            content = ""
            try:
                detail = self.http.get_json(self._content_url(kind, announcement.external_id))
                metadata["detail_fetched"] = True
                html = detail.get("html") or detail.get("emailBody") or ""
                if isinstance(html, str):
                    content = truncate_text(strip_html(html))
                else:
                    content = ""
            except SourceError as exc:
                metadata["detail_failed"] = True
                metadata["detail_error"] = str(exc)[:200]
            results.append(
                announcement.model_copy(update={"content": content, "metadata": metadata})
            )
        return results
