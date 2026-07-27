"""Tests for heterogeneous CBC simulation and verification pipeline."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from uzys_synth_consumer.decision.cbc import (
    CBCDesignConfig,
    ServiceProfile,
    generate_cbc_design,
)
from uzys_synth_consumer.decision.cbc_heterogeneous import (
    CONSUMER_COVARIATE_NAMES,
    HeterogeneousCBCConfig,
    extract_covariates,
    simulate_heterogeneous_cbc_responses,
)
from uzys_synth_consumer.decision.cbc_response import (
    CBCResponseSimulatorConfig,
    simulate_cbc_responses,
)
from uzys_synth_consumer.decision.cbc_verification import verify_responses

pytestmark = pytest.mark.slow


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def design() -> object:
    return generate_cbc_design(
        CBCDesignConfig(
            n_tasks_per_respondent=10,
            n_profiles_per_task=3,
            n_planned_respondents=200,
            random_seed=42,
        )
    )


@pytest.fixture(scope="module")
def diverse_population() -> pl.DataFrame:
    """300-row population with diverse demographics + behavioral profiles."""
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
            "employment": rng.choice(["employed", "unemployed", "out_of_labor_force"], n),
            "internet_at_home": rng.choice(["yes", "yes", "yes", "yes", "no"], n),
            "internet_recency": rng.choice(
                ["within_month", "within_month", "within_month", "over_month", "never"], n
            ),
            "pc_use_days_per_month": rng.choice([0, 0, 5, 10, 20, 30], n).astype("int64"),
            "smartphone_use_days_per_month": rng.choice(
                [0, 10, 20, 30, 30, 30], n
            ).astype("int64"),
            "tablet_use_days_per_month": rng.choice([0, 0, 0, 5, 15, 30], n).astype("int64"),
            "media_content_use_pc": rng.choice(
                ["never", "rarely", "sometimes", "often"], n
            ),
            "media_content_use_mobile": rng.choice(
                ["never", "rarely", "sometimes", "often"], n
            ),
            "digital_edu_awareness": rng.choice(
                ["participated", "aware_no_participation", "heard_vaguely", "never_heard"], n
            ),
            "digital_edu_demand_basic": rng.choice(["yes", "yes", "no", "no", "no"], n),
        }
    )


# ---------------------------------------------------------------------------
# extract_covariates
# ---------------------------------------------------------------------------


class TestExtractCovariates:
    def test_returns_4_dim_vector(self) -> None:
        consumer = {"age": 40, "income_monthly_krw": 4_500_000}
        z = extract_covariates(consumer)
        assert len(z) == 4

    def test_covariate_names_length(self) -> None:
        assert len(CONSUMER_COVARIATE_NAMES) == 4

    def test_high_income_positive_log_income(self) -> None:
        z = extract_covariates({"age": 40, "income_monthly_krw": 8_000_000})
        assert z[0] > 0  # log_income positive for high income

    def test_low_income_lower_than_high_income(self) -> None:
        z_low = extract_covariates({"age": 40, "income_monthly_krw": 800_000})
        z_high = extract_covariates({"age": 40, "income_monthly_krw": 8_000_000})
        assert z_low[0] < z_high[0]

    def test_young_age_negative_centered(self) -> None:
        z = extract_covariates({"age": 25, "income_monthly_krw": 4_000_000})
        assert z[1] < 0

    def test_smartphone_heavy_flag(self) -> None:
        z_heavy = extract_covariates(
            {"age": 40, "income_monthly_krw": 4e6, "smartphone_use_days_per_month": 30}
        )
        assert z_heavy[3] == 1.0

        z_light = extract_covariates(
            {"age": 40, "income_monthly_krw": 4e6, "smartphone_use_days_per_month": 10}
        )
        assert z_light[3] == 0.0

    def test_mobile_media_intensity_bounded(self) -> None:
        for level in ["never", "rarely", "sometimes", "often"]:
            z = extract_covariates(
                {"age": 40, "income_monthly_krw": 4e6, "media_content_use_mobile": level}
            )
            assert 0.0 <= z[2] <= 1.0


# ---------------------------------------------------------------------------
# Heterogeneous CBC simulation
# ---------------------------------------------------------------------------


class TestHeterogeneousSimulation:
    def test_response_count(
        self, design: object, diverse_population: pl.DataFrame
    ) -> None:
        rs = simulate_heterogeneous_cbc_responses(
            design,  # type: ignore[arg-type]
            diverse_population,
            config=HeterogeneousCBCConfig(seed=42),
        )
        assert len(rs.responses) == 300 * 10

    def test_respondent_ids(
        self, design: object, diverse_population: pl.DataFrame
    ) -> None:
        rs = simulate_heterogeneous_cbc_responses(
            design,  # type: ignore[arg-type]
            diverse_population,
        )
        ids = {r.respondent_id for r in rs.responses}
        assert ids == {f"R{i:04d}" for i in range(300)}

    def test_chosen_idx_in_range(
        self, design: object, diverse_population: pl.DataFrame
    ) -> None:
        rs = simulate_heterogeneous_cbc_responses(
            design,  # type: ignore[arg-type]
            diverse_population,
        )
        for r in rs.responses:
            assert 0 <= r.chosen_profile_idx < 3

    def test_reproducible_with_same_seed(
        self, design: object, diverse_population: pl.DataFrame
    ) -> None:
        config = HeterogeneousCBCConfig(seed=99)
        rs1 = simulate_heterogeneous_cbc_responses(
            design, diverse_population, config=config  # type: ignore[arg-type]
        )
        rs2 = simulate_heterogeneous_cbc_responses(
            design, diverse_population, config=config  # type: ignore[arg-type]
        )
        assert [r.chosen_profile_idx for r in rs1.responses] == [
            r.chosen_profile_idx for r in rs2.responses
        ]

    def test_different_from_homogeneous(
        self, design: object, diverse_population: pl.DataFrame
    ) -> None:
        """Heterogeneous sim should produce different responses than homogeneous."""
        het = simulate_heterogeneous_cbc_responses(
            design,  # type: ignore[arg-type]
            diverse_population,
            config=HeterogeneousCBCConfig(seed=42),
        )
        hom = simulate_cbc_responses(
            design,  # type: ignore[arg-type]
            n_respondents=300,
            config=CBCResponseSimulatorConfig(seed=42),
        )
        het_choices = [r.chosen_profile_idx for r in het.responses]
        hom_choices = [r.chosen_profile_idx for r in hom.responses]
        assert het_choices != hom_choices

    def test_interaction_matrix_shape(self) -> None:
        config = HeterogeneousCBCConfig()
        mat = config.interaction_matrix()
        assert mat.shape == (14, 4)

    def test_interaction_matrix_has_nonzero_entries(self) -> None:
        config = HeterogeneousCBCConfig()
        mat = config.interaction_matrix()
        assert np.any(mat != 0)

    def test_summary_includes_heterogeneous_tag(
        self, design: object, diverse_population: pl.DataFrame
    ) -> None:
        rs = simulate_heterogeneous_cbc_responses(
            design,  # type: ignore[arg-type]
            diverse_population,
        )
        assert "heterogeneous" in rs.simulator_config_summary


# ---------------------------------------------------------------------------
# Verification pipeline
# ---------------------------------------------------------------------------


class TestVerification:
    @pytest.fixture(scope="class")
    def two_response_sets(
        self,
        design: object,
        diverse_population: pl.DataFrame,
    ) -> tuple[object, object]:
        """Generate two response sets with different seeds (proxy for
        synthetic vs real)."""
        rs_a = simulate_heterogeneous_cbc_responses(
            design,  # type: ignore[arg-type]
            diverse_population,
            config=HeterogeneousCBCConfig(seed=100),
        )
        rs_b = simulate_heterogeneous_cbc_responses(
            design,  # type: ignore[arg-type]
            diverse_population,
            config=HeterogeneousCBCConfig(seed=200),
        )
        return rs_a, rs_b

    def test_verification_returns_result(
        self,
        design: object,
        two_response_sets: tuple[object, object],
    ) -> None:
        rs_a, rs_b = two_response_sets
        result = verify_responses(
            design,  # type: ignore[arg-type]
            rs_a,  # type: ignore[arg-type]
            rs_b,  # type: ignore[arg-type]
        )
        assert result.coef_correlation > 0
        assert result.coef_mae >= 0
        assert result.wtp_correlation > 0
        assert result.n_synthetic == 300
        assert result.n_real == 300

    def test_identical_responses_pass(
        self,
        design: object,
        diverse_population: pl.DataFrame,
    ) -> None:
        """Same responses should always PASS verification."""
        rs = simulate_heterogeneous_cbc_responses(
            design,  # type: ignore[arg-type]
            diverse_population,
            config=HeterogeneousCBCConfig(seed=42),
        )
        result = verify_responses(
            design,  # type: ignore[arg-type]
            rs,
            rs,
        )
        assert result.verdict == "PASS"
        assert result.coef_correlation == pytest.approx(1.0, abs=1e-6)
        assert result.coef_mae == pytest.approx(0.0, abs=1e-6)

    def test_share_comparison(
        self,
        design: object,
        two_response_sets: tuple[object, object],
    ) -> None:
        rs_a, rs_b = two_response_sets
        products = [
            (
                "premium",
                ServiceProfile(
                    monthly_price_krw=19900,
                    content_library="comprehensive",
                    ads="none",
                    video_quality="uhd_4k_hdr",
                    concurrent_streams="two",
                    offline_download="yes",
                ),
            ),
            (
                "budget",
                ServiceProfile(
                    monthly_price_krw=9900,
                    content_library="korean_drama_variety",
                    ads="standard",
                    video_quality="fhd",
                    concurrent_streams="one",
                    offline_download="no",
                ),
            ),
        ]
        result = verify_responses(
            design,  # type: ignore[arg-type]
            rs_a,  # type: ignore[arg-type]
            rs_b,  # type: ignore[arg-type]
            products=products,
        )
        assert result.share_mae is not None
        assert result.share_mae >= 0.0
