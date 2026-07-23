"""YAML loader for service briefs.

Mirrors the loader pattern used by the research/ingestion/harmonization
modules so the codebase has one canonical way to surface config drift.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import ValidationError

from uzys_synth_consumer.decision.schema import BillingCycle, PricePoint, ServiceBrief

__all__ = ["BriefError", "load_service_brief"]


class BriefError(RuntimeError):
    """Raised when a service brief YAML cannot be loaded or fails validation."""


def load_service_brief(
    path: Path,
    *,
    base_price_field: str = "price_and_plan",
) -> ServiceBrief:
    """Load a service_brief YAML and validate it.

    The example brief stores price tiers under ``price_and_plan.base_plan``
    rather than the schema's ``base_price`` field; this loader translates
    the public YAML shape into the canonical ServiceBrief schema.
    """
    if not path.exists():
        raise BriefError(f"Service brief not found: {path}") from FileNotFoundError(path)

    try:
        raw_text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise BriefError(f"Unable to read service brief {path}: {exc}") from exc

    try:
        raw_data = yaml.safe_load(raw_text)
    except yaml.YAMLError as exc:
        raise BriefError(f"YAML parse error in {path}: {exc}") from exc

    if not isinstance(raw_data, dict):
        raise BriefError(
            f"Service brief root must be a mapping, got {type(raw_data).__name__}"
        )

    raw_data = _normalize_raw_brief(raw_data, base_price_field=base_price_field)

    try:
        return ServiceBrief.model_validate(raw_data)
    except ValidationError as exc:
        raise BriefError(f"Schema validation failed for {path}:\n{exc}") from exc


def _normalize_raw_brief(
    raw: dict[str, object], *, base_price_field: str
) -> dict[str, object]:
    """Translate public YAML shape into the canonical ServiceBrief schema."""
    if "base_price" in raw:
        return raw

    plan_block = raw.get(base_price_field)
    if not isinstance(plan_block, dict):
        raise BriefError(
            f"Service brief must have either 'base_price' or "
            f"'{base_price_field}.base_plan' with monthly_krw"
        )

    base_plan = plan_block.get("base_plan")
    if not isinstance(base_plan, dict):
        raise BriefError(
            f"'{base_price_field}.base_plan' must be a mapping with monthly_krw"
        )

    monthly = base_plan.get("monthly_krw")
    if not isinstance(monthly, int) or monthly < 0:
        raise BriefError(
            f"'{base_price_field}.base_plan.monthly_krw' must be a non-negative int"
        )

    raw = dict(raw)
    raw["base_price"] = PricePoint(
        name=str(base_plan.get("name", "base")),
        monthly_krw=int(monthly),
        billing_cycle=BillingCycle(str(base_plan.get("billing_cycle", "monthly"))),
        trial_days=int(base_plan.get("trial_days", 0)),
    ).model_dump()
    return raw
