"""YAML loader + schema validation for ``config/data_sources.yaml``.

This is the trust-boundary check: any drift in the catalog YAML (a missing
required field, a flipped governance boolean, a malformed URL list) is
surfaced here before downstream code depends on it.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from uzys_synth_consumer.research.schema import SourcesCatalog

__all__ = ["CatalogError", "load_catalog"]


# Default location — resolved lazily so tests can override via the ``path``
# argument without touching working-directory state.
_DEFAULT_CATALOG_PATH = Path("config") / "data_sources.yaml"


class CatalogError(Exception):
    """Raised when the catalog cannot be loaded or fails schema validation.

    The cause (file missing / YAML parse error / schema error) is in the
    chained exception. Callers should let this propagate so the CLI exits
    non-zero and CI catches the regression.
    """


def _resolve_path(path: Path | None) -> Path:
    """Resolve the catalog path, falling back to the project default.

    The default is *not* absolute — it is interpreted relative to the
    process's current working directory, which is the repo root in CLI,
    test, and CI contexts.
    """
    if path is not None:
        return path
    return _DEFAULT_CATALOG_PATH


def load_catalog(path: Path | None = None) -> SourcesCatalog:
    """Load and validate the data source catalog.

    Parameters
    ----------
    path:
        Optional explicit path to the catalog YAML. When ``None``, resolves
        to ``config/data_sources.yaml`` relative to the current directory.

    Returns
    -------
    SourcesCatalog
        The validated catalog.

    Raises
    ------
    CatalogError
        If the file is missing, the YAML is unparseable, or the data fails
        schema validation. The original exception is chained.
    """
    resolved = _resolve_path(path)

    if not resolved.exists():
        raise CatalogError(f"Catalog file not found: {resolved}") from FileNotFoundError(resolved)

    try:
        raw_text = resolved.read_text(encoding="utf-8")
    except OSError as exc:
        raise CatalogError(f"Unable to read catalog file {resolved}: {exc}") from exc

    try:
        raw_data = yaml.safe_load(raw_text)
    except yaml.YAMLError as exc:
        raise CatalogError(f"YAML parse error in {resolved}: {exc}") from exc

    if not isinstance(raw_data, dict):
        raise CatalogError(
            f"Catalog root must be a mapping, got {type(raw_data).__name__} in {resolved}"
        )

    try:
        return SourcesCatalog.model_validate(raw_data)
    except ValidationError as exc:
        raise CatalogError(f"Schema validation failed for {resolved}:\n{exc}") from exc
