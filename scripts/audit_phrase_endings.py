"""Check melodic-tail changes across styles/forms/modes/meters, against baseline."""
from collections import Counter
from itertools import product, groupby
import json
from pathlib import Path
from unittest.mock import patch
from piano_player.composition import compose
from piano_player.voicing import conflicting_support
from scripts.audit_blueprints import safety_checks, blueprint_checks


def heads_and_goals(p):
    result=[]
    for phrase,g in groupby(enumerate(p['bars']),key=lambda x:x[1]['phrase']):
        ids=[i for i,_ in g];ns=[n for n in p['notes'] if n['bar'] in ids and n['role']=='motif']
        if ns:
            last=p['bars'][ids[-1]]
            protected=last['section'] not in ('question','opening_out','development') or last['cadence']!='continue' or last.get('crest_window')
            result.append((phrase,tuple((n['pitch'],n['beat']) for n in ns[:p['theme']['hook_length']]),
                           ns[-1]['pitch'] if protected else None))
    return result


def main():
    rows=[];techniques=Counter();styles=Counter();sections=Counter()
    for mode,style,form,meter,(seed,bars) in product(
        ('minor','major','dorian','mixolydian','lydian'),
        ('lyrical','flowing','spacious','driving','unfolding','reverie'),
        ('developmental_arch','refrain','ground'),('4/4','3/4','6/8','12/8'),((41,17),(310,48))):
        args=dict(mode=mode,style=style,blueprint=form,meter=meter)
        with patch('piano_player.phrase_endings.vary_phrase_endings',side_effect=lambda p:p):
            before=compose(seed,bars,**args)
        after=compose(seed,bars,**args)
        base=safety_checks(before)|blueprint_checks(before)
        checks=safety_checks(after)|blueprint_checks(after)|{'no_support_conflict':not conflicting_support(after),
                 'heads_and_cadential_goals':heads_and_goals(before)==heads_and_goals(after)}
        changed=[d for d in after['phrase_endings']['decisions'] if d['technique']!='retain']
        techniques.update(d['technique'] for d in changed);sections.update(d['section'] for d in changed)
        styles[style]+=len(changed)
        failed=[k for k,v in checks.items() if not v]
        old=[k for k,v in base.items() if not v]
        rows.append(dict(mode=mode,style=style,form=form,meter=meter,seed=seed,bars=bars,
                         changed=len(changed),failures=failed,baseline_failures=old,
                         regressions=[k for k in failed if k not in old]))
    report=dict(cases=len(rows),techniques=dict(techniques),styles=dict(styles),sections=dict(sections),rows=rows)
    Path('docs/audit/phrase-endings-scores.json').write_text(json.dumps(report,indent=2))
    regressions=[r for r in rows if r['regressions']]
    print(json.dumps(dict(cases=len(rows),techniques=dict(techniques),styles=dict(styles),regressions=regressions)))
    assert not regressions

if __name__=='__main__':main()
