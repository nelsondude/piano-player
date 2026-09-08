import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from piano_player.render import Renderer


class InstrumentStateTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / 'instrument.state'
        self.path.write_bytes(b'original')
        self.path.with_suffix('.manifest.json').write_text(json.dumps({'instrument': 'Original piano'}))
        self.renderer = Renderer.__new__(Renderer)
        self.renderer.state_path = self.path
        self.renderer.state_hash = hashlib.sha256(b'original').hexdigest()
        self.renderer.plugin_path = '/example/instrument.vst3'
        self.renderer.plugin = SimpleNamespace(raw_state=b'edited rack')

    def test_atomic_save_preserves_previous_rack_and_clears_stale_attribution(self):
        self.assertTrue(self.renderer.save_state())
        self.assertEqual(self.path.read_bytes(), b'edited rack')
        self.assertEqual(self.path.with_suffix('.previous.state').read_bytes(), b'original')
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        manifest = json.loads(self.path.with_suffix('.manifest.json').read_text())
        self.assertEqual(manifest['state_sha256'], hashlib.sha256(b'edited rack').hexdigest())
        self.assertNotIn('instrument', manifest)
        self.assertFalse(self.renderer.save_state())
        self.assertEqual(self.path.with_suffix('.previous.state').read_bytes(), b'original')

    def test_empty_or_failed_save_does_not_destroy_previous_state(self):
        self.renderer.plugin.raw_state = b''
        with self.assertRaisesRegex(RuntimeError, 'empty state'):
            self.renderer.save_state()
        self.renderer.plugin.raw_state = b'new rack'
        with patch.object(Renderer, '_atomic_write', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                self.renderer.save_state()
        self.assertEqual(self.path.read_bytes(), b'original')
