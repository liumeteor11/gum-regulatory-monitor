"""FastAPI application factory, service wiring and error handlers."""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.application.archive import ArchiveService
from app.application.collect import CollectService
from app.application.digest import DigestService
from app.application.ports import AnnouncementRepository
from app.application.review import ReviewService
from app.application.source_health import SourceHealthService
from app.bootstrap import build_repository
from app.config import Settings
from app.domain.timeutil import utc_now
from app.web.formatting import register_template_helpers
from app.web.routes import router

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
TEMPLATES_DIR = WEB_DIR / "templates"
STATIC_DIR = WEB_DIR / "static"


def create_app(
    settings: Settings | None = None,
    *,
    repository: AnnouncementRepository | None = None,
    collect_service: CollectService | None = None,
    now_fn: Callable[[], datetime] | None = None,
) -> FastAPI:
    """Build the app; tests inject an isolated repository and fake services."""
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield

    app = FastAPI(
        title="GUM Regulatory Update Monitor",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    repo = repository or build_repository(settings)
    app.state.settings = settings
    app.state.repository = repo
    app.state.digest_service = DigestService(repo, now_fn=now_fn or utc_now)
    app.state.archive_service = ArchiveService(repo)
    app.state.source_health_service = SourceHealthService(repo)
    app.state.review_service = ReviewService(repo, now_fn=now_fn or utc_now)
    app.state.collect_service = collect_service
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
    register_template_helpers(templates)
    app.state.templates = templates

    app.include_router(router)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "service": "regulatory-update-monitor"}

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> HTMLResponse:
        template = "404.html" if exc.status_code == 404 else "500.html"
        return templates.TemplateResponse(
            request,
            template,
            {"active_page": ""},
            status_code=exc.status_code,
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, _: Exception) -> HTMLResponse:
        return templates.TemplateResponse(
            request,
            "500.html",
            {"active_page": ""},
            status_code=500,
        )

    return app


app = create_app()
