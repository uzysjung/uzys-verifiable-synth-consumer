"""Rich rendering for the LLM qualitative report."""

from __future__ import annotations

from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from uzys_synth_consumer.llm.report import LLMReportBundle
from uzys_synth_consumer.llm.schema import QualitativeReport

__all__ = ["render_qualitative_report"]


def render_qualitative_report(bundle: LLMReportBundle) -> Panel:
    """One-screen summary: header + per-segment responses + defense status."""
    report = bundle.report
    header = _render_header(report)
    segments = _render_segments(report)
    defense = _render_defense(bundle)

    from rich.console import Group

    return Panel.fit(
        Group(header, Text(""), segments, Text(""), defense),
        title=f"Qualitative: {report.service_name}",
        title_align="left",
        border_style="cyan",
    )


def _render_header(report: QualitativeReport) -> Text:
    mode_color = "green" if report.generator_mode == "stub" else "bold green"
    return Text.assemble(
        ("service", "bold cyan"),
        (f"  {report.service_name}", "white"),
        ("    generator", "bold cyan"),
        (f"  {report.generator_mode}", mode_color),
        ("    defense", "bold cyan"),
        (f"  {', '.join(report.defense_layers_applied)}", "white"),
    )


def _render_segments(report: QualitativeReport) -> Table:
    table = Table(show_header=True, show_lines=False, expand=False)
    table.add_column("Segment", style="cyan", no_wrap=True)
    table.add_column("Trial intent", style="bold")
    table.add_column("Comprehension (excerpt)", style="white")

    for resp in report.responses:
        excerpt = resp.comprehension[:60] + "..." if len(resp.comprehension) > 60 else resp.comprehension
        table.add_row(resp.segment_label, resp.trial_intent.value, excerpt)

    return table


def _render_defense(bundle: LLMReportBundle) -> Text:
    all_per_response_passed = all(dr.all_passed for dr in bundle.defense_results)
    pop_passed = bundle.population_audit.passed

    if all_per_response_passed and pop_passed:
        return Text(
            "✓  All 5 defense layers passed — no numeric leaks detected.",
            style="bold green",
        )

    parts: list[tuple[str, str]] = []
    if not all_per_response_passed:
        failed = [dr for dr in bundle.defense_results if not dr.all_passed]
        parts.append(("✗  Per-response defense failed: ", "bold red"))
        for dr in failed:
            for layer in dr.layers:
                if not layer.passed:
                    parts.append((f"   {layer.layer}: {layer.detail}\n", "red"))
    if not pop_passed:
        parts.append(("✗  Population audit: ", "bold red"))
        parts.append((f"   {bundle.population_audit.detail}\n", "red"))

    return Text.assemble(*parts)
