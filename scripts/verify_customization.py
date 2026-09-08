"""Real Noire endpoint checks, ten seeds per character/settings combination."""
import json
from pathlib import Path
from piano_player.cli import generate
from piano_player.render import Renderer
from piano_player.styles import STYLES


def main():
    renderer = Renderer()
    records = []
    audit = Path('docs/audit/customization-verification.json')
    for name, controls in (('bare-gentle', {'pace': 0, 'texture': 0, 'touch': 0}),
                           ('layered-emphatic', {'pace': 1, 'texture': 1, 'touch': 1})):
        for style in STYLES:
            group = []
            for seed in range(710, 720):
                piece, path = generate(renderer, seed, 48, Path('renders/customization') / name / style,
                                       style=style, customization=controls)
                report = json.loads(path.with_suffix('.report.json').read_text())
                record = {'setting': name, 'customization': controls, 'style': style, 'seed': seed,
                          'checks': report['checks'], 'seconds': report['audio']['seconds'],
                          'peak': report['audio']['peak'], 'performance': report['performance'],
                          'audio_sha256': report['audio']['sha256'], 'score_sha256': report['score_sha256'],
                          'state_sha256': report['render']['state_sha256']}
                records.append(record)
                group.append(record)
                audit.write_text(json.dumps(records, indent=2))
            assert len({r['audio_sha256'] for r in group}) == 10
            assert len({r['score_sha256'] for r in group}) == 10
    # Same seed/character, useful full-piece listening comparisons in the middle.
    for name, controls in (('original', {}), ('intimate', {'pace': .4, 'texture': .2, 'touch': .2}),
                           ('sparkling', {'pace': .75, 'texture': .8, 'touch': .65})):
        generate(renderer, 710, 48, Path('renders/customization') / name,
                 style='flowing', customization=controls)
    print(f'PASS: {len(records)} endpoint renders + 3 listening comparisons', flush=True)


if __name__ == '__main__':
    main()
