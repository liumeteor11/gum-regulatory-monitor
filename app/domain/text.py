"""Text normalisation and counting helpers shared by rules and validators."""

from __future__ import annotations

import re
import unicodedata

_WS_RE = re.compile(r"[\s\u3000]+")
_APOSTROPHE_RE = re.compile(r"['’`]")
_NON_WORD_RE = re.compile(r"[^\w\s\u4e00-\u9fff]")


def collapse_whitespace(text: str) -> str:
    """Collapse all runs of whitespace (including full-width space) to one space."""
    return _WS_RE.sub(" ", text or "").strip()


def normalise_for_match(text: str) -> str:
    """Normalise text for verbatim-quote checks.

    NFKC, case-folded, apostrophes removed, other punctuation replaced by a space
    so that em dashes and similar separators do not glue words together.
    """
    text = unicodedata.normalize("NFKC", text or "").lower()
    text = _APOSTROPHE_RE.sub("", text)
    text = _NON_WORD_RE.sub(" ", text)
    text = _WS_RE.sub(" ", text)
    return text.strip()


def word_count(text: str) -> int:
    """Count words; CJK characters count individually, other runs count as one word."""
    if not text or not text.strip():
        return 0
    total = 0
    for token in text.split():
        cjk = re.findall(r"[\u4e00-\u9fff]", token)
        if cjk:
            total += len(cjk) + (1 if re.sub(r"[\u4e00-\u9fff]", "", token) else 0)
        else:
            total += 1
    return total
