# Wave 1 — A7 Holdout Validation Protocol (deep, relaunch)

- **Vehicle**: `task(category="deep")` → Sisyphus-Junior
- **task_id**: `bg_ec943ea6` / session `ses_078120997ffeAY733Mw6G47GuD`
- **Duration**: 4m 45s

## Critical conceptual distinction (calibration ≠ validation)

- **Calibration** (Deville-Särndal 1992 *JASA* 87:418 pp.376-382; Kott 2006 *Survey Methodology* 32:133; Kott & Chang 2010 *JASA* 105:1265; Kott 2015 *WIREs Comput Stat* 8:39): adjusts sample weights so weighted sums of auxiliary vars exactly equal known population totals. **Reproduces totals by construction (in-sample)**. Reporting "calibrated on age × sex × region, synthetic matches age × sex × region marginals" is **tautological**.
- **Validation** (holdout-based fidelity, Stiennon et al. framework; Statice/mostly.AI arxiv 2104.00635): asks whether synthetic reproduces properties of population it was NOT shown during construction. Define $F^k(T,S) = \text{avg TVD over k-way marginals between training T and synthetic S}$; compare to $F^k(T,H)$ where H is holdout. **If $F^k(T,S) > F^k(T,H)$, synthesizer is overfitting.**
- 2024 review convergence (Vallevik et al. arxiv 2401.13716, 616 metrics across 100+ articles): 80% papers used similarity/usability only; only 1 covered all 5 dimensions; statistical distance/divergence tests dominated; **only 1/3 of similarity metrics checked joint patterns**.

## Threshold recommendations by variable type

| Variable type | Sample-size bucket | Primary metric | Target |
|---|---|---|---|
| Categorical proportion | $n_\text{cell} > 500$ | TVD per variable | ≤ 0.02 |
| Categorical proportion | $100 < n_\text{cell} \leq 500$ | TVD | ≤ 0.05 |
| Categorical proportion | $n_\text{cell} \leq 100$ | Report only | — |
| Continuous (bounded) | any | KS statistic | ≤ 0.05 or p > 0.05 |
| Continuous (heavy tail) | any | Wasserstein W₁ normalized by IQR | ≤ 0.05 |

**All computed against holdout, not training data, unless explicitly calibration residual.**

## Project draft threshold verdict

| Draft | Verdict | Reason |
|---|---|---|
| 1.5%p MAE proportions | **Refine** | Replace with MOE-relative target anchored to source survey sampling error. Too strict for rare cells, too lax for dominant. |
| 95% CI on ≥90% vars | **Tighten to ≥95%** | 90% lenient for family-wise error control |
| 3% MAE contingency cells | **OK with cell-size stratification** | Appropriate for $n_\text{cell} > 500$ |
| 0.05 TVD target | **OK if anchored to $F^2(T,H)$** | Without holdout baseline, 0.05 is arbitrary |
| No Cramér's V target | **Add ΔV ≤ 0.02** | Akoglu 2018: V < 0.05 "very weak" — ΔV 0.02 keeps within "no meaningful shift" |
| No design-effect reporting | **Add mandatory n_eff** | All inferential claims (CI, tests) on synthetic data must use n_eff, not n |
| No propensity test | **Add S_pMSE ≤ 1.5 (high-stakes) or ≤ 2.0** | Standard synthpop/Snoke 2018 framework |
| No stability battery | **Add 5-seed × 2-model minimum** | Per van Breugel & van der Schaar 2023 DGE argument |

## Cramér's V thresholds (Akoglu 2018)

| |V| | Category |
|---|---|
| < 0.05 | very weak |
| 0.05–0.10 | weak |
| 0.10–0.15 | moderate |
| 0.15–0.25 | strong |
| ≥ 0.25 | very strong |

(Rea & Parker 1992 stricter: <0.10 negligible, 0.10–0.20 weak, 0.20–0.40 moderate, 0.40–0.60 relatively strong.)

## Design effect & effective sample size

Kish 1965 *Survey Sampling* pp.162, 257-259 (foundational formula):
$$\text{deff}_K = 1 + \text{CV}^2(\mathbf{w}) = \frac{n \sum_i w_i^2}{(\sum_i w_i)^2}, \quad n_\text{eff} = \frac{n}{\text{deff}_K} = \frac{(\sum_i w_i)^2}{\sum_i w_i^2}$$

- **Every inferential claim on synthetic data must use n_eff, not n**
- For two-stage/clustered: $\text{deff} = \text{deff}_\text{weights} \times \text{deff}_\text{cluster} = (1+\text{CV}^2(w))(1 + (n^*-1)\rho)$
- Most real surveys deff ∈ [1.5, 3] (Valliant et al. 2013); warn loudly when deff > 2
- Tools: `PracTools::deffK(w)`, `survey::deff` (Lumley 2010, 2020)

## Propensity-score test (Woo 2009 → Snoke 2018)

**Woo, Reiter, Oganian & Karr 2009** *J Privacy & Confidentiality* 1(1):111-124 — algorithm:
1. Stack original (T=0) + synthetic (T=1)
2. Fit classifier (logistic / CART)
3. Compute pMSE = mean((p̂ - c)²), c = synthetic fraction
4. pMSE → 0 = indistinguishable; → c(1-c) = perfectly distinguishable

**Snoke, Raab, Nowok, Dibben & Slavković 2018** *JRSS-C* 67(3):703-722 (arxiv 1604.06651) — null distribution:
$$E[\text{pMSE}_0] = \frac{\text{df} \cdot c \cdot (1-c)^2}{N}$$
- **S_pMSE (pMSE-ratio)** = observed / E[null]; ~1 means indistinguishable
- **CART** recommended (not logistic) for complex joints; permutation null for CART
- Threshold: S_pMSE ≤ 2.0 (lenient), ≤ 1.5 (high-stakes)

**R implementation** (synthpop):
```r
util <- utility.gen.syn(synth, object = real, method = "cart",
                        resample = "perm", nperms = 100)
```

**Python implementation** — SDMetrics lacks built-in pMSE; must implement (see wave file for code pattern).

## Four-set split (data leakage prevention)

```
Original survey S
  ├── Calibration set C    → totals for calibrated weights (40%)
  ├── Training set Tr       → input to synthesizer (30%)
  ├── Validation set V      → hyperparameter tuning (20%)
  └── Final holdout H       → ONCE at end-of-project (10%)
```

**Naive CV leaks for synthetic data** (van Breugel & van der Schaar 2023 arxiv 2305.09235 "Synthetic Data, Real Errors"). Prescription — **Deep Generative Ensembles (DGE)**:
1. Train K ≥ 5 synthesizers on Tr (different seeds)
2. Train downstream on synthetic k; **evaluate on synthetic k' ≠ k**
3. Average across pairs; captures generative-model uncertainty

**Other leakage vectors**: (1) Calibration leakage — derive totals from C only; (2) Hyperparameter drift — V for selection, H once for acceptance; (3) Metadata leakage (DataSAIL Nat Comm 2025); (4) Multiple-testing leakage — pre-register metrics.

## Temporal drift / vintage effects

- 3 sources: population drift; survey-design drift (questionnaire, frame, mode); event shocks (COVID, policy)
- **Ma & Srinivasan 2016** *Transportation Research Part A* 85:247-264 — synthetic-pop error scales linearly with input control-table error
- **Kukic, Bierlaire et al. 2024** EPFL technical report — adaptive Gibbs resampling framework; pre-vs-post-pandemic SRMSE 0.06 vs dynamic 0.03 (~2× more robust)
- Practice: report vintage of source; re-validate annually; $F^k(\text{old synth}, \text{new wave})$ is drift detector

## Stability testing axes (defensible release)

| Axis | Vary | Measure |
|---|---|---|
| Random seed | ≥ 5 seeds per condition | SD, IQR of every metric |
| Sample size | 50%, 75%, 100% of Tr | Metric convergence curve |
| Model variant | ≥ 2 synthesizers (CART vs CTGAN vs copula) | Inter-model SD |
| Prompt variant (LLM) | ≥ 3 paraphrases | Prompt-sensitivity SD |
| Calibration variant | Different $\mathbf{x}_k$ vectors | Calibration-design SD |

Variance-of-variance: $\text{Var}(\hat\theta) = \text{Var}_\text{seed} + \text{Var}_\text{model} + \text{Var}_\text{prompt} + ...$. Report each component.

## VALIDATION RECIPE (10 steps)

0. **Pre-flight**: compute survey's deff, n_eff, $F^k(T,H)$ baselines; pre-register metric set + thresholds
1. **Split**: C/Tr/V/H stratified by core demographics
2. **Calibrate** on C only (not S)
3. **Train synthesizers** on Tr only, ≥ 5 seeds, ≥ 2 model variants
4. **Univariate** (vs V): utility.tables one-way; thresholds per matrix above
5. **Bivariate/joint** (vs V): SDMetrics QualityReport, mean TVD ≤ $F^2(T,H) + 0.02$, ΔV ≤ 0.02
6. **Global propensity** (vs V): utility.gen.syn S_pMSE ≤ 1.5 (high-stakes)
7. **Multivariate joint** (continuous): energy distance or MMD with bootstrap 95% CI; holdout-vs-holdout baseline inside CI
8. **Stability**: 5 seeds × 2 models × 3 prompts; SD < 20% of mean
9. **Final acceptance** on H, used ONCE; lock result; do NOT iterate
10. **TSTR** (optional): LightGBM synth→H vs LightGBM Tr→H; AUC within 0.02-0.05

## Continuous distribution metrics

- **KS**: max pointwise CDF gap; tail-blind
- **Wasserstein W₁**: average mass transport; better for tails
- **Energy distance** (Székely & Rizzo 2013) — equivalent to MMD with Euclidean-induced kernel (Sejdinovic et al. 2013; Bischoff et al. 2024 arxiv 2403.12636)
- **MMD** (Gretton et al. 2012 *JMLR* 13:723-773) — kernel-based; median-heuristic bandwidth
- **α-precision, β-recall** (Alaa et al. 2022 ICML) — disentangle fidelity from diversity

## EXPAND markers

- **LEAD: Resolving "Chen 2024" / "Wenlocks 2024" citations** — WHY: project draft cites these but couldn't resolve to canonical references — ANGLE: arXiv stat.ML/AP 2024 listings; NeurIPS 2024 Datasets & Benchmarks; ICML 2024 synthetic-data workshop.
- **LEAD: Differential privacy budget interaction with validation** — WHY: DP-trained synthesizer spends privacy budget per validation query; holdout becomes liability under repeated queries — ANGLE: Bowen & Snoke 2021; Wilson et al. on DP ML evaluation.
- **LEAD: Higher-order (k≥3) joint distribution testing at scale** — WHY: SDV drops k≥3 citing "high similarity = copy"; Stiennon shows F³ discriminates well; discretize (c=5 bins) — ANGLE: empirically test F³(T,S) vs F³(T,H); if F³(T,H) > 0.1, 3-way targets unattainable.
- **LEAD: Specific implementation of permutation null for pMSE** — WHY: Snoke §3 notes permutation valid for pMSE but NOT for SPECKS/PO50/Wilcoxon (those need "pairs" method) — ANGLE: implement both null methods; test on known-bad synthetic.
- **LEAD: Connection between design effect and synthesizer sample amplification** — WHY: synthetic n > source n → naive KS overpowers → "synthetic effective n" = min(n_synth, n_eff,source) — ANGLE: search "synthetic sample size testing inflation" / "overpowered tests synthetic data".
- **LEAD: Graph/relational structure preservation** — WHY: household-level synthetic needs household composition + within-HH correlation — ANGLE: SDV CardinalityShapeSimilarity (multi-table), household-graph stats (degree, household-size, age-within-HH correlation).
- DEAD END: Single canonical "validation framework" paper covering everything — every 2024 review concludes no consensus; correct = menu-based Stiennon + Snoke + Kish triangulation.

## Claims supported

- CLAIM-A7-1: Calibration ≠ validation (Deville-Särndal 1992; Stiennon holdout framework) — directly supports intent I2 definition of STATISTICALLY_EQUIVALENT.
- CLAIM-A7-2: Project's draft thresholds need refinement — 1.5%p MAE → MOE-relative; 90% → 95%; add Cramér, n_eff, pMSE, stability battery.
- CLAIM-A7-3: Standard recipe exists (10-step Validation Recipe above) using synthpop utility.gen.syn + SDMetrics QualityReport + Kish deff + permutation null pMSE.
- CLAIM-A7-4: Stability across ≥5 seeds × ≥2 models is mandatory (van Breugel & van der Schaar 2023 DGE).
