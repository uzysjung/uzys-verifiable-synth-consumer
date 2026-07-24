# Multi-Persona Review — Phase D (2026-07-23)

> 4-persona panel: 통계 방법론 / 코드 품질 / 테스트 품질 / LLM 방어
> 73 raw findings → 23 deduped. Persisted pre-compaction.

## P0 — 즉시 수정 (6건)

| ID | 발견 | 파일:위치 |
|---|---|---|
| F1 | Bivariate "joint TVD"가 실제로는 marginal TVD 평균 — joint distribution 검증 누락, Cramér V 미사용 | `evaluation/report.py:188-195` |
| F2 | 한국어 숫자어(한자어/고유어) regex 전면 우회 — "오만원", "백명", "3분의1" 등이 5-layer defense 통과 | `llm/schema.py:60-82` |
| F3 | population_audit tolerance=0.30이 너무 관대 — P(signup)=0.22에 implied=0.50이어도 PASS (delta=0.28<0.30) | `llm/defense.py:117` |
| F4 | defense 실패가 silent pass-through — run_qualitative_evaluation이 실패 시 raise하지 않음 | `llm/report.py:48-80` |
| F5 | test_stub_response_contains_zero_numeric_leaks가 실제로 _check_numeric_leak 미호출 | `tests/llm/test_generator.py:90-102` |
| F6 | test_population_audit_passes_when_within_tolerance가 tolerance=0.30 약화 정당화 | `tests/llm/test_defense.py:84-90` |

## P1 — 중요 (11건)

| ID | 발견 | 파일:위치 |
|---|---|---|
| F7 | nperms 기본값 불일치 (코드=100, YAML=200) | `metrics.py:160`, `report.py:107` |
| F8 | cramer_v()가 real-vs-synth discrimination만 측정, 단일 df 내 변수 간 연관성 불가 | `evaluation/metrics.py:70-113` |
| F9 | _fail()에 NoReturn 타입 어노테이션 누락 — 23개 unreachable return 산재 | `cli.py:51-54` |
| F10 | R bridge 호출에 예외 처리 없음 — rpy2 예외가 raw traceback 전파 | `population/synthesizer.py:67-85` |
| F11 | estimator/simulator에서 consumer.get("age", 40) silent default — required 변수 누락 시 | `decision/estimator.py:128-132` |
| F12 | Self-comparison validation test가 자명 — TVD=0, S_pMSE≈1은 수학적 보장 | `tests/evaluation/test_report.py:23-40` |
| F13 | estimator price coef 테스트가 단일 seed만 — logit recovery stochasticity 미검증 | `tests/decision/test_estimator.py:49-55` |
| F14 | Step 7 (MULTIVARIATE)가 실제로는 per-variable 1-D energy distance | `evaluation/report.py:217` |
| F15 | Bare decimal bypass — 0.5, sigma=0.05, n=500 등 키워드 없는 숫자 통과 | `llm/schema.py:67-69` |
| F16 | constitutional_critic 패턴 부족 — "majority", "most", "over half" 등 16개 누락 | `llm/defense.py:42-48` |
| F17 | CoVe consistency check가 영어 키워드만 — 한국어 감성어(실망, 별로) 미포함 | `llm/defense.py:73-100` |

## P2 — 개선 제안 (6건)

| ID | 발견 | 파일:위치 |
|---|---|---|
| F18 | 음수 var_wtp를 조용히 0으로 clamp — warning 필요 | `estimator.py:96` |
| F19 | P(signup) ≈ 0.27인데 docstring에 "around 0.30" | `simulator.py:66-80` |
| F20 | dead code: _fail() 이후 unreachable raise typer.Exit | `cli.py:496, 614` |
| F21 | IO error (OSError) catch 누락 | `cli.py:460, 677` |
| F22 | segment iteration에 동일 seed 재사용 | `decision/report.py:74-85` |
| F23 | hypothesis 기반 property test 부재 | `tests/evaluation/test_metrics.py` |

## 추천 수정 순서

1. F2: 한국어 숫자어 regex (korean_number_currency + korean_number_count 패턴 추가)
2. F1: bivariate TVD (실제 joint contingency table TVD 계산)
3. F3+F6: tolerance 0.30 → 0.15
4. F4: defense 실패 시 DefenseLayerError raise
5. F5: test에 실제 _check_numeric_leak 호출
6. F7: nperms 200 통일
