# Compaction Resume Anchor

- Updated: 2026-07-22T15:00:00+09:00
- Repository: uzys-verifiable-synth-consumer
- Branch: feat/initial-scaffold
- Commit: 08acfac (Phase D module 2/8 complete)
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

Module 1/8 ✅ `research/` — commit 58f417e
- `src/uzys_synth_consumer/research/{schema,loader,display,__init__}.py`
- `uzys research-sources` command wired with --catalog/-c, --json, --validate-only
- 26 tests, all green

Module 2/8 ✅ `ingestion/` — commit 08acfac
- `src/uzys_synth_consumer/ingestion/{schema,planner,verifier,display,__init__}.py`
- `config/ingestion_plan.yaml` (4 sources × 4-5 manual steps each)
- `scripts/ingestion/{mdis,kisdi,kca,nia}.sh` (executable bash templates)
- `scripts/checksum/README.md` (sha256sum format + governance)
- `uzys download-data` command with --source/-s, --plan, --catalog,
  --verify-only, --json flags
- 39 tests (cumulative 65), all green
- New patterns: StrEnum for status; model_validator(mode='after') for
  cross-field consistency; streaming sha256 (1 MiB chunks); zero-byte
  file skip in scan_destination

Modules 3-8 ⏳ pending — `validate_raw_data` / `build_population` /
`validate_population` / `evaluate_service` / `robustness_test` / `generate_report`
all still raise NotImplementedError.

## Verified

- `uv sync --all-extras` resolves cleanly (uv.lock committed, 5095 lines)
- `uv run poe lint`     → All checks passed (ruff 0.15.22)
- `uv run poe typecheck` → Success: no issues in 11 source files (mypy strict)
- `uv run poe test`     → 65 passed in 0.30s (research: 26, ingestion: 39)
- Manual CLI smoke: research-sources + download-data all flags work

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

**Phase D module 3/8 — `harmonization/`** (per planned order)

Implement `uzys validate-raw-data` command. Scope:
- Pydantic schemas for harmonized variable definitions across MDIS/KISDI/KCA/NIA
- Variable mapping config under `config/variable_harmonization.yaml`
- Loader + cross-source alignment validator (sample sizes, weight presence,
  demographic dimensions)
- CLI command with --source filter, --strict mode (exit 1 on missing vars),
  --json output
- 8-12 tests

**Key challenge**: each source uses different variable names for the same
concept (age, gender, region, household_size, income). Phase 1 research
(A5) catalogued these; harmonization maps them to a canonical schema.

## References

- `MEMORY.md` — durable project facts
- `docs/PRD.md` — project scope + success criteria (§6)
- `docs/METHODOLOGY.md` — statistical engine + LLM separation architecture (§§2-4)
- `docs/VALIDATION_PROTOCOL.md` — 10-step validation recipe
- `.omo/ulw-research/20260722-104725/SYNTHESIS.md` — Phase 1 canonical synthesis
- `config/data_sources.yaml` — 4 Korean data source registry
- `config/validation_thresholds.yaml` — machine-readable validation thresholds (refined from A7)
- `pyproject.toml` — dependencies + 8 CLI commands + tooling config
