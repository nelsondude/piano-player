"""Audit sounded foreground, rather than counting selected recipe labels."""
import json
from collections import Counter
from pathlib import Path

from piano_player.composition import compose
from piano_player.voicing import sustained_ends
from scripts.audit_blueprints import safety_checks
from scripts.audit_voicing import support_clashes


def foreground_clashes(piece):
    notes=piece['notes'];ends=sustained_ends(piece)
    pairs=set()
    for i,n in enumerate(notes):
        if n['role']!='melodic-figure':continue
        for j,m in enumerate(notes):
            if m['role'] not in ('motif','resolution','appoggiatura','melodic-figure'):continue
            if abs(n['pitch']-m['pitch'])==1 and min(ends[i],ends[j])-max(n['start'],m['start'])>=.12:
                pairs.add(tuple(sorted((i,j))))
    return sorted(pairs)


def main():
    records=[];seen=Counter()
    for seed in range(24):
        for style in ('flowing','lyrical','driving','reverie','spacious','unfolding'):
            meter=('4/4','3/4','12/8')[seed%3]
            form=('developmental_arch','refrain','ground')[seed//3%3]
            mode=('minor','major','dorian','mixolydian')[seed%4]
            p=compose(seed,32,style=style,meter=meter,blueprint=form,mode=mode,
                      customization={'texture':(0,.5,1)[seed//4%3]})
            emitted=Counter(n['melodic_gesture'] for n in p['notes'] if 'melodic_gesture' in n)
            seen.update(emitted)
            failures=[k for k,v in safety_checks(p).items() if not v]
            records.append(dict(seed=seed,style=style,meter=meter,blueprint=form,mode=mode,
                emitted=dict(emitted),safety_failures=failures,
                support_clashes=len(support_clashes(p)),foreground_clashes=len(foreground_clashes(p))))
    bad=[r for r in records if r['safety_failures'] or r['support_clashes'] or r['foreground_clashes']]
    report=dict(cases=len(records),passed=not bad,emitted=dict(seen),failures=bad,records=records)
    Path('docs/audit/melodic-vocabulary-scores.json').write_text(json.dumps(report,indent=2))
    print({k:v for k,v in report.items() if k!='records'})
    if bad:raise SystemExit(1)


if __name__=='__main__':main()
