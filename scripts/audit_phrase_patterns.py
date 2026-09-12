"""Measure sounded phrase variety and independently check final score safety."""
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import median

from piano_player.composition import compose
from piano_player.patterns import PATTERNS
from piano_player.styles import STYLES
from scripts.audit_blueprints import safety_checks, blueprint_checks
from scripts.audit_theme_identity import audit_piece as theme_audit
from scripts.audit_coordinated_variation import audit_piece as familiarity_audit
from scripts.audit_voicing import support_clashes


def phrase_metrics(piece):
    width=piece['meter']['numerator']*4/piece['meter']['denominator']
    phrase=piece['bars'][0]['phrase']
    bars={i for i,b in enumerate(piece['bars']) if b['phrase']==phrase}
    notes=[n for n in piece['notes'] if n['bar'] in bars]
    support=[n for n in notes if n['role'].startswith(('accompaniment','flowing-pulse'))]
    onsets=sorted({n['beat'] for n in notes})
    # Include the complete phrase, but report attacks rather than pretending
    # a held note/pedal tail is silence. These gaps are not acoustic dropouts.
    gaps=[b-a for a,b in zip(onsets,onsets[1:])]
    support_onsets=sorted({n['beat'] for n in support})
    groups=[]
    for beat in support_onsets:
        pitches=sorted(n['pitch'] for n in support if n['beat']==beat)
        groups.append((round(beat,4),tuple(p-pitches[0] for p in pitches),pitches[-1]))
    topology=[(b,chord,0 if i==0 else (1 if top>groups[i-1][2] else -1 if top<groups[i-1][2] else 0))
              for i,(b,chord,top) in enumerate(groups)]
    lead=[n for n in notes if n['role']=='motif']
    return dict(support_attacks=len(support_onsets),support_notes=len(support),
        support_attacks_per_bar=len(support_onsets)/len(bars),
        max_attack_gap_beats=max(gaps,default=0),
        long_attack_gaps=sum(gap>=width*.5 for gap in gaps),
        chord_attacks=sum(len(chord)>1 for _,chord,_ in groups),
        topology_sha256=hashlib.sha256(repr(topology).encode()).hexdigest(),
        lead_rhythm=tuple(round(n['beat']/width,4) for n in lead))


def main():
    records=[]
    sounded=Counter()
    for style in STYLES:
        for seed in range(60):
            p=compose(9400+seed,48,style=style,meter=('4/4','3/4','12/8')[seed%3],
                      mode=('minor','major','dorian','mixolydian')[seed%4],
                      blueprint=('developmental_arch','refrain','ground')[seed//3%3])
            safety=safety_checks(p) | blueprint_checks(p)
            clashes=support_clashes(p)
            # This historical phrase checker assumes 4/4 for its landing test.
            theme=theme_audit(p) if p['meter']['numerator']==4 and p['blueprint']=='developmental_arch' else None
            familiarity=familiarity_audit(p)
            sounded.update(set(n.get('accompaniment_pattern') for n in p['notes'])-{None})
            records.append(dict(style=style,seed=p['seed'],metrics=phrase_metrics(p),
                home=p['story']['accompaniment_palette']['home'],shape=p['theme']['phrase_shape'],
                failed=[k for k,v in safety.items() if not v],support_clashes=len(clashes),
                theme_passed=theme['passed'] if theme else None, familiarity_failures=familiarity['failures']))
    comparisons=[]
    for path in sorted(Path('renders/phrase-variety/before').glob('*.json')):
        before=json.loads(path.read_text())
        meter=f"{before['meter']['numerator']}/{before['meter']['denominator']}"
        after=compose(before['seed'],48,style=before['character'],meter=meter,mode='auto')
        comparisons.append(dict(name=path.stem,before=phrase_metrics(before),after=phrase_metrics(after)))
    by_style={}
    for style in STYLES:
        rs=[r for r in records if r['style']==style]
        by_style[style]=dict(pieces=len(rs),home_patterns=len({r['home'] for r in rs}),
            phrase_shapes=len({r['shape'] for r in rs}),
            emitted_opening_topologies=len({r['metrics']['topology_sha256'] for r in rs}))
    report=dict(cases=len(records),catalogue_entries=len(PATTERNS),families=len({p.family for p in PATTERNS.values()}),
        emitted_template_piece_counts=dict(sorted(sounded.items())),by_style=by_style,
        failures=[r for r in records if r['failed'] or r['support_clashes'] or r['theme_passed'] is False or r['familiarity_failures']],
        baseline_pairs=comparisons,
        median_baseline_attack_gap=median(r['before']['max_attack_gap_beats'] for r in comparisons) if comparisons else None,
        median_revised_attack_gap=median(r['after']['max_attack_gap_beats'] for r in comparisons) if comparisons else None,
        interpretation='Emitted MIDI attack/voicing variety, not acoustic silence or listener preference. Baseline pair comparisons use fixed seeds/settings; 360 new cases test broader safety.')
    Path('docs/audit/phrase-pattern-scores.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='baseline_pairs'},indent=2))
    assert not report['failures']
    assert set(sounded)==set(PATTERNS)
    assert all(r['home_patterns']>=5 for r in by_style.values())


if __name__=='__main__':
    main()
