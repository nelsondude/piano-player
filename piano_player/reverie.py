"""Phrase-led performance policies for the warm, rippling Reverie character.

No reference melody is stored here. Each gesture is composed from scale degrees;
timing and touch share a phrase envelope instead of independent random jitter.
"""
import math
import random

from .ideas import vary_opening

MAJOR = (0, 2, 4, 5, 7, 9, 11)


def phrase_position(item, within=0):
    size = min(2, item['length'])
    return ((item['local'] % size) + within / 4) / size


def breath(item, within):
    phase = phrase_position(item, within)
    # Lean through the middle, then yield before the next statement. The final
    # quarter is a written pulse stretched in time, never an extra hidden beat.
    motion = .94 + .13 * math.sin(math.pi * phase)
    if phase > .65:
        motion -= .25 * ((phase - .65) / .35) ** 1.4
    if item['section'] == 'coda':
        motion *= 1 - .18 * (item['local'] + within / 4) / item['length']
    return motion


def shading(item, within):
    phase = phrase_position(item, within)
    return round(10 * math.sin(math.pi * phase) - 7 * phase - 3)


def theme(seed, source):
    result = dict(source)
    rng = random.Random(f'reverie-theme:{seed}')
    head = list(rng.choice(((2, 1, 0), (0, 2, 1), (4, 2, 3), (2, 4, 3), (0, -1, 1))))
    first = rng.choice((1.0, 1.25))
    hook = [0, first, first + .25]
    result.update(degrees=head + head + [1, 0],
                  beats=hook + [4 + x for x in hook] + [5.75, 6],
                  durations=[first * .94, .22, .24] * 2 + [.18, 1.8],
                  question_end_degree=2, id=f'reverie-{seed}')
    return vary_opening(result, seed)


def pattern(item, seed):
    # Two related shapes alternate by bar. Keep that choice stable through
    # changes in melodic register.
    phase = (item['local'] + seed % 2) % 2
    return 'ripple' if phase == 0 else 'rocking'


def voice(piece):
    """Voice held melody tones, and give the triple-meter opening true waltz support.

    Applied after meter realization so three-beat chord attacks are actually on
    beats two and three. Voicings avoid occupied keys and never rewrite the lead.
    """
    import numpy as np
    from .tonality import SCALES
    scale = SCALES[piece.get('mode', 'major')]
    notes = piece['notes']
    texture = piece['customization']['texture']
    pace_scale = .8 + .4 * piece['customization']['pace']
    # Refresh even repeated harmony: full pedal over several bars accumulates
    # low/middle-register resonance and blurs the otherwise clean attacks.
    piece['pedals'] = [{'time': .115, 'value': 127}]
    for bar in piece['bars'][1:]:
        piece['pedals'].extend([{'time': round(max(0, bar['start'] - .10), 6), 'value': 0},
                                {'time': round(bar['start'] + .115, 6), 'value': 127}])
    piece['pedals'].append({'time': round(piece['duration'] - .16, 6), 'value': 0})
    if texture == 0:
        return piece
    width = piece['meter']['numerator'] * 4 / piece['meter']['denominator']
    clock = np.r_[0., np.cumsum([60 / t['bpm'] for t in piece['tempo_map']])]

    def seconds(beat):
        return float(np.interp(beat, np.arange(len(clock)), clock))

    def free(pitch, start, end):
        return not any(n['pitch'] == pitch and n['start'] < end + .012
                       and n['start'] + n['duration'] > start - .012 for n in notes)

    if width == 3:
        waltz_bars = {i for i, b in enumerate(piece['bars'])
                      if b['section'] in ('question', 'partial_answer', 'changed_return')}
        notes[:] = [n for n in notes if not (n['bar'] in waltz_bars and n['role'].startswith('accompaniment'))]
        for bar in sorted(waltz_bars):
            # Root/quality are not reconstructed from Roman-numeral strings.
            degree = piece['story']['plan'][bar]['harmony_degree']
            pcs = {(piece['tonic'] + scale[(degree + offset) % 7]) % 12 for offset in (0, 2, 4)}
            low = next(n['pitch'] for n in notes if n['bar'] == bar and n['role'] == 'bass')
            candidates = [p for p in range(max(45, low + 7), min(66, low + 17)) if p % 12 in pcs]
            for beat_in_bar in (1, 2):
                beat = bar * 3 + beat_in_bar
                grid = seconds(beat)
                selected = candidates[-max(1, round(texture * 4)):]
                for order, pitch in enumerate(selected):
                    start = grid + .004 + order * .006
                    end = min(seconds(beat + .65), piece['duration'])
                    if free(pitch, start, end):
                        velocity = round(38 + piece['story']['plan'][bar]['tension'] * 24
                                         + shading(piece['story']['plan'][bar], beat_in_bar * 4 / 3)
                                         + (piece['customization']['touch'] - .5) * 12)
                        notes.append(dict(pitch=pitch, velocity=max(26, velocity), start=round(start, 6),
                                          duration=round(end-start, 6), beat=beat, grid_time=round(grid, 6),
                                          role='accompaniment-waltz', bar=bar))

    # A third or sixth under a long melody note adds body without obscuring its
    # top voice. The accompaniment continues independently beneath it.
    for lead in list(notes):
        bar = lead['bar']
        item = piece['story']['plan'][bar]
        # Classify a held melodic note at neutral Pace. Changing playback pace
        # must not add or remove the supporting voice of the composition.
        if (lead['role'] != 'motif' or lead['duration'] * pace_scale < .35
                or item['section'] not in ('opening_out', 'development', 'apex', 'changed_return')
                or (texture <= .65 and item['section'] != 'apex' and item['local'] % 4 != 0)):
            continue
        degree = item['harmony_degree']
        pcs = {(piece['tonic'] + scale[(degree + offset) % 7]) % 12 for offset in (0, 2, 4)}
        start = lead['start'] + .008
        end = min(start + lead['duration'] * .8, piece['bars'][bar]['end'] - .015)
        if end - start < .06:
            continue
        sounding = [n for n in notes if n['role'] in ('motif', 'resolution', 'appoggiatura', 'melody-harmony')
                    and n['start'] < end and n['start'] + n['duration'] > start]
        candidates = [p for p in range(max(48, lead['pitch'] - 9), lead['pitch'] - 2)
                      if p % 12 in pcs and free(p, start, end)
                      and all(abs(n['pitch'] - p) <= 16 for n in sounding)
                      and all(p < n['pitch'] for n in sounding if n['role'] == 'motif')]
        if candidates:
            pitch = min(candidates, key=lambda p: abs(lead['pitch'] - p - 5))
            notes.append(dict(lead, pitch=pitch, velocity=max(26, lead['velocity'] - 13),
                              start=round(start, 6), duration=round(end-start, 6), role='melody-harmony'))
    notes.sort(key=lambda n: (n['start'], n['pitch'], n['role']))
    return piece
