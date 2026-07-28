"""Synthetic population module (Phase D, module 4/8).

Owns the contract between harmonized real-data Polars frames and downstream
validation / choice-model code. In stub mode the loader produces harmonized
records and the synthesizer raises a clear, actionable error so module 5
(validation suite) can be developed against the loader output while the
synthpop/simPop R bridge is pending installation.
"""

from uzys_synth_consumer.population.display import render_population_summary
from uzys_synth_consumer.population.loader import (
    LoadError,
    apply_harmonization,
    load_nia_digital_divide,
)
from uzys_synth_consumer.population.schema import (
    EducationLevel,
    EmploymentStatus,
    Gender,
    PersonId,
    PopulationMetadata,
    Region,
    SyntheticPerson,
    SyntheticPopulation,
)
from uzys_synth_consumer.population.synthesizer import (
    SynthesizerNotAvailableError,
    synthesize_population,
)

__all__ = [
    "EducationLevel",
    "EmploymentStatus",
    "Gender",
    "LoadError",
    "PersonId",
    "PopulationMetadata",
    "Region",
    "SynthesizerNotAvailableError",
    "SyntheticPerson",
    "SyntheticPopulation",
    "apply_harmonization",
    "load_nia_digital_divide",
    "render_population_summary",
    "synthesize_population",
]
