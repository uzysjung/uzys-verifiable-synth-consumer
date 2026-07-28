# 시스템 검증 결과 — 2026-07-29

> 전체 파이프라인 실제 CLI 실행 검증. 모든 단계가 합성소비자 기반으로 작동함을 확인.

---

## 검증 환경

- 브랜치: `main` (PR #3 머지 후)
- 데이터: KISDI 2024 미디어패널 (8,682명), NIA 합성모집단 (7,000명)
- LLM: GLM 5.2 (z.ai OpenAI 호환 엔드포인트)
- 카테고리: video (OTT) — 5속성 9수준

## 8단계 검증 결과

### ① CBC 실험 설계

```
uv run uzys generic-survey config/cbc_categories/video.yaml --tasks 8 --seed 42
```

| 항목 | 결과 |
|---|---|
| 태스크 수 | 8개 |
| D-efficiency | 14.10 |
| 파라미터 | 9개 (price + 8 dummy) |

### ② 합성소비자 응답 시뮬레이션

```
uv run uzys generic-simulate ... --respondents 100 --seed 42
```

| 항목 | 결과 |
|---|---|
| 응답 수 | 800 (100명 × 8태스크) |
| 응답 파일 | 14,442 bytes CSV |

### ③ WTP (지불의향액) 추정

```
uv run uzys generic-analyze ...
```

| 속성 | Part-Worth | WTP (원) |
|---|---|---|
| 8K 해상도 | +0.403 | **+3,910** |
| 종합 콘텐츠 | +0.139 | +1,352 |
| 광고 포함 | +0.163 | +1,586 |
| 4회 동시시청 | +0.111 | +1,078 |
| 4K 해상도 | -0.267 | -2,590 |
| 제한광고 | -0.213 | -2,069 |

Log-likelihood: -614.21. 가격 계수 -0.0001 (음수, 통계적 유의).

### ④ 시장 점유율 예측

```
uv run uzys generic-market ... /tmp/verify/products.json
```

| 서비스 | 점유율 |
|---|---|
| 무료광고 (0원) | **75.4%** |
| 경쟁사A (12,000원) | 13.6% |
| 내 서비스 (17,000원) | 10.9% |

> 무료 서비스가 압도. 유료 서비스 진입 시 차별화 필수.

### ⑤ 수익 최대 가격

```
uv run uzys generic-optimize ... --market-size 500000
```

| 가격 | 점유율 | 월 수익 |
|---|---|---|
| 0원 | 38.7% | 0 |
| **12,000원** | **15.5%** | **9.29억** |
| 22,000원 | 6.1% | 6.75억 |

최적 가격 = 12,000원 (시장규모 50만명 기준 월 9.29억).

### ⑥ Mixed Logit (MXL)

```
uv run uzys mxl-estimate ... --random simultaneous_streams_four,content_library_comprehensive --draws 100
```

| 파라미터 | 값 | 타입 |
|---|---|---|
| b_simultaneous_streams_four | +0.112 | mu (random) |
| b_simultaneous_streams_four_s | +0.000 | sigma |
| b_content_library_comprehensive | +0.132 | mu (random) |
| b_content_library_comprehensive_s | **+0.209** | sigma |

> content_library_comprehensive의 sigma=0.209 → "종합 콘텐츠에 대해 소비자 간 의견 분산이 큼". simultaneous_streams_four는 sigma≈0 → "4회 동시시청은 보편적 선호".

수렴: converged. Log-likelihood: -614.15.

### ⑦ KISDI 채택률 검증 (VALIDATED)

```
uv run uzys verify-adoption data/raw/kisdi_media_panel/nia_population.csv
```

| 연령대 | 합성 | KISDI 실제 | 오차 |
|---|---|---|---|
| 10-19 | 96.2% | 96.9% | 0.7pp |
| 20-29 | 98.3% | 98.3% | 0.0pp |
| 30-39 | 98.7% | 99.2% | 0.5pp |
| 40-49 | 98.3% | 97.7% | 0.6pp |
| 50-59 | 96.3% | 95.1% | 1.2pp |
| 60-69 | 86.2% | 89.7% | 3.5pp |
| 70+ | 47.3% | 43.6% | 3.8pp |

**Verdict: PASS (MAE=1.4pp, 기준 3.0pp)**

### ⑧ LLM 정성 분석 (GLM 5.2 실제 호출)

```
generator_mode='openai' (GLM 5.2 via z.ai)
```

| 항목 | 결과 |
|---|---|
| 세그먼트 | 20대 직장인 |
| trial_intent | leaning-against (엔진이 P(signup)=0.223에서 결정) |
| 숫자 유출 | **0건** (5층 방어 통과) |
| 응답 품질 | 한국어 4필드, 구체적 통찰 (구독 피로감, 무료 대체재, 진입 장벽) |

정성 분석 발췌:
> "20대 직장인은 과도한 업무 스케줄과 불규칙한 생활 패턴으로 인해 건강 관리의 어려움을 겪지만, 스스로를 아직 건강 이슈가 시급한 대상으로 인식하지 않는 경향..."
> "이미 유튜브 등 무료 플랫폼에서 방대한 피트니스 콘텐츠를 손쉽게 접할 수 있어, 유료 구독이 주는 한계 효용이 크지 않다고 판단..."

---

## 시스템 능력 요약

| 능력 | 명령 | 신뢰도 | 상태 |
|---|---|---|---|
| 채택률 예측 | `verify-adoption` | **VALIDATED** (MAE 1.4pp) | ✅ |
| 기능별 WTP | `generic-analyze` | EXPLORATORY | ✅ |
| 시장 점유율 | `generic-market` | EXPLORATORY | ✅ |
| 최적 가격 | `generic-optimize` | EXPLORATORY | ✅ |
| 이질적 선호 (MXL) | `mxl-estimate` | EXPLORATORY | ✅ |
| 정성 소비자 반응 | `evaluate-service` (openai mode) | EXPLORATORY | ✅ |
| 숫자 유출 방어 | 5-layer defense | — | ✅ (0건 유출) |

## 현재 한계

1. **CBC WTP/점유율/최적가격은 EXPLORATORY** — 합성소비자 시뮬레이션 기반. 실제 설문 응답(n≥300) 필요.
2. **10개 카테고리로 고정** — 사용자가 자유롭게 질문을 던지는 구조 아님 (PRD + 질문 리스트 인터페이스 구축 필요).
3. **MDIS 가계지출 데이터 미확보** — 소비 지출 패턴 분석 불가.
