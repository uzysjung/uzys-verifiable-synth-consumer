"""Tests for the four-set split (Step 1 of validation recipe)."""

from __future__ import annotations

import polars as pl
import pytest

from uzys_synth_consumer.evaluation.splits import four_set_split


def test_four_set_split_partitions_all_rows(small_real_frame: pl.DataFrame) -> None:
    splits = four_set_split(small_real_frame)
    total = (
        splits.calibration.height
        + splits.training.height
        + splits.validation.height
        + splits.holdout.height
    )
    assert total == small_real_frame.height


def test_four_set_split_fractions_approximate_target(
    small_real_frame: pl.DataFrame,
) -> None:
    splits = four_set_split(small_real_frame, random_state=42)
    n = small_real_frame.height
    assert splits.calibration.height == pytest.approx(0.40 * n, abs=2)
    assert splits.training.height == pytest.approx(0.30 * n, abs=2)
    assert splits.validation.height == pytest.approx(0.20 * n, abs=2)
    assert splits.holdout.height == pytest.approx(0.10 * n, abs=2)


def test_four_set_split_is_deterministic_with_seed(
    small_real_frame: pl.DataFrame,
) -> None:
    s1 = four_set_split(small_real_frame, random_state=42)
    s2 = four_set_split(small_real_frame, random_state=42)
    assert s1.calibration.equals(s2.calibration)
    assert s1.holdout.equals(s2.holdout)


def test_four_set_split_rejects_invalid_fractions(
    small_real_frame: pl.DataFrame,
) -> None:
    with pytest.raises(ValueError, match=r"sum to 1.0"):
        four_set_split(
            small_real_frame,
            calibration_frac=0.5,
            training_frac=0.5,
            validation_frac=0.5,
            holdout_frac=0.5,
        )


def test_four_set_split_rejects_too_small_frame() -> None:
    tiny = pl.DataFrame({"region": ["seoul"], "gender": ["male"]})
    with pytest.raises(ValueError, match="minimum 10"):
        four_set_split(tiny)


def test_four_set_split_rejects_unknown_stratify_col(
    small_real_frame: pl.DataFrame,
) -> None:
    with pytest.raises(ValueError, match="not in DataFrame"):
        four_set_split(small_real_frame, stratify_cols=["nonexistent_col"])


def test_splits_total_property(small_real_frame: pl.DataFrame) -> None:
    splits = four_set_split(small_real_frame)
    assert splits.total == small_real_frame.height


def test_splits_no_overlap_between_sets() -> None:
    """Each record appears in exactly one split — no leakage."""
    import polars as pl

    n = 100
    df = pl.DataFrame(
        {
            "row_id": list(range(n)),
            "region": ["seoul", "busan", "daejeon", "gyeonggi"] * 25,
            "gender": ["male", "female"] * 50,
        }
    )
    splits = four_set_split(df, stratify_cols=["region", "gender"], random_state=42)
    all_cal = set(splits.calibration["row_id"].to_list())
    all_tr = set(splits.training["row_id"].to_list())
    all_v = set(splits.validation["row_id"].to_list())
    all_h = set(splits.holdout["row_id"].to_list())
    assert not (all_cal & all_tr)
    assert not (all_cal & all_v)
    assert not (all_cal & all_h)
    assert not (all_tr & all_v)
    assert not (all_tr & all_h)
    assert not (all_v & all_h)
    assert len(all_cal | all_tr | all_v | all_h) == n
