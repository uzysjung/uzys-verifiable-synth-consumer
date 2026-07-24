"""Tests for the qualitative-response generator."""

from __future__ import annotations

import pytest

from uzys_synth_consumer.llm.generator import (
    GeneratorModeError,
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


def test_live_generator_raises_not_implemented(
    test_service_brief,
    test_decision_report,
) -> None:
    with pytest.raises(NotImplementedError, match="Live"):
        generate_qualitative_response(
            service_brief=test_service_brief,
            prediction=test_decision_report.predictions[0],
            generator_mode="openai",
        )
