import io
import threading
import time
import unittest

import mido
import numpy as np

from piano_player.desktop import DesktopEngine
from piano_player.pianodisc import (AMPLITUDE, CONTROL, NOTE_ON, PianoDiscEncoder, byte_units,
                                    decode, encode_messages, message_bytes, soften)


def performance(seed=3, count=400):
    rng = np.random.default_rng(seed)
    events, t = [], .0
    for index in range(count):
        t += float(rng.choice([0, .002, .04, .15, .5]))
        note, velocity = int(rng.integers(21, 109)), int(rng.integers(1, 128))
        events += [mido.Message('note_on', note=note, velocity=velocity, time=t),
                   mido.Message('note_off', note=note, time=t + .3)]
        if index % 25 == 0:
            events.append(mido.Message('control_change', control=64, value=0 if index % 50 else 127, time=t))
    return sorted(events, key=lambda m: m.time)


def expected(events):
    return [message_bytes(m) for m in events if message_bytes(m) is not None]


class FormatTests(unittest.TestCase):
    def test_byte_is_marker_then_msb_first_bits_short_for_one(self):
        self.assertEqual(byte_units(0x90), [1, 1, 2, 2, 1, 2, 2, 2, 2])
        self.assertEqual(byte_units(0x00), [1] + [2] * 8)

    def test_messages_map_to_channel_one_note_on_and_on_off_pedal(self):
        self.assertEqual(message_bytes(mido.Message('note_on', channel=5, note=60, velocity=70)),
                         (NOTE_ON, (60, 70)))
        self.assertEqual(message_bytes(mido.Message('note_off', note=60, velocity=40)), (NOTE_ON, (60, 0)))
        self.assertEqual(message_bytes(mido.Message('control_change', control=64, value=90)),
                         (CONTROL, (64, 127)))
        self.assertEqual(message_bytes(mido.Message('control_change', control=64, value=20)),
                         (CONTROL, (64, 0)))
        self.assertIsNone(message_bytes(mido.Message('control_change', control=123, value=0)))

    def test_idle_carrier_matches_reference_2004_hz_square_wave(self):
        signal = PianoDiscEncoder(44100).render(44100)
        crossings = np.nonzero(np.diff(np.signbit(signal).astype(np.int8)))[0]
        self.assertEqual(set(np.diff(crossings).tolist()), {11})
        self.assertAlmostEqual(float(np.abs(signal).max()), AMPLITUDE, places=5)

    def test_performance_round_trips_with_bounded_latency(self):
        events = performance()
        audio = encode_messages(events)
        self.assertEqual(audio.shape[1], 2)
        self.assertFalse(np.any(audio[:, 0]))
        decoded = decode(audio[:, 1])
        self.assertEqual([(status, tuple(data)) for _, status, data in decoded],
                         [(status, tuple(data)) for status, data in expected(events)])
        # Serial bytes delay dense chords slightly; isolated events stay within a few ms.
        delays = [when - 1.0 - m.time for (when, _, _), m in
                  zip(decoded, [m for m in events if message_bytes(m)])]
        self.assertGreaterEqual(min(delays), 0)
        self.assertLess(float(np.median(delays)), .004)

    def test_block_size_does_not_change_the_signal(self):
        events = performance(count=40)
        whole, pieces = PianoDiscEncoder(), PianoDiscEncoder()
        whole.schedule(events)
        pieces.schedule(events)
        one = whole.render(44100 * 14)
        many = np.concatenate([pieces.render(size) for size in [1, 7, 2048, 333] * 2000])[:len(one)]
        np.testing.assert_array_equal(one, many)

    def test_other_sample_rates_keep_symbol_timing(self):
        events = performance(count=60)
        audio = encode_messages(events, sample_rate=48000)
        self.assertEqual(len(decode(audio[:, 1], 48000)), len(expected(events)))

    def test_release_all_lifts_sounding_keys_and_pedal_and_drops_future_notes(self):
        encoder = PianoDiscEncoder()
        encoder.schedule([mido.Message('note_on', note=60, velocity=80, time=0),
                          mido.Message('control_change', control=64, value=127, time=0),
                          mido.Message('note_on', note=72, velocity=80, time=5)])
        signal = [encoder.render(4410)]
        encoder.release_all()
        while not encoder.idle:
            signal.append(encoder.render(2048))
        signal.append(encoder.render(2048))
        decoded = [(status, tuple(data)) for _, status, data in decode(np.concatenate(signal))]
        self.assertEqual(decoded, [(NOTE_ON, (60, 80)), (CONTROL, (64, 127)),
                                   (NOTE_ON, (60, 0)), (CONTROL, (64, 0))])


class PianoDiscSink:
    writes, stops, aborts = [], 0, 0
    def __init__(self, **kwargs): self.latency = 0
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def stop(self): PianoDiscSink.stops += 1
    def abort(self): PianoDiscSink.aborts += 1
    def write(self, audio):
        assert audio.flags.c_contiguous
        PianoDiscSink.writes.append(audio.copy())
        time.sleep(.001)
        return False


class DesktopPianoDiscTests(unittest.TestCase):
    def test_volume_softens_strikes_but_not_releases_or_pedal(self):
        events = [mido.Message('control_change', control=64, value=127), mido.Message('note_on', note=60, velocity=100),
                  mido.Message('note_on', note=62, velocity=12), mido.Message('note_on', note=60, velocity=0)]
        self.assertEqual([message_bytes(m)[1][1] for m in soften(events, .5)], [127, 60, 12, 0])
        self.assertEqual([message_bytes(m)[1][1] for m in soften(events, 0)], [127, 20, 12, 0])
        self.assertEqual(soften(events, 1), events)

    def test_pianodisc_mode_streams_data_without_loading_an_instrument(self):
        PianoDiscSink.writes, PianoDiscSink.stops, PianoDiscSink.aborts = [], 0, 0
        incoming = __import__('tests.test_desktop', fromlist=['BlockingInput']).BlockingInput()

        def forbidden(*args, **kwargs):
            raise AssertionError('PianoDisc mode loaded the instrument')

        def compose(*args, **kwargs):
            return {'seed': args[0], 'tonic': 0, 'character': 'flowing', 'duration': .6, 'blueprint': 'arch',
                    'notes': [{'pitch': 60, 'velocity': 65, 'start': .1, 'duration': 2.0},
                              {'pitch': 64, 'velocity': 50, 'start': .2, 'duration': .2}],
                    'pedals': [{'time': .05, 'value': 127}]}

        engine = DesktopEngine(stdin=incoming, stdout=io.StringIO(), renderer_factory=forbidden,
                               stream_factory=PianoDiscSink, compose_fn=compose, diagnostics_path=None)
        thread = threading.Thread(target=engine.run)
        thread.start()
        incoming.send({'command': 'volume', 'value': 0.5})
        incoming.send({'command': 'play', 'style': 'flowing', 'output_mode': 'pianodisc'})
        deadline = time.monotonic() + 5
        # Preamble plus ~0.5 s of performance, then stop while note 60 and the pedal are held.
        while time.monotonic() < deadline and sum(len(w) for w in PianoDiscSink.writes) < 44100 * 1.5:
            time.sleep(.003)
        incoming.send({'command': 'stop'})
        while time.monotonic() < deadline and not PianoDiscSink.stops:
            time.sleep(.003)
        incoming.send({'command': 'quit'})
        thread.join(3)
        self.assertFalse(thread.is_alive())
        audio = np.concatenate(PianoDiscSink.writes)
        self.assertFalse(np.any(audio[:, 0]), 'left (accompaniment) channel should be silent')
        decoded = [(round(when, 2), status, tuple(data)) for when, status, data in decode(audio[:, 1])]
        self.assertEqual([d[1:] for d in decoded],
                         [(CONTROL, (64, 127)), (NOTE_ON, (60, 42)), (NOTE_ON, (64, 35)),
                          (NOTE_ON, (64, 0)), (NOTE_ON, (60, 0)), (CONTROL, (64, 0))])
        self.assertAlmostEqual(decoded[1][0], 1.1, delta=.02)
        # The final releases must be drained to the piano, not discarded.
        self.assertGreater(PianoDiscSink.stops, 0)
        self.assertEqual(PianoDiscSink.aborts, 0)


if __name__ == '__main__':
    unittest.main()
