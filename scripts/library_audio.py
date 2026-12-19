"""Render library pieces through the user's instrument, and compare them with their recordings.

    uv run --group audit python -m scripts.library_audio OUTPUT_DIR [--recordings DIR] [--query TEXT]

Writes one .m4a per piece plus fidelity.json. RECORDINGS holds <library id>.flac files. Scores are
spectral similarity between the render and the recording. They flag ensembles, hum and failed
transcriptions; they do not measure how musical a performance is.
"""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from piano_player import library
from piano_player.render import Renderer

RATE = 22050


def _load(path):
    # libsndfile cannot read AAC, so decode everything with ffmpeg.
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(RATE), '-'],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype='<f4')


def similarity(recording, render):
    import librosa
    a, b = _load(recording), _load(render)
    size = min(len(a), len(b))
    a, b = a[:size], b[:size]
    onsets = [librosa.onset.onset_strength(y=y, sr=RATE) for y in (a, b)]
    chroma = [librosa.feature.chroma_stft(y=y, sr=RATE, n_fft=8192, hop_length=4096) for y in (a, b)]
    loud = librosa.feature.rms(y=a, hop_length=4096)[0][:chroma[0].shape[1]] > 1e-3
    cosine = (chroma[0] * chroma[1]).sum(0) / (np.linalg.norm(chroma[0], axis=0) * np.linalg.norm(chroma[1], axis=0) + 1e-9)
    return dict(onset=round(float(np.corrcoef(*onsets)[0, 1]), 3),
                harmony=round(float(np.median(cosine[loud[:len(cosine)]])), 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('output', type=Path)
    parser.add_argument('--recordings', type=Path)
    parser.add_argument('--query')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    report_path = args.output / 'fidelity.json'
    report = json.loads(report_path.read_text()) if report_path.exists() else {}
    renderer = None
    for entry in library.find(args.query, library.load_manifest()):
        encoded = args.output / f"{entry['id']}.m4a"
        if not encoded.exists():
            renderer = renderer or Renderer()
            wav = args.output / f"{entry['id']}.wav"
            renderer.render(library.playable(entry), wav)
            partial = encoded.with_suffix('.partial.m4a')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', wav, '-c:a', 'aac', '-b:a', '192k',
                            '-metadata', f"title={entry['title']}", '-metadata', f"artist={entry['composer']}",
                            '-metadata', 'album=Piano Player Library', partial], check=True)
            partial.rename(encoded)
            wav.unlink()
        recording = args.recordings and args.recordings / f"{entry['id']}.flac"
        if recording and recording.exists() and entry['id'] not in report:
            report[entry['id']] = similarity(recording, encoded)
            report_path.write_text(json.dumps(report, indent=2))
        print(entry['id'], report.get(entry['id'], ''), flush=True)


if __name__ == '__main__':
    main()
