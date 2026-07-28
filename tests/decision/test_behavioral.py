"""Tests for behavioral variable encoding."""

from __future__ import annotations

from uzys_synth_consumer.decision.behavioral import (
    BEHAVIORAL_VAR_NAMES,
    encode_behavioral,
)


def test_encode_returns_all_nine_vars() -> None:
    result = encode_behavioral({})
    assert set(result.keys()) == set(BEHAVIORAL_VAR_NAMES)
    assert len(BEHAVIORAL_VAR_NAMES) == 9


def test_encode_missing_returns_all_zeros() -> None:
    """A consumer with no behavioral columns gets neutral 0.0 everywhere."""
    result = encode_behavioral({})
    assert all(v == 0.0 for v in result.values())


def test_encode_none_value_returns_zero() -> None:
    result = encode_behavioral({"internet_at_home": None})
    assert result["internet_at_home"] == 0.0


def test_binary_encoding() -> None:
    yes = encode_behavioral({"internet_at_home": "yes"})
    no = encode_behavioral({"internet_at_home": "no"})
    assert yes["internet_at_home"] == 1.0
    assert no["internet_at_home"] == 0.0


def test_binary_unknown_value_returns_zero() -> None:
    result = encode_behavioral({"digital_edu_demand_basic": "maybe"})
    assert result["digital_edu_demand_basic"] == 0.0


def test_ordinal_recency_monotonic() -> None:
    """within_month > over_month > never (higher = more engaged)."""
    within = encode_behavioral({"internet_recency": "within_month"})
    over = encode_behavioral({"internet_recency": "over_month"})
    never = encode_behavioral({"internet_recency": "never"})
    assert within["internet_recency"] > over["internet_recency"] > never["internet_recency"]


def test_ordinal_likert_four_levels() -> None:
    levels = ["never", "rarely", "sometimes", "often"]
    prev = -1.0
    for level in levels:
        result = encode_behavioral({"media_content_use_mobile": level})
        val = result["media_content_use_mobile"]
        assert val > prev
        prev = val


def test_ordinal_edu_awareness_monotonic() -> None:
    """participated > aware_no_participation > heard_vaguely > never_heard."""
    levels = ["never_heard", "heard_vaguely", "aware_no_participation", "participated"]
    prev = -1.0
    for level in levels:
        result = encode_behavioral({"digital_edu_awareness": level})
        val = result["digital_edu_awareness"]
        assert val > prev
        prev = val


def test_numeric_days_normalized_to_unit_interval() -> None:
    result = encode_behavioral({"smartphone_use_days_per_month": 15})
    assert result["smartphone_use_days_per_month"] == 15.0 / 31.0


def test_numeric_days_clamped_to_one() -> None:
    result = encode_behavioral({"smartphone_use_days_per_month": 31})
    assert result["smartphone_use_days_per_month"] == 1.0


def test_numeric_days_over_31_clamped() -> None:
    result = encode_behavioral({"pc_use_days_per_month": 50})
    assert result["pc_use_days_per_month"] == 1.0


def test_numeric_days_zero_returns_zero() -> None:
    result = encode_behavioral({"tablet_use_days_per_month": 0})
    assert result["tablet_use_days_per_month"] == 0.0


def test_numeric_non_numeric_value_returns_zero() -> None:
    result = encode_behavioral({"pc_use_days_per_month": "not_a_number"})
    assert result["pc_use_days_per_month"] == 0.0


def test_full_consumer_encoding() -> None:
    consumer = {
        "internet_at_home": "yes",
        "internet_recency": "within_month",
        "pc_use_days_per_month": 10,
        "smartphone_use_days_per_month": 30,
        "tablet_use_days_per_month": 0,
        "media_content_use_pc": "sometimes",
        "media_content_use_mobile": "often",
        "digital_edu_awareness": "participated",
        "digital_edu_demand_basic": "no",
    }
    result = encode_behavioral(consumer)
    assert result["internet_at_home"] == 1.0
    assert result["internet_recency"] == 2.0
    assert abs(result["pc_use_days_per_month"] - 10.0 / 31.0) < 1e-9
    assert abs(result["smartphone_use_days_per_month"] - 30.0 / 31.0) < 1e-9
    assert result["tablet_use_days_per_month"] == 0.0
    assert result["media_content_use_pc"] == 2.0
    assert result["media_content_use_mobile"] == 3.0
    assert result["digital_edu_awareness"] == 3.0
    assert result["digital_edu_demand_basic"] == 0.0
