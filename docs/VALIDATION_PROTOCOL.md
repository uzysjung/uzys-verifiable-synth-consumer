# VALIDATION_PROTOCOL — 10-Step Recipe for STATISTICALLY_EQUIVALENT

**Per A7 research**: calibration ≠ validation. Calibration reproduces known totals by construction (in-sample). Validation asks whether the synthetic population reproduces properties of a population it was NOT shown during construction.

**Source**: `.omo/ulw-research/20260722-104725/wave-1-deep-A7-validation.md`

**Thresholds**: `config/validation_thresholds.yaml` (machine-readable)

---

## Goal

Demonstrate that the synthetic population is statistically indistinguishable from a fresh holdout draw of the original survey, **within the original survey's own sampling error**.

**Stop condition**: `VALIDATED_POPULATION` status requires ALL "required" conditions in `validation_thresholds.yaml § statistically_equivalent` to hold.

---

## Conceptual Foundation

### Calibration is NOT validation (Deville-Särndal 1992)

| Property | Calibration | Validation |
|---|---|---|
| Question answered | "Do weights reproduce known totals?" | "Does synthetic recover unseen truth?" |
| Data used | Same data used to fit weights | Holdout never shown to synthesizer |
| Failure mode if confused | Marginal metrics look perfect while joints wrong | Tautological "passes everything" |
| Reference | Deville-Särndal 1992 *JASA* 87:418 | Stiennon holdout framework; Snoke 2018 *JRSS-C* |

**Practical implication**: every method must be validated against a held-out real sample on (a) joint cell frequencies, (b) ML-train-on-synthetic-test-on-real, (c) privacy metrics — never on the marginal totals used for fitting.

### Kish design effect (1965)

$$\text{deff}_K = 1 + \text{CV}^2(\mathbf{w}) = \frac{n \sum w_i^2}{(\sum w_i)^2}, \quad n_\text{eff} = n / \text{deff}$$

- All inferential claims on synthetic data MUST use n_eff, not n
- Most real surveys: deff ∈ [1.5, 3]
- Warn loudly when deff > 2

---

## The 10-Step Recipe

### Step 0 — Pre-flight (one-time)

```
[a] Compute original survey's design effect (Kish formula).
    Report n_eff alongside n. This is your "outperform" floor.
[b] Compute F^k(T, H) for k=1,2,3 between training T and holdout H.
    These are your sampling-noise baselines.
    F^k(T,S) = average TVD over all C(m,k) k-way marginals.
[c] Pre-register the metric set and thresholds from validation_thresholds.yaml.
    Commit them to the repo before any synthesizer runs.
```

### Step 1 — Four-set split (mandatory)

```python
from sklearn.model_selection import train_test_split

# Stratified by core demographics to preserve marginals in each split
C,  rest = train_test_split(S, test_size=0.6,  stratify=S[demo_cols])
Tr, rest = train_test_split(rest, test_size=0.5, stratify=rest[demo_cols])
V,  H    = train_test_split(rest, test_size=0.333, stratify=rest[demo_cols])
# C: 40%, Tr: 30%, V: 20%, H: 10%
```

**Why 4 sets**:
- **C (Calibration, 40%)** — totals used to compute calibrated weights
- **Tr (Training, 30%)** — input to synthesizer
- **V (Validation, 20%)** — hyperparameter tuning during dev
- **H (Final holdout, 10%)** — used ONCE at end-of-project

### Step 2 — Calibrate on C only (NOT on S)

```r
# R: PracTools / sampling / survey
library(sampling)
w_cal <- calib(Xs = C[calib_vars], d = C$design_wt,
               total = colSums(C[calib_vars]) * (N_pop / nrow(C)),
               method = "logit", bounds = c(0.3, 3))
```

**Why C only**: if calibration totals derived from full S, and synthesizer trained on Tr ⊂ S, synthesizer has *indirect* access to holdout H ⊂ S through totals (calibration leakage, van Breugel & van der Schaar 2023).

### Step 3 — Train synthesizer(s) on Tr only

- Run **≥5 seeds** for variance reporting
- Train **≥2 model variants** (e.g., synthop CART + simPop weighted)
- **Never expose V or H** to synthesizer

### Step 4 — Univariate marginals (vs V)

```r
library(synthpop)
util1 <- utility.tables(synthetic_data, real_data = V, 
                        tables.type = "one-way")
plot(util1)
print(util1)  # per-variable S_pMSE
```

**Thresholds** (from `validation_thresholds.yaml`):
- ≥95% of variables within 95% CI of source → accept
- Each variable TVD ≤ 0.02 (large cells, n_cell > 500) or ≤ 0.05 (medium)
- Continuous: KS p > 0.05 OR Wasserstein W₁ / IQR ≤ 0.05

### Step 5 — Bivariate/joint (vs V)

```python
from sdmetrics.reports.single_table import QualityReport
report = QualityReport()
report.generate(real_data=V, synthetic_data=synth_data, metadata=meta)
report.get_details('Column Pair Trends')
```

**Thresholds**:
- Mean TVD across all 2-way tables ≤ F²(T,H) + 0.02
- ΔCramér's V per pair ≤ 0.02
- CorrelationSimilarity ≥ 0.9 for pairs with |r_real| > 0.3
- Cell MAE ≤ 3%p for cells with n_cell > 500

### Step 6 — Global propensity test (vs V)

```r
util_gen <- utility.gen.syn(synth_data, object = V,
                            method = "cart", resample = "perm", nperms = 200)
# S_pMSE = pMSE_observed / E[pMSE_null]
```

**Threshold**: S_pMSE ≤ 1.5 (high-stakes) or ≤ 2.0 (lenient). Report full permutation null distribution.

### Step 7 — Multivariate joint (continuous)

Energy distance OR MMD with median-heuristic bandwidth, computed on full continuous-var matrix.

- **Bootstrap 95% CI** (n=1000)
- **Pass** if holdout-vs-holdout baseline (split H in half) falls inside synthetic-vs-V CI

### Step 8 — Stability battery (mandatory)

Re-run Steps 4-7 with:
- **5 seeds** (random variation)
- **2 model variants** (e.g., CART + GaussianCopula)
- **3 prompt variants** (if LLM qualitative layer)

Report SD of each metric across the 5×2×3 = 30 grid.

**Pass** if no metric's seed-to-seed SD exceeds 20% of its mean value.

### Step 9 — Final acceptance test (H, used ONCE)

**Only after** Steps 4-8 pass on V:
- Run Steps 4-7 once with V replaced by H
- **Lock the result**
- Do NOT retune synthesizer based on this — that's the multiple-testing trap
- If H test fails: do NOT iterate. Document the failure, return to Step 3 with a different synthesizer family.

### Step 10 — TSTR (optional, recommended)

Train LightGBM on synthetic, test on H. Compare to LightGBM trained on Tr, tested on H.

**Pass** if TSTR-AUC within 0.02-0.05 of TRTR-AUC (per MOSTLY AI guidance).

---

## Status Levels (per validation_thresholds.yaml)

| Status | Meaning |
|---|---|
| `VALIDATED_POPULATION` | 모집단 재현성 검증 완료 (Steps 0-9 통과) |
| `VALIDATED_DECISION` | 실제 서비스 선택 데이터까지 검증 완료 (Step 10 + RP data) |
| `EXPLORATORY_ONLY` | 모집단은 검증됐지만 서비스 선택 모델은 미검증 |
| `INSUFFICIENT_EVIDENCE` | 필요한 원자료 또는 검증 데이터 부족 |
| `FAILED_VALIDATION` | 사전 기준 미달 |

**Hard rule** (per project PRD Section 6): `EXPLORATORY_ONLY` 결과를 매출/구매율/투자 근거로 표현 금지.

---

## Project's Draft Thresholds — Refinement Summary

| Draft threshold | Final | Reason |
|---|---|---|
| 1.5%p MAE for proportions | **MOE-relative** (margin-of-error-relative) | Too strict rare cells, too lax dominant |
| 95% CI on ≥90% vars | **≥95%** | Standard family-wise error control |
| 3% MAE on cells | **OK with cell-size stratification** (n_cell > 500) | Sampling error dominates small cells |
| 0.05 TVD target | **OK if anchored to F²(T,H) holdout baseline** | Without baseline, arbitrary |
| (no Cramér V target) | **ΔV ≤ 0.02** | Akoglu 2018: V < 0.05 = very weak |
| (no design effect) | **Mandatory n_eff** | All inferential claims need n_eff |
| (no propensity test) | **S_pMSE ≤ 1.5 (high-stakes)** | Standard synthpop/Snoke 2018 |
| (no stability battery) | **5-seed × 2-model × 3-prompt** | van Breugel-Schaar 2023 DGE |

---

## Cross-reference

- `docs/METHODOLOGY.md` — overall methodology
- `config/validation_thresholds.yaml` — machine-readable thresholds
- `.omo/ulw-research/20260722-104725/wave-1-deep-A7-validation.md` — full A7 research (rationale + citations)
- `.omo/ulw-research/20260722-104725/wave-1-deep-A6-synthpop-methods.md` — synthesizer comparison
