"""Noire listening evidence: exact reported archive plus independent examples."""
import hashlib
import json
from pathlib import Path
from unittest.mock import patch
from piano_player.composition import compose
from piano_player.render import Renderer, DEFAULT_STATE, export_midi
from piano_player.validate import validate
from scripts.audit_blueprints import safety_checks, blueprint_checks
from scripts.verify_whole_piece_repetition import CASES


def main():
    archive=Path.home()/'Library/Application Support/Piano Player/Pieces/87dfcd15cb55815491f8c4a4.json'
    original=json.loads(archive.read_text())['piece']
    args=dict(tonic=original['tonic'],style=original['character'],coherence=original['coherence'],
              customization=original['customization'],meter='6/8',blueprint='auto',mode='mixolydian')
    with patch('piano_player.phrase_endings.vary_phrase_endings',side_effect=lambda p:p):
        reproduced=compose(original['seed'],len(original['bars']),**args)
    assert reproduced['notes']==original['notes'], 'Reported archive must reproduce exactly before the fix'
    pairs=[('reported-piece',original,compose(original['seed'],len(original['bars']),**args))]
    for name,style,form,mode,meter in CASES:
        args=dict(style=style,blueprint=form,mode=mode,meter=meter)
        with patch('piano_player.phrase_endings.vary_phrase_endings',side_effect=lambda p:p):
            before=compose(310,48,**args)
        pairs.append((name,before,compose(310,48,**args)))
    root=Path('renders/phrase-endings');root.mkdir(parents=True,exist_ok=True)
    renderer=Renderer();rows=[];cards=[]
    for name,before,after in pairs:
        for label,piece in [('before',before),('after',after)]:
            target=root/f'{name}-{label}'
            target.with_suffix('.json').write_text(json.dumps(piece,indent=2))
            export_midi(piece,target.with_suffix('.mid'))
            provenance=renderer.render(piece,target.with_suffix('.wav'))
            report=validate(piece,target.with_suffix('.wav'))
            checks=safety_checks(piece)|blueprint_checks(piece)
            assert report['passed'] and all(checks.values()),(name,label,report,checks)
            rows.append(dict(name=name,version=label,report=report,checks=checks,render=provenance))
            print(name,label,'PASS',flush=True)
        if name=='reported-piece':
            import soundfile as sf
            for label in ('before','after'):
                data,sr=sf.read(root/f'reported-piece-{label}.wav')
                sf.write(root/f'opening-{label}.wav',data[:sr*11],sr,subtype='PCM_24')
            cards.append('<section><h2>Quick comparison: opening 11 seconds</h2><p>Archived melody</p><audio controls preload="none" src="opening-before.wav"></audio><p>Revised melody</p><audio controls preload="none" src="opening-after.wav"></audio><p>Compare the melodic endings; the opening hook stays intact.</p></section>')
        guides=[]
        for d in after['phrase_endings']['decisions']:
            if d['technique']=='retain':continue
            t=after['bars'][d['start']]['start']
            guides.append(f'<li>{int(t)//60}:{int(t)%60:02d} · {d["phrase"]} · {d["technique"].replace("-"," ")}</li>')
        cards.append(f'<section><h2>{name}</h2><p>Before</p><audio controls preload="none" src="{name}-before.wav"></audio><p>Revised melodic endings</p><audio controls preload="none" src="{name}-after.wav"></audio><ul>'+''.join(guides)+'</ul></section>')
    (root/'listening.html').write_text('<!doctype html><meta charset="utf-8"><title>Melodic phrase endings</title><style>body{font:18px system-ui;max-width:850px;margin:40px auto;background:#181b23;color:#f5f1e8}section{padding:20px;margin:20px 0;background:#252a35}audio{width:100%}li{margin:8px 0}</style><h1>Melodic phrase endings</h1><p>The first Before is the exact archived PP-87dfcd15cb55815491f8c4a4. Compare its opening ten seconds with the revised version: same opening hook, changing melodic endings. The other examples check that the policy generalizes. Saved history is preserved; these are new comparisons.</p>'+''.join(cards))
    Path('docs/audit/phrase-endings-audio.json').write_text(json.dumps(dict(
        source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('piano_player').glob('*.py')},
        state_sha256=hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest(),rows=rows),indent=2))

if __name__=='__main__':main()
