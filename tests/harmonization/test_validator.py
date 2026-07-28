"""Tests for ``uzys_synth_consumer.harmonization.validator``."""

from __future__ import annotations

from typing import Any

from uzys_synth_consumer.harmonization.schema import HarmonizationConfig
from uzys_synth_consumer.harmonization.validator import (
    find_gaps,
    needs_confirmation_mappings,
)


class TestFindGaps:
    def test_full_coverage_yields_no_gaps(self, minimal_config_dict: dict[str, Any]) -> None:
        config = HarmonizationConfig.model_validate(minimal_config_dict)
        gaps = find_gaps(config)
        assert gaps == []

    def test_missing_required_reported_as_blocking(self, gap_config_dict: dict[str, Any]) -> None:
        config = HarmonizationConfig.model_validate(gap_config_dict)
        gaps = find_gaps(config)
        blocking = [g for g in gaps if g.is_blocking]
        assert len(blocking) == 1
        assert blocking[0].source_id == "src_b"
        assert blocking[0].missing_required == ["gender"]

    def test_missing_optional_not_blocking(self) -> None:
        config = HarmonizationConfig.model_validate(
            {
                "canonical_variables": [
                    {"name": "req", "type": "numeric", "range": [0, 1], "required": True},
                    {"name": "opt", "type": "numeric", "range": [0, 1], "required": False},
                ],
                "source_mappings": {"src": {"req": {"source_var": "R"}}},
            }
        )
        gaps = find_gaps(config)
        assert len(gaps) == 1
        assert gaps[0].missing_optional == ["opt"]
        assert gaps[0].missing_required == []
        assert not gaps[0].is_blocking

    def test_sources_without_mappings_silent(self) -> None:
        """Sources absent from source_mappings are NOT reported as gaps."""
        config = HarmonizationConfig.model_validate(
            {
                "canonical_variables": [
                    {"name": "age", "type": "numeric", "range": [0, 1]},
                ],
                "source_mappings": {},
            }
        )
        assert find_gaps(config) == []


class TestNeedsConfirmation:
    def test_todo_prefix_surfaced(self) -> None:
        config = HarmonizationConfig.model_validate(
            {
                "canonical_variables": [
                    {"name": "age", "type": "numeric", "range": [0, 1]},
                ],
                "source_mappings": {
                    "src": {
                        "age": {"source_var": "AGE", "notes": "TODO verify"},
                    },
                },
            }
        )
        result = needs_confirmation_mappings(config)
        assert result == {"src": ["age"]}

    def test_non_todo_notes_ignored(self) -> None:
        config = HarmonizationConfig.model_validate(
            {
                "canonical_variables": [
                    {"name": "age", "type": "numeric", "range": [0, 1]},
                ],
                "source_mappings": {
                    "src": {
                        "age": {"source_var": "AGE", "notes": "만세 기준 expected"},
                    },
                },
            }
        )
        assert needs_confirmation_mappings(config) == {}

    def test_todo_case_insensitive(self) -> None:
        config = HarmonizationConfig.model_validate(
            {
                "canonical_variables": [
                    {"name": "age", "type": "numeric", "range": [0, 1]},
                ],
                "source_mappings": {
                    "src": {
                        "age": {"source_var": "AGE", "notes": "todo later"},
                    },
                },
            }
        )
        result = needs_confirmation_mappings(config)
        assert result == {"src": ["age"]}
