"""Story-first, deterministic solo-piano composition.

``beat`` is nominal score time in quarter notes.  ``grid_time`` is the time in
seconds produced by the piece-wide tempo map before a performer's small onset
displacement; ``start`` is the performed time.  The distinction makes rubato
inspectable without reducing it to independent jitter.
"""

from __future__ import annotations

from typing import Any

from .harmony import Harmony as _Harmony
from .form import allocate_arch as _allocate_story
from ._score_finalization import (
    release_wide_left_hand_spans,
)
from ._composition_pipeline import (
    CompositionRequest,
    resolve_composition,
    _alternative_story_plan,
    _arrangement_for_seed,
    _chord_pcs,
    _form,
    _nearest,
    _normalise_tonic,
    _story_plan,
)
from ._phrase_realization import PhraseRealizationPlan, plan_phrase_realization


MINOR = (0, 2, 3, 5, 7, 8, 10)
NAMES = ("i", "ii°", "III", "iv", "V", "VI", "VII")

# Compatibility seam for journey preparation and older characterization tests.
# The implementation is privately owned by ``_score_finalization``.
_release_wide_left_hand_spans = release_wide_left_hand_spans



def compose(seed: int, bars: int = 48, tonic: int | None = None, style: str | None = None,
            coherence: float = 0.7, customization: dict | None = None, meter: str = "4/4",
            blueprint: str | None = None, mode: str | None = None,
            harmonic_behavior: str | None = None, recent_behaviors=()) -> dict[str, Any]:
    """Compose a seeded, tonally coherent piano story as JSON-serializable data."""

    composition_plan = resolve_composition(CompositionRequest(
        seed=seed,
        bars=bars,
        tonic=tonic,
        style=style,
        coherence=coherence,
        customization=customization,
        meter=meter,
        blueprint=blueprint,
        mode=mode,
        harmonic_behavior=harmonic_behavior,
        recent_behaviors=tuple(recent_behaviors),
    ))
    plan = [dict(item) for item in composition_plan.plan]
    phrase_groups: dict[str, list[dict[str, Any]]] = {}
    for item in plan:
        phrase_groups.setdefault(item["phrase"], []).append(item)
    phrase_plan = plan_phrase_realization(
        plan=plan,
        phrase_groups=phrase_groups,
        theme=dict(composition_plan.theme),
        profile=composition_plan.profile,
        recalls=composition_plan.recalls,
        harmonies=composition_plan.harmonies,
        tonic_pc=composition_plan.tonic_pc,
        scale=composition_plan.scale,
        total_source_beats=composition_plan.total_source_beats,
        bars=composition_plan.bars,
        seed=composition_plan.seed,
    )
    from ._score_realization import realize_score
    return realize_score(
        composition_plan,
        phrase_plan,
        coherence=coherence,
        recent_behaviors=recent_behaviors,
        release_adapter=_release_wide_left_hand_spans,
    )
