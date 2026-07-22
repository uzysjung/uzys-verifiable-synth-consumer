# Compaction Resume Anchor

- Updated: 2026-07-22T13:35:00+09:00
- Repository: uzys-verifiable-synth-consumer
- Branch: feat/initial-scaffold
- Commit: see `git log -1` on this branch (initial scaffold commit)
- Working tree: clean (after atomic commit)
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

## Verified

- `find . -type f` confirms 25+ project files in correct locations (docs/, config/, src/, inputs/, tests/, scripts/)
- `pyproject.toml` syntactically valid ( hatchling build, 8 Poe tasks defined )
- `opencode.json` JSON-valid; librarian/explore/general agents overridden to GLM 5.2
- `.omo/ulw-research/20260722-104725/` contains 17 files (SYNTHESIS + 12 digests + 4 orchestration)
- Git tree clean after commit on `feat/initial-scaffold`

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

**Single executable step**:

```bash
uv sync && uv run poe lint && uv run poe typecheck
```

This generates `uv.lock`, surfaces any dependency conflicts against current pyproject.toml, and baselines the verification gate. After this passes, begin implementing `src/uzys_synth_consumer/research/` module first (simplest — just YAML metadata refresh from `config/data_sources.yaml`).

## References

- `MEMORY.md` — durable project facts
- `docs/PRD.md` — project scope + success criteria (§6)
- `docs/METHODOLOGY.md` — statistical engine + LLM separation architecture (§§2-4)
- `docs/VALIDATION_PROTOCOL.md` — 10-step validation recipe
- `.omo/ulw-research/20260722-104725/SYNTHESIS.md` — Phase 1 canonical synthesis
- `config/data_sources.yaml` — 4 Korean data source registry
- `config/validation_thresholds.yaml` — machine-readable validation thresholds (refined from A7)
- `pyproject.toml` — dependencies + 8 CLI commands + tooling config
