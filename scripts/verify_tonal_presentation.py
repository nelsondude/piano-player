"""Tonal statement regression and exact feedback comparison through owned Noire."""
import argparse
from collections import Counter
import json
from pathlib import Path
from piano_player.composition import compose
from piano_player.styles import STYLES
from piano_player.tonality import SCALES
from piano_player.harmonic_behavior import BEHAVIORS, recipe
from scripts.audit_blueprints import safety_checks
from scripts.audit_tonality import inspect
from scripts.audit_melodic_vocabulary import foreground_clashes

REFERENCE='PP-dbdd55a63b4ea6627c17a8e6'


def scores():
    rows=[]
    for mi,mode in enumerate(SCALES):
        for bi,behavior in enumerate(BEHAVIORS):
            for si,style in enumerate(STYLES):
                for ti,meter in enumerate(('4/4','3/4','6/8','12/8')):
                    family=('arpeggios','chords','melody','pedal')[(mi+si+ti)%4]
                    p=compose(1872011973 if bi==0 else 43+bi,96 if ti%2 else 48,
                        style=style,mode=mode,meter=meter,blueprint='refrain',harmonic_behavior=behavior,
                        customization={'right_hand':family,'texture':(0,.5,1)[si%3]})
                    checks=safety_checks(p)|inspect(p)['checks']
                    checks['foreground_clashes']=not foreground_clashes(p)
                    statements=[b for b in p['bars'] if b['harmonic_role']=='departure']
                    expected=(0,3) if mode=='minor' else recipe(mode,behavior,'departure')[:2]
                    checks['tonal_statement']=bool(statements) and {b['root'] for b in statements}=={(p['tonic']+SCALES[mode][d])%12 for d in expected}
                    diagnostics=[k for k,v in checks.items() if not v]
                    baseline=[]
                    if diagnostics:
                        from unittest.mock import patch
                        def previous(m,b):
                            d=recipe(m,b,'departure');return(d[0],d[0],d[1],d[1])
                        with patch('piano_player.harmony.presentation',previous):
                            old=compose(1872011973 if bi==0 else 43+bi,96 if ti%2 else 48,
                                style=style,mode=mode,meter=meter,blueprint='refrain',harmonic_behavior=behavior,
                                customization={'right_hand':family,'texture':(0,.5,1)[si%3]})
                        old_checks=safety_checks(old)|inspect(old)['checks']
                        old_checks['foreground_clashes']=not foreground_clashes(old)
                        baseline=[k for k,v in old_checks.items() if not v]
                    rows.append(dict(mode=mode,behavior=behavior,style=style,meter=meter,
                        family=family,diagnostics=diagnostics,baseline_diagnostics=baseline,
                        failures=[k for k in diagnostics if k not in baseline]))
    report=dict(cases=len(rows),passed=all(not r['failures'] for r in rows),records=rows)
    Path('docs/audit/tonal-presentation-scores.json').write_text(json.dumps(report,indent=2)+'\n')
    print({'cases':len(rows),'failures':[r for r in rows if r['failures']]},flush=True)
    return report['passed']


def audio():
    import soundfile as sf
    from piano_player.render import Renderer,export_midi
    from piano_player.validate import validate
    archive=Path.home()/'Library/Application Support/Piano Player/Pieces/dbdd55a63b4ea6627c17a8e6.json'
    old=json.loads(archive.read_text())['piece']
    from unittest.mock import patch
    from piano_player.harmonic_behavior import recipe
    def regenerate():
        return compose(old['seed'],len(old['bars']),tonic=old['tonic'],style=old['character'],
            mode=old['mode'],meter='12/8',blueprint=old['blueprint'],coherence=1,customization=old['customization'])
    def previous_presentation(mode,behavior):
        degrees=recipe(mode,behavior,'departure')
        return (degrees[0],degrees[0],degrees[1],degrees[1])
    # Isolate the planning change while keeping the current arpeggio engine.
    with patch('piano_player.harmony.presentation',previous_presentation):
        before=regenerate()
    fixed=regenerate()
    dest=Path('renders/tonal-presentation');dest.mkdir(exist_ok=True,parents=True)
    renderer=Renderer();rows=[]
    for name,p in (('archived',old),('before',before),('fixed',fixed)):
        path=dest/(name+'.wav');path.with_suffix('.json').write_text(json.dumps(p,indent=2)+'\n')
        export_midi(p,path.with_suffix('.mid'));renderer.render(p,path)
        report=validate(p,path)
        samples,rate=sf.read(path)
        start=round(p['bars'][28]['start']*rate);end=round(p['bars'][44]['start']*rate)
        sf.write(dest/(name+'-passage.wav'),samples[start:end],rate)
        rows.append(dict(name=name,reference=REFERENCE,feedback_seconds=61.858,
            chords=dict(Counter(b['chord'] for b in p['bars'])),report=report))
        print(name,report['passed'],[k for k,v in report['checks'].items() if not v],flush=True)
    Path('docs/audit/tonal-presentation-audio.json').write_text(json.dumps(rows,indent=2)+'\n')
    return rows[-1]['report']['passed']

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--audio',action='store_true');args=parser.parse_args()
    raise SystemExit(0 if (audio() if args.audio else scores()) else 1)
