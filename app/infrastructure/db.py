"""SQLite connection handling and forward-only schema migrations."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

SCHEMA_VERSION = 5


class SchemaVersionError(RuntimeError):
    """Raised when a database file cannot be used by this code version."""


MIGRATION_1: tuple[str, ...] = (
    """
    CREATE TABLE announcements (
        id TEXT PRIMARY KEY,
        source TEXT NOT NULL,
        external_id TEXT NOT NULL,
        url TEXT NOT NULL,
        title TEXT NOT NULL,
        published_at TEXT,
        first_seen_at TEXT NOT NULL,
        language TEXT NOT NULL,
        doc_type TEXT NOT NULL,
        raw_content TEXT NOT NULL DEFAULT '',
        content_hash TEXT NOT NULL,
        snapshot_hash TEXT NOT NULL,
        metadata_json TEXT NOT NULL DEFAULT '{}',
        UNIQUE (source, external_id)
    )
    """,
    """
    CREATE TABLE analyses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        announcement_id TEXT NOT NULL REFERENCES announcements(id) ON DELETE CASCADE,
        relevant INTEGER NOT NULL,
        relevance_reason TEXT NOT NULL,
        title_en TEXT NOT NULL,
        tldr TEXT NOT NULL,
        what_changed_json TEXT NOT NULL,
        why_it_matters TEXT NOT NULL,
        recommended_action TEXT NOT NULL,
        key_dates_json TEXT NOT NULL,
        business_lines_json TEXT NOT NULL,
        geography TEXT NOT NULL,
        impact TEXT NOT NULL,
        impact_reason TEXT NOT NULL,
        confidence REAL NOT NULL,
        evidence_quotes_json TEXT NOT NULL,
        evidence_basis TEXT NOT NULL,
        model_name TEXT NOT NULL,
        prompt_version TEXT NOT NULL,
        analysis_method TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        announcement_id TEXT NOT NULL REFERENCES announcements(id) ON DELETE CASCADE,
        action TEXT NOT NULL,
        reviewer TEXT NOT NULL,
        note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE source_runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        source TEXT NOT NULL,
        started_at TEXT NOT NULL,
        finished_at TEXT,
        status TEXT NOT NULL,
        fetched_count INTEGER NOT NULL DEFAULT 0,
        new_count INTEGER NOT NULL DEFAULT 0,
        error_message TEXT,
        duration_ms INTEGER
    )
    """,
    "CREATE INDEX idx_announcements_published ON announcements(published_at DESC)",
    "CREATE INDEX idx_announcements_source_published ON announcements(source, published_at DESC)",
    "CREATE INDEX idx_analyses_announcement ON analyses(announcement_id, created_at DESC)",
    "CREATE INDEX idx_reviews_announcement ON reviews(announcement_id, created_at DESC)",
    "CREATE INDEX idx_source_runs_source ON source_runs(source, started_at DESC)",
)

MIGRATION_2: tuple[str, ...] = (
    """
    CREATE TABLE llm_config (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        provider TEXT NOT NULL,
        base_url TEXT NOT NULL,
        model TEXT NOT NULL,
        api_key_encrypted TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
)

MIGRATION_4: tuple[str, ...] = (
    "ALTER TABLE analyses ADD COLUMN regulators_json TEXT NOT NULL DEFAULT '[]'",
    """
    UPDATE analyses
    SET regulators_json = '["' || (
        SELECT source FROM announcements WHERE announcements.id = analyses.announcement_id
    ) || '"]'
    WHERE regulators_json = '[]'
    """,
)

MIGRATION_3: tuple[str, ...] = (
    """
    CREATE TABLE attachments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        announcement_id TEXT NOT NULL REFERENCES announcements(id) ON DELETE CASCADE,
        filename TEXT NOT NULL,
        content_type TEXT NOT NULL,
        storage_path TEXT NOT NULL,
        byte_size INTEGER NOT NULL,
        sha256 TEXT NOT NULL,
        source_url TEXT,
        saved_at TEXT NOT NULL,
        UNIQUE (announcement_id, sha256)
    )
    """,
    "CREATE INDEX idx_attachments_announcement ON attachments(announcement_id, saved_at DESC)",
)

MIGRATION_5: tuple[str, ...] = (
    """
    CREATE TABLE notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        announcement_id TEXT NOT NULL REFERENCES announcements(id) ON DELETE CASCADE,
        analysis_id INTEGER NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
        source TEXT NOT NULL,
        title TEXT NOT NULL,
        impact TEXT NOT NULL,
        message TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        read_at TEXT,
        UNIQUE (announcement_id, analysis_id)
    )
    """,
    "CREATE INDEX idx_notifications_created ON notifications(created_at DESC, id DESC)",
    "CREATE INDEX idx_notifications_unread ON notifications(read_at, created_at DESC)",
)

MIGRATIONS: dict[int, tuple[str, ...]] = {
    1: MIGRATION_1,
    2: MIGRATION_2,
    3: MIGRATION_3,
    4: MIGRATION_4,
    5: MIGRATION_5,
}


def apply_migrations(conn: sqlite3.Connection) -> None:
    """Apply ordered migrations; fail fast on a database from a newer schema."""
    conn.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
    row = conn.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
    current = int(row["value"]) if row is not None else 0
    if current > SCHEMA_VERSION:
        raise SchemaVersionError(
            f"Database schema version {current} is newer than supported version "
            f"{SCHEMA_VERSION}; upgrade the application or use a fresh database file."
        )
    for version in range(current + 1, SCHEMA_VERSION + 1):
        statements = MIGRATIONS.get(version)
        if statements is None:
            raise SchemaVersionError(f"No migration registered for version {version}")
        with conn:
            for statement in statements:
                conn.execute(statement)
            conn.execute(
                "INSERT INTO meta(key, value) VALUES('schema_version', ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (str(version),),
            )


class Database:
    """Small SQLite handle; each operation opens a short-lived connection."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        if str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.path), timeout=10)
        try:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
        finally:
            conn.close()

    def initialize(self) -> None:
        with self.connection() as conn:
            apply_migrations(conn)
