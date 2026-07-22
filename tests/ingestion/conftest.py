"""Shared fixtures for the ingestion-module test suite."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
REAL_PLAN_PATH = REPO_ROOT / "config" / "ingestion_plan.yaml"

EXPECTED_PROCEDURE_IDS = {
    "mdis",
    "kisdi_media_panel",
    "kca_consumer_indicators",
    "nia_digital_divide",
}


@pytest.fixture
def real_plan_path() -> Path:
    return REAL_PLAN_PATH


def _minimal_step(order: int) -> dict[str, Any]:
    return {"order": order, "description": f"step {order}"}


def _minimal_procedure_dict() -> dict[str, Any]:
    return {
        "destination_dir": "data/raw/test_source",
        "auth_required": True,
        "script_path": "scripts/ingestion/test.sh",
        "steps": [_minimal_step(1), _minimal_step(2)],
    }


@pytest.fixture
def minimal_procedure_dict() -> dict[str, Any]:
    return _minimal_procedure_dict()


@pytest.fixture
def minimal_plan_dict() -> dict[str, Any]:
    return {"procedures": {"test_source": _minimal_procedure_dict()}}


@pytest.fixture
def unordered_steps_plan() -> dict[str, Any]:
    """Plan whose step orders are non-contiguous (1, 3) — must fail validation."""
    proc = _minimal_procedure_dict()
    proc["steps"] = [_minimal_step(1), _minimal_step(3)]
    return {"procedures": {"test_source": proc}}


@pytest.fixture
def empty_repo_root(tmp_path: Path) -> Path:
    """A bare tmp_path used as a fake repo root for scan_destination tests."""
    return tmp_path
