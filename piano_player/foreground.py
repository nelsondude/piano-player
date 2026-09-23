"""First-class right-hand ideas, planned before harmony and note realization.

An idea supplies the melody's actual events. Legacy melodic ornamentation is
still available for the melodic-line family; it is not used to fill these ideas.
"""
import hashlib
import random

FAMILIES = ('auto', 'melody', 'arpeggios', 'chords', 'pedal')
LABELS = {'melody':'Melodic line', 'arpeggios':'Arpeggios', 'chords':'Voiced chords',
          'pedal':'Held top note'}
CONTOURS = {
    'arch': (0, 1, 2, 3, 2, 1),
    'rise-turn': (0, 1, 2, 1, 3, 2),
    'fall-return': (2, 1, 0, 1, 2, 3),
}


# Chord-tone indices, independent of meter and the realized chord's cardinality.
ARP_SHAPES = {
    'rising': {'up-three': (0,1,2), 'up-four': (0,1,2,3)},
    'falling': {'down-three': (2,1,0), 'down-four': (3,2,1,0)},
    'wave': {'arch': (0,1,2,3,2,1), 'valley': (3,2,1,0,1,2),
             'rise-turn': (0,1,2,1,3,2)},
    'rolling': {'rolling-up': (0,1,2,1,2,3), 'rolling-down': (1,2,3,0,1,2),
                'falling-roll': (3,2,1,2,1,0)},
    'anchored': {'thumb': (0,1,0,2,0,3), 'pinky': (3,0,3,1,3,2),
                 'held-top': (3,0,1,2,0,1)},
    'expanding': {'converge': (0,3,1,2), 'diverge': (1,2,0,3),
                  'converge-diverge': (0,3,1,2,1,3)},
    'irregular': {'fixed-order': (0,2,1,3)},
}
SHAPE_LABELS = {'auto': 'Auto', 'rising': 'Rising', 'falling': 'Falling',
                'wave': 'Wave', 'rolling': 'Rolling', 'anchored': 'Anchored',
                'expanding': 'Converging / diverging', 'irregular': 'Fixed irregular'}
CHORD_SHAPE_LABELS = {'auto': 'Auto', 'block': 'Block chords',
                      'spread': 'Spread chords', 'thumb-dyad': 'Thumb then upper pair',
                      'dyad-thumb': 'Upper pair then thumb', 'roll-up': 'Roll upward',
                      'roll-down': 'Roll downward'}


def chord_plan(rng, preference):
    shape = (rng.choice(('block', 'spread', 'thumb-dyad', 'dyad-thumb',
                         'roll-up', 'roll-down')) if preference == 'auto' else preference)
    contrasts = {'block':'thumb-dyad', 'spread':'dyad-thumb',
                 'thumb-dyad':'spread', 'dyad-thumb':'roll-up',
                 'roll-up':'spread', 'roll-down':'thumb-dyad'}
    return dict(chord_shape=shape, chord_shape_contrast=contrasts[shape],
                chord_shape_preference=preference,
                chord_color=rng.random() < .8)


def arpeggio_plan(rng, preference):
    shape = rng.choice(tuple(ARP_SHAPES)) if preference == 'auto' else preference
    name = rng.choice(tuple(ARP_SHAPES[shape]))
    order = ARP_SHAPES[shape][name]
    if shape == 'irregular':
        order = tuple(rng.sample(range(4),4))
        while order in ((0,1,2,3),(3,2,1,0)):
            order = tuple(rng.sample(range(4),4))
    # One signature per piece; phrase development never re-randomizes its notes.
    return dict(shape=shape, shape_preference=preference, contour=name, order=order,
                travel=rng.choice(('stationary','stationary','climb','descend','expand')),
                rhythm=rng.choices(('even','landing','breath'),(6,2,1))[0],
                cycle=rng.choice(('continuous','continuous','bar')),
                color=rng.random() < .7, strand=rng.choice(('none','upper','inner')))


def travel_offset(travel, cycle):
    # Return through the same register after a bounded excursion. No modulo
    # folding of individual notes: the entire cell moves together.
    path = (0,1,2,1) if travel == 'climb' else (2,1,0,1) if travel == 'descend' else (1,0,1,2)
    return 0 if travel == 'stationary' else path[cycle % len(path)]


def arpeggio_events(idea, span, operation, variant):
    width = {'4/4':4., '3/4':3., '6/8':3., '12/8':6.}[idea['meter']]
    pulse = 1.5 if idea['meter'] in ('6/8','12/8') else 1.
    order = idea['order']
    length = len(order)
    cycle_slots = length + (idea['rhythm'] != 'even')
    slots_per_bar = round(width*2)
    events = []
    total = int(span/4)*slots_per_bar
    for slot in range(total):
        bar, within = divmod(slot, slots_per_bar)
        phase = within if idea['cycle'] == 'bar' else slot
        cell, step = divmod(phase,cycle_slots)
        if idea['cycle'] == 'bar':
            cell += bar*((slots_per_bar+cycle_slots-1)//cycle_slots)
        # Preserve every pitch in the cell. The extra slot holds its last
        # note or leaves a breath; rhythm never deletes the defining endpoint.
        if step == length:
            continue
        rank = order[step]
        if cell > 0 and (variant or operation in ('sequence','episode-continuation')):
            # Development changes register, preserving directional identities.
            displacement = 1 if (cell+variant)%2 else 0
        else:
            displacement = 0
        rank += travel_offset(idea['travel'],cell) + displacement
        local = within*.5
        duration = .9 if step == length-1 and idea['rhythm'] == 'landing' else .42
        duration = min(duration,width-local)
        held = idea['contour'] == 'held-top' and step == 0
        if held:
            duration = min(cycle_slots*.5-.08,width-local)
        accent = 3 if within == 0 else 1 if abs(local/pulse-round(local/pulse)) < 1e-6 else -2
        if (idea['strand'] == 'upper' and order[step] == max(order)
                or idea['strand'] == 'inner' and order[step] == 1):
            accent += 5
        events.append(dict(beat=bar*4+source_position(local,idea['meter']),
            degree=chord_degree(rank), duration=duration*4/width, accent=accent,
            foreground_family='arpeggios', foreground_rank=rank,
            foreground_cell=cell, foreground_step=step, foreground_held=held,
            native_local=local,native_duration=duration))
    return events


def select_idea(theme, seed, preference, meter, arpeggio_shape="auto", chord_shape="auto"):
    rng = random.Random(f'foreground-idea-v1:{seed}')
    family = (rng.choices(('melody', 'arpeggios', 'chords', 'pedal'),
                          weights=(4, 3, 2, 1), k=1)[0]
              if preference == 'auto' else preference)
    if family == 'melody':
        return dict(theme, foreground_idea=dict(family=family, preference=preference, version=1))
    contour = rng.choice(tuple(CONTOURS))
    idea = dict(family=family, preference=preference, contour=contour, meter=meter,
                inversion=rng.randrange(3), pedal_degree=rng.choice((0, 4)), version=1)
    if family == 'arpeggios':
        idea.update(arpeggio_plan(rng, arpeggio_shape))
        idea['version'] = 2
    elif family == 'chords':
        idea.update(chord_plan(rng, chord_shape))
        idea['version'] = 2
    return build_theme(dict(theme, foreground_idea=idea), 8)


def source_position(local, meter):
    """Inverse of native meter placement on the legacy four-quarter bar."""
    if meter in ('3/4', '6/8'):
        return local * 4 / 3
    if meter == '12/8':
        pulse = int(local // 1.5)
        within = local - pulse * 1.5
        return pulse + within / 2 if within <= 1 else pulse + within - .5
    return local


def chord_degree(index):
    octave, tone = divmod(index, 3)
    return octave * 7 + (0, 2, 4)[tone]


def phrase_events(theme, span, operation='question', variant=0):
    """A regular figure is the source phrase, with bounded continuation changes.

    Times use canonical bars until meter realization; native onsets travel with
    events so compression cannot turn a six-note figure into irregular rhythms.
    """
    idea = theme['foreground_idea']
    family, meter = idea['family'], idea['meter']
    if family == 'arpeggios' and idea.get('version',1) >= 2:
        return arpeggio_events(idea,span,operation,variant)
    width = {'4/4':4., '3/4':3., '6/8':3., '12/8':6.}[meter]
    pulse = 1.5 if meter in ('6/8','12/8') else 1.
    contour = CONTOURS[idea['contour']]
    events = []
    for bar in range(int(span / 4)):
        if family == 'arpeggios':
            slots = [i*.5 for i in range(round(width*2))]
        elif family == 'chords':
            slots = [i*pulse for i in range(round(width/pulse))]
        else:
            # A finger-held note spans two bars, surviving the harmonic repedal.
            if bar % 2:
                continue
            slots = [0.]
        for i, local in enumerate(slots):
            rank = contour[i % len(contour)]
            # Continue the same recognizable head; vary the later turn and
            # upper voice as a phrase develops, not via per-note random draws.
            if bar or i >= 3:
                if operation in ('sequence', 'episode-continuation'):
                    rank = (rank + 1) % 4
                if variant:
                    rank = (rank + variant % 3) % 4
                if operation in ('inversion', 'return'):
                    rank = 3 - rank
            onset = bar*4 + source_position(local, meter)
            native_length = (.42 if family == 'arpeggios' else pulse*.78
                             if family == 'chords' else min(2, int(span/4)-bar)*width-.12)
            degree = idea['pedal_degree'] if family == 'pedal' else chord_degree(rank)
            accent = 3 if local == 0 else 1 if abs(local/pulse-round(local/pulse)) < 1e-6 else -2
            events.append(dict(beat=onset, degree=degree,
                duration=native_length*4/width, accent=accent,
                foreground_family=family, foreground_rank=rank,
                native_local=local, native_duration=native_length))
    return events


def build_theme(theme, span):
    idea = theme.get('foreground_idea', {})
    if idea.get('family', 'melody') == 'melody':
        return theme
    events = phrase_events(theme, span)
    degrees = [e['degree'] for e in events]
    signature = repr((idea, span, degrees))
    return dict(theme, degrees=degrees, beats=[e['beat'] for e in events],
                durations=[e['duration'] for e in events], span_beats=span,
                hook_length=min(3,len(events)), question_end_degree=degrees[-1],
                phrase_shape='foreground-'+idea['family'],
                id='foreground-'+hashlib.blake2s(signature.encode(),digest_size=5).hexdigest())


def ordered_voicing(pcs, target, inversion=0):
    """A compact ordered triad with an octave extension for melodic motion."""
    root, third, fifth = pcs[:3]
    candidates = []
    for bass in range(55, 78):
        if bass % 12 != root:
            continue
        triad = (bass, bass+(third-root)%12, bass+(fifth-root)%12)
        voice = triad[inversion:] + tuple(p+12 for p in triad[:inversion])
        voice += (voice[0]+12,)
        if voice[-1] <= 91:
            candidates.append(voice)
    return min(candidates, key=lambda v: (abs(v[0]-target), v))


def chord_partners(top, pcs):
    """Two chord tones beneath a moving top voice, within a one-octave hand."""
    tones = [p for p in range(max(48,top-12), top-2) if p%12 in pcs[:3]]
    return tuple(tones[-2:])


def chord_shape_for(idea, section, local, event_index):
    """Keep a recognizable shape, with a few structural breaths in Auto."""
    shape = idea.get('chord_shape', 'block')
    if idea.get('chord_shape_preference') == 'auto':
        if local == 0 and event_index == 0 and section in (
                'opening_out', 'development', 'apex', 'changed_return'):
            return 'roll-up' if section != 'changed_return' else 'roll-down'
        if section in ('development', 'episode-b', 'episode-c'):
            return idea['chord_shape_contrast']
    return shape


def chord_attacks(shape, pulse):
    """Offsets for low, middle and lead, in source-quarter beats."""
    if shape == 'thumb-dyad':
        return (0., pulse, pulse)
    if shape == 'dyad-thumb':
        return (pulse, 0., 0.)
    return (0., 0., 0.)


def chord_roll_micros(shape):
    """Human-scale stagger in seconds, separate from the notated rhythm."""
    if shape == 'roll-up':
        return (0., .027, .054)
    if shape == 'roll-down':
        return (.054, .027, 0.)
    return (0., 0., 0.)


def color_tone(harmony, tonic, scale, section):
    """A diatonic ninth on stable non-cadential chords, or the planned seventh."""
    pcs = harmony.pitch_classes(tonic, scale)
    if len(pcs) > 3:
        return pcs[3]
    if (section in ('opening_out', 'development', 'episode-b', 'episode-c',
                    'changed_return') and harmony.borrowed_root is None
            and harmony.degree in (0, 3, 5)):
        ninth = (tonic + scale[(harmony.degree + 1) % 7]) % 12
        if all(min((ninth-pc)%12,(pc-ninth)%12) >= 2 for pc in pcs[:3]):
            return ninth
        sixth = (tonic + scale[(harmony.degree + 5) % 7]) % 12
        if all(min((sixth-pc)%12,(pc-sixth)%12) >= 2 for pc in pcs[:3]):
            return sixth
    return None


def voiced_chord(pcs, target, inversion, rank, shape, color_pc=None):
    """Choose a moving top note and two reachable lower voices."""
    material = tuple(dict.fromkeys(pcs[:3] +
                                   ((color_pc,) if color_pc is not None else ())))
    root = material[0]
    offsets = sorted((pc-root) % 12 for pc in material)
    # A ninth belongs above the triad, rather than a second beside the root.
    if color_pc is not None and color_pc not in pcs[:3] and color_pc not in pcs[3:]:
        ninth = (color_pc-root) % 12
        offsets.remove(ninth)
        offsets.append(ninth+12 if ninth in (1,2) else ninth)
    rotation = inversion % 3
    offsets = sorted(offsets[rotation:] + [p+12 for p in offsets[:rotation]])
    if len(offsets) == 3:
        offsets.append(offsets[0]+12)
    candidates = []
    for base in range(36, 85):
        if base % 12 != root:
            continue
        if base+offsets[0] < 62 or base+offsets[3] > 92:
            continue
        groups = []
        for top_offset in offsets[:4]:
            top = base+top_offset
            tones = [p for p in range(max(48,top-16),top-2)
                     if p%12 in pcs[:3]]
            if len(tones) < 2:
                break
            partners = (tones[0],tones[-1]) if shape == 'spread' else tuple(tones[-2:])
            if partners[1]-partners[0] < 2:
                break
            groups.append((*partners,top))
        if len(groups) == 4:
            candidates.append((base,groups))
    # Anchor the chord's lower voice for the whole bar. Reoptimizing the top
    # against one target per attack would octave-fold the authored contour.
    _, groups = min(candidates, key=lambda choice: (
        abs(choice[0]+offsets[0]-target), choice[0]))
    return groups[rank % 4]


def arpeggio_voicing(pcs, target, inversion=0, color=True, highest_rank=6, color_pc=None):
    """A bounded ladder with planned sevenths or selected diatonic color.

    Move the whole ladder into range, retaining the order and interval sizes.
    Upper and lower limits allow hand travel without per-note octave folding.
    """
    material = tuple(dict.fromkeys((pcs if color else pcs[:3]) +
                                  ((color_pc,) if color and color_pc is not None else ())))
    root = material[0]
    offsets = sorted((pc-root)%12 for pc in material)
    if color_pc is not None and color and color_pc not in pcs:
        ninth = (color_pc-root)%12
        offsets.remove(ninth)
        offsets.append(ninth+12 if ninth in (1,2) else ninth)
    offsets = offsets[inversion:] + [p+12 for p in offsets[:inversion]]
    ladder = [offsets[i%len(offsets)]+12*(i//len(offsets)) for i in range(highest_rank+1)]
    candidates = [tuple(base+p for p in ladder) for base in range(36,85)
                  if base%12 == root and base+ladder[0]>=55 and base+ladder[-1]<=94]
    if not candidates and color_pc is not None:
        return arpeggio_voicing(pcs,target,inversion,color,highest_rank)
    return min(candidates,key=lambda voice:(abs(voice[0]-target),voice))


def describe(idea):
    if idea.get('family') != 'arpeggios' or idea.get('version',1) < 2:
        return ''
    travel = {'stationary':'nearby register','climb':'climbing','descend':'descending',
              'expand':'register excursion'}[idea['travel']]
    rhythm = {'even':'even notes','landing':'long landings','breath':'with breaths'}[idea['rhythm']]
    return f"{idea['contour'].replace('-', ' ')} · {travel} · {rhythm}"
