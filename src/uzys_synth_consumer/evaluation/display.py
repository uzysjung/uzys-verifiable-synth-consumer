"""Rich rendering for the validation report."""

from __future__ import annotations

from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from uzys_synth_consumer.evaluation.schema import (
    MetricOutcome,
    ValidationReport,
    ValidationStatus,
)

__all__ = ["render_validation_report"]


_STATUS_COLORS = {
    ValidationStatus.VALIDATED_POPULATION: "bold green",
    ValidationStatus.VALIDATED_DECISION: "bold green",
    ValidationStatus.EXPLORATORY_ONLY: "yellow",
    ValidationStatus.INSUFFICIENT_EVIDENCE: "yellow",
    ValidationStatus.FAILED_VALIDATION: "bold red",
}

_OUTCOME_COLORS = {
    MetricOutcome.PASS: "green",
    MetricOutcome.FAIL: "red",
    MetricOutcome.REPORT_ONLY: "dim",
}


def render_validation_report(report: ValidationReport) -> Panel:
    """Compose a one-screen summary: header + steps + overall verdict."""
    header = _render_header(report)
    steps = _render_steps(report)
    from rich.console import Group

    return Panel.fit(
        Group(header, Text(""), steps),
        title=f"Validation: {report.overall_status.value}",
        title_align="left",
        border_style=_STATUS_COLORS.get(report.overall_status, "white"),
    )


def _render_header(report: ValidationReport) -> Text:
    parts: list[tuple[str, str]] = [
        ("real_n", "bold cyan"),
        (f"  {report.real_n:,}", "white"),
        ("    synthetic_n", "bold cyan"),
        (f"  {report.synthetic_n:,}", "white"),
    ]
    if report.design_effect is not None:
        parts.extend([
            ("    deff", "bold cyan"),
            (f"  {report.design_effect:.3f}", "white"),
        ])
    if report.n_eff is not None:
        parts.extend([
            ("    n_eff", "bold cyan"),
            (f"  {report.n_eff:,.1f}", "white"),
        ])
    return Text.assemble(*parts)


def _render_steps(report: ValidationReport) -> Table:
    table = Table(show_header=True, show_lines=False, expand=False)
    table.add_column("Step", style="cyan", no_wrap=True)
    table.add_column("Status")
    table.add_column("Key metric", justify="right")
    table.add_column("Threshold", justify="right")
    table.add_column("Outcome")

    for step in report.steps:
        status_style = _step_status_style(step.status.value)
        first_metric = step.metrics[0] if step.metrics else None
        if first_metric is not None and first_metric.observed is not None:
            metric_text = f"{first_metric.name}: {first_metric.observed:.4f}"
        elif first_metric is not None:
            metric_text = first_metric.name
        else:
            metric_text = "-"
        threshold_text = (
            f"{first_metric.threshold:.4f}"
            if first_metric is not None and first_metric.threshold is not None
            else "-"
        )
        outcome_text = (
            first_metric.outcome.value if first_metric is not None else step.status.value
        )
        outcome_style = (
            _OUTCOME_COLORS.get(first_metric.outcome, "white")
            if first_metric is not None
            else status_style
        )
        table.add_row(
            step.step_id.value,
            Text(step.status.value, style=status_style),
            metric_text,
            threshold_text,
            Text(outcome_text, style=outcome_style),
        )

    return table


def _step_status_style(status: str) -> str:
    if status == "passed":
        return "green"
    if status == "failed":
        return "bold red"
    if status == "not_available":
        return "dim yellow"
    if status == "report_only":
        return "dim"
    return "white"
