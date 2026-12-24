"""Analyzer implementations and selection factory."""

from __future__ import annotations

from app.application.ports import Analyzer
from app.config import Settings
from app.infrastructure.analyzers.heuristic import HeuristicAnalyzer
from app.infrastructure.analyzers.llm import LLMAnalyzer


def build_analyzer(settings: Settings) -> Analyzer:
    """Use the LLM when a key is configured, otherwise the deterministic fallback."""
    if settings.llm_enabled and settings.llm_api_key:
        return LLMAnalyzer(
            api_key=settings.llm_api_key,
            base_url=settings.llm_base_url,
            model=settings.llm_model,
            timeout_seconds=settings.llm_timeout_seconds,
        )
    return HeuristicAnalyzer()
