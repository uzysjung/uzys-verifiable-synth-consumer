"""Tests for CBC survey-platform export."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import pytest

from uzys_synth_consumer.decision.cbc import (
    Ads,
    CBCChoiceTask,
    CBCDesign,
    CBCDesignConfig,
    ConcurrentStreams,
    ContentLibrary,
    OfflineDownload,
    ServiceProfile,
    VideoQuality,
)
from uzys_synth_consumer.decision.survey_export import (
    CSV_COLUMNS,
    design_to_csv,
    design_to_json,
    write_design_csv,
    write_design_json,
)


@pytest.fixture
def small_design() -> CBCDesign:
    """Minimal 2-task design for fast unit tests."""
    return CBCDesign(
        design_id="test-design-001",
        d_efficiency=1.23,
        config=CBCDesignConfig(n_tasks_per_respondent=2, n_profiles_per_task=3),
        tasks=[
            CBCChoiceTask(
                task_id="task-000",
                profiles=[
                    ServiceProfile(
                        monthly_price_krw=9900,
                        content_library=ContentLibrary.COMPREHENSIVE,
                        ads=Ads.NONE,
                        video_quality=VideoQuality.UHD_4K_HDR,
                        concurrent_streams=ConcurrentStreams.TWO,
                        offline_download=OfflineDownload.YES,
                    ),
                    ServiceProfile(
                        monthly_price_krw=14900,
                        content_library=ContentLibrary.KOREAN_DRAMA_VARIETY,
                        ads=Ads.STANDARD,
                        video_quality=VideoQuality.FHD,
                        concurrent_streams=ConcurrentStreams.ONE,
                        offline_download=OfflineDownload.NO,
                    ),
                    ServiceProfile(
                        monthly_price_krw=5500,
                        content_library=ContentLibrary.HOLLYWOOD_MOVIES,
                        ads=Ads.PRE_SHOW_ONLY,
                        video_quality=VideoQuality.FHD,
                        concurrent_streams=ConcurrentStreams.FOUR,
                        offline_download=OfflineDownload.YES,
                    ),
                ],
            ),
            CBCChoiceTask(
                task_id="task-001",
                profiles=[
                    ServiceProfile(
                        monthly_price_krw=19900,
                        content_library=ContentLibrary.SPORTS_EXCLUSIVE,
                        ads=Ads.NONE,
                        video_quality=VideoQuality.UHD_4K_HDR,
                        concurrent_streams=ConcurrentStreams.FOUR,
                        offline_download=OfflineDownload.YES,
                    ),
                    ServiceProfile(
                        monthly_price_krw=9900,
                        content_library=ContentLibrary.COMPREHENSIVE,
                        ads=Ads.PRE_SHOW_ONLY,
                        video_quality=VideoQuality.FHD,
                        concurrent_streams=ConcurrentStreams.TWO,
                        offline_download=OfflineDownload.NO,
                    ),
                    ServiceProfile(
                        monthly_price_krw=24900,
                        content_library=ContentLibrary.KOREAN_DRAMA_VARIETY,
                        ads=Ads.STANDARD,
                        video_quality=VideoQuality.UHD_4K_HDR,
                        concurrent_streams=ConcurrentStreams.ONE,
                        offline_download=OfflineDownload.YES,
                    ),
                ],
            ),
        ],
    )


def test_csv_has_correct_columns(small_design: CBCDesign) -> None:
    reader = csv.DictReader(io.StringIO(design_to_csv(small_design)))
    assert tuple(reader.fieldnames or ()) == CSV_COLUMNS


def test_csv_has_correct_row_count(small_design: CBCDesign) -> None:
    reader = csv.DictReader(io.StringIO(design_to_csv(small_design)))
    rows = list(reader)
    assert len(rows) == 6  # 2 tasks * 3 profiles


def test_csv_first_row_matches_first_profile(small_design: CBCDesign) -> None:
    reader = csv.DictReader(io.StringIO(design_to_csv(small_design)))
    first = next(iter(reader))
    assert first["design_id"] == "test-design-001"
    assert first["task_id"] == "task-000"
    assert first["profile_idx"] == "1"
    assert first["monthly_price_krw"] == "9900"
    assert first["content_library"] == "comprehensive"
    assert first["ads"] == "none"
    assert first["video_quality"] == "uhd_4k_hdr"
    assert first["concurrent_streams"] == "two"
    assert first["offline_download"] == "yes"


def test_csv_profile_indices_are_1_indexed(small_design: CBCDesign) -> None:
    reader = csv.DictReader(io.StringIO(design_to_csv(small_design)))
    rows = list(reader)
    task0_indices = [r["profile_idx"] for r in rows if r["task_id"] == "task-000"]
    assert task0_indices == ["1", "2", "3"]


def test_json_has_design_metadata(small_design: CBCDesign) -> None:
    data = json.loads(design_to_json(small_design))
    assert data["design_id"] == "test-design-001"
    assert data["d_efficiency"] == pytest.approx(1.23)
    assert data["prior_assumption"] == "null_prior_beta_zero"
    assert "config" in data
    assert data["config"]["n_tasks_per_respondent"] == 2


def test_json_has_all_tasks_and_profiles(small_design: CBCDesign) -> None:
    data = json.loads(design_to_json(small_design))
    assert len(data["tasks"]) == 2
    for task in data["tasks"]:
        assert len(task["profiles"]) == 3
        for profile in task["profiles"]:
            assert "monthly_price_krw" in profile
            assert "content_library" in profile
            assert "ads" in profile
            assert "video_quality" in profile
            assert "concurrent_streams" in profile
            assert "offline_download" in profile


def test_json_first_profile_matches_input(small_design: CBCDesign) -> None:
    data = json.loads(design_to_json(small_design))
    p = data["tasks"][0]["profiles"][0]
    assert p["monthly_price_krw"] == 9900
    assert p["content_library"] == "comprehensive"
    assert p["ads"] == "none"
    assert p["video_quality"] == "uhd_4k_hdr"
    assert p["concurrent_streams"] == "two"
    assert p["offline_download"] == "yes"


def test_write_design_csv_creates_readable_file(
    small_design: CBCDesign, tmp_path: Path
) -> None:
    csv_path = tmp_path / "design.csv"
    write_design_csv(small_design, csv_path)
    assert csv_path.exists()
    content = csv_path.read_text(encoding="utf-8")
    assert "test-design-001" in content
    assert "task-000" in content


def test_write_design_json_creates_valid_json(
    small_design: CBCDesign, tmp_path: Path
) -> None:
    json_path = tmp_path / "design.json"
    write_design_json(small_design, json_path)
    assert json_path.exists()
    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert data["design_id"] == "test-design-001"


def test_csv_then_json_have_consistent_task_count(small_design: CBCDesign) -> None:
    """CSV rows and JSON profiles describe the same design."""
    csv_rows = list(csv.DictReader(io.StringIO(design_to_csv(small_design))))
    json_data = json.loads(design_to_json(small_design))
    json_profile_count = sum(len(t["profiles"]) for t in json_data["tasks"])
    assert len(csv_rows) == json_profile_count
