"""CBC response schema, simulator, and I/O (Phase 3 — round-trip pipeline).

This module closes the CBC fielding loop:

    generate_cbc_design → export CSV → [fielding] → response CSV → import → estimator

The simulator generates synthetic choices from a fixed, documented MNL
utility function so the estimator's coefficient recovery can be regression-
tested without real survey data. When real fielding data arrives, it is
imported via the same :func:`read_responses_csv` path.

MNL choice model (McFadden 1974):

    P(choose j) = exp(V_j) / Σ_k exp(V_k)

    V_j = β'x_j

where x_j is the 14-dim dummy-encoded profile vector (see
:func:`uzys_synth_consumer.decision.cbc._encode_profile`) and β is the
part-worth vector. Choices are simulated by adding iid Gumbel(0,1) noise
and taking the argmax — the exact data-generating process assumed by
the conditional logit estimator.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from uzys_synth_consumer.decision.cbc import CBCDesign, _encode_profile

__all__ = [
    "CBC_COEF_NAMES",
    "RESPONSE_CSV_COLUMNS",
    "CBCResponse",
    "CBCResponseSet",
    "CBCResponseSimulatorConfig",
    "read_responses_csv",
    "read_responses_json",
    "responses_to_csv",
    "responses_to_json",
    "simulate_cbc_responses",
    "write_responses_csv",
    "write_responses_json",
]

# Coefficient names matching the 14-dim encoding from _encode_profile.
# Order MUST match _encode_profile column layout exactly.
CBC_COEF_NAMES: tuple[str, ...] = (
    "price_9900",
    "price_14900",
    "price_19900",
    "price_24900",
    "price_29900",
    "content_hollywood_movies",
    "content_sports_exclusive",
    "content_comprehensive",
    "ads_pre_show_only",
    "ads_standard",
    "quality_uhd_4k_hdr",
    "streams_two",
    "streams_four",
    "download_no",
)

RESPONSE_CSV_COLUMNS: tuple[str, ...] = (
    "respondent_id",
    "task_id",
    "chosen_profile_idx",
)


class CBCResponseSimulatorConfig(BaseModel):
    """Part-worth utilities for CBC response simulation.

    Values are part-worths relative to the reference level of each attribute
    (reference levels: price=5500, content=korean_drama_variety, ads=none,
    quality=fhd, streams=one, download=yes). Positive = increases utility.

    Defaults reflect realistic Korean OTT preferences: price sensitivity
    dominates (-0.3 to -2.5), comprehensive content and UHD quality are the
    strongest positive drivers, and ads are strongly disliked.
    """

    model_config = ConfigDict(extra="forbid")

    # Price (reference = 5500 KRW)
    price_9900: float = -0.3
    price_14900: float = -0.7
    price_19900: float = -1.2
    price_24900: float = -1.8
    price_29900: float = -2.5

    # Content (reference = korean_drama_variety)
    content_hollywood_movies: float = 0.15
    content_sports_exclusive: float = -0.10
    content_comprehensive: float = 0.50

    # Ads (reference = none)
    ads_pre_show_only: float = -0.40
    ads_standard: float = -0.90

    # Quality (reference = fhd)
    quality_uhd_4k_hdr: float = 0.70

    # Streams (reference = one)
    streams_two: float = 0.25
    streams_four: float = 0.40

    # Download (reference = yes)
    download_no: float = -0.20

    seed: int = 42

    def to_coefficients(self) -> np.ndarray:
        """Return part-worths as a 14-dim vector matching CBC_COEF_NAMES."""
        return np.array(
            [getattr(self, name) for name in CBC_COEF_NAMES], dtype=float
        )


class CBCResponse(BaseModel):
    """One respondent's choice in one CBC task."""

    model_config = ConfigDict(extra="forbid")

    respondent_id: str = Field(..., min_length=1)
    task_id: str = Field(..., min_length=1)
    chosen_profile_idx: int = Field(..., ge=0)


class CBCResponseSet(BaseModel):
    """Complete set of CBC responses from multiple respondents."""

    model_config = ConfigDict(extra="forbid")

    design_id: str = Field(..., min_length=1)
    responses: list[CBCResponse] = Field(..., min_length=1)
    n_respondents: int = Field(..., ge=1)
    n_tasks_per_respondent: int = Field(..., ge=1)
    seed: int = 0
    simulator_config_summary: str = ""


def simulate_cbc_responses(
    design: CBCDesign,
    n_respondents: int = 300,
    config: CBCResponseSimulatorConfig | None = None,
) -> CBCResponseSet:
    """Simulate CBC choices via MNL model with Gumbel noise.

    For each (respondent, task):
    1. Encode all profiles into the 14-dim part-worth space.
    2. Compute deterministic utility V_j = β'x_j.
    3. Add Gumbel(0,1) noise to get random utility.
    4. Choose argmax — this yields exact MNL choice probabilities.

    Args:
        design: The CBC experimental design (from :func:`generate_cbc_design`).
        n_respondents: Number of synthetic respondents.
        config: Part-worth utilities + random seed.

    Returns:
        A :class:`CBCResponseSet` with ``n_respondents x n_tasks`` responses.
    """
    if config is None:
        config = CBCResponseSimulatorConfig()

    betas = config.to_coefficients()
    rng = np.random.default_rng(config.seed)

    responses: list[CBCResponse] = []
    for r in range(n_respondents):
        respondent_id = f"R{r:04d}"
        for task in design.tasks:
            x_task = np.stack([_encode_profile(p) for p in task.profiles])
            utilities = x_task @ betas
            noise = rng.gumbel(0.0, 1.0, size=len(task.profiles))
            chosen = int(np.argmax(utilities + noise))
            responses.append(
                CBCResponse(
                    respondent_id=respondent_id,
                    task_id=task.task_id,
                    chosen_profile_idx=chosen,
                )
            )

    return CBCResponseSet(
        design_id=design.design_id,
        responses=responses,
        n_respondents=n_respondents,
        n_tasks_per_respondent=len(design.tasks),
        seed=config.seed,
        simulator_config_summary=json.dumps(
            config.model_dump(), ensure_ascii=False
        ),
    )


# ---------------------------------------------------------------------------
# CSV / JSON I/O
# ---------------------------------------------------------------------------


def responses_to_csv(response_set: CBCResponseSet) -> str:
    """Serialize a :class:`CBCResponseSet` to CSV string.

    Columns: respondent_id, task_id, chosen_profile_idx.
    Metadata (design_id, n_respondents, seed, etc.) is not stored in CSV —
    use JSON for full-fidelity round-trips.
    """
    import io

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(RESPONSE_CSV_COLUMNS)
    for r in response_set.responses:
        writer.writerow([r.respondent_id, r.task_id, r.chosen_profile_idx])
    return buf.getvalue()


def responses_to_json(response_set: CBCResponseSet) -> str:
    """Serialize a :class:`CBCResponseSet` to a JSON string."""
    return response_set.model_dump_json(indent=2)


def write_responses_csv(response_set: CBCResponseSet, path: str | Path) -> None:
    """Write a :class:`CBCResponseSet` to a CSV file."""
    Path(path).write_text(responses_to_csv(response_set), encoding="utf-8")


def write_responses_json(response_set: CBCResponseSet, path: str | Path) -> None:
    """Write a :class:`CBCResponseSet` to a JSON file."""
    Path(path).write_text(responses_to_json(response_set), encoding="utf-8")


def read_responses_csv(path: str | Path) -> CBCResponseSet:
    """Read a CBC response CSV file.

    The CSV must have columns: respondent_id, task_id, chosen_profile_idx.
    Returns a :class:`CBCResponseSet` with metadata inferred from the data
    (design_id is set to "imported" since CSV does not carry it).
    """
    p = Path(path)
    responses: list[CBCResponse] = []
    respondent_ids: set[str] = set()
    task_ids: set[str] = set()

    with p.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            resp = CBCResponse(
                respondent_id=row["respondent_id"],
                task_id=row["task_id"],
                chosen_profile_idx=int(row["chosen_profile_idx"]),
            )
            responses.append(resp)
            respondent_ids.add(resp.respondent_id)
            task_ids.add(resp.task_id)

    n_respondents = len(respondent_ids)
    n_tasks = len(task_ids)

    return CBCResponseSet(
        design_id="imported",
        responses=responses,
        n_respondents=n_respondents,
        n_tasks_per_respondent=n_tasks,
        seed=0,
        simulator_config_summary="imported from CSV",
    )


def read_responses_json(path: str | Path) -> CBCResponseSet:
    """Read a CBC response JSON file written by :func:`write_responses_json`."""
    data: dict[str, Any] = json.loads(Path(path).read_text(encoding="utf-8"))
    return CBCResponseSet.model_validate(data)
