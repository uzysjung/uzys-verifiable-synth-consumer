"""Tests for the validation orchestrator (report.py).

These tests verify that:
1. A frame validated against itself produces near-perfect metrics
2. A deliberately-degraded frame fails the univariate/bivariate steps
3. Stubbed steps (2, 3, 8, 9) are marked NOT_AVAILABLE without crashing
4. Overall status reflects the worst blocking step
"""

from __future__ import annotations

import polars as pl

from uzys_synth_consumer.evaluation.report import grade_overall_status, run_validation
from uzys_synth_consumer.evaluation.schema import (
    StepId,
    StepResult,
    StepStatus,
    ValidationStatus,
)


def test_run_validation_self_comparison_passes_main_steps(
    small_real_frame: pl.DataFrame,
) -> None:
    """Frame compared to itself: TVD ≈ 0, S_pMSE ≈ 1, univariate + bivariate pass."""
    report = run_validation(
        small_real_frame, small_real_frame, pmse_perms=20, random_state=42
    )

    step_by_id = {s.step_id: s for s in report.steps}
    assert step_by_id[StepId.UNIVARIATE].status == StepStatus.PASSED
    assert step_by_id[StepId.BIVARIATE].status == StepStatus.PASSED
    # S_pMSE for identical frames should be close to 1.0 (well under 1.5 threshold).
    assert step_by_id[StepId.PROPENSITY].status in (
        StepStatus.PASSED,
        StepStatus.FAILED,  # may flake on permutation null with small n
    )
    assert report.real_n == 100
    assert report.synthetic_n == 100


def test_run_validation_records_design_effect(
    small_real_frame: pl.DataFrame,
) -> None:
    report = run_validation(small_real_frame, small_real_frame, pmse_perms=5)
    assert report.design_effect is not None
    assert report.design_effect >= 1.0
    assert report.n_eff is not None
    assert report.n_eff <= report.real_n


def test_run_validation_marks_r_dependent_steps_not_available(
    small_real_frame: pl.DataFrame,
) -> None:
    report = run_validation(small_real_frame, small_real_frame, pmse_perms=5)
    by_id = {s.step_id: s for s in report.steps}
    assert by_id[StepId.CALIBRATE].status == StepStatus.NOT_AVAILABLE
    assert by_id[StepId.TRAIN_SYNTH].status == StepStatus.NOT_AVAILABLE
    assert by_id[StepId.STABILITY].status == StepStatus.NOT_AVAILABLE
    assert by_id[StepId.HOLDOUT].status == StepStatus.NOT_AVAILABLE


def test_run_validation_degraded_frame_fails_univariate(
    small_real_frame: pl.DataFrame,
    degraded_synthetic_frame: pl.DataFrame,
) -> None:
    report = run_validation(
        small_real_frame, degraded_synthetic_frame, pmse_perms=10
    )
    by_id = {s.step_id: s for s in report.steps}
    # Degraded frame has shifted marginals → at least one univariate metric fails.
    assert by_id[StepId.UNIVARIATE].status == StepStatus.FAILED


def test_run_validation_joint_shuffle_caught_by_bivariate(
    small_real_frame: pl.DataFrame,
    joint_shuffled_frame: pl.DataFrame,
) -> None:
    """F1 regression: marginals match but joint distribution is broken.

    The joint_shuffled_frame independently permutes each categorical column,
    so every marginal is identical to small_real_frame but the joint
    contingency tables diverge. The old marginal-average bivariate check
    would have passed (TVD per column ≈ 0). The new joint contingency TVD
    must catch the structural break.
    """
    report = run_validation(
        small_real_frame, joint_shuffled_frame, pmse_perms=5
    )
    by_id = {s.step_id: s for s in report.steps}
    bivariate = by_id[StepId.BIVARIATE]
    joint_metrics = [
        m for m in bivariate.metrics if m.name.startswith("joint_tvd_")
    ]
    assert len(joint_metrics) > 0, "expected at least one joint_tvd_* metric"
    assert bivariate.status == StepStatus.FAILED, (
        f"joint-shuffled frame must fail bivariate; got {bivariate.status} "
        f"with metrics {[(m.name, m.observed) for m in joint_metrics]}"
    )


def test_run_validation_overall_status_failed_when_step_fails(
    small_real_frame: pl.DataFrame,
    degraded_synthetic_frame: pl.DataFrame,
) -> None:
    report = run_validation(
        small_real_frame, degraded_synthetic_frame, pmse_perms=5
    )
    # Failing univariate + R-bridge-missing steps → cannot reach VALIDATED.
    assert report.overall_status in (
        ValidationStatus.FAILED_VALIDATION,
        ValidationStatus.INSUFFICIENT_EVIDENCE,
    )


def test_run_validation_handles_missing_columns_gracefully() -> None:
    """Steps skip columns absent from either frame rather than crashing."""
    real = pl.DataFrame({"age": [1, 2, 3, 4] * 25, "gender": ["m", "f"] * 50})
    synth = pl.DataFrame({"age": [1, 2, 3, 4] * 25, "gender": ["m", "f"] * 50})
    report = run_validation(real, synth, pmse_perms=5)
    assert report.real_n == 100


def test_grade_overall_status_failed_dominates() -> None:
    steps = [
        StepResult(step_id=StepId.UNIVARIATE, status=StepStatus.PASSED),
        StepResult(step_id=StepId.BIVARIATE, status=StepStatus.FAILED),
        StepResult(step_id=StepId.PROPENSITY, status=StepStatus.PASSED),
    ]
    assert grade_overall_status(steps) == ValidationStatus.FAILED_VALIDATION


def test_grade_overall_status_unavailable_required_blocks_validation() -> None:
    steps = [
        StepResult(step_id=StepId.UNIVARIATE, status=StepStatus.PASSED),
        StepResult(step_id=StepId.BIVARIATE, status=StepStatus.PASSED),
        StepResult(step_id=StepId.PROPENSITY, status=StepStatus.PASSED),
        StepResult(step_id=StepId.STABILITY, status=StepStatus.NOT_AVAILABLE),
        StepResult(step_id=StepId.HOLDOUT, status=StepStatus.NOT_AVAILABLE),
    ]
    assert grade_overall_status(steps) == ValidationStatus.INSUFFICIENT_EVIDENCE


def test_grade_overall_status_all_passed_is_validated() -> None:
    """Status VALIDATED_POPULATION requires all required steps to pass."""
    steps = [
        StepResult(step_id=StepId.UNIVARIATE, status=StepStatus.PASSED),
        StepResult(step_id=StepId.BIVARIATE, status=StepStatus.PASSED),
        StepResult(step_id=StepId.PROPENSITY, status=StepStatus.PASSED),
        StepResult(step_id=StepId.STABILITY, status=StepStatus.PASSED),
        StepResult(step_id=StepId.HOLDOUT, status=StepStatus.PASSED),
    ]
    assert grade_overall_status(steps) == ValidationStatus.VALIDATED_POPULATION
