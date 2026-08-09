"""Generic CBC engine — YAML-driven, category-agnostic.

Replaces the hardcoded OTT attributes in :mod:`cbc` with a configurable
system that works for any product category defined in YAML.

The design optimization (D-efficient coordinate descent) and all downstream
modules (estimator, WTP, market simulation, price optimization) work on
numpy arrays and are fully category-agnostic. Only this module needs to
know the attribute names and encoding rules.

Usage::

    config = load_category_config("config/cbc_categories/ecommerce.yaml")
    design = generate_generic_design(config, n_tasks=10, n_profiles=3)
    # design.tasks[0].profiles[0] → GenericProfile(delivery_fee_krw=0, ...)
    # encode_generic_profile(profile, config) → np.ndarray of dummy vars
    # → feed into fit_cbc_mnl, simulate_market_share, etc.
"""

from __future__ import annotations

import csv
import itertools
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from pydantic import BaseModel, ConfigDict, Field

__all__ = [
    "AttributeDef",
    "CategoryConfig",
    "GenericChoiceTask",
    "GenericDesign",
    "GenericDesignConfig",
    "GenericEstimationResult",
    "GenericMarketPoint",
    "GenericPriceOptimizationResult",
    "GenericPricePoint",
    "GenericProfile",
    "compute_generic_wtp",
    "default_betas",
    "encode_generic_profile",
    "fit_generic_mnl",
    "generate_generic_design",
    "get_coef_names",
    "load_category_config",
    "optimize_generic_price",
    "read_generic_responses_csv",
    "simulate_generic_market_share",
    "simulate_generic_responses",
    "write_generic_responses_csv",
]


class AttributeDef(BaseModel):
    """One attribute definition (e.g. delivery_speed)."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1)
    levels: list[str | int] = Field(..., min_length=2)
    type: str = Field(..., pattern="^(numeric|categorical)$")
    is_price: bool = False


class CategoryConfig(BaseModel):
    """Full category definition loaded from YAML."""

    model_config = ConfigDict(extra="allow")

    category: str = Field(..., min_length=1)
    description: str = ""
    attributes: list[AttributeDef] = Field(..., min_length=2)
    prior_betas: dict[str, float] | None = None

    @property
    def n_dummy_params(self) -> int:
        """Total dummy-coded parameters across all attributes."""
        total = 0
        for attr in self.attributes:
            if attr.type == "numeric":
                total += 1
            else:
                total += len(attr.levels) - 1
        return total

    @property
    def price_attr(self) -> AttributeDef | None:
        """The attribute marked as price (for WTP computation)."""
        for attr in self.attributes:
            if attr.is_price:
                return attr
        return None

    def coef_names(self) -> list[str]:
        """Coefficient names matching the dummy encoding."""
        names: list[str] = []
        for attr in self.attributes:
            if attr.type == "numeric":
                names.append(attr.name)
            else:
                for level in attr.levels[1:]:
                    names.append(f"{attr.name}_{level}")
        return names


class GenericProfile(BaseModel):
    """One product alternative with arbitrary attributes."""

    model_config = ConfigDict(extra="allow")

    def values(self, config: CategoryConfig) -> dict[str, str | int]:
        """Return attribute values as a dict."""
        return {attr.name: getattr(self, attr.name) for attr in config.attributes}


class GenericChoiceTask(BaseModel):
    """One CBC choice task with multiple product alternatives."""

    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(..., min_length=1)
    profiles: list[GenericProfile] = Field(..., min_length=2)


class GenericDesignConfig(BaseModel):
    """Generator input for a generic CBC design."""

    model_config = ConfigDict(extra="forbid")

    n_tasks: int = 10
    n_profiles: int = Field(default=3, ge=2)
    n_optimization_restarts: int = Field(default=10, ge=1)
    random_seed: int = 42


class GenericDesign(BaseModel):
    """Generated CBC design for a product category."""

    model_config = ConfigDict(extra="forbid")

    category: str
    tasks: list[GenericChoiceTask]
    config: GenericDesignConfig
    d_efficiency: float


# ---------------------------------------------------------------------------
# YAML loading
# ---------------------------------------------------------------------------


def load_category_config(yaml_path: str | Path) -> CategoryConfig:
    """Load a category definition from YAML."""
    data = yaml.safe_load(Path(yaml_path).read_text(encoding="utf-8"))
    return CategoryConfig(**data)


def default_betas(config: CategoryConfig) -> np.ndarray:
    """Generate domain-informed default part-worths for simulation.

    If the category YAML defines ``prior_betas``, those values are used
    directly (domain expert priors). Otherwise, domain heuristics produce
    reasonable defaults.
    """
    names = config.coef_names()

    if config.prior_betas:
        betas = np.zeros(len(names))
        price_name = config.price_attr.name if config.price_attr else ""
        for i, name in enumerate(names):
            if name in config.prior_betas:
                betas[i] = config.prior_betas[name]
            elif name == price_name:
                betas[i] = -0.0003
            else:
                betas[i] = 0.0
        return betas

    betas = np.zeros(len(names))
    price_name = config.price_attr.name if config.price_attr else ""
    for i, name in enumerate(names):
        if name == price_name:
            betas[i] = -0.0003
        else:
            lowered = name.lower()
            if any(w in lowered for w in ("ad_", "advertisement", "promotion")):
                betas[i] = -0.15
            elif any(w in lowered for w in ("limited", "basic", "free", "none", "low")):
                betas[i] = -0.10
            elif any(w in lowered for w in ("premium", "ultra", "pro", "advanced", "high")):
                betas[i] = +0.15
            else:
                betas[i] = 0.15 * ((-1) ** i)
    return betas


# ---------------------------------------------------------------------------
# Encoding
# ---------------------------------------------------------------------------


def encode_generic_profile(
    profile: GenericProfile | dict[str, Any],
    config: CategoryConfig,
) -> np.ndarray:
    """Dummy-encode one profile into a parameter vector.

    For categorical attributes: K-1 dummies (first level = reference, dropped).
    For numeric attributes: single continuous value.

    Column order matches :meth:`CategoryConfig.coef_names`.
    """
    if isinstance(profile, GenericProfile):
        raw = {attr.name: getattr(profile, attr.name) for attr in config.attributes}
    else:
        raw = profile

    vec: list[float] = []
    for attr in config.attributes:
        val = raw[attr.name]
        if attr.type == "numeric":
            vec.append(float(val))
        else:
            levels = [str(lv) for lv in attr.levels]
            if str(val) not in levels:
                raise ValueError(
                    f"Value '{val}' not in levels {levels} for attribute '{attr.name}'"
                )
            idx = levels.index(str(val))
            for j in range(1, len(levels)):
                vec.append(1.0 if idx == j else 0.0)
    return np.array(vec, dtype=float)


def get_coef_names(config: CategoryConfig) -> list[str]:
    """Return coefficient names for this category."""
    return config.coef_names()


# ---------------------------------------------------------------------------
# Design generation (D-efficient coordinate descent)
# ---------------------------------------------------------------------------


_MAX_SWEEPS = 5


def _build_candidate_set(config: CategoryConfig) -> list[dict[str, Any]]:
    """Build the full-factorial candidate set."""
    level_lists = [attr.levels for attr in config.attributes]
    candidates: list[dict[str, Any]] = []
    for combo in itertools.product(*level_lists):
        entry: dict[str, Any] = {}
        for attr, level in zip(config.attributes, combo, strict=True):
            entry[attr.name] = level
        candidates.append(entry)
    return candidates


def generate_generic_design(
    config: CategoryConfig,
    design_config: GenericDesignConfig | None = None,
) -> GenericDesign:
    """Generate a D-efficient CBC design via multi-restart coordinate descent.

    Under the null prior (beta=0), maximizing D-efficiency produces a
    near-orthogonal main-effects design. Works for any category defined
    in the YAML config.
    """
    if design_config is None:
        design_config = GenericDesignConfig()

    n_params = config.n_dummy_params
    candidates_raw = _build_candidate_set(config)
    X_candidates = np.stack(
        [encode_generic_profile(c, config) for c in candidates_raw]
    )
    n_candidates = len(candidates_raw)

    best_d_eff = -1.0
    best_design_idx: np.ndarray = np.empty((design_config.n_tasks, design_config.n_profiles), dtype=int)

    for restart in range(design_config.n_optimization_restarts):
        rng = np.random.default_rng(design_config.random_seed + restart)
        design_idx = np.stack(
            [
                rng.choice(n_candidates, size=design_config.n_profiles, replace=False)
                for _ in range(design_config.n_tasks)
            ]
        )

        task_infos = np.stack(
            [_task_info(X_candidates[design_idx[t]], n_params, design_config.n_profiles) for t in range(design_config.n_tasks)]
        )
        info_total = task_infos.sum(axis=0)

        for _ in range(_MAX_SWEEPS):
            improved = False
            for t in range(design_config.n_tasks):
                info_base = info_total - task_infos[t]
                task_rows = X_candidates[design_idx[t]]
                for j in range(design_config.n_profiles):
                    batched = np.empty((n_candidates, design_config.n_profiles, n_params))
                    batched[:] = task_rows
                    batched[:, j, :] = X_candidates

                    centered = batched - batched.mean(axis=1, keepdims=True)
                    infos = np.einsum("bnj,bnk->bjk", centered, centered) / design_config.n_profiles
                    dets = np.linalg.det(info_base + infos)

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

        d_eff = _compute_d_eff(info_total, n_params)
        if d_eff > best_d_eff:
            best_d_eff = d_eff
            best_design_idx = design_idx.copy()

    tasks = [
        GenericChoiceTask(
            task_id=f"task-{t:03d}",
            profiles=[
                GenericProfile(**candidates_raw[int(best_design_idx[t, j])])
                for j in range(design_config.n_profiles)
            ],
        )
        for t in range(design_config.n_tasks)
    ]

    return GenericDesign(
        category=config.category,
        tasks=tasks,
        config=design_config,
        d_efficiency=best_d_eff,
    )


def _task_info(
    X_task: np.ndarray, n_params: int, n_profiles: int
) -> np.ndarray:
    """Within-task Fisher information under null prior."""
    centered = X_task - X_task.mean(axis=0, keepdims=True)
    info: np.ndarray = (centered.T @ centered) / n_profiles
    return info


def _compute_d_eff(info_matrix: np.ndarray, n_params: int) -> float:
    """D-efficiency = det(info)^(1/p)."""
    try:
        det = float(np.linalg.det(info_matrix))
    except np.linalg.LinAlgError:
        return 0.0
    if det <= 0.0:
        return 0.0
    return float(det ** (1.0 / n_params))


# ---------------------------------------------------------------------------
# Generic response simulator
# ---------------------------------------------------------------------------


def simulate_generic_responses(
    design: GenericDesign,
    config: CategoryConfig,
    betas: np.ndarray,
    n_respondents: int = 200,
    seed: int = 42,
) -> list[tuple[str, str, int]]:
    """Simulate CBC choices using provided part-worths.

    Args:
        design: Generated CBC design.
        config: Category configuration (for encoding).
        betas: Part-worth vector matching ``config.coef_names()``.
        n_respondents: Number of synthetic respondents.
        seed: Random seed.

    Returns:
        List of ``(respondent_id, task_id, chosen_profile_idx)`` tuples.
    """
    rng = np.random.default_rng(seed)
    responses: list[tuple[str, str, int]] = []
    for r in range(n_respondents):
        rid = f"R{r:04d}"
        for task in design.tasks:
            x_task = np.stack(
                [encode_generic_profile(p, config) for p in task.profiles]
            )
            utilities = x_task @ betas
            noise = rng.gumbel(0.0, 1.0, size=len(task.profiles))
            chosen = int(np.argmax(utilities + noise))
            responses.append((rid, task.task_id, chosen))
    return responses


# ---------------------------------------------------------------------------
# Generic estimator
# ---------------------------------------------------------------------------


class GenericEstimationResult:
    """Conditional-logit results for a generic CBC category."""

    __slots__ = (
        "category",
        "coef",
        "coef_names",
        "cov",
        "log_likelihood",
        "n_obs",
    )

    def __init__(
        self,
        coef: np.ndarray,
        coef_names: list[str],
        cov: np.ndarray,
        log_likelihood: float,
        n_obs: int,
        category: str,
    ) -> None:
        self.coef = coef
        self.coef_names = coef_names
        self.cov = cov
        self.log_likelihood = log_likelihood
        self.n_obs = n_obs
        self.category = category

    @property
    def std_errors(self) -> np.ndarray:
        return np.sqrt(np.diag(self.cov))

    def coef_dict(self) -> dict[str, float]:
        return dict(zip(self.coef_names, self.coef.tolist(), strict=True))


def fit_generic_mnl(
    design: GenericDesign,
    config: CategoryConfig,
    responses: list[tuple[str, str, int]],
) -> GenericEstimationResult:
    """Fit conditional logit on generic CBC response data.

    Args:
        design: The CBC experimental design.
        config: Category configuration (for encoding profiles).
        responses: List of ``(respondent_id, task_id, chosen_idx)``.

    Returns:
        :class:`GenericEstimationResult` with recovered part-worths.
    """
    from statsmodels.discrete.conditional_models import ConditionalLogit

    task_lookup = {t.task_id: t for t in design.tasks}

    seen: set[tuple[str, str]] = set()
    response_lookup: dict[tuple[str, str], int] = {}
    for rid, tid, chosen in responses:
        key = (rid, tid)
        if key in seen:
            raise ValueError(
                f"Duplicate response for respondent={rid}, task={tid}"
            )
        seen.add(key)
        response_lookup[key] = chosen

    endog: list[int] = []
    exog_rows: list[np.ndarray] = []
    groups: list[str] = []

    for (rid, tid), chosen_idx in response_lookup.items():
        if tid not in task_lookup:
            continue
        task = task_lookup[tid]
        if not (0 <= chosen_idx < len(task.profiles)):
            raise ValueError(
                f"chosen_idx={chosen_idx} out of range [0, {len(task.profiles)}) "
                f"for respondent={rid}, task={tid}"
            )
        for j, profile in enumerate(task.profiles):
            endog.append(1 if j == chosen_idx else 0)
            exog_rows.append(encode_generic_profile(profile, config))
            groups.append(f"{rid}|{tid}")

    y = np.array(endog, dtype=int)
    X = np.stack(exog_rows)
    g = np.array(groups)

    model = ConditionalLogit(y, X, groups=g)
    result = model.fit(method="bfgs", disp=False, maxiter=200)

    if hasattr(result, "mle_retvals") and isinstance(result.mle_retvals, dict) and not result.mle_retvals.get("converged", True):
            import warnings
            warnings.warn(
                f"Conditional logit did not converge for category '{config.category}'. "
                f"Results may be unreliable.",
                UserWarning,
                stacklevel=2,
            )

    return GenericEstimationResult(
        coef=np.asarray(result.params, dtype=float),
        coef_names=config.coef_names(),
        cov=np.asarray(result.cov_params(), dtype=float),
        log_likelihood=float(result.llf),
        n_obs=len(response_lookup),
        category=config.category,
    )


# ---------------------------------------------------------------------------
# WTP computation
# ---------------------------------------------------------------------------


def compute_generic_wtp(
    result: GenericEstimationResult,
    config: CategoryConfig,
) -> dict[str, float]:
    """Compute willingness-to-pay for each non-price attribute.

    WTP[i] = -coef_i / coef_price, expressed in the price attribute's units.

    Args:
        result: Fitted estimation result.
        config: Category configuration (must have a price attribute).

    Returns:
        Dict mapping attribute name → WTP value.  Returns empty dict if no
        price attribute is defined.  ``inf`` signals a near-zero price coef.
    """
    price_attr = config.price_attr
    if price_attr is None:
        return {}

    price_idx = result.coef_names.index(price_attr.name)
    price_coef = float(result.coef[price_idx])
    if abs(price_coef) < 1e-10:
        return {name: float("inf") for name in result.coef_names if name != price_attr.name}

    wtp: dict[str, float] = {}
    for i, name in enumerate(result.coef_names):
        if name == price_attr.name:
            continue
        wtp[name] = -float(result.coef[i]) / price_coef
    return wtp


# ---------------------------------------------------------------------------
# Response I/O (CSV)
# ---------------------------------------------------------------------------


def write_generic_responses_csv(
    responses: list[tuple[str, str, int]],
    path: str | Path,
) -> None:
    """Write generic CBC responses to a CSV file.

    Args:
        responses: List of ``(respondent_id, task_id, chosen_profile_idx)``.
        path: Output file path.
    """
    p = Path(path)
    with p.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["respondent_id", "task_id", "chosen_profile_idx"])
        for rid, tid, chosen in responses:
            writer.writerow([rid, tid, chosen])


def read_generic_responses_csv(path: str | Path) -> list[tuple[str, str, int]]:
    """Read generic CBC responses from a CSV file.

    The CSV must have columns: respondent_id, task_id, chosen_profile_idx.

    Args:
        path: Input file path.

    Returns:
        List of ``(respondent_id, task_id, chosen_profile_idx)`` tuples.
    """
    p = Path(path)
    responses: list[tuple[str, str, int]] = []
    with p.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            responses.append(
                (row["respondent_id"], row["task_id"], int(row["chosen_profile_idx"]))
            )
    return responses


# ---------------------------------------------------------------------------
# Market simulation (MNL share-of-preference)
# ---------------------------------------------------------------------------


def simulate_generic_market_share(
    result: GenericEstimationResult,
    config: CategoryConfig,
    products: list[tuple[str, GenericProfile]],
) -> dict[str, float]:
    """Predict market shares for competing products via MNL choice rule.

    share_j = exp(V_j) / sum_k exp(V_k), where V = X @ betas.

    Args:
        result: Fitted estimation result with part-worths.
        config: Category configuration (for encoding profiles).
        products: List of (product_name, profile) pairs.

    Returns:
        Dict mapping product names to predicted shares (sum = 1.0).
    """
    names = [name for name, _ in products]
    profiles = [profile for _, profile in products]
    x_matrix = np.stack([encode_generic_profile(p, config) for p in profiles])
    utilities = x_matrix @ result.coef
    exp_u = np.exp(utilities - utilities.max())
    shares = exp_u / exp_u.sum()
    return {names[i]: float(shares[i]) for i in range(len(names))}


# ---------------------------------------------------------------------------
# Price optimization (revenue-maximizing sweep)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GenericPricePoint:
    """One row in a generic price-optimization ladder."""

    price: float
    share: float
    revenue: int


@dataclass(frozen=True)
class GenericMarketPoint:
    """One product's market share result."""

    name: str
    share: float


@dataclass(frozen=True)
class GenericPriceOptimizationResult:
    """Output of :func:`optimize_generic_price`."""

    ladder: tuple[GenericPricePoint, ...]
    optimal_price: float
    optimal_share: float
    optimal_revenue: int
    market_size: int
    price_unit: str


def optimize_generic_price(
    result: GenericEstimationResult,
    config: CategoryConfig,
    focal_product: GenericProfile,
    competitors: list[tuple[str, GenericProfile]] | None = None,
    market_size: int = 1_000_000,
) -> GenericPriceOptimizationResult:
    """Find the revenue-maximizing price for a focal product.

    Sweeps the focal product across all price levels defined in the YAML
    config, computing market share and expected revenue at each point::

        revenue = price * share * market_size

    Args:
        result: Fitted estimation result with part-worths.
        config: Category configuration (must have a price attribute).
        focal_product: Product template; its price attribute is overridden
            with each YAML-defined price level.
        competitors: Fixed competitor set as (name, profile) pairs.
        market_size: Total addressable market in customers.

    Returns:
        :class:`GenericPriceOptimizationResult` with full ladder and optimum.
    """
    price_attr = config.price_attr
    if price_attr is None:
        raise ValueError(f"Category '{config.category}' has no price attribute")
    if competitors is None:
        competitors = []

    price_name = price_attr.name
    price_levels = [float(lv) for lv in price_attr.levels]

    ladder: list[GenericPricePoint] = []
    for price in price_levels:
        variant = focal_product.model_copy(update={price_name: price})
        products = [("focal", variant), *list(competitors)]
        shares = simulate_generic_market_share(result, config, products)
        focal_share = shares["focal"]
        revenue = int(price * focal_share * market_size)
        ladder.append(GenericPricePoint(price=price, share=focal_share, revenue=revenue))

    best = max(ladder, key=lambda p: p.revenue)

    return GenericPriceOptimizationResult(
        ladder=tuple(ladder),
        optimal_price=best.price,
        optimal_share=best.share,
        optimal_revenue=best.revenue,
        market_size=market_size,
        price_unit=price_name,
    )
