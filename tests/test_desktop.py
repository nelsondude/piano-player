import io
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import numpy as np
import soundfile as sf

from piano_player.desktop import DesktopEngine, PREFIX


class BlockingInput:
    def __init__(self):
        self.lines = __import__("queue").Queue()
    def send(self, value):
        self.lines.put(json.dumps(value) + "\n")
    def close(self):
        self.lines.put(None)
    def __iter__(self):
        return self
    def __next__(self):
        line = self.lines.get()
        if line is None:
            raise StopIteration
        return line


class Sink:
    writes = []
    def __init__(self, **kwargs):
        self.sample_rate = kwargs["samplerate"]
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def write(self, audio):
        self.writes.append(audio.copy())
        time.sleep(.002)
        return False


class DesktopEngineTests(unittest.TestCase):
    def setUp(self):
        Sink.writes = []
        self.input = BlockingInput()
        self.output = io.StringIO()
        self.render_threads = []
        self.coherences = []
        self.customizations = []
        self.renderer_instances = []
        self.editor_threads = []
        self.generated_seeds = []

        class FakeRenderer:
            def __init__(inner, *args, **kwargs):
                self.renderer_instances.append(inner)
            def edit(inner, close_event):
                self.editor_threads.append(threading.current_thread())
                if not close_event.wait(2):
                    raise RuntimeError("test editor was not closed")
                inner.state_hash = "edited-state"
                return True

        def fake_generate(renderer, seed, bars, directory, tonic=None, style=None,
                          coherence=.7, customization=None):
            self.render_threads.append(threading.current_thread())
            self.coherences.append(coherence)
            self.customizations.append(customization)
            self.generated_seeds.append(seed)
            path = Path(directory) / f"piece-{seed}.wav"
            sf.write(path, np.ones((12000, 2), dtype="float32") * .2, 1000, subtype="FLOAT")
            return {"tonic": tonic or 0}, path

        self.engine = DesktopEngine(stdin=self.input, stdout=self.output,
                                    renderer_factory=FakeRenderer,
                                    generate_fn=fake_generate, stream_factory=Sink,
                                    diagnostics_path=None)
        self.thread = threading.Thread(target=self.engine.run)
        self.thread.start()

    def tearDown(self):
        if self.thread.is_alive():
            self.input.send({"command": "quit"})
            self.thread.join(3)
        self.input.close()

    def events(self):
        return [json.loads(line[len(PREFIX):]) for line in self.output.getvalue().splitlines()
                if line.startswith(PREFIX)]

    def wait_state(self, state):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if any(event["state"] == state for event in self.events()):
                return
            time.sleep(.005)
        self.fail(f"never reached {state}: {self.events()}")

    def wait_for(self, predicate):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(.005)
        self.fail(f"condition not reached: {self.events()}")

    def test_editor_discards_prepared_audio_and_reuses_main_thread_instrument(self):
        self.input.send({"command": "prepare", "style": "lyrical"})
        self.wait_for(lambda: len(self.generated_seeds) == 1)
        prepared_seed = self.generated_seeds[0]
        self.input.send({"command": "editor"})
        self.wait_state("editing")
        self.wait_for(lambda: bool(self.editor_threads))
        self.assertFalse(Sink.writes)
        self.input.send({"command": "close_editor"})
        self.wait_for(lambda: any(e.get('editor_closed') for e in self.events()))
        self.assertEqual(self.renderer_instances[0].state_hash, "edited-state")
        self.input.send({"command": "play", "style": "lyrical"})
        self.wait_state("playing")
        playing = next(e for e in self.events() if e['state'] == 'playing')
        self.assertNotEqual(playing['seed'], prepared_seed)
        self.assertEqual(len(self.renderer_instances), 1)
        self.assertEqual(self.editor_threads, [self.thread])

    def test_editor_stops_playback_before_opening_and_quit_closes_it(self):
        self.input.send({"command": "play", "style": "flowing"})
        self.wait_state("playing")
        self.input.send({"command": "editor"})
        self.wait_state("editing")
        self.wait_for(lambda: bool(self.editor_threads))
        writes = len(Sink.writes)
        time.sleep(.02)
        self.assertEqual(len(Sink.writes), writes)
        self.input.send({"command": "quit"})
        self.thread.join(2)
        self.assertFalse(self.thread.is_alive())
        self.assertEqual(self.renderer_instances[0].state_hash, "edited-state")

    def test_play_stop_volume_and_quit_keep_one_main_thread_renderer(self):
        self.wait_state("idle")
        self.input.send({"command": "volume", "value": .25})
        self.input.send({"command": "play", "style": "lyrical"})
        self.wait_state("playing")
        self.input.send({"command": "stop"})
        self.wait_state("stopping")
        self.wait_state("idle")
        self.input.send({"command": "play", "style": "flowing"})
        self.wait_state("playing")
        self.input.send({"command": "quit"})
        self.thread.join(3)
        self.assertFalse(self.thread.is_alive())
        self.assertEqual(len(self.renderer_instances), 1)
        self.assertTrue(all(t is self.thread for t in self.render_threads))
        self.assertTrue(Sink.writes)
        self.assertLessEqual(max(float(np.max(abs(x))) for x in Sink.writes), .051)

    def test_invalid_input_and_device_failure_report_errors_and_accept_quit(self):
        class BrokenSink:
            def __init__(self, **kwargs): pass
            def __enter__(self): raise RuntimeError("device missing")
            def __exit__(self, *args): pass
        self.engine._stream_factory = BrokenSink
        self.input.lines.put("not json\n")
        self.input.send({"command": "volume", "value": 2})
        self.input.send({"command": "prepare", "style": "lyrical", "coherence": 1.1})
        self.input.send({"command": "play", "style": "spacious"})
        self.wait_state("error")
        self.input.send({"command": "quit"})
        self.thread.join(3)
        messages = [event.get("message", "") for event in self.events()]
        self.assertTrue(any("Invalid command" in message for message in messages))
        self.assertTrue(any("Volume" in message for message in messages))
        self.assertTrue(any("Coherence" in message for message in messages))
        self.assertTrue(any("device missing" in message for message in messages))

    def test_stop_during_renderer_startup_cancels_queued_play(self):
        entered = threading.Event()
        release = threading.Event()

        class SlowRenderer:
            def __init__(inner, *args, **kwargs):
                entered.set()
                release.wait(1)
                self.renderer_instances.append(inner)

        self.engine.renderer_factory = SlowRenderer
        self.input.send({"command": "play", "style": "lyrical"})
        self.assertTrue(entered.wait(1))
        self.input.send({"command": "stop"})
        self.wait_state("stopping")
        release.set()
        self.wait_for(lambda: len([e for e in self.events() if e["state"] == "idle"]) >= 2)
        self.assertEqual(self.render_threads, [])
        self.assertNotIn("playing", [event["state"] for event in self.events()])

    def test_auto_play_reports_each_piece_when_its_audio_reaches_device(self):
        self.input.send({"command": "play", "style": "auto"})
        self.wait_for(lambda: len([e for e in self.events() if e["state"] == "playing"]) >= 2)
        playing = [event for event in self.events() if event["state"] == "playing"][:2]
        self.assertNotEqual(playing[0]["style"], playing[1]["style"])
        self.assertEqual(playing[1]["seed"], playing[0]["seed"] + 1)

    def test_output_underrun_is_reported_as_an_error(self):
        class UnderflowSink(Sink):
            def write(self, audio):
                return True
        self.engine._stream_factory = UnderflowSink
        self.input.send({"command": "play", "style": "flowing"})
        self.wait_for(lambda: any("underrun" in e.get("message", "") for e in self.events()))

    def test_stream_open_retries_only_the_refreshed_system_default(self):
        calls = []

        def stream_factory(**kwargs):
            calls.append(kwargs.get("device"))
            if kwargs.get("device") is None:
                raise RuntimeError("Error opening OutputStream: Internal PortAudio error -9986")
            return Sink(**kwargs)

        queries = []
        def query_devices(**kwargs):
            queries.append(kwargs)
            return {"index": 4, "name": "Zen Zone", "max_output_channels": 2}

        self.engine._stream_factory = stream_factory
        self.engine._device_query = query_devices
        self.input.send({"command": "play", "style": "lyrical"})
        self.wait_state("playing")
        self.assertEqual(calls, [None, 4])
        self.assertEqual(queries, [{"kind": "output"}])
        self.assertEqual(len(self.renderer_instances), 1)

    def test_stream_is_closed_when_start_fails_before_retry(self):
        actions = []

        class StartFailure:
            def __enter__(self):
                actions.append("start failed")
                raise RuntimeError("CoreAudio start failed")
            def close(self):
                actions.append("closed")

        def stream_factory(**kwargs):
            if kwargs.get("device") is None:
                return StartFailure()
            actions.append(f"replacement {kwargs['device']}")
            return Sink(**kwargs)

        self.engine._stream_factory = stream_factory
        self.engine._device_query = lambda **kwargs: {
            "index": 4, "name": "Zen Zone", "max_output_channels": 2,
        }
        self.input.send({"command": "play", "style": "flowing"})
        self.wait_state("playing")
        self.assertEqual(actions, ["start failed", "closed", "replacement 4"])

    def test_prepare_warms_renderer_and_one_fresh_piece_without_playing(self):
        self.input.send({"command": "prepare", "style": "lyrical", "coherence": .35})
        self.wait_for(lambda: len([e for e in self.events() if e["state"] == "idle"]) >= 2)
        self.assertEqual(len(self.renderer_instances), 1)
        self.assertEqual(len(self.render_threads), 1)
        self.input.send({"command": "play", "style": "lyrical", "coherence": .35})
        self.wait_state("playing")
        self.assertEqual(len(self.renderer_instances), 1)
        self.assertEqual(self.coherences[0], .35)

    def test_prepared_piece_only_matches_the_same_coherence(self):
        self.input.send({"command": "prepare", "style": "lyrical", "coherence": .2})
        self.wait_for(lambda: len(self.render_threads) == 1)
        self.wait_for(lambda: len([e for e in self.events() if e["state"] == "idle"]) >= 2)
        self.input.send({"command": "play", "style": "lyrical", "coherence": .8})
        self.wait_state("playing")
        self.assertGreaterEqual(len(self.render_threads), 2)
        self.assertEqual(self.coherences[:2], [.2, .8])

    def test_customization_invalidates_prepared_audio_and_persists_across_pieces(self):
        self.input.send({"command": "prepare", "style": "flowing", "customization": {"texture": .1}})
        self.wait_for(lambda: any(e.get("ready") for e in self.events()))
        prepared_seed = self.generated_seeds[0]
        self.input.send({"command": "play", "style": "flowing", "customization": {"texture": .9}})
        self.wait_for(lambda: len([e for e in self.events() if e["state"] == "playing"]) >= 2)
        playing = [e for e in self.events() if e["state"] == "playing"]
        self.assertNotEqual(playing[0]["seed"], prepared_seed)
        self.assertEqual(self.customizations[0]["texture"], .1)
        self.assertTrue(all(c["texture"] == .9 for c in self.customizations[1:]))

    def test_matching_customization_reuses_prepared_seed(self):
        controls = {"pace": .8, "texture": .2, "touch": .3}
        self.input.send({"command": "prepare", "style": "flowing", "customization": controls})
        self.wait_for(lambda: any(e.get("ready") for e in self.events()))
        prepared_seed = self.generated_seeds[0]
        self.input.send({"command": "play", "style": "flowing", "customization": controls})
        self.wait_state("playing")
        self.assertEqual(next(e["seed"] for e in self.events() if e["state"] == "playing"), prepared_seed)

    def test_invalid_customization_does_not_kill_command_reader(self):
        self.input.send({"command": "prepare", "customization": {"pace": True}})
        self.wait_state("error")
        self.input.send({"command": "prepare", "customization": {"touch": .2}})
        self.wait_for(lambda: any(e.get("ready") for e in self.events()))
        self.assertEqual(self.customizations[0]["touch"], .2)

    def test_play_queued_during_prepare_uses_warm_renderer_without_stale_idle(self):
        entered = threading.Event()
        release = threading.Event()

        class SlowRenderer:
            def __init__(inner, *args, **kwargs):
                entered.set()
                release.wait(1)
                self.renderer_instances.append(inner)

        self.engine.renderer_factory = SlowRenderer
        self.wait_state("idle")
        self.input.send({"command": "prepare", "style": "spacious"})
        self.assertTrue(entered.wait(1))
        self.input.send({"command": "play", "style": "spacious"})
        release.set()
        self.wait_state("playing")
        events = self.events()
        first_loading = next(i for i, event in enumerate(events) if event["state"] == "loading")
        first_playing = next(i for i, event in enumerate(events) if event["state"] == "playing")
        self.assertFalse(any(event["state"] == "idle" for event in events[first_loading:first_playing]))
        self.assertEqual(len(self.renderer_instances), 1)

    def test_diagnostics_are_structured_local_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "engine.jsonl"
            engine = DesktopEngine(stdin=io.StringIO(), stdout=io.StringIO(),
                                   renderer_factory=lambda *args, **kwargs: None,
                                   diagnostics_path=path)
            engine.diagnose("render", seconds=1.25, seed=42, style="lyrical",
                            bars=48, tonic=0)
            record = json.loads(path.read_text().splitlines()[-1])
            self.assertEqual(record["event"], "render")
            self.assertEqual(record["seed"], 42)
            self.assertEqual(record["bars"], 48)
            engine.close_diagnostics()

    def test_unwritable_diagnostics_do_not_prevent_engine_creation(self):
        with patch("piano_player.desktop.RotatingFileHandler",
                   side_effect=OSError("read-only volume")):
            engine = DesktopEngine(stdin=io.StringIO(), stdout=io.StringIO(),
                                   diagnostics_path="/tmp/unused-engine.jsonl")
        self.assertIsNone(engine._logger)

    def test_failed_generation_removes_partial_seed_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            def fail(renderer, seed, bars, output, tonic=None, style=None, coherence=.7, customization=None):
                stem = Path(output) / f"piece-{seed}"
                stem.with_suffix(".partial.wav").write_bytes(b"partial")
                stem.with_suffix(".json").write_text("{}")
                raise RuntimeError("render stopped")

            engine = DesktopEngine(stdin=io.StringIO(), stdout=io.StringIO(),
                                   generate_fn=fail, diagnostics_path=None)
            with self.assertRaisesRegex(RuntimeError, "render stopped"):
                engine._generate(None, 17, 48, directory, None, "lyrical")
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
