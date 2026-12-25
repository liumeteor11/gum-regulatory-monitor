"""In-app notifications, collection callback and background scheduler tests."""

from __future__ import annotations

import asyncio
import time
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.application.collect import CollectionSummary, CollectService, SourceOutcome
from app.application.notifications import NotificationService
from app.application.scheduler import CollectionScheduler
from app.config import Settings
from app.domain.models import (
    AnalysisResult,
    Announcement,
    DocType,
    Impact,
    RawAnnouncement,
    Source,
    SourceRunStatus,
)
from app.infrastructure.db import Database
from app.infrastructure.repositories import SqliteRepository
from app.main import create_app
from tests.factories import (
    DEFAULT_CONTENT,
    DEFAULT_TITLE,
    make_analysis_record,
    make_analysis_result,
    make_announcement,
)

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=UTC)
HKT = timezone(timedelta(hours=8))


def make_repo(tmp_path: Path) -> SqliteRepository:
    db = Database(tmp_path / "notify.db")
    db.initialize()
    return SqliteRepository(db)


def seed_analysed(repo: SqliteRepository, external_id: str = "ext-1") -> tuple[str, int]:
    ann = make_announcement(external_id=external_id)
    _, stored = repo.upsert_announcement(ann)
    analysis = repo.add_analysis(make_analysis_record(stored.id, created_at=NOW))
    assert analysis.id is not None
    return stored.id, analysis.id


def test_notification_service_creates_dedupes_and_marks_read(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    service = NotificationService(repo, now_fn=lambda: NOW)
    ann_id, analysis_id = seed_analysed(repo)
    announcement = repo.get_card(ann_id).announcement  # type: ignore[union-attr]
    analysis = repo.get_latest_analysis(ann_id)
    assert analysis is not None

    first = service.notify_analysis(announcement, analysis)
    assert first is not None
    assert first.title == DEFAULT_TITLE
    assert first.impact == Impact.HIGH
    assert service.unread_count() == 1
    duplicate = service.notify_analysis(announcement, analysis)
    assert duplicate is not None and duplicate.id == first.id
    assert service.unread_count() == 1

    items = service.list_notifications()
    assert len(items) == 1 and not items[0].is_read
    read = service.mark_read(first.id or 0)
    assert read is not None and read.is_read
    assert service.unread_count() == 0
    assert service.mark_read(999999) is None


def test_notification_service_skips_ignored_analysis(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    ann = make_announcement(external_id="ignored-1")
    _, stored = repo.upsert_announcement(ann)
    analysis = repo.add_analysis(
        make_analysis_record(
            stored.id,
            relevant=False,
            impact=Impact.IGNORE,
            business_lines=[],
            regulators=[],
            what_changed=[],
            evidence_quotes=[],
        )
    )
    service = NotificationService(repo)
    assert service.notify_analysis(stored, analysis) is None
    assert service.unread_count() == 0


def test_mark_all_read(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    service = NotificationService(repo, now_fn=lambda: NOW)
    for index in range(2):
        ann_id, _ = seed_analysed(repo, external_id=f"ext-{index}")
        announcement = repo.get_card(ann_id).announcement  # type: ignore[union-attr]
        analysis = repo.get_latest_analysis(ann_id)
        assert analysis is not None
        service.notify_analysis(announcement, analysis)
    assert service.unread_count() == 2
    assert service.mark_all_read() == 2
    assert service.unread_count() == 0


class OneItemAdapter:
    def __init__(self, source: Source, external_id: str, content: str) -> None:
        self.source = source
        self.watch_url = "https://example.org/watch"
        self.external_id = external_id
        self.content = content
        self.calls = 0

    def fetch(self, limit: int, days: int, now: datetime | None = None) -> list[RawAnnouncement]:
        self.calls += 1
        return [
            RawAnnouncement(
                source=self.source,
                external_id=self.external_id,
                url=f"https://example.org/{self.external_id}",
                title=DEFAULT_TITLE,
                published_at=NOW,
                language="en",
                doc_type=DocType.CIRCULAR,
                content=self.content,
            )
        ]


class FixedAnalyzer:
    mode = "fake"

    def __init__(self, relevant: bool = True) -> None:
        self.relevant = relevant
        self.calls = 0

    def analyze(self, announcement: Announcement) -> AnalysisResult:
        self.calls += 1
        if self.relevant:
            return make_analysis_result()
        return make_analysis_result(
            relevant=False,
            impact=Impact.IGNORE,
            impact_reason="Ignore — outside scope.",
            business_lines=[],
            regulators=[],
            what_changed=[],
            evidence_quotes=[],
        )


def test_collection_callback_notifies_only_new_or_changed_items(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    notifications = NotificationService(repo, now_fn=lambda: NOW)
    adapter = OneItemAdapter(Source.MPFA, "ext-1", DEFAULT_CONTENT)
    service = CollectService(
        repository=repo,
        adapters=[adapter],
        analyzer=FixedAnalyzer(),
        now_fn=lambda: NOW,
        on_new_analysis=notifications.notify_analysis,
    )
    first = service.run(days=90, limit=8)
    assert first.total_new == 1
    assert notifications.unread_count() == 1

    unchanged = service.run(days=90, limit=8)
    assert unchanged.total_new == 0 and unchanged.total_analyzed == 0
    assert notifications.unread_count() == 1

    adapter.content = DEFAULT_CONTENT + " Updated detail."
    changed = service.run(days=90, limit=8)
    assert changed.total_updated == 1
    assert notifications.unread_count() == 2

    # An ignored analysis creates no notification.
    ignored_repo = make_repo(tmp_path / "ignored")
    ignored_notifications = NotificationService(ignored_repo)
    ignored_service = CollectService(
        repository=ignored_repo,
        adapters=[OneItemAdapter(Source.SFC, "sfc-1", "Body")],
        analyzer=FixedAnalyzer(relevant=False),
        now_fn=lambda: NOW,
        on_new_analysis=ignored_notifications.notify_analysis,
    )
    ignored_service.run(days=90, limit=8)
    assert ignored_notifications.unread_count() == 0


def make_summary(new: int = 1) -> CollectionSummary:
    return CollectionSummary(
        outcomes=[
            SourceOutcome(
                source=Source.MPFA,
                status=SourceRunStatus.OK,
                fetched_count=max(new, 1),
                new_count=new,
                updated_count=0,
                analyzed_count=new,
                duration_ms=12,
            )
        ],
        started_at=NOW,
        finished_at=NOW,
    )


class FakeCollect:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.calls: list[dict[str, Any]] = []

    def run(self, **kwargs: Any) -> CollectionSummary:
        self.calls.append(dict(kwargs))
        if self.error is not None:
            raise self.error
        return make_summary(new=1)


def test_scheduler_uses_weekday_and_off_hours_cadence() -> None:
    fake = FakeCollect()
    scheduler = CollectionScheduler(
        lambda: fake, interval_minutes=15, off_hours_interval_minutes=60
    )

    monday_10_hkt = datetime(2026, 12, 21, 10, 0, tzinfo=HKT)
    monday_0744_hkt = datetime(2026, 12, 21, 7, 44, tzinfo=HKT)
    monday_0745_hkt = datetime(2026, 12, 21, 7, 45, tzinfo=HKT)
    monday_20_hkt = datetime(2026, 12, 21, 20, 0, tzinfo=HKT)
    saturday_noon_hkt = datetime(2026, 12, 26, 12, 0, tzinfo=HKT)
    assert scheduler.next_delay_seconds(monday_10_hkt) == 900
    assert scheduler.next_delay_seconds(monday_0744_hkt) == 3600
    assert scheduler.next_delay_seconds(monday_0745_hkt) == 900
    assert scheduler.next_delay_seconds(monday_20_hkt) == 3600
    assert scheduler.next_delay_seconds(saturday_noon_hkt) == 3600


def test_scheduler_run_once_updates_status_and_records_errors() -> None:
    fake = FakeCollect()
    scheduler = CollectionScheduler(lambda: fake, days=30, limit=3, now_fn=lambda: NOW)
    status = asyncio.run(scheduler.run_once())
    assert status.running is False
    assert status.last_started_at == NOW
    assert status.last_finished_at == NOW
    assert status.last_error is None
    assert status.last_summary is not None
    assert status.last_summary["new_count"] == 1
    assert fake.calls == [{"days": 30, "limit": 3}]

    failing = CollectionScheduler(lambda: FakeCollect(error=RuntimeError("boom")))
    status = asyncio.run(failing.run_once())
    assert status.last_error is not None and "RuntimeError: boom" in status.last_error


def test_scheduler_loop_runs_and_stops_cleanly() -> None:
    fake = FakeCollect()

    async def scenario() -> int:
        scheduler = CollectionScheduler(
            lambda: fake,
            interval_seconds=0.02,
            run_on_start=True,
            days=90,
            limit=8,
            now_fn=lambda: NOW,
        )
        await scheduler.start()
        for _ in range(100):
            if len(fake.calls) >= 2:
                break
            await asyncio.sleep(0.02)
        await scheduler.stop()
        return len(fake.calls)

    assert asyncio.run(scenario()) >= 2


def test_scheduler_lifespan_starts_in_app(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    fake = FakeCollect()

    class FakeCollectService:
        def run(self, **kwargs: Any) -> CollectionSummary:
            return fake.run(**kwargs)

    settings = Settings(
        database_path=tmp_path / "notify.db",
        scheduler_enabled=True,
        scheduler_run_on_start=True,
        scheduler_interval_minutes=60,
        scheduler_off_hours_interval_minutes=60,
        collect_days=30,
        collect_limit=3,
    )
    app = create_app(
        settings,
        repository=repo,
        collect_service=FakeCollectService(),  # type: ignore[arg-type]
        now_fn=lambda: NOW,
    )
    with TestClient(app) as client:
        for _ in range(100):
            if fake.calls and app.state.scheduler.status.last_finished_at is not None:
                break
            time.sleep(0.02)
        assert fake.calls == [{"days": 30, "limit": 3}]
        assert app.state.scheduler.status.last_finished_at == NOW
        assert client.get("/healthz").status_code == 200
    assert app.state.scheduler.status.next_run_at is None


def test_notification_routes_and_unread_badge(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    ann_id, analysis_id = seed_analysed(repo)
    announcement = repo.get_card(ann_id).announcement  # type: ignore[union-attr]
    analysis = repo.get_latest_analysis(ann_id)
    assert analysis is not None
    notification = NotificationService(repo, now_fn=lambda: NOW).notify_analysis(
        announcement, analysis
    )
    assert notification is not None and notification.id is not None
    second_ann_id, _ = seed_analysed(repo, external_id="ext-2")
    second_announcement = repo.get_card(second_ann_id).announcement  # type: ignore[union-attr]
    second_analysis = repo.get_latest_analysis(second_ann_id)
    assert second_analysis is not None
    NotificationService(repo, now_fn=lambda: NOW).notify_analysis(
        second_announcement, second_analysis
    )

    settings = Settings(database_path=tmp_path / "notify.db")
    app = create_app(settings, repository=repo, now_fn=lambda: NOW)
    with TestClient(app) as client:
        response = client.get("/notifications")
        assert response.status_code == 200
        assert "Notifications" in response.text
        assert DEFAULT_TITLE in response.text
        assert "2 unread" in response.text
        assert "Mark all as read" in response.text
        assert "Notifications" in client.get("/").text
        assert client.get("/api/notifications/unread-count").json() == {"count": 2}

        opened = client.get(f"/notifications/{notification.id}/open", follow_redirects=False)
        assert opened.status_code == 303
        assert opened.headers["location"] == f"/announcements/{ann_id}"
        assert client.get("/api/notifications/unread-count").json() == {"count": 1}

        marked = client.post(f"/notifications/{notification.id}/read", follow_redirects=False)
        assert marked.status_code == 303

        all_read = client.post("/notifications/read-all", follow_redirects=True)
        assert all_read.status_code == 200
        assert "Marked 1 notification(s) as read." in all_read.text
        assert client.get("/api/notifications/unread-count").json() == {"count": 0}

        assert client.get("/notifications/99999/open").status_code == 404
        assert client.post("/notifications/99999/read").status_code == 404


def test_collect_service_without_callback_still_works(tmp_path: Path) -> None:
    repo = make_repo(tmp_path)
    adapter = OneItemAdapter(Source.MPFA, "no-callback", DEFAULT_CONTENT)
    service = CollectService(
        repository=repo,
        adapters=[adapter],
        analyzer=FixedAnalyzer(),
        now_fn=lambda: NOW,
    )
    summary = service.run(days=90, limit=8)
    assert summary.total_new == 1
    assert repo.unread_notification_count() == 0


def test_settings_scheduler_defaults_and_env_overrides(monkeypatch: Any) -> None:
    monkeypatch.delenv("SCHEDULER_ENABLED", raising=False)
    monkeypatch.delenv("SCHEDULER_INTERVAL_MINUTES", raising=False)
    monkeypatch.delenv("SCHEDULER_OFF_HOURS_INTERVAL_MINUTES", raising=False)
    monkeypatch.delenv("SCHEDULER_RUN_ON_START", raising=False)
    monkeypatch.setenv("APP_ENV", "development")
    settings = Settings.from_env()
    assert settings.scheduler_enabled is True
    assert settings.scheduler_interval_minutes == 15
    assert settings.scheduler_off_hours_interval_minutes == 60
    assert settings.scheduler_run_on_start is True

    monkeypatch.setenv("APP_ENV", "test")
    assert Settings.from_env().scheduler_enabled is False

    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("SCHEDULER_ENABLED", "false")
    assert Settings.from_env().scheduler_enabled is False
    monkeypatch.setenv("SCHEDULER_ENABLED", "1")
    monkeypatch.setenv("SCHEDULER_INTERVAL_MINUTES", "5")
    monkeypatch.setenv("SCHEDULER_OFF_HOURS_INTERVAL_MINUTES", "30")
    monkeypatch.setenv("SCHEDULER_RUN_ON_START", "0")
    overridden = Settings.from_env()
    assert overridden.scheduler_enabled is True
    assert overridden.scheduler_interval_minutes == 5
    assert overridden.scheduler_off_hours_interval_minutes == 30
    assert overridden.scheduler_run_on_start is False
