"""Rich CLI preview for the reporting module."""

from __future__ import annotations

from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from uzys_synth_consumer.reporting.schema import ServiceEvaluationReport

__all__ = ["render_report_preview"]


def render_report_preview(report: ServiceEvaluationReport) -> Panel:
    """One-screen preview of the assembled report before HTML rendering."""
    header = _render_header(report)
    artifacts = _render_artifacts(report)

    from rich.console import Group

    return Panel.fit(
        Group(header, Text(""), artifacts),
        title=f"Report Preview: {report.service_name}",
        title_align="left",
        border_style="blue",
    )


def _render_header(report: ServiceEvaluationReport) -> Text:
    parts: list[tuple[str, str]] = [
        ("service", "bold cyan"),
        (f"  {report.service_name}", "white"),
        ("    evidence", "bold cyan"),
        (f"  {report.provenance.evidence_level}", "yellow"),
    ]
    if report.provenance.n_eff is not None:
        parts.extend([
            ("    n_eff", "bold cyan"),
            (f"  {report.provenance.n_eff:,.0f}", "white"),
        ])
    return Text.assemble(*parts)


def _render_artifacts(report: ServiceEvaluationReport) -> Table:
    table = Table(show_header=True, show_lines=False, expand=False)
    table.add_column("Artifact", style="cyan")
    table.add_column("Module")
    table.add_column("Evidence tag")
    table.add_column("Key metrics")

    for artifact in report.artifacts:
        keys = list(artifact.summary.keys())[:4]
        metrics = ", ".join(f"{k}={artifact.summary[k]}" for k in keys)
        table.add_row(
            artifact.artifact_type,
            artifact.source_module,
            artifact.evidence_tag.value,
            metrics or "-",
        )

    return table
