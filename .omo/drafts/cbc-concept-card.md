# Plan Draft — cbc-concept-card

> **Status**: draft
> **Intent**: clear
> **Review required**: false
> **Slug**: cbc-concept-card
> **Created**: 2026-07-24

## User request

> "나는 어떤 서비스를 보여주고 서베이 피드백을 받을 수 있어야 하고, 이것이 실제와 차이가 굉장히 작아야 해. 이걸 기준으로 뭐든 의사결정하면 된다."
> "서비스를 보여준다의 정의가 여러 개일 수 있겠지. 일단은 agent 전체에게 서비스 스크린샷을 보여주는 것은 비용이 많이 들테니 서비스의 의도나 방향성 문서로 해도 좋을 것 같고. 세련된 방식으로 너가 방법을 마련해봐."

## Decisions captured in interview

- **CBC price levels**: 5,500 / 9,900 / 14,900 / 19,900 / 24,900 / 29,900 KRW (6 levels; includes premium tier)
- **CBC design algorithm**: D-efficient via `scipy.optimize` with null prior (β=0 → orthogonal main-effects equivalent)
- **"Show service" representation**: text-based `ServiceConceptCard` (no per-agent screenshots); multi-depth rendering (skim / standard / full)
- **CBC attributes**: 6 — monthly price, content library, ads, video quality, concurrent streams, offline download
- **Sample size**: 300 respondents (Orme 2010 rule of thumb; defensible default)
- **Tasks per respondent**: 10 (standard CBC practice; defensible default)
- **Alternatives per task**: 3 service profiles + "none" option

## Approach

Two coherent modules that together form a "synthetic survey instrument":

1. **ConceptCard** (concept eval stage) — rich text representation of a service, rendered from `ServiceBrief` for LLM consumption at three depths
2. **CBC** (tradeoff eval stage) — D-efficient experimental design generating choice tasks with 6-attribute service profiles

Both are needed for the north star: ConceptCard gives LLM the context to form substantive qualitative feedback; CBC gives the quantitative tradeoff measurement. Neither alone produces a "small gap from reality" survey.

## Approval gate

- **Status**: awaiting-approval
- **Next workflow action**: after user approval, scaffold plan to `.omo/plans/cbc-concept-card.md`, append task batches, then user runs `/start-work`.

## Open question ledgers

(none — all forks resolved)

## Reference snippets

- `src/uzys_synth_consumer/decision/schema.py` — `ServiceBrief`, `ChoiceTask` (existing)
- `src/uzys_synth_consumer/decision/simulator.py` — `_DEFAULT_UTILITY`, `ChoiceSimulatorConfig`
- `inputs/service_brief.example.yaml` — Korean OTT brief with realistic features + alternatives
- `docs/NORTH_STAR.md` — north star and Phase 3 checklist
