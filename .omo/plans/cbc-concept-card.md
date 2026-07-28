# Plan — CBC Concept Card (synthetic survey instrument)

> **Slug**: cbc-concept-card
> **Intent**: clear
> **Review required**: false
> **Status**: ready-for-execution
> **Created**: 2026-07-24
> **Approved**: 2026-07-24

---

## TL;DR (For humans)

Build a two-stage **synthetic survey instrument** that lets the system "show a service → collect feedback → compare against reality" per the user's stated north star.

1. **ConceptCard stage** — a structured text card representing a service, rendered at 3 depths (skim/standard/full) for LLM agents. Replaces per-agent screenshots (cost) with a deterministic text artifact (reproducibility).
2. **CBC stage** — a D-efficient experimental design generating choice tasks with 6 OTT attributes (price, content library, ads, quality, concurrent streams, downloads). Enables quantitative tradeoff measurement once real RP data is collected.

Both modules live under `src/uzys_synth_consumer/decision/`. ConceptCard is the concept-eval analogue; CBC is the tradeoff-eval analogue. Together they form the minimum viable synthetic survey instrument.

---

## Scope

### In scope

- `ServiceConceptCard` schema + `render(depth)` + `from_brief()` classmethod
- 6-attribute Korean OTT CBC: `ServiceProfile`, `CBCChoiceTask`, `CBCDesign`, `CBCDesignConfig`
- D-efficient design generator using `scipy.optimize` with null prior (β=0 → orthogonal main-effects equivalent)
- Example extension to `inputs/service_brief.example.yaml` (vision/differentiators fields)
- Two design docs (`docs/CONCEPT_CARD.md`, `docs/CBC_DESIGN.md`)
- Unit tests for both modules
- Module exports in `decision/__init__.py`

### Out of scope (Must-NOT-Have)

- **Live LLM integration** — `_live_response` in `generator.py` still raises `NotImplementedError`. ConceptCard is the artifact; consuming it in live LLM calls is a separate Phase 3 task.
- **Real RP data collection** — CBC design is the spec + generator. Fielding the survey on Qualtrics/etc. is out of scope (external platform, weeks of work).
- **MXL estimator upgrade** — `fit_binary_logit` in `estimator.py` stays binary logit. Multi-alternative MXL via biogeme requires real conjoint responses first.
- **Pydantic-ai Agent wiring** — ConceptCard output is plain text; building the agent that consumes it is deferred.
- **Blocking / versioned designs** — design fits in one block (10 tasks × 300 respondents).
- **Constraints** (e.g., "FHD cannot pair with 29,900 KRW price") — first cut has no holdout constraints; can add later.
- **Modifications to `ChoiceTask` schema** — existing 2-attribute `ChoiceTask` stays untouched (used by simulator path). CBC introduces new `CBCChoiceTask` parallel schema.
- **Modifications to `NORTH_STAR.md`** — the north star document is referenced but not edited.

---

## Verification strategy

**Test-first for schemas, property-based for design properties:**

- Schema validation: every pydantic field constraint tested (min/max length, value in levels, no empty list items)
- `render(depth)` snapshots: assert each depth produces structurally distinct output; skim ⊂ standard ⊂ full
- `from_brief()` round-trip: build from `ServiceBrief`, verify all fields populated correctly
- D-efficient design properties:
  - Level balance: each attribute level appears in roughly equal proportion across all profiles (±15% tolerance)
  - No duplicate profiles within a single choice task
  - No choice task where all 3 profiles share the same attribute value (within-task orthogonality)
  - D-efficiency > 0 (information matrix non-singular)
  - Determinism: same seed produces identical design

**Agent-executed QA per todo** — no human verification needed:

- Each todo runs `uv run poe lint && uv run poe typecheck && uv run poe test` as the QA gate before commit
- Specific test invocations named per todo (e.g., `uv run pytest tests/decision/test_concept_card.py -v`)

**TDD ordering**: schemas and validators first → tests for them → then implementations → then design docs.

---

## Execution strategy

- **Single worker session** via `/start-work`. Plan is sized for one continuous execution (~3-5 hours of work).
- **Atomic commits per todo** — each todo is one Conventional Commit. Branch: `feat/cbc-concept-card`.
- **Commit message format**: `feat(decision): <todo summary>` for new modules, `docs(decision): <summary>` for design docs.
- **Verification gate before every commit**: `uv run poe lint && uv run poe typecheck && uv run poe test` must be green.
- **No new dependencies** — `scipy.optimize` already in project (used in `evaluation/metrics.py`).

---

## Todos

### ConceptCard module

- [x] 1. Create `src/uzys_synth_consumer/decision/concept_card.py` with ConceptCardDepth enum + ServiceConceptCard schema + render(depth) + from_brief()
  - **Refs**: `src/uzys_synth_consumer/decision/schema.py` (ServiceBrief), `inputs/service_brief.example.yaml`
  - **Acceptance**:
    - `ConceptCardDepth` is a `StrEnum` with values `skim`, `standard`, `full`
    - `ServiceConceptCard` has fields: `service_name`, `category`, `one_liner` (10-120 chars), `vision` (20-500 chars), `problem_addressed` (1-5 items), `differentiators` (1-5 items), `korean_alternatives` (0+ items), `price_anchor_krw` (≥0), `launch_context` (optional), `target_segments` (0+ items)
    - `model_validator(mode="after")` rejects empty/whitespace-only list items
    - `from_brief(brief, *, one_liner, vision, problem_addressed, differentiators, ...)` classmethod builds card from `ServiceBrief` + qualitative overlay; uses `brief.base_price.monthly_krw` for `price_anchor_krw`
    - `render(depth)` returns plain Korean-friendly text (no markdown fences):
      - SKIM: `[카테고리] 이름 / 한 줄 요약 / 기본 월 가격` (~100 chars)
      - STANDARD: SKIM + `비전: ...` + `타겟: ...` + `차별점:\n- ...` (~600 chars)
      - FULL: STANDARD + `해결하는 문제:\n- ...` + `기존 대안: ...` + `런칭: ...` (~1200 chars)
    - ConfigDict(extra="forbid") on the model
  - **QA**: `uv run poe lint && uv run poe typecheck` clean on the new file (no test yet — todo 2 adds tests)
  - **Commit**: `feat(decision): add ServiceConceptCard schema with multi-depth rendering`

- [x] 2. Create `tests/decision/test_concept_card.py` covering schema validation + 3-depth rendering + from_brief round-trip
  - **Refs**: `tests/decision/conftest.py` (existing fixtures), `inputs/service_brief.example.yaml`
  - **Acceptance** (test cases):
    - `test_card_validates_minimal_fields` — schema with only required fields passes
    - `test_card_rejects_empty_list_items` — `problem_addressed=[""]` raises `ValidationError`
    - `test_card_rejects_short_vision` — vision < 20 chars raises
    - `test_render_skim_is_shortest` — output ≤ 200 chars, contains only service_name + one_liner + price
    - `test_render_standard_includes_vision_and_differentiators` — output contains "비전:" and "차별점:"
    - `test_render_full_includes_all_sections` — output contains "해결하는 문제" and (when populated) "기존 대안"
    - `test_render_skim_is_subset_of_standard_content` — every line in skim appears in standard
    - `test_from_brief_inherits_service_name_category_price` — card built from `ServiceBrief` carries identity + price; qualitative fields from kwargs
    - `test_from_brief_with_minimal_overlay` — only required kwargs (one_liner, vision, problem_addressed, differentiators) succeeds
  - **QA**: `uv run pytest tests/decision/test_concept_card.py -v` all pass; `uv run poe lint && uv run poe typecheck` clean
  - **Commit**: `test(decision): cover ServiceConceptCard schema, 3-depth rendering, from_brief`

- [x] 3. Extend `inputs/service_brief.example.yaml` with vision/differentiators/pain_points example fields
  - **Refs**: existing file (137 lines, Korean OTT example)
  - **Acceptance**:
    - Add a new top-level section `concept_card_overlay:` with `one_liner`, `vision`, `problem_addressed` (list), `differentiators` (list), `launch_context`
    - Content matches the existing OTT example narrative (한국 드라마 우선 추천 + 자녀 프로필 분리 + 통합 관리)
    - YAML stays valid (`python -c "import yaml; yaml.safe_load(open('inputs/service_brief.example.yaml'))"`)
    - Existing fields unchanged — purely additive
  - **QA**: `uv run python -c "import yaml; d = yaml.safe_load(open('inputs/service_brief.example.yaml')); assert 'concept_card_overlay' in d; print('ok')"`
  - **Commit**: `docs(inputs): add concept_card_overlay example fields to service_brief.example.yaml`

- [x] 4. Write `docs/CONCEPT_CARD.md` documenting design intent, render depths, CBC integration
  - **Refs**: `docs/NORTH_STAR.md` (north star citation), `docs/METHODOLOGY.md` (existing methodology), `docs/PRD.md`
  - **Acceptance** (sections):
    - "왜 필요한가" — north star quote + failure mode without ConceptCard (LLM gets only price/features → platitudes)
    - "ServiceConceptCard 구조" — field-by-field table with Korean example
    - "3-depth 렌더링" — when to use skim/standard/full (segment-based decision rule)
    - "CBC 통합" — how ConceptCard and CBC compose (concept eval + tradeoff eval)
    - "한계" — what ConceptCard does NOT do (no live LLM yet, no screenshots, no personalization per agent)
  - **QA**: markdown renders cleanly; cross-references to NORTH_STAR.md and CBC_DESIGN.md are valid paths
  - **Commit**: `docs(decision): write CONCEPT_CARD.md — design intent and integration with CBC`

### CBC module

- [x] 5. Create `src/uzys_synth_consumer/decision/cbc.py` with attribute enums + ServiceProfile + CBCChoiceTask + CBCDesign + CBCDesignConfig + D-efficient generator
  - **Refs**: `src/uzys_synth_consumer/decision/schema.py` (existing ChoiceTask for contrast), `scipy.optimize` (already in pyproject)
  - **Acceptance**:
    - Enums: `ContentLibrary` (korean_drama_variety, hollywood_movies, sports_exclusive, comprehensive), `Ads` (none, pre_show_only, standard), `VideoQuality` (fhd, uhd_4k_hdr), `ConcurrentStreams` (one, two, four), `OfflineDownload` (yes, no)
    - Module constant: `PRICE_LEVELS_KRW = (5500, 9900, 14900, 19900, 24900, 29900)`
    - `ServiceProfile` schema: `monthly_price_krw` (must be in `PRICE_LEVELS_KRW` via field_validator), `content_library`, `ads`, `video_quality`, `concurrent_streams`, `offline_download`. ConfigDict(extra="forbid")
    - `CBCChoiceTask` schema: `task_id: str`, `profiles: list[ServiceProfile]` (min_length=3, max_length=3, exactly 3 alternatives). ConfigDict(extra="forbid")
    - `CBCDesignConfig` schema: `n_tasks_per_respondent: int = 10`, `n_profiles_per_task: int = 3`, `n_planned_respondents: int = 300`, `random_seed: int = 42`, `n_optimization_restarts: int = 10`. ConfigDict(extra="forbid")
    - `CBCDesign` schema: `design_id: str`, `tasks: list[CBCChoiceTask]` (min_length=1), `config: CBCDesignConfig`, `d_efficiency: float`, `prior_assumption: str = "null_prior_beta_zero"`. ConfigDict(extra="forbid")
    - `generate_cbc_design(config: CBCDesignConfig | None = None) -> CBCDesign`:
      - Encodes attributes as dummy variables (drop reference level per attribute; 14 params total)
      - Generates full factorial candidate set (576 profiles)
      - Random initial design: `config.n_tasks_per_respondent` × `config.n_profiles_per_task` profiles sampled from candidate set
      - Coordinate-descent optimization: for each profile slot in design, try swapping with each candidate, keep swap if it improves D-efficiency (det of Fisher information matrix ^(1/p))
      - Null prior β=0 → all alternatives equally likely → Fisher info reduces to within-set variance of x-vectors
      - Runs `config.n_optimization_restarts` random restarts, returns best design
      - Reproducible with `config.random_seed`
    - Helper `_compute_fisher_information(tasks: list[CBCChoiceTask]) -> np.ndarray`: 14×14 information matrix under null prior
    - Helper `_compute_d_efficiency(info_matrix: np.ndarray) -> float`: det^(1/p), returns 0.0 if matrix is singular
  - **QA**: `uv run poe lint && uv run poe typecheck` clean; module importable (`python -c "from uzys_synth_consumer.decision.cbc import generate_cbc_design; d = generate_cbc_design(); print(len(d.tasks), d.d_efficiency)"` runs without error and produces 10 tasks)
  - **Commit**: `feat(decision): add CBC module — 6-attribute Korean OTT profiles + D-efficient design generator`

- [x] 6. Create `tests/decision/test_cbc.py` covering design properties + D-efficiency bounds + determinism
  - **Refs**: `src/uzys_synth_consumer/decision/cbc.py`
  - **Acceptance** (test cases):
    - `test_service_profile_rejects_price_not_in_levels` — `monthly_price_krw=7000` raises `ValidationError`
    - `test_choice_task_requires_exactly_three_profiles` — 2 or 4 profiles raises
    - `test_generate_design_returns_requested_task_count` — `generate_cbc_design().tasks` has length 10 (default)
    - `test_design_is_deterministic_with_same_seed` — two calls with same seed produce identical `tasks`
    - `test_design_differs_with_different_seed` — seed=42 vs seed=99 produce different `tasks`
    - `test_no_duplicate_profiles_within_task` — for every task, the 3 profiles are pairwise distinct
    - `test_level_balance_within_tolerance` — for each attribute, count of each level across all profiles is within ±15% of the expected equal-share count (e.g., price has 6 levels × 30 profiles = expected 5 each; tolerance 4.25-5.75)
    - `test_within_task_attribute_variation` — for every task and every attribute, the 3 profiles do NOT all share the same level (catches "all 3 profiles FHD" degenerate tasks)
    - `test_d_efficiency_is_positive` — `generate_cbc_design().d_efficiency > 0` (Fisher information non-singular)
    - `test_design_config_respects_overrides` — `generate_cbc_design(CBCDesignConfig(n_tasks_per_respondent=8))` produces 8 tasks
  - **QA**: `uv run pytest tests/decision/test_cbc.py -v` all pass; full `uv run poe test` stays green
  - **Commit**: `test(decision): cover CBC design properties — level balance, no-dup, D-efficiency, determinism`

- [x] 7. Write `docs/CBC_DESIGN.md` documenting attribute rationale, methodology, fielding, limitations
  - **Refs**: `docs/METHODOLOGY.md`, `docs/VALIDATION_PROTOCOL.md`, Orme 2010, Louviere/Flynn/Marley 2015
  - **Acceptance** (sections):
    - "왜 CBC인가" — escape from simulator-circular WTP per NORTH_STAR; real RP path
    - "속성-수준 근거" — table mapping each attribute+level to a real Korean OTT service (Netflix/wavve/Tving/Disney+/Coupang Play)
    - "실험설계 방법론" — D-efficient with null prior; coordinate-descent algorithm; 576-candidate full factorial; 10 restarts
    - "샘플 크기 근거" — Orme 2010 rule: 50n × max(level_count) → ~300 respondents
    - "Fielding 지침" — recommended platform (Qualtrics/etc.), blocking (none needed), randomization, attention checks
    - "한계" — null prior gives orthogonal main-effects only (no interactions); constraints not yet implemented; fielding is external
  - **QA**: markdown renders cleanly; cross-references to NORTH_STAR and CONCEPT_CARD valid
  - **Commit**: `docs(decision): write CBC_DESIGN.md — attribute rationale, D-efficient methodology, fielding guide`

### Module exports

- [x] 8. Update `src/uzys_synth_consumer/decision/__init__.py` to export ConceptCard + CBC symbols
  - **Refs**: existing `__init__.py` (55 lines)
  - **Acceptance**:
    - Add imports from `concept_card`: `ConceptCardDepth`, `ServiceConceptCard`
    - Add imports from `cbc`: `CBCChoiceTask`, `CBCDesign`, `CBCDesignConfig`, `ContentLibrary`, `Ads`, `VideoQuality`, `ConcurrentStreams`, `OfflineDownload`, `ServiceProfile`, `PRICE_LEVELS_KRW`, `generate_cbc_design`
    - Extend `__all__` with all new symbols, sorted alphabetically per existing convention
    - Existing exports unchanged
  - **QA**: `uv run python -c "from uzys_synth_consumer.decision import ServiceConceptCard, generate_cbc_design; print('ok')"` succeeds; `uv run poe lint && uv run poe typecheck` clean
  - **Commit**: `refactor(decision): export ConceptCard and CBC symbols from decision.__init__`

---

## Final verification wave

- [x] F1. Plan compliance audit
  - Every todo row is column-zero `- [ ] N. <title>`; final verifiers are `- [ ] F<number>. <title>`; no prose heading or bullet counted as a task; all 8 implementation todos and 4 final verifiers present.

- [x] F2. Code quality review
  - `uv run poe lint` → All checks passed
  - `uv run poe typecheck` → Success: no issues in 47 source files (was 45; +2 new: concept_card.py, cbc.py)
  - `uv run poe test` → all passing (target: 280+ tests; was 267 baseline, +13 estimated from new test files)

- [x] F3. Real manual QA
  - `uv run python -c "from uzys_synth_consumer.decision import ServiceConceptCard, generate_cbc_design; d = generate_cbc_design(); print(f'{len(d.tasks)} tasks, D-eff={d.d_efficiency:.4f}')"` produces sensible output (10 tasks, D-efficiency > 0)
  - Inspect one generated `CBCChoiceTask` — confirm 3 distinct profiles with realistic attribute combinations
  - Read `docs/CONCEPT_CARD.md` and `docs/CBC_DESIGN.md` end-to-end; confirm they're decision-useful

- [x] F4. Scope fidelity
  - Must-NOT-Have items all unviolated: no live LLM integration; no real RP data collection; no MXL upgrade; no ChoiceTask modification; no NORTH_STAR.md edit; no new dependencies added (scipy already present).

---

## Commit strategy

- Branch: `feat/cbc-concept-card` from `feat/initial-scaffold`
- 8 atomic commits, one per implementation todo (in order 1-8)
- Commit message format: `<type>(decision): <summary>` per existing convention
- Final merge: squash or rebase per user preference (deferred until PR creation)

---

## Success criteria

**Must reach** before plan complete:

1. ✅ All 8 implementation todos committed
2. ✅ All 4 final verifiers pass
3. ✅ `generate_cbc_design()` produces 10 tasks of 3 distinct Korean-OTT-realistic profiles each
4. ✅ `ServiceConceptCard.render()` produces structurally distinct skim/standard/full output
5. ✅ D-efficiency > 0 (information matrix non-singular) for default config
6. ✅ Level balance within ±15% for every attribute
7. ✅ Test count: 267 → 280+ (13+ new regression tests)
8. ✅ Two design docs (`CONCEPT_CARD.md`, `CBC_DESIGN.md`) written and cross-referenced

**Stretches** (not required, noted for visibility):

- If D-efficiency optimization is slow (>5s for default config), profile and add early-stopping
- If full factorial (576) is too large for coordinate descent, switch to L36 fractional factorial candidate set

---

## Reference snippets for the executor

- **ServiceBrief canonical fields**: `src/uzys_synth_consumer/decision/schema.py:103-118` (service_name, service_category, base_price, feature_count, description, target_segments)
- **PricePoint.effective_monthly_krw property**: `src/uzys_synth_consumer/decision/schema.py:71-76`
- **Existing ChoiceTask (to leave UNCHANGED)**: `src/uzys_synth_consumer/decision/schema.py:121-129`
- **Existing StrEnum pattern**: `src/uzys_synth_consumer/decision/schema.py:32-58`
- **Existing ConfigDict(extra="forbid") pattern**: every model in `decision/schema.py`
- **scipy already imported in project**: `src/uzys_synth_consumer/evaluation/metrics.py:20` (`from scipy import stats`)
- **Test conftest pattern**: `tests/decision/conftest.py` (fixtures for small_population, small_service_brief)
- **Korean OTT service_brief canonical input**: `inputs/service_brief.example.yaml` (137 lines, the single example)
