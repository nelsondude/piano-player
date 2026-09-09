"""Reproducible session, score and real Noire transition evidence."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from unittest.mock import Mock

from piano_player.composition import compose
from piano_player.desktop import DesktopEngine
from piano_player.journey import palette
from piano_player.validate import meter_checks
from scripts.audit_blueprints import audit_piece


def engine():
    e=DesktopEngine.__new__(DesktopEngine)
    e.compose=compose
    e.diagnose=Mock()
    return e


def chain(seed,meter,count,controls=.5):
    e=engine()
    previous=planner=None
    for i in range(count):
        settings=('auto',.7,dict(pace=controls,texture=controls,touch=controls,expression=controls),meter,'auto','smooth')
        p,planner,_,_=e._piece(settings,seed+i,planner,i,previous)
        yield p
        previous=p


def matrix():
    rows=[]
    for meter in ('4/4','3/4','12/8'):
        for seed in (1,41,2401):
            for controls in (0,.5,1):
                previous=None
                for p in chain(seed,meter,12,controls):
                    checks=audit_piece(p)['checks'] | meter_checks(p)
                    if previous:
                        checks['related_palettes']=len(palette(p['tonic'],p['mode'])&palette(previous['tonic'],previous['mode']))>=6
                        checks['keys_release_before_next']=max(n['start']+n['duration'] for n in previous['notes'])<=previous['duration']+p['journey']['gap_before_seconds']
                    rows.append(dict(seed=p['seed'],mode=p['mode'],tonic=p['tonic'],style=p['character'],
                        meter=meter,controls=controls,checks=checks,journey=p['journey'],passed=all(checks.values())))
                    previous=p
    out=dict(cases=len(rows),passed=all(x['passed'] for x in rows),rows=rows)
    Path('docs/audit/journey-scores.json').write_text(json.dumps(out,indent=2)+'\n')
    failures=[(r['seed'],r['meter'],r['controls'],[k for k,v in r['checks'].items() if not v]) for r in rows if not r['passed']]
    print('Cases:',len(rows),'Failures:',failures,flush=True)
    return out['passed']


def boundary(previous,following):
    """Exact last four bars plus first eight bars; preserve the live natural tail."""
    first=previous['bars'][-4]['start']
    gap=following['journey']['gap_before_seconds']
    join=previous['duration']-first+gap
    ending=following['bars'][8]['start']
    piece=dict(duration=join+ending,notes=[],pedals=[])
    for source,begin,end,offset in ((previous,first,previous['duration'],0),(following,0,ending,join)):
        for n in source['notes']:
            if n['start']+n['duration']<=begin or n['start']>=end:continue
            new=dict(n)
            new['start']=max(0,n['start']-begin)+offset
            new['duration']=min(end,n['start']+n['duration'])-max(begin,n['start'])
            piece['notes'].append(new)
        state=next((p['value'] for p in reversed(source['pedals']) if p['time']<begin),0)
        piece['pedals'].append(dict(time=offset,value=state))
        piece['pedals'] += [dict(time=p['time']-begin+offset,value=p['value']) for p in source['pedals'] if begin<=p['time']<=end]
    piece['pedals'].append(dict(time=piece['duration'],value=0))
    return piece,join


def render():
    import soundfile as sf
    import numpy as np
    from piano_player.render import Renderer,DEFAULT_STATE,export_midi
    from piano_player.validate import validate
    renderer=Renderer()
    root=Path('renders/journey');root.mkdir(parents=True,exist_ok=True)
    state=hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()
    rows=[]
    for meter in ('4/4','3/4','12/8'):
        previous=None
        for i,p in enumerate(chain(2401,meter,4)):
            path=root/f'{meter.replace("/","-")}-{i}.wav'
            path.with_suffix('.json').write_text(json.dumps(p,indent=2))
            export_midi(p,path.with_suffix('.mid'))
            provenance=renderer.render(p,path)
            report=validate(p,path)
            assert report['passed'],[k for k,v in report['checks'].items() if not v]
            assert provenance['state_sha256']==state
            row=dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                     mode=p['mode'],tonic=p['tonic'],style=p['character'],meter=meter,journey=p['journey'],report=report,render=provenance)
            if previous:
                joint,at=boundary(previous,p)
                transition=root/f'{meter.replace("/","-")}-transition-{i}.wav'
                provenance=renderer.render(joint,transition)
                audio,sr=sf.read(transition,always_2d=True)
                assert np.isfinite(audio).all() and np.max(np.abs(audio))<.95
                rms=float(np.sqrt(np.mean(audio[round(at*sr):round((at+3)*sr)]**2)))
                assert rms>1e-5
                row['transition']=dict(path=str(transition),sha256=hashlib.sha256(transition.read_bytes()).hexdigest(),
                    next_opening_seconds=at,opening_rms=rms,peak=float(np.max(np.abs(audio))),render=provenance)
            rows.append(row)
            Path('docs/audit/journey-renders.json').write_text(json.dumps(rows,indent=2)+'\n')
            previous=p
            print('Rendered',meter,i,p['mode'],flush=True)
    assert hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()==state
    print('PASS 12 full pieces and 9 continuous-instrument transition renders',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--render',action='store_true');args=parser.parse_args()
    if args.render:render()
    else:raise SystemExit(0 if matrix() else 1)
