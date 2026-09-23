"""Cross-character score audit and owned-Noire examples for arpeggio vocabulary."""
import argparse
import json
from pathlib import Path
from piano_player.composition import compose
from piano_player.foreground import ARP_SHAPES
from piano_player.styles import STYLES
from scripts.audit_blueprints import safety_checks
from scripts.audit_melodic_vocabulary import foreground_clashes


def scores():
    rows=[]
    for shape in ARP_SHAPES:
        for style in STYLES:
            for meter in ('4/4','3/4','6/8','12/8'):
                for case,seed in enumerate((0,9,17)):
                    p=compose(seed,(16,32,48)[case],style=style,meter=meter,
                        mode=('major','dorian','minor')[case],
                        blueprint=('developmental_arch','refrain','ground')[case],
                        customization={'right_hand':'arpeggios','arpeggio_shape':shape,
                                       'texture':(0,.5,1)[case],'pace':(0,.5,1)[case]})
                    failures=[k for k,v in safety_checks(p).items() if not v]
                    if foreground_clashes(p): failures.append('foreground_clashes')
                    rows.append(dict(shape=shape,style=style,meter=meter,seed=seed,
                                     idea=p['theme']['foreground_idea'],failures=failures))
    report=dict(cases=len(rows),passed=all(not r['failures'] for r in rows),records=rows)
    Path('docs/audit/arpeggio-patterns-scores.json').write_text(json.dumps(report,indent=2)+'\n')
    print({'cases':len(rows),'failures':[r for r in rows if r['failures']]},flush=True)
    return report['passed']


def audio():
    import soundfile as sf
    from piano_player.render import Renderer,export_midi
    from piano_player.validate import validate
    jobs=(('rising','rising',0,'flowing','3/4'),('falling','falling',9,'spacious','4/4'),
          ('rolling-up','rolling',8,'reverie','12/8'),('rolling-down','rolling',0,'flowing','3/4'),
          ('pinky','anchored',0,'lyrical','3/4'),('held-top','anchored',9,'spacious','4/4'),
          ('expanding','expanding',0,'unfolding','6/8'),('irregular','irregular',17,'driving','4/4'))
    dest=Path('renders/arpeggio-patterns');dest.mkdir(exist_ok=True,parents=True)
    renderer=Renderer();reports=[]
    for name,shape,seed,style,meter in jobs:
        p=compose(seed,32,style=style,meter=meter,mode='major',
            customization={'right_hand':'arpeggios','arpeggio_shape':shape})
        path=dest/(name+'.wav')
        path.with_suffix('.json').write_text(json.dumps(p,indent=2)+'\n')
        export_midi(p,path.with_suffix('.mid'))
        renderer.render(p,path)
        report=validate(p,path)
        path.with_suffix('.report.json').write_text(json.dumps(report,indent=2)+'\n')
        samples,rate=sf.read(path)
        sf.write(dest/(name+'-preview.wav'),samples[:rate*24],rate)
        reports.append(dict(name=name,shape=shape,seed=seed,idea=p['theme']['foreground_idea'],report=report))
        Path('docs/audit/arpeggio-patterns-audio.json').write_text(json.dumps(reports,indent=2)+'\n')
        print(name,report['passed'],[k for k,v in report['checks'].items() if not v],flush=True)
    return all(r['report']['passed'] for r in reports)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--audio',action='store_true')
    args=parser.parse_args()
    raise SystemExit(0 if (audio() if args.audio else scores()) else 1)
