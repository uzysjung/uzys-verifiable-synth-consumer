"""SHA-256 helpers for raw-microdata verification.

Kept separate from ``planner.py`` so that ``sha256_file`` can be tested and
reused without dragging in the YAML loader.
"""

from __future__ import annotations

import hashlib
import hmac
from pathlib import Path

__all__ = [
    "DEFAULT_CHUNK_BYTES",
    "ChecksumLoadError",
    "load_checksum_records",
    "parse_checksum_line",
    "sha256_file",
    "verify_against",
]

# 1 MiB — large enough to amortise syscall overhead, small enough that
# memory pressure stays flat even on a hundred-GB corpus walk.
DEFAULT_CHUNK_BYTES = 1024 * 1024


def sha256_file(path: Path, chunk_bytes: int = DEFAULT_CHUNK_BYTES) -> str:
    """Stream a file through SHA-256 and return the hex digest.

    Streaming matters here: MDIS exports can reach tens of MB and the KISDI
    panel's longitudinal file set can exceed 100 MB. Reading the whole file
    into memory would work for now and break later — the streaming form is
    not harder to write.
    """
    if not path.is_file():
        raise FileNotFoundError(f"Cannot hash missing file: {path}")

    hasher = hashlib.sha256()
    with path.open("rb") as fp:
        while True:
            chunk = fp.read(chunk_bytes)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def verify_against(actual_sha256: str, expected_sha256: str) -> bool:
    """Constant-time SHA-256 comparison.

    ``hmac.compare_digest`` is used to keep this safe even if the digest ever
    ends up guarding something more sensitive than a local cache check. The
    cost is negligible and the habit is good.
    """
    if len(actual_sha256) != len(expected_sha256):
        return False
    return hmac.compare_digest(actual_sha256, expected_sha256)


def parse_checksum_line(line: str) -> tuple[str, str] | None:
    """Parse one line of a ``sha256sum``-format checksum file.

    The standard format is ``<64-hex-sha256>  <filename>`` (two spaces). We
    also tolerate ``*`` between the spaces (binary mode marker) and leading
    ``./`` on the filename.

    Returns ``None`` for blank or comment lines so callers can iterate a
    whole file without filtering.
    """
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return None

    parts = stripped.split(None, 1)
    if len(parts) != 2:
        return None

    digest, filename = parts
    if len(digest) != 64:
        return None
    try:
        int(digest, 16)
    except ValueError:
        return None

    filename = filename.lstrip("*").lstrip("./").strip()
    if not filename:
        return None
    return digest, filename


class ChecksumLoadError(Exception):
    """Raised when a checksum file cannot be parsed."""


def load_checksum_records(
    checksum_file: Path, base_dir: Path
) -> dict[Path, str]:
    """Parse a sha256sum-format file into ``{absolute_path -> expected_digest}``.

    The filenames inside the checksum file are interpreted relative to
    ``base_dir`` (typically ``data/raw/{source}/``). Returns an empty dict
    for a missing file — callers may treat "no checksum file yet" as
    NEEDS_VERIFICATION rather than as a hard error.
    """
    if not checksum_file.exists():
        return {}

    records: dict[Path, str] = {}
    try:
        text = checksum_file.read_text(encoding="utf-8")
    except OSError as exc:
        raise ChecksumLoadError(
            f"Unable to read checksum file {checksum_file}: {exc}"
        ) from exc

    for _line_no, raw_line in enumerate(text.splitlines(), start=1):
        parsed = parse_checksum_line(raw_line)
        if parsed is None:
            continue
        digest, relative = parsed
        records[base_dir / relative] = digest
    return records
