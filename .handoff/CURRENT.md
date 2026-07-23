# Compaction Resume Anchor

- Updated: 2026-07-23T18:00:00+09:00
- Repository: uzys-verifiable-synth-consumer
- Branch: feat/initial-scaffold
- HEAD: 487c6d7 (Phase D module 5 stub mode complete)
- Working tree: clean (pending docs commit)
- Open PRs: none
- Session commits: 19 (since initial commit; 5 since last compaction @ 0195a03)

## Phase D progress

| Module | Status | Commit |
|---|---|---|
| 1/8 `research/` | ✅ | 58f417e |
| 2/8 `ingestion/` | ✅ | 08acfac |
| 3/8 `harmonization/` | ✅ | 83e7a2a |
| Path B (docs) | ✅ | 6c2aa55 |
| Path C (NIA 2025 data) | ✅ | b7ef7b1 |
| 4/8 `population/` (stub) | ✅ | e9427c2 + a87f1f1 |
| **5/8 `evaluation/` (stub)** | **✅** | **487c6d7** |
| 6/8 `decision/` | ⏳ blocked on R bridge | – |
| 7/8 `llm/` | ⏳ blocked on R bridge | – |
| 8/8 `reporting/` | ⏳ blocked on R bridge | – |

## Verified baseline

- `uv sync --all-extras` resolves cleanly (uv.lock +25 lines for fastexcel)
- `uv run poe lint`     → All checks passed (ruff)
- `uv run poe typecheck` → Success: no issues in **27 source files** (mypy strict)
- `uv run poe test`     → **162 passed** in 2.75s (+38 from module 4 baseline)
- CLI smoke: 5 commands working on real NIA data

## Module 5 deliverables (this session)

**Source modules** (`src/uzys_synth_consumer/evaluation/`):
- `schema.py` — ValidationReport + StepResult + MetricResult + 5 StrEnums
  (StepId, StepStatus, MetricOutcome, ValidationStatus)
- `metrics.py` — 9 pure functions: tvd_categorical, cramer_v, ks_statistic,
  ks_p_value, wasserstein_normalized_by_iqr, energy_distance, kish_deff,
  n_eff, propensity_pmse (CART + permutation null; handles 0/0 degenerate
  case as perfect equivalence → S_pMSE=1.0)
- `splits.py` — four_set_split() with sklearn stratification on multi-col
  integer-encoded keys
- `report.py` — run_validation orchestrator (Steps 0,4-7 implemented;
  Steps 2,3,8,9,10 stubbed with actionable notes)
- `display.py` — Rich Panel with status colour coding
- `__init__.py` — public API

**CLI wiring**: `uzys validate-population --real-frame --synthetic-frame
--source --stratum --year --pmse-perms --json`

**Config change**: mypy ignore_missing_imports extended to scipy.* + sklearn.*

**Tests** (`tests/evaluation/`, +38 tests):
- `test_metrics.py` (19) — TVD/Cramér V/KS/Wasserstein/energy/Kish invariants
- `test_splits.py` (8) — partition sums, fractions, determinism, no overlap
- `test_report.py` (11) — orchestrator: self-pass, degraded-fail, stub handling

## Module 5 step status (10-step validation recipe)

| Step | Status | Implementation |
|---|---|---|
| 0 preflight | ✅ | Kish deff + n_eff |
| 1 split | stub | four_set_split exists but orchestrator takes V directly |
| 2 calibrate | stub | R survey package required |
| 3 train synth | stub | R synthpop/simPop required |
| 4 univariate | ✅ | TVD per cat var, KS + Wasserstein per continuous |
| 5 bivariate | ✅ | Joint TVD + Cramér V on category pairs |
| 6 propensity | ✅ | S_pMSE via CART + permutation null |
| 7 multivariate | partial | 1-D energy distance (full MMD deferred) |
| 8 stability | stub | 5x2x3 grid requires >=5 synthetic frames |
| 9 holdout | stub | one-shot final test |
| 10 TSTR | stub | optional |

## Real NIA validation smoke (self-comparison sanity)

`uzys validate-population --pmse-perms 10` against NIA 2025 일반국민 stratum:
- deff = 1.245, n_eff = 5,621 (out of 7,000)
- Steps 0/4/5/6 = PASSED
- Steps 2/3/8/9 = NOT_AVAILABLE (R bridge)
- Overall = **INSUFFICIENT_EVIDENCE** (correct: cannot reach VALIDATED
  without R-dependent stability + holdout steps)

## Next action — Phase D modules 6-8 BLOCKED

Modules 6 (`decision/`), 7 (`llm/`), 8 (`reporting/`) all require a synthetic
population to operate on, which requires the R/synthpop bridge (Phase D
module 4 follow-up). Three paths forward:

1. **Install R + synthpop + simPop** — unblocks modules 4 (real synth),
   5 (stability battery), 6 (MXL), 7, 8. Requires user to run:
     ```
     brew install r
     R -e 'install.packages(c("synthpop", "simPop"))'
     ```
   Then `uv sync --extra rbridge` and verify `python -c "import rpy2"`.

2. **Switch to Python-only synthesizer** —放弃 GPL contiguity, adopt SDV
   (BSL 1.1) or copulas (BSD-3). Not recommended — violates Phase 1 research
   decision (A6, A8).

3. **Pause and document** — current state is a complete stub-mode framework
   that demonstrates the architecture end-to-end. Could be a checkpoint
   for user review before R install commitment.

**Recommendation**: Path 1 (install R). The stubs are designed for a
drop-in replacement once the bridge lands. Estimated 1-2 sessions of work
to wire synthpop::syn() into the existing synthesizer stub.

## References

- `MEMORY.md` — durable project facts (read this first on resume)
- `docs/VALIDATION_PROTOCOL.md` — 10-step validation recipe (now implemented)
- `docs/METHODOLOGY.md` — statistical engine + LLM separation contract
- `.omo/ulw-research/20260722-104725/wave-1-deep-A7-validation.md` — A7 research
- `config/validation_thresholds.yaml` — machine-readable thresholds
- `config/variable_harmonization.yaml` — canonical vars + per-source mappings
- `scripts/checksum/nia_digital_divide.sha256` — verified NIA data checksums
