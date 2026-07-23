# PRD — Korean Synthetic Consumer Lab

> **참조**: 이 문서는 Phase 1 연구 시점의 원본 비전입니다. 실제 방향성과 의사결정은 `docs/NORTH_STAR.md`를 기준으로 합니다.

**Project**: `uzys-verifiable-synth-consumer`
**License**: GPL-2.0-only
**Status**: Pre-Alpha (Phase 2 프레임워크 완성, Phase 3 데이터 확보 단계)
**Last updated**: 2026-07-23

---

## 1. Project Identity

대한민국 인터넷 서비스 이용자를 통계적으로 재현하고, 특정 인터넷 서비스의 콘셉트·기능·가격·가입 절차·신뢰성·개인정보 처리·대체 서비스 대비 가치 등을 **검증 가능한 방식으로** 평가할 수 있는 합성 소비자 에이전트 시스템. GPLv2.

**For whom**: 소비자 리서치 팀, 서비스 기획자, 가격 결정자, 정책 연구자.
**Why it exists**: LLM-only synthetic respondents는 분산 붕괴·SDR·위치편향·재현실패(Bisbee 2024, Santurkar 2023, Park 2023)로 신뢰할 수 없다. 통계 엔진과 LLM을 분리하고, holdout 검증으로 calibration 착각을 방지해야 한다.

## 2. Stack & Commands

- **Language**: Python 3.11+ (with R bridge via rpy2 for synthpop/simPop)
- **Package manager**: uv (lockfile `uv.lock`)
- **Build**: hatchling
- **Dependencies**: see `pyproject.toml`
- **Install**: `uv sync`
- **Test**: `uv run poe test` (or `uv run pytest`)
- **Lint**: `uv run poe lint`
- **Type check**: `uv run poe typecheck`
- **CLI**: `uzys <command>` (after `uv sync`)

### CLI commands (per project PRD Section 9)

| Command | Description |
|---|---|
| `uzys research-sources` | Survey MDIS/KISDI/KCA/NIA catalog, refresh metadata |
| `uzys download-data` | Download raw microdata to data/raw/ (gitignored) |
| `uzys validate-raw-data` | Checksum + schema validation |
| `uzys build-population` | Synthetic population via synthpop/simPop weighted synthesis |
| `uzys validate-population` | 10-step validation suite (TVD, KS, pMSE, n_eff, stability) |
| `uzys evaluate-service -b <brief.yaml>` | Choice model + qualitative LLM evaluation |
| `uzys robustness-test` | 5-seed × 2-model × 3-prompt stability battery |
| `uzys generate-report` | HTML/PDF report generation |

## 3. Architecture & Layout

```
/
├── AGENTS.md                # this project's agent guide
├── pyproject.toml           # deps pinned, uv-managed
├── inputs/
│   └── service_brief.example.yaml
├── config/
│   ├── data_sources.yaml    # MDIS/KISDI/KCA/NIA registry
│   ├── population_targets.yaml
│   └── validation_thresholds.yaml
├── data/                    # GITIGNORED (raw + derived microdata)
│   ├── raw/{source}/{year}/
│   ├── interim/
│   └── processed/
├── docs/
│   ├── PRD.md               # this file
│   ├── DATA_CATALOG.md      # dataset registry with license/redistribution
│   ├── METHODOLOGY.md       # statistical engine + LLM separation
│   ├── VALIDATION_PROTOCOL.md  # 10-step validation recipe
│   ├── LIMITATIONS.md       # EXPLORATORY_ONLY + known gaps
│   ├── MODEL_CARD.md        # (future)
│   └── RESEARCH_LOG.md      # (future)
├── src/uzys_synth_consumer/
│   ├── research/            # data source research
│   ├── ingestion/           # download + checksum verify
│   ├── harmonization/       # variable harmonization across surveys
│   ├── population/          # synthetic population generation
│   ├── decision/            # choice models (biogeme MXL)
│   ├── llm/                 # qualitative layer (Pydantic AI, Pattern 1)
│   ├── evaluation/          # validation suite
│   └── reporting/           # report generation
├── tests/
│   ├── unit/
│   ├── integration/
│   └── statistical/
├── reports/                 # GITIGNORED (HTML, PDF, CSV)
│   ├── population_validation/
│   └── service_evaluation/
└── scripts/
    ├── ingestion/           # download scripts (committed)
    └── checksum/            # SHA-256 checksums (committed)
```

## 4. Data Flow

```
[Korean Official Sources] → ingestion → raw microdata (gitignored)
                                              ↓
[config/data_sources.yaml] → harmonization → harmonized Parquet
                                              ↓
[config/population_targets.yaml] → population synth (synthpop/simPop, weighted)
                                              ↓
synthetic_population.parquet → validation suite (10-step) → reports/population_validation/
                                              ↓
[inputs/service_brief.yaml] → decision layer (biogeme MXL) → adoption probs
                                              ↓
choice + agent_record → qualitative LLM (Pydantic AI, Pattern 1) → 5-field JSON
                                              ↓
report → reports/service_evaluation/{service_name}_{timestamp}.html
```

## 5. Core Architectural Principle

**LLM never produces numerics.** The statistical engine owns population generation, weights, choice probabilities, weighted aggregation, and confidence intervals. The LLM owns qualitative explanation (rationales, themes, free-text) only.

| Layer | What it produces | What it MUST NOT produce |
|---|---|---|
| **Statistical engine** (synthpop + simPop + biogeme) | Synthetic population, weights, P(signup), P(paid), WTP, CI, n_eff | — |
| **LLM** (Pydantic AI, Pattern 1) | 5-field qualitative JSON: comprehension, problem_relevance, perceived_value, trial_intent (enum), qualitative_reason | Numbers, prices, probabilities, percentages, counts |

5-layer numeric-leak defense enforces this: regex validator + Pydantic schema + constitutional critic + CoVe self-verification + population-distribution audit.

## 6. Success Criteria (1차 MVP)

다음을 모두 충족하면 1차 MVP 완료:

- [ ] 공식 출처 기반 `DATA_CATALOG.md` 작성 (A1-A4) ✅ Phase 1
- [ ] anchor dataset 선정 근거 (KISDI 한국미디어패널 + NIA 디지털정보격차) ✅ Phase 1
- [ ] 재현 가능한 데이터 처리 파이프라인 (Phase C 구현)
- [ ] 합성 모집단 생성 코드 (synthpop + simPop)
- [ ] 모집단 calibration 및 holdout 검증 (10-step recipe)
- [ ] 통계적 baseline(survey-weighted resampling) 구현
- [ ] 구조화된 합성 소비자 스키마 (Pydantic)
- [ ] LLM 정성응답과 통계 선택모델 분리 (Pattern 1)
- [ ] 서비스 평가 입력 템플릿 (`inputs/service_brief.example.yaml`) ✅
- [ ] 예제 서비스 평가 실행
- [ ] 전체 및 세그먼트별 결과 보고서
- [ ] 불확실성과 검증 상태 표시 (`EXPLORATORY_ONLY` 등)
- [ ] 단위·통합·통계 검증 테스트
- [ ] 실행 방법이 포함된 README
- [ ] `DATA_CATALOG`, `METHODOLOGY`, `VALIDATION_PROTOCOL`, `LIMITATIONS` 작성 ✅ Phase C
- [ ] 동일 seed에서 재현 가능 (Phase C)
- [ ] 다른 seed에서 결론 안정성 확인 (Phase C)
- [ ] 자체 독립 리뷰 완료

## 7. Non-Scope (1차 MVP 제외)

- 합성 소비자를 실제 인간 조사 전체의 대체물로 선언
- 실제 근거가 없는 매출·시장점유율 예측
- 서비스별 실제 조사 없이 정밀 가격탄력성 확정
- 개인 식별이 가능한 데이터 수집·복원
- 이용약관을 위반하는 크롤링
- CAPTCHA, 인증, 접근통제 우회
- 유료 데이터 구매
- 사용자 승인 없는 외부 설문 발송
- 실서비스 자동 배포
- 대규모 프론트엔드 개발
- 정치·의료 등 고위험 의견 예측으로 범위 확대
- 인종·성별·연령 등 보호속성에 대한 고정관념 생성

## 8. Boundaries — Always / Ask First / Never

### Always
- `uzys validate-raw-data` 실행 전 raw 데이터 사용 금지
- synthetic population 출력마다 `RISK_ASSESSMENT.md` 작성
- 모든 inferential claim에 n_eff 보고 (Kish deff)
- `EXPLORATORY_ONLY` 결과를 매출/투자 근거로 표현 금지
- 모든 파일에 evidence-level tag (OBSERVED / CALIBRATED / IMPUTED / SIMULATED / LLM_INFERRED / UNKNOWN)

### Ask First
- 새로운 외부 데이터 소스 도입
- LLM provider 변경 (재현성 영향)
- 합성 모집단 공개 게시
- PIPC 심의위원회 제출

### Never
- `data/raw/` 를 git에 commit (통계법 Art 39 위반)
- 주민등록번호 어떤 형태로도 저장
- LLM이 숫자 생성하도록 허용
- VALIDATED_DECISION을 실제 선택 데이터 없이 선언
- `as any` / `@ts-ignore` / type suppression
- 빈 catch block

## 9. Verification Gate

```bash
uv sync
uv run poe lint
uv run poe typecheck
uv run poe test
```

All four must pass before commit. `poe test` runs:
- unit tests (fast)
- statistical tests (TVD, KS, pMSE, design effect)
- integration tests (require `uzys download-data` first)

For CI: add `uv run poe test --marker statistical` for fast statistical-only gate.

## 10. Reference Materials

- **Research synthesis**: `.omo/ulw-research/20260722-104725/SYNTHESIS.md`
- **Per-axis digests**: `.omo/ulw-research/20260722-104725/wave-1-deep-A*.md` (12 files)
- **Original meta-prompt**: AGENTS.md history
- **Statutory**: 통계법, PIPA, PIPC Dec 2024 guidelines
