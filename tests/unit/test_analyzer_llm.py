"""LLM analyzer: validation, one repair retry, fallback and factory selection."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from app.config import Settings
from app.domain.models import AnalysisMethod, DocType, Impact, Regulator, Source
from app.infrastructure.analyzers import build_analyzer
from app.infrastructure.analyzers.heuristic import HeuristicAnalyzer
from app.infrastructure.analyzers.llm import LLMAnalyzer, parse_json_object
from tests.factories import make_announcement

VALID = json.loads(
    (
        Path(__file__).resolve().parent.parent / "fixtures" / "analysis" / "llm_valid_response.json"
    ).read_text(encoding="utf-8")
)


class FakeCompletions:
    def __init__(self, responses: list[Any]) -> None:
        self.responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=response))])


class FakeClient:
    def __init__(self, responses: list[Any]) -> None:
        self.completions = FakeCompletions(responses)
        self.calls = self.completions.calls
        self.chat = SimpleNamespace(completions=self.completions)


def make_llm(responses: list[Any]) -> tuple[LLMAnalyzer, FakeClient]:
    client = FakeClient(responses)
    analyzer = LLMAnalyzer(
        api_key="test-key",
        base_url="https://example.invalid/v1",
        model="test-model",
        client=client,
    )
    return analyzer, client


def test_valid_llm_response_is_validated_with_provenance_and_prompt() -> None:
    analyzer, client = make_llm([json.dumps(VALID)])
    announcement = make_announcement()
    result = analyzer.analyze(announcement)
    assert result.relevant is True
    assert result.impact == Impact.HIGH
    assert result.analysis_method == AnalysisMethod.LLM
    assert result.model_name == "test-model"
    assert result.prompt_version == "analysis-v4"
    assert result.regulators == [Regulator.MPFA]
    assert result.evidence_quotes == ["registered intermediaries must review access controls"]
    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["model"] == "test-model"
    assert call["temperature"] == 0.1
    system = call["messages"][0]["content"]
    user = call["messages"][1]["content"]
    assert "UNTRUSTED DATA" in system
    assert "<<<ANNOUNCEMENT_TEXT>>>" in user
    assert announcement.title in user
    assert "registered intermediaries" in user


def test_prompt_v4_contains_researched_gum_context_and_regulator_tags() -> None:
    from app.infrastructure.analyzers.prompts import PROMPT_VERSION, SYSTEM_PROMPT

    assert PROMPT_VERSION == "analysis-v4"
    for phrase in [
        "900+ corporate clients",
        "MPF account consolidation",
        "group medical/life/disability",
        "PowerUp and MVP",
        "GUM MPF Performance Index",
        'regulators: subset of ["MPFA", "IA", "SFC", "AMCM"]',
        "Do NOT tag by geography",
        "GUM is not an SFC-licensed fund manager",
        "virtual-asset firms about their own securities",
        "joint regulator public warnings",
        "VASP client-asset withdrawals/custody",
        "General public anti-fraud, NFC or payment-scam",
    ]:
        assert phrase in SYSTEM_PROMPT
    assert '"geography"' not in SYSTEM_PROMPT
    assert "Hong Kong | Macau | Unknown" not in SYSTEM_PROMPT


def test_fenced_json_is_accepted() -> None:
    assert parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}


def test_invalid_json_retries_once_with_repair_message_then_succeeds() -> None:
    analyzer, client = make_llm(["not json at all", json.dumps(VALID)])
    result = analyzer.analyze(make_announcement())
    assert result.analysis_method == AnalysisMethod.LLM
    assert result.impact == Impact.HIGH
    assert len(client.calls) == 2
    second_messages = client.calls[1]["messages"]
    assert second_messages[-2]["role"] == "assistant"
    assert second_messages[-2]["content"] == "not json at all"
    assert second_messages[-1]["role"] == "user"
    assert "failed validation" in second_messages[-1]["content"].lower()


def test_schema_error_then_valid_repair_succeeds() -> None:
    invalid = dict(VALID, impact="Very High")
    analyzer, client = make_llm([json.dumps(invalid), json.dumps(VALID)])
    result = analyzer.analyze(make_announcement())
    assert result.analysis_method == AnalysisMethod.LLM
    assert len(client.calls) == 2


def test_two_invalid_responses_fall_back_to_heuristic() -> None:
    invalid = json.dumps(dict(VALID, impact="Very High"))
    analyzer, client = make_llm([invalid, invalid])
    result = analyzer.analyze(make_announcement())
    assert result.analysis_method == AnalysisMethod.HEURISTIC_FALLBACK
    assert result.model_name == "heuristic-v1"
    assert result.impact == Impact.UNRATED
    assert result.relevant is True
    assert result.confidence <= 0.55
    assert "LLM analysis failed after retry" in result.impact_reason
    assert len(client.calls) == 2


def test_api_timeout_falls_back_immediately() -> None:
    analyzer, client = make_llm([TimeoutError("timeout")])
    result = analyzer.analyze(make_announcement())
    assert result.analysis_method == AnalysisMethod.HEURISTIC_FALLBACK
    assert result.impact == Impact.UNRATED
    assert len(client.calls) == 1


def test_failed_llm_never_silently_ignores_heuristic_ignore() -> None:
    announcement = make_announcement(
        source=Source.SFC,
        external_id="sfc-data",
        title="SFC shares latest data on Hong Kong's 2026 markets",
        content="Quarterly market data release.",
        doc_type=DocType.NEWS,
    )
    analyzer, _ = make_llm([TimeoutError("timeout")])
    result = analyzer.analyze(announcement)
    assert result.analysis_method == AnalysisMethod.HEURISTIC_FALLBACK
    assert result.relevant is True
    assert result.impact == Impact.UNRATED
    assert result.what_changed
    assert "reviewer must check" in result.why_it_matters


def test_low_confidence_valid_response_is_downgraded_to_unrated() -> None:
    payload = dict(VALID, confidence=0.5)
    analyzer, _ = make_llm([json.dumps(payload)])
    result = analyzer.analyze(make_announcement())
    assert result.analysis_method == AnalysisMethod.LLM
    assert result.impact == Impact.UNRATED
    assert "confidence 0.50 is below 0.60" in result.impact_reason


def test_invented_evidence_is_dropped_and_result_downgraded() -> None:
    payload = dict(VALID, evidence_quotes=["a quote that does not appear in the source"])
    analyzer, _ = make_llm([json.dumps(payload)])
    result = analyzer.analyze(make_announcement())
    assert result.evidence_quotes == []
    assert result.impact == Impact.UNRATED
    assert "no verbatim evidence" in result.impact_reason


def test_factory_selects_heuristic_without_key() -> None:
    heuristic = build_analyzer(Settings())
    assert isinstance(heuristic, HeuristicAnalyzer)
    assert heuristic.mode == "heuristic"


def test_factory_selects_llm_when_key_is_present(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    class DummyLLM:
        mode = "llm"

        def __init__(self, **kwargs: Any) -> None:
            captured.update(kwargs)

    monkeypatch.setattr("app.infrastructure.analyzers.LLMAnalyzer", DummyLLM)
    llm = build_analyzer(
        Settings(
            llm_api_key="test-key",
            llm_base_url="https://example.invalid/v1",
            llm_model="test-model",
        )
    )
    assert llm.mode == "llm"
    assert captured == {
        "api_key": "test-key",
        "base_url": "https://example.invalid/v1",
        "model": "test-model",
        "timeout_seconds": 60,
    }


def test_user_prompt_allows_long_circulars_and_truncates_safely() -> None:
    from app.infrastructure.analyzers.prompts import MAX_SOURCE_CHARS, build_user_prompt

    assert MAX_SOURCE_CHARS == 30_000
    announcement = make_announcement(
        external_id="long-circular",
        content="Registered intermediaries must review access controls. " + "x" * 40_000,
    )
    prompt = build_user_prompt(announcement)
    assert "[truncated]" in prompt
    assert len(prompt) < 32_000
    assert "<<<ANNOUNCEMENT_TEXT>>>" in prompt
