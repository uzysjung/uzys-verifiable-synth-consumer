"""Tests for ``uzys_synth_consumer.research.loader`` and the Pydantic schema.

These tests encode two distinct kinds of intent (Rule 9 — tests verify intent):

* Schema *invariants* (the PIPA governance booleans must be ``False``; the
  required source fields must be present). A future change that flips these
  silently is a real bug, so these tests must fail loudly.
* Loader *contract* (missing file / malformed YAML / wrong root type produce
  ``CatalogError``, not bare exceptions). Downstream code relies on this.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from uzys_synth_consumer.research.loader import CatalogError, load_catalog
from uzys_synth_consumer.research.schema import SourcesCatalog

from .conftest import EXPECTED_SOURCE_IDS

# ---------------------------------------------------------------------
# Schema invariants
# ---------------------------------------------------------------------


class TestSchemaInvariants:
    """The schema must enforce the project's hard contracts."""

    def test_minimal_catalog_validates(self, minimal_catalog_dict: dict[str, Any]) -> None:
        """A catalog with only required fields passes schema validation."""
        catalog = SourcesCatalog.model_validate(minimal_catalog_dict)
        assert "test_src" in catalog.sources
        assert catalog.common.redistributable is False
        assert catalog.common.raw_data_in_git is False

    def test_redistributable_true_rejected(
        self, tampered_redistributable_catalog: dict[str, Any]
    ) -> None:
        """If ``redistributable`` is True, validation must fail (A10 / PIPA).

        This is the single most important governance invariant — it forbids
        raw microdata from ever entering git. Silently flipping the boolean
        would break the entire data pipeline.
        """
        with pytest.raises(ValidationError) as exc_info:
            SourcesCatalog.model_validate(tampered_redistributable_catalog)
        # Sanity-check that the *right* field was rejected (not just any error).
        assert "redistributable" in str(exc_info.value)

    def test_raw_data_in_git_true_rejected(self, minimal_catalog_dict: dict[str, Any]) -> None:
        """If ``raw_data_in_git`` is True, validation must fail for the same reason."""
        minimal_catalog_dict["common"]["raw_data_in_git"] = True
        with pytest.raises(ValidationError):
            SourcesCatalog.model_validate(minimal_catalog_dict)

    def test_missing_required_source_field_rejected(
        self, missing_required_field_catalog: dict[str, Any]
    ) -> None:
        """A source missing ``operator`` must fail validation."""
        with pytest.raises(ValidationError) as exc_info:
            SourcesCatalog.model_validate(missing_required_field_catalog)
        assert "operator" in str(exc_info.value)

    def test_empty_sources_rejected(self, minimal_catalog_dict: dict[str, Any]) -> None:
        """``sources: {}`` violates the ``min_length=1`` constraint."""
        minimal_catalog_dict["sources"] = {}
        with pytest.raises(ValidationError):
            SourcesCatalog.model_validate(minimal_catalog_dict)

    def test_extra_fields_on_source_allowed(self, minimal_catalog_dict: dict[str, Any]) -> None:
        """Heterogeneous source-specific structure must survive validation."""
        minimal_catalog_dict["sources"]["test_src"]["portal_urls"] = {"kr": "https://example.kr"}
        minimal_catalog_dict["sources"]["test_src"]["surveys"] = [{"id": "x"}]
        catalog = SourcesCatalog.model_validate(minimal_catalog_dict)
        extras = catalog.sources["test_src"].model_extra
        assert extras is not None
        assert extras["portal_urls"] == {"kr": "https://example.kr"}


# ---------------------------------------------------------------------
# Loader contract
# ---------------------------------------------------------------------


class TestLoaderContract:
    """``load_catalog`` must raise ``CatalogError`` for every failure mode."""

    def test_missing_file_raises_catalog_error(self, tmp_path: Path) -> None:
        with pytest.raises(CatalogError) as exc_info:
            load_catalog(tmp_path / "nonexistent.yaml")
        assert "not found" in str(exc_info.value).lower()
        assert isinstance(exc_info.value.__cause__, FileNotFoundError)

    def test_malformed_yaml_raises_catalog_error(self, tmp_path: Path) -> None:
        bad = tmp_path / "bad.yaml"
        bad.write_text("sources: [unclosed", encoding="utf-8")
        with pytest.raises(CatalogError) as exc_info:
            load_catalog(bad)
        assert "yaml" in str(exc_info.value).lower()

    def test_non_mapping_root_raises_catalog_error(self, tmp_path: Path) -> None:
        bad = tmp_path / "list.yaml"
        bad.write_text("- item\n- item\n", encoding="utf-8")
        with pytest.raises(CatalogError) as exc_info:
            load_catalog(bad)
        assert "mapping" in str(exc_info.value).lower()

    def test_schema_drift_raises_catalog_error(
        self, tampered_redistributable_catalog: dict[str, Any], tmp_path: Path
    ) -> None:
        """A YAML that fails schema validation surfaces as ``CatalogError``."""
        import yaml

        bad = tmp_path / "drift.yaml"
        bad.write_text(
            yaml.safe_dump(tampered_redistributable_catalog, allow_unicode=True),
            encoding="utf-8",
        )
        with pytest.raises(CatalogError) as exc_info:
            load_catalog(bad)
        assert "validation failed" in str(exc_info.value).lower()
        assert isinstance(exc_info.value.__cause__, ValidationError)


# ---------------------------------------------------------------------
# Real catalog regression (catches human edits to config/data_sources.yaml)
# ---------------------------------------------------------------------


class TestRealCatalogRegression:
    """The real catalog must continue to validate and contain the four sources."""

    def test_real_catalog_loads(self, real_catalog_path: Path) -> None:
        catalog = load_catalog(real_catalog_path)
        assert isinstance(catalog, SourcesCatalog)

    def test_real_catalog_has_four_expected_sources(self, real_catalog_path: Path) -> None:
        catalog = load_catalog(real_catalog_path)
        assert set(catalog.sources.keys()) == EXPECTED_SOURCE_IDS

    def test_real_catalog_governance_invariants_hold(self, real_catalog_path: Path) -> None:
        """The real catalog must enforce PIPA non-redistribution."""
        catalog = load_catalog(real_catalog_path)
        assert catalog.common.redistributable is False
        assert catalog.common.raw_data_in_git is False
        assert catalog.common.citation_required is True

    def test_default_path_resolves_to_project_catalog(
        self, real_catalog_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """``load_catalog()`` with no args reads ``config/data_sources.yaml`` from cwd."""
        monkeypatch.chdir(real_catalog_path.parent.parent)
        catalog = load_catalog(None)
        assert "mdis" in catalog.sources
