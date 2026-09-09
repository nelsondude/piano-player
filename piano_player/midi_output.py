"""A virtual MIDI source with monotonic, cancellable event scheduling."""
from __future__ import annotations

import heapq
import itertools
import threading
import time

import mido


class VirtualMidiOutput:
    """Expose Piano Player to macOS MIDI clients and preserve performed timing."""

    def __init__(self, name="Piano Player", midi_out=None, clock=time.monotonic):
        if midi_out is None:
            try:
                import rtmidi
            except ImportError as exc:
                raise RuntimeError("MIDI output requires python-rtmidi") from exc
            midi_out = rtmidi.MidiOut()
        self._out = midi_out
        self._clock = clock
        self._condition = threading.Condition()
        self._events = []
        self._serial = itertools.count()
        self._closed = False
        self._out.open_virtual_port(name)
        self._thread = threading.Thread(target=self._run, name="midi-output", daemon=True)
        self._thread.start()

    def schedule(self, events, start_time=None):
        start_time = self._clock() if start_time is None else start_time
        with self._condition:
            for message in events:
                heapq.heappush(self._events, (start_time + message.time, next(self._serial), message))
            self._condition.notify_all()

    def _send(self, message):
        self._out.send_message(message.bytes())

    def _run(self):
        while True:
            with self._condition:
                while not self._events and not self._closed:
                    self._condition.wait()
                if self._closed:
                    return
                deadline, _, message = self._events[0]
                remaining = deadline - self._clock()
                if remaining > 0:
                    self._condition.wait(remaining)
                    continue
                heapq.heappop(self._events)
                # Keep panic ordered after any event already due. Otherwise a
                # note-on could race just after panic's all-notes-off messages.
                self._send(message)

    def panic(self):
        with self._condition:
            self._events.clear()
            self._condition.notify_all()
        for channel in range(16):
            self._send(mido.Message("control_change", channel=channel, control=64, value=0))
            self._send(mido.Message("control_change", channel=channel, control=123, value=0))
            self._send(mido.Message("control_change", channel=channel, control=120, value=0))

    def close(self):
        if self._closed:
            return
        self.panic()
        with self._condition:
            self._closed = True
            self._condition.notify_all()
        self._thread.join(timeout=1)
        self._out.close_port()
