"""Music by Pachelbel, Bach, Satie and Debussy, with more hands than they had to write for."""
import math

from piano_player import library

from .score import (BASS, INNER, MELODY, SHIMMER, Clock, Score, curve, key, near, pool, tune)


def pachelbel():
    """A strict canon: five voices play the same eight variations, each starting one round after the last."""
    s = Score(16, loose=.006)
    scale = pool((2, 4, 6, 7, 9, 11, 1), 21, 108)
    triads = [(2, 6, 9), (9, 1, 4), (11, 2, 6), (6, 9, 1), (7, 11, 2), (2, 6, 9), (7, 11, 2), (9, 1, 4)]
    ground = [50, 45, 47, 42, 43, 38, 43, 45]
    high, low = ('F#5', 'E5', 'D5', 'C#5', 'B4', 'A4', 'B4', 'C#5'), ('D5', 'C#5', 'B4', 'A4', 'G4', 'F#4', 'G4', 'E4')

    def step(name, by):
        return scale[scale.index(key(name)) + by]

    def tones(place, around, count):
        found = sorted(pool(triads[place], around - 12, around + 14), key=lambda p: abs(p - around))[:count]
        return sorted(found)

    variations = [
        [(k, key(n), 1) for k, n in enumerate(high)],
        [(k, key(n), 1) for k, n in enumerate(low)],
        tune('D5:.5 F#5:.5 A5:.5 G5:.5 F#5:.5 D5:.5 F#5:.5 E5:.5 D5:.5 B4:.5 D5:.5 A5:.5 G5:.5 B5:.5 A5:.5 E5:.5'),
        [(k + j / 4, step(n, by), .25) for k, n in enumerate(high) for j, by in enumerate((0, -2, -1, 0) if k % 2 == 0 else (0, 1, 0, -2))],
        [(k + j / 3, tones(k, key(n), 3)[(j + k) % 3], 1 / 3) for k, n in enumerate(high) for j in range(3)],
        [(k + j / 4, tones(k, key(n) + 3, 4)[(0, 2, 1, 3)[j]], .25) for k, n in enumerate(low) for j in range(4)],
        [(k + (j / 6), tones(k, key(n) + 5, 5)[(0, 1, 2, 3, 4, 2)[j]], 1 / 6) for k, n in enumerate(high) for j in range(6)],
        tune('F#5:1.5 A5:.5 E5:1.5 C#5:.5 D5:1.5 F#5:.5 D5:1 C#5:1'),
    ]
    voices = [(0, 4), (-12, 3), (12, 4), (0, 3), (12, 4)]
    rounds = 1 + len(variations) + len(voices) + 1
    clock = Clock([62 + (3 if 4 < n < rounds - 2 else 0) - (10 if n == rounds - 1 else 0) for n in range(rounds)], 8)
    busy = curve((0, .35), (3, .5), (8, .95), (10, 1), (12, .7), (rounds, .3))
    for n in range(rounds):
        power = busy(n)
        for k, p in enumerate(ground):
            s.add(clock(n * 8 + k), p, 40 + 24 * power, 60 / 62 * .95, BASS)
            if power > .6:
                s.add(clock(n * 8 + k) + .006, p - 12, 34 + 26 * power, 60 / 62 * .95, BASS)
        if n >= 5:                                      # bells on the first of every two, once there is a crowd below
            for k in range(0, 8, 2):
                s.add(clock(n * 8 + k + .5), near(triads[k], 96, 90, 103), 28 + 12 * power, .8, SHIMMER)
    for number, (shift, voice) in enumerate(voices):
        for v, line in enumerate(variations):
            n = 1 + number + v
            fresh = 12 if v == 0 else 0                 # each entry is announced, then makes room
            for at, pitch, beats in line:
                s.add(clock(n * 8 + at), pitch + shift, 38 + 18 * busy(n) + fresh - 5 * (beats < .4) - (5 if shift == 12 else 0),
                      beats * 60 / 62 * .95, voice)
    last = rounds - 1
    for k, (a, b) in enumerate(zip(high, low)):         # all together for the last time
        if k < 7:
            for shift, weight in ((0, 0), (12, -8), (-12, -8)):
                s.add(clock(last * 8 + k), key(a) + shift, 52 + weight, .9, MELODY)
                s.add(clock(last * 8 + k), key(b) + shift, 44 + weight, .9, INNER)
    end = clock(rounds * 8)
    for k, p in enumerate((26, 38, 45, 54, 62, 66, 69, 74, 78, 86, 93, 98)):
        s.add(end + .05 * k, p, 48 - k, 3, MELODY)
    s.pedal([clock(n * 8 + k) for n in range(rounds) for k in range(8)] + [end], end + 5, catch=.1)
    return s.finish()


PRELUDE = """C4 E4 G4 C5 E5|C4 D4 A4 D5 F5|B3 D4 G4 D5 F5|C4 E4 G4 C5 E5|C4 E4 A4 E5 A5|C4 D4 F#4 A4 D5|B3 D4 G4 D5 G5|B3 C4 E4 G4 C5
A3 C4 E4 G4 C5|D3 A3 D4 F#4 C5|G3 B3 D4 G4 B4|G3 Bb3 E4 G4 C#5|F3 A3 D4 A4 D5|F3 Ab3 D4 F4 B4|E3 G3 C4 G4 C5|E3 F3 A3 C4 F4
D3 F3 A3 C4 F4|G2 D3 G3 B3 F4|C3 E3 G3 C4 E4|C3 G3 Bb3 C4 E4|F2 F3 A3 C4 E4|F#2 C3 A3 C4 Eb4|Ab2 F3 B3 C4 D4|G2 F3 G3 B3 D4
G2 E3 G3 C4 E4|G2 D3 G3 C4 F4|G2 D3 G3 B3 F4|G2 Eb3 A3 C4 F#4|G2 E3 G3 C4 G4|G2 D3 G3 C4 F4|G2 D3 G3 B3 F4|C2 C3 G3 Bb3 E4
C2 C3 F3 A3 C4|C2 B2 G3 B3 D4"""


def bach():
    """The first prelude at its own speed, at half speed below and at double and triple speed above, all in step."""
    s = Score(35, loose=.004)
    bars = [[key(n) for n in bar.split()] for line in PRELUDE.split('\n') for bar in line.split('|')]
    size = len(bars)
    force = curve((0, .2), (7, .4), (11, .55), (15, .5), (22, .85), (28, 1), (31, .7), (size, .25))
    clock = Clock([64 + 5 * force(n) - (14 if n == size - 1 else 0) for n in range(size)])
    order = (0, 1, 2, 3, 4, 2, 3, 4)
    for n, notes in enumerate(bars):
        at, power = n * 4, force(n)
        for k in range(16):                             # as written
            step = order[k % 8]
            s.add(clock(at + k / 4), notes[step], 34 + 24 * power + (5 if step in (0, 4) else 0), 1.6 if step < 2 else .3, MELODY)
        if n >= 4:                                      # twice as fast, an octave up
            for k in range(32):
                step = order[k % 8]
                s.add(clock(at + k / 8), notes[step] + (12 if n < 15 else 24), 20 + 22 * power + 3 * (step == 4), .16, SHIMMER)
        if n >= 8:                                      # half as fast, an octave down
            for k in range(8):
                p = notes[order[k]] - 12
                if k == 0 or p >= 43:                   # leave the bottom open
                    s.add(clock(at + k / 2), p if p >= 24 else p + 12, 32 + 26 * power, .8, BASS)
        if n >= 19 and n < size - 2:                    # three times as fast, at the very top
            for k in range(24):
                step = order[k % 8]
                p = notes[step] + 36
                s.add(clock(at + k / 6), p if p <= 104 else p - 12, 18 + 20 * power, .14, SHIMMER)
        if n >= 6:                                      # and the top note of every bar, sung once
            s.add(clock(at) - .01, notes[4] + 12, 44 + 32 * power, 2.8, MELODY)
            if n >= 19:
                s.add(clock(at), notes[4] + 24, 32 + 28 * power, 2.8, MELODY)
    end = clock(size * 4)
    for k, p in enumerate((24, 36, 43, 52, 60, 64, 67, 72, 76, 84, 91, 96, 100)):
        s.add(end + .09 * k, p, 46 - k, 3, MELODY)
    s.pedal([clock(n * 4) for n in range(size + 1)], end + 6)
    return s.finish()


def satie():
    """The first Gymnopédie, with a star falling onto each note of the tune."""
    s = Score(66, loose=.01)
    first = ['r:1 F#5:1 A5:1', 'G5:1 F#5:1 C#5:1', 'B4:1 C#5:1 D5:1', 'A4:3', 'F#4:3', 'r:3', 'r:3', 'r:3']
    second = [*first[:4], 'C#5:3', 'F#5:3', 'E5:3', 'r:3', 'r:3', 'r:3']
    sway = [((43,), (59, 62, 66)), ((38,), (57, 61, 66))]
    away = [((42,), (57, 61, 64)), ((35,), (57, 62, 66)), ((40,), (55, 59, 66)), ((45,), (55, 59, 62)), ((38,), (57, 61, 66)), ((38,), (57, 62, 66))]
    bars = [('', h) for h in sway * 2]
    for _ in range(2):
        bars += [(line, sway[n % 2]) for n, line in enumerate(first)]
        bars += [(line, sway[n % 2] if n < 4 else away[n - 4]) for n, line in enumerate(second)]
    bars += [(line, sway[n % 2]) for n, line in enumerate(first[:5])] + [('', sway[1])]
    size, clock = len(bars), Clock([76 - (12 if n > len(bars) - 4 else 0) + 3 * math.sin(n / 4 * math.pi) for n in range(len(bars))], 3)
    force = curve((0, .15), (10, .35), (22, .6), (34, 1), (40, .8), (size, .2))
    for n, (line, (bass, hand)) in enumerate(bars):
        at, power = n * 3, force(n)
        s.add(clock(at), bass[0], 38 + 14 * power, 2.2, BASS)
        if n >= 22:
            s.add(clock(at) + .01, bass[0] - 12, 34 + 14 * power, 2.2, BASS)
        for p in hand:
            s.add(clock(at + 1), p, 30 + 10 * power, 1.4, INNER)
            if n >= 30:
                s.add(clock(at + 2) + .01, p + 12, 24 + 8 * power, 1, INNER)
        harmony = {p % 12 for p in (*bass, *hand)}
        glow = harmony | {2, 6, 9} if 7 not in harmony else harmony | {2, 6}
        sung = tune(line) if line else []
        for beat, pitch, beats in sung:
            length = beats * 60 / 76 * .97
            s.add(clock(at + beat), pitch, 50 + 18 * power + 2 * beat, length, MELODY)
            if n >= 22:
                s.add(clock(at + beat), pitch + 12, 40 + 16 * power, length, MELODY)
            if n >= 12:                                 # the star: a run that brakes as it lands on the note
                sky = [p for p in pool(glow, pitch + 13, 106)][::-1]
                count = min(len(sky), 5 + round(8 * power))
                for k, p in enumerate(sky[-count:]):
                    s.add(clock(at + beat) - .95 * (1 - (k + .3) / count) ** 1.5, p, 20 + 14 * power * (1 - k / count) + 4, .3, SHIMMER)
        if not sung and n > 4 or n in (1, 3):           # where the tune rests, the stars go back up
            sky = pool(glow, 66, 104)
            for k, p in enumerate(sky):
                s.add(clock(at + 3 * (k / len(sky)) ** .8), p, 20 + 14 * power * math.sin(math.pi * k / len(sky)) + 3, .4, SHIMMER)
    end = clock(size * 3)
    for k, p in enumerate((26, 38, 45, 57, 61, 66, 69, 78, 81, 90, 97, 102)):
        s.add(end + .12 * k, p, 38 - k, 3, MELODY)
    s.pedal([clock(n * 3) for n in range(size + 1)], end + 6)
    return s.finish()


def clair(root=library.ROOT):
    """A pianist's own Clair de Lune, untouched, with its tune coming back as echoes from higher up the keyboard."""
    entry = next(e for e in library.load_manifest(root) if e['id'] == 'claude-debussy-clair-de-lune')
    piece = library.read_midi(root / entry['file'])
    s, notes = Score(5, loose=.004), piece['notes']
    s.pedals = list(piece['pedals'])
    s.notes = [(n['start'], n['pitch'], n['velocity'], n['duration'], MELODY + 1) for n in notes]
    for i, n in enumerate(notes):
        around = [m for m in notes[max(0, i - 12):i + 12] if abs(m['start'] - n['start']) < .05]
        if n['pitch'] < 63 or n['pitch'] < max(m['pitch'] for m in around) or n['duration'] < .12:
            continue
        for wait, up, share in ((.46, 12, .62), (.92, 24, .48), (1.38, 12, .38)):
            at, pitch = n['start'] + wait, n['pitch'] + up
            # An echo keeps quiet when the harmony has moved on to something it would rub against.
            near_by = [m['pitch'] % 12 for m in notes[max(0, i - 20):i + 40] if at - .5 < m['start'] < at + .35]
            if pitch <= 106 and not any((pitch - m) % 12 in (1, 11) for m in near_by):
                s.add(at, pitch, max(20, n['velocity'] * share), .4, SHIMMER)
    return s.finish()
