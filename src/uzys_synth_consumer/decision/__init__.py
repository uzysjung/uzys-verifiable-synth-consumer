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
from uzys_synth_consumer.decision.cbc_estimator import (
    CBCEstimationResult,
    PriceOptimizationResult,
    fit_cbc_mnl,
    optimize_price,
    simulate_market_share,
)
from uzys_synth_consumer.decision.cbc_heterogeneous import (
    CONSUMER_COVARIATE_NAMES,
    HeterogeneousCBCConfig,
    extract_covariates,
    simulate_heterogeneous_cbc_responses,
)
from uzys_synth_consumer.decision.cbc_response import (
    CBC_COEF_NAMES,
    RESPONSE_CSV_COLUMNS,
    CBCResponse,
    CBCResponseSet,
    CBCResponseSimulatorConfig,
    read_responses_csv,
    read_responses_json,
    responses_to_csv,
    responses_to_json,
    simulate_cbc_responses,
    write_responses_csv,
    write_responses_json,
)
from uzys_synth_consumer.decision.cbc_verification import (
    VerificationResult,
    verify_responses,
)
from uzys_synth_consumer.decision.concept_card import (
    ConceptCardDepth,
    ServiceConceptCard,
)
from uzys_synth_consumer.decision.display import render_decision_report
from uzys_synth_consumer.decision.estimator import EstimationResult, fit_binary_logit
from uzys_synth_consumer.decision.kisdi_calibration import (
    DOMAIN_REGISTRY,
    CalibratedCoefficients,
    calibrate_all_domains,
    calibrate_from_kisdi,
)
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
from uzys_synth_consumer.decision.verify_adoption import (
    AdoptionVerificationResult,
    verify_adoption,
)

__all__ = [
    "BEHAVIORAL_VAR_NAMES",
    "CBC_COEF_NAMES",
    "CONSUMER_COVARIATE_NAMES",
    "CSV_COLUMNS",
    "DOMAIN_REGISTRY",
    "PRICE_LEVELS_KRW",
    "RESPONSE_CSV_COLUMNS",
    "AdoptionOutcome",
    "AdoptionVerificationResult",
    "Ads",
    "BillingCycle",
    "BriefError",
    "CBCChoiceTask",
    "CBCDesign",
    "CBCDesignConfig",
    "CBCEstimationResult",
    "CBCResponse",
    "CBCResponseSet",
    "CBCResponseSimulatorConfig",
    "CalibratedCoefficients",
    "ChoiceSimulatorConfig",
    "ChoiceTask",
    "ConceptCardDepth",
    "ConcurrentStreams",
    "ContentLibrary",
    "DecisionLayerPrediction",
    "DecisionReport",
    "EstimationResult",
    "EvidenceProvenance",
    "HeterogeneousCBCConfig",
    "OfflineDownload",
    "PriceOptimizationResult",
    "PricePoint",
    "SegmentFilter",
    "ServiceBrief",
    "ServiceCategory",
    "ServiceConceptCard",
    "ServiceProfile",
    "VerificationResult",
    "VideoQuality",
    "calibrate_all_domains",
    "calibrate_from_kisdi",
    "design_to_csv",
    "design_to_json",
    "encode_behavioral",
    "extract_covariates",
    "fit_binary_logit",
    "fit_cbc_mnl",
    "generate_cbc_design",
    "load_service_brief",
    "optimize_price",
    "read_responses_csv",
    "read_responses_json",
    "render_decision_report",
    "responses_to_csv",
    "responses_to_json",
    "run_evaluation",
    "simulate_adoption",
    "simulate_cbc_responses",
    "simulate_choice_tasks",
    "simulate_heterogeneous_cbc_responses",
    "simulate_market_share",
    "verify_adoption",
    "verify_responses",
    "write_design_csv",
    "write_design_json",
    "write_responses_csv",
    "write_responses_json",
]
