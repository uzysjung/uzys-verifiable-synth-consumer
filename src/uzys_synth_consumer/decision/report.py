"""Decision-layer orchestrator (Phase D module 6).

Runs the end-to-end choice pipeline:

    1. Load service brief + synthetic population
    2. For each target segment: simulate choice tasks + adoption outcomes
    3. Fit binary logit on simulated data
    4. Extract WTP via ratio-of-coefficients + delta-method CIs
    5. Assemble DecisionReport tagged EXPLORATORY (no RP data per A9 § F)

Per docs/METHODOLOGY.md § 1, this module owns all numerics. Module 7 (LLM)
consumes the report's qualitative fields only.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from uzys_synth_consumer.decision.estimator import fit_binary_logit
from uzys_synth_consumer.decision.schema import (
    DecisionLayerPrediction,
    DecisionReport,
    EvidenceProvenance,
    SegmentFilter,
    ServiceBrief,
)
from uzys_synth_consumer.decision.simulator import (
    ChoiceSimulatorConfig,
    simulate_adoption,
    simulate_choice_tasks,
)

if TYPE_CHECKING:
    import polars as pl

__all__ = ["run_evaluation"]


def run_evaluation(
    population: pl.DataFrame,
    brief: ServiceBrief,
    *,
    simulator_config: ChoiceSimulatorConfig | None = None,
) -> DecisionReport:
    """Top-level entry: simulate choices, fit logit, return prediction report.

    Always tags ``overall_provenance = EXPLORATORY`` because the NIA-only
    MVP lacks RP ground truth (A9 § F criterion 1). When real choice data
    is acquired, this orchestrator switches to ``VALIDATED`` and the
    simulator is bypassed.
    """
    if simulator_config is None:
        simulator_config = ChoiceSimulatorConfig()

    segments = brief.target_segments or [SegmentFilter()]
    predictions: list[DecisionLayerPrediction] = []

    for seg_idx, segment in enumerate(segments):
        segment_label = f"segment_{seg_idx}" if len(segments) > 1 else "all_consumers"
        prediction = _evaluate_segment(
            population=population,
            brief=brief,
            segment=segment,
            segment_label=segment_label,
            simulator_config=simulator_config,
        )
        predictions.append(prediction)

    return DecisionReport(
        service_name=brief.service_name,
        base_price_krw=brief.base_price.effective_monthly_krw,
        overall_provenance=EvidenceProvenance.EXPLORATORY,
        predictions=predictions,
        simulator_seed=simulator_config.seed,
    )


def _evaluate_segment(
    population: pl.DataFrame,
    brief: ServiceBrief,
    segment: SegmentFilter,
    segment_label: str,
    simulator_config: ChoiceSimulatorConfig,
) -> DecisionLayerPrediction:
    seg_population = _filter_population(population, segment)
    tasks = simulate_choice_tasks(
        seg_population,
        price=brief.base_price,
        feature_count=brief.feature_count,
        price_ladder_krw=(5_000, 15_000),
        feature_ladder=(1, 7),
        seed=simulator_config.seed,
    )

    if len(tasks) < 30:
        return _insufficient_evidence_prediction(
            segment_label=segment_label,
            n=len(tasks),
            model_name="binary_logit_mvp",
        )

    outcomes = simulate_adoption(seg_population, tasks, simulator_config)

    try:
        result = fit_binary_logit(seg_population, tasks, outcomes)
    except ValueError:
        return _insufficient_evidence_prediction(
            segment_label=segment_label,
            n=len(tasks),
            model_name="binary_logit_mvp",
        )

    signup_rate = sum(1 for o in outcomes if o.signup) / len(outcomes)
    paid_consumers = sum(1 for o in outcomes if o.paid)
    signup_consumers = sum(1 for o in outcomes if o.signup)
    paid_given_signup = (
        paid_consumers / signup_consumers if signup_consumers > 0 else 0.0
    )

    wtp_point, wtp_lo, wtp_hi = result.wtp_for("feature_count")
    wtp_point_out: float | None = wtp_point
    wtp_lo_out: float | None = wtp_lo
    wtp_hi_out: float | None = wtp_hi
    if wtp_point == float("inf"):
        wtp_point_out = None
        wtp_lo_out = None
        wtp_hi_out = None

    return DecisionLayerPrediction(
        segment_label=segment_label,
        n_consumers=len(tasks),
        p_signup=signup_rate,
        p_paid_given_signup=paid_given_signup,
        p_paid=signup_rate * paid_given_signup,
        wtp_point_krw=wtp_point_out,
        wtp_ci_lower_krw=wtp_lo_out,
        wtp_ci_upper_krw=wtp_hi_out,
        brier_score=result.brier,
        log_loss=result.log_loss,
        model_name="binary_logit_mvp",
        model_version="statsmodels-0.14",
        model_provenance=EvidenceProvenance.EXPLORATORY,
    )


def _filter_population(
    population: pl.DataFrame, segment: SegmentFilter
) -> pl.DataFrame:
    import polars as pl

    mask = pl.lit(True)
    if segment.age_min is not None:
        mask = mask & (pl.col("age") >= segment.age_min)
    if segment.age_max is not None:
        mask = mask & (pl.col("age") <= segment.age_max)
    if segment.regions is not None:
        mask = mask & pl.col("region").is_in(segment.regions)
    if segment.employment is not None:
        mask = mask & pl.col("employment").is_in(segment.employment)
    if segment.education is not None:
        mask = mask & pl.col("education").is_in(segment.education)
    return population.filter(mask)


def _insufficient_evidence_prediction(
    *, segment_label: str, n: int, model_name: str
) -> DecisionLayerPrediction:
    return DecisionLayerPrediction(
        segment_label=segment_label,
        n_consumers=n,
        p_signup=0.0,
        p_paid_given_signup=0.0,
        p_paid=0.0,
        wtp_point_krw=None,
        wtp_ci_lower_krw=None,
        wtp_ci_upper_krw=None,
        brier_score=None,
        log_loss=None,
        model_name=model_name,
        model_version="statsmodels-0.14",
        model_provenance=EvidenceProvenance.INSUFFICIENT_EVIDENCE,
    )
