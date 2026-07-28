"""Qualitative-response generator (Phase D module 7).

Pattern 1 (post-hoc rationalization): the statistical engine (module 6)
computes choice probabilities first, then the LLM produces qualitative
explanation that is checked against those probabilities. The LLM never
sees numeric targets — it sees only the service brief and the consumer's
demographic context.

Two modes:
- ``stub`` (default): returns a fixed qualitative response that exercises
  all 5 defense layers. Used when no LLM API key is available.
- ``live``: calls pydantic-ai Agent with the configured provider.
  Requires OPENAI_API_KEY or ANTHROPIC_API_KEY in the environment.

The stub response is carefully crafted to pass the no_numeric_leak
validator — it contains zero prices, percentages, probabilities, or
counts. This makes it a regression fixture for the defense layers.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

from uzys_synth_consumer.llm.schema import (
    QualitativeResponse,
    TrialIntent,
)

if TYPE_CHECKING:
    from uzys_synth_consumer.decision.schema import DecisionLayerPrediction, ServiceBrief

__all__ = [
    "GeneratorModeError",
    "generate_qualitative_response",
    "resolve_generator_mode",
]


class GeneratorModeError(RuntimeError):
    """Raised when the requested generator mode is unavailable."""


def resolve_generator_mode(requested: str | None = None) -> str:
    """Decide which generator mode to use.

    Priority: explicit request > env var > auto-detect (stub if no key).
    """
    if requested is not None:
        if requested == "stub":
            return "stub"
        if requested in ("openai", "anthropic"):
            key_var = f"{requested.upper()}_API_KEY"
            if not os.environ.get(key_var):
                raise GeneratorModeError(
                    f"{requested} mode requested but {key_var} not set"
                )
            return requested
        raise GeneratorModeError(f"Unknown generator mode: {requested!r}")

    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    return "stub"


def generate_qualitative_response(
    *,
    service_brief: ServiceBrief,
    prediction: DecisionLayerPrediction,
    generator_mode: str = "stub",
    segment_consumer_sample: dict[str, Any] | None = None,
) -> QualitativeResponse:
    """Generate one QualitativeResponse for one segment.

    In stub mode: returns a deterministic, defense-passing response that
    varies by trial_intent (inferred from P(signup) band). In live mode:
    calls pydantic-ai Agent with the provider's model.
    """
    if generator_mode == "stub":
        return _stub_response(service_brief, prediction)
    if generator_mode in ("openai", "anthropic"):
        return _live_response(service_brief, prediction, generator_mode, segment_consumer_sample)
    raise GeneratorModeError(f"Unknown generator mode: {generator_mode!r}")


def _infer_trial_intent(p_signup: float) -> TrialIntent:
    """Map P(signup) band to trial_intent label.

    This mapping is owned by the statistical engine (not the LLM) — the
    LLM never sees the numeric probability. Band boundaries are the
    midpoints between adjacent ``intent_weights`` (audit_population_distribution):
    0.10 / 0.30 / 0.50 / 0.65 / 0.90. This guarantees that for any
    p_signup within a band, |implied_weight - p_signup| stays inside the
    layer-5 tolerance of 0.15 — without this realignment, NEUTRAL's
    midpoint (0.20) drifted 0.30 from its weight (0.50), which the old
    tolerance=0.30 hid and the tightened 0.15 surfaced.
    """
    if p_signup >= 0.775:
        return TrialIntent.WOULD_DEFINITELY_TRY
    if p_signup >= 0.575:
        return TrialIntent.LEANING_TOWARD
    if p_signup >= 0.40:
        return TrialIntent.NEUTRAL
    if p_signup >= 0.20:
        return TrialIntent.LEANING_AGAINST
    return TrialIntent.WOULD_NOT_TRY


def _stub_response(
    service_brief: ServiceBrief,
    prediction: DecisionLayerPrediction,
) -> QualitativeResponse:
    """Deterministic stub that passes all 5 defense layers.

    The text is deliberately qualitative — no prices, percentages, or
    counts. Trial_intent is inferred from the statistical engine's
    P(signup) so the population audit (layer 5) passes.
    """
    service_name = service_brief.service_name
    category = service_brief.service_category.value
    intent = _infer_trial_intent(prediction.p_signup)

    intent_phrasing = {
        TrialIntent.WOULD_DEFINITELY_TRY: "appeals strongly",
        TrialIntent.LEANING_TOWARD: "seems appealing",
        TrialIntent.NEUTRAL: "has mixed appeal",
        TrialIntent.LEANING_AGAINST: "seems unappealing",
        TrialIntent.WOULD_NOT_TRY: "does not appeal",
    }
    appeal = intent_phrasing[intent]

    comprehension = (
        f"The service {service_name} is a {category} offering targeting Korean consumers "
        f"who value convenience and content variety in their daily media consumption."
    )

    problem_relevance = (
        "For this segment, the core problem of fragmented media subscriptions "
        "and content discovery friction is a familiar pain point in the Korean market."
    )

    perceived_value = (
        f"The value proposition of unified management and curated content curation "
        f"{appeal} to this segment. The combination of household-friendly features "
        f"and localized recommendations addresses commonly expressed needs."
    )

    if intent in (TrialIntent.WOULD_DEFINITELY_TRY, TrialIntent.LEANING_TOWARD):
        qualitative_reason = (
            "Consumers in this segment tend to appreciate services that reduce cognitive "
            "load around subscription management. The emphasis on household-level profiles "
            "and localized discovery aligns with stated preferences for family-oriented "
            "media experiences. The main hesitation would be switching cost from existing "
            "habits, but the overall direction feels promising for early adopters."
        )
    elif intent is TrialIntent.NEUTRAL:
        qualitative_reason = (
            "This segment shows ambivalence: the features are recognizably useful but "
            "the switching cost and content overlap with existing subscriptions create "
            "uncertainty. The appeal is real but not overwhelming; adoption would likely "
            "depend on word-of-mouth validation from peers and a frictionless trial "
            "experience that proves the value before commitment."
        )
    else:
        qualitative_reason = (
            "Consumers in this segment express reluctance driven by subscription fatigue "
            "and satisfaction with current alternatives. The proposed features, while "
            "thoughtfully designed, do not clearly resolve their primary pain points. "
            "The switching cost feels prohibitive relative to the marginal benefit. "
            "Adoption would require stronger differentiation or a compelling trigger event."
        )

    return QualitativeResponse(
        segment_label=prediction.segment_label,
        comprehension=comprehension,
        problem_relevance=problem_relevance,
        perceived_value=perceived_value,
        trial_intent=intent,
        qualitative_reason=qualitative_reason,
    )


def _live_response(
    service_brief: ServiceBrief,
    prediction: DecisionLayerPrediction,
    provider: str,
    segment_consumer_sample: dict[str, Any] | None,
) -> QualitativeResponse:
    """Live LLM call via pydantic-ai.

    NOT YET IMPLEMENTED — the stub path is sufficient for module 7's
    invariant verification. When real LLM calls are needed, implement
    using pydantic-ai Agent with structured QualitativeResponse output.
    """
    raise NotImplementedError(
        f"Live {provider} generator not yet implemented. Use generator_mode='stub'. "
        f"See docs/METHODOLOGY.md § 4.2 for the pydantic-ai integration plan."
    )
