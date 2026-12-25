"""Business rules applied after an analyzer returns its result."""

from __future__ import annotations

import re
from typing import Any

from app.domain.models import (
    AnalysisResult,
    EvidenceBasis,
    Impact,
    Source,
)
from app.domain.text import normalise_for_match

_LEVEL_PREFIX_RE = re.compile(r"^(High|Medium|Low|Ignore|Unrated)\s*[—\-–:]\s*", re.IGNORECASE)
MIN_CONFIDENCE = 0.6


def strip_level_prefix(reason: str) -> str:
    return _LEVEL_PREFIX_RE.sub("", reason.strip(), count=1).strip()


def _unrated_tail(reason: str) -> str:
    text = strip_level_prefix(reason)
    return re.sub(r"^needs review\s*:\s*", "", text, flags=re.IGNORECASE).strip()


def ensure_reason_prefix(impact: Impact, reason: str) -> str:
    text = reason.strip()
    if re.match(r"^(High|Medium|Low|Ignore|Unrated)\s*[—\-–:]", text, re.IGNORECASE):
        return text
    return f"{impact.value} — {text}"


def _revalidate(result: AnalysisResult, updates: dict[str, Any]) -> AnalysisResult:
    data = result.model_dump()
    data.update(updates)
    return AnalysisResult.model_validate(data)


def enforce_analysis_rules(
    result: AnalysisResult,
    *,
    source: Source,
    title: str,
    content: str,
) -> AnalysisResult:
    """Apply evidence, confidence, title-only and prefix rules to an analyzer result.

    Invalid evidence quotes are dropped. A relevant item without valid quotes, below
    the confidence threshold, title-only outside IA, or without a tag becomes
    `Unrated — needs review`; it is never silently downgraded to Low.
    """
    updates: dict[str, Any] = {}

    basis = result.evidence_basis
    content_text = (content or "").strip()
    if basis == EvidenceBasis.CONTENT:
        if content_text:
            haystack = f"{title}\n{content_text}"
        else:
            basis = EvidenceBasis.TITLE
            haystack = title
    else:
        haystack = title

    normalised_haystack = normalise_for_match(haystack)
    valid_quotes: list[str] = []
    for quote in result.evidence_quotes:
        clean = quote.strip()
        normalised = normalise_for_match(clean)
        if normalised and normalised in normalised_haystack and clean not in valid_quotes:
            valid_quotes.append(clean)
    updates["evidence_quotes"] = valid_quotes[:3]
    updates["evidence_basis"] = basis

    if not result.relevant:
        original = strip_level_prefix(result.impact_reason)
        updates["impact"] = Impact.IGNORE
        updates["impact_reason"] = ensure_reason_prefix(Impact.IGNORE, original)
        return _revalidate(result, updates)

    review_reasons: list[str] = []
    if not valid_quotes:
        review_reasons.append("no verbatim evidence found in the source")
    if result.confidence < MIN_CONFIDENCE:
        review_reasons.append(f"confidence {result.confidence:.2f} is below {MIN_CONFIDENCE:.2f}")
    if source != Source.IA and basis == EvidenceBasis.TITLE:
        review_reasons.append("full text unavailable; title-only evidence needs a human read")
    if not result.tags:
        review_reasons.append("no business-line or regulator tag assigned")

    if review_reasons:
        detail = "; ".join(review_reasons)
        original = _unrated_tail(result.impact_reason)
        reason = f"Unrated — needs review: {detail}."
        if original and result.impact == Impact.UNRATED:
            reason += f" {original}"
        elif original:
            reason += f" Initial assessment: {result.impact.value} — {original}"
        updates["impact"] = Impact.UNRATED
        updates["impact_reason"] = reason
    else:
        updates["impact"] = result.impact
        updates["impact_reason"] = ensure_reason_prefix(result.impact, result.impact_reason)

    return _revalidate(result, updates)
