"""Tests for the decision-layer orchestrator (report.py)."""

from __future__ import annotations

import polars as pl
import pytest

from uzys_synth_consumer.decision.report import run_evaluation
from uzys_synth_consumer.decision.schema import (
    DecisionReport,
    EvidenceProvenance,
    ServiceBrief,
)


def test_run_evaluation_returns_report(
    small_population: pl.DataFrame,
    small_service_brief: ServiceBrief,
) -> None:
    report = run_evaluation(small_population, small_service_brief)
    assert isinstance(report, DecisionReport)
    assert len(report.predictions) >= 1
    assert report.service_name == "Test OTT"


def test_run_evaluation_always_tags_exploratory(
    small_population: pl.DataFrame,
    small_service_brief: ServiceBrief,
) -> None:
    """No RP data → EXPLORATORY provenance per A9 § F criterion 1."""
    report = run_evaluation(small_population, small_service_brief)
    assert report.overall_provenance is EvidenceProvenance.EXPLORATORY
    for pred in report.predictions:
        assert pred.model_provenance is EvidenceProvenance.EXPLORATORY


def test_run_evaluation_p_paid_is_consistent(
    small_population: pl.DataFrame,
    small_service_brief: ServiceBrief,
) -> None:
    """p_paid = p_signup * p_paid_given_signup for every prediction."""
    report = run_evaluation(small_population, small_service_brief)
    for pred in report.predictions:
        expected = pred.p_signup * pred.p_paid_given_signup
        assert pred.p_paid == pytest.approx(expected, abs=1e-6)


def test_run_evaluation_wtp_positive_when_data_identifies(
    small_population: pl.DataFrame,
    small_service_brief: ServiceBrief,
) -> None:
    """With price + feature variation, WTP for feature should be positive."""
    report = run_evaluation(small_population, small_service_brief)
    pred = report.predictions[0]
    if pred.wtp_point_krw is not None:
        assert pred.wtp_point_krw > 0


def test_run_evaluation_handles_empty_segment(
    small_population: pl.DataFrame,
    small_service_brief: ServiceBrief,
) -> None:
    """Segment filter that matches nobody → INSUFFICIENT_EVIDENCE prediction."""
    from uzys_synth_consumer.decision.schema import SegmentFilter

    brief = small_service_brief.model_copy(
        update={"target_segments": [SegmentFilter(age_min=200, age_max=300)]}
    )
    report = run_evaluation(small_population, brief)
    pred = report.predictions[0]
    assert pred.model_provenance is EvidenceProvenance.INSUFFICIENT_EVIDENCE
    assert pred.n_consumers == 0


def test_run_evaluation_json_serializable(
    small_population: pl.DataFrame,
    small_service_brief: ServiceBrief,
) -> None:
    """Report must round-trip through JSON for the CLI --output flag."""
    report = run_evaluation(small_population, small_service_brief)
    json_str = report.model_dump_json()
    restored = DecisionReport.model_validate_json(json_str)
    assert restored.service_name == report.service_name
    assert len(restored.predictions) == len(report.predictions)


def test_decision_report_json_preserves_exploratory_tag(
    small_population: pl.DataFrame,
    small_service_brief: ServiceBrief,
) -> None:
    """F24: JSON serialization must preserve EXPLORATORY provenance.

    Downstream modules (LLM module 7, reporting module 8) read this JSON
    and rely on overall_provenance == EXPLORATORY to render the warning.
    If serialization ever silently stripped or downgraded the tag, those
    modules would lose their fail-safe signal. Round-trip + raw-string
    inspection both lock the invariant.
    """
    import json

    report = run_evaluation(small_population, small_service_brief)
    json_str = report.model_dump_json()
    raw = json.loads(json_str)

    assert raw["overall_provenance"] == "exploratory", (
        f"raw JSON lost EXPLORATORY tag: got {raw['overall_provenance']!r}"
    )
    for pred_raw in raw["predictions"]:
        assert pred_raw["model_provenance"] == "exploratory", (
            f"prediction lost EXPLORATORY tag: got {pred_raw['model_provenance']!r}"
        )

    restored = DecisionReport.model_validate_json(json_str)
    assert restored.overall_provenance is EvidenceProvenance.EXPLORATORY
    for pred in restored.predictions:
        assert pred.model_provenance is EvidenceProvenance.EXPLORATORY
