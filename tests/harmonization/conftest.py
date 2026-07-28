"""Shared fixtures for the harmonization test suite."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
REAL_CONFIG_PATH = REPO_ROOT / "config" / "variable_harmonization.yaml"


@pytest.fixture
def real_config_path() -> Path:
    return REAL_CONFIG_PATH


def _canonical_numeric(name: str = "age") -> dict[str, Any]:
    return {"name": name, "type": "numeric", "range": [0, 120], "required": True}


def _canonical_categorical(name: str = "gender") -> dict[str, Any]:
    return {
        "name": name,
        "type": "categorical",
        "categories": ["male", "female"],
        "required": True,
    }


@pytest.fixture
def canonical_numeric() -> dict[str, Any]:
    return _canonical_numeric()


@pytest.fixture
def canonical_categorical() -> dict[str, Any]:
    return _canonical_categorical()


@pytest.fixture
def minimal_config_dict() -> dict[str, Any]:
    """A config with one required canonical variable and one fully-mapped source."""
    return {
        "canonical_variables": [_canonical_numeric()],
        "source_mappings": {
            "src_a": {"age": {"source_var": "AGE"}},
        },
    }


@pytest.fixture
def gap_config_dict() -> dict[str, Any]:
    """A config where src_b is missing the required canonical variable."""
    return {
        "canonical_variables": [_canonical_numeric(), _canonical_categorical()],
        "source_mappings": {
            "src_a": {
                "age": {"source_var": "AGE"},
                "gender": {"source_var": "SEX", "value_map": {"1": "male", "2": "female"}},
            },
            "src_b": {
                "age": {"source_var": "연령"},
            },
        },
    }
