"""YAML loader + filesystem scanner for the ingestion plan.

Two responsibilities, kept separate on purpose:

* ``load_procedures`` — pure data load + Pydantic validation. No filesystem
  side effects beyond reading the YAML.
* ``scan_destination`` — walk a source's ``data/raw/{source}/`` directory
  and produce a list of files with computed SHA-256s.

Combining these would be convenient, but separating them keeps the planner
testable without touching the filesystem (the YAML can be loaded once, then
scans can be parameterised over tmp_paths).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import TypeAdapter, ValidationError

from uzys_synth_consumer.ingestion.schema import (
    FileIntegrity,
    IngestionProcedure,
    IngestionReport,
    IngestionStatus,
)
from uzys_synth_consumer.ingestion.verifier import (
    ChecksumLoadError,
    load_checksum_records,
    sha256_file,
)

__all__ = [
    "ProcedureError",
    "build_report",
    "default_checksum_path",
    "load_procedures",
    "scan_destination",
]

_DEFAULT_PLAN_PATH = Path("config") / "ingestion_plan.yaml"
_DEFAULT_CHECKSUM_DIR = Path("scripts") / "checksum"

# We avoid committing large binary data files; typical MDIS/KISDI exports
# are 5-50 MB, but anything is allowed as long as it is not zero-byte.
_ZERO_BYTE_SENTINEL = 0

_ProceduresAdapter: TypeAdapter[dict[str, IngestionProcedure]] = TypeAdapter(
    dict[str, IngestionProcedure]
)


class ProcedureError(Exception):
    """Raised when the ingestion plan YAML cannot be loaded or fails validation."""


def _resolve_path(path: Path | None, default: Path) -> Path:
    return path if path is not None else default


def load_procedures(path: Path | None = None) -> dict[str, IngestionProcedure]:
    """Load and validate ``config/ingestion_plan.yaml``.

    Returns a mapping of ``source_id -> IngestionProcedure``. The catalog's
    source IDs are NOT cross-checked here — that is the CLI's job (it has
    both objects in scope).
    """
    resolved = _resolve_path(path, _DEFAULT_PLAN_PATH)

    if not resolved.exists():
        raise ProcedureError(
            f"Ingestion plan not found: {resolved}"
        ) from FileNotFoundError(resolved)

    try:
        raw_text = resolved.read_text(encoding="utf-8")
    except OSError as exc:
        raise ProcedureError(f"Unable to read ingestion plan {resolved}: {exc}") from exc

    try:
        raw_data = yaml.safe_load(raw_text)
    except yaml.YAMLError as exc:
        raise ProcedureError(f"YAML parse error in {resolved}: {exc}") from exc

    if not isinstance(raw_data, dict) or "procedures" not in raw_data:
        raise ProcedureError(
            f"Ingestion plan root must contain a 'procedures' mapping; "
            f"got {type(raw_data).__name__} in {resolved}"
        )

    procedures_data: Any = raw_data["procedures"]
    if not isinstance(procedures_data, dict):
        raise ProcedureError(
            f"'procedures' must be a mapping, got {type(procedures_data).__name__}"
        )

    try:
        return _ProceduresAdapter.validate_python(procedures_data)
    except ValidationError as exc:
        raise ProcedureError(
            f"Schema validation failed for ingestion plan {resolved}:\n{exc}"
        ) from exc


def scan_destination(
    source_id: str, destination_dir: Path, checksum_records: dict[Path, str] | None = None
) -> list[FileIntegrity]:
    """Walk ``destination_dir`` and return one ``FileIntegrity`` per data file.

    Parameters
    ----------
    source_id:
        Used only for error context.
    destination_dir:
        The directory to scan. Missing directories return ``[]`` cleanly.
    checksum_records:
        Optional mapping of ``Path -> expected SHA-256``. When supplied, each
        scanned file is enriched with its expected checksum; otherwise
        ``expected_sha256`` stays ``None`` and the file's status is
        NEEDS_VERIFICATION.
    """
    if not destination_dir.exists():
        return []
    if not destination_dir.is_dir():
        raise ProcedureError(
            f"destination_dir for {source_id} is not a directory: {destination_dir}"
        )

    checksum_records = checksum_records or {}
    results: list[FileIntegrity] = []

    for path in sorted(destination_dir.rglob("*")):
        if not path.is_file():
            continue
        if path.stat().st_size == _ZERO_BYTE_SENTINEL:
            # Zero-byte files are almost always leftover placeholders from
            # interrupted downloads; skip them so they don't masquerade as
            # data and skew the verification report.
            continue
        results.append(
            FileIntegrity(
                path=path,
                size_bytes=path.stat().st_size,
                sha256=sha256_file(path),
                expected_sha256=checksum_records.get(path),
            )
        )

    return results


def _derive_status(files: list[FileIntegrity]) -> IngestionStatus:
    """Compute the overall status for a source from its file integrity list."""
    if not files:
        return IngestionStatus.NO_DATA
    if any(f.verified for f in files) and not any(
        f.expected_sha256 is not None and f.sha256 != f.expected_sha256 for f in files
    ):
        return IngestionStatus.VERIFIED
    if any(f.expected_sha256 is not None and f.sha256 != f.expected_sha256 for f in files):
        return IngestionStatus.MISMATCH
    return IngestionStatus.NEEDS_VERIFICATION


def build_report(
    source_id: str,
    procedure: IngestionProcedure,
    checksum_records: dict[Path, str] | None = None,
    repo_root: Path | None = None,
) -> IngestionReport:
    """Build a full ``IngestionReport`` for one source.

    The ``destination_dir`` field on the procedure is *relative to the repo
    root* (matching the YAML convention). Pass ``repo_root`` to override the
    default (the current working directory).
    """
    root = repo_root if repo_root is not None else Path.cwd()
    absolute_destination = root / procedure.destination_dir

    files = scan_destination(source_id, absolute_destination, checksum_records)
    status = _derive_status(files)

    return IngestionReport(
        source_id=source_id,
        procedure=procedure,
        status=status,
        files=files,
    )


def default_checksum_path(source_id: str) -> Path:
    """Return the conventional checksum path: ``scripts/checksum/{source}.sha256``."""
    return _DEFAULT_CHECKSUM_DIR / f"{source_id}.sha256"


def load_default_checksum_records(
    source_id: str, base_dir: Path, repo_root: Path | None = None
) -> dict[Path, str]:
    """Load checksums from the conventional path.

    Returns ``{}`` when the file does not exist yet (no data has been
    verified) so callers can treat this uniformly.

    ``base_dir`` may be relative or absolute. The returned dict keys are
    resolved against ``repo_root`` (or cwd) so they match the absolute paths
    produced by ``scan_destination``.
    """
    root = repo_root if repo_root is not None else Path.cwd()
    checksum_file = root / default_checksum_path(source_id)
    if not checksum_file.exists():
        return {}
    absolute_base = base_dir if base_dir.is_absolute() else (root / base_dir)
    try:
        return load_checksum_records(checksum_file, base_dir=absolute_base)
    except ChecksumLoadError:
        return {}
