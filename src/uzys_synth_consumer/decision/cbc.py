"""Choice-Based Conjoint (CBC) D-efficient experimental design generator.

CBC is the tradeoff-eval stage of the synthetic survey instrument: each task
presents 3 Korean OTT service profiles for attribute tradeoff. (ConceptCard
in the sibling module is the single-concept eval analogue.)

Under the null prior β=0, choice probabilities are uniform, so per-task
Fisher information reduces to within-task centered sum-of-outer-products —
exactly what an orthogonal main-effects design maximizes (Louviere/Flynn/
Marley 2015; Orme 2010).

Candidate set = full factorial over 6 Korean OTT attributes:
  price(6) x content(4) x ads(3) x quality(2) x streams(3) x download(2)
  = 864 profiles, dummy-coded to 14 parameters (reference level dropped).
Optimization is coordinate-descent over the discrete candidate set,
multi-restart, reproducible by seed.
"""

from __future__ import annotations

import itertools
from enum import StrEnum
from typing import Annotated

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, field_validator

__all__ = [
    "PRICE_LEVELS_KRW",
    "Ads",
    "CBCChoiceTask",
    "CBCDesign",
    "CBCDesignConfig",
    "ConcurrentStreams",
    "ContentLibrary",
    "OfflineDownload",
    "ServiceProfile",
    "VideoQuality",
    "generate_cbc_design",
]


class ContentLibrary(StrEnum):
    KOREAN_DRAMA_VARIETY = "korean_drama_variety"
    HOLLYWOOD_MOVIES = "hollywood_movies"
    SPORTS_EXCLUSIVE = "sports_exclusive"
    COMPREHENSIVE = "comprehensive"


class Ads(StrEnum):
    NONE = "none"
    PRE_SHOW_ONLY = "pre_show_only"
    STANDARD = "standard"


class VideoQuality(StrEnum):
    FHD = "fhd"
    UHD_4K_HDR = "uhd_4k_hdr"


class ConcurrentStreams(StrEnum):
    ONE = "one"
    TWO = "two"
    FOUR = "four"


class OfflineDownload(StrEnum):
    YES = "yes"
    NO = "no"


PRICE_LEVELS_KRW: tuple[int, ...] = (5500, 9900, 14900, 19900, 24900, 29900)

# Ordered levels for dummy encoding (index 0 = reference level, dropped).
_CONTENT_LEVELS: tuple[ContentLibrary, ...] = tuple(ContentLibrary)
_ADS_LEVELS: tuple[Ads, ...] = tuple(Ads)
_VIDEO_QUALITY_LEVELS: tuple[VideoQuality, ...] = tuple(VideoQuality)
_CONCURRENT_STREAMS_LEVELS: tuple[ConcurrentStreams, ...] = tuple(ConcurrentStreams)
_OFFLINE_DOWNLOAD_LEVELS: tuple[OfflineDownload, ...] = tuple(OfflineDownload)

_N_DUMMY_PARAMS = 14  # 5 price + 3 content + 2 ads + 1 quality + 2 streams + 1 download
_MAX_SWEEPS = 5


class ServiceProfile(BaseModel):
    """One OTT service alternative in a choice task."""

    model_config = ConfigDict(extra="forbid")

    monthly_price_krw: int
    content_library: ContentLibrary
    ads: Ads
    video_quality: VideoQuality
    concurrent_streams: ConcurrentStreams
    offline_download: OfflineDownload

    @field_validator("monthly_price_krw", mode="after")
    def _price_in_allowed_levels(cls, v: int) -> int:
        if v not in PRICE_LEVELS_KRW:
            raise ValueError(
                f"monthly_price_krw must be one of {PRICE_LEVELS_KRW}, got {v}"
            )
        return v


class CBCChoiceTask(BaseModel):
    """One CBC choice task presenting exactly 3 service alternatives."""

    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(..., min_length=1)
    profiles: list[ServiceProfile] = Field(..., min_length=3, max_length=3)


class CBCDesignConfig(BaseModel):
    """Generator input for a CBC experimental design."""

    model_config = ConfigDict(extra="forbid")

    n_tasks_per_respondent: Annotated[int, Field(ge=1)] = 10
    n_profiles_per_task: Annotated[int, Field(ge=2, le=4)] = 3
    n_planned_respondents: Annotated[int, Field(ge=1)] = 300
    random_seed: int = 42
    n_optimization_restarts: Annotated[int, Field(ge=1)] = 10


class CBCDesign(BaseModel):
    """Generated CBC experimental design with D-efficiency score."""

    model_config = ConfigDict(extra="forbid")

    design_id: str = Field(..., min_length=1)
    tasks: list[CBCChoiceTask] = Field(..., min_length=1)
    config: CBCDesignConfig
    d_efficiency: float
    prior_assumption: str = "null_prior_beta_zero"


def _encode_profile(profile: ServiceProfile) -> np.ndarray:
    """Dummy-encode one profile into the 14-dim design vector.

    Column order (reference level dropped per attribute):
      [0:5]   price          ref=5500             levels: 9900,14900,19900,24900,29900
      [5:8]   content        ref=korean_drama_... levels: hollywood,sports,comprehensive
      [8:10]  ads            ref=none             levels: pre_show_only,standard
      [10]    video_quality  ref=fhd              levels: uhd_4k_hdr
      [11:13] streams        ref=one              levels: two,four
      [13]    download       ref=yes              levels: no
    """
    v = np.zeros(_N_DUMMY_PARAMS, dtype=float)
    p_idx = PRICE_LEVELS_KRW.index(profile.monthly_price_krw)
    if p_idx > 0:
        v[p_idx - 1] = 1.0
    c_idx = _CONTENT_LEVELS.index(profile.content_library)
    if c_idx > 0:
        v[5 + c_idx - 1] = 1.0
    a_idx = _ADS_LEVELS.index(profile.ads)
    if a_idx > 0:
        v[8 + a_idx - 1] = 1.0
    if profile.video_quality is VideoQuality.UHD_4K_HDR:
        v[10] = 1.0
    s_idx = _CONCURRENT_STREAMS_LEVELS.index(profile.concurrent_streams)
    if s_idx > 0:
        v[11 + s_idx - 1] = 1.0
    if profile.offline_download is OfflineDownload.NO:
        v[13] = 1.0
    return v


def _task_info_matrix(X_task: np.ndarray) -> np.ndarray:
    """Within-task Fisher information under null prior (uniform choice probs).

    info_task = X_centered.T @ diag(1/n) @ X_centered,  shape (14, 14).
    """
    n = X_task.shape[0]
    centered = X_task - X_task.mean(axis=0, keepdims=True)
    # np.ndarray.__matmul__ is typed as returning Any in numpy stubs;
    # the annotation pins the result back to ndarray for mypy strict.
    info: np.ndarray = (centered.T @ centered) / n
    return info


def _compute_fisher_information(tasks: list[CBCChoiceTask]) -> np.ndarray:
    """Sum of per-task Fisher information matrices over all tasks."""
    info = np.zeros((_N_DUMMY_PARAMS, _N_DUMMY_PARAMS), dtype=float)
    for task in tasks:
        X_task = np.stack([_encode_profile(p) for p in task.profiles])
        info += _task_info_matrix(X_task)
    return info


def _compute_d_efficiency(info_matrix: np.ndarray) -> float:
    """D-efficiency = det(info)^(1/p); returns 0.0 for singular matrices."""
    try:
        det = float(np.linalg.det(info_matrix))
    except np.linalg.LinAlgError:
        return 0.0
    if det <= 0.0:
        return 0.0
    return float(det ** (1.0 / _N_DUMMY_PARAMS))


def _build_candidate_set() -> list[ServiceProfile]:
    """Build the 864-profile full-factorial candidate set."""
    candidates: list[ServiceProfile] = []
    for price, content, ads, quality, streams, download in itertools.product(
        PRICE_LEVELS_KRW,
        _CONTENT_LEVELS,
        _ADS_LEVELS,
        _VIDEO_QUALITY_LEVELS,
        _CONCURRENT_STREAMS_LEVELS,
        _OFFLINE_DOWNLOAD_LEVELS,
    ):
        candidates.append(
            ServiceProfile(
                monthly_price_krw=price,
                content_library=content,
                ads=ads,
                video_quality=quality,
                concurrent_streams=streams,
                offline_download=download,
            )
        )
    return candidates


def _optimize_one_restart(
    design_idx: np.ndarray,
    X_candidates: np.ndarray,
    n_profiles: int,
) -> tuple[np.ndarray, float]:
    """Coordinate-descent optimization for one random restart.

    For each slot, evaluates every candidate's effect on the full-design
    information determinant (batched) and keeps the best swap.
    """
    n_tasks = design_idx.shape[0]
    n_candidates = X_candidates.shape[0]

    task_infos = np.stack(
        [_task_info_matrix(X_candidates[design_idx[t]]) for t in range(n_tasks)]
    )
    info_total = task_infos.sum(axis=0)

    for _ in range(_MAX_SWEEPS):
        improved = False
        for t in range(n_tasks):
            # info_base = total info minus task t's contribution. Invariant
            # across slot swaps within task t (both info_total and
            # task_infos[t] shift by the same delta on each swap).
            info_base = info_total - task_infos[t]
            task_rows = X_candidates[design_idx[t]]
            for j in range(n_profiles):
                # Batched hypothetical task X for every candidate at slot j.
                batched = np.empty((n_candidates, n_profiles, _N_DUMMY_PARAMS))
                batched[:] = task_rows
                batched[:, j, :] = X_candidates

                centered = batched - batched.mean(axis=1, keepdims=True)
                infos = np.einsum("bnj,bnk->bjk", centered, centered) / n_profiles
                dets = np.linalg.det(info_base + infos)

                # Forbid candidates already elsewhere in this task (distinctness).
                forbidden = np.zeros(n_candidates, dtype=bool)
                forbidden[design_idx[t]] = True
                forbidden[design_idx[t, j]] = False
                valid = np.where(dets > 0, dets, -np.inf)
                valid[forbidden] = -np.inf

                current = int(design_idx[t, j])
                best = int(np.argmax(valid))
                if valid[best] > float(dets[current]):
                    design_idx[t, j] = best
                    task_rows[j] = X_candidates[best]
                    task_infos[t] = infos[best]
                    info_total = info_base + infos[best]
                    improved = True
        if not improved:
            break

    return design_idx, _compute_d_efficiency(info_total)


def generate_cbc_design(config: CBCDesignConfig | None = None) -> CBCDesign:
    """Generate a D-efficient CBC design via multi-restart coordinate descent.

    Under the null prior β=0, maximizing D-efficiency produces a near-orthogonal
    main-effects design. Each restart reseeds with ``config.random_seed + restart``
    so the output is fully reproducible.
    """
    if config is None:
        config = CBCDesignConfig()

    candidates = _build_candidate_set()
    X_candidates = np.stack([_encode_profile(p) for p in candidates])

    n_tasks = config.n_tasks_per_respondent
    n_profiles = config.n_profiles_per_task
    n_candidates = len(candidates)

    best_d_eff = -1.0
    best_design: np.ndarray = np.empty((n_tasks, n_profiles), dtype=int)
    best_restart = 0

    for restart in range(config.n_optimization_restarts):
        rng = np.random.default_rng(config.random_seed + restart)
        design_idx = np.stack(
            [
                rng.choice(n_candidates, size=n_profiles, replace=False)
                for _ in range(n_tasks)
            ]
        )
        design_idx, d_eff = _optimize_one_restart(design_idx, X_candidates, n_profiles)

        if d_eff > best_d_eff:
            best_d_eff = d_eff
            best_design = design_idx.copy()
            best_restart = restart

    tasks = [
        CBCChoiceTask(
            task_id=f"task-{t:03d}",
            profiles=[
                candidates[int(best_design[t, j])] for j in range(n_profiles)
            ],
        )
        for t in range(n_tasks)
    ]

    return CBCDesign(
        design_id=f"cbc-{config.random_seed}-{best_restart}",
        tasks=tasks,
        config=config,
        d_efficiency=best_d_eff,
    )
