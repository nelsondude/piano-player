"""PianoDisc analog-MIDI ("PianoCD") encoding for a player piano's audio input.

PianoDisc CD/MP3 material carries piano control data on the right channel and
accompaniment on the left. Measured from PianoDisc iQ library MP3s (see
docs/PIANODISC.md): the data channel is a continuous square wave whose
half-cycles are symbols. A long half-cycle (2 units, 11 samples at 44.1 kHz,
i.e. a 2004.5 Hz idle carrier) is a 0; a short half-cycle (1 unit, 5.5 samples)
is a 1. Each byte is a 1 marker followed by eight data bits, most significant
first. Bytes are ordinary channel-1 MIDI, with running status inside a burst.
"""
from __future__ import annotations

from collections import deque
import heapq
import itertools

import numpy as np

UNIT_SECONDS = 5.5 / 44100          # one short half-cycle
AMPLITUDE = 0.115                   # measured level of the reference data channel
PREAMBLE_SECONDS = 1.0              # idle carrier before the first data, as in the reference
NOTE_ON, CONTROL = 0x90, 0xB0
SUSTAIN = 64
SOFTEST_STRIKE = 20                 # volume never pulls a strike below this


def message_bytes(message):
    """Map a mido message to (status, data bytes) on MIDI channel 1, or None."""
    if message.type == 'note_on' and message.velocity > 0:
        return NOTE_ON, (message.note, max(1, min(127, message.velocity)))
    if message.type in ('note_on', 'note_off'):
        return NOTE_ON, (message.note, 0)
    if message.type == 'control_change' and message.control == SUSTAIN:
        # PianoDisc pedals are on/off; intermediate values are misread.
        return CONTROL, (SUSTAIN, 127 if message.value >= 64 else 0)
    return None


def soften(messages, level, floor=SOFTEST_STRIKE):
    """Scale key strikes by `level` (0-1), leaving releases and the pedal untouched.

    Scaling velocity rather than audio keeps the data signal, and so the pedal, at full strength.
    """
    if level >= 1:
        return list(messages)
    return [m.copy(velocity=round(floor + (m.velocity - floor) * max(0, level)))
            if m.type == 'note_on' and m.velocity > floor else m for m in messages]


def byte_units(value):
    """Half-cycle lengths (in units) for one byte: marker 1, then MSB-first bits."""
    units = [1]
    for shift in range(7, -1, -1):
        units.append(1 if value >> shift & 1 else 2)
    return units


class PianoDiscEncoder:
    """Stream MIDI as a continuous PianoDisc data signal, one block at a time."""

    def __init__(self, sample_rate=44100, amplitude=AMPLITUDE):
        self.sample_rate = sample_rate
        self.amplitude = amplitude
        self._unit = sample_rate * UNIT_SECONDS
        self._frame = 0                 # absolute frame at the start of the next render
        self._level = 1.0
        self._transition = 2 * self._unit
        self._symbols = deque()         # queued data half-cycles, in units
        self._events = []               # (frame, serial, status, data)
        self._serial = itertools.count()
        self._running = None            # status byte usable for running status
        self._held = set()
        self._pedal = False

    @property
    def idle(self):
        return not self._symbols and not self._events

    def schedule(self, messages):
        """Queue messages whose .time is seconds after the start of the next render."""
        for message in messages:
            encoded = message_bytes(message)
            if encoded is None:
                continue
            frame = self._frame + max(0, round(message.time * self.sample_rate))
            heapq.heappush(self._events, (frame, next(self._serial), *encoded))

    def release_all(self):
        """Drop future events and lift every key and the pedal as soon as possible."""
        self._events.clear()
        for note in sorted(self._held):
            heapq.heappush(self._events, (self._frame, next(self._serial), NOTE_ON, (note, 0)))
        heapq.heappush(self._events, (self._frame, next(self._serial), CONTROL, (SUSTAIN, 0)))

    def _enqueue_due(self, when):
        while self._events and self._events[0][0] <= when:
            _, _, status, data = heapq.heappop(self._events)
            if status == NOTE_ON:
                (self._held.add if data[1] else self._held.discard)(data[0])
            else:
                self._pedal = data[1] >= 64
            payload = ([] if status == self._running else [status]) + list(data)
            self._running = status
            for value in payload:
                self._symbols.extend(byte_units(value))

    def _next_units(self, when):
        self._enqueue_due(when)
        if self._symbols:
            return self._symbols.popleft()
        # An idle 0 ends the burst; the decoder expects a fresh status after it.
        self._running = None
        return 2

    def render(self, frames):
        """Return `frames` samples of the data channel (mono float32)."""
        out = np.empty(frames, dtype=np.float32)
        start = self._frame
        end = start + frames
        cursor = start
        while True:
            transition = self._transition
            if transition >= end:
                out[cursor - start:] = self._level
                break
            whole = int(transition)
            out[cursor - start:whole - start] = self._level
            # Box-filter the sample containing the edge so 5.5-sample symbols keep their timing.
            fraction = transition - whole
            out[whole - start] = self._level * (2 * fraction - 1)
            cursor = whole + 1
            self._level = -self._level
            self._transition = transition + self._next_units(transition) * self._unit
        self._frame = end
        return out * self.amplitude

    def stereo(self, frames, left=None):
        """Stereo block: accompaniment (silence by default) left, data right."""
        right = self.render(frames)
        left = np.zeros(frames, dtype=np.float32) if left is None else left
        return np.ascontiguousarray(np.stack([left, right], axis=1), dtype=np.float32)

    def preamble(self, seconds=PREAMBLE_SECONDS):
        return self.stereo(round(seconds * self.sample_rate))


def decode(data, sample_rate=44100):
    """Decode a PianoDisc data channel into (seconds, status, data bytes) messages."""
    signal = np.asarray(data, dtype=np.float64)
    crossings = np.nonzero(np.diff(np.signbit(signal).astype(np.int8)))[0]
    if len(crossings) < 2:
        return []
    unit = sample_rate * UNIT_SECONDS
    units = np.rint(np.diff(crossings) / unit).astype(int)
    words = []
    i = 0
    while i + 9 <= len(units):
        if units[i] == 1:
            value = 0
            for k in range(1, 9):
                value = value << 1 | (units[i + k] == 1)
            words.append(((crossings[i] + 1) / sample_rate, value))
            i += 9
        else:
            i += 1
    lengths = {0x80: 2, 0x90: 2, 0xA0: 2, 0xB0: 2, 0xC0: 1, 0xD0: 1, 0xE0: 2}
    result, status, buffer, started = [], None, [], 0.0
    for when, value in words:
        if value >= 0x80:
            status, buffer = value, []
            continue
        if status is None:
            continue
        if not buffer:
            started = when
        buffer.append(value)
        if len(buffer) == lengths.get(status & 0xF0, 99):
            result.append((started, status, tuple(buffer)))
            buffer = []
    return result


def encode_messages(messages, sample_rate=44100, tail=1.0):
    """Offline stereo PianoDisc audio for messages with absolute .time in seconds."""
    messages = sorted(messages, key=lambda m: m.time)
    encoder = PianoDiscEncoder(sample_rate)
    blocks = [encoder.preamble()]
    end = (messages[-1].time if messages else 0) + tail
    encoder.schedule(messages)
    total = round(end * sample_rate)
    block = 4096
    for _ in range(0, total, block):
        blocks.append(encoder.stereo(block))
    while not encoder.idle:
        blocks.append(encoder.stereo(block))
    return np.concatenate(blocks)


def main(argv=None):
    import argparse
    import mido
    import soundfile as sf
    parser = argparse.ArgumentParser(description='Encode a MIDI file as PianoDisc audio (data on the right channel)')
    parser.add_argument('midi')
    parser.add_argument('output', help='WAV/FLAC path')
    parser.add_argument('--sample-rate', type=int, default=44100)
    args = parser.parse_args(argv)
    seconds, events = 0.0, []
    for message in mido.MidiFile(args.midi):
        seconds += message.time
        if not message.is_meta:
            events.append(message.copy(time=seconds))
    audio = encode_messages(events, args.sample_rate)
    sf.write(args.output, audio, args.sample_rate, subtype='PCM_16')
    decoded = decode(audio[:, 1], args.sample_rate)
    print(f'Wrote {args.output}: {len(audio) / args.sample_rate:.1f} s, {len(decoded)} PianoDisc messages')


if __name__ == '__main__':
    main()
