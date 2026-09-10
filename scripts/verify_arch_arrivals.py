"""Exact recent archives versus revised arch roles, through owned Noire."""
import hashlib
import json
from pathlib import Path
import numpy as np
import soundfile as sf
import pedalboard.midi_utils
from piano_player.render import Renderer, DEFAULT_STATE
from piano_player.validate import validate
from piano_player.composition import compose
from scripts.verify_harmonic_audio import regenerate
from scripts.audit_voicing import support_clashes
from scripts.audit_coordinated_variation import audit_piece

ROOT=Path('renders/arch-roles')

def main():
    cases=[]
    for path in sorted(ROOT.glob('*-before.json')):
        before=json.loads(path.read_text())
        cases.extend([(path.stem,before,False),(path.stem.replace('-before','-after'),regenerate(before),True)])
    for i,style in enumerate(('reverie','spacious','lyrical','flowing','driving','unfolding')):
        cases.append((style,compose(8130+i,48,style=style,mode=('minor','major','dorian')[i%3],
                                   meter=('4/4','3/4','12/8')[i%3],customization={'texture':1}),True))
    state=hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()
    renderer=Renderer();records=[]
    for name,piece,revised in cases:
        (ROOT/f'{name}.json').write_text(json.dumps(piece))
        wav=ROOT/f'{name}.wav';provenance=renderer.render(piece,wav)
        checks=validate(piece,wav);clashes=support_clashes(piece)
        samples,sr=sf.read(wav,always_2d=True,dtype='float32');clips={}
        for section in ('retreat','apex'):
            ids=[i for i,b in enumerate(piece['bars']) if b['section']==section]
            start=piece['bars'][max(0,ids[0]-2)]['start']
            end=piece['bars'][min(len(piece['bars'])-1,ids[-1]+2)]['end']
            clip=samples[round(start*sr):round(end*sr)].copy()
            fade=min(len(clip)//2,round(.025*sr))
            clip[:fade]*=np.linspace(0,1,fade)[:,None];clip[-fade:]*=np.linspace(1,0,fade)[:,None]
            path=ROOT/f'{name}-{section}.wav';sf.write(path,clip,sr,subtype='FLOAT')
            clips[section]=str(path.resolve())
        records.append(dict(name=name,revised=revised,checks=checks,clashes=len(clashes),
                            familiarity=audit_piece(piece)['failures'],render=provenance,clips=clips))
        Path('docs/audit/arch-roles-audio.json').write_text(json.dumps(dict(state_sha256=state,records=records),indent=2)+'\n')
        print(name,checks['passed'],'clashes',len(clashes),flush=True)
        assert checks['passed'],name
        if revised:assert not clashes,name
    assert hashlib.sha256(DEFAULT_STATE.read_bytes()).hexdigest()==state

if __name__=='__main__':main()
