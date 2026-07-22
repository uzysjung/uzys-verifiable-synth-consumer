# MEMORY — uzys-verifiable-synth-consumer

> Durable facts and pointers only. Transient state belongs in `.handoff/CURRENT.md`.

## Identity

**Project**: `uzys-verifiable-synth-consumer` — Verifiable synthetic Korean consumer agent framework.
**License**: GPL-2.0-only.
**Stage**: Pre-Alpha. Phase 1 (research) + Phase C (scaffold) complete; Phase D (implementation) pending.

## Core invariant — LLM never produces numerics

The statistical engine owns population generation, weights, joint distributions, choice probabilities, WTP, CI, n_eff. The LLM owns qualitative explanation only (rationales, themes, free-text). Enforced by 5-layer numeric-leak defense (regex + Pydantic schema + constitutional critic + CoVe + population audit).

Empirical justification: 15 of 18 LLM-persona papers refute LLM-only synthetic respondents (Bisbee 2024 *Political Analysis*, Santurkar 2023 ICML, Park 2023, Wang 2025 *Nature Machine Intelligence*).

## Stack & commands

- **Language**: Python 3.11+ (with R bridge via rpy2 for synthpop/simPop)
- **Package manager**: uv (lockfile `uv.lock` — generated on first `uv sync`)
- **Build**: hatchling
- **CLI entry**: `uzys <command>` (Typer app at `src/uzys_synth_consumer/cli.py`)

| Command | Purpose |
|---|---|
| `uv sync` | Install deps, generate uv.lock |
| `uv run poe lint` | Ruff lint |
| `uv run poe typecheck` | mypy strict |
| `uv run poe test` | pytest (unit + statistical + integration) |
| `uv run uzys <subcommand>` | 8 subcommands: research-sources, download-data, validate-raw-data, build-population, validate-population, evaluate-service, robustness-test, generate-report |

## Architectural decisions (load-bearing)

1. **Population synthesis**: `synthpop` (R, GPL) + `simPop` (R, GPL, survey-weight-native) via rpy2. SDV rejected — BSL 1.1 (not OSS), zero survey-weight support. CTGAN anti-recommended (5+ benchmarks rank bottom tier).
2. **Choice model**: Mixed Logit (MXL) in `biogeme 3.3.3` (Bierlaire EPFL). Binary logit fallback via statsmodels for 1-day bootstrap.
3. **LLM framework**: `pydantic-ai` (model-agnostic, native pydantic types, reflection-on-validation-failure retry). Pattern 1 (post-hoc rationalization).
4. **Validation**: 10-step recipe — 4-set split (C/Tr/V/H), propensity S_pMSE ≤ 1.5, Kish deff + n_eff mandatory, 5-seed × 2-model × 3-prompt stability.
5. **Governance**: raw Korean public-agency microdata NEVER in git (통계법 Art 39). Synthetic data is PIPA-scope by default (PIPC Dec 2024). 10-rule protocol in `docs/DATA_CATALOG.md`.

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

| Source | Access | License |
|---|---|---|
| MDIS (5 surveys) | ONE-ID login (Korean residency required; user-confirmed working) | 통계법 — no redistribution |
| KISDI 한국미디어패널 | Email + purpose, immediate | 공공누리 2유형 |
| KCA 소비생활지표 | 10-day application review | Academic only, no redistribution |
| NIA 디지털정보격차 | data.go.kr XLSX, immediate | 공공저작물 2유형 (non-commercial) |

## Key references (pointers, not copies)

- `docs/PRD.md` — project requirements, scope, success criteria
- `docs/METHODOLOGY.md` — statistical engine + LLM separation
- `docs/VALIDATION_PROTOCOL.md` — 10-step validation recipe
- `docs/DATA_CATALOG.md` — 10 dataset registry + 10-rule governance
- `docs/LIMITATIONS.md` — 8 EXPLORATORY_ONLY criteria, gaps
- `.omo/ulw-research/20260722-104725/SYNTHESIS.md` — Phase 1 research synthesis (22KB canonical)
- `.omo/ulw-research/20260722-104725/wave-1-deep-A{1..12}-*.md` — 12 axis digests (~110KB total)
- `config/data_sources.yaml` — machine-readable source registry
- `config/validation_thresholds.yaml` — machine-readable thresholds
- `.handoff/CURRENT.md` — transient resume anchor (overwrite on each handoff)
