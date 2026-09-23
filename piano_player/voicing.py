"""Conservative separation of the foreground from optional supporting voices."""
from bisect import bisect_left, bisect_right

LEAD_ROLES = frozenset(('motif', 'resolution', 'appoggiatura', 'melodic-figure'))
OPTIONAL_ROLES = frozenset(('melody-harmony', 'inner-answer', 'counter-melody', 'tonal-support'))


def _optional(note):
    return (note['role'] in OPTIONAL_ROLES or
            note['role'].startswith(('accompaniment', 'flowing-pulse')))


def sustained_ends(piece):
    """MIDI sustain windows, excluding the instrument's acoustic release tail."""
    pedals = sorted(piece['pedals'], key=lambda event: event['time'])
    times = [event['time'] for event in pedals]
    releases = [event['time'] for event in pedals if event['value'] < 64]
    ends = []
    for note in piece['notes']:
        end = note['start'] + note['duration']
        index = bisect_right(times, end) - 1
        if index >= 0 and pedals[index]['value'] >= 64:
            release = bisect_left(releases, end)
            end = releases[release] if release < len(releases) else piece['duration']
        ends.append(end)
    return ends


def conflicting_support(piece):
    """Optional note indices sustaining a direct semitone against the lead.

    Brief crossings under 120 ms remain available. This is a specific voicing
    rule, not a ban on melodic half steps or a universal dissonance detector.
    """
    notes = piece['notes']
    ends = sustained_ends(piece)
    active = []
    conflicts = set()
    for index in sorted(range(len(notes)), key=lambda i: notes[i]['start']):
        note = notes[index]
        active = [i for i in active if ends[i] > note['start']]
        for other in active:
            earlier = notes[other]
            if (abs(note['pitch'] - earlier['pitch']) != 1
                    or min(ends[index], ends[other]) - note['start'] < .12):
                continue
            if note['role'] in LEAD_ROLES and _optional(earlier):
                conflicts.add(other)
            elif earlier['role'] in LEAD_ROLES and _optional(note):
                conflicts.add(index)
        active.append(index)
    return conflicts


def protect_melody(piece):
    """Separate conflicting support; retain bass, lead and written ornaments."""
    # Decide at the slowest supported Pace, where short keys are most likely
    # to catch the pedal. Keep fixed-millisecond articulation and pedal offsets
    # fixed. Thus changing Pace alone does not change the selected voicing.
    factor = (.8 + .4 * piece['customization']['pace']) / .8
    boundaries = [bar['start'] for bar in piece['bars']] + [piece['duration']]
    pedals = []
    for pedal in piece['pedals']:
        boundary = min(boundaries, key=lambda time: abs(time - pedal['time']))
        offset = pedal['time'] - boundary
        time = boundary * factor + offset if abs(offset) <= .2 else pedal['time'] * factor
        pedals.append(dict(pedal, time=max(0., time)))
    notes = [dict(note, start=note['grid_time'] * factor + note['start'] - note['grid_time'],
                  duration=note['duration'] * factor) for note in piece['notes']]
    reference = dict(piece, notes=notes, pedals=pedals, duration=piece['duration'] * factor)
    conflicts = conflicting_support(reference)
    ends = sustained_ends(reference)
    right_hand = LEAD_ROLES | OPTIONAL_ROLES | {'suspension-preparation', 'suspension',
                                               'suspension-resolution', 'final-neighbor'}
    for index in sorted(conflicts):
        note = notes[index]
        if index not in conflicts or note['role'] != 'tonal-support':
            continue
        # Move the quality voicing together. Moving only one tone could turn
        # a comfortable chord into an impossible simultaneous left-hand span.
        group = {i for i, other in enumerate(notes) if other['role'] == 'tonal-support'
                 and other['bar'] == note['bar'] and other['beat'] == note['beat']}
        feasible = True
        for i in group:
            current = notes[i]
            pitch = current['pitch'] - 12
            if pitch < 29:
                feasible = False
                break
            for j, other in enumerate(notes):
                if j in group or j in conflicts:
                    continue
                overlap = min(ends[i], ends[j]) - max(current['start'], other['start'])
                keys = min(current['start'] + current['duration'],
                           other['start'] + other['duration']) - max(current['start'], other['start'])
                if (overlap > .001 and (other['pitch'] == pitch or
                    (other['role'] in LEAD_ROLES and abs(other['pitch'] - pitch) <= 1))
                    or keys > .001 and other['role'] not in right_hand and
                    abs(other['pitch'] - pitch) > 16):
                    feasible = False
                    break
        if feasible:
            for i in group:
                piece['notes'][i]['pitch'] = notes[i]['pitch'] = notes[i]['pitch'] - 12
                conflicts.discard(i)
    piece['notes'] = [note for index, note in enumerate(piece['notes']) if index not in conflicts]
    piece['notes'].sort(key=lambda note: (note['start'], note['pitch'], note['role']))
    return piece
