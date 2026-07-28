"""Tests for CBC response schema, simulator, and I/O."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pytest

from uzys_synth_consumer.decision.cbc import CBCDesignConfig, generate_cbc_design
from uzys_synth_consumer.decision.cbc_response import (
    CBC_COEF_NAMES,
    RESPONSE_CSV_COLUMNS,
    CBCResponseSet,
    CBCResponseSimulatorConfig,
    read_responses_csv,
    read_responses_json,
    responses_to_csv,
    responses_to_json,
    simulate_cbc_responses,
    write_responses_csv,
    write_responses_json,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def small_design() -> object:
    """Small CBC design for fast tests (3 tasks, 3 profiles, seed=42)."""
    return generate_cbc_design(
        CBCDesignConfig(
            n_tasks_per_respondent=3,
            n_profiles_per_task=3,
            n_planned_respondents=10,
            random_seed=42,
            n_optimization_restarts=2,
        )
    )


@pytest.fixture
def small_response_set(small_design: object) -> CBCResponseSet:
    return simulate_cbc_responses(
        small_design,  # type: ignore[arg-type]
        n_respondents=5,
        config=CBCResponseSimulatorConfig(seed=99),
    )


# ---------------------------------------------------------------------------
# CBCResponseSimulatorConfig
# ---------------------------------------------------------------------------


class TestSimulatorConfig:
    def test_coefficient_vector_length(self) -> None:
        config = CBCResponseSimulatorConfig()
        betas = config.to_coefficients()
        assert len(betas) == 14

    def test_coefficient_names_match_length(self) -> None:
        assert len(CBC_COEF_NAMES) == 14

    def test_price_coefficients_negative(self) -> None:
        """All price part-worths should be negative (price sensitivity)."""
        config = CBCResponseSimulatorConfig()
        betas = config.to_coefficients()
        price_betas = betas[:5]
        assert np.all(price_betas < 0)

    def test_price_monotonicity(self) -> None:
        """Higher price → more negative utility."""
        config = CBCResponseSimulatorConfig()
        betas = config.to_coefficients()
        for i in range(4):
            assert betas[i] > betas[i + 1]


# ---------------------------------------------------------------------------
# Simulator
# ---------------------------------------------------------------------------


class TestSimulator:
    def test_response_count(self, small_design: object) -> None:
        rs = simulate_cbc_responses(small_design, n_respondents=5)  # type: ignore[arg-type]
        assert len(rs.responses) == 5 * 3  # 5 respondents x 3 tasks

    def test_respondent_ids(self, small_design: object) -> None:
        rs = simulate_cbc_responses(small_design, n_respondents=5)  # type: ignore[arg-type]
        ids = {r.respondent_id for r in rs.responses}
        assert ids == {f"R{i:04d}" for i in range(5)}

    def test_chosen_idx_in_range(self, small_design: object) -> None:
        rs = simulate_cbc_responses(small_design, n_respondents=5)  # type: ignore[arg-type]
        for r in rs.responses:
            assert 0 <= r.chosen_profile_idx < 3

    def test_metadata_preserved(self, small_design: object) -> None:
        rs = simulate_cbc_responses(
            small_design,  # type: ignore[arg-type]
            n_respondents=10,
            config=CBCResponseSimulatorConfig(seed=77),
        )
        assert rs.n_respondents == 10
        assert rs.n_tasks_per_respondent == 3
        assert rs.seed == 77
        assert rs.design_id == small_design.design_id  # type: ignore[attr-defined]

    def test_reproducibility(self, small_design: object) -> None:
        """Same seed → identical responses."""
        config = CBCResponseSimulatorConfig(seed=42)
        rs1 = simulate_cbc_responses(small_design, n_respondents=5, config=config)  # type: ignore[arg-type]
        rs2 = simulate_cbc_responses(small_design, n_respondents=5, config=config)  # type: ignore[arg-type]
        assert [r.chosen_profile_idx for r in rs1.responses] == [
            r.chosen_profile_idx for r in rs2.responses
        ]

    def test_different_seed_different_responses(self, small_design: object) -> None:
        rs1 = simulate_cbc_responses(
            small_design,  # type: ignore[arg-type]
            n_respondents=5,
            config=CBCResponseSimulatorConfig(seed=1),
        )
        rs2 = simulate_cbc_responses(
            small_design,  # type: ignore[arg-type]
            n_respondents=5,
            config=CBCResponseSimulatorConfig(seed=2),
        )
        assert rs1.responses != rs2.responses

    def test_choices_not_all_same(self, small_design: object) -> None:
        """With Gumbel noise, not all choices should be the same profile."""
        rs = simulate_cbc_responses(small_design, n_respondents=20)  # type: ignore[arg-type]
        chosen_set = {r.chosen_profile_idx for r in rs.responses}
        assert len(chosen_set) > 1


# ---------------------------------------------------------------------------
# CSV I/O
# ---------------------------------------------------------------------------


class TestCsvIO:
    def test_csv_has_header_and_rows(self, small_response_set: CBCResponseSet) -> None:
        text = responses_to_csv(small_response_set)
        lines = text.strip().splitlines()
        assert lines[0] == ",".join(RESPONSE_CSV_COLUMNS)
        assert len(lines) - 1 == len(small_response_set.responses)

    def test_csv_values_match(self, small_response_set: CBCResponseSet) -> None:
        text = responses_to_csv(small_response_set)
        reader = csv.DictReader(text.splitlines())
        for row, resp in zip(reader, small_response_set.responses, strict=False):
            assert row["respondent_id"] == resp.respondent_id
            assert row["task_id"] == resp.task_id
            assert int(row["chosen_profile_idx"]) == resp.chosen_profile_idx

    def test_write_and_read_csv(
        self, tmp_path: Path, small_response_set: CBCResponseSet
    ) -> None:
        csv_path = tmp_path / "responses.csv"
        write_responses_csv(small_response_set, csv_path)
        loaded = read_responses_csv(csv_path)

        assert len(loaded.responses) == len(small_response_set.responses)
        for orig, imp in zip(
            small_response_set.responses, loaded.responses, strict=True
        ):
            assert orig.respondent_id == imp.respondent_id
            assert orig.task_id == imp.task_id
            assert orig.chosen_profile_idx == imp.chosen_profile_idx

    def test_csv_metadata_inferred(self, tmp_path: Path, small_response_set: CBCResponseSet) -> None:
        """CSV import infers n_respondents and n_tasks from data."""
        csv_path = tmp_path / "responses.csv"
        write_responses_csv(small_response_set, csv_path)
        loaded = read_responses_csv(csv_path)
        assert loaded.n_respondents == 5
        assert loaded.n_tasks_per_respondent == 3
        assert loaded.design_id == "imported"


# ---------------------------------------------------------------------------
# JSON I/O
# ---------------------------------------------------------------------------


class TestJsonIO:
    def test_json_has_metadata(self, small_response_set: CBCResponseSet) -> None:
        data = json.loads(responses_to_json(small_response_set))
        assert data["design_id"] == small_response_set.design_id
        assert data["n_respondents"] == small_response_set.n_respondents
        assert data["seed"] == small_response_set.seed
        assert "responses" in data

    def test_json_round_trip(
        self, tmp_path: Path, small_response_set: CBCResponseSet
    ) -> None:
        json_path = tmp_path / "responses.json"
        write_responses_json(small_response_set, json_path)
        loaded = read_responses_json(json_path)

        assert loaded.design_id == small_response_set.design_id
        assert loaded.n_respondents == small_response_set.n_respondents
        assert loaded.seed == small_response_set.seed
        assert loaded.responses == small_response_set.responses

    def test_json_preserves_simulator_config(
        self, small_response_set: CBCResponseSet
    ) -> None:
        """JSON should preserve the simulator config summary."""
        loaded = CBCResponseSet.model_validate_json(
            responses_to_json(small_response_set)
        )
        assert loaded.simulator_config_summary == small_response_set.simulator_config_summary
