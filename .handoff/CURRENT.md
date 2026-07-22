# Compaction Resume Anchor

- Updated: 2026-07-22T16:05:00+09:00
- Repository: uzys-verifiable-synth-consumer
- Branch: feat/initial-scaffold
- Commit: 6c2aa55 (Path B documentation complete; Path C blocked on browser auth)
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

## Path C — Real data acquisition status

### NIA (auth-free starting point)

**Probed**: data.go.kr URL is reachable; HTTP 200. The dataset title is
"한국지능정보사회진흥원_디지털정보격차실태조사 통계자료_20251231"
(NIA Digital Divide Survey, end-of-2025 release).

**Blocked**: scripted download via curl returns HTTP 200 with Content-Length: 0
even with captured session cookies — data.go.kr enforces a browser-mediated
download (CSRF/JS check). Direct URL does not work.

**Required user action** (browser, ~2 min):
1. Open https://www.data.go.kr/data/15038422/fileData.do
2. Click "다운로드" button on the top file row (XLSX, codebook 포함)
3. Save as: `data/raw/nia_digital_divide/2025/nia_digital_divide_2025.xlsx`
4. Run verification:

   ```sh
   shasum -a 256 data/raw/nia_digital_divide/2025/*.xlsx
   uv run uzys download-data --source nia_digital_divide --verify-only
   ```

5. Once verified, append the SHA-256 to `scripts/checksum/nia.sha256`
   (creating it; format documented in `scripts/checksum/README.md`)

After this completes, modules 4-8 can be implemented against the real shape
of the NIA data. Modules 4 (`population/`) and 6 (`decision/`) will then
have a real Polars DataFrame input to design around.

## Verified

- `uv run poe lint`     → All checks passed (ruff 0.15.22)
- `uv run poe typecheck` → Success: no issues in 16 source files (mypy strict)
- `uv run poe test`     → 91 passed in 0.44s
- All 3 working CLI commands smoke-tested manually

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

**User-mediated** — open in browser:

```
https://www.data.go.kr/data/15038422/fileData.do
```

Click "다운로드" on the top row (XLSX) and save to:

```
data/raw/nia_digital_divide/2025/nia_digital_divide_2025.xlsx
```

Then run:

```sh
shasum -a 256 data/raw/nia_digital_divide/2025/*.xlsx
uv run uzys download-data --source nia_digital_divide --verify-only
```

Report the SHA-256 back. We will then append it to
`scripts/checksum/nia.sha256`, commit, and resume Phase D module 4
(`population/`) with a real data shape to design around.

**Alternative** if NIA's browser-mediated step is undesirable: KISDI
(https://stat.kisdi.re.kr) offers immediate download after a 10-minute
email registration. MDIS requires ONE-ID bound to a Korean phone number.

## References

- `MEMORY.md` — durable project facts
- `docs/PRD.md` — project scope + success criteria (§6)
- `docs/METHODOLOGY.md` — statistical engine + LLM separation architecture (§§2-4)
- `docs/VALIDATION_PROTOCOL.md` — 10-step validation recipe
- `.omo/ulw-research/20260722-104725/SYNTHESIS.md` — Phase 1 canonical synthesis
- `config/data_sources.yaml` — 4 Korean data source registry
- `config/validation_thresholds.yaml` — machine-readable validation thresholds (refined from A7)
- `pyproject.toml` — dependencies + 8 CLI commands + tooling config
