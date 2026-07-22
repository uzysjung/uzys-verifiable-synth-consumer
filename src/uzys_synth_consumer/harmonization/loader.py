"""YAML loader for ``config/variable_harmonization.yaml``.

Mirrors the loader pattern used by the research and ingestion modules so the
codebase has one canonical way to surface config drift.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from uzys_synth_consumer.harmonization.schema import HarmonizationConfig

__all__ = ["HarmonizationError", "load_harmonization"]

_DEFAULT_PATH = Path("config") / "variable_harmonization.yaml"


class HarmonizationError(Exception):
    """Raised when the harmonization config cannot be loaded or fails validation."""


def load_harmonization(path: Path | None = None) -> HarmonizationConfig:
    resolved = path if path is not None else _DEFAULT_PATH

    if not resolved.exists():
        raise HarmonizationError(
            f"Harmonization config not found: {resolved}"
        ) from FileNotFoundError(resolved)

    try:
        raw_text = resolved.read_text(encoding="utf-8")
    except OSError as exc:
        raise HarmonizationError(
            f"Unable to read harmonization config {resolved}: {exc}"
        ) from exc

    try:
        raw_data = yaml.safe_load(raw_text)
    except yaml.YAMLError as exc:
        raise HarmonizationError(
            f"YAML parse error in {resolved}: {exc}"
        ) from exc

    if not isinstance(raw_data, dict):
        raise HarmonizationError(
            f"Harmonization config root must be a mapping, "
            f"got {type(raw_data).__name__} in {resolved}"
        )

    try:
        return HarmonizationConfig.model_validate(raw_data)
    except ValidationError as exc:
        raise HarmonizationError(
            f"Schema validation failed for {resolved}:\n{exc}"
        ) from exc
