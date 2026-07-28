"""Conditional logit (MNL) estimator for CBC data (Phase 3 — round-trip).

Fits McFadden's conditional logit to CBC response data:

    P(i chooses j in task t) = exp(V_jt) / Σ_k exp(V_kt)

    V_jt = β'x_jt

where x_jt is the 14-dim dummy-encoded profile vector. The estimator
recovers the same part-worth vector β that the simulator used to generate
the choices, enabling end-to-end pipeline verification without real data.

Uses :class:`statsmodels.discrete.conditional_models.ConditionalLogit`,
which implements exact maximum likelihood for the MNL model via the
Pregibon/Hinkley squaring algorithm.

For mixed logit (MXL) with random coefficients, upgrade to biogeme (A9 § B).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from uzys_synth_consumer.decision.cbc import (
    PRICE_LEVELS_KRW,
    CBCDesign,
    ServiceProfile,
    _encode_profile,
)
from uzys_synth_consumer.decision.cbc_response import CBC_COEF_NAMES, CBCResponseSet

__all__ = [
    "CBCEstimationResult",
    "PriceOptimizationResult",
    "PricePoint",
    "fit_cbc_mnl",
    "optimize_price",
    "simulate_market_share",
]


class CBCEstimationResult:
    """Container for conditional-logit fit results.

    Kept as a plain class (not Pydantic) because statsmodels' covariance
    matrix does not round-trip cleanly through JSON — the caller extracts
    scalar fields (coefficients, standard errors) into the report schema.
    """

    __slots__ = (
        "coef",
        "coef_names",
        "cov",
        "log_likelihood",
        "n_choice_situations",
        "n_obs",
        "success",
    )

    def __init__(
        self,
        coef: np.ndarray,
        coef_names: list[str],
        cov: np.ndarray,
        log_likelihood: float,
        n_obs: int,
        n_choice_situations: int,
        success: bool,
    ) -> None:
        self.coef = coef
        self.coef_names = coef_names
        self.cov = cov
        self.log_likelihood = log_likelihood
        self.n_obs = n_obs
        self.n_choice_situations = n_choice_situations
        self.success = success

    @property
    def std_errors(self) -> np.ndarray:
        """Diagonal of the covariance matrix (standard errors)."""
        return np.sqrt(np.diag(self.cov))

    def coef_dict(self) -> dict[str, float]:
        """Return coefficients as a name->value dict."""
        return dict(zip(self.coef_names, self.coef.tolist(), strict=True))

    def compute_wtp(self) -> dict[str, float]:
        """Compute willingness-to-pay (KRW) for each non-price attribute level.

        Estimates a linear price slope from the 6 price-level utilities
        (reference=5500 -> utility 0, then 5 dummy coefficients), then
        applies the ratio-of-coefficients method::

            WTP_attribute = -beta_attribute / beta_price_slope

        Returns ``+inf`` for all attributes when the price slope is
        non-negative (invalid -- price should decrease utility).
        """
        price_levels = np.array(PRICE_LEVELS_KRW, dtype=float)
        price_utils = np.concatenate([[0.0], self.coef[:5]])
        slope = float(np.polyfit(price_levels, price_utils, 1)[0])

        if slope >= 0:
            return {name: float("inf") for name in self.coef_names[5:]}

        wtp: dict[str, float] = {}
        for i, name in enumerate(self.coef_names[5:]):
            beta = float(self.coef[i + 5])
            wtp[name] = -beta / slope
        return wtp


def fit_cbc_mnl(
    design: CBCDesign,
    response_set: CBCResponseSet,
) -> CBCEstimationResult:
    """Fit conditional logit (MNL) to CBC response data.

    Builds long-format data where each row is one (respondent, task, profile)
    combination, with ``endog=1`` for the chosen profile and ``endog=0``
    otherwise. The grouping variable identifies each choice situation
    (one respondent answering one task).

    Args:
        design: The CBC experimental design (provides the profiles).
        response_set: The responses (provides the choices).

    Returns:
        A :class:`CBCEstimationResult` with recovered part-worths.

    Raises:
        ValueError: If design and response_set are incompatible.
    """
    from statsmodels.discrete.conditional_models import ConditionalLogit

    task_lookup = {t.task_id: t for t in design.tasks}

    response_lookup: dict[tuple[str, str], int] = {
        (r.respondent_id, r.task_id): r.chosen_profile_idx
        for r in response_set.responses
    }

    endog: list[int] = []
    exog_rows: list[np.ndarray] = []
    groups: list[str] = []

    for (respondent_id, task_id), chosen_idx in response_lookup.items():
        if task_id not in task_lookup:
            raise ValueError(
                f"Response references task '{task_id}' not in design "
                f"'{design.design_id}'"
            )
        task = task_lookup[task_id]
        for j, profile in enumerate(task.profiles):
            endog.append(1 if j == chosen_idx else 0)
            exog_rows.append(_encode_profile(profile))
            groups.append(f"{respondent_id}|{task_id}")

    y = np.array(endog, dtype=int)
    X = np.stack(exog_rows)
    g = np.array(groups)

    model = ConditionalLogit(y, X, groups=g)
    result = model.fit(method="bfgs", disp=False, maxiter=200)

    # ConditionalLogit results don't always expose mle_retvals (depends on
    # statsmodels version). Fall back to True if the fit completed.
    if hasattr(result, "mle_retvals") and isinstance(result.mle_retvals, dict):
        converged = bool(result.mle_retvals.get("converged", True))
    elif hasattr(result, "converged"):
        converged = bool(result.converged)
    else:
        converged = True

    return CBCEstimationResult(
        coef=np.asarray(result.params, dtype=float),
        coef_names=list(CBC_COEF_NAMES),
        cov=np.asarray(result.cov_params(), dtype=float),
        log_likelihood=float(result.llf),
        n_obs=len(response_set.responses),
        n_choice_situations=len(response_set.responses),
        success=converged,
    )


def simulate_market_share(
    result: CBCEstimationResult,
    products: list[tuple[str, ServiceProfile]],
) -> dict[str, float]:
    """Predict market shares for a set of competing products.

    Uses the estimated part-worths to compute each product's utility,
    then applies the MNL choice rule::

        share_j = exp(V_j) / sum_k exp(V_k)

    This is the standard share-of-preference simulation used in commercial
    conjoint software (Sawtooth, Ngene).

    Args:
        result: Estimated CBC part-worths (from :func:`fit_cbc_mnl`).
        products: List of (product_name, profile) pairs defining the
            competitive set.

    Returns:
        Dict mapping product names to predicted market shares (0-1).
    """
    names = [name for name, _ in products]
    profiles = [profile for _, profile in products]

    x_matrix = np.stack([_encode_profile(p) for p in profiles])
    utilities = x_matrix @ result.coef
    exp_u = np.exp(utilities - utilities.max())
    shares = exp_u / exp_u.sum()

    return {names[i]: float(shares[i]) for i in range(len(names))}


@dataclass(frozen=True)
class PricePoint:
    """One row in a price-optimization ladder."""

    price_krw: int
    share: float
    revenue: int


@dataclass(frozen=True)
class PriceOptimizationResult:
    """Output of :func:`optimize_price`."""

    ladder: tuple[PricePoint, ...]
    optimal_price_krw: int
    optimal_share: float
    optimal_revenue: int
    market_size: int


def optimize_price(
    result: CBCEstimationResult,
    focal_product: ServiceProfile,
    competitors: list[tuple[str, ServiceProfile]],
    market_size: int = 1_000_000,
) -> PriceOptimizationResult:
    """Find the revenue-maximizing price for a focal product.

    Sweeps across all 6 price levels (5,500 - 29,900 KRW), computing the
    focal product's market share at each price against the fixed competitor
    set, then calculates expected total revenue::

        revenue = price_krw * share * market_size

    Args:
        result: Estimated CBC part-worths (from :func:`fit_cbc_mnl`).
        focal_product: Product template. Its ``monthly_price_krw`` is
            overridden with each price level; all other attributes stay fixed.
        competitors: Fixed competitor set as (name, profile) pairs.
        market_size: Total addressable market in customers.

    Returns:
        A :class:`PriceOptimizationResult` with the full price ladder and
        the revenue-maximizing price point.
    """
    ladder: list[PricePoint] = []

    for price in PRICE_LEVELS_KRW:
        variant = focal_product.model_copy(update={"monthly_price_krw": price})
        products: list[tuple[str, ServiceProfile]] = [("focal", variant)]
        products.extend(competitors)
        shares = simulate_market_share(result, products)
        focal_share = shares["focal"]
        revenue = int(price * focal_share * market_size)
        ladder.append(PricePoint(price_krw=price, share=focal_share, revenue=revenue))

    best = max(ladder, key=lambda p: p.revenue)

    return PriceOptimizationResult(
        ladder=tuple(ladder),
        optimal_price_krw=best.price_krw,
        optimal_share=best.share,
        optimal_revenue=best.revenue,
        market_size=market_size,
    )
