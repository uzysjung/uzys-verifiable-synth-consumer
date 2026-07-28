"""Coverage validator for the harmonization config.

The single question this module answers: does every source that has a mapping
also map every required canonical variable? Optional gaps are surfaced but
do not block the pipeline.
"""

from __future__ import annotations

from uzys_synth_consumer.harmonization.schema import HarmonizationConfig, MappingGap

__all__ = ["find_gaps", "needs_confirmation_mappings"]


def find_gaps(config: HarmonizationConfig) -> list[MappingGap]:
    """Compute per-source coverage gaps against the canonical variable set.

    Sources absent from ``config.source_mappings`` are not reported — they
    may simply not have been started yet. The CLI handles "source has no
    mapping block at all" separately.
    """
    required_names = {v.name for v in config.canonical_variables if v.required}
    optional_names = {v.name for v in config.canonical_variables if not v.required}

    gaps: list[MappingGap] = []
    for source_id, mappings in config.source_mappings.items():
        mapped = set(mappings.keys())
        missing_required = sorted(required_names - mapped)
        missing_optional = sorted(optional_names - mapped)
        if missing_required or missing_optional:
            gaps.append(
                MappingGap(
                    source_id=source_id,
                    missing_required=missing_required,
                    missing_optional=missing_optional,
                )
            )
    return gaps


def needs_confirmation_mappings(config: HarmonizationConfig) -> dict[str, list[str]]:
    """Surface mappings whose ``notes`` begin with ``TODO``.

    These are placeholders entered before the first real codebook lookup.
    They are not blocking (the mapping is structurally valid) but should be
    verified before publishing derived data.
    """
    result: dict[str, list[str]] = {}
    for source_id, mappings in config.source_mappings.items():
        todos = [
            canonical
            for canonical, mapping in mappings.items()
            if mapping.notes and mapping.notes.strip().upper().startswith("TODO")
        ]
        if todos:
            result[source_id] = sorted(todos)
    return result
