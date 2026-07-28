# config/ — YAML 설정 파일

모든 설정은 YAML 단일 파일로 관리됩니다. 각 파일은 하나의 계층(layer)에 대응합니다.

## 시스템 설정

| 파일 | 용도 | 관련 CLI |
|---|---|---|
| `data_sources.yaml` | 한국 공식 데이터 소스 4개 카탈로그 (MDIS/KISDI/KCA/NIA) + 거버넌스 | `research-sources` |
| `ingestion_plan.yaml` | 소스별 다운로드 절차 (수동 + 체크섬 검증) | `download-data` |
| `variable_harmonization.yaml` | 17개 canonical 변수 + 소스별 매핑 (8 인구통계 + 9 행동) | `validate-raw-data` |
| `population_targets.yaml` | 합성 모집단 목표 주변값 (marginals) | `build-population` |
| `validation_thresholds.yaml` | 10단계 검증 임계값 (S_pMSE, TVD, KS 등) | `validate-population` |

## CBC 카테고리 설정

`cbc_categories/` 디렉토리의 YAML 파일은 범용 CBC 엔진의 카테고리를 정의합니다.

| 파일 | 카테고리 | 속성 |
|---|---|---|
| `ecommerce.yaml` | 이커머스 | 배송비, 배송속도, 상품구성, 멤버십, 반품정책 |
| `fintech.yaml` | 간편결제 | 월수수료, 이체한도, 보안, 보상, 은행연동 |
| `sns.yaml` | SNS | 월요금, 광고노출, 프라이버시, 피드제어, 메시징 |
| `banking.yaml` | 인터넷뱅킹 | 월수수료, 이체한도, 보안, 보상, 은행연동 |
| `video.yaml` | 비디오/OTT | 월구독료, 화질, 동시시청, 콘텐츠구성, 광고모델 |
| `mobile.yaml` | 모바일 통신 | 월요금, 데이터, 속도, 가족할인, 로밍 |
| `music.yaml` | 음악 스트리밍 | 월요금, 음질, 라이브러리, 오프라인, 추천 |
| `gaming.yaml` | 게임 | 월구독료, 게임라이브러리, 해상도, 멀티플레이어, 플랫폼 |
| `mobility.yaml` | 모빌리티 | 기본요금, 대기시간, 차량등급, 안전, 멤버십 |
| `health.yaml` | 헬스/피트니스 | 월요금, 콘텐츠, 코칭, 기기연동, 커뮤니티 |

### 카테고리 YAML 형식

```yaml
category: <식별자>              # 고유 이름 (snake_case)
description: "<설명>"           # 사람이 읽는 설명

attributes:
  - name: <속성명>              # snake_case
    levels: [<수준1>, <수준2>, ...]  # 숫자 또는 문자열
    type: numeric | categorical
    is_price: true | false      # true인 속성이 정확히 1개 필요

  - name: <다른 속성명>
    levels: [...]
    type: categorical
    # is_price 생략 = false
```

### 규칙

- **속성 최소 2개**: 가격 1개 + 범주 속성 1개 이상.
- **가격 속성**: `type: numeric`, `is_price: true`인 속성이 정확히 1개.
  - WTP 계산과 가격 최적화에 사용됨.
  - 수준은 오름차순 권장 (예: `[0, 12000, 22000]`).
- **categorical 기준수준**: `levels`의 첫 번째 값이 기준수준(reference)이 됨.
  - dummy coding에서 제외됨.
  - WTP는 기준수준 대비로 해석.
- **numeric 비가격**: 단일 연속값으로 인코딩 (dummy 변환 없음).
- **수준 수**: categorical은 2-4개, numeric은 2-5개 권장.
