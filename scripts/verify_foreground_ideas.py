"""Score and owned-instrument checkpoints for first-class right-hand ideas."""
import argparse
import hashlib
import json
from pathlib import Path

from piano_player.composition import compose
from piano_player.styles import STYLES
from scripts.audit_blueprints import safety_checks
from scripts.audit_melodic_vocabulary import foreground_clashes


def score_audit():
    records=[]
    for family in ('arpeggios','chords','pedal'):
        for style in STYLES:
            for meter in ('4/4','3/4','6/8','12/8'):
                for case, seed in enumerate((0,1,9,3,4,5)):
                    args=dict(style=style,meter=meter,
                        blueprint=('developmental_arch','refrain','ground')[case%3],
                        mode=('minor','major','dorian','mixolydian','lydian','minor')[case],
                        customization=dict(right_hand=family,texture=(0,.5,1)[case//2],
                                           pace=(0,1)[case%2],expression=(0,.5,1)[case//2]))
                    piece=compose(seed,(16,32,48)[case%3],**args)
                    failures=[k for k,v in safety_checks(piece).items() if not v]
                    if foreground_clashes(piece): failures.append('foreground_clashes')
                    records.append(dict(family=family,seed=seed,bars=len(piece['bars']),
                        **args,failures=failures,
                        foreground_notes=sum(n.get('foreground_family')==family for n in piece['notes'])))
    report=dict(cases=len(records),passed=all(not r['failures'] for r in records),records=records)
    Path('docs/audit/foreground-ideas-scores.json').write_text(json.dumps(report,indent=2)+'\n')
    print({'cases':len(records),'failures':[r for r in records if r['failures']]},flush=True)
    return report['passed']


def audio_audit():
    import soundfile as sf
    from piano_player.render import Renderer, export_midi
    from piano_player.validate import validate
    dest=Path('renders/right-hand-ideas');dest.mkdir(parents=True,exist_ok=True)
    jobs=(('arpeggios-waltz',9,'flowing','3/4','arpeggios'),
          ('arpeggios-spacious',0,'spacious','4/4','arpeggios'),
          ('arpeggios-rolling',11,'reverie','12/8','arpeggios'),
          ('voiced-chords',17,'lyrical','4/4','chords'),
          ('voiced-chords-lilting',11,'driving','6/8','chords'),
          ('held-top-note',3,'unfolding','4/4','pedal'))
    pieces=[(name,compose(seed,32,style=style,meter=meter,mode='major',
                        customization={'right_hand':family}))
            for name,seed,style,meter,family in jobs]
    print('Loading saved Kontakt Noire instrument',flush=True)
    renderer=Renderer();records=[]
    for name,piece in pieces:
        path=dest/(name+'.wav')
        path.with_suffix('.json').write_text(json.dumps(piece,indent=2)+'\n')
        export_midi(piece,path.with_suffix('.mid'))
        rendered=renderer.render(piece,path)
        report=validate(piece,path);report['render']=rendered
        path.with_suffix('.report.json').write_text(json.dumps(report,indent=2)+'\n')
        audio,rate=sf.read(path)
        sf.write(dest/(name+'-preview.wav'),audio[:int(rate*24)],rate)
        records.append(dict(name=name,path=str(path),passed=report['passed'],checks=report['checks'],
                            audio=report['audio'],render=rendered,
                            sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        Path('docs/audit/foreground-ideas-audio.json').write_text(json.dumps(records,indent=2)+'\n')
        print(name,report['passed'],[k for k,v in report['checks'].items() if not v],flush=True)
    return all(r['passed'] for r in records)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--audio',action='store_true')
    args=parser.parse_args()
    raise SystemExit(0 if (audio_audit() if args.audio else score_audit()) else 1)
