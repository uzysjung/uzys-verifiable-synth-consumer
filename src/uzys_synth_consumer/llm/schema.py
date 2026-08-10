"""Pydantic schemas for the LLM qualitative layer (Phase D module 7/8).

Per docs/METHODOLOGY.md § 1, the LLM owns qualitative explanation ONLY.
The 5 fields below are the entire output of the LLM module — no numeric
choice outputs (P signup, WTP, etc.) ever appear here. Those live in the
decision module (6) and are consumed downstream.

The ``no_numeric_leak`` field_validator is the project's #1 defense layer
(layer 1 of 5). It rejects any response field containing numeric values
that should be owned by the statistical engine: prices, percentages,
probabilities, counts, ratios.

References:
- METHODOLOGY.md § 4.3 (strict qualitative schema)
- A5 research digest (15/18 LLM-persona papers fail on numeric leakage)
"""

from __future__ import annotations

import re
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

__all__ = [
    "NUMERIC_LEAK_PATTERNS",
    "NumericLeakError",
    "QualitativeReport",
    "QualitativeResponse",
    "TrialIntent",
]


class TrialIntent(StrEnum):
    """5-level ordinal trial-intent scale (qualitative, NOT a probability).

    The LLM picks one of these labels — it never emits a numeric probability.
    Downstream code maps these to coarse probability ranges if needed, but
    the mapping is owned by the statistical engine, not the LLM.
    """

    WOULD_DEFINITELY_TRY = "would-definitely-try"
    LEANING_TOWARD = "leaning-toward"
    NEUTRAL = "neutral"
    LEANING_AGAINST = "leaning-against"
    WOULD_NOT_TRY = "would-not-try"


# Layer 1: Regex patterns that catch numeric values the LLM must not emit.
# Each pattern targets a specific numeric-leak class from the A5 literature.
#
# Korean number-word coverage (F2): Sino-Korean numerals (일이삼사오육칠팔구
# for 1-9, 십백천만억조 for 10/100/1000/10000/10^8/10^12) combine into
# multi-digit values (이십=20, 백이십=120, 삼만=30000). Patterns below
# REQUIRE at least one power-of-10 character (십/백/천/만/억/조) so common
# single-char homographs like 이 (this), 삼 (ginseng), 오 (five/coming)
# don't false-positive. Unit suffix list excludes 세/인/배 which collide
# with 세그먼트/인터넷/배달.
_KOREAN_DIGITS = "일이삼사오육칠팔구"
_KOREAN_POWERS = "십백천만억조"
_KR_NUM_SEQ = rf"(?:[{_KOREAN_DIGITS}]*[{_KOREAN_POWERS}][{_KOREAN_DIGITS}]*)+"
_KR_FRACTION_NUMERATOR = rf"(?:\d+|[{_KOREAN_DIGITS}]+|{_KR_NUM_SEQ})"
_KR_FRACTION_DENOMINATOR = rf"(?:\d+|[{_KOREAN_DIGITS}{_KOREAN_POWERS}]+)"

_STATISTICAL_NOTATION_PATTERN = re.compile(
    r"(?:sigma|σ|\bmu\b|μ|alpha|α|beta|β|\bn\b|\bN\b)\s*[=:]\s*\d+",  # noqa: RUF001
    re.IGNORECASE,
)


NUMERIC_LEAK_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "currency",
        re.compile(
            r"[$€¥£]\s*\d|"
            r"\d[\d,.]*\s*(원|달러|KRW|USD|JPY|EUR|GBP|만원|천원|억원|조원)|"
            rf"{_KR_NUM_SEQ}\s*(?:만원|천원|억원|조원|원|달러|위안|엔)",
            re.IGNORECASE,
        ),
    ),
    (
        "korean_count",
        re.compile(
            rf"(?:수)?{_KR_NUM_SEQ}\s*(?:명|개|번|회|건|가구|가지|계좌|사람|사용자|구독자|가입자|명의)"
        ),
    ),
    (
        "korean_fraction",
        re.compile(
            rf"{_KR_FRACTION_NUMERATOR}\s*분\s*의\s*{_KR_FRACTION_DENOMINATOR}"
        ),
    ),
    (
        "percentage",
        re.compile(
            r"\d[\d,.]*\s*(?:%|퍼센트|percent|프로|퍼센트는)|"
            rf"{_KR_NUM_SEQ}\s*(?:퍼센트|프로|프로는)",
            re.IGNORECASE,
        ),
    ),
    (
        "probability",
        re.compile(
            r"(probability|prob|확률|가능성|p\s*[=:])\s*0?\.\d+|"
            r"\b0?\.\d+\s*(probability|확률|가능성)",
            re.IGNORECASE,
        ),
    ),
    (
        "fraction_ratio",
        re.compile(
            r"\d+\s*/\s*\d+|"
            r"\d+\s*(out of|중|명 중|개 중)\s*\d+",
            re.IGNORECASE,
        ),
    ),
    (
        "count_with_unit",
        re.compile(
            r"\d[\d,.]*\s*(명|개|번|회|건|가구|가지|계좌|사람|사용자|구독자|가입자|명의)"
        ),
    ),
    (
        "multiplier",
        re.compile(r"\d[\d.]*\s*(배|x\s*(?:more|less|higher|lower|bigger|smaller))"),
    ),
    (
        "approximated_number",
        re.compile(
            r"(약|대략|총|평균|모두|approximately|about|around|roughly|total|average)\s+\d{2,}",
            re.IGNORECASE,
        ),
    ),
    (
        "bare_decimal",
        re.compile(r"(?<![a-zA-Z])\d+\.\d+(?![a-zA-Z])"),
    ),
    (
        "statistical_notation",
        _STATISTICAL_NOTATION_PATTERN,
    ),
]


class NumericLeakError(ValueError):
    """Raised when a qualitative field contains a forbidden numeric value."""


def _check_numeric_leak(value: str, field_name: str) -> str:
    """Layer 1 defense: reject text containing numeric values.

    Iterates all patterns; the first match names the leak class in the error
    message so the LLM retry loop knows what to fix.
    """
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be str, got {type(value).__name__}")
    for leak_class, pattern in NUMERIC_LEAK_PATTERNS:
        match = pattern.search(value)
        if match:
            raise NumericLeakError(
                f"Numeric leak in {field_name!r} ({leak_class}): matched {match.group()!r}"
            )
    return value


class QualitativeResponse(BaseModel):
    """The LLM's entire output — 5 qualitative fields, zero numerics.

    Schema provenance: docs/METHODOLOGY.md § 4.3. Every field is validated
    by ``no_numeric_leak`` (layer 1 of the 5-layer defense). Layers 2-5
    live in ``defense.py`` and run after this schema validates.
    """

    model_config = ConfigDict(extra="forbid")

    segment_label: str = Field(..., min_length=1)
    comprehension: str = Field(..., min_length=10, max_length=500)
    problem_relevance: str = Field(..., min_length=10, max_length=500)
    perceived_value: str = Field(..., min_length=10, max_length=800)
    trial_intent: TrialIntent
    qualitative_reason: str = Field(..., min_length=20, max_length=1000)

    @field_validator("comprehension", "problem_relevance", "perceived_value",
                     "qualitative_reason")
    @classmethod
    def no_numeric_leak(cls, v: str, info: ValidationInfo) -> str:
        return _check_numeric_leak(v, info.field_name or "unknown")


class QualitativeReport(BaseModel):
    """Top-level LLM module artifact — one response per segment."""

    model_config = ConfigDict(extra="forbid")

    service_name: str
    generator_mode: str  # "stub" | "openai" | "anthropic" | ...
    defense_layers_applied: list[str]
    responses: list[QualitativeResponse] = Field(..., min_length=1)
    schema_version: str = "0.1.0"
