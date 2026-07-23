"""Evaluation module (Phase D, module 5/8).

Owns the 10-step validation suite that decides whether a synthetic population
is statistically indistinguishable from a fresh holdout draw. See
``docs/VALIDATION_PROTOCOL.md`` for the recipe and
``config/validation_thresholds.yaml`` for machine-readable thresholds.

Stub-mode state: Steps 0, 4, 5, 6, 7 are implemented in pure Python
(scipy / sklearn). Steps 2, 3, 8 require the R/synthpop bridge (Phase D
module 4 follow-up). Step 9 is a one-shot final test. Step 10 is optional.
"""

from uzys_synth_consumer.evaluation.display import render_validation_report
from uzys_synth_consumer.evaluation.metrics import (
    cramer_v,
    energy_distance,
    kish_deff,
    ks_p_value,
    ks_statistic,
    n_eff,
    propensity_pmse,
    tvd_categorical,
    wasserstein_normalized_by_iqr,
)
from uzys_synth_consumer.evaluation.report import (
    StepNotAvailableError,
    grade_overall_status,
    run_validation,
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
from uzys_synth_consumer.evaluation.splits import Splits, four_set_split

__all__ = [
    "MetricOutcome",
    "MetricResult",
    "Splits",
    "StepId",
    "StepNotAvailableError",
    "StepResult",
    "StepStatus",
    "ValidationReport",
    "ValidationStatus",
    "cramer_v",
    "energy_distance",
    "four_set_split",
    "grade_overall_status",
    "kish_deff",
    "ks_p_value",
    "ks_statistic",
    "n_eff",
    "propensity_pmse",
    "render_validation_report",
    "run_validation",
    "tvd_categorical",
    "wasserstein_normalized_by_iqr",
]
