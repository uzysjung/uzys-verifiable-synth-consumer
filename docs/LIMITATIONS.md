# LIMITATIONS — Known Gaps + EXPLORATORY_ONLY Criteria

**Per project PRD Section 7 (Non-Scope) + A7 + A9 + A10 research.**

이 문서는 시스템의 한계를 명시적으로 기록한다. 사용자는 이 한계를 인지한 상태에서 결과를 해석해야 한다.

---

## 1. EXPLORATORY_ONLY Criteria — 8 Conditions

채택 확률(WTP, P(signup), P(paid))은 **exploratory** (not decision-grade) 이다 — 다음 8개 조건 중 **하나라도** 성립하면:

1. **No revealed-preference (RP) ground truth** — 캘리브레이션 타겟 자체가 stated-preference survey 또는 LLM-generated label (not real purchase data). 가상 편향 10-30% (Miller et al. 2011 *Marketing Science*).

2. **LLM-synthetic respondents** — "consumer"가 choice task에 응답하는 것이 LLM persona이면, 응답 분포는 인간 모집단이 아닌 LLM의 사전확률을 반영. 결과는 *"채택에 대한 시뮬레이션된 믿음"* 이지 측정이 아님. 반드시 label로 명시.

3. **No price variation in underlying data** — 가격이 한 번도 변하지 않으면 WTP 식별 불가 (Chou & Kumar 2024 *Marketing Science* 43(4)). Usage variation으로 우회 가능하나 exogeneity 조건 입증 필요.

4. **Small effective N** — 파라미터당 유효 표본 < 5 → 추정 불안정 (Hein et al. 2020). n_eff 보고 필수.

5. **No holdout / no cross-validation** — 홀드아웃 task 또는 k-fold CV 없이 training data에서 Brier/log-loss 계산은 의미 없음. biogeme `b04_validation` 예제 참조.

6. **Aggregated elasticity** — 단일 aggregate 가격 계수는 세그먼트 이질성을 마스킹 (Simon-Kucher 2022: 스트리밍에서 3개의 명확한 WTP 세그먼트 존재). 세그먼트별 보고 또는 명시적 이질성 경고 필수.

7. **No calibration curve reported** — AUC만으로는 불충분 (A11 Section C.4). Reliability diagram 없이 예측 P 값을 확률로 신뢰할 수 없음.

8. **No CI on WTP** — Ipsos 2023: MIPP는 CI를 최대 50%까지 과소추정. 점 추정 WTP without bounds는 의사결정에 부적합.

### Operational rule

모든 `DecisionLayerPrediction`은 위 8개 조건 중 어느 하나라도 해당되면 `model_provenance = "exploratory"`를 가져야 한다. Downstream UI/dashboards/reports는 반드시 **"exploratory — 실제 구매 데이터로 검증되지 않음"** 경고를 렌더링.

### Upgrade path: EXPLORATORY_ONLY → VALIDATED_DECISION

`VALIDATED_DECISION` 상태로 승급하려면:
- 실제 서비스 런칭 후 행동 데이터 (signup rate, conversion, retention) 수집
- 캘리브레이션 커브 + Brier score + log loss against real RP data
- 세그먼트별 선택률 오차 + 가격·기능 변화에 대한 방향성 일관성
- 기준모델 대비 성능 + 시간 또는 서비스 단위 out-of-sample 검증
- 최소 20 random seed 반복 + LLM model/prompt variation 안정성

---

## 2. LLM Layer Limitations

### 2.1 Variance collapse은 RLHF로 악화
- Salecha et al. 2024 *PNAS Nexus*: GPT-4 1.20 SD social-desirability shift; **scales UP with model size**
- Liu et al. 2024 ACL: RLHF reduces semantic diversity up to **58.2%**
- Perez et al. 2022 (Anthropic): inverse scaling in RLHF sycophancy
- **Implication**: 더 "정렬된" 최신 모델일수록 persona bias가 worse. Base model 벤치마크 필요.

### 2.2 Reproducibility failure across model versions
- Bisbee 2024: same prompt yielded different distributions April→July 2023 due to backend drift
- **Mitigation**: pin model version (`gpt-4o-2024-08-06` NOT `gpt-4o`); archive prompt + model snapshot with every report

### 2.3 Persona bias for underrepresented groups
- Santurkar 2023: 65+, Mormon, widowed, high-religious-attendance poorly reflected
- Wang 2025 *Nature Machine Intelligence*: misportrayal of White person, non-binary, impaired-vision personas (closer to out-group imitation than in-group self-representation)
- **Implication**: 한국 65+ 세그먼트, 장애인, 다문화가구 등에 대한 결과는 특히 주의. 해당 세그먼트 추가 검증 필요.

### 2.4 Position/order sensitivity
- Tjuatja et al. 2024 *TACL*: 9 LLMs, no model aligns across all 5 known human biases; all react to non-bias perturbations
- Sclar et al. 2024 ICLR: up to **76 accuracy points** difference from prompt formatting alone
- **Implication**: 결과는 plausible prompt formats의 range로 보고, single point estimate로 보고하지 않는다.

### 2.5 Cultural / geographic bias
- Geng et al. 2024: Bulgarians fail (less training data); DeepSeek-V2 outperforms GPT-4o
- **Implication**: 한국 데이터에서의 성능은 별도 검증 필요; 미국-중심 벤치마크 결과를 직접 전이하지 말 것.

### 2.6 Personality trait translation invalid
- "Personality Without Persons?" 2025: 244 LLMs × 49 families; between-model variance = 3%; CFA fit CFI=0.53 (unacceptable)
- **Big Five factor structure does not exist in LLMs**; psychometric translation invalid

---

## 3. Statistical Layer Limitations

### 3.1 Python survey-statistics gap
- `properscoring` abandoned (2015) → use `scikit-learn.brier_score_loss` + `xskillscore`
- `pylogit` abandoned (2020) → use `biogeme`
- `survey-weights`, `scikit-survey` don't exist on PyPI
- R `survey` package equivalent 없음 → rpy2 bridge OR custom implementation 필요

### 3.2 Variance estimation for synthetic populations
- Korn-Graubard vs Woodruff debate 미해결
- 대부분의 synthetic-data evaluations은 synthesis-imputation variance만 보고 (Rubin 1987)
- 원조사 설계 variance + 합성 variance 결합은 non-trivial (Raghunathan, Kinney-Reiter 2010)
- **Implication**: 신뢰구간이 과소추정될 수 있음.

### 3.3 Survey weights not natively supported in Python tools
- SDV: 0 grep hits for `sample_weight`/`strata`/`cluster`
- synthcity: same
- DataSynthesizer: same
- **Only simPop (R)** has native support via `specifyInput(weight=, strata=, hhid=)`
- **Implication**: Python-only codebase는 R bridge (rpy2) 또는 custom post-hoc calibration 필요

### 3.4 Temporal drift / vintage effects
- 3 sources: 인구 drift, survey-design drift, event shocks (COVID)
- Ma & Srinivasan 2016: synthetic error scales linearly with input control-table error
- **Implication**: 합성 모집단의 vintage 명시; 연례 재검증 필수; F^k(old_synth, new_wave)가 drift detector

---

## 4. Data Source Limitations

### 4.1 KISDI variable names not publicly crawlable
- 코드북 PDF가 JavaScript-driven consent popup 뒤에 위치
- 변수 GROUP labels는 catalog-visible, but specific `q*-_*` names require registration
- **Workaround**: read KISDI STAT Report series (masterId=4333447) or 학술대회 proceedings

### 4.2 Exact 2024 사회조사 sample size unverified
- KOSTAT press pages are JS-rendered / anti-scrape
- Order of magnitude ~5,000-6,000 HH firmly established but exact n couldn't be freshly verified
- **Workaround**: verify from `통계설명자료` PDF post-login

### 4.3 NIA 2025 report PDF bcIdx not in crawlable text
- 공개 listing에서 2025 bcIdx가 노출되지 않음
- 2024 bcIdx (27832)는 verified
- **Workaround**: NIA landing page (cbIdx=81623)에서 topmost post 클릭

### 4.4 Foreign-researcher MDIS access blocked
- Two KOSIS Q&A answers (boardIdx 334962, 334907) explicit:
  > "Statistics Korea provides microdata to foreigners only who reside in Korea and work for universities, research institutes or public agencies in Korea."
- **Implication**: 외국인 팀원은 한국 거주 + 한국 기관 소속 필수. 본 프로젝트 사용자는 한국 거주 (login confirmed).

### 4.5 KTUS 2024 microdata not yet on MDIS (as of 2026-07-22)
- Press aggregates available 2025-07-28
- MDIS microdata upload ~2026-10
- **Implication**: 2024 KTUS 개인 단위 분석은 2026-10 이후 가능

---

## 5. Governance / Legal Limitations

### 5.1 Synthetic data is PIPA-scope by default
- PIPC "합성데이터 생성·활용 안내서" Dec 2024: synthetic = personal info **by default**
- Exits only via 5-phase safety process + 심의위원회 평가 → 익명정보 status
- **Implication**: 합성 모집단 공개 전 PIPC 심의위원회 제출 필요할 수 있음 (voluntary guideline but only PIPC-issued benchmark)

### 5.2 Re-identification risk underestimation
- Rocher 2019 *Nature Comm*: 99.98% of Americans re-identified with 15 demographic attributes
- Sweeney: 87% from ZIP + gender + DOB alone (Korea RRN sharper)
- Cohen 2022 USENIX: k-anonymity broken by downcoding attacks
- **Implication**: published synthetic output MUST compute population uniqueness + DCR + NNDR + membership-inference success rate

### 5.3 PIPC deliberation committee operational procedure not yet published
- 5-phase procedure described in Dec 2024 guideline
- 정확한 submission requirements, timeline, rejection criteria 미공개
- **Workaround**: contact PIPC directly 또는 결합전문기관 경유

### 5.4 Cross-controller data combination goes through 전문기관
- PIPA Art 28-3 mandatory
- MDIS + KISDI + KCA + NIA 단순 결합은 개인 연구자가 할 수 있으나, 사설 데이터(예: 자사 CRM)와의 결합은 전문기관 경유 필요
- **Implication**: project가 자사 데이터와 결합하려면 전문기관 onboarding 필요

---

## 6. Methodological Limitations

### 6.1 Validation framework — no single canonical paper
- Every 2024 review (Vallevik, Bischoff, van Breugel-Schaar) concludes no consensus
- Statistical fidelity alone insufficient
- **Implication**: 정확한 metric set은 application-dependent; menu-based 접근 (Stiennon + Snoke + Kish triangulation)

### 6.2 No benchmark honors survey weights
- Entire synthetic-tabular-data field treats rows as i.i.d.
- CTGAN vs synthpop vs raking on weighted Korean data는 novel contribution (opportunity)
- **Implication**: project의 benchmark가 field에 기여 가능

### 6.3 Korean-specific synthetic population methodology absent
- Only KAIST Copula CBJF (Jeong 2016 PLOS ONE) — no code released
- **Implication**: project's implementation itself is a contribution

### 6.4 Unresolved citations in project draft
- "Chen 2024" / "Wenlocks 2024" couldn't be resolved to canonical references
- May be arxiv preprints, workshop papers, or misspelled
- **Implication**: threshold choices may cite these as authority; verify before relying

---

## 7. What This Project CANNOT Do (현재 상태)

명시적으로 못한다:

1. **CBC WTP를 "한국 소비자의 실제 WTP"로 표현** — CBC WTP는 합성소비자 시뮬레이션 기반. 실제 설문 응답(n≥300) 수집 전까지 EXPLORATORY_ONLY. 단, 채택률 예측(OTT MAE 1.4pp)은 VALIDATED.
2. **정확한 가격탄력성 확정** — stated-preference 기반; ±10-30% 가상 편향. 단, 가격 최적화(directional)는 가능.
3. **VALIDATED_DECISION 선언 (CBC/WTP)** — 채택률은 VALIDATED 가능하나, choice/WTP는 real CBC 데이터 없이 EXPLORATORY_ONLY.
4. **65+, widowed, 장애인 등 underrepresented 세그먼트 정밀 예측** — LLM 페르소나 bias
5. **10대 핀테크/뱅킹/SNS 예측** — KISDI 10대 패널 18명 (0.2%), 채택률 0% (민법 제5조 구조적 제약). OTT 10대는 정상 (MAE 0.7pp).
6. **복수 LLM provider 결과 동일성 보장** — Bisbee 2024: 모델 버전 drift 시 다른 결과
7. **합성 모집단 공개 시 PIPA 자동 면제** — 심의위원회 평가 필요
8. **한국인 이외 모집단 (외국인, 사업자)** — 별도 모집단 모델 필요
9. **정치·의료 등 고위험 의견 예측** — Non-Scope (프로젝트 범위 명시적 제외)

---

## 8. What This Project CAN Do (현재 상태)

1. **채택률 예측 (VALIDATED)** — OTT MAE 1.4pp, 이커머스 MAE 2.2pp (KISDI 8,682명 실제 검증)
2. **모집단 통계적 재현** — marginal + joint distribution 검증 (S_pMSE=1.0000)
3. **CBC 설계 + 시뮬레이션 + 분석** — 5개 카테고리 YAML, D-efficient 설계 → WTP 추정
4. **시장 점유율 예측** — MNL share-of-preference (EXPLORATORY)
5. **가격 최적화** — 수익 최대화 가격 sweep (EXPLORATORY)
6. **세그먼트별 반응 차이 탐색** — directional findings
7. **새 카테고리 즉시 추가** — YAML 1개 파일 → 전체 파이프라인
8. **재현 가능한 연구 워크플로우** — 동일 seed에서 동일 결과

---

## 9. Future Research (EXPAND leads from Phase 1)

High-priority unresolved leads (from `.omo/ulw-research/20260722-104725/expansion-log.md`):

| LEAD | Why it matters | Action |
|---|---|---|
| L-A2-1 KISDI variable names from STAT Reports | Direct implementation need | Fetch masterId=4333447 papers |
| L-A8-1 TabularARGN vs synthpop on Korean data | Architecture decision | Benchmark locally after data ingest |
| L-A11-4 Pydantic AI vs DSPy benchmark | Framework decision | 100-trial schema-conformance test |
| L-A7-1 Resolve Chen 2024 / Wenlocks 2024 | Citation authority | arxiv stat.ML/AP 2024 search |
| L-A9-2 logitr WTP-space estimation | CI quality improvement | johnhelveston/logitr GitHub |

Medium-priority (defer until implementation surfaces):
- L-A6-1 synthop utility.synds CART integration
- L-A9-3 Chou-Kumar 2024 usage-variation WTP identification
- L-A1-2 정부24 민원 RAS/SDC 30일 SLA
- L-A10-2 PIPC 심의위원회 operational procedure

---

## Cross-reference

- `docs/PRD.md` — project scope, non-goals, success criteria
- `docs/METHODOLOGY.md` — how the system works
- `docs/VALIDATION_PROTOCOL.md` — how outputs are validated
- `.omo/ulw-research/20260722-104725/SYNTHESIS.md` — full research synthesis including "Gaps" section
- `.omo/ulw-research/20260722-104725/wave-1-deep-A5-llm-limits.md` — LLM failure mode literature
- `.omo/ulw-research/20260722-104725/wave-1-deep-A10-pipa.md` — PIPA / governance
