"""Real Noire verification and reproducible blinded excerpts; no artistic verdict."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import random

import numpy as np
import soundfile as sf

from piano_player.blueprints import BLUEPRINTS
from piano_player.cli import generate
from piano_player.composition import compose
from piano_player.render import Renderer
from piano_player.styles import STYLES
from scripts.audit_blueprints import audit_piece


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def excerpts(root, seed):
    # Keep the answer key in the ignored render directory, out of the listening page.
    names = list(BLUEPRINTS)
    random.Random(f'blueprint-blind:{seed}:v1').shuffle(names)
    manifest = []
    listening = root / 'blind'
    listening.mkdir(parents=True, exist_ok=True)
    for label, name in zip('ABC', names):
        source = root / name / 'flowing' / f'piece-{seed}.wav'
        piece = json.loads(source.with_suffix('.json').read_text())
        audio, sr = sf.read(source, dtype='float32', always_2d=True)
        # Use bar boundaries; ending includes the entire natural eight-second tail.
        count = len(piece['bars'])
        intervals = [('opening', 0, 8), ('middle', count // 2 - 4, count // 2 + 4),
                     ('ending', count - 8, count)]
        for part, first, last in intervals:
            start = piece['bars'][first]['start']
            end = piece['bars'][last]['start'] if last < count else len(audio) / sr
            block = audio[round(start * sr):round(end * sr)].copy()
            fade = min(round(.03 * sr), len(block) // 2)
            if first:
                block[:fade] *= np.linspace(0, 1, fade)[:, None]
            if last < count:
                block[-fade:] *= np.linspace(1, 0, fade)[:, None]
            path = listening / f'{label}-{part}.wav'
            sf.write(path, block, sr, subtype='FLOAT')
            peak = float(np.max(np.abs(block)))
            rms = float(np.sqrt(np.mean(block.astype('float64') ** 2)))
            assert rms > 1e-5 and peak < .999 and len(block) > 5 * sr
            manifest.append(dict(label=label, part=part, blueprint=name, source=str(source),
                                 source_sha256=digest(source), start=start, end=end,
                                 path=str(path), sha256=digest(path), peak=peak, rms=rms))
    (listening / 'answer-key.json').write_text(json.dumps(manifest, indent=2) + '\n')
    rows = []
    for label in 'ABC':
        players = ''.join(f'<td><audio controls preload="none" src="{label}-{part}.wav"></audio></td>'
                          for part in ('opening', 'middle', 'ending'))
        rows.append(f'<tr><th>{label}</th>{players}</tr>')
    (listening / 'index.html').write_text('''<!doctype html><meta charset="utf-8"><title>Blind piano listening</title>
<style>body{font:18px system-ui;max-width:1100px;margin:48px auto;padding:0 20px;background:#faf8f3;color:#222}table{width:100%;border-spacing:12px}audio{width:100%}th{text-align:left}p{max-width:800px;line-height:1.5}</style>
<h1>Three piano structures</h1><p>Each set uses the same seed, key, Flowing style, 4/4 meter, controls and saved Kontakt Noire instrument. Compare A, B and C without knowing their structures. Excerpts use eight bars; endings include the full release tail. Original relative levels are preserved.</p>
<table><thead><tr><th>Set</th><th>Opening</th><th>Middle</th><th>Ending</th></tr></thead><tbody>''' + ''.join(rows) + '''</tbody></table>
<p>Which feels most coherent? Which has the clearest identity and most satisfying ending? Note any repetitive, awkward or crowded moments. Different need not mean better.</p>''')
    return listening / 'index.html'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=2401)
    parser.add_argument('--output', type=Path, default=Path('renders/blueprints'))
    parser.add_argument('--reuse', action='store_true', help='Recheck matching existing renders and their provenance')
    args = parser.parse_args()
    renderer = None
    records = []
    from piano_player.render import DEFAULT_STATE
    state_hash = digest(DEFAULT_STATE)
    # All styles represented; each blueprint is rendered in every supported meter.
    meters = {'flowing': '4/4', 'spacious': '3/4', 'lyrical': '12/8',
              'driving': '4/4', 'unfolding': '3/4', 'reverie': '12/8'}
    for blueprint in BLUEPRINTS:
        for style in STYLES:
            meter = meters[style]
            directory = args.output / blueprint / style
            path = directory / f'piece-{args.seed}.wav'
            expected = compose(args.seed, 48, style=style, meter=meter, blueprint=blueprint)
            reusable = (args.reuse and path.exists() and path.with_suffix('.json').exists()
                        and json.loads(path.with_suffix('.json').read_text()) == expected
                        and path.with_suffix('.report.json').exists())
            if reusable:
                from piano_player.validate import validate
                prior = json.loads(path.with_suffix('.report.json').read_text())
                reusable = (prior['render']['state_sha256'] == state_hash
                            and prior['audio']['sha256'] == digest(path))
            if reusable:
                piece = expected
                report = validate(piece, path)
                report['render'] = prior['render']
            else:
                if renderer is None:
                    renderer = Renderer()
                piece, path = generate(renderer, args.seed, 48, directory, style=style,
                                       meter=meter, blueprint=blueprint)
                report = json.loads(path.with_suffix('.report.json').read_text())
            audit = audit_piece(piece)
            assert report['passed'], (blueprint, style, report['checks'])
            assert audit['passed'], (blueprint, style, audit)
            assert report['render']['state_sha256'] == state_hash
            records.append(dict(blueprint=blueprint, style=style, meter=meter, seed=args.seed,
                                score_json_sha256=digest(path.with_suffix('.json')),
                                checks=report['checks'], score_audit=audit,
                                audio={k: v for k, v in report['audio'].items() if k != 'rms_per_second'},
                                performance=report['performance'], render=report['render']))
            Path('docs/audit/blueprint-renders.json').write_text(json.dumps(records, indent=2) + '\n')
    assert digest(DEFAULT_STATE) == state_hash, 'Instrument state changed during verification'
    assert len({r['audio']['sha256'] for r in records}) == len(records)
    print(f'PASS {len(records)} distinct full Noire audio and strict score validations; listening: {excerpts(args.output, args.seed)}')


if __name__ == '__main__':
    main()
