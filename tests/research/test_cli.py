"""Smoke tests for the ``uzys research-sources`` CLI command.

We test the CLI through Typer's ``CliRunner`` to exercise the full argparse +
option-binding path. Detailed behavior (loader, schema) is covered by the
unit tests in this package — these tests only verify wiring.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from uzys_synth_consumer.cli import app


@pytest.fixture
def runner() -> CliRunner:
    # Click 8.2+ removed ``mix_stderr``; stderr is captured separately and
    # accessed via ``result.stderr``.
    return CliRunner()


class TestResearchSourcesCommand:
    """End-to-end CLI smoke for ``research-sources``."""

    def test_default_invocation_exits_zero(
        self, runner: CliRunner, real_catalog_path: Path
    ) -> None:
        """Default invocation prints the Rich table and exits 0."""
        result = runner.invoke(app, ["research-sources", "--catalog", str(real_catalog_path)])
        assert result.exit_code == 0, result.stderr
        assert "Korean Official Microdata Sources" in result.stdout

    def test_json_flag_emits_valid_json(
        self, runner: CliRunner, real_catalog_path: Path
    ) -> None:
        """``--json`` must emit parseable JSON with the expected shape."""
        result = runner.invoke(
            app, ["research-sources", "--catalog", str(real_catalog_path), "--json"]
        )
        assert result.exit_code == 0, result.stderr
        payload: dict[str, Any] = json.loads(result.stdout)
        assert payload["source_count"] == 4
        assert {s["id"] for s in payload["sources"]} == {
            "mdis",
            "kisdi_media_panel",
            "kca_consumer_indicators",
            "nia_digital_divide",
        }
        assert payload["governance"]["redistributable"] is False

    def test_validate_only_exits_zero_silently(
        self, runner: CliRunner, real_catalog_path: Path
    ) -> None:
        """``--validate-only`` produces no output but still enforces the schema."""
        result = runner.invoke(
            app, ["research-sources", "--catalog", str(real_catalog_path), "--validate-only"]
        )
        assert result.exit_code == 0, result.stderr
        assert result.stdout == ""

    def test_nonexistent_catalog_exits_nonzero(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        """A missing catalog file must surface as exit 1, not a Python traceback."""
        result = runner.invoke(
            app, ["research-sources", "--catalog", str(tmp_path / "nope.yaml")]
        )
        assert result.exit_code == 1
        assert "not found" in result.stderr.lower()
