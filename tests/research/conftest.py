"""Shared fixtures for the research-module test suite.

Tests rely on two catalogs:

* the *real* project catalog at ``config/data_sources.yaml`` (regression
  coverage — catches drift the moment a human edits the YAML), and
* several *synthetic* catalogs built inline (unit coverage for the schema's
  invariants without depending on the real file's contents).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
REAL_CATALOG_PATH = REPO_ROOT / "config" / "data_sources.yaml"

EXPECTED_SOURCE_IDS = {
    "mdis",
    "kisdi_media_panel",
    "kca_consumer_indicators",
    "nia_digital_divide",
}


def _minimal_common() -> dict[str, Any]:
    """A common-governance block that satisfies all required invariants."""
    return {
        "redistributable": False,
        "raw_data_in_git": False,
        "citation_required": True,
        "use_purpose_restriction": "학술 및 정책연구",
        "reidentification_risk": "Rocher 2019",
        "pipa_scope": "PIPA Dec 2024",
        "safe_harbor_pattern": {
            "committed_to_git": ["scripts"],
            "local_only_gitignored": ["raw microdata"],
            "verification": "verify_data.sh",
        },
    }


def _minimal_source() -> dict[str, Any]:
    """A source block with only the two fields required by ``SourceMetadata``."""
    return {
        "description": "테스트용 최소 소스",
        "operator": "테스트 기관",
    }


@pytest.fixture
def real_catalog_path() -> Path:
    """Absolute path to the project's real ``data_sources.yaml``."""
    return REAL_CATALOG_PATH


@pytest.fixture
def real_catalog_yaml(real_catalog_path: Path) -> str:
    """Raw text of the real catalog (lets tests assert on the file itself)."""
    return real_catalog_path.read_text(encoding="utf-8")


@pytest.fixture
def minimal_catalog_dict() -> dict[str, Any]:
    """A catalog dict with one source — the smallest thing the schema accepts."""
    return {
        "sources": {"test_src": _minimal_source()},
        "common": _minimal_common(),
    }


@pytest.fixture
def tampered_redistributable_catalog() -> dict[str, Any]:
    """Catalog that violates the PIPA invariant by allowing redistribution.

    The schema's ``CommonGovernance`` field validator must reject this — this
    fixture exists so the negative test can assert the rejection without
    duplicating the YAML structure.
    """
    common = _minimal_common()
    common["redistributable"] = True
    return {
        "sources": {"test_src": _minimal_source()},
        "common": common,
    }


@pytest.fixture
def missing_required_field_catalog() -> dict[str, Any]:
    """Catalog whose source omits the required ``operator`` field."""
    return {
        "sources": {"test_src": {"description": "no operator"}},
        "common": _minimal_common(),
    }
