"""Consecutive real Kontakt renders for each new rhythmic setting."""
import json
from pathlib import Path
from piano_player.cli import generate
from piano_player.render import Renderer
from piano_player.styles import STYLES


def main():
    renderer = Renderer()
    records = []
    for meter in ('3/4', '12/8'):
        for offset in range(10):
            seed = 1020 + offset
            style = list(STYLES)[offset % len(STYLES)]
            piece, path = generate(renderer, seed, 32, Path('renders/meters') / meter.replace('/', '-'),
                                   style=style, meter=meter)
            report = json.loads(path.with_suffix('.report.json').read_text())
            records.append(dict(meter=meter, seed=seed, style=style, checks=report['checks'],
                                audio={k:v for k,v in report['audio'].items() if k != 'rms_per_second'},
                                performance=report['performance'], score_sha256=report['score_sha256'],
                                state_sha256=renderer.state_hash))
            Path('docs/audit/other-meters.json').write_text(json.dumps(records, indent=2))
    assert len({r['audio']['sha256'] for r in records}) == 20
    assert len({r['score_sha256'] for r in records}) == 20
    print('PASS 20 distinct real Kontakt renders', flush=True)


if __name__ == '__main__':
    main()
