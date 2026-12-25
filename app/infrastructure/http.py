"""Shared HTTP client with allowlist, timeouts, retries and size guard."""

from __future__ import annotations

import time
from collections.abc import Iterable
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx

DEFAULT_USER_AGENT = (
    "GUM-Regulatory-Monitor-Prototype/0.3 "
    "(public-source research prototype; https://github.com/liumeteor11/gum-regulatory-monitor)"
)


class SourceError(RuntimeError):
    """A source could not be fetched or parsed."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class HttpClient:
    """Synchronous HTTP helper. One instance is shared by each adapter."""

    def __init__(
        self,
        allowed_hosts: Iterable[str],
        *,
        timeout: float = 20.0,
        max_retries: int = 2,
        backoff_seconds: float = 0.5,
        max_bytes: int = 5_000_000,
        transport: httpx.BaseTransport | None = None,
        user_agent: str = DEFAULT_USER_AGENT,
        follow_redirects: bool = False,
        max_redirects: int = 3,
    ) -> None:
        self.allowed_hosts = {host.lower() for host in allowed_hosts}
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self.max_bytes = max_bytes
        self.follow_redirects = follow_redirects
        self.max_redirects = max_redirects
        self._client = httpx.Client(
            timeout=timeout,
            follow_redirects=False,
            transport=transport,
            headers={"User-Agent": user_agent, "Accept": "*/*"},
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> HttpClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _check_url(self, url: str) -> None:
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            raise SourceError(f"Blocked URL outside http(s): {url}")
        if parts.hostname.lower() not in self.allowed_hosts:
            raise SourceError(f"Host not allowlisted: {parts.hostname}")

    def _request(
        self,
        method: str,
        url: str,
        *,
        _redirect_depth: int = 0,
        **kwargs: Any,
    ) -> httpx.Response:
        self._check_url(url)
        last_error = "unknown error"
        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.request(method, url, **kwargs)
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                last_error = f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__
                if attempt < self.max_retries:
                    self._sleep(attempt)
                    continue
                raise SourceError(
                    f"Network error after {attempt + 1} attempts: {last_error}"
                ) from exc

            status = response.status_code
            if 300 <= status < 400:
                location = response.headers.get("location")
                if self.follow_redirects and location and _redirect_depth < self.max_redirects:
                    next_url = urljoin(url, location)
                    self._check_url(next_url)
                    return self._request(
                        method,
                        next_url,
                        _redirect_depth=_redirect_depth + 1,
                        **kwargs,
                    )
                raise SourceError(
                    f"Redirect HTTP {status} was not followed for {url}", status_code=status
                )
            if 400 <= status < 500:
                raise SourceError(f"HTTP {status} for {url}", status_code=status)
            if status >= 500:
                last_error = f"HTTP {status}"
                if attempt < self.max_retries:
                    self._sleep(attempt)
                    continue
                raise SourceError(
                    f"Server error after {attempt + 1} attempts: HTTP {status}", status_code=status
                )
            if len(response.content) > self.max_bytes:
                raise SourceError(
                    f"Response from {url} exceeds {self.max_bytes} bytes",
                    status_code=status,
                )
            return response
        raise SourceError(f"Request failed after retries: {last_error}")

    def _sleep(self, attempt: int) -> None:
        if self.backoff_seconds > 0:
            time.sleep(self.backoff_seconds * (2**attempt))

    def get_text(self, url: str, *, headers: dict[str, str] | None = None) -> str:
        response = self._request("GET", url, headers=headers)
        return response.text

    def get_bytes(self, url: str, *, headers: dict[str, str] | None = None) -> bytes:
        response = self._request("GET", url, headers=headers)
        return response.content

    def get_json(self, url: str, *, headers: dict[str, str] | None = None) -> dict[str, Any]:
        response = self._request(
            "GET", url, headers={"Accept": "application/json", **(headers or {})}
        )
        return _json_object(response, url)

    def post_json(
        self, url: str, payload: dict[str, Any], *, headers: dict[str, str] | None = None
    ) -> dict[str, Any]:
        response = self._request(
            "POST",
            url,
            json=payload,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                **(headers or {}),
            },
        )
        return _json_object(response, url)


def _json_object(response: httpx.Response, url: str) -> dict[str, Any]:
    try:
        data = response.json()
    except ValueError as exc:
        raise SourceError(f"Response from {url} is not valid JSON") from exc
    if not isinstance(data, dict):
        raise SourceError(f"Expected a JSON object from {url}")
    return data
