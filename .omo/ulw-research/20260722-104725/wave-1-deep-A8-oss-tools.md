# Wave 1 — A8 OSS Synthetic Data Tools (deep, relaunch)

- **Vehicle**: `task(category="deep")` → Sisyphus-Junior
- **task_id**: `bg_22f8293a` / session `ses_07812097cffe1cQxVTWZPILbWW`
- **Duration**: 13m 21s

## Headline findings

1. **SDV is NOT open source** — licensed **BSL 1.1** (Business Source License) by DataCebo, Inc. Source-available, but commercial "Synthetic Data Service" use requires paid license. Converts to MIT after 4 years per version.
2. **Only `simPop` (R) supports survey weights natively** — `specifyInput(weight=, strata=, hhid=)`, Horvitz-Thompson, `calibSample` (g-weight raking), `calibPop` (simulated annealing).
3. **`synthpop` does NOT have `weights` parameter in `syn()`** — task premise was wrong. Stratification only via separate `syn.strata()`.
4. **No Korean-specific OSS tool exists** — only transport-oriented activity modeling + KOSIS API wrappers (no MDIS ingestion).
5. **Deep-learning synthesizers DO NOT beat statistical methods on tabular holdout** — confirmed across 5+ benchmarks 2024-2026.
6. **No benchmark honors survey weights** — entire field treats rows as i.i.d.

## Tool recommendation table

| # | Tool | License | Maintained | Survey weights | Validation utils | Best-fit |
|---|---|---|---|---|---|---|
| 1 | **synthpop** (R) | GPL-2\|3 | ✅ CRAN v1.9-2 (2025-07), 56★ | ⚠️ `syn.strata()` only | ✅✅ `utility.tab/gen`, `compare.synds`, `disclosure` | SDC microdata synthesis |
| 2 | **simPop** (R) | GPL-2\|3 | ✅ v2.1.3 (2024-01), 33★ | ✅✅✅ **Native** | ⚠️ Minimal (uses synthpop's) | **Survey-weighted pop synthesis** |
| 3 | SDV (Python) | **BSL 1.1** (NOT OSS) | ✅ v1.37.3 (2026-07), 3530★ | ❌ None (0 grep hits) | ✅✅✅ sdmetrics (MIT) | ML-driven tabular |
| 4 | **synthcity** (Python) | Apache-2.0 | ✅ v0.2.12 (2025-05), 671★, NeurIPS 2023 | ❌ None | ✅✅ Benchmarks framework | Research/benchmarking |
| 5 | SmartNoise-Synth (Python) | MIT | ⚠️ "Stable/maintenance-only" per OpenDP, v1.0.8 (2026-04), 298★ | ❌ None | ⚠️ Basic | DP synthesizers |
| 6 | mostlyai-engine (Python) | Apache-2.0 | ⚠️ Burst-mode v2.6.2 (2026-05), 77★ | ❌ None | ✅ mostlyai-qa | TabularARGN (SOTA, arXiv:2501.12012) |
| 7 | DataSynthesizer (Python) | MIT | ⚠️ v0.1.13 (Oct 2023), 276★ | ❌ None | ⚠️ Basic | DP Bayesian networks |
| 8 | Folktables (Python) | MIT | ❌ **Abandoned** (push 2024-05, 0 releases) | ⚠️ PWGTP/WGTP raw, no API | N/A | NOT a synthesizer — US Census loader |
| 9 | fg-data-synthetic (ex-YData, Python) | MIT | ❌ **Effectively abandoned** (renamed, dead since 2026-04), 1646★ | ❌ None | ❌ Empty `evaluation/` | Avoid for new projects |
| 10 | OpenDP (Python/Rust) | MIT | ✅ v0.15.1 (2026-05), 423★ | N/A | N/A | DP primitives library |

## PRIMARY RECOMMENDATION: `synthpop` (R) + `sdmetrics` (Python) hybrid

### Why synthpop

| Driver | Evidence |
|---|---|
| **Best fidelity OSS** | Frontiers Big Data 2021: synthpop + MOSTLY AI highest TVD fidelity; SDV/synthcity "compromise significantly on accuracy" |
| **Best general utility** | ACM WWW 2025 (Synthetic Survey Data): "Synthpop is optimized for general utility" on national voter file |
| **Beats DL on tabular** | PMC 2024 PGx: "synthpop and copula consistently outperform deep learning approaches" |
| **True OSS (GPL-2\|3)** | Compatible with research/commercial use; no BSL trap |
| **Rich validation built-in** | `utility.tab()`, `utility.gen()`, `compare.synds()`, `disclosure()` |
| **CART-based default robust** | Won't overfit on small consumer panels; well-suited for ~1000-row survey data |
| **JSS peer-reviewed** | Nowok, Raab & Dibben 2016 (JSS 74(11)) |

### Pipeline

```r
library(synthpop)
s1 <- syn.strata(data = consumer_panel,
                 strata = c("region", "age_group"),
                 method = "cart", visit.sequence = ...,
                 m = 5, k = 10000, proper = TRUE)
utility.tab(s1, consumer_panel, vars = c("region","age_group","income"))
utility.gen(s1, consumer_panel, method = "cart")
```
Then SDMetrics (MIT) from Python for cross-framework validation.

### Known blockers

1. **No `weights` in `syn()`** — if panel has design weights, either weighted-resample input first OR post-hoc rake output. Native integration only in simPop.
2. R-only — needs `rpy2`/`reticulate` bridge for Python codebase
3. synthpop CRAN check note "issues need fixing before 2026-08-02" — minor maintenance pressure

## FALLBACK: synthcity (Apache-2.0, Python) when Python-only mandatory

- True OSS (no BSL trap), 671★, NeurIPS 2023 (arXiv:2301.07573)
- 20+ models (CTGAN, TVAE, AdsGAN, PrivBayes, normalizing flows, GReaT LLM)
- Built-in `Benchmarks.evaluate()` covering sanity, statistical, performance, detection, privacy, attacks
- Trade-off: lower statistical fidelity than synthpop per Frontiers 2021

## Survey-weight gap (CONFIRMED from source)

| Tool | `sample_weight` in fit | strata | cluster/PSU | calibrate | rake |
|---|---|---|---|---|---|
| SDV | ❌ | ❌ | ❌ | ❌ | ❌ |
| synthpop | ❌ (not in syn) | ⚠️ syn.strata only | ❌ | ❌ | ❌ |
| **simPop** | ✅ specifyInput(weight=) | ✅ | ✅ hhid= | ✅ calibSample/Pop | ✅ |
| DataSynthesizer | ❌ | ❌ | ❌ | ❌ | ❌ |
| SmartNoise | ❌ | ❌ | ❌ | ❌ | ❌ |
| synthcity | ❌ | ❌ | ❌ | ❌ | ❌ |
| YData/MOSTLY | ❌ | ❌ | ❌ | ❌ | ❌ |

**Action**: If preserving Korean consumer-panel design is hard requirement, **simPop is the only viable tool**. Run in R, export CSV to Python for ML evaluation. Combine with synthpop's utility.tab/gen for validation.

## Benchmarks digest

| Paper | Verdict |
|---|---|
| Frontiers Big Data 2021 (Platzer) | synthpop + MOSTLY AI highest fidelity |
| PMC PGx 2024 (Woillard) | synthpop + copula > DL consistently |
| PMC Correlations 2024 | synthpop "most effective" on small data |
| ACM WWW 2025 | synthpop best general utility on voter file |
| Neurocomputing 2025 (Kindji) | No single method dominates; tuned Copula matches CTGAN |
| bioRxiv 2026 (Trinh) | Gaussian Copula + synthpop highest fidelity |
| NIST CRC 2026 winner (Golob) | SDG method governs privacy risk > attack; DP only at small ε |

**No paper honors survey weights** — running CTGAN vs synthpop vs raking on weighted Korean data is novel contribution.

## EXPAND markers

- **LEAD: TabularARGN model (MOSTLY AI, arXiv:2501.12012)** — WHY: published Jan 2025, Apache-2.0 FOSS, claims SOTA — ANGLE: fetch paper, benchmark vs synthpop on Korean consumer-panel data
- **LEAD: rsdv R package (Venkitasubramanian 2026, OSF preprint)** — WHY: re-implements SDV's Gaussian Copula in R, bridges R/Python divide — ANGLE: fetch preprint, evaluate vs simPop
- **LEAD: arfpy (Adversarial Random Forests, arXiv:2305.14074)** — WHY: Apache-2.0 Python+R; lightweight RF density estimator; almost unknown — ANGLE: pip install arfpy, benchmark
- **LEAD: GenSynthPop R package (TabeaSonnenschein, 5★, MIT, push 2026-07-15)** — WHY: spatially explicit synthetic pop, active — ANGLE: clone, evaluate for Korean sigungu-level
- **LEAD: eqasim-org/synpp (21★, MIT, push 2026-05-31)** — WHY: pipeline framework for population synthesis — ANGLE: read pipeline.yaml, assess KOSIS ingestion
- **LEAD: KAIST Copula CBJF paper (Jeong 2016, PLOS ONE)** — WHY: only published Korean-specific synthetic pop methodology — ANGLE: re-implement in Python `copulas` (MIT)
- **LEAD: SynthEval framework (Lautrup 2024, Data Min Knowl Discov)** — WHY: cited in WWW 2025; canonical evaluation harness — ANGLE: github.com/schneiderkamplab/syntheval

DEAD END: Folktables as Korean substrate — US Census only, no Korean equivalent
DEAD END: UDST/synthpop Python (114★) — last commit Nov 2021, dead
DEAD END: Korean-specific OSS tool — exhausted GitHub search; gap is real
DEAD END: SmartNoise for survey-weight DP — DP and survey design are orthogonal
DEAD END: YData fg-data-synthetic — transferred/dead April 2026

## Claims supported

- CLAIM-A8-1: synthpop (R) is the primary recommendation — supports I1.1 (statistical engine)
- CLAIM-A8-2: SDV is BSL 1.1 not OSS; commercial use needs license — affects governance/repo design (I5.1)
- CLAIM-A8-3: simPop is only survey-weight-native OSS tool — concrete decision for project
- CLAIM-A8-4: No Korean-specific OSS exists — opportunity/gap for project contribution
- CLAIM-A8-5: DL (CTGAN/TVAE) does not beat statistical methods on tabular holdout — confirms A6 finding
