# Compaction Resume Anchor

- Updated: 2026-07-22T15:25:00+09:00
- Repository: uzys-verifiable-synth-consumer
- Branch: feat/initial-scaffold
- Commit: 83e7a2a (Phase D module 3/8 complete)
- Working tree: clean
- Open PRs: none

## Current state

**Phase 1 (research) ✅ + Phase C (scaffold) ✅ complete. Phase D (implementation) pending.**

Phase 1 (ULW-research, ~50 min, 12 deep-research axes) produced:
- `.omo/ulw-research/20260722-104725/SYNTHESIS.md` — canonical 22KB synthesis
- 12 axis digests (~110KB total) covering: MDIS/KISDI/KCA/NIA access (A1-A4), LLM persona failure modes (A5), synthetic population methods (A6), holdout validation (A7), OSS tools (A8), choice models (A9), PIPA governance (A10), hybrid LLM+stats architecture (A11), reproducibility stack (A12)
- 6 cross-axis patterns, 12 verified claims, 30+ EXPAND leads

Phase C (implementation handoff) produced:
- Directory scaffold (src/, tests/, docs/, config/, inputs/, data/, scripts/, reports/)
- `pyproject.toml` (uv-managed, deps pinned, 8 Poe tasks)
- 5 docs: PRD, DATA_CATALOG, METHODOLOGY, VALIDATION_PROTOCOL, LIMITATIONS
- 3 configs: data_sources.yaml, population_targets.yaml, validation_thresholds.yaml
- `inputs/service_brief.example.yaml` (OTT 예시 템플릿)
- `src/uzys_synth_consumer/cli.py` (Typer skeleton, 8 commands — raise NotImplementedError)
- `.gitignore` (data/raw, node_modules, etc.)
- `MEMORY.md` (this file's sibling — durable facts)

## Phase D progress

Module 1/8 ✅ `research/` — commit 58f417e (26 tests)
Module 2/8 ✅ `ingestion/` — commit 08acfac (39 tests)
Module 3/8 ✅ `harmonization/` — commit 83e7a2a (26 tests)
- Cumulative: 91 tests, all green
- All 3 modules are config/catalog/validation — no real-data dependency
- Architectural patterns stable: PEP 593 Annotated Typer, StrEnum,
  model_validator(mode='after'), Pydantic v2 ConfigDict, central _fail()

Modules 4-8 ⏳ pending — architectural fork at this point:
- Module 4 `population/`: requires R + synthpop/simPop via rpy2, AND a
  real Polars DataFrame input (no real data downloaded yet)
- Module 5 `evaluation/`: 10-step validation requires actual synthetic
  population to compute TVD/KS/pMSE/n_eff
- Module 6 `decision/`: biogeme MXL requires real choice data
- Module 7 `robustness/`: stability battery requires working modules 4-6
- Module 8 `reporting/`: HTML/PDF generation requires real results

## Verified

- `uv sync --all-extras` resolves cleanly (uv.lock committed, 5095 lines)
- `uv run poe lint`     → All checks passed (ruff 0.15.22)
- `uv run poe typecheck` → Success: no issues in 16 source files (mypy strict)
- `uv run poe test`     → 91 passed in 0.43s
- Manual CLI smoke: research-sources + download-data + validate-raw-data all flags work

## Scaffold fixes applied (commit 85242b1)

- `poe the poet` → `poethepoet` (PEP 508 violation; hatchling build failed)
- `requires-python >=3.11` → `>=3.12` (biogeme 3.3.3 requires Python >=3.12)
- `ruff.target-version py311` → `py312` (matches requires-python)

## What's left

### Phase D — implementation (not started)
- `uv sync` → generate `uv.lock` (current pyproject.toml deps unverified against latest registry)
- Run verification gate (`poe lint && poe typecheck && poe test`) to baseline (tests will fail — `NotImplementedError`)
- Implement 8 CLI subcommands in order:
  1. `research/` — data source catalog refresh
  2. `ingestion/` — download + checksum verify (scripts/ingestion/{source}.sh + scripts/checksum/{source}.sha256)
  3. `harmonization/` — variable harmonization across MDIS/KISDI/KCA/NIA (Pydantic schemas)
  4. `population/` — synthpop/simPop weighted synthesis via rpy2
  5. `evaluation/` — 10-step validation suite (TVD, KS, pMSE, n_eff, stability)
  6. `decision/` — biogeme MXL choice model
  7. `llm/` — Pydantic AI Pattern 1 (5-layer numeric-leak defense)
  8. `reporting/` — HTML/PDF report generation
- Tests: unit + integration + statistical (pytest markers configured)

### Phase D — documentation gaps
- `AGENTS.md` FILL sections (project context template — currently placeholder comments)
- `README.md` (still 1-line default; needs project intro)
- `docs/MODEL_CARD.md`, `docs/RESEARCH_LOG.md`, `docs/FEATURE_ONTOLOGY.md` (2차 MVP)

### Unresolved (from Phase 1 EXPAND leads — non-blocking)
- L-A2-1 KISDI variable names from STAT Reports
- L-A8-1 TabularARGN vs synthpop benchmark on Korean data
- L-A11-4 Pydantic AI vs DSPy schema-conformance benchmark
- L-A7-1 Resolve "Chen 2024" / "Wenlocks 2024" citations

### Known risks / blockers
- `uv.lock` absent — first `uv sync` may surface dependency conflicts
- Typer 0.26 (May 2026) vendored Click (breaking) — pinned `>=0.27` in pyproject.toml
- `properscoring` abandoned (2015) — replaced with `scikit-learn.brier_score_loss` + `xskillscore` (CRPS)
- `pylogit` abandoned (2020) — replaced with `biogeme`
- Python survey-statistics gap — bridge to R via rpy2 OR custom implementation needed

## Next action

**Architectural fork — module 4 onwards requires real data**

Modules 1-3 were config/catalog/validation layers (no statistical computation).
Modules 4-8 are statistical/LLM execution layers that fundamentally require
a Polars DataFrame of real Korean microdata to be meaningful.

### Three viable paths forward:

**Path A: Mock-mode scaffolding for modules 4-8**
- Define output schemas (Pydantic models for synthetic population, choice
  model parameters, validation metrics)
- Build orchestration + CLI with clear "real data required" gates
- Tests use synthetic fixtures (deterministic random data with known stats)
- Pro: ship framework; insertion point ready when data arrives
- Con: significant speculative code; risk of rework when data shape is known

**Path B: Stop Phase D, fill documentation gaps**
- README.md (currently 1-line default)
- AGENTS.md FILL sections (project context template)
- docs/MODEL_CARD.md skeleton
- Pro: makes repo presentable; helps onboarding; zero speculative code
- Con: doesn't advance functional capability

**Path C: Stop Phase D, do real-data acquisition**
- Execute scripts/ingestion/nia.sh first (only source requiring no auth)
- For MDIS: ONE-ID registration + first download
- Then modules 4-8 can be implemented against real shape
- Pro: ends speculation; lets real data drive schema decisions
- Con: requires user-mediated portal auth; KCA = 10 business day wait

**Recommendation**: Path B first (30-60 min, makes repo presentable), then
Path C (user drives portal auth), then return to Phase D modules 4-8 once
the first real dataset is in data/raw/{source}/.

## References

- `MEMORY.md` — durable project facts
- `docs/PRD.md` — project scope + success criteria (§6)
- `docs/METHODOLOGY.md` — statistical engine + LLM separation architecture (§§2-4)
- `docs/VALIDATION_PROTOCOL.md` — 10-step validation recipe
- `.omo/ulw-research/20260722-104725/SYNTHESIS.md` — Phase 1 canonical synthesis
- `config/data_sources.yaml` — 4 Korean data source registry
- `config/validation_thresholds.yaml` — machine-readable validation thresholds (refined from A7)
- `pyproject.toml` — dependencies + 8 CLI commands + tooling config
