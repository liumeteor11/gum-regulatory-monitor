"""HTTP client: allowlist, retry policy, redirects, JSON and size guard."""

from __future__ import annotations

import json

import httpx
import pytest

from app.infrastructure.http import HttpClient, SourceError


def make_client(handler, **kwargs) -> HttpClient:
    return HttpClient(
        ["example.org"],
        transport=httpx.MockTransport(handler),
        backoff_seconds=0,
        **kwargs,
    )


def test_host_not_allowlisted_is_blocked_without_request() -> None:
    called = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(200, text="should not happen")

    client = make_client(handler)
    with pytest.raises(SourceError, match="Host not allowlisted"):
        client.get_text("https://evil.example/path")
    assert called is False
    client.close()


def test_retries_5xx_then_succeeds() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls < 2:
            return httpx.Response(503, text="busy")
        return httpx.Response(200, text="ok")

    with make_client(handler) as client:
        assert client.get_text("https://example.org/feed") == "ok"
    assert calls == 2


def test_retries_transport_error_then_raises_source_error() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ConnectError("reset", request=request)

    with make_client(handler, max_retries=2) as client:
        with pytest.raises(SourceError, match="Network error after 3 attempts"):
            client.get_text("https://example.org/feed")
    assert calls == 3


def test_403_is_not_retried_and_keeps_status_code() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(403, text="Forbidden")

    with make_client(handler) as client:
        with pytest.raises(SourceError, match="HTTP 403") as exc_info:
            client.get_text("https://example.org/feed")
    assert calls == 1
    assert exc_info.value.status_code == 403


def test_redirects_are_not_followed() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(302, headers={"Location": "https://evil.example/"})

    with make_client(handler) as client:
        with pytest.raises(SourceError, match="Redirect HTTP 302"):
            client.get_text("https://example.org/feed")
    assert calls == 1


def test_follow_redirects_option_follows_allowlisted_redirects() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        if request.url.path == "/feed":
            return httpx.Response(302, headers={"Location": "/rss"})
        return httpx.Response(200, text="final feed")

    with make_client(handler, follow_redirects=True) as client:
        assert client.get_text("https://example.org/feed") == "final feed"
    assert calls == ["https://example.org/feed", "https://example.org/rss"]


def test_follow_redirects_option_still_blocks_external_host() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"Location": "https://evil.example/secret"})

    with make_client(handler, follow_redirects=True) as client:
        with pytest.raises(SourceError, match="Host not allowlisted"):
            client.get_text("https://example.org/feed")


def test_follow_redirects_option_limits_redirect_depth() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"Location": "https://example.org/loop"})

    with make_client(handler, follow_redirects=True, max_redirects=2) as client:
        with pytest.raises(SourceError, match="Redirect HTTP 302"):
            client.get_text("https://example.org/loop")


def test_post_json_sends_payload_and_parses_object() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["body"] = request.content.decode("utf-8")
        return httpx.Response(200, json={"items": [1], "total": 1})

    with make_client(handler) as client:
        data = client.post_json("https://example.org/api/search", {"pageNo": 1})
    assert data["total"] == 1
    assert captured["method"] == "POST"
    assert json.loads(str(captured["body"])) == {"pageNo": 1}


def test_invalid_json_raises_source_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>not json</html>")

    with make_client(handler) as client:
        with pytest.raises(SourceError, match="not valid JSON"):
            client.get_json("https://example.org/api")


def test_max_bytes_guard() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="x" * 200)

    with make_client(handler, max_bytes=100) as client:
        with pytest.raises(SourceError, match="exceeds 100 bytes"):
            client.get_text("https://example.org/feed")
