"""Pydantic schemas for the decision layer (Phase D module 6/8).

The decision layer owns all numeric choice outputs: P(signup), P(paid),
WTP point estimates and CIs. The LLM module (7) is forbidden from producing
any of these fields — see docs/METHODOLOGY.md § 1.

Schema provenance: A9 research digest (wave-1-deep-A9-choice-wtp.md § D).
The 8 EXPLORATORY_ONLY criteria (A9 § F) decide ``model_provenance``: any
MVP without real RP data must tag predictions ``exploratory``, not ``validated``.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

__all__ = [
    "AdoptionOutcome",
    "BillingCycle",
    "ChoiceTask",
    "DecisionLayerPrediction",
    "DecisionReport",
    "EvidenceProvenance",
    "PricePoint",
    "SegmentFilter",
    "ServiceBrief",
    "ServiceCategory",
]


class ServiceCategory(StrEnum):
    SVOD = "SVOD"
    AVOD = "AVOD"
    TVOD = "TVOD"
    PRODUCTIVITY_SAAS = "productivity_saas"
    PLATFORM = "platform"
    COMMERCE = "commerce"
    SUBSCRIPTION = "subscription"


class BillingCycle(StrEnum):
    MONTHLY = "monthly"
    ANNUAL = "annual"
    ONE_TIME = "one_time"


class EvidenceProvenance(StrEnum):
    """Per A9 § F, every numeric prediction must carry this tag.

    ``VALIDATED`` requires real revealed-preference ground truth — which the
    NIA-only MVP does not have. The simulator path therefore always emits
    ``EXPLORATORY``.
    """

    VALIDATED = "validated"
    EXPLORATORY = "exploratory"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class PricePoint(BaseModel):
    """One price tier for the service under evaluation."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1)
    monthly_krw: int = Field(..., ge=0)
    billing_cycle: BillingCycle = BillingCycle.MONTHLY
    trial_days: int = Field(0, ge=0)

    @property
    def effective_monthly_krw(self) -> float:
        """Normalize to monthly KRW for cross-tier comparison."""
        if self.billing_cycle is BillingCycle.ANNUAL:
            return self.monthly_krw / 12.0
        return float(self.monthly_krw)


class SegmentFilter(BaseModel):
    """Demographic filter for a target segment within the synthetic population."""

    model_config = ConfigDict(extra="forbid")

    age_min: int | None = None
    age_max: int | None = None
    regions: list[str] | None = None
    employment: list[str] | None = None
    education: list[str] | None = None

    @model_validator(mode="after")
    def _ranges_well_formed(self) -> SegmentFilter:
        if (
            self.age_min is not None
            and self.age_max is not None
            and self.age_min > self.age_max
        ):
            raise ValueError(
                f"age_min ({self.age_min}) cannot exceed age_max ({self.age_max})"
            )
        return self


class ServiceBrief(BaseModel):
    """Top-level service brief — the input to ``uzys evaluate-service``.

    Mirrors ``inputs/service_brief.example.yaml``. Numeric fields (price,
    trial_days) describe the service itself; the LLM is never asked to
    produce adoption probabilities for it.
    """

    model_config = ConfigDict(extra="allow")

    service_name: str = Field(..., min_length=1)
    service_category: ServiceCategory
    target_segments: list[SegmentFilter] = Field(default_factory=list)
    base_price: PricePoint
    feature_count: int = Field(5, ge=0)
    description: str | None = None


class ChoiceTask(BaseModel):
    """One consumer x service x price evaluation."""

    model_config = ConfigDict(extra="forbid")

    task_id: str
    consumer_idx: int = Field(..., ge=0)
    price_krw: float
    feature_count: int = Field(..., ge=0)


class AdoptionOutcome(BaseModel):
    """Simulated adoption outcome for one choice task.

    The simulator module produces these deterministically from a fixed
    utility function so that the estimator can be tested against known
    ground truth. RP data (when acquired) replaces this wholesale.
    """

    model_config = ConfigDict(extra="forbid")

    task_id: str
    signup: bool
    paid: bool

    @property
    def paid_given_signup(self) -> float | None:
        """Undefined when the consumer did not sign up."""
        if not self.signup:
            return None
        return 1.0 if self.paid else 0.0


class DecisionLayerPrediction(BaseModel):
    """Numeric choice-model output for one segment or one consumer.

    The LLM module (7) MUST NOT produce any of these fields — they are
    owned by the statistical decision layer exclusively. ``model_provenance``
    is mandatory so downstream UI can render the EXPLORATORY warning.
    """

    model_config = ConfigDict(extra="forbid")

    segment_label: str
    n_consumers: int = Field(..., ge=0)
    p_signup: float = Field(..., ge=0.0, le=1.0)
    p_paid_given_signup: float = Field(..., ge=0.0, le=1.0)
    p_paid: float = Field(..., ge=0.0, le=1.0)
    wtp_point_krw: float | None = None
    wtp_ci_lower_krw: float | None = None
    wtp_ci_upper_krw: float | None = None
    brier_score: float | None = Field(None, ge=0.0, le=1.0)
    log_loss: float | None = Field(None, ge=0.0)
    model_name: str
    model_version: str
    model_provenance: EvidenceProvenance

    @model_validator(mode="after")
    def _p_paid_consistent(self) -> DecisionLayerPrediction:
        expected = self.p_signup * self.p_paid_given_signup
        if not _approx_equal(self.p_paid, expected):
            raise ValueError(
                f"p_paid ({self.p_paid:.4f}) != p_signup * p_paid_given_signup "
                f"({expected:.4f}). Check upstream computation."
            )
        return self

    @model_validator(mode="after")
    def _wtp_ci_ordering(self) -> DecisionLayerPrediction:
        if (
            self.wtp_ci_lower_krw is not None
            and self.wtp_ci_upper_krw is not None
            and self.wtp_ci_lower_krw > self.wtp_ci_upper_krw
        ):
            raise ValueError(
                f"wtp_ci_lower ({self.wtp_ci_lower_krw}) > wtp_ci_upper "
                f"({self.wtp_ci_upper_krw})"
            )
        return self


class DecisionReport(BaseModel):
    """Top-level artifact from ``uzys evaluate-service``.

    One prediction per segment plus global provenance. The report is the
    single artifact persisted as JSON for downstream consumption by module 7
    (LLM qualitative layer) and module 8 (HTML/PDF reporting).
    """

    model_config = ConfigDict(extra="forbid")

    service_name: str
    base_price_krw: float
    overall_provenance: EvidenceProvenance
    predictions: list[DecisionLayerPrediction] = Field(..., min_length=1)
    simulator_seed: int
    schema_version: str = "0.1.0"


def _approx_equal(a: float, b: float, atol: float = 1e-6) -> bool:
    return abs(a - b) <= atol
