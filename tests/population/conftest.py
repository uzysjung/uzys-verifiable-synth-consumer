"""Shared fixtures for the population test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

FIXTURE_XLSX = REPO_ROOT / "tests" / "population" / "fixtures" / "nia_tiny_2025.xlsx"
REAL_CONFIG_PATH = REPO_ROOT / "config" / "variable_harmonization.yaml"
REAL_NIA_2025_PATH = (
    REPO_ROOT / "data" / "raw" / "nia_digital_divide" / "2025"
    / "2025_01_general_public.xlsx"
)


@pytest.fixture
def fixture_xlsx_path() -> Path:
    return FIXTURE_XLSX


@pytest.fixture
def real_config_path() -> Path:
    return REAL_CONFIG_PATH


@pytest.fixture
def real_nia_path() -> Path | None:
    """Real NIA 2025 stratum-1 XLSX if present on this checkout.

    Tests that exercise the loader against the full dataset use this fixture
    and skip when the file is not present (data is gitignored by policy).
    """
    if REAL_NIA_2025_PATH.exists():
        return REAL_NIA_2025_PATH
    return None
