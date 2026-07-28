"""Tests for the panel Mixed Logit (MXL) estimator via biogeme.

Strategy: structural tests (fast, no biogeme fit) + integration test
(slow, actual biogeme fit, excluded from default ``poe test``).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from uzys_synth_consumer.decision.cbc_generic import (
    CategoryConfig,
    GenericDesign,
    GenericDesignConfig,
    GenericProfile,
    default_betas,
    generate_generic_design,
    load_category_config,
    simulate_generic_responses,
)
from uzys_synth_consumer.decision.mxl_estimator import (
    MXLEstimationResult,
    compute_mxl_wtp,
    fit_generic_mxl,
    simulate_mxl_market_share,
)

CONFIG_PATH = Path("config/cbc_categories/ecommerce.yaml")


@pytest.fixture(scope="module")
def config() -> CategoryConfig:
    return load_category_config(CONFIG_PATH)


@pytest.fixture(scope="module")
def design(config: CategoryConfig) -> GenericDesign:
    return generate_generic_design(
        config,
        GenericDesignConfig(n_tasks=6, n_profiles=3, n_optimization_restarts=2, random_seed=42),
    )


def _make_result(
    config: CategoryConfig,
    coef: np.ndarray | None = None,
    random_names: set[str] | None = None,
) -> MXLEstimationResult:
    coef_names = config.coef_names()
    if coef is None:
        coef = default_betas(config)
    if random_names is None:
        random_names = {coef_names[1]}

    all_names: list[str] = []
    all_values: list[float] = []
    for i, name in enumerate(coef_names):
        all_names.append(f"b_{name}")
        all_values.append(float(coef[i]))
        if name in random_names:
            all_names.append(f"b_{name}_s")
            all_values.append(0.1)

    return MXLEstimationResult(
        category=config.category,
        coef=coef,
        coef_names=coef_names,
        std_errors=np.full(len(coef_names), 0.05),
        all_param_names=all_names,
        all_param_values=np.array(all_values),
        all_param_stds=np.full(len(all_names), 0.05),
        random_coef_names=random_names,
        log_likelihood=-1500.0,
        null_log_likelihood=-2000.0,
        n_draws=100,
        n_individuals=50,
        n_obs=600,
        converged=True,
    )


class TestMXLResultStructure:
    def test_coef_count_matches(self, config: CategoryConfig) -> None:
        result = _make_result(config)
        assert len(result.coef) == config.n_dummy_params

    def test_coef_names_match(self, config: CategoryConfig) -> None:
        result = _make_result(config)
        assert result.coef_names == config.coef_names()

    def test_coef_dict(self, config: CategoryConfig) -> None:
        result = _make_result(config)
        d = result.coef_dict()
        assert len(d) == config.n_dummy_params
        for name in config.coef_names():
            assert name in d

    def test_mcfadden_r2_computed(self, config: CategoryConfig) -> None:
        result = _make_result(config)
        assert result.mcfadden_r2 is not None
        assert 0.0 <= result.mcfadden_r2 <= 1.0

    def test_mcfadden_r2_none_when_null_ll_missing(self, config: CategoryConfig) -> None:
        coef_names = config.coef_names()
        result = MXLEstimationResult(
            category=config.category,
            coef=default_betas(config),
            coef_names=coef_names,
            std_errors=np.zeros(len(coef_names)),
            all_param_names=[f"b_{n}" for n in coef_names],
            all_param_values=default_betas(config),
            all_param_stds=np.zeros(len(coef_names)),
            random_coef_names=set(),
            log_likelihood=-100.0,
            null_log_likelihood=None,
            n_draws=10,
            n_individuals=5,
            n_obs=30,
            converged=True,
        )
        assert result.mcfadden_r2 is None

    def test_random_std_dict(self, config: CategoryConfig) -> None:
        random_names = {config.coef_names()[1], config.coef_names()[2]}
        result = _make_result(config, random_names=random_names)
        stds = result.random_std_dict()
        assert config.coef_names()[1] in stds
        assert config.coef_names()[2] in stds
        assert stds[config.coef_names()[1]] == 0.1


class TestMXLWTP:
    def test_wtp_returns_dict(self, config: CategoryConfig) -> None:
        result = _make_result(config)
        wtp = compute_mxl_wtp(result, config)
        assert isinstance(wtp, dict)
        assert len(wtp) == config.n_dummy_params - 1

    def test_wtp_excludes_price(self, config: CategoryConfig) -> None:
        if config.price_attr is None:
            pytest.skip("No price attribute")
        result = _make_result(config)
        wtp = compute_mxl_wtp(result, config)
        assert config.price_attr.name not in wtp

    def test_wtp_positive_for_positive_coef_negative_price(self, config: CategoryConfig) -> None:
        if config.price_attr is None:
            pytest.skip("No price attribute")
        coef_names = config.coef_names()
        coef = np.full(len(coef_names), 0.15)
        price_idx = coef_names.index(config.price_attr.name)
        coef[price_idx] = -0.0001
        result = _make_result(config, coef=coef)
        wtp = compute_mxl_wtp(result, config)
        for name, value in wtp.items():
            assert value > 0, f"WTP for {name} should be positive"

    def test_wtp_inf_when_price_coef_zero(self, config: CategoryConfig) -> None:
        if config.price_attr is None:
            pytest.skip("No price attribute")
        coef_names = config.coef_names()
        coef = np.full(len(coef_names), 0.15)
        price_idx = coef_names.index(config.price_attr.name)
        coef[price_idx] = 0.0
        result = _make_result(config, coef=coef)
        wtp = compute_mxl_wtp(result, config)
        for value in wtp.values():
            assert value == float("inf")


class TestMXLMarketShare:
    def test_shares_sum_to_one(self, config: CategoryConfig) -> None:
        result = _make_result(config)
        products: list[tuple[str, GenericProfile]] = [
            ("A", GenericProfile(**{a.name: a.levels[0] for a in config.attributes})),
            ("B", GenericProfile(**{a.name: a.levels[-1] for a in config.attributes})),
        ]
        shares = simulate_mxl_market_share(result, config, products)
        assert len(shares) == 2
        assert abs(sum(shares.values()) - 1.0) < 1e-6

    def test_shares_in_range(self, config: CategoryConfig) -> None:
        result = _make_result(config)
        products: list[tuple[str, GenericProfile]] = [
            ("A", GenericProfile(**{a.name: a.levels[0] for a in config.attributes})),
            ("B", GenericProfile(**{a.name: a.levels[-1] for a in config.attributes})),
        ]
        shares = simulate_mxl_market_share(result, config, products)
        for _name, share in shares.items():
            assert 0.0 <= share <= 1.0

    def test_three_products(self, config: CategoryConfig) -> None:
        result = _make_result(config)
        levels_mid = [a.levels[len(a.levels) // 2] for a in config.attributes]
        products: list[tuple[str, GenericProfile]] = [
            ("A", GenericProfile(**{a.name: a.levels[0] for a in config.attributes})),
            ("B", GenericProfile(**dict(zip([a.name for a in config.attributes], levels_mid, strict=True)))),
            ("C", GenericProfile(**{a.name: a.levels[-1] for a in config.attributes})),
        ]
        shares = simulate_mxl_market_share(result, config, products)
        assert len(shares) == 3
        assert abs(sum(shares.values()) - 1.0) < 1e-6


@pytest.mark.slow
@pytest.mark.integration
class TestMXLIntegration:
    """Full biogeme MXL fit — slow, excluded from default ``poe test``."""

    def test_fit_smoke(
        self,
        design: GenericDesign,
        config: CategoryConfig,
    ) -> None:
        betas = default_betas(config)
        responses = simulate_generic_responses(design, config, betas, n_respondents=20, seed=42)
        result = fit_generic_mxl(
            design,
            config,
            responses,
            random_attributes=[config.coef_names()[1]],
            n_draws=50,
            seed=42,
        )
        assert isinstance(result, MXLEstimationResult)
        assert len(result.coef) == config.n_dummy_params
        assert np.all(np.isfinite(result.coef))
        assert result.n_draws == 50
        assert result.n_individuals > 0
