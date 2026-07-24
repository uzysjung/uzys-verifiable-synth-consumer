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
    Behavioral columns follow NIA 2025 general_public distributions (see
    config/variable_harmonization.yaml notes) so the estimator has
    sufficient variation to recover behavioral coefficients.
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
            # Behavioral vars (NIA 2025 general_public distributions)
            "internet_at_home": rng.choice(
                ["yes", "yes", "yes", "yes", "no"], n
            ),
            "internet_recency": rng.choice(
                ["within_month", "within_month", "within_month", "over_month", "never"], n
            ),
            "pc_use_days_per_month": rng.choice(
                [0, 0, 5, 10, 20, 30], n
            ).astype("int64"),
            "smartphone_use_days_per_month": rng.choice(
                [0, 10, 20, 30, 30, 30], n
            ).astype("int64"),
            "tablet_use_days_per_month": rng.choice(
                [0, 0, 0, 5, 15, 30], n
            ).astype("int64"),
            "media_content_use_pc": rng.choice(
                ["never", "rarely", "sometimes", "often"], n
            ),
            "media_content_use_mobile": rng.choice(
                ["never", "rarely", "sometimes", "often"], n
            ),
            "digital_edu_awareness": rng.choice(
                ["participated", "aware_no_participation", "heard_vaguely", "never_heard"], n
            ),
            "digital_edu_demand_basic": rng.choice(
                ["yes", "yes", "no", "no", "no"], n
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
