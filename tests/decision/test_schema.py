"""Schema tests for the decision module."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from uzys_synth_consumer.decision.schema import (
    AdoptionOutcome,
    BillingCycle,
    DecisionLayerPrediction,
    EvidenceProvenance,
    PricePoint,
    SegmentFilter,
)


def test_price_point_normalizes_annual_to_monthly() -> None:
    pp = PricePoint(
        name="annual", monthly_krw=95000, billing_cycle=BillingCycle.ANNUAL
    )
    assert pp.effective_monthly_krw == pytest.approx(95000 / 12)


def test_price_point_monthly_passthrough() -> None:
    pp = PricePoint(name="m", monthly_krw=9900)
    assert pp.effective_monthly_krw == 9900


def test_segment_filter_rejects_inverted_age_range() -> None:
    with pytest.raises(ValidationError, match="cannot exceed"):
        SegmentFilter(age_min=40, age_max=30)


def test_adoption_outcome_paid_given_signup() -> None:
    """paid_given_signup is None when no signup; 0/1 when signup."""
    assert AdoptionOutcome(task_id="t1", signup=False, paid=False).paid_given_signup is None
    assert AdoptionOutcome(task_id="t2", signup=True, paid=True).paid_given_signup == 1.0
    assert AdoptionOutcome(task_id="t3", signup=True, paid=False).paid_given_signup == 0.0


def test_decision_prediction_rejects_inconsistent_p_paid() -> None:
    """p_paid must equal p_signup * p_paid_given_signup."""
    with pytest.raises(ValidationError, match="p_paid"):
        DecisionLayerPrediction(
            segment_label="s",
            n_consumers=100,
            p_signup=0.5,
            p_paid_given_signup=0.4,
            p_paid=0.99,  # wrong
            model_name="test",
            model_version="0",
            model_provenance=EvidenceProvenance.EXPLORATORY,
        )


def test_decision_prediction_rejects_inverted_wtp_ci() -> None:
    with pytest.raises(ValidationError, match="wtp_ci_lower"):
        DecisionLayerPrediction(
            segment_label="s",
            n_consumers=100,
            p_signup=0.2,
            p_paid_given_signup=0.4,
            p_paid=0.08,
            wtp_point_krw=5000,
            wtp_ci_lower_krw=6000,  # > upper
            wtp_ci_upper_krw=4000,
            model_name="test",
            model_version="0",
            model_provenance=EvidenceProvenance.EXPLORATORY,
        )


def test_decision_prediction_accepts_consistent_fields() -> None:
    pred = DecisionLayerPrediction(
        segment_label="s",
        n_consumers=100,
        p_signup=0.3,
        p_paid_given_signup=0.5,
        p_paid=0.15,
        model_name="test",
        model_version="0",
        model_provenance=EvidenceProvenance.EXPLORATORY,
    )
    assert pred.model_provenance is EvidenceProvenance.EXPLORATORY
