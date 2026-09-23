"""Seeded harmonic journeys and bounded opening handovers.

Camelot's relative/adjacent-key principle motivates major/minor moves.
Modal moves use actual shared pitch classes, not invented Camelot labels.
"""
import copy
import math
import random
import statistics

from .tonality import SCALES, resolve_mode

POLICIES = ('smooth', 'shuffle')


def palette(tonic, mode):
    return {(tonic + x) % 12 for x in SCALES[mode]}


def region(tonic, mode):
    # Relative/modal tonics sharing one pitch collection occupy one region.
    return (tonic + {'major': 0, 'minor': 3, 'dorian': 10, 'mixolydian': 5, 'lydian': 7}[mode]) % 12


def triad(tonic, mode):
    return {(tonic + SCALES[mode][i]) % 12 for i in (0, 2, 4)}


def choose(seed, index, previous=None, fixed_mode=None):
    rng = random.Random(f'journey-v1:{seed}:{index}')
    if fixed_mode is not None and fixed_mode not in SCALES:
        raise ValueError(f'Unknown mode: {fixed_mode}')
    if previous is None:
        return dict(tonic=rng.randrange(12), mode=fixed_mode or resolve_mode(seed, 'auto', None),
                    relation='opening', shared_pitch_classes=7)
    tonic, mode = previous['tonic'], previous.get('mode', 'minor')
    old = palette(tonic, mode)
    recent = previous.get('journey', {}).get('recent', [])[-3:]
    regions = previous.get('journey', {}).get('regions', [region(tonic, mode)])[-16:]
    choices, weights = [], []
    for next_mode in SCALES:
        if fixed_mode is not None and next_mode != fixed_mode:
            continue
        for next_tonic in range(12):
            if (tonic, mode) == (next_tonic, next_mode):
                continue
            shared = len(old & palette(next_tonic, next_mode))
            if shared < 6 or not triad(tonic, mode) & triad(next_tonic, next_mode):
                continue
            # For tonal pairs, use actual relatives or same-mode fifths.
            tonal = mode in ('major','minor') and next_mode in ('major','minor')
            relative = (mode != next_mode and shared == 7)
            fifth = mode == next_mode and (next_tonic-tonic)%12 in (5,7)
            if tonal and not (relative or fifth):
                continue
            relation = 'relative' if tonal and relative else 'fifth' if fifth else 'shared_palette' if shared == 7 else 'modal_neighbour'
            weight = 3 if shared == 7 else 1
            if next_mode == mode: weight *= .65
            if next_mode == 'mixolydian': weight *= .55
            weight *= .35 ** sum(x['mode']==next_mode for x in recent)
            weight *= .15 ** sum(x['tonic']==next_tonic and x['mode']==next_mode for x in recent)
            weight /= (1 + regions.count(region(next_tonic, next_mode))) ** 2
            choices.append(dict(tonic=next_tonic,mode=next_mode,relation=relation,shared_pitch_classes=shared))
            weights.append(weight)
    return rng.choices(choices, weights=weights, k=1)[0]


def _pitch_classes(value):
    """Read pitch classes from optional saved bar support metadata."""
    if isinstance(value, dict):
        for key in ('harmonic_pitch_classes', 'pitch_classes', 'support_pitch_classes',
                    'pitches', 'notes', 'support', 'pitch', 'pitch_class', 'pc'):
            if key in value:
                return _pitch_classes(value[key])
        return set()
    if not isinstance(value, (list, tuple, set)):
        return set()
    result = set()
    for pitch in value:
        if isinstance(pitch, (int, float)) and not isinstance(pitch, bool):
            result.add(int(pitch) % 12)
        elif isinstance(pitch, dict):
            result.update(_pitch_classes(pitch))
    return result


def _bar_support(score, first):
    """Find the realized harmonic support at a score boundary when saved."""
    if not isinstance(score, dict):
        return set()
    bars = score.get('bars')
    if not isinstance(bars, (list, tuple)) or not bars:
        return set()
    bar = bars[0] if first else bars[-1]
    if not isinstance(bar, dict):
        return set()

    # Newer scores may save the actual members, which is more informative
    # than reconstructing a tonic triad (especially for non-tonic openings).
    for key in ('harmonic_pitch_classes', 'support_pitch_classes', 'harmonic_support',
                'support_pitches', 'chord_pitches', 'support'):
        support = _pitch_classes(bar.get(key))
        if support:
            return support

    # Existing scores record the bar root and chord.  Reconstruct the actual
    # mode-native chord quality from its scale degree; treating every saved
    # root as a tonic major/minor triad would misread, for example, vi.
    root = bar.get('root')
    tonic, mode = score.get('tonic'), score.get('mode', 'minor')
    if (isinstance(root, (int, float)) and not isinstance(root, bool)
            and isinstance(tonic, (int, float)) and not isinstance(tonic, bool)
            and mode in SCALES):
        relative = (int(root) - int(tonic)) % 12
        try:
            degree = SCALES[mode].index(relative)
        except ValueError:
            degree = None
        if degree is not None:
            offsets = (0, 2, 4)
            support = {(int(tonic) + SCALES[mode][(degree + offset) % 7]) % 12
                       for offset in offsets}
            if str(bar.get('chord', '')).endswith('7'):
                support.add((int(tonic) + SCALES[mode][(degree + 6) % 7]) % 12)
            return support

    # A score produced by an intermediate engine may not have root metadata,
    # but can still have tagged support notes.  Avoid melodic notes here: they
    # are not reliable evidence of the chord used for a handover.
    bar_index = 0 if first else len(bars) - 1
    notes = score.get('notes')
    support = set()
    if isinstance(notes, (list, tuple)):
        for note in notes:
            if not isinstance(note, dict) or note.get('bar') != bar_index:
                continue
            role = note.get('role', '')
            if role == 'bass' or role == 'tonal-support' or str(role).startswith('accompaniment'):
                support.update(_pitch_classes([note.get('pitch')]))
    return support


def _boundary_support(score, first):
    support = _bar_support(score, first)
    if support:
        return support
    if not isinstance(score, dict):
        return set()
    tonic, mode = score.get('tonic'), score.get('mode', 'minor')
    if isinstance(tonic, (int, float)) and not isinstance(tonic, bool) and mode in SCALES:
        return triad(int(tonic), mode)
    return set()


def transition_gap(previous, following):
    """Complete key releases before a new opening; let compatible decay continue."""
    # Prefer the saved boundary bars.  A harmonic behavior can intentionally
    # open away from tonic, so comparing only score-level tonic triads can
    # understate the rub at a handover.  Decision dictionaries and old scores
    # without bars do not reveal the next opening; use the longer conservative
    # gap until that score has been composed and its boundary is available.
    if not isinstance(following, dict) or not following.get('bars'):
        return 1.25
    old = _boundary_support(previous, first=False)
    new = _boundary_support(following, first=True)
    # A semitone between chord tones deserves more decay before the new attack.
    rub = any((a-b)%12 in (1,11) for a in old for b in new)
    return 1.25 if rub else .55


def prepare(piece, previous, decision, planner_seed, index):
    """Preserve pitches/form; ease tempo and touch into the new piece over 8 bars."""
    piece = copy.deepcopy(piece)
    recent = [] if previous is None else previous.get('journey', {}).get('recent', [])[-3:]
    regions = [] if previous is None else previous.get('journey', {}).get('regions', [region(previous['tonic'], previous.get('mode', 'minor'))])[-15:]
    meta = dict(policy='smooth',version=2,planner_seed=planner_seed,index=index,
                **decision, regions=regions+[region(piece['tonic'],piece['mode'])], recent=recent+[dict(tonic=piece['tonic'],mode=piece['mode'])])
    piece['journey'] = meta
    if previous is None:
        meta['opening_tempo_ratio']=1.0
        meta['opening_velocity_shift']=0
        return piece
    meta['gap_before_seconds'] = transition_gap(previous,piece)
    width = piece['meter']['numerator']*4/piece['meter']['denominator']
    old_tempo = [x['bpm'] for x in piece['tempo_map']]
    # Compare ordinary return pace, not the deliberately broadened last beat.
    previous_bars = previous['bars'][-8:-2] or previous['bars']
    a,b = previous_bars[0]['start'],previous_bars[-1]['end']
    count = len(previous_bars)*previous['meter']['numerator']*4/previous['meter']['denominator']
    previous_pulse = count*60/(b-a)
    # 12/8's felt pulse is a dotted quarter.
    old_unit = 1.5 if previous['meter']['denominator']==8 else 1
    new_unit = 1.5 if piece['meter']['denominator']==8 else 1
    target = previous_pulse/old_unit*new_unit
    opening = statistics.median(old_tempo[:round(width*4)])
    ratio = max(.8,min(1.25,target/opening))
    meta['opening_tempo_ratio'] = ratio
    horizon = min(len(old_tempo),round(width*8))
    new_tempo = [round(t*(1+(ratio-1)*(.5+.5*math.cos(math.pi*min(1,i/max(1,horizon-1))))),4)
                 if i < horizon else t for i,t in enumerate(old_tempo)]
    old_clock,new_clock = [0.0],[0.0]
    for old,new in zip(old_tempo,new_tempo):
        old_clock.append(old_clock[-1]+60/old)
        new_clock.append(new_clock[-1]+60/new)
    import numpy as np
    def remap(t): return float(np.interp(t,old_clock,new_clock))
    previous_lead=[n['velocity'] for n in previous['notes'] if n['bar']>=len(previous['bars'])-4 and n['role'] in ('motif','resolution')]
    new_lead=[n['velocity'] for n in piece['notes'] if n['bar']<4 and n['role']=='motif']
    shift = max(-8,min(8,round(statistics.mean(previous_lead)-statistics.mean(new_lead)))) if previous_lead and new_lead else 0
    meta['opening_velocity_shift']=shift
    for n in piece['notes']:
        micro=n['start']-n['grid_time']
        end=remap(n['start']+n['duration'])
        n['grid_time']=round(remap(n['grid_time']),6)
        n['start']=round(max(0,n['grid_time']+micro),6)
        n['duration']=round(max(.01,end-n['start']),6)
        amount=max(0,1-n['beat']/horizon)
        n['velocity']=max(26,min(104,n['velocity']+round(shift*amount)))
    for i,bar in enumerate(piece['bars']):
        bar['start'],bar['end']=round(remap(bar['start']),6),round(remap(bar['end']),6)
        bar['tempo_bpm']=new_tempo[round(i*width)]
    for event in piece['pedals']:
        boundary=min(range(len(piece['bars'])+1),key=lambda i:abs(old_clock[round(i*width)]-event['time']))
        offset=event['time']-old_clock[round(boundary*width)]
        event['time']=round(max(0,min(new_clock[-1],new_clock[round(boundary*width)]+offset
                                    if abs(offset)<=.2 else remap(event['time']))),6)
    piece['duration']=round(new_clock[-1],6)
    for item,bpm in zip(piece['tempo_map'],new_tempo):item['bpm']=bpm
    # Remapping must not let unchanged microtiming cause held-key collisions.
    from .composition import _release_wide_left_hand_spans
    active={}
    for n in sorted(piece['notes'],key=lambda n:n['start']):
        old=active.get(n['pitch'])
        if old is not None and old['start']+old['duration']>n['start']:
            old['duration']=round(max(0,n['start']-old['start']),6)
        active[n['pitch']]=n
    return _release_wide_left_hand_spans(piece)
