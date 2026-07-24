"""Unit tests for ServiceConceptCard (decision module 6).

Covers construction validation, the three render depths (skim ⊂ standard ⊂
full), and the from_brief factory. Pure unit tests — no statistical markers.

The card is the concept-eval replacement for per-agent screenshots; these
tests pin the validator behaviour and the depth-subset render contract so a
regression that leaks deeper-depth content into a shallower render (or vice
versa) fails loudly.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from uzys_synth_consumer.decision.concept_card import (
    ConceptCardDepth,
    ServiceConceptCard,
)
from uzys_synth_consumer.decision.schema import ServiceBrief


@pytest.fixture
def rich_card() -> ServiceConceptCard:
    """Fully-populated card with realistic Korean OTT content.

    Every optional section (korean_alternatives, launch_context,
    target_segments) is populated so all three render depths are exercised.
    """
    return ServiceConceptCard(
        service_name="K-드라마 스트림",
        category="SVOD",
        one_liner="한국 드라마와 영화를 맞춤 추천하는 구독 서비스입니다.",
        vision="모든 한국인이 취향에 맞는 콘텐츠를 합리적인 가격으로 즐기도록 돕는다.",
        problem_addressed=[
            "기존 OTT의 과도한 구독료 부담",
            "한국 콘텐츠 큐레이션 부족",
        ],
        differentiators=[
            "한국 콘텐츠 90% 이상 큐레이션",
            "광고 없는 단일 요금제",
        ],
        korean_alternatives=["넷플릭스 코리아", "웨이브", "티빙"],
        price_anchor_krw=14900,
        launch_context="2026년 3분기 서비스 런칭 예정",
        target_segments=["2030 여성", "드라마 애호가"],
    )


def test_card_validates_minimal_fields() -> None:
    """Required-only construction succeeds; optionals default correctly."""
    card = ServiceConceptCard(
        service_name="미니멀 OTT",
        category="SVOD",
        one_liner="한국 사용자를 위한 간결한 스트리밍 서비스입니다.",
        vision="합리적인 가격으로 한국 콘텐츠를 널리 보급한다.",
        problem_addressed=["구독료 부담"],
        differentiators=["단일 요금제"],
        price_anchor_krw=9900,
    )
    assert card.korean_alternatives == []
    assert card.launch_context is None
    assert card.target_segments == []


def test_card_rejects_empty_list_items() -> None:
    """Whitespace-only list items raise ValidationError naming the field."""
    with pytest.raises(ValidationError) as exc_info:
        ServiceConceptCard(
            service_name="빈 항목 OTT",
            category="SVOD",
            one_liner="빈 항목을 거부하는 카드의 검증 로직을 테스트합니다.",
            vision="리스트 항목 검증 로직이 빈 문자열을 확실하게 차단한다.",
            problem_addressed=["   "],
            differentiators=["정상 차별점"],
            price_anchor_krw=9900,
        )
    assert "problem_addressed" in str(exc_info.value)


def test_card_rejects_short_vision() -> None:
    """Vision shorter than 20 chars raises ValidationError."""
    with pytest.raises(ValidationError):
        ServiceConceptCard(
            service_name="짧은 비전 OTT",
            category="SVOD",
            one_liner="비전이 너무 짧은 카드를 검증하는 테스트용 서비스입니다.",
            vision="짧은 비전",
            problem_addressed=["문제 정의"],
            differentiators=["차별점"],
            price_anchor_krw=9900,
        )


def test_render_skim_is_shortest(rich_card: ServiceConceptCard) -> None:
    """Skim ≤ 200 chars and exposes only name / one_liner / price."""
    rendered = rich_card.render(ConceptCardDepth.skim)
    assert len(rendered) <= 200
    assert rich_card.service_name in rendered
    assert rich_card.one_liner in rendered
    assert "14,900" in rendered
    assert "비전" not in rendered
    assert "차별점" not in rendered


def test_render_standard_includes_vision_and_differentiators(
    rich_card: ServiceConceptCard,
) -> None:
    """Standard render exposes the vision and differentiators sections."""
    rendered = rich_card.render(ConceptCardDepth.standard)
    assert "비전:" in rendered
    assert "차별점:" in rendered


def test_render_full_includes_all_sections(rich_card: ServiceConceptCard) -> None:
    """Full render exposes problem section and alternatives when populated."""
    rendered = rich_card.render(ConceptCardDepth.full)
    assert "해결하는 문제" in rendered
    assert rich_card.korean_alternatives
    assert "기존 대안" in rendered


def test_render_skim_is_subset_of_standard_content(
    rich_card: ServiceConceptCard,
) -> None:
    """skim ⊂ standard ⊂ full — every shallower line appears verbatim deeper."""
    skim_lines = rich_card.render(ConceptCardDepth.skim).split("\n")
    standard_lines = rich_card.render(ConceptCardDepth.standard).split("\n")
    full_lines = rich_card.render(ConceptCardDepth.full).split("\n")
    assert set(skim_lines).issubset(set(standard_lines))
    assert set(standard_lines).issubset(set(full_lines))


def test_from_brief_inherits_service_name_category_price(
    small_service_brief: ServiceBrief,
) -> None:
    """from_brief propagates name, category (.value), and price anchor."""
    card = ServiceConceptCard.from_brief(
        small_service_brief,
        one_liner="Test OTT를 위한 간결한 한 줄 소개 문장입니다.",
        vision="ServiceBrief에서 이름과 카테고리 그리고 가격을 계승한다.",
        problem_addressed=["테스트용 문제 정의"],
        differentiators=["테스트용 차별점"],
    )
    assert card.service_name == "Test OTT"
    assert card.category == "SVOD"
    assert card.price_anchor_krw == 9900


def test_from_brief_with_minimal_overlay(small_service_brief: ServiceBrief) -> None:
    """from_brief with only required kwargs; optionals default correctly."""
    card = ServiceConceptCard.from_brief(
        small_service_brief,
        one_liner="최소 오버레이만 전달하는 from_brief 호출 테스트입니다.",
        vision="선택 인자의 기본값이 빈 리스트와 None으로 설정되어 있다.",
        problem_addressed=["최소 문제"],
        differentiators=["최소 차별점"],
    )
    assert card.korean_alternatives == []
    assert card.launch_context is None
    assert card.target_segments == []
