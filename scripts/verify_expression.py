"""Percentage, score-safety and real Noire acceptance for the Expression upgrade."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from piano_player.composition import compose
from piano_player.styles import STYLES
from piano_player.blueprints import BLUEPRINTS
from scripts.audit_blueprints import audit_piece


def measurements(p):
    width = p['meter']['numerator'] * 4 // p['meter']['denominator']
    groups = {}
    for i, b in enumerate(p['bars']):
        groups.setdefault(b['phrase'], []).append(i)
    t = np.array([x['bpm'] for x in p['tempo_map']])
    rows=[]
    for name, ids in groups.items():
        first,last=ids[0],ids[-1]
        section=p['bars'][last]['section']
        important=section=='coda' or ((last==len(p['bars'])-1 or p['bars'][last+1]['section']!=section) and section!='apex')
        span=t[first*width:(last+1)*width]
        lead=[n['velocity'] for n in p['notes'] if n['bar'] in ids and n['role']=='motif']
        rows.append(dict(phrase=name, important=important, slowdown_percent=float(100*(1-span[-1]/max(span))),
                         lead_velocity_span_percent=float(100*(max(lead)-min(lead))/max(lead)) if lead else None))
    bar_tempo=[width*60/(b['end']-b['start']) for b in p['bars']]
    ordinary = [r['slowdown_percent'] for r in rows if not r['important']]
    return dict(ordinary_slowdown_median_percent=float(np.median(ordinary)) if ordinary else None,
                all_phrase_slowdown_median_percent=float(np.median([r['slowdown_percent'] for r in rows])),
                important_slowdown_median_percent=float(np.median([r['slowdown_percent'] for r in rows if r['important']])),
                bar_tempo_p90_over_p10_percent=float(100*(np.percentile(bar_tempo,90)/np.percentile(bar_tempo,10)-1)),
                phrases=rows)


def matrix():
    records=[]
    for seed,bars in ((41,16),(2401,48),(3,96)):
        for blueprint in BLUEPRINTS:
            for style in STYLES:
                for meter in ('4/4','3/4','12/8'):
                    trio=[]
                    signatures=[]
                    for expression in (0,.5,1):
                        p=compose(seed,bars,style=style,blueprint=blueprint,meter=meter,customization={'expression':expression})
                        audit=audit_piece(p)
                        assert audit['passed'], (seed,bars,style,blueprint,meter,expression,audit)
                        m=measurements(p)
                        signatures.append([(n['pitch'],n['beat'],n['role']) for n in p['notes']])
                        trio.append(m['all_phrase_slowdown_median_percent'])
                        records.append(dict(seed=seed,bars=bars,blueprint=blueprint,style=style,meter=meter,
                                            expression=expression,**m))
                    assert signatures[0]==signatures[1]==signatures[2]
                    assert trio[0]<trio[1]<trio[2],trio
    # Explicitly test controls at both extremes and odd form lengths.
    extremes=0
    for style in STYLES:
        for blueprint in BLUEPRINTS:
            for meter in ('4/4','3/4','12/8'):
                for expression in (0,1):
                    for other in (0,1):
                        p=compose(42,49,style=style,blueprint=blueprint,meter=meter,
                            customization=dict(expression=expression,pace=other,texture=other,touch=other))
                        audit=audit_piece(p)
                        assert audit['passed'], (style,blueprint,meter,expression,other,audit)
                        extremes+=1
    out=dict(matrix_cases=len(records),extreme_cases=extremes,records=records)
    Path('docs/audit/expression-upgrade.json').write_text(json.dumps(out,indent=2)+'\n')
    print(f'PASS {len(records)} percentage/identity/safety cases + {extremes} extreme-control cases',flush=True)
    return out


def render():
    from piano_player.render import Renderer,DEFAULT_STATE
    from piano_player.cli import generate
    from piano_player.validate import validate
    root=Path('renders/expression-upgrade')
    root.mkdir(parents=True,exist_ok=True)
    renderer=Renderer()
    state_hash=hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()
    records=[]
    cases=[(s,m) for s in ('flowing','reverie') for m in ('4/4','3/4','12/8')]
    cases += [(s,'4/4') for s in ('driving','lyrical','spacious','unfolding')]
    for style,meter in cases:
        for expression in (0,.5,1):
            directory=root/style/meter.replace('/','-')/str(expression)
            p,wav=generate(renderer,2401,48,directory,style=style,meter=meter,
                           customization={'expression':expression})
            report=validate(p,wav)
            assert report['passed'],report['checks']
            stored=json.loads(wav.with_suffix('.report.json').read_text())
            assert stored['render']['state_sha256']==state_hash
            audio,sr=sf.read(wav,always_2d=True)
            levels={}
            for section in ('question','apex','changed_return'):
                blocks=[audio[round(b['start']*sr):round(b['end']*sr)] for b in p['bars'] if b['section']==section]
                levels[section]=float(10*np.log10(max(1e-12,np.mean(np.concatenate(blocks)**2))))
            records.append(dict(style=style,meter=meter,expression=expression,path=str(wav),
                sha256=hashlib.sha256(wav.read_bytes()).hexdigest(),render=stored['render'],
                checks=report['checks'],section_rms_db=levels,climax_above_opening_db=levels['apex']-levels['question'],
                **measurements(p)))
            # Full-level matched excerpts; no per-file loudness normalization.
            for part,first,last in (('phrase',0,4),('crest',32,38),('return',38,44),('ending',44,48)):
                start=round(p['bars'][first]['start']*sr)
                end=round(p['bars'][last]['start']*sr) if last<48 else len(audio)
                block=audio[start:end].copy()
                fade=min(round(.02*sr),len(block)//2)
                if first:block[:fade]*=np.linspace(0,1,fade)[:,None]
                if last<48:block[-fade:]*=np.linspace(1,0,fade)[:,None]
                sf.write(directory/f'{part}.wav',block,sr,subtype='FLOAT')
            Path('docs/audit/expression-audio.json').write_text(json.dumps(records,indent=2)+'\n')
    assert hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()==state_hash
    assert len(records)==30
    print('PASS 30 fresh full Kontakt Noire renders',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audio',action='store_true')
    args=parser.parse_args()
    matrix()
    if args.audio:render()
