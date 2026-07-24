"""Service concept card — the qualitative concept-eval artifact.

ConceptCard is the deterministic text replacement for per-agent screenshots.
Each synthetic consumer agent receives a rendered card instead of a bespoke
prompt-image, which keeps the survey instrument reproducible and diffable.
It is the concept-eval analogue of the choice-based-conjoint (CBC) tradeoff
eval — together they form the minimum viable synthetic survey instrument.

The card never produces numerics: ``price_anchor_krw`` is copied verbatim
from the brief, and adoption / WTP estimates remain owned exclusively by
the decision layer (module 6). The LLM module (7) consumes the rendered
text but must not regenerate any of its numeric anchors — see
``docs/METHODOLOGY.md`` § 1 for the LLM numeric-leak invariant.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, assert_never

from pydantic import BaseModel, ConfigDict, Field, model_validator

from uzys_synth_consumer.decision.schema import ServiceBrief

__all__ = [
    "ConceptCardDepth",
    "ServiceConceptCard",
]

# Item-level constraint shared by every list-of-strings field on the card.
# Catches the empty string at parse time; the ``_reject_blank_list_items``
# validator catches whitespace-only strings Pydantic cannot detect here.
_NonBlankStr = Annotated[str, Field(min_length=1)]


class ConceptCardDepth(StrEnum):
    """Render granularity for :meth:`ServiceConceptCard.render`.

    ``skim ⊂ standard ⊂ full``: every line emitted at a shallower depth
    appears verbatim at deeper depths, so the three rendered artifacts are
    comparable by simple string-diff against the same canonical card.
    """

    skim = "skim"
    standard = "standard"
    full = "full"


class ServiceConceptCard(BaseModel):
    """Structured qualitative concept card shown to synthetic agents.

    Replaces per-agent screenshots with a deterministic text artifact whose
    contents are pinned by Pydantic validators. The card carries no choice
    probabilities or WTP figures; only the price anchor (copied from the
    brief) and qualitative descriptors appear in the rendered output.
    """

    model_config = ConfigDict(extra="forbid")

    service_name: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    one_liner: str = Field(..., min_length=10, max_length=120)
    vision: str = Field(..., min_length=20, max_length=500)
    problem_addressed: list[_NonBlankStr] = Field(..., min_length=1, max_length=5)
    differentiators: list[_NonBlankStr] = Field(..., min_length=1, max_length=5)
    korean_alternatives: list[_NonBlankStr] = Field(default_factory=list)
    price_anchor_krw: int = Field(..., ge=0)
    launch_context: str | None = None
    target_segments: list[_NonBlankStr] = Field(default_factory=list)

    @model_validator(mode="after")
    def _reject_blank_list_items(self) -> ServiceConceptCard:
        for field_name, items in (
            ("problem_addressed", self.problem_addressed),
            ("differentiators", self.differentiators),
            ("korean_alternatives", self.korean_alternatives),
            ("target_segments", self.target_segments),
        ):
            for item in items:
                if not item.strip():
                    raise ValueError(
                        f"{field_name} contains an empty or whitespace-only item"
                    )
        return self

    def _render_skim(self) -> str:
        price = f"{self.price_anchor_krw:,}"
        return "\n".join(
            [
                f"[{self.category}] {self.service_name}",
                self.one_liner,
                f"기본 월 {price}원",
            ]
        )

    def _render_standard(self) -> str:
        target = ", ".join(self.target_segments) if self.target_segments else "전체"
        diff_lines = "\n".join(f"- {d}" for d in self.differentiators)
        return "\n".join(
            [
                self._render_skim(),
                "",
                f"비전: {self.vision}",
                f"타겟: {target}",
                "차별점:",
                diff_lines,
            ]
        )

    def _render_full(self) -> str:
        sections: list[str] = []
        problem_lines = "\n".join(f"- {p}" for p in self.problem_addressed)
        sections.append("해결하는 문제:")
        sections.append(problem_lines)
        if self.korean_alternatives:
            alt_lines = "\n".join(f"- {a}" for a in self.korean_alternatives)
            sections.append("기존 대안:")
            sections.append(alt_lines)
        if self.launch_context is not None:
            sections.append(f"런칭: {self.launch_context}")
        return "\n".join([self._render_standard(), "", *sections])

    def render(self, depth: ConceptCardDepth) -> str:
        match depth:
            case ConceptCardDepth.skim:
                return self._render_skim()
            case ConceptCardDepth.standard:
                return self._render_standard()
            case ConceptCardDepth.full:
                return self._render_full()
            case _ as unreachable:
                assert_never(unreachable)

    @classmethod
    def from_brief(
        cls,
        brief: ServiceBrief,
        *,
        one_liner: str,
        vision: str,
        problem_addressed: list[str],
        differentiators: list[str],
        korean_alternatives: list[str] | None = None,
        launch_context: str | None = None,
        target_segments: list[str] | None = None,
    ) -> ServiceConceptCard:
        return cls(
            service_name=brief.service_name,
            category=brief.service_category.value,
            one_liner=one_liner,
            vision=vision,
            problem_addressed=problem_addressed,
            differentiators=differentiators,
            korean_alternatives=list(korean_alternatives or []),
            price_anchor_krw=brief.base_price.monthly_krw,
            launch_context=launch_context,
            target_segments=list(target_segments or []),
        )
