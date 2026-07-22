"""Tests for ``uzys_synth_consumer.harmonization.schema`` and loader."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from uzys_synth_consumer.harmonization.loader import (
    HarmonizationError,
    load_harmonization,
)
from uzys_synth_consumer.harmonization.schema import (
    CanonicalVariable,
    HarmonizationConfig,
)

# ---------------------------------------------------------------------
# Schema invariants
# ---------------------------------------------------------------------


class TestSchemaInvariants:
    def test_numeric_requires_range(self, canonical_categorical: dict[str, Any]) -> None:
        bad = canonical_categorical.copy()
        bad["type"] = "numeric"
        bad.pop("categories", None)
        with pytest.raises(ValidationError) as exc_info:
            CanonicalVariable.model_validate(bad)
        assert "range" in str(exc_info.value).lower()

    def test_categorical_requires_categories(self, canonical_numeric: dict[str, Any]) -> None:
        bad = canonical_numeric.copy()
        bad["type"] = "categorical"
        bad.pop("range", None)
        with pytest.raises(ValidationError) as exc_info:
            CanonicalVariable.model_validate(bad)
        assert "categories" in str(exc_info.value).lower()

    def test_categorical_with_range_rejected(
        self, canonical_categorical: dict[str, Any]
    ) -> None:
        bad = canonical_categorical.copy()
        bad["range"] = [0, 1]
        with pytest.raises(ValidationError):
            CanonicalVariable.model_validate(bad)

    def test_numeric_with_categories_rejected(
        self, canonical_numeric: dict[str, Any]
    ) -> None:
        bad = canonical_numeric.copy()
        bad["categories"] = ["a", "b"]
        with pytest.raises(ValidationError):
            CanonicalVariable.model_validate(bad)

    def test_duplicate_canonical_names_rejected(
        self, minimal_config_dict: dict[str, Any]
    ) -> None:
        minimal_config_dict["canonical_variables"] = [
            {"name": "age", "type": "numeric", "range": [0, 120]},
            {"name": "age", "type": "numeric", "range": [0, 120]},
        ]
        with pytest.raises(ValidationError) as exc_info:
            HarmonizationConfig.model_validate(minimal_config_dict)
        assert "duplicate" in str(exc_info.value).lower()

    def test_mapping_to_unknown_canonical_rejected(
        self, minimal_config_dict: dict[str, Any]
    ) -> None:
        minimal_config_dict["source_mappings"]["src_a"]["unknown_var"] = {
            "source_var": "X"
        }
        with pytest.raises(ValidationError) as exc_info:
            HarmonizationConfig.model_validate(minimal_config_dict)
        assert "unknown" in str(exc_info.value).lower()


# ---------------------------------------------------------------------
# Loader contract
# ---------------------------------------------------------------------


class TestLoaderContract:
    def test_missing_file_raises_harmonization_error(self, tmp_path: Path) -> None:
        with pytest.raises(HarmonizationError) as exc_info:
            load_harmonization(tmp_path / "nope.yaml")
        assert "not found" in str(exc_info.value).lower()

    def test_non_mapping_root_raises(self, tmp_path: Path) -> None:
        bad = tmp_path / "bad.yaml"
        bad.write_text("- a\n- b\n", encoding="utf-8")
        with pytest.raises(HarmonizationError) as exc_info:
            load_harmonization(bad)
        assert "mapping" in str(exc_info.value).lower()

    def test_validation_error_wrapped(
        self, canonical_numeric: dict[str, Any], tmp_path: Path
    ) -> None:
        bad_data = {
            "canonical_variables": [{**canonical_numeric, "range": None}],
            "source_mappings": {},
        }
        bad = tmp_path / "bad.yaml"
        bad.write_text(yaml.safe_dump(bad_data), encoding="utf-8")
        with pytest.raises(HarmonizationError) as exc_info:
            load_harmonization(bad)
        assert "validation failed" in str(exc_info.value).lower()


# ---------------------------------------------------------------------
# Real config regression
# ---------------------------------------------------------------------


class TestRealConfigRegression:
    def test_real_config_loads(self, real_config_path: Path) -> None:
        config = load_harmonization(real_config_path)
        assert isinstance(config, HarmonizationConfig)

    def test_real_config_has_eight_canonical_variables(self, real_config_path: Path) -> None:
        config = load_harmonization(real_config_path)
        names = {v.name for v in config.canonical_variables}
        assert names >= {
            "age",
            "gender",
            "region",
            "household_size",
            "income_monthly_krw",
            "weight",
        }

    def test_real_config_has_seventeen_region_categories(
        self, real_config_path: Path
    ) -> None:
        """Korean administrative law specifies 17 시도 (16 + 세종)."""
        config = load_harmonization(real_config_path)
        region = next(v for v in config.canonical_variables if v.name == "region")
        assert region.categories is not None
        assert len(region.categories) == 17

    def test_real_config_required_variables_all_mapped_for_known_sources(
        self, real_config_path: Path
    ) -> None:
        """Every source present in source_mappings must map all required vars.

        The real config was authored with full coverage; this test catches a
        future edit that drops a required canonical variable silently.
        """
        from uzys_synth_consumer.harmonization.validator import find_gaps

        config = load_harmonization(real_config_path)
        gaps = find_gaps(config)
        blocking = [g.source_id for g in gaps if g.is_blocking]
        assert not blocking, f"required variables missing: {blocking}"
