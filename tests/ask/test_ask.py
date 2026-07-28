"""Tests for the ask module (question-driven pipeline)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from uzys_synth_consumer.ask import (
    AnswerResult,
    AskError,
    QuestionItem,
    QuestionType,
    ServicePRD,
    answer_questions,
)

VALID_PRD = {
    "service_name": "TestService",
    "category": "video",
    "category_yaml": "config/cbc_categories/video.yaml",
    "price_krw": 17000,
    "description": "A test video streaming service",
    "features": ["4K", "4 streams"],
}


def _make_question(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "id": "q1",
        "type": "wtp",
        "text": "What is the WTP for each feature?",
    }
    base.update(overrides)
    return base


class TestServicePRDSchema:
    def test_valid_prd(self) -> None:
        prd = ServicePRD(**VALID_PRD)
        assert prd.service_name == "TestService"
        assert prd.price_krw == 17000

    def test_rejects_negative_price(self) -> None:
        data = dict(VALID_PRD, price_krw=-100)
        with pytest.raises(ValidationError):
            ServicePRD(**data)

    def test_rejects_missing_category(self) -> None:
        data = dict(VALID_PRD)
        del data["category"]
        with pytest.raises(ValidationError):
            ServicePRD(**data)


class TestQuestionItemSchema:
    def test_valid_question(self) -> None:
        q = QuestionItem(**_make_question())
        assert q.type == QuestionType.WTP

    def test_all_question_types_accepted(self) -> None:
        for qt in QuestionType:
            q = QuestionItem(**_make_question(type=qt.value))
            assert q.type == qt

    def test_rejects_short_text(self) -> None:
        with pytest.raises(ValidationError):
            QuestionItem(**_make_question(text="hi"))


class TestAnswerQuestionsEndToEnd:
    """End-to-end: PRD + questions → structured answers via real CBC engine."""

    @pytest.mark.slow
    def test_full_pipeline_video_category(self) -> None:
        prd = ServicePRD(**VALID_PRD)
        questions = [
            QuestionItem(**_make_question(
                id="q1", type="wtp", text="What is the WTP?",
            )),
            QuestionItem(**_make_question(
                id="q2", type="feature_importance",
                text="Which features matter most?",
            )),
            QuestionItem(**_make_question(
                id="q3", type="feature_compare",
                text="8K vs 4 streams?",
                features=["max_resolution_8k", "simultaneous_streams_four"],
            )),
            QuestionItem(**_make_question(
                id="q4", type="price_sensitivity",
                text="Price elasticity at different points?",
                price_points=[0, 12000, 22000],
                focal_product={
                    "max_resolution": "4k",
                    "simultaneous_streams": "four",
                    "content_library": "comprehensive",
                    "ad_model": "ad_free",
                },
            )),
            QuestionItem(**_make_question(
                id="q5", type="market_share",
                text="Market share vs competitors?",
                products=[
                    {"name": "Premium", "monthly_fee_krw": 22000,
                     "max_resolution": "4k", "simultaneous_streams": "four",
                     "content_library": "comprehensive", "ad_model": "ad_free"},
                    {"name": "Free", "monthly_fee_krw": 0,
                     "max_resolution": "1080p", "simultaneous_streams": "one",
                     "content_library": "korean_only", "ad_model": "ad_supported"},
                ],
            )),
            QuestionItem(**_make_question(
                id="q6", type="optimal_price",
                text="Optimal price for revenue?",
                focal_product={
                    "monthly_fee_krw": 17000, "max_resolution": "4k",
                    "simultaneous_streams": "four",
                    "content_library": "comprehensive", "ad_model": "ad_free",
                },
                products=[
                    {"name": "Comp", "monthly_fee_krw": 12000,
                     "max_resolution": "1080p", "simultaneous_streams": "two",
                     "content_library": "korean_only", "ad_model": "ad_free"},
                ],
            )),
            QuestionItem(**_make_question(
                id="q7", type="adoption_rate",
                text="What is the adoption rate?",
            )),
        ]

        report = answer_questions(prd, questions, n_respondents=50, seed=42)

        assert report.service_name == "TestService"
        assert report.n_questions == 7
        assert len(report.answers) == 7

        for ans in report.answers:
            assert isinstance(ans, AnswerResult)
            assert len(ans.answer) > 0
            assert ans.provenance in ("VALIDATED", "EXPLORATORY")

    @pytest.mark.slow
    def test_wtp_answer_contains_krw_values(self) -> None:
        prd = ServicePRD(**VALID_PRD)
        questions = [QuestionItem(**_make_question(type="wtp", text="What is the WTP?"))]
        report = answer_questions(prd, questions, n_respondents=30, seed=42)
        ans = report.answers[0]
        assert "원" in ans.answer
        assert len(ans.detail) > 0

    @pytest.mark.slow
    def test_feature_compare_returns_ranking(self) -> None:
        prd = ServicePRD(**VALID_PRD)
        questions = [
            QuestionItem(**_make_question(
                type="feature_compare",
                text="8K vs 4 streams comparison?",
                features=["max_resolution_8k", "simultaneous_streams_four"],
            )),
        ]
        report = answer_questions(prd, questions, n_respondents=30, seed=42)
        ans = report.answers[0]
        assert "vs" in ans.answer
        assert len(ans.detail) == 2

    def test_adoption_rate_is_validated(self) -> None:
        prd = ServicePRD(**VALID_PRD)
        questions = [
            QuestionItem(**_make_question(
                id="q", type="adoption_rate", text="What is the adoption rate by age?",
            )),
        ]
        report = answer_questions(prd, questions, n_respondents=10, seed=42)
        assert report.answers[0].provenance == "VALIDATED"
        assert len(report.answers[0].answer) > 10

    def test_missing_yaml_raises_error(self) -> None:
        prd = ServicePRD(
            service_name="X",
            category="none",
            category_yaml="nonexistent.yaml",
            price_krw=1000,
        )
        questions = [QuestionItem(**_make_question(type="wtp", text="What is the WTP?"))]
        with pytest.raises(AskError, match="not found"):
            answer_questions(prd, questions, n_respondents=10)
