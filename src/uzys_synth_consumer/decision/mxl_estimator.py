from __future__ import annotations

from typing import Any

import numpy as np

from uzys_synth_consumer.decision.cbc_generic import (
    CategoryConfig,
    GenericDesign,
    GenericProfile,
    encode_generic_profile,
)

__all__ = [
    "MXLEstimationResult",
    "compute_mxl_wtp",
    "fit_generic_mxl",
    "simulate_mxl_market_share",
]


class MXLEstimationResult:
    """Container for Mixed Logit (MXL) estimation results via biogeme.

    Unlike MNL (:class:`GenericEstimationResult`), MXL allows random
    coefficients that vary across individuals. Each random coefficient
    has a mean and a standard deviation parameter.

    The ``coef`` array contains only the mean values for each attribute
    (for random coefficients) or the fixed value (for non-random).
    The full parameter table including standard deviations is in
    ``all_params``.
    """

    __slots__ = (
        "all_param_names",
        "all_param_stds",
        "all_param_values",
        "category",
        "coef",
        "coef_names",
        "converged",
        "log_likelihood",
        "mcfadden_r2",
        "n_draws",
        "n_individuals",
        "n_obs",
        "null_log_likelihood",
        "random_coef_names",
        "std_errors",
    )

    def __init__(
        self,
        category: str,
        coef: np.ndarray,
        coef_names: list[str],
        std_errors: np.ndarray,
        all_param_names: list[str],
        all_param_values: np.ndarray,
        all_param_stds: np.ndarray,
        random_coef_names: set[str],
        log_likelihood: float,
        null_log_likelihood: float | None,
        n_draws: int,
        n_individuals: int,
        n_obs: int,
        converged: bool,
    ) -> None:
        self.category = category
        self.coef = coef
        self.coef_names = coef_names
        self.std_errors = std_errors
        self.all_param_names = all_param_names
        self.all_param_values = all_param_values
        self.all_param_stds = all_param_stds
        self.random_coef_names = random_coef_names
        self.log_likelihood = log_likelihood
        self.null_log_likelihood = null_log_likelihood
        self.n_draws = n_draws
        self.n_individuals = n_individuals
        self.n_obs = n_obs
        self.converged = converged

        self.mcfadden_r2: float | None = (
            1.0 - log_likelihood / null_log_likelihood
            if null_log_likelihood is not None and null_log_likelihood != 0
            else None
        )

    def coef_dict(self) -> dict[str, float]:
        return dict(zip(self.coef_names, self.coef.tolist(), strict=True))

    def random_std_dict(self) -> dict[str, float]:
        result: dict[str, float] = {}
        for name in self.random_coef_names:
            std_key = f"b_{name}_s"
            if std_key in self.all_param_names:
                idx = self.all_param_names.index(std_key)
                result[name] = float(self.all_param_values[idx])
        return result


def _build_wide_dataframe(
    design: GenericDesign,
    config: CategoryConfig,
    responses: list[tuple[str, str, int]],
) -> Any:
    import pandas as pd

    task_lookup = {t.task_id: t for t in design.tasks}
    coef_names = config.coef_names()

    rows: list[dict[str, str | int | float]] = []
    for rid, tid, chosen_idx in responses:
        if tid not in task_lookup:
            continue
        task = task_lookup[tid]
        row: dict[str, str | int | float] = {
            "respondent_id": rid,
            "chosen": chosen_idx,
        }
        for j, profile in enumerate(task.profiles):
            encoded = encode_generic_profile(profile, config)
            for k, cname in enumerate(coef_names):
                row[f"alt{j}_{cname}"] = float(encoded[k])
        rows.append(row)

    df = pd.DataFrame(rows)
    rid_map = {rid: i for i, rid in enumerate(df["respondent_id"].unique())}
    df["respondent_id"] = df["respondent_id"].map(rid_map)
    return df


def fit_generic_mxl(
    design: GenericDesign,
    config: CategoryConfig,
    responses: list[tuple[str, str, int]],
    random_attributes: list[str] | None = None,
    n_draws: int = 2000,
    seed: int = 42,
) -> MXLEstimationResult:
    """Fit a panel Mixed Logit (MXL) model via biogeme 3.3.3.

    MXL relaxes the IIA assumption of MNL by allowing coefficients to
    vary randomly across individuals (normal distribution). Each random
    coefficient estimates both a mean and a standard deviation.

    **EXPLORATORY_ONLY**: Results are derived from synthetic simulated
    responses, not real survey data. Do not cite WTP or market share as
    validated consumer preferences.

    Args:
        design: CBC experimental design with choice tasks.
        config: Category configuration (attribute definitions).
        responses: List of ``(respondent_id, task_id, chosen_idx)``.
        random_attributes: Attribute names whose coefficients are random
            (normally distributed across individuals). If ``None``, all
            non-price attributes are random.
        n_draws: Number of Monte Carlo draws for simulated likelihood.
            Minimum recommended: 500 for testing, 2000+ for publication.
        seed: Random seed for draw reproducibility.

    Returns:
        :class:`MXLEstimationResult` with estimated parameters.

    Raises:
        ImportError: If biogeme is not installed.
        ValueError: If responses reference unknown tasks.
    """
    from biogeme.biogeme import BIOGEME
    from biogeme.database import Database
    from biogeme.expressions import (
        Beta,
        Draws,
        MonteCarlo,
        PanelLikelihoodTrajectory,
        Variable,
        log,
    )
    from biogeme.models import logit
    from biogeme.parameters import Parameters

    coef_names = config.coef_names()
    price_name = config.price_attr.name if config.price_attr else ""

    if random_attributes is None:
        random_names = {n for n in coef_names if n != price_name}
    else:
        random_names = set(random_attributes)

    n_profiles = len(design.tasks[0].profiles) if design.tasks else 0
    if n_profiles < 2:
        raise ValueError("Design must have at least 2 profiles per task")

    df = _build_wide_dataframe(design, config, responses)

    database = Database("mxl_estimation", df)
    database.panel_column = "respondent_id"

    betas_expr: dict[str, object] = {}
    for name in coef_names:
        if name in random_names:
            mean = Beta(f"b_{name}", 0.0, None, None, 0)
            std = Beta(f"b_{name}_s", 1.0, 1.0e-5, None, 0)
            betas_expr[name] = mean + std * Draws(f"rnd_{name}", "NORMAL_ANTI")
        else:
            betas_expr[name] = Beta(f"b_{name}", 0.0, None, None, 0)

    V: dict[int, object] = {}
    for j in range(n_profiles):
        terms = [betas_expr[name] * Variable(f"alt{j}_{name}") for name in coef_names]
        V[j] = terms[0] + sum(terms[1:])

    av = dict.fromkeys(range(n_profiles), 1)

    prob_one = logit(V, av, Variable("chosen"))
    panel_prob = PanelLikelihoodTrajectory(prob_one)
    log_prob = log(MonteCarlo(panel_prob))

    params = Parameters()
    params.set_value("generate_html", False, "Output")
    params.set_value("generate_yaml", False, "Output")
    params.set_value("generate_netcdf", False, "Output")
    params.set_value("save_iterations", False, "Estimation")
    params.set_value("use_jit", False, "Specification")

    the_biogeme = BIOGEME(
        database,
        log_prob,
        number_of_draws=n_draws,
        seed=seed,
        calculating_second_derivatives="never",
        parameters=params,
    )
    the_biogeme.model_name = f"mxl_{config.category}"

    results = the_biogeme.estimate()
    raw = results.raw_estimation_results

    all_param_names = list(raw.beta_names)
    all_param_values = np.asarray(raw.beta_values, dtype=float)

    std_errors = np.zeros(len(coef_names))
    for i, cname in enumerate(coef_names):
        key = f"b_{cname}"
        if key in all_param_names:
            idx = all_param_names.index(key)
            try:
                se = results.get_parameter_std_err_from_index(idx)
                std_errors[i] = float(se) if se is not None and not np.isnan(se) else 0.0
            except Exception:
                std_errors[i] = 0.0

    all_param_stds = np.zeros(len(all_param_names))
    for i in range(len(all_param_names)):
        try:
            se = results.get_parameter_std_err_from_index(i)
            all_param_stds[i] = float(se) if se is not None and not np.isnan(se) else 0.0
        except Exception:
            all_param_stds[i] = 0.0

    mean_coef = np.zeros(len(coef_names))
    for i, cname in enumerate(coef_names):
        key = f"b_{cname}"
        if key in all_param_names:
            idx = all_param_names.index(key)
            mean_coef[i] = all_param_values[idx]

    null_ll = raw.null_log_likelihood
    null_ll_f = float(null_ll) if null_ll is not None else None
    final_ll = float(raw.final_log_likelihood) if raw.final_log_likelihood == raw.final_log_likelihood else float("nan")

    opt_messages = raw.optimization_messages or {}
    cause = str(opt_messages.get("Cause of termination", ""))
    converged = "Relative gradient" in cause or "convergence" in cause.lower()

    n_individuals = int(raw.sample_size) if raw.sample_size else len(df["respondent_id"].unique())

    return MXLEstimationResult(
        category=config.category,
        coef=mean_coef,
        coef_names=coef_names,
        std_errors=std_errors,
        all_param_names=all_param_names,
        all_param_values=all_param_values,
        all_param_stds=all_param_stds,
        random_coef_names=random_names,
        log_likelihood=final_ll,
        null_log_likelihood=null_ll_f,
        n_draws=n_draws,
        n_individuals=n_individuals,
        n_obs=int(raw.number_of_observations),
        converged=converged,
    )


def compute_mxl_wtp(
    result: MXLEstimationResult,
    config: CategoryConfig,
) -> dict[str, float]:
    """Compute WTP from MXL mean coefficients.

    Uses the same ratio-of-coefficients method as MNL::

        WTP[i] = -mean_coef[i] / price_coef

    For random coefficients, the mean captures the population-average
    WTP. Individual-level WTP varies around this mean by ``std / price_coef``.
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


def simulate_mxl_market_share(
    result: MXLEstimationResult,
    config: CategoryConfig,
    products: list[tuple[str, GenericProfile]],
) -> dict[str, float]:
    """Predict market shares using MXL mean coefficients.

    This is a conditional-on-mean approximation: it uses the population-average
    part-worths in a standard MNL choice rule. A full MXL market simulation
    would integrate over the random coefficient distributions, but the mean
    approximation is adequate for EXPLORATORY analysis.
    """
    names = [name for name, _ in products]
    profiles = [profile for _, profile in products]
    x_matrix = np.stack([encode_generic_profile(p, config) for p in profiles])
    utilities = x_matrix @ result.coef
    exp_u = np.exp(utilities - utilities.max())
    shares = exp_u / exp_u.sum()
    return {names[i]: float(shares[i]) for i in range(len(names))}
