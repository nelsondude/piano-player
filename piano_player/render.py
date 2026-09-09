"""VST3 hosting. No fallback sound generator: missing state is an error."""
from pathlib import Path
import hashlib
import json
import time
import os
import tempfile
import threading
from contextlib import nullcontext
import mido
import numpy as np
import pedalboard
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLUGIN = '/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3'
DEFAULT_STATE = ROOT / '.local/noire.state'


def load_instrument_plugin(path, plugin_name=None):
    """Load an instrument, resolving instrument components in VST3 containers."""
    options = {'initialization_timeout': 0.0}
    if plugin_name:
        options['plugin_name'] = plugin_name
    try:
        plugin = pedalboard.load_plugin(str(path), **options)
    except (ValueError, RuntimeError) as exc:
        if plugin_name:
            raise RuntimeError(f'Could not load instrument plugin {path} ({plugin_name}): {exc}') from exc
        try:
            names = pedalboard.VST3Plugin.get_plugin_names_for_file(str(path))
        except Exception:
            raise RuntimeError(f'Could not load instrument plugin {path}: {exc}') from exc
        for name in names:
            try:
                candidate = pedalboard.load_plugin(str(path), plugin_name=name, **options)
            except Exception:
                continue
            if candidate.is_instrument:
                return candidate, name
        raise RuntimeError(f'{path} contains no instrument plugin (components: {", ".join(names)})') from exc
    except Exception as exc:
        raise RuntimeError(f'Could not load instrument plugin {path}: {exc}') from exc
    if not plugin.is_instrument:
        raise RuntimeError(f'{path} is not an instrument plugin')
    return plugin, plugin_name or getattr(plugin, 'name', None)


def messages(piece):
    events = []
    for n in piece['notes']:
        events.append(mido.Message('note_on', note=n['pitch'], velocity=n['velocity'], time=n['start']))
        events.append(mido.Message('note_off', note=n['pitch'], velocity=0, time=n['start']+n['duration']))
    for p in piece['pedals']:
        events.append(mido.Message('control_change', control=64, value=p['value'], time=p['time']))
    return sorted(events, key=lambda m: (m.time, m.type == 'note_on'))


def export_midi(piece, path):
    mid = mido.MidiFile(ticks_per_beat=960)
    track = mido.MidiTrack()
    mid.tracks.append(track)
    track.append(mido.MetaMessage('time_signature', **piece.get('meter', {'numerator': 4, 'denominator': 4}), clocks_per_click=36 if piece.get('meter', {}).get('denominator') == 8 else 24, time=0))
    # Preserve musical bar positions in DAWs, while retaining performed timing.
    tempos = piece['tempo_map']
    clock = np.concatenate(([0.0], np.cumsum([60 / t['bpm'] for t in tempos])))
    events = [(t['beat'] * 960, mido.MetaMessage('set_tempo',
               tempo=round(60_000_000 / t['bpm']))) for t in tempos]
    for msg in messages(piece):
        index = min(len(tempos) - 1, max(0, int(np.searchsorted(clock, msg.time, side='right')) - 1))
        beat = index + (msg.time - clock[index]) * tempos[index]['bpm'] / 60
        events.append((max(0, round(beat * 960)), msg))
    previous = 0
    for tick, msg in sorted(events, key=lambda item: item[0]):
        track.append(msg.copy(time=tick-previous))
        previous = tick
    mid.save(path)


class Renderer:
    def __init__(self, plugin=DEFAULT_PLUGIN, state=DEFAULT_STATE, sample_rate=44100, gain=4.0,
                 initialize_missing_state=False, plugin_name=None):
        state = Path(state)
        self.processing_lock = threading.RLock()
        self.state_path = state
        self.sample_rate = sample_rate
        self.gain = gain
        self.plugin_path = str(plugin)
        saved_state = state.read_bytes() if state.is_file() else None
        if saved_state is None and not initialize_missing_state:
            raise RuntimeError(f'No instrument state saved at {state}. Run setup for this plugin first.')
        started = time.perf_counter()
        self.plugin, self.plugin_name = load_instrument_plugin(plugin, plugin_name)
        loaded = time.perf_counter()
        if saved_state is None:
            saved_state = self.plugin.raw_state
            if not saved_state:
                raise RuntimeError(f'{plugin} returned an empty default state')
            self._atomic_write(state, saved_state)
            self.manifest = {
                'state_sha256': hashlib.sha256(saved_state).hexdigest(),
                'plugin': self.plugin_path,
                'plugin_name': self.plugin_name,
                'source': 'plugin default',
                'saved_at': time.time(),
            }
            self._atomic_write(state.with_suffix('.manifest.json'),
                               json.dumps(self.manifest, indent=2).encode())
        else:
            self.plugin.raw_state = saved_state
            manifest_path = state.with_suffix('.manifest.json')
            self.manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
        self.state_hash = hashlib.sha256(saved_state).hexdigest()
        if self.manifest.get('state_sha256') != self.state_hash:
            self.manifest = {}
        self.startup_timings = {"plugin_load_seconds": loaded - started,
                                "state_restore_seconds": time.perf_counter() - loaded}

    @staticmethod
    def _atomic_write(path, data):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
            temporary = Path(output.name)
            try:
                output.write(data)
                output.flush()
                os.fsync(output.fileno())
            except BaseException:
                temporary.unlink(missing_ok=True)
                raise
        try:
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)

    def live_block(self, events, frames=2048):
        """Process on the audio worker while the native editor owns the main thread."""
        with self.processing_lock:
            audio = self.plugin(events, duration=(frames + .01) / self.sample_rate,
                                sample_rate=self.sample_rate, num_channels=2,
                                buffer_size=512, reset=False)
        if audio.shape != (2, frames):
            raise RuntimeError(f"Plugin returned unexpected live block shape: {audio.shape}")
        return np.ascontiguousarray(audio.T)

    def save_state(self):
        """Snapshot between audio blocks, preserving the previous instrument setup."""
        with getattr(self, 'processing_lock', nullcontext()):
            return self._save_state()

    def _save_state(self):
        data = self.plugin.raw_state
        if not data:
            raise RuntimeError("The instrument returned an empty state; previous setup preserved")
        digest = hashlib.sha256(data).hexdigest()
        if digest == self.state_hash:
            return False
        state = self.state_path
        manifest_path = state.with_suffix('.manifest.json')
        if state.exists():
            self._atomic_write(state.with_suffix('.previous.state'), state.read_bytes())
        if manifest_path.exists():
            self._atomic_write(state.with_suffix('.previous.manifest.json'), manifest_path.read_bytes())
        self._atomic_write(state, data)
        self.state_hash = digest
        # The user may have replaced Noire or built a multi. Do not retain a
        # stale instrument attribution from the original setup manifest.
        self.manifest = {'state_sha256': digest, 'plugin': self.plugin_path,
                         'plugin_name': getattr(self, 'plugin_name', None),
                         'source': 'plugin editor', 'saved_at': time.time()}
        self._atomic_write(manifest_path, json.dumps(self.manifest, indent=2).encode())
        return True

    def edit(self, close_event):
        """The caller owns the main thread and suspends rendering until close."""
        self.plugin.show_editor(close_event)
        return self.save_state()

    def render(self, piece, path):
        """Bounded blocks retain plugin voices, sustain and release tails."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        events = messages(piece)
        duration = max(piece['duration'], max((m.time for m in events), default=0)) + 8
        cursor = 0
        started = time.monotonic()
        partial = path.with_suffix('.partial.wav')
        peak = 0.0
        with sf.SoundFile(partial, 'w', samplerate=self.sample_rate, channels=2, subtype='FLOAT') as out:
            for offset in np.arange(0, duration, 4.0):
                span = min(4.0, duration-offset)
                block = []
                while cursor < len(events) and events[cursor].time < offset+span:
                    block.append(events[cursor].copy(time=max(0, events[cursor].time-offset)))
                    cursor += 1
                audio = self.plugin(block, duration=float(span), sample_rate=self.sample_rate,
                                    num_channels=2, buffer_size=512, reset=offset == 0)
                if not np.isfinite(audio).all():
                    raise RuntimeError('Plugin returned non-finite audio')
                scaled = audio.T * self.gain
                peak = max(peak, float(np.max(np.abs(scaled), initial=0)))
                out.write(scaled)
        # A louder patch/rack must not fail merely because Noire's host gain
        # is too large. FLOAT retains over-range samples. Scale the whole
        # piece uniformly, downward only, preserving all dynamic relationships.
        headroom = min(1.0, .9 / peak) if peak else 1.0
        if headroom < 1:
            with sf.SoundFile(partial, 'r+') as audio_file:
                for frame in range(0, len(audio_file), self.sample_rate * 4):
                    audio_file.seek(frame)
                    block = audio_file.read(self.sample_rate * 4, dtype='float32', always_2d=True)
                    audio_file.seek(frame)
                    audio_file.write(block * headroom)
        partial.replace(path)
        return {'instrument_manifest':self.manifest, 'plugin':self.plugin_path,
                'plugin_name':getattr(self, 'plugin_name', None), 'state_sha256':self.state_hash,
                'sample_rate':self.sample_rate, 'gain':self.gain,
                'effective_gain':self.gain * headroom, 'pre_headroom_peak':peak, 'render_seconds':time.monotonic()-started}
