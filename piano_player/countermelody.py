"""Delayed thematic second voice with independent register and phrase rests.

Arrangement owns entry decisions. This realizer adapts a previous bar's motif
contour to the current planned chord, and yields when the hand cannot safely
carry two lines. It never chooses chords or modifies the primary melody.
"""
from .score_clock import ScoreClock
from .voicing import sustained_ends


def realize_countermelody(piece, harmonies, arrangement):
    width = piece['meter']['numerator'] * 4 / piece['meter']['denominator']
    compound = piece['meter']['denominator'] == 8
    pulse = 1.5 if compound else 1.
    clock = ScoreClock.from_piece(piece)
    original = list(piece['notes'])
    ends = sustained_ends(piece)
    foreground = [(n,end) for n,end in zip(original, ends)
                  if n['role'] in ('motif','resolution','appoggiatura','melodic-figure')]
    emitted = []
    for phrase in arrangement.phrases:
        if not phrase.countermelody:
            continue
        previous = None
        source_previous = None
        phrase_notes = []
        for bar in range(phrase.start, phrase.start+phrase.length):
            source = sorted((n for n in original if n['bar'] == bar-1 and n['role']=='motif'),
                            key=lambda n:n['beat'])
            if not source:
                continue
            # Two separated attacks per bar; the final half pulse remains a rest.
            for index, source_note in enumerate(source[:2]):
                local = .5 + index*pulse
                if local >= width - pulse*.5:
                    continue
                beat = bar*width + local
                grid = clock.seconds_at(beat).value
                duration = clock.seconds_at(min((bar+1)*width, beat+pulse*.65)).value-grid
                active = [n for n,end in foreground if n['start'] < grid+duration and end > grid]
                if not active:
                    continue
                ceiling = min(n['pitch'] for n in active)-3
                floor = max(55, max(n['pitch'] for n in active)-12)
                direction = 0 if source_previous is None else source_note['pitch']-source_previous
                target = source_note['pitch']-9 if previous is None else previous+max(-4,min(4,direction))
                candidates = [p for p in range(floor,min(72,ceiling)+1)
                              if p%12 in harmonies[bar]
                              and all((n['pitch']-p)%12 in (0,3,4,7,8,9) for n in active)
                              and (previous is None or abs(p-previous)<=5)]
                candidates = [p for p in candidates if not any(n['pitch']==p and
                    n['start'] < grid+duration+.02 and n['start']+n['duration'] > grid-.02
                    for n in original+emitted+phrase_notes)]
                if not candidates:
                    continue
                pitch = min(candidates,key=lambda p:(abs(p-target),p))
                phrase_notes.append(dict(pitch=pitch, velocity=max(26,min(n['velocity'] for n in active)-12),
                    beat=beat, start=round(grid+.014,6), grid_time=round(grid,6),
                    duration=round(max(.03,duration-.014),6), bar=bar,
                    role='counter-melody', voice='countermelody', source_bar=bar-1,
                    counter_phrase=phrase.phrase))
                previous,source_previous = pitch,source_note['pitch']
        # An isolated chord tone is not a melodic line. Only keep audible gestures.
        if len(phrase_notes)>=3 and len({n['pitch'] for n in phrase_notes})>=2:
            emitted.extend(phrase_notes)
    piece['notes'].extend(emitted)
    piece['notes'].sort(key=lambda n:(n['start'],n['pitch'],n['role']))
    return piece
