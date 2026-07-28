# 사용 설명서 — uzys-verifiable-synth-consumer

> 합성 한국 소비자를 사용해 설문 없이 소비자 행태를 예측하는 도구.

---

## Getting Started (5분 안에 시작하기)

### 1. 설치 (1분)

```sh
git clone <this-repo>
cd uzys-verifiable-synth-consumer
uv sync --all-extras
```

### 2. 첫 실행 — 비디오 서비스 시장 분석 (3분)

비디오/OTT 카테고리로 CBC 파이프라인 전체를 실행해 봅니다:

```sh
# Step 1: CBC 실험 설계 생성 (10개 선택 과제)
uv run uzys generic-survey config/cbc_categories/video.yaml \
  --output-dir /tmp/demo --tasks 10 --seed 42

# Step 2: 합성 응답 시뮬레이션 (200명 × 10과제 = 2,000 응답)
uv run uzys generic-simulate config/cbc_categories/video.yaml \
  /tmp/demo/video_design.json --output /tmp/demo/responses.csv --respondents 200

# Step 3: 소비자 선호도 분석 (WTP 추정)
uv run uzys generic-analyze config/cbc_categories/video.yaml \
  /tmp/demo/video_design.json /tmp/demo/responses.csv
```

결과 예시:

```
Conditional Logit Results (category=video, n=2000)

  Part-Worth Estimates
  monthly_fee_krw           -0.0001
  max_resolution_4k         +0.1879
  simultaneous_streams_four +0.3471
  content_library_comprehensive +0.2392
  ...

  Willingness-to-Pay (vs monthly_fee_krw)
  simultaneous_streams_four  +3,180 KRW
  content_library_international +2,506 KRW
  max_resolution_8k          +2,031 KRW
```

### 3. 시장 점유율 + 최적 가격 (1분)

경쟁 서비스를 정의하고 시장을 시뮬레이션합니다:

```sh
# 경쟁 서비스 정의
cat > /tmp/demo/products.json << 'EOF'
[
  {"name": "Premium", "monthly_fee_krw": 22000, "max_resolution": "4k",
   "simultaneous_streams": "four", "content_library": "comprehensive",
   "ad_model": "ad_free"},
  {"name": "Free", "monthly_fee_krw": 0, "max_resolution": "1080p",
   "simultaneous_streams": "one", "content_library": "korean_only",
   "ad_model": "ad_supported"}
]
EOF

# 시장 점유율 예측
uv run uzys generic-market config/cbc_categories/video.yaml \
  /tmp/demo/video_design.json /tmp/demo/responses.csv /tmp/demo/products.json
```

결과: Premium vs Free 점유율 예측

### 완료!

이것으로 전체 파이프라인을 실행했습니다. 다른 카테고리는 YAML 파일만 바꾸면 됩니다:

```sh
# 이커머스, 핀테크, SNS, 뱅킹 — 같은 명령어, 다른 YAML
uv run uzys generic-survey config/cbc_categories/ecommerce.yaml ...
uv run uzys generic-survey config/cbc_categories/fintech.yaml ...
```

성능 및 정확도 상세 데이터는 `docs/PERFORMANCE.md`를 참조하세요.

---

## 설치 (상세)

```sh
git clone <this-repo>
cd uzys-verifiable-synth-consumer
uv sync --all-extras          # Python ≥ 3.12, uv 패키지 매니저
```

R bridge (선택, synthpop 합성 모집단 생성용):

```sh
brew install r && brew install llvm
R -e 'install.packages("synthpop", repos="https://cloud.r-project.org")'
uv pip install --force-reinstall --no-binary rpy2 rpy2
```

## CLI 명령 개요 (20개)

| 단계 | 명령 | 용도 |
|---|---|---|
| **데이터** | `uzys research-sources` | 한국 공식 데이터 소스 카탈로그 |
| | `uzys download-data` | 소스별 다운로드 절차 + 체크섬 |
| | `uzys validate-raw-data` | 변수 harmonization 적합성 검증 |
| **모집단** | `uzys build-population` | synthpop R bridge 합성 모집단 생성 |
| | `uzys validate-population` | 10단계 통계 검증 |
| **채택 예측** | `uzys calibrate` | KISDI 실제 데이터에서 6개 분야 계수 추정 |
| | `uzys verify-adoption` | 합성 vs KISDI 실제 채택률 비교 (VALIDATED) |
| **CBC 파이프라인 (OTT 전용)** | `uzys export-survey` | OTT 6속성 CBC 설계 (CSV + JSON) |
| | `uzys simulate-responses` | OTT CBC 응답 시뮬레이션 |
| | `uzys analyze-responses` | OTT 조건부 로짓 + WTP |
| | `uzys market-simulation` | OTT 시장 점유율 예측 |
| | `uzys optimize-price` | OTT 수익 최대화 가격 |
| **범용 CBC 파이프라인 (YAML)** | `uzys generic-survey` | YAML 카테고리 CBC 설계 |
| | `uzys generic-simulate` | YAML 카테고리 응답 시뮬레이션 |
| | `uzys generic-analyze` | YAML 카테고리 조건부 로짓 + WTP |
| | `uzys generic-market` | YAML 카테고리 시장 점유율 |
| | `uzys generic-optimize` | YAML 카테고리 최적 가격 |
| **보고서** | `uzys evaluate-service` | 서비스 평가 (binary logit + WTP) |
| | `uzys robustness-test` | 5층 숫자 유출 방어 테스트 |
| | `uzys generate-report` | HTML 보고서 (EXPLORATORY 경고 포함) |

---

## 워크플로우 1: 채택률 예측 (VALIDATED)

KISDI 실제 데이터로 합성소비자 채택 예측 정확도를 검증합니다.

```sh
# 1. KISDI에서 6개 분야 계수 추정
uzys calibrate data/raw/kisdi_media_panel/

# 2. 합성소비자 vs KISDI 실제 비교
uzys verify-adoption data/raw/kisdi_media_panel/nia_population.csv
```

결과: OTT 채택률 MAE 1.4pp (기준 3.0pp) → **PASS**

---

## 워크플로우 2: 범용 CBC 파이프라인 (모든 카테고리)

YAML 파일 1개로 임의 카테고리의 CBC 실험을 실행합니다.

### 5단계 전체 실행

```sh
# 1. 설계 생성 (D-efficient)
uzys generic-survey config/cbc_categories/ecommerce.yaml \
  --output-dir survey/ --tasks 10 --seed 42

# 2. 응답 시뮬레이션
uzys generic-simulate config/cbc_categories/ecommerce.yaml \
  survey/ecommerce_design.json \
  --output survey/responses.csv --respondents 200

# 3. WTP 추정 (조건부 로짓)
uzys generic-analyze config/cbc_categories/ecommerce.yaml \
  survey/ecommerce_design.json survey/responses.csv

# 4. 시장 점유율 예측
uzys generic-market config/cbc_categories/ecommerce.yaml \
  survey/ecommerce_design.json survey/responses.csv products.json

# 5. 최적 가격 도출
uzys generic-optimize config/cbc_categories/ecommerce.yaml \
  survey/ecommerce_design.json survey/responses.csv focal.json \
  --competitors products.json --market-size 500000
```

### JSON 파일 형식

**products.json** (시장 점유율 시뮬레이션용 경쟁 서비스 정의):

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

**focal.json** (가격 최적화용 신규 서비스 — 가격 속성은 무시되고 모든 YAML 가격 수준으로 sweep):

```json
{"name": "NewService", "monthly_fee_krw": 12000,
 "max_resolution": "4k", "simultaneous_streams": "two",
 "content_library": "international", "ad_model": "ad_free"}
```

**betas.json** (선택 — `generic-simulate`에 명시적 계수 전달):

```json
{"monthly_fee_krw": -0.0002, "max_resolution_4k": 0.3,
 "simultaneous_streams_two": 0.2, "content_library_international": 0.25}
```

생략 시 자동 생성: 가격=-0.0001, 나머지=±0.15 교대.

---

## 워크플로우 3: 새 카테고리 추가

YAML 파일 1개를 `config/cbc_categories/`에 작성하면 즉시 전체 파이프라인에서 사용 가능합니다.

```yaml
# config/cbc_categories/productivity.yaml
category: productivity
description: "생산성 / 협업 툴 서비스"

attributes:
  - name: monthly_fee_krw
    levels: [0, 9900, 19900]          # 숫자형, 가격 속성
    type: numeric
    is_price: true

  - name: storage_gb
    levels: [5, 100, 1000]             # 숫자형
    type: numeric

  - name: collaboration
    levels: [solo, small_team, enterprise]  # 범주형
    type: categorical

  - name: ai_features
    levels: [none, basic, advanced]    # 범주형
    type: categorical

  - name: integrations
    levels: [limited, standard, extensive]  # 범주형
    type: categorical
```

작성 후 즉시 사용:

```sh
uzys generic-survey config/cbc_categories/productivity.yaml
uzys generic-simulate config/cbc_categories/productivity.yaml ...
uzys generic-analyze config/cbc_categories/productivity.yaml ...
```

### YAML 스펙 규칙

- `category`: 고유 식별자 (파일명과 일치 권장)
- `description`: 사람이 읽는 설명
- `attributes`: 최소 2개 이상
  - `name`: 속성명 (snake_case)
  - `levels`: 수준 목록 (숫자 또는 문자열)
  - `type`: `numeric` 또는 `categorical`
  - `is_price`: `true`인 속성이 정확히 1개 필요 (WTP/가격 최적화에 사용)
- categorical 속성의 첫 번째 수준이 기준수준(reference)이 됨 (dummy coding에서 제외)

---

## 현재 지원 카테고리 (10개)

| 카테고리 | YAML | 속성 | D-eff |
|---|---|---|---|
| 모바일 통신 | mobile.yaml | 요금, 데이터, 속도, 가족할인, 로밍 | 22.43 |
| 비디오/OTT | video.yaml | 구독료, 화질, 동시시청, 콘텐츠, 광고 | 17.69 |
| 헬스/피트니스 | health.yaml | 요금, 콘텐츠, 코칭, 기기연동, 커뮤니티 | 17.27 |
| 게임 | gaming.yaml | 구독료, 게임라이브러리, 해상도, 멀티플레이어, 플랫폼 | 16.72 |
| 음악 스트리밍 | music.yaml | 요금, 음질, 라이브러리, 오프라인, 추천 | 15.93 |
| 모빌리티 | mobility.yaml | 기본요금, 대기시간, 차량등급, 안전, 멤버십 | 13.23 |
| 이커머스 | ecommerce.yaml | 배송비, 배송속도, 상품구성, 멤버십, 반품 | 12.71 |
| SNS | sns.yaml | 요금, 광고, 프라이버시, 피드, 메시징 | 12.66 |
| 핀테크/결제 | fintech.yaml | 수수료, 이체한도, 보안, 보상, 은행연동 | 11.37 |
| 인터넷뱅킹 | banking.yaml | 수수료, 이체한도, 보안, 보상, 은행연동 | 10.37 |

---

## 검증 게이트

코드 변경 후 반드시 실행:

```sh
uv run poe lint        # ruff (E/W/F/I/B/C4/UP/RUF/SIM)
uv run poe typecheck   # mypy strict
uv run poe test        # pytest (486 tests)
```

## 제약 사항

- **CBC WTP는 EXPLORATORY** — 합성소비자 시뮬레이션 기반. 실제 설문 응답(n≥300) 수집 전까지 의사결정 근거로 직접 사용 불가.
- **채택률 예측은 VALIDATED** — OTT MAE 1.4pp (KISDI 8,682명 실제 데이터 검증).
- **LLM은 숫자를 만들지 않음** — 5층 방어 (regex + Pydantic + critic + CoVe + audit).
- **원시 마이크로데이터는 git에 없음** — `data/raw/`는 gitignored.

더 상세한 제약은 `docs/LIMITATIONS.md` 참조.
