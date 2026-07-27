"""Tests for CBC price optimization."""

from __future__ import annotations

import numpy as np
import pytest

from uzys_synth_consumer.decision.cbc import ServiceProfile
from uzys_synth_consumer.decision.cbc_estimator import optimize_price
from uzys_synth_consumer.decision.cbc_response import (
    CBC_COEF_NAMES,
    CBCResponseSimulatorConfig,
)

pytestmark = pytest.mark.slow


class _FakeResult:
    def __init__(self, betas: np.ndarray) -> None:
        self.coef = betas
        self.coef_names = list(CBC_COEF_NAMES)


@pytest.fixture(scope="module")
def fake_result() -> _FakeResult:
    return _FakeResult(CBCResponseSimulatorConfig().to_coefficients())


def _profile(
    price: int = 14900,
    content: str = "comprehensive",
    ads: str = "none",
    quality: str = "uhd_4k_hdr",
    streams: str = "two",
    download: str = "yes",
) -> ServiceProfile:
    return ServiceProfile(
        monthly_price_krw=price,
        content_library=content,
        ads=ads,
        video_quality=quality,
        concurrent_streams=streams,
        offline_download=download,
    )


class TestOptimizePrice:
    def test_returns_6_price_points(self, fake_result: _FakeResult) -> None:
        result = optimize_price(fake_result, _profile(), [])
        assert len(result.ladder) == 6

    def test_ladder_covers_all_price_levels(self, fake_result: _FakeResult) -> None:
        result = optimize_price(fake_result, _profile(), [])
        prices = [p.price_krw for p in result.ladder]
        assert prices == [5500, 9900, 14900, 19900, 24900, 29900]

    def test_shares_decrease_with_price(self, fake_result: _FakeResult) -> None:
        """Higher price -> lower share (all else equal)."""
        competitors = [("rival", _profile(price=14900))]
        result = optimize_price(fake_result, _profile(), competitors)
        shares = [p.share for p in result.ladder]
        for i in range(5):
            assert shares[i] > shares[i + 1], (
                f"Share at {result.ladder[i].price_krw} ({shares[i]:.3f}) "
                f"should exceed {result.ladder[i+1].price_krw} ({shares[i+1]:.3f})"
            )

    def test_optimal_in_ladder(self, fake_result: _FakeResult) -> None:
        result = optimize_price(fake_result, _profile(), [])
        assert result.optimal_price_krw in {p.price_krw for p in result.ladder}

    def test_optimal_is_max_revenue(self, fake_result: _FakeResult) -> None:
        result = optimize_price(fake_result, _profile(), [])
        revenues = [p.revenue for p in result.ladder]
        assert result.optimal_revenue == max(revenues)

    def test_revenue_not_zero_at_optimal(self, fake_result: _FakeResult) -> None:
        result = optimize_price(fake_result, _profile(), [])
        assert result.optimal_revenue > 0

    def test_no_competitors_optimal_is_lowest_price(
        self, fake_result: _FakeResult
    ) -> None:
        """Without competitors, focal gets 100% share at every price,
        so revenue is maximized at the highest price."""
        result = optimize_price(fake_result, _profile(), [])
        assert result.optimal_price_krw == 29900

    def test_with_competitors_optimal_is_mid_range(
        self, fake_result: _FakeResult
    ) -> None:
        """With a strong competitor, the optimal price should be in the
        mid-range (not the most expensive)."""
        competitors = [
            (
                "Strong_Rival",
                _profile(price=14900, content="comprehensive"),
            ),
        ]
        result = optimize_price(fake_result, _profile(), competitors)
        assert result.optimal_price_krw < 29900

    def test_market_size_scales_revenue(self, fake_result: _FakeResult) -> None:
        """Doubling market_size should roughly double revenue."""
        small = optimize_price(fake_result, _profile(), [], market_size=500_000)
        large = optimize_price(fake_result, _profile(), [], market_size=1_000_000)
        assert large.optimal_revenue == pytest.approx(
            small.optimal_revenue * 2, rel=0.01
        )
