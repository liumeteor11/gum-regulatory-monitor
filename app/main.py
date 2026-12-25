"""FastAPI application factory, service wiring and error handlers."""

from __future__ import annotations

import logging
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
from app.application.llm_config import LLMConfigService
from app.application.notifications import NotificationService
from app.application.review import ReviewService
from app.application.scheduler import CollectionScheduler
from app.application.source_health import SourceHealthService
from app.bootstrap import build_collect_service, build_llm_config_service, build_repository
from app.config import Settings
from app.domain.timeutil import utc_now
from app.infrastructure.attachments import AttachmentStore
from app.infrastructure.repositories import SqliteRepository
from app.web.formatting import register_template_helpers
from app.web.routes import router

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
TEMPLATES_DIR = WEB_DIR / "templates"
STATIC_DIR = WEB_DIR / "static"

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    repository: SqliteRepository | None = None,
    collect_service: CollectService | None = None,
    llm_config_service: LLMConfigService | None = None,
    now_fn: Callable[[], datetime] | None = None,
) -> FastAPI:
    """Build the app; tests inject an isolated repository and fake services."""
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        scheduler: CollectionScheduler | None = application.state.scheduler
        if scheduler is not None and scheduler.enabled:
            await scheduler.start()
        try:
            yield
        finally:
            if scheduler is not None:
                await scheduler.stop()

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
    app.state.notification_service = NotificationService(repo, now_fn=now_fn or utc_now)
    app.state.llm_config_service = llm_config_service or build_llm_config_service(settings, repo)
    app.state.attachment_store = AttachmentStore(settings.attachments_dir)
    app.state.collect_service = collect_service
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
    register_template_helpers(templates)
    app.state.templates = templates

    def _collect_for_app() -> CollectService:
        service: CollectService | None = app.state.collect_service
        if service is None:
            service = build_collect_service(
                settings,
                repository=repo,
                notification_service=app.state.notification_service,
            )
            app.state.collect_service = service
        return service

    app.state.scheduler = CollectionScheduler(
        _collect_for_app,
        enabled=settings.scheduler_enabled,
        interval_minutes=settings.scheduler_interval_minutes,
        off_hours_interval_minutes=settings.scheduler_off_hours_interval_minutes,
        run_on_start=settings.scheduler_run_on_start,
        days=settings.collect_days,
        limit=settings.collect_limit,
        now_fn=now_fn or utc_now,
    )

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
    async def unhandled_exception_handler(request: Request, exc: Exception) -> HTMLResponse:
        logger.exception(
            "Unhandled error while rendering %s: %s", request.url.path, type(exc).__name__
        )
        return templates.TemplateResponse(
            request,
            "500.html",
            {"active_page": ""},
            status_code=500,
        )

    return app


app = create_app()
