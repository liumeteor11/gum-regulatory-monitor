"""Test factories for domain objects shared across test modules."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from app.domain.hashing import content_hash, snapshot_hash
from app.domain.models import (
    AnalysisMethod,
    AnalysisRecord,
    AnalysisResult,
    Announcement,
    BusinessLine,
    DocType,
    EvidenceBasis,
    Geography,
    Impact,
    KeyDate,
    Source,
)

DEFAULT_CONTENT = (
    "The MPFA reminds registered intermediaries to strengthen cybersecurity controls. "
    "Registered intermediaries must review access controls and report incidents by 1 April 2027."
)
DEFAULT_TITLE = "Heightening Vigilance Against Cybersecurity Risks"


def make_announcement(
    *,
    source: Source = Source.MPFA,
    external_id: str = "ext-1",
    title: str = DEFAULT_TITLE,
    content: str = DEFAULT_CONTENT,
    published_at: datetime | None = datetime(2026, 11, 30, 4, 0, tzinfo=UTC),
    first_seen_at: datetime | None = datetime(2026, 12, 20, 9, 0, tzinfo=UTC),
    language: str = "en",
    doc_type: DocType = DocType.CIRCULAR,
    url: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> Announcement:
    effective = content.strip() if content.strip() else title
    resolved_url = url or f"https://example.org/announcements/{external_id}"
    return Announcement(
        id=str(uuid4()),
        source=source,
        external_id=external_id,
        url=resolved_url,
        title=title,
        published_at=published_at,
        first_seen_at=first_seen_at or datetime(2026, 12, 20, 9, 0, tzinfo=UTC),
        language=language,
        doc_type=doc_type,
        raw_content=content,
        content_hash=content_hash(effective),
        snapshot_hash=snapshot_hash(title, content, resolved_url),
        metadata=metadata or {},
    )


def make_analysis_result(**overrides: Any) -> AnalysisResult:
    defaults: dict[str, Any] = {
        "relevant": True,
        "relevance_reason": "New conduct requirement for registered MPF intermediaries.",
        "title_en": DEFAULT_TITLE,
        "tldr": "MPFA reminds registered intermediaries to strengthen cybersecurity controls.",
        "what_changed": [
            "Registered intermediaries must review access controls and report incidents."
        ],
        "why_it_matters": "Applies to all MPF intermediary clients and GUM's own conduct.",
        "recommended_action": "Ask compliance to brief MPF teams on the new controls.",
        "key_dates": [KeyDate(label="Effective", date="2027-04-01")],
        "business_lines": [BusinessLine.MPF],
        "geography": Geography.HONG_KONG,
        "impact": Impact.HIGH,
        "impact_reason": "High — new conduct requirement for registered intermediaries.",
        "confidence": 0.85,
        "evidence_quotes": ["registered intermediaries must review access controls"],
        "evidence_basis": EvidenceBasis.CONTENT,
        "model_name": "test-model",
        "prompt_version": "analysis-v1",
        "analysis_method": AnalysisMethod.LLM,
    }
    defaults.update(overrides)
    return AnalysisResult(**defaults)


def make_analysis_record(
    announcement_id: str,
    *,
    created_at: datetime | None = None,
    **overrides: Any,
) -> AnalysisRecord:
    result = make_analysis_result(**overrides)
    return AnalysisRecord(
        **result.model_dump(),
        announcement_id=announcement_id,
        created_at=created_at or datetime(2026, 12, 20, 9, 5, tzinfo=UTC),
    )
