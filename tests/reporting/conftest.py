"""Shared fixtures for reporting tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest


@pytest.fixture
def tmp_validation_json(tmp_path: Path) -> Path:
    data = {
        "overall_status": "INSUFFICIENT_EVIDENCE",
        "real_n": 7000,
        "synthetic_n": 7000,
        "design_effect": 1.245,
        "n_eff": 5621.1,
        "schema_version": "0.1.0",
        "steps": [
            {"step_id": "step_0_preflight", "status": "passed", "metrics": [], "notes": None},
            {"step_id": "step_4_univariate", "status": "passed", "metrics": [], "notes": None},
            {"step_id": "step_6_propensity", "status": "passed", "metrics": [], "notes": None},
        ],
    }
    p = tmp_path / "validation.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


@pytest.fixture
def tmp_decision_json(tmp_path: Path) -> Path:
    data = {
        "service_name": "Test OTT",
        "base_price_krw": 9900.0,
        "overall_provenance": "exploratory",
        "simulator_seed": 42,
        "schema_version": "0.1.0",
        "predictions": [
            {
                "segment_label": "all_consumers",
                "n_consumers": 7000,
                "p_signup": 0.223,
                "p_paid_given_signup": 0.394,
                "p_paid": 0.0879,
                "wtp_point_krw": 6240,
                "wtp_ci_lower_krw": 4000,
                "wtp_ci_upper_krw": 8500,
                "brier_score": 0.167,
                "log_loss": 0.48,
                "model_name": "binary_logit_mvp",
                "model_version": "statsmodels-0.14",
                "model_provenance": "exploratory",
            }
        ],
    }
    p = tmp_path / "decision.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


@pytest.fixture
def tmp_qualitative_json(tmp_path: Path) -> Path:
    data = {
        "service_name": "Test OTT",
        "generator_mode": "stub",
        "defense_layers_applied": [
            "regex_schema_validator", "constitutional_critic",
            "cove_consistency", "population_audit",
        ],
        "schema_version": "0.1.0",
        "responses": [
            {
                "segment_label": "all_consumers",
                "comprehension": "The service is a streaming platform for Korean consumers who enjoy media.",
                "problem_relevance": "Fragmented subscriptions are a familiar frustration.",
                "perceived_value": "Unified management and curated discovery appear genuinely useful.",
                "trial_intent": "neutral",
                "qualitative_reason": "This segment shows ambivalence about the value proposition overall.",
            }
        ],
    }
    p = tmp_path / "qualitative.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p
