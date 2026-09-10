"""Independent score and familiarity gates for the harmonic planner refactor."""
import hashlib
import json
from pathlib import Path
from itertools import groupby
from piano_player.composition import compose
from piano_player.styles import STYLES
from scripts.verify_repetition_matrix import run
from scripts.audit_coordinated_variation import audit_piece
from scripts.audit_voicing import support_clashes


def main(prefix="harmonic-planner"):
    if not prefix.replace("-", "").isalnum():
        raise ValueError("invalid report prefix")
    sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('piano_player').glob('*.py')}
    matrix=run(Path('docs/audit/coordinated-matrix.json'))
    Path(f'docs/audit/{prefix}-matrix.json').write_text(json.dumps(matrix,indent=2)+'\n')
    rows=[]
    for style in STYLES:
        for form in ('developmental_arch','refrain','ground'):
            for mode in ('minor','major','dorian','mixolydian'):
                for seed,bars in ((310,48),(2401,96),(1585678374,88)):
                    p=compose(seed,bars,style=style,blueprint=form,mode=mode,meter='12/8',coherence=1)
                    familiarity=audit_piece(p)
                    clashes=support_clashes(p)
                    runs=[]
                    if form!='ground':
                        for sec,g in groupby(p['bars'],key=lambda b:b['blueprint_section']):
                            group=list(g)
                            if group[0]['section'] not in ('opening_out','development'):continue
                            longest=max(len(list(v)) for _,v in groupby(b['chord'] for b in group))
                            runs.append(dict(section=sec,longest_chord_run=longest))
                    rows.append(dict(style=style,form=form,mode=mode,seed=seed,bars=bars,
                                     clashes=len(clashes),familiarity_failures=familiarity['failures'],runs=runs))
    failures=[r for r in rows if r['clashes'] or r['familiarity_failures'] or any(x['longest_chord_run']>4 for x in r['runs'])]
    report=dict(sources=sources,cases=len(rows),failures=failures,rows=rows)
    Path(f'docs/audit/{prefix}-scores.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Matrix:',matrix['cases'],'regressions:',matrix['baseline_comparison']['current_regression_cases'],flush=True)
    print('Independent scores:',len(rows),'failures:',failures,flush=True)
    assert not matrix['baseline_comparison']['current_regression_cases']
    assert not failures
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==digest for p,digest in sources.items())

if __name__=='__main__':
    main()
