"""Host gain must not make a clean, louder instrument overload the output."""
from pathlib import Path
import tempfile
import unittest
import numpy as np
import soundfile as sf
from piano_player.render import Renderer


class RenderHeadroomTests(unittest.TestCase):
    def test_hot_host_gain_attenuates_whole_piece_without_compressing_dynamics(self):
        renderer = Renderer.__new__(Renderer)
        renderer.sample_rate = 100
        renderer.gain = 4
        renderer.manifest = {}
        renderer.plugin_path = 'test-only'
        renderer.state_hash = 'test-only'
        levels = iter((.35, .175, .0875))
        renderer.plugin = lambda messages, duration, **kwargs: np.full((2, round(duration * 100)), next(levels), dtype='float32')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test.wav'
            report = renderer.render({'duration': 4, 'notes': [], 'pedals': []}, path)
            audio, _ = sf.read(path)
            self.assertLessEqual(float(abs(audio).max()), .901)
            self.assertAlmostEqual(float(audio[0, 0] / audio[400, 0]), 2)
            self.assertAlmostEqual(float(audio[400, 0] / audio[800, 0]), 2)
            self.assertLess(report['effective_gain'], report['gain'])
            self.assertAlmostEqual(report['pre_headroom_peak'], 1.4, places=5)

    def test_quiet_render_is_unchanged(self):
        renderer = Renderer.__new__(Renderer)
        renderer.sample_rate = 100
        renderer.gain = 4
        renderer.manifest = {}
        renderer.plugin_path = 'test-only'
        renderer.state_hash = 'test-only'
        renderer.plugin = lambda messages, duration, **kwargs: np.full((2, round(duration * 100)), .05, dtype='float32')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test.wav'
            report = renderer.render({'duration': 4, 'notes': [], 'pedals': []}, path)
            audio, _ = sf.read(path)
            self.assertTrue(np.allclose(audio, .2))
            self.assertEqual(report['effective_gain'], 4)
