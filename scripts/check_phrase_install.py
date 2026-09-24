"""Verify the installed interpreter reproduces the final rendered compositions."""
import hashlib
import json
from pathlib import Path
import plistlib
import subprocess


def main():
    app=Path('/Applications/Piano Player.app')
    engine=app/'Contents/Resources/engine'
    files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('piano_player').glob('*.py')}
    assert all(hashlib.sha256((engine/'piano_player'/name).read_bytes()).hexdigest()==digest
               for name,digest in files.items())
    paths=[]
    for folder in ('final','current-settings'):
        for path in sorted(Path('renders/phrase-variety',folder).glob('*.json')):
            if path.stem=='audit' or path.name.endswith('.report.json') or 'before' in path.stem:
                continue
            paths.append(str(path.resolve()))
    code='''
import json,sys
from pathlib import Path
from piano_player.composition import compose
rows=[]
for path in json.loads(sys.stdin.read()):
    original=json.loads(Path(path).read_text())
    sig=original['meter']
    # The general gate let the seed choose tonic; the current-settings gate
    # explicitly pinned it. Preserve that input distinction and its RNG path.
    tonic=original['tonic'] if 'current-settings' in Path(path).parts else None
    revised=compose(original['seed'],len(original['bars']),tonic=tonic,
        style=original['character'],blueprint=original['blueprint'],
        mode=original.get('tonality',{}).get('policy'),
        meter=f"{sig['numerator']}/{sig['denominator']}",
        coherence=original['coherence'],customization=original['customization'])
    rows.append(dict(path=path,exact=revised==original))
print(json.dumps(rows))
'''
    result=subprocess.run([str(engine/'python/bin/python3.12'),'-c',code],input=json.dumps(paths),
                          cwd=engine,text=True,capture_output=True,check=True)
    rows=json.loads(result.stdout)
    report=dict(version=plistlib.loads((app/'Contents/Info.plist').read_bytes())['CFBundleShortVersionString'],
                app=str(app),modules=len(files),hashes=files,rendered_scores=len(rows),
                exact_scores=sum(r['exact'] for r in rows),rows=rows)
    Path('docs/audit/phrase-pattern-install.json').write_text(json.dumps(report,indent=2))
    print({k:v for k,v in report.items() if k not in ('hashes','rows')})
    assert rows and all(row['exact'] for row in rows),[r for r in rows if not r['exact']]


if __name__=='__main__':main()
