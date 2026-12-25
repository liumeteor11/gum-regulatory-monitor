"""Backtest scoring: golden-set parsing, metrics, issue lists and Markdown."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from app.application.backtest import (
    GoldenItem,
    evaluate_backtest,
    load_golden_set,
    render_backtest_markdown,
)
from app.domain.models import (
    BusinessLine,
    CardView,
    Impact,
    Regulator,
    Source,
)
from tests.factories import make_analysis_record, make_announcement

NOW = datetime(2026, 12, 25, 12, 0, tzinfo=UTC)
START = NOW - timedelta(days=30)


def _card(
    *,
    external_id: str,
    source: Source = Source.MPFA,
    title: str = "Test announcement",
    impact: Impact = Impact.HIGH,
    relevant: bool = True,
    lines: list[BusinessLine] | None = None,
    regulators: list[Regulator] | None = None,
    published_at: datetime | None = None,
    analysed: bool = True,
) -> CardView:
    announcement = make_announcement(
        source=source,
        external_id=external_id,
        title=title,
        published_at=published_at or NOW - timedelta(days=2),
    )
    if not analysed:
        return CardView(announcement=announcement)
    resolved_lines = lines if lines is not None else [BusinessLine.MPF]
    resolved_regs = regulators if regulators is not None else [Regulator(source.value)]
    analysis = make_analysis_record(
        announcement.id,
        relevant=relevant,
        impact=impact,
        impact_reason=f"{impact.value} — test reason.",
        business_lines=[] if impact == Impact.IGNORE else resolved_lines,
        regulators=[] if impact == Impact.IGNORE else resolved_regs,
        what_changed=["Change."] if relevant else [],
        evidence_quotes=(
            ["registered intermediaries must review access controls"] if relevant else []
        ),
    )
    return CardView(announcement=announcement, analysis=analysis)


def _golden(
    source: Source,
    external_id: str,
    *,
    relevant: bool,
    impact: Impact,
    lines: tuple[str, ...] = (),
    regs: tuple[str, ...] = (),
) -> GoldenItem:
    return GoldenItem(
        source=source,
        external_id=external_id,
        relevant=relevant,
        impact=impact,
        business_lines=lines,
        regulators=regs,
        rationale="Manual rationale.",
    )


def test_load_golden_set_validates_and_deduplicates() -> None:
    payload = {
        "items": [
            {
                "source": "MPFA",
                "external_id": "a-1",
                "relevant": True,
                "impact": "Medium",
                "business_lines": ["MPF", "MPF"],
                "regulators": ["MPFA"],
                "rationale": "Circular for intermediaries.",
            },
            {
                "source": "SFC",
                "external_id": "b-1",
                "relevant": False,
                "impact": "Ignore",
            },
        ]
    }
    labels = load_golden_set(payload)
    assert list(labels) == ["MPFA:a-1", "SFC:b-1"]
    assert labels["MPFA:a-1"].business_lines == ("MPF",)
    assert labels["SFC:b-1"].impact == Impact.IGNORE

    with pytest.raises(ValueError, match="irrelevant items must have impact Ignore"):
        load_golden_set(
            {"items": [{"source": "SFC", "external_id": "x", "relevant": False, "impact": "Low"}]}
        )
    with pytest.raises(ValueError, match="relevant items need a definite"):
        load_golden_set(
            {"items": [{"source": "SFC", "external_id": "x", "relevant": True, "impact": "Ignore"}]}
        )
    with pytest.raises(ValueError, match="duplicate golden item"):
        load_golden_set(
            {
                "items": [
                    {"source": "SFC", "external_id": "x", "relevant": False, "impact": "Ignore"},
                    {"source": "SFC", "external_id": "x", "relevant": False, "impact": "Ignore"},
                ]
            }
        )
    with pytest.raises(ValueError, match="invalid source/external_id/impact"):
        load_golden_set(
            {
                "items": [
                    {"source": "BOGUS", "external_id": "x", "relevant": False, "impact": "Ignore"}
                ]
            }
        )


def test_evaluate_backtest_computes_tp_fp_fn_tn_and_coverage() -> None:
    cards = [
        _card(external_id="caught", impact=Impact.HIGH),
        _card(
            external_id="missed",
            source=Source.IA,
            impact=Impact.IGNORE,
            relevant=False,
            lines=[],
            regulators=[],
        ),
        _card(
            external_id="false-positive",
            source=Source.SFC,
            impact=Impact.LOW,
            lines=[BusinessLine.MPF],
            regulators=[Regulator.SFC],
        ),
        _card(
            external_id="ignored-right",
            source=Source.AMCM,
            impact=Impact.IGNORE,
            relevant=False,
            lines=[],
            regulators=[],
        ),
        _card(external_id="unlabelled"),
    ]
    labels = {
        "MPFA:caught": _golden(
            Source.MPFA,
            "caught",
            relevant=True,
            impact=Impact.HIGH,
            lines=("MPF",),
            regs=("MPFA",),
        ),
        "IA:missed": _golden(
            Source.IA,
            "missed",
            relevant=True,
            impact=Impact.LOW,
            lines=("Insurance & Benefits",),
            regs=("IA",),
        ),
        "SFC:false-positive": _golden(
            Source.SFC, "false-positive", relevant=False, impact=Impact.IGNORE
        ),
        "AMCM:ignored-right": _golden(
            Source.AMCM, "ignored-right", relevant=False, impact=Impact.IGNORE
        ),
        "MPFA:not-collected": _golden(
            Source.MPFA, "not-collected", relevant=True, impact=Impact.LOW
        ),
    }
    result = evaluate_backtest(cards, labels, start=START, end=NOW, generated_at=NOW)
    m = result.metrics
    assert m.labelled == 5
    assert m.collected == 4
    assert m.missing_labels == 1
    assert m.unlabelled_cards == 1
    assert m.manual_relevant == 2
    assert m.manual_ignore == 2
    assert (m.tp, m.fp, m.fn, m.tn) == (1, 1, 1, 1)
    assert m.recall == pytest.approx(0.5)
    assert m.precision == pytest.approx(0.5)
    assert m.rating_total == 2  # caught + missed relevant
    assert m.rating_exact == 1
    assert m.rating_agreement == pytest.approx(0.5)
    assert m.tag_total == 1
    assert m.tag_line_exact == 1 and m.tag_regulator_exact == 1
    assert len(result.caught_rows) == 1
    assert [row.golden.external_id for row in result.missed_rows] == ["missed"]
    assert [row.golden.external_id for row in result.false_positive_rows] == ["false-positive"]
    assert [item.key for item in result.missing] == ["MPFA:not-collected"]
    assert len(result.unlabelled) == 1


def test_evaluate_backtest_flags_rating_tags_duplicates_and_fallback() -> None:
    title = "HKMA, SFC, IA and MPFA urge public to guard against scams"
    cards = [
        _card(
            external_id="ia-copy",
            source=Source.IA,
            title=title,
            impact=Impact.LOW,
            lines=[BusinessLine.MPF, BusinessLine.INSURANCE_BENEFITS],
            regulators=[Regulator.IA, Regulator.MPFA, Regulator.SFC],
        ),
        _card(
            external_id="sfc-copy",
            source=Source.SFC,
            title=title,
            impact=Impact.MEDIUM,
            lines=[BusinessLine.MPF, BusinessLine.INSURANCE_BENEFITS],
            regulators=[Regulator.SFC, Regulator.MPFA, Regulator.IA],
        ),
        _card(
            external_id="fallback",
            source=Source.SFC,
            title="Virtual asset exam circular",
            impact=Impact.IGNORE,
            relevant=False,
            lines=[],
            regulators=[],
        ),
    ]
    labels = {
        "IA:ia-copy": _golden(
            Source.IA,
            "ia-copy",
            relevant=True,
            impact=Impact.LOW,
            lines=("MPF", "Insurance & Benefits"),
            regs=("IA", "MPFA", "SFC"),
        ),
        "SFC:sfc-copy": _golden(
            Source.SFC,
            "sfc-copy",
            relevant=True,
            impact=Impact.LOW,
            lines=("MPF", "Insurance & Benefits"),
            regs=("SFC", "MPFA", "IA"),
        ),
        "SFC:fallback": _golden(Source.SFC, "fallback", relevant=False, impact=Impact.IGNORE),
    }
    result = evaluate_backtest(cards, labels, start=START, end=NOW, generated_at=NOW)
    assert result.metrics.rating_exact == 1
    assert result.metrics.rating_agreement == pytest.approx(0.5)
    assert result.metrics.overrated == 1
    assert len(result.duplicates) == 1
    assert {card.announcement.source for card in result.duplicates[0]} == {Source.IA, Source.SFC}
    markdown = render_backtest_markdown(result, title="Test backtest")
    assert "# Test backtest" in markdown
    assert "## Summary metrics" in markdown
    assert "Rating: manual Low, system Medium" in markdown
    assert "Duplicate candidates" in markdown
    assert "IA / ia-copy" in markdown
    assert "SFC / sfc-copy" in markdown


def test_backtest_handles_unanalysed_and_out_of_window_cards() -> None:
    old = _card(external_id="old", published_at=NOW - timedelta(days=90))
    unanalysed = _card(external_id="no-analysis", analysed=False)
    labels = {
        "MPFA:no-analysis": _golden(Source.MPFA, "no-analysis", relevant=True, impact=Impact.HIGH),
        "MPFA:old": _golden(Source.MPFA, "old", relevant=True, impact=Impact.HIGH),
    }
    result = evaluate_backtest([old, unanalysed], labels, start=START, end=NOW, generated_at=NOW)
    assert result.metrics.collected == 1
    assert result.metrics.missing_labels == 1
    assert result.metrics.unanalysed_count == 1
    assert result.metrics.fn == 1
    assert result.rows[0].system_method == "unanalysed"
