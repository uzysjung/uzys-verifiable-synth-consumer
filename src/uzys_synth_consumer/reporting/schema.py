"""Pydantic schemas for the reporting module (Phase D module 8/8).

The EvaluationReport is the single artifact that wraps all upstream
outputs into one auditable document. It carries provenance tags per
docs/METHODOLOGY.md § 5 (Evidence-Level Tagging).
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

__all__ = [
    "EvidenceLevel",
    "EvidenceTag",
    "ReportArtifact",
    "ReportProvenance",
    "ServiceEvaluationReport",
]


class EvidenceTag(StrEnum):
    """Per METHODOLOGY.md § 5, every value in the report carries one of these."""

    OBSERVED = "OBSERVED"
    CALIBRATED = "CALIBRATED"
    IMPUTED = "IMPUTED"
    SIMULATED = "SIMULATED"
    LLM_INFERRED = "LLM_INFERRED"


class EvidenceLevel(StrEnum):
    """NORTH_STAR invariant #3: ``VALIDATED_*`` requires real RP data.

    The decision module (``decision/report.py``) always tags
    ``overall_provenance = EXPLORATORY`` because no RP data path exists.
    VALIDATED_* levels are deliberately absent from this enum so the
    reporting layer structurally cannot promote simulator output to
    "validated" — Pydantic rejects unknown StrEnum values at parse time.

    When RP data lands (NORTH_STAR Phase 4), add VALIDATED_* here AND
    gate the promotion behind a real-RP-data check upstream.
    """

    EXPLORATORY_ONLY = "EXPLORATORY_ONLY"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class ReportProvenance(BaseModel):
    """Provenance metadata for the assembled report."""

    model_config = ConfigDict(extra="forbid")

    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    code_version: str = "0.1.0"
    evidence_level: EvidenceLevel
    data_sources: list[str] = Field(default_factory=list)
    n_eff: float | None = None
    design_effect: float | None = None


class ReportArtifact(BaseModel):
    """One upstream artifact embedded in the report (JSON-serialized)."""

    model_config = ConfigDict(extra="forbid")

    artifact_type: str
    source_module: str
    evidence_tag: EvidenceTag
    summary: dict[str, str | float | int | bool | None | list[str]] = Field(default_factory=dict)
    raw_json: str


class ServiceEvaluationReport(BaseModel):
    """Top-level report — the final output of the entire pipeline."""

    model_config = ConfigDict(extra="forbid")

    service_name: str
    provenance: ReportProvenance
    artifacts: list[ReportArtifact] = Field(..., min_length=1)
    schema_version: str = "0.1.0"
