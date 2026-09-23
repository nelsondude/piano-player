"""Reproduce the modal plan and emitted-score matrices without loading audio."""
from itertools import product
import json
from pathlib import Path
from piano_player._composition_pipeline import CompositionRequest, resolve_composition
from piano_player.composition import compose
from piano_player.voicing import conflicting_support
from scripts.audit_blueprints import blueprint_checks, safety_checks

STYLES=('lyrical','flowing','driving','spacious','unfolding','reverie')


def main():
    rows=[]
    cases=product(((41,16),(310,48),(3,96)),STYLES,
                  ('developmental_arch','refrain','ground'),('4/4','3/4','6/8','12/8'))
    for (seed,bars),style,form,meter in cases:
        piece=compose(seed,bars,style=style,mode='lydian',meter=meter,blueprint=form)
        checks=safety_checks(piece)|blueprint_checks(piece)|{'no_support_clash':not conflicting_support(piece)}
        rows.append(dict(seed=seed,bars=bars,style=style,blueprint=form,meter=meter,
                         failures=[name for name,passed in checks.items() if not passed]))
    Path('docs/audit/musical-extensions-scores.json').write_text(json.dumps(rows,indent=2))
    errors=[];count=0
    cases=product((16,17,24,32,48,64,96,99),STYLES,('developmental_arch','refrain'),
                  ('question','rocking','descending','hovering'),(3,41,83,310))
    for bars,style,form,behavior,seed in cases:
        count+=1
        try:
            resolve_composition(CompositionRequest(seed=seed,bars=bars,style=style,
                mode='lydian',blueprint=form,harmonic_behavior=behavior))
        except Exception as error:
            errors.append((bars,style,form,behavior,seed,str(error)))
    Path('docs/audit/musical-extensions-plans.json').write_text(json.dumps(dict(cases=count,errors=errors),indent=2))
    failures=[row for row in rows if row['failures']]
    print(json.dumps(dict(score_cases=len(rows),score_failures=failures,plan_cases=count,plan_errors=errors)))
    if failures or errors:
        raise SystemExit(1)


if __name__=='__main__':main()
