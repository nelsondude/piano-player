"""Persistent line-JSON engine used by the native desktop player.

Only messages prefixed with ``PLAYER_EVENT `` are part of the stdout protocol;
Kontakt and Native Instruments may write unrelated diagnostics to stdout.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import queue
import secrets
import sys
import tempfile
import threading

import numpy as np
import soundfile as sf

from .cli import generate
from .playback import join_tail
from .render import DEFAULT_PLUGIN, DEFAULT_STATE, Renderer
from .session import SessionPlanner
from .styles import STYLES


PREFIX = "PLAYER_EVENT "
_END = object()


class DesktopEngine:
    def __init__(self, *, plugin=DEFAULT_PLUGIN, state=DEFAULT_STATE, gain=4.0,
                 stdin=sys.stdin, stdout=sys.stdout, renderer_factory=Renderer,
                 generate_fn=generate, stream_factory=None, device_query=None):
        self.plugin = plugin
        self.plugin_state = state
        self.gain = gain
        self.stdin = stdin
        self.stdout = stdout
        self.renderer_factory = renderer_factory
        self.generate = generate_fn
        self._stream_factory = stream_factory
        self._device_query = device_query
        self.commands: queue.Queue[dict] = queue.Queue()
        self.stop_requested = threading.Event()
        self.quit_requested = threading.Event()
        self._output_lock = threading.Lock()
        self._control_lock = threading.Lock()
        self._state = "idle"
        self._volume = 1.0
        self._generation = 0
        self._reader = None

    def emit(self, state, **details):
        with self._control_lock:
            self._state = state
        message = json.dumps({"state": state, **details}, separators=(",", ":"))
        with self._output_lock:
            print(PREFIX + message, file=self.stdout, flush=True)

    def _read_commands(self):
        for line in self.stdin:
            try:
                command = json.loads(line)
                if not isinstance(command, dict):
                    raise ValueError("command must be a JSON object")
            except Exception as exc:
                self.emit("error", message=f"Invalid command: {exc}")
                continue
            name = command.get("command")
            if name == "volume":
                value = command.get("value")
                if not isinstance(value, (int, float)) or isinstance(value, bool) or not np.isfinite(value) or not 0 <= value <= 1:
                    self.emit("error", message="Volume must be between 0 and 1")
                    continue
                with self._control_lock:
                    self._volume = float(value)
                continue
            if name in ("stop", "quit"):
                with self._control_lock:
                    active = self._state in ("loading", "playing")
                    self._generation += 1
                if active:
                    self.emit("stopping")
                self.stop_requested.set()
                if name == "quit":
                    self.quit_requested.set()
                self.commands.put(command)
            elif name == "play":
                style = command.get("style", "auto")
                if style not in ("auto", *STYLES):
                    self.emit("error", message=f"Unknown style: {style}")
                else:
                    with self._control_lock:
                        self._generation += 1
                        generation = self._generation
                        active = self._state in ("loading", "playing")
                    if active:
                        self.stop_requested.set()
                    self.commands.put({"command": "play", "style": style,
                                       "generation": generation})
            else:
                self.emit("error", message=f"Unknown command: {name}")
        self.stop_requested.set()
        self.quit_requested.set()
        self.commands.put({"command": "quit"})

    def _cancelled(self, generation):
        with self._control_lock:
            return self._generation != generation or self.quit_requested.is_set()

    def _stream(self, sample_rate, device=None):
        options = {"samplerate": sample_rate, "channels": 2, "dtype": "float32"}
        if device is not None:
            options["device"] = device
        if self._stream_factory is None:
            import sounddevice as sd
            return sd.OutputStream(**options)
        return self._stream_factory(**options)

    def _current_default_output(self):
        if self._device_query is None:
            import sounddevice as sd
            info = sd.query_devices(kind="output")
        else:
            info = self._device_query(kind="output")
        if info.get("max_output_channels", 0) < 2:
            raise RuntimeError("The current default audio output does not support stereo")
        return int(info["index"]), str(info.get("name", "default output"))

    def _audio_writer(self, blocks, sample_rate, started, failure):
        context = None
        stream = None
        try:
            def open_stream(device=None):
                candidate = self._stream(sample_rate, device=device)
                try:
                    return candidate, candidate.__enter__()
                except Exception:
                    try:
                        candidate.close()
                    except Exception:
                        pass
                    raise

            try:
                context, stream = open_stream()
            except Exception as first_error:
                # PortAudio's device snapshot can lag a macOS default-output change.
                # Re-query the public API and retry only that exact system default.
                device, name = self._current_default_output()
                self.emit("loading", message=f"Reconnecting to {name}")
                try:
                    context, stream = open_stream(device)
                except Exception as retry_error:
                    raise RuntimeError(
                        f"Audio output failed after refreshing the system default: {retry_error}"
                    ) from first_error
            started.set()
            while True:
                item = blocks.get()
                if item is _END:
                    return
                block, style, seed = item
                announced = False
                for offset in range(0, len(block), 2048):
                    chunk = block[offset:offset + 2048]
                    if self.stop_requested.is_set():
                        fade_samples = min(len(chunk), max(1, int(sample_rate * .1)))
                        faded = chunk[:fade_samples].copy()
                        faded *= np.linspace(1, 0, fade_samples, dtype="float32")[:, None]
                        with self._control_lock:
                            volume = self._volume
                        if stream.write(faded * volume):
                            raise RuntimeError("Audio output underrun reported by device")
                        return
                    with self._control_lock:
                        volume = self._volume
                    if stream.write(chunk * volume):
                        raise RuntimeError("Audio output underrun reported by device")
                    if not announced:
                        self.emit("playing", style=style, seed=seed)
                        announced = True
        except Exception as exc:
            failure.append(exc)
            self.stop_requested.set()
            started.set()
        finally:
            if context is not None and stream is not None:
                try:
                    context.__exit__(None, None, None)
                except Exception as exc:
                    if not failure:
                        failure.append(exc)
                        self.stop_requested.set()

    @staticmethod
    def _remove_artifacts(path):
        for suffix in (".wav", ".json", ".mid", ".report.json", ".partial.wav"):
            path.with_suffix(suffix).unlink(missing_ok=True)

    def _play(self, renderer, directory, style, generation):
        seed = secrets.randbelow(2**31)
        planner = SessionPlanner(seed, bars=None, style=style)
        plan = planner.next_piece(0, None, None)
        self.emit("loading", style=plan["style"], seed=seed)
        piece, path = self.generate(renderer, seed, plan["bars"], directory,
                                    plan["tonic"], style=plan["style"])
        if self.stop_requested.is_set() or self._cancelled(generation):
            self._remove_artifacts(path)
            return
        current, sample_rate = sf.read(path, dtype="float32", always_2d=True)
        blocks: queue.Queue = queue.Queue(maxsize=1)
        started = threading.Event()
        failure = []
        writer = threading.Thread(target=self._audio_writer,
                                  args=(blocks, sample_rate, started, failure), daemon=True)
        writer.start()
        started.wait()
        if failure:
            raise RuntimeError(f"Audio output failed: {failure[0]}")

        def enqueue(block, block_style, block_seed):
            while not self.stop_requested.is_set() and not self._cancelled(generation):
                if failure or not writer.is_alive():
                    raise RuntimeError(f"Audio output failed: {failure[0] if failure else 'writer stopped'}")
                try:
                    blocks.put((block, block_style, block_seed), timeout=.05)
                    return True
                except queue.Full:
                    continue
            return False

        try:
            index = 0
            while not self.stop_requested.is_set() and not self._cancelled(generation):
                overlap = min(int(8 * sample_rate), len(current) // 3)
                body = current[:-overlap] if overlap else current
                if not enqueue(body, plan["style"], seed):
                    break
                tail = current[-overlap:] if overlap else current[:0]
                previous_path = path
                seed += 1
                index += 1
                plan = planner.next_piece(index, piece["tonic"], plan["style"])
                piece, path = self.generate(renderer, seed, plan["bars"], directory,
                                            plan["tonic"], style=plan["style"])
                if self.stop_requested.is_set() or self._cancelled(generation):
                    self._remove_artifacts(path)
                    break
                following, following_rate = sf.read(path, dtype="float32", always_2d=True)
                if following_rate != sample_rate:
                    raise RuntimeError("Renderer sample rate changed during playback")
                current = join_tail(tail, following)
                self._remove_artifacts(previous_path)
                if failure:
                    raise RuntimeError(f"Audio output failed: {failure[0]}")
        finally:
            self.stop_requested.set()
            try:
                blocks.put_nowait(_END)
            except queue.Full:
                pass
            writer.join(timeout=2)
            self._remove_artifacts(path)
            if writer.is_alive():
                raise RuntimeError("Audio output did not stop")
            if failure:
                raise RuntimeError(f"Audio output failed: {failure[0]}")

    def run(self):
        self._reader = threading.Thread(target=self._read_commands, daemon=True)
        self._reader.start()
        renderer = None
        with tempfile.TemporaryDirectory(prefix="piano-player-desktop-") as directory:
            self.emit("idle")
            while not self.quit_requested.is_set():
                command = self.commands.get()
                if command.get("command") == "quit":
                    break
                if command.get("command") != "play":
                    if self._state == "stopping":
                        self.emit("idle")
                    continue
                try:
                    if self._cancelled(command["generation"]):
                        continue
                    self.stop_requested.clear()
                    if renderer is None:
                        self.emit("loading", style=command["style"])
                        renderer = self.renderer_factory(self.plugin, self.plugin_state, gain=self.gain)
                    if self.stop_requested.is_set() or self._cancelled(command["generation"]):
                        if not self.quit_requested.is_set():
                            self.emit("idle")
                        continue
                    self._play(renderer, directory, command["style"], command["generation"])
                    if not self.quit_requested.is_set():
                        self.emit("idle")
                except Exception as exc:
                    self.stop_requested.set()
                    self.emit("error", message=str(exc))
                    renderer = None
        self.stop_requested.set()


def main():
    parser = argparse.ArgumentParser(description="Persistent engine for the native piano player")
    parser.add_argument("--plugin", default=DEFAULT_PLUGIN)
    parser.add_argument("--state", default=str(DEFAULT_STATE))
    parser.add_argument("--gain", type=float, default=4.0)
    args = parser.parse_args()
    DesktopEngine(plugin=args.plugin, state=args.state, gain=args.gain).run()


if __name__ == "__main__":
    main()
