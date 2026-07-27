"""Decision module (Phase D, module 6/8).

Owns the numeric choice-model layer: P(signup), P(paid), WTP, CIs. The LLM
module (7) is forbidden from producing any of these — see
docs/METHODOLOGY.md § 1 for the hard separation contract.

Current state: MVP binary logit via statsmodels. Multi-alternative MXL via
biogeme is the documented upgrade path (A9 § B) once conjoint-style data
is acquired. The choice simulator provides deterministic-but-noisy
ground truth so the estimator can be regression-tested.
"""

from uzys_synth_consumer.decision.behavioral import BEHAVIORAL_VAR_NAMES, encode_behavioral
from uzys_synth_consumer.decision.cbc import (
    PRICE_LEVELS_KRW,
    Ads,
    CBCChoiceTask,
    CBCDesign,
    CBCDesignConfig,
    ConcurrentStreams,
    ContentLibrary,
    OfflineDownload,
    ServiceProfile,
    VideoQuality,
    generate_cbc_design,
)
from uzys_synth_consumer.decision.concept_card import (
    ConceptCardDepth,
    ServiceConceptCard,
)
from uzys_synth_consumer.decision.display import render_decision_report
from uzys_synth_consumer.decision.estimator import EstimationResult, fit_binary_logit
from uzys_synth_consumer.decision.loader import BriefError, load_service_brief
from uzys_synth_consumer.decision.report import run_evaluation
from uzys_synth_consumer.decision.schema import (
    AdoptionOutcome,
    BillingCycle,
    ChoiceTask,
    DecisionLayerPrediction,
    DecisionReport,
    EvidenceProvenance,
    PricePoint,
    SegmentFilter,
    ServiceBrief,
    ServiceCategory,
)
from uzys_synth_consumer.decision.simulator import (
    ChoiceSimulatorConfig,
    simulate_adoption,
    simulate_choice_tasks,
)
from uzys_synth_consumer.decision.survey_export import (
    CSV_COLUMNS,
    design_to_csv,
    design_to_json,
    write_design_csv,
    write_design_json,
)

__all__ = [
    "BEHAVIORAL_VAR_NAMES",
    "CSV_COLUMNS",
    "PRICE_LEVELS_KRW",
    "AdoptionOutcome",
    "Ads",
    "BillingCycle",
    "BriefError",
    "CBCChoiceTask",
    "CBCDesign",
    "CBCDesignConfig",
    "ChoiceSimulatorConfig",
    "ChoiceTask",
    "ConceptCardDepth",
    "ConcurrentStreams",
    "ContentLibrary",
    "DecisionLayerPrediction",
    "DecisionReport",
    "EstimationResult",
    "EvidenceProvenance",
    "OfflineDownload",
    "PricePoint",
    "SegmentFilter",
    "ServiceBrief",
    "ServiceCategory",
    "ServiceConceptCard",
    "ServiceProfile",
    "VideoQuality",
    "design_to_csv",
    "design_to_json",
    "encode_behavioral",
    "fit_binary_logit",
    "generate_cbc_design",
    "load_service_brief",
    "render_decision_report",
    "run_evaluation",
    "simulate_adoption",
    "simulate_choice_tasks",
    "write_design_csv",
    "write_design_json",
]
