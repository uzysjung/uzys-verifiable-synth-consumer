"""Tests for ``uzys_synth_consumer.research.display``.

Display tests intentionally avoid rendering assertions (Rich output is
environment-dependent). Instead they assert on the *contract* — the row dict
shape — and verify ``render_catalog_table`` raises nothing.
"""

from __future__ import annotations

from typing import Any

from rich.table import Table

from uzys_synth_consumer.research.display import (
    render_catalog_table,
    summary_for_source,
)
from uzys_synth_consumer.research.schema import SourceMetadata, SourcesCatalog


def _build_catalog() -> SourcesCatalog:
    return SourcesCatalog.model_validate(
        {
            "sources": {
                "src_a": {
                    "description": "Source A",
                    "operator": "Op A",
                    "latest_year": 2024,
                    "sample_size": {"total": 1500},
                },
                "src_b": {
                    "description": "Source B",
                    "operator": "Op B",
                    "sample_size": {"households": 3956, "individuals": 8411},
                },
            },
            "common": {
                "redistributable": False,
                "raw_data_in_git": False,
                "citation_required": True,
                "use_purpose_restriction": "학술",
                "reidentification_risk": "Rocher 2019",
                "pipa_scope": "PIPA",
                "safe_harbor_pattern": {
                    "committed_to_git": ["scripts"],
                    "local_only_gitignored": ["raw"],
                    "verification": "verify.sh",
                },
            },
        }
    )


class TestSummaryForSource:
    """``summary_for_source`` must produce a stable dict for JSON output."""

    def test_returns_required_keys(self) -> None:
        meta = SourceMetadata(description="x", operator="y", latest_year=2020)
        row = summary_for_source("sid", meta)
        assert set(row.keys()) == {"id", "description", "operator", "latest_year", "sample_hint"}

    def test_int_sample_size_formatted_with_thousands(self) -> None:
        meta = SourceMetadata(
            description="x",
            operator="y",
            sample_size=15000,  # type: ignore[call-arg]  # accepted via extra="allow"
        )
        row = summary_for_source("sid", meta)
        assert row["sample_hint"] == "n=15,000"

    def test_dict_sample_size_picks_known_keys(self) -> None:
        meta = SourceMetadata(
            description="x",
            operator="y",
            sample_size={"households": 3956, "individuals": 8411},  # type: ignore[call-arg]
        )
        row = summary_for_source("sid", meta)
        assert row["sample_hint"] == "households=3,956; individuals=8,411"

    def test_no_sample_returns_dash(self) -> None:
        meta = SourceMetadata(description="x", operator="y")
        row = summary_for_source("sid", meta)
        assert row["sample_hint"] == "-"

    def test_bool_sample_does_not_render_as_int(self) -> None:
        """Python bool is subclass of int — guard against ``True`` rendering as ``n=1``."""
        meta = SourceMetadata(
            description="x",
            operator="y",
            sample_size=True,  # type: ignore[call-arg]
        )
        row = summary_for_source("sid", meta)
        assert row["sample_hint"] == "-"


class TestRenderCatalogTable:
    """``render_catalog_table`` must produce a Rich table without raising."""

    def test_returns_table_with_one_row_per_source(self) -> None:
        catalog = _build_catalog()
        table = render_catalog_table(catalog)
        assert isinstance(table, Table)
        assert table.row_count == 2

    def test_table_has_five_columns(self) -> None:
        catalog = _build_catalog()
        table = render_catalog_table(catalog)
        assert len(table.columns) == 5

    def test_real_catalog_renders(self, real_catalog_path: Any) -> None:
        """Regression: the real catalog must render without raising."""
        from uzys_synth_consumer.research.loader import load_catalog

        catalog = load_catalog(real_catalog_path)
        table = render_catalog_table(catalog)
        assert table.row_count == 4
