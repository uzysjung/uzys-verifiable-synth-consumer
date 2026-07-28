# Claim Graph — ULW-Research: Verifiable Synthetic Consumer Agent System

> Single claim store. One node per asserted claim. Workers emit claim candidates via message text; orchestrator decides. High-risk non-code nodes that clear Phase 3b gate are mirrored into the `verified-claims` digest at the top — the sole allowlist the synthesis draws non-code claims from.

## Verified claims digest (Phase 3b gate cleared)

| claim_id | statement | risk_tier | independent_source_domains | counter_search | primary_source | status |
|---|---|---|---|---|---|---|
| _none yet_ | — | — | — | — | — | — |

## Full claim store

| claim_id | statement | claim_type | risk_tier | scope | intent_ids | supporting_obs | contradicting_obs | independent_groups | convergence_status | counter_search_result | primary_source | dependencies | status | synthesis_location |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| _none yet_ | — | — | — | — | — | — | — | — | — | — | — | — | — | — |

## Field conventions
- `claim_type`: `data_access`, `methodology`, `measurement`, `behavior`, `legal`, `compliance`, `tool_capability`, `architecture`
- `risk_tier`: `high` (anything blocking STATISTICALLY_EQUIVALENCT, license/privacy, or core architecture) / `normal`
- `independent_source_domains`: count of distinct root domains (2 pages on same domain = 1)
- `independent_groups`: count of distinct observer-group entries
- `convergence_status`: `supported` / `partial` / `refuted` / `unresolved`
- `counter_search_result`: outcome of the active disconfirming search
- `status`: `supported` / `partial` / `refuted` / `unresolved`
