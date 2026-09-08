"""Native editor on the main thread; bounded MIDI/audio work on one worker."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import queue
import secrets
import sys
import threading
import time

import mido
import numpy as np
from .composition import compose
from .customization import normalize
from .meter import normalize_meter
from .live import MidiSequence, Headroom
from .render import DEFAULT_PLUGIN, DEFAULT_STATE, Renderer
from .session import SessionPlanner
from .styles import STYLES

PREFIX = "PLAYER_EVENT "


class DesktopEngine:
    def __init__(self, *, plugin=DEFAULT_PLUGIN, state=DEFAULT_STATE, gain=4.0,
                 stdin=sys.stdin, stdout=sys.stdout, renderer_factory=Renderer,
                 compose_fn=compose, stream_factory=None, device_query=None,
                 diagnostics_path=Path.home() / "Library/Logs/Piano Player/engine.jsonl"):
        if not np.isfinite(gain) or gain <= 0:
            raise ValueError('Gain must be positive and finite')
        self.plugin, self.plugin_state, self.gain = plugin, state, gain
        self.stdin, self.stdout = stdin, stdout
        self.renderer_factory, self.compose = renderer_factory, compose_fn
        self._stream_factory, self._device_query = stream_factory, device_query
        self.commands, self.ui_commands = queue.Queue(), queue.Queue()
        self.quit_requested = threading.Event()
        self.editor_close_requested = threading.Event()
        self._control_lock = threading.RLock()
        self._output_lock = threading.Lock()
        self._state = 'idle'
        self._editor_open = False
        self._generation = 0
        self._volume = .65
        self._renderer = None
        self._worker = None
        self._started_at = time.monotonic()
        self._logger = None
        if diagnostics_path is not None:
            try:
                path = Path(diagnostics_path)
                path.parent.mkdir(parents=True, exist_ok=True)
                logger = logging.Logger(f'piano-player-{id(self)}')
                handler = RotatingFileHandler(path, maxBytes=1_000_000, backupCount=1)
                handler.setFormatter(logging.Formatter('%(message)s'))
                logger.addHandler(handler)
                self._logger = logger
            except OSError as exc:
                print(f'Piano Player diagnostics disabled: {exc}', file=sys.stderr)

    def diagnose(self, event, **fields):
        if self._logger:
            self._logger.info(json.dumps({'event': event, 'time': time.time(), **fields}, separators=(',', ':')))

    def close_diagnostics(self):
        if self._logger:
            for handler in list(self._logger.handlers):
                handler.close()
                self._logger.removeHandler(handler)

    def emit(self, state=None, **details):
        # Keep editor visibility separate from the transport state, including
        # when an editor-close event races the next piece's first audio.
        with self._control_lock:
            if state is not None:
                self._state = state
            message = json.dumps({'state': self._state, 'editor_open': self._editor_open,
                                  **details}, separators=(',', ':'))
            with self._output_lock:
                print(PREFIX + message, file=self.stdout, flush=True)

    def _read_commands(self):
        for line in self.stdin:
            try:
                command = json.loads(line)
                if not isinstance(command, dict):
                    raise ValueError('command must be a JSON object')
                name = command.get('command')
                if name == 'volume':
                    value = command.get('value')
                    if (isinstance(value, bool) or not isinstance(value, (int, float))
                            or not np.isfinite(value) or not 0 <= value <= 1):
                        raise ValueError('Volume must be between 0 and 1')
                    with self._control_lock:
                        self._volume = float(value)
                    continue
                if name == 'close_editor':
                    self.editor_close_requested.set()
                    continue
                if name == 'editor':
                    self.editor_close_requested.clear()
                    self.ui_commands.put('editor')
                    continue
                if name not in ('play', 'prepare', 'stop', 'quit'):
                    raise ValueError(f'Unknown command: {name}')
                if name in ('play', 'prepare'):
                    style, coherence = command.get('style', 'auto'), command.get('coherence', .7)
                    if style not in ('auto', *STYLES):
                        raise ValueError(f'Unknown style: {style}')
                    if (isinstance(coherence, bool) or not isinstance(coherence, (int, float))
                            or not np.isfinite(coherence) or not 0 <= coherence <= 1):
                        raise ValueError('Coherence must be between 0 and 1')
                    command = dict(command, style=style, coherence=float(coherence),
                                   customization=normalize(command.get('customization')),
                                   meter=normalize_meter(command.get('meter', '4/4')))
                with self._control_lock:
                    self._generation += 1
                    command['generation'] = self._generation
                self.commands.put(command)
                self.ui_commands.put('quit' if name == 'quit' else 'wake')
                if name == 'stop':
                    self.emit('stopping')
                if name == 'quit':
                    break
            except (ValueError, TypeError) as exc:
                self.emit('error', message=f'Invalid command: {exc}')
        self.quit_requested.set()
        self.editor_close_requested.set()
        self.commands.put({'command': 'quit'})
        self.ui_commands.put('quit')

    def _stream(self, sample_rate, device=None):
        options = dict(samplerate=sample_rate, channels=2, dtype='float32', blocksize=2048)
        if device is not None:
            options['device'] = device
        if self._stream_factory is None:
            import sounddevice as sd
            return sd.OutputStream(**options)
        return self._stream_factory(**options)

    def _current_default_output(self):
        if self._device_query is None:
            import sounddevice as sd
            info = sd.query_devices(kind='output')
        else:
            info = self._device_query(kind='output')
        if info.get('max_output_channels', 0) < 2:
            raise RuntimeError('The current default audio output does not support stereo')
        return int(info['index']), str(info.get('name', 'default output'))

    def _open_output(self, sample_rate):
        def attempt(device=None):
            candidate = self._stream(sample_rate, device)
            try:
                return candidate, candidate.__enter__()
            except Exception:
                try:
                    candidate.close()
                except Exception:
                    pass
                raise
        try:
            return attempt()
        except Exception:
            device, name = self._current_default_output()
            self.diagnose('output_retry', device=device, name=name)
            try:
                return attempt(device)
            except Exception as exc:
                raise RuntimeError(f'Audio output failed after refreshing the system default: {exc}') from exc

    def _piece(self, settings, seed=None, planner=None, index=0, previous=None):
        style, coherence, customization, *meter_setting = settings
        meter = meter_setting[0] if meter_setting else "4/4"
        seed = secrets.randbelow(2**31) if seed is None else seed
        planner = planner or SessionPlanner(seed, bars=None, style=style)
        plan = planner.next_piece(index, previous['tonic'] if previous else None,
                                  previous['character'] if previous else None)
        started = time.monotonic()
        piece = self.compose(seed, plan['bars'], plan['tonic'], style=plan['style'],
                             coherence=coherence, customization=customization, meter=meter)
        self.diagnose('composition', seconds=time.monotonic()-started, seed=seed,
                      style=plan['style'], coherence=coherence, customization=customization, meter=meter,
                      bars=plan['bars'], tonic=piece['tonic'])
        return piece, planner, index, settings

    def _audio_loop(self):
        renderer = self._renderer
        rate = renderer.sample_rate
        context = stream = None
        current = prepared = sequence = None
        announced = False
        headroom = Headroom(self.gain)
        max_process = blocks = 0
        composer = ThreadPoolExecutor(max_workers=1, thread_name_prefix="next-piece")
        next_piece = None
        primed = False

        def anticipate(current):
            piece, planner, index, settings = current
            return composer.submit(self._piece, settings, piece["seed"]+1, planner, index+1, piece)

        def close_output():
            nonlocal context, stream, current, sequence, next_piece
            if next_piece is not None:
                next_piece.cancel()
                next_piece = None
            try:
                # Release every held key and the sustain pedal. No plugin
                # reset/reload: that would invalidate an open editor window.
                release = [mido.Message('control_change', control=64, value=0),
                           mido.Message('control_change', control=123, value=0)]
                audio = headroom.apply(renderer.live_block(release))
                if stream is not None:
                    with self._control_lock:
                        volume = self._volume
                    stream.write(audio * np.linspace(1, 0, len(audio), dtype='float32')[:, None] * volume)
                renderer.live_block([mido.Message('control_change', control=120, value=0)])
            finally:
                try:
                    if context is not None:
                        # Do not drain a wireless device's long output queue on Stop.
                        try:
                            abort = getattr(stream, 'abort', None)
                            if abort is not None:
                                abort()
                        finally:
                            context.__exit__(None, None, None)
                finally:
                    context = stream = current = sequence = None

        try:
            while not self.quit_requested.is_set():
                try:
                    try:
                        command = self.commands.get(block=current is None, timeout=.1 if current is None else None)
                    except queue.Empty:
                        command = None
                    if command is not None:
                        name = command['command']
                        if name == 'quit':
                            break
                        with self._control_lock:
                            stale = command['generation'] != self._generation
                        if stale:
                            continue
                        if name == 'stop':
                            close_output()
                            self.emit('idle')
                            continue
                        if not primed:
                            # Preparation warms the processor without opening an audio device.
                            renderer.live_block([])
                            primed = True
                        settings = (command['style'], command['coherence'], command['customization'], command['meter'])
                        if current is not None:
                            close_output()
                        if name == 'prepare':
                            self.emit('loading', preparing=True)
                            prepared = self._piece(settings)
                            self.emit('idle', ready=True)
                            continue
                        self.emit('loading')
                        current = prepared if prepared is not None and prepared[3] == settings else self._piece(settings)
                        prepared = None
                        sequence = MidiSequence(current[0], rate)
                        next_piece = anticipate(current)
                        headroom = Headroom(self.gain)
                        context, stream = self._open_output(rate)
                        announced = False
                        max_process = blocks = 0
                    if current is None:
                        continue
                    started = time.monotonic()
                    audio = headroom.apply(renderer.live_block(sequence.take(2048)))
                    max_process = max(max_process, time.monotonic() - started)
                    blocks += 1
                    if blocks == 128:
                        self.diagnose('live_health', seed=current[0]['seed'],
                                      max_process_seconds=max_process, block_seconds=2048/rate,
                                      effective_gain=headroom.gain, editor_open=self._editor_open)
                    with self._control_lock:
                        volume = self._volume
                    if stream.write(audio * volume):
                        raise RuntimeError('Audio output underrun reported by device')
                    if not announced:
                        self.emit('playing', style=current[0]['character'], seed=current[0]['seed'])
                        self.diagnose('first_audio', style=current[0]['character'], seed=current[0]['seed'],
                                      uptime_seconds=time.monotonic()-self._started_at, live=True)
                        announced = True
                    if sequence.done:
                        self.diagnose('live_piece', seed=current[0]['seed'], blocks=blocks,
                                      max_process_seconds=max_process, effective_gain=headroom.gain)
                        if next_piece is None or not next_piece.done():
                            raise RuntimeError('Next piece was not ready in time. Press Play to retry.')
                        current = next_piece.result()
                        next_piece = anticipate(current)
                        sequence = MidiSequence(current[0], rate)
                        announced = False
                        max_process = blocks = 0
                except Exception as exc:
                    try:
                        close_output()
                    except Exception as close_error:
                        self.diagnose('output_close_error', message=str(close_error))
                    current = prepared = sequence = None
                    self.diagnose('error', message=str(exc))
                    self.emit('error', message=str(exc))
        except Exception as exc:
            self.diagnose('error', message=str(exc))
            self.emit('error', message=str(exc))
        finally:
            try:
                close_output()
            except Exception as exc:
                self.diagnose('output_close_error', message=str(exc))
            composer.shutdown(wait=False, cancel_futures=True)
            # Wake the UI owner so a later Play can restart a failed worker.
            self.ui_commands.put('worker_finished')

    def _ensure_worker(self, editor=False):
        if self._worker is not None and self._worker.is_alive():
            return
        if self._renderer is None:
            if editor:
                self.emit(editor_loading=True)
            else:
                self.emit('loading', preparing=True)
            started = time.monotonic()
            self._renderer = self.renderer_factory(self.plugin, self.plugin_state, gain=self.gain)
            self.diagnose('init', seconds=time.monotonic()-started,
                          **getattr(self._renderer, 'startup_timings', {}))
        if not self.quit_requested.is_set():
            self._worker = threading.Thread(target=self._audio_loop, daemon=True)
            self._worker.start()

    def run(self):
        reader = threading.Thread(target=self._read_commands, daemon=True)
        reader.start()
        self.emit('idle')
        try:
            while not self.quit_requested.is_set():
                request = self.ui_commands.get()
                if request == 'quit':
                    break
                if request == 'worker_finished':
                    if self._worker is not None:
                        self._worker.join(timeout=.1)
                    if self.commands.empty():
                        continue
                try:
                    self._ensure_worker(editor=request == "editor")
                    if request == 'editor' and not self.editor_close_requested.is_set():
                        with self._control_lock:
                            self._editor_open = True
                        self.emit()
                        try:
                            changed = self._renderer.edit(self.editor_close_requested)
                            self.diagnose('instrument_saved', changed=changed,
                                          state_sha256=self._renderer.state_hash)
                        finally:
                            with self._control_lock:
                                self._editor_open = False
                            self.emit()
                except Exception as exc:
                    self.emit('error', message=str(exc))
                    self.diagnose('error', message=str(exc))
        finally:
            self.quit_requested.set()
            self.editor_close_requested.set()
            if self._worker is not None:
                self._worker.join(timeout=2)
            self.close_diagnostics()


def main():
    parser = argparse.ArgumentParser(description='Live piano player with native instrument editor')
    parser.add_argument('--plugin', default=DEFAULT_PLUGIN)
    parser.add_argument('--state', default=str(DEFAULT_STATE))
    parser.add_argument('--gain', type=float, default=4.0)
    args = parser.parse_args()
    DesktopEngine(plugin=args.plugin, state=args.state, gain=args.gain).run()


if __name__ == '__main__':
    main()
