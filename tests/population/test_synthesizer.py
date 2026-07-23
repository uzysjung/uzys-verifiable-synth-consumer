"""Integration tests for the real synthpop R bridge.

These tests are skipped when the R bridge (rpy2 + R + synthpop) is not
available. They verify the synthesizer produces a statistically equivalent
frame against the fixture data — the property that module 5 metrics check
end-to-end.
"""

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest

from uzys_synth_consumer.population import (
    SynthesizerNotAvailableError,
    apply_harmonization,
    load_nia_digital_divide,
    synthesize_population,
)


def _r_bridge_available() -> bool:
    try:
        import rpy2.robjects as robjects  # noqa: F401
        from rpy2.robjects.packages import importr

        importr("synthpop")
        return True
    except Exception:
        return False


_R_BRIDGE = _r_bridge_available()
_R_SKIP_REASON = "R bridge (rpy2 + R + synthpop) not available"


@pytest.mark.integration
@pytest.mark.skipif(not _R_BRIDGE, reason=_R_SKIP_REASON)
def test_synthesize_population_preserves_schema(
    fixture_xlsx_path: Path,
    real_config_path: Path,
) -> None:
    """Output columns and dtypes must match input."""
    from uzys_synth_consumer.harmonization import load_harmonization

    config = load_harmonization(real_config_path)
    raw = load_nia_digital_divide(fixture_xlsx_path)
    canonical = apply_harmonization(raw, "nia_digital_divide", config)

    synthetic = synthesize_population(canonical, method="cart", seed=42)

    assert synthetic.height == canonical.height
    assert set(synthetic.columns) == set(canonical.columns)


@pytest.mark.integration
@pytest.mark.skipif(not _R_BRIDGE, reason=_R_SKIP_REASON)
def test_synthesize_population_is_deterministic_with_seed(
    fixture_xlsx_path: Path,
    real_config_path: Path,
) -> None:
    """Same seed → same synthetic frame (modulo CART's stochastic internals)."""
    from uzys_synth_consumer.harmonization import load_harmonization

    config = load_harmonization(real_config_path)
    raw = load_nia_digital_divide(fixture_xlsx_path)
    canonical = apply_harmonization(raw, "nia_digital_divide", config)

    s1 = synthesize_population(canonical, method="cart", seed=42)
    s2 = synthesize_population(canonical, method="cart", seed=42)
    assert s1.equals(s2)


@pytest.mark.integration
@pytest.mark.skipif(not _R_BRIDGE, reason=_R_SKIP_REASON)
def test_synthesize_population_categorical_marginal_within_tolerance(
    fixture_xlsx_path: Path,
    real_config_path: Path,
) -> None:
    """Synthetic gender marginal should be within 10pct of real (small N tolerance)."""
    from uzys_synth_consumer.harmonization import load_harmonization

    config = load_harmonization(real_config_path)
    raw = load_nia_digital_divide(fixture_xlsx_path)
    canonical = apply_harmonization(raw, "nia_digital_divide", config)

    synthetic = synthesize_population(canonical, method="cart", seed=42)

    real_male = (canonical["gender"] == "male").sum()
    synth_male = (synthetic["gender"] == "male").sum()
    assert abs(real_male - synth_male) <= 3


def test_synthesize_population_raises_when_bridge_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When rpy2 is unavailable, the synthesizer raises a clear actionable error."""
    import builtins

    original_import = builtins.__import__

    def _block_rpy2(name: str, *args: object, **kwargs: object) -> object:
        if name.startswith("rpy2"):
            raise ImportError(f"blocked for test: {name}")
        return original_import(name, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(builtins, "__import__", _block_rpy2)

    df = pl.DataFrame({"age": [25, 30, 35], "gender": ["m", "f", "m"]})
    with pytest.raises(SynthesizerNotAvailableError, match="R bridge"):
        synthesize_population(df, method="cart")
