"""UTC storage and HKT display helpers."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

HKT = timezone(timedelta(hours=8))


def utc_now() -> datetime:
    return datetime.now(UTC)


def ensure_utc(value: datetime) -> datetime:
    """Attach UTC when a naive datetime arrives; convert aware values to UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def to_hkt(value: datetime) -> datetime:
    return ensure_utc(value).astimezone(HKT)


def format_date(value: datetime | None, fallback: str = "Date not stated") -> str:
    if value is None:
        return fallback
    return to_hkt(value).strftime("%d %b %Y")


def format_datetime_hkt(value: datetime | None, fallback: str = "Date not stated") -> str:
    if value is None:
        return fallback
    return to_hkt(value).strftime("%d %b %Y, %H:%M HKT")


def parse_iso_utc(value: str) -> datetime:
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    return ensure_utc(datetime.fromisoformat(raw))
