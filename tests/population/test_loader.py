"""Loader tests — NIA XLSX structure detection and harmonization transforms.

The fixture at ``fixtures/nia_tiny_2025.xlsx`` is a 10-row NIA-shaped file
with hand-picked values that exercise each canonical-variable transform
(str→enum, int→int, int→float-via-midpoint). Tests verify the loader applies
``config/variable_harmonization.yaml`` correctly so that any future drift in
the YAML or the loader is caught at the canonical-column level.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from uzys_synth_consumer.harmonization import load_harmonization
from uzys_synth_consumer.population import (
    LoadError,
    apply_harmonization,
    load_nia_digital_divide,
)


def test_load_nia_digital_divide_returns_raw_frame(
    fixture_xlsx_path: Path,
) -> None:
    df = load_nia_digital_divide(fixture_xlsx_path)
    assert df.shape == (10, 10)
    assert "응답ID" in df.columns
    assert "ADQ1" in df.columns
    assert "WT" in df.columns


def test_loader_auto_detects_data_sheet_by_excluding_codebook(
    fixture_xlsx_path: Path,
) -> None:
    """NIA files have 3 sheets; loader picks the one that is not 변수정보/변수값."""
    df = load_nia_digital_divide(fixture_xlsx_path)
    assert df.height > 0
    # Codebook columns (변수, 레이블) would only appear if we picked the wrong sheet
    assert "변수" not in df.columns


def test_loader_raises_clear_error_on_missing_file(tmp_path: Path) -> None:
    with pytest.raises(LoadError, match="not found"):
        load_nia_digital_divide(tmp_path / "nonexistent.xlsx")


def test_apply_harmonization_produces_canonical_columns_only(
    fixture_xlsx_path: Path,
    real_config_path: Path,
) -> None:
    config = load_harmonization(real_config_path)
    raw = load_nia_digital_divide(fixture_xlsx_path)

    canonical = apply_harmonization(raw, "nia_digital_divide", config)

    expected_cols = {
        "age", "gender", "region", "household_size",
        "income_monthly_krw", "weight", "education", "employment",
    }
    assert set(canonical.columns) == expected_cols
    assert canonical.height == raw.height


def test_apply_harmonization_remaps_gender_via_value_map(
    fixture_xlsx_path: Path,
    real_config_path: Path,
) -> None:
    config = load_harmonization(real_config_path)
    raw = load_nia_digital_divide(fixture_xlsx_path)

    canonical = apply_harmonization(raw, "nia_digital_divide", config)

    # ADQ2=1 → male, =2 → female (per fixture: 5 ones, 5 twos)
    gender_counts = canonical.group_by("gender").len().sort("gender")
    counts = dict(gender_counts.iter_rows())
    assert counts == {"female": 5, "male": 5}


def test_apply_harmonization_translates_income_band_to_midpoint_krw(
    fixture_xlsx_path: Path,
    real_config_path: Path,
) -> None:
    config = load_harmonization(real_config_path)
    raw = load_nia_digital_divide(fixture_xlsx_path)

    canonical = apply_harmonization(raw, "nia_digital_divide", config)

    # ADQ9=1 maps to 500_000 KRW (band 1 midpoint per config).
    # ADQ9=11 maps to 10_500_000 KRW (band 11 midpoint).
    incomes = sorted(canonical["income_monthly_krw"].to_list())
    assert incomes[0] == 500_000
    assert incomes[-1] == 10_500_000


def test_apply_harmonization_passes_age_through_untransformed(
    fixture_xlsx_path: Path,
    real_config_path: Path,
) -> None:
    """NIA ADQ1 is continuous 만 나이 in years (not banded) — no value_map needed."""
    config = load_harmonization(real_config_path)
    raw = load_nia_digital_divide(fixture_xlsx_path)

    canonical = apply_harmonization(raw, "nia_digital_divide", config)

    raw_ages = sorted(raw["ADQ1"].to_list())
    canon_ages = sorted(canonical["age"].to_list())
    assert raw_ages == canon_ages


def test_apply_harmonization_collapses_employment_15_to_3(
    fixture_xlsx_path: Path,
    real_config_path: Path,
) -> None:
    """ADQ3 has 15 occupation cats; loader collapses to canonical 3-cat."""
    config = load_harmonization(real_config_path)
    raw = load_nia_digital_divide(fixture_xlsx_path)

    canonical = apply_harmonization(raw, "nia_digital_divide", config)

    employment_values = set(canonical["employment"].unique().to_list())
    assert employment_values <= {"employed", "unemployed", "out_of_labor_force"}
    # ADQ3=14 (무직/은퇴) → unemployed
    row_5 = canonical.row(4, named=True)  # fixture row 5 has ADQ3=14
    assert row_5["employment"] == "unemployed"
    # ADQ3=9997 (기타) → employed
    row_6 = canonical.row(5, named=True)  # fixture row 6 has ADQ3=9997
    assert row_6["employment"] == "employed"


def test_apply_harmonization_raises_for_unknown_source(
    fixture_xlsx_path: Path,
    real_config_path: Path,
) -> None:
    config = load_harmonization(real_config_path)
    raw = load_nia_digital_divide(fixture_xlsx_path)
    with pytest.raises(LoadError, match="No mapping block"):
        apply_harmonization(raw, "nonexistent_source", config)


def test_apply_harmonization_raises_when_source_column_missing(
    fixture_xlsx_path: Path,
    real_config_path: Path,
) -> None:
    config = load_harmonization(real_config_path)
    raw = load_nia_digital_divide(fixture_xlsx_path).drop("ADQ2")
    with pytest.raises(LoadError, match=r"Source columns.*absent"):
        apply_harmonization(raw, "nia_digital_divide", config)


@pytest.mark.integration
def test_loader_against_real_nia_2025_data(real_nia_path: Path | None) -> None:
    """End-to-end smoke test against the gitignored real NIA file.

    Skipped on machines that do not have the real data checked out — this is
    intentional (raw microdata is gitignored per project governance).
    """
    if real_nia_path is None:
        pytest.skip("Real NIA 2025 XLSX not present; data is gitignored")

    config = load_harmonization()
    raw = load_nia_digital_divide(real_nia_path)
    assert raw.shape[0] == 7000  # general_public stratum size per NIA 2025

    canonical = apply_harmonization(raw, "nia_digital_divide", config)
    assert canonical.shape == (7000, 8)
    assert int(canonical["gender"].null_count()) == 0
    assert int(canonical["region"].null_count()) == 0
    assert int(canonical["income_monthly_krw"].null_count()) == 0
