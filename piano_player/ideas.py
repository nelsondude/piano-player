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
    "augmentation", "diminution", "return", "continuation",
}


def effective_recall(item, planned):
    """One shared eligibility rule for thematic and arrangement recall."""
    continuing = item['section'] == 'opening_out' and 'episode_variant' in item
    return (planned and (item['section'] != 'development' or item.get('melody_literal', False))
            and not continuing)


def vary_opening(theme: dict[str, Any], seed: int) -> dict[str, Any]:
    """Choose an echo, an answer, or a continuing line after the same head.

    All constructions keep the source arrival and breathing room. This also
    works with character-specific heads, whose articulation remains intact.
    """
    shape = random.Random(f"opening-construction:{seed}").randrange(3)
    if shape == 0:
        return theme
    count = theme['hook_length']
    head = theme['degrees'][:count]
    neighbor = theme['degrees'][-2]
    step = head[-1] + (1 if neighbor > head[-1] else -1 if neighbor < head[-1] else 0)
    if shape == 1:
        tail_degrees = [step, neighbor, 0]
        tail_beats = [3.25, 5.5, 6.0]
        tail_durations = [.7, .22, theme['durations'][-1]]
    else:
        tail_degrees = [step, neighbor, neighbor, 0]
        tail_beats = [2.5, 3.75, 5.5, 6.0]
        tail_durations = [.55, .8, .22, theme['durations'][-1]]
    return dict(theme, degrees=head + tail_degrees,
                beats=theme['beats'][:count] + tail_beats,
                durations=theme['durations'][:count] + tail_durations)


def create_theme(seed: int) -> dict[str, Any]:
    """Compose a rhythmic question/answer cell before its arrangement exists.

    A three-note hook leads to an echo, an answer, or a continuing line.
    The closing tail settles on beat three, leaving room to hear the arrival.
    The question variant keeps that ending open; the answer supplies the tonic.
    All material is original and relative.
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
    theme = vary_opening({"degrees": degrees, "beats": beats, "durations": durations,
                         "span_beats": _SOURCE_SPAN, "hook_length": 3,
                         "question_end_degree": 4 if neighbor == 1 else 2}, seed)
    signature = str((theme['degrees'], theme['beats'], theme['durations']))
    digest = hashlib.blake2s(signature.encode(), digest_size=4).hexdigest()
    return dict(theme, id=f"theme-{seed}-{digest}")


PHRASE_SHAPES = ('call-response', 'continuous-line', 'early-answer',
                 'sustained-song', 'insistent-cell', 'gathering-line')


def shape_theme(theme, seed, style):
    """Give the same compact head several ways to continue across a phrase.

    The head and beat-six arrival remain available to the harmonic planner.
    Only the original theme is shaped: recalls and variants all develop that
    shared source, never a newly randomized line on each repetition.
    """
    shape = random.Random(f'phrase-shape-v1:{seed}:{style}').choice(PHRASE_SHAPES)
    if shape == 'call-response' or style == 'reverie':
        return dict(theme, phrase_shape='call-response')
    head = theme['degrees'][:3]
    neighbor = theme['degrees'][-2]
    schedules = {
        'continuous-line': (2., 2.75, 3.5, 4.25, 5., 5.5, 6.),
        'early-answer': (2.25, 3., 4.5, 5.5, 6.),
        'sustained-song': (3., 5.5, 6.),
        'insistent-cell': (2.5, 3.5, 4., 5., 5.5, 6.),
        'gathering-line': (3., 4., 4.75, 5.25, 5.5, 6.),
    }
    tail_beats = list(schedules[shape])
    current = head[-1]
    tail = []
    # Travel to a nearby turning tone before approaching the cadence. Walking
    # only toward the final neighbour made many longer tails a repeated note.
    turning = current + (2 if current <= 0 else -2)
    for i in range(len(tail_beats)-2):
        target = (turning if i < max(1,(len(tail_beats)-2)//2) else neighbor)
        if shape == 'insistent-cell':
            target = head[i % 3]
        elif target == current and i < len(tail_beats)-3:
            target += 1 if current <= 0 else -1
        current += (1 if target > current else -1 if target < current else 0)
        tail.append(current)
    tail += [neighbor, 0]
    beats = list(theme['beats'][:3]) + tail_beats
    degrees = head + tail
    articulation = .92 if shape in ('continuous-line','sustained-song') else .72
    durations = list(theme['durations'][:2]) + [
        (beats[i+1]-beats[i])*articulation for i in range(2,len(beats)-1)] + [1.8]
    signature = str((degrees,beats,durations))
    digest = hashlib.blake2s(signature.encode(),digest_size=4).hexdigest()
    return dict(theme, degrees=degrees, beats=beats, durations=durations,
                phrase_shape=shape, id=f'theme-{seed}-{digest}')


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


def _theme_head_length(theme, degrees):
    declared = theme.get('hook_length')
    if isinstance(declared, int) and not isinstance(declared, bool) and 2 <= declared <= len(degrees):
        return declared
    return _head_length(degrees)


def _render_source(source: list[tuple[float, int, float]], span_beats: float,
                   source_span: float, operation: str, cadence: str) -> list[dict[str, float | int]]:
    """Map relative source events into bounded phrase events."""
    scale = float(span_beats) / source_span
    result: list[dict[str, float | int]] = []
    for index, (beat, degree, duration) in enumerate(source):
        onset = round(max(0.0, beat * scale), 6)
        next_onset = (source[index + 1][0] * scale if index + 1 < len(source)
                      else float(span_beats))
        available = max(0.03125, next_onset - onset - 0.015625)
        length_multiplier = 1.45 if operation == "augmentation" else 1.0
        length = round(max(0.03125, min(duration * scale * length_multiplier, available)), 6)
        accent = 4 if index == 0 else (2 if index < 3 else (-2 if index == len(source) - 1 else 0))
        result.append({"beat": onset, "degree": int(degree), "duration": length,
                       "accent": max(-8, min(8, accent))})
    if cadence in {"answer", "closed", "resolve", "resolved"} and result:
        result[-1]["degree"] = 0
        result[-1]["accent"] = min(8, int(result[-1]["accent"]) + 2)
    return result


def phrase_variant(theme: dict[str, Any], variant: int, span_beats: float = 8,
                   cadence: str = "open") -> list[dict[str, float | int]]:
    """Return a related continuation with a literal opening head.

    Variants 1–3 alter one tail event; 4 sequences the tail and 5 turns
    its contour around the retained head. Variant zero is the familiar
    question. The scheduler decides when the other layer leaves room to vary.
    """
    if isinstance(variant, bool) or not isinstance(variant, int):
        raise TypeError("variant must be an integer")
    if span_beats <= 0:
        raise ValueError("span_beats must be positive")
    degrees, beats, durations, source_span = _theme_fields(theme)
    # Retain the complete idea. Each member changes just one tail event,
    # rather than replacing the whole continuation with a different rhythm.
    degrees[-1] = int(theme.get('question_end_degree', degrees[-1]))
    tail = max(_theme_head_length(theme, degrees), len(degrees) - 2)
    tail = min(tail, len(degrees) - 1)
    choice = variant % 6
    if choice in (4, 5):
        head = _theme_head_length(theme, degrees)
        anchor = degrees[head-1]
        for index in range(head, len(degrees)-1):
            original = degrees[index]
            degrees[index] = (anchor + max(-3, min(3, original-anchor+1)) if choice == 4
                              else anchor - max(-3, min(3, original-anchor)) + (1 if (index-head)%2==0 else -1))
        # Preserve the cadence tone and all attacks: development remains audible
        # as a related contour, not a new unbounded stream of ornaments.
    choice = choice if choice < 4 else 0
    if choice == 1:
        target = degrees[-1]
        degrees[tail] += 1 if target >= degrees[tail] else -1
    elif choice == 2:
        beats[tail] = max(beats[tail - 1] + .125, beats[tail] - .5)
    elif choice == 3:
        durations[tail] *= .55
    source = list(zip(beats, degrees, durations))
    return _render_source(source, span_beats, source_span, 'continuation', cadence)


def episode_continuation(theme: dict[str, Any], operation: str, variant: int,
                         span_beats: float = 8) -> list[dict[str, float | int]]:
    """Develop the episode's own transformed idea, preserving its identity."""
    source = realize_phrase(theme, operation)
    related = dict(theme, degrees=[event['degree'] for event in source],
                   beats=[event['beat'] for event in source],
                   durations=[event['duration'] for event in source],
                   question_end_degree=source[-1]['degree'])
    return phrase_variant(related, variant, span_beats=span_beats)


def realize_phrase(theme: dict[str, Any], operation: str, span_beats: float = 8,
                   cadence: str = "open", variant: int = 0) -> list[dict[str, float | int]]:
    """Develop a relative theme into bounded, JSON-friendly phrase events."""
    if operation not in _OPERATIONS:
        raise ValueError(f"unsupported operation: {operation}")
    if span_beats <= 0:
        raise ValueError("span_beats must be positive")
    if operation == "continuation":
        return phrase_variant(theme, variant, span_beats=span_beats, cadence=cadence)
    degrees, beats, durations, source_span = _theme_fields(theme)
    indices = list(range(len(degrees)))
    if operation == "fragment":
        # A fragment is the actual head, never a head plus the answer's first
        # note.  That makes its identity clear when it reappears in a dense bar.
        indices = list(range(_theme_head_length(theme, degrees)))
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
        elif operation == "return" and source_index >= _theme_head_length(theme, degrees):
            # Recall the actual opening gesture, then let the answering tail
            # settle differently. Mere wholesale transposition loses the return.
            degree -= 1
        transformed.append((beat, degree, duration))

    return _render_source(transformed, span_beats, source_span, operation, cadence)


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
