"""Smoke tests for the ``uzys download-data`` CLI command."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from uzys_synth_consumer.cli import app


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def invocation_args(real_plan_path: Path) -> list[str]:
    """Default args: invoke download-data against the real plan file."""
    return ["download-data", "--plan", str(real_plan_path)]


class TestDownloadDataCommand:
    def test_default_invocation_lists_all_sources(
        self, runner: CliRunner, invocation_args: list[str]
    ) -> None:
        result = runner.invoke(app, invocation_args)
        assert result.exit_code == 0, result.stderr
        assert "Raw Data Ingestion Status" in result.stdout
        for source in ("mdis", "kisdi_media_panel", "kca_consumer_indicators", "nia_digital_divide"):
            assert source in result.stdout

    def test_source_filter_restricts_output(
        self, runner: CliRunner, real_plan_path: Path
    ) -> None:
        result = runner.invoke(
            app, ["download-data", "--plan", str(real_plan_path), "--source", "kisdi_media_panel"]
        )
        assert result.exit_code == 0, result.stderr
        assert "kisdi_media_panel" in result.stdout
        # Other sources should NOT appear in the table body
        assert "mdis" not in result.stdout

    def test_unknown_source_filter_exits_nonzero(
        self, runner: CliRunner, real_plan_path: Path
    ) -> None:
        result = runner.invoke(
            app, ["download-data", "--plan", str(real_plan_path), "--source", "nope"]
        )
        assert result.exit_code == 1
        assert "no procedures match" in result.stderr.lower()

    def test_json_flag_emits_valid_payload(
        self, runner: CliRunner, real_plan_path: Path
    ) -> None:
        result = runner.invoke(
            app, ["download-data", "--plan", str(real_plan_path), "--json"]
        )
        assert result.exit_code == 0, result.stderr
        payload = json.loads(result.stdout)
        assert payload["source_count"] == 4
        assert {r["source_id"] for r in payload["reports"]} == {
            "mdis",
            "kisdi_media_panel",
            "kca_consumer_indicators",
            "nia_digital_divide",
        }

    def test_missing_plan_file_exits_nonzero(self, runner: CliRunner, tmp_path: Path) -> None:
        result = runner.invoke(
            app, ["download-data", "--plan", str(tmp_path / "nope.yaml")]
        )
        assert result.exit_code == 1
        assert "not found" in result.stderr.lower()

    def test_verify_only_exits_zero_when_no_data(
        self,
        runner: CliRunner,
        real_plan_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """``--verify-only`` on an empty repo (no data) is a clean no-op."""
        monkeypatch.chdir(tmp_path)
        result = runner.invoke(
            app, ["download-data", "--plan", str(real_plan_path), "--verify-only"]
        )
        assert result.exit_code == 0, result.stderr
