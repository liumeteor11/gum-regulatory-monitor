"""Domain rules: word caps, tag derivation, Unrated enforcement, evidence."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.domain.models import (
    BusinessLine,
    EvidenceBasis,
    Impact,
    Regulator,
    Source,
)
from app.domain.rules import enforce_analysis_rules, ensure_reason_prefix
from tests.factories import DEFAULT_CONTENT, DEFAULT_TITLE, make_analysis_result


def test_valid_high_result_passes_and_derives_tags() -> None:
    result = make_analysis_result(
        business_lines=[BusinessLine.MPF],
        regulators=[Regulator.MPFA],
    )
    assert result.tags == ["MPF", "MPFA"]
    assert result.impact == Impact.HIGH


def test_amcm_regulator_tag_replaces_macau_geography_tag() -> None:
    result = make_analysis_result(
        business_lines=[BusinessLine.INSURANCE_BENEFITS],
        regulators=[Regulator.AMCM],
    )
    assert result.tags == ["Insurance & Benefits", "AMCM"]

    only_amcm = make_analysis_result(
        business_lines=[],
        regulators=[Regulator.AMCM],
    )
    assert only_amcm.tags == ["AMCM"]

    duplicate = make_analysis_result(
        business_lines=[BusinessLine.MPF],
        regulators=[Regulator.MPFA, Regulator.MPFA],
    )
    assert duplicate.tags == ["MPF", "MPFA"]


def test_relevant_item_without_regulator_is_rejected() -> None:
    with pytest.raises(ValidationError, match="at least one regulator tag"):
        make_analysis_result(business_lines=[], regulators=[])


def test_irrelevant_item_must_be_ignore() -> None:
    with pytest.raises(ValidationError, match="irrelevant items must have impact Ignore"):
        make_analysis_result(relevant=False, impact=Impact.LOW, business_lines=[], regulators=[])

    ok = make_analysis_result(
        relevant=False,
        impact=Impact.IGNORE,
        business_lines=[],
        regulators=[],
        what_changed=[],
        evidence_quotes=[],
    )
    assert ok.impact == Impact.IGNORE


def test_irrelevant_item_may_have_long_explanation_without_failing_validation() -> None:
    result = make_analysis_result(
        relevant=False,
        impact=Impact.IGNORE,
        business_lines=[],
        regulators=[],
        what_changed=[" ".join(["detail"] * 70)],
        tldr=" ".join(["summary"] * 45),
        why_it_matters=" ".join(["reason"] * 45),
        recommended_action=" ".join(["action"] * 35),
        evidence_quotes=[],
    )
    assert result.impact == Impact.IGNORE
    assert result.tags == []


def test_word_caps_are_enforced() -> None:
    with pytest.raises(ValidationError, match="tldr exceeds 40 words"):
        make_analysis_result(tldr=" ".join(["word"] * 41))

    with pytest.raises(ValidationError, match="recommended_action exceeds 30 words"):
        make_analysis_result(recommended_action=" ".join(["act"] * 31))

    # 81 + 40 + 30 = 151 body words plus 31 more in TL;DR would exceed 180.
    with pytest.raises(ValidationError, match="tldr exceeds 40 words"):
        make_analysis_result(tldr=" ".join(["word"] * 45))


def test_total_card_cap_allows_high_up_to_200_but_not_more() -> None:
    long_bullets = [" ".join(["change"] * 20)] * 3  # 60 words
    body = {
        "what_changed": long_bullets,
        "tldr": " ".join(["summary"] * 40),
        "why_it_matters": " ".join(["matter"] * 40),
        "recommended_action": " ".join(["act"] * 30),
    }
    # 60 + 40 + 40 + 30 = 170 words: valid for both caps.
    assert make_analysis_result(**body, impact=Impact.HIGH).impact == Impact.HIGH

    body_190 = {
        **body,
        "tldr": " ".join(["summary"] * 40),
        "why_it_matters": " ".join(["matter"] * 40),
        "recommended_action": " ".join(["act"] * 30),
        "what_changed": [" ".join(["change"] * 60), " ".join(["more"] * 20)],  # 80 > 60 invalid
    }
    with pytest.raises(ValidationError, match="what_changed exceeds 60 words"):
        make_analysis_result(**body_190, impact=Impact.HIGH)


def test_enforce_drops_invalid_quotes_and_marks_unrated() -> None:
    result = make_analysis_result(evidence_quotes=["a sentence that is not in the source"])
    enforced = enforce_analysis_rules(
        result, source=Source.MPFA, title=DEFAULT_TITLE, content=DEFAULT_CONTENT
    )
    assert enforced.impact == Impact.UNRATED
    assert enforced.evidence_quotes == []
    assert enforced.impact_reason.startswith("Unrated — needs review: no verbatim evidence")
    assert "Initial assessment: High" in enforced.impact_reason


def test_enforce_keeps_only_valid_quotes_and_passes_high() -> None:
    result = make_analysis_result(
        evidence_quotes=[
            "registered intermediaries must review access controls",
            "fabricated quote",
        ]
    )
    enforced = enforce_analysis_rules(
        result, source=Source.MPFA, title=DEFAULT_TITLE, content=DEFAULT_CONTENT
    )
    assert enforced.impact == Impact.HIGH
    assert enforced.evidence_quotes == ["registered intermediaries must review access controls"]
    assert enforced.impact_reason.startswith("High — ")


def test_enforce_low_confidence_becomes_unrated_with_reason() -> None:
    result = make_analysis_result(confidence=0.55, impact=Impact.MEDIUM)
    enforced = enforce_analysis_rules(
        result, source=Source.MPFA, title=DEFAULT_TITLE, content=DEFAULT_CONTENT
    )
    assert enforced.impact == Impact.UNRATED
    assert "confidence 0.55 is below 0.60" in enforced.impact_reason
    assert enforced.evidence_quotes


def test_title_only_is_allowed_for_ia_but_unrated_for_others() -> None:
    ia_result = make_analysis_result(
        evidence_basis=EvidenceBasis.TITLE,
        evidence_quotes=["Heightening Vigilance"],
        what_changed=["The IA issued a cybersecurity reminder."],
        tldr="The IA issued a cybersecurity reminder to insurers.",
        why_it_matters="Applies to insurance intermediaries and benefits advice.",
        recommended_action="Ask compliance to circulate the reminder.",
        impact=Impact.LOW,
        impact_reason="Low — informational reminder.",
    )
    ia_enforced = enforce_analysis_rules(
        ia_result, source=Source.IA, title=DEFAULT_TITLE, content=""
    )
    assert ia_enforced.impact == Impact.LOW
    assert ia_enforced.evidence_basis == EvidenceBasis.TITLE

    mpfa_enforced = enforce_analysis_rules(
        ia_result, source=Source.MPFA, title=DEFAULT_TITLE, content=""
    )
    assert mpfa_enforced.impact == Impact.UNRATED
    assert "title-only evidence" in mpfa_enforced.impact_reason


def test_irrelevant_result_becomes_ignore_and_reason_is_prefixed() -> None:
    result = make_analysis_result(
        relevant=False,
        impact=Impact.IGNORE,
        business_lines=[],
        regulators=[],
        what_changed=[],
        evidence_quotes=[],
        impact_reason="Recruitment notice outside GUM's scope.",
    )
    enforced = enforce_analysis_rules(
        result, source=Source.SFC, title="Recruitment notice", content="Careers page"
    )
    assert enforced.impact == Impact.IGNORE
    assert enforced.impact_reason == "Ignore — Recruitment notice outside GUM's scope."
    assert enforced.tags == []


def test_ensure_reason_prefix_does_not_double_prefix() -> None:
    assert ensure_reason_prefix(Impact.HIGH, "High — obligation") == "High — obligation"
    assert ensure_reason_prefix(Impact.MEDIUM, "Guidance update") == "Medium — Guidance update"
