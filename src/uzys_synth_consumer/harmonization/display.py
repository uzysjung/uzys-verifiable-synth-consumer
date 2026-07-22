"""Rich rendering for the harmonization gap report."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rich.table import Table

if TYPE_CHECKING:
    from collections.abc import Iterable

    from uzys_synth_consumer.harmonization.schema import MappingGap

__all__ = ["render_gap_report"]


def render_gap_report(
    gaps: Iterable[MappingGap],
    unmapped_sources: Iterable[str],
    todo_mappings: dict[str, list[str]],
    canonical_count: int,
) -> Table:
    table = Table(
        title="Variable Harmonization Coverage",
        caption=(
            f"{canonical_count} canonical variables · "
            "missing required = blocking, missing optional = informational"
        ),
        show_lines=False,
        expand=False,
    )
    table.add_column("Source", style="cyan", no_wrap=True)
    table.add_column("Missing required", style="bold red")
    table.add_column("Missing optional", style="yellow")
    table.add_column("TODOs", style="dim")

    gaps_list = list(gaps)
    reported_sources: set[str] = set()

    for gap in gaps_list:
        reported_sources.add(gap.source_id)
        missing_req = ", ".join(gap.missing_required) if gap.missing_required else "-"
        missing_opt = ", ".join(gap.missing_optional) if gap.missing_optional else "-"
        todos = ", ".join(todo_mappings.get(gap.source_id, []))
        table.add_row(gap.source_id, missing_req, missing_opt, todos or "-")

    for source_id in unmapped_sources:
        if source_id in reported_sources:
            continue
        todos = ", ".join(todo_mappings.get(source_id, []))
        table.add_row(source_id, "[dim](no mapping block)[/dim]", "-", todos or "-")

    fully_covered = sorted(
        s
        for s in todo_mappings
        if s not in reported_sources and s not in unmapped_sources
    )
    for source_id in fully_covered:
        todos = ", ".join(todo_mappings.get(source_id, []))
        table.add_row(source_id, "[green]ok[/green]", "[green]ok[/green]", todos or "-")

    return table
