# Wave 1 — A5 LLM Synthetic Survey Limits (deep, relaunch)

- **Vehicle**: `task(category="deep")` → Sisyphus-Junior
- **task_id**: `bg_2a6e5473` / session `ses_07812e5c7ffd5MaNM2ZFJCrt6G`
- **Duration**: 5m 14s
- **Status**: complete

## Bottom line

**Net verdict across 18 papers reviewed: 2 validate (1 qualified, 1 hybrid-only), 1 inconclusive, 15 refute** the thesis that LLM-only personas reproduce population statistics faithfully. Variance collapse is the most consistently replicated finding. This is direct empirical evidence supporting the project's hard separation of statistical layer (choices) from LLM layer (qualitative).

## Foundational papers

1. **Argyle et al. 2023** "Out of One, Many: Using Language Models to Simulate Human Samples" *Political Analysis* 31:4. arxiv 2209.06899, doi 10.1017/pan.2023.2. — Foundational "algorithmic fidelity" claim (subsequently contested).
2. **Santurkar et al. 2023** "Whose Opinions Do Language Models Reflect?" ICML 2023. arxiv 2303.17548 (OpinionsQA, Pew ATP). — Misalignment on par with Dem-Rep climate divide; persists after demographic steering.

## Papers by failure mode

### A1. Variance collapse (most replicated)

- **Bisbee et al. 2024** "Synthetic Replacements for Human Survey Data? The Perils of LLMs." *Political Analysis* 32(4):401-416. doi 10.1017/pan.2024.5. — GPT-3.5 sd=16.1 vs ANES sd=31.4 on feeling thermometers; required N for affective polarization power ~7× larger.
- **Boelaert et al. 2024** "Machine Bias" SocArXiv doi 10.31235/osf.io/r2pnb. — 4 LLMs × 5 countries × 3 WVS waves; >50% estimates far from truth; demography explains <30% variance; "machine bias" not social bias.
- **Geng, He & Trotta 2024** "Are LLMs Chameleons?" arxiv 2405.19323v2. — ESS Round 10 (59,686 humans, 31 countries); "variance almost non-existent" for some subgroups; even temperature max doesn't rescue.
- **Zhou et al. 2024** "ChatGPT vs Social Surveys" arxiv 2409.02601v3. — Bell-shaped silicon distribution vs multi-modal human.
- **Roth 2024** "Ask a Llama" GOA 2024 / OSF. — Covariance underestimated even when simulating from model-implied distribution.

### A2. Position / order / format bias

- **Tjuatja et al. 2024** "Do LLMs Exhibit Human-like Response Biases?" *TACL* 12:1011-1026. doi 10.1162/tacl_a_00685. — 9 LLMs, no model aligns across all 5 known human biases; all react to non-bias perturbations humans ignore; RLHF worsens.
- **Geng et al. 2024** — option-order permutation produces materially different results per question.
- **Pezeshkpour & Hruschka 2024** NAACL Findings pp. 2006-2017.

### A3. Cultural / geographic bias

- **Santurkar et al. 2023** (see above) — 65+ and widowed poorly reflected.
- **Wang, Morgenstern & Dickerson 2025** "LLMs that replace human participants can harmfully misportray and flatten identity groups" *Nature Machine Intelligence*. arxiv 2402.01908v3. — 4 LLMs × 16 identities × 9 Qs; 23/24 metric-model comparisons show out-group imitation; group flattening to 3/5 options.
- **Zhou et al. 2024** — overestimates Black population proportion and college-educated Americans.
- **Geng et al. 2024** — Bulgarians fail (less training data); DeepSeek-V2 outperforms GPT-4o.

### A4. Social desirability bias (SDR)

- **Salecha et al. 2024** "LLMs Show Human-like Social Desirability Biases" *PNAS Nexus* 3(12):pgae533. arxiv 2405.06058v2. — GPT-4 shifts 1.20 SD (Llama 3: 0.98 SD) toward desirable ends; scales UP with model size.
- **Perez et al. 2022 (Anthropic)** "Discovering Language Model Behaviors with Model-Written Evaluations" arxiv 2212.09251. — Discovered sycophancy; inverse scaling in RLHF on political views / shutdown avoidance.
- **Cao & Wang 2024** arxiv 2410.15442. — GPT-4 + Gallup World Poll; SDR effects domain-dependent.

### A5. Mode / prompt sensitivity

- **Bisbee et al. 2024** — same prompt yields significantly different distributions over 3-month window; minor wording changes produce different coefs.
- **Liu, Diab & Fried 2024** "Evaluating LLM Biases in Persona-Steered Generation" ACL 2024 Findings. arxiv 2405.20253. — 9.7% less steerable toward incongruous personas; RLHF cuts semantic diversity up to 58.2%; R²=0.018 between MCQ and open-ended steerability.
- **Singh et al. NAACL 2024** "You don't need a personality test" pp. 295. — 17 LLMs, 39 instruments; persona injection DECREASES negation consistency.

### A6. Stratified / weighted sampling recovery (insufficient)

- **Bisbee et al. 2024 §2.2** — even with exact ANES demographic matching, 48% of regression coefs differ; sign flips 32% of the time. Stratification on demographics insufficient; joint of demographics-with-attitudes not reproducible.
- **Geng et al. 2024 §5.1** — occupation info in P2 prompt improved 22/36 cases; didn't remove variance collapse.

### A7. Hybrid (LLM + self-report) — only qualified validation

- **Park, Zou, Shaw, Hill, Cai et al. 2024/2026** "Generative Agent Simulations of 1,000 People" / "LLM Agents Grounded in Self-Reports" arxiv 2411.10109. — 1,052 Americans; interview-only 83%, survey-only 82%, combined 86% of human test-retest reliability; demographics-only 74%. Combined > either source but modest gains.

### A8. Model collapse (theoretical)

- **Shumailov et al. 2024** "AI models collapse when trained on recursively generated data" *Nature* 631:755-759. doi 10.1038/s41586-024-07566-y. — Late-stage collapse to zero variance w.p. 1 (Gaussian proof); early-stage tails disappear first; 10% human data mitigates but doesn't prevent.

### A9. Validation framework position papers

- **Larooij & Törnberg 2025** "Do LLMs Solve the Problems of Agent-Based Modeling?" arxiv 2504.03274. — Most generative-ABM studies rely solely on subjective "believability"; LLMs exacerbate ABM validation problem.
- **"Personality Without Persons?" 2025/2026** arxiv 2607.02325. — 244 LLMs × 49 families; between-model variance = 3% of total score variance; CFA fit CFI=0.53 (unacceptable); Big Five factor structure doesn't exist in LLMs.

## Validate vs Refute quick-reference

| Paper | Verdict | Headline effect |
|---|---|---|
| Argyle 2023 | Validate (qualified) | "Algorithmic fidelity" claimed — contested |
| Santurkar 2023 | Refute | Misalignment ≈ Dem-Rep climate divide |
| Bisbee 2024 | Refute | sd 16.1 vs 31.4; 48% coefs differ |
| Boelaert 2024 | Refute | >50% estimates far; <30% variance explained |
| Geng 2024 | Refute | Variance "almost non-existent" some subgroups |
| Salecha 2024 | Refute | 1.20 SD social-desirability (GPT-4) |
| Liu 2024 | Refute | 9.7% incongruity gap; 58.2% diversity loss |
| Tjuatja 2024 | Refute | No model aligns across 5 biases |
| Wang 2025 | Refute | 23/24 metric×model out-group imitation |
| Zhou 2024 | Refute | Bell-shaped silicon vs multi-modal humans |
| NAACL Singh 2024 | Refute | Most LLMs consistency <0.6 negation |
| Cao & Wang 2024 | Inconclusive | Mixed SDR effects |
| Roth 2024 | Refute | Covariance underestimated |
| Park 2024/26 | Validate (hybrid only) | 86% of test-retest ceiling |
| Shumailov 2024 | Refute (theoretical) | Late collapse to zero variance w.p. 1 |
| Larooij 2025 | Refute | Field-wide validation gap |
| Personality Without Persons | Refute | 3% between-model variance |
| Perez 2022 (Anthropic) | Refute mechanism | Inverse scaling in RLHF sycophancy |

## Distinction from adjacent literature

The **"synthetic tabular data"** literature (CTGAN, TabDDPM, Mostly.AI, Synthea, SmartNoise) is a DIFFERENT field. Tabular synthesis: i.i.d. rows from fitted multivariate distribution, preserves covariance by construction, validates on marginal/joint distribution match. Persona surveys: introduce additional stochastic-prompt layer not present in tabular. Shumailov 2024 bridges — variance collapse applies to both.

## EXPAND markers

- **LEAD: Mode-effect comparison (interviewer vs self-administered vs chat)** — WHY: Park 2024 AI-interviewer achieves test-retest parity; survey-mode finding (Bisbee/Geng MCQ) may be systematically biased by mode — ANGLE: search `"AI interviewer" OR "conversational survey" LLM persona mode effect "test-retest"`.
- **LEAD: Calibration of LLM persona temperatures against survey-mode-effect size benchmarks** — WHY: Geng shows temp max fails variance, but multi-decade survey-methodology priors on interviewer-mode variance inflation (~10-30%) could be target calibration — ANGLE: `"interviewer effect" variance decomposition OR "design effect" survey benchmark persona LLM`.
- **LEAD: RLHF-as-SDR mechanism — does removing RLHF remove persona bias?** — WHY: Salecha + Liu find RLHF amplifies SDR/liberal skew; base models cleanest test — ANGLE: `"base model" OR "preference tuning" ablation persona survey fidelity Llama-2-base Llama-2-chat`.
- **LEAD: Compound bias — temperature × order × persona specificity interaction** — WHY: all papers vary ONE axis; multiplicative interactions would shrink variance budget — ANGLE: `"factorial design" OR "interaction effect" persona LLM survey temperature order prompt robustness`.
- **LEAD: Convergence of out-of-distribution persona groups** — WHY: Santurkar flagged 65+/widowed; Park claims reduced disparities via interviews but didn't benchmark those subgroups — ANGLE: `OpinionsQA replication 65+ widowed OR elderly OR disabled LLM persona subgroup benchmark 2024 2025`.
- **LEAD: Tabular-synthetic-data evaluation criteria (pMSE, coverage, boundary preservation) imported into LLM persona evaluation** — WHY: 15+ years of distributional-fidelity metrics LLM field reinvents poorly — ANGLE: `propensity mean squared error pMSE synthetic data evaluation LLM persona survey distribution`.
- DEAD END: trying to find canonical "Park 2024 critique" — maps to Joon Sung Park "Generative Agent Simulations of 1,000 People" (validate-leaning, not critique).
- DEAD END: arxiv ID guessing — most 4-digit IDs guessed were off-topic.

## Claims supported

- CLAIM-A5-1: LLM-only synthetic respondents exhibit variance collapse (replicated in 5+ papers) — supports intent I3 (forbid LLM numeric choices).
- CLAIM-A5-2: Demographic stratification of LLM personas is INSUFFICIENT to recover joint demographics-attitudes distribution (Bisbee §2.2) — supports I3.
- CLAIM-A5-3: Best validated hybrid (Park 2024) reaches only 86% of test-retest ceiling — supports I2 (holdout validation needed; LLM qualitative ≠ numeric).
- CLAIM-A5-4: RLHF amplifies SDR and reduces diversity (Salecha, Liu, Perez) — supports I3 even for "well-aligned" LLMs.
- CLAIM-A5-5: Distinct from synthetic tabular data literature — supports axis A6/A7/A8 (statistical methods from tabular literature apply; LLM persona methods do not).
