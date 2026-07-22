"""Synthetic-population synthesizer (Phase D module 4 — stub mode).

This module is the single entry point for synthpop/simPop invocation. In the
current state it raises ``SynthesizerNotAvailableError`` because the R bridge
is not yet provisioned. When the bridge lands, ``synthesize_population`` will
delegate to ``synthpop::syn(method=...)`` with simPop conditioning on the
canonical variables, return a Polars frame with the same schema as the
real-data loader, and module 5 will consume it without further changes.

Install checklist to enable the real synthesizer:

    brew install r                                       # macOS
    R -e 'install.packages(c("synthpop", "simPop"))'
    uv sync --extra rbridge

See ``docs/METHODOLOGY.md`` for the synthpop method selection guide
(CART for general use, sample for narrow strata, parametric for very large N).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from uzys_synth_consumer.population.schema import SynthesisMethod

if TYPE_CHECKING:
    import polars as pl

__all__ = ["SynthesizerNotAvailableError", "synthesize_population"]


class SynthesizerNotAvailableError(RuntimeError):
    """Raised when the synthpop/simPop R bridge is not available."""


_INSTALL_HINT = (
    "Synthetic population synthesis requires the R bridge, which is not installed.\n"
    "To enable:\n"
    "  1. Install R: brew install r           (macOS)\n"
    "                  apt install r-base     (Debian/Ubuntu)\n"
    "  2. Install R packages:\n"
    '       R -e \'install.packages(c("synthpop", "simPop"))\'\n'
    "  3. Install the Python bridge:\n"
    "       uv sync --extra rbridge\n"
    "See docs/METHODOLOGY.md for the synthpop method selection guide."
)


def synthesize_population(
    source_df: Any,
    *,
    method: SynthesisMethod | str = SynthesisMethod.SYNTHPOP_CART,
    seed: int | None = None,
    n_target: int | None = None,
) -> pl.DataFrame:
    """Generate a synthetic Polars frame from real survey microdata.

    Currently raises ``SynthesizerNotAvailableError`` in all cases. The
    signature is stable so module 5 callers can be developed now and the
    binding switch is a one-line change in this function body.

    Args:
        source_df: Harmonized Polars frame from the population loader.
        method: synthpop method (cart, sample, parametric). See A6 research.
        seed: Reproducibility seed forwarded to synthpop::syn(seed=...).
        n_target: Desired synthetic record count. Defaults to source N.

    Raises:
        SynthesizerNotAvailableError: Always, until the R bridge lands.
    """
    try:
        import rpy2.robjects as robjects  # noqa: F401
    except Exception as exc:
        raise SynthesizerNotAvailableError(
            f"{_INSTALL_HINT}\n\nUnderlying error: {type(exc).__name__}: {exc}"
        ) from exc

    raise NotImplementedError(
        "rpy2 detected but synthpop binding not yet wired (Phase D module 4 follow-up). "
        "See .handoff/CURRENT.md for the integration plan."
    )
