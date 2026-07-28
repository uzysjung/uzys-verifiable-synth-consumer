"""LLM module orchestrator (Phase D module 7).

Consumes the decision module's report and produces qualitative responses
for each segment, running the 5-layer defense on every response.

Pattern 1 (post-hoc rationalization): the statistical engine (module 6)
computes numeric choices first. This module generates qualitative
explanation checked against those numbers — the LLM never produces or
overrides the numerics.
"""

from __future__ import annotations

from uzys_synth_consumer.decision.schema import DecisionReport, ServiceBrief
from uzys_synth_consumer.llm.defense import (
    DefenseFailureError,
    DefenseLayerResult,
    DefenseResult,
    audit_population_distribution,
    run_all_defenses,
)
from uzys_synth_consumer.llm.generator import (
    generate_qualitative_response,
    resolve_generator_mode,
)
from uzys_synth_consumer.llm.schema import QualitativeReport, QualitativeResponse

__all__ = ["LLMReportBundle", "run_qualitative_evaluation"]


class LLMReportBundle:
    """Pairs the QualitativeReport with per-segment defense results.

    The defense results do not round-trip through JSON (they reference
    QualitativeResponse objects); this bundle keeps them in-memory for
    the CLI display layer to surface to the user.
    """

    __slots__ = ("defense_results", "population_audit", "report")

    def __init__(
        self,
        report: QualitativeReport,
        defense_results: list[DefenseResult],
        population_audit: DefenseLayerResult,
    ) -> None:
        self.report = report
        self.defense_results = defense_results
        self.population_audit = population_audit


def run_qualitative_evaluation(
    decision_report: DecisionReport,
    *,
    service_brief: ServiceBrief,
    generator_mode: str | None = None,
) -> LLMReportBundle:
    """Generate + defend qualitative responses for all segments.

    Args:
        decision_report: Output of module 6 (run_evaluation).
        service_brief: The ServiceBrief that drove the decision report.
        generator_mode: "stub" | "openai" | "anthropic" | None (auto).

    Returns:
        LLMReportBundle with the QualitativeReport + defense layer outcomes.

    Raises:
        DefenseFailureError: If any layer (constitutional critic, CoVe
            consistency, or population audit) detects a numeric leak.
            Per NORTH_STAR invariant #1, leaks must abort the report
            rather than return silently (persona finding F4).
    """
    resolved_mode = resolve_generator_mode(generator_mode)

    responses: list[QualitativeResponse] = []
    defense_results: list[DefenseResult] = []

    for prediction in decision_report.predictions:
        response = generate_qualitative_response(
            service_brief=service_brief,
            prediction=prediction,
            generator_mode=resolved_mode,
        )
        responses.append(response)
        defense_results.append(run_all_defenses(response))

    mean_p_signup = sum(p.p_signup for p in decision_report.predictions) / max(
        len(decision_report.predictions), 1
    )
    pop_audit = audit_population_distribution(responses, mean_p_signup)

    failed_layers: list[DefenseLayerResult] = [
        layer
        for result in defense_results
        for layer in result.layers
        if not layer.passed
    ]
    if not pop_audit.passed:
        failed_layers.append(pop_audit)

    if failed_layers:
        details = "; ".join(
            f"{layer.layer}: {layer.detail}" for layer in failed_layers
        )
        raise DefenseFailureError(
            f"5-layer numeric-leak defense failed on {len(failed_layers)} "
            f"layer(s): {details}"
        )

    report = QualitativeReport(
        service_name=decision_report.service_name,
        generator_mode=resolved_mode,
        defense_layers_applied=[
            "regex_schema_validator",
            "constitutional_critic",
            "cove_consistency",
            "population_audit",
        ],
        responses=responses,
    )

    return LLMReportBundle(
        report=report,
        defense_results=defense_results,
        population_audit=pop_audit,
    )
