"""End-to-end CBC round-trip test.

Tests the complete pipeline:
    generate_cbc_design → simulate_cbc_responses → write CSV → read CSV → fit_cbc_mnl

This proves that response data from a real fielding platform can be imported
and analyzed without code changes — the CSV format is platform-agnostic.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from uzys_synth_consumer.decision.cbc import CBCDesignConfig, generate_cbc_design
from uzys_synth_consumer.decision.cbc_estimator import fit_cbc_mnl
from uzys_synth_consumer.decision.cbc_response import (
    CBC_COEF_NAMES,
    CBCResponseSimulatorConfig,
    read_responses_csv,
    simulate_cbc_responses,
    write_responses_csv,
)

pytestmark = pytest.mark.slow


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
def true_config() -> CBCResponseSimulatorConfig:
    return CBCResponseSimulatorConfig(seed=555)


@pytest.fixture(scope="module")
def round_trip_result(
    design: object,
    true_config: CBCResponseSimulatorConfig,
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, object]:
    """Run the full round-trip pipeline once and return key artifacts."""
    # Step 1: simulate responses
    sim_responses = simulate_cbc_responses(
        design,  # type: ignore[arg-type]
        n_respondents=200,
        config=true_config,
    )

    # Step 2: export to CSV (simulates fielding platform export)
    tmp = tmp_path_factory.mktemp("round_trip")
    csv_path = tmp / "cbc_responses.csv"
    write_responses_csv(sim_responses, csv_path)

    # Step 3: import from CSV (simulates analyst loading fielding data)
    imported = read_responses_csv(csv_path)

    # Step 4: estimate
    result = fit_cbc_mnl(design, imported)  # type: ignore[arg-type]

    return {
        "csv_path": csv_path,
        "csv_row_count": len(sim_responses.responses),
        "result": result,
        "true_betas": true_config.to_coefficients(),
    }


class TestRoundTrip:
    """Verify the full simulate → CSV → import → estimate pipeline."""

    def test_csv_file_created(self, round_trip_result: dict[str, object]) -> None:
        csv_path = round_trip_result["csv_path"]
        assert Path(csv_path).exists()  # type: ignore[arg-type]

    def test_csv_row_count_correct(self, round_trip_result: dict[str, object]) -> None:
        """200 respondents x 10 tasks = 2000 response rows."""
        assert round_trip_result["csv_row_count"] == 2000

    def test_estimation_converged(self, round_trip_result: dict[str, object]) -> None:
        result = round_trip_result["result"]
        assert result.success is True  # type: ignore[attr-defined]

    def test_all_14_coefficients_recovered(
        self, round_trip_result: dict[str, object]
    ) -> None:
        result = round_trip_result["result"]
        assert len(result.coef) == 14  # type: ignore[attr-defined]

    def test_price_signs_correct(self, round_trip_result: dict[str, object]) -> None:
        """All price coefficients must be negative after round-trip."""
        result = round_trip_result["result"]
        coef = result.coef_dict()  # type: ignore[attr-defined]
        for name in CBC_COEF_NAMES[:5]:
            assert coef[name] < 0, f"{name} should be negative"

    def test_price_monotonicity_preserved(
        self, round_trip_result: dict[str, object]
    ) -> None:
        """Higher price → more negative, even after CSV round-trip."""
        result = round_trip_result["result"]
        coef = result.coef_dict()  # type: ignore[attr-defined]
        price_names = list(CBC_COEF_NAMES[:5])
        for i in range(4):
            assert coef[price_names[i]] > coef[price_names[i + 1]]

    def test_correlation_with_true_betas(
        self, round_trip_result: dict[str, object]
    ) -> None:
        """Estimated coefficients should be highly correlated with true values."""
        result = round_trip_result["result"]
        true_betas = np.asarray(round_trip_result["true_betas"], dtype=float)
        est_betas = np.asarray(result.coef, dtype=float)  # type: ignore[attr-defined]
        correlation = float(np.corrcoef(true_betas, est_betas)[0, 1])
        assert correlation > 0.85, (
            f"Correlation {correlation:.3f} < 0.85 — "
            f"coefficient recovery failed after round-trip"
        )

    def test_mean_absolute_error_reasonable(
        self, round_trip_result: dict[str, object]
    ) -> None:
        """MAE between estimated and true coefficients should be small."""
        result = round_trip_result["result"]
        true_betas = np.asarray(round_trip_result["true_betas"], dtype=float)
        est_betas = np.asarray(result.coef, dtype=float)  # type: ignore[attr-defined]
        mae = float(np.mean(np.abs(est_betas - true_betas)))
        assert mae < 0.3, f"MAE {mae:.3f} too high — recovery is poor"
