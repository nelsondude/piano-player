"""Phrase-crest score gates and paired owned-instrument comparisons."""
import argparse
import hashlib
import json
from pathlib import Path
from piano_player.composition import compose
from piano_player.styles import STYLES
from scripts.audit_blueprints import audit_piece
from scripts.audit_coordinated_variation import audit_piece as familiarity
from scripts.audit_voicing import support_clashes

ROOT=Path('renders/phrase-crest')

def sources():
    return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('piano_player').glob('*.py')}

def args_from_archive(p):
    return dict(seed=p['seed'],bars=len(p['bars']),tonic=p['tonic'],style=p['character'],
                mode=p['mode'],blueprint=p['blueprint'],coherence=p['coherence'],
                meter=f"{p['meter']['numerator']}/{p['meter']['denominator']}",customization=p['customization'])

def matrix():
    baseline=sources();rows=[]
    for si,style in enumerate(STYLES):
        for mi,mode in enumerate(('minor','major','dorian','mixolydian')):
            for ti,meter in enumerate(('4/4','3/4','12/8')):
                for bars,amount in ((16,0),(48,.5),(96,1)):
                    args=dict(seed=8230+si*12+mi*3+ti,bars=bars,style=style,mode=mode,meter=meter,
                              coherence=amount,customization={k:amount for k in ('texture','touch','expression','pace')})
                    p=compose(**args);report=audit_piece(p)
                    rows.append(dict(args=args,failed=[k for k,v in report['checks'].items() if not v],
                                     clashes=len(support_clashes(p)),familiarity=familiarity(p)['failures']))
        print('matrix',style,flush=True)
    report=dict(sources=baseline,unchanged=baseline==sources(),cases=len(rows),
                failures=[r for r in rows if r['failed'] or r['clashes'] or r['familiarity']])
    Path('docs/audit/phrase-crest-matrix.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['failures'],indent=2),flush=True)
    assert report['unchanged'] and not report['failures']

def render(revised_only=False):
    import pedalboard.midi_utils
    import numpy as np
    import soundfile as sf
    from piano_player.render import Renderer, DEFAULT_STATE
    from piano_player.validate import validate
    baseline=sources();state=hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()
    cases=[]
    for path in sorted(ROOT.glob('*-args.json')):
        args=json.loads(path.read_text());name=path.stem[:-5]
        cases.extend([(name+'-before',json.loads((ROOT/f'{name}-before.json').read_text()),None),
                      (name+'-after',compose(**args),args)])
    for path in sorted(ROOT.glob('*-archive.json')):
        p=json.loads(path.read_text());args=args_from_archive(p);name=path.stem[:-8]
        cases.extend([(name+'-archive',p,None),(name+'-after',compose(**args),args)])
    previous = json.loads(Path("docs/audit/phrase-crest-audio.json").read_text())["records"] if revised_only else []
    if revised_only:
        cases = [case for case in cases if case[2] is not None]
    renderer=Renderer();rows=[r for r in previous if r["args"] is None]
    for name,p,args in cases:
        score=ROOT/f'{name}.json';score.write_text(json.dumps(p))
        wav=ROOT/f'{name}.wav';provenance=renderer.render(p,wav);checks=validate(p,wav)
        boundary=next(i for i,b in enumerate(p['bars']) if b['section']=='release')
        start=p['bars'][max(0,boundary-6)]['start'];end=p['bars'][min(len(p['bars'])-1,boundary+5)]['end']
        samples,sr=sf.read(wav,always_2d=True,dtype='float32');clip=samples[round(start*sr):round(end*sr)].copy()
        fade=min(round(.025*sr),len(clip)//2);clip[:fade]*=np.linspace(0,1,fade)[:,None];clip[-fade:]*=np.linspace(1,0,fade)[:,None]
        excerpt=ROOT/f'{name}-transition.wav';sf.write(excerpt,clip,sr,subtype='FLOAT')
        rows.append(dict(name=name,args=args,score=str(score.resolve()),checks=checks,
                         clashes=len(support_clashes(p)),familiarity=familiarity(p)['failures'],
                         render=provenance,excerpt=str(excerpt.resolve())))
        Path('docs/audit/phrase-crest-audio.json').write_text(json.dumps(dict(sources=baseline,state_sha256=state,records=rows),indent=2)+'\n')
        print(name,checks['passed'],'clashes',rows[-1]['clashes'],flush=True)
        assert checks['passed']
        if args:assert not rows[-1]['clashes'] and not rows[-1]['familiarity']
    assert baseline==sources() and hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()==state

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--render',action='store_true');parser.add_argument('--revised-only',action='store_true');args=parser.parse_args()
    render(args.revised_only) if args.render else matrix()
