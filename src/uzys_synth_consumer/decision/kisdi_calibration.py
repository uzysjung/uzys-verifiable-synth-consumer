"""KISDI-based calibration for the choice simulator (Phase 3 — north star).

Calibrates the binary adoption model's coefficients from real KISDI 2024
미디어패널 data, replacing the arbitrary defaults in simulator.py with
empirically estimated values.

This is the "calibrate once" step of the north star pipeline::

    KISDI real data → fit_binary_logit → calibrated coefficients
    → simulator uses real coefficients → synthetic responses approximate real

Data source: KISDI 미디어패널조사 2024 (p__d26001 = OTT 이용경험).
License: 공공누리 Type 2. Citation required.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl
from pydantic import BaseModel

__all__ = [
    "DOMAIN_REGISTRY",
    "CalibratedCoefficients",
    "calibrate_all_domains",
    "calibrate_from_kisdi",
]

#: KISDI age group codes → midpoint ages.
_AGE_MIDPOINTS: dict[str, int] = {
    "1": 9,
    "2": 15,
    "3": 25,
    "4": 35,
    "5": 45,
    "6": 55,
    "7": 65,
    "8": 75,
}

#: KISDI personal income band codes → midpoint KRW.
_INCOME_MIDPOINTS: dict[str, int] = {
    "1": 0,
    "2": 500_000,
    "3": 1_500_000,
    "4": 2_500_000,
    "5": 3_500_000,
    "6": 4_500_000,
    "7": 5_500_000,
    "8": 6_500_000,
}


class CalibratedCoefficients(BaseModel):
    """Real-world binary logit coefficients estimated from KISDI data."""

    intercept: float
    age: float
    age_squared: float
    log_income: float
    male: float
    pseudo_r_squared: float
    n_observations: int
    source: str = "KISDI 미디어패널조사 2024"


def calibrate_from_kisdi(
    panel_csv: str | Path,
    demo_csv: str | Path,
    year: str = "2024",
    adopt_col: str = "p__d26001",
    adopt_val: str = "1",
) -> CalibratedCoefficients:
    """Calibrate binary adoption coefficients from KISDI panel data.

    Args:
        panel_csv: Path to KISDI panel media-usage CSV (p__d26xxx variables).
        demo_csv: Path to extracted demographics CSV (pid, gender, age, income).
        year: Survey year to use (default 2024, most recent complete).

    Returns:
        :class:`CalibratedCoefficients` with empirically estimated values.
    """
    import statsmodels.api as sm

    panel = pl.read_csv(str(panel_csv), infer_schema_length=0)
    panel_yr = panel.filter(pl.col("YEAR") == year).with_columns(
        pl.col("OPID").cast(pl.Int64).alias("pid")
    )

    demo = pl.read_csv(str(demo_csv), infer_schema_length=0)
    demo = demo.with_columns(pl.col("pid").cast(pl.Int64))

    merged = panel_yr.join(demo, on="pid", how="inner")

    age = np.array(
        [_AGE_MIDPOINTS.get(str(v), 40) for v in merged["age"].to_list()],
        dtype=float,
    )
    income_raw = merged["p_income"].to_list()
    income = np.array(
        [_INCOME_MIDPOINTS.get(str(v), 3_000_000) for v in income_raw],
        dtype=float,
    )
    income = np.maximum(income, 1.0)
    male = (np.array(merged["gender"].to_list(), dtype=float) == 1.0).astype(float)
    ott_raw = merged[adopt_col].to_list()
    y = np.array([1 if str(v) == adopt_val else 0 for v in ott_raw], dtype=int)

    n = len(y)

    age_sq = age**2 / 100.0
    X = np.column_stack([np.ones(n), age, age_sq, np.log(income), male])
    model = sm.Logit(y, X)
    result = model.fit(disp=False, maxiter=200)

    return CalibratedCoefficients(
        intercept=float(result.params[0]),
        age=float(result.params[1]),
        age_squared=float(result.params[2]),
        log_income=float(result.params[3]),
        male=float(result.params[4]),
        pseudo_r_squared=float(result.prsquared),
        n_observations=n,
        source=f"KISDI 미디어패널조사 {year} ({adopt_col})",
    )


#: Registry of calibratable service domains.
DOMAIN_REGISTRY: dict[str, dict[str, str]] = {
    "ott": {
        "panel_file": "panel_media_usage.csv",
        "adopt_col": "p__d26001",
        "adopt_val": "1",
    },
    "ecommerce": {
        "panel_file": "panel_ecommerce.csv",
        "adopt_col": "p__i01021",
        "adopt_val": "1",
    },
    "fintech_payment": {
        "panel_file": "panel_ecommerce.csv",
        "adopt_col": "p__i02004",
        "adopt_val": "1",
    },
    "fintech_transfer": {
        "panel_file": "panel_ecommerce.csv",
        "adopt_col": "p__i02003",
        "adopt_val": "1",
    },
    "internet_banking": {
        "panel_file": "panel_ecommerce.csv",
        "adopt_col": "p__i02001",
        "adopt_val": "1",
    },
    "sns": {
        "panel_file": "panel_media_usage.csv",
        "adopt_col": "p__d11001",
        "adopt_val": "1",
    },
}


def calibrate_all_domains(
    data_dir: str | Path,
    year: str = "2024",
) -> dict[str, CalibratedCoefficients]:
    """Calibrate adoption coefficients for all registered KISDI domains."""
    data_dir = Path(data_dir)
    demo_path = data_dir / "demo_2024.csv"
    results: dict[str, CalibratedCoefficients] = {}

    for domain, spec in DOMAIN_REGISTRY.items():
        panel_path = data_dir / spec["panel_file"]
        if not panel_path.exists():
            continue
        try:
            coeffs = calibrate_from_kisdi(
                panel_path,
                demo_path,
                year=year,
                adopt_col=spec["adopt_col"],
                adopt_val=spec["adopt_val"],
            )
            results[domain] = coeffs
        except Exception as e:
            import warnings

            warnings.warn(
                f"Domain '{domain}' calibration failed: {e}",
                UserWarning,
                stacklevel=2,
            )
            continue

    return results
