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
    "statement", "question", "answer", "sequence", "inversion", "fragment",
    "augmentation", "diminution", "return",
}


def create_theme(seed: int) -> dict[str, Any]:
    """Compose a rhythmic question/answer cell before its arrangement exists.

    A three-note hook returns on the second bar's downbeat with the same
    rhythm and contour. A short stepwise tail then settles on beat three,
    leaving room to hear the arrival. The question variant keeps that ending
    open; the answer supplies the tonic. All material is original and relative.
    """
    if not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    rng = random.Random(seed)
    head = list(rng.choice(((0, 1, 2), (0, -1, 1), (0, 2, 1),
                            (0, -2, -1), (0, 1, -1), (0, -1, -2))))
    first, second = rng.choice(((.5, .75), (.75, .5), (.25, 1), (1, .25),
                                (.25, .75), (.75, .25), (.25, .5), (.5, .25)))
    hook = [0.0, first, first + second]
    neighbor = rng.choice((-1, 1))
    ending_rng = random.Random(f'theme-ending:{seed}')
    tail_beat = ending_rng.choice((5.5, 5.75))
    bridge = (head[-1] + (1 if neighbor >= head[-1] else -1))
    ornament = hook[-1] <= 1 and ending_rng.random() < .4
    degrees = head + head + ([bridge] if ornament else []) + [neighbor, 0]
    beats = hook + [4 + beat for beat in hook] + ([5.25] if ornament else []) + [tail_beat, 6.0]
    articulation = round(rng.uniform(.60, .78), 3)
    head_lengths = [first * articulation, second * articulation, rng.choice((.3, .4, .5))]
    durations = head_lengths + head_lengths + ([.16] if ornament else []) + [.18, rng.choice((1.5, 1.65, 1.8))]
    signature = str((degrees, beats, durations))
    digest = hashlib.blake2s(signature.encode(), digest_size=4).hexdigest()
    return {"degrees": degrees, "beats": beats, "durations": durations,
            "span_beats": _SOURCE_SPAN, "hook_length": 3,
            "question_end_degree": 4 if neighbor == 1 else 2,
            "id": f"theme-{seed}-{digest}"}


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
        if operation == "question" and source_index == len(source) - 1:
            degree = int(theme.get("question_end_degree", 4))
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
        "ripple": tuple((index * .5, (0, 2, 1, 3, 1, 2, 3, 2)[index % 8], .34,
                          3 if index % 4 == 0 else -2, int(index % 8 >= 3)) for index in range(8)),
        "rocking": tuple((index * .5, (0, 1, 2, 1, 3, 1, 2, 1)[index % 8], .34,
                           3 if index % 4 == 0 else -2, int(index % 8 >= 3)) for index in range(8)),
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
