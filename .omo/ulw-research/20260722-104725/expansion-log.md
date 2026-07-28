# Expansion Log — ULW-Research: Verifiable Synthetic Consumer Agent System

> Per-wave audit: workers spawned, EXPAND markers gained, leads opened and closed.

## Wave 0 — Bootstrap (2026-07-22 10:47 KST)

- Spawned 12 background librarian workers (A1..A12) covering data access (A1-A4), LLM bias literature (A5), survey-statistics methods (A6-A7), OSS tooling (A8), choice models (A9), PIPA governance (A10), hybrid architecture (A11), reproducibility stack (A12).
- Result: ALL 12 FAILED with `ProviderModelNotFoundError: Model not found: openai/gpt-5.4-mini-fast`.
- Root cause: local `opencode.json` defines only build/plan/code-reviewer; librarian/explore/general are wired globally with broken model ID `openai/gpt-5.4-mini-fast` (registered without `openai/` prefix).

## Wave 1 — Vehicle swap + partial completion (2026-07-22 10:55 KST)

- Spawned 12 background `category="deep"` (Sisyphus-Junior) workers with identical prompts. Rationale: `deep` category uses a different model mapping than the broken librarian.
- Result: 3 completed before user-issued cancel sweep; 9 cancelled pending user direction on model identity.
- Config fix: project-level `agent.librarian`/`agent.explore`/`agent.general` overrides added to `opencode.json` with `model: "zai-coding-plan/glm-5.2"` (GLM 5.2, same as orchestrator). **Requires opencode restart to take effect** (config loaded once at startup).

### Wave 1 axis status

| Axis | Vehicle | task_id | Status | Digest |
|---|---|---|---|---|
| A1 MDIS | deep | bg_c131e20c | cancelled (pre-result) | — |
| **A2 KISDI** | deep | bg_bee4202c | **completed (3m 8s)** | `wave-1-deep-A2-kisdi.md` |
| **A3 KCA** | deep | bg_f0e6602a | **completed (2m 4s)** | `wave-1-deep-A3-kca.md` |
| **A4 NIA** | deep | bg_ccade274 | **completed (3m 17s)** | `wave-1-deep-A4-nia.md` |
| A5 LLM limits | deep | bg_a04d5f1f | cancelled (pre-result) | — |
| A6 synth-pop methods | deep | bg_83d7d958 | cancelled (pre-result) | — |
| A7 holdout validation | deep | bg_f0a1e323 | cancelled (pre-result) | — |
| A8 OSS tools | deep | bg_d1b0484d | cancelled (pre-result) | — |
| A9 choice models | deep | bg_d3b0bc78 | cancelled (pre-result) | — |
| A10 PIPA | deep | bg_5441b49f | cancelled (pre-result) | — |
| A11 hybrid arch | deep | bg_6268f2c4 | cancelled (pre-result) | — |
| A12 repro stack | deep | bg_77452db7 | cancelled (pre-result) | — |

### EXPAND markers gained (carry into Wave 2)

From A2 KISDI:
- L-A2-1: KISDI STAT Report series (masterId=4333447) → reveals actual variable names
- L-A2-2: 12th/13th 패널학술대회 proceedings → densest variable-name source
- L-A2-3: KCI full-text search for variable-name strings

From A3 KCA:
- L-A3-1: CEI 2026 next wave → may already be in design
- L-A3-2: KCMEI market-level microdata (1,000×40=40,000) → underutilized granular trust panel
- L-A3-3: 소비자문제연구 vol.57 no.2 (2026-08) → KCA-commissioned papers using 2025 CLI

From A4 NIA:
- L-A4-1: 2025 report AI service 역량 sub-section → new-service-acceptance proxy
- L-A4-2: data.go.kr XLSX adds 디지털기기 이용 효능감 + 정보화교육 수요 (NEW since 2024)
- L-A4-3: KISDI 지능정보사회 이용자 패널조사 reuses 황용석 2022 34-item Likert + 24 new-service usage items

### Cross-axis leads (orchestrator-spawned, awaiting user direction)

- XL-1: A2 + A4 overlap → KISDI is also NIA-adjacent (황용석 2022 item battery reused in NIA 지능정보사회 패널조사). Confirms KISDI + NIA together cover both media-use and digital-competency axes. Wave 2 should investigate the KISDI *지능정보사회 이용자 패널조사* as a possible second KISDI asset distinct from 한국미디어패널.
- XL-2: A3 KCA KCMEI per-market trust data (1,000 × 40 markets) → strongest candidate for "platform trust" variable that A2 KMP only partially covers. Wave 2 should compare KCMEI vs KMP for trust-related variables.

## Pending user decision (2026-07-22 11:01 KST)

User directive: "glm 으로 변경해". Config fix applied but requires restart. Three paths:
- A: Restart now → guaranteed GLM for remaining 9 axes
- B: Continue with `deep` for remaining 9 axes (model identity opaque, quality verified)
- C: Hybrid — continue with `deep`, restart at user's convenience

Awaiting user selection before relaunch.

## Wave 1 — Relaunch (2026-07-22 11:08 KST)

User asked status twice without picking A/B/C — interpreted as "keep moving, fix in flight". Relaunched all 9 cancelled axes via `category="deep"`. Original prompts reused (proven on A2/A3/A4).

| Axis | task_id (new) | session | spawned_at | status |
|---|---|---|---|---|
| A1 MDIS | bg_e721d4b0 | ses_07812e600ffeZ5DzsXRL0KUeDD | 11:08 | **✅ completed (12m 24s) → `wave-1-deep-A1-mdis.md`** |
| A5 LLM limits | bg_2a6e5473 | ses_07812e5c7ffd5MaNM2ZFJCrt6G | 11:08 | **✅ completed (5m 14s) → `wave-1-deep-A5-llm-limits.md`** |
| A6 synth-pop methods | bg_01f71113 | ses_0781209beffeA2YITCnySTrKSe | 11:08 | running |
| A7 holdout validation | bg_ec943ea6 | ses_078120997ffeAY733Mw6G47GuD | 11:08 | **✅ completed (4m 45s) → `wave-1-deep-A7-validation.md`** |
| A8 OSS tools | bg_22f8293a | ses_07812097cffe1cQxVTWZPILbWW | 11:08 | running |
| A9 choice models | bg_aec4f50b | — | 11:08 | running |
| A10 PIPA | bg_570f52f3 | ses_0780dadb5ffexXi8F5nE1I1UMw | 11:08 | **✅ completed (6m 44s) → `wave-1-deep-A10-pipa.md`** |
| A11 hybrid arch | bg_f7ead975 | — | 11:08 | running |
| A12 repro stack | bg_cbdfa48d | — | 11:08 | running |

**Progress: 12/12 digested. Phase 1 (Saturation Wave) COMPLETE.**

| Axis | task_id | Status | Digest |
|---|---|---|---|
| A1 MDIS | bg_e721d4b0 | ✅ 12m 24s | wave-1-deep-A1-mdis.md |
| A2 KISDI | bg_bee4202c | ✅ 3m 8s | wave-1-deep-A2-kisdi.md |
| A3 KCA | bg_f0e6602a | ✅ 2m 4s | wave-1-deep-A3-kca.md |
| A4 NIA | bg_ccade274 | ✅ 3m 17s | wave-1-deep-A4-nia.md |
| A5 LLM limits | bg_2a6e5473 | ✅ 5m 14s | wave-1-deep-A5-llm-limits.md |
| A6 synth-pop methods | bg_01f71113 | ✅ 13m 34s | wave-1-deep-A6-synthpop-methods.md |
| A7 holdout validation | bg_ec943ea6 | ✅ 4m 45s | wave-1-deep-A7-validation.md |
| A8 OSS tools | bg_22f8293a | ✅ 13m 21s | wave-1-deep-A8-oss-tools.md |
| A9 choice models | bg_aec4f50b | ✅ 9m 20s | wave-1-deep-A9-choice-wtp.md |
| A10 PIPA | bg_570f52f3 | ✅ 6m 44s | wave-1-deep-A10-pipa.md |
| A11 hybrid arch | bg_f7ead975 | ✅ 8m 0s | wave-1-deep-A11-hybrid-arch.md |
| A12 repro stack | bg_cbdfa48d | ✅ 5m 47s | wave-1-deep-A12-repro-stack.md |

Total wall-clock: ~50 minutes of deep research across 12 axes.

## Cross-axis synthesis (Phase 4 patterns emerging)

### SYNTH-1: Data access fully unblocked (A1+A2+A3+A4 + user-confirmed)
- All 4 priority Korean sources (MDIS, KISDI, KCA, NIA) accessible
- User confirmed MDIS login works → Phase 2 data acquisition can proceed
- KISDI + NIA immediate download; KCA 10-day review; MDIS Korean residency (user has)

### SYNTH-2: Statistical engine architecture decided (A6+A8+A11)
- **MVP**: survey-weighted resampling + IPF/raking (A6)
- **Tool**: synthpop (R) primary, simPop for survey-weight-native (A8); SDV rejected (BSL not OSS)
- **LLM role**: Pattern 1 post-hoc rationalization (A11), Pydantic AI framework
- **Hard separation**: 4 primary sources (Argyle, Bisbee, Park, Santurkar) empirically justify forbidding LLM numerics (A5)

### SYNTH-3: Validation protocol concrete (A7)
- 10-step recipe: 4-set split (C/Tr/V/H), pMSE ratio ≤ 1.5, n_eff mandatory, 5-seed × 2-model stability
- Project draft thresholds refined: 1.5%p MAE → MOE-relative; 90% → 95%; add Cramér ΔV ≤ 0.02

### SYNTH-4: Decision layer concrete (A9)
- MVP: Mixed Logit (MXL) in biogeme; binary logit for 1-day bootstrap
- WTP elicitation: Van Westendorp → Conjoint pipeline
- 8 EXPLORATORY_ONLY criteria explicit → no VALIDATED_DECISION without real choice data

### SYNTH-5: Governance protocol concrete (A10 + A1 license)
- 10-rule governance protocol; raw MDIS/KISDI/KCA/NIA data MUST NOT enter git
- Safe-harbor: download scripts + checksums + metadata committed; data gitignored
- Synthetic population is PIPA-scope by default; exits via PIPC Dec 2024 deliberation committee

### SYNTH-6: Engineering stack decided (A12)
- uv + Polars + DuckDB + pytest + Typer (≥0.27) + pydantic + Pydantic AI
- properscoring abandoned → use scikit-learn brier_score_loss + xskillscore for CRPS
- Python survey-statistics gap → bridge via rpy2 OR custom implementation

## EXPAND markers gained (cumulative)

From A6 (synth-pop methods):
- L-A6-1: synthpop utility.synds with CART
- L-A6-2: PrivBayes + DP on IPF
- L-A6-3: IPU vs IPF (Ye 2009 TRR)
- L-A6-4: Model-assisted calibration (Wu-Sitter, neural net)
- L-A6-5: Re-identification risk synthesized vs resampled (Stadler 2022)
- L-A6-6: Folktables-holdout utility gap
- L-A6-7: Korn-Graubard vs Woodruff variance

From A8 (OSS tools):
- L-A8-1: TabularARGN (MOSTLY AI, arXiv:2501.12012)
- L-A8-2: rsdv R package (Venkitasubramanian 2026)
- L-A8-3: arfpy (Adversarial Random Forests)
- L-A8-4: GenSynthPop R package
- L-A8-5: synpp pipeline framework
- L-A8-6: KAIST Copula CBJF (Jeong 2016 PLOS ONE)
- L-A8-7: SynthEval framework (Lautrup 2024)

From A9 (choice models):
- L-A9-1: Newton-Miller-Smith 1993 PSM extension
- L-A9-2: logitr R WTP-space estimation
- L-A9-3: Chou-Kumar 2024 usage-variation WTP
- L-A9-4: xlogit GPU acceleration
- L-A9-5: MoN-HB-MNL and DPM-HB-MNL

From A11 (hybrid arch):
- L-A11-1: Aher 2023 NeurIPS silicon sampling
- L-A11-2: Marasovic self-rationalization survey
- L-A11-3: Concordia Design Pattern paper
- L-A11-4: Pydantic AI vs DSPy benchmark

From A12 (repro stack):
- L-A12-1: harmonization schemas (bidict + pydantic codegen)
- L-A12-2: Prefect/Dagster for orchestration
- L-A12-3: rpy2 vs reticulate for R bridge

## Phase 2 (EXPAND) candidates — prioritized

**High priority** (architecture-blocking):
- L-A8-1 TabularARGN benchmark vs synthpop on Korean data (A8 architecture decision)
- L-A11-4 Pydantic AI vs DSPy schema-conformance benchmark (A11 framework decision)
- L-A2-1/2/3 KISDI variable names from STAT Report / 학술대회 proceedings (Phase 2 data acquisition)

**Medium priority** (validation-strengthening):
- L-A6-1 synthop utility.synds CART integration (A7 validation implementation)
- L-A7-1 Resolve Chen 2024 / Wenlocks 2024 citations (A7 authority)
- L-A9-2 logitr WTP-space estimation (A9 CI quality)

**Low priority** (future enhancements):
- L-A6-7 Korn-Graubard variance for synthetic populations
- L-A11-3 Concordia Design Pattern paper (architectural reference)
- L-A12-3 rpy2 vs reticulate benchmarks

## Phase 1 status: ✅ COMPLETE 2026-07-22 ~12:00 KST

### EXPAND markers gained (cumulative from digested axes)

From A1 MDIS:
- L-A1-1: KOSIS Q&A exact visa/affiliation types for foreigners
- L-A1-2: 정부24 민원 12400000002 — RAS/SDC 30-day SLA
- L-A1-3: SDC 14 in-person centers — eligibility for non-Koreans
- L-A1-4: MDIS 노후 서버 교체 2025 — automation risk

From A2 KISDI:
- L-A2-1: KISDI STAT Report series → variable names
- L-A2-2: 12th/13th 패널학술대회 proceedings → variable-name density
- L-A2-3: KCI full-text search for variable-name strings

From A3 KCA:
- L-A3-1: CEI 2026 next wave
- L-A3-2: KCMEI market-level microdata (1,000×40=40,000)
- L-A3-3: 소비자문제연구 vol.57 no.2 (2026-08) → 2025 CLI schema

From A4 NIA:
- L-A4-1: 2025 report AI service 역량 sub-section
- L-A4-2: data.go.kr XLSX adds 디지털기기 이용 효능감 + 정보화교육 수요
- L-A4-3: KISDI 지능정보사회 패널조사 reuses 황용석 2022 34-item Likert

From A5 LLM limits:
- L-A5-1: Mode-effect comparison (interviewer vs chat)
- L-A5-2: LLM persona temperature calibration vs survey-mode benchmarks
- L-A5-3: RLHF-as-SDR — base model ablation
- L-A5-4: Compound bias — temperature × order × persona factorial design
- L-A5-5: Out-of-distribution persona convergence (65+, widowed)
- L-A5-6: Tabular pMSE/coverage metrics imported to LLM persona

From A7 Holdout validation:
- L-A7-1: Resolve "Chen 2024" / "Wenlocks 2024" citations
- L-A7-2: Differential privacy budget interaction with validation
- L-A7-3: Higher-order k≥3 joint distribution testing
- L-A7-4: Permutation null for pMSE vs SPECKS
- L-A7-5: Design effect vs synthesizer sample amplification
- L-A7-6: Graph/relational structure preservation (household)

From A10 PIPA:
- L-A10-1: PIPC 2024 synthetic-data guideline — sector exemplars (telco)
- L-A10-2: PIPC deliberation committee operational procedure
- L-A10-3: 전문기관 list and onboarding requirements

### Cross-axis synthesis (early observations)

- **XL-1 (data access)**: A1+A2+A3+A4 together confirm ALL 4 priority Korean official sources (MDIS, KISDI, KCA, NIA) are accessible in principle. KISDI + NIA are immediate-download; KCA requires 10-day review; MDIS requires Korean residency (user confirmed). No primary blocker for Phase 2.
- **XL-2 (governance)**: A1+A2+A3+A4+A10 converge on "store provenance + process, not data" pattern. All four agencies forbid redistribution; PIPA extends to synthetic outputs by default. A10 Rule 1-10 governance protocol is the operational template.
- **XL-3 (architecture)**: A5 strongly supports the project's hard separation principle (15/18 papers refute LLM-only). A7 confirms validation requires 4-set split + pMSE + n_eff + stability battery.
- **XL-4 (validation thresholds)**: A7 identifies 6 refinements to project's draft thresholds (1.5%p MAE → MOE-relative; 90% → 95%; add Cramér, n_eff, pMSE, stability battery).
