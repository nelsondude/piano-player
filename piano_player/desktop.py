"""Native editor on the main thread; bounded MIDI/audio work on one worker."""
from __future__ import annotations

import math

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
import traceback

import mido
import numpy as np
from .composition import compose
from .blueprints import BLUEPRINTS
from .customization import normalize
from .meter import normalize_meter_preference, resolve_meter
from .auto_options import normalize as normalize_auto_options, choose as choose_auto
from .live import MidiSequence, Headroom
from .render import DEFAULT_PLUGIN, DEFAULT_STATE, Renderer, messages
from .midi_output import VirtualMidiOutput
from .pianodisc import PianoDiscEncoder, soften
from . import aria
from .history import PieceHistory
from .session import SessionPlanner
from .styles import STYLES

PREFIX = "PLAYER_EVENT "
OUTPUT_MODES = ('instrument', 'midi', 'both', 'pianodisc')
INSTRUMENT_MODES = ('instrument', 'both')
# Modes that write to the macOS default audio output.
AUDIO_MODES = ('instrument', 'both', 'pianodisc')
KEY_PREFIX = "PLAYER_KEYS "


def piece_sections(piece):
    """Compact structural spans from the exact performed score clock."""
    sections = []
    for index, bar in enumerate(piece.get('bars', [])):
        key = bar.get('blueprint_section') or bar['section']
        if not sections or sections[-1]['key'] != key:
            sections.append(dict(key=key, start=bar['start'], end=bar['end'],
                                 first_bar=index + 1, last_bar=index + 1))
        else:
            sections[-1].update(end=bar['end'], last_bar=index + 1)
    for span in sections:
        bars = piece['bars'][span['first_bar'] - 1:span['last_bar']]
        def values(field):
            return list(dict.fromkeys(b[field] for b in bars if field in b))
        span['role'] = bars[0]['section']
        details = []
        operations = values('theme_operation') or values('motif_operation')
        if operations:
            details.append('Motif: ' + ' → '.join(operations))
        axes = values('variation_axis')
        if axes:
            details.append('Development: ' + ' → '.join(axes))
        variants = values('melody_variant') or values('episode_variant')
        if variants:
            # Archived engines used different variant families; expose the
            # recorded ID without assigning today's meaning to an old score.
            details.append('Phrase variant: ' + ' → '.join(str(v) for v in variants))
        chords = [b['chord'] for b in bars if 'chord' in b]
        # Show one cycle when it repeats exactly, preserving chord order.
        for length in range(1, len(chords) + 1):
            if len(chords) % length == 0 and all(chord == chords[i % length] for i, chord in enumerate(chords)):
                repeats = len(chords) // length if len(chords) % length == 0 else 1
                details.append('Harmony: ' + '–'.join(chords[:length]) + (f' ×{repeats}' if repeats > 1 else ''))
                break
        register = values('blueprint_register') if piece.get('blueprint') == 'ground' else values('melody_register')
        if register:
            details.append('Register offset: ' + ' → '.join(f'{v:+d}' for v in register) + ' semitones')
        span['details'] = details
    return sections


class DesktopEngine:
    def __init__(self, *, plugin=DEFAULT_PLUGIN, state=DEFAULT_STATE, gain=4.0, plugin_name=None,
                 stdin=sys.stdin, stdout=sys.stdout, renderer_factory=Renderer,
                 compose_fn=compose, stream_factory=None, device_query=None,
                 midi_factory=VirtualMidiOutput,
                 history=None, library_root=None, aria_factory=aria.Generator,
                 diagnostics_path=Path.home() / "Library/Logs/Piano Player/engine.jsonl"):
        if not np.isfinite(gain) or gain <= 0:
            raise ValueError('Gain must be positive and finite')
        self.plugin, self.plugin_state, self.gain, self.plugin_name = plugin, state, gain, plugin_name
        self.stdin, self.stdout = stdin, stdout
        self.renderer_factory, self.compose = renderer_factory, compose_fn
        self._stream_factory, self._device_query = stream_factory, device_query
        self._midi_factory = midi_factory
        self.history = history or PieceHistory()
        self._library_root = library_root
        self._aria = aria_factory()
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
        self._midi_output = None
        self._requested_output_mode = "instrument"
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

    def emit_note_events(self, events, visual_delay=0):
        """Forward the performed key motion, including offsets within this audio block."""
        keys = []
        for message in events:
            if message.type not in ('note_on', 'note_off'):
                continue
            keys.append({'note': message.note,
                         'pressed': message.type == 'note_on' and message.velocity > 0,
                         'offset': message.time})
        if keys:
            with self._output_lock:
                print(KEY_PREFIX + json.dumps({'keys': keys, 'visual_delay': visual_delay}, separators=(',', ':')),
                      file=self.stdout, flush=True)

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
                if name == 'feedback':
                    rating = command.get('rating')
                    if rating is None and isinstance(command.get('resonated'), bool):
                        rating = 'good' if command['resonated'] else 'unmarked'
                    self.history.set_feedback(command.get('piece_id'), rating, command.get('notes'))
                    continue
                if name not in ('play', 'replay', 'library', 'aria', 'prepare', 'pause', 'resume', 'seek', 'stop', 'quit'):
                    raise ValueError(f'Unknown command: {name}')
                if name == 'seek':
                    value = command.get('seconds')
                    if (isinstance(value, bool) or not isinstance(value, (int, float))
                            or not np.isfinite(value)):
                        raise ValueError('Seek position must be finite')
                    command = dict(command, seconds=float(value))
                if name == 'aria':
                    if command.get('genre', 'any') not in aria.GENRES:
                        raise ValueError(f"Unknown genre: {command['genre']}")
                    if command.get('output_mode', 'instrument') not in OUTPUT_MODES:
                        raise ValueError(f"Unknown output mode: {command['output_mode']}")
                    command['settings'] = 'aria', command.get('genre', 'any')
                    with self._control_lock:
                        self._requested_output_mode = command.get('output_mode', 'instrument')
                elif name in ('play', 'prepare'):
                    style, coherence = command.get('style', 'auto'), command.get('coherence', .7)
                    blueprint = command.get('blueprint', 'developmental_arch')
                    journey = command.get('journey', 'smooth')
                    mode = command.get('mode', 'auto')
                    if journey not in ('smooth', 'shuffle'):
                        raise ValueError(f'Unknown journey: {journey}')
                    if mode not in ('auto', 'minor', 'major', 'dorian', 'mixolydian', 'lydian'):
                        raise ValueError(f'Unknown mode: {mode}')
                    if style not in ('auto', *STYLES):
                        raise ValueError(f'Unknown style: {style}')
                    if blueprint not in ('auto', *BLUEPRINTS):
                        raise ValueError(f'Unknown blueprint: {blueprint}')
                    if (isinstance(coherence, bool) or not isinstance(coherence, (int, float))
                            or not np.isfinite(coherence) or not 0 <= coherence <= 1):
                        raise ValueError('Coherence must be between 0 and 1')
                    command = dict(command, style=style, coherence=float(coherence),
                                   blueprint=blueprint, journey=journey, mode=mode,
                                   auto_options=normalize_auto_options(command.get('auto_options')),
                                   customization=normalize(command.get('customization')),
                                   meter=normalize_meter_preference(command.get('meter', '4/4')))
                    output_mode = command.get('output_mode', 'instrument')
                    if output_mode not in OUTPUT_MODES:
                        raise ValueError(f'Unknown output mode: {output_mode}')
                    command['output_mode'] = output_mode
                    with self._control_lock:
                        self._requested_output_mode = output_mode
                elif name == 'replay':
                    # Loading performs the strict id/path validation.
                    self.history.load(command.get('piece_id'))
                    output_mode = command.get('output_mode', 'instrument')
                    if output_mode not in OUTPUT_MODES:
                        raise ValueError(f'Unknown output mode: {output_mode}')
                    command['output_mode'] = output_mode
                elif name == 'library':
                    from .library import ROOT, queue_settings
                    if command.get('output_mode', 'instrument') not in OUTPUT_MODES:
                        raise ValueError(f"Unknown output mode: {command['output_mode']}")
                    command['settings'] = queue_settings(command, self._library_root or ROOT)
                    with self._control_lock:
                        self._requested_output_mode = command.get('output_mode', 'instrument')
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

    def _system_output_route(self):
        if sys.platform == 'darwin' and self._device_query is None:
            from .system_audio import default_output_id
            return default_output_id()
        return self._current_default_output()

    def _refresh_output_devices(self):
        if self._device_query is None and self._stream_factory is None:
            import sounddevice as sd
            # PortAudio snapshots defaults and available devices at initialization.
            # This engine owns its streams; callers must close them before refresh.
            sd._terminate()
            sd._initialize()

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
        route = self._system_output_route()
        self._refresh_output_devices()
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
        device, name = self._current_default_output()
        self.diagnose('output_open', device=device, name=name)
        try:
            context, stream = attempt(device)
            self._opened_output_route = route
            from .system_audio import output_transport, visual_output_delay
            self._visual_delay = visual_output_delay(
                getattr(stream, 'latency', 0), output_transport(route), name)
            self.diagnose('visual_sync', device=name, seconds=self._visual_delay)
            return context, stream, device, name
        except Exception as exc:
            raise RuntimeError(f'Audio output failed for {name}: {exc}') from exc

    def _piece(self, settings, seed=None, planner=None, index=0, previous=None):
        if settings[0] == 'library':
            from .library import queued_piece
            return queued_piece(settings, index), None, index, settings
        if settings[0] == 'aria':
            from .library import ROOT
            piece = aria.compose(settings[1], generator=self._aria, root=self._library_root or ROOT)
            self.diagnose('aria', seconds=piece['took'], seed=piece['seed'], after=piece['after'],
                          genre=piece['genre'], duration=piece['duration'])
            return piece, None, index, settings
        style, coherence, customization, meter, blueprint = settings[:5]
        journey = settings[5] if len(settings)>5 else 'shuffle'
        mode = settings[6] if len(settings)>6 else 'auto'
        auto_options = normalize_auto_options(settings[7]) if len(settings)>7 else {}
        seed = secrets.randbelow(2**31) if seed is None else seed
        style = choose_auto('style', style, auto_options, seed)
        mode = choose_auto('mode', mode, auto_options, seed)
        blueprint = choose_auto('blueprint', blueprint, auto_options, seed)
        meter = choose_auto('meter', meter, auto_options, seed)
        customization = dict(customization)
        for key in ('right_hand', 'arpeggio_shape', 'chord_shape', 'expression'):
            if key in customization:
                customization[key] = choose_auto(key, customization[key], auto_options, seed)
        resolved_meter = resolve_meter(meter, seed)
        planner = SessionPlanner(planner.seed if planner else seed, bars=None, style=style,
                                 journey=journey, mode=mode)
        plan = planner.next_piece(index, previous['tonic'] if previous else None,
                                  previous['character'] if previous else None, previous=previous)
        started = time.monotonic()
        piece = self.compose(seed, plan['bars'], plan['tonic'], style=plan['style'],
                             coherence=coherence, customization=customization, meter=resolved_meter,
                             blueprint=blueprint, mode=plan['mode'],
                             recent_behaviors=plan['recent_behaviors'])
        if journey == 'smooth':
            from .journey import prepare
            piece = prepare(piece, previous, plan['journey'], planner.seed, index)
        self.diagnose('composition', seconds=time.monotonic()-started, seed=seed,
                      style=plan['style'], coherence=coherence, customization=customization,
                      meter=resolved_meter, meter_preference=meter,
                      bars=plan['bars'], tonic=piece['tonic'], mode=piece.get('mode'),
                      journey=piece.get('journey'),
                      blueprint=piece.get('blueprint', 'developmental_arch'),
                      expression=piece.get('performance', {}).get('label', 'Natural'))
        return piece, planner, index, settings

    def _audio_loop(self):
        renderer = self._renderer
        rate = renderer.sample_rate if renderer is not None else 44100
        context = stream = output_device = output_name = None
        current = prepared = sequence = None
        last_played = None
        announced = False
        headroom = Headroom(self.gain)
        max_process = blocks = 0
        composer = ThreadPoolExecutor(max_workers=1, thread_name_prefix="next-piece")
        next_piece = None
        spare = None        # an Aria piece asked for but not yet heard: (settings, future)
        primed = False
        output_mode = "instrument"
        encoder = None
        paused = False
        playing_details = {}

        def anticipate(current):
            piece, planner, index, settings = current
            return composer.submit(self._piece, settings, piece["seed"]+1, planner, index+1, piece)

        def from_aria(command):
            """The piece already on its way, or a new one. None if another command came first."""
            nonlocal spare
            settings = command['settings']
            if spare and (spare[0] != settings or (spare[1].done() and spare[1].exception())):
                if not spare[1].done():
                    self._aria.close()
                spare = None
            spare = spare or (settings, composer.submit(self._piece, settings))
            while not spare[1].done():
                if self.quit_requested.wait(.1) or command['generation'] != self._generation:
                    return None
            future, spare = spare[1], None
            return future.result()

        def end_stream(old_stream):
            # Do not drain a wireless device's long output queue on Stop, except
            # for PianoDisc: its final key and pedal releases must reach the piano.
            finish = getattr(old_stream, 'stop' if output_mode == 'pianodisc' else 'abort', None)
            if finish is not None:
                finish()

        def release_pianodisc():
            """Send key/pedal releases plus a little idle carrier through the data channel."""
            if encoder is None or stream is None:
                return
            encoder.release_all()
            for _ in range(64):
                stream.write(encoder.stereo(2048))
                if encoder.idle:
                    break
            stream.write(encoder.preamble(.25))

        def close_output():
            nonlocal context, stream, output_device, output_name, current, sequence, next_piece, paused, encoder, spare
            if next_piece is not None:
                if current is not None and current[3][0] == 'aria':
                    spare = current[3], next_piece
                else:
                    next_piece.cancel()
                next_piece = None
            try:
                if output_mode == 'pianodisc':
                    release_pianodisc()
                elif renderer is not None:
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
                if self._midi_output is not None:
                    self._midi_output.panic()
            finally:
                try:
                    if context is not None:
                        try:
                            end_stream(stream)
                        finally:
                            context.__exit__(None, None, None)
                finally:
                    context = stream = output_device = output_name = current = sequence = encoder = None
                    paused = False

        def open_pianodisc(seconds=None):
            """Start (or keep) the data stream with idle carrier so the decoder can lock on."""
            nonlocal encoder
            if encoder is None:
                encoder = PianoDiscEncoder(rate)
            stream.write(encoder.preamble() if seconds is None else encoder.preamble(seconds))

        def schedule_strikes(events):
            """PianoDisc volume is strike strength: the data level and pedal stay constant."""
            with self._control_lock:
                level = self._volume
            encoder.schedule(soften(events, level))

        def silence():
            """Release notes without discarding the stream, score, or playhead."""
            if output_mode == 'pianodisc':
                release_pianodisc()
            release = [mido.Message('control_change', control=64, value=0),
                       mido.Message('control_change', control=123, value=0)]
            if renderer is not None and output_mode in INSTRUMENT_MODES:
                audio = headroom.apply(renderer.live_block(release))
                if stream is not None:
                    with self._control_lock:
                        volume = self._volume
                    fade = np.linspace(1, 0, len(audio), dtype='float32')[:, None]
                    stream.write(audio * fade * volume)
                renderer.live_block([mido.Message('control_change', control=120, value=0)])
            if self._midi_output is not None:
                self._midi_output.panic()

        def suspend_output():
            """Close only the device stream so a long pause cannot underrun it."""
            nonlocal context, stream, output_device, output_name
            if context is None:
                return
            old_context, old_stream = context, stream
            context = stream = output_device = output_name = None
            try:
                end_stream(old_stream)
            finally:
                old_context.__exit__(None, None, None)

        def schedule_remaining(restored=()):
            if output_mode in ('midi', 'both') and self._midi_output is not None:
                self._midi_output.schedule(list(restored) + sequence.remaining())

        def switch_output_if_needed():
            nonlocal context, stream, output_device, output_name
            if self._system_output_route() == self._opened_output_route:
                return
            old_context, old_stream, old_name = context, stream, output_name
            context = stream = None
            try:
                end_stream(old_stream)
            finally:
                old_context.__exit__(None, None, None)
            new_context, new_stream, new_device, new_name = self._open_output(rate)
            context, stream = new_context, new_stream
            output_device, output_name = new_device, new_name
            if output_mode == 'pianodisc':
                open_pianodisc(.5)
            self.diagnose('output_changed', previous=old_name, device=new_device, name=new_name)

        try:
            while not self.quit_requested.is_set():
                try:
                    try:
                        command = self.commands.get(block=current is None or paused,
                                                    timeout=.1 if current is None else None)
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
                        if name == 'pause':
                            if current is not None and not paused:
                                silence()
                                if output_mode in AUDIO_MODES:
                                    suspend_output()
                                paused = True
                                self.emit('paused', position=sequence.position, **playing_details)
                            continue
                        if name == 'resume':
                            if current is not None and paused:
                                restored = sequence.seek(sequence.position)
                                if output_mode in AUDIO_MODES:
                                    context, stream, output_device, output_name = self._open_output(rate)
                                if output_mode == 'pianodisc':
                                    open_pianodisc()
                                    schedule_strikes(restored)
                                if renderer is not None and output_mode in INSTRUMENT_MODES:
                                    renderer.live_block(restored)
                                schedule_remaining(restored)
                                paused = False
                                self.emit('playing', position=sequence.position, **playing_details)
                            continue
                        if name == 'seek':
                            if current is not None:
                                silence()
                                restored = sequence.seek(command['seconds'])
                                if not paused:
                                    if output_mode == 'pianodisc':
                                        schedule_strikes(restored)
                                    if renderer is not None and output_mode in INSTRUMENT_MODES:
                                        renderer.live_block(restored)
                                    schedule_remaining(restored)
                                self.emit('paused' if paused else 'playing',
                                          position=sequence.position, **playing_details)
                            continue
                        if current is not None:
                            # Close with the mode that opened the stream.
                            close_output()
                        output_mode = command.get('output_mode', 'instrument')
                        if output_mode in INSTRUMENT_MODES and renderer is None:
                            raise RuntimeError('Instrument output was not initialized')
                        if output_mode in ('midi', 'both') and self._midi_output is None:
                            self._midi_output = self._midi_factory()
                        if output_mode in INSTRUMENT_MODES and not primed:
                            # Preparation warms the processor without opening an audio device.
                            renderer.live_block([])
                            primed = True
                        settings = None if name == 'replay' else command['settings'] if name in ('library', 'aria') else (
                            command['style'], command['coherence'], command['customization'],
                            command['meter'], command['blueprint'], command['journey'], command['mode'],
                            command['auto_options'])
                        if name == 'prepare':
                            self.emit('loading', preparing=True)
                            prepared = self._piece(settings, previous=last_played)
                            self.emit('idle', ready=True)
                            continue
                        self.emit('loading')
                        if name == 'aria':
                            piece = from_aria(command)
                            if piece is None or command.get('prepare'):
                                if piece is not None:
                                    self.emit('idle', ready=True)
                                continue
                            current = piece
                        elif name == 'replay':
                            piece, settings = self.history.load(command['piece_id'])
                            if settings[0] == 'aria':
                                current = piece, None, 0, settings
                            else:
                                journey = piece.get('journey', {})
                                current = (piece, SessionPlanner(journey.get('planner_seed', piece['seed']), bars=None,
                                    style=settings[0], journey=settings[5] if len(settings)>5 else 'shuffle',
                                    mode=settings[6] if len(settings)>6 else piece.get('mode', 'auto')),
                                    journey.get('index', 0), settings)
                        else:
                            current = prepared if prepared is not None and prepared[3] == settings else self._piece(settings, previous=last_played)
                        prepared = None
                        sequence = MidiSequence(current[0], rate)
                        if spare and spare[0] == current[3]:
                            next_piece, spare = spare[1], None      # replaying: one is already on its way
                        else:
                            next_piece = anticipate(current)
                        headroom = Headroom(self.gain)
                        if output_mode in AUDIO_MODES:
                            context, stream, output_device, output_name = self._open_output(rate)
                        if output_mode == 'pianodisc':
                            open_pianodisc()
                        if output_mode in ('midi', 'both'):
                            self._midi_output.schedule(messages(current[0]))
                        announced = False
                        paused = False
                        max_process = blocks = 0
                    if current is None:
                        continue
                    started = time.monotonic()
                    block_events = sequence.take(2048)
                    if output_mode in INSTRUMENT_MODES:
                        audio = headroom.apply(renderer.live_block(block_events))
                    elif output_mode == 'pianodisc':
                        schedule_strikes(block_events)
                        audio = encoder.stereo(2048)
                    else:
                        audio = None
                    max_process = max(max_process, time.monotonic() - started)
                    blocks += 1
                    # PortAudio streams remain attached to the device they were
                    # opened on. Follow macOS when its default output changes
                    # without reloading the instrument or interrupting MIDI.
                    if output_mode in AUDIO_MODES and (blocks == 1 or blocks % 16 == 0):
                        switch_output_if_needed()
                    self.emit_note_events(block_events, self._visual_delay
                                          if stream is not None else 0)
                    if blocks == 128:
                        self.diagnose('live_health', seed=current[0]['seed'],
                                      max_process_seconds=max_process, block_seconds=2048/rate,
                                      effective_gain=headroom.gain, editor_open=self._editor_open)
                    with self._control_lock:
                        volume = self._volume
                    if output_mode == 'pianodisc':
                        # The data level is fixed; volume already scaled the key strikes.
                        volume = 1.0
                    if stream is not None:
                        if stream.write(audio * volume):
                            raise RuntimeError('Audio output underrun reported by device')
                    else:
                        self.quit_requested.wait(2048 / rate)
                    if not announced:
                        # Next is a fresh play command and closes the current
                        # stream. Keep musical context across that reset, but
                        # never count speculative prefetched scores as heard.
                        library_id = current[0].get('library_id')
                        if library_id:
                            # Library files keep their own manifest, outside generated history.
                            history = dict(id=library_id, heard_at=time.time(), rating='unmarked', notes=[])
                        else:
                            last_played = current[0]
                            history = self.history.remember(current[0], current[3])
                        score_meter = current[0].get('meter', {})
                        resolved_meter = (f"{score_meter.get('numerator')}/{score_meter.get('denominator')}"
                                          if isinstance(score_meter, dict) and score_meter
                                          else '' if library_id or current[3][0] == 'aria' else current[3][3])
                        from .foreground import LABELS, describe
                        foreground = current[0].get('theme', {}).get('foreground_idea', {}).get('family', 'melody')
                        playing_details = dict(style=current[0]['character'], seed=current[0]['seed'],
                                               right_hand=LABELS[foreground],
                                               arpeggio_shape=describe(current[0].get("theme", {}).get("foreground_idea", {})),
                                               chord_shape=current[0].get('theme', {}).get('foreground_idea', {}).get('chord_shape', '').replace('-', ' '),
                                               blueprint=current[0]['blueprint'], mode=current[0].get('mode', 'minor'),
                                  tonic=current[0]['tonic'],
                                               expression=current[0].get('performance', {}).get('label', 'Natural'),
                                               meter=resolved_meter, piece_id=history['id'],
                                               duration=current[0]['duration'], heard_at=history['heard_at'],
                                               sections=piece_sections(current[0]),
                                               rating=history['rating'], notes=history['notes'])
                        if library_id:
                            playing_details.update(library_id=library_id)
                        if 'title' in current[0]:
                            playing_details.update(title=current[0]['title'], composer=current[0]['composer'])
                        self.emit('playing', position=0, **playing_details)
                        self.diagnose('first_audio', style=current[0]['character'], seed=current[0]['seed'],
                                      uptime_seconds=time.monotonic()-self._started_at, live=True)
                        announced = True
                    if next_piece is not None and next_piece.done() and current[0].get('journey', {}).get('policy') == 'smooth':
                        following = next_piece.result()[0]
                        gap = following.get('journey', {}).get('gap_before_seconds', 1.25)
                        sequence.end = math.ceil((current[0]['duration'] + gap) * rate)
                    if sequence.done and current[3][0] == 'aria' and not (next_piece and next_piece.done()):
                        continue        # stay on the air, silent, until Aria's next piece arrives
                    if sequence.done:
                        self.diagnose('live_piece', seed=current[0]['seed'], blocks=blocks,
                                      max_process_seconds=max_process, effective_gain=headroom.gain)
                        if next_piece is None or not next_piece.done():
                            raise RuntimeError('Next piece was not ready in time. Press Play to retry.')
                        current = next_piece.result()
                        next_piece = anticipate(current)
                        sequence = MidiSequence(current[0], rate)
                        if output_mode in ('midi', 'both'):
                            self._midi_output.schedule(messages(current[0]))
                        announced = False
                        max_process = blocks = 0
                except Exception as exc:
                    try:
                        close_output()
                    except Exception as close_error:
                        self.diagnose('output_close_error', message=str(close_error))
                    current = prepared = sequence = None
                    self.diagnose('error', message=str(exc), traceback=traceback.format_exc())
                    self.emit('error', message=str(exc))
        except Exception as exc:
            self.diagnose('error', message=str(exc), traceback=traceback.format_exc())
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
        needs_instrument = editor or self._requested_output_mode in ('instrument', 'both')
        if self._renderer is None and needs_instrument:
            if editor:
                self.emit(editor_loading=True)
            else:
                self.emit('loading', preparing=True)
            started = time.monotonic()
            self._renderer = self.renderer_factory(
                self.plugin, self.plugin_state, gain=self.gain, initialize_missing_state=True,
                plugin_name=self.plugin_name
            )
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
                    self.diagnose('error', message=str(exc), traceback=traceback.format_exc())
        finally:
            self.quit_requested.set()
            self.editor_close_requested.set()
            self._aria.close()
            if self._worker is not None:
                self._worker.join(timeout=2)
            if self._midi_output is not None:
                self._midi_output.close()
            self.close_diagnostics()


def main():
    parser = argparse.ArgumentParser(description='Live piano player with native instrument editor')
    parser.add_argument('--plugin', default=DEFAULT_PLUGIN)
    parser.add_argument('--state', default=str(DEFAULT_STATE))
    parser.add_argument('--plugin-name', default=None)
    parser.add_argument('--gain', type=float, default=4.0)
    args = parser.parse_args()
    DesktopEngine(plugin=args.plugin, state=args.state, gain=args.gain,
                  plugin_name=args.plugin_name).run()


if __name__ == '__main__':
    main()
