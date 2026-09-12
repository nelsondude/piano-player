"""High-level musical narratives, separate from realization style.

A blueprint controls large-scale recurrence, harmonic pacing, texture travel,
and the kind of ending earned by the piece.  It deliberately contains no
melody, voicing, articulation, or instrument policy.
"""

from __future__ import annotations

import random
import math

from .episodes import MAX_EPISODE_BARS, episode_label
from typing import Any


BLUEPRINTS = {
    "developmental_arch": {
        "form": "question-development-return-coda",
        "recurrence": "transformed return after a single developmental climb",
        "harmonic_pacing": "expanding phrases and dominant preparation",
        "accompaniment_policy": "shape activity across connected phrases",
        "register_density_trajectory": "restrained-rise-crest-release",
        "payoff_strategy": "phrase-spanning intensity followed by changed return",
    },
    "refrain": {
        "form": "refrains alternate with bounded episodes, then coda",
        "recurrence": "literal refrain returns between complete contrasting episodes",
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


# Auto promises harmonic travel. A deliberately invariant ground is opt-in;
# its variation contract is different from either developing narrative.
AUTO_BLUEPRINT_WEIGHTS = {"developmental_arch": 4, "refrain": 2}


def resolve_blueprint(seed: int, requested: str | None) -> str:
    """Resolve an override without consuming the composition RNG stream."""
    if requested is None:
        return "developmental_arch"
    if requested == "auto":
        return random.Random(f"blueprint:{seed}").choices(
            tuple(AUTO_BLUEPRINT_WEIGHTS), weights=tuple(AUTO_BLUEPRINT_WEIGHTS.values()), k=1)[0]
    if not isinstance(requested, str) or requested not in BLUEPRINTS:
        raise ValueError(f"Unknown blueprint {requested!r}; choose " + ", ".join(BLUEPRINTS))
    return requested


def section_plan(name: str, bars: int) -> list[dict[str, Any]]:
    """Return public section identity plus compatible realization roles."""
    if name == "refrain":
        if bars < 24:
            refrain_bars, coda_bars, count = 2, 2, 2
            remaining = bars - 3 * refrain_bars - coda_bars
            lengths = [remaining // 2, remaining - remaining // 2]
        else:
            refrain_bars, coda_bars = 4, 4 + bars % 4
            # Each extra episode brings its own return to A. Preserve exact
            # requested length without pouring residual bars into B/C or coda.
            count = max(2, math.ceil((bars - coda_bars - refrain_bars) /
                                     (MAX_EPISODE_BARS + refrain_bars)))
            units = (bars - coda_bars - (count + 1) * refrain_bars) // 4
            lengths = [4 * (units // count + (i < units % count)) for i in range(count)]
        specs = []
        for i in range(count + 1):
            specs.append(dict(blueprint_section=f"refrain-a{i+1}",
                              section="question" if i == 0 else "changed_return",
                              length=refrain_bars, recurrence="A"))
            if i < count:
                specs.append(dict(blueprint_section=episode_label(i),
                                  section="opening_out" if i % 2 == 0 else "development",
                                  length=lengths[i], recurrence=None))
        specs.append(dict(blueprint_section="coda", section="coda", length=coda_bars, recurrence=None))
        return specs
    if name == "ground":
        # Four-bar units make the invariant ground directly auditable. Any odd
        # tail belongs to the final subtractive cycle rather than a new form.
        # Keep every invariant-ground segment four bars long.  The final
        # partial cycle is an ending extension, never a new harmonic unit.
        body = max(8, ((bars - 4) // 4) * 4)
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
