"""Tests for the qualitative-response generator."""

from __future__ import annotations

import pytest

from uzys_synth_consumer.llm.generator import (
    GeneratorModeError,
    generate_qualitative_response,
    resolve_generator_mode,
)
from uzys_synth_consumer.llm.schema import QualitativeResponse, TrialIntent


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
    """P(signup)=0.223 → leaning-against; P(signup)=0.60 → would-definitely-try."""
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
    """The stub response must pass the numeric-leak validator (layer 1)."""
    response = generate_qualitative_response(
        service_brief=test_service_brief,
        prediction=test_decision_report.predictions[0],
        generator_mode="stub",
    )
    # If this doesn't raise, the stub is clean
    assert response.comprehension
    assert response.qualitative_reason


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
