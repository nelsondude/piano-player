"""High-level musical narratives, separate from realization style.

A blueprint controls large-scale recurrence, harmonic pacing, texture travel,
and the kind of ending earned by the piece.  It deliberately contains no
melody, voicing, articulation, or instrument policy.
"""

from __future__ import annotations

import random
from typing import Any


BLUEPRINTS = {
    "developmental_arch": {
        "form": "question-development-apex-return-coda",
        "recurrence": "transformed return after a single developmental climb",
        "harmonic_pacing": "expanding phrases and dominant preparation",
        "accompaniment_policy": "accumulate activity toward one apex",
        "register_density_trajectory": "restrained-rise-crest-release",
        "payoff_strategy": "single earned apex followed by changed return",
    },
    "refrain": {
        "form": "A-B-A-C-A-coda",
        "recurrence": "three literal refrain entries separated by contrasting episodes",
        "harmonic_pacing": "stable refrain, mobile episodes, tonic close",
        "accompaniment_policy": "reset at each refrain and intensify episodes locally",
        "register_density_trajectory": "three local waves without a global apex",
        "payoff_strategy": "recognition through the final refrain",
    },
    "ground": {
        "form": "repeating four-bar ground with variations and subtraction",
        "recurrence": "fixed four-bar harmonic cycle",
        "harmonic_pacing": "one chord per bar in an invariant ground",
        "accompaniment_policy": "continuous variation above an unchanged bass cycle",
        "register_density_trajectory": "additive middle followed by subtractive ending",
        "payoff_strategy": "the ground remains after upper layers fall away",
    },
}


def resolve_blueprint(seed: int, requested: str | None) -> str:
    """Resolve an override without consuming the composition RNG stream."""
    if requested is None:
        return "developmental_arch"
    if requested == "auto":
        return random.Random(f"blueprint:{seed}").choices(
            tuple(BLUEPRINTS), weights=(4, 2, 2), k=1)[0]
    if not isinstance(requested, str) or requested not in BLUEPRINTS:
        raise ValueError(f"Unknown blueprint {requested!r}; choose " + ", ".join(BLUEPRINTS))
    return requested


def section_plan(name: str, bars: int) -> list[dict[str, Any]]:
    """Return public section identity plus compatible realization roles."""
    if name == "refrain":
        labels = ("refrain-a1", "episode-b", "refrain-a2", "episode-c", "refrain-a3", "coda")
        roles = ("question", "opening_out", "changed_return", "development", "changed_return", "coda")
        refrain_bars = 4 if bars >= 24 else 2
        coda_bars = 4 if bars >= 24 else 2
        episode_bars = bars - refrain_bars * 3 - coda_bars
        episode_b = episode_bars // 2
        episode_c = episode_bars - episode_b
        lengths = (refrain_bars, episode_b, refrain_bars, episode_c,
                   refrain_bars, coda_bars)
        return [dict(blueprint_section=label, section=role, length=length,
                     recurrence="A" if label.startswith("refrain") else None)
                for label, role, length in zip(labels, roles, lengths)]
    if name == "ground":
        # Four-bar units make the invariant ground directly auditable. Any odd
        # tail belongs to the final subtractive cycle rather than a new form.
        body = max(8, bars - 4)
        sections = []
        cursor = 0
        cycle = 1
        while cursor < body:
            length = min(4, body - cursor)
            sections.append(dict(blueprint_section=f"ground-{cycle}",
                                 section="question" if cycle == 1 else "development",
                                 length=length, recurrence="ground"))
            cursor += length
            cycle += 1
        sections.append(dict(blueprint_section="subtractive-coda", section="coda",
                             length=bars - body, recurrence="ground"))
        return sections
    raise ValueError(f"section_plan is only defined for non-legacy blueprints, got {name!r}")
