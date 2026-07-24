"""Statistical metrics for the 10-step validation suite.

All functions are pure: (real_frame_or_series, synth_frame_or_series) → number.
No I/O, no global state, no threshold logic — threshold grading lives in
``report.py`` so the metric functions stay reusable across validation
recipes and one-off analyses.

References:
- TVD, Cramér V: https://en.wikipedia.org/wiki/Cramér%27s_V
- KS, Wasserstein, energy distance: scipy.stats
- Kish deff: Kish 1965 *Survey Sampling*
- pMSE ratio: Snoke 2018 *JRSS-C*; Woo 2009
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np
from scipy import stats
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

if TYPE_CHECKING:
    from collections.abc import Sequence

    import polars as pl

__all__ = [
    "cramer_v",
    "cramer_v_pair",
    "energy_distance",
    "joint_tvd_categorical",
    "kish_deff",
    "ks_p_value",
    "ks_statistic",
    "n_eff",
    "propensity_pmse",
    "tvd_categorical",
    "wasserstein_normalized_by_iqr",
]


def tvd_categorical(real: pl.Series, synth: pl.Series) -> float:
    """TVD between two Polars categorical/string series.

    Categories are the union of values seen in either series. Missing
    categories contribute their full probability mass to one side.
    """
    real_n = len(real)
    synth_n = len(synth)
    if real_n == 0 and synth_n == 0:
        return 0.0
    if real_n == 0 or synth_n == 0:
        return 1.0

    real_dict = dict(real.value_counts().iter_rows())
    synth_dict = dict(synth.value_counts().iter_rows())
    all_categories = set(real_dict.keys()) | set(synth_dict.keys())

    total = 0.0
    for cat in all_categories:
        p_real = real_dict.get(cat, 0) / real_n
        p_synth = synth_dict.get(cat, 0) / synth_n
        total += abs(p_real - p_synth)
    return total / 2.0


def joint_tvd_categorical(
    real_v1: pl.Series,
    real_v2: pl.Series,
    synth_v1: pl.Series,
    synth_v2: pl.Series,
) -> float:
    """TVD between two bivariate joint distributions.

    Builds contingency tables over (v1, v2) pairs in real vs synth and
    returns the TVD between the two joint distributions. This is the
    correct bivariate metric — averaging marginal TVDs hides cases where
    each marginal matches but the joint is wrong (e.g. synth scatters
    correlation structure that real preserves).
    """
    real_n = len(real_v1)
    synth_n = len(synth_v1)
    if real_n == 0 and synth_n == 0:
        return 0.0
    if real_n == 0 or synth_n == 0:
        return 1.0
    if not (len(real_v2) == real_n and len(synth_v2) == synth_n):
        raise ValueError(
            f"series length mismatch: real ({len(real_v1)}, {len(real_v2)}) "
            f"vs synth ({len(synth_v1)}, {len(synth_v2)})"
        )

    real_pairs = list(zip(real_v1.to_list(), real_v2.to_list(), strict=True))
    synth_pairs = list(zip(synth_v1.to_list(), synth_v2.to_list(), strict=True))

    real_counts: dict[tuple[object, object], int] = {}
    for pair in real_pairs:
        real_counts[pair] = real_counts.get(pair, 0) + 1
    synth_counts: dict[tuple[object, object], int] = {}
    for pair in synth_pairs:
        synth_counts[pair] = synth_counts.get(pair, 0) + 1

    all_pairs = set(real_counts.keys()) | set(synth_counts.keys())
    total = 0.0
    for pair in all_pairs:
        p_real = real_counts.get(pair, 0) / real_n
        p_synth = synth_counts.get(pair, 0) / synth_n
        total += abs(p_real - p_synth)
    return total / 2.0


def cramer_v(real: pl.Series, synth: pl.Series) -> float:
    """Cramér's V measuring real-vs-synth discrimination for one variable.

    Returns 0.0 if either series has fewer than 2 distinct values
    (chi-square is undefined and V is trivially 0).
    """
    if real.n_unique() < 2 or synth.n_unique() < 2:
        return 0.0

    real_n = len(real)
    synth_n = len(synth)
    categories = sorted(set(real.unique().to_list()) | set(synth.unique().to_list()))

    real_counts = real.value_counts()
    synth_counts = synth.value_counts()
    real_dict = dict(real_counts.iter_rows())
    synth_dict = dict(synth_counts.iter_rows())

    n = real_n + synth_n
    n_rows = 2
    n_cols = len(categories)
    chi2 = 0.0
    real_total = real_n
    synth_total = synth_n
    col_totals = [
        real_dict.get(c, 0) + synth_dict.get(c, 0) for c in categories
    ]
    for c_idx, cat in enumerate(categories):
        for _r_idx, (row_total, row_dict) in enumerate(
            [(real_total, real_dict), (synth_total, synth_dict)]
        ):
            observed = row_dict.get(cat, 0)
            expected = (row_total * col_totals[c_idx]) / n
            if expected > 0:
                chi2 += (observed - expected) ** 2 / expected

    min_dim = min(n_rows - 1, n_cols - 1)
    if min_dim <= 0:
        return 0.0
    return float(np.sqrt(chi2 / (n * min_dim)))


def cramer_v_pair(v1: pl.Series, v2: pl.Series) -> float:
    """Cramér's V measuring WITHIN-frame association between two categorical vars.

    Unlike ``cramer_v`` (real vs synth for one variable), this measures how
    strongly v1 and v2 are associated within a single data frame. Used in
    bivariate validation: if real's gender-by-region V is 0.15 but synth's
    is 0.40, synth has distorted the association structure even if
    marginals match.

    Returns 0.0 if either series has fewer than 2 distinct values.
    """
    if v1.n_unique() < 2 or v2.n_unique() < 2:
        return 0.0

    v1_list = v1.to_list()
    v2_list = v2.to_list()
    n = len(v1_list)
    if n != len(v2_list) or n == 0:
        return 0.0

    v1_cats = sorted(set(v1_list))
    v2_cats = sorted(set(v2_list))
    counts: dict[tuple[object, object], int] = {}
    for pair in zip(v1_list, v2_list, strict=True):
        counts[pair] = counts.get(pair, 0) + 1

    row_totals: dict[object, int] = dict.fromkeys(v1_cats, 0)
    col_totals: dict[object, int] = dict.fromkeys(v2_cats, 0)
    for (r, c), cnt in counts.items():
        row_totals[r] += cnt
        col_totals[c] += cnt

    chi2 = 0.0
    for r in v1_cats:
        for c in v2_cats:
            observed = counts.get((r, c), 0)
            expected = (row_totals[r] * col_totals[c]) / n
            if expected > 0:
                chi2 += (observed - expected) ** 2 / expected

    min_dim = min(len(v1_cats) - 1, len(v2_cats) - 1)
    if min_dim <= 0:
        return 0.0
    return float(np.sqrt(chi2 / (n * min_dim)))


def ks_statistic(real: pl.Series, synth: pl.Series) -> float:
    """Kolmogorov-Smirnov statistic between two continuous distributions."""
    return float(stats.ks_2samp(real.to_numpy(), synth.to_numpy()).statistic)


def ks_p_value(real: pl.Series, synth: pl.Series) -> float:
    """Kolmogorov-Smirnov p-value (two-sided)."""
    return float(stats.ks_2samp(real.to_numpy(), synth.to_numpy()).pvalue)


def wasserstein_normalized_by_iqr(
    real: pl.Series, synth: pl.Series
) -> float:
    """Wasserstein W₁ distance normalized by the real-distribution IQR.

    Normalization makes the metric scale-free so the 0.05 threshold works
    across income-in-KRW and age-in-years. Returns +inf when IQR = 0
    (degenerate distribution; threshold enforcement is meaningless).
    """
    real_np = real.to_numpy()
    synth_np = synth.to_numpy()
    raw = stats.wasserstein_distance(real_np, synth_np)
    q75, q25 = np.percentile(real_np, [75, 25])
    iqr = q75 - q25
    if iqr == 0:
        return float("inf")
    return float(raw / iqr)


def energy_distance(real: pl.Series, synth: pl.Series) -> float:
    """Energy distance between two 1-D continuous distributions."""
    return float(stats.energy_distance(real.to_numpy(), synth.to_numpy()))


def kish_deff(weights: pl.Series | Sequence[float] | np.ndarray) -> float:
    """Kish (1965) design effect: deff = 1 + CV²(w) = (n·Σw²)/(Σw)².

    Returns 1.0 for an unweighted sample (constant weights).
    """
    w = np.asarray(weights, dtype=float)
    n = len(w)
    if n == 0:
        return 1.0
    sum_w = w.sum()
    if sum_w == 0:
        return 1.0
    return float(n * np.sum(w**2) / sum_w**2)


def n_eff(weights: pl.Series | Sequence[float] | np.ndarray) -> float:
    """Kish effective sample size: n_eff = n / deff."""
    w = np.asarray(weights, dtype=float)
    n = len(w)
    if n == 0:
        return 0.0
    return float(n / kish_deff(w))


def propensity_pmse(
    real_df: pl.DataFrame,
    synth_df: pl.DataFrame,
    *,
    classifier: Any = None,
    nperms: int = 100,
    random_state: int = 42,
) -> tuple[float, float, float]:
    """S_pMSE = pMSE_observed / E[pMSE_null] per Snoke 2018 / Woo 2009.

    Trains a classifier (default: CART DecisionTreeClassifier) to distinguish
    real from synthetic records. pMSE = 2 * AUC - 1 (propensity mean-squared
    error approximation). The permutation null shuffles labels nperms times
    to estimate E[pMSE_null]; S_pMSE near 1.0 means indistinguishable.

    Returns (pMSE_observed, pmse_null_mean, S_pMSE).

    Implementation notes:
    - CART not logistic (per Snoke 2018): DecisionTreeClassifier captures
      non-linear boundaries that logistic misses.
    - Permutation null uses 100 perms by default (synthpop default).
    """
    import polars as pl

    if classifier is None:
        classifier = DecisionTreeClassifier(max_depth=5, random_state=random_state)

    n_real = real_df.height
    n_synth = synth_df.height
    combined = pl.concat([real_df, synth_df], how="vertical_relaxed")
    labels = np.concatenate([np.ones(n_real), np.zeros(n_synth)])

    pMSE_observed = _fit_and_compute_pmse(combined, labels, classifier, random_state)

    rng = np.random.default_rng(random_state)
    null_pmse_values: list[float] = []
    for _ in range(nperms):
        permuted = rng.permutation(labels)
        null_pmse_values.append(
            _fit_and_compute_pmse(combined, permuted, classifier, random_state)
        )
    null_mean = float(np.mean(null_pmse_values)) if null_pmse_values else 0.0
    if null_mean == 0.0:
        if pMSE_observed == 0.0:
            return pMSE_observed, null_mean, 1.0
        return pMSE_observed, null_mean, float("inf")
    s_pmse = pMSE_observed / null_mean
    return pMSE_observed, null_mean, s_pmse


def _fit_and_compute_pmse(
    features: pl.DataFrame,
    labels: np.ndarray,
    classifier: Any,
    random_state: int,
) -> float:
    """Internal helper: fit CART, return pMSE = 2*AUC - 1 on held-out fold."""
    X = features.to_numpy()
    if len(labels) < 4:
        return 0.0
    X_tr, X_te, y_tr, y_te = train_test_split(
        X,
        labels,
        test_size=0.5,
        stratify=labels if len(np.unique(labels)) > 1 else None,
        random_state=random_state,
    )
    try:
        classifier.fit(X_tr, y_tr)
        scores = classifier.predict_proba(X_te)[:, 1]
        auc = roc_auc_score(y_te, scores)
    except ValueError:
        return 0.0
    return float(2 * auc - 1)
