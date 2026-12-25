"""Deterministic offline analyzer.

This is the no-key fallback and the source of test fixtures. It is deliberately
conservative: unsupported items become Unrated/needs review rather than Low.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from app.domain.models import (
    AnalysisMethod,
    AnalysisResult,
    Announcement,
    BusinessLine,
    DocType,
    EvidenceBasis,
    Impact,
    KeyDate,
    Regulator,
    Source,
)
from app.domain.rules import enforce_analysis_rules
from app.domain.text import collapse_whitespace, word_count

MPF_KEYWORDS = (
    "mpf",
    "mandatory provident",
    "provident fund",
    "registered intermediary",
    "registered intermediaries",
    "mpf intermediary",
    "mpf intermediaries",
    "trustee",
    "trustees",
    "scheme member",
    "scheme members",
    "contribution",
    "contributions",
    "accrued benefits",
    "voluntary contribution",
    "voluntary contributions",
    "default investment strategy",
    "empf",
    "preserved benefits",
    "portability",
    "offsetting",
    "long service payment",
    "severance payment",
)

ORSO_KEYWORDS = (
    "orso",
    "occupational retirement",
    "occupational retirement scheme",
    "occupational retirement schemes",
    "retirement scheme",
    "retirement schemes",
    "voluntary contribution scheme",
    "voluntary contribution schemes",
)

INSURANCE_KEYWORDS = (
    "insurance",
    "insurer",
    "insurers",
    "intermediaries",
    "insurance intermediary",
    "insurance intermediaries",
    "broker",
    "brokers",
    "agency",
    "agent",
    "underwriting",
    "underwriter",
    "premium",
    "premiums",
    "policyholder",
    "policyholders",
    "claims",
    "reinsurance",
    "employee benefits",
    "corporate insurance",
    "life insurance",
    "general insurance",
    "health insurance",
    "medical insurance",
)

IGNORE_KEYWORDS = (
    "recruitment",
    "vacancy",
    "vacancies",
    "careers",
    "tender",
    "tenders",
    "procurement",
    "award",
    "awards",
    "appointment",
    "appointments",
    "speech",
    "speeches",
    "keynote",
    "forum",
    "conference",
    "seminar",
    "workshop",
    "statistics",
    "statistical",
    "annual report",
    "holiday",
    "office hours",
    "maintenance",
    "investor education",
    "scholarship",
    "competition",
    "celebration",
    "ceremony",
    "welcomes",
    "hosts",
    "signing ceremony",
    "memorandum of understanding",
)

HIGH_KEYWORDS = (
    "must ",
    "shall ",
    "required to",
    "requirement",
    "requirements",
    "obligation",
    "obligations",
    "conduct requirement",
    "licence",
    "license",
    "revoke",
    "revocation",
    "ban ",
    "bans ",
    "banned",
    "disciplinary",
    "sanction",
    "sanctions",
    "prohibition",
    "prohibited",
    "effective from",
    "effective on",
    "deadline",
    "penalty",
    "penalties",
    "new requirement",
    "new requirements",
    "compliance requirement",
    "reporting requirement",
    "reporting requirements",
    "levy",
    "fees",
)

MEDIUM_KEYWORDS = (
    "circular",
    "guideline",
    "guidelines",
    "guidance",
    "consultation",
    "proposal",
    "proposed",
    "review",
    "form",
    "forms",
    "reporting",
    "disclosure",
    "reminder",
    "notice",
    "arrangement",
    "arrangements",
    "process",
    "framework",
    "update",
    "cybersecurity",
    "cyber security",
    "risk management",
    "training",
    "sandbox",
)

OBLIGATION_HINTS = (
    "must ",
    "shall ",
    "required to",
    "requirement",
    "obligation",
    "effective",
    "deadline",
    "by ",
    "report",
    "ensure",
)

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
_DATE_PATTERNS = (
    re.compile(
        r"\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|"
        r"October|November|December)\s+\d{4}\b"
    ),
    re.compile(
        r"\b(?:January|February|March|April|May|June|July|August|September|October|"
        r"November|December)\s+\d{1,2},?\s+\d{4}\b"
    ),
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{1,2}/\d{1,2}/\d{4}\b"),
)


def _hits(lower: str, keywords: Iterable[str]) -> int:
    return sum(lower.count(keyword) for keyword in keywords)


def _trim_words(text: str, max_words: int) -> str:
    text = collapse_whitespace(text)
    if word_count(text) <= max_words:
        return text
    words = text.split()
    trimmed: list[str] = []
    count = 0
    for token in words:
        add = word_count(token)
        if count + add > max_words:
            break
        trimmed.append(token)
        count += add
    return " ".join(trimmed).rstrip(",;:") + ("…" if trimmed else "")


def _sentences(text: str) -> list[str]:
    if not text.strip():
        return []
    parts = [collapse_whitespace(part) for part in _SENTENCE_SPLIT_RE.split(text)]
    return [part for part in parts if len(part) >= 20]


def _sentence_score(sentence: str) -> int:
    lower = sentence.lower()
    score = _hits(lower, HIGH_KEYWORDS) * 3 + _hits(lower, MEDIUM_KEYWORDS) * 2
    score += _hits(lower, MPF_KEYWORDS) + _hits(lower, INSURANCE_KEYWORDS)
    score += _hits(lower, OBLIGATION_HINTS)
    return score


def _best_sentences(sentences: list[str], count: int = 2) -> list[str]:
    ranked = sorted(
        enumerate(sentences),
        key=lambda pair: (_sentence_score(pair[1]), -pair[0]),
        reverse=True,
    )
    chosen = [sentence for _, sentence in ranked[:count]]
    return chosen


def _fit_bullets(candidates: list[str], max_total_words: int = 60) -> list[str]:
    bullets: list[str] = []
    used_words = 0
    for candidate in candidates:
        if not candidate.strip():
            continue
        remaining = max_total_words - used_words
        if remaining <= 3:
            break
        bullet = _trim_words(candidate, min(30, remaining))
        if not bullet:
            continue
        bullets.append(bullet)
        used_words += word_count(bullet)
        if len(bullets) == 3:
            break
    return bullets


def _extract_key_dates(text: str) -> list[KeyDate]:
    found: list[str] = []
    for pattern in _DATE_PATTERNS:
        for match in pattern.findall(text):
            value = match.strip()
            if value and value not in found:
                found.append(value)
            if len(found) >= 3:
                break
        if len(found) >= 3:
            break
    return [KeyDate(label="Date mentioned in source", date=value) for value in found]


def _clip_quote(text: str, limit: int = 260) -> str:
    """Keep a verbatim prefix, cutting at a word boundary rather than mid-word."""
    clean = collapse_whitespace(text)
    if len(clean) <= limit:
        return clean
    cut = clean[:limit]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:")


def _evidence_quotes(
    title: str, content: str, sentences: list[str]
) -> tuple[list[str], EvidenceBasis]:
    if content.strip():
        chosen = _best_sentences(sentences, count=2)
        if not chosen:
            chosen = [content]
        quotes: list[str] = []
        for sentence in chosen:
            quote = _clip_quote(sentence)
            if quote and quote not in quotes:
                quotes.append(quote)
        if quotes:
            return quotes[:3], EvidenceBasis.CONTENT
    return [_clip_quote(title)], EvidenceBasis.TITLE


class HeuristicAnalyzer:
    mode = "heuristic"
    model_name = "heuristic-v1"
    prompt_version = "heuristic-v1"

    def analyze(self, announcement: Announcement) -> AnalysisResult:
        text = f"{announcement.title}\n{announcement.raw_content}".strip()
        is_chinese = announcement.language.lower().startswith("zh") or bool(
            re.search(r"[\u4e00-\u9fff]", announcement.title)
        )
        if is_chinese:
            result = self._chinese_result(announcement)
        else:
            result = self._english_result(announcement, text)
        return enforce_analysis_rules(
            result,
            source=announcement.source,
            title=announcement.title,
            content=announcement.raw_content,
        )

    def _ignore_result(self, announcement: Announcement, reason: str) -> AnalysisResult:
        return AnalysisResult(
            relevant=False,
            relevance_reason=reason,
            title_en=announcement.title,
            tldr=_trim_words(announcement.title, 40),
            what_changed=[],
            why_it_matters="Outside GUM's regulatory scope.",
            recommended_action="No action — outside GUM's regulatory scope.",
            key_dates=[],
            business_lines=[],
            regulators=[],
            impact=Impact.IGNORE,
            impact_reason=f"Ignore — {reason}",
            confidence=0.70,
            evidence_quotes=[],
            evidence_basis=EvidenceBasis.CONTENT,
            analysis_method=AnalysisMethod.HEURISTIC,
            model_name=self.model_name,
            prompt_version=self.prompt_version,
        )

    def _chinese_result(self, announcement: Announcement) -> AnalysisResult:
        combined = f"{announcement.title}\n{announcement.raw_content}"
        lines: list[BusinessLine] = []
        if any(
            keyword in combined
            for keyword in (
                "保險",
                "保單",
                "養老",
                "退休",
                "退休金",
                "公積金",
                "強積金",
                "社會保障",
            )
        ):
            lines.append(BusinessLine.INSURANCE_BENEFITS)
        basis = EvidenceBasis.CONTENT if announcement.raw_content.strip() else EvidenceBasis.TITLE
        return AnalysisResult(
            relevant=True,
            relevance_reason=(
                "AMCM (Macau) publication requires human review of the Chinese source."
            ),
            title_en=announcement.title,
            tldr=(
                "Chinese-language AMCM publication; LLM translation is required for a "
                "plain-English summary."
            ),
            what_changed=[
                "Read the original Chinese announcement; automated keyword analysis cannot "
                "confirm the specific rule or requirement."
            ],
            why_it_matters=(
                "Macau publication may affect clients with Macau staff; a reviewer must "
                "read the original."
            ),
            recommended_action="Review the original Chinese source and translate before routing.",
            key_dates=[],
            business_lines=lines,
            regulators=[Regulator.AMCM],
            impact=Impact.UNRATED,
            impact_reason=(
                "Unrated — needs review: Chinese-language item; LLM is required for a "
                "plain-English summary and calibrated rating."
            ),
            confidence=0.40,
            evidence_quotes=[announcement.title.strip()] if announcement.title.strip() else [],
            evidence_basis=basis,
            analysis_method=AnalysisMethod.HEURISTIC,
            model_name=self.model_name,
            prompt_version=self.prompt_version,
        )

    def _english_result(self, announcement: Announcement, text: str) -> AnalysisResult:
        title = announcement.title
        content = announcement.raw_content
        weighted = f"{title} {title} {content}".lower()

        mpf_hits = _hits(weighted, MPF_KEYWORDS)
        orso_hits = _hits(weighted, ORSO_KEYWORDS)
        insurance_hits = _hits(weighted, INSURANCE_KEYWORDS)
        lines: list[BusinessLine] = []
        if mpf_hits:
            lines.append(BusinessLine.MPF)
        if orso_hits:
            lines.append(BusinessLine.ORSO)
        if insurance_hits:
            lines.append(BusinessLine.INSURANCE_BENEFITS)

        is_macau = announcement.source == Source.AMCM or "macau" in weighted or "macao" in weighted
        regulators = [Regulator(announcement.source.value)]

        if not lines and not is_macau:
            if announcement.source == Source.SFC and announcement.doc_type in {
                DocType.NEWS,
                DocType.ENFORCEMENT,
            }:
                reason = "SFC news item with no MPF, ORSO or insurance/benefits link detected."
            else:
                reason = "No MPF, ORSO or insurance/benefits subject matter detected."
            return self._ignore_result(announcement, reason)

        ignore_hits = _hits(weighted, IGNORE_KEYWORDS)
        high_hits = _hits(weighted, HIGH_KEYWORDS)
        medium_hits = _hits(weighted, MEDIUM_KEYWORDS)
        total_regulatory = mpf_hits + orso_hits + insurance_hits

        routine_notice = ignore_hits >= 2 or (ignore_hits >= 1 and total_regulatory <= 1)
        has_obligation = any(hint in weighted for hint in OBLIGATION_HINTS[:7])
        if routine_notice and not has_obligation:
            return self._ignore_result(
                announcement,
                "Routine notice (event, appointment, statistics, speech or similar) outside "
                "GUM's actionable regulatory scope.",
            )

        if high_hits >= 2 or (high_hits >= 1 and medium_hits >= 1):
            impact = Impact.HIGH
            impact_reason = (
                "High — the announcement appears to change obligations, conduct or "
                "enforcement expectations for the affected business line."
            )
        elif high_hits >= 1 or medium_hits >= 1:
            impact = Impact.MEDIUM
            impact_reason = (
                "Medium — guidance, process or consultation update for the affected "
                "business line; review and route."
            )
        else:
            impact = Impact.LOW
            impact_reason = (
                "Low — informational update with no clear new obligation detected; "
                "archive and monitor."
            )

        sentences = _sentences(content)
        best = _best_sentences(sentences, count=2)
        key_sentence = best[0] if best else ""
        if key_sentence and word_count(title) <= 20:
            tldr = _trim_words(f"{title} — {key_sentence}", 40)
        else:
            tldr = _trim_words(title, 40)

        bullets = _fit_bullets(best if best else [title])
        if not bullets:
            bullets = [_trim_words(title, 30)]

        why_parts: list[str] = []
        if BusinessLine.MPF in lines:
            why_parts.append("Affects MPF plan rules and GUM's work as a registered intermediary.")
        if BusinessLine.ORSO in lines:
            why_parts.append(
                "Affects ORSO or voluntary contribution arrangements for client employers."
            )
        if BusinessLine.INSURANCE_BENEFITS in lines:
            why_parts.append("Affects employee benefits or corporate insurance advice.")
        if is_macau:
            why_parts.append("Relevant to clients with Macau staff.")
        if not why_parts:
            why_parts.append("May affect GUM's regulatory obligations or client advice.")
        why = _trim_words(" ".join(why_parts), 40)
        if impact == Impact.HIGH:
            why = _trim_words(f"{why} Review promptly.", 40)

        actions = {
            Impact.HIGH: (
                "Ask Compliance to assess the change and brief the affected business-line lead."
            ),
            Impact.MEDIUM: "Route the card to the relevant business-line lead for review.",
            Impact.LOW: "Archive for reference; no immediate action required.",
        }
        action = actions.get(impact, "Review and route to the relevant business-line lead.")

        if content.strip():
            confidence = 0.72
        elif announcement.source == Source.IA:
            confidence = 0.66
        else:
            confidence = 0.55

        quotes, basis = _evidence_quotes(title, content, sentences)
        tags_text = ", ".join(
            [line.value for line in lines] + [regulator.value for regulator in regulators]
        )
        relevance_reason = f"Matches GUM scope: {tags_text}."
        if routine_notice and impact != Impact.HIGH:
            relevance_reason += " Routine wording noted; confirm before acting."

        result = AnalysisResult(
            relevant=True,
            relevance_reason=relevance_reason,
            title_en=title,
            tldr=tldr,
            what_changed=bullets,
            why_it_matters=why,
            recommended_action=action,
            key_dates=_extract_key_dates(text),
            business_lines=lines,
            regulators=regulators,
            impact=impact,
            impact_reason=impact_reason,
            confidence=confidence,
            evidence_quotes=quotes,
            evidence_basis=basis,
            analysis_method=AnalysisMethod.HEURISTIC,
            model_name=self.model_name,
            prompt_version=self.prompt_version,
        )
        return result
