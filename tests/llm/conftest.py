"""Shared fixtures for LLM module tests."""

from __future__ import annotations

import pytest

from uzys_synth_consumer.decision.schema import (
    DecisionLayerPrediction,
    DecisionReport,
    EvidenceProvenance,
    PricePoint,
    ServiceBrief,
    ServiceCategory,
)


@pytest.fixture
def test_service_brief() -> ServiceBrief:
    return ServiceBrief(
        service_name="Test OTT",
        service_category=ServiceCategory.SVOD,
        base_price=PricePoint(name="base", monthly_krw=9900),
        feature_count=5,
    )


@pytest.fixture
def test_decision_report() -> DecisionReport:
    """Minimal decision report with one segment at P(signup)=0.223."""
    pred = DecisionLayerPrediction(
        segment_label="all_consumers",
        n_consumers=7000,
        p_signup=0.223,
        p_paid_given_signup=0.394,
        p_paid=0.223 * 0.394,
        wtp_point_krw=6240,
        wtp_ci_lower_krw=4000,
        wtp_ci_upper_krw=8500,
        brier_score=0.167,
        log_loss=0.48,
        model_name="binary_logit_mvp",
        model_version="statsmodels-0.14",
        model_provenance=EvidenceProvenance.EXPLORATORY,
    )
    return DecisionReport(
        service_name="Test OTT",
        base_price_krw=9900,
        overall_provenance=EvidenceProvenance.EXPLORATORY,
        predictions=[pred],
        simulator_seed=42,
    )


@pytest.fixture
def high_signup_report() -> DecisionReport:
    """P(signup)=0.80 — maps to would-definitely-try intent (band >= 0.775)."""
    pred = DecisionLayerPrediction(
        segment_label="young_adults",
        n_consumers=500,
        p_signup=0.80,
        p_paid_given_signup=0.50,
        p_paid=0.40,
        model_name="test",
        model_version="0",
        model_provenance=EvidenceProvenance.EXPLORATORY,
    )
    return DecisionReport(
        service_name="Test OTT",
        base_price_krw=9900,
        overall_provenance=EvidenceProvenance.EXPLORATORY,
        predictions=[pred],
        simulator_seed=42,
    )
