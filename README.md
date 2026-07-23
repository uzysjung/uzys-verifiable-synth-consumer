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
| Phase C — Scaffold | ✅ complete |
| Phase D — Implementation | modules 1-6 ✅ (research, ingestion, harmonization, population + real synthpop, evaluation, decision + binary logit WTP), modules 7-8 ⏳ pending |
| Phase E — Real data ingestion | ✅ NIA 2025 (7 strata, 15.9 MB, SHA-256 verified) |
| Phase F — R bridge | ✅ synthpop 1.x wired; S_pMSE=1.0000 on real NIA validation |

Six CLI commands are working today:

```
uzys research-sources            # survey MDIS/KISDI/KCA/NIA catalog
uzys download-data               # show per-source download procedure + verify checksums
uzys validate-raw-data           # validate variable harmonization coverage
uzys build-population            # load + harmonize + synthpop::syn() — REAL synthesis
uzys validate-population         # 10-step validation suite (5 of 10 steps; balance pending R)
uzys evaluate-service            # choice simulator + binary logit + WTP per segment
```

Two more (`robustness-test`, `generate-report`) are stubbed pending downstream modules.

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

Current baseline: **192 tests passing**, 34 source files, mypy strict.

## Architecture

```
src/uzys_synth_consumer/
├── cli.py                    # Typer entry — 8 subcommands
├── research/                 # ✅ config/data_sources.yaml catalog
├── ingestion/                # ✅ config/ingestion_plan.yaml procedures + SHA-256 verify
├── harmonization/            # ✅ config/variable_harmonization.yaml mappings
├── population/               # ✅ NIA loader + harmonization (synthpop R bridge stubbed)
├── evaluation/               # ⏳ 10-step validation suite (pending data)
├── decision/                 # ⏳ biogeme MXL choice model (pending data)
├── llm/                      # ⏳ pydantic-ai Pattern 1 (pending data)
└── reporting/                # ⏳ HTML/PDF report (pending data)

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
