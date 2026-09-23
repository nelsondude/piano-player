import io
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import numpy as np
from piano_player.desktop import DesktopEngine, KEY_PREFIX, PREFIX
from piano_player.history import PieceHistory
from piano_player.meter import resolve_meter


class BlockingInput:
    def __init__(self):
        self.lines = __import__('queue').Queue()
    def send(self, value):
        # Audio-lifecycle fixtures use legacy shuffle; journey has real-score tests.
        value = dict(value, journey=value.get('journey', 'shuffle'))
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
        self.behavior_contexts = {}
        self.history_folder = tempfile.TemporaryDirectory()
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
        def fake_compose(seed, bars, tonic=None, style=None, coherence=.7, customization=None,
                         meter="4/4", blueprint=None, mode=None, recent_behaviors=()):
            self.assertEqual(mode, 'auto')
            self.compositions.append((seed, style, coherence, customization, meter, blueprint))
            self.behavior_contexts[seed] = tuple(recent_behaviors)
            return {'seed': seed, 'tonic': tonic or 0, 'character': style, 'duration': .25,
                    'harmonic_identity': {'behavior': 'question', 'recent_behaviors': ['question']},
                    'blueprint': 'developmental_arch' if blueprint != 'auto' else ('ground' if seed % 2 else 'refrain'),
                    'meter': {'numerator': int(meter.split('/')[0]),
                              'denominator': int(meter.split('/')[1])},
                    'notes': [{'pitch': 60, 'velocity': 65, 'start': 0, 'duration': .2}],
                    'pedals': [{'time': 0, 'value': 127}, {'time': .2, 'value': 0}]}
        self.engine = DesktopEngine(stdin=self.input, stdout=self.output, renderer_factory=FakeRenderer,
                                    compose_fn=fake_compose, stream_factory=Sink,
                                    history=PieceHistory(self.history_folder.name), diagnostics_path=None)
        self.thread = threading.Thread(target=self.engine.run)
        self.thread.start()

    def tearDown(self):
        self.input.send({'command': 'quit'})
        self.thread.join(3)
        self.input.close()
        self.assertFalse(self.thread.is_alive())
        self.history_folder.cleanup()

    def events(self):
        return [json.loads(line[len(PREFIX):]) for line in self.output.getvalue().splitlines() if line.startswith(PREFIX)]
    def key_events(self):
        return [json.loads(line[len(KEY_PREFIX):]) for line in self.output.getvalue().splitlines()
                if line.startswith(KEY_PREFIX)]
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

    def test_next_play_keeps_heard_harmonic_context_after_stream_reset(self):
        self.input.send({'command': 'play', 'style': 'flowing'})
        self.wait_state('playing')
        first = next(e['seed'] for e in self.events() if e['state'] == 'playing')
        self.assertEqual(self.behavior_contexts[first], ())
        self.input.send({'command': 'play', 'style': 'flowing'})
        self.wait_for(lambda: any(e['state'] == 'playing' and e.get('seed') != first
                                 for e in self.events()))
        following = next(e['seed'] for e in self.events()
                         if e['state'] == 'playing' and e.get('seed') != first)
        self.assertEqual(self.behavior_contexts[following], ('question',))

    def test_pause_preserves_piece_and_resume_continues_without_recomposing(self):
        self.input.send({'command': 'play', 'style': 'lyrical'})
        self.wait_state('playing')
        piece_id = next(e['piece_id'] for e in self.events() if e['state'] == 'playing')
        self.input.send({'command': 'pause'})
        self.wait_for(lambda: self.events()[-1]['state'] == 'paused')
        paused_writes = len(Sink.writes)
        time.sleep(.02)
        self.assertEqual(paused_writes, len(Sink.writes))
        self.assertEqual(self.events()[-1]['piece_id'], piece_id)
        self.input.send({'command': 'resume'})
        self.wait_for(lambda: self.events()[-1]['state'] == 'playing')
        self.wait_for(lambda: len(Sink.writes) > paused_writes)
        self.assertEqual(self.events()[-1]['piece_id'], piece_id)

    def test_seek_moves_current_piece_playhead(self):
        self.input.send({'command': 'play', 'style': 'flowing'})
        self.wait_state('playing')
        self.input.send({'command': 'pause'})
        self.wait_for(lambda: self.events()[-1]['state'] == 'paused')
        self.input.send({'command': 'seek', 'seconds': .1})
        self.wait_for(lambda: self.events()[-1].get('position') == .1)
        self.assertEqual(self.events()[-1]['state'], 'paused')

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

    def test_auto_meter_resolves_per_piece_and_reports_what_was_heard(self):
        self.input.send({'command': 'play', 'style': 'flowing', 'meter': 'auto'})
        self.wait_for(lambda: len([e for e in self.events() if e['state'] == 'playing']) >= 2)
        playing = [e for e in self.events() if e['state'] == 'playing'][:2]
        self.assertTrue(all(c[4] in ('4/4', '3/4', '6/8', '12/8') for c in self.compositions))
        self.assertEqual([e['meter'] for e in playing],
                         [resolve_meter('auto', e['seed']) for e in playing])

    def test_auto_meter_is_seeded_and_allows_repeats_and_changes(self):
        meters = [resolve_meter('auto', seed) for seed in range(200)]
        self.assertEqual(meters, [resolve_meter('auto', seed) for seed in range(200)])
        self.assertEqual(set(meters), {'4/4', '3/4', '6/8', '12/8'})
        self.assertTrue(any(left == right for left, right in zip(meters, meters[1:])))
        self.assertTrue(any(left != right for left, right in zip(meters, meters[1:])))

    def test_blueprint_change_invalidates_preparation_and_random_resolves_per_piece(self):
        self.input.send({'command': 'prepare', 'style': 'flowing', 'blueprint': 'ground'})
        self.ready()
        prepared_seed = self.compositions[0][0]
        self.input.send({'command': 'play', 'style': 'flowing', 'blueprint': 'auto'})
        self.wait_for(lambda: len([e for e in self.events() if e['state'] == 'playing']) >= 2)
        playing = [e for e in self.events() if e['state'] == 'playing']
        self.assertNotEqual(prepared_seed, playing[0]['seed'])
        self.assertEqual(playing[0]['seed'] + 1, playing[1]['seed'])
        self.assertTrue(all(c[5] == 'auto' for c in self.compositions[1:]))
        self.assertEqual([e['blueprint'] for e in playing[:2]],
                         ['ground' if e['seed'] % 2 else 'refrain' for e in playing[:2]])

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

    def test_auto_expression_policy_is_kept_for_continuous_pieces(self):
        self.input.send({'command': 'prepare', 'style': 'flowing',
                         'customization': {'expression': 'auto'}})
        self.ready()
        seed = self.compositions[0][0]
        self.input.send({'command': 'play', 'style': 'flowing',
                         'customization': {'expression': 'auto'}})
        self.wait_state('playing')
        self.wait_for(lambda: len(self.compositions) >= 3)
        self.assertEqual(seed, next(e for e in self.events() if e['state']=='playing')['seed'])
        self.assertTrue(all(c[3]['expression']=='auto' for c in self.compositions))
        self.assertGreater(len({c[0] for c in self.compositions}),1)

    def test_expression_changes_discard_prepared_score_and_survive_continuation(self):
        self.input.send({'command': 'prepare', 'style': 'flowing',
                         'customization': {'expression': 0}})
        self.ready()
        seed = self.compositions[0][0]
        self.input.send({'command': 'play', 'style': 'flowing',
                         'customization': {'expression': 1}})
        self.wait_state('playing')
        self.wait_for(lambda: len(self.compositions) >= 3)
        playing = next(e for e in self.events() if e['state'] == 'playing')
        self.assertNotEqual(seed, playing['seed'])
        self.assertTrue(all(c[3]['expression'] == 1 for c in self.compositions[1:]))

    def test_performed_key_events_include_pressed_state_and_block_offset(self):
        self.input.send({'command': 'play', 'style': 'flowing'})
        self.wait_for(lambda: any(e.get('keys') for e in self.key_events()))
        self.wait_for(lambda: any(
            key['pressed'] is False
            for event in self.key_events() for key in event.get('keys', [])
        ))
        keys = [key for event in self.key_events() for key in event.get('keys', [])]
        self.assertEqual([(key['note'], key['pressed']) for key in keys[:2]],
                         [(60, True), (60, False)])
        self.assertTrue(all(0 <= key['offset'] < 2048 / 44100 for key in keys))

    def test_keyboard_events_carry_output_latency(self):
        with patch.object(Sink, 'latency', .35, create=True):
            self.input.send({'command': 'play', 'style': 'flowing'})
            self.wait_for(lambda: bool(self.key_events()))
            self.assertAlmostEqual(self.key_events()[0]['visual_delay'], .35)

    def test_auto_changes_character_and_seed_at_piece_boundaries(self):
        self.input.send({'command': 'play'})
        self.wait_for(lambda: len([e for e in self.events() if e['state'] == 'playing']) >= 2)
        a, b = [e for e in self.events() if e['state'] == 'playing'][:2]
        self.assertNotEqual(a['style'], b['style'])
        self.assertEqual(a['seed'] + 1, b['seed'])

    def test_replay_uses_archived_score_without_recomposing_and_feedback_is_retained(self):
        self.input.send({'command': 'play', 'style': 'flowing'})
        self.wait_state('playing')
        first = next(e for e in self.events() if e['state'] == 'playing')
        piece_id, seed = first['piece_id'], first['seed']
        self.assertEqual(first['meter'], '4/4')
        self.input.send({'command': 'feedback', 'piece_id': piece_id, 'resonated': True})
        self.input.send({'command': 'stop'})
        self.wait_for(lambda: self.events()[-1]['state'] == 'idle')
        compositions = len(self.compositions)
        self.input.send({'command': 'replay', 'piece_id': piece_id})
        self.wait_for(lambda: len([e for e in self.events() if e.get('piece_id') == piece_id]) >= 2)
        replayed = [e for e in self.events() if e.get('piece_id') == piece_id][-1]
        self.assertEqual(replayed['seed'], seed)
        self.assertEqual(replayed['rating'], 'good')
        # Anticipation may compose the following piece, but replay itself does not.
        self.assertLessEqual(len(self.compositions), compositions + 1)

    def test_invalid_commands_do_not_kill_reader(self):
        self.input.lines.put('not json\n')
        for command in ({'command': 'volume', 'value': 2}, {'command': 'prepare', 'coherence': 2},
                        {'command': 'prepare', 'customization': {'pace': True}},
                        {'command': 'prepare', 'blueprint': 'sonata'}):
            self.input.send(command)
        self.input.send({'command': 'prepare'})
        self.ready()
        self.assertEqual(len([e for e in self.events() if e['state'] == 'error']), 5)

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
            actions.append(kwargs['device'])
            return Broken()
        self.engine._stream_factory = factory
        self.engine._device_query = lambda **kwargs: {'index': 4, 'name': 'test', 'max_output_channels': 2}
        self.input.send({'command': 'play'})
        self.wait_for(lambda: any('Audio output failed for test' in e.get('message', '') for e in self.events()))
        self.assertEqual(actions, [4, 'start', 'closed'])

    def test_follows_default_output_change_without_reloading_instrument(self):
        devices = [{'index': 2, 'name': 'MacBook Pro Speakers', 'max_output_channels': 2}]
        opened = []
        class DeviceSink(Sink):
            def __init__(inner, **kwargs):
                opened.append(kwargs['device'])
        self.engine._stream_factory = DeviceSink
        self.engine._device_query = lambda **kwargs: devices[-1]
        self.input.send({'command': 'play'})
        self.wait_state('playing')
        devices.append({'index': 5, 'name': 'AirPods Pro', 'max_output_channels': 2})
        self.wait_for(lambda: opened == [2, 5])
        self.assertEqual(len(self.renderer_instances), 1)
        self.assertGreaterEqual(Sink.aborts, 1)

    def test_system_default_refreshes_stale_device_cache_after_closing_stream(self):
        route = [101]
        cached = [{'index': 2, 'name': 'Speakers', 'max_output_channels': 2}]
        opened = []
        refreshes = []
        class DeviceSink(Sink):
            def __init__(inner, **kwargs):
                opened.append(kwargs['device'])
        def refresh():
            if opened:
                self.assertEqual(Sink.closes, len(opened))
                self.assertEqual(Sink.aborts, len(opened))
            refreshes.append(route[0])
            # PortAudio indices can be reused after device enumeration.
            cached[0] = {'index': 2, 'name': 'AirPlay' if route[0] == 202 else 'Speakers',
                         'max_output_channels': 2}
        self.engine._stream_factory = DeviceSink
        self.engine._device_query = lambda **kwargs: cached[0]
        self.engine._system_output_route = lambda: route[0]
        self.engine._refresh_output_devices = refresh
        self.input.send({'command': 'play'})
        self.wait_state('playing')
        route[0] = 202
        self.wait_for(lambda: len(opened) == 2)
        self.assertEqual(refreshes, [101, 202])
        self.assertEqual(cached[0]['name'], 'AirPlay')
        self.assertEqual(len(self.renderer_instances), 1)
        route[0] = 101
        self.wait_for(lambda: len(opened) == 3)
        self.assertEqual(refreshes, [101, 202, 101])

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
            engine.diagnose('error', message='plugin failed', traceback='Traceback: test failure')
            self.assertEqual(json.loads(path.read_text().splitlines()[-1])['traceback'], 'Traceback: test failure')
            engine.close_diagnostics()
        with patch('piano_player.desktop.RotatingFileHandler', side_effect=OSError('read-only volume')):
            engine = DesktopEngine(diagnostics_path='/tmp/unused-engine.jsonl')
            self.assertIsNone(engine._logger)


    def test_smooth_journey_preparation_reuse_and_archive(self):
        from piano_player.composition import compose
        calls=[]
        def real_compose(*args,**kwargs):
            calls.append((args[0],kwargs['mode']))
            return compose(*args,**kwargs)
        self.engine.compose=real_compose
        self.input.send({'command':'prepare','journey':'shuffle'})
        self.wait_for(lambda:len(calls)>=1 and any(e.get('ready') for e in self.events()))
        first=calls[0][0]
        self.input.send({'command':'prepare','journey':'smooth'})
        self.wait_for(lambda:len(calls)>=2 and sum(bool(e.get('ready')) for e in self.events())>=2)
        self.assertNotEqual(first,calls[1][0])
        self.input.send({'command':'play','journey':'smooth'})
        self.wait_state('playing')
        playing=next(e for e in self.events() if e['state']=='playing')
        self.assertEqual(playing['seed'],calls[1][0])
        piece,settings=self.engine.history.load(playing['piece_id'])
        self.assertEqual(settings[5],'smooth')
        self.assertEqual(piece['journey']['policy'],'smooth')
        self.assertEqual(piece['mode'],calls[1][1])
        self.input.send({'command':'stop'})


class MidiDesktopTests(unittest.TestCase):
    def test_midi_only_never_loads_instrument_or_opens_audio(self):
        incoming, outgoing = BlockingInput(), io.StringIO()
        midi_instances = []

        class FakeMidi:
            def __init__(inner):
                inner.scheduled, inner.panics, inner.closed = [], 0, False
                midi_instances.append(inner)
            def schedule(inner, events): inner.scheduled.append(list(events))
            def panic(inner): inner.panics += 1
            def close(inner): inner.closed = True

        def forbidden(*args, **kwargs):
            raise AssertionError('MIDI-only mode touched the instrument or audio device')

        def compose(*args, **kwargs):
            return {'seed': args[0], 'tonic': 0, 'character': 'flowing', 'duration': .03,
                    'notes': [{'pitch': 60, 'velocity': 65, 'start': 0, 'duration': .01}],
                    'pedals': [{'time': 0, 'value': 127}, {'time': .01, 'value': 0}]}

        engine = DesktopEngine(stdin=incoming, stdout=outgoing, renderer_factory=forbidden,
                               stream_factory=forbidden, compose_fn=compose,
                               midi_factory=FakeMidi, diagnostics_path=None)
        thread = threading.Thread(target=engine.run)
        thread.start()
        incoming.send({'command': 'play', 'style': 'flowing', 'output_mode': 'midi'})
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline and not midi_instances:
            time.sleep(.003)
        self.assertTrue(midi_instances)
        self.assertEqual([m.type for m in midi_instances[0].scheduled[0]],
                         ['control_change', 'note_on', 'note_off', 'control_change'])
        incoming.send({'command': 'stop'})
        while time.monotonic() < deadline and not midi_instances[0].panics:
            time.sleep(.003)
        self.assertGreater(midi_instances[0].panics, 0)
        incoming.send({'command': 'quit'})
        thread.join(2)
        self.assertFalse(thread.is_alive())
        self.assertTrue(midi_instances[0].closed)

    def test_invalid_output_mode_is_rejected(self):
        incoming, outgoing = BlockingInput(), io.StringIO()
        engine = DesktopEngine(stdin=incoming, stdout=outgoing, diagnostics_path=None)
        thread = threading.Thread(target=engine.run)
        thread.start()
        incoming.send({'command': 'prepare', 'output_mode': 'telepathy'})
        deadline = time.monotonic() + 1
        while time.monotonic() < deadline and 'Unknown output mode' not in outgoing.getvalue():
            time.sleep(.003)
        incoming.send({'command': 'quit'})
        thread.join(2)
        self.assertIn('Unknown output mode', outgoing.getvalue())
