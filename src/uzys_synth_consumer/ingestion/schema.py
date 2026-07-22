"""Pydantic schemas for the ingestion plan and runtime status.

The plan is declarative (lives in ``config/ingestion_plan.yaml``); the status
is computed at runtime by inspecting ``data/raw/{source}/`` and any checksum
records. Keeping these separate means the YAML stays a static procedure
document while status reflects the user's local filesystem state.
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

__all__ = [
    "FileIntegrity",
    "IngestionProcedure",
    "IngestionReport",
    "IngestionStatus",
    "IngestionStep",
]


class IngestionStatus(StrEnum):
    """Filesystem-backed status of one source's ingestion.

    The order of declaration is intentional — later states are progressively
    closer to "ready for the next pipeline stage".
    """

    NO_DATA = "no_data"  # data/raw/{source}/ missing or empty
    NEEDS_VERIFICATION = "needs_verification"  # files present, no checksum record
    VERIFIED = "verified"  # at least one file's SHA-256 matches a recorded checksum
    MISMATCH = "mismatch"  # at least one file failed checksum verification


class IngestionStep(BaseModel):
    """A single manual step in the download procedure."""

    model_config = ConfigDict(extra="forbid")

    order: int = Field(..., ge=1)
    description: str = Field(..., min_length=1)
    url: str | None = None
    expected_duration: str | None = None


class IngestionProcedure(BaseModel):
    """Per-source ingestion procedure loaded from ``config/ingestion_plan.yaml``."""

    model_config = ConfigDict(extra="forbid")

    destination_dir: Path
    auth_required: bool = True
    script_path: Path | None = None
    steps: list[IngestionStep] = Field(..., min_length=1)

    @field_validator("steps")
    @classmethod
    def _steps_must_be_ordered_unique(cls, steps: list[IngestionStep]) -> list[IngestionStep]:
        """Step orders must be 1..N with no gaps or duplicates.

        A non-contiguous ordering would be a typo in the YAML, not an
        intentional design — better to fail loud at load time than render
        a confusing checklist for the user.
        """
        orders = [s.order for s in steps]
        expected = list(range(1, len(steps) + 1))
        if orders != expected:
            raise ValueError(
                f"steps.order must be 1..N contiguous; got {orders}"
            )
        return steps


class FileIntegrity(BaseModel):
    """A single file observed in ``data/raw/{source}/`` with its verification state."""

    model_config = ConfigDict(extra="forbid")

    path: Path
    size_bytes: int = Field(..., ge=0)
    sha256: str | None = None  # computed at scan time
    expected_sha256: str | None = None  # from checksum record, if any

    @property
    def verified(self) -> bool:
        """``True`` only when both sides are known and equal."""
        return (
            self.sha256 is not None
            and self.expected_sha256 is not None
            and self.sha256 == self.expected_sha256
        )


class IngestionReport(BaseModel):
    """Status of one source after planner + verifier run.

    A *report* is the union of the static procedure and the dynamic filesystem
    state; downstream code (display, CLI) treats it as the single source of
    truth for "what should I do, and what's already done?".
    """

    model_config = ConfigDict(extra="forbid")

    source_id: str
    procedure: IngestionProcedure
    status: IngestionStatus
    files: list[FileIntegrity] = []

    @model_validator(mode="after")
    def _status_must_be_consistent_with_files(self) -> IngestionReport:
        """Reject off-by-one planner bugs where NO_DATA is set with files attached."""
        if self.status is IngestionStatus.NO_DATA and self.files:
            raise ValueError(
                f"status is NO_DATA but {len(self.files)} files were attached"
            )
        return self
