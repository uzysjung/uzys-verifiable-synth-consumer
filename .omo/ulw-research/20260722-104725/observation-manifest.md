# Observation Manifest — ULW-Research: Verifiable Synthetic Consumer Agent System

> One row per observation. Required fields: `observation_id`, source path or URL, evidence layer, observer group, independence basis, observer, `observed_at`, `valid_at` or `claim_valid_at`, artifact path, quote or line anchor, contamination notes.

| observation_id | source (URL/path) | evidence_layer | observer_group | independence_basis | observer | observed_at | valid_at | artifact_path | quote_anchor | contamination_notes |
|---|---|---|---|---|---|---|---|---|---|---|
| _none yet_ | — | — | — | — | — | — | — | — | — | — |

## Evidence layers
- `primary_official` — Korean gov / agency / 1st-party page or file (e.g., mdis.kostat.go.kr catalog page)
- `primary_academic` — peer-reviewed paper, arxiv, indexed proceedings
- `primary_doc` — official docs (sdv.dev, CRAN vignette, PEP8, etc.)
- `secondary` — academic survey paper citing primary
- `tertiary` — reputable analysis (academic blog w/ citations, technical book)
- `weak` — vendor blog, tutorial site, snippet-only search results (NOT citable for high-risk claims)

## Observer groups
- `wave1-A{1..12}` — first-wave axis workers; each axis is independent of the others by construction (different source territories)
- `wave2-{slug}` — expansion workers spawned from a wave-1 lead
- `verify-{slug}` — Phase 3 verification scripts (executed code)
