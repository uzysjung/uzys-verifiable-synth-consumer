# ConceptCard — 정성 컨셉 평가 카드

ConceptCard는 서비스 브리프를 구조화된 텍스트 카드로 변환하여 합성 소비자 에이전트에 제시하는 도메인 객체다. 실험마다 각 에이전트에 개별 스크린샷을 생성하는 대신, Pydantic 모델이 정의하는 결정론적 텍스트 아티팩트를 사용한다. 이로 인해 설문 재현성(reproducibility)이 보장되고 결과 간 비교가 가능하다. ConceptCard는 CBC(선택기반 콘조인트, choice-based conjoint) 트레이드오프 평가와 쌍을 이루어 최소 합성 설문 도구(minimum viable synthetic survey instrument)를 구성한다.

카드 자체는 숫자를 생성하지 않는다: `price_anchor_krw`는 브리프에서 복사된 값이며, LLM이 허구의 수치를 생성하는 것을 사전에 차단한다 (LLM numeric-leak invariant, `docs/METHODOLOGY.md` § 1 참조).

---

## 왜 필요한가

NORTH_STAR의 북극성은 **"서비스를 보여주고 → 피드백을 수집하고 → 실제와 비교한다"** 이다 (`docs/NORTH_STAR.md`). 한국 소비자 마이크로데이터가 포털 인증이나 10영업일 심사 뒤에만 접근 가능한 현실에서, 합성 소비자가 서비스 컨셉에 대한 정성 피드백을 제공하는 것은 유의미한 정보를 얻는 최소 경로다.

ConceptCard가 없으면 LLM에게 가격과 기능 목록만 전달된다. 서비스 간 차이가 반영되지 않는 상투적인 평가(platitudes)만 생성된다 — "가격이 합리적입니다", "기능이 다양합니다" 같은 응답은 비교 가능한 정성 인사이트를 만들어내지 못한다. ConceptCard는 비전, 해결 문제, 차별점, 기존 대안, 가격 앵커 등 구조화된 컨셉 시트를 제공하여 LLM의 정성 응답이 특정 컨셉 문맥에 밀착되도록 한다.

---

## ServiceConceptCard 구조

`ServiceConceptCard`는 `ConfigDict(extra="forbid")` Pydantic 모델로, 10개 필드로 구성된다. 모든 리스트 필드의 항목은 `min_length=1` 제약을 가지며, `model_validator(mode="after")`인 `_reject_blank_list_items`가 공백 또는 공백만 있는 항목을 거부한다.

| 필드 | 타입 | 제약 | 출처 | 설명 |
|---|---|---|---|---|
| `service_name` | `str` | `min_length=1` | `ServiceBrief.service_name` | 서비스 이름 |
| `category` | `str` | `min_length=1` | `ServiceBrief.service_category.value` | 서비스 카테고리 라벨 (예: `"SVOD"`) |
| `one_liner` | `str` | `10 ≤ len ≤ 120` | 오버레이 입력 | 서비스를 한 줄로 요약한 문장 |
| `vision` | `str` | `20 ≤ len ≤ 500` | 오버레이 입력 | 서비스 장기 비전 / 방향성 |
| `problem_addressed` | `list[str]` | `1 ≤ len ≤ 5`, 항목 `min_length=1` | 오버레이 입력 | 해결하는 문제 목록 (full 렌더링에서 노출) |
| `differentiators` | `list[str]` | `1 ≤ len ≤ 5`, 항목 `min_length=1` | 오버레이 입력 | 경쟁사 대비 차별점 (standard 렌더링에서 노출) |
| `korean_alternatives` | `list[str]` | 항목 `min_length=1`, 기본 `[]` | 오버레이 입력 | 한국 시장 기존 대안 (full 렌더링에서 노출) |
| `price_anchor_krw` | `int` | `ge=0` | `ServiceBrief.base_price.monthly_krw` | 월 가격 앵커 (브리프에서 복사, LLM 수치 생성 금지) |
| `launch_context` | `str \| None` | `None` 허용 | 오버레이 입력 | 런칭 시점/맥락 정보 (full 렌더링에서 노출) |
| `target_segments` | `list[str]` | 항목 `min_length=1`, 기본 `[]` | 오버레이 입력 | 타겟 세그먼트 (standard 렌더링에서 노출, 없으면 `"전체"`) |

`from_brief(brief, *, one_liner, vision, problem_addressed, differentiators, ...)` 클래스메서드는 `ServiceBrief`에서 정체성(`service_name`, `category`, `price_anchor_krw`)을 상속하고, 키워드 인자에서 정성 필드를 받아 카드를 생성한다.

---

## 3-depth 렌더링

ConceptCard는 세 가지 렌더링 깊이를 제공한다. `ConceptCardDepth`는 `StrEnum`으로 정의된다.

| 렌더링 깊이 | 포함 필드 | 사용 시나리오 |
|---|---|---|
| `skim` | service_name, category, one_liner, price_anchor_krw | 빠른 스캐닝 또는 최소 정보만 제공하는 배치 실험. LLM 토큰 절약. |
| `standard` | skim + vision, target_segments, differentiators | 일반적인 컨셉 평가 세션. 비전과 차별점이 함께 보임. |
| `full` | standard + problem_addressed, korean_alternatives, launch_context | 최대 정보의 컨셉 시트. 경쟁 서비스 및 런칭 맥락 포함. |

**부분집합 불변식(subset invariant)**: `skim ⊂ standard ⊂ full`. 얕은 깊이에서 출력된 모든 행은 더 깊은 깊이에서도 동일하게 나타난다. 세 아티팩트를 단순 문자열 diff로 비교할 수 있다.

```python
from uzys_synth_consumer.decision.concept_card import (
    ServiceConceptCard,
    ConceptCardDepth,
)

card = ServiceConceptCard.from_brief(brief, one_liner=..., vision=..., ...)
print(card.render(ConceptCardDepth.standard))
```

---

## CBC 통합

ConceptCard는 정성 컨셉 평가(qualitative concept eval)를 담당한다. CBC(선택기반 콘조인트, choice-based conjoint)는 정량 트레이드오프 평가(quantitative tradeoff eval)를 담당한다. 둘이 합쳐 최소 합성 설문 도구(minimum viable synthetic survey instrument)를 구성한다.

| 차원 | 목적 | 제공 장치 | 출력 |
|---|---|---|---|
| **ConceptCard** | "이 서비스가 무엇인지, 왜 다른지" | 구조화된 텍스트 카드 | 정성 피드백 (자유 응답, 테마, 네이밍) |
| **CBC** | "가격 vs 기능의 트레이드오프는?" | 선택 시나리오 | WTP, 선택 확률, 수치 인사이트 |

두 단계는 직렬로 동작한다: ConceptCard로 컨셉 이해 → CBC로 트레이드오프 측정 → LLM 정성 설명 → 통계 검증. CBC 설계 상세는 `docs/CBC_DESIGN.md`를 참조한다.

---

## 한계

- **LLM 연동 미구현**: 현재 ConceptCard는 `render()`로 텍스트를 생성할 뿐이며, 이를 실제 LLM API에 전달하는 파이프라인은 모듈 7(Phase D 7/8) 이후에 구현된다. 파이프라인 완성 전에는 stub 또는 고정 텍스트를 사용한다.
- **스크린샷 불가**: 각 에이전트에 실제 서비스 스크린샷이나 목업 이미지를 보여줄 수 없다. 시각적 컨셉 요소가 누락된다 — 텍스트 아티팩트가 재현성과 diff 용이성을 우선시한 설계 선택이다.
- **에이전트별 개인화 불가**: 같은 세그먼트의 모든 에이전트가 동일한 카드를 받는다. 연령, 성별, 지역 등 인구통계 변수를 기반으로 한 맞춤은 제공되지 않는다. 이는 재현성을 위한 의도적 설계다.
- **카드 내 숫자 생성 금지**: `price_anchor_krw`는 브리프에서 입력받은 값을 저장할 뿐이며, 카드 자체에서 새로운 수치를 생성하지 않는다. WTP 추정 등 수치 결과는 결정 계층(module 6)의 전담 영역이다 (`docs/METHODOLOGY.md` § 1).
