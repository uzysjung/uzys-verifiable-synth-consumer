# Wave 1 — A6 Synthetic Population Methods (deep, relaunch)

- **Vehicle**: `task(category="deep")` → Sisyphus-Junior
- **task_id**: `bg_01f71113` / session `ses_0781209beffeA2YITCnySTrKSe`
- **Duration**: 13m 34s (deepest methodology research)

## Cross-method comparison (9 methods)

| # | Method | Marginals | Joints | Survey design | Library |
|---|---|---|---|---|---|
| 1 | Survey-weighted resampling (bootstrap) | ✅ exact (weighted) | ❌ univariate only | ✅ direct | `survey` R + base |
| 2 | Raking / IPF | ✅ exact | ⚠️ two-way only | ✅ calibrated weights | `ipfraking`, `mipfp`, `ipf_survey` |
| 3 | Calibration weighting (GREG) | ✅ exact | ⚠️ linear totals | ✅✅ gold standard | `survey::calibrate`, SAS CALMAR2 |
| 4 | Conditional hot-deck | ⚠️ approx | ⚠️ joints on matching vars only | ⚠️ loses strata | `HotDeckImputation` |
| 5 | MICE | ⚠️ approx | ⚠️ factorizes joint | ❌ design ignored (Rahlert-Vitali 2020 exception) | `mice` v3.16+, `synthpop` |
| 6 | Bayesian network | ⚠️ approx | ✅ explicit DAG | ❌ unweighted | `bnlearn`, `pomegranate`, PrivBayes |
| 7 | Copula (Gaussian, vine) | ✅ approx | ⚠️ Gaussian pairwise only; vine high-order | ❌ unweighted | SDV `Copulas`, `VineCopula` |
| 8 | GAN/VAE (CTGAN, TVAE) | ⚠️ approx | ⚠️ empirically weakest | ❌ ignored | `ctgan` Py v0.10 |
| 9 | SDV synthesizers | ⚠️ approx | ⚠️ single-table same as #7; HMA multi-table | ❌ unweighted | `sdv` Py v1.x |

## MVP RECOMMENDATION

**Survey-weighted resampling (#1) + Raking/IPF (#2) as MVP baseline**, with calibration-weight variance reported via Kish Deff.

### Justification

1. **Survey design is first-class** — methods #1-#3 natively model weights; methods #4-9 require post-hoc calibration patches
2. **Empirical: simple ≥ deep on tabular holdout**:
   - **CODATA 2025** (datascience.codata 2025-037, 13 tools × 15 datasets): "GAN-based models struggled with datasets having many columns, often failing to converge"; "SMOTE and TVAE show low correlation errors despite relative simplicity"
   - **arxiv 2506.17847v1** (Belgium energy): BN scored 0.97 utility vs TVAE 0.31 in 1:10; **simpler model wins at typical input sizes**
   - **McLamb et al. 2025**: CTGAN and TableGAN consistently underperform; TVAE/TabSyn competitive but heavier than resampling
3. **Anti-recommendation: DO NOT START with CTGAN.** Every recent benchmark places CTGAN bottom-tier for ML utility + highest privacy leakage (AUC 0.72 vs 0.57 Copula).

## MVP architecture

```
(a) Raw PUMS + design weights
(b) Rake weights to ACS marginals (age × sex × race × state) via ipfraking
(c) Weighted bootstrap n* records (Rao-Wu rescaled) → synthetic population
(d) Holdout 20% real PUMS, never seen. Validate:
    - Marginal TVD (weighted) per variable
    - nPCD on correlation matrix (McLamb 2025)
    - TSTR utility: XGBoost on synth → test on real
    - k-anon / l-div on synthetic output
    - Kish Deff and n_eff reported alongside n
```

## Escalation triggers (when to graduate from MVP)

- Holdout marginal TVD > 0.05 → consider MICE-synthesis (Rahlert-Vitali)
- TSTR utility gap > 15% → consider TVAE (only consistently competitive deep method)
- High-dim sparse categoricals (>50 levels) → consider Bayesian Network
- Cross-table joins needed → HMA

## Methodological anchors

### Calibration ≠ validation (Deville-Särndal 1992)
- Calibration reproduces totals by construction (in-sample); reporting "calibrated on X, synthetic matches X marginals" is **tautological**
- Holdout-based fidelity (Stiennon framework): $F^k(T,S)$ vs $F^k(T,H)$ — if synth > holdout baseline, synthesizer overfitting
- Särndal 2007 warns: over-calibration inflates variance (Kish DEFF) without reducing bias

### Kish design effect (1965)
$$\text{deff}_K = 1 + \text{CV}^2(\mathbf{w}) = \frac{n \sum w_i^2}{(\sum w_i)^2}, \quad n_\text{eff} = n/\text{deff}$$
- All inferential claims on synthetic data MUST use n_eff, not n
- Most real surveys: deff ∈ [1.5, 3]; warn loudly when deff > 2

### k-anonymity / l-diversity / t-closeness
| Model | Year | Definition |
|---|---|---|
| k-anonymity | Samarati-Sweeney 1998 | Each record shares quasi-id with ≥ k-1 others |
| l-diversity | Machanavajjhala 2007 | k-group has ≥ l well-represented sensitive values |
| t-closeness | Li 2007 | Group's sensitive dist ≤ EMD t from global |

- **Cohen 2022 USENIX**: k-anon broken by downcoding attacks without background knowledge — necessary but not sufficient
- Methods #1, #2, #4 (resampling, IPF, hot-deck) **leak verbatim copies** → k-anon analysis mandatory
- Methods #5-9 generate new records → membership inference is the relevant threat (CTGAN AUC 0.72)
- Tools: `sdcMicro` R (Templ 2015 JSS 67/4), τ-Argus, SACRO

## EXPAND markers

- **LEAD: synthpop `synds` R6 class with `utility.synds(..., method="CART")`** — WHY: built-in utility metrics for survey data, ignored by ML benchmarks — ANGLE: synthpop utility.synds + Raab 2021 utility-inference tradeoff
- **LEAD: PrivBayes + DP on IPF** — WHY: no native DP mechanism in IPF literature; combining gives calibrated synthetic pop with formal privacy — ANGLE: "differentially private iterative proportional fitting" + Bowen Liu SNapper 2020
- **LEAD: IPU (Iterative Proportional Updating) vs IPF** — WHY: Ye 2009 TRR introduced IPU because IPF can't jointly satisfy household+person constraints — ANGLE: "iterative proportional updating population synthesis IPU" + PopSyn
- **LEAD: Model-assisted calibration (Wu-Sitter 2001, Montanari-Ranalli 2005 neural net)** — WHY: Särndal 2007 recommends; modern MMNN-calibrated closes gap — ANGLE: "model-assisted survey estimation neural network" + CausalForest survey
- **LEAD: Re-identification risk for synthesized vs resampled (Stadler 2022)** — WHY: conventional wisdom "synthetic = safer" challenged; deep generative models' privacy AUC may exceed resampling under realistic attacks — ANGLE: Stadler 2022 + Stock Pihur Activus synthetic privacy benchmark
- **LEAD: Folktables-holdout utility gap (Ding 2021 follow-ups, Fabris 2023)** — WHY: clean utility-privacy-design-preservation table on Folktables would be definitive — ANGLE: sdiehl/folktables GitHub
- **LEAD: Korn-Graubard vs Woodruff variance for synthetic populations** — WHY: variance has 2 components (survey design + synthesis imputation); most evals report only latter → under-coverage — ANGLE: Raghunathan + Kinney Reiter 2010 + Drechsler Reiter
- DEAD END: PrivBayes arxiv ID 1812.07265 was quantum paper — actual reference is ACM SIGMOD 2017 DOI 10.1145/3035918.3036026
- DEAD END: librarian agent for library-version table — invoked twice, both failed with model error

## Claims supported

- CLAIM-A6-1: MVP recommendation = survey-weighted resampling + IPF, NOT deep learning — strongly supports I1.1 (statistical engine architecture)
- CLAIM-A6-2: CTGAN is anti-recommended; recent benchmarks consistently rank bottom tier — refines A8 recommendation
- CLAIM-A6-3: Calibration ≠ validation tautology is the foundational distinction — supports I2 (STATISTICALLY_EQUIVALENT definition)
- CLAIM-A6-4: Kish deff and n_eff are mandatory for every inferential claim — refines A7 thresholds
- CLAIM-A6-5: Cohen 2022 USENIX downcoding attack means k-anon alone insufficient — refines A10 re-identification risk protocol
