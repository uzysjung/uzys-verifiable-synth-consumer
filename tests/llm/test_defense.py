"""Tests for the 5-layer numeric-leak defense."""

from __future__ import annotations

from uzys_synth_consumer.llm.defense import (
    audit_population_distribution,
    constitutional_critic_check,
    cove_consistency_check,
    run_all_defenses,
)
from uzys_synth_consumer.llm.schema import QualitativeResponse, TrialIntent


def _make_response(
    *,
    intent: TrialIntent = TrialIntent.LEANING_TOWARD,
    reason: str | None = None,
) -> QualitativeResponse:
    default_reason = (
        "The features address real pain points around managing subscriptions "
        "and finding relevant content efficiently and conveniently for households."
    )
    return QualitativeResponse(
        segment_label="test",
        comprehension="The service is a streaming platform for Korean consumers who enjoy media daily.",
        problem_relevance="Fragmented subscriptions are a familiar frustration in this competitive market.",
        perceived_value="Unified management and curated discovery appear genuinely useful and appealing.",
        trial_intent=intent,
        qualitative_reason=reason or default_reason,
    )


def test_constitutional_critic_passes_clean_response() -> None:
    response = _make_response()
    result = constitutional_critic_check(response)
    assert result.passed
    assert result.layer == "constitutional_critic"


def test_constitutional_critic_catches_vast_majority() -> None:
    response = _make_response(
        reason="The vast majority of users find this service useful and appealing for everyday media consumption across their household devices and viewing habits overall."
    )
    result = constitutional_critic_check(response)
    assert not result.passed
    assert "implies quantity" in result.detail


def test_constitutional_critic_catches_korean_daedasu() -> None:
    response = _make_response(
        reason="대다수의 소비자가 이 서비스를 유용하다고 생각하며 가족 단위 시청에 적합하다고 평가하는 경향이 있습니다."
    )
    result = constitutional_critic_check(response)
    assert not result.passed


def test_cove_consistency_passes_aligned_sentiment() -> None:
    response = _make_response(
        intent=TrialIntent.WOULD_DEFINITELY_TRY,
        reason="This service is genuinely useful and valuable for households wanting better media management with convenient features.",
    )
    result = cove_consistency_check(response)
    assert result.passed


def test_cove_consistency_flags_contradiction() -> None:
    """Positive intent with purely negative reason should fail."""
    response = _make_response(
        intent=TrialIntent.WOULD_DEFINITELY_TRY,
        reason="This service is disappointing and poor quality with broken features that seem useless for most households wanting better media experiences.",
    )
    result = cove_consistency_check(response)
    assert not result.passed
    assert "conflicts" in result.detail


def test_run_all_defenses_returns_four_layers() -> None:
    response = _make_response()
    result = run_all_defenses(response)
    assert len(result.layers) == 3
    assert result.all_passed


def test_population_audit_passes_when_within_tolerance() -> None:
    responses = [
        _make_response(intent=TrialIntent.LEANING_TOWARD),
        _make_response(intent=TrialIntent.NEUTRAL),
    ]
    result = audit_population_distribution(responses, expected_p_signup=0.55)
    assert result.passed


def test_population_audit_rejects_moderate_divergence() -> None:
    """Tightened tolerance (F3): delta=0.20 must fail.

    Before F3, tolerance=0.30 let implied=0.575 pass for expected=0.375
    (delta=0.20). That allowed a roughly 50% relative overstatement of
    intent — too permissive for the 5-band scheme. Default 0.15 rejects it.
    """
    responses = [
        _make_response(intent=TrialIntent.LEANING_TOWARD),
        _make_response(intent=TrialIntent.NEUTRAL),
    ]
    result = audit_population_distribution(responses, expected_p_signup=0.375)
    assert not result.passed


def test_population_audit_fails_when_divergent() -> None:
    """LLM says 90% would-try but statistical P(signup)=0.10 → leak."""
    responses = [_make_response(intent=TrialIntent.WOULD_DEFINITELY_TRY)] * 10
    result = audit_population_distribution(responses, expected_p_signup=0.10, tolerance=0.25)
    assert not result.passed
    assert "delta" in result.detail


def test_population_audit_handles_empty_responses() -> None:
    result = audit_population_distribution([], expected_p_signup=0.30)
    assert result.passed
