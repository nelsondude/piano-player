"""Render every musical profile through the real configured instrument.

Run: uv run python -m scripts.verify_styles --count 10
Artifacts are local; the compact audit is suitable for committing.
"""
import argparse
import json
from pathlib import Path
from piano_player.cli import generate
from piano_player.render import Renderer
from piano_player.styles import STYLES


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--count', type=int, default=10)
    parser.add_argument('--bars', type=int, default=48)
    parser.add_argument('--seed', type=int, default=310)
    args = parser.parse_args()
    renderer = Renderer()
    records = []
    for style in STYLES:
        for seed in range(args.seed, args.seed + args.count):
            piece, path = generate(renderer, seed, args.bars, Path('renders/styles') / style, style=style)
            report = json.loads(path.with_suffix('.report.json').read_text())
            records.append({'style': style, 'seed': seed, 'path': str(path),
                            'seconds': report['audio']['seconds'], 'peak': report['audio']['peak'],
                            'checks': report['checks'], 'audio_sha256': report['audio']['sha256'],
                            'score_sha256': report['score_sha256'],
                            'notes_per_second': len(piece['notes']) / piece['duration'],
                            'tempo_min': min(x['bpm'] for x in piece['tempo_map']),
                            'tempo_max': max(x['bpm'] for x in piece['tempo_map']),
                            'render': report['render']})
            Path('docs/audit/style-verification.json').write_text(json.dumps(records, indent=2))
    for style in STYLES:
        group = [r for r in records if r['style'] == style]
        if len({r['score_sha256'] for r in group}) != len(group):
            raise RuntimeError(f'Repeated score in {style}')
        if len({r['audio_sha256'] for r in group}) != len(group):
            raise RuntimeError(f'Repeated audio in {style}')
    print(f'{len(records)} real renders passed, with distinct scores and audio per profile.')


if __name__ == '__main__':
    main()
