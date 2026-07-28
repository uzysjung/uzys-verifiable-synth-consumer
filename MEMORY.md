# MEMORY — uzys-verifiable-synth-consumer

> Durable facts and pointers only. Transient state belongs in `.handoff/CURRENT.md`.

## Identity

**Project**: `uzys-verifiable-synth-consumer` — Verifiable synthetic Korean consumer agent framework.
**License**: GPL-2.0-only.
**Stage**: Pre-Alpha. Phase 1 + Phase C + **Phase D 8/8 complete** + Path B + Path C + R bridge + CBC survey instrument + **KISDI 2024 calibration (6 domains)** + **북극성 검증 PASS (OTT MAE=1.4pp)**. 16 CLI commands operational. Decision module includes ConceptCard, CBC design/simulate/analyze pipeline, heterogeneous simulator (KISDI calibrated), generic YAML-driven CBC engine, and multi-domain calibration.

## Core invariant — LLM never produces numerics

The statistical engine owns population generation, weights, joint distributions, choice probabilities, WTP, CI, n_eff. The LLM owns qualitative explanation only (rationales, themes, free-text). Enforced by 5-layer numeric-leak defense (regex + Pydantic schema + constitutional critic + CoVe + population audit).

Empirical justification: 15 of 18 LLM-persona papers refute LLM-only synthetic respondents (Bisbee 2024 *Political Analysis*, Santurkar 2023 ICML, Park 2023, Wang 2025 *Nature Machine Intelligence*).

## Stack & commands

- **Language**: Python ≥ 3.12 (biogeme 3.3.3 constraint; was 3.11+ — bumped in commit 85242b1)
- **Package manager**: uv (lockfile `uv.lock` — 5095 lines, all extras resolved)
- **Build**: hatchling
- **CLI entry**: `uzys <command>` (Typer 0.27 + Rich 15, Annotated pattern)

| Command | Status | Purpose |
|---|---|---|
| `uv sync --all-extras` | – | Install all deps (dev + rbridge + datascience) |
| `uv run poe lint` | – | ruff check (E/W/F/I/B/C4/UP/RUF/SIM selected) |
| `uv run poe typecheck` | – | mypy strict |
| `uv run poe test` | – | pytest (**463 tests**, all green at HEAD) |
| `uzys research-sources` | ✅ | survey data_sources.yaml catalog |
| `uzys download-data` | ✅ | show ingestion procedures + verify SHA-256 |
| `uzys validate-raw-data` | ✅ | validate variable harmonization coverage |
| `uzys build-population` | ✅ **real** | load + harmonize + synthpop::syn (R bridge wired) |
| `uzys validate-population` | ✅ | 10-step suite: 5 implemented, 5 R-bridge stubs |
| `uzys evaluate-service` | ✅ **real** | choice simulator + binary logit + WTP (EXPLORATORY tag) |
| `uzys robustness-test` | ✅ **real** | qualitative layer + 5-layer numeric defense (stub mode) |
| `uzys generate-report` | ✅ **real** | HTML report with provenance + EXPLORATORY warning |
| `uzys export-survey` | ✅ | CBC design → CSV + JSON for platform fielding |
| `uzys simulate-responses` | ✅ | CBC response simulation (MNL + Gumbel) |
| `uzys analyze-responses` | ✅ | conditional logit estimation + WTP from responses |
| `uzys market-simulation` | ✅ | share-of-preference market prediction |
| `uzys optimize-price` | ✅ | revenue-maximizing price sweep |
| `uzys verify-adoption` | ✅ **VALIDATED** | synthetic vs KISDI real adoption (MAE=1.4pp PASS) |
| `uzys calibrate` | ✅ | KISDI multi-domain calibration (6 domains, 8,682 panelists) |
| `uzys generic-survey` | ✅ | YAML-driven generic CBC design (ecommerce/fintech/etc) |
| `uzys generic-simulate` | ✅ | YAML-driven generic CBC response simulation |
| `uzys generic-analyze` | ✅ | YAML-driven generic CBC analysis + WTP |
| `uzys generic-market` | ✅ | YAML-driven generic market share simulation |
| `uzys generic-optimize` | ✅ | YAML-driven generic revenue-maximizing price sweep |

## Architectural decisions (load-bearing)

1. **Population synthesis**: `synthpop` (R, GPL) + `simPop` (R, GPL, survey-weight-native) via rpy2. SDV rejected — BSL 1.1 (not OSS), zero survey-weight support. CTGAN anti-recommended (5+ benchmarks rank bottom tier).
2. **Choice model**: Mixed Logit (MXL) in `biogeme 3.3.3` (Bierlaire EPFL). Binary logit fallback via statsmodels for 1-day bootstrap.
3. **LLM framework**: `pydantic-ai` (model-agnostic, native pydantic types, reflection-on-validation-failure retry). Pattern 1 (post-hoc rationalization).
4. **Validation**: 10-step recipe — 4-set split (C/Tr/V/H), propensity S_pMSE ≤ 1.5, Kish deff + n_eff mandatory, 5-seed × 2-model × 3-prompt stability.
5. **Governance**: raw Korean public-agency microdata NEVER in git (통계법 Art 39). Synthetic data is PIPA-scope by default (PIPC Dec 2024). 10-rule protocol in `docs/DATA_CATALOG.md`.

## R bridge (synthpop) install path

For reproduction on a fresh macOS checkout:

```sh
brew install r && brew install llvm
# ~/.R/Makevars:
#   CC = /opt/homebrew/opt/llvm/bin/clang
#   CFLAGS = -O2 -isysroot /Library/Developer/CommandLineTools/SDKs/MacOSX13.3.sdk
R -e 'install.packages("synthpop", repos="https://cloud.r-project.org")'
uv pip install --force-reinstall --no-binary rpy2 rpy2
export R_HOME=/opt/homebrew/Cellar/r/4.6.1/lib/R
```

simPop failed to install (lme4 / xgboost compile chain) but synthpop alone
handles the canonical synthesis. Module 4 `synthesize_population()` uses
synthpop::syn(method="cart") by default.

## Verification gate

```bash
uv sync
uv run poe lint
uv run poe typecheck
uv run poe test
```

All four must pass before commit.

## Never

- `data/raw/` in git (통계법 위반)
- 주민등록번호 in any form
- LLM emitting numerics (regex + schema block)
- `VALIDATED_DECISION` without real choice data — use `EXPLORATORY_ONLY`
- `as any` / `@ts-ignore` / type suppression
- Empty catch blocks
- Direct commits to `main`

## Korean data sources (4 anchors, all accessible)

| Source | Access | License | Local data |
|---|---|---|---|
| MDIS (5 surveys) | ONE-ID login (Korean residency required; user-confirmed working) | 통계법 — no redistribution | none yet |
| KISDI 한국미디어패널 | Email + purpose, immediate | 공공누리 2유형 | ✅ 2024 (5 files, 8,682 panelists, 6 domains calibrated) |
| KCA 소비생활지표 | 10-day application review | Academic only, no redistribution | none yet |
| NIA 디지털정보격차 | data.go.kr XLSX, immediate | 공공저작물 2유형 (non-commercial) | ✅ 2025 (7 strata, 15.9 MB, verified) |

## Architectural patterns established (Phase D modules 1-3, Decision module)

- PEP 593 `Annotated[T, typer.Option(...)]` (Typer 0.27 / Click 8.4+ — avoids ruff B008)
- `StrEnum` for status enums (Python 3.11+ idiom, ruff UP042)
- `model_validator(mode="after")` for cross-field consistency (no field-order coupling)
- Pydantic v2 `ConfigDict(extra="forbid")` for trust boundaries, `extra="allow"` only for genuinely heterogeneous data
- Exception chaining pattern: `raise CatalogError(...) from FileNotFoundError(...)`
- Central `_fail()` helper in `cli.py` for uniform stderr + `typer.Exit(code=1)`
- File-name convention: `scripts/checksum/{source_id}.sha256` must match canonical source_id from data_sources.yaml
- CBC design: D-efficient coordinate-descent optimizer (864 full-factorial candidates, 10 restarts, ±25% level balance tolerance per Orme 2010); `generate_cbc_design()` is deterministic with seed

## Key references (pointers, not copies)

- `docs/NORTH_STAR.md` — **live direction document (매 세션 시작 시 읽기)**
- `docs/PRD.md` — Phase 1 원본 비전 (보존용)
- `docs/METHODOLOGY.md` — statistical engine + LLM separation
- `docs/VALIDATION_PROTOCOL.md` — 10-step validation recipe
- `docs/DATA_CATALOG.md` — 10 dataset registry + 10-rule governance
- `docs/LIMITATIONS.md` — 8 EXPLORATORY_ONLY criteria, gaps
- `docs/CONCEPT_CARD.md` — ConceptCard 3-depth rendering design
- `docs/CBC_DESIGN.md` — CBC attribute rationale, D-efficient methodology, fielding guide
- `.omo/ulw-research/20260722-104725/SYNTHESIS.md` — Phase 1 research synthesis (22KB canonical)
- `.omo/ulw-research/20260722-104725/wave-1-deep-A{1..12}-*.md` — 12 axis digests (~110KB total)
- `config/data_sources.yaml` — machine-readable source registry
- `config/validation_thresholds.yaml` — machine-readable thresholds
- `.handoff/CURRENT.md` — transient resume anchor (overwrite on each handoff)
