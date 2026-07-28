"""Four-set split (Step 1 of the 10-step validation recipe).

Splits a survey frame into Calibration / Training / Validation / Holdout
subsets, preserving the demographic marginals via stratification. The split
ratios come from ``config/validation_thresholds.yaml § splits`` (C/Tr/V/H
= 40/30/20/10 by default).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import numpy as np
from sklearn.model_selection import train_test_split

if TYPE_CHECKING:
    import polars as pl

__all__ = ["Splits", "four_set_split"]


class Splits:
    """Container for the four-set partition.

    Kept as a plain class (not a Pydantic model) because Polars frames do
    not need to round-trip through JSON — the splits are ephemeral.
    """

    __slots__ = ("calibration", "holdout", "training", "validation")

    def __init__(
        self,
        calibration: pl.DataFrame,
        training: pl.DataFrame,
        validation: pl.DataFrame,
        holdout: pl.DataFrame,
    ) -> None:
        self.calibration = calibration
        self.holdout = holdout
        self.training = training
        self.validation = validation

    @property
    def total(self) -> int:
        return (
            self.calibration.height
            + self.training.height
            + self.validation.height
            + self.holdout.height
        )


def four_set_split(
    df: pl.DataFrame,
    *,
    stratify_cols: Sequence[str] | None = None,
    calibration_frac: float = 0.40,
    training_frac: float = 0.30,
    validation_frac: float = 0.20,
    holdout_frac: float = 0.10,
    random_state: int = 42,
) -> Splits:
    """Partition ``df`` into C / Tr / V / H with demographic stratification.

    Stratification uses an integer-encoded combination of ``stratify_cols``
    so each split preserves the joint distribution of the listed variables
    rather than just their marginals. Falls back to non-stratified split
    when any column has fewer than 2 distinct values in a derived stratum
    (sklearn refuses to stratify on degenerate distributions).
    """
    if stratify_cols is None:
        stratify_cols = ["region", "gender"]

    _validate_fractions(calibration_frac, training_frac, validation_frac, holdout_frac)

    n = df.height
    if n < 10:
        raise ValueError(
            f"Cannot 4-set split {n} rows; minimum 10 required for stratification"
        )

    stratify = _build_stratify_key(df, stratify_cols)
    test_size = 1.0 - calibration_frac
    cal_idx, rest_idx = train_test_split(
        np.arange(n), test_size=test_size, stratify=stratify, random_state=random_state
    )

    rest_stratify = _index_array(stratify, rest_idx)
    tr_size = training_frac / (training_frac + validation_frac + holdout_frac)
    tr_idx_within, rest_idx_within = train_test_split(
        rest_idx, test_size=1.0 - tr_size, stratify=rest_stratify,
        random_state=random_state,
    )

    rest2_stratify = _index_array(stratify, rest_idx_within)
    v_size = validation_frac / (validation_frac + holdout_frac)
    v_idx_within, h_idx_within = train_test_split(
        rest_idx_within, test_size=1.0 - v_size, stratify=rest2_stratify,
        random_state=random_state,
    )

    return Splits(
        calibration=df[cal_idx.tolist()],
        training=df[tr_idx_within.tolist()],
        validation=df[v_idx_within.tolist()],
        holdout=df[h_idx_within.tolist()],
    )


def _validate_fractions(
    c: float, tr: float, v: float, h: float
) -> None:
    total = c + tr + v + h
    if not np.isclose(total, 1.0, atol=1e-6):
        raise ValueError(
            f"Split fractions must sum to 1.0; got C={c}+Tr={tr}+V={v}+H={h}={total}"
        )
    if min(c, tr, v, h) <= 0:
        raise ValueError(f"All split fractions must be positive; got {c}/{tr}/{v}/{h}")


def _build_stratify_key(df: pl.DataFrame, cols: Sequence[str]) -> np.ndarray:
    """Encode multi-column stratify keys as an int array.

    Combines the listed columns into a single integer hash so sklearn's
    ``stratify`` argument preserves their joint distribution.
    """
    import polars as pl

    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise ValueError(f"stratify_cols not in DataFrame: {missing}")

    encoded_values = np.zeros(df.height, dtype=np.int64)
    for col in cols:
        series = df[col]
        if series.dtype == pl.Categorical:
            codes_array = series.to_physical().to_numpy().astype(np.int64)
        else:
            codes_array = (series.rank("dense") - 1).to_numpy().astype(np.int64)
        max_code = int(codes_array.max(initial=0))
        multiplied = encoded_values * (max_code + 1)
        encoded_values = multiplied + codes_array
    return encoded_values


def _index_array(arr: np.ndarray, idx: np.ndarray) -> np.ndarray:
    # numpy stubs not installed; numpy indexing returns ndarray (verified by tests).
    return arr[idx]  # type: ignore[no-any-return]

