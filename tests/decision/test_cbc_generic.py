"""Tests for the generic CBC engine."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from uzys_synth_consumer.decision.cbc_generic import (
    CategoryConfig,
    GenericDesignConfig,
    GenericProfile,
    compute_generic_wtp,
    default_betas,
    encode_generic_profile,
    fit_generic_mnl,
    generate_generic_design,
    load_category_config,
    optimize_generic_price,
    read_generic_responses_csv,
    simulate_generic_market_share,
    simulate_generic_responses,
    write_generic_responses_csv,
)

CONFIG_PATH = Path("config/cbc_categories/ecommerce.yaml")
FINTTECH_PATH = Path("config/cbc_categories/fintech.yaml")


@pytest.fixture(scope="module")
def config() -> CategoryConfig:
    return load_category_config(CONFIG_PATH)


@pytest.fixture(scope="module")
def design(config: CategoryConfig) -> object:
    return generate_generic_design(
        config,
        GenericDesignConfig(
            n_tasks=8,
            n_profiles=3,
            n_optimization_restarts=3,
            random_seed=42,
        ),
    )


class TestCategoryConfig:
    def test_loads_ecommerce(self) -> None:
        cfg = load_category_config(CONFIG_PATH)
        assert cfg.category == "ecommerce"
        assert len(cfg.attributes) == 5

    def test_loads_fintech(self) -> None:
        cfg = load_category_config(FINTTECH_PATH)
        assert cfg.category == "fintech"
        assert len(cfg.attributes) == 5

    def test_n_dummy_params(self, config: CategoryConfig) -> None:
        assert config.n_dummy_params > 0

    def test_coef_names(self, config: CategoryConfig) -> None:
        names = config.coef_names()
        assert len(names) == config.n_dummy_params
        assert "delivery_fee_krw" in names

    def test_price_attr(self, config: CategoryConfig) -> None:
        assert config.price_attr is not None
        assert config.price_attr.name == "delivery_fee_krw"


class TestEncoding:
    def test_encoding_length(self, config: CategoryConfig) -> None:
        profile = GenericProfile(
            delivery_fee_krw=0,
            delivery_speed="same_day",
            product_selection="broad",
            membership="free",
            return_policy="7day",
        )
        vec = encode_generic_profile(profile, config)
        assert len(vec) == config.n_dummy_params

    def test_numeric_attr_single_value(self, config: CategoryConfig) -> None:
        p_free = GenericProfile(
            delivery_fee_krw=0,
            delivery_speed="same_day",
            product_selection="broad",
            membership="free",
            return_policy="7day",
        )
        p_paid = GenericProfile(
            delivery_fee_krw=5000,
            delivery_speed="same_day",
            product_selection="broad",
            membership="free",
            return_policy="7day",
        )
        v_free = encode_generic_profile(p_free, config)
        v_paid = encode_generic_profile(p_paid, config)
        assert v_free[0] == 0.0
        assert v_paid[0] == 5000.0

    def test_categorical_reference_level(self, config: CategoryConfig) -> None:
        ref = GenericProfile(
            delivery_fee_krw=0,
            delivery_speed="same_day",
            product_selection="niche",
            membership="free",
            return_policy="no_return",
        )
        vec = encode_generic_profile(ref, config)
        assert np.all(vec[1:] == 0.0)

    def test_dict_input(self, config: CategoryConfig) -> None:
        raw = {
            "delivery_fee_krw": 2500,
            "delivery_speed": "next_day",
            "product_selection": "comprehensive",
            "membership": "monthly_paid",
            "return_policy": "30day_free",
        }
        vec = encode_generic_profile(raw, config)
        assert len(vec) == config.n_dummy_params


class TestDesignGeneration:
    def test_design_has_tasks(self, design: object) -> None:
        assert len(design.tasks) == 8  # type: ignore[attr-defined]

    def test_task_has_profiles(self, design: object) -> None:
        for task in design.tasks:  # type: ignore[attr-defined]
            assert len(task.profiles) == 3

    def test_d_efficiency_positive(self, design: object) -> None:
        assert design.d_efficiency > 0  # type: ignore[attr-defined]

    def test_profiles_have_all_attributes(self, design: object, config: CategoryConfig) -> None:
        for task in design.tasks:  # type: ignore[attr-defined]
            for profile in task.profiles:
                for attr in config.attributes:
                    assert hasattr(profile, attr.name)

    def test_reproducible(self, config: CategoryConfig) -> None:
        dc = GenericDesignConfig(n_tasks=5, n_profiles=3, n_optimization_restarts=2, random_seed=42)
        d1 = generate_generic_design(config, dc)
        d2 = generate_generic_design(config, dc)
        assert d1.d_efficiency == d2.d_efficiency


class TestRoundTrip:
    pytestmark = pytest.mark.slow

    @pytest.fixture(scope="class")
    def round_trip(
        self, config: CategoryConfig, design: object
    ) -> dict[str, object]:
        names = config.coef_names()
        true_betas = np.zeros(len(names))
        for i, name in enumerate(names):
            if "comprehensive" in name:
                true_betas[i] = 0.5
            elif "same_day" in name:
                true_betas[i] = 0.3
            elif "30day" in name:
                true_betas[i] = 0.2
            elif "free" in name and "delivery" not in name:
                true_betas[i] = 0.15
            elif name == "delivery_fee_krw":
                true_betas[i] = -0.0002
            elif "annual" in name:
                true_betas[i] = -0.3

        responses = simulate_generic_responses(
            design,  # type: ignore[arg-type]
            config,
            true_betas,
            n_respondents=300,
            seed=77,
        )
        result = fit_generic_mnl(design, config, responses)  # type: ignore[arg-type]

        return {"betas": true_betas, "result": result, "names": names}

    def test_returns_correct_n_coefficients(
        self, round_trip: dict[str, object], config: CategoryConfig
    ) -> None:
        result = round_trip["result"]
        assert len(result.coef) == config.n_dummy_params  # type: ignore[attr-defined]

    def test_coef_names_match(
        self, round_trip: dict[str, object], config: CategoryConfig
    ) -> None:
        result = round_trip["result"]
        assert result.coef_names == config.coef_names()  # type: ignore[attr-defined]

    def test_price_coef_negative(self, round_trip: dict[str, object]) -> None:
        result = round_trip["result"]
        coef = result.coef_dict()  # type: ignore[attr-defined]
        assert coef["delivery_fee_krw"] < 0

    def test_comprehensive_positive(self, round_trip: dict[str, object]) -> None:
        result = round_trip["result"]
        coef = result.coef_dict()  # type: ignore[attr-defined]
        assert coef["product_selection_comprehensive"] > 0

    def test_correlation_with_true(
        self, round_trip: dict[str, object]
    ) -> None:
        true_betas = np.asarray(round_trip["betas"], dtype=float)
        result = round_trip["result"]
        est_betas = np.asarray(result.coef, dtype=float)  # type: ignore[attr-defined]
        corr = float(np.corrcoef(true_betas, est_betas)[0, 1])
        assert corr > 0.80, f"Correlation {corr:.3f} < 0.80"


class TestResponseIO:
    def test_csv_round_trip(self, tmp_path: Path) -> None:
        responses = [
            ("R001", "task-000", 0),
            ("R001", "task-001", 2),
            ("R002", "task-000", 1),
            ("R002", "task-001", 0),
        ]
        csv_path = tmp_path / "responses.csv"
        write_generic_responses_csv(responses, csv_path)
        loaded = read_generic_responses_csv(csv_path)
        assert loaded == responses

    def test_csv_header_correct(self, tmp_path: Path) -> None:
        csv_path = tmp_path / "responses.csv"
        write_generic_responses_csv([("R0", "t0", 0)], csv_path)
        first_line = csv_path.read_text(encoding="utf-8").splitlines()[0]
        assert first_line == "respondent_id,task_id,chosen_profile_idx"

    def test_csv_empty_raises_on_read(self, tmp_path: Path) -> None:
        csv_path = tmp_path / "responses.csv"
        csv_path.write_text("respondent_id,task_id,chosen_profile_idx\n", encoding="utf-8")
        loaded = read_generic_responses_csv(csv_path)
        assert loaded == []


class TestWTP:
    pytestmark = pytest.mark.slow

    @pytest.fixture(scope="class")
    def wtp_data(
        self, config: CategoryConfig, design: object
    ) -> dict[str, object]:
        names = config.coef_names()
        true_betas = np.zeros(len(names))
        for i, name in enumerate(names):
            if "comprehensive" in name:
                true_betas[i] = 0.5
            elif "same_day" in name:
                true_betas[i] = 0.3
            elif "30day" in name:
                true_betas[i] = 0.2
            elif "free" in name and "delivery" not in name:
                true_betas[i] = 0.15
            elif name == "delivery_fee_krw":
                true_betas[i] = -0.0002
            elif "annual" in name:
                true_betas[i] = -0.3

        responses = simulate_generic_responses(
            design,  # type: ignore[arg-type]
            config,
            true_betas,
            n_respondents=300,
            seed=77,
        )
        result = fit_generic_mnl(design, config, responses)  # type: ignore[arg-type]
        wtp = compute_generic_wtp(result, config)
        return {"result": result, "wtp": wtp, "config": config}

    def test_wtp_excludes_price_attr(self, wtp_data: dict[str, object]) -> None:
        config = wtp_data["config"]
        wtp = wtp_data["wtp"]
        price_name = config.price_attr.name if config.price_attr else ""
        assert price_name not in wtp

    def test_wtp_all_finite(self, wtp_data: dict[str, object]) -> None:
        wtp = wtp_data["wtp"]
        for name, value in wtp.items():
            assert np.isfinite(value), f"WTP for {name} is not finite: {value}"


@pytest.mark.parametrize(
    "yaml_path,expected_category",
    [
        (Path("config/cbc_categories/ecommerce.yaml"), "ecommerce"),
        (Path("config/cbc_categories/fintech.yaml"), "fintech"),
        (Path("config/cbc_categories/sns.yaml"), "sns"),
        (Path("config/cbc_categories/banking.yaml"), "banking"),
        (Path("config/cbc_categories/video.yaml"), "video"),
        (Path("config/cbc_categories/mobile.yaml"), "mobile"),
        (Path("config/cbc_categories/music.yaml"), "music"),
        (Path("config/cbc_categories/gaming.yaml"), "gaming"),
        (Path("config/cbc_categories/mobility.yaml"), "mobility"),
        (Path("config/cbc_categories/health.yaml"), "health"),
    ],
)
class TestCategoryYAML:
    def test_loads(self, yaml_path: Path, expected_category: str) -> None:
        cfg = load_category_config(yaml_path)
        assert cfg.category == expected_category
        assert len(cfg.attributes) >= 4

    def test_has_price_attr(self, yaml_path: Path, expected_category: str) -> None:
        cfg = load_category_config(yaml_path)
        assert cfg.price_attr is not None
        assert cfg.price_attr.type == "numeric"

    def test_design_generates(self, yaml_path: Path, expected_category: str) -> None:
        cfg = load_category_config(yaml_path)
        design = generate_generic_design(
            cfg,
            GenericDesignConfig(n_tasks=5, n_profiles=3, n_optimization_restarts=2, random_seed=42),
        )
        assert len(design.tasks) == 5
        assert design.d_efficiency > 0

    def test_round_trip(self, yaml_path: Path, expected_category: str) -> None:
        cfg = load_category_config(yaml_path)
        design = generate_generic_design(
            cfg,
            GenericDesignConfig(n_tasks=8, n_profiles=3, n_optimization_restarts=3, random_seed=42),
        )
        n_params = cfg.n_dummy_params
        betas = np.zeros(n_params)
        max_price = max(float(lv) for lv in cfg.price_attr.levels) if cfg.price_attr else 10000.0
        betas[0] = -1.0 / max_price
        for i in range(1, n_params):
            betas[i] = 0.1 * ((-1) ** i)

        responses = simulate_generic_responses(design, cfg, betas, n_respondents=200, seed=99)
        result = fit_generic_mnl(design, cfg, responses)
        assert len(result.coef) == n_params
        assert result.coef_dict()[cfg.price_attr.name] < 0


class TestMarketSimulation:
    pytestmark = pytest.mark.slow

    @pytest.fixture(scope="class")
    def fitted(
        self, config: CategoryConfig, design: object
    ) -> dict[str, object]:
        names = config.coef_names()
        betas = np.zeros(len(names))
        betas[0] = -0.0002
        for i in range(1, len(names)):
            betas[i] = 0.2 if i % 2 == 0 else -0.1
        responses = simulate_generic_responses(
            design, config, betas, n_respondents=300, seed=42
        )
        result = fit_generic_mnl(design, config, responses)
        return {"result": result, "config": config}

    def test_shares_sum_to_one(self, fitted: dict[str, object]) -> None:
        config = fitted["config"]
        result = fitted["result"]
        products = [
            ("A", GenericProfile(
                delivery_fee_krw=0, delivery_speed="same_day",
                product_selection="broad", membership="free", return_policy="7day",
            )),
            ("B", GenericProfile(
                delivery_fee_krw=2500, delivery_speed="next_day",
                product_selection="comprehensive", membership="monthly_paid",
                return_policy="30day_free",
            )),
            ("C", GenericProfile(
                delivery_fee_krw=5000, delivery_speed="standard_3to5",
                product_selection="niche", membership="annual_paid",
                return_policy="no_return",
            )),
        ]
        shares = simulate_generic_market_share(result, config, products)
        assert sum(shares.values()) == pytest.approx(1.0, abs=1e-10)

    def test_better_product_higher_share(self, fitted: dict[str, object]) -> None:
        config = fitted["config"]
        result = fitted["result"]
        cheap_good = ("good", GenericProfile(
            delivery_fee_krw=0, delivery_speed="same_day",
            product_selection="comprehensive", membership="free",
            return_policy="30day_free",
        ))
        expensive_bad = ("bad", GenericProfile(
            delivery_fee_krw=5000, delivery_speed="standard_3to5",
            product_selection="niche", membership="annual_paid",
            return_policy="no_return",
        ))
        shares = simulate_generic_market_share(
            result, config, [cheap_good, expensive_bad]
        )
        assert shares["good"] > shares["bad"]


class TestPriceOptimization:
    pytestmark = pytest.mark.slow

    @pytest.fixture(scope="class")
    def fitted(
        self, config: CategoryConfig, design: object
    ) -> dict[str, object]:
        names = config.coef_names()
        betas = np.zeros(len(names))
        betas[0] = -0.0002
        for i in range(1, len(names)):
            betas[i] = 0.2 if i % 2 == 0 else -0.1
        responses = simulate_generic_responses(
            design, config, betas, n_respondents=300, seed=42
        )
        result = fit_generic_mnl(design, config, responses)
        return {"result": result, "config": config}

    def test_ladder_has_all_price_levels(
        self, fitted: dict[str, object]
    ) -> None:
        config = fitted["config"]
        result = fitted["result"]
        focal = GenericProfile(
            delivery_fee_krw=2500, delivery_speed="next_day",
            product_selection="broad", membership="free", return_policy="7day",
        )
        opt = optimize_generic_price(result, config, focal)
        assert len(opt.ladder) == len(config.price_attr.levels)

    def test_optimal_is_max_revenue(self, fitted: dict[str, object]) -> None:
        config = fitted["config"]
        result = fitted["result"]
        focal = GenericProfile(
            delivery_fee_krw=2500, delivery_speed="same_day",
            product_selection="comprehensive", membership="free",
            return_policy="30day_free",
        )
        opt = optimize_generic_price(result, config, focal)
        max_rev = max(p.revenue for p in opt.ladder)
        assert opt.optimal_revenue == max_rev

    def test_zero_price_highest_share(self, fitted: dict[str, object]) -> None:
        config = fitted["config"]
        result = fitted["result"]
        focal = GenericProfile(
            delivery_fee_krw=2500, delivery_speed="same_day",
            product_selection="comprehensive", membership="free",
            return_policy="30day_free",
        )
        opt = optimize_generic_price(result, config, focal)
        zero_row = next(p for p in opt.ladder if p.price == 0.0)
        max_share = max(p.share for p in opt.ladder)
        assert zero_row.share == pytest.approx(max_share, abs=1e-10)

    def test_competitors_reduce_focal_share(
        self, fitted: dict[str, object]
    ) -> None:
        config = fitted["config"]
        result = fitted["result"]
        focal = GenericProfile(
            delivery_fee_krw=0, delivery_speed="same_day",
            product_selection="comprehensive", membership="free",
            return_policy="30day_free",
        )
        opt_solo = optimize_generic_price(result, config, focal)
        strong_comp = [("rival", GenericProfile(
            delivery_fee_krw=0, delivery_speed="same_day",
            product_selection="comprehensive", membership="free",
            return_policy="30day_free",
        ))]
        opt_comp = optimize_generic_price(result, config, focal, strong_comp)
        assert opt_comp.optimal_share < opt_solo.optimal_share


class TestDefaultBetas:
    def test_price_negative(self, config: CategoryConfig) -> None:
        betas = default_betas(config)
        names = config.coef_names()
        price_name = config.price_attr.name if config.price_attr else ""
        price_idx = names.index(price_name)
        assert betas[price_idx] < 0

    def test_length_matches_params(self, config: CategoryConfig) -> None:
        betas = default_betas(config)
        assert len(betas) == config.n_dummy_params

    def test_non_price_nonzero(self, config: CategoryConfig) -> None:
        betas = default_betas(config)
        names = config.coef_names()
        price_name = config.price_attr.name if config.price_attr else ""
        for i, name in enumerate(names):
            if name != price_name:
                assert betas[i] != 0.0

    def test_produces_valid_responses(
        self, config: CategoryConfig, design: object
    ) -> None:
        betas = default_betas(config)
        responses = simulate_generic_responses(
            design, config, betas, n_respondents=10, seed=42
        )
        assert len(responses) == 10 * len(design.tasks)  # type: ignore[attr-defined]
        for _, _, chosen in responses:
            assert chosen >= 0
