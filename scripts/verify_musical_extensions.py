"""Full owned-instrument renders and matched listening artifacts for six features."""
import hashlib
import json
from pathlib import Path
from piano_player.composition import compose
from piano_player.render import Renderer, DEFAULT_STATE, export_midi
from piano_player.validate import validate
from scripts.audit_blueprints import safety_checks


def compare_recordings(root):
    """Measure actual matched WAVs; these are signal checks, not taste scores."""
    import numpy as np
    import soundfile as sf
    rows=[]
    for style in ('lyrical','flowing','driving','spacious','unfolding'):
        if not all((root/f'{version}-{style}.wav').exists() for version in ('before','after')):
            continue
        row={'style':style,'seed':310}
        for version in ('before','after'):
            data,sr=sf.read(root/f'{version}-{style}.wav',dtype='float32',always_2d=True)
            window=int(sr*.4);usable=len(data)//window*window
            power=np.mean(data[:usable].reshape(-1,window,data.shape[1])**2,axis=(1,2))
            db=10*np.log10(np.maximum(1e-12,power));active=db[db>-60]
            row[version]=dict(seconds=len(data)/sr,peak=float(np.max(np.abs(data))),
                rms_dbfs=float(10*np.log10(np.mean(data**2))),
                active_window_dynamic_range_db=float(np.percentile(active,95)-np.percentile(active,10)),
                active_fraction=float(np.mean(db>-60)))
        row['rms_change_db']=row['after']['rms_dbfs']-row['before']['rms_dbfs']
        rows.append(row)
    Path('docs/audit/musical-extensions-comparison.json').write_text(json.dumps(rows,indent=2))


def main():
    root=Path('renders/astra');root.mkdir(parents=True,exist_ok=True)
    renderer=Renderer()
    state_hash=hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()
    source={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('piano_player').glob('*.py')}
    records=[]
    styles=('lyrical','flowing','driving','spacious','unfolding')
    cases=[(f'after-{s}',310,s,'major','4/4','developmental_arch') for s in styles]
    cases += [(f'lydian-six-{s}',310,s,'lydian','6/8','developmental_arch') for s in (*styles,'reverie')]
    cases += [('counter-spacious',1,'spacious','lydian','4/4','developmental_arch'),
              ('lydian-six-refrain',41,'flowing','lydian','6/8','refrain'),
              ('lydian-six-ground',41,'flowing','lydian','6/8','ground')]
    for name,seed,style,mode,meter,blueprint in cases:
        piece=compose(seed,48,style=style,mode=mode,meter=meter,blueprint=blueprint)
        path=root/name
        path.with_suffix('.json').write_text(json.dumps(piece,indent=2))
        export_midi(piece,path.with_suffix('.mid'))
        provenance=renderer.render(piece,path.with_suffix('.wav'))
        report=validate(piece,path.with_suffix('.wav'))
        report['render']=provenance
        report['score_checks']=safety_checks(piece)
        report['counter_notes']=sum(n['role']=='counter-melody' for n in piece['notes'])
        report['ostinato_bars']=sum(b.get('ostinato_cycle_bars',1)>1 for b in piece['bars'])
        path.with_suffix('.report.json').write_text(json.dumps(report,indent=2))
        records.append(dict(name=name,seed=seed,style=style,mode=mode,meter=meter,blueprint=blueprint,
                            report=report))
        Path('docs/audit/musical-extensions-audio.json').write_text(json.dumps(dict(
            source_sha256=source,state_sha256=state_hash,records=records),indent=2))
        assert report['passed'] and all(report['score_checks'].values()),(name,report)
        assert provenance['state_sha256']==state_hash
        print(name,'PASS',report['counter_notes'],'counter notes',report['ostinato_bars'],'ostinato bars',flush=True)
    assert hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()==state_hash
    compare_recordings(root)
    cards=[]
    for name,*_ in cases:
        before=f'before-{name[6:]}' if name.startswith('after-') else None
        players=(f'<p>Before</p><audio controls src="{before}.wav"></audio>' if before and (root/f'{before}.wav').exists() else '')
        cards.append(f'<section><h2>{name}</h2>{players}<p>Current</p><audio controls src="{name}.wav"></audio></section>')
    (root/'listening.html').write_text('<!doctype html><meta charset="utf-8"><title>Musical extensions</title><style>body{font:18px system-ui;max-width:850px;margin:40px auto;background:#181b23;color:#f5f1e8}section{padding:20px;margin:20px 0;background:#252a35}audio{width:100%}</style><h1>Noire musical comparisons</h1><p>Matched seed 310 comparisons plus Lydian / 6/8 and counter-melody examples. Technical gates do not establish listener preference.</p>'+''.join(cards))


if __name__=='__main__':main()
