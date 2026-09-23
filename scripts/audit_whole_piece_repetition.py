"""Cross-mode coverage, safety and audible-score changes for repetition policy."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch
from piano_player.composition import compose
from scripts.audit_blueprints import safety_checks, blueprint_checks
from piano_player.voicing import conflicting_support


def main():
    rows=[]; techniques=Counter(); sections=Counter()
    for mode,style,form,meter,(seed,bars) in product(
            ('minor','major','dorian','mixolydian','lydian'),
            ('lyrical','flowing','spacious','driving','unfolding','reverie'),
            ('developmental_arch','refrain','ground'),('4/4','3/4','6/8','12/8'),((41,17),(310,48))):
        p=compose(seed,bars,mode=mode,style=style,blueprint=form,meter=meter)
        decisions=p['repetition']['decisions']
        checks=safety_checks(p)|blueprint_checks(p)|{'no_support_conflict':not conflicting_support(p),
            'complete_repetition_coverage':[i for d in decisions for i in range(d['start'],d['start']+d['length'])]==list(range(bars))}
        changed=[d for d in decisions if d['changed_notes']]
        techniques.update(d['technique'] for d in changed);sections.update(d['section'] for d in changed)
        failed=[k for k,v in checks.items() if not v]
        baseline_failures=[]
        if failed:
            with patch('piano_player.repetition_texture.vary_repeated_texture', side_effect=lambda p:p):
                baseline=compose(seed,bars,mode=mode,style=style,blueprint=form,meter=meter)
            base_checks=safety_checks(baseline)|blueprint_checks(baseline)
            baseline_failures=[k for k,v in base_checks.items() if not v]
        rows.append(dict(mode=mode,style=style,form=form,meter=meter,seed=seed,bars=bars,
                         changes=len(changed),failures=failed,baseline_failures=baseline_failures,
                         regressions=[k for k in failed if k not in baseline_failures]))
    report=dict(cases=len(rows),techniques=dict(techniques),sections=dict(sections),rows=rows)
    Path('docs/audit/whole-piece-repetition-scores.json').write_text(json.dumps(report,indent=2))
    failures=[r for r in rows if r['failures']]
    print(json.dumps(dict(cases=len(rows),techniques=dict(techniques),sections=dict(sections),failures=failures)))
    assert not any(r['regressions'] for r in rows)

if __name__=='__main__':main()
