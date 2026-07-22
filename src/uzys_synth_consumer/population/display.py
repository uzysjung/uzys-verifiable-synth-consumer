"""Rich rendering for population loader / CLI output."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rich.table import Table

if TYPE_CHECKING:
    import polars as pl

__all__ = ["render_population_summary"]


def render_population_summary(
    df: pl.DataFrame,
    *,
    source_id: str,
    source_year: int,
) -> Table:
    """Render a one-screen summary of a loaded + harmonized Polars frame."""
    table = Table(
        title=f"Loaded Population: {source_id} ({source_year})",
        caption=f"{df.height} records · {df.width} canonical columns",
        show_lines=False,
        expand=False,
    )
    table.add_column("Column", style="cyan", no_wrap=True)
    table.add_column("Type", style="dim")
    table.add_column("Nulls", justify="right")
    table.add_column("Distinct", justify="right")
    table.add_column("Sample value", style="green")

    for col in df.columns:
        series = df[col]
        null_count = int(series.null_count())
        distinct = int(series.n_unique())
        first_non_null = series.drop_nulls().head(1)
        sample = str(first_non_null[0]) if len(first_non_null) > 0 else "(all null)"
        table.add_row(
            col,
            str(series.dtype),
            f"{null_count:,}",
            f"{distinct:,}",
            sample[:40],
        )

    return table
