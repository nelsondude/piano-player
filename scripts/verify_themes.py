"""Ten consecutive real Noire renders per character, plus independent score checks."""
import json
from pathlib import Path
from piano_player.cli import generate
from piano_player.render import Renderer
from piano_player.styles import STYLES
from scripts.audit_theme_identity import audit_piece


def main():
    renderer = Renderer()
    records = []
    for style in STYLES:
        for seed in range(1020, 1030):
            piece, path = generate(renderer, seed, 48, Path('renders/themes') / style, style=style)
            independent = audit_piece(piece)
            assert independent['passed'], (style, seed, independent)
            report = json.loads(path.with_suffix('.report.json').read_text())
            records.append({'seed': seed, 'style': style, 'checks': report['checks'],
                            'independent_theme_checks': True,
                            'seconds': report['audio']['seconds'], 'peak': report['audio']['peak'],
                            'performance': report['performance'],
                            'audio_sha256': report['audio']['sha256'],
                            'score_sha256': report['score_sha256'],
                            'state_sha256': renderer.state_hash})
            Path('docs/audit/theme-render-verification.json').write_text(json.dumps(records, indent=2))
    assert len({r['audio_sha256'] for r in records}) == len(records)
    assert len({r['score_sha256'] for r in records}) == len(records)
    print('PASS fifty real renders with independent theme checks', flush=True)


if __name__ == '__main__':
    main()
