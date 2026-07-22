"""Raw-data ingestion module (Phase D, module 2/8).

Owns the manual download procedure for each Korean official source and the
local-file verification loop. Does NOT perform autonomous downloads — every
source requires portal authentication and one (KCA) requires a 10-business-day
review.
"""

from uzys_synth_consumer.ingestion.display import render_ingestion_report, status_to_style
from uzys_synth_consumer.ingestion.planner import (
    ProcedureError,
    build_report,
    load_procedures,
    scan_destination,
)
from uzys_synth_consumer.ingestion.schema import (
    FileIntegrity,
    IngestionProcedure,
    IngestionReport,
    IngestionStatus,
    IngestionStep,
)
from uzys_synth_consumer.ingestion.verifier import (
    DEFAULT_CHUNK_BYTES,
    parse_checksum_line,
    sha256_file,
    verify_against,
)

__all__ = [
    "DEFAULT_CHUNK_BYTES",
    "FileIntegrity",
    "IngestionProcedure",
    "IngestionReport",
    "IngestionStatus",
    "IngestionStep",
    "ProcedureError",
    "build_report",
    "load_procedures",
    "parse_checksum_line",
    "render_ingestion_report",
    "scan_destination",
    "sha256_file",
    "status_to_style",
    "verify_against",
]
