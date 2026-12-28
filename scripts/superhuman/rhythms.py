"""Polyrhythms: several pulses at once that keep meeting, built to sound good rather than to show off."""
import math

from .score import BASS, INNER, MELODY, SHIMMER, Clock, Score, chord, curve, key, near, pool, tune, voicing


def rhythmicon():
    """After Henry Cowell: overtone n of a chord sounds n times a cycle, so the harmony and the rhythm are one thing."""
    s = Score(1931, loose=0)
    cycle = 5.6
    # Fundamentals, a cycle count each. Overtones 7, 11, 13 and 14 sit between piano keys, so they stay out.
    plan = [('C1', 3), ('Ab0', 3), ('F1', 3), ('G1', 3), ('Eb1', 3), ('C1', 3), ('Db1', 3), ('G1', 3), ('C1', 3)]
    partials = [1, 2, 3, 4, 5, 6, 8, 9, 10, 12, 15, 16]
    total = sum(count for _, count in plan)
    crowd = curve((0, 3), (.2, 6), (.55, 12), (.75, 12), (.9, 6), (1, 2))
    number = 0
    for name, count in plan:
        root = key(name)
        for _ in range(count):
            share = number / total
            used = partials[:round(crowd(share))]
            start = number * cycle
            for n in used:
                pitch = root + round(12 * math.log2(n))
                pitch += 12 if pitch < 36 and n > 1 else 0
                fresh = n == used[-1] and round(crowd(max(0, share - 1 / total))) < len(used)
                for k in range(n):
                    phase = k / n
                    # Every voice is loudest on the downbeat they all share, and leans into it again at the half.
                    lean = 10 * (1 - min(phase, 1 - phase) * 2) ** 2 + 4 * (abs(phase - .5) < 1e-9)
                    strength = 28 + 34 / (1 + .14 * n) + lean - (12 if fresh else 0) * (1 - k / n)
                    s.add(start + phase * cycle, pitch, strength, min(.9, cycle / n * .8), BASS if n == 1 else MELODY if n in (3, 5) else INNER)
            number += 1
    end = total * cycle
    for k, p in enumerate((24, 36, 43, 48, 52, 55, 60, 64, 67, 72, 79, 84)):
        s.add(end + .04 * k, p, 46 - k, 4, MELODY)
    s.pedal([n * cycle for n in range(total + 1)], end + 6, catch=.1)
    return s.finish()


def kotekan():
    """Balinese interlocking: two players each take every other note of one very fast line, so neither plays it all."""
    s = Score(808, loose=.003)
    scale = [key(n) for n in ('E4', 'F4', 'G4', 'B4', 'C5', 'E5', 'F5', 'G5', 'B5', 'C6', 'E6')]
    # The core melody, one note per beat, sixteen beats to a gong.
    core = [[2, 1, 2, 4, 3, 2, 1, 0, 1, 2, 4, 5, 4, 3, 2, 1], [4, 5, 7, 6, 5, 4, 3, 4, 2, 3, 4, 5, 7, 6, 5, 4]]
    form = [0, 0, 1, 0, 1, 1, 0, 1, 0, 0]
    tempos = [96, 104, 116, 126, 134, 140, 140, 132, 112, 92]
    clock = Clock([t for t in tempos for _ in range(4)])
    swell = curve((0, .3), (10, .6), (20, 1), (32, .9), (40, .3))
    for cycle, which in enumerate(form):
        melody = core[which]
        for beat, step in enumerate(melody):
            at, bar = cycle * 16 + beat, cycle * 4 + beat // 4
            power = swell(bar)
            following = melody[(beat + 1) % 16]
            # Four sixteenths that walk from this note towards the next, split between the two players.
            path = [step, step + 1, step, following] if following <= step else [step, step - 1, step + 1, following]
            path = [max(0, min(len(scale) - 1, p)) for p in path]
            for k, p in enumerate(path):
                who = k % 2                         # the first player on the beat, the second off it
                if cycle == 0 and who and beat < 8:
                    continue                        # the second player joins after half a cycle
                pitch = scale[p] + (12 if who else 0)
                s.add(clock(at + k / 4), pitch, 34 + 30 * power + (6 if k == 0 else 0), .14, SHIMMER if who else INNER)
                if power > .55:                     # each part rung in two octaves, as on paired instruments
                    s.add(clock(at + k / 4) + .004, pitch + 12 if who else pitch - 12, 24 + 24 * power, .14, SHIMMER)
            s.add(clock(at), scale[step] - 12, 44 + 26 * power, .7, MELODY)
            if beat % 2 == 0:
                s.add(clock(at), scale[melody[beat]] - 24, 38 + 22 * power, 1.2, BASS)
            if beat % 4 == 2:                       # the small gong between
                s.add(clock(at), 40, 40 + 18 * power, .8, BASS)
        s.add(clock(cycle * 16), 28, 60 + 22 * swell(cycle * 4), 4, BASS)       # the big gong
        s.add(clock(cycle * 16) + .02, 40, 46 + 18 * swell(cycle * 4), 4, BASS)
    end = clock(len(form) * 16)
    for p in (28, 40, 52, 64, 67, 71, 76, 79, 83, 88):
        s.add(end, p, 56, 4, MELODY)
    s.pedal([clock(c * 16 + b) for c in range(len(form)) for b in range(0, 16, 4)] + [end], end + 6, catch=.08)
    return s.finish()


def bembe():
    """Afro-Cuban 12/8: a bell over a bass in four, chords in three and a tune that sits in two at once."""
    s = Score(128, loose=.005)
    pulse = 60 / 118 / 3                            # an eighth note; twelve to a bar
    bell = (0, 2, 4, 5, 7, 9, 11)
    loop = [('Am9', 'Dm9'), ('G69', 'Cmaj9'), ('Fmaj9', 'Bm7b5'), ('E7sus', 'E7b9')]
    tune_bars = ['E5:3 G5:3 A5:4 G5:2', 'D5:3 E5:3 G5:6', 'A5:3 C6:3 B5:4 A5:2', 'G#5:6 B5:3 r:3',
                 'E6:3 D6:3 C6:4 B5:2', 'A5:3 G5:3 E5:6', 'F5:3 A5:3 D6:4 C6:2', 'B5:6 G#5:3 r:3']
    bars = 64
    swell = curve((0, .25), (8, .45), (24, .7), (40, 1), (52, .9), (60, .5), (bars, .3))
    held = None
    for bar in range(bars):
        at = bar * 12
        power = swell(bar)
        names = loop[bar % 4]
        for half, name in enumerate(names):
            root, tones = chord(name)
            base = at + 6 * half
            low = near((root,), 36, 31, 43)
            if bar >= 2:                            # bass in four: dotted quarters, with a push into each change
                for k, offset in enumerate((0, 3)):
                    s.add((base + offset) * pulse, low + (7 if k else 0), 54 + 18 * power - 6 * k, pulse * 2.4, BASS)
            held = voicing(tones[1:4], held, 55, 69)
            if bar >= 4:                            # chords in three against it: every second eighth
                for offset in (0, 2, 4):
                    if (half, offset) != (0, 0) or bar >= 16:
                        for p in held:
                            s.add((base + offset + 1) * pulse, p, 34 + 18 * power + 4 * (offset == 4), pulse * 1.2, INNER)
            if bar >= 24 and half == 1 or bar >= 40:          # four against everything: quarter notes high up
                high = pool(tones, 79, 93)
                for k in range(2):
                    s.add((base + 3 * k) * pulse, high[(bar + k + 2 * half) % len(high)], 34 + 16 * power, pulse * 2, SHIMMER)
        for step in bell:                           # the bell, two keys at the top
            s.add((at + step) * pulse, 98 if step in (0, 7) else 96, 40 + 14 * power + 5 * (step == 0), .06, SHIMMER)
        if bar >= 8:
            for beat, pitch, beats in tune(tune_bars[bar % 8]):
                length = beats * pulse * .95
                s.add((at + beat) * pulse - .006, pitch, 54 + 28 * power, length, MELODY)
                if bar >= 32:
                    s.add((at + beat) * pulse, pitch - 12, 42 + 22 * power, length, MELODY)
                if 40 <= bar < 56:
                    s.add((at + beat) * pulse, pitch + 12, 36 + 18 * power, length, MELODY)
    end = bars * 12 * pulse
    for p in (33, 45, 52, 57, 60, 64, 67, 71, 76, 81):
        s.add(end, p, 62, 3, MELODY)
    s.pedal([end], end + 4)
    return s.finish()


def two_against_three():
    """A slow waltz whose tune keeps grouping its beats in twos, so the bar lines go in and out of focus."""
    s = Score(23, loose=.009)
    bars = [('Bbmaj9', 'D6:2 C6:2 Bb5:2'), ('Gm9', 'A5:2 Bb5:2 D6:2'), ('Ebmaj9', 'G5:2 F5:2 D5:2'), ('F13sus', 'Eb5:2 F5:2 C6:2'),
            ('Dm9', 'F6:2 E6:2 D6:2'), ('Gm9', 'D6:2 Bb5:2 A5:2'), ('Cm9', 'G5:2 Bb5:2 Eb6:2'), ('F7sus', 'D6:3 C6:3'),
            ('Ebmaj9', 'G6:2 F6:2 D6:2'), ('Dm9', 'F6:2 E6:2 C6:2'), ('Gm9', 'Bb5:2 A5:2 F5:2'), ('Cm9', 'G5:2 Bb5:2 D6:2'),
            ('Abmaj9', 'C6:2 Bb5:2 G5:2'), ('Gm9', 'Bb5:2 A5:2 D5:2'), ('F13sus', 'C5:3 Eb5:3'), ('Bbmaj9', 'D5:6')]
    form = bars * 3
    size = len(form)
    swell = curve((0, .25), (16, .5), (28, .9), (32, .7), (40, 1), (44, .6), (size, .2))
    clock = Clock([66 * (1 + .04 * math.sin(n * math.pi / 4)) - (8 if n % 16 == 15 else 0) - (8 if n >= size - 2 else 0)
                   for n in range(size)], 3)
    held = None
    for n, (name, line) in enumerate(form):
        root, tones = chord(name)
        power = swell(n)
        beat = n * 3
        # The left hand counts three: bass, then a chord on two and three.
        low = near((root,), 34, 28, 40)
        s.add(clock(beat), low, 36 + 26 * power, 2.0, BASS)
        held = voicing(tones[1:4], held, 53, 67)
        for k in (1, 2):
            for p in held:
                s.add(clock(beat + k), p, 26 + 16 * power - 3 * (k == 2), .55, INNER)
        # The tune counts two: three long notes over each bar, the hemiola that makes a waltz float.
        for at, pitch, beats in tune(line) if n % 16 >= 0 else ():
            length = clock(beat + (at + beats) / 2) - clock(beat + at / 2)
            s.add(clock(beat + at / 2) - .012, pitch, 44 + 34 * power + (5 if at == 0 else 0), length * .96, MELODY)
            if n >= 16:
                s.add(clock(beat + at / 2), pitch - 12, 32 + 26 * power, length * .9, MELODY)
        # And on the third time round a high line in fours: four against three against two.
        if n >= 32:
            high = pool(tones, 81, 98)
            for k in range(4):
                s.add(clock(beat + 3 * k / 4) + .01, high[(n + (0, 2, 1, 3)[k]) % len(high)], 22 + 20 * power, .4, SHIMMER)
    end = clock(size * 3)
    for k, p in enumerate((22, 34, 41, 50, 57, 62, 65, 69, 74, 81, 86)):
        s.add(end + .07 * k, p, 40 - k, 4, MELODY)
    s.pedal([clock(n * 3) for n in range(size + 1)], end + 6)
    return s.finish()


def nocturne():
    """Six notes to a beat in the left hand, four and then five in the right: the Fantaisie-Impromptu's trick, made slow."""
    s = Score(1834, loose=.006)
    bars = [('C#m9', 'G#5:2 E5:1 C#5:1'), ('Amaj9', 'B5:2 G#5:1 E5:1'), ('F#m9', 'A5:1.5 G#5:.5 F#5:1 C#6:1'), ('G#7b9', 'B5:3 r:1'),
            ('C#m9', 'E6:2 D#6:1 C#6:1'), ('F#m9', 'C#6:1 B5:1 A5:2'), ('D#m7b5', 'A5:1.5 F#5:.5 G#5:2'), ('G#7b9', 'B#5:2 D#6:2'),
            ('Emaj9', 'G#5:2 B5:1 D#6:1'), ('C#m9', 'E6:3 D#6:1'), ('Amaj9', 'C#6:2 B5:1 G#5:1'), ('F#m11', 'B5:2 A5:2'),
            ('C#m9', 'G#5:1 C#6:1 E6:2'), ('G#7b9', 'D#6:1 B#5:1 G#5:2'), ('C#m9', 'E5:4'), ('C#m9', 'r:4')]
    form = bars + bars[:8] + bars
    size = len(form)
    swell = curve((0, .2), (8, .45), (16, .65), (22, 1), (26, .75), (36, .55), (size, .15))
    clock = Clock([58 * (1.03 if n % 4 == 1 else .97 if n % 4 == 3 else 1) - (6 if n >= size - 3 else 0) for n in range(size)])
    for n, (name, line) in enumerate(form):
        root, tones = chord(name)
        power = swell(n)
        beat = n * 4
        low = near((root,), 37, 30, 42)
        wave = [low] + pool(tones[:4], 49, 72)[:5]             # open below; no ninths, which rub in close position
        shape = [0, 1, 2, 3, 4, 5, 4, 3, 2, 1, 2, 3]
        for k in range(24):                         # six to a beat, rising and falling
            s.add(clock(beat + k / 6), wave[shape[k % 12] % len(wave)], 24 + 20 * power + (6 if k % 12 == 0 else 0), .3, BASS if k % 12 == 0 else INNER)
        fast = 5 if 16 <= n < 24 else 4             # the middle moves to five against six
        for at, pitch, beats in tune(line):
            length = clock(beat + at + beats) - clock(beat + at)
            s.add(clock(beat + at) - .015, pitch, 46 + 34 * power, length * .97, MELODY)
            if 16 <= n < 24 or n >= size - 12 and power > .4:
                s.add(clock(beat + at), pitch + 12, 32 + 24 * power, length * .9, MELODY)
        if n >= 8 and n % 4 in (1, 3) or 16 <= n < 24:       # a filigree above, four or five to each beat
            high = pool(tones, 76, 96)
            for k in range(4 * fast):
                s.add(clock(beat + k / fast), high[(0, 2, 4, 3, 1, 2, 3, 5, 4, 2)[k % 10] % len(high)], 20 + 20 * power, .2, SHIMMER)
    end = clock(size * 4)
    for k, p in enumerate((25, 37, 44, 52, 56, 61, 64, 68, 73, 80)):
        s.add(end + .1 * k, p, 34 - k, 4, MELODY)
    s.pedal([clock(n * 4 + h) for n in range(size) for h in (0, 2)] + [end], end + 6, catch=.1)
    return s.finish()


def tihai():
    """A groove in seven (2+2+3). Each section ends on a phrase played three times, timed to land exactly on the one."""
    s = Score(7, loose=.004)
    pulse = 60 / 300                                # an eighth; seven to a bar
    drone = (key('C2'), key('G2'))
    raga = [key(n) for n in ('C4', 'Db4', 'E4', 'F4', 'G4', 'Ab4', 'B4', 'C5', 'Db5', 'E5', 'F5', 'G5', 'Ab5', 'B5', 'C6')]
    groups = (0, 2, 4)                              # where the 2+2+3 begins each group
    motifs = [[7, 6, 7, 8, 9, 8, 7], [9, 10, 11, 10, 9, 8, 7], [11, 12, 14, 12, 11, 9, 10], [7, 5, 6, 4, 5, 3, 4]]
    sections, length = 6, 8                         # bars in a section before its tihai
    swell = curve((0, .3), (2, .6), (4, 1), (5, .8), (sections, .5))
    now = 0                                         # in eighths
    for section in range(sections):
        power = swell(section)
        for bar in range(length):
            for g, start in enumerate(groups):      # bass and drone on the groups
                s.add((now + start) * pulse, drone[g == 2] - (12 if g == 0 and section >= 2 else 0), 56 + 20 * power + (8 if g == 0 else 0), pulse * 1.6, BASS)
            if section >= 1:                        # a chord ring on the long group
                for p in (raga[0] + 12, raga[4] + 12, raga[7] + 12) if bar % 2 == 0 else (raga[1] + 12, raga[5] + 12, raga[8]):
                    s.add((now + 4) * pulse, p - 12, 36 + 16 * power, pulse * 2.5, INNER)
            motif = motifs[(section + bar // 2) % 4]
            for k, step in enumerate(motif):
                rest = section == 0 and bar < 2 or k in ((3,) if bar % 2 else ())
                if not rest:
                    s.add((now + k) * pulse, raga[step], 52 + 28 * power + (8 if k in groups else 0), pulse * .9, MELODY)
                    if section >= 3:
                        s.add((now + k) * pulse, raga[step] + 12, 38 + 20 * power, pulse * .9, MELODY)
            if section >= 2:                        # a second line in threes across the sevens
                for k in range(0, 7, 3 if section % 2 else 2):
                    s.add((now + k + .5) * pulse, raga[(bar + k) % 8] + 24, 30 + 18 * power, pulse * .6, SHIMMER)
            now += 7
        # The tihai: a five-note phrase, a gap of two, three times; 3 x 5 + 2 x 2 = 19, so it starts 19 eighths before the one.
        phrase = [12, 11, 9, 8, 7] if section % 2 else [7, 9, 10, 11, 14]
        landing = now + 21
        start = landing - 19
        for time in range(3):
            for k, step in enumerate(phrase):
                at = start + time * 7 + k
                for shift in (0, -12, 12) if time == 2 else (0, -12):
                    s.add(at * pulse, raga[step] + shift, 58 + 10 * time + 20 * power, pulse * .9, MELODY)
                s.add(at * pulse, drone[0] - 12 * (k == 0), 50 + 8 * time, pulse * .8, BASS)
        now = landing
        for p in (24, 36, 43, 60, 64, 67, 72, 76, 84):          # the one: everyone
            s.add(now * pulse, p, 74 + 14 * power, pulse * 3, MELODY)
        now += 7
    s.pedal([now * pulse - 7 * pulse], now * pulse + 3)
    return s.finish()
