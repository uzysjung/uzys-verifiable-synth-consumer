"""Binary logit estimator + WTP extraction (Phase D module 6).

Fits a logistic regression on the simulator's adoption outcomes and
extracts WTP estimates via the standard ratio-of-coefficients method:

    WTP_feature = -β_feature / β_price

Asymptotic CIs use the delta method:

    Var(WTP) ≈ (β_feature/β_price²)²·Var(β_price)
             + (1/β_price)²·Var(β_feature)
             - 2·(β_feature/β_price³)·Cov(β_price, β_feature)

This is the canonical binary-logit WTP estimator (Train 2009 § 5).
For multi-alternative scenarios, upgrade to MXL via biogeme (A9 § B).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    import polars as pl

    from uzys_synth_consumer.decision.schema import AdoptionOutcome, ChoiceTask

from uzys_synth_consumer.decision.behavioral import BEHAVIORAL_VAR_NAMES, encode_behavioral

__all__ = ["EstimationResult", "fit_binary_logit"]


class EstimationResult:
    """Container for binary-logit fit results + WTP with delta-method CIs.

    Kept as a plain class (not Pydantic) because statsmodels' cov matrix
    does not round-trip cleanly through JSON — the caller extracts the
    scalar fields it needs (WTP point + CI) into the report schema.
    """

    __slots__ = (
        "brier",
        "coef",
        "coef_names",
        "cov",
        "log_loss",
        "n_obs",
        "price_coef_name",
    )

    def __init__(
        self,
        coef: np.ndarray,
        coef_names: list[str],
        cov: np.ndarray,
        brier: float,
        log_loss: float,
        n_obs: int,
        price_coef_name: str,
    ) -> None:
        self.coef = coef
        self.coef_names = coef_names
        self.cov = cov
        self.brier = brier
        self.log_loss = log_loss
        self.n_obs = n_obs
        self.price_coef_name = price_coef_name

    def wtp_for(self, feature_coef_name: str) -> tuple[float, float, float]:
        """Return (point, lower_95pct, upper_95pct) KRW for one feature.

        Returns (+inf, +inf, +inf) when β_price ≥ 0 (price coefficient
        has wrong sign — estimator is broken; surface as anomaly).
        """
        if feature_coef_name not in self.coef_names:
            raise KeyError(f"Unknown coefficient: {feature_coef_name}")
        if self.price_coef_name not in self.coef_names:
            raise KeyError(f"Unknown price coefficient: {self.price_coef_name}")

        idx_feat = self.coef_names.index(feature_coef_name)
        idx_price = self.coef_names.index(self.price_coef_name)
        beta_feat = float(self.coef[idx_feat])
        beta_price = float(self.coef[idx_price])

        if beta_price >= 0:
            return float("inf"), float("inf"), float("inf")

        wtp_point = -beta_feat / beta_price * 10_000.0

        var_feat = float(self.cov[idx_feat, idx_feat])
        var_price = float(self.cov[idx_price, idx_price])
        cov_fp = float(self.cov[idx_feat, idx_price])

        var_wtp = (
            (beta_feat / (beta_price**2)) ** 2 * var_price
            + (1.0 / beta_price) ** 2 * var_feat
            - 2.0 * (beta_feat / (beta_price**3)) * cov_fp
        )
        se_wtp = float(np.sqrt(max(var_wtp, 0.0)))
        z = 1.959963985
        return wtp_point, wtp_point - z * se_wtp * 10_000.0, wtp_point + z * se_wtp * 10_000.0


def fit_binary_logit(
    population: pl.DataFrame,
    tasks: list[ChoiceTask],
    outcomes: list[AdoptionOutcome],
) -> EstimationResult:
    """Fit logistic regression on the simulator output.

    Design matrix columns: age, log_income, price_per_10k_krw,
    feature_count, employed_indicator, plus the 9 behavioral covariates
    from :func:`encode_behavioral`. Coefficient names match the
    simulator's utility components so recovery can be verified.
    """
    import statsmodels.api as sm

    if len(tasks) != len(outcomes):
        raise ValueError(
            f"Tasks ({len(tasks)}) != outcomes ({len(outcomes)})"
        )
    if len(tasks) != population.height:
        raise ValueError(
            f"Tasks ({len(tasks)}) != population ({population.height})"
        )

    X_list: list[list[float]] = []
    y_list: list[int] = []
    for i, task in enumerate(tasks):
        consumer = population.row(i, named=True)
        age = float(consumer.get("age", 40))
        income = max(float(consumer.get("income_monthly_krw", 4_500_000)), 1.0)
        employment = str(consumer.get("employment", ""))
        is_employed = 1.0 if employment == "employed" else 0.0

        behavioral = encode_behavioral(consumer)
        X_list.append(
            [
                age,
                float(np.log(income)),
                task.price_krw / 10_000.0,
                float(task.feature_count),
                is_employed,
                *[behavioral[name] for name in BEHAVIORAL_VAR_NAMES],
            ]
        )
        y_list.append(1 if outcomes[i].signup else 0)

    X = np.array(X_list, dtype=float)
    y = np.array(y_list, dtype=int)

    if len(np.unique(y)) < 2:
        raise ValueError(
            "All adoption outcomes are the same class — logit fit undefined. "
            "Check simulator seed or sample size."
        )

    X_with_const = sm.add_constant(X, has_constant="add")
    model = sm.Logit(y, X_with_const)
    result = model.fit(disp=False)

    coef_names = [
        "const",
        "age",
        "log_income",
        "price_per_10k_krw",
        "feature_count",
        "employed",
        *BEHAVIORAL_VAR_NAMES,
    ]
    coef = np.asarray(result.params, dtype=float)
    cov = np.asarray(result.cov_params(), dtype=float)

    pred_prob = np.asarray(result.predict(X_with_const), dtype=float)
    brier = float(np.mean((pred_prob - y) ** 2))
    eps = 1e-15
    ll = -float(
        np.mean(y * np.log(pred_prob + eps) + (1 - y) * np.log(1 - pred_prob + eps))
    )

    return EstimationResult(
        coef=coef,
        coef_names=coef_names,
        cov=cov,
        brier=brier,
        log_loss=ll,
        n_obs=len(y),
        price_coef_name="price_per_10k_krw",
    )
