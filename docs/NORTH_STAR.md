# NORTH STAR — uzys-verifiable-synth-consumer

> **매 세션 시작 시 이 문서를 먼저 읽으세요.** 방향성, 현재 위치, 그리고 "지금 하면 안 되는 것"이 여기에 있습니다.
>
> PRD.md는 Phase 1 연구 시점의 원본 비전 보존용. 실제 의사결정은 이 문서 기준.

---

## 북극성 (변하지 않는 것)

**한국 소비자 microdata에 접근할 수 없는 실무자를 위해, 통계 엔진이 모든 숫자를 소유하고 LLM은 정성적 설명만 제공하는, 검증 가능한 합성 소비자 프레임워크.**

세 가지 불변 원칙:

1. **LLM은 절대 숫자를 만들지 않는다** — 5-layer defense가 이것을 강제한다. 15/18편의 LLM-persona 논문이 LLM-only synthetic respondents의 실패를 입증했다 (Bisbee 2024, Santurkar 2023, Wang 2025).
2. **합성 데이터는 holdout으로 검증된다** — "만들었다"가 아니라 "실제 데이터와 통계적으로 구별 불가능함을 증명했다"여야 한다. S_pMSE ≤ 1.5, TVD ≤ 0.02, 4-set split, stability battery.
3. **검증되지 않은 수치는 근거로 쓰지 않는다** — `EXPLORATORY_ONLY` 결과를 매출/투자/의사결정 근거로 표현하는 것은 프로젝트 존재 이유에 정면으로 위배된다.

---

## 현재 위치 (2026-07-28 기준)

### 구축된 것: 파이프라인 뼈대 (8/8 모듈) + KISDI calibration + CBC 엔진

| 단계 | CLI | 상태 | 비고 |
|---|---|---|---|
| 데이터 카탈로그 | `uzys research-sources` | ✅ | 4개 한국 공식 소스 registry |
| 데이터 수집 + 검증 | `uzys download-data` | ✅ | NIA 2025 + **KISDI 2024** (5 files, 8,682 panelists) |
| 변수 harmonization | `uzys validate-raw-data` | ✅ | 17개 canonical 변수 (8 인구통계 + 9 행동) |
| 합성 모집단 | `uzys build-population` | ✅ | synthpop::syn() R bridge, S_pMSE=1.0000 |
| 통계 검증 | `uzys validate-population` | ✅ (5/10 step) | Steps 0,4,5,6,7 구현; Steps 2,3,8,9 R-의존 stub |
| 선택 모델 | `uzys evaluate-service` | ✅ **KISDI calibrated** | binary logit + WTP. **KISDI 8,682명 실제 계수** (age, income, gender) |
| 북극성 검증 | `uzys verify-adoption` | ✅ **PASS** | NIA 합성 vs KISDI 실제: OTT MAE=1.4pp, 이커머스 MAE=2.2pp |
| 다중 도메인 calibration | `uzys calibrate` | ✅ | 6개 분야 동시 calibration (OTT/이커머스/핀테크/SNS/뱅킹) |
| CBC 설계 + 시뮬레이션 | `uzys export-survey` / `simulate-responses` / `analyze-responses` | ✅ | 6속성 D-efficient OTT CBC + heterogeneous simulator |
| CBC 분석 | `uzys market-simulation` / `optimize-price` | ✅ | 점유율 예측 + 수익 최대화 가격 |
| 범용 CBC 엔진 | `uzys generic-survey` / `generic-analyze` / `generic-market` / `generic-optimize` | ✅ | YAML 기반 다중 카테고리 (설계→WTP→점유율→가격 최적화) |
| Mixed Logit (MXL) | `uzys mxl-estimate` | ✅ **EXPLORATORY** | biogeme 3.3.3 panel MXL, IIA 완화, random coefficients. 합성소비자 시뮬레이션 기반 (real CBC 아님) |
| 정성 평가 | `uzys robustness-test` | ✅ (stub) | 5-layer defense. stub 모드만 (API key 없음) |
| 보고서 | `uzys generate-report` | ✅ | standalone HTML, EXPLORATORY 경고 포함 |

**검증 게이트**: 500 tests (413 fast + 87 slow/integration), 57 source files, 21 CLI commands, 10 YAML categories, mypy strict, ruff — all green.

### 구축된 것: KISDI 실제 데이터 기반 calibration (북극성 달성)

| 항목 | 결과 |
|---|---|
| **KISDI 2024 미디어패널** | 5개 파일 (8,682명), OTT/SNS/이커머스/핀테크/기기/통신비 |
| **채택 모델 calibration** | 6개 도메인 logistic regression (R²=0.29-0.37) |
| **북극성 검증** | NIA 7,000명 합성소비자 vs KISDI 8,682명 실제: OTT MAE=1.4pp (기준 3.0pp) → **PASS** |
| **CBC interaction calibration** | Poisson 회귀, 23개 interaction terms (7,190명) |
| **나이 효과** | 모든 인터넷 서비스에서 핵심 드라이버 (inverted-U pattern) |

### 구축되지 않은 것: 실제 서베이 능력 (솔직한 선언)

| 필요 | 현재 상태 | 없으면 |
|---|---|---|
| **CBC 실제 응답 데이터** | 시뮬레이터 기반 응답 (KISDI calibrated demographic effects) | CBC WTP는 합성소비자의 시뮬레이션에서 도출 — 실제 설문 응답이 아님 |
| **실제 LLM 연동** | stub 모드 (고정 텍스트) | 정성 응답이 실제 소비자 감성을 반영하지 않음 |
| **MDIS 소비생활조사** | 미확보 | 가계 지출 항목별 비율 데이터 부재 |
| **MXL (다중 대안)** | binary logit + conditional logit만 | 경쟁 서비스 간 선택 시뮬레이션 불가 (IIA 가정 위반) |
| **10대 검증** | OTT PASS (0.7pp). 핀테크/SNS 10대 **구조적 한계**: KISDI 10대(n=18) 핀테크/뱅킹/SNS 채택률=0% (민법 제5조 미성년자 금융서비스 제약). 모델 문제가 아닌 데이터/법률 제약 |

---

## Phase 분류 (재정의)

### Phase 1 (완료) — 연구
12개 deep-research axis. `.omo/ulw-research/`에 보존.

### Phase 2 (완료) — 프레임워크 구축
구: Phase C + Phase D. 8개 모듈, R bridge. **"뼈대는 완성"**.

### Phase 3 (완료) — 데이터 확보 + 검증 강화
뼈대에 **살**을 붙이는 단계:

- [x] **P0: 다면 페르소나 리뷰 발견사항 수정** (F1-F6: 한국어 regex, bivariate TVD, tolerance, defense raise)
- [x] **NIA 행동 변수 harmonization 확장** — 9개 behavioral canonical 변수 추가 (17개 총계), choice model에 covariate로 연동
- [x] **KISDI 미디어패널 데이터 확보** — 5개 파일 (8,682명), OTT/SNS/이커머스/핀테크/기기/통신비
- [x] **CBC Conjoint 설문 설계** — 6속성 D-efficient design + 범용 YAML 기반 엔진 (이커머스/핀테크)
- [x] **KISDI calibration + 북극성 검증** — 6개 도메인 logistic regression, OTT MAE=1.4pp **PASS**
- [x] **다중 도메인 CBC 엔진** — 범용 CBC (YAML 카테고리), 6개 분야 calibration CLI
- [ ] **실제 LLM 연동** — API key 설정, live mode 구현, defense 실증 테스트
- [ ] **MDIS 소비생활조사 데이터 확보** — 가계 지출 항목별 비율
### Phase 4 (현재) — 실제 서베이 + MXL

real choice data로 MXL fit → 실제 WTP 산출 → `VALIDATED_DECISION` 승급 가능.

**진입 조건 충족**: KISDI RP 데이터 확보 (8,682명) + 행동 변수 harmonization 완료 + 북극성 검증 PASS (MAE 1.4pp).

**MXL 엔진 구축 완료**: biogeme 3.3.3 기반 panel MXL (`uzys mxl-estimate`). IIA 가정 완화, random coefficients 지원. 합성소비자 시뮬레이션으로 검증 (파라미터 회복 확인). 단, real CBC 응답 데이터 없으므로 결과는 `EXPLORATORY_ONLY`.

**남은 조건**: CBC 실제 응답 데이터 수집 (n≥300 per Orme 2010). 현재는 합성소비자 시뮬레이션 기반.

### Phase 5 (비전) — 다중 카테고리 + 자동화
OTT를 넘어 SVOD/AVOD/TVOD/productivity/commerce 등 다중 카테고리. 자동 보고서 생성. **범용 CBC 엔진 구축으로 기반 마련** — YAML 1개 파일로 새 카테고리 추가 가능.

---

## 지금 하면 안 되는 것

1. **CBC WTP를 "한국 소비자의 실제 WTP"로 표현** — 채택률(adopt)은 KISDI 실제 데이터로 검증되었으나(MAE 1.4pp), CBC WTP는 합성소비자 시뮬레이션에서 도출된 것. `EXPLORATORY_ONLY` 경고 유지.
2. **"합성 소비자로 서베이를 대체할 수 있다"고 선언** — CBC 실제 응답 데이터(n≥300) 미수집. 채택률 예측은 검증되었으나 선택/WTP 예측은 미검증.
3. **`VALIDATED_DECISION` 태그 부여** — adoption prediction은 `VALIDATED` 가능하나, choice/WTP는 real CBC 데이터 없이 `EXPLORATORY_ONLY`.
4. **5-layer defense가 "완벽하다"고 가정** — 한국어 숫자어(오십프로, 백퍼센트, 삼분의일) 우회는 수정됨. 단, 새로운 우회 패턴 발견 시 지속 보완 필요.

### 구조적 한계 (데이터/법률, 모델 문제 아님)

- **KISDI 10대 패널 = 18명** (전체 8,693명 중 0.2%) — 통계적 신뢰구간 ±14.5pp
- **핀테크/뱅킹/SNS 10대 채택률 = 0%** — 민법 제5조 (미성년자 금융서비스 부모 동의 필수), 설문 대상 제외 가능
- **OTT 10대는 정상** (88.9%, 법적 제약 없음, MAE 0.7pp)

---

## 의사결정 프레임워크

새로운 작업을 시작하기 전에 이 질문을 던지세요:

| 질문 | 답이 "아니오"이면 |
|---|---|
| 이 작업이 Phase 3 체크리스트 항목인가? | 우선순위 재검토 |
| 이 작업이 "뼈대 강화"인가, "살 붙이기"인가? | 뼈대가 이미 463 tests green이면 살 우선 |
| 이 작업의 결과물이 `EXPLORATORY_ONLY`를 벗어나는가? | real data 없이는 불가 — 선언하지 마라 |
| 이 작업이 LLM에게 숫자를 만들게 하는가? | 절대 안 됨 — 5-layer defense 위반 |

---

## 핵심 참조

- `docs/METHODOLOGY.md` — 통계 엔진 + LLM 분리 원칙 (변경 불가)
- `docs/VALIDATION_PROTOCOL.md` — 10-step 검증 recipe
- `docs/LIMITATIONS.md` — 8개 EXPLORATORY_ONLY 기준
- `.omo/ulw-research/20260722-104725/SYNTHESIS.md` — Phase 1 연구 종합
- `config/validation_thresholds.yaml` — 기계 판독 가능한 threshold
- `MEMORY.md` — durable facts (기술 스택, 패턴, 의존성)
- `.handoff/CURRENT.md` — transient resume anchor (세션마다 갱신)

---

*이 문서는 실제 구현 경험을 기반으로 작성됨. PRD.md의 원본 비전과 함께 읽되, 의사결정은 이 문서 기준.*
