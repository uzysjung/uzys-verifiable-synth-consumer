# Wave 1 — A9 Choice Models & WTP (deep, relaunch)

- **Vehicle**: `task(category="deep")` → Sisyphus-Junior
- **task_id**: `bg_aec4f50b` / session `ses_0780e185fffe9fUjUKM2myvXoq`
- **Duration**: 9m 20s

## MVP RECOMMENDATION

**Mixed Logit (MXL) with Normal mixing on price + key feature coefficients, estimated by Maximum Simulated Likelihood (Halton draws), in `biogeme` as primary, `xlogit` as performance fallback.**

For the very first MVP (single-service, no competitive context), fall back to **binary logit via `statsmodels.MNLogit` or `sklearn.LogisticRegression`** as 1-day bootstrap, then promote to MXL once conjoint-style multi-alternative dataset exists.

### Why MXL over alternatives

| Criterion | Binary Logit | MNL | **MXL (chosen)** | Latent Class | HB-MNL |
|---|---|---|---|---|---|
| Heterogeneity | No | No (IIA) | **Yes (continuous)** | Yes (discrete) | Yes |
| CIs on WTP native | Asymptotic | Asymptotic | **OK** | OK | **Best (posterior)** |
| Implementation | Trivial | Trivial | **Biogeme/pylogit/xlogit** | biogeme | biogeme (PyMC) |
| Compute | Minutes | Minutes | **Min-hours** | Hours | Hours-days |
| Korean OTT precedent | Used (KCI 2019) | Used (Kim 2017) | **Dominant** (Kim 2021, Park 2024) | Rare | Rare |
| Upgrade to HB | Drop-in | Drop-in | **Drop-in** | Separate | — |

## A) WTP elicitation methods (statistical layer, NOT LLM)

| Method | Output | Demand curve | Feature WTP | Cost | Bias |
|---|---|---|---|---|---|
| **Van Westendorp PSM** (1976) | 4 price points (PMC/PME/IPP/OPP) | No | No | Low / 100-300 | Understates ceiling |
| **Gabor-Granger** (1966) | Revenue-optimal price | Yes | No | Low / 200-400 | Understates intent |
| **CBC Conjoint** (Louviere-Woodworth 1983) | Part-worths + market sim | Yes (via sim) | **Yes** | High / 300-500 | Slight over-state |
| Direct | Average WTP | No | No | Very low | Significantly understates |

**Industry consensus (Quali-Fi 2026, Advanis, Lab42, Conjointly, Ipsos 2023, Reforge 2024)**: for subscription tier pricing, **Van Westendorp → Conjoint (Deep Sequential)** pipeline.

## B) Discrete choice models — implementation landscape

| Package | Lang | Models | Speed |
|---|---|---|---|
| **biogeme 3.3.3** (Bierlaire EPFL) | Python | MNL, MXL, NL, CNL, latent class, MDCEV, **Bayesian (PyMC)** | Baseline |
| **pylogit** (Brathwaite-Walker 2018) | Python | cond logit, MNL, asymmetric, NL, **MXL Normal mixing** | Baseline |
| **xlogit** (Arteaga 2023) | Python GPU | MXL, MNL | **55× Apollo, 43× biogeme, 27× pylogit** |
| mlogit (Croissant) | R | MNL, NL, MXL | Baseline |
| Apollo (Hess-Palma 2019) | R | All + hybrid latent | Parallel |
| bayesm (Rossi) | R | HB-MNL, MoN-HB-MNL | MCMC |
| **logitr** (Helveston GWU) | R | MXL with **WTP-space estimation** | Fast |

### Concrete biogeme pattern

```python
from biogeme.biogeme import BIOGEME
from biogeme.expressions import Beta, bioDraws, MonteCarlo
b_price = Beta('b_price', -1, None, 0, 0)  # bound negative (price disutility)
b_price_rnd = b_price + sigma_price * bioDraws('b_price_rnd', 'NORMAL_HALTON2')
V = {alt: ASC[alt] + b_price_rnd*price[alt] + b_feat*feat[alt] for alt in alts}
logprob = loglogit(V, availability, chosen)
prob = MonteCarlo(logprob)
bio = BIOGEME(database, prob); results = bio.estimate()
```

## C) Calibration & scoring

### Brier score (proper scoring)
$$\text{BS} = \frac{1}{N}\sum (p_i - y_i)^2$$
Decomposes (Murphy 1973): reliability (calibration) − resolution (discrimination) + uncertainty.

### Log loss (strictly proper)
$$\text{LL} = -\frac{1}{N}\sum [y_i \log p_i + (1-y_i)\log(1-p_i)]$$

### AUC vs calibration
- AUC = ranking only; blind to miscalibration
- A model can have AUC=0.9 and be badly miscalibrated
- Triptych (Dimitriadis 2023): report reliability diagram + ROC + Murphy diagram

### Decision-theoretic
- Cost curve (Drummond-Holte 2000)
- Brier curve (Hernández-Orallo ICML 2011): area = Brier score
- Decision Curve Analysis (Vickers-Elkin 2006)
- Bounded-threshold Brier (Flores 2025, arXiv:2504.04528) — `briertools` Python

## D) Choice data schema proposal

```python
class ConsumerRecord(BaseModel):
    consumer_id: str
    segment_label: str | None
    demographics: dict
    psychographics: dict
    behavioral_priors: dict
    covariates: dict[str, float]

class ServiceBrief(BaseModel):
    service_id: str
    category: str
    name: str
    description_llm_generated: str   # LLM produces this; NEVER produces WTP
    feature_attributes: dict[str, Any]
    brand_equity_proxy: float | None
    feature_vector: dict[str, float]

class PricePoint(BaseModel):
    currency: str = "KRW"
    amount: int
    billing_cycle: str = "monthly"
    trial_days: int = 0
    ladder_position: int | None = None

class ChoiceTask(BaseModel):
    task_id: str
    consumer: ConsumerRecord
    service: ServiceBrief
    price: PricePoint
    alternatives: list[tuple[ServiceBrief, PricePoint]] | None = None
    elicitation_method: Literal["binary_adoption", "gabor_granger", "van_westendorp", "cbc"]
    response: ChoiceResponse

class AdoptionOutcome(BaseModel):
    task_id: str
    signup: bool
    paid: bool
    van_westendorp_4q: dict | None
    gabor_granger_ceiling: int | None

class DecisionLayerPrediction(BaseModel):
    task_id: str
    p_signup: float
    p_paid_given_signup: float
    p_paid: float
    wtp_point_estimate_krw: float | None
    wtp_ci_lower_krw: float | None
    wtp_ci_upper_krw: float | None
    model_name: str
    model_version: str
    uncertainty_posterior_draws: list[float] | None
    model_provenance: Literal["validated", "exploratory"]  # REQUIRED
```

## E) Prior art

### Kantar BrandZ "Pricing Power"
- Cross-plot perceived price vs Pricing Power
- **1-point Pricing Power gain = 4-point relative price increase**
- Driver: Meaningful, Different, Salient — **Difference** is strongest

### Ipsos — choice-based brand-equity + 3 WTP methods
- CBC + HB decomposes utility into price + features + brand residual
- 3 methods benchmarked: MIPP, logitr, POI
- logitr reports more realistic CIs (MIPP understates by 50%)

### Chou & Kumar 2024 (Marketing Science)
- **WTP identifiable from usage variation alone, no price variation needed**
- Conditions: exogenous variation in usage not directly affecting subscription utility
- Highly relevant: if synth framework simulates usage trajectories, WTP identifiable without price ladder

### Simon-Kucher Global Streaming Study 2022
- Subscription price = #1 purchase criterion
- 3 segments: price-sensitive / price-value / value-oriented
- 50% would cancel at +30% price
- 60% would subscribe new only by sacrificing elsewhere (saturation)

### Korean OTT literature (directly applicable)

| Study | Method | Key WTP finding |
|---|---|---|
| Kim et al. 2017 *Telecommunications Policy* | CBC + MNL, n=614 Korea+China | MWTP OTT ≈ 3,530 KRW/mo; Korea values recommendation system most |
| Kim et al. 2021 *Telematics & Informatics* | **Mixed logit** on bundled OTT | Cross-elasticities across telco-bundle |
| Kim & Lee 2023 *JTAER* 18(2) | Conjoint, killer content | MWTP rank-1 content: 7,633 KRW; monthly fee highest-importance (28.9%) |
| Park et al. 2024 *Technology in Society* | MXL vs reference-dependent | **Traditional MXL outperforms reference-dependent** in early-stage markets |

**Takeaway**: Korean OTT research converged on **mixed logit** as default choice model, **monthly fee 4 levels around 5,000-14,000 KRW** as price attribute, **conjoint** as data collection, **MWTP per attribute** as headline output.

## F) EXPLORATORY_ONLY criteria (8 conditions)

Adoption probabilities are **exploratory** (not decision-grade) if ANY hold:
1. No revealed-preference (RP) ground truth (only stated-preference)
2. LLM-synthetic respondents (reflects LLM prior, not human population)
3. No price variation in underlying data (Chou-Kumar exogeneity required)
4. Small effective N (per-param < 5)
5. No holdout / no cross-validation
6. Aggregated elasticity (masks segment heterogeneity)
7. No calibration curve reported
8. No CI on WTP

**Operational rule**: every `DecisionLayerPrediction` emitted under conditions 1-8 MUST carry `model_provenance = "exploratory"`. Downstream UI/dashboards MUST render "exploratory — not validated against real purchase data" warning.

## EXPAND markers (partial — output truncated)

- **LEAD: Newton-Miller-Smith 1993 extension to Van Westendorp** — WHY: adds purchase-intent at middle prices → proper demand curve from PSM data — ANGLE: Orme 2016 + Shan 2021 calibration
- **LEAD: logitr R package WTP-space estimation** — WHY: bypasses ratio-of-coefs MWTP; more realistic CIs (Ipsos 2023) — ANGLE: johnhelveston/logitr GitHub
- **LEAD: Chou & Kumar 2024 — WTP from usage variation** — WHY: if synth simulates usage, WTP identifiable without price ladder — ANGLE: doi.org/10.1287/mksc.2021.0426
- **LEAD: xlogit GPU acceleration (Arteaga 2023)** — WHY: 43× biogeme at 1000+ draws; needed at 10k+ consumers × 12+ tasks × 500+ Halton — ANGLE: pip install xlogit, benchmark
- **LEAD: MoN-HB-MNL and DPM-HB-MNL** — WHY: handle multimodal preference heterogeneity normal-prior HB smooths over — ANGLE: bayesm::rhierMnlRwMixture (R) once bimodality observed

## Claims supported

- CLAIM-A9-1: MVP = Mixed Logit (MXL) in biogeme — concrete decision layer architecture (I1.1)
- CLAIM-A9-2: Van Westendorp + Conjoint pipeline for WTP elicitation — supports service evaluation engine
- CLAIM-A9-3: 8 EXPLORATORY_ONLY criteria explicit — supports I7.1 (no VALIDATED_DECISION without real choice data)
- CLAIM-A9-4: Korean OTT literature precedent for MXL — supports Korean consumer context
- CLAIM-A9-5: LLM forbidden from WTP — quantitative layer strictly separated (I3)
