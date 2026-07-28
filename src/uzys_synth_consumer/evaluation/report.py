"""Validation orchestrator — runs the 10-step recipe and produces a report.

Steps implemented (Python-only, no R needed):
- Step 0 (preflight): Kish deff + n_eff
- Step 1 (split): four_set_split
- Step 4 (univariate): TVD per categorical var, KS + Wasserstein per continuous
- Step 5 (bivariate): TVD + Cramér V on contingency tables
- Step 6 (propensity): S_pMSE via CART + permutation null
- Step 7 (multivariate): energy distance per continuous var

Steps stubbed (require R/synthpop or multiple synthetic frames):
- Step 2 (calibration): R survey package
- Step 3 (train synth): R synthpop
- Step 8 (stability): 5x2x3 grid needs >=5 synthetic frames
- Step 9 (final holdout): requires Steps 4-7 to pass first
- Step 10 (TSTR): optional

The orchestrator never crashes on a stubbed step — it records the step as
``NOT_AVAILABLE`` and continues, so partial validation is still useful for
development and for surfacing metric drift early.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from uzys_synth_consumer.evaluation.metrics import (
    cramer_v_pair,
    energy_distance,
    joint_tvd_categorical,
    kish_deff,
    ks_p_value,
    ks_statistic,
    n_eff,
    propensity_pmse,
    tvd_categorical,
    wasserstein_normalized_by_iqr,
)
from uzys_synth_consumer.evaluation.schema import (
    MetricOutcome,
    MetricResult,
    StepId,
    StepResult,
    StepStatus,
    ValidationReport,
    ValidationStatus,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    import polars as pl

__all__ = [
    "StepNotAvailableError",
    "grade_overall_status",
    "run_validation",
]


CONTINUOUS_VARS = ("age", "income_monthly_krw", "weight")
CATEGORICAL_VARS = ("gender", "region", "household_size", "education", "employment")


class StepNotAvailableError(RuntimeError):
    """Raised when a validation step requires infrastructure not present."""


def run_validation(
    real_frame: pl.DataFrame,
    synthetic_frame: pl.DataFrame,
    *,
    random_state: int = 42,
    categorical_vars: Sequence[str] = CATEGORICAL_VARS,
    continuous_vars: Sequence[str] = CONTINUOUS_VARS,
    pmse_perms: int = 100,
) -> ValidationReport:
    """Run Steps 0, 4, 5, 6, 7 against a single synthetic frame.

    Step 1 (split) is omitted from this entry point because the caller is
    expected to pass the held-out V (validation) frame as ``real_frame``
    rather than the full S; calling four_set_split here would leak H into
    the metrics.
    """
    real_n = real_frame.height
    synth_n = synthetic_frame.height
    weights = real_frame["weight"] if "weight" in real_frame.columns else None
    deff = kish_deff(weights.to_list()) if weights is not None else None
    neff = n_eff(weights.to_list()) if weights is not None else None

    steps: list[StepResult] = [
        _run_preflight(real_n, synth_n, deff, neff),
        _stub_step(StepId.SPLIT, "Call four_set_split() upstream; this entry uses V directly."),
        _stub_step(StepId.CALIBRATE, "R survey package required (Phase D module 4 R bridge)."),
        _stub_step(StepId.TRAIN_SYNTH, "R synthpop/simPop required (Phase D module 4 R bridge)."),
        _run_univariate(real_frame, synthetic_frame, categorical_vars, continuous_vars),
        _run_bivariate(real_frame, synthetic_frame, categorical_vars),
        _run_propensity(real_frame, synthetic_frame, random_state, pmse_perms),
        _run_multivariate(real_frame, synthetic_frame, continuous_vars),
        _stub_step(StepId.STABILITY, "5x2x3 grid requires >=5 synthetic frames (R bridge)."),
        _stub_step(StepId.HOLDOUT, "Run only after Steps 4-7 pass on V; one-shot per project."),
        _stub_step(StepId.TSTR, "Optional; enable when downstream ML use is planned."),
    ]

    overall = grade_overall_status(steps)
    return ValidationReport(
        overall_status=overall,
        steps=steps,
        real_n=real_n,
        synthetic_n=synth_n,
        design_effect=deff,
        n_eff=neff,
    )


def grade_overall_status(steps: list[StepResult]) -> ValidationStatus:
    """Map per-step outcomes to the project's overall validation status.

    Returns ``VALIDATED_POPULATION`` only when every required step passes.
    Stubbed steps contribute ``INSUFFICIENT_EVIDENCE`` rather than failure.
    """
    any_failed = any(s.status == StepStatus.FAILED for s in steps)
    if any_failed:
        return ValidationStatus.FAILED_VALIDATION

    any_required_unavailable = any(
        s.status == StepStatus.NOT_AVAILABLE and s.step_id
        in _REQUIRED_STEPS
        for s in steps
    )
    if any_required_unavailable:
        return ValidationStatus.INSUFFICIENT_EVIDENCE

    return ValidationStatus.VALIDATED_POPULATION


_REQUIRED_STEPS = frozenset({
    StepId.UNIVARIATE,
    StepId.BIVARIATE,
    StepId.PROPENSITY,
    StepId.STABILITY,
    StepId.HOLDOUT,
})


def _run_preflight(
    real_n: int, synth_n: int, deff: float | None, neff: float | None
) -> StepResult:
    """Step 0 — pre-flight: Kish deff + n_eff."""
    metrics: list[MetricResult] = [
        MetricResult(
            name="real_n",
            observed=float(real_n),
            outcome=MetricOutcome.REPORT_ONLY,
        ),
        MetricResult(
            name="synthetic_n",
            observed=float(synth_n),
            outcome=MetricOutcome.REPORT_ONLY,
        ),
    ]
    if deff is not None:
        metrics.append(
            MetricResult(
                name="kish_deff",
                observed=deff,
                threshold=2.0,
                outcome=(
                    MetricOutcome.PASS if deff <= 2.0 else MetricOutcome.REPORT_ONLY
                ),
                detail={"rule": "warn loudly when deff > 2"},
            )
        )
    if neff is not None:
        metrics.append(
            MetricResult(
                name="n_eff",
                observed=neff,
                threshold=30.0,
                outcome=(
                    MetricOutcome.PASS if neff >= 30 else MetricOutcome.FAIL
                ),
                detail={"rule": "Celli-Forthofer minimum for inference"},
            )
        )
    return StepResult(
        step_id=StepId.PREFLIGHT,
        status=StepStatus.PASSED if any(m.outcome == MetricOutcome.PASS for m in metrics)
        else StepStatus.REPORT_ONLY,
        metrics=metrics,
    )


def _run_univariate(
    real: pl.DataFrame,
    synth: pl.DataFrame,
    categorical_vars: Sequence[str],
    continuous_vars: Sequence[str],
) -> StepResult:
    """Step 4 — per-variable univariate marginal checks."""
    metrics: list[MetricResult] = []
    failed = False

    for var in categorical_vars:
        if var not in real.columns or var not in synth.columns:
            continue
        observed = tvd_categorical(real[var], synth[var])
        outcome = (
            MetricOutcome.PASS if observed <= 0.02 else MetricOutcome.FAIL
        )
        if outcome == MetricOutcome.FAIL:
            failed = True
        metrics.append(
            MetricResult(
                name=f"tvd_{var}",
                observed=observed,
                threshold=0.02,
                outcome=outcome,
                detail={"var_type": "categorical", "rule": "n_cell > 500"},
            )
        )

    for var in continuous_vars:
        if var not in real.columns or var not in synth.columns:
            continue
        wnorm = wasserstein_normalized_by_iqr(real[var], synth[var])
        ks = ks_statistic(real[var], synth[var])
        ks_p = ks_p_value(real[var], synth[var])
        outcome = (
            MetricOutcome.PASS if (wnorm <= 0.05 or ks_p > 0.05) else MetricOutcome.FAIL
        )
        if outcome == MetricOutcome.FAIL:
            failed = True
        metrics.append(
            MetricResult(
                name=f"wasserstein_iqr_{var}",
                observed=wnorm,
                threshold=0.05,
                outcome=outcome,
                detail={"var_type": "continuous", "ks_stat": ks, "ks_p": ks_p},
            )
        )

    return StepResult(
        step_id=StepId.UNIVARIATE,
        status=StepStatus.FAILED if failed else StepStatus.PASSED,
        metrics=metrics,
    )


def _run_bivariate(
    real: pl.DataFrame,
    synth: pl.DataFrame,
    categorical_vars: Sequence[str],
) -> StepResult:
    """Step 5 — bivariate joint TVD + within-frame Cramér V on category pairs.

    Two metrics per pair (v1, v2):
    - ``joint_tvd_{v1}_{v2}``: TVD between real and synth joint contingency
      tables. Replaces the prior marginal-TVD average, which silently passed
      when marginals matched but the joint distribution was wrong.
    - ``cramer_v_delta_{v1}_{v2}``: |V_real - V_synth| where V is the within-
      frame association strength. Flags association-structure drift that
      joint TVD may miss if cell counts are individually close.
    """
    import itertools

    metrics: list[MetricResult] = []
    failed = False

    available_cats = [c for c in categorical_vars if c in real.columns and c in synth.columns]
    for v1, v2 in itertools.combinations(available_cats, 2):
        joint_observed = joint_tvd_categorical(real[v1], real[v2], synth[v1], synth[v2])
        joint_outcome = (
            MetricOutcome.PASS if joint_observed <= 0.05 else MetricOutcome.FAIL
        )
        if joint_outcome == MetricOutcome.FAIL:
            failed = True
        metrics.append(
            MetricResult(
                name=f"joint_tvd_{v1}_{v2}",
                observed=joint_observed,
                threshold=0.05,
                outcome=joint_outcome,
                detail={"metric": "joint contingency TVD"},
            )
        )

        v_real = cramer_v_pair(real[v1], real[v2])
        v_synth = cramer_v_pair(synth[v1], synth[v2])
        v_delta = abs(v_real - v_synth)
        v_outcome = (
            MetricOutcome.PASS if v_delta <= 0.10 else MetricOutcome.REPORT_ONLY
        )
        metrics.append(
            MetricResult(
                name=f"cramer_v_delta_{v1}_{v2}",
                observed=v_delta,
                threshold=0.10,
                outcome=v_outcome,
                detail={
                    "metric": "within-frame Cramér V delta",
                    "v_real": v_real,
                    "v_synth": v_synth,
                },
            )
        )

    return StepResult(
        step_id=StepId.BIVARIATE,
        status=StepStatus.FAILED if failed else StepStatus.PASSED,
        metrics=metrics,
    )


def _run_propensity(
    real: pl.DataFrame,
    synth: pl.DataFrame,
    random_state: int,
    nperms: int,
) -> StepResult:
    """Step 6 — global propensity S_pMSE via CART + permutation null."""
    pmse_obs, pmse_null_mean, s_pmse = propensity_pmse(
        real, synth, nperms=nperms, random_state=random_state
    )
    outcome = MetricOutcome.PASS if s_pmse <= 1.5 else MetricOutcome.FAIL
    return StepResult(
        step_id=StepId.PROPENSITY,
        status=StepStatus.PASSED if outcome == MetricOutcome.PASS else StepStatus.FAILED,
        metrics=[
            MetricResult(
                name="S_pMSE",
                observed=s_pmse,
                threshold=1.5,
                outcome=outcome,
                detail={
                    "pmse_observed": pmse_obs,
                    "pmse_null_mean": pmse_null_mean,
                    "nperms": nperms,
                    "classifier": "DecisionTreeClassifier(max_depth=5)",
                },
            )
        ],
    )


def _run_multivariate(
    real: pl.DataFrame,
    synth: pl.DataFrame,
    continuous_vars: Sequence[str],
) -> StepResult:
    """Step 7 — energy distance per continuous variable (1-D approximation)."""
    metrics: list[MetricResult] = []
    for var in continuous_vars:
        if var not in real.columns or var not in synth.columns:
            continue
        observed = energy_distance(real[var], synth[var])
        metrics.append(
            MetricResult(
                name=f"energy_distance_{var}",
                observed=observed,
                outcome=MetricOutcome.REPORT_ONLY,
                detail={"var_type": "continuous", "rule": "report only; full MMD deferred"},
            )
        )

    return StepResult(
        step_id=StepId.MULTIVARIATE,
        status=StepStatus.REPORT_ONLY,
        metrics=metrics,
        notes="1-D energy distance only; full multivariate MMD deferred to module 5 follow-up.",
    )


def _stub_step(step_id: StepId, reason: str) -> StepResult:
    return StepResult(
        step_id=step_id,
        status=StepStatus.NOT_AVAILABLE,
        notes=reason,
    )
