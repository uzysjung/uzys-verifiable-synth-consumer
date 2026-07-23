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
