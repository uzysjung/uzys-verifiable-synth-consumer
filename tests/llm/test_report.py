"""Tests for the LLM orchestrator (report.py)."""

from __future__ import annotations

from uzys_synth_consumer.llm.report import run_qualitative_evaluation


def test_run_qualitative_evaluation_returns_bundle(
    test_decision_report,
    test_service_brief,
) -> None:
    bundle = run_qualitative_evaluation(
        test_decision_report, service_brief=test_service_brief, generator_mode="stub"
    )
    assert bundle.report.service_name == "Test OTT"
    assert len(bundle.report.responses) == 1
    assert bundle.report.generator_mode == "stub"


def test_run_qualitative_evaluation_defense_layers_all_pass(
    test_decision_report,
    test_service_brief,
) -> None:
    bundle = run_qualitative_evaluation(
        test_decision_report, service_brief=test_service_brief, generator_mode="stub"
    )
    for dr in bundle.defense_results:
        assert dr.all_passed, f"Defense failed: {dr.layers}"


def test_run_qualitative_evaluation_population_audit_passes(
    test_decision_report,
    test_service_brief,
) -> None:
    """Stub maps P(signup) to matching trial_intent → audit passes."""
    bundle = run_qualitative_evaluation(
        test_decision_report, service_brief=test_service_brief, generator_mode="stub"
    )
    assert bundle.population_audit.passed, bundle.population_audit.detail


def test_run_qualitative_evaluation_report_json_serializable(
    test_decision_report,
    test_service_brief,
) -> None:
    bundle = run_qualitative_evaluation(
        test_decision_report, service_brief=test_service_brief, generator_mode="stub"
    )
    json_str = bundle.report.model_dump_json()
    assert '"service_name"' in json_str
    assert '"responses"' in json_str


def test_run_qualitative_evaluation_handles_multiple_segments(
    test_service_brief,
) -> None:
    """Multiple predictions → multiple responses, each defended."""
    from uzys_synth_consumer.decision.schema import (
        DecisionLayerPrediction,
        DecisionReport,
        EvidenceProvenance,
    )

    report = DecisionReport(
        service_name="Multi-Segment Test",
        base_price_krw=9900,
        overall_provenance=EvidenceProvenance.EXPLORATORY,
        predictions=[
            DecisionLayerPrediction(
                segment_label="young",
                n_consumers=300,
                p_signup=0.30,
                p_paid_given_signup=0.40,
                p_paid=0.12,
                model_name="test",
                model_version="0",
                model_provenance=EvidenceProvenance.EXPLORATORY,
            ),
            DecisionLayerPrediction(
                segment_label="old",
                n_consumers=300,
                p_signup=0.10,
                p_paid_given_signup=0.30,
                p_paid=0.03,
                model_name="test",
                model_version="0",
                model_provenance=EvidenceProvenance.EXPLORATORY,
            ),
        ],
        simulator_seed=42,
    )
    bundle = run_qualitative_evaluation(
        report, service_brief=test_service_brief, generator_mode="stub"
    )
    assert len(bundle.report.responses) == 2
    labels = {r.segment_label for r in bundle.report.responses}
    assert labels == {"young", "old"}
