"""Verify the installed engine reproduces the complete revised Noire scores."""
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    engine = Path('/Applications/Piano Player.app/Contents/Resources/engine')
    sources = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
               for p in Path('piano_player').glob('*.py')}
    assert all(hashlib.sha256((engine / 'piano_player' / name).read_bytes()).hexdigest() == digest
               for name, digest in sources.items())
    audio = json.loads(Path('docs/audit/harmonic-variety-audio.json').read_text())
    assert all(hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
               for path, digest in audio['sources'].items()), 'rendered sources changed'
    jobs = [dict(path=r['score'], args=r['args']) for r in audio['records'] if r['revised']]
    assert len(jobs) == 24, 'incomplete revised render coverage'
    code = '''
import json, sys
from pathlib import Path
from piano_player.composition import compose
jobs = json.loads(sys.stdin.read())
print(json.dumps([dict(path=j['path'], identical=
    json.loads(json.dumps(compose(**j['args']))) == json.loads(Path(j['path']).read_text()))
    for j in jobs]))
'''
    result = subprocess.run([str(engine / 'python/bin/python3.12'), '-c', code],
                            input=json.dumps(jobs), cwd=engine, text=True,
                            capture_output=True, check=True)
    rows = json.loads(result.stdout)
    Path('docs/audit/harmonic-variety-install.json').write_text(
        json.dumps(dict(modules=sources, scores=rows), indent=2) + '\n')
    assert all(row['identical'] for row in rows), [r for r in rows if not r['identical']]
    print(len(sources), 'modules match;', len(rows), 'complete rendered scores reproduce exactly')


if __name__ == '__main__':
    main()
