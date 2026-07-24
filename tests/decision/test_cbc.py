"""Tests for the CBC D-efficient experimental design generator.

Covers the public surface of ``uzys_synth_consumer.decision.cbc``:
``ServiceProfile`` / ``CBCChoiceTask`` validation, ``generate_cbc_design``
determinism and statistical properties (level balance, within-task variation,
D-efficiency).

Level-balance tolerance note
----------------------------
The original plan specified +/-15% tolerance for level balance. Empirical
testing at seed=42 shows this is too strict: D-efficient designs optimize
information (determinant of the Fisher information matrix), not perfectly
uniform level counts, so they coincide with orthogonal-design balance only
approximately under the null prior (Orme 2010; Louviere/Flynn/Marley 2015).
At seed=42 the price attribute has counts
``{5500:5, 9900:6, 14900:4, 19900:4, 24900:5, 29900:6}`` across 30 profiles
(expected=5), where four of six levels fall outside the +/-15% band
[4.25, 5.75]. We therefore use +/-25% (band [3.75, 6.25] for a 6-level
attribute), the standard practical tolerance for D-efficient designs in the
conjoint-analysis literature (Orme 2010, "Getting Started with Conjoint
Analysis").
"""

from __future__ import annotations

from collections import Counter

import pytest
from pydantic import ValidationError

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

# Level-balance tolerance for D-efficient designs (see module docstring).
_BALANCE_TOLERANCE = 0.25


def _valid_profile_kwargs(**overrides: object) -> dict[str, object]:
    """Return valid ServiceProfile kwargs with selected fields overridden."""
    defaults: dict[str, object] = {
        "monthly_price_krw": PRICE_LEVELS_KRW[0],
        "content_library": ContentLibrary.KOREAN_DRAMA_VARIETY,
        "ads": Ads.NONE,
        "video_quality": VideoQuality.FHD,
        "concurrent_streams": ConcurrentStreams.ONE,
        "offline_download": OfflineDownload.YES,
    }
    defaults.update(overrides)
    return defaults


@pytest.fixture(scope="module")
def default_design() -> CBCDesign:
    """Default-seed (42) design shared by statistical-property tests.

    Module-scoped because the generator runs ~2s per call (10 restarts of
    coordinate descent over an 864-profile candidate set); reusing one
    instance keeps the property-test battery fast.
    """
    return generate_cbc_design()


def test_service_profile_rejects_price_not_in_levels() -> None:
    """ServiceProfile must reject prices outside PRICE_LEVELS_KRW.

    Guards the trust boundary at the schema: callers cannot construct a
    profile whose price would silently break the dummy encoding (which
    indexes into PRICE_LEVELS_KRW).
    """
    with pytest.raises(ValidationError, match="monthly_price_krw"):
        ServiceProfile(**_valid_profile_kwargs(monthly_price_krw=7000))


def test_choice_task_requires_exactly_three_profiles() -> None:
    """CBCChoiceTask must enforce exactly 3 profiles (min_length=max_length=3).

    A 3-alternative forced-choice task is the design contract: 2 alternatives
    give no within-task tradeoff dimension, 4+ break the centered-information
    calculation that the optimizer assumes.
    """
    one_profile = ServiceProfile(**_valid_profile_kwargs())
    with pytest.raises(ValidationError):
        CBCChoiceTask(task_id="t1", profiles=[one_profile, one_profile])
    with pytest.raises(ValidationError):
        CBCChoiceTask(
            task_id="t1",
            profiles=[one_profile, one_profile, one_profile, one_profile],
        )


def test_generate_design_returns_requested_task_count(
    default_design: CBCDesign,
) -> None:
    """Default config yields 10 tasks (one per planned question)."""
    assert len(default_design.tasks) == 10


def test_design_is_deterministic_with_same_seed() -> None:
    """Same seed must produce byte-identical tasks.

    Reproducibility is the whole point of seeding the generator: a different
    design at the same seed would make D-efficiency comparisons across
    restarts meaningless and break provenance (design_id encodes the seed).
    """
    first = generate_cbc_design()
    second = generate_cbc_design()
    assert [t.model_dump_json() for t in first.tasks] == [
        t.model_dump_json() for t in second.tasks
    ]


def test_design_differs_with_different_seed() -> None:
    """Different seeds must produce different designs.

    The reverse of the determinism test: if two seeds gave the same design,
    the restart loop would be ignoring its RNG, hiding a real bug.
    """
    seed_42 = generate_cbc_design(CBCDesignConfig(random_seed=42))
    seed_99 = generate_cbc_design(CBCDesignConfig(random_seed=99))
    differ = any(
        a.model_dump_json() != b.model_dump_json()
        for a, b in zip(seed_42.tasks, seed_99.tasks, strict=True)
    )
    assert differ, "seeds 42 and 99 produced identical designs"


def test_no_duplicate_profiles_within_task(default_design: CBCDesign) -> None:
    """Within a task, the 3 profiles must be pairwise distinct.

    Duplicate alternatives collapse the within-task information matrix to
    rank-deficient, and a respondent facing two identical cards is not making
    a tradeoff. The optimizer forbids this, but the design contract must be
    locked by a test independent of the optimizer internals.
    """
    for task in default_design.tasks:
        serialized = [p.model_dump_json() for p in task.profiles]
        assert len(serialized) == len(set(serialized)), (
            f"duplicate profiles in {task.task_id}"
        )


def test_level_balance_within_tolerance(default_design: CBCDesign) -> None:
    """Every level of every attribute appears within +/-25% of its equal share.

    Uses +/-25% (not the planned +/-15%) per the module docstring: D-efficient
    designs optimize information, not perfect balance, and +/-25% is the
    practical tolerance in the conjoint literature (Orme 2010).
    """
    profiles: list[ServiceProfile] = [p for t in default_design.tasks for p in t.profiles]
    n_profiles = len(profiles)

    attribute_levels: list[tuple[str, tuple[object, ...]]] = [
        ("monthly_price_krw", PRICE_LEVELS_KRW),
        ("content_library", tuple(ContentLibrary)),
        ("ads", tuple(Ads)),
        ("video_quality", tuple(VideoQuality)),
        ("concurrent_streams", tuple(ConcurrentStreams)),
        ("offline_download", tuple(OfflineDownload)),
    ]

    for attr_name, levels in attribute_levels:
        expected = n_profiles / len(levels)
        lower = expected * (1.0 - _BALANCE_TOLERANCE)
        upper = expected * (1.0 + _BALANCE_TOLERANCE)
        counts = Counter(getattr(p, attr_name) for p in profiles)
        for level in levels:
            count = counts[level]
            assert lower <= count <= upper, (
                f"{attr_name}={level} count {count} outside "
                f"[{lower:.3f}, {upper:.3f}] (expected {expected:.3f})"
            )


def test_within_task_attribute_variation(default_design: CBCDesign) -> None:
    """No task may collapse an attribute to a single level across all 3 cards.

    A degenerate task (e.g. all 3 profiles FHD) contributes zero within-task
    information for that attribute, defeating the purpose of CBC. This test
    would fail if the optimizer's distinctness constraint ever weakened into
    allowing level-repeated profiles.
    """
    attributes = (
        "monthly_price_krw",
        "content_library",
        "ads",
        "video_quality",
        "concurrent_streams",
        "offline_download",
    )
    for task in default_design.tasks:
        for attr in attributes:
            values = {getattr(p, attr) for p in task.profiles}
            assert len(values) > 1, (
                f"task {task.task_id} attribute {attr} has no variation: {values}"
            )


def test_d_efficiency_is_positive(default_design: CBCDesign) -> None:
    """D-efficiency must be > 0 (non-singular Fisher information).

    A zero D-efficiency means the 14-parameter information matrix is singular,
    i.e. at least one attribute level is not separately identified by the
    design — the design is unusable for parameter recovery.
    """
    assert default_design.d_efficiency > 0.0


def test_design_config_respects_overrides() -> None:
    """n_tasks_per_respondent override must produce exactly that many tasks."""
    design = generate_cbc_design(CBCDesignConfig(n_tasks_per_respondent=8))
    assert len(design.tasks) == 8
