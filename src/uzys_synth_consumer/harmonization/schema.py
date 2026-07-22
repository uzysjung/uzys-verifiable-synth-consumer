"""Pydantic schemas for variable harmonization.

The harmonization layer is the contract between raw source data (each source
speaks its own variable-name dialect) and downstream code (which needs one
canonical vocabulary). Pydantic enforces that contract: categorical variables
must declare their categories, numeric variables must declare their range,
and required canonical variables cannot silently disappear from a mapping.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

__all__ = [
    "CanonicalVariable",
    "HarmonizationConfig",
    "MappingGap",
    "SourceMapping",
    "VariableType",
]


class VariableType(StrEnum):
    NUMERIC = "numeric"
    CATEGORICAL = "categorical"
    ORDINAL = "ordinal"


class CanonicalVariable(BaseModel):
    """One canonical variable that downstream code expects to find."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1)
    type: VariableType
    range: list[float | None] | None = None
    categories: list[str] | None = None
    required: bool = True

    @model_validator(mode="after")
    def _type_specific_fields_consistent(self) -> CanonicalVariable:
        if self.type in (VariableType.CATEGORICAL, VariableType.ORDINAL):
            if not self.categories:
                raise ValueError(
                    f"canonical variable {self.name!r} is {self.type.value} "
                    f"but declares no categories"
                )
            if self.range is not None:
                raise ValueError(
                    f"canonical variable {self.name!r} is {self.type.value} "
                    f"but declares a range — use categories instead"
                )
        if self.type == VariableType.NUMERIC and self.range is None:
            raise ValueError(
                f"canonical variable {self.name!r} is numeric but declares no range"
            )
        if self.type == VariableType.NUMERIC and self.categories is not None:
            raise ValueError(
                f"canonical variable {self.name!r} is numeric but declares categories"
            )
        return self


class SourceMapping(BaseModel):
    """How to obtain one canonical variable from a specific source.

    ``value_map`` is required when the canonical variable is categorical and
    the source encodes categories numerically (e.g. SEX=1 → male). When the
    source already uses string codes that match the canonical categories,
    ``value_map`` may be omitted.
    """

    model_config = ConfigDict(extra="forbid")

    source_var: str = Field(..., min_length=1)
    value_map: dict[str | int, str] | None = None
    notes: str | None = None


class HarmonizationConfig(BaseModel):
    """Top-level harmonization configuration."""

    model_config = ConfigDict(extra="forbid")

    canonical_variables: list[CanonicalVariable] = Field(..., min_length=1)
    source_mappings: dict[str, dict[str, SourceMapping]] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _no_duplicate_canonical_names(self) -> HarmonizationConfig:
        names = [v.name for v in self.canonical_variables]
        duplicates = {n for n in names if names.count(n) > 1}
        if duplicates:
            raise ValueError(
                f"duplicate canonical variable names: {sorted(duplicates)}"
            )
        return self

    @model_validator(mode="after")
    def _mappings_reference_known_canonical_names(self) -> HarmonizationConfig:
        canonical_names = {v.name for v in self.canonical_variables}
        offenders: list[str] = []
        for source_id, mappings in self.source_mappings.items():
            unknown = set(mappings.keys()) - canonical_names
            if unknown:
                offenders.append(
                    f"{source_id}: {sorted(unknown)}"
                )
        if offenders:
            raise ValueError(
                "source_mappings reference unknown canonical variables: "
                + "; ".join(offenders)
            )
        return self


class MappingGap(BaseModel):
    """A gap discovered by the validator — one source missing N variables.

    Split into ``missing_required`` and ``missing_optional`` so the report
    can color-code: required gaps block the pipeline; optional gaps are
    informational (downstream code must already handle their absence).
    """

    model_config = ConfigDict(extra="forbid")

    source_id: str
    missing_required: list[str] = []
    missing_optional: list[str] = []

    @property
    def is_blocking(self) -> bool:
        return bool(self.missing_required)
