"""Text and hashing helpers."""

from __future__ import annotations

from app.domain.hashing import content_hash, snapshot_hash
from app.domain.text import collapse_whitespace, normalise_for_match, word_count


def test_collapse_whitespace_normalises_runs() -> None:
    assert collapse_whitespace("  a\n\tb\u3000c  ") == "a b c"


def test_normalise_for_match_ignores_case_punctuation_and_spacing() -> None:
    left = normalise_for_match("The MPFA's  circular—No. 3!")
    right = normalise_for_match("the mpfas circular no 3")
    assert left == right


def test_word_count_handles_cjk_characters() -> None:
    assert word_count("one two three") == 3
    assert word_count("") == 0
    assert word_count("強積金 新規定") == 6


def test_content_hash_is_deterministic_and_whitespace_insensitive() -> None:
    assert content_hash("a  b\nc") == content_hash("a b c")
    assert content_hash("a b c") != content_hash("a b d")


def test_snapshot_hash_changes_with_title_content_or_url() -> None:
    base = snapshot_hash("Title", "Body", "https://example.org/a")
    assert base == snapshot_hash("Title", "Body", "https://example.org/a")
    assert base != snapshot_hash("Other", "Body", "https://example.org/a")
    assert base != snapshot_hash("Title", "Other", "https://example.org/a")
    assert base != snapshot_hash("Title", "Body", "https://example.org/b")
