import io
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest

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
        self.renderer_instances = []

        class FakeRenderer:
            def __init__(inner, *args, **kwargs):
                self.renderer_instances.append(inner)

        def fake_generate(renderer, seed, bars, directory, tonic=None, style=None):
            self.render_threads.append(threading.current_thread())
            path = Path(directory) / f"piece-{seed}.wav"
            sf.write(path, np.ones((12000, 2), dtype="float32") * .2, 1000, subtype="FLOAT")
            return {"tonic": tonic or 0}, path

        self.engine = DesktopEngine(stdin=self.input, stdout=self.output,
                                    renderer_factory=FakeRenderer,
                                    generate_fn=fake_generate, stream_factory=Sink)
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
        self.input.send({"command": "play", "style": "spacious"})
        self.wait_state("error")
        self.input.send({"command": "quit"})
        self.thread.join(3)
        messages = [event.get("message", "") for event in self.events()]
        self.assertTrue(any("Invalid command" in message for message in messages))
        self.assertTrue(any("Volume" in message for message in messages))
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


if __name__ == "__main__":
    unittest.main()
