"""Tests for the choice simulator."""

from __future__ import annotations

import polars as pl

from uzys_synth_consumer.decision.schema import PricePoint
from uzys_synth_consumer.decision.simulator import (
    ChoiceSimulatorConfig,
    simulate_adoption,
    simulate_choice_tasks,
)


def test_simulate_choice_tasks_default_uses_brief_price(
    small_population: pl.DataFrame,
) -> None:
    tasks = simulate_choice_tasks(
        small_population,
        price=PricePoint(name="base", monthly_krw=9900),
        feature_count=5,
    )
    assert len(tasks) == small_population.height
    assert all(t.price_krw == 9900 for t in tasks)
    assert all(t.feature_count == 5 for t in tasks)


def test_simulate_choice_tasks_with_price_ladder_introduces_variation(
    small_population: pl.DataFrame,
) -> None:
    tasks = simulate_choice_tasks(
        small_population,
        price=PricePoint(name="base", monthly_krw=9900),
        feature_count=5,
        price_ladder_krw=(5000, 15000),
        seed=42,
    )
    prices = {t.price_krw for t in tasks}
    assert len(prices) > 5  # variation introduced


def test_simulate_choice_tasks_with_feature_ladder_introduces_variation(
    small_population: pl.DataFrame,
) -> None:
    tasks = simulate_choice_tasks(
        small_population,
        price=PricePoint(name="base", monthly_krw=9900),
        feature_count=5,
        feature_ladder=(1, 7),
        seed=42,
    )
    features = {t.feature_count for t in tasks}
    assert len(features) > 3


def test_simulate_adoption_returns_one_outcome_per_task(
    small_population: pl.DataFrame,
) -> None:
    tasks = simulate_choice_tasks(
        small_population,
        price=PricePoint(name="base", monthly_krw=9900),
        feature_count=5,
    )
    outcomes = simulate_adoption(small_population, tasks)
    assert len(outcomes) == len(tasks)
    assert all(o.task_id.startswith("task-") for o in outcomes)


def test_simulate_adoption_is_deterministic_with_seed(
    small_population: pl.DataFrame,
) -> None:
    tasks = simulate_choice_tasks(
        small_population, price=PricePoint(name="b", monthly_krw=9900), feature_count=5
    )
    config = ChoiceSimulatorConfig(seed=42)
    o1 = simulate_adoption(small_population, tasks, config)
    o2 = simulate_adoption(small_population, tasks, config)
    assert [o.signup for o in o1] == [o.signup for o in o2]


def test_simulate_adoption_paid_implies_signup(small_population: pl.DataFrame) -> None:
    """A consumer cannot be paid without signup."""
    tasks = simulate_choice_tasks(
        small_population, price=PricePoint(name="b", monthly_krw=9900), feature_count=5
    )
    outcomes = simulate_adoption(small_population, tasks)
    for o in outcomes:
        if o.paid:
            assert o.signup


def test_simulate_adoption_rejects_length_mismatch(small_population: pl.DataFrame) -> None:
    tasks = simulate_choice_tasks(
        small_population.head(50),
        price=PricePoint(name="b", monthly_krw=9900),
        feature_count=5,
    )
    import pytest

    with pytest.raises(ValueError, match="Task count"):
        simulate_adoption(small_population, tasks)


def test_high_mobile_media_consumer_adopts_more_than_low() -> None:
    """A population of heavy mobile-media users should have a higher
    signup rate than one of non-users, all else equal.

    This verifies that behavioral covariates actually enter the utility
    function and shift adoption probabilities.
    """
    import polars as pl

    base = {
        "age": [40] * 200,
        "income_monthly_krw": [4_500_000] * 200,
        "employment": ["employed"] * 200,
    }
    heavy = pl.DataFrame(
        {
            **base,
            "media_content_use_mobile": ["often"] * 200,
            "smartphone_use_days_per_month": [30] * 200,
        }
    )
    light = pl.DataFrame(
        {
            **base,
            "media_content_use_mobile": ["never"] * 200,
            "smartphone_use_days_per_month": [0] * 200,
        }
    )
    price = PricePoint(name="b", monthly_krw=9900)
    tasks_h = simulate_choice_tasks(heavy, price=price, feature_count=5)
    tasks_l = simulate_choice_tasks(light, price=price, feature_count=5)
    config = ChoiceSimulatorConfig(seed=42)
    out_h = simulate_adoption(heavy, tasks_h, config)
    out_l = simulate_adoption(light, tasks_l, config)
    rate_h = sum(o.signup for o in out_h) / len(out_h)
    rate_l = sum(o.signup for o in out_l) / len(out_l)
    assert rate_h > rate_l
