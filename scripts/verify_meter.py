"""Ten real Noire renders and a repeatable score-clock audit."""
import json
from pathlib import Path
from piano_player.cli import generate
from piano_player.render import Renderer
from piano_player.styles import STYLES
from piano_player.composition import compose
from piano_player.session import _AUTO_LENGTHS
from piano_player.validate import meter_checks


def main():
    count = 0
    for style in STYLES:
        for seed in range(100):
            for bars in _AUTO_LENGTHS[style]:
                controls = {k: (seed % 3) / 2 for k in ('pace', 'texture', 'touch')}
                piece = compose(seed, bars, style=style, customization=controls)
                checks = meter_checks(piece)
                assert all(checks.values()), (style, seed, bars, checks)
                arc = {s['section']: s['bars'] for s in piece['story']['arc']}
                assert (arc['development'] + arc['apex']) % 4 == 0
                assert all(v % 2 == 0 for k, v in arc.items() if k not in ('development', 'apex'))
                assert piece['bars'][-2]['chord'] == 'V7' and piece['bars'][-1]['chord'] == 'i'
                count += 1
    Path('docs/audit/meter-score-audit.json').write_text(json.dumps({
        'scores': count, 'seeds_per_character': 100, 'lengths': _AUTO_LENGTHS,
        'controls': 'pace, texture, touch together at 0 / 0.5 / 1',
        'checks': list(checks), 'regular_section_units': True, 'closing_V7_i': True,
        'passed': True}, indent=2))
    print(f'PASS {count} scores across all automatic lengths and characters', flush=True)
    renderer = Renderer()
    records = []
    for seed in range(1010, 1020):
        style = list(STYLES)[seed % len(STYLES)]
        piece, path = generate(renderer, seed, 48, Path('renders/meter'), style=style)
        report = json.loads(path.with_suffix('.report.json').read_text())
        records.append({'seed': seed, 'style': style, 'checks': report['checks'],
                        'seconds': report['audio']['seconds'], 'peak': report['audio']['peak'],
                        'performance': report['performance'],
                        'audio_sha256': report['audio']['sha256'],
                        'state_sha256': renderer.state_hash})
        Path('docs/audit/meter-verification.json').write_text(json.dumps(records, indent=2))
    assert len({r['audio_sha256'] for r in records}) == 10


if __name__ == '__main__':
    main()
