"""Ten real Noire renders and a repeatable score-clock audit."""
import json
from pathlib import Path
from piano_player.cli import generate
from piano_player.render import Renderer
from piano_player.styles import STYLES


def main():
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
