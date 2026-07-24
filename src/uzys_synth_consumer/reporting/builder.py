"""Report builder — assembles upstream artifacts into a single report.

Consumes the JSON outputs of modules 5 (evaluation), 6 (decision), and
7 (llm) and wraps them into a ServiceEvaluationReport with provenance
metadata. The builder is the single place that assigns evidence tags
to each artifact, per docs/METHODOLOGY.md § 5.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from uzys_synth_consumer.reporting.schema import (
    EvidenceLevel,
    EvidenceTag,
    ReportArtifact,
    ReportProvenance,
    ServiceEvaluationReport,
)

if TYPE_CHECKING:
    pass

__all__ = ["ReportBuildError", "build_report"]


class ReportBuildError(RuntimeError):
    """Raised when upstream artifacts cannot be loaded or assembled."""


def build_report(
    *,
    service_name: str,
    validation_report_path: Path | None = None,
    decision_report_path: Path | None = None,
    qualitative_report_path: Path | None = None,
    evidence_level: EvidenceLevel = EvidenceLevel.EXPLORATORY_ONLY,
    data_sources: list[str] | None = None,
    n_eff: float | None = None,
    design_effect: float | None = None,
) -> ServiceEvaluationReport:
    """Assemble all available upstream artifacts into one report.

    At least one artifact path must be provided. Missing artifacts are
    silently omitted — the report is partial but still valid.
    """
    artifacts: list[ReportArtifact] = []

    if validation_report_path is not None:
        artifacts.append(
            _load_artifact(
                path=validation_report_path,
                artifact_type="validation",
                source_module="evaluation",
                evidence_tag=EvidenceTag.SIMULATED,
                summary_keys=["overall_status", "real_n", "synthetic_n", "design_effect", "n_eff"],
            )
        )

    if decision_report_path is not None:
        artifacts.append(
            _load_artifact(
                path=decision_report_path,
                artifact_type="decision",
                source_module="decision",
                evidence_tag=EvidenceTag.SIMULATED,
                summary_keys=["overall_provenance", "base_price_krw", "simulator_seed"],
            )
        )

    if qualitative_report_path is not None:
        artifacts.append(
            _load_artifact(
                path=qualitative_report_path,
                artifact_type="qualitative",
                source_module="llm",
                evidence_tag=EvidenceTag.LLM_INFERRED,
                summary_keys=["generator_mode", "defense_layers_applied"],
            )
        )

    if not artifacts:
        raise ReportBuildError(
            "At least one of validation/decision/qualitative report path is required"
        )

    provenance = ReportProvenance(
        evidence_level=evidence_level,
        data_sources=data_sources or [],
        n_eff=n_eff,
        design_effect=design_effect,
    )

    return ServiceEvaluationReport(
        service_name=service_name,
        provenance=provenance,
        artifacts=artifacts,
    )


def _load_artifact(
    *,
    path: Path,
    artifact_type: str,
    source_module: str,
    evidence_tag: EvidenceTag,
    summary_keys: list[str],
) -> ReportArtifact:
    if not path.exists():
        raise ReportBuildError(f"Artifact not found: {path}") from FileNotFoundError(path)

    raw_text = path.read_text(encoding="utf-8")
    try:
        raw_data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise ReportBuildError(f"Invalid JSON in {path}: {exc}") from exc

    summary = {k: raw_data.get(k) for k in summary_keys if k in raw_data}

    return ReportArtifact(
        artifact_type=artifact_type,
        source_module=source_module,
        evidence_tag=evidence_tag,
        summary=summary,
        raw_json=raw_text,
    )
