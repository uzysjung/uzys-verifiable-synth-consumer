"""Data source catalog research module (Phase D, module 1/8).

Loads, validates, and renders the metadata in ``config/data_sources.yaml``.
This is the simplest module in the pipeline — its primary job is to surface
catalog drift (a typo'd field, a flipped governance boolean, a missing
source) before any downstream stage relies on the catalog.

The module wires the ``uzys research-sources`` CLI command.
"""

from uzys_synth_consumer.research.display import render_catalog_table, summary_for_source
from uzys_synth_consumer.research.loader import CatalogError, load_catalog
from uzys_synth_consumer.research.schema import (
    CommonGovernance,
    SafeHarborPattern,
    SourceMetadata,
    SourcesCatalog,
)

__all__ = [
    "CatalogError",
    "CommonGovernance",
    "SafeHarborPattern",
    "SourceMetadata",
    "SourcesCatalog",
    "load_catalog",
    "render_catalog_table",
    "summary_for_source",
]
