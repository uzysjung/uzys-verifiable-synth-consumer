"""Variable harmonization module (Phase D, module 3/8).

Owns the contract between raw source dialects and the canonical vocabulary
consumed by synthpop/simPop and the choice model. Validation here catches
mapping drift before it reaches downstream statistical code, where missing
variable errors are much harder to attribute.
"""

from uzys_synth_consumer.harmonization.display import render_gap_report
from uzys_synth_consumer.harmonization.loader import (
    HarmonizationError,
    load_harmonization,
)
from uzys_synth_consumer.harmonization.schema import (
    CanonicalVariable,
    HarmonizationConfig,
    MappingGap,
    SourceMapping,
    VariableType,
)
from uzys_synth_consumer.harmonization.validator import (
    find_gaps,
    needs_confirmation_mappings,
)

__all__ = [
    "CanonicalVariable",
    "HarmonizationConfig",
    "HarmonizationError",
    "MappingGap",
    "SourceMapping",
    "VariableType",
    "find_gaps",
    "load_harmonization",
    "needs_confirmation_mappings",
    "render_gap_report",
]
