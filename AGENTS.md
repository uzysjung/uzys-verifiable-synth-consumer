# uzys-verifiable-synth-consumer — OpenCode Agent Guide

> **Generated from**: `.claude/CLAUDE.md` via TS CLI `src/opencode/transform.ts` (Phase C)
> **OpenCode Version**: 0.x (anomalyco/opencode)
> **Linked SPEC**: `docs/specs/opencode-compat.md`

## Project Context

This file is project-specific context. The universal harness rules (Rule 1–12)
live in the second half of this file. Read both before working in this repo.

## Identity & Purpose

**uzys-verifiable-synth-consumer** is a Python framework that produces
synthetic Korean consumer populations whose statistical fidelity is verifiable,
not asserted. It targets consumer-research and policy analysts who need to
simulate behaviour at scale (market sizing, WTP estimation, channel choice)
when real microdata is gated behind portal auth or 10-business-day reviews.

The project exists to enforce a hard separation: a statistical engine
(synthpop, simPop, biogeme MXL) owns every weight and parameter; an LLM
(pydantic-ai) only emits qualitative explanation that is checked against
the statistics. This invariant is the response to the failure mode documented
in 15 of 18 recent LLM-persona synthetic-responder papers.

## Stack & Commands

- **Language**: Python ≥ 3.12 (biogeme 3.3.3 constraint). Optional R bridge for synthpop/simPop.
- **Package manager**: [`uv`](https://docs.astral.sh/uv/). `uv.lock` committed.
- **Build backend**: hatchling
- **CLI framework**: Typer 0.27 + Rich 15
- **Schema**: Pydantic 2.13 (strict mode), ConfigDict(extra="allow") only for genuinely heterogeneous data
- **Stats**: polars 1.43, scipy/statsmodels/scikit-learn, biogeme 3.3.3 (MXL choice model)
- **R bridge**: rpy2 3.6 (`[rbridge]` extra; requires R + synthpop + simPop installed locally)
- **LLM**: pydantic-ai 2.15 (Pattern 1: post-hoc rationalisation, no numerics)
- **Tests**: pytest 9.1, hypothesis, syrupy, pytest-regressions

Verified commands (every command below exists in `pyproject.toml [tool.poe.tasks]`):

```sh
uv sync --all-extras              # install everything (dev + rbridge + datascience)
uv run poe lint                   # ruff check
uv run poe format                 # ruff format
uv run poe typecheck              # mypy src/ (strict mode)
uv run poe test                   # pytest
uv run poe test-cov               # pytest --cov
uv run uzys research-sources      # inspect data_sources.yaml catalog
uv run uzys download-data         # show ingestion procedures + verify checksums
uv run uzys validate-raw-data     # validate variable harmonization coverage
```

## Architecture & Layout

```
src/uzys_synth_consumer/
├── cli.py                    # Typer entry — 8 subcommands, central _fail()
├── research/     ✅ Phase D 1/8 — config/data_sources.yaml catalog
├── ingestion/    ✅ Phase D 2/8 — procedures + SHA-256 verify
├── harmonization/ ✅ Phase D 3/8 — variable mappings coverage
├── population/   ⏳ Phase D 4/8 — pending real data
├── evaluation/   ⏳ Phase D 5/8 — pending real data
├── decision/     ⏳ Phase D 6/8 — pending real data
├── llm/          ⏳ Phase D 7/8 — pending real data
└── reporting/    ⏳ Phase D 8/8 — pending real data

config/             # YAML configs (single source of truth per layer)
  ├── data_sources.yaml           # 4 Korean source catalog + governance
  ├── ingestion_plan.yaml         # per-source manual procedures
  ├── variable_harmonization.yaml # canonical vars + per-source mappings
  ├── population_targets.yaml     # target marginals
  └── validation_thresholds.yaml  # A7-refined thresholds

data/raw/{source}/  # GITIGNORED — raw microdata never in git
scripts/ingestion/  # bash templates (echo YAML; no duplication)
scripts/checksum/    # sha256sum format docs (no checksums until data exists)
inputs/              # service_brief.example.yaml (OTT example)
docs/                # PRD, DATA_CATALOG, METHODOLOGY, VALIDATION_PROTOCOL, LIMITATIONS
.omo/ulw-research/   # Phase 1 research artifacts (canonical SYNTHESIS.md + 12 digests)
tests/{module}/      # mirrors src/ layout; conftest.py per module
```

**Read first**: `README.md` → `docs/PRD.md` → `docs/METHODOLOGY.md` → `docs/VALIDATION_PROTOCOL.md` → `.omo/ulw-research/20260722-104725/SYNTHESIS.md`

**Data flow**: catalog (research) → procedure+verify (ingestion) → mapping coverage (harmonization) → synthpop/simPop (population) → 10-step validation (evaluation) → MXL+LLM (decision) → HTML/PDF (reporting). Each layer is a separate Pydantic trust boundary; drift fails loud.

**Never hand-edit**: `uv.lock`, `package-lock.json`, `skills-lock.json`, `.claude/.harness-install.json`, `data/raw/*` (gitignored anyway), `.omo/ulw-research/*` (Phase 1 frozen research record).

## Installed Harness Assets

- **Skill**: `.agents/skills/find-skills/SKILL.md` — use when looking for functionality that might exist as an installable skill
- **OpenCode commands** (`.opencode/commands/`):
  - `compaction-handoff.md` — create a checkpoint before context compaction
  - `asis-tobe-decision.md` — present a decision in ASIS/TOBE format for user confirmation
  - `recurrence-prevention.md` — when the same defect recurs, escalate countermeasure
  - `gap-analysis-e2e.md`, `northstar-roadmap.md`, `multi-persona-review.md`, `harness-health-audit.md`, `ultracode-service-audit.md`, `codex-consult.md`, `gemini-consult.md`
- **MCP servers** (`.mcp.json`): context7 (library docs lookup), railway (Railway infra ops)
- **Subagents** (defined in `opencode.json`): reviewer, data-analyst, strategist, code-reviewer, security-reviewer

Universal Rules 1–12 (below) apply to every task; do not restate them in commit messages or PRs.

## Boundaries — Always / Ask First / Never

**Always**:
- Run `uv run poe lint && uv run poe typecheck && uv run poe test` before commit
- Use PEP 593 `Annotated[T, typer.Option(...)]` pattern (Typer 0.27 / Click 8.4+ — B008)
- Use `StrEnum` (not `class X(str, Enum)`) — Python 3.11+ idiom, ruff UP042
- Use `model_validator(mode="after")` for cross-field consistency (no field-order coupling)
- Chain exceptions: `raise CatalogError(...) from FileNotFoundError(...)`
- Add Korean sources cited in YAML comments verbatim (don't paraphrase 통계법 references)
- Commit on a feature branch (never `main`) — Conventional Commits format

**Ask First**:
- Adding any dependency to `pyproject.toml` (lock-file impact)
- Changes to `[tool.mypy]` or `[tool.ruff.lint]` config
- Editing Phase 1 research artifacts under `.omo/ulw-research/`
- Switching a Pydantic model from `extra="forbid"` to `extra="allow"` (trust-boundary change)
- Any new package import in `cli.py` (re-evaluate `_fail` and import ordering)

**Never**:
- Type suppression (`as any`, `# type: ignore` without justification, `@ts-ignore`)
- Empty `except:` or `except Exception: pass`
- Raw microdata in git — `data/raw/`, `data/interim/`, `data/processed/` stay gitignored
- Direct commit to `main` (use feature branch + atomic commits)
- Force-push, amend after push, interactive rebase of shared branches
- Edit protected files (`.env*`, lock files, `.git/` internals, global config dirs)
- Skip `--strict` mode when validating a config that affects downstream modules
- Allow the LLM module (Phase D 7/8) to produce numerics — see `docs/METHODOLOGY.md`

## Verification Gate

The single sequence that proves a change is safe:

```sh
uv run poe lint && uv run poe typecheck && uv run poe test
```

- **Lint**: ruff (E, W, F, I, B, C4, UP, RUF, SIM selected; E501 ignored — formatter handles line length)
- **Typecheck**: mypy strict (`python_version = "3.12"`, no `disallow_untyped_decorators` because pydantic-ai)
- **Test**: pytest with `--strict-markers --tb=short -ra`. Markers: `statistical`, `integration`, `slow`
- **Done bar**: every new code path covered by at least one regression test that would fail if the business logic changed (Rule 9)

**Current baseline** (commit `a11d06a`): 91 tests passing, 16 source files, mypy strict clean.

If a test fails because of an unrelated pre-existing issue, name it in the commit message; do not widen scope by fixing it inline.

## Project Rules

These rules apply to every task in this project unless explicitly overridden.
Bias: caution over speed on non-trivial work. Use judgment on trivial tasks.

## Rule 1 — Think Before Coding
State assumptions explicitly. If uncertain, ask rather than guess.
Present multiple interpretations when ambiguity exists.
Push back when a simpler approach exists.
Stop when confused. Name what's unclear.

## Rule 2 — Simplicity First
Minimum code that solves the problem. Nothing speculative.
No features beyond what was asked. No abstractions for single-use code.
Test: would a senior engineer say this is overcomplicated? If yes, simplify.

## Rule 3 — Surgical Changes
Touch only what you must. Clean up only your own mess.
Don't "improve" adjacent code, comments, or formatting.
Don't refactor what isn't broken. Match existing style.

## Rule 4 — Goal-Driven Execution
Define success criteria. Loop until verified.
Don't follow steps. Define success and iterate.
Strong success criteria let you loop independently.

## Rule 5 — Use the model only for judgment calls
Use me for: classification, drafting, summarization, extraction.
Do NOT use me for: routing, retries, deterministic transforms.
If code can answer, code answers.

## Rule 6 — Token budgets are not advisory
Per-task: 4,000 tokens. Per-session: 30,000 tokens.
If approaching budget, summarize and start fresh.
Surface the breach. Do not silently overrun.

## Rule 7 — Surface conflicts, don't average them
If two patterns contradict, pick one (more recent / more tested).
Explain why. Flag the other for cleanup.
Don't blend conflicting patterns.

## Rule 8 — Read before you write
Before adding code, read exports, immediate callers, shared utilities.
"Looks orthogonal" is dangerous. If unsure why code is structured a way, ask.

## Rule 9 — Tests verify intent, not just behavior
Tests must encode WHY behavior matters, not just WHAT it does.
A test that can't fail when business logic changes is wrong.

## Rule 10 — Checkpoint after every significant step
Summarize what was done, what's verified, what's left.
Don't continue from a state you can't describe back.
If you lose track, stop and restate.

## Rule 11 — Match the codebase's conventions, even if you disagree
Conformance > taste inside the codebase.
If you genuinely think a convention is harmful, surface it. Don't fork silently.

## Rule 12 — Fail loud
"Completed" is wrong if anything was skipped silently.
"Tests pass" is wrong if any were skipped.
Default to surfacing uncertainty, not hiding it.

## Anti-Patterns (Forbidden)
"feels kind of weak intuitively" / "probably won't be used" → speculation
"it's an advanced feature, so low value" → assertion with no criteria
"generally needed" → unverifiable
"in my experience" → unsourced generalization

## When Requesting Decisions or Confirmation
Explain in detail, with the surrounding before/after context, so it's easy to understand.
State the recommended option and the reason for it.
Explain it in a way that can be understood as UI/UX.
Explain it in AS-IS / TO-BE form.
Frame every choice from the user's perspective — the benefit gained vs. the cost incurred — and visualize the trade-off (e.g., a comparison table) instead of leaving it in prose.

## Run Self-Audit on Phase/Task Completion
Acceptance Criteria met [Pass/Fail per item]
Confirm DO NOT CHANGE areas were not modified
Confirm no Non-Goals were violated
Any changes not traceable to the request
Open decisions / follow-up work

## Context Management
autocompact enabled. Consider manual /compact when reaching 50%.
Re-reference SPEC/PRD at the start of every session (Persistent Anchor).
On phase transitions, do a structured state handoff. Keep SPEC/PRD/TODO current.

## Session Start

매 세션 시작 시:
1. `git pull --rebase`
2. `docs/SPEC.md` 및 `docs/specs/*.md` 재참조 (Persistent Anchor)
3. `docs/todo.md` 또는 `docs/plans/*-todo.md` 현재 Phase 확인

위 절차를 세션 시작 시 수행한다.

## Protected Files (DO NOT EDIT)

OpenCode `permission` 설정이 1차 방어. LLM 추가 준수:

- `.env*`
- `**/credentials.json`
- `*.lock`, `package-lock.json`, `pnpm-lock.yaml`, `poetry.lock`, `Cargo.lock`, `uv.lock`
- `.git/` 내부 파일 (커밋 메시지/hook 제외)
- `~/.opencode/`, `~/.codex/`, `~/.claude/` 글로벌 (D16 보호)

보호 영역 이슈 발견 시 **보고만**. 직접 수정 금지.

## Git Policy

- 코드/문서 변경 시 **즉시 commit**. "나중에 한꺼번에" 금지.
- `main` 직접 커밋 금지. feature branch 사용.
- 세션 시작 시 `git pull` 필수.
- Conventional Commits — `<type>: <description>` (feat, fix, refactor, docs, test, chore, perf, ci)

## Agents (subagent)

| Agent | Mode | 역할 |
|-------|------|------|
| reviewer | subagent | 검증 전용 (SOD). 5축 리뷰 |
| data-analyst | subagent | Python / DuckDB / Trino / ML / PySide6 |
| strategist | subagent | 제안서 / DD / PPT / 경쟁분석 / 재무모델 |
| code-reviewer | subagent | 일상적 코드 리뷰 |
| security-reviewer | subagent | OWASP Top 10, 보안 패턴 |

`opencode.json` `agent.<name>.mode = "subagent"` 로 정의.

## Experience Accumulation

- 검증된 learning만 Rules 승격

## Context Management

- SPEC/PRD 매 세션 시작 시 재참조 (Persistent Anchor)
- `instructions` 키 (`opencode.json`)로 `.claude/rules/*.md` glob 자동 merge

---

*이 문서는 자동 생성됨. 수동 편집 시 transform 재실행이 덮어쓸 수 있음. 원본은 `.claude/CLAUDE.md` 또는 `templates/CLAUDE.md`.*
