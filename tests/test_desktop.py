import io
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import numpy as np
from piano_player.desktop import DesktopEngine, PREFIX


class BlockingInput:
    def __init__(self):
        self.lines = __import__('queue').Queue()
    def send(self, value):
        self.lines.put(json.dumps(value) + '\n')
    def close(self):
        self.lines.put(None)
    def __iter__(self): return self
    def __next__(self):
        line = self.lines.get()
        if line is None: raise StopIteration
        return line


class Sink:
    writes = []
    closes = 0
    aborts = 0
    def __init__(self, **kwargs): pass
    def __enter__(self): return self
    def abort(self): Sink.aborts += 1
    def __exit__(self, *args): Sink.closes += 1
    def write(self, audio):
        assert audio.flags.c_contiguous, "data must be C-contiguous"
        Sink.writes.append(audio.copy())
        time.sleep(.003)
        return False


class DesktopEngineTests(unittest.TestCase):
    def setUp(self):
        Sink.writes, Sink.closes, Sink.aborts = [], 0, 0
        self.input, self.output = BlockingInput(), io.StringIO()
        self.renderer_instances, self.editor_threads, self.audio_threads = [], [], []
        self.compositions, self.midi = [], []
        class FakeRenderer:
            sample_rate = 44100
            state_hash = 'initial'
            def __init__(inner, *args, **kwargs): self.renderer_instances.append(inner)
            def live_block(inner, events, frames=2048):
                self.audio_threads.append(threading.current_thread())
                self.midi.extend(events)
                return np.full((frames, 2), .05, dtype='float32')
            def edit(inner, close_event):
                self.editor_threads.append(threading.current_thread())
                if not close_event.wait(2): raise RuntimeError('test editor not closed')
                inner.state_hash = 'saved'
                return True
        def fake_compose(seed, bars, tonic=None, style=None, coherence=.7, customization=None, meter="4/4"):
            self.compositions.append((seed, style, coherence, customization, meter))
            return {'seed': seed, 'tonic': tonic or 0, 'character': style, 'duration': .25,
                    'notes': [{'pitch': 60, 'velocity': 65, 'start': 0, 'duration': .2}],
                    'pedals': [{'time': 0, 'value': 127}, {'time': .2, 'value': 0}]}
        self.engine = DesktopEngine(stdin=self.input, stdout=self.output, renderer_factory=FakeRenderer,
                                    compose_fn=fake_compose, stream_factory=Sink, diagnostics_path=None)
        self.thread = threading.Thread(target=self.engine.run)
        self.thread.start()

    def tearDown(self):
        self.input.send({'command': 'quit'})
        self.thread.join(3)
        self.input.close()
        self.assertFalse(self.thread.is_alive())

    def events(self):
        return [json.loads(line[len(PREFIX):]) for line in self.output.getvalue().splitlines() if line.startswith(PREFIX)]
    def wait_for(self, predicate):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if predicate(): return
            time.sleep(.003)
        self.fail(f'condition not reached: {self.events()}')
    def wait_state(self, state):
        self.wait_for(lambda: any(e['state'] == state for e in self.events()))
    def ready(self):
        self.wait_for(lambda: any(e.get('ready') for e in self.events()))

    def test_editor_can_open_during_play_and_audio_continues_until_stop(self):
        self.input.send({'command': 'play', 'style': 'flowing'})
        self.wait_state('playing')
        self.input.send({'command': 'editor'})
        self.wait_for(lambda: bool(self.editor_threads))
        writes = len(Sink.writes)
        self.wait_for(lambda: len(Sink.writes) > writes + 3)
        self.assertTrue(any(e['state'] == 'playing' and e['editor_open'] for e in self.events()))
        self.input.send({'command': 'stop'})
        self.wait_for(lambda: Sink.closes > 0)
        self.wait_for(lambda: self.events()[-1]['state'] == 'idle')
        self.assertTrue(self.events()[-1]['editor_open'])
        self.assertGreater(Sink.aborts, 0)
        writes = len(Sink.writes)
        time.sleep(.02)
        self.assertEqual(writes, len(Sink.writes))
        self.input.send({'command': 'close_editor'})
        self.wait_for(lambda: not self.events()[-1]['editor_open'])
        self.assertEqual(self.renderer_instances[0].state_hash, 'saved')
        self.assertEqual(self.editor_threads, [self.thread])
        self.assertTrue(all(t is not self.thread for t in self.audio_threads))

    def test_play_and_restart_work_with_editor_already_open(self):
        self.input.send({'command': 'editor'})
        self.wait_for(lambda: bool(self.editor_threads))
        self.assertEqual(self.events()[-1]['state'], 'idle')
        self.input.send({'command': 'play', 'style': 'lyrical'})
        self.wait_state('playing')
        self.input.send({'command': 'stop'})
        self.wait_for(lambda: Sink.closes > 0)
        count = len(Sink.writes)
        self.input.send({'command': 'play', 'style': 'driving'})
        self.wait_for(lambda: len(Sink.writes) > count + 2)
        self.assertEqual(len(self.renderer_instances), 1)
        self.assertTrue(self.events()[-1]['editor_open'])

    def test_close_editor_keeps_playback_and_prepared_score_valid(self):
        self.input.send({'command': 'prepare', 'style': 'lyrical'})
        self.ready()
        seed = self.compositions[0][0]
        self.input.send({'command': 'editor'})
        self.wait_for(lambda: bool(self.editor_threads))
        self.input.send({'command': 'play', 'style': 'lyrical'})
        self.wait_state('playing')
        self.assertEqual(next(e['seed'] for e in self.events() if e['state'] == 'playing'), seed)
        self.input.send({'command': 'close_editor'})
        self.wait_for(lambda: not self.events()[-1]['editor_open'])
        count = len(Sink.writes)
        self.wait_for(lambda: len(Sink.writes) > count + 2)
        self.assertEqual(self.events()[-1]['state'], 'playing')

    def test_quit_closes_editor_saves_state_and_releases_pedal(self):
        self.input.send({'command': 'editor'})
        self.wait_for(lambda: bool(self.editor_threads))
        self.input.send({'command': 'play'})
        self.wait_state('playing')
        self.input.send({'command': 'quit'})
        self.thread.join(2)
        self.assertFalse(self.thread.is_alive())
        self.assertEqual(self.renderer_instances[0].state_hash, 'saved')
        self.assertTrue(any(m.type == 'control_change' and m.control == 64 and m.value == 0 for m in self.midi))
        self.assertTrue(any(m.type == 'control_change' and m.control == 120 for m in self.midi))

    def test_preferences_invalidate_prepared_score_and_follow_continuous_pieces(self):
        self.input.send({'command': 'prepare', 'style': 'flowing', 'customization': {'texture': .1}})
        self.ready()
        seed = self.compositions[0][0]
        self.input.send({'command': 'play', 'style': 'flowing', 'coherence': .3, 'customization': {'texture': .9}})
        self.wait_for(lambda: len([e for e in self.events() if e['state'] == 'playing']) >= 2)
        self.assertNotEqual(next(e['seed'] for e in self.events() if e['state'] == 'playing'), seed)
        self.assertTrue(all(c[2] == .3 and c[3]['texture'] == .9 for c in self.compositions[1:]))

    def test_meter_change_replaces_prepared_piece(self):
        self.input.send({'command': 'prepare', 'style': 'flowing', 'meter': '3/4'})
        self.wait_for(lambda: any(e.get('ready') for e in self.events()))
        seed = self.compositions[0][0]
        self.input.send({'command': 'play', 'style': 'flowing', 'meter': '12/8'})
        self.wait_for(lambda: any(e['state'] == 'playing' for e in self.events()))
        self.assertNotEqual(seed, self.compositions[1][0])
        self.assertEqual(self.compositions[0][4], '3/4')
        self.assertTrue(all(c[4] == '12/8' for c in self.compositions[1:]))

    def test_prepare_is_silent_and_same_settings_reuse_seed(self):
        controls = {'pace': .8, 'texture': .2, 'touch': .3}
        self.input.send({'command': 'prepare', 'style': 'flowing', 'customization': controls})
        self.ready()
        self.assertFalse(Sink.writes)
        seed = self.compositions[0][0]
        self.input.send({'command': 'volume', 'value': .25})
        self.input.send({'command': 'play', 'style': 'flowing', 'customization': controls})
        self.wait_state('playing')
        self.assertEqual(next(e['seed'] for e in self.events() if e['state'] == 'playing'), seed)
        self.assertLessEqual(float(abs(Sink.writes[0]).max()), .051)

    def test_auto_changes_character_and_seed_at_piece_boundaries(self):
        self.input.send({'command': 'play'})
        self.wait_for(lambda: len([e for e in self.events() if e['state'] == 'playing']) >= 2)
        a, b = [e for e in self.events() if e['state'] == 'playing'][:2]
        self.assertNotEqual(a['style'], b['style'])
        self.assertEqual(a['seed'] + 1, b['seed'])

    def test_invalid_commands_do_not_kill_reader(self):
        self.input.lines.put('not json\n')
        for command in ({'command': 'volume', 'value': 2}, {'command': 'prepare', 'coherence': 2},
                        {'command': 'prepare', 'customization': {'pace': True}}):
            self.input.send(command)
        self.input.send({'command': 'prepare'})
        self.ready()
        self.assertEqual(len([e for e in self.events() if e['state'] == 'error']), 4)

    def test_stop_during_cold_start_cancels_play(self):
        entered, release = threading.Event(), threading.Event()
        factory = self.engine.renderer_factory
        def slow(*args, **kwargs):
            entered.set(); release.wait(1)
            return factory(*args, **kwargs)
        self.engine.renderer_factory = slow
        self.input.send({'command': 'play'})
        self.assertTrue(entered.wait(1))
        self.input.send({'command': 'stop'})
        self.wait_state('stopping')
        release.set()
        self.wait_for(lambda: self.events()[-1]['state'] == 'idle')
        self.assertFalse(Sink.writes)
        self.assertFalse(self.compositions)

    def test_output_start_failure_closes_before_default_retry(self):
        actions = []
        class Broken:
            def __enter__(self): actions.append('start'); raise RuntimeError('device changed')
            def close(self): actions.append('closed')
        def factory(**kwargs):
            if kwargs.get('device') is None: return Broken()
            actions.append(kwargs['device']); return Sink(**kwargs)
        self.engine._stream_factory = factory
        self.engine._device_query = lambda **kwargs: {'index': 4, 'name': 'test', 'max_output_channels': 2}
        self.input.send({'command': 'play'})
        self.wait_state('playing')
        self.assertEqual(actions, ['start', 'closed', 4])

    def test_underrun_is_retryable_without_closing_editor(self):
        class Broken(Sink):
            def write(self, audio): return True
        self.input.send({'command': 'editor'})
        self.wait_for(lambda: bool(self.editor_threads))
        self.engine._stream_factory = Broken
        self.input.send({'command': 'play'})
        self.wait_for(lambda: any('underrun' in e.get('message', '') for e in self.events()))
        self.engine._stream_factory = Sink
        self.input.send({'command': 'play'})
        self.wait_state('playing')
        self.assertTrue(self.events()[-1]['editor_open'])

    def test_diagnostics_and_unwritable_log(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'engine.jsonl'
            engine = DesktopEngine(diagnostics_path=path)
            engine.diagnose('composition', seed=42, customization={'pace': .7})
            self.assertEqual(json.loads(path.read_text())['seed'], 42)
            engine.close_diagnostics()
        with patch('piano_player.desktop.RotatingFileHandler', side_effect=OSError('read-only volume')):
            engine = DesktopEngine(diagnostics_path='/tmp/unused-engine.jsonl')
            self.assertIsNone(engine._logger)
