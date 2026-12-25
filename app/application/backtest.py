"""Part 4 backtest: compare stored analyses with a manually labelled golden set."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from app.domain.models import (
    AnalysisMethod,
    AnalysisRecord,
    BusinessLine,
    CardView,
    Impact,
    Regulator,
    Source,
)
from app.domain.timeutil import HKT, ensure_utc, format_date

_IMPACT_RANK = {Impact.LOW: 1, Impact.MEDIUM: 2, Impact.HIGH: 3}
_NORMALISE_TITLE_RE = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class GoldenItem:
    """A manual label for one announcement."""

    source: Source
    external_id: str
    relevant: bool
    impact: Impact
    business_lines: tuple[str, ...] = ()
    regulators: tuple[str, ...] = ()
    rationale: str = ""

    @property
    def key(self) -> str:
        return f"{self.source.value}:{self.external_id}"


@dataclass(frozen=True)
class BacktestRow:
    """One labelled announcement joined with its stored card (if collected)."""

    golden: GoldenItem
    card: CardView

    @property
    def analysis(self) -> AnalysisRecord | None:
        return self.card.analysis

    @property
    def analysed(self) -> bool:
        return self.analysis is not None

    @property
    def system_relevant(self) -> bool:
        analysis = self.analysis
        return bool(analysis is not None and analysis.relevant and analysis.impact != Impact.IGNORE)

    @property
    def system_impact(self) -> Impact | None:
        return self.analysis.impact if self.analysis is not None else None

    @property
    def system_tags(self) -> tuple[str, ...]:
        return tuple(self.analysis.tags) if self.analysis is not None else ()

    @property
    def system_method(self) -> str:
        return self.analysis.analysis_method.value if self.analysis is not None else "unanalysed"


@dataclass(frozen=True)
class BacktestMetrics:
    labelled: int
    collected: int
    missing_labels: int
    unlabelled_cards: int
    manual_relevant: int
    manual_ignore: int
    system_relevant: int
    tp: int
    fp: int
    fn: int
    tn: int
    recall: float | None
    precision: float | None
    rating_exact: int
    rating_total: int
    rating_agreement: float | None
    overrated: int
    underrated: int
    false_high: int
    tag_line_exact: int
    tag_regulator_exact: int
    tag_total: int
    fallback_count: int
    unanalysed_count: int

    @property
    def rating_exact_rate(self) -> float | None:
        return self.rating_agreement

    @property
    def tag_line_rate(self) -> float | None:
        return self.tag_line_exact / self.tag_total if self.tag_total else None

    @property
    def tag_regulator_rate(self) -> float | None:
        return self.tag_regulator_exact / self.tag_total if self.tag_total else None


@dataclass(frozen=True)
class BacktestResult:
    window_start: datetime
    window_end: datetime
    generated_at: datetime
    rows: tuple[BacktestRow, ...]
    missing: tuple[GoldenItem, ...]
    unlabelled: tuple[CardView, ...]
    duplicates: tuple[tuple[CardView, ...], ...]
    metrics: BacktestMetrics

    @property
    def caught_rows(self) -> tuple[BacktestRow, ...]:
        return tuple(row for row in self.rows if row.golden.relevant and row.system_relevant)

    @property
    def missed_rows(self) -> tuple[BacktestRow, ...]:
        return tuple(row for row in self.rows if row.golden.relevant and not row.system_relevant)

    @property
    def false_positive_rows(self) -> tuple[BacktestRow, ...]:
        return tuple(row for row in self.rows if not row.golden.relevant and row.system_relevant)

    @property
    def rating_mismatch_rows(self) -> tuple[BacktestRow, ...]:
        return tuple(row for row in self.caught_rows if row.system_impact != row.golden.impact)

    @property
    def tag_mismatch_rows(self) -> tuple[BacktestRow, ...]:
        return tuple(
            row
            for row in self.rows
            if row.golden.relevant
            and row.analysis is not None
            and (
                set(row.analysis.business_lines) != set(row.golden.business_lines)
                or set(row.analysis.regulators) != set(row.golden.regulators)
            )
        )

    @property
    def fallback_rows(self) -> tuple[BacktestRow, ...]:
        return tuple(
            row
            for row in self.rows
            if row.analysis is not None
            and row.analysis.analysis_method == AnalysisMethod.HEURISTIC_FALLBACK
        )


def load_golden_set(payload: dict[str, Any]) -> dict[str, GoldenItem]:
    """Parse and validate a golden-set JSON payload."""
    raw_items = payload.get("items")
    if not isinstance(raw_items, list):
        raise ValueError("golden set needs an 'items' list")
    labels: dict[str, GoldenItem] = {}
    for index, raw in enumerate(raw_items):
        if not isinstance(raw, dict):
            raise ValueError(f"golden item {index} is not an object")
        try:
            source = Source(str(raw["source"]))
            external_id = str(raw["external_id"]).strip()
            impact = Impact(str(raw["impact"]))
        except (KeyError, ValueError) as exc:
            raise ValueError(
                f"golden item {index} has invalid source/external_id/impact: {exc}"
            ) from exc
        if not external_id:
            raise ValueError(f"golden item {index} has an empty external_id")
        relevant = bool(raw["relevant"])
        if not relevant and impact != Impact.IGNORE:
            raise ValueError(f"golden item {index}: irrelevant items must have impact Ignore")
        if relevant and impact in {Impact.IGNORE, Impact.UNRATED}:
            raise ValueError(
                f"golden item {index}: relevant items need a definite High/Medium/Low impact"
            )
        business_lines = _validated_values(
            raw.get("business_lines", []), BusinessLine, "business_lines"
        )
        regulators = _validated_values(raw.get("regulators", []), Regulator, "regulators")
        item = GoldenItem(
            source=source,
            external_id=external_id,
            relevant=relevant,
            impact=impact,
            business_lines=business_lines,
            regulators=regulators,
            rationale=str(raw.get("rationale") or "").strip(),
        )
        if item.key in labels:
            raise ValueError(f"duplicate golden item {item.key}")
        labels[item.key] = item
    return labels


def load_golden_set_file(path: str | Path) -> dict[str, GoldenItem]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("golden set file must contain a JSON object")
    return load_golden_set(payload)


def _validated_values(raw: Any, enum_type: Any, field_name: str) -> tuple[str, ...]:
    if not isinstance(raw, list):
        raise ValueError(f"{field_name} must be a list")
    values: list[str] = []
    for item in raw:
        try:
            value = enum_type(str(item)).value
        except ValueError as exc:
            raise ValueError(f"{field_name} has invalid value {item!r}: {exc}") from exc
        if value not in values:
            values.append(value)
    return tuple(values)


def _card_key(card: CardView) -> str:
    return f"{card.announcement.source.value}:{card.announcement.external_id}"


def _normalise_title(title: str) -> str:
    return _NORMALISE_TITLE_RE.sub(" ", title.casefold()).strip()


def _in_window(card: CardView, start: datetime, end: datetime) -> bool:
    published = card.announcement.published_at or card.announcement.first_seen_at
    return start <= published <= end


def evaluate_backtest(
    cards: list[CardView],
    labels: dict[str, GoldenItem],
    *,
    start: datetime,
    end: datetime,
    generated_at: datetime,
) -> BacktestResult:
    """Score cards in [start, end] against golden labels and build issue lists."""
    window_cards = [card for card in cards if _in_window(card, start, end)]
    cards_by_key = {_card_key(card): card for card in window_cards}

    rows: list[BacktestRow] = []
    missing: list[GoldenItem] = []
    for golden in labels.values():
        card = cards_by_key.get(golden.key)
        if card is None:
            missing.append(golden)
            continue
        rows.append(BacktestRow(golden=golden, card=card))

    rows.sort(
        key=lambda row: (
            row.card.announcement.published_at or row.card.announcement.first_seen_at,
            row.golden.source.value,
            row.golden.external_id,
        )
    )
    labelled_keys = set(labels)
    unlabelled = tuple(card for card in window_cards if _card_key(card) not in labelled_keys)

    duplicate_groups: dict[tuple[str, str], list[CardView]] = {}
    for card in window_cards:
        normalised = _normalise_title(card.announcement.title)
        # Avoid false duplicate groups from non-Latin titles that normalise to only
        # a year/number (e.g. Macau statistics releases). Include the HKT publication
        # date so similarly titled circulars for different regimes/dates stay separate.
        if len(normalised) >= 25:
            published = card.announcement.published_at or card.announcement.first_seen_at
            hkt_date = ensure_utc(published).astimezone(HKT).date().isoformat()
            duplicate_groups.setdefault((normalised, hkt_date), []).append(card)
    duplicates = tuple(tuple(group) for group in duplicate_groups.values() if len(group) > 1)

    tp = fp = fn = tn = 0
    rating_exact = rating_total = overrated = underrated = false_high = 0
    tag_line_exact = tag_regulator_exact = tag_total = 0
    fallback_count = unanalysed_count = system_relevant = 0
    manual_relevant = sum(1 for row in rows if row.golden.relevant)
    manual_ignore = len(rows) - manual_relevant

    for row in rows:
        analysis = row.analysis
        if analysis is None:
            unanalysed_count += 1
            if row.golden.relevant:
                rating_total += 1
                fn += 1
            else:
                tn += 1
            continue
        if analysis.analysis_method == AnalysisMethod.HEURISTIC_FALLBACK:
            fallback_count += 1
        predicted = row.system_relevant
        if predicted:
            system_relevant += 1
        if row.golden.relevant and predicted:
            tp += 1
            rating_total += 1
            if analysis.impact == row.golden.impact:
                rating_exact += 1
            elif analysis.impact in _IMPACT_RANK and row.golden.impact in _IMPACT_RANK:
                if _IMPACT_RANK[analysis.impact] > _IMPACT_RANK[row.golden.impact]:
                    overrated += 1
                else:
                    underrated += 1
            if analysis.impact == Impact.HIGH and row.golden.impact != Impact.HIGH:
                false_high += 1
            tag_total += 1
            if set(analysis.business_lines) == set(row.golden.business_lines):
                tag_line_exact += 1
            if set(analysis.regulators) == set(row.golden.regulators):
                tag_regulator_exact += 1
        elif row.golden.relevant and not predicted:
            fn += 1
            rating_total += 1
        elif not row.golden.relevant and predicted:
            fp += 1
        else:
            tn += 1

    recall = tp / (tp + fn) if (tp + fn) else None
    precision = tp / (tp + fp) if (tp + fp) else None
    rating_agreement = rating_exact / rating_total if rating_total else None
    metrics = BacktestMetrics(
        labelled=len(labels),
        collected=len(rows),
        missing_labels=len(missing),
        unlabelled_cards=len(unlabelled),
        manual_relevant=manual_relevant,
        manual_ignore=manual_ignore,
        system_relevant=system_relevant,
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        recall=recall,
        precision=precision,
        rating_exact=rating_exact,
        rating_total=rating_total,
        rating_agreement=rating_agreement,
        overrated=overrated,
        underrated=underrated,
        false_high=false_high,
        tag_line_exact=tag_line_exact,
        tag_regulator_exact=tag_regulator_exact,
        tag_total=tag_total,
        fallback_count=fallback_count,
        unanalysed_count=unanalysed_count,
    )
    return BacktestResult(
        window_start=start,
        window_end=end,
        generated_at=generated_at,
        rows=tuple(rows),
        missing=tuple(missing),
        unlabelled=unlabelled,
        duplicates=duplicates,
        metrics=metrics,
    )


def _fmt_pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _fmt_rate(numerator: int, denominator: int) -> str:
    return (
        f"{numerator}/{denominator} ({_fmt_pct(numerator / denominator if denominator else None)})"
    )


def _fmt_ts(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M UTC")


def _manual_label(golden: GoldenItem) -> str:
    tags = ", ".join([*golden.business_lines, *golden.regulators]) or "—"
    return f"{golden.impact.value} · {tags}"


def _system_label(row: BacktestRow) -> str:
    if row.analysis is None:
        return "Unanalysed"
    tags = ", ".join(row.system_tags) or "—"
    return f"{row.analysis.impact.value} · {tags}"


def _escape_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").strip()


def row_issues(row: BacktestRow) -> list[str]:
    issues: list[str] = []
    if row.analysis is None:
        return ["Unanalysed"]
    if row.golden.relevant and not row.system_relevant:
        issues.append("Missed relevant")
    if not row.golden.relevant and row.system_relevant:
        issues.append("False positive")
    if row.golden.relevant and row.system_relevant:
        if row.system_impact != row.golden.impact:
            issues.append(f"Rating: manual {row.golden.impact.value}, system {row.system_impact}")
        if set(row.analysis.business_lines) != set(row.golden.business_lines):
            issues.append("Business-line tags differ")
        if set(row.analysis.regulators) != set(row.golden.regulators):
            issues.append("Regulator tags differ")
    if row.analysis.analysis_method == AnalysisMethod.HEURISTIC_FALLBACK:
        issues.append("Heuristic fallback")
    return issues


def render_backtest_markdown(
    result: BacktestResult,
    *,
    title: str = "Part 4 Backtest",
    notes: list[str] | None = None,
) -> str:
    metrics = result.metrics
    lines: list[str] = [
        f"# {title}",
        "",
        f"**Window:** {_fmt_ts(result.window_start)} → {_fmt_ts(result.window_end)}  ",
        f"**Generated:** {_fmt_ts(result.generated_at)}  ",
        "**Comparison:** stored latest analysis vs manual golden labels.",
        "",
    ]
    if notes:
        lines.extend([f"- {note}" for note in notes])
        lines.append("")

    lines += [
        "## Summary metrics",
        "",
        "| Metric | Result |",
        "|---|---|",
        f"| Labelled items | {metrics.labelled} |",
        f"| Collected and matched in window | {metrics.collected} |",
        f"| Manual relevant / Ignore | {metrics.manual_relevant} / {metrics.manual_ignore} |",
        f"| System relevant (caught) | {metrics.system_relevant} |",
        f"| Relevant caught (TP) | {metrics.tp} |",
        f"| Missed relevant (FN) | {metrics.fn} |",
        f"| False positives (FP) | {metrics.fp} |",
        f"| Correct ignores (TN) | {metrics.tn} |",
        f"| Recall | {_fmt_pct(metrics.recall)} |",
        f"| Precision | {_fmt_pct(metrics.precision)} |",
        f"| Rating exact agreement | {_fmt_rate(metrics.rating_exact, metrics.rating_total)} |",
        f"| Overrated / underrated (caught) | {metrics.overrated} / {metrics.underrated} |",
        f"| False High alarms | {metrics.false_high} |",
        f"| Business-line tag exact | {_fmt_rate(metrics.tag_line_exact, metrics.tag_total)} |",
        f"| Regulator tag exact | {_fmt_rate(metrics.tag_regulator_exact, metrics.tag_total)} |",
        f"| Heuristic fallback | {metrics.fallback_count} |",
        "| Unanalysed / missing / unlabelled | "
        f"{metrics.unanalysed_count} / {metrics.missing_labels} / {metrics.unlabelled_cards} |",
        "",
        "## What it caught",
        "",
    ]
    if result.caught_rows:
        lines += [
            "| Date | Source | Title | Manual label | System label | Flags |",
            "|---|---|---|---|---|---|",
        ]
        for row in result.caught_rows:
            lines.append(
                "| "
                + " | ".join(
                    [
                        format_date(
                            row.card.announcement.published_at
                            or row.card.announcement.first_seen_at
                        ),
                        row.golden.source.value,
                        _escape_cell(row.card.announcement.title)[:110],
                        _manual_label(row.golden),
                        _system_label(row),
                        "; ".join(row_issues(row)) or "match",
                    ]
                )
                + " |"
            )
    else:
        lines.append("No relevant items caught.")
    lines += ["", "## What it missed", ""]
    if result.missed_rows:
        lines += [
            "| Date | Source | Title | Manual label | System | Why manual review caught it |",
            "|---|---|---|---|---|---|",
        ]
        for row in result.missed_rows:
            lines.append(
                "| "
                + " | ".join(
                    [
                        format_date(
                            row.card.announcement.published_at
                            or row.card.announcement.first_seen_at
                        ),
                        row.golden.source.value,
                        _escape_cell(row.card.announcement.title)[:110],
                        _manual_label(row.golden),
                        _system_label(row),
                        _escape_cell(row.golden.rationale) or "—",
                    ]
                )
                + " |"
            )
    else:
        lines.append("No missed relevant items.")

    issue_rows = [row for row in result.rows if row.analysis is not None and row_issues(row)]
    lines += ["", "## What it got wrong", ""]
    if issue_rows:
        lines += [
            "| Date | Source | Title | Issue | Manual | System |",
            "|---|---|---|---|---|---|",
        ]
        for row in issue_rows:
            lines.append(
                "| "
                + " | ".join(
                    [
                        format_date(
                            row.card.announcement.published_at
                            or row.card.announcement.first_seen_at
                        ),
                        row.golden.source.value,
                        _escape_cell(row.card.announcement.title)[:100],
                        "; ".join(row_issues(row)),
                        _manual_label(row.golden),
                        _system_label(row),
                    ]
                )
                + " |"
            )
    else:
        lines.append("No false positives, rating mismatches, tag mismatches or fallback items.")

    lines += ["", "## Duplicate candidates", ""]
    if result.duplicates:
        lines += [
            "| Normalised title | Source / ID | Impact | Tags |",
            "|---|---|---|---|",
        ]
        for group in result.duplicates:
            first = _normalise_title(group[0].announcement.title)[:100]
            for card in group:
                analysis = card.analysis
                impact = analysis.impact.value if analysis else "—"
                tags = ", ".join(analysis.tags) if analysis else "—"
                lines.append(
                    f"| {_escape_cell(first)} | {card.announcement.source.value} / "
                    f"{_escape_cell(card.announcement.external_id)} | {impact} | {tags} |"
                )
    else:
        lines.append("No duplicate-title candidates detected.")

    lines += ["", "## Coverage and labelling status", ""]
    if result.missing:
        lines.append(f"- Golden items not collected in window: **{len(result.missing)}**")
        for item in result.missing:
            lines.append(f"  - `{item.key}` — {item.impact.value}")
    else:
        lines.append("- Every golden label matched a collected card in the window.")
    if result.unlabelled:
        lines.append(
            f"- Collected cards in window without a manual label: **{len(result.unlabelled)}**"
        )
        for card in result.unlabelled[:30]:
            lines.append(
                f"  - {card.announcement.source.value} `{card.announcement.external_id}` — "
                f"{_escape_cell(card.announcement.title)[:110]}"
            )
    else:
        lines.append("- Every collected card in the window has a manual label.")
    lines += [
        "",
        "## Item-level comparison",
        "",
        "| Date | Source | ID | Title | Manual | System | Method | Rationale |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in result.rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    format_date(
                        row.card.announcement.published_at or row.card.announcement.first_seen_at
                    ),
                    row.golden.source.value,
                    _escape_cell(row.golden.external_id),
                    _escape_cell(row.card.announcement.title)[:100],
                    _manual_label(row.golden),
                    _system_label(row),
                    row.system_method,
                    _escape_cell(row.golden.rationale)[:180] or "—",
                ]
            )
            + " |"
        )
    if result.missing:
        for golden in result.missing:
            lines.append(
                f"| — | {golden.source.value} | {_escape_cell(golden.external_id)} | "
                f"(not collected) | {_manual_label(golden)} | — | — | "
                f"{_escape_cell(golden.rationale)[:180] or '—'} |"
            )
    lines.append("")
    return "\n".join(lines)
