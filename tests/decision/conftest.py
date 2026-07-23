"""Shared fixtures for decision-module tests."""

from __future__ import annotations

import polars as pl
import pytest

from uzys_synth_consumer.decision.schema import (
    PricePoint,
    SegmentFilter,
    ServiceBrief,
    ServiceCategory,
)


@pytest.fixture
def small_population() -> pl.DataFrame:
    """300-row synthetic-as-real population matching canonical NIA schema.

    Sized for stable logit recovery (smaller N can flip price coef sign).
    """
    import numpy as np

    rng = np.random.default_rng(7)
    n = 300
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
def small_service_brief() -> ServiceBrief:
    return ServiceBrief(
        service_name="Test OTT",
        service_category=ServiceCategory.SVOD,
        base_price=PricePoint(name="base", monthly_krw=9900),
        feature_count=5,
        target_segments=[SegmentFilter()],
    )
