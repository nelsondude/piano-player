"""Chord-derived right-hand gestures around the theme's structural notes.

The harmonic plan owns pitches classes; the theme owns its recognizable anchors.
See docs/MELODIC_VOCABULARY.md for sources and arrangement decisions.
"""
import math
from bisect import bisect_right, bisect_left

import numpy as np


from .arrangement import GESTURES
from .score_clock import ScoreClock
from .voicing import sustained_ends


def realize_vocabulary(piece, harmonies, arrangement):
    """Keep thematic anchors; turn the intervening space into a voiced line.

    Choices are phrase-stable and independent of the melody's random stream.
    New figures are foreground, not governed by accompaniment Texture. Active
    right-hand bars reduce left-hand attacks after actual figure emission.
    """
    piece['story']['arrangement_plan'] = arrangement.metadata()
    width = piece['meter']['numerator'] * 4 / piece['meter']['denominator']
    clock = ScoreClock.from_piece(piece)
    time = lambda beat: clock.seconds_at(beat).value
    original = list(piece['notes'])
    # Fixed onset offsets can catch a repedal after expressive time mapping.
    # Reserve a small finger-release margin in this feasibility calculation.
    original_ends = sustained_ends(dict(piece, notes=[dict(n,duration=n['duration']+.08)
                                                    for n in original]))
    pedal_times = [p['time'] for p in piece['pedals']]
    releases = [p['time'] for p in piece['pedals'] if p['value'] == 0]
    additions = []
    pedal_windows = []

    def held_until(end):
        index = bisect_right(pedal_times,end)-1
        if index >= 0 and piece['pedals'][index]['value'] >= 64:
            release = bisect_left(releases,end)
            return releases[release] if release < len(releases) else piece['duration']
        return end
    for bar, info in enumerate(piece['bars']):
        phrase = arrangement.for_bar(bar)
        if phrase.gesture is None:
            continue  # Arrivals, retreat and coda keep their composed breath.
        gesture = phrase.gesture
        recipe = GESTURES[gesture]
        info['melodic_gesture'] = gesture
        anchors = sorted((n for n in original if n['bar'] == bar and
                          n['role'] == 'motif'), key=lambda n: n['beat'])
        if not anchors:
            continue
        pcs = set(harmonies[bar][:3])
        local_notes = [n for n in original if n['bar'] == bar]
        lead_pitches = {n['pitch'] for n in local_notes if n['role'] in
                        ('motif', 'resolution', 'appoggiatura', 'suspension')}
        before = len(additions)

        def emit(pitch, beat, length, anchor, chord=False, chromatic=False):
            start, end = time(beat), time(beat + length)
            # Do not crowd the thematic voice or reattack an occupied key.
            if not 55 <= pitch <= 92 or abs(pitch-anchor['pitch']) > 12:
                return False
            if not chromatic and any(abs(pitch-p) <= 1 for p in lead_pitches):
                return False
            if any(n['pitch'] == pitch and n['start'] < end and
                   n['start']+n['duration'] > start for n in local_notes + additions):
                return False
            right_roles = {'motif','resolution','appoggiatura','melody-harmony',
                           'inner-answer','suspension','suspension-preparation',
                           'suspension-resolution','final-neighbor','melodic-figure'}
            if any(abs(n['pitch']-pitch)>12 and n['role'] in right_roles and
                   n['start'] < end and n['start']+n['duration'] > start
                   for n in original + additions):
                return False
            held_end = end
            pedal_index = bisect_right(pedal_times,end)-1
            if not chromatic and pedal_index >= 0 and piece['pedals'][pedal_index]['value'] >= 64:
                release = bisect_left(releases,end)
                held_end = releases[release] if release < len(releases) else piece['duration']
            # A bar boundary does not necessarily release a held foreground
            # key. Check the actual sustain windows on both sides of the seam.
            for n, sounding_end in zip(original,original_ends):
                old_end = n['start']+n['duration'] if chromatic else sounding_end
                if n['role'] in right_roles and abs(n['pitch']-pitch)==1 and (
                    min(held_end,old_end)-max(start,n['start']) > -.03):
                    return False
            if any(abs(n['pitch']-pitch)==1 and
                   min(held_end,held_until(n['start']+n['duration']+.03))-max(start,n['start']) > -.03
                   for n in additions):
                return False
            additions.append(dict(pitch=pitch, beat=round(beat, 6), bar=bar,
                start=round(start+.008, 6), grid_time=round(start, 6),
                duration=round(max(.025, end-start-.025), 6),
                velocity=max(30, anchor['velocity']-(8 if chord else 3)),
                role='melodic-figure', hand='right',
                voice='chord-partner' if chord else 'figuration',
                attack_group=f'rh:{bar}:{beat}',
                melodic_gesture=gesture, chromatic=chromatic))
            return True

        for index, anchor in enumerate(anchors):
            beat = anchor['beat']
            stop = anchors[index+1]['beat'] if index+1 < len(anchors) else (bar+1)*width
            # Last half beat remains a breath; never decorate an arrival tone.
            stop = min(stop, (bar+1)*width-.5)
            tones = [p for p in range(max(55, anchor['pitch']-12), anchor['pitch']+1)
                     if p % 12 in pcs and all(abs(p-q)>1 for q in lead_pitches)]
            if recipe.chord_voices and gesture != 'arpeggio-to-chord':
                if anchor['pitch'] % 12 in pcs and index % 2 == 0:
                    partners = [p for p in tones if 3 <= anchor['pitch']-p <= 9]
                    count = recipe.chord_voices
                    for p in partners[-count:]:
                        emit(p, beat, min(.65, max(.125, stop-beat)), anchor, chord=True)
            if recipe.contour and stop-beat >= 1:
                # Eighth-note movement is independent of sparse LH Texture.
                slots = np.arange(math.ceil((beat+.5)*2)/2, stop-.01, .5)
                if len(tones) < 2:
                    continue
                voice = tones[-3:]
                contour = [voice[min(i,len(voice)-1)] for i in recipe.contour]
                for j, slot in enumerate(slots):
                    emit(contour[j % len(contour)], float(slot), .42, anchor)
                if gesture == 'arpeggio-to-chord' and len(slots):
                    partner = next((p for p in voice if p != contour[(len(slots)-1)%len(contour)]), None)
                    if partner is not None:
                        emit(partner, float(slots[-1]), .42, anchor, chord=True)
            if recipe.chromatic and index and beat % width >= 1:
                previous = anchors[index-1]
                approach = beat-.5
                pitch = anchor['pitch']-1
                # Resolve a genuine non-diatonic lower approach by semitone.
                scale = piece.get('tonality', {}).get('scale', (0,2,3,5,7,8,10))
                if (pitch-piece['tonic']) % 12 in scale or anchor['pitch'] % 12 not in pcs:
                    continue
                if previous['start']+previous['duration'] >= time(approach)-.03:
                    continue
                if any(abs(n['pitch']-pitch)<=1 and n['start'] < time(beat)-.01 and
                       n['start']+n['duration'] > time(approach) for n in local_notes):
                    continue
                if emit(pitch, approach, .42, anchor, chromatic=True):
                    # Lift before the approach, and repedal after its resolution.
                    a, b = time(approach)-.025, time(beat)+.06
                    pedal_windows.append((max(0.,a),b))
        info['melodic_emitted_notes'] = len(additions)-before
        if len(additions) == before:
            info['melodic_fallback'] = 'retain-theme-no-compatible-space'
    # Union requested dry windows centrally; retain every harmonic lift.
    merged = []
    for a,b in sorted(pedal_windows):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b,merged[-1][1]))
        else:
            merged.append((a,b))
    for a,b in merged:
        piece['pedals'] = [p for p in piece['pedals'] if p['value'] == 0 or not a <= p['time'] <= b]
        piece['pedals'] += [dict(time=a,value=0), dict(time=b,value=127)]
    piece['notes'] = original + additions
    piece['notes'].sort(key=lambda n:(n['start'],n['pitch'],n['role']))
    piece['pedals'].sort(key=lambda p:(p['time'],p['value']))
    return piece
