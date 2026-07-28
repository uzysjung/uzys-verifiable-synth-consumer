# Wave 1 — A11 Hybrid LLM+Stats Architecture (deep, relaunch)

- **Vehicle**: `task(category="deep")` → Sisyphus-Junior
- **task_id**: `bg_f7ead975` / session `ses_0780787c7ffeXXNLV8FKR1W97G`
- **Duration**: 8m 0s

## Bottom line

**Recommended architecture: Pattern 1 (post-hoc rationalization)** — discrete-choice statistical layer (MNL/mixed-logit/HB) samples numeric choice; LLM invoked once, conditioned on (agent_persona_record, chosen_option, alternatives), emits strict 5-field qualitative JSON. Numeric distribution provably unbiased by LLM quirks; qualitative layer provably forbidden from producing numerics via (a) Pydantic schema, (b) regex leak-detector, (c) constitutional critic-revise.

**Recommended framework: Pydantic AI** over DSPy / raw OpenAI Structured Outputs.

## A) Why LLM-only fails (4 converging primary sources)

| Paper | Citation | Failure documented |
|---|---|---|
| **Argyle 2023** | Political Analysis 31(3):337-351, arxiv 2209.06899 | Introduced "silicon sampling"; critically uses `P(token\|context)` NOT free-text — Argyle implicitly endorses "LLM-as-logit, not LLM-as-narrator" |
| **Bisbee 2024** | Political Analysis "Synthetic Replacements" | sd 16.1 vs ANES 31.4; 48% coefs differ; 32% sign flips; reproducibility fails April→July 2023 same prompt |
| **Park 2023** "Diminished Diversity" | arxiv 2302.07267 | 6/14 ManyLabs2 studies zero/near-zero variation ("correct answer" effect); 99.6% conservative vs 99.3% liberal by position order |
| **Santurkar 2023** "Whose Opinions" | ICML 2023, arxiv 2303.17548 | Misalignment ≈ Dem-Rep climate divide; PERSISTS after explicit demographic steering |

**Implication**: LLM emitting "70% likely to purchase" fails on 4 independent axes (no calibration, no variance, position-dependent, non-reproducible). Project prohibition is empirically justified.

## B) Hybrid architectures in literature

### Horton 2023 "Homo Silicus" (NBER WP 31122)
- arxiv 2301.07543, replication github.com/johnjosephhorton/homo_silicus
- Pure LLM-as-respondent (baseline project improves on)
- **Feb 2026 revision introduces mixture-of-theory-grounded-agents calibration**: weights (0.49, 0.00, 0.51) Llama-3-70B to match human distributions — essentially **Pattern 2** (LLM proposes, statistical weights)

### Park 2023 "Generative Agents" (UIST)
- arxiv 2304.03442, DOI 10.1145/3586183.3606763
- Memory stream → retrieval (recency × relevance × importance) → reflection → planning
- **Critical**: produces *believable* behavior, not *representative* behavior. Right reference for memory/reflection layer; WRONG reference for calibrated numeric distributions.

### Concordia (DeepMind, Vezhnevets et al. 2023)
- arxiv 2312.03664, github.com/google-deepmind/concordia (1.6k★)
- Game Master (environment) + Player Entities; GM translates natural-language intent into outcomes, **checking physical plausibility** — partial instance of "separate module above LLM constraining output"
- **March-Olsen 3 questions** per agent per turn: (1) What situation is this? (2) What kind of person am I? (3) What does a person such as I do? — maps directly to qualitative schema
- Design Pattern paper: arxiv 2507.08892

### Negative finding
Direct arxiv search for "LLM as qualitative layer" + "statistical model as choice layer" for survey simulation: **no direct precedent as fused system**. Project's Pattern 1 is novel in survey-simulation domain.

## C) 3 Architecture patterns evaluated

### Pattern 1 (RECOMMENDED): Statistical layer → choice → LLM post-hoc rationalizes

| Property | Status |
|---|---|
| Numeric distribution | **Unbiased by LLM** — comes from MNL/mixed-logit/HB |
| Population alignment | Enforced by choice model coefficients |
| Reproducibility | Choice deterministic given seed; qualitative themes stable |
| LLM bias leak point | Only in WHICH rationale it picks for imposed choice (faithfulness problem) |
| Complexity | Low. 1 LLM call per agent. |
| Mitigation | Feed LLM top-3 contributing covariates as hints, not coefficients |

**Faithfulness concern**: NLP literature on "faithful explanations" (Wiegreffe-Marasovic 2022; ECQA; Cos-E; e-SNLI) — measurable (does explanation embedding correlate with choice-model feature importances?) and mitigable (constitutional critic-revise).

### Pattern 2: LLM proposes K rationales → statistical layer weights

- LLM bias leaks in **which K candidates it proposes** (Santurkar 2023: underrepresented stay underrepresented because LLM doesn't generate their viewpoints)
- Invisible coverage gaps; hard to audit
- Use when: large corpus of real open-ended responses available

### Pattern 3: LLM generates rationale distribution → statistical marginalizes

- Two-stage bias that compounds
- High complexity: fixed taxonomy + labeled dataset + regression mapping
- Almost never appropriate for survey simulation

## D) Prompt engineering for qualitative-only

### Strict Pydantic schema (no numerics anywhere)

```python
class QualitativeResponse(BaseModel):
    comprehension: str          # 1-2 sentences, no numbers
    problem_relevance: str      # 1-2 sentences, qualitative only
    perceived_value: str        # 2-3 sentences, no prices
    trial_intent: str           # enum: would-definitely-try | leaning-toward | neutral | leaning-against | would-not-try
    qualitative_reason: str     # 3-5 sentences, themes only

    @field_validator("*")
    def no_numeric_leak(cls, v):
        if NUMERIC_LEAK.search(v):  # regex catches "$5", "70%", "3 out of 5", "probability 0.8"
            raise ValueError(f"Numeric leak detected: ...")
        return v
```

### Numeric-leak detection — defense in depth

| Layer | Mechanism | Catches |
|---|---|---|
| 1. Regex | NUMERIC_LEAK pattern in pydantic validator | "$5", "70%", "3/5", "probability 0.8" |
| 2. Schema | strict response_format / tool-use | free text where enum required |
| 3. Constitutional critic | 2nd LLM: "Does response contain any numeric value?" | subtle leaks like "vast majority" |
| 4. CoVe self-verification (Dhuliawala 2023, arxiv 2309.11495) | draft → plan verification → answer independently → verified response | internal inconsistency |
| 5. Population-distribution audit | aggregate enum across N=1000; compare to choice model distribution | LLM overriding imposed choice in narrative |

### CoT vs direct generation
- CoT (Wei 2022, arxiv 2201.11903) improves arithmetic/commonsense accuracy
- **But for qualitative layer**: CoT amplifies temperature sensitivity; same (persona, service, seed) produces divergent output across temp ∈ {0.0, 0.3, 0.7}
- **Recommendation**: direct generation at **temperature=0** with `seed`, no CoT for production. CoT reserved for critic-revise pass.

## E) Stability / robustness

### Sclar 2023 prompt sensitivity (arxiv 2310.11324)
- Up to **76 accuracy points** difference on LLaMA-2-13B from prompt formatting alone
- Persists with larger models, more few-shot, instruction tuning
- **Implication**: report RANGE of qualitative outputs across plausible prompt formats, not single point

### Theme-stable definition
> For fixed (agent_record, service, chosen_option) triple, set of themes extracted from N=10 reruns has pairwise similarity ≥ τ=0.85

Token-level variation acceptable; theme drift is the bug.

### Stability metrics

| Metric | Source | Use |
|---|---|---|
| **BERTopic topic-distribution cosine** | Grootendorst 2022 arxiv 2203.05794 | Topic-level stability across reruns |
| Jaccard over keyword sets | Classical IR | Surface-level top-K stability |
| Sentence-BERT cosine | Reimers-Gurevych 2019 | Sentence-embedding stability |
| BERTScore | Zhang 2020 | Token overlap w/ embeddings |
| Krippendorff α on coded themes | Krippendorff 2011 | Human-coder agreement |
| Topic-distribution KL vs benchmark | — | Population alignment |

**BERTopic-specific**: c-TF-IDF topic representations → topic-by-term matrix (`topic_model.c_tf_idf_`) compared cosine-wise across models trained on different rerun pools.

### Population-level convergence
For fixed (service, chosen_option), draw N respondents, compute topic distribution. Repeat M seeds. Require σ < ε for top-K topics. Analogue of Argyle's algorithmic fidelity "Pattern Correspondence" but for qualitative themes.

### Bisbee reproducibility caveat
Same prompt yielded different distributions April→July 2023 due to backend drift. **Pin model version** (e.g. `gpt-4o-2024-08-06` not `gpt-4o`). Archive prompt + model snapshot with every report.

## F) Framework recommendation — Pydantic AI

| Framework | Schema guarantee | Reproducibility | Model-agnostic | Prompt optimization | Fit |
|---|---|---|---|---|---|
| **Pydantic AI** | Native pydantic types; reflection-on-validation-failure retry | Good | Yes (OpenAI/Anthropic/Gemini/DeepSeek/Grok/Cohere/Mistral/Ollama/LiteLLM/Bedrock/Vertex) | None built-in | **BEST** — pydantic source-of-truth |
| DSPy | Pydantic via `Signature`/`Predict` | Good | Yes | **Yes — automatic prompt optimization** | Strong but adds complexity |
| OpenAI Structured Outputs | JSON Schema enforcement | Provider-locked | OpenAI only | None | Strong schema; provider lock-in |
| LangChain | `with_structured_output()` wrapper | OK | Yes | None | Heavyweight |
| Anthropic tool-use | Tool schema | Provider-locked | Anthropic only | None | Strong; provider lock-in |

### Why Pydantic AI

1. **Native pydantic types** — matches our `QualitativeResponse` schema directly
2. **Reflection-on-validation-failure retry loop** — built-in handling of numeric-leak validator failures
3. **Model-agnostic** — switch OpenAI ↔ Anthropic ↔ Gemini without code change
4. **Lowest learning curve** — "FastAPI for agents"
5. **No BSL trap** like SDV

### Why NOT DSPy (despite strong prompt optimization)
- Adds BootstrapFewShot/Teleprompter complexity
- Optimizer may bypass our careful numeric-leak defense by paraphrasing prompts
- Better suited for prompt-engineering-heavy pipelines than strict-schema agents

### Why NOT raw OpenAI Structured Outputs
- Provider lock-in (OpenAI only)
- Bisbee 2024 reproducibility concern (model version drift)
- No automatic retry on validation failure

## EXPAND markers (partial — output truncated)

- **LEAD: Aher 2023 NeurIPS "Using LLMs to Simulate Multiple Humans"** — WHY: 13 canonical experiments, silicons outperform Mechanical Turk on 5/13 — ANGLE: search correct arxiv ID
- **LEAD: Marasovic self-rationalization survey** — WHY: canonical NLP reference for "faithful explanation" measurement — ANGLE: search correct arxiv ID
- **LEAD: Concordia Design Pattern paper (arxiv 2507.08892)** — WHY: DeepMind's authoritative architecture description for GM + Entity pattern — ANGLE: fetch full PDF
- **LEAD: Pydantic AI vs DSPy benchmark on schema-conformance failure rate** — WHY: no head-to-head comparison published; would settle framework choice empirically — ANGLE: build minimal agent in both, run 100 trials, measure pydantic validation failure rate

## Claims supported

- CLAIM-A11-1: Pattern 1 (post-hoc rationalization) is recommended; novel in survey simulation — supports I1, I3 (architecture)
- CLAIM-A11-2: LLM forbidden from emitting numerics — empirically justified by 4 primary sources — supports I3
- CLAIM-A11-3: Pydantic AI recommended framework — concrete decision for project — supports I1.1
- CLAIM-A11-4: Theme-stability definition + BERTopic cosine metric — supports I8.4 (stability testing)
- CLAIM-A11-5: Numeric-leak defense in depth (5 layers) — supports I3 enforcement
