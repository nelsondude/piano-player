import unittest
import numpy as np
from piano_player.live import MidiSequence, Headroom


class LiveTests(unittest.TestCase):
    def test_midi_on_boundaries_is_delivered_once_with_sample_accuracy(self):
        piece = {'duration': .3, 'notes': [dict(pitch=60, velocity=80, start=.1, duration=.1)],
                 'pedals': [dict(time=.0, value=127), dict(time=.3, value=0)]}
        sequence = MidiSequence(piece, 1000, tail=0)
        blocks = []
        while not sequence.done:
            blocks.append(sequence.take(100))
        self.assertEqual([len(b) for b in blocks], [1, 1, 1, 1])
        self.assertEqual([m.type for b in blocks for m in b], ['control_change', 'note_on', 'note_off', 'control_change'])
        self.assertTrue(all(m.time == 0 for b in blocks for m in b))
        self.assertTrue(sequence.done)

    def test_live_gain_only_reduces_and_rejects_nonfinite(self):
        gain = Headroom(4)
        self.assertAlmostEqual(float(gain.apply(np.array([.1]))[0]), .4)
        self.assertAlmostEqual(float(gain.apply(np.array([.5]))[0]), .9)
        self.assertAlmostEqual(float(gain.apply(np.array([.1]))[0]), .18)
        with self.assertRaises(RuntimeError): gain.apply(np.array([float('nan')]))

    def test_seek_restores_notes_and_pedal_and_continues_from_new_position(self):
        piece = {'duration': 4, 'notes': [dict(pitch=60, velocity=80, start=1, duration=2)],
                 'pedals': [dict(time=.5, value=127), dict(time=3.5, value=0)]}
        sequence = MidiSequence(piece, 1000, tail=0)
        restored = sequence.seek(2)
        self.assertEqual(sequence.position, 2)
        self.assertTrue(any(m.type == 'note_on' and m.note == 60 for m in restored))
        self.assertTrue(any(m.type == 'control_change' and m.control == 64 and m.value == 127
                            for m in restored))
        remaining = sequence.remaining()
        self.assertAlmostEqual(next(m.time for m in remaining if m.type == 'note_off'), 1)

    def test_seek_is_clamped_to_sequence_bounds(self):
        piece = {'duration': 2, 'notes': [], 'pedals': []}
        sequence = MidiSequence(piece, 1000, tail=0)
        sequence.seek(-5)
        self.assertEqual(sequence.position, 0)
        sequence.seek(20)
        self.assertEqual(sequence.position, 2)
        self.assertTrue(sequence.done)

    def test_renderer_interleaves_channels_for_sounddevice(self):
        import threading
        from piano_player.render import Renderer
        renderer = Renderer.__new__(Renderer)
        renderer.processing_lock = threading.RLock()
        renderer.sample_rate = 44100
        renderer.plugin = lambda *args, **kwargs: np.arange(4096, dtype='float32').reshape(2, 2048)
        audio = renderer.live_block([])
        self.assertEqual(audio.shape, (2048, 2))
        self.assertTrue(audio.flags.c_contiguous)
        self.assertEqual(list(audio[1]), [1, 2049])
