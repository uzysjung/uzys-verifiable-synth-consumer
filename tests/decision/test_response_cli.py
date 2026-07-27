"""Tests for simulate-responses and analyze-responses CLI commands."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from uzys_synth_consumer.cli import app

runner = CliRunner()
pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def design_json_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Generate a small design JSON for CLI tests."""
    from uzys_synth_consumer.decision import CBCDesignConfig, generate_cbc_design

    tmp = tmp_path_factory.mktemp("cli_design")
    design = generate_cbc_design(
        CBCDesignConfig(
            n_tasks_per_respondent=10,
            n_profiles_per_task=3,
            n_planned_respondents=200,
            random_seed=42,
        )
    )
    path = tmp / "cbc_design.json"
    path.write_text(design.model_dump_json(indent=2), encoding="utf-8")
    return path


class TestSimulateResponses:
    def test_simulate_creates_csv(
        self, design_json_path: Path, tmp_path: Path
    ) -> None:
        out = tmp_path / "sim_responses.csv"
        result = runner.invoke(
            app,
            [
                "simulate-responses",
                str(design_json_path),
                "--output",
                str(out),
                "--respondents",
                "50",
                "--seed",
                "42",
            ],
        )
        assert result.exit_code == 0
        assert out.exists()
        assert out.stat().st_size > 0

    def test_simulate_csv_has_correct_rows(
        self, design_json_path: Path, tmp_path: Path
    ) -> None:
        out = tmp_path / "sim_responses.csv"
        runner.invoke(
            app,
            [
                "simulate-responses",
                str(design_json_path),
                "--output",
                str(out),
                "--respondents",
                "30",
            ],
        )
        rows = list(csv.DictReader(out.open(encoding="utf-8")))
        assert len(rows) == 30 * 10  # 30 respondents x 10 tasks

    def test_simulate_fails_on_missing_design(self, tmp_path: Path) -> None:
        result = runner.invoke(
            app,
            [
                "simulate-responses",
                str(tmp_path / "nonexistent.json"),
            ],
        )
        assert result.exit_code != 0


class TestAnalyzeResponses:
    def test_analyze_runs_successfully(
        self, design_json_path: Path, tmp_path: Path
    ) -> None:
        # First simulate some responses
        resp_path = tmp_path / "responses.csv"
        runner.invoke(
            app,
            [
                "simulate-responses",
                str(design_json_path),
                "--output",
                str(resp_path),
                "--respondents",
                "200",
                "--seed",
                "42",
            ],
        )

        # Then analyze them
        result = runner.invoke(
            app,
            [
                "analyze-responses",
                str(design_json_path),
                str(resp_path),
            ],
        )
        assert result.exit_code == 0
        assert "Conditional Logit" in result.stdout

    def test_analyze_json_output(
        self, design_json_path: Path, tmp_path: Path
    ) -> None:
        resp_path = tmp_path / "responses.csv"
        runner.invoke(
            app,
            [
                "simulate-responses",
                str(design_json_path),
                "--output",
                str(resp_path),
                "--respondents",
                "200",
                "--seed",
                "7",
            ],
        )

        result = runner.invoke(
            app,
            [
                "analyze-responses",
                str(design_json_path),
                str(resp_path),
                "--json",
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        assert "design_id" in data
        assert "coefficients" in data
        assert len(data["coefficients"]) == 14
        assert "std_errors" in data

    def test_analyze_price_coefficients_negative(
        self, design_json_path: Path, tmp_path: Path
    ) -> None:
        """All price coefficients should be negative."""
        resp_path = tmp_path / "responses.csv"
        runner.invoke(
            app,
            [
                "simulate-responses",
                str(design_json_path),
                "--output",
                str(resp_path),
                "--respondents",
                "200",
                "--seed",
                "42",
            ],
        )

        result = runner.invoke(
            app,
            [
                "analyze-responses",
                str(design_json_path),
                str(resp_path),
                "--json",
            ],
        )
        data = json.loads(result.stdout)
        coefs = data["coefficients"]
        price_names = [
            "price_9900",
            "price_14900",
            "price_19900",
            "price_24900",
            "price_29900",
        ]
        for name in price_names:
            assert coefs[name] < 0, f"{name} should be negative"

    def test_analyze_fails_on_missing_files(self, tmp_path: Path) -> None:
        result = runner.invoke(
            app,
            [
                "analyze-responses",
                str(tmp_path / "no.json"),
                str(tmp_path / "no.csv"),
            ],
        )
        assert result.exit_code != 0


def _products_json_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    tmp = tmp_path_factory.mktemp("market")
    path = tmp / "products.json"
    path.write_text(
        json.dumps(
            [
                {
                    "name": "Premium",
                    "monthly_price_krw": 19900,
                    "content_library": "comprehensive",
                    "ads": "none",
                    "video_quality": "uhd_4k_hdr",
                    "concurrent_streams": "two",
                    "offline_download": "yes",
                },
                {
                    "name": "Budget",
                    "monthly_price_krw": 9900,
                    "content_library": "korean_drama_variety",
                    "ads": "standard",
                    "video_quality": "fhd",
                    "concurrent_streams": "one",
                    "offline_download": "no",
                },
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


class TestMarketSimulation:
    @pytest.fixture(scope="module")
    def products_json(
        self, tmp_path_factory: pytest.TempPathFactory
    ) -> Path:
        return _products_json_path(tmp_path_factory)

    def test_market_sim_runs(
        self,
        design_json_path: Path,
        products_json: Path,
        tmp_path: Path,
    ) -> None:
        resp_path = tmp_path / "responses.csv"
        runner.invoke(
            app,
            [
                "simulate-responses",
                str(design_json_path),
                "--output",
                str(resp_path),
                "--respondents",
                "200",
                "--seed",
                "42",
            ],
        )

        result = runner.invoke(
            app,
            [
                "market-simulation",
                str(design_json_path),
                str(resp_path),
                str(products_json),
            ],
        )
        assert result.exit_code == 0
        assert "Premium" in result.stdout
        assert "Budget" in result.stdout

    def test_market_sim_json_output(
        self,
        design_json_path: Path,
        products_json: Path,
        tmp_path: Path,
    ) -> None:
        resp_path = tmp_path / "responses.csv"
        runner.invoke(
            app,
            [
                "simulate-responses",
                str(design_json_path),
                "--output",
                str(resp_path),
                "--respondents",
                "200",
            ],
        )

        result = runner.invoke(
            app,
            [
                "market-simulation",
                str(design_json_path),
                str(resp_path),
                str(products_json),
                "--json",
            ],
        )
        assert result.exit_code == 0
        shares = json.loads(result.stdout)
        assert "Premium" in shares
        assert "Budget" in shares
        assert abs(sum(shares.values()) - 1.0) < 1e-10

    def test_market_sim_premium_beats_budget(
        self,
        design_json_path: Path,
        products_json: Path,
        tmp_path: Path,
    ) -> None:
        """Premium product (better features) should get higher share."""
        resp_path = tmp_path / "responses.csv"
        runner.invoke(
            app,
            [
                "simulate-responses",
                str(design_json_path),
                "--output",
                str(resp_path),
                "--respondents",
                "200",
                "--seed",
                "42",
            ],
        )

        result = runner.invoke(
            app,
            [
                "market-simulation",
                str(design_json_path),
                str(resp_path),
                str(products_json),
                "--json",
            ],
        )
        shares = json.loads(result.stdout)
        assert shares["Premium"] > shares["Budget"]
