"""Tests for the export-survey CLI command."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from typer.testing import CliRunner

from uzys_synth_consumer.cli import app

runner = CliRunner()


def test_export_survey_creates_csv_and_json(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        ["export-survey", "--output-dir", str(tmp_path), "--tasks", "3", "--seed", "42"],
    )
    assert result.exit_code == 0
    csv_path = tmp_path / "cbc_design.csv"
    json_path = tmp_path / "cbc_design.json"
    assert csv_path.exists()
    assert json_path.exists()


def test_export_survey_csv_has_correct_row_count(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        ["export-survey", "--output-dir", str(tmp_path), "--tasks", "5", "--seed", "7"],
    )
    assert result.exit_code == 0
    csv_path = tmp_path / "cbc_design.csv"
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    assert len(rows) == 15  # 5 tasks * 3 profiles


def test_export_survey_json_has_metadata(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        ["export-survey", "--output-dir", str(tmp_path), "--tasks", "2", "--seed", "99"],
    )
    assert result.exit_code == 0
    data = json.loads((tmp_path / "cbc_design.json").read_text(encoding="utf-8"))
    assert "design_id" in data
    assert "d_efficiency" in data
    assert len(data["tasks"]) == 2


def test_export_survey_json_flag_outputs_summary(tmp_path: Path) -> None:
    result = runner.invoke(
        app,
        [
            "export-survey",
            "--output-dir",
            str(tmp_path),
            "--tasks",
            "3",
            "--seed",
            "42",
            "--json",
        ],
    )
    assert result.exit_code == 0
    summary = json.loads(result.stdout)
    assert summary["n_tasks"] == 3
    assert summary["n_profiles_per_task"] == 3
    assert "design_id" in summary
    assert "d_efficiency" in summary


def test_export_survey_reproducible_with_same_seed(tmp_path: Path) -> None:
    """Same seed must produce identical design IDs."""
    dir_a = tmp_path / "a"
    dir_b = tmp_path / "b"
    runner.invoke(
        app,
        ["export-survey", "--output-dir", str(dir_a), "--tasks", "3", "--seed", "42"],
    )
    runner.invoke(
        app,
        ["export-survey", "--output-dir", str(dir_b), "--tasks", "3", "--seed", "42"],
    )
    data_a = json.loads((dir_a / "cbc_design.json").read_text())
    data_b = json.loads((dir_b / "cbc_design.json").read_text())
    assert data_a["design_id"] == data_b["design_id"]
    assert data_a["d_efficiency"] == data_b["d_efficiency"]
