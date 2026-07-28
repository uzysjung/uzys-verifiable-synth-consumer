"""Tests for the qualitative-response generator."""

from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

import pytest
from dotenv import load_dotenv
from pydantic import ValidationError

from uzys_synth_consumer.llm.generator import (
    GeneratorModeError,
    _LLMNarrative,
    generate_qualitative_response,
    resolve_generator_mode,
)
from uzys_synth_consumer.llm.schema import (
    NUMERIC_LEAK_PATTERNS,
    QualitativeResponse,
    TrialIntent,
)


def test_resolve_generator_mode_defaults_to_stub(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert resolve_generator_mode() == "stub"


def test_resolve_generator_mode_auto_detects_openai(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert resolve_generator_mode() == "openai"


def test_resolve_generator_mode_auto_detects_anthropic(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    assert resolve_generator_mode() == "anthropic"


def test_resolve_generator_mode_explicit_stub_overrides_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    assert resolve_generator_mode("stub") == "stub"


def test_resolve_generator_mode_rejects_unknown() -> None:
    with pytest.raises(GeneratorModeError, match="Unknown"):
        resolve_generator_mode("gemini")


def test_resolve_generator_mode_rejects_missing_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(GeneratorModeError, match="OPENAI_API_KEY"):
        resolve_generator_mode("openai")


def test_stub_generator_returns_valid_response(
    test_service_brief,
    test_decision_report,
) -> None:
    response = generate_qualitative_response(
        service_brief=test_service_brief,
        prediction=test_decision_report.predictions[0],
        generator_mode="stub",
    )
    assert isinstance(response, QualitativeResponse)
    assert response.segment_label == "all_consumers"
    assert len(response.comprehension) > 10


def test_stub_generator_maps_p_signup_to_trial_intent(
    test_service_brief,
    test_decision_report,
    high_signup_report,
) -> None:
    """P(signup)=0.223 → leaning-against; P(signup)=0.80 → would-definitely-try.

    Band boundaries are realigned to intent_weight midpoints (0.20/0.40/
    0.575/0.775) so that any p_signup in a band stays within the layer-5
    audit tolerance of |implied_weight - p_signup| ≤ 0.15.
    """
    low = generate_qualitative_response(
        service_brief=test_service_brief,
        prediction=test_decision_report.predictions[0],
        generator_mode="stub",
    )
    assert low.trial_intent in (TrialIntent.LEANING_AGAINST, TrialIntent.NEUTRAL)

    high = generate_qualitative_response(
        service_brief=test_service_brief,
        prediction=high_signup_report.predictions[0],
        generator_mode="stub",
    )
    assert high.trial_intent in (TrialIntent.WOULD_DEFINITELY_TRY, TrialIntent.LEANING_TOWARD)


def test_stub_response_contains_zero_numeric_leaks(
    test_service_brief,
    test_decision_report,
) -> None:
    """The stub response must pass every pattern in NUMERIC_LEAK_PATTERNS.

    This is a regression lock (F5): the stub is the fixture for all 5
    defense layers. If a new pattern is added (F2 Korean number-words,
    F15 bare decimals), this test verifies the stub does not regress.
    """
    response = generate_qualitative_response(
        service_brief=test_service_brief,
        prediction=test_decision_report.predictions[0],
        generator_mode="stub",
    )
    for field_name in (
        "comprehension",
        "problem_relevance",
        "perceived_value",
        "qualitative_reason",
    ):
        text = getattr(response, field_name)
        for leak_class, pattern in NUMERIC_LEAK_PATTERNS:
            match = pattern.search(text)
            assert match is None, (
                f"Field {field_name!r} leaked {leak_class!r}: {match.group()!r} "
                f"in text: {text!r}"
            )


def test_live_generator_anthropic_raises_not_implemented(
    test_service_brief,
    test_decision_report,
) -> None:
    with pytest.raises(NotImplementedError, match="anthropic"):
        generate_qualitative_response(
            service_brief=test_service_brief,
            prediction=test_decision_report.predictions[0],
            generator_mode="anthropic",
        )


def _patch_agent_with_narrative(narrative: _LLMNarrative) -> patch:
    """Patch pydantic_ai.Agent so run_sync returns the given narrative."""
    mock_result = MagicMock()
    mock_result.output = narrative

    mock_instance = MagicMock()
    mock_instance.run_sync.return_value = mock_result

    mock_cls = MagicMock(return_value=mock_instance)
    return patch("pydantic_ai.Agent", mock_cls)


_CLEAN_NARRATIVE = _LLMNarrative(
    comprehension="This streaming service offers curated content for households.",
    problem_relevance="Managing fragmented subscriptions is a familiar frustration.",
    perceived_value="The unified approach appeals to busy families seeking simplicity.",
    qualitative_reason=(
        "Consumers appreciate the convenience of consolidation but hesitate "
        "due to overlap with services they already use and enjoy."
    ),
)


def test_live_openai_constructs_response_from_llm(
    monkeypatch: pytest.MonkeyPatch,
    test_service_brief,
    test_decision_report,
) -> None:
    """Live openai mode: LLM produces narrative, engine owns trial_intent."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://test.example.com")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    with _patch_agent_with_narrative(_CLEAN_NARRATIVE):
        response = generate_qualitative_response(
            service_brief=test_service_brief,
            prediction=test_decision_report.predictions[0],
            generator_mode="openai",
        )

    assert isinstance(response, QualitativeResponse)
    assert response.segment_label == "all_consumers"
    assert response.comprehension == _CLEAN_NARRATIVE.comprehension
    assert response.qualitative_reason == _CLEAN_NARRATIVE.qualitative_reason


def test_live_openai_trial_intent_owned_by_engine(
    monkeypatch: pytest.MonkeyPatch,
    test_service_brief,
    test_decision_report,
) -> None:
    """P(signup)=0.223 → leaning-against. LLM never sets trial_intent."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://test.example.com")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    with _patch_agent_with_narrative(_CLEAN_NARRATIVE):
        response = generate_qualitative_response(
            service_brief=test_service_brief,
            prediction=test_decision_report.predictions[0],
            generator_mode="openai",
        )

    assert response.trial_intent == TrialIntent.LEANING_AGAINST


def test_live_openai_numeric_leak_caught_by_layer1(
    monkeypatch: pytest.MonkeyPatch,
    test_service_brief,
    test_decision_report,
) -> None:
    """If the LLM leaks numerics, QualitativeResponse construction aborts."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://test.example.com")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")

    leaky = _LLMNarrative(
        comprehension="This service costs 9900원 per month for basic access.",
        problem_relevance="Managing subscriptions is frustrating for many users.",
        perceived_value="The features are appealing to households with children.",
        qualitative_reason="Consumers find value in consolidation of their media apps.",
    )

    with _patch_agent_with_narrative(leaky), pytest.raises(ValidationError, match="Numeric leak"):
        generate_qualitative_response(
            service_brief=test_service_brief,
            prediction=test_decision_report.predictions[0],
            generator_mode="openai",
        )


@pytest.mark.slow
@pytest.mark.integration
class TestLLMLiveIntegration:
    """Real GLM 5.2 API call via z.ai OpenAI-compatible endpoint.

    Requires OPENAI_API_KEY + OPENAI_BASE_URL + OPENAI_MODEL in .env.
    Skipped automatically if the key is missing.
    """

    def test_live_glm_response_passes_all_defense_layers(
        self,
        test_service_brief,
        test_decision_report,
    ) -> None:
        load_dotenv()
        if not os.environ.get("OPENAI_API_KEY"):
            pytest.skip("OPENAI_API_KEY not set")

        response = generate_qualitative_response(
            service_brief=test_service_brief,
            prediction=test_decision_report.predictions[0],
            generator_mode="openai",
        )

        assert isinstance(response, QualitativeResponse)
        assert response.segment_label == "all_consumers"
        assert response.trial_intent == TrialIntent.LEANING_AGAINST

        for field_name in (
            "comprehension",
            "problem_relevance",
            "perceived_value",
            "qualitative_reason",
        ):
            text = getattr(response, field_name)
            for leak_class, pattern in NUMERIC_LEAK_PATTERNS:
                match = pattern.search(text)
                assert match is None, (
                    f"Field {field_name!r} leaked {leak_class!r}: "
                    f"{match.group()!r}"
                )
