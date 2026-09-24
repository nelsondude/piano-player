"""Verify the installed engine against every final phrase-ending recording."""
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    engine=Path('/Applications/Piano Player.app/Contents/Resources/engine')
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('piano_player').glob('*.py')}
    assert all(hashlib.sha256((engine/'piano_player'/n).read_bytes()).hexdigest()==h for n,h in hashes.items())
    paths=[str(p.resolve()) for p in Path('renders/phrase-endings').glob('*-after.json')]
    code='''import json,sys
from pathlib import Path
from piano_player.composition import compose
rows=[]
for path in json.loads(sys.stdin.read()):
 p=json.loads(Path(path).read_text());m=p['meter'];reported='reported-piece' in path
 q=compose(p['seed'],len(p['bars']),tonic=p['tonic'] if reported else None,style=p['character'],coherence=p['coherence'],customization=p['customization'],blueprint='auto' if reported else p['blueprint'],mode=p['tonality']['policy'],meter=f"{m['numerator']}/{m['denominator']}")
 rows.append(dict(path=path,exact=p==q))
print(json.dumps(rows))'''
    result=subprocess.run([str(engine/'python/bin/python3.12'),'-c',code],input=json.dumps(paths),cwd=engine,text=True,capture_output=True,check=True)
    rows=json.loads(result.stdout)
    assert len(rows)==7 and all(r['exact'] for r in rows),rows
    Path('docs/audit/phrase-endings-install.json').write_text(json.dumps(dict(modules=len(hashes),source_sha256=hashes,scores=rows),indent=2))
    print(dict(modules=len(hashes),exact_installed_scores=len(rows)))

if __name__=='__main__':main()
