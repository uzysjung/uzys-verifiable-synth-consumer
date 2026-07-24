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

## 현재 위치 (2026-07-24 기준)

### 구축된 것: 파이프라인 뼈대 (8/8 모듈)

| 단계 | CLI | 상태 | 비고 |
|---|---|---|---|
| 데이터 카탈로그 | `uzys research-sources` | ✅ | 4개 한국 공식 소스 registry |
| 데이터 수집 + 검증 | `uzys download-data` | ✅ | NIA 2025 (7 strata, 15.9 MB, SHA-256 verified) |
| 변수 harmonization | `uzys validate-raw-data` | ✅ | 8개 canonical 변수, NIA codebook 매핑 |
| 합성 모집단 | `uzys build-population` | ✅ | synthpop::syn() R bridge, S_pMSE=1.0000 |
| 통계 검증 | `uzys validate-population` | ✅ (5/10 step) | Steps 0,4,5,6,7 구현; Steps 2,3,8,9 R-의존 stub |
| 선택 모델 | `uzys evaluate-service` | ✅ (시뮬레이터) | binary logit + WTP. **임의 파라미터** — 실제 WTP 아님 |
| 정성 평가 | `uzys robustness-test` | ✅ (stub) | 5-layer defense. stub 모드만 (API key 없음) |
| 보고서 | `uzys generate-report` | ✅ | standalone HTML, EXPLORATORY 경고 포함 |

**검증 게이트**: 303 tests, 48 source files, mypy strict, ruff — all green.

### 구축되지 않은 것: 실제 서베이 능력 (솔직한 선언)

| 필요 | 현재 상태 | 없으면 |
|---|---|---|
| **Real stated-preference 데이터** | 시뮬레이터의 임의 파라미터 (β_feature=0.18, β_price=-0.30) | WTP 6,240원은 **순환 논리** — 시뮬레이터가 만든 값을 estimator가 회복한 것뿐 |
| **행동 변수 (behavioral)** | 17개 canonical 변수 (8 인구통계 + 9 행동), choice model covariate로 연동 | 합성 소비자에게 디지털 행태 프로파일이 부여됨 — OTT 채택 예측에 행동 신호 포함 |
| **실제 LLM 연동** | stub 모드 (고정 텍스트) | 정성 응답이 실제 소비자 감성을 반영하지 않음 |
| **다중 데이터 소스** | NIA만 확보 (MDIS/KISDI/KCA 미확보) | 미디어 소비 행태, 가계 지출, 소비자 태도 데이터 부재 |
| **MXL (다중 대안)** | binary logit만 | 경쟁 서비스 간 선택 시뮬레이션 불가 (IIA 가정 위반) |

---

## Phase 분류 (재정의)

### Phase 1 (완료) — 연구
12개 deep-research axis. `.omo/ulw-research/`에 보존.

### Phase 2 (완료) — 프레임워크 구축
구: Phase C + Phase D. 8개 모듈, 251 tests, R bridge. **"뼈대는 완성"**.

### Phase 3 (현재) — 데이터 확보 + 검증 강화
뼈대에 **살**을 붙이는 단계. 다음 중 하나 이상 완료해야 Phase 4 진입:

- [x] **P0: 다면 페르소나 리뷰 발견사항 수정** (F1-F6: 한국어 regex, bivariate TVD, tolerance, defense raise)
- [x] **NIA 행동 변수 harmonization 확장** — 9개 behavioral canonical 변수 추가 (17개 총계), choice model에 covariate로 연동
- [ ] **KISDI 미디어패널 데이터 확보** — OTT 구독 현황, 시청 시간, 미디어 기기 보유
- [x] **CBC Conjoint 설문 설계** — 6속성 D-efficient design (10 tasks, D-eff=1.3552), ConceptCard 3-depth 정성 렌더링
- [ ] **실제 LLM 연동** — API key 설정, live mode 구현, defense 실증 테스트
- [ ] **MDIS 소비생활조사 데이터 확보** — 가계 지출 항목별 비율

### Phase 4 (목표) — 첫 번째 실제 서베이
real choice data로 MXL fit → 실제 WTP 산출 → `VALIDATED_DECISION` 승급 가능.

**진입 조건**: 최소 1개 카테고리에서 real RP/SP 데이터 확보 + 행동 변수 harmonization 완료.

### Phase 5 (비전) — 다중 카테고리 + 자동화
OTT를 넘어 SVOD/AVOD/TVOD/productivity/commerce 등 다중 카테고리. 자동 보고서 생성.

---

## 지금 하면 안 되는 것

1. **WTP 6,240원을 "한국 소비자의 OTT WTP"로 표현** — 시뮬레이터의 임의 파라미터를 회복한 것뿐. `EXPLORATORY_ONLY` 경고를 무시하고 매출/투자 근거로 사용 금지.
2. **"합성 소비자로 서베이를 대체할 수 있다"고 선언** — 행동 변수가 없는 인구통계만의 합성 인구는 서베이 대체물이 아니다.
3. **`VALIDATED_DECISION` 태그 부여** — real RP 데이터가 없으므로 불가. 모든 출력은 `EXPLORATORY_ONLY`.
4. **5-layer defense가 "완벽하다"고 가정** — 페르소나 리뷰에서 한국어 숫자어(오만원, 백명) 우회가 발견됨. 수정 전까지 defense는 불완전.

---

## 의사결정 프레임워크

새로운 작업을 시작하기 전에 이 질문을 던지세요:

| 질문 | 답이 "아니오"이면 |
|---|---|
| 이 작업이 Phase 3 체크리스트 항목인가? | 우선순위 재검토 |
| 이 작업이 "뼈대 강화"인가, "살 붙이기"인가? | 뼈대가 이미 251 tests green이면 살 우선 |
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
