"""Tests for the QualitativeResponse schema and numeric-leak regex.

These tests verify the project's #1 invariant: the LLM must NEVER produce
numerics. The regex catches currency, percentages, probabilities, fractions,
counts, multipliers, and approximated quantities.

If ANY of these tests fail, the core invariant is broken — the LLM could
leak numerics into qualitative fields, violating the hard separation
contract in docs/METHODOLOGY.md § 1.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from uzys_synth_consumer.llm.schema import (
    NumericLeakError,
    QualitativeResponse,
    TrialIntent,
    _check_numeric_leak,
)


def _clean_fields(**overrides: str) -> dict[str, str | TrialIntent]:
    base: dict[str, str | TrialIntent] = {
        "segment_label": "test_segment",
        "comprehension": "The service is a streaming platform for Korean consumers who enjoy media.",
        "problem_relevance": "Fragmented subscriptions are a familiar frustration in this market.",
        "perceived_value": "Unified management and curated discovery appear genuinely useful.",
        "trial_intent": TrialIntent.LEANING_TOWARD,
        "qualitative_reason": "The features address real pain points around managing multiple subscriptions and finding relevant content efficiently and conveniently for households.",
    }
    for k, v in overrides.items():
        base[k] = v
    return base


def test_clean_response_validates_successfully() -> None:
    resp = QualitativeResponse(**_clean_fields())
    assert resp.trial_intent is TrialIntent.LEANING_TOWARD


def test_response_rejects_extra_fields() -> None:
    with pytest.raises(ValidationError, match="extra"):
        QualitativeResponse(**_clean_fields(secret_field="disallowed"))


@pytest.mark.parametrize(
    "leak_text,leak_class",
    [
        ("Costs 9900원 per month", "currency"),
        ("About $5 per month", "currency"),
        ("Priced at 14,000 KRW", "currency"),
        ("Adoption rate of 70%", "percentage"),
        ("30퍼센트 will subscribe", "percentage"),
        ("probability 0.8 of signing up", "probability"),
        ("3 out of 5 users", "fraction_ratio"),
        ("3/5 respondents", "fraction_ratio"),
        ("약 5000명이 가입", "count_with_unit"),
        ("10명의 사용자", "count_with_unit"),
        ("2배 더 비싸다", "multiplier"),
        ("approximately 3000 people", "approximated_number"),
        # F2: Korean number word bypasses (persona review)
        ("오십프로의 사용자가 구독", "percentage"),
        ("백퍼센트 확신한다", "percentage"),
        ("삼분의일이 동의한다", "korean_fraction"),
    ],
)
def test_numeric_leak_rejected(leak_text: str, leak_class: str) -> None:
    """Each pattern class must be caught by the regex validator."""
    with pytest.raises((NumericLeakError, ValidationError)) as exc_info:
        _check_numeric_leak(leak_text, "test_field")
    assert leak_class in str(exc_info.value) or "Numeric leak" in str(exc_info.value)


def test_numeric_leak_in_comprehension_rejected() -> None:
    with pytest.raises(ValidationError, match="Numeric leak"):
        QualitativeResponse(**_clean_fields(
            comprehension="This service costs 9900원 per month for Korean consumers."
        ))


def test_numeric_leak_in_perceived_value_rejected() -> None:
    with pytest.raises(ValidationError, match="Numeric leak"):
        QualitativeResponse(**_clean_fields(
            perceived_value="The value at 70% adoption rate seems compelling for this segment."
        ))


def test_numeric_leak_in_qualitative_reason_rejected() -> None:
    with pytest.raises(ValidationError, match="Numeric leak"):
        QualitativeResponse(**_clean_fields(
            qualitative_reason="About 3 out of 5 users would find this useful for their daily media consumption habits and household preferences."
        ))


def test_trial_intent_must_be_valid_enum() -> None:
    with pytest.raises(ValidationError):
        QualitativeResponse(**_clean_fields(trial_intent="definitely"))  # not a valid value


def test_field_length_constraints_enforced() -> None:
    with pytest.raises(ValidationError, match="at least"):
        QualitativeResponse(**_clean_fields(comprehension="too short"))


def test_clean_korean_text_passes() -> None:
    """Korean qualitative text without numerics must pass cleanly."""
    resp = QualitativeResponse(**_clean_fields(
        comprehension="이 서비스는 한국 소비자에게 친숙한 미디어 환경을 제공합니다.",
        problem_relevance="다중 구독 관리의 번거로움은 이 시장에서 잘 알려진 문제입니다.",
        perceived_value="통합 관리와 맞춤형 추천은 실용적인 가치를 제공합니다.",
        qualitative_reason="이 세그먼트의 소비자들은 구독 관리를 단순화하는 서비스를 환영하는 편입니다. 가족 중심 프로필과 현지화된 추천 기능은 실제 니즈와 부합합니다. 주요 장애물은 기존 이용 습관에서 전환하는 비용이지만, 전반적인 방향성은 긍정적입니다.",
    ))
    assert resp.segment_label == "test_segment"


def test_year_mentions_pass() -> None:
    """Years (like 2024) in context should not be flagged as numeric leaks."""
    resp = QualitativeResponse(**_clean_fields(
        comprehension="Building on trends observed since 2024, Korean consumers show growing interest in unified media platforms."
    ))
    assert "2024" in resp.comprehension
