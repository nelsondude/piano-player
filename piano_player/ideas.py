"""Small, deterministic musical materials for the piano composer.

The data in this module is intentionally relative: scale degrees and voicing
indices can be realised by any harmonic context without baking in an
instrument, pitch range, or host.
"""

from __future__ import annotations

import hashlib
import random
from typing import Any


_SOURCE_SPAN = 8.0
_OPERATIONS = {
    "statement", "answer", "sequence", "inversion", "fragment",
    "augmentation", "diminution", "return",
}


def _onsets(rng: random.Random, count: int) -> list[float]:
    """Make a two-bar rhythm with a few intentional spaces between attacks."""
    # The opening is stable enough to make a head perceptible, while the
    # remaining durations choose among duple, lilting, and syncopated motion.
    styles = (
        (2, 3, 2, 4, 2, 3, 2, 4),
        (3, 2, 3, 2, 4, 2, 3, 3),
        (2, 2, 4, 2, 3, 2, 4, 3),
        (3, 3, 2, 3, 2, 4, 2, 3),
    )
    units = list(rng.choice(styles))
    # Add small, grid-safe variation so a seed family does not recycle four
    # surface rhythms.  A unit is a quarter beat.
    for index in range(len(units)):
        if rng.random() < 0.42:
            units[index] = max(1, min(5, units[index] + rng.choice((-1, 1))))
    # Ten-event themes need nine gaps; continue the selected rhythmic character
    # rather than silently dropping the final attack.
    while len(units) < count - 1:
        units.append(rng.choice(units))
    gaps = units[: count - 1]
    total = sum(gaps)
    # Fit attacks into the first 7-ish beats, retaining room for an ending.
    scale = rng.uniform(0.82, 0.98) * 28 / max(total, 1)
    positions = [0.0]
    for gap in gaps:
        positions.append(positions[-1] + max(0.25, round(gap * scale) / 4))
    return positions


def create_theme(seed: int) -> dict[str, Any]:
    """Create a seeded, original two-bar theme expressed as scale degrees.

    Each theme has a two- or three-note head, then gives it a transposed
    answer before moving toward an ending.  The grammar deliberately limits
    contour and range; variation comes from rhythm, direction, and placement.
    """
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    rng = random.Random(seed)
    count = rng.randint(6, 10)
    head_length = rng.choice((2, 3))
    while count < 2 * head_length + 1:
        head_length = 2

    # All heads are singable steps or a small third.  Any larger motion is
    # reserved for one later, prepared turn in the phrase.
    heads = (
        (0, 1), (0, -1), (0, 1, 2), (0, -1, 1),
        (0, 2, 1), (0, -2, -1), (0, 1, -1),
    )
    head = list(rng.choice(tuple(item for item in heads if len(item) == head_length)))
    answer_shift = rng.choice((-2, -1, 1, 2))
    degrees = head + [value + answer_shift for value in head]
    remaining = count - len(degrees)
    direction = 1 if degrees[-1] <= 0 else -1
    # The answer's register move can itself be the phrase's one expressive
    # leap.  Do not add a second large jump after it.
    answer_has_leap = any(abs(later - earlier) > 2 for earlier, later in zip(degrees, degrees[1:]))
    leap_index = (rng.randrange(remaining)
                  if remaining and not answer_has_leap and rng.random() < 0.58 else -1)
    for index in range(remaining):
        step = direction * rng.choice((1, 1, 1, 2))
        if index == leap_index:
            step = direction * rng.choice((3, 4))
        next_degree = degrees[-1] + step
        # Keep a compact, playable diatonic contour.  Reflection retains a
        # sense of direction without allowing a second compensating leap.
        if next_degree > 5 or next_degree < -4:
            direction *= -1
            next_degree = degrees[-1] + direction * rng.choice((1, 2))
        degrees.append(next_degree)
        if rng.random() < 0.30:
            direction *= -1

    # A final compact guard protects the advertised nine-degree maximum even
    # for unusual seeded combinations.
    low, high = min(degrees), max(degrees)
    if high - low > 9:
        degrees = [max(low, min(low + 9, degree)) for degree in degrees]
    beats = _onsets(rng, count)
    durations: list[float] = []
    for index, beat in enumerate(beats):
        next_beat = beats[index + 1] if index + 1 < len(beats) else _SOURCE_SPAN
        gap = next_beat - beat
        # The values leave audible air, including before the next answer.
        proportion = rng.choice((0.52, 0.60, 0.68, 0.76))
        durations.append(round(max(0.125, min(gap * proportion, gap - 0.06)), 3))

    signature = ",".join(map(str, degrees)) + "/" + ",".join(map(str, beats))
    digest = hashlib.blake2s(signature.encode(), digest_size=4).hexdigest()
    return {
        "degrees": degrees,
        "beats": beats,
        "durations": durations,
        "span_beats": _SOURCE_SPAN,
        "id": f"theme-{seed}-{digest}",
    }


def _theme_fields(theme: dict[str, Any]) -> tuple[list[int], list[float], list[float], float]:
    try:
        degrees = list(theme["degrees"])
        beats = [float(value) for value in theme["beats"]]
        durations = [float(value) for value in theme["durations"]]
        span = float(theme.get("span_beats", _SOURCE_SPAN))
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("theme must contain degrees, beats, and durations") from exc
    if not degrees or len(degrees) != len(beats) or len(beats) != len(durations):
        raise ValueError("theme fields must have the same non-zero length")
    if span <= 0 or any(duration <= 0 for duration in durations):
        raise ValueError("theme span and durations must be positive")
    if any(later <= earlier for earlier, later in zip(beats, beats[1:])):
        raise ValueError("theme beats must be strictly increasing")
    return degrees, beats, durations, span


def _head_length(degrees: list[int]) -> int:
    """Recover the generated two- or three-note head without storing metadata."""
    if len(degrees) >= 6:
        opening = [degrees[1] - degrees[0], degrees[2] - degrees[1]]
        answer = [degrees[4] - degrees[3], degrees[5] - degrees[4]]
        if opening == answer:
            return 3
    return 2


def realize_phrase(theme: dict[str, Any], operation: str, span_beats: float = 8,
                   cadence: str = "open") -> list[dict[str, float | int]]:
    """Develop a relative theme into bounded, JSON-friendly phrase events."""
    if operation not in _OPERATIONS:
        raise ValueError(f"unsupported operation: {operation}")
    if span_beats <= 0:
        raise ValueError("span_beats must be positive")
    degrees, beats, durations, source_span = _theme_fields(theme)
    indices = list(range(len(degrees)))
    if operation == "fragment":
        # A fragment is the actual head, never a head plus the answer's first
        # note.  That makes its identity clear when it reappears in a dense bar.
        indices = list(range(_head_length(degrees)))
    elif operation == "augmentation":
        indices = list(range(0, len(degrees), 2))

    source = [(beats[index], degrees[index], durations[index]) for index in indices]
    if operation == "diminution":
        diminished: list[tuple[float, int, float]] = []
        for index, (beat, degree, duration) in enumerate(source):
            following = source[index + 1][1] if index + 1 < len(source) else degree
            neighbor = 1 if following >= degree else -1
            diminished.extend(((beat * 0.82, degree, duration * 0.38),
                               (beat * 0.82 + min(0.22, duration * 0.45), degree + neighbor,
                                duration * 0.30)))
        source = diminished

    pivot = degrees[0]
    transformed: list[tuple[float, int, float]] = []
    for source_index, (beat, degree, duration) in enumerate(source):
        if operation == "answer":
            degree += 1 if pivot <= 0 else -1
        elif operation == "sequence":
            degree += 2
        elif operation == "inversion":
            degree = pivot - (degree - pivot)
        elif operation == "return" and source_index >= _head_length(degrees):
            # Recall the actual opening gesture, then let the answering tail
            # settle differently. Mere wholesale transposition loses the return.
            degree -= 1
        transformed.append((beat, degree, duration))

    # Relative source time maps safely into any requested phrase span.
    scale = float(span_beats) / source_span
    result: list[dict[str, float | int]] = []
    for index, (beat, degree, duration) in enumerate(transformed):
        onset = round(max(0.0, beat * scale), 6)
        next_onset = (transformed[index + 1][0] * scale if index + 1 < len(transformed)
                      else float(span_beats))
        available = max(0.03125, next_onset - onset - 0.015625)
        length_multiplier = 1.45 if operation == "augmentation" else 1.0
        length = round(max(0.03125, min(duration * scale * length_multiplier, available)), 6)
        accent = 4 if index == 0 else (2 if index < 3 else (-2 if index == len(transformed) - 1 else 0))
        result.append({"beat": onset, "degree": int(degree), "duration": length,
                       "accent": max(-8, min(8, accent))})
    if cadence in {"answer", "closed", "resolve", "resolved"} and result:
        result[-1]["degree"] = 0
        result[-1]["accent"] = min(8, int(result[-1]["accent"]) + 2)
    return result


def accompaniment_pattern(name: str, beats: float = 4) -> list[dict[str, float | int]]:
    """Return a scalable relative accompaniment pattern for a four-tone voicing."""
    if beats <= 0:
        raise ValueError("beats must be positive")
    patterns: dict[str, tuple[tuple[float, int, float, int, int], ...]] = {
        "tolling": ((0.0, 0, 1.35, 3, 0), (2.0, 2, 1.15, 1, 1)),
        "broken": ((0.0, 0, .52, 2, 0), (.5, 2, .45, -1, 0), (1.5, 1, .50, 0, 1),
                   (2.0, 3, .55, 1, 1), (2.5, 2, .45, -1, 0), (3.5, 1, .42, 0, 1)),
        "pendulum": ((0.0, 0, .85, 3, 0), (1.0, 2, .65, -1, 1),
                     (2.0, 0, .85, 2, 0), (3.0, 3, .60, -1, 1)),
        "eighths": tuple((index * .5, (0, 2, 1, 3)[index % 4], .34,
                           2 if index % 4 == 0 else -1, index % 2) for index in range(8)),
        "triplets": tuple((index / 3, (0, 1, 2, 3, 2, 1)[index % 6], .23,
                            2 if index % 3 == 0 else -1, index % 2) for index in range(12)),
        "driving": tuple((index * .5, (0, 2, 1, 3)[index % 4], .29,
                           4 if index % 4 == 0 else (1 if index % 2 == 0 else -2),
                           0 if index % 4 < 2 else 1) for index in range(8)),
    }
    if name not in patterns:
        raise ValueError(f"unsupported accompaniment pattern: {name}")
    scale = float(beats) / 4.0
    return [
        {"beat": round(beat * scale, 6), "tone_index": tone, "duration": round(duration * scale, 6),
         "accent": accent, "register": register}
        for beat, tone, duration, accent, register in patterns[name]
    ]
