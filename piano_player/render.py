"""VST3 hosting. No fallback sound generator: missing state is an error."""
from pathlib import Path
import hashlib
import json
import time
import mido
import numpy as np
import pedalboard
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLUGIN = '/Library/Audio/Plug-Ins/VST3/Kontakt 8.vst3'
DEFAULT_STATE = ROOT / '.local/noire.state'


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
    track.append(mido.MetaMessage('set_tempo', tempo=500000, time=0))
    previous = 0
    for msg in messages(piece):
        tick = round(msg.time * 1920)
        track.append(msg.copy(time=tick-previous))
        previous = tick
    mid.save(path)


class Renderer:
    def __init__(self, plugin=DEFAULT_PLUGIN, state=DEFAULT_STATE, sample_rate=44100, gain=4.0):
        state = Path(state)
        if not state.is_file():
            raise RuntimeError('No instrument state saved. Run setup and load Kontakt Noire first.')
        self.sample_rate = sample_rate
        self.gain = gain
        self.plugin_path = str(plugin)
        self.state_hash = hashlib.sha256(state.read_bytes()).hexdigest()
        manifest_path = state.with_suffix('.manifest.json')
        self.manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
        if self.manifest.get('state_sha256') != self.state_hash:
            self.manifest = {}
        started = time.perf_counter()
        self.plugin = pedalboard.load_plugin(str(plugin), initialization_timeout=0.0)
        loaded = time.perf_counter()
        if not self.plugin.is_instrument:
            raise RuntimeError(f'{plugin} is not an instrument plugin')
        self.plugin.raw_state = state.read_bytes()
        self.startup_timings = {"plugin_load_seconds": loaded - started,
                                "state_restore_seconds": time.perf_counter() - loaded}

    def render(self, piece, path):
        """Bounded blocks retain plugin voices, sustain and release tails."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        events = messages(piece)
        duration = max(piece['duration'], max((m.time for m in events), default=0)) + 8
        cursor = 0
        started = time.monotonic()
        partial = path.with_suffix('.partial.wav')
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
                out.write(audio.T * self.gain)
        partial.replace(path)
        return {'instrument_manifest':self.manifest, 'plugin':self.plugin_path, 'state_sha256':self.state_hash,
                'sample_rate':self.sample_rate, 'gain':self.gain, 'render_seconds':time.monotonic()-started}
