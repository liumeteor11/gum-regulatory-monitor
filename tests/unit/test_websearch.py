"""Web-search discovery fallback: RSS parsing, window filtering and rendering."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.infrastructure.http import SourceError
from app.infrastructure.sources.websearch import (
    DISCOVERY_QUERIES,
    GoogleNewsRSSDiscovery,
    render_discovery_markdown,
)

NOW = datetime(2026, 12, 25, 12, 0, tzinfo=UTC)

RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Search</title>
<item>
  <title>18 December 2026 Circular on cybersecurity testing - Insurance Authority</title>
  <link>https://news.google.com/rss/articles/cyber</link>
  <pubDate>Fri, 18 Dec 2026 14:36:26 GMT</pubDate>
</item>
<item>
  <title>Conduct in Focus Issue 13 Article 5 Self-Referral - Insurance Authority</title>
  <link>https://news.google.com/rss/articles/self-referral</link>
  <pubDate>Mon, 16 Nov 2026 08:00:00 GMT</pubDate>
</item>
<item>
  <title>Duplicate title - Insurance Authority</title>
  <link>https://news.google.com/rss/articles/dup-1</link>
  <pubDate>Tue, 01 Dec 2026 08:00:00 GMT</pubDate>
</item>
<item>
  <title>Old circular - Insurance Authority</title>
  <link>https://news.google.com/rss/articles/old</link>
  <pubDate>Mon, 01 Jan 2024 08:00:00 GMT</pubDate>
</item>
</channel></rss>
"""


class FakeHttp:
    def __init__(self, text: str = RSS) -> None:
        self.text = text
        self.urls: list[str] = []

    def get_text(self, url: str) -> str:
        self.urls.append(url)
        return self.text


def test_discovery_queries_cover_multiple_ia_topics() -> None:
    assert len(DISCOVERY_QUERIES["IA"]) >= 4
    assert any("cybersecurity" in query for query in DISCOVERY_QUERIES["IA"])
    assert any("Conduct in Focus" in query for query in DISCOVERY_QUERIES["IA"])


def test_websearch_discovers_recent_items_and_filters_old() -> None:
    fake = FakeHttp()
    discovery = GoogleNewsRSSDiscovery(fake)  # type: ignore[arg-type]
    candidates = discovery.search(source="IA", query="site:ia.org.hk circular", days=90, now=NOW)
    assert [c.search_url.rsplit("/", 1)[-1] for c in candidates] == [
        "cyber",
        "dup-1",
        "self-referral",
    ]
    assert candidates[0].source == "IA"
    assert candidates[0].published_at == datetime(2026, 12, 18, 14, 36, 26, tzinfo=UTC)
    assert candidates[0].external_id.startswith("search:")
    assert "news.google.com/rss/search" in fake.urls[0]
    assert "site%3Aia.org.hk" in fake.urls[0]
    limited = discovery.search(
        source="IA", query="site:ia.org.hk circular", days=90, limit=1, now=NOW
    )
    assert len(limited) == 1


def test_websearch_rejects_malformed_rss() -> None:
    discovery = GoogleNewsRSSDiscovery(FakeHttp("<rss><channel>"))  # type: ignore[arg-type]
    with pytest.raises(SourceError, match="could not be parsed"):
        discovery.search(source="IA", query="x", days=90, now=NOW)


def test_discovery_markdown_marks_verification_requirement() -> None:
    discovery = GoogleNewsRSSDiscovery(FakeHttp())  # type: ignore[arg-type]
    candidates = discovery.search(source="IA", query="x", days=90, now=NOW)
    markdown = render_discovery_markdown(candidates, title="Discovery test")
    assert "Discovery-only fallback" in markdown
    assert "verify each link" in markdown
    assert "18 December 2026 Circular" in markdown
    assert "Old circular" not in markdown
