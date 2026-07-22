"""Smoke tests for the ``uzys validate-raw-data`` CLI command."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from uzys_synth_consumer.cli import app


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


class TestValidateRawDataCommand:
    def test_default_invocation_lists_coverage(
        self, runner: CliRunner, real_config_path: Path
    ) -> None:
        result = runner.invoke(
            app, ["validate-raw-data", "--config", str(real_config_path)]
        )
        assert result.exit_code == 0, result.stderr
        assert "Variable Harmonization Coverage" in result.stdout

    def test_json_payload_has_expected_shape(
        self, runner: CliRunner, real_config_path: Path
    ) -> None:
        result = runner.invoke(
            app, ["validate-raw-data", "--config", str(real_config_path), "--json"]
        )
        assert result.exit_code == 0, result.stderr
        payload = json.loads(result.stdout)
        assert payload["canonical_count"] == 8
        # The real config fully covers all sources, so no blocking gaps.
        blocking = [g for g in payload["gaps"] if g["is_blocking"]]
        assert blocking == []

    def test_missing_config_exits_nonzero(self, runner: CliRunner, tmp_path: Path) -> None:
        result = runner.invoke(
            app, ["validate-raw-data", "--config", str(tmp_path / "nope.yaml")]
        )
        assert result.exit_code == 1
        assert "not found" in result.stderr.lower()

    def test_source_filter_restricts_output(
        self, runner: CliRunner, real_config_path: Path
    ) -> None:
        result = runner.invoke(
            app,
            [
                "validate-raw-data",
                "--config",
                str(real_config_path),
                "--source",
                "kisdi_media_panel",
                "--json",
            ],
        )
        assert result.exit_code == 0, result.stderr
        payload = json.loads(result.stdout)
        gap_sources = {g["source_id"] for g in payload["gaps"]}
        assert gap_sources <= {"kisdi_media_panel"}

    def test_strict_mode_exits_nonzero_on_blocking_gap(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        bad_config = tmp_path / "bad.yaml"
        bad_config.write_text(
            """
canonical_variables:
  - name: age
    type: numeric
    range: [0, 120]
    required: true
source_mappings:
  src_a: {}
""",
            encoding="utf-8",
        )
        result = runner.invoke(
            app,
            ["validate-raw-data", "--config", str(bad_config), "--strict"],
        )
        assert result.exit_code == 1
        assert "missing required" in result.stderr.lower()

    def test_strict_mode_passes_when_no_blocking_gaps(
        self, runner: CliRunner, real_config_path: Path
    ) -> None:
        result = runner.invoke(
            app,
            [
                "validate-raw-data",
                "--config",
                str(real_config_path),
                "--strict",
            ],
        )
        assert result.exit_code == 0, result.stderr
