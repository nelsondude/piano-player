"""Matched Noire evidence for the whole-piece combined-texture repetition policy."""
import hashlib
import json
from pathlib import Path
from unittest.mock import patch
from piano_player.composition import compose
from piano_player.render import Renderer, DEFAULT_STATE, export_midi
from piano_player.validate import validate
from scripts.audit_blueprints import safety_checks, blueprint_checks

CASES = [('lyrical-arch','lyrical','developmental_arch','major','4/4'),
         ('flowing-refrain','flowing','refrain','lydian','6/8'),
         ('spacious-arch','spacious','developmental_arch','minor','3/4'),
         ('driving-ground','driving','ground','dorian','4/4'),
         ('reverie-refrain','reverie','refrain','mixolydian','12/8'),
         ('unfolding-ground','unfolding','ground','major','4/4')]


def main():
    root=Path('renders/astra/repetition'); root.mkdir(parents=True,exist_ok=True)
    renderer=Renderer(); rows=[]; cards=[]
    for name,style,form,mode,meter in CASES:
        args=dict(style=style,blueprint=form,mode=mode,meter=meter)
        with patch('piano_player.repetition_texture.vary_repeated_texture',side_effect=lambda p:p):
            before=compose(310,48,**args)
        after=compose(310,48,**args)
        for label,piece in [('before',before),('after',after)]:
            dest=root/f'{name}-{label}'
            dest.with_suffix('.json').write_text(json.dumps(piece,indent=2))
            export_midi(piece,dest.with_suffix('.mid'))
            provenance=renderer.render(piece,dest.with_suffix('.wav'))
            report=validate(piece,dest.with_suffix('.wav'))
            checks=safety_checks(piece)|blueprint_checks(piece)
            rows.append(dict(name=name,version=label,report=report,checks=checks,render=provenance))
            assert report['passed'] and all(checks.values()),(name,label,report,checks)
            print(name,label,'PASS',flush=True)
        changes=[d for d in after['repetition']['decisions'] if d['changed_notes']]
        guides=[]
        for d in changes:
            t=after['bars'][d['start']]['start']; end=after['bars'][min(47,d['start']+d['length']-1)]['start']
            guides.append(f'<li>{int(t)//60}:{int(t)%60:02d} · {d["section"].replace("_"," ")} · {d["technique"].replace("-"," ")} (bar {d["start"]+1})</li>')
        cards.append(f'<section><h2>{name}</h2><p>Before this change</p><audio controls preload="none" src="{name}-before.wav"></audio><p>Whole-piece variation</p><audio controls preload="none" src="{name}-after.wav"></audio><ul>'+''.join(guides)+'</ul></section>')
    report=dict(source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('piano_player').glob('*.py')},
                state_sha256=hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest(),rows=rows)
    Path('docs/audit/whole-piece-repetition-audio.json').write_text(json.dumps(report,indent=2))
    (root/'listening.html').write_text('<!doctype html><meta charset="utf-8"><title>Whole-piece varied repetition</title><style>body{font:18px system-ui;max-width:850px;margin:40px auto;background:#181b23;color:#f5f1e8}section{padding:20px;margin:20px 0;background:#252a35}audio{width:100%}li{margin:8px 0}</style><h1>Whole-piece varied repetition</h1><p>Matched seed 310, same instrument and controls. Listen for a familiar melody with a breath or shifted weak attack underneath; quiet repeats change voice balance. Changes are bounded, not wholesale rewrites. Signal checks establish technical validity, not musical preference.</p>'+''.join(cards))

if __name__=='__main__':main()
