"""Regression test: the real NIA harmonization YAML passes strict coverage.

This test exists to catch drift between the canonical-variable schema and the
NIA codebook mapping. If anyone edits ``config/variable_harmonization.yaml``
in a way that drops a required canonical variable for NIA, this test fails
loud — which is the project's "fail loud" rule applied to data provenance.
"""

from __future__ import annotations

from pathlib import Path

from uzys_synth_consumer.harmonization import find_gaps, load_harmonization


def test_nia_digital_divide_passes_strict_coverage(
    real_config_path: Path,
) -> None:
    """All 8 required canonical variables must be mapped for NIA."""
    config = load_harmonization(real_config_path)
    nia_mapping = config.source_mappings.get("nia_digital_divide")
    assert nia_mapping is not None, "nia_digital_divide block missing from config"

    required = {v.name for v in config.canonical_variables if v.required}
    mapped = set(nia_mapping.keys())
    missing = required - mapped
    assert not missing, f"NIA missing required canonical variables: {sorted(missing)}"


def test_nia_mapping_has_no_todo_markers(real_config_path: Path) -> None:
    """No NIA mapping should ship with a `TODO verify` notes marker.

    TODO markers indicate placeholder mappings that must be confirmed against
    the real codebook. The NIA codebook was decoded in the current commit; if
    TODOs reappear, it means someone reverted to placeholder mode.
    """
    config = load_harmonization(real_config_path)
    nia_mapping = config.source_mappings["nia_digital_divide"]
    todos = [
        name for name, m in nia_mapping.items()
        if m.notes and m.notes.strip().upper().startswith("TODO")
    ]
    assert not todos, f"NIA mappings still marked TODO: {todos}"


def test_nia_find_gaps_reports_no_blocking_gap_for_nia(
    real_config_path: Path,
) -> None:
    """The validator's gap report must not flag NIA as blocking."""
    config = load_harmonization(real_config_path)
    gaps = find_gaps(config)
    nia_gap = next((g for g in gaps if g.source_id == "nia_digital_divide"), None)
    # If NIA appears in gaps at all, it must not be blocking.
    if nia_gap is not None:
        assert not nia_gap.is_blocking, (
            f"NIA reported as blocking: missing_required={nia_gap.missing_required}"
        )
