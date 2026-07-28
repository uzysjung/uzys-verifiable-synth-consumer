"""Pydantic schemas for the 10-step validation suite.

The validation report is the single artifact a downstream consumer reads to
decide whether a synthetic population is fit for purpose. The schema is
designed so a JSON-serialized report survives round-trip without losing
threshold provenance — every metric records both its observed value and the
threshold it was tested against.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

__all__ = [
    "MetricOutcome",
    "MetricResult",
    "StepId",
    "StepResult",
    "StepStatus",
    "ValidationReport",
    "ValidationStatus",
]


class StepId(StrEnum):
    """The 10-step recipe from docs/VALIDATION_PROTOCOL.md."""

    PREFLIGHT = "step_0_preflight"
    SPLIT = "step_1_split"
    CALIBRATE = "step_2_calibrate"
    TRAIN_SYNTH = "step_3_train_synth"
    UNIVARIATE = "step_4_univariate"
    BIVARIATE = "step_5_bivariate"
    PROPENSITY = "step_6_propensity"
    MULTIVARIATE = "step_7_multivariate"
    STABILITY = "step_8_stability"
    HOLDOUT = "step_9_holdout"
    TSTR = "step_10_tstr"


class StepStatus(StrEnum):
    """Per-step outcome — independent of the overall ValidationStatus."""

    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    NOT_AVAILABLE = "not_available"
    REPORT_ONLY = "report_only"


class MetricOutcome(StrEnum):
    """Three-valued logic for a single metric vs its threshold."""

    PASS = "pass"
    FAIL = "fail"
    REPORT_ONLY = "report_only"


class ValidationStatus(StrEnum):
    """Overall verdict per validation_thresholds.yaml § statistically_equivalent."""

    VALIDATED_POPULATION = "VALIDATED_POPULATION"
    VALIDATED_DECISION = "VALIDATED_DECISION"
    EXPLORATORY_ONLY = "EXPLORATORY_ONLY"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    FAILED_VALIDATION = "FAILED_VALIDATION"


class MetricResult(BaseModel):
    """One metric value with its threshold and outcome.

    ``observed`` is the metric value computed from data. ``threshold`` is
    what the YAML config says it must beat. ``outcome`` is the pass/fail
    decision — kept separate so the JSON report can be re-graded later if
    thresholds change without recomputing metrics.
    """

    model_config = ConfigDict(extra="forbid")

    name: str
    observed: float | None = None
    threshold: float | None = None
    outcome: MetricOutcome
    detail: dict[str, str | float | int | bool | None] = Field(default_factory=dict)


class StepResult(BaseModel):
    """Container for one step's metrics and overall status."""

    model_config = ConfigDict(extra="forbid")

    step_id: StepId
    status: StepStatus
    metrics: list[MetricResult] = Field(default_factory=list)
    notes: str | None = None

    @property
    def is_blocking(self) -> bool:
        """True if a failed step blocks VALIDATED_POPULATION status."""
        return self.status == StepStatus.FAILED


class ValidationReport(BaseModel):
    """Top-level validation artifact.

    A report is the input to the CLI's display layer and the JSON output
    users persist for audit. The provenance fields (``real_n``,
    ``synthetic_n``, ``design_effect``, ``n_eff``) make a saved report
    interpretable without re-running the validation.
    """

    model_config = ConfigDict(extra="forbid")

    overall_status: ValidationStatus
    steps: list[StepResult]
    real_n: int = Field(..., ge=0)
    synthetic_n: int = Field(..., ge=0)
    design_effect: float | None = None
    n_eff: float | None = None
    schema_version: str = "0.1.0"
