"""Render consecutive original Reverie scores through the real saved instrument."""
import json
from pathlib import Path
from piano_player.cli import generate
from piano_player.render import Renderer


def main():
    renderer = Renderer()
    records = []
    for meter in ('4/4', '3/4', '12/8'):
        for seed in range(2100, 2110):
            piece, path = generate(renderer, seed, 48, Path('renders/reverie') / meter.replace('/', '-'),
                                   style='reverie', meter=meter)
            report = json.loads(path.with_suffix('.report.json').read_text())
            records.append(dict(seed=seed, meter=meter, checks=report['checks'],
                                audio={k:v for k,v in report['audio'].items() if k != 'rms_per_second'},
                                performance=report['performance'], score_sha256=report['score_sha256'],
                                state_sha256=renderer.state_hash))
            Path('docs/audit/reverie-renders.json').write_text(json.dumps(records, indent=2))
    assert len({r['score_sha256'] for r in records}) == 30
    assert len({r['audio']['sha256'] for r in records}) == 30
    print('PASS 30 distinct real Kontakt renders', flush=True)


if __name__ == '__main__':
    main()
