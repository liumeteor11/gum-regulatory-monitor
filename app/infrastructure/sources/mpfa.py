"""MPFA adapter: server-rendered circular listing plus PDF text extraction."""

from __future__ import annotations

import io
import re
from datetime import datetime
from pathlib import Path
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
    truncate_text,
)

MPFA_HOST = "www.mpfa.org.hk"
_DATE_PREFIX_RE = re.compile(r"^(\d{2}/\d{2}/\d{4})\s*:\s*")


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


class MPFAAdapter:
    source = Source.MPFA
    watch_url = "https://www.mpfa.org.hk/en/supervision/mpf-intermediaries/circulars"
    allowed_hosts = (MPFA_HOST,)

    def __init__(self, http: HttpClient) -> None:
        self.http = http

    def fetch(self, limit: int, days: int, now: datetime | None = None) -> list[RawAnnouncement]:
        html = self.http.get_text(self.watch_url)
        if not html.strip():
            raise SourceError("MPFA circular listing returned an empty page")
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
                    metadata={"pdf_url": canonical_url, "extraction_failed": False},
                )
            )

        selected = filter_and_limit(candidates, limit=limit, days=days, now=now)
        results: list[RawAnnouncement] = []
        for item in selected:
            metadata = dict(item.metadata)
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
            if text:
                metadata["extraction_failed"] = False
                results.append(
                    item.model_copy(
                        update={
                            "content": text,
                            "metadata": metadata,
                            "attachments": attachments,
                        }
                    )
                )
            else:
                metadata["extraction_failed"] = True
                results.append(
                    item.model_copy(update={"metadata": metadata, "attachments": attachments})
                )
        return results
