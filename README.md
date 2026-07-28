# uzys-verifiable-synth-consumer

A verifiable, LLM-driven synthetic consumer agent framework for scalable
behavior simulation and market research on the Korean population.

## Why

Real survey microdata on Korean consumers is gated behind portal auth
(MDIS ONE-ID), slow academic review (KCA's 10-business-day process), or
plain unavailability. Synthetic populations let consumer research scale,
but only if their statistical fidelity is *verifiable* — not asserted.

This project's hard invariant is that the LLM **never produces numerics**.
A statistical engine (synthpop, simPop, biogeme MXL) owns every weight,
parameter, and sampling decision; the LLM only produces post-hoc qualitative
explanation that is then checked against the statistics. This separation
directly addresses the failure mode documented in 15 of 18 recent
LLM-persona synthetic-responder papers (see `docs/LIMITATIONS.md`).

## Status

| Phase | State |
|---|---|
| Phase 1 — Research (12 deep-research axes) | ✅ complete (`/.omo/ulw-research/20260722-104725/`) |
| Phase 2 — Framework (8/8 modules) | ✅ complete |
| Phase 3 — Data + Calibration | ✅ **NIA 2025 + KISDI 2024** (8,682 panelists, 6 domains) |
| 북극성 검증 | ✅ **PASS** — OTT MAE=1.4pp (합성 vs KISDI 실제) |
| Phase 4 — Real survey + MXL | ⏳ CBC 실제 응답 데이터 수집 대기 (MXL 엔진 구축 완료) |

21 CLI commands working today:

```
# Data pipeline
uzys research-sources            # MDIS/KISDI/KCA/NIA catalog
uzys download-data               # per-source download procedure + verify checksums
uzys validate-raw-data           # variable harmonization coverage

# Population
uzys build-population            # synthpop::syn() — REAL synthesis
uzys validate-population         # 10-step validation suite

# Choice modeling + CBC
uzys evaluate-service            # choice simulator + binary logit + WTP
uzys export-survey               # CBC design → CSV + JSON
uzys simulate-responses          # CBC response simulation
uzys analyze-responses           # conditional logit estimation + WTP
uzys market-simulation           # share-of-preference prediction
uzys optimize-price              # revenue-maximizing price sweep

# Calibration + verification
uzys calibrate                   # KISDI multi-domain calibration (6 domains)
uzys verify-adoption             # synthetic vs KISDI real adoption (VALIDATED)
uzys generic-survey              # YAML-driven generic CBC design
uzys generic-simulate            # YAML-driven generic CBC response simulation
uzys generic-analyze             # YAML-driven generic CBC analysis + WTP
uzys generic-market              # YAML-driven generic market share simulation
uzys generic-optimize            # YAML-driven generic revenue-maximizing price

# Mixed Logit (Phase 4 — IIA relaxation)
uzys mxl-estimate                 # panel MXL via biogeme (random coefficients)

# Reporting
uzys robustness-test             # 5-layer numeric-leak defense
uzys generate-report             # HTML report with provenance + EXPLORATORY warning
```

## Install

Requires Python ≥ 3.12 (biogeme 3.3.3 constraint) and [`uv`](https://docs.astral.sh/uv/).

```sh
git clone <this-repo>
cd uzys-verifiable-synth-consumer
uv sync --all-extras
```

Optional R bridge for synthpop/simPop (Phase D module 4):

```sh
# requires R + the synthpop and simPop packages installed
uv sync --extra rbridge
```

## Verification gate

Every change must pass:

```sh
uv run poe lint        # ruff
uv run poe typecheck   # mypy strict
uv run poe test        # pytest
```

Current baseline: **500 tests** (413 fast + 87 slow/integration), 57 source files, 21 CLI commands, 10 YAML categories, mypy strict.

## Architecture

```
src/uzys_synth_consumer/
├── cli.py                    # Typer entry — 21 subcommands
├── research/                 # ✅ config/data_sources.yaml catalog
├── ingestion/                # ✅ config/ingestion_plan.yaml procedures + SHA-256 verify
├── harmonization/            # ✅ config/variable_harmonization.yaml mappings
├── population/               # ✅ NIA loader + harmonization (synthpop R bridge)
├── evaluation/               # ✅ 10-step validation suite (5/10 implemented)
├── decision/                 # ✅ CBC pipeline + KISDI calibration + generic engine
│   ├── cbc.py                # OTT-specific CBC design (D-efficient)
│   ├── cbc_response.py       # CBC response simulator (MNL + Gumbel)
│   ├── cbc_estimator.py      # conditional logit + WTP + market share + price opt
│   ├── cbc_heterogeneous.py  # individual-attribute CBC simulator (KISDI calibrated)
│   ├── cbc_generic.py        # YAML-driven generic CBC engine (all categories)
│   ├── kisdi_calibration.py  # multi-domain calibration (6 service domains)
│   ├── verify_adoption.py    # synthetic vs KISDI real adoption verification
│   └── behavioral.py         # 9 NIA behavioral variable encoding
├── llm/                      # ⏳ pydantic-ai Pattern 1 (stub mode, API key pending)
└── reporting/                # ✅ HTML report with provenance + EXPLORATORY warning

config/                       # YAML configs (catalog, procedures, mappings, thresholds)
data/raw/{source}/            # GITIGNORED — raw microdata never enters git
scripts/ingestion/{src}.sh    # bash templates for manual portal access
scripts/checksum/             # sha256sum format docs
docs/                         # PRD, DATA_CATALOG, METHODOLOGY, VALIDATION_PROTOCOL, LIMITATIONS
.omo/ulw-research/            # Phase 1 research artifacts (canonical SYNTHESIS.md)
```

## Design invariants (do not violate)

1. **LLM never produces numerics** — 5-layer defense (regex + Pydantic + critic + CoVe + audit)
2. **Raw microdata never in git** — `data/raw/` is gitignored; only scripts + checksums commit
3. **PIPA scope by default** — synthetic data is personal info per PIPC Dec 2024
4. **GPL-2.0-only** — synthpop and simPop are GPL; the project license is contiguous

See `docs/METHODOLOGY.md` for the statistical engine ↔ LLM separation contract
and `docs/VALIDATION_PROTOCOL.md` for the 10-step validation recipe.

## Governance

| Source | License | Redistribution | Auth |
|---|---|---|---|
| MDIS | 통계법 Art 39 | forbidden | ONE-ID (KR residency) |
| KISDI | 공공누리 Type 2 | forbidden (sublicensing) | email consent |
| KCA | academic-only | forbidden | 10-day Review |
| NIA | 공공저작물 Type 2 | forbidden (commercial) | none required |

Citation is mandatory for every source. See `docs/DATA_CATALOG.md` for the
10-rule governance protocol.

## License

GPL-2.0-only. See `LICENSE`.

The choice of GPL-2.0 is deliberate: the core statistical libraries
(`synthpop`, `simPop`) are GPL-2.0, and we want license continuity for
downstream redistributors of derived synthetic populations.
