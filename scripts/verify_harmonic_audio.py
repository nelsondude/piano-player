"""Owned-Noire comparisons for the harmonic planner; private scores and audio."""
import hashlib
import json
from pathlib import Path

import pedalboard.midi_utils
import numpy as np
import soundfile as sf
from piano_player.composition import compose
from piano_player.render import Renderer, DEFAULT_STATE
from piano_player.validate import validate
from piano_player.styles import STYLES
from scripts.audit_voicing import support_clashes
from scripts.audit_coordinated_variation import audit_piece

ROOT = Path('renders/harmonic-planner')

def regenerate(original):
    meter=original['meter']
    return compose(original['seed'],len(original['bars']),tonic=original['tonic'],
                   style=original['character'],blueprint=original['blueprint'],mode=original['mode'],
                   meter=f"{meter['numerator']}/{meter['denominator']}",
                   coherence=original['coherence'],customization=original['customization'])

def main(root=ROOT, extra_cases=()):
    root = Path(root)
    root.mkdir(parents=True,exist_ok=True)
    cases=list(extra_cases)
    for short,ref in (('85','85fb450839cf93b4d707931e'),('29','29f1d38f6915630618bac75b'),
                      ('3b','3b68984f34aafcdb75709209')):
        archive=Path.home()/'Library/Application Support/Piano Player/Pieces'/f'{ref}.json'
        if archive.exists():
            original=json.loads(archive.read_text())['piece']
        else:
            # History prunes unmarked pieces. Preserve exact saved evidence;
            # never regenerate a replacement and call it the original.
            original=json.loads((ROOT/f'{short}-before.json').read_text())
        cases.extend([(f'{short}-before',original,False),(f'{short}-after',regenerate(original),True)])
    styles=tuple(STYLES)
    for mi,mode in enumerate(('minor','major','dorian','mixolydian')):
        for fi,form in enumerate(('developmental_arch','refrain','ground')):
            i=mi*3+fi
            style=styles[i%len(styles)]
            piece=compose(7100+i,(32,49,96)[i%3],style=style,blueprint=form,mode=mode,
                          meter=('4/4','3/4','12/8')[i%3],coherence=.7,
                          customization={k:.5 for k in ('pace','texture','touch','expression')})
            cases.append((f'{style}-{mode}-{form}',piece,True))
    state_hash=hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()
    sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('piano_player').glob('*.py')}
    renderer=Renderer()
    records=[]
    for name,piece,revised in cases:
        score=root/f'{name}.json';score.write_text(json.dumps(piece,indent=2))
        wav=root/f'{name}.wav'
        provenance=renderer.render(piece,wav)
        report=validate(piece,wav)
        clashes=support_clashes(piece)
        excerpts={}
        if name.startswith(('85-','29-','3b-','358-','be89-')):
            samples,sr=sf.read(wav,dtype='float32',always_2d=True)
            for section in (('partial_answer','retreat','development') if name.startswith('be89-') else ('opening_out','development')):
                first=next((i for i,b in enumerate(piece['bars']) if b['section']==section),None)
                if first is None:continue
                end_index=first
                key=piece['bars'][first]['blueprint_section']
                while end_index < len(piece['bars']) and piece['bars'][end_index]['blueprint_section']==key:
                    end_index+=1
                # Include the next A so the listener hears the actual return.
                if piece['blueprint']=='refrain':
                    end_index=min(len(piece['bars']),end_index+4)
                bars=piece['bars'][first:end_index]
                # Full section, so a late plateau cannot hide outside a short clip.
                start,end=bars[0]['start'],bars[-1]['end']
                clip=samples[round(start*sr):round(end*sr)].copy()
                fade=min(round(.025*sr),len(clip)//2)
                clip[:fade]*=np.linspace(0,1,fade)[:,None]
                clip[-fade:]*=np.linspace(1,0,fade)[:,None]
                path=root/f'{name}-{section}.wav';sf.write(path,clip,sr,subtype='FLOAT')
                excerpts[section]=dict(path=str(path.resolve()),start=start,end=end)
        familiarity=audit_piece(piece)
        records.append(dict(name=name,revised=revised,score_sha256=hashlib.sha256(score.read_bytes()).hexdigest(),
                            render=provenance,checks=report,clashes=len(clashes),
                            familiarity_failures=familiarity['failures'],excerpts=excerpts))
        Path(f'docs/audit/{root.name}-audio.json').write_text(json.dumps(
            dict(state_sha256=state_hash,sources=sources,records=records),indent=2)+'\n')
        print(name,'PASS' if report['passed'] else report['checks'],'clashes',len(clashes),flush=True)
        assert report['passed'],name
        if revised:assert not clashes,name
    assert hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()==state_hash
    assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==digest for p,digest in sources.items())

if __name__=='__main__':
    main()
