"""Property tests for the metric functions in evaluation/metrics.py.

A metric is correct when its mathematical invariants hold:
- TVD ∈ [0, 1], equal to 0 for identical distributions
- Cramér V ∈ [0, 1], equal to 0 for independent variables
- KS statistic ∈ [0, 1]
- Kish deff ≥ 1, equal to 1 for constant weights
- n_eff ≤ n

These tests verify the invariant, not the implementation — a different
formula that satisfies the same invariant is also correct.
"""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from uzys_synth_consumer.evaluation.metrics import (
    cramer_v,
    cramer_v_pair,
    energy_distance,
    joint_tvd_categorical,
    kish_deff,
    ks_p_value,
    ks_statistic,
    n_eff,
    tvd_categorical,
    wasserstein_normalized_by_iqr,
)


def test_tvd_identical_series_is_zero() -> None:
    s = pl.Series(["a", "b", "c", "a", "b"])
    assert tvd_categorical(s, s) == pytest.approx(0.0)


def test_tvd_disjoint_series_is_one() -> None:
    real = pl.Series(["a"] * 10)
    synth = pl.Series(["b"] * 10)
    assert tvd_categorical(real, synth) == pytest.approx(1.0)


def test_tvd_in_unit_interval() -> None:
    rng = np.random.default_rng(7)
    real = pl.Series(rng.choice(["a", "b", "c"], 100))
    synth = pl.Series(rng.choice(["a", "b", "c"], 100))
    value = tvd_categorical(real, synth)
    assert 0.0 <= value <= 1.0


def test_tvd_handles_empty_series() -> None:
    assert tvd_categorical(pl.Series([]), pl.Series([])) == 0.0
    assert tvd_categorical(pl.Series(["a"]), pl.Series([])) == 1.0


def test_cramer_v_identical_series_is_zero() -> None:
    """A series vs itself has no row-vs-col association — V ≈ 0."""
    s = pl.Series(["a", "b", "c"] * 10)
    assert cramer_v(s, s) == pytest.approx(0.0, abs=0.05)


def test_cramer_v_in_unit_interval() -> None:
    rng = np.random.default_rng(7)
    real = pl.Series(rng.choice(["a", "b", "c"], 100))
    synth = pl.Series(rng.choice(["x", "y", "z"], 100))
    value = cramer_v(real, synth)
    assert 0.0 <= value <= 1.0


def test_cramer_v_single_category_returns_zero() -> None:
    """chi2 is undefined when n_cols=1; function should return 0.0."""
    s = pl.Series(["a"] * 10)
    assert cramer_v(s, s) == 0.0


def test_joint_tvd_identical_joint_is_zero() -> None:
    """Same (v1, v2) pairs in real and synth → joint TVD = 0."""
    v1 = pl.Series(["a", "b", "a", "b", "a"])
    v2 = pl.Series(["x", "y", "x", "y", "x"])
    assert joint_tvd_categorical(v1, v2, v1, v2) == pytest.approx(0.0)


def test_joint_tvd_pure_shuffle_positive() -> None:
    """Marginals match (v1 and v2 separately) but joint is broken → TVD > 0.

    This is the regression case for F1: the OLD marginal-average bivariate
    check would have reported TVD=0 here. The joint TVD must surface the
    structural break.
    """
    real_v1 = pl.Series(["a", "a", "b", "b"])
    real_v2 = pl.Series(["x", "x", "y", "y"])
    synth_v1 = pl.Series(["a", "a", "b", "b"])  # identical marginal
    synth_v2 = pl.Series(["y", "y", "x", "x"])  # identical marginal, swapped pairing
    observed = joint_tvd_categorical(real_v1, real_v2, synth_v1, synth_v2)
    assert observed > 0.5, f"joint shuffle must produce large TVD; got {observed}"


def test_joint_tvd_disjoint_pairs_is_one() -> None:
    """No overlap in (v1, v2) pairs → joint TVD = 1.0."""
    real_v1 = pl.Series(["a"] * 4)
    real_v2 = pl.Series(["x"] * 4)
    synth_v1 = pl.Series(["b"] * 4)
    synth_v2 = pl.Series(["y"] * 4)
    assert joint_tvd_categorical(real_v1, real_v2, synth_v1, synth_v2) == pytest.approx(1.0)


def test_joint_tvd_length_mismatch_raises() -> None:
    bad_v1 = pl.Series(["a"])
    bad_v2 = pl.Series(["x", "y"])
    ok = pl.Series(["a", "a"])
    with pytest.raises(ValueError, match="length mismatch"):
        joint_tvd_categorical(bad_v1, bad_v2, ok, ok)


def test_cramer_v_pair_independent_vars_near_zero() -> None:
    """Two independent categorical series → V near 0."""
    rng = np.random.default_rng(7)
    n = 500
    v1 = pl.Series(rng.choice(["a", "b", "c"], n))
    v2 = pl.Series(rng.choice(["x", "y", "z"], n))
    assert cramer_v_pair(v1, v2) < 0.15


def test_cramer_v_pair_perfect_association_near_one() -> None:
    """Two perfectly determined series → V near 1."""
    v1 = pl.Series(["a", "b", "c"] * 50)
    v2 = pl.Series(["x", "y", "z"] * 50)  # 1-to-1 mapping with v1
    assert cramer_v_pair(v1, v2) > 0.95


def test_cramer_v_pair_single_category_returns_zero() -> None:
    """Either series with 1 unique value → undefined chi2 → V = 0."""
    v1 = pl.Series(["a"] * 10)
    v2 = pl.Series(["x", "y"] * 5)
    assert cramer_v_pair(v1, v2) == 0.0


def test_ks_statistic_identical_distributions_is_zero() -> None:
    s = pl.Series([1.0, 2.0, 3.0, 4.0, 5.0] * 20)
    assert ks_statistic(s, s) == pytest.approx(0.0)


def test_ks_p_value_in_unit_interval() -> None:
    rng = np.random.default_rng(7)
    real = pl.Series(rng.normal(0, 1, 100))
    synth = pl.Series(rng.normal(0, 1, 100))
    p = ks_p_value(real, synth)
    assert 0.0 <= p <= 1.0


def test_wasserstein_normalized_identical_series_is_zero() -> None:
    s = pl.Series([1.0, 2.0, 3.0, 4.0, 5.0] * 20)
    assert wasserstein_normalized_by_iqr(s, s) == pytest.approx(0.0)


def test_wasserstein_normalized_is_non_negative() -> None:
    rng = np.random.default_rng(7)
    real = pl.Series(rng.normal(0, 1, 100))
    synth = pl.Series(rng.normal(1, 1, 100))
    assert wasserstein_normalized_by_iqr(real, synth) > 0.0


def test_wasserstein_returns_inf_for_degenerate_iqr() -> None:
    """When real distribution has IQR=0, normalization is undefined."""
    real = pl.Series([5.0] * 10)
    synth = pl.Series([1.0, 2.0, 3.0])
    assert wasserstein_normalized_by_iqr(real, synth) == float("inf")


def test_energy_distance_identical_series_is_zero() -> None:
    s = pl.Series([1.0, 2.0, 3.0, 4.0, 5.0] * 20)
    assert energy_distance(s, s) == pytest.approx(0.0, abs=1e-10)


def test_energy_distance_is_non_negative() -> None:
    rng = np.random.default_rng(7)
    real = pl.Series(rng.normal(0, 1, 100))
    synth = pl.Series(rng.normal(5, 1, 100))
    assert energy_distance(real, synth) > 0.0


def test_kish_deff_uniform_weights_is_one() -> None:
    weights = [1.0] * 100
    assert kish_deff(weights) == pytest.approx(1.0)


def test_kish_deff_heterogeneous_weights_exceeds_one() -> None:
    weights = [1.0, 5.0, 1.0, 5.0] * 25
    assert kish_deff(weights) > 1.0


def test_kish_deff_empty_returns_one() -> None:
    assert kish_deff([]) == 1.0


def test_n_eff_at_most_n() -> None:
    weights = [0.5, 1.5, 0.5, 1.5] * 25
    assert n_eff(weights) <= len(weights)


def test_n_eff_uniform_weights_equals_n() -> None:
    weights = [1.0] * 100
    assert n_eff(weights) == pytest.approx(100.0)


def test_kish_deff_accepts_polars_series() -> None:
    weights = pl.Series("w", [1.0, 2.0, 3.0, 4.0])
    assert kish_deff(weights) > 1.0


def test_kish_deff_accepts_numpy_array() -> None:
    weights = np.array([1.0, 2.0, 3.0, 4.0])
    assert kish_deff(weights) > 1.0
