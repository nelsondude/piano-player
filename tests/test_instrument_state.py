import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from piano_player.render import Renderer, load_instrument_plugin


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

    def test_desktop_can_seed_a_separate_state_from_a_new_plugins_default(self):
        self.path.unlink()
        self.path.with_suffix('.manifest.json').unlink()
        plugin = SimpleNamespace(is_instrument=True, raw_state=b'guitar default')
        with patch('piano_player.render.pedalboard.load_plugin', return_value=plugin):
            renderer = Renderer('/Library/Audio/Plug-Ins/VST3/Ample Guitar M Lite.vst3',
                                self.path, initialize_missing_state=True)
        self.assertEqual(self.path.read_bytes(), b'guitar default')
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        manifest = json.loads(self.path.with_suffix('.manifest.json').read_text())
        self.assertEqual(manifest['source'], 'plugin default')
        self.assertEqual(manifest['plugin'], renderer.plugin_path)
        self.assertEqual(manifest['state_sha256'], renderer.state_hash)

    def test_offline_render_still_requires_explicit_setup_for_a_new_plugin(self):
        self.path.unlink()
        with self.assertRaisesRegex(RuntimeError, 'Run setup for this plugin'):
            Renderer('/example/new.vst3', self.path)

    def test_multi_plugin_bundle_automatically_chooses_its_instrument_component(self):
        effect = SimpleNamespace(is_instrument=False)
        instrument = SimpleNamespace(is_instrument=True)
        with patch('piano_player.render.pedalboard.VST3Plugin.get_plugin_names_for_file',
                   return_value=['Serum 2 FX', 'Serum 2']), \
             patch('piano_player.render.pedalboard.load_plugin',
                   side_effect=[ValueError('contains 2 plugins'), effect, instrument]) as load:
            selected, name = load_instrument_plugin('/example/Serum2.vst3')
        self.assertIs(selected, instrument)
        self.assertEqual(name, 'Serum 2')
        self.assertEqual(load.call_args.kwargs['plugin_name'], 'Serum 2')
