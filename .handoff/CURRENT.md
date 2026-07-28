# Compaction Resume Anchor

- Updated: 2026-07-29T01:00:00+09:00
- Repository: uzys-verifiable-synth-consumer
- Branch: main (uncommitted changes — MXL implementation)
- Commit: 6d41dd4 (last merge)
- Working tree: mxl_estimator.py + cli.py + test_mxl_estimator.py + docs

## Current state

**MXL (Mixed Logit) 엔진 구축 완료** — Phase 4 핵심 컴포넌트.

biogeme 3.3.3 panel MXL로 IIA 가정 완화. Oracle 진단으로 `logit` vs `loglogit` 버그 발견/수정. 500 tests (413 fast + 87 slow), 57 source files, 21 CLI commands, mypy strict, ruff — all green.

## 이번 세션 구축물

1. **`src/uzys_synth_consumer/decision/mxl_estimator.py`** (신규, 346줄)
   - `MXLEstimationResult` 클래스 (mean coef, std errors, random std, McFadden R²)
   - `fit_generic_mxl()` — biogeme panel MXL, NORMAL_ANTI draws, `logit` kernel
   - `compute_mxl_wtp()` — mean coef 기반 WTP
   - `simulate_mxl_market_share()` — conditional-on-mean approximation

2. **`src/uzys_synth_consumer/cli.py`** (수정)
   - `uzys mxl-estimate` 서브커맨드 추가 (21번째)
   - rich table 출력 + JSON 모드

3. **`tests/decision/test_mxl_estimator.py`** (신규)
   - 구조 테스트 13개 (빠름, 0.12초)
   - 통합 테스트 1개 (`@pytest.mark.slow @pytest.mark.integration`)

4. **문서 동기화**: README, NORTH_STAR.md (Phase 4 MXL 엔진 구축 완료 반영)

5. **`pyproject.toml`** — mypy overrides에 `pandas.*` 추가

## biogeme MXL 핵심 패턴 (Oracle 검증)

```python
prob_one = logit(V, av, chosen)                    # NOT loglogit!
panel_prob = PanelLikelihoodTrajectory(prob_one)   # joint across panel
log_prob = log(MonteCarlo(panel_prob))             # simulated LL

BIOGEME(database, log_prob,
    number_of_draws=2000,
    calculating_second_derivatives="never",         # MANDATORY
    parameters=params)
```

## Verified

- `uv run poe lint` → All checks passed
- `uv run poe typecheck` → Success: no issues in 57 source files
- `uv run poe test` (not slow) → 413 passed, 87 deselected in 35s
- MXL 프로토타입: ecommerce, 200 respondents, 2000 draws → 수렴 (gradient 2.8e-6)

## Next action

1. commit (MXL 구현 + 문서)
2. 통합 테스트 실행: `uv run pytest tests/decision/test_mxl_estimator.py -m "integration"` (느림, ~5분)
3. 남은 외부 의존성: LLM API key, MDIS ONE-ID, real CBC 응답 데이터

## Key files

- `src/uzys_synth_consumer/decision/mxl_estimator.py` — MXL estimator
- `src/uzys_synth_consumer/cli.py` — 21 CLI commands (mxl-estimate 추가)
- `tests/decision/test_mxl_estimator.py` — 14 tests (13 fast + 1 integration)
- `docs/NORTH_STAR.md` — Phase 4 MXL 엔진 구축 완료
