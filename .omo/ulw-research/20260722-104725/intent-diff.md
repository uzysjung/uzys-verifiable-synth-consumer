# Intent Diff — ULW-Research: Verifiable Synthetic Consumer Agent System

> Orchestrator-owned ledger. One row per expected truth derived from the user's intent, the project meta-prompt, or authoritative docs. Status is `true` (observed reality matches), `violated` (reality differs), or `unknown` (not yet observed). Updated as observations arrive.

## Source intent anchors

- I1: User meta-prompt (Korean Synthetic Consumer Lab) — system separates statistical engine (choices, weights, aggregates) from LLM (qualitative explanation only).
- I2: Definition 2.1 — `STATISTICALLY_EQUIVALENT` requires holdout recovery, not just calibration.
- I3: Architecture 3 — LLM must NOT generate choice probabilities, WTP, or market share.
- I4: Scope 5.1 — official data sources prioritized: MDIS, KISDI, KCA, NIA.
- I5: Guard Rails 7.1 — every numeric value classified OBSERVED/CALIBRATED/IMPUTED/SIMULATED/LLM_INFERRED/UNKNOWN.
- I6: Validation 8 — calibration ≠ validation; design effect, joint distributions, segment stability all required.
- I7: Non-Scope 6 — no real-service validation without actual choice data → no `VALIDATED_DECISION`.

## Expected-truth ledger

| intent_id | expected truth | observed reality | diff | violated invariant | intent source | supporting observations | status |
|---|---|---|---|---|---|---|---|
| I1.1 | System has a statistical engine that owns population generation, weights, choice probabilities, weighted aggregation, and CIs | _pending_ | _pending_ | _pending_ | I1, I3 | _none yet_ | unknown |
| I1.2 | LLM is restricted to qualitative layer (rationales, themes, free-text) and cannot emit numeric choices or probabilities | _pending_ | _pending_ | _pending_ | I1, I3 | _none yet_ | unknown |
| I2.1 | Synthetic population reproduces univariate marginals within 0.1% abs error on calibration set | _pending_ | _pending_ | _pending_ | I2, I8.1 | _none yet_ | unknown |
| I2.2 | ≥90% of holdout univariate proportions fall within original 95% CI; weighted MAE ≤ 1.5%p | _pending_ | _pending_ | _pending_ | I2, I8.2 | _none yet_ | unknown |
| I2.3 | 2D joint distribution TVD ≤ 0.05 on key variable pairs | _pending_ | _pending_ | _pending_ | I2, I8.2 | _none yet_ | unknown |
| I2.4 | Conclusions stable across ≥20 random seeds and LLM prompt variations | _pending_ | _pending_ | _pending_ | I2, I8.4 | _none yet_ | unknown |
| I4.1 | MDIS provides downloadable individual-level microdata for ≥1 of: 인구주택총조사, 가계동향, 가계금융복지, 사회조사, 생활시간조사 | _pending_ | _pending_ | _pending_ | I4, I5.1 | _none yet_ | unknown |
| I4.2 | KISDI 한국미디어패널 microdata is accessible (registration or application) with digital-behavior variables relevant to the project | _pending_ | _pending_ | _pending_ | I4, I5.1 | _none yet_ | unknown |
| I4.3 | 한국소비자원 2025 소비생활지표 individual-level data exists (~10,000 respondents) and is accessible | _pending_ | _pending_ | _pending_ | I4, user note | _none yet_ | unknown |
| I4.4 | NIA 디지털정보격차 실태조사 microdata is accessible and contains digital-competency items usable as Digital Behavior Layer anchor | _pending_ | _pending_ | _pending_ | I4, I5.1 | _none yet_ | unknown |
| I5.1 | Every output value carries an evidence-level tag from {OBSERVED, CALIBRATED, IMPUTED, SIMULATED, LLM_INFERRED, UNKNOWN} | _pending_ | _pending_ | _pending_ | I5 | _none yet_ | unknown |
| I7.1 | Without actual choice data, adoption/WTP results must be marked EXPLORATORY_ONLY, never VALIDATED_DECISION | _pending_ | _pending_ | _pending_ | I7 | _none yet_ | unknown |

## Process notes

- _pending_ fields populate as wave digests arrive (wave-1-N-{axis}.md files).
- Each row will link to `observation-manifest.md` observation_ids and `claim-graph.md` claim_ids.
- A status moves from `unknown` to `true` only after Phase 3b convergence (≥2 independent observation groups).
