"""Synthetic-population synthesizer (Phase D module 4 — R bridge wired).

This module is the single entry point for synthpop/simPop invocation. When
the R bridge is available (rpy2 + R + synthpop), ``synthesize_population``
delegates to ``synthpop::syn(method=...)`` and returns a Polars frame with
the same schema as the real-data loader. When the bridge is missing, it
raises ``SynthesizerNotAvailableError`` with the install checklist.

Install checklist if SynthesizerNotAvailableError fires:

    brew install r                                       # macOS
    R -e 'install.packages("synthpop", repos="https://cloud.r-project.org")'
    brew install llvm                                    # for newer C standard
    # ~/.R/Makevars must point CC at /opt/homebrew/opt/llvm/bin/clang
    uv sync --extra rbridge

See ``docs/METHODOLOGY.md`` for the synthpop method selection guide
(CART for general use, sample for narrow strata, parametric for very large N).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import polars as pl

from uzys_synth_consumer.population.schema import SynthesisMethod

if TYPE_CHECKING:
    pass

__all__ = ["SynthesizerNotAvailableError", "synthesize_population"]


class SynthesizerNotAvailableError(RuntimeError):
    """Raised when the synthpop/simPop R bridge is not available."""


_INSTALL_HINT = (
    "Synthetic population synthesis requires the R bridge, which is not installed.\n"
    "To enable:\n"
    "  1. Install R: brew install r           (macOS)\n"
    "                  apt install r-base     (Debian/Ubuntu)\n"
    "  2. Install LLVM (newer C standard): brew install llvm\n"
    "  3. Configure ~/.R/Makevars:\n"
    "       CC = /opt/homebrew/opt/llvm/bin/clang\n"
    "       CXX = /opt/homebrew/opt/llvm/bin/clang++\n"
    "       CFLAGS = -O2 -isysroot /Library/Developer/CommandLineTools/SDKs/MacOSX13.3.sdk\n"
    "  4. Install R packages:\n"
    "       R -e 'install.packages(\"synthpop\", repos=\"https://cloud.r-project.org\")'\n"
    "  5. Install the Python bridge:\n"
    "       uv sync --extra rbridge\n"
    "See docs/METHODOLOGY.md for the synthpop method selection guide."
)

_METHOD_MAP = {
    SynthesisMethod.SYNTHPOP_CART: "cart",
    SynthesisMethod.SYNTHPOP_SAMPLE: "sample",
    SynthesisMethod.SIMPOP: "cart",
    SynthesisMethod.STUB: "cart",
}


def synthesize_population(
    source_df: pl.DataFrame,
    *,
    method: SynthesisMethod | str = SynthesisMethod.SYNTHPOP_CART,
    seed: int | None = None,
    n_target: int | None = None,
) -> pl.DataFrame:
    """Generate a synthetic Polars frame from real survey microdata.

    Delegates to ``synthpop::syn()`` with the chosen method. Returns a
    Polars DataFrame with the same columns and dtypes as ``source_df``.

    Args:
        source_df: Harmonized Polars frame from the population loader.
        method: synthpop method (cart, sample, parametric). See A6 research.
        seed: Reproducibility seed forwarded to synthpop::syn(seed=...).
        n_target: Desired synthetic record count. Defaults to source N.

    Raises:
        SynthesizerNotAvailableError: When rpy2 or synthpop cannot be imported.
    """
    r_method = _resolve_method(method)
    r_lib = _import_r_bridge()

    pd_input = source_df.to_pandas()

    from rpy2.robjects import pandas2ri
    from rpy2.robjects.conversion import localconverter

    with localconverter(pandas2ri.converter):
        r_input = pandas2ri.py2rpy(pd_input)

    syn_kwargs: dict[str, Any] = {"method": r_method}
    if seed is not None:
        syn_kwargs["seed"] = seed
    if n_target is not None:
        syn_kwargs["k"] = n_target
    elif n_target is None:
        syn_kwargs["k"] = source_df.height

    syn_obj = r_lib.syn(r_input, **syn_kwargs)
    syn_data = syn_obj.rx2("syn")

    with localconverter(pandas2ri.converter):
        pd_output = pandas2ri.rpy2py(syn_data)

    output = pl.from_pandas(pd_output)

    if output.height != (n_target if n_target is not None else source_df.height):
        raise RuntimeError(
            f"synthpop produced {output.height} rows; expected "
            f"{n_target if n_target is not None else source_df.height}"
        )

    if set(output.columns) != set(source_df.columns):
        raise RuntimeError(
            f"synthpop columns drifted: input={sorted(source_df.columns)}, "
            f"output={sorted(output.columns)}"
        )

    output = output.select(source_df.columns)
    for col in source_df.columns:
        if output[col].dtype != source_df[col].dtype:
            output = output.with_columns(
                pl.col(col).cast(source_df[col].dtype, strict=False)
            )

    return output


def _resolve_method(method: SynthesisMethod | str) -> str:
    if isinstance(method, SynthesisMethod):
        return _METHOD_MAP.get(method, "cart")
    return str(method)


def _import_r_bridge() -> Any:
    try:
        from rpy2.robjects.packages import importr

        return importr("synthpop")
    except Exception as exc:
        raise SynthesizerNotAvailableError(
            f"{_INSTALL_HINT}\n\nUnderlying error: {type(exc).__name__}: {exc}"
        ) from exc
