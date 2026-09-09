"""Estimate tonal centres of locally supplied reference recordings.

This is a reproducible acoustic audit, not a score transcription.  It ranks
Krumhansl-Schmuckler major/minor templates from harmonic chroma and checks
whether 20-second windows agree.  Preview excerpts, mixed recordings and
modal music can be ambiguous, so callers must report candidates and margins
rather than treating a winner as an authoritative published key.

Reference recordings remain local analysis assets; this script never imports
their notes or audio into the composition engine.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import librosa
import numpy as np


PITCH_NAMES = ("C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B")
PROFILES = {
    "major": np.array((6.35, 2.23, 3.48, 2.33, 4.38, 4.09,
                       2.52, 5.19, 2.39, 3.66, 2.29, 2.88)),
    "minor": np.array((6.33, 2.68, 3.52, 5.38, 2.60, 3.53,
                       2.54, 4.75, 3.98, 2.69, 3.34, 3.17)),
}


def decode(path: Path, sample_rate: int = 22050) -> tuple[np.ndarray, int]:
    """Decode through ffmpeg so AAC and WebM use the same analysis path."""
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar",
         str(sample_rate), "-f", "f32le", "pipe:1"],
        check=True, capture_output=True,
    )
    return np.frombuffer(result.stdout, dtype=np.float32), sample_rate


def ranked_keys(audio: np.ndarray, sample_rate: int) -> list[dict[str, float | str]]:
    """Rank 24 key templates against mean harmonic CQT chroma."""
    harmonic, _ = librosa.effects.hpss(audio)
    chroma = librosa.feature.chroma_cqt(y=harmonic, sr=sample_rate, hop_length=2048)
    observed = np.mean(chroma, axis=1)
    observed = (observed - observed.mean()) / (observed.std() or 1)
    candidates = []
    for mode, profile in PROFILES.items():
        for tonic in range(12):
            template = np.roll(profile, tonic)
            template = (template - template.mean()) / template.std()
            candidates.append({"key": f"{PITCH_NAMES[tonic]} {mode}",
                               "score": float(np.mean(observed * template))})
    return sorted(candidates, key=lambda item: float(item["score"]), reverse=True)


def analyze(path: Path, window_seconds: float) -> dict[str, object]:
    audio, sample_rate = decode(path)
    trim, _ = librosa.effects.trim(audio, top_db=45)
    candidates = ranked_keys(trim, sample_rate)
    windows = []
    width = round(window_seconds * sample_rate)
    for start in range(0, len(trim), width):
        segment = trim[start:start + width]
        if len(segment) < sample_rate * 5:
            continue
        ranked = ranked_keys(segment, sample_rate)
        windows.append({"start_seconds": round(start / sample_rate, 3),
                        "best": ranked[0]["key"],
                        "margin": round(float(ranked[0]["score"]) - float(ranked[1]["score"]), 4)})
    return {
        "path": str(path),
        "duration_seconds": round(len(audio) / sample_rate, 3),
        "scope": "local full recording" if path.suffix == ".webm" else "local store-preview excerpt",
        "top_candidates": [{"key": item["key"], "score": round(float(item["score"]), 4)}
                           for item in candidates[:4]],
        "top_margin": round(float(candidates[0]["score"]) - float(candidates[1]["score"]), 4),
        "windows": windows,
        "agreement": f"{sum(window['best'] == candidates[0]['key'] for window in windows)}/{len(windows)} windows match the top whole-file candidate",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--window-seconds", type=float, default=20)
    args = parser.parse_args()
    if args.window_seconds <= 0:
        parser.error("--window-seconds must be positive")
    print(json.dumps([analyze(path, args.window_seconds) for path in args.paths], indent=2))


if __name__ == "__main__":
    main()
