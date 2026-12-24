"""T0 smoke tests: app boots, health probe, 404 page, static assets."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def make_client(tmp_path: Path) -> TestClient:
    settings = Settings(database_path=tmp_path / "test.db")
    return TestClient(create_app(settings))


def test_healthz_returns_ok(tmp_path: Path) -> None:
    with make_client(tmp_path) as client:
        response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "regulatory-update-monitor",
    }


def test_home_shell_renders(tmp_path: Path) -> None:
    with make_client(tmp_path) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert "Regulatory Update Monitor" in response.text
    assert "GUM" in response.text


def test_unknown_route_renders_branded_404(tmp_path: Path) -> None:
    with make_client(tmp_path) as client:
        response = client.get("/no-such-page")
    assert response.status_code == 404
    assert "text/html" in response.headers["content-type"]
    assert "This page is not in the record." in response.text


def test_static_tokens_are_served(tmp_path: Path) -> None:
    with make_client(tmp_path) as client:
        response = client.get("/static/tokens.css")
    assert response.status_code == 200
    assert "--accent" in response.text
