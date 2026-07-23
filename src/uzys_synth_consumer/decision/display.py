"""Rich rendering for the decision-layer report."""

from __future__ import annotations

from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from uzys_synth_consumer.decision.schema import (
    DecisionReport,
    EvidenceProvenance,
)

__all__ = ["render_decision_report"]

_PROVENANCE_COLORS = {
    EvidenceProvenance.VALIDATED: "bold green",
    EvidenceProvenance.EXPLORATORY: "yellow",
    EvidenceProvenance.INSUFFICIENT_EVIDENCE: "dim red",
}

_PROVENANCE_LABELS = {
    EvidenceProvenance.VALIDATED: "VALIDATED",
    EvidenceProvenance.EXPLORATORY: "EXPLORATORY (no RP data)",
    EvidenceProvenance.INSUFFICIENT_EVIDENCE: "INSUFFICIENT EVIDENCE",
}


def render_decision_report(report: DecisionReport) -> Panel:
    """One-screen summary: header + per-segment prediction table + warning."""
    header = _render_header(report)
    table = _render_segment_table(report)
    footer = _render_footer(report)

    from rich.console import Group

    return Panel.fit(
        Group(header, Text(""), table, Text(""), footer),
        title=f"Decision: {report.service_name}",
        title_align="left",
        border_style=_PROVENANCE_COLORS.get(report.overall_provenance, "white"),
    )


def _render_header(report: DecisionReport) -> Text:
    return Text.assemble(
        ("service", "bold cyan"),
        (f"  {report.service_name}", "white"),
        ("    base_price", "bold cyan"),
        (f"  {report.base_price_krw:,.0f} KRW/mo", "white"),
        ("    provenance", "bold cyan"),
        (
            f"  {_PROVENANCE_LABELS[report.overall_provenance]}",
            _PROVENANCE_COLORS[report.overall_provenance],
        ),
    )


def _render_segment_table(report: DecisionReport) -> Table:
    table = Table(show_header=True, show_lines=False, expand=False)
    table.add_column("Segment", style="cyan", no_wrap=True)
    table.add_column("N", justify="right")
    table.add_column("P(signup)", justify="right")
    table.add_column("P(paid|signup)", justify="right")
    table.add_column("P(paid)", justify="right")
    table.add_column("WTP/feature (KRW)", justify="right")
    table.add_column("Brier", justify="right")

    for pred in report.predictions:
        wtp_text = (
            f"{pred.wtp_point_krw:,.0f}"
            if pred.wtp_point_krw is not None
            else "[dim]n/a[/dim]"
        )
        brier_text = f"{pred.brier_score:.4f}" if pred.brier_score is not None else "-"
        table.add_row(
            pred.segment_label,
            f"{pred.n_consumers:,}",
            f"{pred.p_signup:.3f}",
            f"{pred.p_paid_given_signup:.3f}",
            f"{pred.p_paid:.3f}",
            wtp_text,
            brier_text,
        )

    return table


def _render_footer(report: DecisionReport) -> Text:
    if report.overall_provenance is EvidenceProvenance.EXPLORATORY:
        return Text(
            "⚠  EXPLORATORY — predictions are simulator-driven, not validated "
            "against real purchase data. Do NOT use for revenue forecasting.",
            style="yellow",
        )
    if report.overall_provenance is EvidenceProvenance.INSUFFICIENT_EVIDENCE:
        return Text(
            "⛔  Insufficient evidence — segment sample too small for logit fit.",
            style="red",
        )
    return Text("✓  Validated against RP ground truth.", style="green")
