"""SQLite repository implementations behind the application ports."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Any

from app.domain.models import (
    AnalysisMethod,
    AnalysisRecord,
    Announcement,
    AttachmentRecord,
    BusinessLine,
    CardView,
    DocType,
    EvidenceBasis,
    Impact,
    KeyDate,
    LLMProvider,
    Notification,
    Regulator,
    ReviewDecision,
    ReviewEvent,
    Source,
    SourceRun,
    SourceRunStatus,
    StoredLLMConfig,
    UpsertOutcome,
)
from app.domain.timeutil import ensure_utc, parse_iso_utc
from app.infrastructure.db import Database


def _dt_to_db(value: datetime | None) -> str | None:
    if value is None:
        return None
    return ensure_utc(value).isoformat()


def _dt_from_db(value: str | None) -> datetime | None:
    if value is None:
        return None
    return parse_iso_utc(value)


def _dt_required(value: str | None) -> datetime:
    if value is None:
        raise ValueError("required timestamp is missing from the database row")
    return parse_iso_utc(value)


def _json_dict(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    parsed: Any = json.loads(value)
    return parsed if isinstance(parsed, dict) else {}


def _json_list(value: str | None) -> list[Any]:
    if not value:
        return []
    parsed: Any = json.loads(value)
    return parsed if isinstance(parsed, list) else []


def _last_row_id(cursor: sqlite3.Cursor) -> int:
    if cursor.lastrowid is None:
        raise RuntimeError("SQLite did not return a row id after insert")
    return int(cursor.lastrowid)


def _announcement_from_row(row: sqlite3.Row, prefix: str = "") -> Announcement:
    return Announcement(
        id=row[f"{prefix}id"],
        source=Source(row[f"{prefix}source"]),
        external_id=row[f"{prefix}external_id"],
        url=row[f"{prefix}url"],
        title=row[f"{prefix}title"],
        published_at=_dt_from_db(row[f"{prefix}published_at"]),
        first_seen_at=_dt_required(row[f"{prefix}first_seen_at"]),
        language=row[f"{prefix}language"],
        doc_type=DocType(row[f"{prefix}doc_type"]),
        raw_content=row[f"{prefix}raw_content"],
        content_hash=row[f"{prefix}content_hash"],
        snapshot_hash=row[f"{prefix}snapshot_hash"],
        metadata=_json_dict(row[f"{prefix}metadata_json"]),
    )


def _analysis_from_row(row: sqlite3.Row, prefix: str = "") -> AnalysisRecord | None:
    analysis_id = row[f"{prefix}id"]
    if analysis_id is None:
        return None
    key_dates = [
        KeyDate.model_validate(item) for item in _json_list(row[f"{prefix}key_dates_json"])
    ]
    business_lines = [
        BusinessLine(item) for item in _json_list(row[f"{prefix}business_lines_json"])
    ]
    regulators = [Regulator(item) for item in _json_list(row[f"{prefix}regulators_json"])]
    return AnalysisRecord(
        id=int(analysis_id),
        announcement_id=row[f"{prefix}announcement_id"],
        relevant=bool(row[f"{prefix}relevant"]),
        relevance_reason=row[f"{prefix}relevance_reason"],
        title_en=row[f"{prefix}title_en"],
        tldr=row[f"{prefix}tldr"],
        what_changed=[str(item) for item in _json_list(row[f"{prefix}what_changed_json"])],
        why_it_matters=row[f"{prefix}why_it_matters"],
        recommended_action=row[f"{prefix}recommended_action"],
        key_dates=key_dates,
        business_lines=business_lines,
        regulators=regulators,
        impact=Impact(row[f"{prefix}impact"]),
        impact_reason=row[f"{prefix}impact_reason"],
        confidence=float(row[f"{prefix}confidence"]),
        evidence_quotes=[str(item) for item in _json_list(row[f"{prefix}evidence_quotes_json"])],
        evidence_basis=EvidenceBasis(row[f"{prefix}evidence_basis"]),
        model_name=row[f"{prefix}model_name"],
        prompt_version=row[f"{prefix}prompt_version"],
        analysis_method=AnalysisMethod(row[f"{prefix}analysis_method"]),
        created_at=_dt_required(row[f"{prefix}created_at"]),
    )


def _review_from_row(row: sqlite3.Row, prefix: str = "") -> ReviewEvent | None:
    review_id = row[f"{prefix}id"]
    if review_id is None:
        return None
    return ReviewEvent(
        id=int(review_id),
        announcement_id=row[f"{prefix}announcement_id"],
        action=ReviewDecision(row[f"{prefix}action"]),
        reviewer=row[f"{prefix}reviewer"],
        note=row[f"{prefix}note"],
        created_at=_dt_required(row[f"{prefix}created_at"]),
    )


def _attachment_from_row(row: sqlite3.Row) -> AttachmentRecord:
    return AttachmentRecord(
        id=int(row["id"]),
        announcement_id=row["announcement_id"],
        filename=row["filename"],
        content_type=row["content_type"],
        storage_path=row["storage_path"],
        byte_size=int(row["byte_size"]),
        sha256=row["sha256"],
        source_url=row["source_url"],
        saved_at=_dt_required(row["saved_at"]),
    )


def _notification_from_row(row: sqlite3.Row) -> Notification:
    return Notification(
        id=int(row["id"]),
        announcement_id=row["announcement_id"],
        analysis_id=int(row["analysis_id"]),
        source=Source(row["source"]),
        title=row["title"],
        impact=Impact(row["impact"]),
        message=row["message"],
        created_at=_dt_required(row["created_at"]),
        read_at=_dt_from_db(row["read_at"]),
    )


def _source_run_from_row(row: sqlite3.Row) -> SourceRun:
    return SourceRun(
        id=int(row["id"]),
        source=Source(row["source"]),
        started_at=_dt_required(row["started_at"]),
        finished_at=_dt_from_db(row["finished_at"]),
        status=SourceRunStatus(row["status"]),
        fetched_count=int(row["fetched_count"]),
        new_count=int(row["new_count"]),
        error_message=row["error_message"],
        duration_ms=row["duration_ms"],
    )


def _legacy_geography(regulators: list[Regulator]) -> str:
    """Populate the legacy NOT NULL geography column; geography is no longer a tag."""
    if Regulator.AMCM in regulators:
        return "Macau"
    if regulators:
        return "Hong Kong"
    return "Unknown"


_CARD_SELECT = """
SELECT
    a.*,
    an.id AS an_id,
    an.announcement_id AS an_announcement_id,
    an.relevant AS an_relevant,
    an.relevance_reason AS an_relevance_reason,
    an.title_en AS an_title_en,
    an.tldr AS an_tldr,
    an.what_changed_json AS an_what_changed_json,
    an.why_it_matters AS an_why_it_matters,
    an.recommended_action AS an_recommended_action,
    an.key_dates_json AS an_key_dates_json,
    an.business_lines_json AS an_business_lines_json,
    an.regulators_json AS an_regulators_json,
    an.impact AS an_impact,
    an.impact_reason AS an_impact_reason,
    an.confidence AS an_confidence,
    an.evidence_quotes_json AS an_evidence_quotes_json,
    an.evidence_basis AS an_evidence_basis,
    an.model_name AS an_model_name,
    an.prompt_version AS an_prompt_version,
    an.analysis_method AS an_analysis_method,
    an.created_at AS an_created_at,
    rv.id AS rv_id,
    rv.announcement_id AS rv_announcement_id,
    rv.action AS rv_action,
    rv.reviewer AS rv_reviewer,
    rv.note AS rv_note,
    rv.created_at AS rv_created_at
FROM announcements a
LEFT JOIN analyses an
    ON an.id = (SELECT MAX(an2.id) FROM analyses an2 WHERE an2.announcement_id = a.id)
LEFT JOIN reviews rv
    ON rv.id = (SELECT MAX(rv2.id) FROM reviews rv2 WHERE rv2.announcement_id = a.id)
"""


class SqliteRepository:
    """Repository implementation; each method uses a short-lived connection."""

    def __init__(self, db: Database) -> None:
        self.db = db

    # ----- announcements -----

    def upsert_announcement(self, announcement: Announcement) -> tuple[UpsertOutcome, Announcement]:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM announcements WHERE source = ? AND external_id = ?",
                (announcement.source.value, announcement.external_id),
            ).fetchone()
            if row is not None:
                existing = _announcement_from_row(row)
                if existing.content_hash == announcement.content_hash:
                    return UpsertOutcome.UNCHANGED, existing
                updated = Announcement(
                    id=existing.id,
                    source=existing.source,
                    external_id=existing.external_id,
                    url=announcement.url,
                    title=announcement.title,
                    published_at=announcement.published_at,
                    first_seen_at=existing.first_seen_at,
                    language=announcement.language,
                    doc_type=announcement.doc_type,
                    raw_content=announcement.raw_content,
                    content_hash=announcement.content_hash,
                    snapshot_hash=announcement.snapshot_hash,
                    metadata=announcement.metadata,
                )
                with conn:
                    conn.execute(
                        """
                        UPDATE announcements
                        SET url = ?, title = ?, published_at = ?, language = ?, doc_type = ?,
                            raw_content = ?, content_hash = ?, snapshot_hash = ?, metadata_json = ?
                        WHERE id = ?
                        """,
                        (
                            updated.url,
                            updated.title,
                            _dt_to_db(updated.published_at),
                            updated.language,
                            updated.doc_type.value,
                            updated.raw_content,
                            updated.content_hash,
                            updated.snapshot_hash,
                            json.dumps(updated.metadata, ensure_ascii=False),
                            updated.id,
                        ),
                    )
                return UpsertOutcome.UPDATED, updated
            with conn:
                conn.execute(
                    """
                    INSERT INTO announcements (
                        id, source, external_id, url, title, published_at, first_seen_at,
                        language, doc_type, raw_content, content_hash, snapshot_hash,
                        metadata_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        announcement.id,
                        announcement.source.value,
                        announcement.external_id,
                        announcement.url,
                        announcement.title,
                        _dt_to_db(announcement.published_at),
                        _dt_to_db(announcement.first_seen_at),
                        announcement.language,
                        announcement.doc_type.value,
                        announcement.raw_content,
                        announcement.content_hash,
                        announcement.snapshot_hash,
                        json.dumps(announcement.metadata, ensure_ascii=False),
                    ),
                )
            return UpsertOutcome.CREATED, announcement

    # ----- analyses -----

    def add_analysis(self, record: AnalysisRecord) -> AnalysisRecord:
        with self.db.connection() as conn:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO analyses (
                        announcement_id, relevant, relevance_reason, title_en, tldr,
                        what_changed_json, why_it_matters, recommended_action, key_dates_json,
                        business_lines_json, regulators_json, geography, impact, impact_reason,
                        confidence, evidence_quotes_json, evidence_basis, model_name,
                        prompt_version, analysis_method, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record.announcement_id,
                        int(record.relevant),
                        record.relevance_reason,
                        record.title_en,
                        record.tldr,
                        json.dumps(record.what_changed, ensure_ascii=False),
                        record.why_it_matters,
                        record.recommended_action,
                        json.dumps(
                            [item.model_dump() for item in record.key_dates], ensure_ascii=False
                        ),
                        json.dumps(
                            [line.value for line in record.business_lines], ensure_ascii=False
                        ),
                        json.dumps(
                            [regulator.value for regulator in record.regulators],
                            ensure_ascii=False,
                        ),
                        _legacy_geography(record.regulators),
                        record.impact.value,
                        record.impact_reason,
                        record.confidence,
                        json.dumps(record.evidence_quotes, ensure_ascii=False),
                        record.evidence_basis.value,
                        record.model_name,
                        record.prompt_version,
                        record.analysis_method.value,
                        _dt_to_db(record.created_at),
                    ),
                )
                new_id = _last_row_id(cursor)
            return record.model_copy(update={"id": new_id})

    def get_latest_analysis(self, announcement_id: str) -> AnalysisRecord | None:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT * FROM analyses
                WHERE announcement_id = ?
                ORDER BY created_at DESC, id DESC
                LIMIT 1
                """,
                (announcement_id,),
            ).fetchone()
        return _analysis_from_row(row) if row is not None else None

    # ----- reviews -----

    def add_review(self, event: ReviewEvent) -> ReviewEvent:
        with self.db.connection() as conn:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO reviews (announcement_id, action, reviewer, note, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        event.announcement_id,
                        event.action.value,
                        event.reviewer,
                        event.note,
                        _dt_to_db(event.created_at),
                    ),
                )
                new_id = _last_row_id(cursor)
        return event.model_copy(update={"id": new_id})

    def list_reviews(self, announcement_id: str) -> list[ReviewEvent]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM reviews
                WHERE announcement_id = ?
                ORDER BY created_at DESC, id DESC
                """,
                (announcement_id,),
            ).fetchall()
        result: list[ReviewEvent] = []
        for row in rows:
            review = _review_from_row(row)
            if review is not None:
                result.append(review)
        return result

    # ----- card views -----

    def get_card(self, announcement_id: str) -> CardView | None:
        with self.db.connection() as conn:
            row = conn.execute(
                _CARD_SELECT + " WHERE a.id = ?",
                (announcement_id,),
            ).fetchone()
        if row is None:
            return None
        return CardView(
            announcement=_announcement_from_row(row),
            analysis=_analysis_from_row(row, prefix="an_"),
            latest_review=_review_from_row(row, prefix="rv_"),
        )

    def list_cards(self) -> list[CardView]:
        with self.db.connection() as conn:
            rows = conn.execute(
                _CARD_SELECT + " ORDER BY COALESCE(a.published_at, a.first_seen_at) DESC, a.id DESC"
            ).fetchall()
        cards: list[CardView] = []
        for row in rows:
            cards.append(
                CardView(
                    announcement=_announcement_from_row(row),
                    analysis=_analysis_from_row(row, prefix="an_"),
                    latest_review=_review_from_row(row, prefix="rv_"),
                )
            )
        return cards

    # ----- in-app notifications -----

    def add_notification(self, notification: Notification) -> Notification:
        with self.db.connection() as conn:
            existing = conn.execute(
                """
                SELECT * FROM notifications
                WHERE announcement_id = ? AND analysis_id = ?
                """,
                (notification.announcement_id, notification.analysis_id),
            ).fetchone()
            if existing is not None:
                return _notification_from_row(existing)
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO notifications (
                        announcement_id, analysis_id, source, title, impact, message,
                        created_at, read_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        notification.announcement_id,
                        notification.analysis_id,
                        notification.source.value,
                        notification.title,
                        notification.impact.value,
                        notification.message,
                        _dt_to_db(notification.created_at),
                        _dt_to_db(notification.read_at),
                    ),
                )
                new_id = _last_row_id(cursor)
        return notification.model_copy(update={"id": new_id})

    def get_notification(self, notification_id: int) -> Notification | None:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM notifications WHERE id = ?",
                (notification_id,),
            ).fetchone()
        return _notification_from_row(row) if row is not None else None

    def list_notifications(
        self, *, limit: int = 100, unread_only: bool = False
    ) -> list[Notification]:
        query = "SELECT * FROM notifications"
        if unread_only:
            query += " WHERE read_at IS NULL"
        query += " ORDER BY created_at DESC, id DESC LIMIT ?"
        with self.db.connection() as conn:
            rows = conn.execute(query, (max(1, limit),)).fetchall()
        return [_notification_from_row(row) for row in rows]

    def unread_notification_count(self) -> int:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS count FROM notifications WHERE read_at IS NULL"
            ).fetchone()
        return int(row["count"]) if row is not None else 0

    def mark_notification_read(self, notification_id: int, read_at: datetime) -> bool:
        with self.db.connection() as conn:
            with conn:
                cursor = conn.execute(
                    """
                    UPDATE notifications
                    SET read_at = COALESCE(read_at, ?)
                    WHERE id = ?
                    """,
                    (_dt_to_db(read_at), notification_id),
                )
        return cursor.rowcount > 0

    def mark_all_notifications_read(self, read_at: datetime) -> int:
        with self.db.connection() as conn:
            with conn:
                cursor = conn.execute(
                    "UPDATE notifications SET read_at = ? WHERE read_at IS NULL",
                    (_dt_to_db(read_at),),
                )
        return int(cursor.rowcount)

    # ----- source runs -----

    def add_source_run(self, run: SourceRun) -> SourceRun:
        with self.db.connection() as conn:
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO source_runs (
                        source, started_at, finished_at, status, fetched_count, new_count,
                        error_message, duration_ms
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        run.source.value,
                        _dt_to_db(run.started_at),
                        _dt_to_db(run.finished_at),
                        run.status.value,
                        run.fetched_count,
                        run.new_count,
                        run.error_message,
                        run.duration_ms,
                    ),
                )
                new_id = _last_row_id(cursor)
        return run.model_copy(update={"id": new_id})

    def list_source_runs(self, limit: int = 20) -> list[SourceRun]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM source_runs
                ORDER BY started_at DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [_source_run_from_row(row) for row in rows]

    def latest_source_run(self, source: Source) -> SourceRun | None:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT * FROM source_runs
                WHERE source = ?
                ORDER BY started_at DESC, id DESC
                LIMIT 1
                """,
                (source.value,),
            ).fetchone()
        return _source_run_from_row(row) if row is not None else None

    # ----- attachments -----

    def add_attachment(self, record: AttachmentRecord) -> AttachmentRecord:
        with self.db.connection() as conn:
            existing = conn.execute(
                """
                SELECT * FROM attachments
                WHERE announcement_id = ? AND sha256 = ?
                """,
                (record.announcement_id, record.sha256),
            ).fetchone()
            if existing is not None:
                return _attachment_from_row(existing)
            with conn:
                cursor = conn.execute(
                    """
                    INSERT INTO attachments (
                        announcement_id, filename, content_type, storage_path,
                        byte_size, sha256, source_url, saved_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        record.announcement_id,
                        record.filename,
                        record.content_type,
                        record.storage_path,
                        record.byte_size,
                        record.sha256,
                        record.source_url,
                        _dt_to_db(record.saved_at),
                    ),
                )
                new_id = _last_row_id(cursor)
        return record.model_copy(update={"id": new_id})

    def list_attachments(self, announcement_id: str) -> list[AttachmentRecord]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM attachments
                WHERE announcement_id = ?
                ORDER BY saved_at DESC, id DESC
                """,
                (announcement_id,),
            ).fetchall()
        return [_attachment_from_row(row) for row in rows]

    def get_attachment(self, attachment_id: int) -> AttachmentRecord | None:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM attachments WHERE id = ?",
                (attachment_id,),
            ).fetchone()
        return _attachment_from_row(row) if row is not None else None

    # ----- encrypted LLM configuration -----

    def get_llm_config(self) -> StoredLLMConfig | None:
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM llm_config WHERE id = 1").fetchone()
        if row is None:
            return None
        return StoredLLMConfig(
            provider=LLMProvider(row["provider"]),
            base_url=row["base_url"],
            model=row["model"],
            api_key_encrypted=row["api_key_encrypted"],
            updated_at=_dt_required(row["updated_at"]),
        )

    def save_llm_config(self, config: StoredLLMConfig) -> StoredLLMConfig:
        with self.db.connection() as conn:
            with conn:
                conn.execute(
                    """
                    INSERT INTO llm_config (
                        id, provider, base_url, model, api_key_encrypted, updated_at
                    )
                    VALUES (1, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        provider = excluded.provider,
                        base_url = excluded.base_url,
                        model = excluded.model,
                        api_key_encrypted = excluded.api_key_encrypted,
                        updated_at = excluded.updated_at
                    """,
                    (
                        config.provider.value,
                        config.base_url,
                        config.model,
                        config.api_key_encrypted,
                        _dt_to_db(config.updated_at),
                    ),
                )
        return config

    def delete_llm_config(self) -> None:
        with self.db.connection() as conn:
            with conn:
                conn.execute("DELETE FROM llm_config WHERE id = 1")
