"""Pydantic schemas for synthetic population records.

The canonical variable set is frozen by ``config/variable_harmonization.yaml``
and mirrors the Phase 1 PRD. These enums are the Python-side mirror of that
contract: downstream code gets exhaustive match, JSON serialization, and a
single source of truth for categorical values.

If the canonical YAML ever adds a category, the matching enum here must grow
in lock-step — the ``PopulationMetadata.schema_version`` field exists to
surface drift between an older population file and a newer schema.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

__all__ = [
    "EducationLevel",
    "EmploymentStatus",
    "Gender",
    "PersonId",
    "PopulationMetadata",
    "Region",
    "SynthesisMethod",
    "SyntheticPerson",
    "SyntheticPopulation",
]


class Gender(StrEnum):
    MALE = "male"
    FEMALE = "female"


class Region(StrEnum):
    SEOUL = "seoul"
    BUSAN = "busan"
    DAEGU = "daegu"
    INCHEON = "incheon"
    GWANGJU = "gwangju"
    DAEJEON = "daejeon"
    ULSAN = "ulsan"
    SEJONG = "sejong"
    GYEONGGI = "gyeonggi"
    GANGWON = "gangwon"
    CHUNGBUK = "chungbuk"
    CHUNGNAM = "chungnam"
    JEONBUK = "jeonbuk"
    JEONNAM = "jeonnam"
    GYEONGBUK = "gyeongbuk"
    GYEONGNAM = "gyeongnam"
    JEJU = "jeju"


class EducationLevel(StrEnum):
    ELEMENTARY = "elementary"
    MIDDLE = "middle"
    HIGH = "high"
    UNIVERSITY_PLUS = "university_plus"


class EmploymentStatus(StrEnum):
    EMPLOYED = "employed"
    UNEMPLOYED = "unemployed"
    OUT_OF_LABOR_FORCE = "out_of_labor_force"


class SynthesisMethod(StrEnum):
    """How a population was produced — surfaces provenance in audits."""

    REAL_DATA = "real_data"
    SYNTHPOP_CART = "synthpop_cart"
    SYNTHPOP_SAMPLE = "synthpop_sample"
    SIMPOP = "simpop"
    STUB = "stub"


PersonId = str
"""Synthetic-person identifier. Newtype wrapper kept as ``str`` for JSON."""


SCHEMA_VERSION = "0.1.0"
"""Version of the SyntheticPerson contract. Bump when canonical variables change."""


class SyntheticPerson(BaseModel):
    """One synthetic consumer record.

    Field set is the eight canonical variables from
    ``config/variable_harmonization.yaml`` plus ``person_id``. ``education``
    and ``employment`` are nullable because some sources do not map them.
    """

    model_config = ConfigDict(extra="forbid")

    person_id: PersonId
    age: int = Field(..., ge=0, le=120)
    gender: Gender
    region: Region
    household_size: int = Field(..., ge=1, le=20)
    income_monthly_krw: float = Field(..., ge=0)
    weight: float = Field(..., ge=0)
    education: EducationLevel | None = None
    employment: EmploymentStatus | None = None


class PopulationMetadata(BaseModel):
    """Provenance block for a SyntheticPopulation — survives JSON round-trip."""

    model_config = ConfigDict(extra="forbid")

    source_id: str
    source_year: int
    n_records: int = Field(..., ge=0)
    method: SynthesisMethod
    seed: int | None = None
    schema_version: str = SCHEMA_VERSION
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class SyntheticPopulation(BaseModel):
    """A collection of synthetic consumer records plus provenance.

    The count consistency validator ensures a saved JSON file cannot drift
    out of sync between the metadata record count and the actual list.
    """

    model_config = ConfigDict(extra="forbid")

    metadata: PopulationMetadata
    persons: list[SyntheticPerson]

    @model_validator(mode="after")
    def _count_consistent(self) -> SyntheticPopulation:
        actual = len(self.persons)
        declared = self.metadata.n_records
        if actual != declared:
            raise ValueError(
                f"n_records mismatch: metadata declares {declared} but persons list has {actual}"
            )
        return self
