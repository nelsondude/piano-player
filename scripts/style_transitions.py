"""Check actual Noire release-tail joins across contrasting profiles."""
import json
from pathlib import Path
import numpy as np
import soundfile as sf
from piano_player.playback import join_tail

out = Path('renders/listening')
out.mkdir(parents=True, exist_ok=True)
records=[]
for left, right in [('spacious','driving'),('driving','lyrical'),('unfolding','flowing')]:
    a,sr=sf.read(f'renders/styles/{left}/piece-310.wav',dtype='float32',always_2d=True)
    b,other_sr=sf.read(f'renders/styles/{right}/piece-310.wav',dtype='float32',always_2d=True)
    assert sr == other_sr
    overlap=8*sr
    joined=join_tail(a[-overlap:],b)
    excerpt=np.concatenate([a[-overlap-12*sr:-overlap],joined[:20*sr]])
    peak=float(np.max(np.abs(excerpt)))
    boundary_delta=float(np.max(np.abs(joined[0]-a[-overlap-1])))
    assert np.isfinite(excerpt).all() and peak < .999
    path=out/f'transition-{left}-to-{right}.wav'
    sf.write(path,excerpt,sr,subtype='FLOAT')
    records.append({'from':left,'to':right,'seconds':len(excerpt)/sr,'peak':peak,
                    'boundary_delta':boundary_delta,'path':str(path),
                    'scope':'actual rendered audio joined by production function; musical listening pending'})
Path('docs/audit/style-transitions.json').write_text(json.dumps(records,indent=2))
print(json.dumps(records,indent=2))
