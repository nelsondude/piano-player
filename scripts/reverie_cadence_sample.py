"""Audition a complete build, arrival and ending; never cut at the climax."""
import json
from pathlib import Path
import soundfile as sf


def main():
    source = Path('renders/reverie/3-4/piece-2102')
    piece = json.loads(source.with_suffix('.json').read_text())
    start = next(b['start'] for b in piece['bars'] if b['section'] == 'development')
    apex = next(b['start'] for b in piece['bars'] if b['section'] == 'apex')
    audio, sr = sf.read(source.with_suffix('.wav'), always_2d=True)
    output = Path('renders/reverie/cadence-2102.wav')
    sf.write(output, audio[round(start*sr):], sr, subtype='PCM_24')
    print(f'{output}: tonic arrival at {apex-start:.2f}s; includes complete ending and release tail.')


if __name__ == '__main__': main()
