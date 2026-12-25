"""OpenAI-compatible LLM analyzer with one repair retry and heuristic fallback."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from openai import OpenAI
from pydantic import ValidationError

from app.domain.models import (
    AnalysisMethod,
    AnalysisResult,
    Announcement,
    Impact,
)
from app.domain.rules import enforce_analysis_rules
from app.infrastructure.analyzers.heuristic import HeuristicAnalyzer
from app.infrastructure.analyzers.prompts import (
    MAX_SOURCE_CHARS,
    PROMPT_VERSION,
    SYSTEM_PROMPT,
    build_user_prompt,
)

logger = logging.getLogger(__name__)


class LLMAnalysisError(RuntimeError):
    """The LLM call or its validated output could not be completed."""


def parse_json_object(raw: str) -> dict[str, Any]:
    """Extract a JSON object from a model reply, tolerating code fences."""
    text = (raw or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("no JSON object found in model reply")
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    return data


class LLMAnalyzer:
    mode = "llm"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: int = 60,
        client: Any | None = None,
        fallback: HeuristicAnalyzer | None = None,
    ) -> None:
        self.model = model
        self.timeout_seconds = timeout_seconds
        self._client: Any = (
            client
            if client is not None
            else OpenAI(api_key=api_key, base_url=base_url, timeout=timeout_seconds)
        )
        self.fallback = fallback or HeuristicAnalyzer()

    def analyze(self, announcement: Announcement) -> AnalysisResult:
        try:
            return self._analyze_with_repair(announcement)
        except Exception as exc:  # includes API, timeout, JSON and schema failures
            logger.warning(
                "LLM analysis failed for %s item (%s): %s; using provisional fallback",
                announcement.source.value,
                type(exc).__name__,
                str(exc)[:200],
            )
            fallback_result = self.fallback.analyze(announcement)
            # A failed LLM call must never become a confident Low/High or a silent Ignore:
            # keep the heuristic draft for reviewer context, but flag it as Unrated.
            updates: dict[str, object] = {
                "analysis_method": AnalysisMethod.HEURISTIC_FALLBACK,
                "relevant": True,
                "impact": Impact.UNRATED,
                "impact_reason": (
                    "Unrated — needs review: LLM analysis failed after retry; "
                    "heuristic fallback is provisional."
                ),
                "confidence": min(fallback_result.confidence, 0.55),
                "what_changed": fallback_result.what_changed
                or ["LLM analysis failed; review the original source."],
            }
            if not fallback_result.relevant:
                updates["why_it_matters"] = (
                    "LLM analysis failed; a reviewer must check whether this item is relevant."
                )
                updates["recommended_action"] = (
                    "Review the original source and decide whether it is in scope."
                )
            return fallback_result.model_copy(update=updates)

    def _complete(self, messages: list[dict[str, str]]) -> str:
        response = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.1,
        )
        try:
            content = response.choices[0].message.content
        except (AttributeError, IndexError, TypeError) as exc:
            raise LLMAnalysisError("LLM response has no message content") from exc
        if not isinstance(content, str) or not content.strip():
            raise LLMAnalysisError("LLM returned an empty response")
        return content

    def _analyze_with_repair(self, announcement: Announcement) -> AnalysisResult:
        messages: list[dict[str, str]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": build_user_prompt(announcement, text_limit=MAX_SOURCE_CHARS),
            },
        ]
        last_error: Exception | None = None
        for attempt in range(2):
            raw = self._complete(messages)
            try:
                data = parse_json_object(raw)
                data["model_name"] = self.model
                data["prompt_version"] = PROMPT_VERSION
                data["analysis_method"] = AnalysisMethod.LLM.value
                result = AnalysisResult.model_validate(data)
                return enforce_analysis_rules(
                    result,
                    source=announcement.source,
                    title=announcement.title,
                    content=announcement.raw_content,
                )
            except (ValueError, ValidationError) as exc:
                last_error = exc
                if attempt == 0:
                    messages = [
                        *messages,
                        {"role": "assistant", "content": raw},
                        {
                            "role": "user",
                            "content": (
                                "Your previous answer failed validation: "
                                f"{exc}. Return ONLY the corrected JSON object that matches "
                                "the schema. Keep evidence_quotes verbatim from the input and "
                                "respect all word limits."
                            ),
                        },
                    ]
        raise LLMAnalysisError(
            f"LLM output failed validation after one repair attempt: {last_error}"
        )
