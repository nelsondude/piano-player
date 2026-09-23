"""Rhythmic settings for a shared phrase plan. Score units remain quarter notes."""
import math

from .score_clock import ScoreClock

METERS = {'4/4': (4, 4), '3/4': (3, 4), '12/8': (12, 8), '6/8': (6, 8)}
METER_PREFERENCES = ('auto', *METERS)


def normalize_meter(value):
    if not isinstance(value, str) or value not in METERS:
        raise ValueError('Meter must be 4/4, 3/4, 6/8 or 12/8')
    return value


def normalize_meter_preference(value):
    """Validate the desktop preference without passing ``auto`` to composition."""
    if not isinstance(value, str) or value not in METER_PREFERENCES:
        raise ValueError('Meter must be auto, 4/4, 3/4, 6/8 or 12/8')
    return value


def resolve_meter(value, seed):
    """Resolve Auto reproducibly for one piece, favoring familiar 4/4.

    The integer mixer avoids a forced rotation: neighboring piece seeds can
    retain a meter or change it. Half the buckets are 4/4, a quarter 3/4, and the remainder
    split between compound duple and quadruple.
    """
    value = normalize_meter_preference(value)
    if value != 'auto':
        return value
    mixed = int(seed) & 0xffffffff
    mixed = ((mixed ^ (mixed >> 16)) * 0x45D9F3B) & 0xffffffff
    mixed = ((mixed ^ (mixed >> 16)) * 0x45D9F3B) & 0xffffffff
    bucket = (mixed ^ (mixed >> 16)) % 8
    return ('4/4', '4/4', '4/4', '4/4', '3/4', '3/4', '12/8', '6/8')[bucket]


def realize_meter(piece, meter):
    """Revoice the rhythm, then rebuild the performed clock and pedal timing.

    3/4 compresses the phrase into three quarter pulses, with eighth-note
    support. 12/8 gives each former pulse three eighths (long-short melody).
    Absolute microtiming stays in milliseconds, independent of tempo/meter.
    """
    normalize_meter(meter)
    if meter == '4/4':
        return piece
    numerator, denominator = METERS[meter]
    width = numerator * 4 // denominator
    old_tempos = piece['tempo_map']
    old_clock = ScoreClock.from_piece(piece)
    count = len(piece['bars'])

    def position(beat, support=False):
        bar = int(beat // 4)
        within = beat - bar * 4
        if meter == '3/4':
            division = 2 if support else 4
            local = round(within * .75 * division) / division
            return bar * width + min(width - 1 / division, local)
        if meter == '6/8':
            return bar * width + min(2.5, round(within * .75 * 2) / 2)
        whole = math.floor(within)
        fraction = within - whole
        # Long-short eighths become quarter-eighth within a dotted pulse.
        local = whole * 1.5 + (fraction * 2 if fraction <= .5 else 1 + fraction - .5)
        return bar * width + min(5.5, round(local * 2) / 2)

    # 3/4 keeps quarter-note pace; 12/8 keeps the original dotted-quarter pace.
    multiplier = 1.5 if meter in ('6/8', '12/8') else 1.0
    tempos = [old_tempos[min(count * 4 - 1, int(q / width * 4))]['bpm'] * multiplier
              for q in range(count * width)]
    clock = ScoreClock.from_tempo_map(
        ({'beat': index, 'bpm': bpm} for index, bpm in enumerate(tempos)),
        end_beat=len(tempos),
    )
    def time_at(beat):
        return clock.seconds_at(beat).value
    def remap_time(seconds):
        # Pedal releases and resonance durations retain their relative bar position.
        beat = old_clock.beat_at(seconds).value
        return time_at(beat * width / 4)

    melodic_positions = {}
    if piece.get('character') == 'reverie' or meter == '6/8':
        # Quantization must not collapse a single melodic line into a chord.
        division = 8 if meter == '3/4' else 2
        for bar in range(count):
            lead = sorted((n for n in piece['notes'] if n['bar'] == bar and n['role'] == 'motif'
                           and 'native_local' not in n),
                          key=lambda n: n['beat'])
            if meter == '6/8' and len(lead) > 6:
                # Retain the head and arrival; omit interior weak subdivisions.
                keep = {round(i * (len(lead)-1) / 5) for i in range(6)}
                removed = {id(n) for i,n in enumerate(lead) if i not in keep}
                piece['notes'] = [n for n in piece['notes'] if id(n) not in removed]
                lead = [n for i,n in enumerate(lead) if i in keep]
            previous = -1
            for i, note in enumerate(lead):
                desired = round((position(note['beat']) - bar * width) * division)
                if (meter == '3/4' and piece['bars'][bar]['section'] == 'partial_answer'
                        and note['beat'] % 4 == 2 and note['pitch'] % 12 == piece['tonic']):
                    desired = 2 * division
                slot = min(width * division - len(lead) + i, max(previous + 1, desired))
                melodic_positions[id(note)] = bar * width + slot / division
                previous = slot

    for note in piece['notes']:
        support = note['role'].startswith('accompaniment') or note['role'] == 'flowing-pulse'
        beat = position(note['beat'], support)
        if meter == '3/4':
            section = piece['bars'][note['bar']]['section']
            if note['role'] == 'resolution' or (section == 'partial_answer' and
                    note['role'] == 'motif' and note['beat'] % 4 == 2 and
                    note['pitch'] % 12 == piece['tonic']):
                beat = note['bar'] * 3 + 2  # a clear third-beat arrival
            elif note['role'] == 'final-neighbor':
                beat = note['bar'] * 3 + 1.75
        if id(note) in melodic_positions:
            beat = melodic_positions[id(note)]
        if 'native_local' in note:
            beat = note['bar'] * width + note['native_local']
        micro = note['start'] - note['grid_time']
        old_end = note['start'] + note['duration']
        grid = time_at(beat)
        start = max(0.0, grid + micro)
        end = start + max(.045, remap_time(old_end) - remap_time(note['start']))
        if 'native_duration' in note:
            end = start + time_at(min(count*width,beat+note['native_duration'])) - grid
        note.update(beat=round(beat, 4), grid_time=round(grid, 6), start=round(start, 6),
                    duration=round(min(end, clock.duration.value) - start, 6))
        if support:
            note['role'] = 'accompaniment-waltz' if meter == '3/4' else 'accompaniment-compound'
            pulse = 1 if meter == '3/4' else 1.5
            on_pulse = abs(beat / pulse - round(beat / pulse)) < .001
            note['velocity'] = max(26, note['velocity'] - (0 if on_pulse else 5))
    if meter == '12/8' and piece['customization']['texture'] >= .5:
        # Fill selected rolling pulses with the missing middle eighth. The
        # quieter opening/retreat/coda retain space; a build gains motion.
        additions = []
        for i, bar in enumerate(piece['bars']):
            if bar['section'] not in ('opening_out', 'development'):
                continue
            support = [n for n in piece['notes'] if n['bar'] == i and
                       n['role'] == 'accompaniment-compound']
            occupied = {n['beat'] for n in support}
            for pulse in range(4):
                first = i * 6 + pulse * 1.5
                source = next((n for n in support if n['beat'] == first + 1), None)
                if first in occupied and first + .5 not in occupied and source:
                    beat = first + .5
                    grid = time_at(beat)
                    additions.append(dict(source, beat=beat, grid_time=round(grid, 6),
                                          start=round(grid + .004, 6),
                                          duration=round((time_at(beat + .5) - grid) * .7, 6),
                                          velocity=max(26, source['velocity'] - 3)))
        piece['notes'].extend(additions)
    # Quantization may bring two same-key events together. Prefer melody,
    # and release earlier fingers before retriggering a key.
    notes = sorted(piece['notes'], key=lambda n: (n['start'], n['pitch']))
    kept, active = [], {}
    for note in notes:
        previous = active.get(note['pitch'])
        if previous and previous['start'] + previous['duration'] > note['start']:
            gap = note['start'] - previous['start']
            if gap < .04:
                priority = lambda n: (n['role'] == 'resolution', n['role'] == 'motif', n['velocity'])
                if priority(previous) >= priority(note):
                    continue
                kept.remove(previous)
            else:
                previous['duration'] = round(gap - .012, 6)
        kept.append(note)
        active[note['pitch']] = note
    piece['notes'] = kept
    for pedal in piece['pedals']:
        pedal['time'] = round(remap_time(pedal['time']), 6)
    for i, bar in enumerate(piece['bars']):
        bar.update(start=round(time_at(i * width), 6), end=round(time_at((i+1) * width), 6),
                   tempo_bpm=tempos[i * width], phrase_span_beats=bar['phrase_span_beats'] * width / 4)
    piece.update(meter={'numerator': numerator, 'denominator': denominator},
                 tempo_map=[{'beat': i, 'bpm': bpm} for i, bpm in enumerate(tempos)],
                 bpm=piece['bpm'] * multiplier, duration=round(clock.duration.value, 6))
    piece['story']['rhythmic_setting'] = meter
    return piece
