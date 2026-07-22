"""Tests for ``uzys_synth_consumer.ingestion.planner`` and schema invariants."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from uzys_synth_consumer.ingestion.planner import (
    ProcedureError,
    build_report,
    default_checksum_path,
    load_default_checksum_records,
    load_procedures,
    scan_destination,
)
from uzys_synth_consumer.ingestion.schema import (
    IngestionProcedure,
    IngestionReport,
    IngestionStatus,
)
from uzys_synth_consumer.ingestion.verifier import sha256_file

from .conftest import EXPECTED_PROCEDURE_IDS

# ---------------------------------------------------------------------
# Schema invariants
# ---------------------------------------------------------------------


class TestSchemaInvariants:
    def test_minimal_procedure_validates(self, minimal_procedure_dict: dict[str, Any]) -> None:
        proc = IngestionProcedure.model_validate(minimal_procedure_dict)
        assert proc.auth_required is True
        assert len(proc.steps) == 2

    def test_non_contiguous_steps_rejected(self, unordered_steps_plan: dict[str, Any]) -> None:
        with pytest.raises(ValidationError) as exc_info:
            IngestionProcedure.model_validate(unordered_steps_plan["procedures"]["test_source"])
        assert "1..N contiguous" in str(exc_info.value)

    def test_empty_steps_rejected(self, minimal_procedure_dict: dict[str, Any]) -> None:
        minimal_procedure_dict["steps"] = []
        with pytest.raises(ValidationError):
            IngestionProcedure.model_validate(minimal_procedure_dict)

    def test_no_data_status_with_files_rejected(
        self, minimal_procedure_dict: dict[str, Any]
    ) -> None:
        """The cross-field validator must catch the inconsistent combination."""
        proc = IngestionProcedure.model_validate(minimal_procedure_dict)
        from uzys_synth_consumer.ingestion.schema import FileIntegrity

        ghost_file = FileIntegrity(path=Path("ghost"), size_bytes=10, sha256="x" * 64)
        with pytest.raises(ValidationError):
            IngestionReport(
                source_id="test",
                procedure=proc,
                status=IngestionStatus.NO_DATA,
                files=[ghost_file],
            )


# ---------------------------------------------------------------------
# Loader contract
# ---------------------------------------------------------------------


class TestLoaderContract:
    def test_missing_file_raises_procedure_error(self, tmp_path: Path) -> None:
        with pytest.raises(ProcedureError) as exc_info:
            load_procedures(tmp_path / "nope.yaml")
        assert "not found" in str(exc_info.value).lower()

    def test_non_mapping_root_raises(self, tmp_path: Path) -> None:
        bad = tmp_path / "bad.yaml"
        bad.write_text("- list\n- not a mapping\n", encoding="utf-8")
        with pytest.raises(ProcedureError) as exc_info:
            load_procedures(bad)
        assert "procedures" in str(exc_info.value).lower()

    def test_missing_procedures_key_raises(self, tmp_path: Path) -> None:
        bad = tmp_path / "bad.yaml"
        bad.write_text("other_key: value\n", encoding="utf-8")
        with pytest.raises(ProcedureError) as exc_info:
            load_procedures(bad)
        assert "procedures" in str(exc_info.value).lower()

    def test_validation_error_wrapped_as_procedure_error(
        self, unordered_steps_plan: dict[str, Any], tmp_path: Path
    ) -> None:
        bad = tmp_path / "bad.yaml"
        bad.write_text(
            yaml.safe_dump(unordered_steps_plan, allow_unicode=True),
            encoding="utf-8",
        )
        with pytest.raises(ProcedureError) as exc_info:
            load_procedures(bad)
        assert "validation failed" in str(exc_info.value).lower()


# ---------------------------------------------------------------------
# Destination scanner
# ---------------------------------------------------------------------


class TestScanDestination:
    def test_missing_dir_returns_empty(self, tmp_path: Path) -> None:
        result = scan_destination("test", tmp_path / "nope")
        assert result == []

    def test_zero_byte_files_skipped(self, tmp_path: Path) -> None:
        """Zero-byte files are interrupted downloads — must not pollute the report."""
        dest = tmp_path / "data"
        dest.mkdir()
        (dest / "real.csv").write_bytes(b"real data")
        (dest / "zero.bin").write_bytes(b"")
        (dest / "nested").mkdir()
        (dest / "nested" / "real2.csv").write_bytes(b"more data")
        result = scan_destination("test", dest)
        assert {f.path.name for f in result} == {"real.csv", "real2.csv"}

    def test_sha256_computed_for_each_file(self, tmp_path: Path) -> None:
        dest = tmp_path / "data"
        dest.mkdir()
        (dest / "a.csv").write_bytes(b"aaaa")
        result = scan_destination("test", dest)
        assert len(result) == 1
        assert result[0].sha256 is not None
        assert len(result[0].sha256) == 64

    def test_expected_checksum_attached_when_supplied(self, tmp_path: Path) -> None:
        dest = tmp_path / "data"
        dest.mkdir()
        f = dest / "a.csv"
        f.write_bytes(b"aaaa")
        expected = "expected-digest" + "0" * 50
        result = scan_destination("test", dest, checksum_records={f: expected})
        assert result[0].expected_sha256 == expected


# ---------------------------------------------------------------------
# Report builder (status derivation)
# ---------------------------------------------------------------------


class TestBuildReport:
    def test_no_data_status_when_destination_empty(
        self, minimal_procedure_dict: dict[str, Any], empty_repo_root: Path
    ) -> None:
        proc = IngestionProcedure.model_validate(minimal_procedure_dict)
        report = build_report("test", proc, repo_root=empty_repo_root)
        assert report.status is IngestionStatus.NO_DATA
        assert report.files == []

    def test_needs_verification_when_files_present_without_checksums(
        self, minimal_procedure_dict: dict[str, Any], empty_repo_root: Path
    ) -> None:
        proc = IngestionProcedure.model_validate(minimal_procedure_dict)
        dest = empty_repo_root / proc.destination_dir
        dest.mkdir(parents=True)
        (dest / "a.csv").write_bytes(b"hello")
        report = build_report("test", proc, repo_root=empty_repo_root)
        assert report.status is IngestionStatus.NEEDS_VERIFICATION

    def test_verified_when_checksum_matches(
        self, minimal_procedure_dict: dict[str, Any], empty_repo_root: Path
    ) -> None:
        proc = IngestionProcedure.model_validate(minimal_procedure_dict)
        dest = empty_repo_root / proc.destination_dir
        dest.mkdir(parents=True)
        f = dest / "a.csv"
        f.write_bytes(b"hello")

        from uzys_synth_consumer.ingestion.verifier import sha256_file

        records = {f: sha256_file(f)}
        report = build_report("test", proc, checksum_records=records, repo_root=empty_repo_root)
        assert report.status is IngestionStatus.VERIFIED

    def test_mismatch_when_checksum_disagrees(
        self, minimal_procedure_dict: dict[str, Any], empty_repo_root: Path
    ) -> None:
        proc = IngestionProcedure.model_validate(minimal_procedure_dict)
        dest = empty_repo_root / proc.destination_dir
        dest.mkdir(parents=True)
        f = dest / "a.csv"
        f.write_bytes(b"hello")
        records = {f: "0" * 64}
        report = build_report("test", proc, checksum_records=records, repo_root=empty_repo_root)
        assert report.status is IngestionStatus.MISMATCH


class TestDefaultChecksumLoading:
    def test_default_path_uses_source_id(self) -> None:
        assert default_checksum_path("nia_digital_divide").name == "nia_digital_divide.sha256"
        assert (
            default_checksum_path("nia_digital_divide")
            .parent.as_posix()
            .endswith("scripts/checksum")
        )

    def test_missing_file_returns_empty(self, empty_repo_root: Path) -> None:
        result = load_default_checksum_records(
            "nope", base_dir=Path("data/raw/nope"), repo_root=empty_repo_root
        )
        assert result == {}

    def test_records_carry_absolute_paths_resolved_against_repo_root(
        self, minimal_procedure_dict: dict[str, Any], empty_repo_root: Path
    ) -> None:
        proc = IngestionProcedure.model_validate(minimal_procedure_dict)
        dest = empty_repo_root / proc.destination_dir
        dest.mkdir(parents=True)
        f = dest / "a.csv"
        f.write_bytes(b"hello")

        checksum_dir = empty_repo_root / "scripts" / "checksum"
        checksum_dir.mkdir(parents=True)
        checksum_file = checksum_dir / "test_source.sha256"
        checksum_file.write_text(
            sha256_file(f) + "  a.csv\n",
            encoding="utf-8",
        )

        records = load_default_checksum_records(
            "test_source",
            base_dir=proc.destination_dir,
            repo_root=empty_repo_root,
        )
        assert list(records.keys()) == [f]

    def test_records_consume_directly_into_build_report(
        self, minimal_procedure_dict: dict[str, Any], empty_repo_root: Path
    ) -> None:
        proc = IngestionProcedure.model_validate(minimal_procedure_dict)
        dest = empty_repo_root / proc.destination_dir
        dest.mkdir(parents=True)
        f = dest / "a.csv"
        f.write_bytes(b"hello")

        checksum_dir = empty_repo_root / "scripts" / "checksum"
        checksum_dir.mkdir(parents=True)
        checksum_file = checksum_dir / "test_source.sha256"
        checksum_file.write_text(
            sha256_file(f) + "  a.csv\n",
            encoding="utf-8",
        )

        records = load_default_checksum_records(
            "test_source",
            base_dir=proc.destination_dir,
            repo_root=empty_repo_root,
        )
        report = build_report(
            "test_source", proc, checksum_records=records, repo_root=empty_repo_root
        )
        assert report.status is IngestionStatus.VERIFIED


# ---------------------------------------------------------------------
# Real plan regression
# ---------------------------------------------------------------------


class TestRealPlanRegression:
    def test_real_plan_loads(self, real_plan_path: Path) -> None:
        procedures = load_procedures(real_plan_path)
        assert isinstance(procedures, dict)

    def test_real_plan_has_four_expected_sources(self, real_plan_path: Path) -> None:
        procedures = load_procedures(real_plan_path)
        assert set(procedures.keys()) == EXPECTED_PROCEDURE_IDS

    def test_every_procedure_has_at_least_one_step(self, real_plan_path: Path) -> None:
        procedures = load_procedures(real_plan_path)
        for source_id, proc in procedures.items():
            assert len(proc.steps) >= 1, f"{source_id} has no steps"

    def test_every_step_has_nonempty_description(self, real_plan_path: Path) -> None:
        procedures = load_procedures(real_plan_path)
        for source_id, proc in procedures.items():
            for step in proc.steps:
                assert step.description.strip(), f"{source_id} step {step.order} empty"
