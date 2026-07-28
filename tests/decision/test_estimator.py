"""Tests for the binary logit estimator + WTP recovery."""

from __future__ import annotations

import polars as pl
import pytest

from uzys_synth_consumer.decision.estimator import fit_binary_logit
from uzys_synth_consumer.decision.schema import PricePoint
from uzys_synth_consumer.decision.simulator import (
    ChoiceSimulatorConfig,
    simulate_adoption,
    simulate_choice_tasks,
)


def _simulate_with_variation(
    population: pl.DataFrame,
    *,
    seed: int = 42,
    config: ChoiceSimulatorConfig | None = None,
) -> tuple[list, list]:
    if config is None:
        config = ChoiceSimulatorConfig()
    tasks = simulate_choice_tasks(
        population,
        price=PricePoint(name="b", monthly_krw=9900),
        feature_count=5,
        price_ladder_krw=(5000, 15000),
        feature_ladder=(1, 7),
        seed=seed,
    )
    outcomes = simulate_adoption(population, tasks, config)
    return tasks, outcomes


def test_estimator_recovers_positive_wtp_for_feature(
    small_population: pl.DataFrame,
) -> None:
    """Simulator's β_feature=0.18 (positive) → WTP for feature must be positive."""
    tasks, outcomes = _simulate_with_variation(small_population)
    result = fit_binary_logit(small_population, tasks, outcomes)

    point, lo, hi = result.wtp_for("feature_count")
    assert point > 0
    assert lo <= point <= hi


def test_estimator_price_coef_is_negative(small_population: pl.DataFrame) -> None:
    """Simulator's β_price=-0.30 → recovered price coef must be negative."""
    tasks, outcomes = _simulate_with_variation(small_population)
    result = fit_binary_logit(small_population, tasks, outcomes)

    idx = result.coef_names.index("price_per_10k_krw")
    assert result.coef[idx] < 0


def test_estimator_returns_brier_and_log_loss(small_population: pl.DataFrame) -> None:
    tasks, outcomes = _simulate_with_variation(small_population)
    result = fit_binary_logit(small_population, tasks, outcomes)

    assert 0.0 <= result.brier <= 1.0
    assert result.log_loss >= 0.0
    assert result.n_obs == len(tasks)


def test_estimator_rejects_single_class_outcome(small_population: pl.DataFrame) -> None:
    """All-signup or all-no-signup outcomes break logit fit."""
    tasks = simulate_choice_tasks(
        small_population, price=PricePoint(name="b", monthly_krw=9900), feature_count=5
    )
    from uzys_synth_consumer.decision.schema import AdoptionOutcome

    outcomes = [AdoptionOutcome(task_id=t.task_id, signup=True, paid=True) for t in tasks]
    with pytest.raises(ValueError, match="same class"):
        fit_binary_logit(small_population, tasks, outcomes)


def test_estimator_wtp_returns_inf_when_price_coef_positive(
    small_population: pl.DataFrame,
) -> None:
    """Wrong-sign β_price surfaces as inf WTP rather than crashing."""
    tasks, outcomes = _simulate_with_variation(small_population)
    result = fit_binary_logit(small_population, tasks, outcomes)

    import numpy as np

    from uzys_synth_consumer.decision.estimator import EstimationResult

    n_coefs = len(result.coef_names)
    fake_coefs = np.zeros(n_coefs)
    fake_coefs[result.coef_names.index("price_per_10k_krw")] = 0.5

    fake_result = EstimationResult(
        coef=fake_coefs,
        coef_names=result.coef_names,
        cov=np.eye(n_coefs),
        brier=0.5,
        log_loss=0.7,
        n_obs=result.n_obs,
        price_coef_name="price_per_10k_krw",
    )
    point, lo, hi = fake_result.wtp_for("feature_count")
    assert point == float("inf")
    assert lo == float("inf")
    assert hi == float("inf")


def test_estimator_rejects_length_mismatch(small_population: pl.DataFrame) -> None:
    tasks = simulate_choice_tasks(
        small_population.head(50),
        price=PricePoint(name="b", monthly_krw=9900),
        feature_count=5,
    )
    with pytest.raises(ValueError, match="Tasks"):
        fit_binary_logit(small_population, tasks, tasks)  # outcomes wrong type too


def test_estimator_includes_behavioral_coef_names(small_population: pl.DataFrame) -> None:
    """The design matrix must include the 9 behavioral covariate columns."""
    tasks, outcomes = _simulate_with_variation(small_population)
    result = fit_binary_logit(small_population, tasks, outcomes)

    for name in (
        "media_content_use_mobile",
        "smartphone_use_days_per_month",
        "internet_recency",
    ):
        assert name in result.coef_names


def test_estimator_recovers_mobile_media_coef_positive(
    small_population: pl.DataFrame,
) -> None:
    """Simulator's β_media_content_use_mobile=+0.20 → recovered coef positive.

    media_content_use_mobile is the strongest cleanly-recoverable
    behavioral signal (4-level ordinal, no multicollinearity with
    device-days variables). Sign recovery verifies that behavioral
    covariates are wired through both the utility function and the
    design matrix with consistent encoding.
    """
    tasks, outcomes = _simulate_with_variation(small_population)
    result = fit_binary_logit(small_population, tasks, outcomes)

    idx = result.coef_names.index("media_content_use_mobile")
    assert result.coef[idx] > 0
