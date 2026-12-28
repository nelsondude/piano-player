"""Bands made of one piano: blues, boogie, bossa, salsa and house."""
from itertools import product

import numpy as np

from .score import (BASS, INNER, MELODY, SHIMMER, Clock, Score, chord, curve, key, near, pool, tune, voicing)

SWING = .63
SCALES = {'6': (0, 2, 4, 5, 7, 9, 11), '7': (0, 2, 4, 5, 7, 9, 10), '7b9': (0, 1, 4, 5, 7, 8, 10),
          'm7': (0, 2, 3, 5, 7, 9, 10), 'm7b5': (0, 1, 3, 5, 6, 8, 10),
          'blues': (0, 2, 3, 4, 7, 9, 10), 'maj9': (0, 2, 4, 5, 7, 9, 11), 'm9': (0, 2, 3, 5, 7, 9, 10), '13': (0, 2, 4, 5, 7, 9, 10),
          '69': (0, 2, 4, 5, 7, 9, 11), 'm6': (0, 2, 3, 5, 7, 9, 11)}
SHELLS = {'6': (4, 7, 9, 2), '7': (4, 10, 2, 9), '7b9': (4, 10, 1, 8), 'm7': (3, 10, 2, 7), 'm7b5': (3, 6, 10, 0),
          'blues': (4, 10, 7, 9), 'maj9': (4, 11, 2, 7), 'm9': (3, 10, 2, 7), '13': (4, 10, 2, 9), '69': (4, 7, 9, 2), 'm6': (3, 7, 9, 2)}


def split(name):
    size = 2 if name[1:2] in ('#', 'b') else 1
    return key(name[:size]), name[size:]


def bebop(harmony, dice, start, beats, begin, low, high, unit=.5):
    """A bebop line: chord tones on the strong places, joined by scale steps, arpeggios and chromatic approaches."""
    per = 4                                     # notes between one target and the next
    out, here, places = [], begin, np.arange(start, start + beats + .001, per * unit)
    goal = dice.uniform(low + 4, high - 4)
    here = near([(harmony(start)[0] + i) % 12 for i in SHELLS[harmony(start)[1]]], begin, low, high)
    recent = [here]
    for place, following in zip(places, places[1:]):
        root, kind = harmony(place)
        scale = {(root + i) % 12 for i in SCALES[kind]}
        tones = {(root + i) % 12 for i in SHELLS[kind]}
        next_root, next_kind = harmony(following)
        if dice.random() < .4:
            goal = dice.uniform(low + 3, high - 3)
        targets = pool({(next_root + i) % 12 for i in SHELLS[next_kind]}, low, high)
        target = min(targets, key=lambda p: abs(p - (here + max(-7, min(7, goal - here)))) + 3 * (p in recent[-3:]) + dice.random() * 3)
        line_low, line_high = max(low, min(here, target) - 7), min(high, max(here, target) + 7)
        inside = pool(scale, line_low, line_high)
        best = None
        for path in product(inside, inside, sorted({*inside, target - 1, target + 1})):
            whole = (here, *path, target)
            jumps = [b - a for a, b in zip(whole, whole[1:])]
            if 0 in jumps:
                continue
            cost = sum((0, 0, 0, .5, .6, 1.4, 2, 2.2)[min(7, abs(j))] + (abs(j) > 7) * 6 for j in jumps)
            cost += sum(2 for a, b in zip(whole, whole[2:]) if a == b)
            cost += sum(.35 for a, b in zip(jumps, jumps[1:]) if a * b < 0)
            cost += sum(1.5 for a, b in zip(jumps, jumps[1:]) if a * b > 0 and abs(a) > 4 and abs(b) > 4)
            cost += (0, .0, .3, 1.5)[min(3, abs(jumps[-1]))] - .6 * (path[1] % 12 in tones) + dice.random() * 1.3
            if best is None or cost < best[0]:
                best = cost, path
        for k, pitch in enumerate((here, *best[1])):
            out.append((place + k * unit, pitch))
        recent += [here, *best[1]]
        here = target
    out.append((start + beats, here))
    return out


def quartet():
    """A blues for a walking bass, a comping pianist and two soloists who finish each other's sentences."""
    s = Score(41, loose=.004)
    dice = s.random
    # Two chords to a bar.
    changes = [('F6',) * 2, ('Em7b5', 'A7b9'), ('Dm7', 'G7'), ('Cm7', 'F7'), ('Bb7',) * 2, ('Bbm7', 'Eb7'),
               ('Am7',  'D7b9'), ('Abm7', 'Db7'), ('Gm7',) * 2, ('C7',) * 2, ('F6', 'D7b9'), ('Gm7', 'C7')]
    head = ['r:.5 C5:.5 F5:.5 A5:.5 C6:1 A5:.5 F5:.5', 'G5:1 r:.5 E5:.5 G5:.5 Bb5:.5 A5:.5 C#5:.5',
            'D5:.5 F5:.5 A5:.5 C6:.5 B5:1 r:.5 G5:.5', 'Bb5:.5 G5:.5 Eb5:.5 C5:.5 A4:.5 C5:.5 Eb5:.5 G5:.5',
            'F5:1.5 D5:.5 r:.5 Ab5:.5 F5:.5 D5:.5', 'Db5:1.5 Bb4:.5 r:.5 Db5:.5 F5:.5 G5:.5',
            'E5:.5 C5:.5 r:1 F#5:.5 A5:.5 Eb5:.5 C5:.5', 'Eb5:.5 B4:.5 r:1 F5:.5 Ab5:.5 B5:.5 Ab5:.5',
            'Bb5:1 G5:.5 D5:.5 r:.5 F5:.5 A5:.5 Bb5:.5', 'C6:.5 Bb5:.5 G5:.5 E5:.5 Db5:.5 Eb5:.5 E5:.5 G5:.5',
            'A5:1 F5:.5 r:.5 F#5:.5 A5:.5 C6:.5 Eb6:.5', 'D6:.5 Bb5:.5 G5:.5 F5:.5 E5:1 r:1']
    choruses, tempo = 7, 186
    pulse = 60 / tempo

    def harmony(beat):
        bar = int(beat // 4)
        return split(changes[bar % 12][int(beat % 4 // 2)])

    def when(beat):
        """Off-beat eighths swing; sixteenths and triplets stay even inside each half of the beat."""
        whole, part = divmod(beat, 1)
        part = part * 2 * SWING if part < .5 else SWING + (part - .5) * 2 * (1 - SWING)
        return (whole + part) * pulse

    def improvise(*where, **how):
        return bebop(harmony, dice, *where, **how)

    def speak(line, strength, doubled=(), unit=.5):
        top = max(p for _, p in line)
        for k, (at, pitch) in enumerate(line):
            accent = 7 if at % 1 >= .5 and unit == .5 else 0
            if k + 1 < len(line) and k and pitch > line[k - 1][1] and pitch > line[k + 1][1]:
                accent += 7
            length = pulse * unit * (.62 if k == len(line) - 1 else .95)
            for shift, weight in ((0, 0), *doubled):
                s.add(when(at) + .008, pitch + shift, strength + accent + (4 if pitch == top else 0) + weight, max(.08, length), MELODY)

    total = choruses * 48
    # Bass: a new root on each change, and a leading note into the next.
    here = 41
    for beat in range(0, total, 2):
        root, kind = harmony(beat)
        next_root, _ = harmony((beat + 2) % total)
        same = harmony(beat) == harmony(beat - 2) if beat % 4 else False
        third = SHELLS[kind][0]
        first = near([(root + (dice.choice((third, 7)) if same else 0)) % 12], here, 28, 50)
        coming = near([next_root], first, 28, 50)
        second = dice.choice([coming - 1, coming + 1, near([(next_root + 7) % 12], first, 28, 50)])
        if second == first:
            second = coming + (1 if first < coming else -1) if coming != first else near([(root + 7) % 12], first + 5, 28, 50)
        for k, pitch in enumerate((first, second)):
            s.add((beat + k) * pulse - .006, pitch, 62 + dice.uniform(-3, 3) + (3 if k else 0), pulse * .86, BASS)
        if dice.random() < .12:
            s.add(when(beat + 1.5), second, 44, .1, BASS)
        here = first
    # Comping: rootless chords that answer the solos, never twice the same way in a row.
    shapes = [(0, 1.5), (.5, 2.5), (1.5, 3), (.5, 2), (1.5, 3.5), (0, 2.5), (1, 2.5)]
    last, chordal = None, None
    for bar in range(choruses * 12):
        chorus = bar // 12
        shape = dice.choice([x for x in shapes if x != last])
        last = shape
        for at in shape:
            beat = bar * 4 + at
            root, kind = harmony((beat + (.5 if at % 1 else 0)) % total)
            chordal = voicing([(root + i) % 12 for i in SHELLS[kind]], chordal, 50, 67)
            strength = (40, 38, 42, 40, 46, 50, 42)[chorus] + dice.uniform(-4, 5)
            for pitch in chordal:
                s.add(when(beat), pitch, strength, pulse * dice.choice((.35, .4, 1.1)), INNER)
    # First and last choruses: the tune, in octaves and then with a third voice below.
    for chorus in (0, 6):
        for bar, line in enumerate(head):
            for at, pitch, beats in tune(line):
                beat = chorus * 48 + bar * 4 + at
                strength = 66 + 6 * (at % 1 >= .5) + 6 * (beats >= 1)
                for shift, weight in ((0, 0), (12, -8)) + (((24, -14),) if chorus else ()):
                    s.add(when(beat), pitch + shift, strength + weight, pulse * beats * .85, MELODY)
    # Second chorus: the first soloist alone, in phrases with room to breathe.
    here = 74
    for start, beats in ((49, 7), (57.5 - .5, 6), (65, 10), (77, 7), (86, 8)):
        line = improvise(start, beats, here, 67, 91)
        speak(line, 62)
        here = line[-1][1]
    # Third: two bars each, one high and one low, each starting from where the other stopped.
    here, before = 86, None
    for turn in range(6):
        low, high = (76, 98) if turn % 2 == 0 else (55, 74)
        line = improvise(96 + turn * 8 + (1 if turn % 2 else 0), 6, near(range(12), before + (18 if turn % 2 == 0 else -18), low, high) if before else 84, low, high)
        speak(line, 66 if turn % 2 == 0 else 70)
        before = line[-1][1]
    # Fourth: both at once, the lower voice in longer notes on the other side of the beat.
    for start in (145, 153, 161, 169, 177, 185):
        speak(improvise(start, 6 if start < 185 else 4, 88, 79, 102), 64)
    low = 66
    for beat in range(144, 190):
        if beat % 8 in (3, 4, 6, 7, 0, 1):
            root, kind = harmony(beat + .5)
            low = near([(root + i) % 12 for i in SHELLS[kind]], low + dice.choice((-4, -2, 2, 4)), 62, 77)
            s.add(when(beat + .5), low, 60 + dice.uniform(-3, 5), pulse * .8, MELODY)
    # Fifth: double time, two hands' worth of runs two octaves apart, and the first soloist tumbling after.
    for number, (start, beats) in enumerate(((193, 6), (201, 6), (209, 6), (217, 6), (225, 11))):
        line = improvise(start, beats, (62, 74, 66, 76, 62)[number], 60, 82, unit=.25)
        speak(line, 58 + 3 * number, doubled=((24, -4),), unit=.25)
    # Sixth: everyone, in locked chords, with sweeps filling the gaps.
    for bar, line in enumerate(head):
        for at, pitch, beats in tune(line):
            beat = 240 + bar * 4 + at
            root, kind = harmony(beat)
            tones = [(root + i) % 12 for i in SHELLS[kind]]
            top = pitch + 12
            under = [p for p in pool(tones, top - 11, top - 2)][-3:]
            for p in (top, *under, top - 12):
                s.add(when(beat), p, (84 if p == top else 68) + 6 * (at % 1 >= .5), pulse * beats * .8, MELODY)
        if bar % 2 == 0:
            root, kind = harmony(240 + bar * 4 + 2)
            sweep = pool({(root + i) % 12 for i in SCALES[kind]}, 86, 107)
            for k, pitch in enumerate(sweep[:10]):
                s.add(when(240 + bar * 4 + 2) + k * pulse * 2 / 10, pitch, 48 + k * 1.5, .1, SHIMMER)
    # Ending: the turnaround twice more, a run up the whole keyboard, and one last chord.
    end = total
    for number, name in enumerate(('Am7', 'D7b9', 'Gm7', 'C7')):
        root, kind = split(name)
        at = end + number * 2
        s.add(at * pulse, near((root,), 38, 28, 45), 70, pulse * 1.8, BASS)
        chordal = voicing([(root + i) % 12 for i in SHELLS[kind]], chordal, 53, 72)
        for p in chordal:
            for shift in (0, 12, 24):
                s.add(when(at + (.5 if number % 2 else 0)), p + shift, 72 - shift / 3, pulse * .7, INNER)
    run = pool((5, 7, 9, 0, 2), 41, 105)
    start = (end + 8) * pulse
    for k, pitch in enumerate(run):
        s.add(start + k * .034, pitch, 46 + k, .1, SHIMMER, loose=0)
    hit = start + len(run) * .034 + .12
    for pitch in (29, 41, 48, 57, 62, 67, 69, 74, 79, 81, 86, 91):
        s.add(hit, pitch, 88, 2.4, MELODY)
    s.pedal([start], hit + 2.6)
    return s.finish()


def boogie():
    """Eight to the bar in the left hand, a second left hand under it, riffs in the middle and a soloist on top."""
    s = Score(52, loose=.004)
    dice, pulse = s.random, 60 / 172
    form = ['C'] * 4 + ['F'] * 2 + ['C'] * 2 + ['G', 'F', 'C', 'G']
    choruses = 7

    def harmony(beat):
        return key(form[int(beat // 4) % 12]), 'blues'

    def when(beat):
        whole, part = divmod(beat, 1)
        return (whole + (part * 2 * .64 if part < .5 else .64 + (part - .5) * .72)) * pulse

    shuffle = (0, 4, 7, 9, 10, 9, 7, 4)
    riffs = [((0, 7), (.5, 9), (1.5, 10), (3, 9), (3.5, 7)), ((.5, 12), (1, 10), (1.5, 9), (2.5, 7), (3.5, 10)),
             ((0, 12), (1.5, 12), (3, 12), (3.5, 10))]
    for bar in range(choruses * 12):
        chorus, place = divmod(bar, 12)
        root, _ = harmony(bar * 4)
        full = min(1, .55 + chorus * .1)
        stop = chorus == 4 and place < 4                # stop time: the band hits once and the soloist runs on
        low = near((root,), 38, 33, 44)
        for k, step in enumerate(shuffle):
            if stop and k:
                break
            s.add(when(bar * 4 + k / 2), low + step, 58 + 16 * full - 5 * (k % 2), pulse * .42, BASS)
            if chorus >= 2 and (chorus not in (3, 6) or k % 4 == 0):
                s.add(when(bar * 4 + k / 2) + .004, low + step - 12, 50 + 16 * full - 5 * (k % 2), pulse * .42, BASS)
        if chorus and not stop:
            for at, step in riffs[(chorus + place // 4) % 3]:
                for p in {near([(root + step) % 12], 60, 54, 66), near([(root + 4) % 12], 57, 52, 64), near([(root + 10) % 12], 63, 56, 68)}:
                    s.add(when(bar * 4 + at), p, 46 + 18 * full, pulse * .4, INNER)
        if chorus in (3, 5, 6):                         # brass, high up, answering every second bar
            for at, step in riffs[(chorus + place) % 3] if place % 2 else ():
                p = near([(root + step) % 12], 86, 79, 92)
                for q in (p, near([(root + 4) % 12], p - 5)):
                    s.add(when(bar * 4 + at), q, 60 + 14 * full, pulse * .4, INNER)
    lines = [(0, 8, 7.0, .5), (0, 24, 7, .5), (0, 40, 7, .5), (1, 1, 10, .5), (1, 17, 14, .5), (1, 33, 14, .5),
             (2, 1, 14, .5), (2, 17, 6, .25), (2, 25, 6, .5), (2, 33, 14, .5), (3, 0, 7, .25), (3, 9, 6, .5), (3, 16, 7, .25), (3, 25, 6, .5), (3, 32, 14, .25),
             (4, 0.5, 15, .25), (4, 17, 14, .5), (4, 33, 13, .25), (5, 0, 14, .5), (5, 16, 15, .25), (5, 32, 14, .5),
             (6, 0, 15, .25), (6, 17, 14, .5), (6, 33, 12, .25)]
    here = 76
    for chorus, start, beats, unit in lines:
        line = bebop(harmony, dice, chorus * 48 + start, beats, here, 67, 92, unit=unit)
        here = line[-1][1]
        for k, (at, pitch) in enumerate(line):
            strong = 62 + 2.5 * chorus + (6 if at % 1 >= .5 and unit == .5 else 0)
            s.add(when(at), pitch, strong, pulse * unit * .9, MELODY)
            if chorus in (3, 6) and unit == .25 and k % 2 == 0:
                s.add(when(at), pitch - 24, strong - 8, pulse * unit * .9, INNER)
            if unit == .5 and chorus >= 1 and k % 8 == 0:       # crushed thirds
                s.add(when(at), near([(harmony(at)[0] + 4) % 12], pitch - 5), strong - 8, pulse * .4, INNER)
    end = choruses * 48
    for k in range(8):                                  # everyone runs to the ends of the keyboard
        for p in (48 - 2 * k, 60 + 5 * k, 67 + 5 * k):
            s.add(end * pulse + k * pulse / 2, near((0, 4, 7, 9, 10), p), 70 + 3 * k, .12, MELODY)
    hit = end * pulse + 4.5 * pulse
    for p in (24, 36, 43, 52, 58, 64, 67, 74, 76, 82, 88, 91):
        s.add(hit, p, 92, 1.8, MELODY)
    s.pedal([hit], hit + 2)
    return s.finish()


def bossa():
    """A quiet bossa nova: bass, guitar, the tune in thirds, a flute-like answer and someone brushing the top keys."""
    s = Score(64, loose=.006)
    dice, pulse = s.random, 60 / 134
    song = [('Fmaj9', 'A5:1.5 G5:.5 E5:2'), ('D7b9', 'F#5:1.5 Eb5:.5 C5:2'), ('Gm9', 'D5:1.5 F5:.5 A5:2'), ('C13', 'A5:.5 Bb5:.5 A5:.5 E5:2.5'),
            ('Am7', 'G5:1.5 E5:.5 C5:2'), ('D7b9', 'Eb5:1.5 F#5:.5 A5:2'), ('Gm9', 'Bb5:1.5 A5:.5 F5:2'), ('C13', 'E5:.5 F5:.5 A5:.5 D5:2.5'),
            ('Cm9', 'G5:1 Bb5:1 D6:2'), ('F13', 'D6:1.5 C6:.5 A5:2'), ('Bbmaj9', 'A5:1 D6:1 F6:2'), ('Bbm6', 'F6:1.5 Db6:.5 G5:2'),
            ('Am7', 'E5:1 G5:1 C6:2'), ('D7b9', 'C6:1.5 Eb6:.5 F#5:2'), ('Gm9', 'A5:1 Bb5:1 D6:2'), ('C13', 'D6:.5 C6:.5 Bb5:.5 A5:2.5')]
    choruses = 4

    def harmony(beat):
        name = song[int(beat // 4) % 16][0]
        return split(name)

    guitar, starts = None, []
    for bar in range(-2, choruses * 16):
        at, chorus = (bar + 2) * 4, max(0, bar // 16)
        name, line = song[bar % 16] if bar >= 0 else (('Fmaj9', ''), ('C13', ''))[bar + 2]
        root, tones = chord(name)
        coming = chord(song[(bar + 1) % 16][0])[0]
        warm = (0, 5, 9, 4)[chorus]
        starts.append(at * pulse)
        low = near((root,), 38, 31, 43)
        fifth = near([(root + (6 if 'b5' in name else 7)) % 12], low + 4, 31, 47)
        for beat, p, weight in ((0, low, 0), (1.5, fifth, -10), (2, fifth, -3), (3.5, near((coming,), 38, 31, 43), -8)):
            s.add((at + beat) * pulse, p, 52 + warm + weight, pulse * (1.3 if beat in (0, 2) else .45), BASS)
        guitar = voicing([(root + i) % 12 for i in SHELLS[split(name)[1]]], guitar, 50, 66)
        for beat in (0, 1, 2.5, 3.5) if bar % 2 == 0 else (.5, 1.5, 2.5, 3):
            for p in guitar:
                s.add((at + beat) * pulse + .004, p, 34 + warm + 5 * (beat % 1 > 0) + dice.uniform(-2, 2), pulse * .55, INNER)
        for k in range(8):                              # brushes: two top keys, barely there
            s.add((at + k / 2) * pulse, 106 if k % 2 else 103, 22 + 7 * (k in (3, 6)), .06, SHIMMER)
        if bar < 0:
            continue
        for beat, pitch, beats in tune(line) if chorus != 2 else ():
            delay = .02 + .05 * (beat > 0)              # sung a little behind the band
            length = beats * pulse * .92
            s.add((at + beat) * pulse + delay, pitch, 62 + warm, length, MELODY)
            under = max(p for p in pool(tones, 48, pitch - 3))
            if chorus:
                s.add((at + beat) * pulse + delay + .008, under, 46 + warm, length, MELODY)
            if chorus == 3:
                s.add((at + beat) * pulse + delay, pitch + 12, 46 + warm, length, MELODY)
        if chorus in (1, 3) and bar % 2:                # the answer, in the gap after each phrase
            top = pool(tones, 81, 98)
            shape = dice.choice(((4, 3, 2, 3, 1), (1, 2, 3, 4, 3), (3, 4, 2, 1, 0)))
            for k, step in enumerate(shape):
                s.add((at + 1.5 + k / 2) * pulse + .02, top[min(step, len(top) - 1)], 44 + warm - k, pulse * .5, MELODY)
    here = 76
    for start, beats in ((0, 7), (9, 6), (16, 11), (29, 9), (40, 7), (49, 13)):       # third time round, two soloists in parallel
        line = bebop(harmony, dice, 128 + start, beats, here, 68, 88)
        here = line[-1][1]
        for k, (at, pitch) in enumerate(line):
            s.add((at + 8) * pulse + .015, pitch, 60 + 4 * (k % 2), pulse * .5, MELODY)
            s.add((at + 8) * pulse + .02, pitch + 12, 44 + 4 * (k % 2), pulse * .5, MELODY)
    end = (choruses * 16 + 2) * 4 * pulse
    for k, p in enumerate((29, 41, 48, 57, 62, 64, 67, 72, 79, 81, 88, 91, 96, 100)):
        s.add(end + k * .055, p, 48 - k * .8, 3, MELODY)
    s.pedal([end], end + 5)
    return s.finish()


def montuno():
    """Salsa: clave, bass, a montuno in four octaves, horns, and a soloist who will not wait for any of them."""
    s = Score(77, loose=.003)
    dice, pulse = s.random, 60 / 200
    form = ['Cm9', 'Cm9', 'Fm9', 'Fm9', 'G7b9', 'G7b9', 'Cm9', 'G7b9']
    bars = 80

    def harmony(beat):
        name = form[int(beat // 4) % 8]
        return split(name)

    clave = (0, 1.5, 3, 5, 6)                           # three and two, over two bars
    hits = (0, 1, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5)
    horns = [((0, 2), (1.5, 3), (3.5, 4), (5, 3), (6.5, 2)), ((.5, 4), (1, 4), (2.5, 3), (4.5, 5), (5, 5), (6.5, 4)), ((0, 5), (3, 4), (3.5, 5), (6, 3), (7.5, 2))]
    for two in range(bars // 2):
        at, bar = two * 8, two * 2
        lively = min(1, bar / 40)
        if bar >= 4:
            for beat in clave:
                for p in (94, 101) if bar < 16 else (101,):
                    s.add((at + beat) * pulse, p, 50 + 8 * lively, .06, SHIMMER)
        for half in (0, 4):                             # the bass arrives early, on the last beat of the bar before
            root, kind = harmony(at + half)
            coming = harmony((at + half + 4) % 32)[0]
            fifth = near([(root + 7) % 12], 43, 36, 48)
            if bar >= 2:
                s.add((at + half + 1.5) * pulse, fifth, 68 + 8 * lively, pulse * 1.3, BASS)
                s.add((at + half + 3) * pulse, near((coming,), 36, 31, 43), 74 + 8 * lively, pulse * 1.6, BASS)
        if not 48 <= bar < 56:                          # the montuno, both hands doubled by two more
            for k, beat in enumerate(hits):
                root, kind = harmony(at + beat + (.5 if beat % 1 else 0))
                minor = kind == 'm9'
                line = (0, 3, 7, 10, 9, 7, 3, 2, 3) if minor else (0, 4, 7, 10, 8, 7, 4, 1, 4)
                p = near([(root + line[k]) % 12], 62 + (3 if k in (2, 3, 4) else 0), 55, 70)
                for shift in (0, 12) if bar < 16 or bar >= 64 else (0, 12, 24):
                    s.add((at + beat) * pulse, p + shift, 52 + 12 * lively + 6 * (beat % 1 > 0) - shift / 3, pulse * .42, INNER)
        if 16 <= bar < 24 or 40 <= bar < 48 or bar >= 64:
            for beat, step in horns[(bar // 8) % 3]:
                root, kind = harmony(at + beat)
                top = pool([(root + i) % 12 for i in SHELLS[kind]], 74, 94)
                for p in (top[step], top[step + 1], top[step] + 12):
                    if p <= 104:
                        s.add((at + beat) * pulse + .004, p, 70 + 12 * lively, pulse * (.35 if beat % 1 else .8), MELODY)
        if 48 <= bar < 56:                              # break: only drums, played on the lowest and highest keys
            for beat, p in ((0, 24), (1.5, 31), (2, 26), (3, 36), (3.5, 31), (4.5, 24), (5, 36), (6, 31), (6.5, 26), (7, 36), (7.5, 31)):
                s.add((at + beat) * pulse, p, 70 + dice.uniform(-6, 8), .08, BASS)
    here = 84
    for start, beats, unit in ((24, 7, .5), (26, 6, .5), (28, 7, .25), (30, 7, .5), (32, 14, .5), (36, 7, .25), (38, 6, .5),
                               (48, 7, .25), (50, 7, .5), (52, 15, .25), (56, 14, .5), (60, 15, .25), (72, 14, .5), (76, 11, .25)):
        line = bebop(harmony, dice, start * 4, beats, here, 76, 98, unit=unit)
        here = line[-1][1]
        for k, (at, pitch) in enumerate(line):
            s.add(at * pulse, pitch, 68 + 5 * (k % 3 == 0), pulse * unit * .85, MELODY)
            if unit == .5 or 52 <= start < 56:
                s.add(at * pulse, pitch - 12, 56, pulse * unit * .85, INNER)
    end = bars * 4 * pulse
    for beat in (0, 1, 1.5, 2.5):
        for p in (24, 36, 43, 51, 60, 67, 75, 84, 87, 96):
            s.add(end + beat * pulse, p, 84 + 4 * beat, .1 if beat < 2.5 else .7, MELODY)
    s.pedal([end + 2.5 * pulse], end + 2.5 * pulse + 1)
    return s.finish()


def nightclub():
    """House music with no speakers but a soundboard: kick, bass, hats, stabs, a build and a drop."""
    s = Score(90, loose=.002)
    pulse, bars = 60 / 124, 68
    loop = ['Am9', 'Fmaj9', 'C69', 'Em7']
    hook = ['E5:.75 G5:.75 A5:1 r:.5 G5:.5 E5:.5', 'C6:.75 A5:.75 G5:1 r:.5 E5:.5 G5:.5', 'E5:.75 G5:.75 D5:1 r:.5 C5:.5 D5:.5', 'E5:1.5 D5:.5 B4:2']
    stabs = (0, .75, 1.5, 2.5, 3.25)
    held, starts = None, []

    def section(bar):
        for name, until in (('intro', 8), ('groove', 24), ('break', 32), ('build', 36), ('drop', 52), ('peak', 60), ('out', 68)):
            if bar < until:
                return name

    for bar in range(bars):
        part, at = section(bar), bar * 4
        root, tones = chord(loop[bar % 4])
        low = near((root,), 33, 28, 40)
        if part not in ('break', 'build'):
            for beat in range(4):                       # kick: the bottom of the keyboard, short
                for p, weight in ((21, 0), (28, -12), (33, -10)):
                    s.add((at + beat) * pulse, p, 84 + weight - 12 * (part in ('intro', 'out')), .09, MELODY, loose=0)
                if bar >= 4 and part != 'out' or bar < 64 and part == 'out':
                    s.add((at + beat + .5) * pulse, 108, 40 + 8 * (part in ('drop', 'peak')), .05, SHIMMER)
                    s.add((at + beat + .5) * pulse, 103, 36 if bar < 44 else 0, .05, SHIMMER)
                if beat % 2 and part != 'intro':        # clap
                    for p in (64, 71):
                        s.add((at + beat) * pulse, p, 46, .05, SHIMMER)
        if part in ('groove', 'drop', 'peak', 'out'):
            for beat in (.5, 1.25, 1.5, 2.5, 3.5, 3.75):
                s.add((at + beat) * pulse, low + (12 if beat in (1.5, 3.75) else 0), 70, pulse * .3, BASS)
        held = voicing(tones[1:5], held, 54, 70)
        if part in ('groove', 'drop', 'peak') or part == 'intro' and bar >= 4:
            for beat in stabs:
                for p in held:
                    s.add((at + beat) * pulse, p, (58 if part != 'intro' else 40) + 6 * (beat == .75), pulse * .3, INNER)
                if 36 <= bar < 44:
                    s.add((at + beat) * pulse, held[-1] + 12, 54, pulse * .3, INNER)
        if part in ('drop', 'peak', 'break') or bar >= 16 and part == 'groove':
            line = hook[bar % 4]
            for beat, pitch, beats in tune(line):
                for shift, weight in ((0, 0), (12, -6)) if part in ('drop', 'peak') else ((0, 0), (12, -14)):
                    s.add((at + beat) * pulse, pitch + shift, (76 if part in ('drop', 'peak') else 58) + weight, beats * pulse * .85, MELODY)
        if part == 'break':                             # the floor empties: only chords, pedal and the hook
            starts.append(at * pulse)
            s.add(at * pulse, low, 46, 1.6, BASS)
            for k in range(16):
                high = pool(tones, 60, 98)
                s.add((at + k / 4) * pulse, high[(k * 3 + bar) % len(high)], 26 + bar - 24, .3, SHIMMER)
        if part == 'build':                             # a roll that doubles, doubles again, and climbs
            grow = bar - 32
            count = (4, 8, 16, 16)[grow]
            for k in range(count):
                step = (grow + k / count) / 4
                for p in (near(tones, 48 + 36 * step), near(tones, 60 + 40 * step)):
                    s.add((at + 4 * k / count) * pulse, p + (12 if k % 2 and count == 16 else 0), 40 + 48 * step, .07, MELODY)
        if part == 'peak' or part == 'drop' and bar >= 44:
            high = pool(tones, 76, 101)                 # sixteenths across the top
            for k in range(16):
                s.add((at + k / 4) * pulse, high[(0, 3, 5, 7, 2, 4, 6, 8)[k % 8] % len(high)], 40 + 12 * (part == 'peak') + 5 * (k % 4 == 0), .1, SHIMMER)
    end = bars * 4 * pulse
    for p in (21, 33, 45, 52, 60, 64, 71, 76, 88):
        s.add(end, p, 66, 2.5, MELODY)
    s.pedal([*starts, 32 * 4 * pulse], 36 * 4 * pulse - .1)
    s.pedal([end], end + 4)
    return s.finish()
