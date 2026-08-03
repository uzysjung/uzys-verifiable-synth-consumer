# uzys 사용 가이드

> 합성 한국 소비자 8,682명으로, 설문 없이 시장 반응을 예측하는 도구.

---

## 시작하기 전에

**이 도구가 도움이 되는 분:**

- "이 서비스를 출시하면 사람들이 쓸까?"
- "얼마를 받아야 적당할까?"
- "어떤 기능을 먼저 만들어야 할까?"
- "20대와 50대 중 누가 더 관심 있을까?"

이런 질문에, 실제 설문 없이 통계 기반으로 답변을 드립니다.

**신뢰도 표시:** 모든 결과에 `VALIDATED`(실제 데이터 검증) 또는 `EXPLORATORY`(합성소비자 기반) 라벨이 붙습니다. EXPLORATORY 결과는 방향성 참고용입니다.

---

## 5분 안에 시작하기

### Step 0: 설치

```sh
git clone <this-repo>
cd uzys-verifiable-synth-consumer
uv sync --all-extras
```

### Step 1: 내 서비스 정의하기

`my_service.yaml` 파일을 만듭니다:

```yaml
service_name: "내 서비스"
category: "video"                                    # 10개 중 선택
category_yaml: "config/cbc_categories/video.yaml"    # 카테고리 파일 경로
price_krw: 12000                                     # 월 구독료
description: "AI 맞춤 추천이 있는 OTT 서비스"
features:
  - 4K 화질
  - 4인 동시 시청
  - 종합 콘텐츠
```

### Step 2: 궁금한 것 질문하기

`my_questions.yaml` 파일을 만듭니다:

```yaml
questions:
  - id: q1
    type: wtp
    text: "각 기능별로 얼마를 더 낼 의향이 있을까?"

  - id: q2
    type: feature_importance
    text: "어떤 기능이 소비자에게 가장 중요할까?"

  - id: q3
    type: price_sensitivity
    text: "가격을 올리면 가입이 얼마나 줄까?"
    price_points: [0, 9900, 14900, 19900]
    focal_product:
      max_resolution: "4k"
      simultaneous_streams: "four"
      content_library: "comprehensive"
      ad_model: "ad_free"

  - id: q4
    type: market_share
    text: "경쟁 서비스 대비 우리 점유율은?"
    focal_product:
      name: "내 서비스"
      monthly_fee_krw: 12000
      max_resolution: "4k"
      simultaneous_streams: "four"
      content_library: "comprehensive"
      ad_model: "ad_free"
    products:
      - name: "넷플릭스급"
        monthly_fee_krw: 17000
        max_resolution: "4k"
        simultaneous_streams: "four"
        content_library: "comprehensive"
        ad_model: "ad_free"
      - name: "무료광고"
        monthly_fee_krw: 0
        max_resolution: "1080p"
        simultaneous_streams: "one"
        content_library: "korean_only"
        ad_model: "ad_supported"

  - id: q5
    type: optimal_price
    text: "수익을 최대화하는 가격은?"
    market_size: 500000
    focal_product:
      monthly_fee_krw: 12000
      max_resolution: "4k"
      simultaneous_streams: "four"
      content_library: "comprehensive"
      ad_model: "ad_free"
    products:
      - name: "경쟁사"
        monthly_fee_krw: 12000
        max_resolution: "1080p"
        simultaneous_streams: "two"
        content_library: "korean_only"
        ad_model: "ad_free"

  - id: q6
    type: segment_analysis
    text: "연령대별로 가입 의향이 어떻게 다를까?"

  - id: q7
    type: qualitative
    text: "왜 소비자들이 우리 서비스에 끌리지 않을까?"
```

### Step 3: 실행

```sh
uv run uzys ask my_service.yaml my_questions.yaml
```

결과를 파일로 저장하고 싶다면:

```sh
uv run uzys ask my_service.yaml my_questions.yaml --output result.json
```

### Step 4: 결과 확인

```
Ask Report: 내 서비스  (video, 500 respondents)

Q: 각 기능별로 얼마를 더 낼 의향이 있을까?  (EXPLORATORY)
  content_library_comprehensive: +2,963 원    ← 종합 콘텐츠가 가장 가치 있음
  simultaneous_streams_four: +2,931 원        ← 4인 동시시청
  max_resolution_8k: +2,167 원
  content_library_international: +1,635 원
  ad_model_ad_supported: -2,764 원            ← 광고는 가치 하락

Q: 가격을 올리면 가입이 얼마나 줄까?  (EXPLORATORY)
  0원 → 가입 의향 65.4%                       ← 무료면 2/3가 가입
  9,900원 → 40.5%                              ← 만원 아래부터 급락
  14,900원 → 28.9%
  19,900원 → 19.5%                             ← 2만원 넘으면 1/5만

Q: 경쟁 서비스 대비 우리 점유율은?  (EXPLORATORY)
  무료광고: 53.7%
  내 서비스: 23.3%                             ← 유료임에도 23% 점유
  넷플릭스급: 23.0%

Q: 연령대별로 가입 의향이 어떻게 다를까?  (EXPLORATORY)
  10-19 (n=865): 가입의향 16% — comprehensive +3,182원
  20-29 (n=927): 가입의향 14% — comprehensive +2,686원
  70+   (n=836): 가입의향  9% — international +1,278원

Q: 왜 소비자들이 우리 서비스에 끌리지 않을까?  (EXPLORATORY)
  [leaning-against]
  구독 피로감이 이미 널리 퍼져 있어... 무료 대체재가 풍부하고...
  (GLM 5.2 기반 정성 분석, 숫자 유출 5층 방어 통과)
```

---

## 질문 타입 가이드

| type | 무엇을 물어볼 때 | 추가로 필요한 입력 |
|---|---|---|
| `wtp` | "각 기능별 지불의향액은?" | — |
| `feature_importance` | "어떤 기능이 가장 중요해?" | — |
| `feature_compare` | "A와 B 중 뭐가 더 중요해?" | `features: [A, B]` |
| `price_sensitivity` | "가격 올리면 얼마나 줄까?" | `price_points`, `focal_product` |
| `market_share` | "경쟁사 대비 점유율?" | `focal_product`, `products` |
| `optimal_price` | "수익 최대 가격은?" | `focal_product`, `products`, `market_size` |
| `segment_analysis` | "연령대별 반응 차이?" | — |
| `adoption_rate` | "실제 채택률은?" | — (VALIDATED) |
| `qualitative` | "왜 이런 반응이 나올까?" | — (GLM 5.2) |

---

## 지원 카테고리 (10개)

| 카테고리 | YAML | 대표 속성 |
|---|---|---|
| OTT/비디오 | `video.yaml` | 구독료, 화질, 동시시청, 콘텐츠, 광고 |
| 이커머스 | `ecommerce.yaml` | 배송비, 배송속도, 상품구성, 멤버십, 반품 |
| 간편결제 | `fintech.yaml` | 수수료, 이체한도, 보안, 보상, 은행연동 |
| SNS | `sns.yaml` | 요금, 광고, 프라이버시, 피드, 메시징 |
| 뱅킹 | `banking.yaml` | 수수료, 이체한도, 보안, 보상, 은행연동 |
| 모바일 | `mobile.yaml` | 요금, 데이터, 속도, 가족할인, 로밍 |
| 음악 | `music.yaml` | 요금, 음질, 라이브러리, 오프라인, 추천 |
| 게임 | `gaming.yaml` | 구독료, 게임라이브러리, 해상도, 멀티, 플랫폼 |
| 모빌리티 | `mobility.yaml` | 기본요금, 대기시간, 차량등급, 안전, 멤버십 |
| 헬스 | `health.yaml` | 요금, 콘텐츠, 코칭, 기기연동, 커뮤니티 |

---

## 새 카테고리 만들기

`config/cbc_categories/`에 YAML 파일을 추가하면 됩니다:

```yaml
category: education
description: "온라인 교육 서비스"

attributes:
  - name: monthly_fee_krw
    levels: [0, 9900, 29000]
    type: numeric
    is_price: true                    # 가격 속성은 1개 필수

  - name: content_depth
    levels: [intro, intermediate, expert]
    type: categorical                  # 첫 번째 수준이 기준(reference)

  - name: tutor_type
    levels: [recorded, ai_interactive, live_human]
    type: categorical

prior_betas:                           # 도메인 지식 기반 beta (권장)
  monthly_fee_krw: -0.0001
  content_depth_intermediate: 0.15
  content_depth_expert: 0.30
  tutor_type_ai_interactive: 0.15
  tutor_type_live_human: 0.25
```

---

## 실제 설문 데이터로 검증하기

외부 패널 설문 응답이 있다면, 합성소비자 결과를 **VALIDATED**로 승급할 수 있습니다:

```sh
uzys import-responses config/cbc_categories/video.yaml design.json real_responses.csv
```

80/20 holdout 검증 후 hit rate가 기준을 넘으면 `VALIDATED` 등급이 부여됩니다.

---

## 자주 묻는 질문

**Q: 이 숫자들을 믿을 수 있나요?**

채택률 예측은 KISDI 8,682명 실제 데이터로 검증되었습니다 (MAE 1.4pp).
WTP/점유율은 합성소비자 기반이므로 `EXPLORATORY` 라벨이 붙습니다.
방향성 참고용으로 사용하고, 중요한 의사결정은 실제 설문(n≥300)을 권장합니다.

**Q: "EXPLORATORY"와 "VALIDATED"의 차이는?**

- `VALIDATED`: 실제 데이터로 검증됨. 의사결정 근거로 사용 가능.
- `EXPLORATORY`: 합성소비자 시뮬레이션 기반. 방향성 참고용.

**Q: LLM이 숫자를 만들어내지 않나요?**

아닙니다. 통계 엔진이 모든 숫자를 계산하고, LLM은 정성적 설명만 제공합니다.
5층 방어(regex + Pydantic + critic + CoVe + audit)가 숫자 유출을 차단합니다.

**Q: 정확도가 어떻게 되나요?**

`docs/ACCURACY.md`를 참조하세요. 요약:
- 파라미터 회복 상관관계: 0.978 (4개 시드 평균)
- Holdout 예측 정확도: 65-71% (무작위 33%)
- KISDI 채택률 MAE: 1.4pp
