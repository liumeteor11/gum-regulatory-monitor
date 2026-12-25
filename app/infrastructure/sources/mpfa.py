"""MPFA adapter: official listing APIs/pages, circular PDFs, press releases and guidelines.

The original single watch page (MPF intermediaries circulars) is kept as one stream;
MPF/ORSO circular listings, press releases, enforcement news and latest guideline
changes are added from MPFA's public JSON listing API and server-rendered pages.
"""

from __future__ import annotations

import io
import logging
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup
from pypdf import PdfReader

from app.domain.models import DocType, RawAnnouncement, RawAttachment, Source
from app.domain.text import collapse_whitespace
from app.infrastructure.http import HttpClient, SourceError
from app.infrastructure.sources.base import (
    MAX_SOURCE_TEXT,
    filter_and_limit,
    parse_mpfa_date,
    strip_html,
    truncate_text,
)

logger = logging.getLogger(__name__)

MPFA_HOST = "www.mpfa.org.hk"
MPFA_BASE = "https://www.mpfa.org.hk"
_DATE_PREFIX_RE = re.compile(r"^(\d{2}/\d{2}/\d{4})\s*:\s*")
_LONG_DATE_RE = re.compile(
    r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|"
    r"October|November|December)\s+(\d{4})\b"
)
_ENFORCEMENT_DATE_RE = re.compile(r"(\d{1,2})-([A-Za-z]{3})-(\d{4})\s*:")
_MONTHS = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12,
    "Jan": 1,
    "Feb": 2,
    "Mar": 3,
    "Apr": 4,
    "Jun": 6,
    "Jul": 7,
    "Aug": 8,
    "Sep": 9,
    "Oct": 10,
    "Nov": 11,
    "Dec": 12,
}

_API_ARTICLE = f"{MPFA_BASE}/api/feature/article/data"
_API_PRESS = f"{MPFA_BASE}/api/feature/pressrelease/data"
_DS_MPF_CIRCULARS = "{652C7091-95F9-4CB5-9932-00FC2134646C}"
_DS_ORSO_CIRCULARS = "{647F3DCD-6DC0-4FF2-8456-9B4F59EBCA2B}"
_DS_PRESS_RELEASES = "{FDB292CA-7C79-43B7-A40B-D546423BBF74}"
_GUIDELINES_URL = f"{MPFA_BASE}/en/info-centre/laws-and-regulations/guidelines"
_ENFORCEMENT_URL = f"{MPFA_BASE}/en/enforcement/mpf-intermediary/enforcement-news"
_API_PAGE_SIZE = 50
_API_MAX_PAGES = 3


def extract_pdf_text(data: bytes, max_chars: int = MAX_SOURCE_TEXT) -> str:
    """Extract text from all pages (up to a high safety cap); '' on any read failure."""
    try:
        reader = PdfReader(io.BytesIO(data))
        pieces: list[str] = []
        collected = 0
        for page in reader.pages:
            text = page.extract_text() or ""
            pieces.append(text)
            collected += len(text)
            if collected >= max_chars:
                break
        return truncate_text(collapse_whitespace(" ".join(pieces)), limit=max_chars)
    except Exception:
        return ""


def _long_date(value: str) -> datetime | None:
    match = _LONG_DATE_RE.search(value)
    if match is None:
        return None
    day, month_name, year = match.groups()
    month = _MONTHS.get(month_name)
    if month is None:
        return None
    try:
        return parse_mpfa_date(f"{int(day):02d}/{month:02d}/{year}")
    except Exception:
        return None


def _effective_date(value: str) -> datetime | None:
    match = re.search(
        r"effective on\s+(\d{1,2})\s+"
        r"(January|February|March|April|May|June|July|August|September|October|November|December)"
        r"\s+(\d{4})",
        value,
        re.IGNORECASE,
    )
    if match is None:
        return _long_date(value)
    day, month_name, year = match.groups()
    month = _MONTHS.get(month_name.title())
    if month is None:
        return None
    try:
        return parse_mpfa_date(f"{int(day):02d}/{month:02d}/{year}")
    except Exception:
        return None


def _enforcement_date(day: str, month_name: str, year: str) -> datetime | None:
    month = _MONTHS.get(month_name) or _MONTHS.get(month_name[:3].title())
    if month is None:
        return None
    try:
        return parse_mpfa_date(f"{int(day):02d}/{month:02d}/{year}")
    except Exception:
        return None


def _article_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    section = soup.select_one("section.text-editor") or soup.find("main")
    if section is None:
        return ""
    return truncate_text(collapse_whitespace(section.get_text(" ", strip=True)))


class MPFAAdapter:
    source = Source.MPFA
    watch_url = "https://www.mpfa.org.hk/en/supervision/mpf-intermediaries/circulars"
    allowed_hosts = (MPFA_HOST,)

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    # ----- candidate streams -----

    def _api_candidates(
        self,
        *,
        api_url: str,
        data_source_id: str,
        kind: str,
        doc_type: DocType,
        days: int,
        now: datetime | None,
    ) -> list[RawAnnouncement]:
        cutoff: datetime | None = None
        if days > 0:
            reference = now or datetime.now(UTC)
            cutoff = reference - timedelta(days=days)
        candidates: list[RawAnnouncement] = []
        for page in range(_API_MAX_PAGES):
            payload: dict[str, Any] = {
                "year": "null",
                "currentPage": page,
                "pageSize": _API_PAGE_SIZE,
                "currentLanguage": "en",
                "dataSourceId": data_source_id,
            }
            data = self.http.post_json(api_url, payload)
            rows = data.get("news")
            if not isinstance(rows, list):
                raise SourceError(f"MPFA {kind} API response has no news list")
            if not rows:
                break
            reached_old = False
            for row in rows:
                if not isinstance(row, dict):
                    continue
                url_path = str(row.get("url") or "").strip()
                title = collapse_whitespace(strip_html(str(row.get("title") or "")))
                if not url_path or not title:
                    continue
                published = parse_mpfa_date(str(row.get("date") or ""))
                if cutoff is not None and published is not None and published < cutoff:
                    reached_old = True
                absolute = urljoin(MPFA_BASE, url_path)
                external_id = urlsplit(absolute).path
                candidates.append(
                    RawAnnouncement(
                        source=self.source,
                        external_id=external_id,
                        url=absolute,
                        title=title,
                        published_at=published,
                        language="en",
                        doc_type=doc_type,
                        content="",
                        metadata={
                            "stream": kind,
                            "kind": (
                                "pdf_circular" if doc_type == DocType.CIRCULAR else "press_detail"
                            ),
                            "source_page": api_url,
                        },
                    )
                )
            if reached_old or len(rows) < _API_PAGE_SIZE:
                break
        return candidates

    def _legacy_candidates(self, html: str) -> list[RawAnnouncement]:
        soup = BeautifulSoup(html, "lxml")
        candidates: list[RawAnnouncement] = []
        for anchor in soup.find_all("a", href=True):
            href = str(anchor["href"]).strip()
            if not href.lower().split("?", 1)[0].endswith(".pdf"):
                continue
            title = collapse_whitespace(anchor.get_text(" ", strip=True))
            if not title:
                continue
            paragraph = anchor.find_parent("p")
            context = collapse_whitespace(paragraph.get_text(" ", strip=True)) if paragraph else ""
            match = _DATE_PREFIX_RE.match(context)
            if match is None:
                continue
            url = urljoin(self.watch_url, href)
            parts = urlsplit(url)
            if (parts.hostname or "").lower() != MPFA_HOST:
                continue
            canonical_url = url.split("#", 1)[0]
            candidates.append(
                RawAnnouncement(
                    source=self.source,
                    external_id=parts.path,
                    url=canonical_url,
                    title=title,
                    published_at=parse_mpfa_date(match.group(1)),
                    language="en",
                    doc_type=DocType.CIRCULAR,
                    content="",
                    metadata={
                        "pdf_url": canonical_url,
                        "stream": "mpf_intermediary_circulars",
                        "kind": "pdf_circular",
                    },
                )
            )
        return candidates

    def _enforcement_candidates(self, html: str) -> list[RawAnnouncement]:
        soup = BeautifulSoup(html, "lxml")
        section = soup.select_one("section.text-editor") or soup.find("main")
        if section is None:
            return []
        candidates: list[RawAnnouncement] = []
        for paragraph in section.find_all("p"):
            text = collapse_whitespace(paragraph.get_text(" ", strip=True))
            match = _ENFORCEMENT_DATE_RE.search(text)
            anchor = paragraph.find("a", href=True)
            if match is None or anchor is None:
                continue
            day, month_name, year = match.groups()
            title = collapse_whitespace(anchor.get_text(" ", strip=True))
            if not title:
                continue
            url = urljoin(MPFA_BASE, str(anchor["href"]))
            parts = urlsplit(url)
            if (parts.hostname or "").lower() != MPFA_HOST:
                continue
            canonical_url = url.split("#", 1)[0]
            candidates.append(
                RawAnnouncement(
                    source=self.source,
                    external_id=parts.path,
                    url=canonical_url,
                    title=title,
                    published_at=_enforcement_date(day, month_name, year),
                    language="en",
                    doc_type=DocType.ENFORCEMENT,
                    content="",
                    metadata={
                        "stream": "enforcement_news",
                        "kind": "press_detail",
                        "source_page": _ENFORCEMENT_URL,
                    },
                )
            )
        return candidates

    def _guidelines_candidates(self) -> list[RawAnnouncement]:
        html = self.http.get_text(_GUIDELINES_URL)
        soup = BeautifulSoup(html, "lxml")
        brief_url: str | None = None
        for anchor in soup.find_all("a", href=True):
            href = str(anchor["href"])
            if "/brief-for-website/" in href and href.lower().split("?", 1)[0].endswith(".pdf"):
                brief_url = urljoin(_GUIDELINES_URL, href)
                break
        if brief_url is None:
            return []
        data = self.http.get_bytes(brief_url)
        text = extract_pdf_text(data)
        if not text:
            return []
        title_match = re.search(r"Latest Changes to MPF Guidelines\s*\([^)]+\)", text)
        title = title_match.group(0) if title_match else "Latest Changes to MPF Guidelines"
        published = _effective_date(text)
        attachment = RawAttachment(
            filename=Path(urlsplit(brief_url).path).name or "mpfa-guidelines-brief.pdf",
            content_type="application/pdf",
            data=data,
            source_url=brief_url,
        )
        return [
            RawAnnouncement(
                source=self.source,
                external_id=urlsplit(brief_url).path,
                url=brief_url,
                title=title,
                published_at=published,
                language="en",
                doc_type=DocType.GUIDELINE,
                content=text,
                metadata={
                    "stream": "guidelines_latest_changes",
                    "kind": "guidelines_brief",
                    "source_page": _GUIDELINES_URL,
                },
                attachments=[attachment],
            )
        ]

    # ----- content fetching -----

    def _fetch_content(self, item: RawAnnouncement) -> RawAnnouncement:
        metadata = dict(item.metadata)
        kind = str(metadata.get("kind") or "")
        if kind == "guidelines_brief":
            return item
        if kind == "press_detail":
            try:
                html = self.http.get_text(item.url)
                text = _article_text(html)
                metadata["detail_fetched"] = bool(text)
                if not text:
                    metadata["detail_error"] = "no article text found"
            except SourceError as exc:
                text = ""
                metadata["detail_fetched"] = False
                metadata["detail_error"] = str(exc)[:200]
            return item.model_copy(update={"content": text, "metadata": metadata})

        # PDF circular: fetch PDF bytes, extract text and keep the original file.
        attachments: list[RawAttachment] = []
        pdf_bytes: bytes | None = None
        try:
            pdf_bytes = self.http.get_bytes(item.url)
            text = extract_pdf_text(pdf_bytes)
        except SourceError as exc:
            text = ""
            metadata["pdf_error"] = str(exc)[:200]
        if pdf_bytes:
            attachments.append(
                RawAttachment(
                    filename=Path(urlsplit(item.url).path).name or "mpfa-circular.pdf",
                    content_type="application/pdf",
                    data=pdf_bytes,
                    source_url=item.url,
                )
            )
        metadata["extraction_failed"] = not bool(text)
        return item.model_copy(
            update={"content": text, "metadata": metadata, "attachments": attachments}
        )

    @staticmethod
    def _dedupe(items: list[RawAnnouncement]) -> list[RawAnnouncement]:
        """Keep the first stream's copy; drop URL aliases with the same title/date."""
        seen_ids: set[str] = set()
        seen_title_dates: set[tuple[str, str | None]] = set()
        result: list[RawAnnouncement] = []
        for item in items:
            date_key = item.published_at.date().isoformat() if item.published_at else None
            title_key = (collapse_whitespace(item.title).casefold(), date_key)
            if item.external_id in seen_ids or title_key in seen_title_dates:
                continue
            seen_ids.add(item.external_id)
            seen_title_dates.add(title_key)
            result.append(item)
        return result

    # ----- public API -----

    def fetch(self, limit: int, days: int, now: datetime | None = None) -> list[RawAnnouncement]:
        candidates: list[RawAnnouncement] = []
        errors: list[str] = []

        def load(label: str, loader: Any) -> None:
            try:
                candidates.extend(loader())
            except Exception as exc:
                message = f"{label}: {type(exc).__name__}: {str(exc)[:160]}"
                errors.append(message)
                logger.warning("MPFA stream skipped (%s)", message)

        # Keep the legacy watch page first so the existing MPF intermediary circular
        # keeps its stable external_id; API/other streams add new content and skip
        # duplicate title/date aliases in _dedupe.
        load(
            "mpf_intermediary_circulars_page",
            lambda: self._legacy_candidates(self.http.get_text(self.watch_url)),
        )
        load(
            "mpf_circulars_api",
            lambda: self._api_candidates(
                api_url=_API_ARTICLE,
                data_source_id=_DS_MPF_CIRCULARS,
                kind="mpf_circulars",
                doc_type=DocType.CIRCULAR,
                days=days,
                now=now,
            ),
        )
        load(
            "orso_circulars_api",
            lambda: self._api_candidates(
                api_url=_API_ARTICLE,
                data_source_id=_DS_ORSO_CIRCULARS,
                kind="orso_circulars",
                doc_type=DocType.CIRCULAR,
                days=days,
                now=now,
            ),
        )
        load(
            "press_releases_api",
            lambda: self._api_candidates(
                api_url=_API_PRESS,
                data_source_id=_DS_PRESS_RELEASES,
                kind="press_releases",
                doc_type=DocType.PRESS_RELEASE,
                days=days,
                now=now,
            ),
        )
        load(
            "enforcement_news_page",
            lambda: self._enforcement_candidates(self.http.get_text(_ENFORCEMENT_URL)),
        )
        load("guidelines_latest_changes", self._guidelines_candidates)

        if not candidates:
            detail = "; ".join(errors) or "no candidates found"
            raise SourceError(f"MPFA listing failed: {detail}")

        selected = filter_and_limit(self._dedupe(candidates), limit=limit, days=days, now=now)
        results: list[RawAnnouncement] = []
        for item in selected:
            try:
                results.append(self._fetch_content(item))
            except Exception as exc:
                metadata = dict(item.metadata)
                metadata["extraction_failed"] = True
                metadata["fetch_error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
                logger.warning(
                    "MPFA item failed (%s): %s", item.external_id, metadata["fetch_error"]
                )
                results.append(item.model_copy(update={"content": "", "metadata": metadata}))
        return results
