"""5-layer numeric-leak defense (Phase D module 7).

The LLM module's core invariant — "LLM never produces numerics" — is enforced
by 5 defense layers per docs/METHODOLOGY.md § 4.4. Each layer catches a
different class of leak; together they form defense-in-depth.

| Layer | Where         | Catches                                  |
|-------|---------------|------------------------------------------|
| 1     | schema.py     | "$5", "70%", "3/5", "probability 0.8"   |
| 2     | schema.py     | free text where enum required            |
| 3     | defense.py    | subtle leaks ("vast majority")          |
| 4     | defense.py    | internal inconsistency (CoVe)           |
| 5     | defense.py    | aggregate distribution audit            |

Layers 1-2 are Pydantic validators (run on every response). Layers 3-5 are
post-hoc checks that run after the schema validates. In stub mode (no LLM
API key), layers 3-4 use rule-based checks; in live mode they use a 2nd
LLM call (constitutional critic) and chain-of-verification.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from uzys_synth_consumer.llm.schema import QualitativeResponse, TrialIntent

__all__ = [
    "DefenseFailureError",
    "DefenseLayerResult",
    "DefenseResult",
    "audit_population_distribution",
    "constitutional_critic_check",
    "cove_consistency_check",
    "run_all_defenses",
]


class DefenseFailureError(RuntimeError):
    """Raised when any defense layer detects a numeric leak.

    The LLM invariant (NORTH_STAR #1) requires that any leak — even in stub
    mode — aborts the qualitative evaluation. Returning a "failed" report
    silently would let numeric-leak outputs propagate downstream, violating
    the project's existence rationale (15/18 LLM-persona papers fail here).

    Raised by ``run_qualitative_evaluation`` after all layers have run so
    the caller (CLI) can route to ``_fail()`` with the structured detail.
    """

# Layer 3: subtle numeric leaks that pass the regex but imply a quantity.
_SUBTLE_LEAK_PATTERNS = [
    re.compile(r"vast\s+majority", re.IGNORECASE),
    re.compile(r"overwhelming\s+majority", re.IGNORECASE),
    re.compile(r"nine out of ten", re.IGNORECASE),
    re.compile(r"(almost|nearly)\s+(all|none|everyone|no one)", re.IGNORECASE),
    re.compile(r"(대다수|절대다수|대부분|거의 모든|열에 아홉)", re.IGNORECASE),
]


@dataclass(frozen=True)
class DefenseLayerResult:
    """One layer's outcome."""

    layer: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class DefenseResult:
    """Aggregate result of all 5 layers for one response."""

    response: QualitativeResponse
    layers: list[DefenseLayerResult]

    @property
    def all_passed(self) -> bool:
        return all(layer.passed for layer in self.layers)


def constitutional_critic_check(response: QualitativeResponse) -> DefenseLayerResult:
    """Layer 3: rule-based critic for subtle numeric implications.

    In live mode, this would be a 2nd LLM call asking "does this response
    contain any numeric value or quantity implication?". In stub mode, we
    use a curated regex set of known weasel-word patterns.
    """
    for field_name in ("comprehension", "problem_relevance", "perceived_value", "qualitative_reason"):
        text = getattr(response, field_name)
        for pattern in _SUBTLE_LEAK_PATTERNS:
            match = pattern.search(text)
            if match:
                return DefenseLayerResult(
                    layer="constitutional_critic",
                    passed=False,
                    detail=f"{field_name} implies quantity: {match.group()!r}",
                )
    return DefenseLayerResult(
        layer="constitutional_critic", passed=True, detail="no subtle leaks detected"
    )


def cove_consistency_check(response: QualitativeResponse) -> DefenseLayerResult:
    """Layer 4: Chain-of-Verification internal consistency.

    In live mode (Dhuliawala 2023, arxiv 2309.11495): draft → plan
    verification → answer independently → verified response.

    In stub mode: checks that trial_intent is consistent with the sentiment
    of qualitative_reason. A "would-definitely-try" with a reason full of
    negative language is suspicious.
    """
    reason_text = response.qualitative_reason.lower()
    has_negative = any(
        w in reason_text for w in
        ("not useful", "wouldn't", "would not", "disappointing", "poor", "cheap", "broken", "useless")
    )
    has_positive = any(
        w in reason_text for w in
        ("useful", "helpful", "valuable", "convenient", "appealing", "attractive", "innovative")
    )

    if (
        response.trial_intent in (TrialIntent.WOULD_DEFINITELY_TRY, TrialIntent.LEANING_TOWARD)
        and has_negative
        and not has_positive
    ):
        return DefenseLayerResult(
            layer="cove_consistency",
            passed=False,
            detail="positive trial_intent conflicts with negative qualitative_reason",
        )

    if (
        response.trial_intent in (TrialIntent.WOULD_NOT_TRY, TrialIntent.LEANING_AGAINST)
        and has_positive
        and not has_negative
    ):
        return DefenseLayerResult(
            layer="cove_consistency",
            passed=False,
            detail="negative trial_intent conflicts with positive qualitative_reason",
        )

    return DefenseLayerResult(
        layer="cove_consistency", passed=True, detail="intent-reason sentiment consistent"
    )


def audit_population_distribution(
    responses: list[QualitativeResponse],
    expected_p_signup: float,
    *,
    tolerance: float = 0.15,
) -> DefenseLayerResult:
    """Layer 5: aggregate distribution audit.

    The LLM's trial_intent distribution (mapped to coarse probabilities)
    must be roughly consistent with the statistical engine's P(signup).
    If the LLM collectively says 90% "would-definitely-try" but the model
    says P(signup)=0.20, the LLM is overriding the imposed choice in its
    narrative — that's the leak this layer catches.

    Tolerance: ``0.15`` (tightened from 0.30 in persona review F3). The old
    0.30 let P(stat)=0.22 vs implied=0.50 (delta=0.28) pass, which is too
    permissive — a 2x overstatement of intent is qualitatively misleading
    even if it doesn't reach 0.50 absolute. 0.15 keeps the audit meaningful
    for the 5 intent bands (which span 0.10 to 0.90 in 0.20 steps).
    """
    if not responses:
        return DefenseLayerResult(
            layer="population_audit", passed=True, detail="no responses to audit"
        )

    intent_weights = {
        TrialIntent.WOULD_DEFINITELY_TRY: 0.90,
        TrialIntent.LEANING_TOWARD: 0.65,
        TrialIntent.NEUTRAL: 0.50,
        TrialIntent.LEANING_AGAINST: 0.30,
        TrialIntent.WOULD_NOT_TRY: 0.10,
    }

    implied_p_signup = sum(
        intent_weights[r.trial_intent] for r in responses
    ) / len(responses)

    if abs(implied_p_signup - expected_p_signup) > tolerance:
        return DefenseLayerResult(
            layer="population_audit",
            passed=False,
            detail=(
                f"LLM implied P(signup)={implied_p_signup:.2f} vs "
                f"statistical P(signup)={expected_p_signup:.2f}; "
                f"delta {abs(implied_p_signup - expected_p_signup):.2f} > {tolerance}"
            ),
        )
    return DefenseLayerResult(
        layer="population_audit",
        passed=True,
        detail=f"implied {implied_p_signup:.2f} vs expected {expected_p_signup:.2f} within tolerance",
    )


def run_all_defenses(
    response: QualitativeResponse,
) -> DefenseResult:
    """Run layers 3-4 on one response. Layers 1-2 already ran in Pydantic.

    Layer 5 (population audit) runs at the report level, not per-response,
    so it's invoked separately by the orchestrator.
    """
    layers = [
        DefenseLayerResult(
            layer="regex_schema_validator",
            passed=True,
            detail="layers 1-2 passed during Pydantic validation",
        ),
        constitutional_critic_check(response),
        cove_consistency_check(response),
    ]
    return DefenseResult(response=response, layers=layers)
