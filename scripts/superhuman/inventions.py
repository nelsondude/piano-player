"""Original pieces, each built on one thing hands cannot do."""
from collections import Counter
import math

from .score import (BASS, INNER, MELODY, SHIMMER, Clock, Score, chord, curve, key, near, pool, tune, voicing)


def slow_light():
    """A ballad for six hands: tune, answering tune, inner chords, wide left hand, deep bass and falling glints."""
    s = Score(11, loose=.009)
    a = [('Dbmaj9', 'F5:2 Ab5:1'), ('Gbmaj9', 'F5:3'), ('Fm9', 'Eb5:2 C5:1'), ('Bbm9', 'Db5:2 Eb5:1'),
         ('Ebm9', 'F5:2 Gb5:1'), ('Ab13sus', 'F5:1 Eb5:1 Db5:1'), ('Dbmaj9', 'C5:3'), ('Ab13sus', 'Db5:1 Eb5:1 Gb5:1')]
    b = [('Dbmaj9', 'F5:2 Db6:1'), ('Gblyd', 'Db6:1 C6:1 Bb5:1'), ('Fm9', 'Ab5:2 G5:1'), ('Bbm9', 'F5:2 C6:1'),
         ('Ebm9', 'Bb5:1.5 Ab5:.5 Gb5:1'), ('Ab13', 'F5:2 Eb5:1'), ('Db69', 'Db5:3'), ('Db69', 'r:3')]
    c = [('Amaj9', 'G#5:2 B5:1'), ('G#m9', 'A#5:2 B5:1'), ('F#m11', 'B5:1 A5:1 G#5:1'), ('B13sus', 'G#5:3'),
         ('Emaj9', 'F#5:2 B5:1'), ('C#m9', 'D#6:2 C#6:1'), ('Gbmaj9', 'Db6:1.5 Bb5:.5 Ab5:1'), ('Ab13sus', 'Bb5:1 Ab5:1 Gb5:1')]
    intro = [('Dbmaj9', 'r:3'), ('Gblyd', 'r:3'), ('Dbmaj9', 'r:3'), ('Ab13sus', 'r:2 Db5:.5 Eb5:.5')]
    coda = [('Gbmaj9', 'F5:3'), ('Gbm', 'Db5:3'), ('Dbmaj9', 'C5:2 Ab5:1'), ('Db69', 'F6:3'), ('Db69', 'r:3')]
    bars = intro + a + b + c + a + b[:6] + [('Bbm9', 'Db5:2 C5:1'), ('Ab13sus', 'Db5:1 Eb5:1 Gb5:1')] + a[:6] + coda
    force = curve((0, .3), (4, .42), (12, .5), (20, .55), (26, .8), (28, .74), (34, .9), (40, 1), (43, .8), (46, .5), (len(bars), .25))
    phrase = [.95, 1.02, 1.04, 1.0, 1.03, 1.02, .96, .88]
    clock = Clock([74 * (.94 if n < 4 else 1) * phrase[(n - 4) % 8] * (1 if n < len(bars) - 5 else .9 - .05 * (n - len(bars) + 5))
                   for n in range(len(bars))], 3)
    inner, answer, starts = None, 58, []
    for n, (name, line) in enumerate(bars):
        root, tones = chord(name)
        beat, power = n * 3, force(n)
        starts.append(clock(beat))
        bar = clock(beat + 3) - clock(beat)
        low = near((root,), 29, 23, 35)
        s.add(clock(beat), low, 30 + 34 * power, bar * .95, BASS)
        if power > .6:
            s.add(clock(beat) + .012, low + 12, 26 + 32 * power, bar * .9, BASS)
        # Left hand: a wave of eighths up through the tenor and part of the way back.
        wave = [p for p in pool(tones, low + 12, 66) if p > 50 or (p - root) % 12 in (0, 7)]
        steps = [0, 1, 2, 4, 5, 3] if len(wave) > 5 else [0, 1, 2, 3, 4, 2]
        for k, step in enumerate(steps):
            if k or power <= .6:
                s.add(clock(beat + k / 2), wave[min(step, len(wave) - 1)], 22 + 24 * power + 4 * math.sin(k / 5 * math.pi), .5)
        # Inner chords, without the root, after the beat.
        inner = voicing(tones[1:5], inner, 55, 71)
        if n >= 4:
            for at, weight in ((1, 0), (2, -4)) if n % 2 else ((1, 0),):
                for k, p in enumerate(inner):
                    s.add(clock(beat + at) + .008 * k, p, 21 + 20 * power + weight, .55)
        # The tune, a hair early and well above the rest; octaves either side as it grows.
        notes = tune(line)
        for at, pitch, beats in notes:
            length = clock(beat + at + beats) - clock(beat + at)
            strength = 40 + 42 * power + (3 if beats >= 2 else 0)
            s.add(clock(beat + at) - .012, pitch, strength, length * .97, MELODY)
            if 20 <= n < 44:
                s.add(clock(beat + at) - .004, pitch + 12, strength - 13, length * .9, MELODY)
            if 28 <= n < 44:
                s.add(clock(beat + at), pitch - 12, strength - 15, length * .9, MELODY)
        # A second tune answers in the tenor while the first one holds.
        if 12 <= n < 48:
            for at in ((1, 1.5, 2, 2.5) if n >= 28 else (1.5, 2.5) if n % 2 else (1, 2)):
                choices = [p for p in pool(tones, 50, 66) if p != answer]
                answer = min(choices, key=lambda p: abs(p - answer - s.random.choice((-3, 3))))
                s.add(clock(beat + at), answer, 33 + 32 * power, .6, INNER)
        # Glints fall from the top of the keyboard, in groups of seven or nine against the three beats.
        if n >= 20 and n < 44 or n in (0, 2, len(bars) - 2):
            count = 9 if n >= 28 and n < 44 else 7
            high = pool(tones, 80, 104)[::-1]
            for k in range(count):
                s.add(clock(beat + 3 * k / count) + .02, high[(k + n) % len(high)], 20 + 15 * power + 5 * math.sin(k / count * math.pi), .3, SHIMMER)
    for k, p in enumerate((25, 37, 44, 53, 60, 63, 68, 75, 80, 87, 92, 99)):       # one last chord, across seven octaves
        s.add(clock(len(bars) * 3) + .1 * k, p, 34 - k * .8, 3, MELODY)
    s.pedal(starts + [clock(len(bars) * 3)], clock(len(bars) * 3) + 7)
    return s.finish()


def orchestra():
    """Film-score weight from one keyboard: basses, a running middle, horns, a tune in octaves and a line above it."""
    s = Score(23, loose=.005)
    theme = [('Dm9', 'A5:3 G5:.5 A5:.5'), ('Bbmaj7', 'F5:3 E5:.5 F5:.5'), ('F', 'C6:3 Bb5:.5 A5:.5'), ('C', 'G5:4'),
             ('Gm9', 'Bb5:3 A5:.5 Bb5:.5'), ('Dm', 'A5:2 D6:2'), ('Ebmaj7', 'D6:2 Bb5:1 G5:1'), ('A7sus', 'A5:2 D6:1 E6:1')]
    bridge = [('Gm9', 'D5:1 G5:1 Bb5:2'), ('C', 'C6:1 G5:1 E5:2'), ('Am7', 'E5:1 A5:1 C6:2'), ('Dm', 'D6:1 A5:1 F5:2'),
              ('Bbmaj7', 'F5:1 Bb5:1 D6:2'), ('C', 'E6:2 D6:1 C6:1'), ('Ab', 'Eb6:2 C6:1 Ab5:1'), ('C7', 'G5:2 C6:1 E6:1')]
    up = [('Fm9', 'C6:3 Bb5:.5 C6:.5'), ('Dbmaj7', 'Ab5:3 G5:.5 Ab5:.5'), ('Ab', 'Eb6:3 Db6:.5 C6:.5'), ('Eb', 'Bb5:4'),
          ('Bbm9', 'Db6:3 C6:.5 Db6:.5'), ('Fm', 'C6:2 F6:2'), ('Gbmaj7', 'F6:2 Db6:1 Bb5:1'), ('C7sus', 'C6:2 F6:1 G6:1')]
    peak = [*up[:6], ('Gbmaj7', 'F6:2 Gb6:1 F6:1'), ('C7', 'E6:2 G6:2')]
    coda = [('Fm9', 'Ab6:4'), ('Dbmaj7', 'F6:4'), ('Fm9', 'C6:4'), ('Dbmaj7', 'Ab5:4'), ('Bbm9', 'F5:4'), ('F', 'r:4')]
    bars = [('Dm9', 'r:4'), ('Dm9', 'r:4'), ('Bbmaj7', 'r:4'), ('A7sus', 'r:4'), *theme, *bridge, *up, *peak, *coda]
    size = len(bars)                                    # 4 + 8 + 8 + 8 + 8 + 6
    force = curve((0, .15), (4, .3), (12, .5), (19, .78), (20, .72), (28, .92), (35, 1), (37, .75), (size, .1))
    clock = Clock([82 + 6 * force(n) - (10 if n in (19, 35) else 0) - max(0, n - 37) * 6 for n in range(size)])
    horns, starts = None, []
    for n, (name, line) in enumerate(bars):
        root, tones = chord(name)
        beat, power = n * 4, force(n)
        starts.append(clock(beat))
        low = near((root,), 31, 24, 36)
        # Basses: one deep octave, then a dotted pulse once things move.
        for at, weight in ((0, 0), (1.5, -12), (3, -8)) if 12 <= n < 37 else ((0, 0),):
            for p in (low, low + 12) if n >= 4 else (low,):
                s.add(clock(beat + at), p, 34 + 58 * power + weight, .8 if at else 1.6, BASS)
        # Sixteenths that never stop, in the middle: two lines moving against each other.
        run = pool(tones[:3] + tones[4:], 50, 72)
        shape = [0, 2, 1, 3, 2, 4, 3, 5, 4, 5, 3, 4, 2, 3, 1, 2]
        for k in range(16 if n < size - 3 else 8):
            step = k / 4 if n < size - 3 else k / 2
            lift = 5 if k % 4 == 0 else 0
            s.add(clock(beat + step), run[shape[k] % len(run)], 21 + 27 * power + lift, .22)
            if 20 <= n < 37 and k % 2 == 0:
                s.add(clock(beat + step), run[-1 - shape[k] % len(run)], 20 + 24 * power, .22)
        # Horns: full chords held under the tune.
        horns = voicing(tones[:4] if len(tones) > 3 else tones, horns, 53, 68)
        if n >= 12 and n < 38:
            for at in (0, 2) if n >= 20 else (0,):
                for p in horns:
                    s.add(clock(beat + at) + .006, p, 26 + 40 * power, 1.0)
        for at, pitch, beats in tune(line):
            length = clock(beat + at + beats) - clock(beat + at)
            strength = 44 + 52 * power + min(4, beats)
            for shift, weight in ((0, 0), (12, -10), (-12, -10)) if 20 <= n < 38 else ((0, 0), (12, -14)) if n >= 12 and n < 39 else ((0, 0),):
                s.add(clock(beat + at) - .008, pitch + shift, strength + weight, length * .95, MELODY)
        # The line above: slow steps down through the harmony against the climbing tune.
        if 8 <= n < 38:
            top = pool(tones, 84, 98)
            for at in range(0, 4, 1 if n >= 20 else 2):
                s.add(clock(beat + at + .5), top[-1 - (at + n) % len(top)], 27 + 34 * power, .7, INNER)
        # Harps: sweeps in sextuplets over the whole upper half, into each new phrase.
        if n in (11, 19, 27, 31, 35) or 28 <= n < 36 and n % 2:
            sweep = pool(tones, 48, 106)
            count = min(24, len(sweep))
            for k in range(count):
                s.add(clock(beat + 4 * k / count), sweep[k], 24 + 34 * power * (k / count) ** .7 + 6, .25, SHIMMER)
    end = clock(size * 4)
    for k, p in enumerate((29, 41, 48, 57, 60, 65, 72, 81)):
        s.add(end + .07 * k, p, 34 - k, 3, MELODY)
    s.pedal(starts + [end], end + 6)
    return s.finish()


def primes():
    """Three, five, seven and eleven to the bar. They only agree on the first beat, and the first beat is a chord change."""
    s = Score(3, loose=.003)
    names = ['F#m9', 'Dmaj9', 'Bm11', 'C#m7', 'F#m9', 'Amaj9', 'Dlyd', 'E69',
             'Gmaj9', 'Em9', 'Cmaj9', 'Am9', 'Bbmaj9', 'Gm9', 'Ebmaj9', 'C#7sus',
             'F#m9', 'Dmaj9', 'Bm11', 'C#m7', 'Dmaj9', 'Bm9', 'F#m9']
    bars = [name for name in names for _ in range(2)]
    size, bar = len(bars), 3.3
    # rhythm, register, contour (each a different length, so the patterns keep sliding), first bar, loudness
    voices = [(3, (30, 50), (0, 2, 1, 3), 0, 46, BASS), (5, (52, 66), (0, 2, 1, 3, 2, 4, 3), 4, 36, INNER),
              (7, (66, 82), (4, 3, 1, 2, 0, 1, 3, 2, 5), 8, 47, MELODY), (11, (83, 105), (0, 1, 2, 4, 3, 5, 6, 4, 5, 3, 2, 1, 3), 12, 33, SHIMMER)]
    swell = curve((0, -4), (12, 0), (20, 6), (30, 18), (34, 20), (38, 4), (size, -8))
    leave = {11: size - 2, 7: size - 1, 5: size - 4, 3: size}
    count = Counter()
    for n, name in enumerate(bars):
        root, tones = chord(name)
        for rhythm, (low, high), shape, first, strength, voice in voices:
            if not first <= n < leave[rhythm]:
                continue
            notes = pool(tones, low, high)
            fast = 2 if 24 <= n < 36 and rhythm in (5, 7, 11) else 1       # the middle of the piece doubles
            for k in range(rhythm * fast):
                step = shape[count[rhythm] % len(shape)]
                count[rhythm] += 1
                pitch = near((root,), low + 4, low, high) if rhythm == 3 and k == 0 else notes[step % len(notes)]
                grow = min(1, (n - first + 1) / 4) * 8 - 8
                accent = 11 if k == 0 else 3 if k % fast == 0 else -4
                s.add((n + k / rhythm / fast) * bar, pitch, strength + swell(n) + accent + grow, bar / rhythm / fast * .9, voice)
        if n % 4 == 0 and n >= 16 and n < size - 2:       # where they meet, the deep octave marks it
            s.add(n * bar, near((root,), 27, 22, 33), 46 + swell(n), 2.2, BASS)
    end = size * bar
    for p in (30, 42, 49, 57, 61, 64, 68, 73, 80, 85, 92, 97):
        s.add(end, p, 46, 4, MELODY)
    s.pedal([n * bar for n in range(size + 1)], end + 6, catch=.1)
    return s.finish()


def waterfalls():
    """Arpeggios fall and climb through each other over all 88 keys, each at its own changing speed."""
    s = Score(7, loose=.004)
    names = ['Emaj9', 'C#m9', 'Alyd', 'F#m11', 'Cmaj9', 'Am9', 'Fmaj9', 'Dm9', 'Bbmaj9', 'Gm9', 'Ebmaj9', 'B13sus', 'Emaj9', 'Amaj9', 'C#m9', 'B13sus', 'E69']
    span = 8.4
    end = len(names) * span
    force = curve((0, 0), (.3, .45), (.62, .92), (.72, 1), (.84, .5), (1, .05))

    def tones(at):
        return chord(names[min(len(names) - 1, int(at / span))])[1]

    def fall(start, length, begin, finish, count, bend, weight):
        """One stream: `bend` above 1 gathers speed, below 1 loses it."""
        previous = None
        for k in range(count):
            part = k / (count - 1)
            at = start + length * part ** (1 / bend)
            aim = begin + (finish - begin) * part
            classes = tones(at)
            pitch = near(classes if aim > 45 else (classes[0], (classes[0] + 7) % 12), aim)     # open fifths keep the bottom clear
            if pitch == previous:
                continue
            previous = pitch
            power = force(at / end)
            s.add(at, pitch, 22 + weight + 40 * power * (.35 + .65 * math.sin(math.pi * part)), .3, SHIMMER)

    # The first drops are single and slow; at the crest four streams are always crossing.
    at, number = .6, 0
    while at < end - 9:
        power = force(at / end)
        length = 8.2 - 2.6 * power + s.random.uniform(-.5, .5)
        count = int(24 + 26 * power)
        bend = s.random.choice((1.5, 1.25, .8, .67))
        down = number % 2 == 0
        fall(at, length, *((106, 24) if down else (24, 106)), count, bend, 0)
        if power > .4:
            fall(at + .35, length * 1.12, *((30, 100) if down else (100, 30)), count, 1 / bend, -2)
        at += length * (1.0 - .5 * power)
        number += 1
    # Under and over the water: a bass, and a slow tune made of single long notes.
    line = [71, 75, 76, 73, 74, 76, 72, 69, 74, 77, 79, 78, 80, 83, 80, 78, 76]
    for n, (name, pitch) in enumerate(zip(names, line)):
        root, classes = chord(name)
        power = force((n + .4) / len(names))
        s.add(n * span, near((root,), 29, 23, 35), 34 + 42 * power, 4, BASS)
        if power > .5:
            s.add(n * span + .01, near((root,), 41, 35, 47), 30 + 42 * power, 4, BASS)
        if n >= 2:
            tune_note = near(classes, pitch)
            turn = near(classes, tune_note + (4 if n % 2 else -4))
            for offset, p, weight in ((.0, tune_note, 0), (span * .5, turn, -6), (span * .75, near(classes, turn + 3), -9)):
                for shift in (0, 12) if power > .5 else (0,):
                    s.add(n * span + offset, p + shift, 46 + 38 * power + weight - shift / 2, 2, MELODY)
    for k, p in enumerate((28, 40, 47, 56, 61, 66, 68, 73, 78, 80, 88, 92, 100)):
        s.add(end + k * .13, p, 38 - k, 4, MELODY)
    s.pedal([n * span for n in range(len(names) + 1)], end + 8)
    return s.finish()


def meeting_point():
    """A canon after Nancarrow: one voice starts slow and speeds up, the other starts fast and slows down."""
    s = Score(21, loose=0)
    length, slow, fast = 112.0, 1.3, 11.5
    growth = math.log(fast / slow) / length
    total = slow * (math.exp(growth * length) - 1) / growth
    names = ['Am9', 'Fmaj9', 'Cmaj9', 'G69', 'Am9', 'Dm9', 'Fmaj9', 'Em7', 'Am9', 'Fmaj9', 'Abmaj9', 'Bbmaj9', 'Cmaj9', 'Am9', 'Dm9', 'E7sus', 'Am9']
    part = length / len(names)
    # The subject, as steps through whatever harmony is sounding. Nineteen notes, so it never lines up with the chords.
    subject = [0, 2, 1, 3, 4, 2, 5, 4, 3, 1, 2, 4, 6, 5, 3, 4, 2, 1, -1]

    def notes_at(at, low, high):
        return pool(chord(names[min(len(names) - 1, int(at / part))])[1], low, high)

    # Numbering both voices from where they meet makes them play the same note of the subject together there.
    middle = slow * (math.exp(growth * length / 2) - 1) / growth
    first = math.ceil(-middle)
    for number in range(first, math.floor(total - middle) + 1):
        count = number + middle
        rising = math.log(1 + count * growth / slow) / growth
        for at, low, high, home, sign in ((rising, 45, 69, 2, 1), (length - rising, 72, 101, 3, -1)):
            if not 0 <= at <= length:
                continue
            step = subject[sign * number % len(subject)]
            notes = notes_at(at, low, high)
            speed = slow * math.exp(growth * (at if sign > 0 else length - at))
            meeting = math.exp(-((at - length / 2) / 9) ** 2)
            strength = 50 + 20 * meeting - 9 * math.log(speed / slow) / math.log(fast / slow) + (6 if step >= 5 else 0)
            s.add(at, notes[max(0, min(len(notes) - 1, step + home))], strength, min(1.2, .92 / speed), MELODY)
            if meeting > .25 or speed < 2.2:            # octaves for the slow voice, and for both as they meet
                s.add(at, notes[max(0, min(len(notes) - 1, step + home))] + (12 if sign < 0 else -12), strength - 12, min(1.2, .92 / speed), INNER)
    # Something that keeps still: a chord for each harmony.
    inner = None
    for n, name in enumerate(names):
        root, tones = chord(name)
        inner = voicing(tones[1:4], inner, 55, 70)
        near_middle = math.exp(-((n + .5 - len(names) / 2) / 3) ** 2)
        s.add(n * part, near((root,), 33, 26, 38), 40 + 22 * near_middle, 3, BASS)
        for k, p in enumerate(inner):
            s.add(n * part + .02 * k, p, 27 + 16 * near_middle, 2.5, INNER)
    for k, p in enumerate((33, 45, 52, 59, 60, 64, 71, 76, 83, 88)):
        s.add(length + .25 + .03 * k, p, 44, 4, MELODY)
    s.pedal([n * part for n in range(len(names))] + [length + .25], length + 6)
    return s.finish()


def staircase():
    """A scale that climbs for a minute and a half and ends no higher than it began, over a bass that only ever falls."""
    s = Score(13, loose=.003)
    keys = ['Cmaj9', 'Am9', 'Fmaj9', 'Dm9', 'Bbmaj9', 'Gm9', 'Ebmaj9', 'Cm9', 'Abmaj9', 'Fm9', 'Dbmaj9', 'Bbm9',
            'Gbmaj9', 'D#m9', 'Bmaj9', 'G#m9', 'Emaj9', 'C#m9', 'Amaj9', 'F#m9', 'Dmaj9', 'Bm9', 'Gmaj9', 'Em9', 'Cmaj9']
    size, beats = len(keys), 8
    clock = Clock([116 + 34 * math.sin(math.pi * min(1, n / size * 1.1)) ** 1.5 for n in range(size)], beats)
    force = curve((0, .2), (6, .5), (17, 1), (21, .7), (size, .15))

    def louder(pitch, center, width):
        """Loudest in the middle of the keyboard, gone at the ends: this is what hides the joins."""
        return math.exp(-((pitch - center) / width) ** 2 / 2)

    climb, sink = 0, 11                     # pitch classes; the octaves are all sounded at once
    for n, name in enumerate(keys):
        root, tones = chord(name)
        major = 'maj' in name
        scale = sorted((root + i) % 12 for i in ((0, 2, 4, 7, 9, 11) if major else (0, 2, 3, 5, 7, 10)))
        power = force(n)
        for k in range(beats * 2):
            beat = n * beats + k / 2
            for pitch in range(24 + climb, 109, 12):
                level = louder(pitch, 70, 16)
                if level > .12:
                    s.add(clock(beat), pitch, 16 + (30 + 38 * power) * level + (4 if k % 4 == 0 else 0), .24, MELODY)
            climb = next((c for c in scale if c > climb), scale[0])
        for k in range(2):                  # the falling bass, two steps a bar
            beat = n * beats + k * 4
            for pitch in range(21 + (sink - 9) % 12, 66, 12):
                level = louder(pitch, 40, 9)
                if level > .2:
                    s.add(clock(beat) + .01, pitch, 18 + (28 + 34 * power) * level, 1.4, BASS)
            step = 1
            while (sink - step) % 12 not in (tones if k == 0 else chord(keys[min(size - 1, n + 1)])[1]):
                step += 1
            sink = (sink - step) % 12
        if n >= 4:                          # a pulse of soft chords against it, in threes
            inner = voicing(tones[1:4], None, 56, 70)
            for k in range(0, 16, 3):
                for p in inner:
                    s.add(clock(n * beats + k / 2) + .012, p, 24 + 22 * power, .2, SHIMMER)
    end = clock(size * beats)
    for k, p in enumerate((24, 36, 43, 52, 60, 64, 67, 71, 74, 79, 84, 91, 96)):
        s.add(end + .02 * k, p, 44, 4, MELODY)
    s.pedal([end], end + 6)               # dry until the last chord: a pedal would blur the steps
    return s.finish()


def every_string():
    """Deep notes held for ten seconds, and the overtones already inside them picked out one by one above."""
    s = Score(88, loose=.012)
    roots = ['A0', 'F1', 'D1', 'Bb0', 'G1', 'Eb1', 'C1', 'E1', 'A0', 'F1', 'D1', 'E1', 'A0']
    hold = [12, 11, 11, 11.5, 10.5, 11, 11.5, 11, 12.5, 11, 11, 11, 10]
    size, now, starts = len(roots), 0.0, []
    force = curve((0, .15), (4, .5), (8, 1), (10, .6), (size - 1, .15))
    for n, (name, length) in enumerate(zip(roots, hold)):
        root, power = key(name), force(n)
        starts.append(now)
        partials = {h: root + round(12 * math.log2(h)) for h in range(1, 33)}
        clear = [h for h in partials if h in (1, 2, 3, 4, 5, 6, 8, 9, 10, 12, 16, 18, 20, 24, 32) and partials[h] <= 108]
        s.add(now, root, 42 + 38 * power, 5, BASS)
        s.add(now + .02, root + 12, 34 + 36 * power, 5, BASS)
        # A chord over seven octaves, rolled from the bottom as if the string were opening up.
        for k, h in enumerate([h for h in clear if h > 2 and h <= 20]):
            s.add(now + .25 + .11 * k, partials[h], 24 + 30 * power * (1 - k / 16) + 4, 3, INNER)
        # Overtones shimmer in, faster and then slower. The flat seventh and the raised fourth come late, like colours.
        at, k = now + 2.6, 0
        colour = clear + [7, 14] + ([11, 22] if power > .5 else [])
        colour = sorted((h for h in colour if h >= 6 and partials[h] <= 108), key=lambda h: partials[h])
        place = s.random.randrange(len(colour))
        while at < now + length - 1.2:
            inside = (at - now - 2.6) / (length - 3.8)
            density = 2.2 + (4 + 11 * power) * math.sin(math.pi * inside) ** 2
            place = max(0, min(len(colour) - 1, place + s.random.choice((-2, -1, 1, 2, 3 if k % 7 == 0 else 1, -3 if k % 5 == 0 else -1))))
            pitch = partials[colour[place]]
            s.add(at, pitch, 21 + 26 * power * math.sin(math.pi * inside) + 5 * (k % 5 == 0), .6, SHIMMER)
            if power > .6 and k % 3 == 0:
                s.add(at + .03, partials[colour[-1 - place]], 21 + 18 * power, .6, SHIMMER)
            at += 1 / density
            k += 1
        # A few slow notes to follow, always overtones 8, 9, 10 and 12: the string's own major scale.
        song = [(8, 9, 10), (12, 10, 9), (10, 12, 15), (9, 10, 8)][n % 4]
        for k, h in enumerate(song):
            pitch = partials[h] + (12 if partials[h] < 62 else 0)
            for shift in (0, 12) if power > .45 else (0,):
                s.add(now + 3 + k * (length - 4) / 3, pitch + shift, 44 + 34 * power - 3 * k - shift / 2, 2.4, MELODY)
        now += length
    s.pedal(starts, now + 3, catch=.25)
    return s.finish()


def drift():
    """Three pianists play one pattern at almost the same speed, and slowly come apart until they meet again."""
    s = Score(31, loose=.002)
    pattern = (45, 52, 55, 59, 60, 52, 62, 59, 55, 64, 59, 62)
    rounds, speed = 72, 7.6                         # times through for the first pianist, notes a second
    length = rounds * len(pattern) / speed
    # Each harmony keeps the pattern's shape and bends its notes; the bass says which one it is.
    harmony = [('Am9', 33), ('Fmaj9', 29), ('Dm9', 38), ('G69', 31), ('Am9', 33), ('Cmaj9', 36), ('Fmaj9', 29), ('Em7', 28), ('Am9', 33)]
    part = length / len(harmony)
    swell = curve((0, 0), (.2, .4), (.55, 1), (.8, .6), (1, .1))
    for player, (extra, up, first) in enumerate(((0, 0, 0), (1, 12, 4), (2, 24, 16))):
        total = (rounds + extra) * len(pattern)     # one more round in the same time: that is the whole trick
        for k in range(first * len(pattern), total):
            at = k / total * length
            name, _ = harmony[min(len(harmony) - 1, int(at / part))]
            power = swell(at / length)
            pitch = near(chord(name)[1], pattern[k % len(pattern)] + 5) + up
            enter = min(1, (k - first * len(pattern) + 6) / 60) if player else 1
            accent = 9 if k % len(pattern) in (0, 4, 9) else 0
            s.add(at, pitch, (34 + 24 * power + accent - 2 * player) * (.6 + .4 * enter), .17, INNER + (player == 1))
    for n, (name, low) in enumerate(harmony):
        power = swell((n + .5) / len(harmony))
        s.add(n * part, low, 46 + 24 * power, 5, BASS)
        s.add(n * part + part / 2, low + (12 if low < 34 else 0), 38 + 22 * power, 4, BASS)
        top = near(chord(name)[1], 91 + (n * 5) % 7)
        for k in range(4):                          # a long note on top that the others drift underneath
            if n:
                s.add((n + k / 4) * part, near(chord(name)[1], top - 2 * k), 44 + 26 * power, 2.5, MELODY)
    for p in (33, 45, 52, 59, 60, 64, 71, 72, 76, 83, 88):
        s.add(length, p, 46, 4, MELODY)
    s.pedal([n * part / 2 for n in range(len(harmony) * 2)] + [length], length + 6)
    return s.finish()


def murmuration():
    """Eight starlings, each a stream of notes, wheeling round a point that never settles."""
    s = Score(47, loose=.003)
    names = ['Dm9', 'Bbmaj9', 'Gm9', 'Ebmaj9', 'Cm9', 'Abmaj9', 'Fm9', 'Dbmaj9', 'Bbm9', 'Gbmaj9', 'Ebm9', 'A7sus', 'Dm9']
    part = 9.0
    length = part * len(names)
    crowd = curve((0, 1), (.12, 3), (.3, 6), (.62, 8), (.72, 8), (.85, 4), (1, 1))
    middle = lambda t: 67 + 15 * math.sin(t / 9.7) + 8 * math.sin(t / 4.1 + 1)
    spread = lambda t: 5 + 11 * (1 + math.sin(t / 6.3)) / 2
    for bird in range(8):
        t, place, pull = bird * .07, 0.0, s.random.uniform(0, 6)
        previous = None
        while t < length - .5:
            share = t / length
            if bird < crowd(share):
                place += s.random.gauss(0, .55) - .16 * place
                aim = middle(t) + spread(t) * (place * .55 + .75 * math.sin(t * 1.15 + pull))
                tones = chord(names[int(t / part)])[1]
                pitch = near(tones, min(103, max(43, aim)))
                if pitch == previous:
                    pitch = near(tones, pitch + s.random.choice((-4, 4)))
                previous = pitch
                turning = abs(math.cos(t / 9.7))    # louder as the flock swoops, softer as it hangs
                s.add(t, pitch, 23 + 25 * turning + 14 * (crowd(share) / 8) - (pitch > 92) * 5, .25, SHIMMER)
            t += (.2 + .045 * math.sin(t * .8 + bird)) * (1.25 if share < .15 or share > .88 else 1)
    line = [None, 74, 74, 75, 74, 75, 72, 72, 73, 73, 78, 76, 77]
    for n, name in enumerate(names):
        root, tones = chord(name)
        power = crowd((n + .5) / len(names)) / 8
        s.add(n * part, near((root,), 30, 24, 36), 36 + 30 * power, 5, BASS)
        s.add(n * part + .02, near(((root + 7) % 12,), 41, 36, 48), 30 + 26 * power, 5, BASS)
        if line[n]:                                 # one long call through each change
            for shift in (0, 12):
                s.add(n * part + 1, near(tones, line[n]) + shift, 50 + 26 * power - shift / 2, 3, MELODY)
                s.add(n * part + 5.5, near(tones, line[n] - 4) + shift, 44 + 24 * power - shift / 2, 3, MELODY)
    for k, p in enumerate((26, 38, 45, 53, 57, 60, 64, 69, 76, 81, 88)):
        s.add(length + .1 * k, p, 34 - k, 4, MELODY)
    s.pedal([n * part for n in range(len(names) + 1)], length + 7)
    return s.finish()


def carillon():
    """Eight bells rung through every order a village tower would use, at three speeds in three octaves."""
    s = Score(8, loose=.004)
    bells = [87, 86, 84, 82, 79, 77, 75, 70]        # E flat, without the fourth, so that they can all ring on
    row, rows = list(range(8)), []
    for change in range(17):                        # plain hunt: neighbours swap until everyone is home
        rows.append(list(row))
        for k in range(change % 2, 7, 2):
            row[k], row[k + 1] = row[k + 1], row[k]
    order = [bell for r in rows[:16] for bell in r]     # 128 strikes
    bass = [('Eb', 27), ('C', 24), ('Ab', 32), ('F', 29), ('Bb', 34), ('G', 31), ('Ab', 32), ('Bb', 34)]
    beat, laps = .25, 4                             # the middle bells; each lap is every order once
    length = laps * 128 * beat
    swell = curve((0, .3), (.25, .5), (.6, 1), (.8, .8), (1, .3))
    for k in range(laps * 128):
        at = k * beat
        power, hand = swell(at / length), 5 if k % 8 == 0 else 0
        s.add(at, bells[order[k % 128]], 36 + 28 * power + hand, 1.0, MELODY)
        if at >= length * .25 and at < length * .94:    # small bells, twice as fast, starting halfway through the order
            for half in (0, .5):
                s.add(at + half * beat, bells[order[(2 * k + int(half * 2) + 64) % 128]] + 12, 22 + 22 * power, .4, SHIMMER)
        if at >= length * .12 and k % 4 == 0:           # great bells, four times as slow
            p = bells[order[k // 4 % 128]] - 24
            s.add(at + .01, p, 40 + 26 * power + (5 if k % 32 == 0 else 0), 2.5, INNER)
            s.add(at + .015, p - 12 if p > 57 else p + 19, 26 + 16 * power, 2, SHIMMER)
        if k % 32 == 0:                                 # the tenor, tolling once every four rows
            low = bass[k // 32 % 8][1]
            s.add(at, low, 48 + 32 * power, 5, BASS)
            s.add(at + .02, low + 12, 40 + 28 * power, 5, BASS)
    for k, bell in enumerate(rows[0]):                  # rounds, slowing down, and one stroke of everything
        s.add(length + k * (.3 + .03 * k), bells[bell], 46, 1.5, MELODY)
    end = length + 5.2
    for p in (27, 39, 46, 55, 63, 67, 70, 75, 79, 87, 94, 99):
        s.add(end, p, 52, 5, MELODY)
    s.pedal([k * 32 * beat for k in range(laps * 4)] + [length, end], end + 8)
    return s.finish()


def bowed():
    """An adagio for strings. A piano note can only fade, unless something strikes it again before you notice."""
    s = Score(29, loose=.008)
    # Six voices; the tune is suspended over the changes so that it leans before it settles.
    bars = [('C#m9', 'E5:4 D#5:4'), ('Amaj9', 'E5:4 C#5:4'), ('F#m9', 'C#5:2 E5:2 G#5:4'), ('G#7', 'F#5:4 D#5:4'),
            ('C#m9', 'G#5:4 E5:4'), ('Bsus2', 'F#5:4 B5:4'), ('Amaj9', 'C#6:4 B5:2 G#5:2'), ('E', 'G#5:4 B5:4'),
            ('F#m9', 'C#6:4 E6:4'), ('D', 'F#6:4 D6:4'), ('Amaj9', 'E6:4 C#6:4'), ('G#7', 'D#6:4 C6:4'),
            ('C#m9', 'E6:4 C#6:2 G#5:2'), ('F#m9', 'A5:4 G#5:4'), ('Amaj9', 'G#5:4 E5:4'), ('C#', 'F5:8')]
    pulse, size = 60 / 66, len(bars)
    swell = curve((0, .1), (3, .4), (4, .3), (8, .7), (10.5, 1), (12, .85), (13, .5), (size, .05))

    def bow(start, end, pitch, weight, voice):
        """Keep a string sounding: strikes too close to count, growing or fading as the bow would."""
        at = start
        while at < end - .06:
            bar = at / pulse / 8
            inside = (at - start) / (end - start)
            shape = 5 * math.sin(math.pi * inside) - 2
            s.add(at, pitch, 21 + weight + (50 + weight) * swell(bar) + shape + (3 if at == start else 0), .11, voice)
            at += s.random.uniform(.165, .215)

    inner = None
    for n, (name, line) in enumerate(bars):
        root, tones = chord(name)
        at, end = n * 8 * pulse, (n + 1) * 8 * pulse
        inner = voicing((tones[1:4] if len(tones) > 4 else tones)[:3], inner, 52, 68)
        for k, p in enumerate(inner):
            bow(at + .05 * k, end, p, -8, INNER)
        low = near((root,), 35, 28, 40)
        s.add(at, low, 34 + 40 * swell(n), 4, BASS)
        s.add(at + 4 * pulse, low + 12, 30 + 34 * swell(n + .5), 3.4, BASS)
        for beat, pitch, beats in tune(line):
            bow(at + beat * pulse, at + (beat + beats) * pulse, pitch, 4, MELODY)
            if 8 <= n < 13:
                bow(at + beat * pulse + .09, at + (beat + beats) * pulse, pitch - 12, -6, MELODY)
    end = size * 8 * pulse
    for k, p in enumerate((25, 37, 44, 53, 56, 61, 65, 68, 77)):
        s.add(end + .06 * k, p, 32 - k, 4, MELODY)
    s.pedal([n * 4 * pulse for n in range(size * 2)] + [end], end + 7)
    return s.finish()


def one_at_a_time():
    """Never two keys at once: a single line, jumping so fast between four registers that it sounds like four players."""
    s = Score(101, loose=0)
    names = ['Em9', 'Cmaj9', 'Am9', 'B7sus', 'Em9', 'G', 'Am9', 'B7']
    middle = ['Cmaj9', 'D', 'Bm7', 'Em9', 'Am9', 'Fmaj9', 'F#m7b5', 'B7']
    first = ['B5:3 A5:1', 'G5:3 E5:1', 'C6:2 B5:2', 'A5:2 F#5:2', 'G5:3 B5:1', 'D6:3 B5:1', 'C6:2 E6:2', 'D#6:4']
    second = ['E6:2 D6:1 C6:1', 'D6:2 A5:2', 'B5:2 D6:2', 'G6:3 F#6:1', 'E6:2 C6:2', 'A5:2 C6:2', 'A5:1 C6:1 E6:2', 'D#6:2 F#6:2']
    form = [(names, None), (names, first), (names, first), (middle, second), (names, first), (middle, second), (names, first), (names[:4], first[:4])]
    slot = 60 / 156 / 4
    # B bass, T tenor, S the tune, X the glitter at the top
    weave = 'BTSXTSTXBTSXTSXT'
    count, at, bar = Counter(), 0, 0
    size = sum(len(c) for c, _ in form)
    force = curve((0, .3), (8, .45), (24, .75), (32, .6), (40, 1), (52, 1), (size, .4))
    for number, (changes, lines) in enumerate(form):
        for n, name in enumerate(changes):
            root, tones = chord(name)
            power = force(bar)
            sung = tune(lines[n]) if lines else []
            for k, voice in enumerate(weave):
                beat = k / 4
                pitch = [p for b, p, beats in sung if b <= beat < b + beats]
                if voice == 'S' and pitch:
                    fresh = any(abs(b - beat) < .5 and b <= beat for b, _, _ in sung)
                    p, strength = pitch[0], 62 + 26 * power + (8 if fresh else 0)
                elif voice == 'B':
                    p, strength = near((root,) if k == 0 else ((root + 7) % 12, root), 33 if k == 0 else 38, 28, 45), 56 + 28 * power
                elif voice == 'X' and bar >= 8:
                    top = pool(tones, 88, 104)
                    p, strength = top[(count['X'] * 2) % len(top)], 38 + 18 * power
                else:
                    mid = pool(tones, 50, 67)
                    p, strength = mid[(0, 2, 1, 3, 2, 4)[count['T'] % 6] % len(mid)], 36 + 20 * power
                count[voice] += 1
                s.add(at, p, strength, slot * .85, MELODY)
                at += slot
            bar += 1
    for p in (28, 40, 47, 52, 55, 59, 64, 71, 76, 79, 83, 88, 95, 100):      # one key after another to the very end
        s.add(at, p, 60, slot * .85, MELODY)
        at += slot
    s.add(at + slot, 28, 80, 3, MELODY)
    s.pedal([k * slot * 8 for k in range(int(at / slot / 8) + 1)], at + 4, catch=.07)
    return s.finish()


def faster_forever():
    """The music speeds up without a break for two minutes and is never any faster: the twin of the staircase."""
    s = Score(17, loose=.002)
    names = ['Fm9', 'Dbmaj9', 'Bbm9', 'Ebmaj9', 'Abmaj9', 'Dbmaj9', 'Gm7b5', 'C7sus']
    double, length = 20.0, 128.0                    # seconds for the speed to double, and for the whole piece
    part = double / 4
    whole = curve((0, .3), (15, .6), (80, 1), (108, .8), (length, .3))
    figure = (0, 3, 1, 4, 2, 5, 3, 1)
    # A layer is born slow and low, doubles its speed five times, and dies fast and high. Each is half the speed of the last.
    for layer in range(-6, 7):
        start = layer * double
        beat = 0
        while True:
            # Strikes made since the layer's birth: base/rate growth integrated, so layers always land on each other's beats.
            age = double * math.log2((beat + 8) / 8)
            beat += 1
            at = start + age
            if age > double * 5.2 or at > length:
                break
            if at < 0:
                continue
            stage = age / double                    # 0 to 5
            level = math.exp(-((stage - 2.9) / 1.05) ** 2)
            if level < .07:
                continue
            tones = chord(names[int(at / part) % len(names)])[1]
            root = chord(names[int(at / part) % len(names)])[0]
            aim = 26 + 14.5 * stage + 3 * figure[beat % 8]
            pitch = near((root, (root + 7) % 12) if aim < 46 else tones, min(104, aim))
            s.add(at, pitch, 17 + (30 + 32 * whole(at)) * level + (7 if beat % 4 == 1 else 0), .22 if stage > 2 else .6, round(stage))
    for n in range(int(length / part)):
        root, tones = chord(names[n % len(names)])
        power = whole(n * part)
        s.add(n * part, near((root,), 31, 25, 37), 34 + 26 * power, 3, BASS)
        for shift in (0, 12):                       # a long tune that has no beat at all
            s.add(n * part + .02, near(tones, (72, 77, 75, 79, 75, 72, 74, 77)[n % 8]) + shift, 42 + 28 * power - shift / 2, 3.5, MELODY)
    for k, p in enumerate((29, 41, 48, 56, 60, 63, 67, 72, 79, 84, 91)):
        s.add(length + .05 * k, p, 40 - k, 4, MELODY)
    s.pedal([n * part for n in range(int(length / part) + 1)] + [length], length + 6)
    return s.finish()
