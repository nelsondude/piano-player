import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from piano_player.validate import validate


SR = 8_000


def fixture_piece():
    bars = [{"root": i % 5, "energy": 0.2 + 0.15 * i} for i in range(8)]
    notes = []
    for i in range(8):
        notes.append({
            "pitch": 48 + i * 2,
            "velocity": 45 + i * 7,
            "start": 2.0 + i * 4.0,
            "grid_time": 2.0 + i * 4.0 - (0.005 if i % 2 else -0.005),
            "duration": 1.0,
            "bar": i,
            "role": "motif",
        })
    return {
        "duration": 31.0,
        "notes": notes,
        "bars": bars,
        "pedals": [{"time": float(i), "value": 127 if i % 2 else 0} for i in range(12)],
    }


def synthesize(piece, missing_sections=()):
    # Renderer contract is score duration plus eight seconds of release tail.
    audio = np.zeros((int((piece["duration"] + 8) * SR), 2), dtype=np.float32)
    for note in piece["notes"]:
        section = min(3, int(4 * note["start"] / piece["duration"]))
        if section in missing_sections:
            continue
        start = int(note["start"] * SR)
        length = int(0.7 * SR)
        t = np.arange(length, dtype=np.float32) / SR
        signal = 0.03 * (note["velocity"] / 100) * np.sin(2 * np.pi * 220 * t) * np.exp(-3 * t)
        audio[start:start + length] += signal[:, None]
    return audio


class ValidationTests(unittest.TestCase):
    def _validate(self, audio, piece=None):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.wav"
            sf.write(path, audio, SR, subtype="FLOAT")
            return validate(fixture_piece() if piece is None else piece, path)

    def test_small_harmonic_palette_moves_but_final_cadence_alone_is_insufficient(self):
        piece = fixture_piece()
        for i, bar in enumerate(piece['bars']):
            bar['root'] = (0, 5)[i % 2]
        audio = synthesize(piece)
        self.assertTrue(self._validate(audio, piece)['checks']['harmonic_movement'])
        for bar in piece['bars'][:-2]:
            bar['root'] = 0
        self.assertFalse(self._validate(audio, piece)['checks']['harmonic_movement'])

    def test_note_aligned_audio_passes_with_deliberate_breaths(self):
        report = self._validate(synthesize(fixture_piece()))
        self.assertTrue(report["checks"]["expected_duration"])
        self.assertTrue(report["checks"]["prompt_first_onset"])
        self.assertTrue(report["checks"]["note_region_coverage"])
        self.assertGreater(report["performance"]["audio_energy_correlation"], 0.5)

    def test_missing_opening_music_fails(self):
        report = self._validate(synthesize(fixture_piece(), missing_sections={0}))
        self.assertFalse(report["checks"]["prompt_first_onset"])
        self.assertFalse(report["checks"]["note_region_coverage"])

    def test_missing_middle_music_fails(self):
        report = self._validate(synthesize(fixture_piece(), missing_sections={2}))
        self.assertFalse(report["checks"]["note_region_coverage"])

    def test_wrong_render_length_fails(self):
        report = self._validate(synthesize(fixture_piece())[:-SR * 5])
        self.assertFalse(report["checks"]["expected_duration"])

    def test_non_finite_audio_raises(self):
        audio = synthesize(fixture_piece())
        audio[SR * 4, 0] = np.nan
        with self.assertRaisesRegex(RuntimeError, "Non-finite audio"):
            self._validate(audio)


if __name__ == "__main__":
    unittest.main()
