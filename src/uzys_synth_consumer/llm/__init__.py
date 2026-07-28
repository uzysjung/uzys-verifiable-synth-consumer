"""LLM qualitative layer (Phase D, module 7/8).

Owns the post-hoc qualitative explanation that is checked against the
statistical engine's numeric output. The LLM NEVER produces numerics —
this invariant is enforced by 5 defense layers (regex, schema, critic,
CoVe, population audit). See docs/METHODOLOGY.md § 4.

Current state: stub mode only (no LLM API key required). The stub
returns deterministic responses that exercise all 5 defense layers.
Live mode (pydantic-ai Agent) is the documented upgrade path.
"""

from uzys_synth_consumer.llm.defense import (
    DefenseFailureError,
    DefenseLayerResult,
    DefenseResult,
    audit_population_distribution,
    constitutional_critic_check,
    cove_consistency_check,
    run_all_defenses,
)
from uzys_synth_consumer.llm.display import render_qualitative_report
from uzys_synth_consumer.llm.generator import (
    GeneratorModeError,
    generate_qualitative_response,
    resolve_generator_mode,
)
from uzys_synth_consumer.llm.report import LLMReportBundle, run_qualitative_evaluation
from uzys_synth_consumer.llm.schema import (
    NUMERIC_LEAK_PATTERNS,
    NumericLeakError,
    QualitativeReport,
    QualitativeResponse,
    TrialIntent,
)

__all__ = [
    "NUMERIC_LEAK_PATTERNS",
    "DefenseFailureError",
    "DefenseLayerResult",
    "DefenseResult",
    "GeneratorModeError",
    "LLMReportBundle",
    "NumericLeakError",
    "QualitativeReport",
    "QualitativeResponse",
    "TrialIntent",
    "audit_population_distribution",
    "constitutional_critic_check",
    "cove_consistency_check",
    "generate_qualitative_response",
    "render_qualitative_report",
    "resolve_generator_mode",
    "run_all_defenses",
    "run_qualitative_evaluation",
]
