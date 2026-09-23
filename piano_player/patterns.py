"""Phrase-scale accompaniment, realized directly in the chosen meter.

Generic piano vocabulary, not excerpts from songs. Provenance and application
rules live in docs/PHRASE_VARIETY.md. Harmony remains owned by harmony.py.
"""
from dataclasses import dataclass
from itertools import groupby
import random

from .role_policy import is_mobile, is_protected_bar
from .score_clock import ScoreClock


@dataclass(frozen=True)
class Pattern:
    family: str
    shape: tuple
    voicing: str = 'close'
    motion: str = 'even'
    cycle_bars: int = 1


# Indices address an ordered voicing, NOT independently octave-folded PCs.
# A tuple is one atomic chord attack: thinning must never split its voices.
PATTERNS = {
    'ostinato-arch': Pattern('ostinato', (0,1,2,1, 1,2,2,3), cycle_bars=2),
    'ostinato-journey': Pattern('ostinato', (0,1,2,1, 1,2,2,3, 2,3,2,1, 1,2,1,0), cycle_bars=4),
    'open-rise': Pattern('open-arpeggio', (0, 1, 2, 3), 'open'),
    'open-rock': Pattern('open-arpeggio', (0, 1, 2, 1), 'open'),
    'open-tenth': Pattern('open-arpeggio', (0, 1, 3, 1), 'open'),
    'open-wave': Pattern('open-arpeggio', (0, 1, 2, 3, 2, 1), 'open'),
    'triad-rise': Pattern('triad-arpeggio', (0, 1, 2, 3)),
    'triad-fall': Pattern('triad-arpeggio', (3, 2, 1, 0)),
    'triad-arch': Pattern('triad-arpeggio', (0, 1, 2, 3, 2, 1)),
    'alberti': Pattern('broken-chord', (0, 2, 1, 2)),
    'inverted-rock': Pattern('broken-chord', (0, 1, 2, 1), 'inverted'),
    'upper-rock': Pattern('broken-chord', (0, 1, 2, 1, 2, 1, 0, 1), 'inverted'),
    'bass-dyad': Pattern('alternating-chord', (0, (1, 2))),
    'dyad-rock': Pattern('alternating-chord', ((1, 2), 0)),
    'split-chord': Pattern('alternating-chord', ((0, 2), (1, 3))),
    'held-chord': Pattern('chordal', ((0, 1, 2),), 'inverted', 'held'),
    'pulsed-chord': Pattern('chordal', ((0, 1, 2),), 'inverted', 'pulse'),
    'offbeat-chord': Pattern('chordal', ((0, 1, 2),), 'inverted', 'offbeat'),
    'rolled-chord': Pattern('chordal', ((0, 1, 2),), 'inverted', 'rolled'),
    'chord-to-flow': Pattern('hybrid', ((0, 1, 2), 1, 2, 3, 2), 'close', 'unfold'),
    'flow-to-chord': Pattern('hybrid', (0, 1, 2, 3, (0, 1, 2)), 'close', 'settle'),
    'waltz-chord': Pattern('alternating-chord', ((1, 2),), 'close', 'waltz'),
}

# Quiet characters can sustain an entire figure without becoming busy. More
# active characters may establish an ostinato immediately, below the melody.
HOME = {
    'spacious': ('held-chord', 'rolled-chord', 'open-rise', 'open-tenth', 'bass-dyad', 'flow-to-chord'),
    'unfolding': ('held-chord', 'rolled-chord', 'open-rock', 'open-tenth', 'chord-to-flow'),
    'lyrical': ('open-rock', 'open-tenth', 'inverted-rock', 'bass-dyad', 'dyad-rock', 'rolled-chord', 'flow-to-chord'),
    'flowing': ('open-wave', 'triad-arch', 'triad-rise', 'triad-fall', 'alberti', 'inverted-rock', 'chord-to-flow'),
    'driving': ('alberti', 'upper-rock', 'triad-rise', 'split-chord', 'pulsed-chord', 'offbeat-chord', 'dyad-rock'),
    'reverie': ('inverted-rock', 'open-rock', 'open-tenth', 'triad-arch', 'bass-dyad', 'chord-to-flow'),
}
MOVING = ('ostinato-arch', 'ostinato-journey', 'open-rise', 'open-wave', 'triad-rise', 'triad-fall', 'triad-arch', 'alberti',
          'inverted-rock', 'upper-rock', 'split-chord', 'pulsed-chord', 'offbeat-chord',
          'chord-to-flow', 'flow-to-chord', 'bass-dyad', 'dyad-rock')
QUIET = ('held-chord', 'rolled-chord', 'open-rock', 'bass-dyad', 'flow-to-chord')


def plan_patterns(plan, seed, style, meter):
    """Choose a small palette for the piece; hold it across melodic variation.

    A new development figure can enter only when the existing variation
    coordinator assigns accompaniment the changing layer. Refrains recover
    the home figure, episodes contrast it. Protected arrivals retain their
    existing sparse support. No random draws enter the melody/harmony RNG.
    """
    rng = random.Random(f'phrase-patterns-v1:{seed}:{style}:{meter}')
    home_pool = HOME[style] + ('ostinato-arch', 'ostinato-journey') + (('waltz-chord',) if meter == '3/4' else ())
    home = 'waltz-chord' if style == 'reverie' and meter == '3/4' else rng.choice(home_pool)
    moving_pool = tuple(n for n in MOVING if PATTERNS[n].family != PATTERNS[home].family)
    moving = rng.choice(moving_pool)
    quiet = rng.choice(tuple(n for n in QUIET if n != home))
    episode_number = 0
    for _, grouped in groupby(plan, key=lambda b: b['blueprint_section']):
        section = list(grouped)
        role = section[0]['section']
        name = home
        if is_mobile(role):
            name = moving
            if episode_number:
                name = rng.choice(tuple(n for n in moving_pool if n != moving))
            episode_number += 1
        elif role == 'release':
            name = quiet
        for item in section:
            if (item.get('variation_axis') == 'accompaniment' and item['local'] % 4 == 0):
                name = rng.choice(tuple(n for n in moving_pool if n != name))
            protected = is_protected_bar(
                role, local=item['local'], length=item['length'],
                crest_window=item.get('crest_window', False))
            if role == 'release' and item.get('crest_window'):
                name = plan[item['bar']-1]['accompaniment_pattern'] or name
            elif role == 'release':
                name = quiet
            item['accompaniment_pattern'] = None if protected else name
            item['accompaniment_family'] = 'arrival' if protected else PATTERNS[name].family
            item['accompaniment_version'] = 1
    return {'home': home, 'moving': moving, 'release': quiet, 'version': 1}


def pattern_events(name, meter, *, slow=False, phase=0):
    """Native-meter (beat, tones, duration, accent, roll) attack groups.

    Open/triad arches in 3/4 complete six eighths; in compound time they
    complete six-note waves. Slow triple arches span two measures. Other
    shapes cycle on the meter's regular eighth or quarter pulse.
    """
    p = PATTERNS[name]
    width = {'4/4': 4., '3/4': 3., '12/8': 6., '6/8': 3.}[meter]
    pulse = 1.5 if meter in ('6/8', '12/8') else 1.
    events = []
    if p.motion in ('held', 'rolled'):
        events = [(0., p.shape[0], width * .88, 0)]
    elif p.motion == 'waltz':
        events = [(beat * pulse, p.shape[0], pulse * .65, -2) for beat in range(1, int(width/pulse))]
    elif p.motion in ('pulse', 'offbeat'):
        offset = pulse * (2/3 if meter in ('6/8', '12/8') else .5) if p.motion == 'offbeat' else 0
        count = int(width/pulse)
        events = [(i*pulse + offset, p.shape[0], pulse*.55, 0 if i == 0 else -3)
                  for i in range(count) if not slow or i % 2 == 0]
    elif p.motion in ('unfold', 'settle'):
        # Chord and arpeggio share the foreground over a full bar, instead of
        # being two independent layers stacked at full density.
        slots = ([0., width/2, width/2+.5, width-.5] if slow else
                 [0., width/2, width/2+.5, width-1, width-.5])
        slots = sorted(set(x for x in slots if 0 <= x < width))
        if p.motion == 'settle':
            slots = sorted(set([0., .5, 1., 1.5, width/2]))
        for i, beat in enumerate(slots):
            tone = p.shape[min(i, len(p.shape)-1)]
            if p.motion == 'settle' and i == len(slots)-1:
                tone = p.shape[-1]
            end = slots[i+1] if i+1 < len(slots) else width
            events.append((beat, tone, (end-beat)*.85, -2 if i else 1))
    else:
        if p.cycle_bars > 1:
            # Four anchor slots per bar; compound duple uses six eighths with
            # a retained two-pulse accent. A slow setting keeps both pulses.
            count = (3 if meter == '3/4' else 2) if slow else (6 if meter in ('3/4', '6/8') else 4)
            step = width / count
            shape = p.shape[(phase % p.cycle_bars)*4:(phase % p.cycle_bars+1)*4]
            for i in range(count):
                tone = shape[min(3, i*4//count)]
                accent = 1 if i == 0 else -1 if meter == '6/8' and i*step == 1.5 else -3
                events.append((i*step, tone, step*.78, accent))
            return [dict(beat=b, tones=(t,), duration=d, accent=a, roll=0.) for b,t,d,a in events]
        chordal = p.family == 'alternating-chord'
        step = pulse if slow or chordal else .5
        count = round(width / step)
        # A six-note wave fits triple/compound meter exactly. In 4/4 give it
        # a regular eight-note contour; do not truncate at a random point.
        shape = p.shape
        if len(shape) == 6 and meter == '4/4':
            shape = shape[:4] + (shape[3],) + shape[4:] + (shape[0],)
        start = phase * count if slow and meter == '3/4' and len(shape) == 6 else 0
        for i in range(count):
            tone = shape[(start+i) % len(shape)]
            accent = 1 if i == 0 else -1 if meter == '6/8' and i*step == 1.5 else -3
            events.append((i*step, tone, step*.78, accent))
    return [dict(beat=b, tones=t if isinstance(t, tuple) else (t,), duration=min(d, width-b),
                 accent=a, roll=.014 if p.motion == 'rolled' else 0.)
            for b,t,d,a in events]


def voice_pattern(pcs, name, previous=None):
    """Ordered chord tones, compact inversions or open fifth/octave/tenth.

    The same pitch tuple is used for an entire bar. Common-tone retention and
    minimum travel choose inversions; chord qualities come only from the plan.
    """
    p = PATTERNS[name]
    root, third, fifth = pcs[:3]
    candidates = []
    for base in range(43, 56):
        if base % 12 != root:
            continue
        third_pitch = base + (third-root) % 12
        fifth_pitch = base + (fifth-root) % 12
        if p.voicing == 'open':
            candidates.append((base, fifth_pitch, base+12, third_pitch+12))
        else:
            triad = (base, third_pitch, fifth_pitch)
            rotations = range(3) if p.voicing == 'inverted' else (0,)
            for rotation in rotations:
                ordered = triad[rotation:] + tuple(x+12 for x in triad[:rotation])
                candidates.append(ordered + (ordered[0]+12,))
    candidates = [v for v in candidates if max(v) <= 71]
    target = previous or (48, 52, 55, 60)
    return min(candidates, key=lambda v: (sum(abs(a-b) for a,b in zip(v,target)), v))


def refresh_pattern_pedals(piece):
    """Resolve planned accompaniment repedals before either hand is voiced."""
    for bar, info in enumerate(piece['bars']):
        if bar and info.get('accompaniment_pattern') and not any(
                p['value']==0 and abs(p['time']-info['start']) < .2 for p in piece['pedals']):
            piece['pedals'].extend([dict(time=round(max(0,info['start']-.09),6),value=0),
                                    dict(time=round(info['start']+.115,6),value=127)])
    piece['pedals'].sort(key=lambda p:(p['time'],p['value']))


def realize_patterns(piece, harmonies, arrangement=None, *, active_right_bars=None):
    """Render planned accompaniment after meter conversion, before expression.

    Keep true chord groups and ordered arpeggios. The existing pedal-aware
    melody guard and physical release pass run afterward on the final score.
    """
    meter = f"{piece['meter']['numerator']}/{piece['meter']['denominator']}"
    width = piece['meter']['numerator'] * 4 / piece['meter']['denominator']
    clock = ScoreClock.from_piece(piece)
    seconds = lambda beat: clock.seconds_at(beat).value
    notes = piece['notes']
    planned = {i for i,b in enumerate(piece['bars']) if b.get('accompaniment_pattern')}
    refresh_pattern_pedals(piece)
    notes[:] = [n for n in notes if not (n['bar'] in planned and
               (n['role'].startswith('accompaniment') or n['role'] == 'flowing-pulse'))]
    amount = piece['customization']['texture']
    # Pattern occupancy is a score choice.  At this stage the performed clock
    # already reflects Pace, so comparing its seconds directly lets a fixed
    # 12 ms collision margin remove an attack only at faster settings.  Use a
    # slow-pace reference for this gate; the emitted timing and safety pass
    # remain in the actual performed clock afterward.
    pace = piece.get('customization', {}).get('pace', .5)
    pace_factor = (.8 + .4 * pace) / .8

    def reference_window(note):
        # The onset offset is deliberate fixed-millisecond microtiming and
        # must stay fixed while the score clock is normalized.
        start = note['grid_time'] * pace_factor + note['start'] - note['grid_time']
        return start, start + note['duration'] * pace_factor

    basses = {n['bar']: n['pitch'] for n in notes if n['role'] == 'bass'}
    previous = None
    for bar in sorted(planned):
        info = piece['bars'][bar]
        name = info['accompaniment_pattern']
        if bar == 0 or info['blueprint_section'] != piece['bars'][bar-1]['blueprint_section']:
            previous = None
        voicing = voice_pattern(harmonies[bar], name, previous)
        previous = voicing
        if amount == 0 or info['density'] == 0:
            continue
        slow = (piece['character'] == 'spacious' or amount < .35 or
                (piece['character'] == 'unfolding' and info['section'] in ('question','partial_answer')))
        phase = piece['story']['plan'][bar]['local']
        events = pattern_events(name, meter, slow=slow, phase=phase)
        if (arrangement is not None and arrangement.for_bar(bar).left_activity == 'half-density'
                and (active_right_bars is None or bar in active_right_bars)):
            # Thin whole attack groups before voicing, preserving displaced
            # chord pulses and the characteristic two waltz chord attacks.
            if not slow and PATTERNS[name].family not in ('chordal', 'alternating-chord'):
                events = events[::2]
                info['hand_coordination'] = 'right-active-left-half-density'
        bass = basses.get(bar)
        if events and events[0]['beat'] == 0 and bass is not None:
            first = [voicing[t] for t in events[0]['tones']]
            if max(first) > bass+16 and min(voicing)-12 >= 29:
                voicing = tuple(p-12 for p in voicing)
        info['accompaniment_voicing'] = list(voicing)
        info['ostinato_cycle_bars'] = PATTERNS[name].cycle_bars
        info['ostinato_phase'] = phase % PATTERNS[name].cycle_bars
        for index, event in enumerate(events):
            # Texture removes complete attacks, not individual chord members.
            # At the minimum nonzero setting, retain a complete first gesture.
            if amount < .2 and event['beat'] >= width/2:
                continue
            beat = bar*width + event['beat']
            grid = seconds(beat)
            length = seconds(min((bar+1)*width, beat+event['duration'])) - grid
            pitches = [voicing[t] for t in event['tones']]
            if amount > .75 and index % 2 == 0 and len(pitches) == 1:
                partner = voicing[(event['tones'][0]+1) % 3]
                if partner not in pitches:
                    pitches.append(partner)
            if amount > .75 and len(pitches) > 1 and voicing[3] not in pitches:
                pitches.append(voicing[3])
            if event['beat'] == 0 and bass is not None:
                while max(pitches) > bass+16 and min(pitches)-12 >= 29:
                    pitches = [p-12 for p in pitches]
            velocity = round(37 + info['tension']*22 + event['accent']
                             - (3 if len(pitches)>1 else 0)
                             + (piece['customization']['touch']-.5)*12)
            role = ('accompaniment-waltz' if meter == '3/4' else
                    'accompaniment-compound' if meter in ('6/8', '12/8') else f'accompaniment-{name}')
            for order, pitch in enumerate(pitches):
                micro = .006 + order*event['roll']
                notes.append(dict(pitch=pitch, velocity=max(26, min(80, velocity)),
                                  start=round(grid+micro,6), grid_time=round(grid,6),
                                  duration=round(max(.025,length-micro),6), beat=round(beat,4),
                                  role=role, bar=bar, accompaniment_pattern=name))
    # Added support yields to all existing foreground notes; never truncate a
    # melody to fit an accompaniment retrigger. Same-key support is merged.
    foreground = [n for n in notes if 'accompaniment_pattern' not in n]
    kept = list(foreground)
    occupied = {}
    for n in foreground:
        occupied.setdefault(n['pitch'], []).append(n)
    for note in sorted((n for n in notes if 'accompaniment_pattern' in n), key=lambda n:n['start']):
        note_start, note_end = reference_window(note)
        if any(n['pitch'] == note['pitch']
               and reference_window(n)[0] < note_end + .012
               and reference_window(n)[1] > note_start - .012
               for n in occupied.get(note['pitch'], ())):
            continue
        kept.append(note)
        occupied.setdefault(note['pitch'], []).append(note)
    piece['notes'] = sorted(kept, key=lambda n:(n['start'],n['pitch'],n['role']))
    piece['pedals'].sort(key=lambda p:(p['time'],p['value']))
    return piece
