"""Choice-data simulator (Phase D module 6).

The NIA dataset is demographics-only — no revealed-preference or conjoint
data. To exercise the choice-model pipeline end-to-end, this module
generates synthetic choice outcomes from a fixed, documented utility
function. The simulator is the statistical engine's analogue of
synthpop::syn() for the choice layer: a transparent, reproducible
generator whose parameters are recovered by the estimator.

Per A9 section F criterion 1 ("No RP ground truth"), every prediction
derived from simulator output MUST be tagged EXPLORATORY.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
from pydantic import BaseModel

from uzys_synth_consumer.decision.schema import (
    AdoptionOutcome,
    ChoiceTask,
    PricePoint,
    SegmentFilter,
)

if TYPE_CHECKING:
    import polars as pl

__all__ = [
    "ChoiceSimulatorConfig",
    "simulate_adoption",
    "simulate_choice_tasks",
]

_DEFAULT_UTILITY = {
    "intercept": -2.8,
    "age": -0.015,
    "log_income": 0.10,
    "price_per_10k_krw": -0.30,
    "feature_count": 0.18,
    "employed_bonus": 0.25,
}


class ChoiceSimulatorConfig(BaseModel):
    """Configuration for the choice simulator.

    Default coefficients are calibrated so that a representative Korean
    consumer (age 40, income 4.5M KRW, employed, 5 features, 9,900 KRW)
    yields P(signup) around 0.30 -- consistent with Simon-Kucher 2022
    streaming saturation findings.
    """

    intercept: float = _DEFAULT_UTILITY["intercept"]
    age: float = _DEFAULT_UTILITY["age"]
    log_income: float = _DEFAULT_UTILITY["log_income"]
    price_per_10k_krw: float = _DEFAULT_UTILITY["price_per_10k_krw"]
    feature_count: float = _DEFAULT_UTILITY["feature_count"]
    employed_bonus: float = _DEFAULT_UTILITY["employed_bonus"]
    signup_to_paid_rate: float = 0.40
    seed: int = 42


def simulate_choice_tasks(
    population: pl.DataFrame,
    *,
    price: PricePoint,
    feature_count: int,
    segment: SegmentFilter | None = None,
    price_ladder_krw: tuple[int, int] | None = None,
    feature_ladder: tuple[int, int] | None = None,
    seed: int = 42,
) -> list[ChoiceTask]:
    """Build one ChoiceTask per consumer in population (optionally filtered).

    Without ``price_ladder_krw`` and ``feature_ladder`` every consumer sees
    the same price and feature count -- in that case both coefficients are
    unidentified (constant columns). Pass ladders to assign each consumer a
    uniformly random value in the range so the estimator can recover both.
    """
    import numpy as np

    if segment is not None:
        raise NotImplementedError(
            "Segment filtering moved to report._filter_population; "
            "pass full population here and filter upstream."
        )

    rng = np.random.default_rng(seed)
    monthly_price = price.effective_monthly_krw
    if price_ladder_krw is not None:
        lo, hi = price_ladder_krw
        prices = rng.integers(lo, hi + 1, size=population.height)
    else:
        prices = np.full(population.height, int(monthly_price))

    if feature_ladder is not None:
        lo_f, hi_f = feature_ladder
        features = rng.integers(lo_f, hi_f + 1, size=population.height)
    else:
        features = np.full(population.height, feature_count)

    return [
        ChoiceTask(
            task_id=f"task-{idx:06d}",
            consumer_idx=idx,
            price_krw=float(prices[idx]),
            feature_count=int(features[idx]),
        )
        for idx in range(population.height)
    ]


def simulate_adoption(
    population: pl.DataFrame,
    tasks: list[ChoiceTask],
    config: ChoiceSimulatorConfig | None = None,
) -> list[AdoptionOutcome]:
    """Generate deterministic-but-noisy adoption outcomes.

    Utility function (logit form):

        U_i = b_0 + b_age*age_i + b_inc*log(income_i) + b_price*price_i/10k
              + b_feat*feature_count + b_emp*[employed_i] + e_i

    where e_i ~ Gumbel(0, 1) under the random-utility-model assumption.
    P(signup_i) = sigmoid(U_i). Adoption outcomes are Bernoulli draws.
    """
    if config is None:
        config = ChoiceSimulatorConfig()

    if len(tasks) != population.height:
        raise ValueError(
            f"Task count ({len(tasks)}) != population height ({population.height})"
        )

    rng = np.random.default_rng(config.seed)
    utilities = np.array(
        [_utility(population.row(i, named=True), t, config) for i, t in enumerate(tasks)]
    )
    signup_prob = _sigmoid(utilities)
    signup_draws = rng.random(len(tasks)) < signup_prob

    paid_draws = rng.random(len(tasks)) < config.signup_to_paid_rate
    outcomes: list[AdoptionOutcome] = []
    for i, task in enumerate(tasks):
        signup = bool(signup_draws[i])
        paid = bool(signup and paid_draws[i])
        outcomes.append(
            AdoptionOutcome(task_id=task.task_id, signup=signup, paid=paid)
        )
    return outcomes


def _utility(
    consumer: dict[str, object],
    task: ChoiceTask,
    config: ChoiceSimulatorConfig,
) -> float:
    age_raw = consumer.get("age", 40)
    income_raw = consumer.get("income_monthly_krw", 4_500_000)
    age = float(age_raw) if isinstance(age_raw, (int, float)) else 40.0
    income = float(income_raw) if isinstance(income_raw, (int, float)) else 4_500_000.0
    income = max(income, 1.0)
    employment = str(consumer.get("employment", ""))
    is_employed = 1.0 if employment == "employed" else 0.0

    return (
        config.intercept
        + config.age * age
        + config.log_income * float(np.log(income))
        + config.price_per_10k_krw * (task.price_krw / 10_000.0)
        + config.feature_count * task.feature_count
        + config.employed_bonus * is_employed
    )


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return np.asarray(1.0 / (1.0 + np.exp(-x)))
