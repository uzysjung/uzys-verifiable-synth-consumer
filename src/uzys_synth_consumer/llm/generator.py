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

from pydantic import BaseModel, ConfigDict, Field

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


class _LLMNarrative(BaseModel):
    """LLM structured output — narrative fields only.

    ``trial_intent`` and ``segment_label`` are owned by the statistical
    engine (Pattern 1), NOT the LLM. This model captures only the 4
    narrative fields. Layer 1 defense runs when ``QualitativeResponse``
    is constructed downstream.
    """

    model_config = ConfigDict(extra="forbid")

    comprehension: str = Field(..., min_length=10, max_length=500)
    problem_relevance: str = Field(..., min_length=10, max_length=500)
    perceived_value: str = Field(..., min_length=10, max_length=800)
    qualitative_reason: str = Field(..., min_length=20, max_length=1000)


_SYSTEM_PROMPT = """\
You are a consumer research analyst producing qualitative explanations
for synthetic consumer segments in the Korean internet services market.

## CRITICAL: No Numeric Values
You must NEVER include numeric values in any field. This is the project's
#1 invariant — violations abort the entire report.

Forbidden:
- Prices, currency: 원, KRW, $, €, ¥, £, 만원, 천원
- Percentages: %, 퍼센트, percent, 프로
- Probabilities, decimals: 0.xx, 확률, 가능성, p=
- Counts: 명, 개, 회, 건, 가구, 사용자, 구독자, 가입자
- Ratios, fractions: X/Y, 분의
- Multipliers: 배, x more/less
- Statistical notation: sigma, mu, alpha, beta, N=
- Approximated numbers: 약 N, 대략 N, 총 N, 평균 N
- Sino-Korean numerals with power suffixes: 이십만, 삼백, 오천

Use qualitative magnitude language instead: high, low, many, few, strong,
weak, significant, marginal, widespread, limited, broad, narrow.

## Context
You receive a service brief and a consumer segment with their
trial_intent (how inclined they are to try the service). The
trial_intent is determined by the statistical engine — you do NOT
choose it. Your job is to explain it qualitatively.

## Output
Produce exactly 4 fields as JSON:
- comprehension: What this service is, for this segment (10-500 chars)
- problem_relevance: What problem it solves for them (10-500 chars)
- perceived_value: How they perceive its value (10-800 chars)
- qualitative_reason: Why they have this trial_intent (20-1000 chars)
"""


def _build_user_prompt(
    service_brief: ServiceBrief,
    prediction: DecisionLayerPrediction,
    trial_intent: TrialIntent,
) -> str:
    """Build the user-facing prompt from service + segment context."""
    intent_description = {
        TrialIntent.WOULD_DEFINITELY_TRY: "would definitely try this service",
        TrialIntent.LEANING_TOWARD: "are leaning toward trying this service",
        TrialIntent.NEUTRAL: "are neutral about this service",
        TrialIntent.LEANING_AGAINST: "are leaning against trying this service",
        TrialIntent.WOULD_NOT_TRY: "would not try this service",
    }

    return (
        f"## Service\n"
        f"Name: {service_brief.service_name}\n"
        f"Category: {service_brief.service_category.value}\n"
        f"Description: {service_brief.description or 'Not specified'}\n\n"
        f"## Segment\n"
        f"Label: {prediction.segment_label}\n\n"
        f"These consumers {intent_description[trial_intent]}.\n\n"
        f"## Task\n"
        f"Explain WHY this segment feels this way. Write 4 qualitative fields.\n"
        f"Remember: NO numeric values of any kind. Use only qualitative language.\n"
    )


def _live_response(
    service_brief: ServiceBrief,
    prediction: DecisionLayerPrediction,
    provider: str,
    segment_consumer_sample: dict[str, Any] | None,
) -> QualitativeResponse:
    """Live LLM call via pydantic-ai.

    Uses the OpenAI-compatible API configured via environment variables
    ``OPENAI_API_KEY``, ``OPENAI_BASE_URL``, ``OPENAI_MODEL``. Supports
    GLM, GPT, and any provider that speaks the OpenAI Chat Completions
    protocol.

    The statistical engine owns ``trial_intent`` and ``segment_label``
    (Pattern 1). The LLM produces only the 4 narrative fields. Layer 1
    defense (``no_numeric_leak``) runs automatically when
    ``QualitativeResponse`` is constructed from the LLM output.
    """
    if provider != "openai":
        raise NotImplementedError(
            f"Live {provider} generator not yet implemented. "
            f"Use generator_mode='openai' or 'stub'."
        )

    from pydantic_ai import Agent
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.openai import OpenAIProvider

    trial_intent = _infer_trial_intent(prediction.p_signup)

    model = OpenAIChatModel(
        os.environ.get("OPENAI_MODEL", "gpt-4o"),
        provider=OpenAIProvider(
            base_url=os.environ.get("OPENAI_BASE_URL"),
            api_key=os.environ["OPENAI_API_KEY"],
        ),
    )

    agent: Agent[None, _LLMNarrative] = Agent(
        model,
        output_type=_LLMNarrative,
        system_prompt=_SYSTEM_PROMPT,
    )

    user_prompt = _build_user_prompt(service_brief, prediction, trial_intent)
    result = agent.run_sync(user_prompt)
    narrative = result.output

    return QualitativeResponse(
        segment_label=prediction.segment_label,
        trial_intent=trial_intent,
        comprehension=narrative.comprehension,
        problem_relevance=narrative.problem_relevance,
        perceived_value=narrative.perceived_value,
        qualitative_reason=narrative.qualitative_reason,
    )
