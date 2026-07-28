# CBC Design — 선택기반 콘조인트 실험설계

CBC(Choice-Based Conjoint)는 합성 설문 도구의 트레이드오프 평가 단계다. 본 프로젝트는 두 가지 CBC 엔진을 제공한다:

1. **OTT 전용 엔진** (`cbc.py`): 6개 한국 OTT 속성, D-efficient 설계. 이 문서의 대부분이 이 엔진을 설명한다.
2. **범용 엔진** (`cbc_generic.py`): YAML 파일로 임의 카테고리를 정의. 5개 카테고리가 사전 구성되어 있으며 새 카테고리는 YAML 1개 파일로 추가 가능. **§범용 엔진** 섹션 참조.

실제 RP(revealed preference) 데이터가 수집되기 전까지, CBC 설계는 spec + generator 역할을 수행한다 — 필드 워크(fielding) 준비는 되어 있지만 아직 실행되지 않았다. 단, KISDI 미디어패널 실제 데이터(8,682명)로 채택 모델 calibration + 북극성 검증(MAE 1.4pp PASS)은 완료되었다.

---

## 왜 CBC인가

NORTH_STAR의 북극성은 **"서비스를 보여주고 → 피드백을 수집하고 → 실제와 비교한다"** 이다 (`docs/NORTH_STAR.md`). 기존 선택 시뮬레이터(`decision/simulator.py`)는 자체적으로 결정론적 utility function을 생성하고 그 위에서 binary logit을 추정한다. 이 경로의 WTP 추정치는 **시뮬레이터 순환(simulator-circular)** 문제가 있다 — 시뮬레이터가 만든 ground truth를 다시 추정하므로 결과가 자기 참조적이며 외부 타당성이 없다.

CBC는 실제 RP 데이터로 가는 경로다:
1. CBC 설계를 설문 플랫폼(Qualtrics 등)에 배포
2. 실제 응답자의 선택 데이터 수집
3. Mixed Logit(MXL) 모델로 part-worth 추정
4. 외부 타당성이 확보된 WTP 추정치 획득

CBC 설계가 없으면 이 경로 전체가 시작되지 않는다.

---

## 속성-수준 근거

6개 속성, 총 20개 수준(level). 각 수준은 실제 한국 OTT 서비스에 대응된다.

### 월 가격 (price, 6 levels)

| Level (KRW) | 실제 서비스 대응 |
|---|---|
| 5,500 | 쿠팡플레이 월정액 (최저가 포지션) |
| 9,900 | 티빙 베이직 / 웨이브 베이직 |
| 14,900 | 넷플릭스 베이직 (광고형 제외) |
| 19,900 | 넷플릭스 스탠다드 |
| 24,900 | Disney+ 프리미엄 |
| 29,900 | 넷플릭스 프리미엄 (최고가 포지션) |

### 콘텐츠 구성 (content_library, 4 levels)

| Enum value | 의미 | 실제 서비스 대응 |
|---|---|---|
| `korean_drama_variety` | 한국 드라마/예능 중심 | 티빙, 웨이브 |
| `hollywood_movies` | 할리우드 영화/시리즈 중심 | 넷플릭스 (글로벌) |
| `sports_exclusive` | 스포츠 독점 콘텐츠 | Coupang Play (스포츠), 콘티비 |
| `comprehensive` | 통합 (한국+글로벌+스포츠) | 프리미엄 번들 (가상 포지션) |

### 광고 (ads, 3 levels)

| Enum value | 의미 | 실제 서비스 대응 |
|---|---|---|
| `none` | 광고 없음 | 넷플릭스 스탠다드/프리미엄 |
| `pre_show_only` | 사전 광고만 | 넷플릭스 베이직(광고형) |
| `standard` | 표준 광고 (시청 중 삽입) | 무료 OTT (유튜브, 티빙 무료형) |

### 화질 (video_quality, 2 levels)

| Enum value | 의미 | 실제 서비스 대응 |
|---|---|---|
| `fhd` | Full HD (1080p) | 베이직 요금제 표준 |
| `uhd_4k_hdr` | 4K UHD + HDR | 프리미엄 요금제 (넷플릭스 프리미엄, Disney+) |

### 동시 시청 (concurrent_streams, 3 levels)

| Enum value | 의미 | 실제 서비스 대응 |
|---|---|---|
| `one` | 1명 동시 시청 | 넷플릭스 베이직 |
| `two` | 2명 동시 시청 | 넷플릭스 스탠다드 |
| `four` | 4명 동시 시청 | 넷플릭스 프리미엄 |

### 오프라인 다운로드 (offline_download, 2 levels)

| Enum value | 의미 | 실제 서비스 대응 |
|---|---|---|
| `yes` | 다운로드 지원 | 넷플릭스 스탠다드/프리미엄 |
| `no` | 다운로드 미지원 | 넷플릭스 베이직, 일부 무료 OTT |

---

## 실험설계 방법론

### D-efficient 설계 (null prior β=0)

D-efficient 설계는 Fisher 정보 행렬의 행렬식(determinant)을 최대화하는 설계를 찾는다. null prior(β=0) 가정에서 multinomial logit의 선택 확률이 모든 대안에 대해 균일(uniform softmax)해지며, Fisher 정보는 과제 내 X-벡터의 분산에 비례한다. 이는 직교 주효과 설계(orthogonal main-effects design)가 최대화하는 것과 정확히 동일하다. 따라서 null prior에서 D-efficiency 최적화는 직교 설계에 근사한다.

참고문헌: Louviere/Flynn/Marley 2015, *Best-Worst Scaling*; Orme 2010, *Getting Started with Conjoint Analysis*.

### 좌표 하강 알고리즘 (coordinate descent)

1. 864-프로파일 full factorial 후보 집합 생성
2. 무작위 초기 설계: 각 과제마다 후보에서 중복 없이 3개 샘플링
3. 좌표 하강: 설계의 모든 슬롯(과제, 프로파일 위치)에 대해, 각 후보 프로파일로 교체 시도. D-efficiency를 개선하면 교체 채택.
4. 전체 스윕(sweep)에서 개선이 없으면 수렴. 최대 5회 스윝.
5. 10회 무작위 재시작(restart), 최적 설계 반환.

### 배치 평가 (batched evaluation)

각 슬롯당 864개 후보를 평가할 때, numpy의 `einsum`과 batched `np.linalg.det`를 사용하여 모든 후보를 한 번에 평산한다. 이는 864회 개별 det 호출 대신 단일 batched LAPACK 호출로 처리한다.

### D-efficiency 공식

```
D-eff = det(Fisher 정보 행렬) ^ (1/14)
```

여기서 14는 총 dummy-coded 파라미터 수:

| 속성 | 수준 수 | dummy 수 (기준 수준 제외) |
|---|---|---|
| price | 6 | 5 |
| content_library | 4 | 3 |
| ads | 3 | 2 |
| video_quality | 2 | 1 |
| concurrent_streams | 3 | 2 |
| offline_download | 2 | 1 |
| **합계** | | **14** |

Full factorial 후보 집합: 6 × 4 × 3 × 2 × 3 × 2 = **864 프로파일**.

기본 설정에서 생성된 설계의 D-efficiency는 약 **1.355** (seed=42).

---

## 샘플 크기 근거

**Orme (2010) 경험칙**: `n ≥ 50 × max(수준 수)`. 이 설계에서 최대 수준 수는 6(price)이므로 `n ≥ 300`명이 필요하다.

기본 설정:
- 응답자 수: 300명 (`n_planned_respondents`)
- 과제 수: 응답자당 10개 (`n_tasks_per_respondent`)
- 대안 수: 과제당 3개 (`n_profiles_per_task`)

이는 300 × 10 = 3,000개 선택 관측치를 제공하며, 14개 파라미터 추정에 충분하다.

---

## Fielding 지침

- **플랫폼**: Qualtrics, Typeform, 또는 choice-based conjoint를 지원하는 설문 플랫폼.
- **블로킹(blocking)**: 불필요 — 설계가 단일 블록에 들어맞는다 (10 과제 × 300 응답자).
- **무작위화(randomization)**: 응답자별로 과제 순서를 무작위화. 각 과제 내 프로파일 순서도 무작위화.
- **주의 검사(attention checks)**: 응답자당 2-3개 함정 문항 포함 (예: "이 중 가장 저렴한 옵션을 선택하세요" + 명백히 가장 저렴한 옵션).
- **"None" 옵션**: "이 중 어느 것도 구독하지 않겠다" 옵트아웃을 제4 대안으로 추가를 권장. 외부재(outside good)의 효용을 포착하여 WTP 현실성을 높인다. (현재 설계에는 포함되지 않음 — 향후 확장.)

---

## 한계

- **Null prior**: β=0은 직교 주효과 설계만 생성한다. 교호작용(interaction) 효과는 추정되지 않는다. 파일럿 데이터 확보 후 informative prior로 재추정 권장.
- **제약(constraints) 미구현**: 첫 버전은 holdout 제약이 없다 (예: "FHD는 29,900원과 페어링 불가"). 추후 추가 가능.
- **필드 워크는 외부**: 설계는 spec + generator이며, 실제 설문 배포(Qualtrics 등)는 이 모듈의 범위 밖이다.
- **MXL 업그레이드 경로**: 실제 RP 데이터 수집 후, binary logit(`fit_binary_logit`)에서 biogeme의 mixed logit으로 업그레이드 (`docs/METHODOLOGY.md` § A9-B 참조).
- **수준 균형(level balance)**: D-efficient 설계는 정보량을 최적화하며, 수준의 완전 균등 분포를 보장하지 않는다. 경험적 허용 범위는 ±25% (직교 설계의 이론적 ±15%가 아님). `tests/decision/test_cbc.py`의 `test_level_balance_within_tolerance` 참조.

---

## 범용 엔진 (cbc_generic.py)

OTT 전용 엔진의 모든 알고리즘(D-efficient 좌표 하강, MNL 시뮬레이션, 조건부 로짓 추정)을 카테고리 무관하게 일반화한 엔진. YAML 파일 1개로 임의 제품 카테고리를 정의하면 설계 → 시뮬레이션 → 분석 → 점유율 → 가격 최적화까지 전체 파이프라인이 즉시 작동한다.

### 카테고리 정의 (YAML)

`config/cbc_categories/` 디렉토리에 카테고리 YAML 파일 작성. 형식은 `config/README.md` 참조.

### 사전 구성 카테고리

| 카테고리 | 속성 수 | D-eff | KISDI calibration |
|---|---|---|---|
| 이커머스 | 5 | 12.71 | R²=0.369 |
| 핀테크/결제 | 5 | 11.37 | R²=0.307 |
| SNS | 5 | 12.66 | R²=0.297 |
| 인터넷뱅킹 | 5 | 10.37 | R²=0.303 |
| 비디오/OTT | 5 | 17.69 | R²=0.340 |

### CLI 워크플로우

```sh
uzys generic-survey <yaml>       # 설계 생성
uzys generic-simulate <yaml> ... # 응답 시뮬레이션
uzys generic-analyze <yaml> ...  # 조건부 로짓 + WTP
uzys generic-market <yaml> ...   # 시장 점유율
uzys generic-optimize <yaml> ... # 최적 가격
```

상세 사용법은 `docs/USAGE.md` 참조.
