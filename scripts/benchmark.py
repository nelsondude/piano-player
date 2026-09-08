"""Repeatable real-instrument timing and audio checks; no device playback.

uv run python -m scripts.benchmark --count 10 --seed 7601 --style driving
"""
import argparse
import json
from pathlib import Path
import time

from piano_player.cli import generate
from piano_player.render import Renderer
from piano_player.styles import STYLES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--count', type=int, default=10)
    parser.add_argument('--seed', type=int, default=7601)
    parser.add_argument('--style', choices=STYLES, default='driving')
    parser.add_argument('--bars', type=int, default=64)
    parser.add_argument('--output', type=Path, default=Path('renders/benchmark'))
    args = parser.parse_args()
    if not 1 <= args.count <= 100:
        parser.error('--count must be between 1 and 100')
    started = time.perf_counter()
    renderer = Renderer()
    result = {'renderer_seconds': time.perf_counter() - started,
              'startup': renderer.startup_timings, 'pieces': []}
    for seed in range(args.seed, args.seed + args.count):
        before = time.perf_counter()
        piece, path = generate(renderer, seed, args.bars, args.output, style=args.style)
        elapsed = time.perf_counter() - before
        report = json.loads(path.with_suffix('.report.json').read_text())
        result['pieces'].append({'seed': seed, 'style': args.style,
                                 'arrangement': piece.get('arrangement'),
                                 'verified_generation_seconds': elapsed,
                                 'render_seconds': report['render']['render_seconds'],
                                 'audio_seconds': report['audio']['seconds'],
                                 'passed': report['passed'], 'path': str(path)})
        (args.output / 'benchmark.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
