"""Installed-source and exact rendered-score parity for the combined revision."""
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    engine=Path('/Applications/Piano Player.app/Contents/Resources/engine')
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('piano_player').glob('*.py')}
    assert all(hashlib.sha256((engine/'piano_player'/name).read_bytes()).hexdigest()==digest for name,digest in hashes.items())
    jobs=[dict(path=r['score'],args=r['args']) for r in json.loads(Path('docs/audit/phrase-crest-audio.json').read_text())['records'] if r['args']]
    for name,seed,style in (('arpeggios',11,'flowing'),('hybrid',32,'lyrical'),('chord-melody',39,'flowing'),('chromatic',5,'lyrical')):
        jobs.append(dict(path=str(Path(f'renders/melodic-vocabulary/{name}-after.json').resolve()),
                         args=dict(seed=seed,bars=32,style=style,meter='4/4',mode='minor')))
    code='''
import json,sys
from pathlib import Path
from piano_player.composition import compose
print(json.dumps([dict(path=j['path'],identical=json.loads(json.dumps(compose(**j['args'])))==json.loads(Path(j['path']).read_text())) for j in json.loads(sys.stdin.read())]))
'''
    result=subprocess.run([str(engine/'python/bin/python3.12'),'-c',code],input=json.dumps(jobs),cwd=engine,text=True,capture_output=True,check=True)
    rows=json.loads(result.stdout)
    Path('docs/audit/phrase-crest-install.json').write_text(json.dumps(dict(modules=hashes,scores=rows),indent=2)+'\n')
    assert all(r['identical'] for r in rows),[r for r in rows if not r['identical']]
    print(len(hashes),'modules match;',len(rows),'rendered scores reproduce exactly')

if __name__=='__main__':main()
