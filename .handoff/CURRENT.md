# Compaction Resume Anchor

- Updated: 2026-07-22T17:15:00+09:00
- Repository: uzys-verifiable-synth-consumer
- Branch: feat/initial-scaffold
- Commit: b7ef7b1 (Path C complete — first real dataset verified)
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

## Phase D progress + documentation

Module 1/8 ✅ `research/` — commit 58f417e (26 tests)
Module 2/8 ✅ `ingestion/` — commit 08acfac (39 tests)
Module 3/8 ✅ `harmonization/` — commit 83e7a2a (26 tests)
Path B ✅ docs — commit 6c2aa55 (README + AGENTS.md fills + MODEL_CARD.md)
- Cumulative: 91 tests, all green
- Repo now presentable to external contributors

Modules 4-8 ⏳ blocked on real-data acquisition.

## Path C — Real data acquisition ✅ complete

**NIA 2025 (디지털정보격차 실태조사)** acquired and verified end-to-end:

- 7 stratum XLSX files at `data/raw/nia_digital_divide/2025/` (gitignored)
- 15.9 MB total: 일반국민 6.4MB, 농어민/장애인/저소득층/고령층 ~2MB each,
  북한이탈주민/결혼이민자 ~0.6MB each
- Shape confirmed (일반국민 sheet 1): **7,000 rows × 244 columns** — matches
  Phase 1 A4 research exactly
- Columns: 응답ID (response ID), TYP, then Q-coded survey items
  (Q1_1, Q2K1_1_1, Q3, Q4A_1, ...) — typical Korean survey codebook
- License: 공공저작물 제2유형 (출처표시, 상업적 이용금지)
- All 7 SHA-256 checksums recorded in `scripts/checksum/nia_digital_divide.sha256`
- `uzys download-data --source nia_digital_divide` reports **status: verified**

## Verified

- `uv run poe lint`     → All checks passed (ruff 0.15.22)
- `uv run poe typecheck` → Success: no issues in 16 source files (mypy strict)
- `uv run poe test`     → 98 passed in 0.41s
- All 3 working CLI commands smoke-tested against real data

## Pending for module 4 (`population/`)

Codebook interpretation needed — the 244 Q-coded columns must be mapped to
the canonical variables defined in `config/variable_harmonization.yaml`.
Phase 1 A4 catalogued likely mappings (Q1=성별, Q2=나이, Q3=학력, ...);
verification against the actual codebook (likely embedded as a separate
sheet or PDF inside the XLSX) is the next investigation step.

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

**Phase D module 4 (`population/`)** — now unblocked with real NIA data.

Implementation plan:
1. Investigate NIA XLSX codebook (likely a separate sheet) to map Q-coded
   columns to canonical variables. Update `config/variable_harmonization.yaml`
   to remove TODO markers for nia_digital_divide
2. Build Polars loader for NIA XLSX → harmonized DataFrame
3. Define output schema for synthetic population (Pydantic model)
4. R/ synthpop integration via rpy2 (requires R install; document)
5. CLI wiring: `uzys build-population` with --source flag
6. Tests with real NIA fixtures

Estimated: 2-3 hours. Requires R install verification first (synthpop +
simPop packages). If R is not available, build steps 1-3 + 5-6 with a
mock synthpop stub; rpy2 integration becomes a follow-up task.

**Alternative**: Pause Phase D and let the user review the 14 commits
produced this session before authorising module 4 implementation.

## References

- `MEMORY.md` — durable project facts
- `docs/PRD.md` — project scope + success criteria (§6)
- `docs/METHODOLOGY.md` — statistical engine + LLM separation architecture (§§2-4)
- `docs/VALIDATION_PROTOCOL.md` — 10-step validation recipe
- `.omo/ulw-research/20260722-104725/SYNTHESIS.md` — Phase 1 canonical synthesis
- `config/data_sources.yaml` — 4 Korean data source registry
- `config/validation_thresholds.yaml` — machine-readable validation thresholds (refined from A7)
- `pyproject.toml` — dependencies + 8 CLI commands + tooling config
