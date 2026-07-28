"""Tests for the synthetic-person Pydantic schema.

These tests verify the schema enforces the canonical-variable contract: every
categorical value matches its enum, every numeric field respects its range,
and the population count cannot drift from its declared metadata.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from uzys_synth_consumer.population.schema import (
    EducationLevel,
    EmploymentStatus,
    Gender,
    PopulationMetadata,
    Region,
    SynthesisMethod,
    SyntheticPerson,
    SyntheticPopulation,
)


def _valid_person(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "person_id": "p-001",
        "age": 35,
        "gender": Gender.MALE,
        "region": Region.SEOUL,
        "household_size": 3,
        "income_monthly_krw": 5_500_000.0,
        "weight": 1.25,
        "education": EducationLevel.UNIVERSITY_PLUS,
        "employment": EmploymentStatus.EMPLOYED,
    }
    base.update(overrides)
    return base


def test_valid_person_accepts_all_canonical_fields() -> None:
    person = SyntheticPerson(**_valid_person())
    assert person.age == 35
    assert person.gender is Gender.MALE
    assert person.education is EducationLevel.UNIVERSITY_PLUS


def test_person_rejects_unknown_field() -> None:
    with pytest.raises(ValidationError, match="extra"):
        SyntheticPerson(**_valid_person(secret_field="disallowed"))


@pytest.mark.parametrize("invalid_age", [-1, 121, 200])
def test_person_rejects_age_out_of_range(invalid_age: int) -> None:
    with pytest.raises(ValidationError):
        SyntheticPerson(**_valid_person(age=invalid_age))


def test_person_rejects_invalid_gender_string() -> None:
    with pytest.raises(ValidationError):
        SyntheticPerson(**_valid_person(gender="not_a_gender"))


def test_person_allows_nullable_education_and_employment() -> None:
    person = SyntheticPerson(**_valid_person(education=None, employment=None))
    assert person.education is None
    assert person.employment is None


def test_population_rejects_count_mismatch() -> None:
    metadata = PopulationMetadata(
        source_id="nia_digital_divide",
        source_year=2025,
        n_records=2,
        method=SynthesisMethod.REAL_DATA,
        generated_at=datetime.now(UTC),
    )
    persons = [SyntheticPerson(**_valid_person())]
    with pytest.raises(ValidationError, match="n_records mismatch"):
        SyntheticPopulation(metadata=metadata, persons=persons)


def test_population_accepts_matching_count() -> None:
    metadata = PopulationMetadata(
        source_id="nia_digital_divide",
        source_year=2025,
        n_records=1,
        method=SynthesisMethod.REAL_DATA,
    )
    population = SyntheticPopulation(
        metadata=metadata, persons=[SyntheticPerson(**_valid_person())]
    )
    assert len(population.persons) == 1


def test_region_enum_is_exhaustive_for_korea() -> None:
    """The 8 special-city + 9 province layout = 17 first-tier administrative units."""
    assert len(Region) == 17


def test_employment_status_has_three_categories() -> None:
    """Canonical employment split per docs/METHODOLOGY.md."""
    assert {EmploymentStatus.EMPLOYED, EmploymentStatus.UNEMPLOYED,
            EmploymentStatus.OUT_OF_LABOR_FORCE} == set(EmploymentStatus)


def test_schema_version_is_documented() -> None:
    """Version bump required when canonical variables change (drift detection)."""
    metadata = PopulationMetadata(
        source_id="test", source_year=2025, n_records=0, method=SynthesisMethod.STUB
    )
    assert metadata.schema_version == "0.1.0"
