"""HTML renderer — renders ServiceEvaluationReport to standalone HTML.

Uses jinja2 with the bundled template at templates/report.html.j2.
Output is a self-contained HTML file with inline CSS (no external deps).
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from jinja2 import Environment, FileSystemLoader, select_autoescape

if TYPE_CHECKING:
    from uzys_synth_consumer.reporting.schema import ServiceEvaluationReport

__all__ = ["RenderError", "render_html"]

_TEMPLATE_DIR = Path(__file__).parent / "templates"

_ARTIFACT_TITLES = {
    "validation": "합성 모집단 검증",
    "decision": "선택 모델 예측",
    "qualitative": "정성 평가",
}


class RenderError(RuntimeError):
    """Raised when the HTML template cannot be found or rendered."""


def render_html(report: ServiceEvaluationReport) -> str:
    """Render the report to a standalone HTML string.

    The output includes inline CSS and requires no external files,
    JavaScript, or network access. Safe to email or archive.
    """
    if not _TEMPLATE_DIR.exists():
        raise RenderError(f"Template directory not found: {_TEMPLATE_DIR}")

    env = Environment(
        loader=FileSystemLoader(str(_TEMPLATE_DIR)),
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )

    template = env.get_template("report.html.j2")

    artifact_raw = {}
    for artifact in report.artifacts:
        import json
        try:
            artifact_raw[artifact.artifact_type] = json.loads(artifact.raw_json)
        except json.JSONDecodeError:
            artifact_raw[artifact.artifact_type] = {}

    html = template.render(
        service_name=report.service_name,
        provenance=report.provenance,
        artifacts=report.artifacts,
        artifact_titles=_ARTIFACT_TITLES,
        artifact_raw=artifact_raw,
        schema_version=report.schema_version,
    )
    return html


def render_html_to_file(report: ServiceEvaluationReport, output_path: Path) -> None:
    """Render and write to ``output_path``. Creates parent dirs if needed."""
    html = render_html(report)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")
