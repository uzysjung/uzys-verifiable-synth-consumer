# METHODOLOGY — Statistical Engine + LLM Qualitative Layer

**Per project PRD Section 3 (Architecture)**: 합성 소비자의 숫자형 선택 결과를 LLM 자유응답에 직접 의존하지 않는다. 통계 엔진과 LLM을 분리한다.

이 문서는 `.omo/ulw-research/20260722-104725/SYNTHESIS.md`의 Theme 2-4를 실용 방법론으로 전개한다.

---

## 1. Architectural Principle: Hard Separation

| Layer | Owns | Forbidden from |
|---|---|---|
| **Statistical engine** | Population generation, weights, joint distributions, choice probabilities, WTP, CI, n_eff | — |
| **LLM** | Qualitative explanation only (rationales, themes, free-text) | Numbers, prices, probabilities, percentages, counts |

**Empirical justification (A5 literature review, 18 papers)**:
- Bisbee 2024 *Political Analysis*: synthetic s.d. = 16.1 vs ANES 31.4; 48% of coefs differ; 32% sign-flip; reproducibility fails Apr→Jul 2023
- Santurkar 2023 ICML: misalignment ≈ Dem-Rep climate divide; persists after demographic steering
- Park 2023 (arxiv 2302.07267): 6/14 ManyLabs2 zero variation; "correct answer" effect
- Wang 2025 *Nature Machine Intelligence*: 23/24 metric×model comparisons show out-group imitation

**Net verdict**: 2 validate (qualified), 15 refute, 1 inconclusive — LLM-only synthetic respondents are methodologically broken.

---

## 2. Synthetic Population Generation

### 2.1 MVP method: Survey-weighted resampling + Raking/IPF

**Recommendation basis (A6 + A8)**:
- Survey design is first-class — methods #1-#3 natively model weights
- 5+ recent benchmarks (CODATA 2025, Frontiers Big Data 2021, McLamb 2025, arxiv 2506.17847) show simple methods ≥ deep methods on tabular holdout
- CTGAN/GAN-based methods consistently rank bottom tier
- Kish design effect + n_eff give rigorous variance theory

**Pipeline**:
```
1. Raw PUMS + design weights (from MDIS/KISDI/NIA ingestion)
2. Rake weights to population targets (age × sex × region × income quintile)
   via ipfraking (R) OR custom Python implementation
3. Weighted bootstrap n* records (Rao-Wu rescaled)
   → synthetic_population.parquet
4. Validate (see VALIDATION_PROTOCOL.md)
```

### 2.2 Tooling

**Primary**: `synthpop` R package (Nowok, Raab, Dibben 2016 *JSS* 74(11))
- License: GPL-2\|3 (true OSS, no BSL trap like SDV)
- API: `syn.strata(data, strata=, method="cart", visit.sequence=, m=, k=, proper=)`
- Built-in validation: `utility.tab()`, `utility.gen()` (propensity-score), `compare.synds()`, `disclosure()`
- Korean OTT literature precedent (Kim 2021, Park 2024)

**For survey-weight-native**: `simPop` R package (Templ et al., v2.1.3)
- License: GPL-2\|3
- API: `specifyInput(weight=, strata=, hhid=)`, `calibSample()` (g-weight raking), `calibPop()` (simulated annealing)
- **Only OSS tool with native survey-design support** (A8 finding)

**For Python-side validation**: `sdmetrics` (MIT, from SDV ecosystem)
- KSComplement, TVComplement, CorrelationSimilarity, ContingencySimilarity, LogisticDetection, ContinuousKLDivergence, NewRowSynthesis

**Bridge**: `rpy2>=3.5` for calling R from Python

### 2.3 Anti-recommendations

- **CTGAN/TVAE** — bottom tier in 5+ recent benchmarks; CTGAN privacy AUC 0.72 (worst)
- **SDV (Synthetic Data Vault)** — BSL 1.1 (not OSS for production); zero survey-weight support
- **YData / fg-data-synthetic** — abandoned April 2026
- **Folktables** — abandoned, US Census only, NOT a synthesizer

### 2.4 Escalation triggers (when to graduate from MVP)

| Trigger | Action |
|---|---|
| Holdout marginal TVD > 0.05 | Consider MICE-synthesis (Rahlert-Vitali 2020 weighted) |
| TSTR utility gap > 15% | Consider TVAE (only consistently competitive deep method) |
| High-dim sparse categoricals (>50 levels) | Consider Bayesian Network (bnlearn) |
| Cross-table joins needed | Consider HMA (only via SDV; BSL implications) |

---

## 3. Decision Layer — Discrete Choice Models

### 3.1 MVP model: Mixed Logit (MXL) in biogeme

**Recommendation basis (A9)**:
- Captures heterogeneity (random coefficients) — MNL's IIA is violated in any competitive context
- Asymptotic CIs on WTP; upgrade path to HB-MNL (full posterior)
- Korean OTT literature dominant (Kim 2021 *Telematics & Informatics*; Park 2024 *Technology in Society*)
- Implementation: `biogeme 3.3.3` (Bierlaire EPFL) — Python-native, mature

**First MVP fallback**: binary logit via `statsmodels.MNLogit` or `sklearn.LogisticRegression` for 1-day bootstrap when only single-service no-competitive data exists.

**Performance fallback**: `xlogit` (Arteaga 2023) — 43× faster than biogeme for 1000+ Halton draws (GPU acceleration).

### 3.2 WTP elicitation (statistical layer, NOT LLM)

For subscription tier pricing, the recommended pipeline is **Van Westendorp PSM → Conjoint (Deep Sequential)**:

| Method | Output | Cost | When to use |
|---|---|---|---|
| Van Westendorp PSM (1976) | 4 price points (PMC/PME/IPP/OPP) | Low / 100-300 | Phase 1: establish viable range |
| Gabor-Granger (1966) | Revenue-optimal price | Low / 200-400 | Phase 1 alternative |
| CBC Conjoint (Louviere-Woodworth 1983) | Part-worths + market sim | High / 300-500 | Phase 2: feature-level MWTP + competitive share |
| Direct WTP | Average WTP | Very low | ❌ Avoid (15-30% understatement) |

### 3.3 Choice data schema

See `inputs/service_brief.example.yaml` and A9 digest for full Pydantic schema. Key types:
- `ConsumerRecord` (demographics + psychographics + behavioral_priors + covariates)
- `ServiceBrief` (categorical + LLM-generated description + feature_vector)
- `PricePoint` (KRW amount + billing cycle + trial days)
- `ChoiceTask` (consumer × service × price × alternatives)
- `AdoptionOutcome` (signup bool + paid bool + optional VW/GG elicitation)
- `DecisionLayerPrediction` (P signup/paid/paid|signup, WTP point + CI, model_provenance)

### 3.4 Calibration scoring (proper scoring rules)

For every `DecisionLayerPrediction`:
- **Brier score** (proper): `mean((p_i - y_i)^2)` — decomposes into reliability + resolution + uncertainty
- **Log loss** (strictly proper): training loss for choice model
- **Reliability diagram** (CORP/PAV isotonic, Dimitriadis 2023 *Triptych*)
- **AUC alone is insufficient** — blind to miscalibration

**Replace abandoned `properscoring`** with:
- `scikit-learn.brier_score_loss`, `log_loss` for binary
- `xskillscore` for CRPS (continuous ranked probability score)

---

## 4. LLM Qualitative Layer — Pattern 1 (Post-hoc Rationalization)

### 4.1 Pattern selection (A11)

| Pattern | Description | LLM bias leak point | Verdict |
|---|---|---|---|
| **1 (RECOMMENDED)** | Statistical layer → choice → LLM post-hoc rationalizes | Only in which rationale it picks (mitigable via critic) | ✅ |
| 2 | LLM proposes K rationales → statistical layer weights | In K candidates proposed (Santurkar: invisible coverage gaps) | ⚠️ Conditional |
| 3 | LLM generates rationale distribution → statistical marginalizes | Two-stage bias that compounds | ❌ Avoid |

### 4.2 Pydantic AI framework

**Why Pydantic AI over DSPy / OpenAI Structured Outputs**:
- Native pydantic types — matches our strict schema
- Built-in reflection-on-validation-failure retry loop
- Model-agnostic (OpenAI, Anthropic, Gemini, etc.) — avoids provider lock-in
- Lowest learning curve
- No BSL trap

### 4.3 Strict qualitative schema (5 fields)

```python
class QualitativeResponse(BaseModel):
    comprehension: str          # 1-2 sentences, no numbers
    problem_relevance: str      # 1-2 sentences, qualitative only
    perceived_value: str        # 2-3 sentences, no prices
    trial_intent: Literal[
        "would-definitely-try",
        "leaning-toward",
        "neutral",
        "leaning-against",
        "would-not-try"
    ]
    qualitative_reason: str     # 3-5 sentences, themes only

    @field_validator("*")
    @classmethod
    def no_numeric_leak(cls, v: str) -> str:
        # Rejects "$5", "70%", "3 out of 5", "probability 0.8", etc.
        if NUMERIC_LEAK_REGEX.search(v):
            raise ValueError(f"Numeric leak detected: ...")
        return v
```

### 4.4 5-layer numeric-leak defense

| Layer | Mechanism | Catches |
|---|---|---|
| 1. Regex | `NUMERIC_LEAK_REGEX` in pydantic validator | "$5", "70%", "3/5", "probability 0.8" |
| 2. Schema | strict `response_format` / tool-use schema | free text where enum required |
| 3. Constitutional critic | 2nd LLM call: "Does response contain any numeric value?" | subtle leaks like "vast majority" |
| 4. CoVe self-verification (Dhuliawala 2023, arxiv 2309.11495) | draft → plan verification → answer independently → verified response | internal inconsistency |
| 5. Population-distribution audit | aggregate enum across N=1000; compare to choice model distribution | LLM overriding imposed choice in narrative |

### 4.5 Reproducibility

- **Pin model version**: `gpt-4o-2024-08-06` NOT `gpt-4o` (Bisbee 2024 reproducibility caveat)
- **Temperature = 0**, **seed set**, **NO chain-of-thought** for production (CoT amplifies temp sensitivity)
- **CoT reserved for critic-revise pass** only

### 4.6 Theme-stability testing (mandatory)

For fixed `(agent_record, service, chosen_option)` triple, draw N=10 reruns (different seeds):
- **BERTopic topic-distribution cosine** ≥ 0.85 (primary)
- Jaccard over top-20 keyword sets
- Sentence-BERT cosine
- BERTScore F1
- Krippendorff α on coded themes (human coder, n=20 sampled)
- Topic-distribution KL vs real verbatim benchmark

Token-level variation acceptable; theme drift is the bug.

---

## 5. Evidence-Level Tagging

모든 출력값은 다음 중 하나의 tag를 가져야 한다 (A5 + A10):

| Tag | 의미 | 예시 |
|---|---|---|
| `OBSERVED` | 원자료에서 직접 관측 | KISDI 2024 OTT 이용률 96.1% |
| `CALIBRATED` | 공식 통계에 맞춰 보정 | raking 후 지역 분포 |
| `IMPUTED` | 통계적으로 대체 | hot-deck로 결측 보간 |
| `SIMULATED` | 모델이 생성 | synthetic_population.parquet |
| `LLM_INFERRED` | LLM이 추론 (정성) | qualitative_reason 필드 |
| `UNKNOWN` | 근거 없음 | (사용 금지, flag-and-halt) |

`RISK_ASSESSMENT.md` (합성 모집단 공개 시)는 각 변수의 tag 분포를 보고.

---

## 6. Stability & Reproducibility

### 6.1 Stability battery (mandatory per A7)

| Axis | Vary | Measure |
|---|---|---|
| Random seed | ≥5 seeds per condition | SD, IQR of every metric |
| Sample size | 50%, 75%, 100% of training set | Metric convergence curve |
| Model variant | ≥2 synthesizers (e.g., CART + copula) | Inter-model SD |
| Prompt variant (LLM) | ≥3 paraphrases | Prompt-sensitivity SD |
| Calibration variant | Different x_k vectors | Calibration-design SD |

Total: 5 × 2 × 3 = 30 conditions. Variance-of-variance reported.

### 6.2 Per-run artifact manifest

모델 실행마다 다음 JSON sidecar 생성:

```json
{
  "artifact_path": "data/processed/synth_pop_2024.parquet",
  "data_version": "MDIS_KISDI_NIA_2024_q3",
  "code_version": "git:abc1234",
  "model_version": "synthpop_cart_v1.9-2",
  "prompt_version": "qualitative_v3",
  "run_at": "2026-07-22T11:08:00+09:00",
  "random_seed": 42,
  "checksum_sha256": "abc123...",
  "source_surveys": ["MDIS_2024_SHFLC", "KISDI_2024_panel", "NIA_2024_dd"],
  "validation_status": "VALIDATED_POPULATION",
  "n_eff": 8432,
  "deff_kish": 1.187
}
```

---

## 7. References (primary)

### Foundational statistical
- Deville & Särndal 1992 *JASA* 87:418 — calibration estimation
- Kish 1965 *Survey Sampling* Wiley — design effect
- Nowok, Raab, Dibben 2016 *JSS* 74(11) — synthpop methodology
- Snoke, Raab, Nowok, Dibben, Slavković 2018 *JRSS-C* 67(3) — pMSE null distribution
- Woo, Reiter, Oganian, Karr 2009 *J Privacy & Confidentiality* 1(1) — propensity-score utility
- McFadden 1974 — random utility model
- Train 2009 *Discrete Choice Methods with Simulation* — MXL canonical

### LLM persona failure modes
- Argyle et al. 2023 *Political Analysis* 31(3) — silicon sampling
- Bisbee et al. 2024 *Political Analysis* — synthetic replacements critique
- Santurkar et al. 2023 ICML — OpinionsQA
- Park, Schoenegger, Zhu 2023 — Diminished Diversity-of-Thought
- Wang et al. 2025 *Nature Machine Intelligence* — identity group misportrayal
- Shumailov et al. 2024 *Nature* 631 — model collapse

### Korean OTT choice modeling
- Kim et al. 2017 *Telecommunications Policy* 41(3) — Korea+China OTT CBC
- Kim et al. 2021 *Telematics & Informatics* 61 — Korean bundled OTT MXL
- Park et al. 2024 *Technology in Society* — MXL vs reference-dependent

### Re-identification risk
- Rocher, Hendrickx, de Montjoye 2019 *Nature Comm* 10:3069 — 99.98% re-id with 15 attrs
- Cohen 2022 USENIX — k-anonymity downcoding attack

### Architecture / frameworks
- Park, O'Brien, Cai et al. 2023 UIST — Generative Agents (arxiv 2304.03442)
- Horton 2023 NBER WP 31122 — Homo Silicus
- Vezhnevets et al. 2023 — Concordia (arxiv 2312.03664)
- Wei et al. 2022 — Chain-of-Thought (arxiv 2201.11903)
- Dhuliawala et al. 2023 — Chain-of-Verification (arxiv 2309.11495)
- Sclar et al. 2024 ICLR — prompt sensitivity (arxiv 2310.11324)

---

## Cross-reference

- `docs/VALIDATION_PROTOCOL.md` — 10-step validation recipe
- `docs/LIMITATIONS.md` — EXPLORATORY_ONLY criteria, known gaps
- `config/validation_thresholds.yaml` — machine-readable thresholds
- `.omo/ulw-research/20260722-104725/SYNTHESIS.md` — full research synthesis
- `.omo/ulw-research/20260722-104725/wave-1-deep-A6-synthpop-methods.md` — methods deep dive
- `.omo/ulw-research/20260722-104725/wave-1-deep-A9-choice-wtp.md` — choice models deep dive
- `.omo/ulw-research/20260722-104725/wave-1-deep-A11-hybrid-arch.md` — hybrid architecture deep dive
