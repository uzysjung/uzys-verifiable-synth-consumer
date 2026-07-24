"""Population loader: read raw survey microdata into canonical Polars frames.

Phase D module 4 currently supports NIA 디지털정보격차조사 (2025 general-public
stratum and the six 취약계층 strata). The loader is the only place that knows
how to navigate an NIA XLSX; downstream code receives a frame whose column
names are the canonical variables from ``config/variable_harmonization.yaml``.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

import fastexcel
import polars as pl
from polars._typing import PolarsDataType

from uzys_synth_consumer.harmonization.schema import HarmonizationConfig

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "LoadError",
    "apply_harmonization",
    "load_nia_digital_divide",
]

_NIA_CODEBOOK_SHEETS = {"변수정보", "변수값"}


class LoadError(RuntimeError):
    """Raised when raw microdata cannot be read or harmonized."""


def load_nia_digital_divide(
    path: Path,
    *,
    sheet_name: str | None = None,
) -> pl.DataFrame:
    """Read one NIA stratum XLSX into a raw Polars frame.

    NIA files have three sheets: the data sheet (long Korean name that varies
    by stratum — ``2025년 디지털정보격차 실태조사_N) ..._DATA``), ``변수정보``
    (codebook), and ``변수값`` (value labels). The data sheet is auto-detected
    by excluding the two known metadata sheets; pass ``sheet_name`` to override.
    """
    if not path.exists():
        raise LoadError(f"NIA XLSX not found: {path}") from FileNotFoundError(path)

    if sheet_name is None:
        try:
            available = fastexcel.read_excel(path).sheet_names
        except Exception as exc:  # fastexcel raises bare Exception
            raise LoadError(f"Cannot enumerate sheets in {path}: {exc}") from exc
        candidates = [s for s in available if s not in _NIA_CODEBOOK_SHEETS]
        if len(candidates) != 1:
            raise LoadError(
                f"Cannot auto-detect data sheet in {path}: "
                f"expected exactly one non-codebook sheet, found {candidates}"
            )
        sheet_name = candidates[0]

    try:
        return pl.read_excel(path, sheet_name=sheet_name, engine="calamine")
    except Exception as exc:
        raise LoadError(f"Failed to read {path.name} sheet {sheet_name!r}: {exc}") from exc


def apply_harmonization(
    df: pl.DataFrame,
    source_id: str,
    config: HarmonizationConfig,
) -> pl.DataFrame:
    """Apply ``value_map`` transforms and produce a canonical-columns frame.

    For each canonical variable that has a mapping block for ``source_id``:

    * If ``value_map`` is set, ``polars.replace`` translates source codes to
      canonical values (categorical label or numeric midpoint).
    * Otherwise the source column is renamed in place.

    Columns the source does not map (e.g. household_size for sources that
    only have a household_type indicator) are simply absent from the output;
    strict-mode coverage is enforced separately by the harmonization validator.

    A mapped source column that is missing from ``df`` is fatal when the
    canonical variable is required (real codebook/data mismatch). When the
    canonical variable is optional, the mapping is skipped — downstream
    code already handles optional-variable absence via the schema contract.
    """
    mappings = config.source_mappings.get(source_id)
    if mappings is None:
        raise LoadError(f"No mapping block for source {source_id!r} in harmonization config")

    required_canonical = {v.name for v in config.canonical_variables if v.required}
    missing_required_cols = [
        m.source_var
        for canonical_name, m in mappings.items()
        if canonical_name in required_canonical and m.source_var not in df.columns
    ]
    if missing_required_cols:
        raise LoadError(
            f"Required source columns absent from data: {missing_required_cols}. "
            f"Data columns: {df.columns[:8]}..."
        )

    canonical_names = {v.name for v in config.canonical_variables}
    output = df
    renames: dict[str, str] = {}

    for canonical_name, mapping in mappings.items():
        if mapping.source_var not in df.columns:
            continue
        if mapping.value_map:
            output = output.with_columns(
                _build_replace_expr(mapping.source_var, mapping.value_map).alias(canonical_name)
            )
        else:
            renames[mapping.source_var] = canonical_name

    if renames:
        output = output.rename(renames)

    keep = [c for c in output.columns if c in canonical_names]
    return output.select(keep)


def _build_replace_expr(source_var: str, value_map: Mapping[Any, Any]) -> pl.Expr:
    """Build a polars expression that applies value_map to source_var.

    ``replace_strict`` with ``default=None`` is lenient about unknown source
    values (they become null rather than raising) while still allowing the
    dtype change required for int→str or int→float transforms. Unknown-value
    counts surface as nulls in post-load diagnostics.
    """
    return pl.col(source_var).replace_strict(
        value_map, default=None, return_dtype=_infer_return_dtype(value_map)
    )


def _infer_return_dtype(value_map: Mapping[Any, Any]) -> PolarsDataType:
    """Pick the polars dtype that fits all value_map values.

    Mixed types (e.g. ints and floats) coerce to Float64. Mixed str and
    numeric would raise here — that indicates a malformed config.
    """
    values = list(value_map.values())
    if all(isinstance(v, str) for v in values):
        return pl.String
    if all(isinstance(v, bool) for v in values):
        return pl.Boolean
    if all(isinstance(v, int) for v in values):
        return pl.Int64
    if all(isinstance(v, (int, float)) for v in values):
        return pl.Float64
    raise LoadError(
        f"value_map has inconsistent value types: {values!r}. "
        f"All values must be str, int, or float."
    )
