"""Local attachment store for original source PDFs and other binary evidence."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path

from app.domain.models import AttachmentRecord, RawAttachment

_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _safe_part(value: str, fallback: str, limit: int) -> str:
    cleaned = _SAFE_RE.sub("_", (value or "").strip()).strip("._")
    return cleaned[:limit] or fallback


class AttachmentStore:
    """Write attachments under one root using deterministic, traversal-safe paths."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)

    def save(
        self,
        announcement_id: str,
        attachment: RawAttachment,
        *,
        source_url: str,
        saved_at: datetime,
    ) -> AttachmentRecord:
        data = attachment.data or b""
        if not data:
            raise ValueError("Cannot save an empty attachment.")
        digest = hashlib.sha256(data).hexdigest()
        folder = _safe_part(announcement_id, "item", 80)
        original_name = Path(attachment.filename or "attachment.pdf").name
        safe_name = _safe_part(original_name, "attachment.pdf", 120)
        relative = Path(folder) / f"{digest[:12]}_{safe_name}"
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return AttachmentRecord(
            announcement_id=announcement_id,
            filename=original_name,
            content_type=attachment.content_type or "application/octet-stream",
            storage_path=relative.as_posix(),
            byte_size=len(data),
            sha256=digest,
            source_url=attachment.source_url or source_url,
            saved_at=saved_at,
        )

    def resolve(self, storage_path: str) -> Path | None:
        """Return the file path only if it stays inside the attachments root."""
        root = self.root.resolve()
        candidate = (root / storage_path).resolve()
        if not candidate.is_relative_to(root) or not candidate.is_file():
            return None
        return candidate
