# Compaction Resume Anchor

- Updated: 2026-07-24T11:30:00+09:00
- Repository: uzys-verifiable-synth-consumer
- Branch: feat/initial-scaffold
- Commit: fb1632d (P0 fixes F1-F6, F15, F24 complete)
- Working tree: clean
- Open PRs: none (32 commits unpushed)

## Current state

Phase D 8/8 framework complete. Phase 3 first milestone (persona review P0
fixes) complete — 7 findings closed in one atomic commit. All 3 NORTH_STAR
invariants now have regression coverage.

265 tests passing (was 251; +14 regression tests added). mypy strict clean
(45 source files). ruff clean.

## Verified

- `uv run poe lint` → All checks passed (ruff)
- `uv run poe typecheck` → Success: no issues in 45 source files (mypy strict)
- `uv run poe test` → 265 passed (2026-07-24)
- `git status --short` → clean
- F2 Korean regex: 14/14 leak cases caught, 12/12 clean cases pass
  (including 이 분의 이야기, 삼계탕, 세그먼트 homograph traps)
- F1 regression: joint-shuffled frame (matching marginals, broken joints)
  now fails bivariate check; old marginal-average check would have passed

## Closed findings (commit fb1632d)

| ID | Invariant | Fix |
|---|---|---|
| F4 | #1 LLM no numerics | DefenseFailureError raised on any defense failure |
| F2 | #1 | Korean number-words regex (오십만원, 백명, 수십명, 십분의 일) |
| F15 | #1 | Bare decimal (0.5) + statistical notation (n=500, sigma=0.05) |
| F3+F6 | #1 | tolerance 0.30→0.15 + intent band realignment |
| F1 | #2 holdout | Joint contingency TVD + within-frame Cramér V delta |
| F5 | test quality | Stub-response leak test iterates all patterns |
| F24 | #3 EXPLORATORY | EvidenceLevel StrEnum blocks VALIDATED_* promotion |

## What's left

- **11 P1 findings** unfixed (F7-F17 in docs/reviews/persona-review-phase-d.md):
  nperms inconsistency, _fail NoReturn annotation, R bridge error handling,
  consumer.get silent defaults, self-comparison test triviality, etc.
- **6 P2 findings** unfixed (F18-F23)
- **32 commits unpushed** — no PR created yet
- **NORTH_STAR Phase 3 next items** (after P1/P2 cleanup):
  - NIA behavioral variable harmonization (Q3, Q10, Q11, Q12, Q30/31)
  - KISDI 미디어패널 data acquisition
  - CBC Conjoint survey design
  - Live LLM integration (API key)
  - MDIS 소비생활조사 data

## Next action

Decide between two paths:
- **(a) Continue P1/P2 cleanup** — close 17 more findings (cosmetic + test
  quality + error handling). Low risk, fast, but doesn't advance toward
  real-data capability.
- **(b) Pivot to NIA behavioral variable harmonization** — give synthetic
  consumers actual preferences beyond demographics. Direct contribution
  to NORTH_STAR Phase 4 (real survey capability) entry conditions.

Recommendation: **(b)**. The P1/P2 findings are not invariant violations
they're quality improvements. Phase 3's goal is "살 붙이기" per NORTH_STAR
decision framework; behavioral variables move toward Phase 4.

## References

- `docs/NORTH_STAR.md` — live direction document (read first on resume)
- `docs/reviews/persona-review-phase-d.md` — 23 findings (P0 closed, P1/P2 open)
- `docs/METHODOLOGY.md` — statistical engine + LLM separation contract
- `MEMORY.md` — durable facts (stack, patterns, R bridge install path)
