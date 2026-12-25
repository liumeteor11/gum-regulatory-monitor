"""Background scheduler for automatic collection runs inside the web app."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Any

from app.application.collect import CollectionSummary, CollectService
from app.domain.timeutil import HKT, ensure_utc, utc_now

logger = logging.getLogger(__name__)


@dataclass
class SchedulerStatus:
    enabled: bool
    running: bool = False
    interval_minutes: int = 15
    off_hours_interval_minutes: int = 60
    last_started_at: datetime | None = None
    last_finished_at: datetime | None = None
    next_run_at: datetime | None = None
    last_error: str | None = None
    last_summary: dict[str, Any] | None = None

    def copy(self) -> SchedulerStatus:
        summary = dict(self.last_summary) if self.last_summary is not None else None
        return replace(self, last_summary=summary)


def _summary_to_dict(summary: CollectionSummary) -> dict[str, Any]:
    return {
        "status": summary.status,
        "healthy_count": summary.healthy_count,
        "total_sources": len(summary.outcomes),
        "new_count": summary.total_new,
        "updated_count": summary.total_updated,
        "analyzed_count": summary.total_analyzed,
        "sources": [
            {
                "source": outcome.source.value,
                "healthy": outcome.healthy,
                "fetched": outcome.fetched_count,
                "new": outcome.new_count,
                "analyzed": outcome.analyzed_count,
                "error": outcome.error,
            }
            for outcome in summary.outcomes
        ],
    }


class CollectionScheduler:
    """Periodic collection loop.

    Default cadence mirrors the PRD: every ``interval_minutes`` on weekdays
    07:45–20:00 HKT and every ``off_hours_interval_minutes`` otherwise. The web
    app starts it in the FastAPI lifespan; tests can inject a fake collect service.
    """

    def __init__(
        self,
        collect_provider: Callable[[], CollectService],
        *,
        enabled: bool = True,
        interval_minutes: int = 15,
        off_hours_interval_minutes: int = 60,
        run_on_start: bool = True,
        days: int = 90,
        limit: int = 8,
        now_fn: Callable[[], datetime] = utc_now,
        interval_seconds: float | None = None,
    ) -> None:
        self._collect_provider = collect_provider
        self.enabled = enabled
        self.interval_minutes = interval_minutes
        self.off_hours_interval_minutes = off_hours_interval_minutes
        self.run_on_start = run_on_start
        self.days = days
        self.limit = limit
        self.now_fn = now_fn
        self._interval_seconds = interval_seconds
        self._task: asyncio.Task[None] | None = None
        self._stop_event = asyncio.Event()
        self._run_lock = asyncio.Lock()
        self.status = SchedulerStatus(
            enabled=enabled,
            interval_minutes=interval_minutes,
            off_hours_interval_minutes=off_hours_interval_minutes,
        )

    def next_delay_seconds(self, now: datetime | None = None) -> float:
        if self._interval_seconds is not None:
            return self._interval_seconds
        hkt = ensure_utc(now or self.now_fn()).astimezone(HKT)
        minutes = hkt.hour * 60 + hkt.minute
        in_business_window = hkt.weekday() < 5 and (7 * 60 + 45 <= minutes < 20 * 60)
        interval = self.interval_minutes if in_business_window else self.off_hours_interval_minutes
        return float(max(1, interval) * 60)

    async def run_once(self) -> SchedulerStatus:
        if self._run_lock.locked():
            return self.status.copy()
        async with self._run_lock:
            self.status.running = True
            self.status.last_started_at = ensure_utc(self.now_fn())
            self.status.last_error = None
            try:
                service = self._collect_provider()
                summary = await asyncio.to_thread(
                    service.run,
                    days=self.days,
                    limit=self.limit,
                )
                self.status.last_summary = _summary_to_dict(summary)
            except Exception as exc:
                self.status.last_error = f"{type(exc).__name__}: {str(exc)[:240]}"
                logger.exception("Scheduled collection failed")
            finally:
                self.status.running = False
                self.status.last_finished_at = ensure_utc(self.now_fn())
            return self.status.copy()

    async def _loop(self) -> None:
        try:
            if self.run_on_start:
                await self.run_once()
            while not self._stop_event.is_set():
                delay = self.next_delay_seconds()
                now = ensure_utc(self.now_fn())
                self.status.next_run_at = now + timedelta(seconds=delay)
                try:
                    await asyncio.wait_for(self._stop_event.wait(), timeout=delay)
                except TimeoutError:
                    pass
                if self._stop_event.is_set():
                    break
                await self.run_once()
        finally:
            self.status.next_run_at = None

    async def start(self) -> None:
        if not self.enabled or self._task is not None:
            return
        self._stop_event = asyncio.Event()
        self._task = asyncio.create_task(self._loop(), name="gum-collection-scheduler")

    async def stop(self) -> None:
        self._stop_event.set()
        task = self._task
        self._task = None
        if task is None:
            return
        try:
            await asyncio.wait_for(task, timeout=10)
        except (TimeoutError, asyncio.CancelledError):
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        self.status.next_run_at = None

    def snapshot(self) -> SchedulerStatus:
        return self.status.copy()
