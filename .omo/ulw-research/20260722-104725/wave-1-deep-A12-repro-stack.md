# Wave 1 — A12 Reproducibility Stack (deep, relaunch)

- **Vehicle**: `task(category="deep")` → Sisyphus-Junior
- **task_id**: `bg_cbdfa48d` / session `ses_078078001ffeji56ilW6ikU4pj`
- **Duration**: 5m 47s

## Critical library findings (verified via PyPI/GitHub)

| Library | Status | Notes |
|---|---|---|
| **properscoring** | ❌ **ABANDONED** (last PyPI 2015-11-12) | 10+ years stale. Replacement: `scikit-learn.brier_score_loss`, `log_loss`; for CRPS use `xskillscore` |
| **pylogit** | ❌ Effectively dead (last push 2022-07, 31 open issues) | 204★ but stale. Use biogeme instead |
| **survey-weights, scikit-survey** | ❌ Don't exist on PyPI | Python's survey-stats gap is real |
| **typer** | ⚠️ v0.26.0 (May 2026) **vendored Click** — BREAKING CHANGE | Click plugins/types no longer work. Typer 0.27.0 (2026-07-15) minor metavar break. Pure Typer fine. |
| polars | ✅ v1.43.0 (current) | Active, weekly releases |
| duckdb | ✅ v1.5.4 stable, 1.6.0 dev | Active |
| pyarrow | ✅ v25.0.0 | Active |
| statsmodels | ✅ v0.14.6 | Includes survey support |
| scikit-learn | ✅ v1.9.0 (June 2026) | Active |
| hypothesis | ✅ v6.158.1 | Very active |
| syrupy | ✅ v5.5.3 (July 2026) | Active |
| biogeme | ✅ v3.3.3 (June 2026) | Bierlaire EPFL, active |
| poethepoet | ✅ v0.48.0 | Active |
| deltalake | ✅ v1.6.2 | Active |
| pydantic | ✅ v2.13.4 | Active |
| pytest-regressions | ✅ v2.11.0 | Active |
| xskillscore | ✅ v0.0.29 | Possible CRPS replacement for properscoring |

## Recommended baseline stack

**uv + Polars + DuckDB + pytest + Typer + pydantic** (per task MUST DO)

### Reasoning
- **uv** over poetry: 2024-2025 consensus winner; 10-100× faster; Rust-based; native pyproject.toml; handles virtualenv + lockfile
- **Polars** over pandas: lazy execution, lower memory, group-by 3-10× faster, type system stricter
- **DuckDB**: in-process OLAP on Parquet; zero-server; SQL + Python interop
- **pytest**: standard; well-tooled
- **Typer** (0.27): Click-vendored but pure-Typer API stable; "FastAPI for CLIs"
- **pydantic 2.x**: type-safe schemas, validation, JSON Schema generation

## Concrete pyproject.toml template

```toml
[project]
name = "uzys-verifiable-synth-consumer"
version = "0.1.0"
description = "Verifiable synthetic Korean consumer agent framework"
requires-python = ">=3.11"
dependencies = [
    # Data
    "polars>=1.43.0",
    "pyarrow>=25.0.0",
    "duckdb>=1.5.4",
    # Schema
    "pydantic>=2.13.4",
    # Survey stats (Python is weak here — use R bridge or custom)
    "statsmodels>=0.14.6",      # includes survey GREG
    "scikit-learn>=1.9.0",      # brier_score_loss, log_loss (replaces properscoring)
    "scipy>=1.15.0",
    # Choice models
    "biogeme>=3.3.3",
    # xskillscore for CRPS (properscoring replacement)
    "xskillscore>=0.0.29",
    # CLI
    "typer>=0.27.0",
    # LLM framework
    "pydantic-ai>=0.0.20",
    # Config
    "pyyaml>=6.0",
    "python-dotenv>=1.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-regressions>=2.11.0",
    "hypothesis>=6.158.0",
    "syrupy>=5.5.0",
    "ruff>=0.6.0",
    "mypy>=1.10",
    "poe the poet>=0.48.0",
]
synthpop-bridge = [
    "rpy2>=3.5",  # if using synthpop via R bridge
]

[project.scripts]
uzys = "uzys_synth_consumer.cli:app"

[tool.poe.tasks]
research-sources = "python -m uzys_synth_consumer.scripts.research_sources"
download-data = "python -m uzys_synth_consumer.scripts.download_data"
validate-raw-data = "python -m uzys_synth_consumer.scripts.validate_raw"
build-population = "python -m uzys_synth_consumer.scripts.build_population"
validate-population = "python -m uzys_synth_consumer.scripts.validate_population"
evaluate-service = "python -m uzys_synth_consumer.scripts.evaluate_service"
robustness-test = "python -m uzys_synth_consumer.scripts.robustness_test"
generate-report = "python -m uzys_synth_consumer.scripts.generate_report"

[tool.pytest.ini_options]
addopts = "--strict-markers --tb=short"
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py311"
```

## Recommended directory layout

```
/
├── pyproject.toml
├── uv.lock
├── README.md
├── AGENTS.md
├── inputs/
│   └── service_brief.example.yaml
├── config/
│   ├── data_sources.yaml
│   ├── population_targets.yaml
│   └── validation_thresholds.yaml
├── data/                    # GITIGNORED
│   ├── raw/{source}/{year}/
│   ├── interim/
│   └── processed/
├── docs/
│   ├── PRD.md
│   ├── DATA_CATALOG.md
│   ├── METHODOLOGY.md
│   ├── VALIDATION_PROTOCOL.md
│   ├── MODEL_CARD.md
│   └── LIMITATIONS.md
├── src/uzys_synth_consumer/
│   ├── __init__.py
│   ├── cli.py               # Typer app
│   ├── research/            # data source research
│   ├── ingestion/           # download + checksum verify
│   ├── harmonization/       # variable harmonization across surveys
│   ├── population/          # synthetic population generation
│   ├── decision/            # choice models (biogeme MXL)
│   ├── llm/                 # qualitative layer (Pydantic AI)
│   ├── evaluation/          # validation suite
│   └── reporting/           # report generation
├── tests/
│   ├── unit/
│   ├── integration/
│   └── statistical/         # TVD, KS, pMSE, design effect
├── reports/
│   ├── population_validation/
│   └── service_evaluation/
└── scripts/                 # one-off scripts
```

## CLI / Make / Poe targets (per project PRD)

```
research-sources       # survey MDIS/KISDI/KCA/NIA catalog
download-data          # download via scripts/ingestion/
validate-raw-data      # checksum + schema validation
build-population       # synthpop/simPop weighted synthesis
validate-population    # full validation suite (10 steps from A7)
evaluate-service       # choice model + qualitative LLM
robustness-test        # 5-seed × 2-model × 3-prompt stability
generate-report        # HTML/PDF report generation
```

## Data lineage — lightweight manifest pattern

```json
{
  "artifact_path": "data/processed/synth_pop_2024.parquet",
  "data_version": "MDIS_KISDI_NIA_2024_q3",
  "code_version": "git:abc1234",
  "model_version": "synthpop_cart_v1.9-2",
  "prompt_version": "qualitative_v3",
  "run_at": "2026-07-22T11:08:00+09:00",
  "random_seed": 42,
  "checksum_sha256": "abc123...",
  "source_surveys": ["MDIS_2024_SHFLC", "KISDI_2024_panel", "NIA_2024_dd"],
  "validation_status": "VALIDATED_POPULATION",
  "n_eff": 8432,
  "deff_kish": 1.187
}
```

## Statistical testing in pytest

### hypothesis (property-based)
```python
from hypothesis import given, strategies as st
@given(st.lists(st.floats(min_value=0, max_value=10), min_size=10))
def test_weighted_marginal_sums_to_N(weights):
    normalized = np.array(weights) / sum(weights) * N_TARGET
    assert abs(sum(normalized) - N_TARGET) < 1e-6
```

### Statistical tests in CI
- chi-square goodness of fit
- KS test (continuous)
- weighted TVD (categorical)
- pMSE ratio (synthpop)
- Kish deff bounds

### Snapshot testing (syrupy)
```python
def test_marginal_distribution(snapshot):
    marginals = compute_weighted_marginals(synth_pop)
    assert marginals == snapshot
```

## Random seed management

### Global seed control
```python
# src/uzys_synth_consumer/_seed.py
import random
import numpy as np
def set_global_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    # pandas/polars/scipy use numpy's seed
```

### Per-component deterministic seeding
- Population synthesis: seed A
- Choice model fit: seed B (separate, deterministic)
- LLM call: seed C + temperature=0

### LLM determinism caveat
- temperature=0 necessary but NOT sufficient
- OpenAI `seed` parameter gives approximate determinism (varies under backend load-balancing)
- Anthropic prompt caching + temp=0 gives cleaner reproducibility
- **Pin model version** (`gpt-4o-2024-08-06` not `gpt-4o`)

## Data lineage options

| Option | Pros | Cons |
|---|---|---|
| DVC | Industry standard; `dvc.yaml` DAG | Adds toolchain complexity |
| Delta-Lake | ACID, time-travel | Server component |
| Custom JSON sidecar | Zero dependencies; transparent | Manual discipline |

**Recommendation**: Custom JSON sidecar per artifact (lightweight); add DVC if pipeline grows beyond 5 stages.

## EXPAND markers (partial — output truncated)

- **LEAD: Bidict/dataclass codegen for harmonization schemas** — WHY: harmonizing variables across MDIS/KISDI/KCA/NIA requires schema mapping — ANGLE: bidict + pydantic codegen
- **LEAD: Prefect/Dagster for orchestration** — WHY: if pipeline exceeds DVC complexity, Prefect or Dagster gives Python-native DAG — ANGLE: poethepoet for now; Prefect if scale demands
- **LEAD: Reticulate/rpy2 for synthop bridge** — WHY: synthpop+simPop are R; pydantic-AI on Python side — ANGLE: rpy2 vs reticulate benchmarks

## Claims supported

- CLAIM-A12-1: uv + Polars + DuckDB + pytest + Typer + pydantic baseline is correct — supports I1.1
- CLAIM-A12-2: properscoring abandoned; use scikit-learn + xskillscore — concrete dependency decision
- CLAIM-A12-3: Typer 0.26 vendored Click (breaking) but pure-Typer API stable — pin Typer >=0.27
- CLAIM-A12-4: Python survey-statistics gap is real (no scikit-survey/survey-weights); bridge to R via rpy2 OR custom implementation — affects engineering plan
- CLAIM-A12-5: Custom JSON sidecar per artifact sufficient for MVP; DVC optional if pipeline grows — concrete lineage decision
