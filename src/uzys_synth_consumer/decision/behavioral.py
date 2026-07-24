"""Behavioral variable encoding for the choice model (Phase 3).

Encodes the 9 NIA canonical behavioral variables into numeric covariates
for the utility function and the estimator's design matrix. The encoding
is shared between ``simulator.py`` (data generation) and ``estimator.py``
(coefficient recovery) — if the two diverge, logit recovery silently
fails because the design matrix no longer matches the data-generating
process.

Encoding rules (see ``config/variable_harmonization.yaml`` for source vars):

- **Binary** (``internet_at_home``, ``digital_edu_demand_basic``):
  ``"yes"`` → 1.0, ``"no"`` → 0.0.
- **3-level ordinal** (``internet_recency``):
  ``within_month`` → 2.0, ``over_month`` → 1.0, ``never`` → 0.0
  (higher = more digitally engaged).
- **4-level ordinal** (``media_content_use_pc``, ``media_content_use_mobile``):
  ``never`` → 0.0 … ``often`` → 3.0 (monotonic Likert).
- **4-level ordinal** (``digital_edu_awareness``):
  ``never_heard`` → 0.0 … ``participated`` → 3.0
  (higher = more digitally literate).
- **Numeric days/month** (``pc_use_days_per_month`` etc.):
  raw value / 31.0, clamped to ``[0, 1]``.

Missing or unrecognised values always encode as ``0.0`` (neutral
contribution). This matches the contract that behavioral vars are
``required: false`` in the canonical schema — downstream code must
handle their absence gracefully.
"""

from __future__ import annotations

__all__ = [
    "BEHAVIORAL_VAR_NAMES",
    "encode_behavioral",
]

#: The 9 NIA behavioral canonical variable names, in fixed column order.
#: Both the simulator's ``_utility()`` and the estimator's design matrix
#: iterate in this order so column alignment is guaranteed.
BEHAVIORAL_VAR_NAMES: tuple[str, ...] = (
    "internet_at_home",
    "internet_recency",
    "pc_use_days_per_month",
    "smartphone_use_days_per_month",
    "tablet_use_days_per_month",
    "media_content_use_pc",
    "media_content_use_mobile",
    "digital_edu_awareness",
    "digital_edu_demand_basic",
)

_BINARY_MAPS: dict[str, dict[str, float]] = {
    "internet_at_home": {"yes": 1.0, "no": 0.0},
    "digital_edu_demand_basic": {"yes": 1.0, "no": 0.0},
}

_ORDINAL_MAPS: dict[str, dict[str, float]] = {
    "internet_recency": {
        "within_month": 2.0,
        "over_month": 1.0,
        "never": 0.0,
    },
    "media_content_use_pc": {
        "never": 0.0,
        "rarely": 1.0,
        "sometimes": 2.0,
        "often": 3.0,
    },
    "media_content_use_mobile": {
        "never": 0.0,
        "rarely": 1.0,
        "sometimes": 2.0,
        "often": 3.0,
    },
    "digital_edu_awareness": {
        "participated": 3.0,
        "aware_no_participation": 2.0,
        "heard_vaguely": 1.0,
        "never_heard": 0.0,
    },
}

_NUMERIC_NORMALIZED: frozenset[str] = frozenset(
    {
        "pc_use_days_per_month",
        "smartphone_use_days_per_month",
        "tablet_use_days_per_month",
    }
)


def encode_behavioral(consumer: dict[str, object]) -> dict[str, float]:
    """Encode the 9 behavioral vars of one consumer into float covariates.

    Returns a dict keyed by :data:`BEHAVIORAL_VAR_NAMES`. Missing or
    unrecognised values are ``0.0`` so the utility contribution is neutral
    when a population lacks behavioral columns (backward-compatible with
    demographics-only populations).
    """
    result: dict[str, float] = {}
    for name in BEHAVIORAL_VAR_NAMES:
        raw = consumer.get(name)
        if raw is None:
            result[name] = 0.0
        elif name in _BINARY_MAPS:
            result[name] = _BINARY_MAPS[name].get(str(raw), 0.0)
        elif name in _ORDINAL_MAPS:
            result[name] = _ORDINAL_MAPS[name].get(str(raw), 0.0)
        elif name in _NUMERIC_NORMALIZED:
            result[name] = _encode_days(raw)
        else:  # pragma: no cover — exhaustive over BEHAVIORAL_VAR_NAMES
            result[name] = 0.0
    return result


def _encode_days(raw: object) -> float:
    """Normalize a days-per-month value to [0, 1]."""
    if isinstance(raw, (int, float)):
        days = float(raw)
    elif isinstance(raw, str):
        try:
            days = float(raw)
        except ValueError:
            return 0.0
    else:
        return 0.0
    if days <= 0.0:
        return 0.0
    if days >= 31.0:
        return 1.0
    return days / 31.0
