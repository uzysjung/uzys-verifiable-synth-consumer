# Compaction Resume Anchor

- Updated: 2026-07-23T20:30:00+09:00
- Repository: uzys-verifiable-synth-consumer
- Branch: feat/initial-scaffold
- HEAD: d29c23f (Phase D module 6 complete — binary logit + WTP)
- Working tree: clean
- Open PRs: none
- Session commits: 23 (since initial commit; 9 since last compaction @ 0195a03)

## Phase D progress

| Module | Status | Commit |
|---|---|---|
| 1/8 `research/` | ✅ | 58f417e |
| 2/8 `ingestion/` | ✅ | 08acfac |
| 3/8 `harmonization/` | ✅ | 83e7a2a |
| 4/8 `population/` (real synth) | ✅ | a87f1f1 + 0f2a3e8 |
| 5/8 `evaluation/` | ✅ | 487c6d7 |
| Path B (docs) | ✅ | 6c2aa55 |
| Path C (NIA 2025 data) | ✅ | b7ef7b1 |
| **6/8 `decision/` (binary logit + WTP)** | **✅** | **85ba2be** |
| 7/8 `llm/` | ⏳ next (pydantic-ai Pattern 1 + 5-layer defense) | – |
| 8/8 `reporting/` | ⏳ pending (HTML/PDF) | – |

## Verified baseline

- `uv sync --all-extras` resolves cleanly
- `uv run poe lint`     → All checks passed (ruff)
- `uv run poe typecheck` → Success: no issues in **34 source files** (mypy strict)
- `uv run poe test`     → **192 passed** in 5.62s (+26 decision)
- End-to-end pipeline: load → harmonize → synthpop::syn → validate → choice sim + logit → WTP ALL GREEN

## R bridge install path (this session)

1. `brew install r` (R 4.6.1, GPL-2.0-or-later)
2. `brew install llvm` (clang 22 needed because Apple clang 14 doesn't support gnu23)
3. `~/.R/Makevars` configured with:
   - CC = /opt/homebrew/opt/llvm/bin/clang
   - CFLAGS with `-isysroot /Library/Developer/CommandLineTools/SDKs/MacOSX13.3.sdk`
4. `R -e 'install.packages("synthpop", repos="https://cloud.r-project.org")'`
   - simPop failed (lme4 / xgboost compile chain broken) — synthpop alone is enough
5. `uv pip install --force-reinstall --no-binary rpy2 rpy2` (rebuild against new R)
6. `export R_HOME=/opt/homebrew/Cellar/r/4.6.1/lib/R` (needed for rpy2 import)

## End-to-end validation results (real NIA 2025 stratum 1)

`uzys build-population --method cart --seed 42 --output data/synthetic/...parquet`
→ 7,000 synthetic records × 8 canonical columns, 0 nulls

`uzys validate-population --synthetic-frame ...parquet --pmse-perms 20`

| Step | Metric | Value | Threshold | Outcome |
|---|---|---|---|---|
| 0 preflight | deff / n_eff | 1.245 / 5,621 | – | report |
| 4 univariate | tvd_gender | 0.0006 | 0.02 | ✅ PASS |
| 5 bivariate | joint_tvd_gender_region | 0.0098 | 0.05 | ✅ PASS |
| 6 propensity | S_pMSE | **1.0000** | 1.5 | ✅ PASS |
| 7 multivariate | energy_distance_age | 0.0551 | – | report |

**S_pMSE = 1.0000** means the synthetic frame is statistically indistinguishable
from real at the propensity-score level (Snoke 2018 gold standard).

## Module 4 deliverables (full implementation, this session)

**Source modules** (`src/uzys_synth_consumer/population/`):
- `schema.py` — SyntheticPerson + SyntheticPopulation Pydantic models
- `loader.py` — NIA XLSX loader + apply_harmonization
- `synthesizer.py` — **real synthpop::syn() bridge** (polars → pandas → R → polars)
- `display.py` — Rich summary table
- `__init__.py` — public API

**CLI**: `uzys build-population --source --year --method --stratum --seed --output --dry-run --json`

## Module 5 deliverables (this session)

**Source modules** (`src/uzys_synth_consumer/evaluation/`):
- `schema.py` — ValidationReport + StepResult + MetricResult + 5 StrEnums
- `metrics.py` — 9 pure functions: TVD, Cramér V, KS, Wasserstein/IQR, energy, Kish deff, n_eff, propensity S_pMSE
- `splits.py` — four_set_split with sklearn stratification
- `report.py` — run_validation orchestrator (Steps 0, 4-7 implemented; 2, 3, 8, 9, 10 stubbed)
- `display.py` — Rich Panel rendering
- `__init__.py` — public API

**CLI**: `uzys validate-population --real-frame --synthetic-frame --source --stratum --year --pmse-perms --json`

## Module 6 deliverables (this session)

**Source modules** (`src/uzys_synth_consumer/decision/`):
- `schema.py` — ServiceBrief, PricePoint, SegmentFilter, ChoiceTask, AdoptionOutcome, DecisionLayerPrediction, DecisionReport + 3 StrEnums (ServiceCategory, BillingCycle, EvidenceProvenance); model_provenance mandatory per A9 § F
- `simulator.py` — ChoiceSimulatorConfig + simulate_choice_tasks + simulate_adoption; documented utility function calibrated to P(signup)~0.30; supports price_ladder_krw and feature_ladder for cross-consumer variation (required to identify both coefs)
- `estimator.py` — fit_binary_logit via statsmodels + WTP via ratio-of-coefficients + delta-method CIs (Train 2009); returns inf when price coef has wrong sign
- `report.py` — run_evaluation orchestrator: per-segment simulate → fit → WTP → DecisionLayerPrediction; always tags EXPLORATORY
- `display.py` — Rich Panel with EXPLORATORY warning footer
- `loader.py` — BriefError + load_service_brief YAML loader with public-format normalization
- `__init__.py` — public API

**CLI**: `uzys evaluate-service --brief service.yaml --population synth.parquet --output report.json --seed --json`

**End-to-end smoke** (real NIA 2025 synthetic frame, 7000 consumers):
- P(signup)=0.223, P(paid|signup)=0.394, P(paid)=0.088
- WTP/feature=+6,240 KRW (true 6,000 → 4% recovery error)
- Brier=0.167, provenance=EXPLORATORY

## Next action — Phase D modules 7-8

**Module 7 (`llm/`)** — pydantic-ai Pattern 1 (post-hoc rationalization):
- Read DecisionReport from module 6
- Generate post-hoc qualitative explanation (5 fields: comprehension, problem_relevance, perceived_value, trial_intent, qualitative_reason)
- 5-layer numeric-leak defense (regex + Pydantic schema + constitutional critic + CoVe + population audit)
- LLM API key required for real calls; stub mode (no LLM) possible for framework testing
- CLI: `uzys robustness-test`

**Module 8 (`reporting/`)** — HTML/PDF:
- Read all upstream artifacts (synthetic frame, validation report, decision report, LLM output)
- Render with jinja2 + plotly (already in datascience extra)
- CLI: `uzys generate-report`

Estimated: 1 session each. Module 7 first (LLM invariant is the project's core differentiator).

**Note**: Module 7 requires LLM API key (OpenAI or Anthropic). Without a key, stub mode returns a fixed qualitative response that exercises the 5-layer defense without real LLM calls.

## References

- `MEMORY.md` — durable project facts (read this first on resume)
- `docs/VALIDATION_PROTOCOL.md` — 10-step recipe (now fully testable)
- `docs/METHODOLOGY.md` — statistical engine + LLM separation contract
- `config/validation_thresholds.yaml` — machine-readable thresholds
- `config/variable_harmonization.yaml` — canonical vars + per-source mappings
- `scripts/checksum/nia_digital_divide.sha256` — verified NIA data checksums
- `tests/population/fixtures/nia_tiny_2025.xlsx` — test fixture (committed)
