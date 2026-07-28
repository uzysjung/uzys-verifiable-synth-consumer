"""Shared fixtures for evaluation tests."""

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def small_real_frame() -> pl.DataFrame:
    """A 100-row synthetic-as-real frame with realistic distributions.

    Used as both the 'real' and 'synthetic' input for sanity tests — the
    validation suite should report near-perfect metrics when comparing a
    frame to itself.
    """
    import numpy as np

    rng = np.random.default_rng(42)
    n = 100
    return pl.DataFrame(
        {
            "age": rng.integers(20, 70, n).astype("int64"),
            "gender": rng.choice(["male", "female"], n),
            "region": rng.choice(["seoul", "busan", "daejeon", "gyeonggi"], n),
            "household_size": rng.choice([1, 2, 3, 4], n).astype("int64"),
            "income_monthly_krw": rng.integers(2_000_000, 8_000_000, n).astype("int64"),
            "weight": rng.uniform(0.5, 1.5, n),
            "education": rng.choice(
                ["elementary", "middle", "high", "university_plus"], n
            ),
            "employment": rng.choice(
                ["employed", "unemployed", "out_of_labor_force"], n
            ),
        }
    )


@pytest.fixture
def degraded_synthetic_frame() -> pl.DataFrame:
    """A frame with deliberately shifted distributions for fail-mode tests."""
    import numpy as np

    rng = np.random.default_rng(123)
    n = 100
    return pl.DataFrame(
        {
            "age": rng.integers(50, 90, n).astype("int64"),  # skewed old
            "gender": rng.choice(["male", "male", "male", "female"], n),  # skewed male
            "region": rng.choice(["seoul", "seoul", "busan"], n),  # narrowed
            "household_size": rng.choice([1, 1, 2], n).astype("int64"),  # skewed small
            "income_monthly_krw": rng.integers(5_000_000, 12_000_000, n).astype("int64"),
            "weight": rng.uniform(0.3, 0.7, n),  # shifted
            "education": rng.choice(["high", "university_plus", "university_plus"], n),
            "employment": rng.choice(["employed", "employed"], n),  # collapsed
        }
    )


@pytest.fixture
def joint_shuffled_frame(small_real_frame: pl.DataFrame) -> pl.DataFrame:
    """Frame with matching marginals but shuffled joint structure.

    Each categorical column is independently permuted relative to the real
    frame. Marginal distributions are identical (so old marginal-average
    bivariate check would have passed), but the joint contingency tables
    diverge sharply. Used by F1 regression test.
    """
    import numpy as np

    rng = np.random.default_rng(999)
    df = small_real_frame.clone()
    for col in ("gender", "region", "household_size", "education", "employment"):
        permuted = rng.permutation(df[col].to_list())
        df = df.with_columns(pl.Series(col, permuted))
    return df
