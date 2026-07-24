# Compaction Resume Anchor

- Updated: 2026-07-24T09:00:00+09:00
- Repository: uzys-verifiable-synth-consumer
- Branch: feat/initial-scaffold
- Commit: 828fd3a (NORTH_STAR.md written)
- Working tree: clean
- Open PRs: none (30 commits unpushed)

## Current state

Phase D 8/8 modules complete (251 tests, 45 source files). Pipeline skeleton operational
end-to-end: NIA load → synthpop::syn → validate → choice sim + logit → LLM defense → HTML report.

NORTH_STAR.md (commit 828fd3a) redefines project phases: Phase 2 (framework) done, **Phase 3
(data + hardening) is current**. Core limitation documented: WTP is circular (simulator params
recovered, not real consumer preference), no behavioral variables beyond 8 demographics, stub LLM
only.

Multi-persona review completed (4 personas, 73 raw → 23 deduped findings). Findings persisted to
`docs/reviews/persona-review-phase-d.md` (commit pending). 6 P0, 11 P1, 6 P2.

## Verified

- `uv run poe test` → 251 passed (2026-07-23)
- `uv run poe lint` → All checks passed (ruff)
- `uv run poe typecheck` → Success: no issues in 45 source files (mypy strict)
- `git status --short` → clean
- End-to-end CLI: all 8 commands smoke-tested against real NIA 2025 data
- S_pMSE = 1.0000 on real NIA validation (self-comparison sanity)
- Persona review findings: persisted to docs/reviews/persona-review-phase-d.md

## What's left

- **6 P0 findings unfixed** (F1-F6 in docs/reviews/persona-review-phase-d.md)
- **30 commits unpushed** — no PR created yet
- **NORTH_STAR.md Phase 3 checklist** all unchecked: persona fixes, NIA behavioral vars,
  KISDI data, CBC conjoint design, real LLM integration, MDIS data
- simPop R package failed to install (lme4/xgboost compile chain) — synthpop only

## Next action

Fix F2 (한국어 숫자어 regex bypass) in `src/uzys_synth_consumer/llm/schema.py` — add
`korean_number_currency` and `korean_number_count` pattern classes to `NUMERIC_LEAK_PATTERNS`.
This closes ~48 of ~77 known bypass vectors. Then F1 → F3 → F4 → F5 → F7 per the
recommended order in `docs/reviews/persona-review-phase-d.md`.

## References

- `docs/NORTH_STAR.md` — live direction document (read first on resume)
- `docs/reviews/persona-review-phase-d.md` — 23 deduped findings (P0/P1/P2)
- `docs/METHODOLOGY.md` — statistical engine + LLM separation contract
- `docs/VALIDATION_PROTOCOL.md` — 10-step validation recipe
- `MEMORY.md` — durable facts (stack, patterns, R bridge install path)
