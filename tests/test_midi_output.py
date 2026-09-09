import time
import unittest

import mido

from piano_player.midi_output import VirtualMidiOutput


class FakePort:
    def __init__(self): self.name, self.sent, self.closed = None, [], False
    def open_virtual_port(self, name): self.name = name
    def send_message(self, data): self.sent.append((time.monotonic(), data))
    def close_port(self): self.closed = True


class VirtualMidiOutputTests(unittest.TestCase):
    def test_schedules_by_performed_time_and_panics_all_channels(self):
        port = FakePort()
        output = VirtualMidiOutput(midi_out=port)
        started = time.monotonic() + .02
        output.schedule([
            mido.Message('note_on', note=60, velocity=70, time=.01),
            mido.Message('note_off', note=60, time=.03),
        ], start_time=started)
        deadline = time.monotonic() + .2
        while len(port.sent) < 2 and time.monotonic() < deadline:
            time.sleep(.002)
        self.assertEqual(port.name, 'Piano Player')
        self.assertEqual([data[0] & 0xf0 for _, data in port.sent[:2]], [0x90, 0x80])
        self.assertGreaterEqual(port.sent[0][0], started + .007)
        output.close()
        self.assertTrue(port.closed)
        self.assertEqual(len(port.sent), 2 + 16 * 3)
