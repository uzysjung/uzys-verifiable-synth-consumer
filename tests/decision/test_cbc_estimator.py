"""Tests for the CBC conditional logit estimator."""

from __future__ import annotations

import numpy as np
import pytest

from uzys_synth_consumer.decision.cbc import CBCDesignConfig, generate_cbc_design
from uzys_synth_consumer.decision.cbc_estimator import fit_cbc_mnl
from uzys_synth_consumer.decision.cbc_response import (
    CBC_COEF_NAMES,
    CBCResponseSimulatorConfig,
    simulate_cbc_responses,
)

pytestmark = pytest.mark.slow


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def cbc_design() -> object:
    """Module-scoped CBC design (10 tasks, 3 profiles) — expensive to generate."""
    return generate_cbc_design(
        CBCDesignConfig(
            n_tasks_per_respondent=10,
            n_profiles_per_task=3,
            n_planned_respondents=200,
            random_seed=42,
        )
    )


@pytest.fixture(scope="module")
def simulated_responses(cbc_design: object) -> object:
    """200 respondents x 10 tasks = 2000 choice situations."""
    config = CBCResponseSimulatorConfig(seed=123)
    return simulate_cbc_responses(
        cbc_design,  # type: ignore[arg-type]
        n_respondents=200,
        config=config,
    )


@pytest.fixture(scope="module")
def estimated(cbc_design: object, simulated_responses: object) -> object:
    return fit_cbc_mnl(
        cbc_design,  # type: ignore[arg-type]
        simulated_responses,  # type: ignore[arg-type]
    )


# ---------------------------------------------------------------------------
# Basic estimation properties
# ---------------------------------------------------------------------------


class TestEstimationBasic:
    def test_returns_14_coefficients(self, estimated: object) -> None:
        assert len(estimated.coef) == 14  # type: ignore[attr-defined]

    def test_coef_names_match(self, estimated: object) -> None:
        assert estimated.coef_names == list(CBC_COEF_NAMES)  # type: ignore[attr-defined]

    def test_converged(self, estimated: object) -> None:
        assert estimated.success is True  # type: ignore[attr-defined]

    def test_cov_matrix_shape(self, estimated: object) -> None:
        assert estimated.cov.shape == (14, 14)  # type: ignore[attr-defined]

    def test_std_errors_positive(self, estimated: object) -> None:
        se = estimated.std_errors  # type: ignore[attr-defined]
        assert np.all(se > 0)

    def test_n_obs(self, estimated: object) -> None:
        assert estimated.n_obs == 2000  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Coefficient recovery — qualitative
# ---------------------------------------------------------------------------


class TestCoefficientRecovery:
    """Verify that the estimator recovers the simulator's part-worths.

    The simulator uses known part-worths. With 200 respondents x 10 tasks,
    the conditional logit should recover them with correct signs and
    approximate magnitudes.
    """

    TRUE_CONFIG = CBCResponseSimulatorConfig()

    def test_price_all_negative(self, estimated: object) -> None:
        """All price coefficients must be negative (price sensitivity)."""
        coef = estimated.coef_dict()  # type: ignore[attr-defined]
        for name in CBC_COEF_NAMES[:5]:
            assert coef[name] < 0, f"{name} should be negative"

    def test_price_monotonicity(self, estimated: object) -> None:
        """Higher price → more negative coefficient."""
        coef = estimated.coef_dict()  # type: ignore[attr-defined]
        price_names = CBC_COEF_NAMES[:5]
        for i in range(4):
            assert coef[price_names[i]] > coef[price_names[i + 1]], (
                f"{price_names[i]} ({coef[price_names[i]]:.3f}) should be "
                f"greater than {price_names[i+1]} ({coef[price_names[i+1]]:.3f})"
            )

    def test_comprehensive_content_positive(self, estimated: object) -> None:
        """Comprehensive content should increase utility."""
        coef = estimated.coef_dict()  # type: ignore[attr-defined]
        assert coef["content_comprehensive"] > 0

    def test_uhd_quality_positive(self, estimated: object) -> None:
        """UHD quality should increase utility."""
        coef = estimated.coef_dict()  # type: ignore[attr-defined]
        assert coef["quality_uhd_4k_hdr"] > 0

    def test_standard_ads_more_negative_than_pre_show(self, estimated: object) -> None:
        """Standard ads should be more disliked than pre-show only."""
        coef = estimated.coef_dict()  # type: ignore[attr-defined]
        assert coef["ads_standard"] < coef["ads_pre_show_only"]

    def test_download_no_negative(self, estimated: object) -> None:
        """No offline download should decrease utility."""
        coef = estimated.coef_dict()  # type: ignore[attr-defined]
        assert coef["download_no"] < 0

    def test_streams_four_more_than_two(self, estimated: object) -> None:
        """Four concurrent streams should be worth more than two."""
        coef = estimated.coef_dict()  # type: ignore[attr-defined]
        assert coef["streams_four"] > coef["streams_two"]


# ---------------------------------------------------------------------------
# Coefficient recovery — quantitative (tolerant)
# ---------------------------------------------------------------------------


class TestCoefficientAccuracy:
    """Verify that recovered coefficients are close to true values.

    Statistical noise means exact recovery is impossible, but with 2000
    choice situations, strong coefficients should be recovered within
    reasonable tolerance.
    """

    TRUE_CONFIG = CBCResponseSimulatorConfig()

    def test_strong_coefficients_within_tolerance(self, estimated: object) -> None:
        """Coefficients with |beta| >= 0.5 should be recovered within 50%."""
        coef = estimated.coef_dict()  # type: ignore[attr-defined]
        true_betas = self.TRUE_CONFIG.to_coefficients()

        for i, name in enumerate(CBC_COEF_NAMES):
            true_val = true_betas[i]
            if abs(true_val) >= 0.5:
                est_val = coef[name]
                rel_err = abs(est_val - true_val) / abs(true_val)
                assert rel_err < 0.5, (
                    f"{name}: true={true_val:.3f}, est={est_val:.3f}, "
                    f"rel_err={rel_err:.1%}"
                )


# ---------------------------------------------------------------------------
# WTP computation
# ---------------------------------------------------------------------------


class TestWTP:
    """Verify WTP (willingness-to-pay) extraction from CBC results."""

    def test_wtp_returns_dict(self, estimated: object) -> None:
        wtp = estimated.compute_wtp()  # type: ignore[attr-defined]
        assert isinstance(wtp, dict)
        assert len(wtp) == 9  # 14 coefs - 5 price dummies

    def test_wtp_keys_are_non_price(self, estimated: object) -> None:
        wtp = estimated.compute_wtp()  # type: ignore[attr-defined]
        for key in wtp:
            assert not key.startswith("price_")

    def test_wtp_positive_for_positive_attributes(self, estimated: object) -> None:
        """Attributes with positive part-worths should have positive WTP."""
        wtp = estimated.compute_wtp()  # type: ignore[attr-defined]
        assert wtp["content_comprehensive"] > 0
        assert wtp["quality_uhd_4k_hdr"] > 0

    def test_wtp_negative_for_negative_attributes(self, estimated: object) -> None:
        """Attributes with negative part-worths should have negative WTP."""
        wtp = estimated.compute_wtp()  # type: ignore[attr-defined]
        assert wtp["download_no"] < 0
        assert wtp["ads_standard"] < 0

    def test_wtp_reasonable_magnitude(self, estimated: object) -> None:
        """WTP should be in a realistic range (within +/- 50,000 KRW)."""
        wtp = estimated.compute_wtp()  # type: ignore[attr-defined]
        for name, value in wtp.items():
            assert abs(value) < 50_000, (
                f"WTP for {name} is {value:,.0f} KRW -- implausibly large"
            )

    def test_wtp_uhd_more_than_comprehensive_ratio(
        self, estimated: object
    ) -> None:
        """UHD quality (beta=0.7) should have higher WTP than comprehensive (0.5)."""
        wtp = estimated.compute_wtp()  # type: ignore[attr-defined]
        assert wtp["quality_uhd_4k_hdr"] > wtp["content_comprehensive"]
