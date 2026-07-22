# Compaction Resume Anchor

- Updated: 2026-07-23T16:40:00+09:00
- Repository: uzys-verifiable-synth-consumer
- Branch: feat/initial-scaffold
- HEAD: a87f1f1 (Phase D module 4 stub mode complete)
- Working tree: clean
- Open PRs: none
- Session commits: 16 (since initial commit; 3 since last compaction @ 0195a03)

## Phase D progress

| Module | Status | Commit |
|---|---|---|
| 1/8 `research/` | ✅ | 58f417e |
| 2/8 `ingestion/` | ✅ | 08acfac |
| 3/8 `harmonization/` | ✅ | 83e7a2a |
| Path B (docs) | ✅ | 6c2aa55 |
| Path C (NIA 2025 data) | ✅ | b7ef7b1 |
| **4/8 `population/` (stub mode)** | **✅** | **e9427c2 + a87f1f1** |
| 5/8 `evaluation/` | ⏳ next | – |
| 6-8 | ⏳ pending | – |

## Verified baseline

- `uv sync --all-extras` resolves cleanly (uv.lock +25 lines for fastexcel deps)
- `uv run poe lint`     → All checks passed (ruff)
- `uv run poe typecheck` → Success: no issues in **21 source files** (mypy strict)
- `uv run poe test`     → **124 passed** in 1.2s (+26 from baseline)
- CLI smoke: `uzys build-population --dry-run` works on real NIA data (7000/2300 records)

## Module 4 deliverables (this session)

**Source modules** (`src/uzys_synth_consumer/population/`):
- `schema.py` — Pydantic v2 SyntheticPerson + SyntheticPopulation; StrEnum
  mirrors for Gender/Region/EducationLevel/EmploymentStatus matching canonical
  YAML; SCHEMA_VERSION = "0.1.0" for drift detection
- `loader.py` — `load_nia_digital_divide()` (auto-detects data sheet) +
  `apply_harmonization()` (uses polars `replace_strict` with inferred
  return_dtype for str/int/float value_maps)
- `synthesizer.py` — `synthesize_population()` stub; raises
  `SynthesizerNotAvailableError` with R install checklist (handles both
  ImportError and ValueError from broken R installations)
- `display.py` — Rich table with column/type/nulls/distinct/sample
- `__init__.py` — public API re-exports

**CLI wiring** (`src/uzys_synth_consumer/cli.py`):
- `uzys build-population --source --year --method --stratum --dry-run --json`
- Path convention: `data/raw/{source}/{year}/*_{stratum}.xlsx`
- `--dry-run` runs loader+harmonization only (no R needed)
- Without `--dry-run`: clean error with install hint

**Harmonization fix** (`config/variable_harmonization.yaml`):
- Replaced Korean placeholder mapping (성별/연령/시도) with real ADQ1-ADQ9 + WT
  codes decoded from NIA 2025 codebook
- All 8 required canonical variables mapped
- value_map type widened in schema.py: `dict[str|int, str]` → `dict[str|int, str|int|float]`
  to support band→midpoint transforms (income, household_size)

**Dependency added**: `fastexcel>=0.12` (Polars XLSX reader, Rust calamine wrapper)

**Tests** (`tests/population/`, +26 tests):
- `test_schema.py` (12) — field validation, enum exhaustiveness, count consistency
- `test_loader.py` (11) — fixture-based loader + harmonization transforms
- `test_harmonization.py` (3) — regression: NIA passes --strict, no TODOs
- `fixtures/nia_tiny_2025.xlsx` (6.5KB, 10-row NIA-shaped fixture, generated
  with openpyxl, committed as binary test artifact)

## Real NIA data shape (confirmed)

- 7 stratum files in `data/raw/nia_digital_divide/2025/` (gitignored)
- Each file has 3 sheets: data + 변수정보(codebook) + 변수값(value labels)
- 일반국민 stratum: 7,000 rows × 244 cols
- 8 canonical demographics all present:
  - ADQ1 (age, continuous years 7-95)
  - ADQ2 (sex, 1/2)
  - ADQ3 (occupation, 15 cats)
  - ADQ4 (education, 4 cats)
  - ADQ8_1 (household_type, binary 1인/다인 — CENSORED for size)
  - ADQ9 (income band, 11 cats → KRW midpoint)
  - ADQ101 (region, 17 시도)
  - WT (design weight, mean=1.0, range 0.25-2.18)

## Next action — Phase D module 5 (`evaluation/`)

The 10-step validation suite per `docs/VALIDATION_PROTOCOL.md`:

1. **4-set split** — C/Tr/V/H partition of input frame
2. **S_pMSE** — propensity-score mean posterior error ≤ 1.5
3. **TVD per variable** — total variation distance vs observed
4. **KS test** — continuous distributions (age, income_midpoint, weight)
5. **chi-square** — categorical distributions (gender, region, employment)
6. **Kish deff + n_eff** — design effect from weights
7. **Wasserstein** — distance metric for continuous marginals
8. **joint distribution** — cross-tab preservation (gender×region etc.)
9. **marginal × marginal** — independence check
10. **5×2×3 stability** — multi-seed/multi-model/multi-prompt variance

Module 5 can be developed entirely against the loader output (real NIA
harmonized frame) WITHOUT requiring the synthpop R bridge — the validation
suite is a consumer of synthetic frames, not a producer. This means module 5
can proceed independently while the R install decision is deferred.

**Pre-flight**: confirm 10-step recipe interpretation in
`docs/VALIDATION_PROTOCOL.md` and `.omo/ulw-research/20260722-104725/`
A7-axis research before implementing test scaffolding.

**Alternative**: Pause and let user review the 3 new commits before authorizing
module 5.

## References

- `MEMORY.md` — durable project facts (read this first on resume)
- `docs/PRD.md` — project scope + success criteria
- `docs/METHODOLOGY.md` — statistical engine + LLM separation contract
- `docs/VALIDATION_PROTOCOL.md` — 10-step validation recipe (next module)
- `.omo/ulw-research/20260722-104725/SYNTHESIS.md` — Phase 1 research synthesis
- `config/variable_harmonization.yaml` — canonical vars + per-source mappings
- `scripts/checksum/nia_digital_divide.sha256` — verified NIA data checksums
- `tests/population/fixtures/nia_tiny_2025.xlsx` — test fixture (committed)
