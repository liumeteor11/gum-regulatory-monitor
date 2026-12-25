"""Domain entities, enums and validated value objects."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.text import word_count

MAX_TLDR_WORDS = 40
MAX_WHAT_CHANGED_WORDS = 60
MAX_WHY_WORDS = 40
MAX_ACTION_WORDS = 30
MAX_CARD_WORDS = 180
MAX_HIGH_CARD_WORDS = 200


class Source(StrEnum):
    IA = "IA"
    MPFA = "MPFA"
    SFC = "SFC"
    AMCM = "AMCM"


class LLMProvider(StrEnum):
    OPENAI = "openai"
    DEEPSEEK = "deepseek"
    CUSTOM = "custom"


class BusinessLine(StrEnum):
    MPF = "MPF"
    ORSO = "ORSO"
    INSURANCE_BENEFITS = "Insurance & Benefits"


class Regulator(StrEnum):
    MPFA = "MPFA"
    IA = "IA"
    SFC = "SFC"
    AMCM = "AMCM"


class Impact(StrEnum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
    IGNORE = "Ignore"
    UNRATED = "Unrated"


class DocType(StrEnum):
    PRESS_RELEASE = "press_release"
    CIRCULAR = "circular"
    GUIDELINE = "guideline"
    CONSULTATION = "consultation"
    NOTICE = "notice"
    ENFORCEMENT = "enforcement"
    NEWS = "news"
    OTHER = "other"


class ReviewDecision(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
    REOPEN = "reopen"


class ReviewStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class EvidenceBasis(StrEnum):
    CONTENT = "content"
    TITLE = "title"


class AnalysisMethod(StrEnum):
    LLM = "llm"
    HEURISTIC = "heuristic"
    HEURISTIC_FALLBACK = "heuristic_fallback"


class SourceRunStatus(StrEnum):
    OK = "ok"
    ERROR = "error"


class UpsertOutcome(StrEnum):
    CREATED = "created"
    UPDATED = "updated"
    UNCHANGED = "unchanged"


def derive_tags(business_lines: list[BusinessLine], regulators: list[Regulator]) -> list[str]:
    """Return business-line tags followed by the affected regulator tags."""
    tags = [line.value for line in business_lines]
    for regulator in regulators:
        if regulator.value not in tags:
            tags.append(regulator.value)
    return tags


class StoredLLMConfig(BaseModel):
    """Encrypted LLM provider configuration persisted in SQLite."""

    model_config = ConfigDict(str_strip_whitespace=True)

    provider: LLMProvider
    base_url: str
    model: str
    api_key_encrypted: str
    updated_at: datetime


class EffectiveLLMConfig(BaseModel):
    """Resolved LLM configuration used for analysis or a connection test."""

    model_config = ConfigDict(str_strip_whitespace=True)

    provider: LLMProvider = LLMProvider.CUSTOM
    base_url: str
    model: str
    api_key: str = Field(repr=False)
    source: str = "settings"
    updated_at: datetime | None = None


class ConnectionTestResult(BaseModel):
    ok: bool
    message: str
    latency_ms: int | None = None
    model: str | None = None


class RawAttachment(BaseModel):
    """Binary attachment fetched with an announcement (e.g. the MPFA circular PDF)."""

    filename: str = Field(min_length=1)
    content_type: str = "application/pdf"
    data: bytes = Field(repr=False)
    source_url: str | None = None


class AttachmentRecord(BaseModel):
    """A saved attachment file with audit metadata."""

    model_config = ConfigDict(str_strip_whitespace=True)

    id: int | None = None
    announcement_id: str
    filename: str
    content_type: str
    storage_path: str
    byte_size: int = Field(ge=0)
    sha256: str
    source_url: str | None = None
    saved_at: datetime


class RawAnnouncement(BaseModel):
    """Adapter output before persistence."""

    model_config = ConfigDict(str_strip_whitespace=True)

    source: Source
    external_id: str = Field(min_length=1)
    url: str = Field(min_length=1)
    title: str = Field(min_length=1)
    published_at: datetime | None = None
    language: str = "en"
    doc_type: DocType = DocType.OTHER
    content: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    attachments: list[RawAttachment] = Field(default_factory=list, repr=False)


class Announcement(BaseModel):
    """Stored announcement + immutable snapshot metadata."""

    model_config = ConfigDict(str_strip_whitespace=True)

    id: str
    source: Source
    external_id: str
    url: str
    title: str
    published_at: datetime | None = None
    first_seen_at: datetime
    language: str
    doc_type: DocType
    raw_content: str = ""
    content_hash: str
    snapshot_hash: str
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def has_content(self) -> bool:
        return bool(self.raw_content.strip())


class KeyDate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    label: str = Field(min_length=1)
    date: str = Field(min_length=1)


class AnalysisResult(BaseModel):
    """Validated output of an Analyzer. Word caps and coherence are enforced here."""

    model_config = ConfigDict(str_strip_whitespace=True, protected_namespaces=())

    relevant: bool
    relevance_reason: str = Field(min_length=1, max_length=500)
    title_en: str = Field(min_length=1, max_length=500)
    tldr: str = Field(min_length=1)
    what_changed: list[str] = Field(default_factory=list, max_length=3)
    why_it_matters: str = Field(min_length=1)
    recommended_action: str = Field(min_length=1)
    key_dates: list[KeyDate] = Field(default_factory=list)
    business_lines: list[BusinessLine] = Field(default_factory=list)
    regulators: list[Regulator] = Field(default_factory=list)
    impact: Impact
    impact_reason: str = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_quotes: list[str] = Field(default_factory=list, max_length=3)
    evidence_basis: EvidenceBasis = EvidenceBasis.CONTENT
    model_name: str = "unknown"
    prompt_version: str = "analysis-v4"
    analysis_method: AnalysisMethod = AnalysisMethod.HEURISTIC

    @field_validator("what_changed")
    @classmethod
    def _clean_bullets(cls, value: list[str]) -> list[str]:
        return [item.strip() for item in value if item and item.strip()]

    @field_validator("evidence_quotes")
    @classmethod
    def _clean_quotes(cls, value: list[str]) -> list[str]:
        return [item.strip() for item in value if item and item.strip()]

    @field_validator("business_lines")
    @classmethod
    def _dedupe_lines(cls, value: list[BusinessLine]) -> list[BusinessLine]:
        seen: list[BusinessLine] = []
        for line in value:
            if line not in seen:
                seen.append(line)
        return seen

    @field_validator("regulators")
    @classmethod
    def _dedupe_regulators(cls, value: list[Regulator]) -> list[Regulator]:
        seen: list[Regulator] = []
        for regulator in value:
            if regulator not in seen:
                seen.append(regulator)
        return seen

    @model_validator(mode="after")
    def _check_coherence_and_caps(self) -> Self:
        if self.relevant:
            if self.impact == Impact.IGNORE:
                raise ValueError("relevant items cannot have impact Ignore")
            if not self.what_changed:
                raise ValueError("relevant items need at least one what_changed bullet")
            if not self.regulators:
                raise ValueError("relevant items need at least one regulator tag")
        elif self.impact != Impact.IGNORE:
            raise ValueError("irrelevant items must have impact Ignore")

        # Card word caps apply to relevant cards; ignored items are stored with a
        # short reason and never rendered as digest cards, so a verbose ignore
        # summary must not turn into a false "Unrated — needs review" fallback.
        if self.relevant:
            if word_count(self.tldr) > MAX_TLDR_WORDS:
                raise ValueError(f"tldr exceeds {MAX_TLDR_WORDS} words")
            if sum(word_count(item) for item in self.what_changed) > MAX_WHAT_CHANGED_WORDS:
                raise ValueError(f"what_changed exceeds {MAX_WHAT_CHANGED_WORDS} words")
            if word_count(self.why_it_matters) > MAX_WHY_WORDS:
                raise ValueError(f"why_it_matters exceeds {MAX_WHY_WORDS} words")
            if word_count(self.recommended_action) > MAX_ACTION_WORDS:
                raise ValueError(f"recommended_action exceeds {MAX_ACTION_WORDS} words")

            total = (
                word_count(self.tldr)
                + sum(word_count(item) for item in self.what_changed)
                + word_count(self.why_it_matters)
                + word_count(self.recommended_action)
            )
            cap = MAX_HIGH_CARD_WORDS if self.impact == Impact.HIGH else MAX_CARD_WORDS
            if total > cap:
                raise ValueError(f"card body is {total} words; cap is {cap}")
        return self

    @property
    def tags(self) -> list[str]:
        return derive_tags(self.business_lines, self.regulators)


class AnalysisRecord(AnalysisResult):
    """A persisted analysis version."""

    id: int | None = None
    announcement_id: str
    created_at: datetime


class ReviewEvent(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    id: int | None = None
    announcement_id: str
    action: ReviewDecision
    reviewer: str = Field(min_length=1, max_length=120)
    note: str = ""
    created_at: datetime


class Notification(BaseModel):
    """In-app notification generated when a collection creates new relevant content."""

    model_config = ConfigDict(str_strip_whitespace=True)

    id: int | None = None
    announcement_id: str
    analysis_id: int
    source: Source
    title: str = Field(min_length=1, max_length=500)
    impact: Impact
    message: str = ""
    created_at: datetime
    read_at: datetime | None = None

    @property
    def is_read(self) -> bool:
        return self.read_at is not None


class SourceRun(BaseModel):
    id: int | None = None
    source: Source
    started_at: datetime
    finished_at: datetime | None = None
    status: SourceRunStatus
    fetched_count: int = Field(default=0, ge=0)
    new_count: int = Field(default=0, ge=0)
    error_message: str | None = None
    duration_ms: int | None = Field(default=None, ge=0)


class CardView(BaseModel):
    """Announcement joined with its latest analysis and latest review event."""

    announcement: Announcement
    analysis: AnalysisRecord | None = None
    latest_review: ReviewEvent | None = None

    @property
    def review_status(self) -> ReviewStatus:
        if self.latest_review is None:
            return ReviewStatus.PENDING
        if self.latest_review.action == ReviewDecision.APPROVE:
            return ReviewStatus.APPROVED
        if self.latest_review.action == ReviewDecision.REJECT:
            return ReviewStatus.REJECTED
        return ReviewStatus.PENDING
