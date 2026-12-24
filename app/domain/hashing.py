"""Deterministic content and snapshot hashing."""

from __future__ import annotations

import hashlib

from app.domain.text import collapse_whitespace


def normalise_for_hash(text: str) -> str:
    return collapse_whitespace(text or "")


def content_hash(content: str) -> str:
    return hashlib.sha256(normalise_for_hash(content).encode("utf-8")).hexdigest()


def snapshot_hash(title: str, content: str, url: str) -> str:
    payload = "\n".join(
        [normalise_for_hash(title), normalise_for_hash(content), (url or "").strip()]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
