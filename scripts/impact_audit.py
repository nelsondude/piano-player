"""Compare actual score/Noire evidence; never label metrics as listening."""
import json
from pathlib import Path
import numpy as np


def summary(piece):
    result={}
    for section in ('question','opening_out','development','apex','release','changed_return'):
        ids={i for i,b in enumerate(piece['bars']) if b['section']==section}
        bars=[b for b in piece['bars'] if b['section']==section]
        notes=[n for n in piece['notes'] if n['bar'] in ids]
        lead=[n for n in notes if n['role']=='motif']
        span=bars[-1]['end']-bars[0]['start']
        result[section]={'notes_per_second':len(notes)/span,
                         'lead_register_mean':float(np.mean([n['pitch'] for n in lead])) if lead else None,
                         'lead_register_max':max((n['pitch'] for n in lead),default=None),
                         'lead_velocity_mean':float(np.mean([n['velocity'] for n in lead])) if lead else None,
                         'operations':sorted({b['theme_operation'] for b in bars}),
                         'pitch_span':max(n['pitch'] for n in notes)-min(n['pitch'] for n in notes)}
    melody=sorted((n for n in piece['notes'] if n['role']=='motif'),key=lambda n:n['start'])
    result['largest_lead_leap']=max(abs(a['pitch']-b['pitch']) for a,b in zip(melody,melody[1:]))
    return result

records=[]
for style in ('spacious','lyrical','flowing','driving','unfolding'):
    baseline=summary(json.loads(Path(f'renders/impact-baseline/{style}/piece-310.json').read_text()))
    for seed in range(310,320):
        root=Path(f'renders/styles/{style}/piece-{seed}')
        piece=json.loads(root.with_suffix('.json').read_text())
        report=json.loads(root.with_suffix('.report.json').read_text())
        records.append({'style':style,'seed':seed,'revised':summary(piece),
                        'baseline':baseline if seed==310 else None,
                        'audio_checks':report['checks'],'audio_peak':report['audio']['peak'],
                        'audio_rms':report['audio']['rms'],
                        'source_wav':str(root.with_suffix('.wav'))})
Path('docs/audit/impact-comparison.json').write_text(json.dumps(records,indent=2))
for row in records:
    if row['seed']==310:
        after=row['revised'];before=row['baseline']
        print(row['style'],'opening density',round(before['question']['notes_per_second'],2),'->',round(after['question']['notes_per_second'],2),
              'apex register',before['apex']['lead_register_mean'],'->',after['apex']['lead_register_mean'],
              'development operations',after['development']['operations'])
