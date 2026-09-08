"""Frame-accurate MIDI blocks and downward-only live output headroom."""
import math
import numpy as np
from .render import messages


class MidiSequence:
    def __init__(self, piece, sample_rate, tail=1.25):
        self.events = [(round(m.time * sample_rate), m) for m in messages(piece)]
        self.sample_rate = sample_rate
        self.end = math.ceil((piece['duration'] + tail) * sample_rate)
        self.frame = 0
        self.cursor = 0

    def take(self, frames):
        block = []
        end = self.frame + frames
        while self.cursor < len(self.events) and self.events[self.cursor][0] < end:
            frame, message = self.events[self.cursor]
            block.append(message.copy(time=max(0, frame - self.frame) / self.sample_rate))
            self.cursor += 1
        self.frame = end
        return block

    @property
    def done(self):
        return self.frame >= self.end and self.cursor >= len(self.events)


class Headroom:
    def __init__(self, gain):
        self.gain = gain

    def apply(self, audio):
        if not np.isfinite(audio).all():
            raise RuntimeError('Plugin returned non-finite audio')
        peak = float(np.max(np.abs(audio), initial=0))
        if peak:
            self.gain = min(self.gain, .9 / peak)
        # Never bring gain back up within a session: no compressor pumping.
        return audio * self.gain
