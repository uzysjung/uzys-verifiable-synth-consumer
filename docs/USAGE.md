# uzys — 합성소비자 시장 조사 도구

> 설문 없이, 합성 한국 소비자 8,682명으로 서비스 시장 반응을 예측합니다.

---

## 이 도구로 무엇을 할 수 있나요?

"내가 만들 서비스에 대해 소비자가 얼마를 낼 의향이 있는지, 어떤 기능을 원하는지, 경쟁사 대비 점유율은 어떨지" — 실제 설문 없이 합성소비자로 예측합니다.

| # | 알 수 있는 것 | 필요한 입력 | 얻는 결과 | 근거 신뢰도 |
|---|---|---|---|---|
| 1 | **기능별 지불의향액 (WTP)** | 카테고리 YAML 1개 | "4K 화질 = +3,180원 가치" 같은 WTP 표 | EXPLORATORY |
| 2 | **가장 중요한 기능 순위** | 같음 | 속성 중요도 (%) | EXPLORATORY |
| 3 | **시장 점유율 예측** | + 경쟁 서비스 JSON | "Premium 67% vs Free 33%" | EXPLORATORY |
| 4 | **수익 최대 가격** | + 신규 서비스 JSON | "월 17,900원이 수익 최대" | EXPLORATORY |
| 5 | **소비자 정성 반응** | 서비스 brief YAML | LLM 정성 분석 (숫자 유출 5층 방어) | EXPLORATORY |
| 6 | **이질적 선호도 (MXL)** | + 응답 CSV | 개인별 선호 분산 (random coefficients) | EXPLORATORY |
| 7 | **채택률 예측** | KISDI 데이터 | 합성 vs 실제 MAE 1.4pp | **VALIDATED** |

> **EXPLORATORY** = 합성소비자 시뮬레이션 기반. 실제 설문(n≥300) 전까지 참고용.
> **VALIDATED** = KISDI 8,682명 실제 데이터로 검증 완료.

---

## 빠른 시작 (3분)

### Step 0: 설치

```sh
git clone <this-repo>
cd uzys-verifiable-synth-consumer
uv sync --all-extras
```

### Step 1: 카테고리 선택

10개 중 하나를 고르거나 직접 만듭니다:

| 카테고리 | YAML 파일 | 주요 속성 |
|---|---|---|
| 비디오/OTT | `config/cbc_categories/video.yaml` | 구독료, 화질, 동시시청, 콘텐츠, 광고 |
| 이커머스 | `config/cbc_categories/ecommerce.yaml` | 배송비, 배송속도, 상품구성, 멤버십, 반품 |
| 모바일 통신 | `config/cbc_categories/mobile.yaml` | 요금, 데이터, 속도, 가족할인, 로밍 |
| 간편결제 | `config/cbc_categories/fintech.yaml` | 수수료, 이체한도, 보안, 보상, 은행연동 |
| SNS | `config/cbc_categories/sns.yaml` | 요금, 광고, 프라이버시, 피드제어, 메시징 |
| 인터넷뱅킹 | `config/cbc_categories/banking.yaml` | 수수료, 이체한도, 보안, 보상, 은행연동 |
| 음악 스트리밍 | `config/cbc_categories/music.yaml` | 요금, 음질, 라이브러리, 오프라인, 추천 |
| 게임 | `config/cbc_categories/gaming.yaml` | 구독료, 라이브러리, 해상도, 멀티플레이어, 플랫폼 |
| 모빌리티 | `config/cbc_categories/mobility.yaml` | 기본요금, 대기시간, 차량등급, 안전, 멤버십 |
| 헬스/피트니스 | `config/cbc_categories/health.yaml` | 요금, 콘텐츠, 코칭, 기기연동, 커뮤니티 |

### Step 2: 3개 명령 실행

```sh
# ① 설문 설계 생성 (10개 선택 과제)
uv run uzys generic-survey config/cbc_categories/video.yaml \
  --output-dir /tmp/demo --tasks 10 --seed 42

# ② 합성소비자 200명 응답 시뮬레이션
uv run uzys generic-simulate config/cbc_categories/video.yaml \
  /tmp/demo/video_design.json \
  --output /tmp/demo/responses.csv --respondents 200

# ③ WTP + 속성 중요도 분석
uv run uzys generic-analyze config/cbc_categories/video.yaml \
  /tmp/demo/video_design.json /tmp/demo/responses.csv
```

### Step 3: 결과 확인

```
Conditional Logit Results (category=video, n=2000)

  Willingness-to-Pay (vs monthly_fee_krw)
  simultaneous_streams_four  +3,180 KRW
  content_library_comprehensive +2,506 KRW
  max_resolution_4k          +2,031 KRW
```

이것으로 "소비자가 4K 화질에 월 2,031원까지 더 낼 의향이 있다"는 것을 알 수 있습니다.

---

## 더 알아보기: 시장 점유율 + 최적 가격

### 시장 점유율 예측

경쟁 서비스를 JSON으로 정의하면 점유율을 예측합니다:

```sh
cat > /tmp/demo/products.json << 'EOF'
[
  {"name": "내 서비스", "monthly_fee_krw": 17000, "max_resolution": "4k",
   "simultaneous_streams": "four", "content_library": "comprehensive",
   "ad_model": "ad_free"},
  {"name": "경쟁사A", "monthly_fee_krw": 12000, "max_resolution": "1080p",
   "simultaneous_streams": "two", "content_library": "korean_only",
   "ad_model": "ad_free"},
  {"name": "무료광고", "monthly_fee_krw": 0, "max_resolution": "1080p",
   "simultaneous_streams": "one", "content_library": "korean_only",
   "ad_model": "ad_supported"}
]
EOF

uv run uzys generic-market config/cbc_categories/video.yaml \
  /tmp/demo/video_design.json /tmp/demo/responses.csv /tmp/demo/products.json
```

결과: "내 서비스 58% vs 경쟁사A 27% vs 무료광고 15%"

### 수익 최대 가격 도출

내 서비스의 최적 가격을 찾습니다:

```sh
cat > /tmp/demo/focal.json << 'EOF'
{"name": "내 서비스", "monthly_fee_krw": 17000,
 "max_resolution": "4k", "simultaneous_streams": "four",
 "content_library": "comprehensive", "ad_model": "ad_free"}
EOF

uv run uzys generic-optimize config/cbc_categories/video.yaml \
  /tmp/demo/video_design.json /tmp/demo/responses.csv /tmp/demo/focal.json \
  --competitors /tmp/demo/products.json --market-size 500000
```

결과: "수익 최대 가격 = 월 17,900원, 예상 수익 = 49억/월"

---

## 더 깊이: Mixed Logit (MXL)

조건부 로짓(MNL)의 IIA 가정을 완화합니다. 개인마다 선호가 다르다는 것을 모델링:

```sh
uv run uzys mxl-estimate config/cbc_categories/video.yaml \
  /tmp/demo/video_design.json /tmp/demo/responses.csv \
  --random simultaneous_streams,content_library --draws 500
```

결과: 각 속성의 평균 계수(mu) + 개인 간 분산(sigma). sigma가 크면 "이 기능에 대해 소비자 의견이 갈린다"는 의미.

---

## 새 카테고리 직접 만들기

`config/cbc_categories/`에 YAML 파일을 하나 만들면 즉시 전체 파이프라인에서 사용 가능합니다:

```yaml
# config/cbc_categories/productivity.yaml
category: productivity
description: "생산성 / 협업 툴"

attributes:
  - name: monthly_fee_krw
    levels: [0, 9900, 19900]
    type: numeric
    is_price: true

  - name: storage_gb
    levels: [5, 100, 1000]
    type: numeric

  - name: collaboration
    levels: [solo, small_team, enterprise]
    type: categorical

  - name: ai_features
    levels: [none, basic, advanced]
    type: categorical
```

작성 후 바로 사용:

```sh
uv run uzys generic-survey   config/cbc_categories/productivity.yaml --output-dir /tmp/demo
uv run uzys generic-simulate config/cbc_categories/productivity.yaml /tmp/demo/productivity_design.json --output /tmp/demo/responses.csv
uv run uzys generic-analyze  config/cbc_categories/productivity.yaml /tmp/demo/productivity_design.json /tmp/demo/responses.csv
```

### YAML 규칙

- 속성 최소 2개 (가격 1개 + 범주/숫자 1개 이상)
- `is_price: true`인 속성이 정확히 1개 필요 (WTP/가격 최적화에 사용)
- categorical 첫 번째 수준 = 기준수준 (WTP는 기준 대비로 해석)
- categorical 수준 2-4개, numeric 수준 2-5개 권장

---

## 전체 명령 참조 (21개)

### 범용 CBC 파이프라인 (모든 카테고리, YAML 기반)

| 명령 | 용도 | 필수 입력 | 출력 |
|---|---|---|---|
| `generic-survey` | CBC 실험 설계 생성 | 카테고리 YAML | design.json + design.csv |
| `generic-simulate` | 합성소비자 응답 시뮬레이션 | design.json | responses.csv |
| `generic-analyze` | 조건부 로짓 + WTP 추정 | design.json + responses.csv | WTP 표 (stdout) |
| `generic-market` | 시장 점유율 예측 | + products.json | 점유율 % (stdout) |
| `generic-optimize` | 수익 최대 가격 도출 | + focal.json + competitors.json | 최적 가격 + 예상 수익 |

### Mixed Logit (Phase 4)

| 명령 | 용도 | 입력 | 출력 |
|---|---|---|---|
| `mxl-estimate` | panel MXL 추정 (IIA 완화) | 카테고리 YAML + design.json + responses.csv | mu/sigma 계수 표 |

### 채택률 검증 (VALIDATED)

| 명령 | 용도 | 입력 | 출력 |
|---|---|---|---|
| `calibrate` | KISDI 데이터에서 채택 계수 추정 | KISDI 데이터 디렉토리 | 6개 분야 계수 |
| `verify-adoption` | 합성 vs KISDI 실제 채택률 비교 | 합성 모집단 CSV | MAE (검증 결과) |

### 데이터 + 모집단

| 명령 | 용도 |
|---|---|
| `research-sources` | 한국 공식 데이터 소스 카탈로그 조회 |
| `download-data` | 소스별 다운로드 절차 + 체크섬 |
| `validate-raw-data` | 변수 harmonization 적합성 검증 |
| `build-population` | synthpop R bridge 합성 모집단 생성 |
| `validate-population` | 10단계 통계 검증 |

### OTT 전용 (레거시, generic-* 사용 권장)

| 명령 | 용도 |
|---|---|
| `export-survey` | OTT 6속성 CBC 설계 (CSV + JSON) |
| `simulate-responses` | OTT CBC 응답 시뮬레이션 |
| `analyze-responses` | OTT 조건부 로짓 + WTP |
| `market-simulation` | OTT 시장 점유율 예측 |
| `optimize-price` | OTT 수익 최대화 가격 |

### 보고서

| 명령 | 용도 |
|---|---|
| `evaluate-service` | 서비스 종합 평가 (binary logit + WTP + 정성) |
| `robustness-test` | 5층 숫자 유출 방어 테스트 |
| `generate-report` | HTML 보고서 (provenance + EXPLORATORY 경고) |

---

## JSON 파일 형식

### products.json (시장 점유율 시뮬레이션)

경쟁 서비스 목록. 각 서비스는 카테고리 YAML의 모든 속성을 포함해야 함:

```json
[
  {"name": "Premium", "monthly_fee_krw": 22000, "max_resolution": "4k",
   "simultaneous_streams": "four", "content_library": "comprehensive",
   "ad_model": "ad_free"},
  {"name": "Basic", "monthly_fee_krw": 0, "max_resolution": "1080p",
   "simultaneous_streams": "one", "content_library": "korean_only",
   "ad_model": "ad_supported"}
]
```

### focal.json (가격 최적화)

신규 서비스. 가격 속성은 무시되고 모든 YAML 가격 수준으로 sweep:

```json
{"name": "NewService", "monthly_fee_krw": 12000,
 "max_resolution": "4k", "simultaneous_streams": "two",
 "content_library": "international", "ad_model": "ad_free"}
```

### betas.json (선택 — simulate에 명시적 계수 전달)

생략 시 자동 생성 (가격=-0.0001, 나머지=±0.15 교대):

```json
{"monthly_fee_krw": -0.0002, "max_resolution_4k": 0.3,
 "simultaneous_streams_two": 0.2, "content_library_international": 0.25}
```

---

## 신뢰도 구분

| 등급 | 의미 | 현재 상태 |
|---|---|---|
| **VALIDATED** | 실제 데이터로 검증 완료 | 채택률 예측 (OTT MAE 1.4pp) |
| **EXPLORATORY** | 합성소비자 시뮬레이션 기반 | WTP, 점유율, 최적가격, MXL |

EXPLORATORY 결과는 **의사결정 참고용**입니다. 실제 설문 응답(n≥300) 수집 후 VALIDATED로 승급 가능.

---

## 개발자용 검증 게이트

```sh
uv run poe lint        # ruff
uv run poe typecheck   # mypy strict
uv run poe test        # pytest (500 tests)
```

현재 기준선: 500 tests (413 fast + 87 slow/integration), 57 source files, 21 CLI commands.
