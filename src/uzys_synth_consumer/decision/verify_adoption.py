"""Adoption verification — synthetic vs real KISDI OTT adoption rates.

Applies KISDI-calibrated binary logit coefficients to a synthetic population,
predicts per-person OTT adoption probability, aggregates by demographic group,
and compares to KISDI observed adoption rates.

When the gap is within survey sampling error, the synthetic population can
replace real surveys for adoption prediction — the north star criterion.

Usage::

    result = verify_adoption(population, coefficients, kisdi_data)
    if result.passed:
        print("Synthetic survey matches real KISDI within error bounds")
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

from uzys_synth_consumer.decision.kisdi_calibration import CalibratedCoefficients

if TYPE_CHECKING:
    import polars as pl

__all__ = [
    "AdoptionVerificationResult",
    "verify_adoption",
]

#: KISDI age group boundaries (midpoint → group label).
_AGE_GROUPS: list[tuple[int, str]] = [
    (10, "<10"),
    (20, "10-19"),
    (30, "20-29"),
    (40, "30-39"),
    (50, "40-49"),
    (60, "50-59"),
    (70, "60-69"),
    (200, "70+"),
]

#: Overall MAE threshold (%-points). Survey sampling error for N=8000 is ~1.1%.
_MAE_THRESHOLD = 3.0
#: Per-group threshold. Allows 1.5x the overall threshold for small groups.
_GROUP_THRESHOLD = 5.0


@dataclass(frozen=True)
class GroupResult:
    """Adoption comparison for one demographic group."""

    group: str
    n_synthetic: int
    n_real: int
    synthetic_rate: float
    real_rate: float
    error_pp: float


@dataclass(frozen=True)
class AdoptionVerificationResult:
    """Output of :func:`verify_adoption`."""

    overall_mae_pp: float
    max_group_error_pp: float
    groups: tuple[GroupResult, ...]
    verdict: str
    n_synthetic: int
    n_real: int

    @property
    def passed(self) -> bool:
        return self.verdict == "PASS"


def _age_group(age: float) -> str:
    """Map a continuous age to a KISDI-style group label."""
    for threshold, label in _AGE_GROUPS:
        if age < threshold:
            return label
    return "70+"


def _sigmoid(x: np.ndarray) -> np.ndarray:
    result: np.ndarray = 1.0 / (1.0 + np.exp(-np.clip(x, -500, 500)))
    return result


def verify_adoption(
    synthetic_pop: pl.DataFrame,
    coefficients: CalibratedCoefficients,
    kisdi_data: pl.DataFrame,
    group_column: str = "age_group",
) -> AdoptionVerificationResult:
    """Verify synthetic OTT adoption rates match KISDI real rates.

    Args:
        synthetic_pop: Synthetic population with ``age``, ``gender``,
            ``income_monthly_krw`` columns.
        coefficients: KISDI-calibrated binary logit coefficients.
        kisdi_data: Raw KISDI calibration data with ``age``, ``gender``,
            ``income_monthly_krw``, ``ott_adopted`` columns.
        group_column: Which demographic to group by (``"age_group"`` or
            ``"gender"``).

    Returns:
        :class:`AdoptionVerificationResult` with per-group comparison.
    """
    betas = np.array(
        [
            coefficients.intercept,
            coefficients.age,
            coefficients.age_squared,
            coefficients.log_income,
            coefficients.male,
        ]
    )

    # --- Predict synthetic adoption ---
    age_s = synthetic_pop["age"].to_numpy().astype(float)
    inc_s = np.maximum(
        synthetic_pop["income_monthly_krw"].to_numpy().astype(float), 1.0
    )
    male_s = (synthetic_pop["gender"].to_numpy() == "male").astype(float)

    X_s = np.column_stack(
        [np.ones(len(age_s)), age_s, age_s**2 / 100.0, np.log(inc_s), male_s]
    )
    probs_s = _sigmoid(X_s @ betas)

    # --- Assign groups ---
    if group_column == "age_group":
        groups_s = np.array([_age_group(a) for a in age_s])
        age_k = kisdi_data["age"].to_numpy().astype(float)
        groups_k = np.array([_age_group(a) for a in age_k])
    elif group_column == "gender":
        groups_s = synthetic_pop["gender"].to_numpy().astype(str)
        groups_k = kisdi_data["gender"].to_numpy().astype(str)
        groups_k = np.where(groups_k == "1", "male", "female")
    else:
        raise ValueError(f"Unknown group_column: {group_column}")

    adopted_k = kisdi_data["ott_adopted"].to_numpy().astype(float)

    # --- Compare per group ---
    all_groups = sorted(set(groups_s) | set(groups_k))
    group_results: list[GroupResult] = []

    for g in all_groups:
        mask_s = groups_s == g
        mask_k = groups_k == g

        syn_rate = float(probs_s[mask_s].mean()) if mask_s.any() else 0.0
        real_rate = float(adopted_k[mask_k].mean()) if mask_k.any() else 0.0
        error = abs(syn_rate - real_rate) * 100.0

        group_results.append(
            GroupResult(
                group=g,
                n_synthetic=int(mask_s.sum()),
                n_real=int(mask_k.sum()),
                synthetic_rate=syn_rate,
                real_rate=real_rate,
                error_pp=error,
            )
        )

    mae = float(np.mean([gr.error_pp for gr in group_results]))
    max_err = float(max(gr.error_pp for gr in group_results))

    verdict = "PASS" if mae <= _MAE_THRESHOLD and max_err <= _GROUP_THRESHOLD else "FAIL"

    return AdoptionVerificationResult(
        overall_mae_pp=mae,
        max_group_error_pp=max_err,
        groups=tuple(group_results),
        verdict=verdict,
        n_synthetic=len(age_s),
        n_real=len(adopted_k),
    )
