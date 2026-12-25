"""Full-text and PDF attachment storage: store safety, repo dedupe, pipeline, web download."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.application.collect import CollectService
from app.application.digest import DigestService
from app.config import Settings
from app.domain.models import (
    AnalysisResult,
    AttachmentRecord,
    DocType,
    RawAnnouncement,
    RawAttachment,
    Source,
)
from app.infrastructure.attachments import AttachmentStore
from app.infrastructure.db import Database
from app.infrastructure.repositories import SqliteRepository
from app.main import create_app
from tests.factories import make_analysis_record, make_analysis_result, make_announcement

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=UTC)
PDF_BYTES = b"%PDF-1.4 fake circular bytes"


def test_attachment_store_saves_safely_and_resolves_within_root(tmp_path: Path) -> None:
    store = AttachmentStore(tmp_path / "attachments")
    raw = RawAttachment(
        filename="../../evil/Circular 2026.pdf",
        content_type="application/pdf",
        data=PDF_BYTES,
        source_url="https://example.org/circular.pdf",
    )
    record = store.save("ann-1", raw, source_url="https://example.org/item", saved_at=NOW)
    assert record.announcement_id == "ann-1"
    assert record.filename == "Circular 2026.pdf"
    assert record.content_type == "application/pdf"
    assert record.byte_size == len(PDF_BYTES)
    assert len(record.sha256) == 64
    assert record.storage_path.startswith("ann-1/")
    assert ".." not in record.storage_path
    stored = store.resolve(record.storage_path)
    assert stored is not None
    assert stored.read_bytes() == PDF_BYTES
    # Paths outside the root are never resolved.
    assert store.resolve("../outside.pdf") is None
    assert store.resolve("ann-1/missing.pdf") is None


def test_attachment_store_rejects_empty_data(tmp_path: Path) -> None:
    store = AttachmentStore(tmp_path / "attachments")
    raw = RawAttachment(filename="empty.pdf", data=b"")
    with pytest.raises(ValueError, match="empty attachment"):
        store.save("ann-1", raw, source_url="https://example.org", saved_at=NOW)


def test_repository_attachment_dedupe_and_lookup(tmp_path: Path) -> None:
    db = Database(tmp_path / "app.db")
    db.initialize()
    repo = SqliteRepository(db)
    _, ann = repo.upsert_announcement(make_announcement(external_id="ann-att"))
    first = AttachmentRecord(
        announcement_id=ann.id,
        filename="cir.pdf",
        content_type="application/pdf",
        storage_path=f"{ann.id}/abc_cir.pdf",
        byte_size=123,
        sha256="a" * 64,
        source_url="https://example.org/cir.pdf",
        saved_at=NOW,
    )
    saved = repo.add_attachment(first)
    assert saved.id is not None
    duplicate = repo.add_attachment(first.model_copy(update={"id": None}))
    assert duplicate.id == saved.id
    assert len(repo.list_attachments(ann.id)) == 1
    loaded = repo.get_attachment(saved.id)
    assert loaded is not None
    assert loaded.filename == "cir.pdf"
    assert loaded.storage_path == first.storage_path
    assert repo.get_attachment(99999) is None


class _FakeAdapter:
    def __init__(self, item: RawAnnouncement) -> None:
        self.source = Source.MPFA
        self.watch_url = "https://example.org/watch"
        self.item = item

    def fetch(self, limit: int, days: int, now: datetime | None = None) -> list[RawAnnouncement]:
        return [self.item]


class _FakeAnalyzer:
    mode = "fake"

    def analyze(self, announcement: object) -> AnalysisResult:
        return make_analysis_result()


def test_pipeline_saves_full_text_and_pdf_attachment_idempotently(tmp_path: Path) -> None:
    db = Database(tmp_path / "app.db")
    db.initialize()
    repo = SqliteRepository(db)
    long_content = "Registered intermediaries must review access controls. " + "A" * 15_000
    raw = RawAnnouncement(
        source=Source.MPFA,
        external_id="mpfa-pdf",
        url="https://www.mpfa.org.hk/cir.pdf",
        title="MPFA circular with PDF",
        published_at=NOW,
        doc_type=DocType.CIRCULAR,
        content=long_content,
        attachments=[
            RawAttachment(filename="cir.pdf", content_type="application/pdf", data=PDF_BYTES)
        ],
    )
    store = AttachmentStore(tmp_path / "attachments")
    service = CollectService(
        repository=repo,
        adapters=[_FakeAdapter(raw)],
        analyzer=_FakeAnalyzer(),
        attachments=store,
        now_fn=lambda: NOW,
    )
    first = service.run(days=90, limit=8)
    second = service.run(days=90, limit=8)
    assert first.total_new == 1
    assert second.total_new == 0

    cards = repo.list_cards()
    assert len(cards) == 1
    card = cards[0]
    # Full body text is stored (no 12k truncation).
    assert card.announcement.raw_content == long_content
    assert len(card.announcement.raw_content) > 12_000
    attachments = repo.list_attachments(card.announcement.id)
    assert len(attachments) == 1
    att = attachments[0]
    assert att.filename == "cir.pdf"
    assert att.byte_size == len(PDF_BYTES)
    path = store.resolve(att.storage_path)
    assert path is not None and path.read_bytes() == PDF_BYTES

    detail = DigestService(repo).get_detail(card.announcement.id)
    assert detail is not None
    assert len(detail.attachments) == 1


def test_web_detail_lists_attachment_and_downloads_pdf(tmp_path: Path) -> None:
    settings = Settings(
        database_path=tmp_path / "app.db",
        secret_key_path=tmp_path / ".secret_key",
        attachments_dir=tmp_path / "attachments",
    )
    db = Database(settings.database_path)
    db.initialize()
    repo = SqliteRepository(db)
    _, stored = repo.upsert_announcement(
        make_announcement(source=Source.MPFA, external_id="mpfa-web", title="MPFA PDF circular")
    )
    repo.add_analysis(make_analysis_record(stored.id))
    raw = RawAttachment(filename="cir-20261130-e.pdf", data=PDF_BYTES)
    store = AttachmentStore(settings.attachments_dir)
    record = store.save(stored.id, raw, source_url=stored.url, saved_at=NOW)
    saved = repo.add_attachment(record)
    assert saved.id is not None

    app = create_app(settings, repository=repo, now_fn=lambda: NOW)
    with TestClient(app) as client:
        detail = client.get(f"/announcements/{stored.id}")
        assert detail.status_code == 200
        assert "Saved original files" in detail.text
        assert "cir-20261130-e.pdf" in detail.text
        assert "Full extracted text saved" in detail.text
        assert f'href="/attachments/{saved.id}"' in detail.text

        download = client.get(f"/attachments/{saved.id}")
        assert download.status_code == 200
        assert download.content == PDF_BYTES
        assert download.headers["content-type"].startswith("application/pdf")
        assert "inline" in download.headers["content-disposition"]

        missing = client.get("/attachments/99999")
        assert missing.status_code == 404

        # IA-style items have no attachment/full text and say so explicitly.
        _, ia_stored = repo.upsert_announcement(
            make_announcement(
                source=Source.IA,
                external_id="ia-web",
                title="IA headline",
                content="",
            )
        )
        repo.add_analysis(make_analysis_record(ia_stored.id))
        ia_detail = client.get(f"/announcements/{ia_stored.id}")
        assert ia_detail.status_code == 200
        assert "No full text or PDF is available from the IA source" in ia_detail.text
