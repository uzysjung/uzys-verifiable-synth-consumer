"""Reporting module (Phase D, module 8/8).

Owns the final artifact assembly: consumes all upstream module outputs
(validation, decision, qualitative) and renders a standalone HTML report
with provenance tags and EXPLORATORY warning per docs/METHODOLOGY.md § 5.
"""

from uzys_synth_consumer.reporting.builder import (
    ReportBuildError,
    build_report,
)
from uzys_synth_consumer.reporting.display import render_report_preview
from uzys_synth_consumer.reporting.renderer import (
    RenderError,
    render_html,
    render_html_to_file,
)
from uzys_synth_consumer.reporting.schema import (
    EvidenceLevel,
    EvidenceTag,
    ReportArtifact,
    ReportProvenance,
    ServiceEvaluationReport,
)

__all__ = [
    "EvidenceLevel",
    "EvidenceTag",
    "RenderError",
    "ReportArtifact",
    "ReportBuildError",
    "ReportProvenance",
    "ServiceEvaluationReport",
    "build_report",
    "render_html",
    "render_html_to_file",
    "render_report_preview",
]
