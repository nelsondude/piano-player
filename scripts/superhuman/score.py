"""Notes, harmony and time for the superhuman pieces, and the limits that keep them kind to a real piano."""
from itertools import product
import random

import numpy as np

from piano_player import library

# Measured against the 1,724 pieces in the library on 2026-12-21; the busiest had 63 onsets in a second, 21 keys
# held, and a note arriving 60 ms late on the PianoDisc signal.
LIMITS = dict(onsets_per_second=45, keys_held=20, late_ms=45, repeat_ms=125, loudest=108)
REPEAT, LIFT = .13, .06                 # seconds between strikes of a key, and for it to come back up
SOFTEST = 20                            # quieter strikes may not sound on a real action
MELODY, BASS, INNER, SHIMMER = 4, 3, 2, 1       # who keeps a key when two voices want it

NAMES = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
CHORDS = {'': (0, 4, 7), 'm': (0, 3, 7), 'maj7': (0, 4, 7, 11), 'maj9': (0, 4, 7, 11, 2), 'lyd': (0, 4, 7, 11, 6),
          'm7': (0, 3, 7, 10), 'm9': (0, 3, 7, 10, 2), 'm11': (0, 3, 7, 10, 5), '69': (0, 4, 7, 9, 2),
          '6': (0, 4, 7, 9), '7': (0, 4, 7, 10), '7b9': (0, 4, 7, 10, 1), 'm7b5': (0, 3, 6, 10),
          '13sus': (0, 5, 10, 2, 9), '7sus': (0, 5, 7, 10), '13': (0, 4, 10, 2, 9), 'sus2': (0, 2, 7),
          'm6': (0, 3, 7, 9), 'm7b5': (0, 3, 6, 10), '9': (0, 4, 7, 10, 2)}


def key(name):
    """'Bb' to 10, 'C#5' to 73."""
    value = NAMES[name[0]] + name.count('#') - name[1:].count('b')
    octave = name.lstrip('ABCDEFG').lstrip('#b')
    return value + 12 * (int(octave) + 1) if octave else value % 12


def chord(name):
    """'F#m9' to (root, pitch classes)."""
    size = 2 if name[1:2] in ('#', 'b') else 1
    root = key(name[:size])
    return root, tuple((root + i) % 12 for i in CHORDS[name[size:]])


def pool(classes, low, high):
    return [p for p in range(low, high + 1) if p % 12 in classes]


def near(classes, target, low=21, high=108):
    return min(pool(classes, low, high), key=lambda p: (abs(p - target), p))


def tune(text):
    """'F5:2 r:1' to [(beat, pitch, beats)]."""
    beat, out = 0.0, []
    for word in text.split():
        name, _, beats = word.partition(':')
        if name != 'r':
            out.append((beat, key(name), float(beats)))
        beat += float(beats)
    return out


def voicing(classes, before, low, high):
    """One pitch for each class, moving as little as possible from the last chord."""
    def cost(notes):
        ordered = sorted(notes)
        gaps = [b - a for a, b in zip(ordered, ordered[1:])]
        move = sum(min(abs(n - b) for b in before) for n in notes) if before else abs(sum(notes) / len(notes) - (low + high) / 2)
        return move + 4 * sum(g < 2 for g in gaps) + 2 * sum(g > 7 for g in gaps)
    return sorted(min(product(*(pool((c,), low, high) for c in classes)), key=cost))


def curve(*points):
    xs, ys = zip(*points)
    return lambda x: float(np.interp(x, xs, ys))


class Clock:
    """Beats to seconds, with a tempo for every bar that eases into the next one."""

    def __init__(self, tempos, beats=4):
        steps = 8
        at = np.arange(len(tempos) * beats * steps + 1) / steps
        speed = np.interp(at, (np.arange(len(tempos)) + .5) * beats, tempos)
        self.beats, self.at = beats, at
        self.time = np.concatenate([[0], np.cumsum(60 / speed[:-1] / steps)])
        self.last = 60 / speed[-1]

    def __call__(self, beat):
        if beat > self.at[-1]:
            return self.time[-1] + (beat - self.at[-1]) * self.last
        return float(np.interp(beat, self.at, self.time))


class Score:
    def __init__(self, seed, loose=.006):
        self.random, self.loose = random.Random(seed), loose
        self.notes, self.pedals = [], []

    def add(self, start, pitch, velocity, length, voice=INNER, loose=None):
        spread = self.loose if loose is None else loose
        start = float(max(0, start + self.random.gauss(0, spread) if spread else start))
        if velocity >= SOFTEST - 4 and 21 <= pitch <= 108:
            self.notes.append((start, int(pitch), velocity + self.random.gauss(0, 1.6), length, voice))

    def pedal(self, times, end, catch=.13):
        """Change the pedal at each time: up just before the new harmony, down once its bass is held."""
        for number, start in enumerate(times):
            if number:
                self.pedals.append(dict(time=max(0, start - .03), value=0))
            self.pedals.append(dict(time=start + catch if number else start, value=127))
        self.pedals.append(dict(time=end, value=0))

    def finish(self):
        """Settle keys that several voices want, and leave the action time to reset."""
        kept = {}
        for note in sorted(self.notes, key=lambda n: (n[0], -n[4], -n[2])):
            line = kept.setdefault(note[1], [])
            if line and note[0] - line[-1][0] < REPEAT:
                old = line[-1]
                if note[4] > old[4]:        # the more important voice keeps the key, at its own time
                    line[-1] = note
                    if len(line) > 1 and note[0] - line[-2][0] < REPEAT:
                        line.pop(-2)
                elif note[4] == old[4]:
                    line[-1] = (*old[:2], max(old[2], note[2]), max(old[3], note[3]), old[4])
                continue
            line.append(note)
        notes = []
        for pitch, line in kept.items():
            for this, following in zip(line, [*line[1:], None]):
                length = max(.06, this[3])
                if following:
                    length = min(length, following[0] - this[0] - LIFT)
                notes.append(dict(pitch=pitch, velocity=round(min(LIMITS['loudest'], max(SOFTEST, this[2]))),
                                  start=round(this[0], 4), duration=round(length, 4)))
        return library._finish(notes, sorted(self.pedals, key=lambda p: p['time']))
