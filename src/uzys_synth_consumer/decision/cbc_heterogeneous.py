"""Heterogeneous CBC response simulator (Phase 3 — north star pipeline).

Each synthetic consumer's CBC choices depend on their individual
demographics and behavioral profile, not on a global fixed utility.

Model (covariate-dependent MNL)::

    U_ij = (beta_base + Gamma' z_i)' x_j + epsilon_ij

where:
    z_i = consumer i's characteristics (log_income, age, mobile media use, ...)
    Gamma = how characteristics modify each part-worth
    x_j = 14-dim dummy-encoded profile vector
    epsilon_ij ~ Gumbel(0, 1)

Default interaction priors are drawn from consumer behavior literature
(Train 2009 Ch. 6; Allenby & Rossi 1998 on income effects). These are
directional starting points to be calibrated from real RP/SP data via
the :mod:`cbc_calibration` module (future).

The key difference from :mod:`cbc_response`:
    - cbc_response: same betas for all respondents (homogeneous)
    - cbc_heterogeneous: betas vary per respondent (heterogeneous)

This is what makes synthetic consumer responses approximate real human
survey responses — heterogeneity in preferences is the dominant source
of realism in choice data.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from uzys_synth_consumer.decision.behavioral import encode_behavioral
from uzys_synth_consumer.decision.cbc import CBCDesign, _encode_profile
from uzys_synth_consumer.decision.cbc_response import (
    CBC_COEF_NAMES,
    CBCResponse,
    CBCResponseSet,
    CBCResponseSimulatorConfig,
)

if TYPE_CHECKING:
    import polars as pl

__all__ = [
    "CONSUMER_COVARIATE_NAMES",
    "HeterogeneousCBCConfig",
    "extract_covariates",
    "simulate_heterogeneous_cbc_responses",
]

#: Consumer covariates that can modify CBC part-worths.
#: These are derived from the NIA canonical variables via
#: :func:`extract_covariates`.
CONSUMER_COVARIATE_NAMES: tuple[str, ...] = (
    "log_income",
    "age_centered",
    "mobile_media_intensity",
    "smartphone_heavy",
)

#: Interaction keys: "{part_worth_name}@{covariate_name}".
#:
#: Calibrated from KISDI 미디어패널조사 2024 — Poisson regression of premium
#: SVOD service count (Netflix/Disney+/Apple TV+/Amazon) on demographics:
#:
#:   E[premium_count] = exp(0.21 - 0.033*age + 0.038*log_income)
#:
#: Key findings:
#: - Age is the dominant driver (-0.033/yr, p<0.001): 25yr olds use ~0.93
#:   premium services, 75yr olds use ~0.18. Young consumers strongly prefer
#:   comprehensive content, UHD quality, and ad-free experiences.
#: - Income has a positive effect (+0.038, p<0.001): higher income → more
#:   premium services → less price sensitive.
#: - Gender not significant for premium preference (p>0.05).
#:
#: Interaction magnitudes are scaled so that a 1-SD change in the covariate
#: produces a ~30-40% change in the corresponding part-worth (matching the
#: KISDI effect sizes).
_DEFAULT_INTERACTIONS: dict[str, float] = {
    # Age effects (KISDI age coef = -0.033/yr; age_centered SD = 15yr)
    "content_comprehensive@age_centered": -0.25,
    "content_hollywood_movies@age_centered": -0.15,
    "quality_uhd_4k_hdr@age_centered": -0.30,
    "ads_standard@age_centered": 0.12,
    "ads_pre_show_only@age_centered": 0.06,
    "price_29900@age_centered": -0.10,
    "price_24900@age_centered": -0.08,
    "price_19900@age_centered": -0.06,
    "price_14900@age_centered": -0.04,
    "price_9900@age_centered": -0.02,
    # Income effects (KISDI income coef = +0.038; log_income SD ~0.5)
    "price_29900@log_income": 0.08,
    "price_24900@log_income": 0.06,
    "price_19900@log_income": 0.05,
    "price_14900@log_income": 0.04,
    "price_9900@log_income": 0.02,
    "content_comprehensive@log_income": 0.06,
    "quality_uhd_4k_hdr@log_income": 0.07,
    "ads_standard@log_income": -0.06,
    # Mobile media users prefer comprehensive + UHD (NIA behavioral link)
    "content_comprehensive@mobile_media_intensity": 0.15,
    "content_hollywood_movies@mobile_media_intensity": 0.08,
    "quality_uhd_4k_hdr@mobile_media_intensity": 0.12,
    # Smartphone-heavy users value multi-stream + download
    "streams_four@smartphone_heavy": 0.10,
    "streams_two@smartphone_heavy": 0.06,
    # Smartphone-heavy users value download
    "download_no@smartphone_heavy": -0.08,
}


class HeterogeneousCBCConfig(BaseModel):
    """Configuration for heterogeneous CBC response simulation.

    Each consumer's part-worth vector is computed as::

        beta_ik = beta_base_k + sum_m gamma_{km} * z_im

    where ``z_im`` is consumer i's m-th covariate and ``gamma_{km}``
    is the interaction coefficient for part-worth k and covariate m.
    """

    model_config = ConfigDict(extra="forbid")

    base_config: CBCResponseSimulatorConfig = Field(
        default_factory=CBCResponseSimulatorConfig
    )

    interactions: dict[str, float] = Field(
        default_factory=lambda: dict(_DEFAULT_INTERACTIONS)
    )

    seed: int = 42

    def base_betas(self) -> np.ndarray:
        return self.base_config.to_coefficients()

    def interaction_matrix(self) -> np.ndarray:
        """Return (14, n_covariates) matrix of interaction coefficients."""
        n_cov = len(CONSUMER_COVARIATE_NAMES)
        mat = np.zeros((len(CBC_COEF_NAMES), n_cov))
        for pw_idx, pw_name in enumerate(CBC_COEF_NAMES):
            for cov_idx, cov_name in enumerate(CONSUMER_COVARIATE_NAMES):
                key = f"{pw_name}@{cov_name}"
                mat[pw_idx, cov_idx] = self.interactions.get(key, 0.0)
        return mat


def extract_covariates(consumer: dict[str, object]) -> np.ndarray:
    """Extract consumer covariates from a population row.

    Returns a 4-dim vector: [log_income, age_centered,
    mobile_media_intensity, smartphone_heavy].

    All covariates are normalized to roughly [-2, 2] so that interaction
    magnitudes are comparable.
    """
    income_raw = consumer.get("income_monthly_krw", 4_500_000)
    income = float(income_raw) if isinstance(income_raw, (int, float)) else 4_500_000.0
    income = max(income, 1.0)
    log_income = float(np.log(income / 1_000_000.0))

    age_raw = consumer.get("age", 40)
    age = float(age_raw) if isinstance(age_raw, (int, float)) else 40.0
    age_centered = (age - 40.0) / 15.0

    behavioral = encode_behavioral(consumer)
    mobile_media_intensity = behavioral["media_content_use_mobile"] / 3.0

    smartphone_days_raw = consumer.get("smartphone_use_days_per_month", 0)
    smartphone_days = (
        float(smartphone_days_raw)
        if isinstance(smartphone_days_raw, (int, float))
        else 0.0
    )
    smartphone_heavy = 1.0 if smartphone_days >= 25 else 0.0

    return np.array(
        [log_income, age_centered, mobile_media_intensity, smartphone_heavy],
        dtype=float,
    )


def _compute_individual_betas(
    consumer: dict[str, object],
    config: HeterogeneousCBCConfig,
) -> np.ndarray:
    """Compute one consumer's part-worth vector.

    beta_i = beta_base + Gamma @ z_i
    """
    base = config.base_betas()
    gamma = config.interaction_matrix()
    z = extract_covariates(consumer)
    result: np.ndarray = base + gamma @ z
    return result


def simulate_heterogeneous_cbc_responses(
    design: CBCDesign,
    population: pl.DataFrame,
    config: HeterogeneousCBCConfig | None = None,
) -> CBCResponseSet:
    """Simulate CBC choices where each consumer has individual preferences.

    Each synthetic consumer's part-worths are modified by their demographics
    and behavioral profile (age, income, mobile media use, smartphone
    intensity). This produces realistic response heterogeneity that
    approximates what a real human survey would yield.

    Args:
        design: The CBC experimental design.
        population: Synthetic population DataFrame (from synthpop or NIA loader).
            Must have columns: age, income_monthly_krw, and ideally
            behavioral columns (smartphone_use_days_per_month,
            media_content_use_mobile).
        config: Heterogeneous simulation config with base part-worths and
            interaction coefficients.

    Returns:
        A :class:`CBCResponseSet` with ``population.height * len(design.tasks)``
        responses.
    """
    if population.height == 0:
        raise ValueError("Population DataFrame is empty — cannot simulate responses")

    if config is None:
        config = HeterogeneousCBCConfig()

    rng = np.random.default_rng(config.seed)
    n_respondents = population.height

    responses: list[CBCResponse] = []
    for idx in range(n_respondents):
        consumer = population.row(idx, named=True)
        betas_i = _compute_individual_betas(consumer, config)
        respondent_id = f"R{idx:04d}"

        for task in design.tasks:
            x_task = np.stack([_encode_profile(p) for p in task.profiles])
            utilities = x_task @ betas_i
            noise = rng.gumbel(0.0, 1.0, size=len(task.profiles))
            chosen = int(np.argmax(utilities + noise))
            responses.append(
                CBCResponse(
                    respondent_id=respondent_id,
                    task_id=task.task_id,
                    chosen_profile_idx=chosen,
                )
            )

    return CBCResponseSet(
        design_id=design.design_id,
        responses=responses,
        n_respondents=n_respondents,
        n_tasks_per_respondent=len(design.tasks),
        seed=config.seed,
        simulator_config_summary=(
            f"heterogeneous: base={config.base_config.model_dump()}, "
            f"interactions={len(config.interactions)} terms"
        ),
    )
