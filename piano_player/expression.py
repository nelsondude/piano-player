"""Seeded phrase performance over the final meter, shared by every output path.

Tempo-map entries describe quarter-note intervals. Curves include both endpoints
in every meter, so a waltz cannot lose its final release through resampling.
"""
import random
import math

import numpy as np

from .styles import STYLES, bar_tempo
from .score_clock import ScoreClock


def _smooth(x):
    x = min(1., max(0., x))
    return x * x * (3 - 2 * x)


def _arch(x, crest, start, peak, end):
    if x <= crest:
        return start + (peak - start) * _smooth(x / crest)
    return peak + (end - peak) * _smooth((x - crest) / (1 - crest))


def resolve_expression(seed, style, blueprint, requested):
    """Choose once per piece; Natural is most common, with contextual weights."""
    if requested != 'auto':
        return requested
    # Keep driven/ground music steadier; lyrical characters can stretch more.
    weights = [3, 6, 1] if style == 'driving' else [1, 6, 3] if style in ('reverie', 'lyrical', 'spacious') else [2, 6, 2]
    if blueprint == 'ground':
        weights[0] += 2
        weights[2] = 1
    return random.Random(f'expression-choice-v1:{seed}:{style}:{blueprint}').choices(
        (0., .5, 1.), weights=weights, k=1)[0]


def apply_expression(piece):
    amount = resolve_expression(piece['seed'], piece['character'], piece['blueprint'],
                                piece['customization']['expression'])
    strength = .35 + 1.3 * amount
    style, blueprint = piece['character'], piece['blueprint']
    width = piece['meter']['numerator'] * 4 // piece['meter']['denominator']
    count = len(piece['bars']) * width
    old_clock = ScoreClock.from_tempo_map(piece['tempo_map'], end_beat=count)
    base = piece['bpm']
    plan = piece['story']['plan']
    groups = {}
    for i, bar in enumerate(piece['bars']):
        groups.setdefault(bar['phrase'], []).append(i)
    tempos = np.zeros(count)
    shading = np.zeros(count)
    phrases = []
    prior_tempo = prior_touch = None
    travel = (.55 + .9 * amount) * {'ground': .7, 'refrain': .85, 'developmental_arch': 1.}[blueprint]
    ordinary = {'driving': .04, 'flowing': .08, 'lyrical': .09,
                'spacious': .10, 'reverie': .11, 'unfolding': .08}[style]
    for name, ids in groups.items():
        first, last = ids[0], ids[-1]
        item = plan[last]
        section_end = last == len(plan) - 1 or plan[last + 1]['section'] != item['section']
        bridged = any(plan[i].get('crest_window') for i in ids)
        important = item['section'] == 'coda' or (section_end and not bridged)
        # Stable phrase-specific variation does not consume the composer's RNG.
        rng = random.Random(f'expression-v1:{piece["seed"]}:{blueprint}:{name}')
        release = ordinary * rng.uniform(.85, 1.15)
        if important:
            release = rng.uniform(.16, .22) if style != 'driving' else rng.uniform(.10, .15)
        if bridged:
            release = min(release, .045)
        if item['section'] == 'coda':
            release = rng.uniform(.20, .25)
        # Ground maintains its pulse except at larger variation/coda boundaries.
        if blueprint == 'ground' and not important:
            release *= .8
        release = min(.38, release * strength)
        crest = rng.uniform(.38, .58)
        tension = sum(plan[i]['tension'] for i in ids) / len(ids)
        if 'development_bpm' in item:
            pace = .8 + .4 * piece['customization']['pace']
            center = item['development_bpm'] * pace * (1.5 if piece['meter']['denominator'] == 8 else 1.)
        elif style == 'unfolding':
            pace = .8 + .4 * piece['customization']['pace']
            unit = 1.5 if piece['meter']['denominator'] == 8 else 1.
            planned = sum(bar_tempo(STYLES[style], base / pace / unit,
                          plan[i]['section'], plan[i]['local'], plan[i]['length'], plan[i]['tension'])
                          for i in ids) / len(ids) * pace * unit
            center = base + (planned - base) * travel
        else:
            center = base * (1 + .18 * (tension - .3) * travel)
        # A loud arrival may broaden: velocity still follows its harmonic energy.
        if item['section'] == 'apex':
            center *= 1 - .035 * strength
        if item['section'] == 'coda':
            center *= 1 - .06 * strength * (item['local'] + 1) / item['length']
        peak = center * (1 + .025 * strength)
        start = prior_tempo if prior_tempo is not None else peak * (1 - release * .5)
        end = peak * (1 - release)
        a, b = first * width, (last + 1) * width
        # Put the crest on an interval boundary for an exact measurable release.
        top = min(b - a - 2, max(1, round(crest * (b - a - 1))))
        crest = top / (b - a - 1)
        dynamic_span = (8 if important else 6) * strength * rng.uniform(.85, 1.15)
        touch_start = prior_touch if prior_touch is not None else -dynamic_span * .35
        for beat in range(a, b):
            x = (beat - a) / (b - a - 1)
            tempos[beat] = _arch(x, crest, start, peak, end)
            shading[beat] = _arch(x, crest, touch_start, dynamic_span * .5, -dynamic_span * .5)
        # Directional within-bar motion: push the first half, relax the second.
        # Fade at phrase edges and keep the authored crest/cadence magnitudes.
        original_peak = max(tempos[a:b])
        for beat in range(a + 1, b - 1):
            position = (beat % width + .5) / width
            envelope = math.sin(math.pi * (beat-a) / (b-a-1)) ** 2
            tempos[beat] *= 1 + .025 * strength * math.sin(2*math.pi*position) * envelope
        tempos[a:b] = end + (tempos[a:b] - end) * (original_peak-end) / max(.001, max(tempos[a:b])-end)
        prior_tempo, prior_touch = end, -dynamic_span * .5
        phrases.append(dict(phrase=name, first_beat=a, end_beat=b, important=important,
                            release_target_percent=round(release * 100, 4),
                            release_actual_percent=round(100 * (1 - tempos[b-1] / max(tempos[a:b])), 4),
                            velocity_envelope_span=round(float(np.ptp(shading[a:b])), 4)))
    # Preserve the composer's one-axis development contract. Phrase rubato can
    # vary, but it must not erase the deliberate 8% sentence acceleration or
    # invent an extra structural tempo change when harmony/register changes.
    units = {}
    for i, item in enumerate(plan):
        if 'development_unit' in item:
            units.setdefault(item['development_unit'], []).append(i)
    for ids in units.values():
        a, b = ids[0] * width, (ids[-1] + 1) * width
        target = plan[ids[0]]['development_bpm'] * (.8 + .4 * piece['customization']['pace'])
        target *= 1.5 if piece['meter']['denominator'] == 8 else 1.
        bar_means = [width / np.sum(1 / tempos[i*width:(i+1)*width]) for i in ids]
        tempos[a:b] *= target / float(np.median(bar_means))
    for phrase in phrases:
        span = tempos[phrase['first_beat']:phrase['end_beat']]
        phrase['release_actual_percent'] = round(100 * (1 - span[-1] / max(span)), 4)
    clock = ScoreClock.from_tempo_map(
        ({'beat': index, 'bpm': bpm} for index, bpm in enumerate(tempos)),
        end_beat=count,
    )

    def time(beat):
        return clock.seconds_at(beat).value

    def remap(seconds):
        return time(old_clock.beat_at(seconds).value)

    for note in piece['notes']:
        micro = note['start'] - note['grid_time']
        grid = time(note['beat'])
        duration = remap(note['grid_time'] + note['duration']) - remap(note['grid_time'])
        start = max(0., grid + micro)
        delta = float(np.interp(note['beat'], np.arange(count), shading))
        if note['role'] == 'bass' or note['role'].startswith(('accompaniment', 'flowing-pulse')):
            delta *= .55
        note.update(grid_time=round(grid, 6), start=round(start, 6),
                    duration=round(max(.001, min(duration, clock.duration.value - start)), 6),
                    velocity=max(26, min(104, note['velocity'] + round(delta))))
    # Sparse melodies can answer a bass after the crest. Keep that earlier
    # support swell from overtaking the phrase's foreground voice.
    for bar in range(len(piece['bars'])):
        leads = [n for n in piece['notes'] if n['bar'] == bar and n['role'] == 'motif']
        support = [n for n in piece['notes'] if n['bar'] == bar and
                   (n['role'] in ('bass', 'tonal-support') or n['role'].startswith(('accompaniment', 'flowing-pulse')))]
        if leads and support:
            # Bound each support note, so removing a quiet optional voice in
            # the later voicing pass cannot expose a bass louder than the lead.
            ceiling = max(26, math.floor(np.mean([n['velocity'] for n in leads])) - 2)
            for note in support:
                note['velocity'] = min(note['velocity'], ceiling)
    # Retain fixed-millisecond pedal clearing around harmonic boundaries.
    for pedal in piece['pedals']:
        boundary = min(range(len(piece['bars']) + 1),
                       key=lambda i: abs(old_clock.seconds_at(i * width).value - pedal['time']))
        boundary_time = old_clock.seconds_at(boundary * width).value
        offset = pedal['time'] - boundary_time
        pedal['time'] = round(max(0., min(clock.duration.value,
            clock.seconds_at(boundary * width).value + offset
            if abs(offset) <= .2 else remap(pedal['time']))), 6)
    piece['notes'].sort(key=lambda n: (n['start'], n['pitch'], n['role']))
    # Fixed millisecond microtiming can slightly shorten a previously safe gap.
    active = {}
    for note in piece['notes']:
        previous = active.get(note['pitch'])
        if previous and previous['start'] + previous['duration'] > note['start']:
            previous['duration'] = round(max(.001, note['start'] - previous['start'] - .001), 6)
        active[note['pitch']] = note
    for i, bar in enumerate(piece['bars']):
        bar.update(start=round(time(i*width), 6), end=round(time((i+1)*width), 6),
                   tempo_bpm=round(float(tempos[i*width]), 6))
    piece['duration'] = round(clock.duration.value, 6)
    piece['tempo_map'] = [{'beat': i, 'bpm': float(value)} for i, value in enumerate(tempos)]
    piece['performance'] = dict(version=2, expression=amount, rubato_shape='push-relax',
        label='Restrained' if amount == 0 else 'Natural' if amount == .5 else 'Expansive' if amount == 1 else 'Custom',
        phrases=phrases)
    return piece
