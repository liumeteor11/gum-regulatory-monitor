"""Source adapter tests using real trimmed fixtures; no network access."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from app.domain.models import DocType, Source
from app.infrastructure.http import SourceError
from app.infrastructure.sources.amcm import AMCMAdapter
from app.infrastructure.sources.ia import IAAdapter
from app.infrastructure.sources.mpfa import MPFAAdapter, extract_pdf_text
from app.infrastructure.sources.sfc import SFCAdapter

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "sources"
NOW = datetime(2026, 12, 31, 0, 0, tzinfo=UTC)


def read_fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def read_fixture_json(name: str) -> dict[str, Any]:
    value = json.loads(read_fixture_text(name))
    assert isinstance(value, dict)
    return value


class FakeHttpClient:
    """Record calls and return fixture data; optionally fail URLs containing a key."""

    def __init__(
        self,
        *,
        text: dict[str, str] | None = None,
        json_map: dict[str, dict[str, Any]] | None = None,
        bytes_map: dict[str, bytes] | None = None,
        errors: set[str] | None = None,
    ) -> None:
        self.text = text or {}
        self.json_map = json_map or {}
        self.bytes_map = bytes_map or {}
        self.errors = errors or set()
        self.calls: list[tuple[str, str, Any]] = []

    def _fail_if_needed(self, url: str) -> None:
        for key in self.errors:
            if key in url:
                raise SourceError(f"fake failure for {url}")

    def get_text(self, url: str, *, headers: Any = None) -> str:
        self.calls.append(("GET", url, headers))
        self._fail_if_needed(url)
        return self.text[url]

    def get_bytes(self, url: str, *, headers: Any = None) -> bytes:
        self.calls.append(("GET", url, headers))
        self._fail_if_needed(url)
        return self.bytes_map[url]

    def get_json(self, url: str, *, headers: Any = None) -> dict[str, Any]:
        self.calls.append(("GET", url, headers))
        self._fail_if_needed(url)
        return self.json_map.get(url, {})

    def post_json(
        self, url: str, payload: dict[str, Any], *, headers: Any = None
    ) -> dict[str, Any]:
        self.calls.append(("POST", url, payload))
        self._fail_if_needed(url)
        return self.json_map[url]


# ---------- IA ----------


def test_ia_rss_parses_dates_and_caps_limit() -> None:
    fake = FakeHttpClient(text={IAAdapter.watch_url: read_fixture_text("ia_rss.xml")})
    items = IAAdapter(fake).fetch(limit=5, days=0, now=NOW)  # type: ignore[arg-type]
    assert len(items) == 5
    first = items[0]
    assert first.source == Source.IA
    assert first.title.startswith("Appointments to Insurance Authority")
    assert first.published_at == datetime(2026, 12, 23, 16, 0, tzinfo=UTC)
    assert first.external_id
    assert first.content == ""
    assert first.metadata["headline_only"] is True
    assert first.doc_type == DocType.NEWS


def test_ia_days_filter_uses_hong_kong_day() -> None:
    fake = FakeHttpClient(text={IAAdapter.watch_url: read_fixture_text("ia_rss.xml")})
    items = IAAdapter(fake).fetch(
        limit=10,
        days=1,
        now=datetime(2026, 12, 24, 12, 0, tzinfo=UTC),  # 20:00 HKT on 24 Dec
    )
    assert len(items) == 2
    assert all(item.published_at is not None for item in items)
    assert {item.published_at.date() for item in items} == {
        datetime(2026, 12, 23, tzinfo=UTC).date()
    }


def test_ia_malformed_xml_raises_source_error() -> None:
    fake = FakeHttpClient(text={IAAdapter.watch_url: "<rss><channel>"})
    with pytest.raises(SourceError, match="IA RSS could not be parsed"):
        IAAdapter(fake).fetch(limit=5, days=0)  # type: ignore[arg-type]


# ---------- MPFA ----------

_MPFA_MPF_DIR = (
    "https://www.mpfa.org.hk/en/-/media/files/information-centre/"
    "legislation-and-regulations/circulars/mpf"
)
_MPFA_PDF_URLS = (
    (
        "https://www.mpfa.org.hk/en/-/media/files/supervision/mpf-intermediaries/"
        "circulars/cir-20261130-e.pdf"
    ),
    (
        "https://www.mpfa.org.hk/-/media/files/information-centre/"
        "legislation-and-regulations/circulars/mpf/20260305/cir-20260305.pdf"
    ),
    f"{_MPFA_MPF_DIR}/20251009/cir-20251009.pdf",
    f"{_MPFA_MPF_DIR}/20250331a/cir-20250331.pdf",
    f"{_MPFA_MPF_DIR}/20250331/cir-20250331.pdf",
)


def _mpfa_fake(errors: set[str] | None = None) -> FakeHttpClient:
    return FakeHttpClient(
        text={MPFAAdapter.watch_url: read_fixture_text("mpfa_circulars.html")},
        bytes_map={url: b"%PDF fake" for url in _MPFA_PDF_URLS},
        errors=errors,
    )


def test_mpfa_parses_listing_dates_urls_and_pdf_text(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.infrastructure.sources.mpfa.extract_pdf_text",
        lambda data: "MPFA circular body text about cybersecurity controls.",
    )
    fake = _mpfa_fake()
    items = MPFAAdapter(fake).fetch(limit=5, days=0, now=NOW)  # type: ignore[arg-type]
    assert len(items) == 5
    first = items[0]
    assert first.source == Source.MPFA
    assert first.doc_type == DocType.CIRCULAR
    assert first.title.startswith("Heightening Vigilance Against Cybersecurity Risks")
    assert first.url == (
        "https://www.mpfa.org.hk/en/-/media/files/supervision/mpf-intermediaries/circulars/"
        "cir-20261130-e.pdf"
    )
    assert first.published_at == datetime(2026, 11, 29, 16, 0, tzinfo=UTC)
    assert first.content == "MPFA circular body text about cybersecurity controls."
    assert first.metadata["extraction_failed"] is False
    assert len(first.attachments) == 1
    attachment = first.attachments[0]
    assert attachment.filename == "cir-20261130-e.pdf"
    assert attachment.content_type == "application/pdf"
    assert attachment.data == b"%PDF fake"
    assert attachment.source_url == first.url
    assert any(item.url.startswith("https://www.mpfa.org.hk/-/media/") for item in items)


def test_mpfa_days_filter_limits_to_window() -> None:
    fake = _mpfa_fake()
    items = MPFAAdapter(fake).fetch(limit=5, days=40, now=NOW)  # type: ignore[arg-type]
    assert len(items) == 1
    assert items[0].title.startswith("Heightening Vigilance")


def test_mpfa_pdf_failure_falls_back_to_title_only(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _mpfa_fake(errors={"cir-20261130-e.pdf"})
    items = MPFAAdapter(fake).fetch(limit=1, days=0, now=NOW)  # type: ignore[arg-type]
    assert len(items) == 1
    assert items[0].content == ""
    assert items[0].metadata["extraction_failed"] is True
    assert "pdf_error" in items[0].metadata
    assert items[0].attachments == []


def test_mpfa_expanded_streams_use_official_api_and_pages(monkeypatch: pytest.MonkeyPatch) -> None:
    legacy_url = "https://www.mpfa.org.hk/en/-/media/files/supervision/mpf-intermediaries/circulars/legacy.pdf"
    legacy_pdf = b"legacy"
    orso_url = "https://www.mpfa.org.hk/en/-/media/files/information-centre/legislation-and-regulations/circulars/orso/20261214/oro.pdf"
    brief_url = (
        "https://www.mpfa.org.hk/en/-/media/files/information-centre/legislation-and-regulations/"
        "guidelines/brief-for-website/dec-2026/brief_for_website.pdf"
    )
    press_url = "https://www.mpfa.org.hk/en/info-centre/press-releases/20261125"
    court_url = "https://www.mpfa.org.hk/en/info-centre/press-releases/20261203"

    class MpfaFake(FakeHttpClient):
        def post_json(
            self, url: str, payload: dict[str, Any], *, headers: Any = None
        ) -> dict[str, Any]:
            self.calls.append(("POST", url, payload))
            ds = payload["dataSourceId"]
            if ds == "{652C7091-95F9-4CB5-9932-00FC2134646C}":
                return {
                    "news": [
                        {
                            "url": (
                                "/en/-/media/files/supervision/mpf-intermediaries/"
                                "circulars/legacy.pdf"
                            ),
                            "date": "30/11/2026",
                            "title": "<a href='x'>MPF legacy circular</a>",
                        }
                    ]
                }
            if ds == "{647F3DCD-6DC0-4FF2-8456-9B4F59EBCA2B}":
                return {
                    "news": [
                        {
                            "url": (
                                "/en/-/media/files/information-centre/legislation-and-"
                                "regulations/circulars/orso/20261214/oro.pdf"
                            ),
                            "date": "14/12/2026",
                            "title": "<a href='x'>ORSO cyber circular</a>",
                        }
                    ]
                }
            if ds == "{FDB292CA-7C79-43B7-A40B-D546423BBF74}":
                return {
                    "news": [
                        {
                            "url": "/en/info-centre/press-releases/20261125",
                            "date": "25/11/2026",
                            "title": "<a href='x'>Phase One MPF Full Portability</a>",
                        },
                        {
                            "url": "/en/info-centre/press-releases/20261203",
                            "date": "03/12/2026",
                            "title": "<a href='x'>MPFA welcomes court ruling</a>",
                        },
                    ]
                }
            raise AssertionError(f"unexpected data source {ds}")

    fake = MpfaFake(
        text={
            MPFAAdapter.watch_url: (
                "<p>30/11/2026: <a href='/en/-/media/files/supervision/"
                "mpf-intermediaries/circulars/legacy.pdf'>MPF legacy circular</a></p>"
            ),
            "https://www.mpfa.org.hk/en/info-centre/laws-and-regulations/guidelines": (
                "<a href='/en/-/media/files/information-centre/legislation-and-regulations/"
                "guidelines/brief-for-website/dec-2026/brief_for_website.pdf'>here</a>"
            ),
            "https://www.mpfa.org.hk/en/enforcement/mpf-intermediary/enforcement-news": (
                "<section class='text-editor'><p><strong>3-Dec-2026:</strong> "
                f"<a href='{court_url}'>MPFA welcomes court ruling</a></p></section>"
            ),
            press_url: (
                "<section class='text-editor'><h1>Phase One</h1><p>Full body text</p></section>"
            ),
            court_url: "<section class='text-editor'><p>Court body text</p></section>",
        },
        json_map={},
        bytes_map={legacy_url: legacy_pdf, orso_url: b"orso", brief_url: b"brief"},
    )

    def fake_extract(data: bytes) -> str:
        if data == b"brief":
            return (
                "Latest Changes to MPF Guidelines (December 2026) The MPFA issued revised "
                "Guidelines IV.3 and VI.2. The revised Code becomes effective on 18 December 2026."
            )
        if data == b"orso":
            return "ORSO cyber circular body text."
        return "MPF legacy circular body text."

    monkeypatch.setattr("app.infrastructure.sources.mpfa.extract_pdf_text", fake_extract)
    items = MPFAAdapter(fake).fetch(limit=20, days=90, now=datetime(2026, 12, 31, tzinfo=UTC))  # type: ignore[arg-type]
    by_title = {item.title: item for item in items}
    assert set(by_title) == {
        "MPF legacy circular",
        "ORSO cyber circular",
        "Phase One MPF Full Portability",
        "MPFA welcomes court ruling",
        "Latest Changes to MPF Guidelines (December 2026)",
    }
    legacy = by_title["MPF legacy circular"]
    assert legacy.external_id.endswith("legacy.pdf")
    assert legacy.content == "MPF legacy circular body text."
    assert legacy.attachments and legacy.attachments[0].data == legacy_pdf
    orso = by_title["ORSO cyber circular"]
    assert orso.doc_type == DocType.CIRCULAR
    assert orso.metadata["stream"] == "orso_circulars"
    assert orso.content == "ORSO cyber circular body text."
    assert orso.attachments
    press = by_title["Phase One MPF Full Portability"]
    assert press.doc_type == DocType.PRESS_RELEASE
    assert press.metadata["stream"] == "press_releases"
    assert press.content == "Phase One Full body text"
    court = by_title["MPFA welcomes court ruling"]
    assert court.metadata["stream"] == "press_releases"  # enforcement URL deduped against press API
    guideline = by_title["Latest Changes to MPF Guidelines (December 2026)"]
    assert guideline.doc_type == DocType.GUIDELINE
    assert guideline.published_at == datetime(2026, 12, 17, 16, 0, tzinfo=UTC)
    assert guideline.content.startswith("Latest Changes to MPF Guidelines")
    assert guideline.attachments and guideline.attachments[0].data == b"brief"
    api_payloads = [call[2] for call in fake.calls if call[0] == "POST"]
    assert api_payloads
    assert all(payload["currentPage"] == 0 for payload in api_payloads)
    assert len(items) == 5


def test_extract_pdf_text_returns_empty_for_invalid_bytes() -> None:
    assert extract_pdf_text(b"not a pdf") == ""


# ---------- SFC ----------


_SFC_API = "https://apps.sfc.hk/edistributionWeb/api"


def _sfc_fake(*, errors: set[str] | None = None) -> FakeHttpClient:
    news_content = read_fixture_json("sfc_news_content.json")
    circ_content = read_fixture_json("sfc_circular_content.json")
    json_map: dict[str, dict[str, Any]] = {
        f"{_SFC_API}/news/search": read_fixture_json("sfc_news_search.json"),
        f"{_SFC_API}/circular/search": read_fixture_json("sfc_circular_search.json"),
        f"{_SFC_API}/news/content?refNo=26PR212&lang=EN": news_content,
        f"{_SFC_API}/circular/content?refNo=26EC87&lang=EN": circ_content,
    }
    return FakeHttpClient(json_map=json_map, errors=errors)


def test_sfc_merges_news_and_circulars_with_detail_content() -> None:
    fake = _sfc_fake()
    items = SFCAdapter(fake).fetch(limit=5, days=60, now=NOW)  # type: ignore[arg-type]
    assert len(items) == 5
    assert items[0].external_id == "26EC87"
    assert items[0].doc_type == DocType.CIRCULAR
    assert items[0].source == Source.SFC
    assert items[0].metadata["kind"] == "circular"
    assert items[0].metadata["detail_fetched"] is True
    assert items[0].content
    assert "<" not in items[0].content
    assert items[0].url.startswith(
        "https://apps.sfc.hk/edistributionWeb/gateway/EN/circular/doc?refNo=26EC87"
    )
    news = next(item for item in items if item.external_id == "26PR212")
    assert news.doc_type == DocType.NEWS
    assert news.content
    assert news.metadata["detail_fetched"] is True
    search_calls = [call for call in fake.calls if call[0] == "POST"]
    assert len(search_calls) == 2
    assert all(call[2]["pageNo"] == 0 for call in search_calls)
    assert all(call[2]["lang"] == "EN" for call in search_calls)


def test_sfc_search_paginates_from_zero_based_first_page() -> None:
    class PagedSFC(FakeHttpClient):
        def post_json(
            self, url: str, payload: dict[str, Any], *, headers: Any = None
        ) -> dict[str, Any]:
            self.calls.append(("POST", url, payload))
            page_no = payload["pageNo"]
            page_size = payload["pageSize"]
            start = page_no * page_size
            total = 120
            count = max(0, min(page_size, total - start))
            items = [
                {
                    "newsRefNo": f"26PR{start + index:03d}",
                    "title": f"Item {start + index}",
                    "issueDate": "2026-12-01T10:00:00",
                }
                for index in range(count)
            ]
            return {"items": items, "total": total}

    fake = PagedSFC()
    rows = SFCAdapter(fake)._search("news", 120)  # type: ignore[arg-type]
    assert len(rows) == 120
    assert [call[2]["pageNo"] for call in fake.calls] == [0, 1, 2]
    assert all(call[2]["pageSize"] == 50 for call in fake.calls)


def test_sfc_detail_failure_keeps_item_without_content() -> None:
    fake = _sfc_fake(errors={"content?refNo=26EC87"})
    items = SFCAdapter(fake).fetch(limit=1, days=60, now=NOW)  # type: ignore[arg-type]
    assert len(items) == 1
    assert items[0].external_id == "26EC87"
    assert items[0].content == ""
    assert items[0].metadata["detail_failed"] is True


def test_sfc_one_endpoint_failure_keeps_other_results() -> None:
    fake = _sfc_fake(errors={"circular/search"})
    items = SFCAdapter(fake).fetch(limit=5, days=60, now=NOW)  # type: ignore[arg-type]
    assert items
    assert all(item.doc_type == DocType.NEWS for item in items)


def test_sfc_both_endpoints_failing_raises_source_error() -> None:
    fake = _sfc_fake(errors={"news/search", "circular/search"})
    with pytest.raises(SourceError, match="SFC search failed"):
        SFCAdapter(fake).fetch(limit=5, days=60, now=NOW)  # type: ignore[arg-type]


# ---------- AMCM ----------


def test_amcm_parses_chinese_items_and_macau_metadata() -> None:
    fake = FakeHttpClient(json_map={AMCMAdapter.endpoint: read_fixture_json("amcm_home.json")})
    items = AMCMAdapter(fake).fetch(limit=10, days=60, now=NOW)  # type: ignore[arg-type]
    assert len(items) == 4
    assert all(item.source == Source.AMCM for item in items)
    assert all(item.language == "zh-MO" for item in items)
    assert all(item.metadata["geography"] == "Macau" for item in items)
    first = items[0]
    assert first.title.startswith("債券通")
    assert first.published_at == datetime(2026, 12, 23, 6, 39, tzinfo=UTC)
    assert first.doc_type == DocType.PRESS_RELEASE
    assert first.content
    assert "<div>" not in first.content
    assert first.url == AMCMAdapter.watch_url


def test_amcm_days_filter_and_limit() -> None:
    fake = FakeHttpClient(json_map={AMCMAdapter.endpoint: read_fixture_json("amcm_home.json")})
    items = AMCMAdapter(fake).fetch(limit=10, days=7, now=datetime(2026, 12, 26, 0, 0, tzinfo=UTC))
    assert len(items) == 2
    assert items[0].published_at == datetime(2026, 12, 23, 6, 39, tzinfo=UTC)

    limited = AMCMAdapter(fake).fetch(limit=2, days=60, now=NOW)
    assert len(limited) == 2


def test_amcm_bad_response_raises_source_error() -> None:
    fake = FakeHttpClient(json_map={AMCMAdapter.endpoint: {"code": 1, "message": "fail"}})
    with pytest.raises(SourceError, match="AMCM API returned code"):
        AMCMAdapter(fake).fetch(limit=5, days=60)  # type: ignore[arg-type]
