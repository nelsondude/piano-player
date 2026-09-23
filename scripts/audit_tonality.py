"""Inspect emitted tonal evidence independently of the composer's scale tables."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from piano_player.composition import compose
from piano_player.styles import STYLES
from piano_player.blueprints import BLUEPRINTS
from scripts.audit_blueprints import audit_piece

# Independently specified acceptance expectations, not imported implementation.
PALETTES = {'minor': {0,2,3,5,7,8,10,11}, 'major': {0,2,4,5,7,9,11},
            'dorian': {0,2,3,5,7,9,10}, 'mixolydian': {0,2,4,5,7,9,10}, 'lydian': {0,2,4,6,7,9,11}}


def inspect(piece):
    mode, tonic = piece['mode'], piece['tonic']
    notes = piece['notes']
    exposure = Counter()
    for n in notes:
        exposure[(n['pitch'] - tonic) % 12] += n['duration']
    def in_palette(note):
        relative = (note['pitch'] - tonic) % 12
        if relative in PALETTES[mode]:
            return True
        bar = piece['bars'][note['bar']]
        borrowed = {(pc - tonic) % 12 for pc in bar['harmonic_pitch_classes']}
        return bool(bar.get('harmonic_borrowed') and note['pitch'] % 12 in bar['harmonic_pitch_classes']
                    and relative in borrowed)
    third = 3 if mode in ('minor', 'dorian') else 4
    characteristic = {'minor': 8, 'major': 11, 'dorian': 9, 'mixolydian': 10, 'lydian': 6}[mode]
    opening = { (n['pitch']-tonic)%12 for n in notes if n['bar'] < 2 }
    last = len(piece['bars']) - 1
    roots = {'minor': 7, 'major': 7, 'dorian': 5, 'mixolydian': 10, 'lydian': 2}
    checks = {
        'emitted_palette': all(in_palette(note) for note in notes),
        'opening_establishes_tonic_quality': {0, third, 7} <= opening,
        'characteristic_colour_sounds': exposure[characteristic] > .1,
        'cadence_bass_sounds': all(any(n['bar'] == bar and n['role'] == 'bass'
            and (n['pitch']-tonic)%12 == pc for n in notes)
            for bar, pc in ((last-1, roots[mode]), (last, 0))),
        'melody_returns_home': any(n['role']=='resolution' and n['bar']==last
                                  and n['pitch']%12==tonic for n in notes),
    }
    return dict(passed=all(checks.values()), checks=checks,
                pitch_class_note_seconds=dict(sorted(exposure.items())))


def matrix():
    records=[]
    for mode in PALETTES:
        for style in STYLES:
            for blueprint in BLUEPRINTS:
                for meter in ('4/4','3/4','12/8'):
                    for seed,bars,amount in ((41,16,.5),(2401,48,.5),(42,49,0),(3,96,1)):
                        p=compose(seed,bars,style=style,mode=mode,blueprint=blueprint,meter=meter,
                                  customization=dict(pace=amount,texture=amount,touch=amount,expression=amount))
                        result=inspect(p)
                        safety=audit_piece(p)
                        records.append(dict(mode=mode,style=style,blueprint=blueprint,meter=meter,
                            seed=seed,bars=bars,controls=amount,tonal=result,structure=safety['checks'],
                            passed=result['passed'] and safety['passed']))
    distribution=Counter(compose(seed,16)['mode'] for seed in range(600))
    out=dict(cases=len(records),passed=all(r['passed'] for r in records),
             automatic_600_seed_distribution=dict(distribution),records=records)
    Path('docs/audit/tonality-scores.json').write_text(json.dumps(out,indent=2)+'\n')
    failed=[{k:v for k,v in r.items() if k not in ('structure','tonal')} |
             {'failures':[k for k,v in r['structure'].items() if not v]+[k for k,v in r['tonal']['checks'].items() if not v]}
            for r in records if not r['passed']]
    print(json.dumps(dict(cases=len(records),distribution=dict(distribution),failures=failed),indent=2))
    return out


def render():
    from piano_player.render import Renderer, DEFAULT_STATE
    from piano_player.cli import generate
    import soundfile as sf
    import numpy as np
    renderer=Renderer()
    state_hash=hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()
    rows=[]
    root=Path('renders/tonality')
    # Matched full pieces: all modes, every meter, both established and new forms.
    for mode in PALETTES:
        for style,blueprint,meter in (('flowing','developmental_arch','4/4'),
                                     ('reverie','ground','3/4'),
                                     ('lyrical','refrain','12/8')):
            directory=root/mode/style
            p,wav=generate(renderer,2401,48,directory,tonic=0,style=style,
                           blueprint=blueprint,meter=meter,mode=mode)
            report=json.loads(wav.with_suffix('.report.json').read_text())
            assert report['render']['state_sha256']==state_hash
            assert inspect(p)['passed'] and audit_piece(p)['passed']
            audio,sr=sf.read(wav,always_2d=True)
            excerpt_paths={}
            for part,start,end in (('opening',0,8),('middle',24,32),('ending',40,48)):
                a=round(p['bars'][start]['start']*sr)
                b=round(p['bars'][end]['start']*sr) if end<48 else len(audio)
                block=audio[a:b].copy()
                fade=min(round(.03*sr),len(block)//2)
                if start:block[:fade]*=np.linspace(0,1,fade)[:,None]
                if end<48:block[-fade:]*=np.linspace(1,0,fade)[:,None]
                path=directory/f'{part}.wav'
                sf.write(path,block,sr,subtype='FLOAT')
                excerpt_paths[part]=str(path)
            rows.append(dict(mode=mode,style=style,blueprint=blueprint,meter=meter,path=str(wav),
                sha256=hashlib.sha256(wav.read_bytes()).hexdigest(),report=report,tonal=inspect(p),excerpts=excerpt_paths))
            Path('docs/audit/tonality-renders.json').write_text(json.dumps(rows,indent=2)+'\n')
    assert hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()==state_hash
    print('PASS 12 full Noire renders',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--render',action='store_true')
    args=parser.parse_args()
    if args.render: render()
    else: raise SystemExit(0 if matrix()['passed'] else 1)
