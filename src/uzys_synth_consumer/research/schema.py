"""Pydantic schemas for the data source catalog.

The catalog lives at ``config/data_sources.yaml`` and documents the four Korean
official microdata sources surveyed in Phase 1 (A1-A4): MDIS, KISDI, KCA, NIA.

Design notes
------------
The four sources are *genuinely heterogeneous*: MDIS exposes per-survey file
lists, KISDI exposes a panel design, KCA groups three sub-indicators, NIA
breaks down a sample across six population strata. A single flat schema would
either lose information or require so many optional fields as to be useless.

We therefore enforce strictness at two trust boundaries and tolerate
heterogeneity between them:

* ``CommonGovernance`` — the cross-source legal/pipeline rules — is fully
  typed because every field is contractually identical across sources.
* ``SourceMetadata`` requires only the two fields that genuinely exist for
  every source (``description``, ``operator``). Everything else is accepted
  via ``extra="allow"`` and accessed through ``model_extra`` when needed.

This keeps validation meaningful (a typo in ``redistributable: false`` is
caught) without forcing the YAML into a shape that misrepresents reality.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

__all__ = [
    "CommonGovernance",
    "SafeHarborPattern",
    "SourceMetadata",
    "SourcesCatalog",
]


class SafeHarborPattern(BaseModel):
    """What may and may not enter version control.

    These rules implement A10 (PIPA governance) — the raw microdata must
    never enter git; only download scripts, checksums, and metadata do.
    """

    model_config = ConfigDict(extra="forbid")

    committed_to_git: list[str]
    local_only_gitignored: list[str]
    verification: str


class CommonGovernance(BaseModel):
    """Cross-source governance rules (A10 — applies identically to all sources).

    Strict schema: a typo here affects every downstream consumer, so we fail
    loud rather than silently dropping the constraint.
    """

    model_config = ConfigDict(extra="forbid")

    redistributable: bool
    raw_data_in_git: bool
    citation_required: bool
    use_purpose_restriction: str
    reidentification_risk: str
    pipa_scope: str
    safe_harbor_pattern: SafeHarborPattern

    @field_validator("redistributable", "raw_data_in_git")
    @classmethod
    def _must_be_false(cls, v: bool) -> bool:
        """Raw microdata redistribution is forbidden by every source's license.

        MDIS: 통계법 Art 39; KISDI: 공공누리 Type 2 (sublicensing forbidden);
        KCA: academic-only; NIA: 공공저작물 Type 2. If any of these flips to
        ``true`` the entire pipeline's gitignore posture must be revisited.
        """
        if v is not False:
            raise ValueError(
                "Governance invariant violated: raw microdata must never be "
                "redistributable or committed to git (A10 / PIPA)."
            )
        return v


class SourceMetadata(BaseModel):
    """Per-source metadata.

    Only ``description`` and ``operator`` are required because those are the
    sole fields common to all four sources. Source-specific structure
    (portal URLs, survey lists, sample breakdowns, license details, etc.)
    is preserved in ``model_extra`` for display and downstream consumption.

    Accessing extras through ``model_extra`` keeps mypy strict mode happy:
    the boundary is explicit, not buried under ``getattr``.
    """

    model_config = ConfigDict(extra="allow")

    description: str = Field(..., min_length=1)
    operator: str = Field(..., min_length=1)
    latest_year: int | None = None

    def extra(self, key: str, default: object = None) -> object:
        """Typed accessor for source-specific fields.

        Returns ``default`` when the key is absent. We deliberately keep the
        return type ``object`` (not ``Any``) so callers must narrow it.
        """
        extras = self.model_extra or {}
        return extras.get(key, default)


class SourcesCatalog(BaseModel):
    """Top-level catalog wrapper."""

    model_config = ConfigDict(extra="forbid")

    sources: dict[str, SourceMetadata] = Field(..., min_length=1)
    common: CommonGovernance
