"""Tests for CBC market simulation."""

from __future__ import annotations

import numpy as np
import pytest

from uzys_synth_consumer.decision.cbc import ServiceProfile
from uzys_synth_consumer.decision.cbc_estimator import simulate_market_share
from uzys_synth_consumer.decision.cbc_response import (
    CBC_COEF_NAMES,
    CBCResponseSimulatorConfig,
)

pytestmark = pytest.mark.slow


class _FakeResult:
    """Minimal stand-in for CBCEstimationResult to test simulate_market_share
    without running the full estimator (which is slow)."""

    def __init__(self, betas: np.ndarray) -> None:
        self.coef = betas
        self.coef_names = list(CBC_COEF_NAMES)


@pytest.fixture(scope="module")
def true_betas() -> np.ndarray:
    return CBCResponseSimulatorConfig().to_coefficients()


@pytest.fixture(scope="module")
def fake_result(true_betas: np.ndarray) -> _FakeResult:
    return _FakeResult(true_betas)


def _make_profile(
    price: int = 9900,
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


class TestMarketShare:
    def test_shares_sum_to_one(self, fake_result: _FakeResult) -> None:
        products = [
            ("A", _make_profile(price=9900)),
            ("B", _make_profile(price=19900)),
            ("C", _make_profile(price=29900)),
        ]
        shares = simulate_market_share(fake_result, products)
        assert abs(sum(shares.values()) - 1.0) < 1e-10

    def test_cheaper_product_higher_share(self, fake_result: _FakeResult) -> None:
        """All else equal, cheaper product gets higher share."""
        products = [
            ("cheap", _make_profile(price=9900)),
            ("mid", _make_profile(price=19900)),
            ("expensive", _make_profile(price=29900)),
        ]
        shares = simulate_market_share(fake_result, products)
        assert shares["cheap"] > shares["mid"] > shares["expensive"]

    def test_better_quality_higher_share(self, fake_result: _FakeResult) -> None:
        """All else equal, UHD gets higher share than FHD."""
        products = [
            ("fhd", _make_profile(quality="fhd")),
            ("uhd", _make_profile(quality="uhd_4k_hdr")),
        ]
        shares = simulate_market_share(fake_result, products)
        assert shares["uhd"] > shares["fhd"]

    def test_no_ads_better_than_ads(self, fake_result: _FakeResult) -> None:
        products = [
            ("no_ads", _make_profile(ads="none")),
            ("standard_ads", _make_profile(ads="standard")),
        ]
        shares = simulate_market_share(fake_result, products)
        assert shares["no_ads"] > shares["standard_ads"]

    def test_comprehensive_beats_sports(self, fake_result: _FakeResult) -> None:
        products = [
            ("sports", _make_profile(content="sports_exclusive")),
            ("comprehensive", _make_profile(content="comprehensive")),
        ]
        shares = simulate_market_share(fake_result, products)
        assert shares["comprehensive"] > shares["sports"]

    def test_single_product_gets_100pct(self, fake_result: _FakeResult) -> None:
        shares = simulate_market_share(fake_result, [("only", _make_profile())])
        assert shares["only"] == pytest.approx(1.0)

    def test_identical_products_equal_share(self, fake_result: _FakeResult) -> None:
        profile = _make_profile()
        products = [("A", profile), ("B", profile)]
        shares = simulate_market_share(fake_result, products)
        assert shares["A"] == pytest.approx(0.5)
        assert shares["B"] == pytest.approx(0.5)

    def test_shares_between_zero_and_one(self, fake_result: _FakeResult) -> None:
        products = [
            ("A", _make_profile(price=5500, quality="uhd_4k_hdr")),
            ("B", _make_profile(price=29900, quality="fhd", ads="standard")),
            ("C", _make_profile()),
        ]
        shares = simulate_market_share(fake_result, products)
        for name, share in shares.items():
            assert 0.0 < share < 1.0, f"{name}: share {share} not in (0, 1)"
