"""Tests for ``uzys_synth_consumer.ingestion.verifier``."""

from __future__ import annotations

from pathlib import Path

import pytest

from uzys_synth_consumer.ingestion.verifier import (
    load_checksum_records,
    parse_checksum_line,
    sha256_file,
    verify_against,
)


class TestSha256File:
    def test_known_digest_matches(self, tmp_path: Path) -> None:
        """The empty-string SHA-256 is a fixed value — use it as a known vector."""
        f = tmp_path / "empty.bin"
        f.write_bytes(b"")
        assert sha256_file(f) == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    def test_streaming_consistent_with_one_shot(self, tmp_path: Path) -> None:
        """Streaming with chunk_bytes=1 must match the default chunk size."""
        f = tmp_path / "data.bin"
        f.write_bytes(b"uzys-verifiable-synth-consumer" * 1000)
        assert sha256_file(f, chunk_bytes=1) == sha256_file(f)

    def test_missing_file_raises(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            sha256_file(tmp_path / "nope.bin")


class TestVerifyAgainst:
    def test_matching_digests_return_true(self) -> None:
        d = "a" * 64
        assert verify_against(d, d) is True

    def test_different_digests_return_false(self) -> None:
        assert verify_against("a" * 64, "b" * 64) is False

    def test_different_lengths_return_false_without_comparison(self) -> None:
        """Length mismatch must short-circuit before ``compare_digest``."""
        assert verify_against("short", "longer") is False


class TestParseChecksumLine:
    def test_standard_format_parsed(self) -> None:
        line = "abc123def" + "0" * 55 + "  household_2025.csv"
        result = parse_checksum_line(line)
        assert result is not None
        digest, filename = result
        assert len(digest) == 64
        assert filename == "household_2025.csv"

    def test_binary_marker_star_stripped(self) -> None:
        line = "a" * 64 + " *data.bin"
        result = parse_checksum_line(line)
        assert result == ("a" * 64, "data.bin")

    def test_leading_dot_slash_stripped(self) -> None:
        line = "a" * 64 + "  ./2025/data.csv"
        result = parse_checksum_line(line)
        assert result == ("a" * 64, "2025/data.csv")

    def test_blank_line_returns_none(self) -> None:
        assert parse_checksum_line("   ") is None

    def test_comment_line_returns_none(self) -> None:
        assert parse_checksum_line("# this is a comment") is None

    def test_short_digest_returns_none(self) -> None:
        assert parse_checksum_line("abc  file.bin") is None

    def test_non_hex_digest_returns_none(self) -> None:
        # 64 chars but contains 'z' which is not hex
        bad = "z" * 64 + "  file.bin"
        assert parse_checksum_line(bad) is None


class TestLoadChecksumRecords:
    """``load_checksum_records`` parses a sha256sum file into absolute paths."""

    def test_missing_file_returns_empty_dict(self, tmp_path: Path) -> None:
        result = load_checksum_records(tmp_path / "nope.sha256", base_dir=tmp_path)
        assert result == {}

    def test_parses_to_absolute_paths(self, tmp_path: Path) -> None:
        checksum_file = tmp_path / "records.sha256"
        checksum_file.write_text(
            ("a" * 64) + "  2025/data.xlsx\n"
            "# comment line ignored\n" + ("b" * 64) + "  2025/other.csv\n",
            encoding="utf-8",
        )
        base = tmp_path / "raw"
        result = load_checksum_records(checksum_file, base_dir=base)
        assert set(result.keys()) == {
            base / "2025" / "data.xlsx",
            base / "2025" / "other.csv",
        }
        assert result[base / "2025" / "data.xlsx"] == "a" * 64
        assert result[base / "2025" / "other.csv"] == "b" * 64

    def test_handles_relative_base_dir(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Callers may pass a relative base_dir; the returned keys follow it verbatim."""
        checksum_file = tmp_path / "records.sha256"
        checksum_file.write_text("a" * 64 + "  data.xlsx\n", encoding="utf-8")
        monkeypatch.chdir(tmp_path)
        result = load_checksum_records(checksum_file, base_dir=Path("raw"))
        assert list(result.keys()) == [Path("raw") / "data.xlsx"]
