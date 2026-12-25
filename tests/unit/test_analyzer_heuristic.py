"""Heuristic analyzer: deterministic summaries, tags, impact and degraded modes."""

from __future__ import annotations

from app.domain.models import (
    AnalysisMethod,
    DocType,
    Impact,
    Source,
)
from app.infrastructure.analyzers.heuristic import HeuristicAnalyzer
from tests.factories import DEFAULT_CONTENT, DEFAULT_TITLE, make_announcement


def _analyzer() -> HeuristicAnalyzer:
    return HeuristicAnalyzer()


def test_mpfa_circular_is_relevant_high_with_mpf_tag_and_evidence() -> None:
    announcement = make_announcement()
    result = _analyzer().analyze(announcement)
    assert result.relevant is True
    assert result.impact == Impact.HIGH
    assert "MPF" in result.tags
    assert "MPFA" in result.tags
    assert result.business_lines
    assert result.confidence >= 0.6
    assert result.evidence_quotes
    assert result.evidence_quotes[0] in DEFAULT_CONTENT
    assert result.evidence_basis.value == "content"
    assert any(date.date == "1 April 2027" for date in result.key_dates)
    assert result.model_name == "heuristic-v1"
    assert result.analysis_method == AnalysisMethod.HEURISTIC
    assert result.impact_reason.startswith("High — ")


def test_routine_ia_appointment_notice_is_ignored() -> None:
    announcement = make_announcement(
        source=Source.IA,
        external_id="ia-1",
        title="Insurance Authority welcomes appointments of Non-Executive Directors",
        content="",
        language="en",
        doc_type=DocType.NEWS,
    )
    result = _analyzer().analyze(announcement)
    assert result.relevant is False
    assert result.impact == Impact.IGNORE
    assert result.tags == []
    assert result.impact_reason.startswith("Ignore — ")


def test_ia_title_only_informational_item_is_allowed_and_low() -> None:
    announcement = make_announcement(
        source=Source.IA,
        external_id="ia-2",
        title="Insurance Authority urges industry stakeholders to maintain vigilance",
        content="",
        language="en",
        doc_type=DocType.NEWS,
    )
    result = _analyzer().analyze(announcement)
    assert result.relevant is True
    assert result.impact == Impact.LOW
    assert "Insurance & Benefits" in result.tags
    assert "IA" in result.tags
    assert result.evidence_basis.value == "title"
    assert result.evidence_quotes == [announcement.title]


def test_chinese_amcm_item_is_unrated_with_amcm_tag_and_reason() -> None:
    announcement = make_announcement(
        source=Source.AMCM,
        external_id="amcm-1",
        title="金管局發布保險業新指引",
        content="澳門金融管理局發布保險業新指引，要求保險公司加強風險管理。",
        language="zh-MO",
        doc_type=DocType.NOTICE,
    )
    result = _analyzer().analyze(announcement)
    assert result.relevant is True
    assert result.impact == Impact.UNRATED
    assert "AMCM" in result.tags
    assert "Macau" not in result.tags
    assert result.confidence < 0.6
    assert "Chinese-language" in result.impact_reason
    assert "confidence" in result.impact_reason
    assert result.evidence_quotes == [announcement.title]


def test_title_only_mpfa_item_is_forced_unrated() -> None:
    announcement = make_announcement(
        source=Source.MPFA,
        external_id="mpfa-no-pdf",
        title="Registered intermediaries must review access controls",
        content="",
        doc_type=DocType.CIRCULAR,
    )
    result = _analyzer().analyze(announcement)
    assert result.impact == Impact.UNRATED
    assert "title-only evidence" in result.impact_reason


def test_sfc_data_news_without_business_line_is_ignored() -> None:
    announcement = make_announcement(
        source=Source.SFC,
        external_id="26PR214",
        title="SFC shares latest data on Hong Kong's 2026 markets",
        content="The SFC published its quarterly report and market data for 2026.",
        doc_type=DocType.NEWS,
    )
    result = _analyzer().analyze(announcement)
    assert result.relevant is False
    assert result.impact == Impact.IGNORE


def test_heuristic_is_deterministic() -> None:
    announcement = make_announcement(external_id="det-1")
    first = _analyzer().analyze(announcement)
    second = _analyzer().analyze(announcement)
    assert first == second


def test_heuristic_respects_word_caps_for_long_stamp_content() -> None:
    long_content = " ".join(
        [
            "Registered intermediaries must review access controls and report incidents.",
            " ".join(["additional detail"] * 80) + ".",
        ]
    )
    announcement = make_announcement(
        external_id="long-1",
        title=DEFAULT_TITLE,
        content=long_content,
    )
    result = _analyzer().analyze(announcement)
    assert result.impact in {Impact.HIGH, Impact.MEDIUM, Impact.UNRATED}
    assert len(result.what_changed) <= 3
    assert len(result.evidence_quotes) <= 3
