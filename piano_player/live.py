"""Frame-accurate MIDI blocks and downward-only live output headroom."""
import math
import bisect
import numpy as np
from .render import messages


class MidiSequence:
    def __init__(self, piece, sample_rate, tail=1.25):
        self.events = [(round(m.time * sample_rate), m) for m in messages(piece)]
        self.sample_rate = sample_rate
        self.end = math.ceil((piece['duration'] + tail) * sample_rate)
        self.frame = 0
        self.cursor = 0

    @property
    def position(self):
        return self.frame / self.sample_rate

    def seek(self, seconds):
        """Move to a score position and return MIDI needed to restore its sounding state."""
        target = max(0, min(round(seconds * self.sample_rate), self.end))
        frames = [frame for frame, _ in self.events]
        self.cursor = bisect.bisect_left(frames, target)
        self.frame = target
        active = {}
        controls = {}
        for _, message in self.events[:self.cursor]:
            if message.type == 'note_on' and message.velocity > 0:
                active[(message.channel, message.note)] = message
            elif message.type in ('note_off', 'note_on'):
                active.pop((message.channel, message.note), None)
            elif message.type == 'control_change':
                controls[(message.channel, message.control)] = message
        restored = [message.copy(time=0) for message in controls.values()]
        restored.extend(message.copy(time=0) for message in active.values())
        return restored

    def remaining(self):
        """Return future events with times relative to the current cursor."""
        return [message.copy(time=max(0, frame - self.frame) / self.sample_rate)
                for frame, message in self.events[self.cursor:]]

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
