"""Tests for the report builder."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from uzys_synth_consumer.reporting.builder import ReportBuildError, build_report
from uzys_synth_consumer.reporting.schema import EvidenceLevel, EvidenceTag


def test_build_report_assembles_all_three_artifacts(
    tmp_validation_json, tmp_decision_json, tmp_qualitative_json
) -> None:
    report = build_report(
        service_name="Test OTT",
        validation_report_path=tmp_validation_json,
        decision_report_path=tmp_decision_json,
        qualitative_report_path=tmp_qualitative_json,
    )
    assert report.service_name == "Test OTT"
    assert len(report.artifacts) == 3
    types = {a.artifact_type for a in report.artifacts}
    assert types == {"validation", "decision", "qualitative"}


def test_build_report_assigns_correct_evidence_tags(
    tmp_validation_json, tmp_decision_json, tmp_qualitative_json
) -> None:
    report = build_report(
        service_name="Test",
        validation_report_path=tmp_validation_json,
        decision_report_path=tmp_decision_json,
        qualitative_report_path=tmp_qualitative_json,
    )
    tags = {a.artifact_type: a.evidence_tag for a in report.artifacts}
    assert tags["validation"] is EvidenceTag.SIMULATED
    assert tags["decision"] is EvidenceTag.SIMULATED
    assert tags["qualitative"] is EvidenceTag.LLM_INFERRED


def test_build_report_works_with_partial_artifacts(tmp_decision_json) -> None:
    report = build_report(
        service_name="Test",
        decision_report_path=tmp_decision_json,
    )
    assert len(report.artifacts) == 1
    assert report.artifacts[0].artifact_type == "decision"


def test_build_report_rejects_no_artifacts() -> None:
    with pytest.raises(ReportBuildError, match="At least one"):
        build_report(service_name="Test")


def test_build_report_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ReportBuildError, match=r"not found"):
        build_report(
            service_name="Test",
            decision_report_path=tmp_path / "nonexistent.json",
        )


def test_build_report_provenance_has_exploratory_level(
    tmp_decision_json,
) -> None:
    report = build_report(
        service_name="Test",
        decision_report_path=tmp_decision_json,
        evidence_level=EvidenceLevel.EXPLORATORY_ONLY,
    )
    assert report.provenance.evidence_level is EvidenceLevel.EXPLORATORY_ONLY


def test_build_report_defaults_to_exploratory_only(tmp_decision_json) -> None:
    """F24: omitting evidence_level must default to EXPLORATORY_ONLY.

    The default is the project's existence-rationale invariant
    (NORTH_STAR #3): no simulator output may be promoted past EXPLORATORY
    without real RP data, which doesn't exist yet. Locking the default
    catches accidental API drift to a more permissive level.
    """
    report = build_report(
        service_name="Test",
        decision_report_path=tmp_decision_json,
    )
    assert report.provenance.evidence_level is EvidenceLevel.EXPLORATORY_ONLY


def test_build_report_rejects_validated_evidence_level(
    tmp_decision_json,
) -> None:
    """F24: VALIDATED_* levels must be structurally unreachable.

    The EvidenceLevel enum deliberately omits VALIDATED_* values so
    Pydantic rejects them at parse time. This blocks the failure mode
    where a downstream tool calls build_report(evidence_level="VALIDATED")
    to bypass the simulator-only nature of current outputs.
    """
    with pytest.raises((ValidationError, ValueError)) as exc_info:
        build_report(
            service_name="Test",
            decision_report_path=tmp_decision_json,
            evidence_level="VALIDATED_FULL",  # type: ignore[arg-type]
        )
    assert "VALIDATED_FULL" in str(exc_info.value)
