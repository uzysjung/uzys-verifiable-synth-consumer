"""CBC response verification (Phase 3 — north star pipeline).

Measures the gap between synthetic-consumer CBC responses and real-human
CBC responses. When the gap is within survey sampling error, the synthetic
consumers can replace real surveys for the tested product category.

Metrics:
    - **Coef correlation**: Pearson r between synthetic and real part-worths.
      Target > 0.90 (strong directional agreement).
    - **Coef MAE**: Mean absolute error of part-worth estimates.
      Target < 0.20 (within statsmodels typical SE for 300 respondents).
    - **WTP correlation**: r between willingness-to-pay values.
    - **WTP MAE**: Mean absolute WTP error in KRW.
    - **Share MAE**: Market share discrepancy (if products provided).

The verdict PASS/FAIL uses conservative thresholds. A PASS means the
synthetic survey is within the noise floor of a real survey of the same
sample size — not that it is identical.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np

from uzys_synth_consumer.decision.cbc import CBCDesign
from uzys_synth_consumer.decision.cbc_estimator import (
    fit_cbc_mnl,
    simulate_market_share,
)
from uzys_synth_consumer.decision.cbc_response import CBCResponseSet

if TYPE_CHECKING:
    from uzys_synth_consumer.decision.cbc import ServiceProfile

__all__ = [
    "VerificationResult",
    "verify_responses",
]

_COEF_CORR_THRESHOLD = 0.90
_COEF_MAE_THRESHOLD = 0.20
_WTP_CORR_THRESHOLD = 0.85
_SHARE_MAE_THRESHOLD = 0.05


@dataclass(frozen=True)
class VerificationResult:
    """Output of :func:`verify_responses`."""

    coef_correlation: float
    coef_mae: float
    wtp_correlation: float
    wtp_mae: float
    share_mae: float | None
    verdict: str
    n_synthetic: int
    n_real: int

    @property
    def passed(self) -> bool:
        return self.verdict == "PASS"


def verify_responses(
    design: CBCDesign,
    synthetic_responses: CBCResponseSet,
    real_responses: CBCResponseSet,
    products: list[tuple[str, ServiceProfile]] | None = None,
) -> VerificationResult:
    """Compare synthetic-consumer CBC responses to real-human responses.

    Fits conditional logit on both response sets, then compares the
    estimated coefficients, WTP, and (optionally) market shares.

    Args:
        design: The CBC experimental design used for both surveys.
        synthetic_responses: Responses from synthetic consumers.
        real_responses: Responses from real human survey.
        products: Optional competitive set for market-share comparison.

    Returns:
        A :class:`VerificationResult` with correlation/MAE metrics and a
        PASS/FAIL verdict.
    """
    syn_result = fit_cbc_mnl(design, synthetic_responses)
    real_result = fit_cbc_mnl(design, real_responses)

    coef_corr = float(np.corrcoef(syn_result.coef, real_result.coef)[0, 1])
    coef_mae = float(np.mean(np.abs(syn_result.coef - real_result.coef)))

    syn_wtp = syn_result.compute_wtp()
    real_wtp = real_result.compute_wtp()
    wtp_keys = list(syn_wtp.keys())
    wtp_synth = np.array([syn_wtp[k] for k in wtp_keys])
    wtp_real = np.array([real_wtp[k] for k in wtp_keys])
    wtp_corr = float(np.corrcoef(wtp_synth, wtp_real)[0, 1])
    wtp_mae = float(np.mean(np.abs(wtp_synth - wtp_real)))

    share_mae: float | None = None
    if products:
        syn_shares = simulate_market_share(syn_result, products)
        real_shares = simulate_market_share(real_result, products)
        share_mae = float(
            np.mean([abs(syn_shares[k] - real_shares[k]) for k in syn_shares])
        )

    verdict = _compute_verdict(coef_corr, coef_mae, wtp_corr, share_mae)

    return VerificationResult(
        coef_correlation=coef_corr,
        coef_mae=coef_mae,
        wtp_correlation=wtp_corr,
        wtp_mae=wtp_mae,
        share_mae=share_mae,
        verdict=verdict,
        n_synthetic=synthetic_responses.n_respondents,
        n_real=real_responses.n_respondents,
    )


def _compute_verdict(
    coef_corr: float,
    coef_mae: float,
    wtp_corr: float,
    share_mae: float | None,
) -> str:
    """Conservative PASS requires all available metrics within threshold."""
    checks = [
        coef_corr >= _COEF_CORR_THRESHOLD,
        coef_mae <= _COEF_MAE_THRESHOLD,
        wtp_corr >= _WTP_CORR_THRESHOLD,
    ]
    if share_mae is not None:
        checks.append(share_mae <= _SHARE_MAE_THRESHOLD)
    return "PASS" if all(checks) else "FAIL"
