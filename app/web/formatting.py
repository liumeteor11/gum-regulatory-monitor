"""Presentation helpers and Jinja filters (no business rules here)."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from fastapi.templating import Jinja2Templates

from app.domain.models import ReviewStatus
from app.domain.timeutil import format_date, format_datetime_hkt


def impact_label(value: Any) -> str:
    text = value.value if hasattr(value, "value") else str(value)
    return "Needs review" if text == "Unrated" else text


def review_label(status: Any) -> str:
    text = status.value if hasattr(status, "value") else str(status)
    return {
        ReviewStatus.PENDING.value: "Pending review",
        ReviewStatus.APPROVED.value: "Approved",
        ReviewStatus.REJECTED.value: "Rejected",
    }.get(text, text)


def doc_type_label(value: Any) -> str:
    text = value.value if hasattr(value, "value") else str(value)
    return text.replace("_", " ").title()


def digest_url(
    days: int | None = None,
    impact: str | None = None,
    tag: str | None = None,
    q: str | None = None,
) -> str:
    params: list[tuple[str, str]] = []
    if days is not None and int(days) != 30:
        params.append(("days", str(days)))
    if impact:
        params.append(("impact", str(impact)))
    if tag:
        params.append(("tag", str(tag)))
    if q:
        params.append(("q", str(q)))
    return "/" + ("?" + urlencode(params) if params else "")


def archive_url(
    *,
    q: str | None = None,
    source: str | None = None,
    tag: str | None = None,
    impact: str | None = None,
    status: str | None = None,
    hide_ignored: bool = False,
    page: int = 1,
) -> str:
    params: list[tuple[str, str]] = []
    for key, value in (
        ("q", q),
        ("source", source),
        ("tag", tag),
        ("impact", impact),
        ("status", status),
    ):
        if value:
            params.append((key, str(value)))
    if hide_ignored:
        params.append(("hide_ignored", "1"))
    if page and int(page) > 1:
        params.append(("page", str(page)))
    return "/archive" + ("?" + urlencode(params) if params else "")


def register_template_helpers(templates: Jinja2Templates) -> None:
    templates.env.filters["format_date"] = format_date
    templates.env.filters["format_datetime"] = format_datetime_hkt
    templates.env.filters["impact_label"] = impact_label
    templates.env.filters["review_label"] = review_label
    templates.env.filters["doc_type_label"] = doc_type_label
    templates.env.globals["digest_url"] = digest_url
    templates.env.globals["archive_url"] = archive_url
