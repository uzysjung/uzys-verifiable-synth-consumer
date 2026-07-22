"""Rich rendering for ingestion reports.

Mirrors the layout of ``research.display``: one row per source, status in
the rightmost column so the eye can scan the bottom of the table to see
"are we ready to move on?".
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from rich.table import Table

if TYPE_CHECKING:
    from collections.abc import Iterable

    from uzys_synth_consumer.ingestion.schema import IngestionReport

__all__ = ["render_ingestion_report", "status_to_style"]


_STATUS_STYLE = {
    "no_data": "dim",
    "needs_verification": "yellow",
    "verified": "green",
    "mismatch": "bold red",
}


def status_to_style(status_value: str) -> str:
    """Return the Rich style for a status enum value.

    Public so tests can assert against the same mapping without hardcoding
    Rich markup.
    """
    return _STATUS_STYLE.get(status_value, "white")


def render_ingestion_report(reports: Iterable[IngestionReport]) -> Table:
    """Build a Rich table summarising the ingestion status of every source.

    Columns chosen for the user's actual decision: "is data present?",
    "is it verified?", and "what's the first manual step?". Detailed steps
    are available via the YAML; this view is intentionally compact.
    """
    table = Table(
        title="Raw Data Ingestion Status",
        caption="Raw microdata never enters git — verify locally before committing derived data",
        show_lines=False,
        expand=False,
    )
    table.add_column("Source", style="cyan", no_wrap=True)
    table.add_column("Status", justify="left")
    table.add_column("Files", justify="right", style="dim")
    table.add_column("Auth", justify="center")
    table.add_column("First step")

    for report in reports:
        file_count = len(report.files)
        file_cell = str(file_count) if file_count else "-"
        auth_cell = "yes" if report.procedure.auth_required else "no"
        first_step = report.procedure.steps[0].description if report.procedure.steps else ""
        status_value = report.status.value
        table.add_row(
            report.source_id,
            f"[{status_to_style(status_value)}]{status_value}[/{status_to_style(status_value)}]",
            file_cell,
            auth_cell,
            first_step,
        )
    return table
