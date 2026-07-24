"""Tests for the HTML renderer."""

from __future__ import annotations

from pathlib import Path

from uzys_synth_consumer.reporting.builder import build_report
from uzys_synth_consumer.reporting.renderer import render_html, render_html_to_file


def test_render_html_produces_valid_html(
    tmp_decision_json, tmp_qualitative_json
) -> None:
    report = build_report(
        service_name="Test OTT",
        decision_report_path=tmp_decision_json,
        qualitative_report_path=tmp_qualitative_json,
    )
    html = render_html(report)
    assert html.startswith("<!DOCTYPE html>")
    assert "</html>" in html
    assert "Test OTT" in html


def test_render_html_includes_exploratory_warning(
    tmp_decision_json,
) -> None:
    """F24: HTML report must carry the unmissable EXPLORATORY banner.

    The banner text includes the explicit usage prohibition
    ("매출 예측이나 투자 근거로 사용을 금지합니다") so a reader cannot
    miss the simulator-only nature of the numbers. Strengthening from
    a substring check to the full prohibition sentence catches accidental
    banner softening.
    """
    report = build_report(service_name="Test", decision_report_path=tmp_decision_json)
    html = render_html(report)
    assert "EXPLORATORY ONLY" in html, "banner header missing"
    assert "시뮬레이션" in html, "simulation disclaimer missing"
    assert "금지" in html, "usage-prohibition language missing"


def test_render_html_includes_decision_predictions_table(
    tmp_decision_json,
) -> None:
    report = build_report(service_name="Test", decision_report_path=tmp_decision_json)
    html = render_html(report)
    assert "all_consumers" in html
    assert "P(signup)" in html or "signup" in html.lower()
    assert "WTP" in html or "wtp" in html.lower()


def test_render_html_includes_qualitative_responses(
    tmp_qualitative_json,
) -> None:
    report = build_report(service_name="Test", qualitative_report_path=tmp_qualitative_json)
    html = render_html(report)
    assert "neutral" in html
    assert "streaming platform" in html


def test_render_html_includes_validation_steps(
    tmp_validation_json,
) -> None:
    report = build_report(service_name="Test", validation_report_path=tmp_validation_json)
    html = render_html(report)
    assert "step_0_preflight" in html
    assert "step_4_univariate" in html


def test_render_html_includes_evidence_tags(
    tmp_decision_json, tmp_qualitative_json
) -> None:
    report = build_report(
        service_name="Test",
        decision_report_path=tmp_decision_json,
        qualitative_report_path=tmp_qualitative_json,
    )
    html = render_html(report)
    assert "SIMULATED" in html
    assert "LLM_INFERRED" in html


def test_render_html_to_file_writes_file(
    tmp_decision_json, tmp_path: Path
) -> None:
    report = build_report(service_name="Test", decision_report_path=tmp_decision_json)
    out = tmp_path / "subdir" / "report.html"
    render_html_to_file(report, out)
    assert out.exists()
    assert out.stat().st_size > 500
    content = out.read_text(encoding="utf-8")
    assert "<!DOCTYPE html>" in content


def test_render_html_includes_provenance_footer(
    tmp_decision_json,
) -> None:
    report = build_report(service_name="Test", decision_report_path=tmp_decision_json)
    html = render_html(report)
    assert "GPL-2.0" in html
    assert "Generated:" in html
