"""Rich rendering for the data source catalog.

Display is the *only* side of this module that touches ``rich`` directly —
keeping presentation isolated makes the loader and schema trivially testable
without depending on a TTY.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from rich.table import Table

if TYPE_CHECKING:
    from uzys_synth_consumer.research.schema import SourcesCatalog

__all__ = ["render_catalog_table", "summary_for_source"]


def _coerce_int(value: object) -> int | None:
    """Best-effort coerce a YAML scalar to ``int`` for the year column.

    The catalog stores ``latest_year`` either as a bare int (``2025``) or,
    for some sources, inside nested structures. The schema already normalizes
    the top-level case to ``int | None``; this helper only handles the rare
    nested cases the display layer reaches into via ``model_extra``.
    """
    if isinstance(value, bool):  # bool is subclass of int — exclude explicitly
        return None
    if isinstance(value, int):
        return value
    return None


def _format_sample_hint(extras: object) -> str:
    """Build a one-line sample-size hint from heterogeneous source shapes.

    Each of the four sources stores sample information differently:
      * MDIS — per-survey list (skip; too detailed for a table cell)
      * KISDI — ``sample_size: {households: int, individuals: int}``
      * KCA — per-indicator under ``indicators``
      * NIA — ``sample: {total: int, groups: {...}}``

    Rather than encode four schemas, we probe generically and degrade
    gracefully to ``"-"`` when nothing recognizable is found.
    """
    if not isinstance(extras, dict):
        return "-"
    sample = extras.get("sample_size") or extras.get("sample")
    if isinstance(sample, dict):
        parts: list[str] = []
        for key in ("total", "households", "individuals"):
            coerced = _coerce_int(sample.get(key))
            if coerced is not None:
                parts.append(f"{key}={coerced:,}")
        if parts:
            return "; ".join(parts)
        return "-"
    coerced_scalar = _coerce_int(sample)
    if coerced_scalar is not None:
        return f"n={coerced_scalar:,}"
    return "-"


def summary_for_source(source_id: str, meta: object) -> dict[str, object]:
    """Project a source's metadata into a flat row for display or JSON output.

    Returns a stable dict shape (id, description, operator, latest_year,
    sample_hint) so the CLI's ``--json`` output remains a stable contract.
    """
    # ``meta`` is SourceMetadata but we accept ``object`` to avoid an import
    # cycle and to keep this function honest about its reliance on duck typing
    # for ``model_extra``.
    description: str = getattr(meta, "description", "")
    operator: str = getattr(meta, "operator", "")
    latest_year: int | None = getattr(meta, "latest_year", None)
    extras: object = getattr(meta, "model_extra", None) or {}
    return {
        "id": source_id,
        "description": description,
        "operator": operator,
        "latest_year": latest_year,
        "sample_hint": _format_sample_hint(extras),
    }


def render_catalog_table(catalog: SourcesCatalog) -> Table:
    """Build a Rich ``Table`` summarizing every source in the catalog.

    The table is intentionally compact (5 columns) — this is a catalog
    overview, not the detail view. For deep inspection, users read the YAML
    directly or future commands drill into a single source.
    """
    table = Table(
        title="Korean Official Microdata Sources",
        caption=f"{len(catalog.sources)} sources registered · raw microdata never enters git",
        show_lines=False,
        expand=False,
    )
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Operator", style="magenta")
    table.add_column("Latest Year", justify="right", style="green")
    table.add_column("Sample", style="dim")
    table.add_column("Description")

    for source_id in sorted(catalog.sources):
        meta = catalog.sources[source_id]
        row = summary_for_source(source_id, meta)
        table.add_row(
            str(row["id"]),
            str(row["operator"]),
            "" if row["latest_year"] is None else str(row["latest_year"]),
            str(row["sample_hint"]),
            str(row["description"]),
        )
    return table
