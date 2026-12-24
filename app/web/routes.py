"""HTML routes for the digest, card detail, archive, sources and review actions."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, Response

from app.application.digest import render_markdown

router = APIRouter()


def parse_days(raw: str | None, default: int = 30) -> int:
    if raw is None or not str(raw).strip():
        return default
    try:
        value = int(str(raw).strip())
    except ValueError:
        return default
    return max(1, min(value, 365))


def _base_context(request: Request, active_page: str) -> dict[str, Any]:
    settings = request.app.state.settings
    flash_type = request.query_params.get("flash_type", "info")
    if flash_type not in {"info", "success", "error"}:
        flash_type = "info"
    return {
        "active_page": active_page,
        "flash_message": request.query_params.get("flash"),
        "flash_type": flash_type,
        "mode_llm": settings.llm_enabled,
        "mode_label": "LLM analysis" if settings.llm_enabled else "Heuristic mode",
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
    card = detail.card
    context = _base_context(request, "")
    context.update(
        {
            "detail": detail,
            "card": card,
            "analysis": card.analysis,
            "announcement": card.announcement,
            "reviews": detail.reviews,
            "review_error": None,
            "reviewer_default": "Demo reviewer",
        }
    )
    return _render(request, "detail.html", context)
