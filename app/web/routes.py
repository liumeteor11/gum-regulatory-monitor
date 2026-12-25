"""HTML routes for digest, card detail, archive, sources, collection and review."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response

from app.application.collect import CollectService
from app.application.digest import CardDetailView, render_markdown
from app.application.llm_config import PROVIDER_LIST, LLMConfigError
from app.application.review import ReviewError
from app.bootstrap import build_collect_service
from app.domain.models import ConnectionTestResult

router = APIRouter()


def parse_days(raw: str | None, default: int = 30) -> int:
    if raw is None or not str(raw).strip():
        return default
    try:
        value = int(str(raw).strip())
    except ValueError:
        return default
    return max(1, min(value, 365))


def parse_positive_int(raw: str | None, default: int = 1) -> int:
    if raw is None or not str(raw).strip():
        return default
    try:
        return max(1, int(str(raw).strip()))
    except ValueError:
        return default


def _base_context(request: Request, active_page: str) -> dict[str, Any]:
    flash_type = request.query_params.get("flash_type", "info")
    if flash_type not in {"info", "success", "error"}:
        flash_type = "info"
    config_view = request.app.state.llm_config_service.view()
    if config_view.key_error:
        mode_note = (
            "Saved LLM settings could not be decrypted. Open Settings to re-enter the API key."
        )
    elif not config_view.mode_llm:
        mode_note = (
            "Keyword-based fallback is active. Add a ChatGPT / OpenAI or DeepSeek API key "
            "in Settings (or via LLM_API_KEY) for plain-English summaries and calibrated ratings."
        )
    else:
        mode_note = ""
    notification_service = request.app.state.notification_service
    return {
        "active_page": active_page,
        "flash_message": request.query_params.get("flash"),
        "flash_type": flash_type,
        "mode_llm": config_view.mode_llm,
        "mode_label": config_view.mode,
        "mode_note": mode_note,
        "unread_notifications": notification_service.unread_count(),
    }


def _render(
    request: Request,
    template_name: str,
    context: dict[str, Any],
    *,
    status_code: int = 200,
) -> HTMLResponse:
    templates = request.app.state.templates
    return templates.TemplateResponse(request, template_name, context, status_code=status_code)


def _detail_context(
    request: Request,
    detail: CardDetailView,
    *,
    review_error: str | None = None,
    reviewer_default: str = "Demo reviewer",
    review_note: str = "",
) -> dict[str, Any]:
    card = detail.card
    context = _base_context(request, "")
    context.update(
        {
            "detail": detail,
            "card": card,
            "analysis": card.analysis,
            "announcement": card.announcement,
            "reviews": detail.reviews,
            "attachments": detail.attachments,
            "review_error": review_error,
            "reviewer_default": reviewer_default,
            "review_note": review_note,
        }
    )
    return context


def _collect_service(request: Request) -> CollectService:
    """Build the live collection service lazily; tests inject their own instance."""
    service: CollectService | None = request.app.state.collect_service
    if service is None:
        service = build_collect_service(
            request.app.state.settings,
            repository=request.app.state.repository,
            notification_service=request.app.state.notification_service,
        )
        request.app.state.collect_service = service
    return service


@router.get("/", response_class=HTMLResponse)
def digest_page(
    request: Request,
    days: str | None = None,
    impact: str | None = None,
    tag: str | None = None,
    q: str | None = None,
) -> HTMLResponse:
    view = request.app.state.digest_service.build_view(
        days=parse_days(days, 30),
        impact=impact,
        tag=tag,
        query=q or "",
    )
    context = _base_context(request, "digest")
    context["view"] = view
    return _render(request, "digest.html", context)


@router.get("/digest.md")
def digest_markdown(request: Request, days: str | None = None) -> Response:
    view = request.app.state.digest_service.build_view(days=parse_days(days, 30))
    body = render_markdown(view)
    return Response(
        content=body,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'inline; filename="gum-regulatory-digest.md"'},
    )


@router.get("/announcements/{announcement_id}", response_class=HTMLResponse)
def announcement_detail(request: Request, announcement_id: str) -> HTMLResponse:
    detail = request.app.state.digest_service.get_detail(announcement_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Announcement not found")
    return _render(request, "detail.html", _detail_context(request, detail))


@router.get("/attachments/{attachment_id}")
def download_attachment(request: Request, attachment_id: int) -> Response:
    record = request.app.state.repository.get_attachment(attachment_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Attachment not found")
    path = request.app.state.attachment_store.resolve(record.storage_path)
    if path is None:
        raise HTTPException(status_code=404, detail="Attachment file is not stored locally")
    return FileResponse(
        path,
        media_type=record.content_type,
        filename=record.filename,
        content_disposition_type="inline",
    )


@router.get("/archive", response_class=HTMLResponse)
def archive_page(
    request: Request,
    q: str | None = None,
    source: str | None = None,
    tag: str | None = None,
    impact: str | None = None,
    status: str | None = None,
    hide_ignored: str | None = None,
    page: str | None = None,
) -> HTMLResponse:
    hide = hide_ignored in {"1", "true", "on", "yes"}
    view = request.app.state.archive_service.build_view(
        q=q or "",
        source=source,
        tag=tag,
        impact=impact,
        status=status,
        hide_ignored=hide,
        page=parse_positive_int(page, 1),
    )
    context = _base_context(request, "archive")
    context["view"] = view
    return _render(request, "archive.html", context)


@router.get("/sources", response_class=HTMLResponse)
def sources_page(request: Request) -> HTMLResponse:
    view = request.app.state.source_health_service.build_view()
    context = _base_context(request, "sources")
    context["view"] = view
    context["scheduler"] = request.app.state.scheduler.snapshot()
    return _render(request, "sources.html", context)


@router.get("/notifications", response_class=HTMLResponse)
def notifications_page(request: Request) -> HTMLResponse:
    service = request.app.state.notification_service
    context = _base_context(request, "notifications")
    context["notifications"] = service.list_notifications(limit=100)
    context["unread_count"] = service.unread_count()
    return _render(request, "notifications.html", context)


@router.get("/api/notifications/unread-count")
def notifications_unread_count(request: Request) -> dict[str, int]:
    return {"count": request.app.state.notification_service.unread_count()}


@router.post("/notifications/read-all")
def mark_all_notifications_read(request: Request) -> RedirectResponse:
    count = request.app.state.notification_service.mark_all_read()
    message = f"Marked {count} notification(s) as read."
    return RedirectResponse(
        url="/notifications?" + urlencode({"flash": message, "flash_type": "success"}),
        status_code=303,
    )


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(request: Request, notification_id: int) -> RedirectResponse:
    notification = request.app.state.notification_service.mark_read(notification_id)
    if notification is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    return RedirectResponse(url="/notifications", status_code=303)


@router.get("/notifications/{notification_id}/open")
def open_notification(request: Request, notification_id: int) -> RedirectResponse:
    notification = request.app.state.notification_service.mark_read(notification_id)
    if notification is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    return RedirectResponse(
        url=f"/announcements/{notification.announcement_id}",
        status_code=303,
    )


@router.post("/run")
def run_collection(request: Request) -> RedirectResponse:
    settings = request.app.state.settings
    try:
        summary = _collect_service(request).run(
            days=settings.collect_days,
            limit=settings.collect_limit,
        )
        message = summary.flash_message()
        flash_type = "success" if summary.status == "ok" else "error"
    except Exception as exc:
        message = (
            f"Collection failed before completing ({type(exc).__name__}). Check the server log."
        )
        flash_type = "error"
    return RedirectResponse(
        url="/sources?" + urlencode({"flash": message, "flash_type": flash_type}),
        status_code=303,
    )


@router.post("/announcements/{announcement_id}/review")
def submit_review(
    request: Request,
    announcement_id: str,
    action: str = Form(""),
    reviewer: str = Form(""),
    note: str = Form(""),
) -> Response:
    try:
        event = request.app.state.review_service.submit(
            announcement_id,
            action=action,
            reviewer=reviewer,
            note=note,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail="Announcement not found") from exc
    except ReviewError as exc:
        detail = request.app.state.digest_service.get_detail(announcement_id)
        if detail is None:
            raise HTTPException(status_code=404, detail="Announcement not found") from exc
        context = _detail_context(
            request,
            detail,
            review_error=str(exc),
            reviewer_default=reviewer.strip() or "Demo reviewer",
            review_note=note,
        )
        return _render(request, "detail.html", context, status_code=422)

    flash = f"Review recorded: {event.action.value.capitalize()} by {event.reviewer}."
    return RedirectResponse(
        url=(
            f"/announcements/{announcement_id}?"
            + urlencode({"flash": flash, "flash_type": "success"})
        ),
        status_code=303,
    )


def _settings_context(
    request: Request,
    *,
    provider: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    test_result: ConnectionTestResult | None = None,
) -> dict[str, Any]:
    view = request.app.state.llm_config_service.view()
    context = _base_context(request, "settings")
    context.update(
        {
            "view": view,
            "presets": PROVIDER_LIST,
            "form_provider": provider if provider is not None else view.form_provider,
            "form_base_url": base_url if base_url is not None else view.form_base_url,
            "form_model": model if model is not None else view.form_model,
            "test_result": test_result,
        }
    )
    return context


@router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request) -> HTMLResponse:
    return _render(request, "settings.html", _settings_context(request))


@router.post("/settings/test", response_class=HTMLResponse)
def test_llm_settings(
    request: Request,
    provider: str = Form(""),
    base_url: str = Form(""),
    model: str = Form(""),
    api_key: str = Form(""),
) -> Response:
    """Test the connection; save the settings automatically only when the test passes."""
    service = request.app.state.llm_config_service
    result = service.test(
        provider=provider,
        base_url=base_url,
        model=model,
        api_key=api_key,
    )
    if not result.ok:
        context = _settings_context(
            request,
            provider=provider,
            base_url=base_url,
            model=model,
            test_result=result,
        )
        return _render(request, "settings.html", context)
    try:
        service.save(provider=provider, base_url=base_url, model=model, api_key=api_key)
    except LLMConfigError as exc:
        save_failure = ConnectionTestResult(
            ok=False,
            message=f"Connection test passed, but saving the settings failed: {exc}",
        )
        context = _settings_context(
            request,
            provider=provider,
            base_url=base_url,
            model=model,
            test_result=save_failure,
        )
        return _render(request, "settings.html", context)
    request.app.state.collect_service = None
    flash = (
        f"Connection test passed — {result.message} "
        "Settings saved (encrypted); the next collection run will use this provider."
    )
    return RedirectResponse(
        url="/settings?" + urlencode({"flash": flash, "flash_type": "success"}),
        status_code=303,
    )


@router.post("/settings/delete")
def delete_llm_settings(request: Request) -> RedirectResponse:
    request.app.state.llm_config_service.clear()
    request.app.state.collect_service = None
    return RedirectResponse(
        url="/settings?"
        + urlencode(
            {
                "flash": (
                    "Saved LLM settings removed. Environment configuration (.env) applies "
                    "if present."
                ),
                "flash_type": "success",
            }
        ),
        status_code=303,
    )
