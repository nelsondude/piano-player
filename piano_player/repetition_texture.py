"""Whole-piece repetition memory over the combined, realized two-hand texture.

The developmental phrase grammar owns pitch transformations. This complementary
arrangement stage recognizes already-realized ideas in *every* section, then
varies one available layer. It never selects harmony or changes thematic pitches.
It runs before expression and the final sustain/physical guards.
"""
from collections import Counter
from dataclasses import asdict, dataclass
from itertools import groupby
import random

from .score_clock import ScoreClock


@dataclass(frozen=True)
class TextureDecision:
    start: int
    length: int
    section: str
    source: int | None
    similarity: float
    technique: str
    reason: str
    changed_notes: int = 0


def _support(note):
    return note['role'].startswith(('accompaniment', 'flowing-pulse')) or note['role'] == 'tonal-support'


def _fingerprint(notes, start, width):
    # Ignore expressive timing/velocity: humanization must not masquerade as
    # new material. Absolute pitch retains meaningful register/harmony changes.
    layers = [Counter(), Counter()]
    for note in notes:
        layer = 1 if _support(note) or note['role'] == 'bass' else 0
        layers[layer][(round(note['beat'] - start * width, 2), note['pitch'])] += 1
    return tuple(layers)


def _similarity(a, b):
    values = []
    for left, right in zip(a, b):
        size = sum(left.values()) + sum(right.values())
        values.append(2 * sum((left & right).values()) / size if size else 1.)
    # A different hand is already a useful variation; a dense accompaniment
    # must not hide an unchanged melody (or vice versa) by dominating a count.
    return min(values)


def _cells(piece):
    # Two-bar ideas inside actual phrases detect internal repeats as well as
    # distant returns; short/odd phrases are included, never cross a boundary.
    for _, group in groupby(enumerate(piece['story']['plan']), key=lambda p: p[1]['phrase']):
        entries = list(group)
        for offset in range(0, len(entries), 2):
            cell = entries[offset:offset + 2]
            yield cell[0][0], len(cell), cell[0][1]


def _vary_support(piece, notes, start, length, width, rng, technique, clock):
    groups = {}
    for note in notes:
        # Preserve bass/downbeat foundations and the last bar's final arrival.
        if _support(note) and note['beat'] % width > .01 and note['bar'] < len(piece['bars']) - 1:
            groups.setdefault(note['beat'], []).append(note)
    if not groups:
        return 0
    # Keep at least one accompaniment attack in the affected bar. Choose a
    # whole chord attack so sparse repeats do not acquire arbitrary broken chords.
    candidates = [group for group in groups.values() if
                  len({n['beat'] for n in notes if _support(n) and n['bar'] == group[0]['bar']}) > 1]
    rng.shuffle(candidates)
    for group in candidates:
        if technique == 'accompaniment-breath':
            if not {n['pitch'] % 12 for n in group} <= {n['pitch'] % 12 for n in notes if n not in group and (_support(n) or n['role'] == 'bass')}:
                continue
            removed = {id(n) for n in group}
            piece['notes'] = [n for n in piece['notes'] if id(n) not in removed]
            return len(group)
        # Displace one weak attack by an eighth note, bounded by its bar and
        # existing next attack. No new pitches, notes, or additional density.
        old = group[0]['beat']
        new = old + .5
        if new >= (group[0]['bar'] + 1) * width - .25:
            continue
        if any(n not in group and old < n['beat'] <= new + .125 and _support(n) for n in notes):
            continue
        delta = clock.seconds_at(new).value - clock.seconds_at(old).value
        if any(n['pitch'] == moved['pitch'] and n not in group
               and n['start'] < moved['start'] + delta + moved['duration']
               and n['start'] + n['duration'] > moved['start'] + delta - .02
               for moved in group for n in piece['notes']):
            continue
        for note in group:
            note.update(beat=round(new, 4), grid_time=round(note['grid_time'] + delta, 6),
                        start=round(note['start'] + delta, 6),
                        duration=round(max(.025, min(note['duration'],
                            clock.seconds_at((note['bar']+1)*width).value - note['start'] - delta)), 6))
        return len(group)
    return 0


def _vary_touch(notes, occurrence, quiet):
    # Sparse echoes/codas may have no dispensable accompaniment. Revoice the
    # existing dynamic relationship without adding decoration or erasing rests.
    leads = [n for n in notes if n['role'] == 'motif']
    support = [n for n in notes if _support(n)]
    targets = support or leads
    if not targets:
        return 0
    changed = 0
    for index, note in enumerate(sorted(targets, key=lambda n: (n['beat'], n['pitch']))):
        delta = -(6 + occurrence % 3) if quiet or support else (6 if index < len(targets)/2 else -6)
        value = max(26, min(104, note['velocity'] + delta))
        changed += value != note['velocity']
        note['velocity'] = value
    return changed


def vary_repeated_texture(piece):
    """Assess every idea; change one layer only when both hands are familiar.

    Similarity is a transparent symbolic heuristic, not a perceptual oracle.
    Keep realized history across section boundaries. One structural intervention
    per phrase bounds decoration; additional repeated cells get touch variation.
    """
    width = piece['meter']['numerator'] * 4 / piece['meter']['denominator']
    clock = ScoreClock.from_piece(piece)
    history, decisions, changed_phrases = [], [], set()
    for start, length, item in _cells(piece):
        notes = [n for n in piece['notes'] if start <= n['bar'] < start + length]
        fingerprint = _fingerprint(notes, start, width)
        matches = [( _similarity(fingerprint, old), old_start)
                   for old_start, old_length, old in history if old_length == length]
        similarity, source = max(matches, default=(0., None))
        technique, reason, count = 'retain', 'new-or-already-varied-texture', 0
        if notes and similarity >= .84:
            occurrence = sum(score >= .84 for score, _ in matches)
            rng = random.Random(f'texture-repetition-v1:{piece["seed"]}:{start}:{occurrence}')
            quiet = item['section'] in ('retreat', 'coda') or item.get('local_arrival', False)
            techniques = ['accompaniment-breath', 'accompaniment-displacement']
            rng.shuffle(techniques)
            if not quiet and item['phrase'] not in changed_phrases:
                for candidate in techniques:
                    count = _vary_support(piece, notes, start, length, width, rng, candidate, clock)
                    if count:
                        technique = candidate
                        changed_phrases.add(item['phrase'])
                        break
            if not count:
                count = _vary_touch(notes, occurrence, quiet)
                technique = 'voice-balance' if count else 'retain'
            reason = 'familiar-combined-texture' if count else 'protected-sparse-foundation'
        decisions.append(TextureDecision(start, length, item['section'], source,
                                         round(similarity, 4), technique, reason, count))
        # Compare with what is actually emitted, not an unrealized pattern name.
        emitted = [n for n in piece['notes'] if start <= n['bar'] < start + length]
        history.append((start, length, _fingerprint(emitted, start, width)))
    piece['notes'].sort(key=lambda n: (n['start'], n['pitch'], n['role']))
    piece['repetition'] = dict(version=1, scope='whole-piece-two-hand-texture',
                              decisions=[asdict(d) for d in decisions])
    return piece
